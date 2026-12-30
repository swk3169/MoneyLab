"""LT-FWD-01 / LT-FWD-02 hash-only external backup: the offline half (design C:/mltmp/lt-fwd-hash-backup/design.md
v3).

`--study` picks the study profile (schema, study id, study folders, the evidence repository's README); the default
is LT-FWD-01, whose behavior and output are unchanged. Each study has its own hash mirror, evidence repository and
clone: a clone made for one study (its README) stops a run of the other before anything is written.

The hash mirror (LT-FWD-01: C:/MoneyLab-mirror) is on the study's own disk (readiness record, D22 deviation). This tool
copies only what proves the committed record without carrying it: the commit markers the recorder accepts, the
hash files they name, and the publication intents, into a local git clone of a private evidence repository. The
user's scheduled .cmd does the network half with the git CLI (`ls-remote`, `push`); this module makes no network
call and runs only local git subcommands (GIT_SUBCOMMANDS).

Commands (see docs/lt_fwd_hash_backup.md for the .cmd):

    python -m moneylab.evidence.lt_fwd_hash_backup init-root --clone C:/MoneyLab-evidence
    python -m moneylab.evidence.lt_fwd_hash_backup prepare --data-dir C:/MoneyLab/data --mirror C:/MoneyLab-mirror
        --clone C:/MoneyLab-evidence --remote <ls-remote output file> --run-dir <a new folder for this run>
        (the push plan is written to <run folder>/plan.txt; see run_plan_path)
    python -m moneylab.evidence.lt_fwd_hash_backup confirm --clone C:/MoneyLab-evidence
        --remote <ls-remote output file after the push> --sha <the planned commit>
    python -m moneylab.evidence.lt_fwd_hash_backup --study LT-FWD-02 <command> ...   (LT-FWD-02's clone and mirror)

What it sends: nothing but fixed identifiers, paths, SHA-256 values and UTC times (the recorder writes no other
value into these three kinds; every key, JSON type and fixed value is checked, §3.2). The files a hash file lists
(records, end states, quality checks, reports, raw data, start.json) are never read or sent: their paths and
hashes are strings inside the hash file. It never writes to the study folder or the mirror.

Exit codes: 0 done, 3 done but some files were left out (each reported; the design's §4.2 said 2, but one bad
file must not hold back every other day's evidence), 2 stopped (the plan file says `stop`, so nothing is pushed;
a recovery of the confirmed commit from the remote, which only records what the remote already holds, stays, and
in one case a new pending commit stays: code review 4 N10, when writing the plan fails after the verified
candidate was recorded as P; that P was fully verified, and the next run plans it again or recovers it),
4 another run holds the lock.

Locks (code review 2 M11/M12): each command holds an operating-system lock on .git/lt_fwd_backup.lock (a byte
range lock on an open handle; the system drops it when the process ends, so there is no stale lock to take over).
The whole prepare -> push -> confirm run of the .cmd is serialized by the .cmd itself, which keeps its own lock
file open for writing for the whole run. A prepare that runs anyway between another run's prepare and push (by
hand) cannot strand that push: continuity accepts a remote tip between the confirmed and the pending commit.
Git's own lock files (index.lock, the branch ref lock) are not released by the system when git is killed; a stale
one is removed under the tool lock (clear_stale_git_locks, code review 4 M14).
"""
from __future__ import annotations

import argparse
import errno
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import time
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

IDENTITY = ("MoneyLab evidence", "evidence@localhost.invalid")  # no personal name or e-mail leaves the PC
BRANCH = "refs/heads/main"
ROOT_MESSAGE = "lt-fwd-hash-backup: root\n"
LOCK_NAME = "lt_fwd_backup.lock"
# code review 4 M14: the lock files the git writes of this tool (add, commit on branch main) can leave behind when
# git is killed mid-write. Git never removes them itself, so one crash would stop every later run. Only these
# names, only plain files, only while the tool lock is held, and only when older than any run takes (a run's git
# writes take seconds; the scheduled runs are hours apart) are removed. A younger one stops the run.
GIT_LOCKS = ("index.lock", "HEAD.lock", "refs/heads/main.lock", "packed-refs.lock")
GIT_LOCK_STALE_S = 30 * 60
FILE_ATTRIBUTE_REPARSE_POINT = 0x400
# local subcommands only: no push, fetch, pull, clone, ls-remote, remote or submodule (a test enforces this)
GIT_SUBCOMMANDS = frozenset({"add", "cat-file", "commit", "config", "diff", "diff-tree", "for-each-ref",
                             "ls-tree", "merge-base", "rev-list", "rev-parse", "status", "symbolic-ref"})
CONFIG_READ = ("config", "--local", "--no-includes", "--list", "-z")  # the only `git config` this tool runs
_BOOL = frozenset({"true", "false"})
# review M8: the clone's own config may hold only what `git clone` and the setup write; anything else (filters,
# includes, extensions such as partial clone, url rewrites, ssh commands, attributes files) stops the run
LOCAL_CONFIG: dict[str, frozenset[str] | None] = {
    "core.repositoryformatversion": frozenset({"0"}), "core.bare": frozenset({"false"}),
    "core.filemode": _BOOL, "core.logallrefupdates": _BOOL, "core.symlinks": _BOOL, "core.ignorecase": _BOOL,
    "core.precomposeunicode": _BOOL, "core.autocrlf": frozenset({"false"}),
    "remote.origin.url": None, "remote.origin.fetch": frozenset({"+refs/heads/*:refs/remotes/origin/*"}),
    "branch.main.remote": frozenset({"origin"}), "branch.main.merge": frozenset({"refs/heads/main"})}

_TIME = r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z"
_STAMP = r"\d{8}T\d{12}Z"  # the recorder's %Y%m%dT%H%M%S%fZ
TIME_RE = re.compile(_TIME)
MIDNIGHT_RE = re.compile(r"\d{4}-\d{2}-\d{2}T00:00:00Z")
SHA256_RE = re.compile(r"[0-9a-f]{64}")
SHA1_RE = re.compile(r"[0-9a-f]{40}")
DATE_DIR_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
MARKER_NAME_RE = re.compile(rf"published_({_STAMP})\.json")
INTENT_NAME_RE = re.compile(rf"intent_({_STAMP})\.json")


class Profile:
    """One study's fixed values: what its recorder writes (schema, study id), its study folders (name -> hash file
    `mode`), and the fixed root files of its evidence repository. The regular expressions follow from the folders.
    Both recorders write the three evidence kinds with the same keys, types and stamps (lt_fwd_recorder and
    lt_fwd_02_recorder: commit_run, write_publication_intent, write_daily_hashes)."""

    def __init__(self, study_id: str, schema: str, folders: Mapping[str, str], repo: str,
                 path_prefixes: tuple[str, ...] | None = None) -> None:
        self.study_id, self.schema, self.folders = study_id, schema, dict(folders)
        self.repo = repo  # the evidence repository's name: the last part of the clone's origin URL (check_origin)
        # the paths a document of this study may name (runs, files[].path); None: any path of the right form
        # (LT-FWD-01, unchanged)
        self.path_prefixes = path_prefixes
        self.readme = (f"# {repo}\n\n".encode("ascii")
                       + study_id.encode("ascii")
                       + b" commit markers, the hash files they name, and publication intents, copied unchanged by\n"
                         b"moneylab.evidence.lt_fwd_hash_backup. Add-only: no file is ever changed or removed.\n")
        self.root_files = {".gitattributes": b"* -text\n", "README.md": self.readme}
        folder = "|".join(re.escape(f) for f in self.folders)
        self.manifest_re = re.compile(
            rf"processed/({folder})/hashes/(\d{{4}}-\d{{2}}-\d{{2}})/(daily_hashes_{_STAMP}\.json)")
        # the only paths the evidence repository may hold besides root_files
        self.layout_re = re.compile(
            rf"({folder})/(?:hashes/(\d{{4}}-\d{{2}}-\d{{2}})/((?:published|daily_hashes)_{_STAMP}\.json)"
            rf"|intents/(intent_{_STAMP}\.json))")


LT1 = Profile("LT-FWD-01", "moneylab.lt_fwd_01.recorder/1", {"lt_fwd_01-trial": "trial", "lt_fwd_01": "study"},
              "moneylab-lt-fwd-evidence")
LT2 = Profile("LT-FWD-02", "moneylab.lt_fwd_02.recorder/1", {"lt_fwd_02-trial": "trial", "lt_fwd_02": "study"},
              "moneylab-lt-fwd2-evidence",
              # lt_fwd_02_recorder.Roots (fixture folders are never backed up): review 5 MINOR, an LT-FWD-02
              # document naming another study's paths is refused
              ("processed/lt_fwd_02-trial/", "processed/lt_fwd_02/", "raw/upbit/lt_fwd_02_orderbook/",
               "raw/upbit/lt_fwd_02_candles/", "raw/upbit/lt_fwd_02_requests/"))
PROFILES = {p.study_id: p for p in (LT1, LT2)}
# LT-FWD-01's values under their earlier names (the default profile)
SCHEMA, STUDY_ID, FOLDERS = LT1.schema, LT1.study_id, LT1.folders
README, ROOT_FILES = LT1.readme, LT1.root_files
MANIFEST_RE, LAYOUT_RE = LT1.manifest_re, LT1.layout_re
COMMIT_MESSAGE_RE = re.compile(
    r"lt-fwd-hash-backup: (?:root|[1-9]\d* files?(?:, [1-9]\d* intents? without a marker yet)?)\n")
PERSON_RE = re.compile(rf"{re.escape(IDENTITY[0])} <{re.escape(IDENTITY[1])}> \d+ [+-]\d{{4}}")

MARKER_KEYS = frozenset({"schema", "study", "manifest", "manifest_sha256", "runs", "published_utc"})
HASH_KEYS = frozenset({"schema", "study", "mode", "date", "created_utc", "files"})
INTENT_KEYS = frozenset({"schema", "study", "kind", "manifest", "manifest_sha256", "runs", "intent_utc"})


class Stop(Exception):
    """The run stops: nothing is pushed and no new pending commit is written. A recovery of the confirmed commit
    that continuity() made before the stop stays: it only records what the remote already holds."""


# ---------------------------------------------------------------- content checks (design §3.2, pure functions)

def _strict(value: str, fmt: str) -> bool:
    """A real calendar date and clock time, written exactly as `fmt` writes it (review N1)."""
    try:
        return datetime.strptime(value, fmt).strftime(fmt) == value
    except ValueError:
        return False


def time_ok(v: Any) -> bool:
    return isinstance(v, str) and TIME_RE.fullmatch(v) is not None and _strict(v, "%Y-%m-%dT%H:%M:%SZ")


def date_ok(v: str) -> bool:
    return DATE_DIR_RE.fullmatch(v) is not None and _strict(v, "%Y-%m-%d")


def stamp_ok(v: str) -> bool:
    return _strict(v, "%Y%m%dT%H%M%S%fZ")


def parse_json(data: bytes) -> Any:
    """One UTF-8 JSON value; duplicate keys and NaN/Infinity are refused."""
    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for k, v in items:
            if k in out:
                raise ValueError(f"duplicate key {k!r}")
            out[k] = v
        return out

    def constant(name: str) -> Any:
        raise ValueError(f"{name} is not allowed")

    return json.loads(data.decode("utf-8"), object_pairs_hook=pairs, parse_constant=constant)


def path_value_ok(v: Any) -> bool:
    """A path string as the recorder writes it (processed/... or raw/...). Only its form is checked, never its
    name: the files it names are not sent."""
    if not isinstance(v, str) or not 0 < len(v) <= 300 or not all(0x21 <= ord(c) <= 0x7E for c in v):
        return False
    if "\\" in v or ":" in v:
        return False
    parts = v.split("/")
    return parts[0] in ("processed", "raw") and len(parts) >= 2 and all(p not in ("", ".", "..") for p in parts)


def _path_ok(v: Any, prof: Profile) -> bool:
    return path_value_ok(v) and (prof.path_prefixes is None or v.startswith(prof.path_prefixes))


def _runs_ok(runs: Any, prof: Profile = LT1) -> bool:
    return isinstance(runs, list) and all(
        isinstance(r, list) and len(r) == 2 and all(_path_ok(p, prof) for p in r) for r in runs)


def _fixed(doc: dict[str, Any], prof: Profile = LT1) -> str | None:
    if doc.get("schema") != prof.schema:
        return "schema is not the recorder's"
    if doc.get("study") != prof.study_id:
        return f"study is not {prof.study_id}"
    return None


def _manifest_ok(doc: dict[str, Any], folder: str, prof: Profile = LT1) -> str | None:
    m = doc.get("manifest")
    match = prof.manifest_re.fullmatch(m) if isinstance(m, str) else None
    if match is None or match.group(1) != folder:
        return "manifest is not a hash file of this study folder"
    if not date_ok(match.group(2)) or not stamp_ok(match.group(3)[len("daily_hashes_"):-len(".json")]):
        return "manifest names an impossible date"
    if not isinstance(doc.get("manifest_sha256"), str) or not SHA256_RE.fullmatch(doc["manifest_sha256"]):
        return "manifest_sha256 is not a SHA-256"
    return None


def check_marker(doc: Any, name: str, date_dir: str, folder: str, prof: Profile = LT1) -> str | None:
    """A commit marker the recorder accepts (lt_fwd_recorder._commits at 44a765e, per marker: schema, study, the
    published_utc against the name and the folder, runs, quality_only) plus §3.2's exact keys and types. The
    hash file it names may be in another date folder (published after UTC midnight)."""
    if not isinstance(doc, dict):
        return "not a JSON object"
    runs = doc.get("runs")
    keys = set(doc)
    if keys != MARKER_KEYS and keys != MARKER_KEYS | {"quality_only"}:
        return "keys are not a marker's"
    if (problem := _fixed(doc, prof)) or (problem := _manifest_ok(doc, folder, prof)):
        return problem
    t = doc.get("published_utc")
    match = MARKER_NAME_RE.fullmatch(name)
    if not isinstance(t, str) or not time_ok(t):
        return "published_utc is not a UTC time"
    compact = t[0:4] + t[5:7] + t[8:10] + "T" + t[11:13] + t[14:16] + t[17:19]
    if match is None or not stamp_ok(match.group(1)) or match.group(1)[:15] != compact or date_dir != t[:10]:
        return "name or folder does not match published_utc"
    if not _runs_ok(runs, prof):
        return "runs is not a list of path pairs"
    if not runs and doc.get("quality_only") is not True:
        return "a marker without runs must be quality_only"
    if runs and "quality_only" in doc:
        return "quality_only on a marker with runs"
    return None


def check_hash_file(doc: Any, folder: str, prof: Profile = LT1) -> str | None:
    if not isinstance(doc, dict) or set(doc) != HASH_KEYS:
        return "keys are not a hash file's"
    if problem := _fixed(doc, prof):
        return problem
    if doc.get("mode") != prof.folders.get(folder):
        return "mode does not match the study folder"
    if not time_ok(doc.get("date")) or not MIDNIGHT_RE.fullmatch(doc["date"]):
        return "date is not a UTC midnight"
    if not time_ok(doc.get("created_utc")):
        return "created_utc is not a UTC time"
    files = doc.get("files")
    if not isinstance(files, list) or not all(
            isinstance(f, dict) and set(f) == {"path", "sha256"} and _path_ok(f["path"], prof)
            and isinstance(f["sha256"], str) and SHA256_RE.fullmatch(f["sha256"]) for f in files):
        return "files is not a list of {path, sha256}"
    return None


def check_intent(doc: Any, name: str, folder: str, prof: Profile = LT1) -> str | None:
    if not isinstance(doc, dict) or set(doc) != INTENT_KEYS:
        return "keys are not an intent's"
    if (problem := _fixed(doc, prof)) or (problem := _manifest_ok(doc, folder, prof)):
        return problem
    if doc.get("kind") != "publication_intent":
        return "kind is not publication_intent"
    t = doc.get("intent_utc")
    match = INTENT_NAME_RE.fullmatch(name)
    if not isinstance(t, str) or not time_ok(t):
        return "intent_utc is not a UTC time"
    compact = t[0:4] + t[5:7] + t[8:10] + "T" + t[11:13] + t[14:16] + t[17:19]
    if match is None or not stamp_ok(match.group(1)) or match.group(1)[:15] != compact:
        return "name does not match intent_utc"
    if not _runs_ok(doc.get("runs"), prof):
        return "runs is not a list of path pairs"
    return None


def check_layout_bytes(rel: str, data: bytes, prof: Profile = LT1) -> str | None:
    """The content check of a file at an evidence-repository path (used again on every blob before a push)."""
    if rel in prof.root_files:
        return None if data == prof.root_files[rel] else "a root file differs from its fixed content"
    match = prof.layout_re.fullmatch(rel)
    if match is None:
        return "not an evidence path"
    try:
        doc = parse_json(data)
    except (UnicodeDecodeError, ValueError) as exc:
        return f"not valid JSON ({exc})"
    folder, date_dir, hname, iname = match.groups()
    if iname is not None:
        return check_intent(doc, iname, folder, prof)
    if hname.startswith("published_"):
        return check_marker(doc, hname, date_dir, folder, prof)
    return check_hash_file(doc, folder, prof)


# ---------------------------------------------------------------- source side (read only, design §4.3)

def _is_link(st: os.stat_result) -> bool:
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT)


def check_chain(path: Path) -> None:
    """Every component of an absolute path exists and none is a symbolic link or reparse point (junction)."""
    p = Path(os.path.abspath(path))
    parts = p.parts
    for i in range(1, len(parts) + 1):
        cur = Path(*parts[:i])
        st = os.lstat(cur)
        if _is_link(st):
            raise Stop(f"{cur} is a link or reparse point")


def read_regular(path: Path) -> bytes:
    """The bytes of a regular file, read through one handle that is the file lstat saw (no link followed)."""
    st = os.lstat(path)
    if _is_link(st) or not stat.S_ISREG(st.st_mode):
        raise Stop(f"{path} is not a regular file")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_BINARY", 0))
    try:
        fst = os.fstat(fd)
        if (fst.st_dev, fst.st_ino) != (st.st_dev, st.st_ino) or not stat.S_ISREG(fst.st_mode):
            raise Stop(f"{path} changed while it was opened")
        chunks = []
        while chunk := os.read(fd, 1 << 20):
            chunks.append(chunk)
        return b"".join(chunks)
    finally:
        os.close(fd)


def read_source(path: Path) -> bytes:
    """A source file read only after every folder above it, from the drive root, is checked again for links
    (review M6: a marker or intent may name a hash file in a date folder the listing never visited)."""
    check_chain(path)
    return read_regular(path)


def _entries(d: Path) -> list[os.DirEntry[str]]:
    with os.scandir(d) as it:
        return sorted(it, key=lambda e: e.name)


def _plain_dir(e: os.DirEntry[str]) -> bool:
    return e.is_dir(follow_symlinks=False) and not _is_link(e.stat(follow_symlinks=False))


@dataclass
class Selection:
    files: dict[str, bytes] = field(default_factory=dict)  # evidence path -> bytes
    sources: dict[str, Path] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)       # files left out (exit 3)
    unpaired: set[str] = field(default_factory=set)        # intents whose hash file no marker names yet


def source_of(rel: str, data_dir: Path, mirror: Path, prof: Profile = LT1) -> Path:
    match = prof.layout_re.fullmatch(rel)
    if match is None:
        raise Stop(f"{rel} is not an evidence path")
    folder, date_dir, hname, iname = match.groups()
    if iname is not None:
        return mirror / folder / "intents" / iname
    return data_dir / "processed" / folder / "hashes" / date_dir / hname


def select(data_dir: Path, mirror: Path, prof: Profile = LT1) -> Selection:
    """What to send (design §3.1): the markers the recorder accepts, the hash file each names, and the intents
    whose hash file is in the study folder with the same bytes."""
    sel = Selection()
    for root in (data_dir / "processed", mirror):
        if os.path.lexists(root):
            check_chain(root)
    for folder in prof.folders:
        study = data_dir / "processed" / folder
        hashes = study / "hashes"
        named: set[str] = set()
        if os.path.lexists(hashes):
            check_chain(hashes)
            for day in _entries(hashes):
                if not (_plain_dir(day) and date_ok(day.name)):
                    sel.problems.append(f"{folder}/hashes/{day.name}: not a date folder; skipped")
                    continue
                for e in _entries(Path(day.path)):
                    if not e.name.startswith("published_"):
                        if not (e.name.startswith("daily_hashes_") and e.is_file(follow_symlinks=False)):
                            sel.problems.append(f"{folder}/hashes/{day.name}/{e.name}: unexpected entry; skipped")
                        continue
                    rel = f"{folder}/hashes/{day.name}/{e.name}"
                    try:
                        data = read_source(Path(e.path))
                        doc = parse_json(data)
                    except (OSError, Stop, UnicodeDecodeError, ValueError) as exc:
                        sel.problems.append(f"{rel}: {exc}; skipped")
                        continue
                    if problem := check_marker(doc, e.name, day.name, folder, prof):
                        sel.problems.append(f"{rel}: {problem}; skipped")
                        continue
                    m = prof.manifest_re.fullmatch(doc["manifest"])
                    assert m is not None
                    mrel = f"{folder}/hashes/{m.group(2)}/{m.group(3)}"
                    try:
                        mdata = read_source(source_of(mrel, data_dir, mirror, prof))
                        mdoc = parse_json(mdata)
                    except (OSError, Stop, UnicodeDecodeError, ValueError) as exc:
                        sel.problems.append(f"{rel}: its hash file cannot be read ({exc}); skipped")
                        continue
                    if hashlib.sha256(mdata).hexdigest() != doc["manifest_sha256"]:
                        sel.problems.append(f"{rel}: its hash file differs from manifest_sha256; skipped")
                        continue
                    if problem := check_hash_file(mdoc, folder, prof):
                        sel.problems.append(f"{mrel}: {problem}; marker {rel} skipped")
                        continue
                    sel.files[rel], sel.sources[rel] = data, Path(e.path)
                    sel.files[mrel], sel.sources[mrel] = mdata, source_of(mrel, data_dir, mirror, prof)
                    named.add(mrel)
        intents = mirror / folder / "intents"
        if os.path.lexists(intents):
            check_chain(intents)
            for e in _entries(intents):
                rel = f"{folder}/intents/{e.name}"
                if not INTENT_NAME_RE.fullmatch(e.name):
                    sel.problems.append(f"{rel}: unexpected entry; skipped")
                    continue
                try:
                    data = read_source(Path(e.path))
                    doc = parse_json(data)
                except (OSError, Stop, UnicodeDecodeError, ValueError) as exc:
                    sel.problems.append(f"{rel}: {exc}; skipped")
                    continue
                if problem := check_intent(doc, e.name, folder, prof):
                    sel.problems.append(f"{rel}: {problem}; skipped")
                    continue
                m = prof.manifest_re.fullmatch(doc["manifest"])
                assert m is not None
                mrel = f"{folder}/hashes/{m.group(2)}/{m.group(3)}"
                try:
                    msha = hashlib.sha256(read_source(source_of(mrel, data_dir, mirror, prof))).hexdigest()
                except (OSError, Stop):
                    msha = None
                if msha != doc["manifest_sha256"]:
                    sel.problems.append(f"{rel}: the study folder lacks its hash file or it differs; skipped")
                    continue
                sel.files[rel], sel.sources[rel] = data, Path(e.path)
                if mrel not in named:
                    sel.unpaired.add(rel)
    return sel


# ---------------------------------------------------------------- git (local subcommands only)

def git_env() -> dict[str, str]:
    """No inherited GIT_* variable (no other repository, index, identity, trace or replace setting); no system or
    global config (review M8: no filter, include or url rewrite from outside the clone; the clone's own config is
    checked by check_clone); no lazy fetch; replacement objects off, so what is checked is what a push sends; a
    fixed, non-personal identity."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update({"GIT_NO_REPLACE_OBJECTS": "1", "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_NOSYSTEM": "1",
                "GIT_CONFIG_GLOBAL": os.devnull, "GIT_NO_LAZY_FETCH": "1",
                "GIT_AUTHOR_NAME": IDENTITY[0], "GIT_AUTHOR_EMAIL": IDENTITY[1],
                "GIT_COMMITTER_NAME": IDENTITY[0], "GIT_COMMITTER_EMAIL": IDENTITY[1]})
    return env


class Git:
    def __init__(self, clone: Path) -> None:
        self.clone = clone

    def run(self, *args: str, check: bool = True, stdin: bytes | None = None) -> subprocess.CompletedProcess[bytes]:
        if args[0] not in GIT_SUBCOMMANDS or (args[0] == "config" and tuple(args) != CONFIG_READ):
            raise Stop(f"git {args[0]} is not a local subcommand this tool may run")
        cmd = ["git", "--literal-pathspecs", "--no-replace-objects", "-C", str(self.clone),
               "-c", f"core.hooksPath={self.clone / '.git' / 'lt_fwd_no_hooks'}", "-c", "core.autocrlf=false",
               "-c", "core.fsmonitor=false", "-c", "commit.gpgSign=false", "-c", "protocol.allow=never",
               # no automatic gc or maintenance after a commit: no repack, pack-refs or gc.pid lock to leave behind
               "-c", "gc.auto=0", "-c", "maintenance.auto=false", *args]
        res = subprocess.run(cmd, capture_output=True, env=git_env(), check=False, input=stdin or b"")
        if check and res.returncode != 0:
            raise Stop(f"git {args[0]} failed (exit {res.returncode})")
        return res

    def out(self, *args: str) -> bytes:
        return self.run(*args).stdout

    def head(self) -> str | None:
        res = self.run("rev-parse", "--verify", "-q", "HEAD^{commit}", check=False)
        return res.stdout.decode().strip() if res.returncode == 0 else None

    def is_commit(self, sha: str) -> bool:
        res = self.run("cat-file", "-t", sha, check=False)
        return res.returncode == 0 and res.stdout.strip() == b"commit"

    def tree(self, rev: str) -> dict[str, tuple[str, str, str]]:
        """path -> (mode, type, object) of every entry of the commit's tree."""
        out: dict[str, tuple[str, str, str]] = {}
        for rec in self.out("ls-tree", "-r", "-z", "--full-tree", rev).split(b"\0"):
            if rec:
                meta, _, path = rec.partition(b"\t")
                mode, typ, obj = meta.decode().split(" ")
                out[path.decode("utf-8")] = (mode, typ, obj)
        return out

    def blob(self, obj: str) -> bytes:
        return self.blobs([obj])[obj]

    def blobs(self, objs: Iterable[str]) -> dict[str, bytes]:
        """The bytes of many blobs in one `cat-file --batch` call (one process instead of one per file)."""
        want = sorted(set(objs))
        if not want:
            return {}
        raw = self.run("cat-file", "--batch", stdin="".join(f"{o}\n" for o in want).encode()).stdout
        out: dict[str, bytes] = {}
        pos = 0
        for obj in want:
            nl = raw.index(b"\n", pos)
            header = raw[pos:nl].decode().split(" ")
            if len(header) != 3 or header[0] != obj or header[1] != "blob":
                raise Stop(f"object {obj[:12]} is not a blob")
            size = int(header[2])
            out[obj] = raw[nl + 1:nl + 1 + size]
            pos = nl + 1 + size + 1
        return out


def check_dot(clone: Path) -> None:
    """The clone path and its .git folder hold no link (checked before the lock file is made inside .git), and the
    clone lies inside no other repository (review 5: a clone nested in the other study's worktree, its .git folder or
    a bare repository would make the tool write there)."""
    check_chain(clone)
    for anc in Path(os.path.abspath(clone)).parents:
        if os.path.lexists(anc / ".git") or _git_dir_like(anc):
            raise Stop(f"the clone lies inside another git repository ({anc}); refused")
    dot = clone / ".git"
    st = os.lstat(dot)
    if _is_link(st) or not stat.S_ISDIR(st.st_mode):
        raise Stop(".git is not a plain folder (a worktree or linked repository is refused)")


def check_config(git: Git) -> None:
    entries = [e for e in git.out(*CONFIG_READ).decode("utf-8").split("\0") if e]
    for entry in entries:
        key, _, value = entry.partition("\n")
        if key not in LOCAL_CONFIG:
            raise Stop(f"the clone's config sets {key}; refused")
        allowed = LOCAL_CONFIG[key]
        if allowed is not None and value not in allowed:
            raise Stop(f"the clone's config sets {key} to an unexpected value; refused")


def check_git_tree(dot: Path) -> None:
    """Review 6: git's own writes (reflog appends, refs, index, objects) stay inside this clone. No entry anywhere
    under .git is a link or junction, and no file outside objects/ (objects are never rewritten; a local clone
    shares them by hard link) and the tool's temporary folder has a second name (a hard link to a file elsewhere
    would receive git's appends)."""
    stack = [dot]
    while stack:
        d = stack.pop()
        for e in _entries(d):
            p = Path(e.path)
            st = os.lstat(p)
            rel = p.relative_to(dot).as_posix()
            if _is_link(st):
                raise Stop(f".git/{rel} is a link or reparse point; refused")
            if stat.S_ISDIR(st.st_mode):
                stack.append(p)
            elif st.st_nlink > 1 and rel.split("/")[0] not in ("objects", "lt_fwd_backup_tmp"):
                raise Stop(f".git/{rel} has another name (a hard link); refused")


def check_clone(clone: Path) -> Git:
    """The clone is a plain repository on branch main with nothing that could make git show one thing and send
    another (replacement refs, grafts, a shallow or borrowed object store), run code (hooks, filters) or reach a
    network (lazy fetch of a partial clone)."""
    check_dot(clone)
    dot = clone / ".git"
    check_git_tree(dot)
    for name in ("info/grafts", "shallow", "objects/info/alternates", "objects/info/http-alternates",
                 "info/attributes", "config.worktree", "commondir", "lt_fwd_no_hooks"):
        if os.path.lexists(dot / name):
            raise Stop(f".git/{name} exists; refused")
    hooks = dot / "hooks"
    if os.path.lexists(hooks):  # the .cmd's own git push would run a pre-push hook
        active = [e.name for e in _entries(hooks) if not e.name.endswith(".sample")]
        if active:
            raise Stop(f".git/hooks holds active hooks {active[:3]}; refused")
    git = Git(clone)
    check_config(git)
    if git.out("symbolic-ref", "HEAD").strip() != BRANCH.encode():
        raise Stop("the clone is not on branch main")
    if git.out("for-each-ref", "refs/replace/").strip():
        raise Stop("the clone holds replacement refs; refused")
    return git


def parse_remote(path: Path) -> str | None:
    """`git ls-remote origin refs/heads/main` output: empty (no branch yet) or exactly one line for main. The file
    lies outside every git repository, with no link on its path (review 6: no file of a clone or a bare repository
    is ever opened, even to read)."""
    p = Path(os.path.abspath(path))
    check_chain(p)
    _outside_repos(p.parent, "--remote")
    text = read_regular(p).decode("ascii", errors="strict").replace("\r\n", "\n")
    if text.strip() == "":
        return None
    lines = text.strip("\n").split("\n")
    if len(lines) != 1:
        raise Stop("ls-remote output has more than one line")
    sha, sep, ref = lines[0].partition("\t")
    if sep != "\t" or ref != BRANCH or not SHA1_RE.fullmatch(sha):
        raise Stop("ls-remote output is not one line for refs/heads/main")
    return sha


# ---------------------------------------------------------------- state files and lock (inside .git, not tracked)

def _state(clone: Path, name: str) -> Path:
    return clone / ".git" / f"lt_fwd_backup_{name}"


def read_state(clone: Path, name: str) -> str | None:
    p = _state(clone, name)
    if not os.path.lexists(p):
        return None
    sha = read_regular(p).decode("ascii").strip()
    if not SHA1_RE.fullmatch(sha):
        raise Stop(f"state file {p.name} is not a commit id")
    return sha


def write_state(clone: Path, name: str, sha: str) -> None:
    """Through a new temporary file under a fresh name (review 5: the earlier fixed name could be a link to a file
    elsewhere, whose bytes an open for writing would replace)."""
    _write_new_then_replace(_state(clone, name), sha.encode() + b"\n", "state", sync=True)


def clear_state(clone: Path, name: str) -> None:
    p = _state(clone, name)
    if os.path.lexists(p):
        os.remove(p)


class Busy(Exception):
    pass


def _lock_fd(fd: int) -> None:
    if sys.platform == "win32":
        import msvcrt
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)  # byte 0; raises OSError if another handle holds it
    else:
        import fcntl
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


_LOCK_HELD_ERRNOS = frozenset({errno.EACCES, errno.EAGAIN, errno.EWOULDBLOCK, errno.EDEADLK})


class ToolLock:
    """An operating-system lock held while one command runs. Taking it is one atomic system call, and the system
    releases it when the handle closes or the process ends (code review 2 M12: nothing is ever taken over)."""

    def __init__(self, clone: Path) -> None:
        self.path = clone / ".git" / LOCK_NAME
        self.fd: int | None = None

    def __enter__(self) -> ToolLock:
        if os.path.lexists(self.path):
            st = os.lstat(self.path)
            if _is_link(st) or not stat.S_ISREG(st.st_mode):
                raise Stop(f".git/{LOCK_NAME} is not a plain file")
        fd = os.open(self.path, os.O_RDWR | os.O_CREAT | getattr(os, "O_BINARY", 0))
        try:
            _lock_fd(fd)
        except OSError as exc:
            os.close(fd)
            if exc.errno in _LOCK_HELD_ERRNOS:  # code review 3 N8: only "held by another" is Busy (exit 4)
                raise Busy from None
            raise Stop(f".git/{LOCK_NAME} cannot be locked ({exc})") from exc
        self.fd = fd
        return self

    def __exit__(self, *exc: object) -> None:
        if self.fd is not None:
            os.close(self.fd)  # closing the handle releases the lock
            self.fd = None


# ---------------------------------------------------------------- the run

def continuity(git: Git, clone: Path, remote: str | None, notes: list[str]) -> str | None:
    """Design §4.2-3: the remote tip R must be the last confirmed commit V, or a commit on the tool's chain with
    V <= R <= P, the pending commit (R = P: a push accepted but not confirmed; R < P: a run prepared again before
    an older planned push arrived). Then V <- R, and P is cleared only when R = P. Returns V.

    Code review 3 M13: when R = V, P is kept as it is. Only prepare replaces it, and only with a newly verified
    candidate (which descends from P, since the clone's history only grows). So a prepare that stops after this
    point leaves P in place, and the planned push of another run can still be confirmed or recovered.
    R = V cannot tell a push that never arrived from one that arrived and was then undone on the server (only a
    writer could do that, §4.2 limit)."""
    verified, pending = read_state(clone, "verified"), read_state(clone, "pending")
    if remote == verified:
        if remote is not None and not git.is_commit(remote):
            raise Stop("the confirmed commit is not in the clone")
        if pending is not None and pending != verified:
            notes.append("the last planned push has not reached the remote; it is planned again")
        return verified
    if pending is not None and remote is not None and _on_pending_chain(git, verified, remote, pending):
        # remote = P (a push accepted but not confirmed) or an earlier planned commit between V and P (a run
        # prepared again before an older planned push arrived); every commit in V..P was verified for P
        write_state(clone, "verified", remote)
        if remote == pending:
            clear_state(clone, "pending")
        notes.append("the last push had arrived; confirmed now")
        return remote
    if remote is None:
        raise Stop("the remote branch is gone although a push was confirmed before")
    raise Stop("the remote branch is not the last confirmed or planned commit (rewritten or moved)")


def _is_ancestor(git: Git, a: str, b: str) -> bool:
    return git.run("merge-base", "--is-ancestor", a, b, check=False).returncode == 0


def _on_pending_chain(git: Git, verified: str | None, remote: str, pending: str) -> bool:
    """remote is a commit of the clone with V <= remote <= P on the first-parent chain this tool builds."""
    return git.is_commit(pending) and git.is_commit(remote) and _is_ancestor(git, remote, pending) and (
        verified is None or _is_ancestor(git, verified, remote))


def worktree_state(git: Git, prof: Profile = LT1) -> tuple[set[str], set[str]]:
    """Untracked and staged-added evidence paths. Anything else (a change, a removal, a rename, another file)
    stops the run (design §4.2-3, review 5 M3)."""
    untracked, staged = set(), set()
    recs = git.out("status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames").split(b"\0")
    for rec in recs:
        if not rec:
            continue
        xy, path = rec[:2].decode(), rec[3:].decode("utf-8")
        if not prof.layout_re.fullmatch(path):
            raise Stop(f"the clone has an unexpected change: {xy} {path}")
        if xy == "??":
            untracked.add(path)
        elif xy == "A ":
            staged.add(path)
        else:
            raise Stop(f"the clone has an unexpected change: {xy} {path}")
    return untracked, staged


def _mkdirs(clone: Path, rel_dir: str) -> None:
    cur = clone
    for part in rel_dir.split("/"):
        cur = cur / part
        if os.path.lexists(cur):
            st = os.lstat(cur)
            if _is_link(st) or not stat.S_ISDIR(st.st_mode):
                raise Stop(f"{cur} is not a plain folder")
        else:
            os.mkdir(cur)


def place(clone: Path, rel: str, data: bytes) -> None:
    """Write a new file so that it appears at its path only when complete (review 5 M4): the bytes go to a
    temporary file in .git (same volume), then a hard link makes them visible; an existing path is never
    replaced or written through."""
    tmpdir = clone / ".git" / "lt_fwd_backup_tmp"
    _mkdirs(clone, ".git/lt_fwd_backup_tmp")
    tmp = tmpdir / f"{os.getpid()}_{hashlib.sha256(rel.encode()).hexdigest()[:16]}"
    with open(tmp, "xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    try:
        if "/" in rel:
            _mkdirs(clone, rel.rsplit("/", 1)[0])
        os.link(tmp, clone / rel)
    finally:
        os.remove(tmp)


# place() names its copies <pid>_<16 hex>; the form is kept loose (digits, underscore, lower-case letters or digits)
# so that copies of earlier tool versions are still cleaned, while no file a repository holds (HEAD, config,
# description, packed-refs, README.md, ...) matches
TMP_NAME_RE = re.compile(r"\d+_[0-9a-z]+")


def clean_tmp(clone: Path) -> None:
    tmpdir = clone / ".git" / "lt_fwd_backup_tmp"
    if os.path.lexists(tmpdir):
        st = os.lstat(tmpdir)
        if _is_link(st) or not stat.S_ISDIR(st.st_mode):
            raise Stop(".git/lt_fwd_backup_tmp is not a plain folder")
        # review 6: only this tool's own unfinished temporary copies (place: <pid>_<16 hex>, regular files), and
        # nothing at all if anything else is there (a repository or another clone placed in the folder)
        entries = _entries(tmpdir)
        for e in entries:
            est = os.lstat(e.path)
            if not TMP_NAME_RE.fullmatch(e.name) or _is_link(est) or not stat.S_ISREG(est.st_mode):
                raise Stop(f".git/lt_fwd_backup_tmp holds {e.name!r}, which this tool did not make; refused")
        for e in entries:
            os.remove(e.path)


def clear_stale_git_locks(clone: Path, log: list[str], now: float | None = None) -> None:
    """Code review 4 M14: remove a git lock file left by a git process that was killed mid-write. Called only while
    the tool lock is held, so no git of this tool is running; a git started by hand would hold its lock for
    seconds, not GIT_LOCK_STALE_S (and on Windows a lock file another process still has open cannot be removed:
    the removal fails and the run stops)."""
    dot = clone / ".git"
    now = time.time() if now is None else now
    for name in GIT_LOCKS:
        p = dot / name
        cur = dot
        for part in name.split("/")[:-1]:  # refs, refs/heads: plain folders, no link out of .git
            cur = cur / part
            if os.path.lexists(cur):
                st = os.lstat(cur)
                if _is_link(st) or not stat.S_ISDIR(st.st_mode):
                    raise Stop(f".git/{cur.relative_to(dot).as_posix()} is not a plain folder")
        if not os.path.lexists(p):
            continue
        st = os.lstat(p)
        if _is_link(st) or not stat.S_ISREG(st.st_mode):
            raise Stop(f".git/{name} is not a plain file; refused")
        age = now - st.st_mtime
        if age < GIT_LOCK_STALE_S:
            raise Stop(f".git/{name} is {max(age, 0):.0f} s old: another git may be running in the clone (the next "
                       f"run removes it once it is {GIT_LOCK_STALE_S} s old)")
        os.remove(p)
        log.append(f"removed .git/{name} left by an ended git ({age:.0f} s old)")


def _commit_headers(git: Git, sha: str) -> tuple[list[str], str]:
    raw = git.out("cat-file", "commit", sha).decode("utf-8")
    head, sep, message = raw.partition("\n\n")
    if not sep:
        raise Stop(f"commit {sha[:12]} has no message")
    parents: list[str] = []
    seen: dict[str, int] = {}
    for line in head.split("\n"):
        key, _, value = line.partition(" ")
        seen[key] = seen.get(key, 0) + 1
        if key == "parent":
            parents.append(value)
        elif key in ("author", "committer"):
            if not PERSON_RE.fullmatch(value):
                raise Stop(f"commit {sha[:12]} has another {key} than the evidence identity")
        elif key != "tree":
            raise Stop(f"commit {sha[:12]} has a {key} header; refused")
    if seen.get("tree") != 1 or seen.get("author") != 1 or seen.get("committer") != 1:
        raise Stop(f"commit {sha[:12]} headers are not tree/parent/author/committer")
    if not COMMIT_MESSAGE_RE.fullmatch(message):
        raise Stop(f"commit {sha[:12]} message is not the tool's")
    return parents, message


def _raw_diff(git: Git, *args: str) -> list[tuple[str, str, str, str]]:
    """(old mode, new mode, status, path) of every entry, read from NUL-separated raw output."""
    recs = git.out("diff-tree", "--no-commit-id", "--no-renames", "-r", "-z", "--raw", *args).split(b"\0")
    out = []
    it = iter(r for r in recs if r)
    for meta in it:
        fields = meta.decode().lstrip(":").split(" ")
        path = next(it).decode("utf-8")
        out.append((fields[0], fields[1], fields[4], path))
    return out


def verify(git: Git, verified: str | None, candidate: str, data_dir: Path, mirror: Path,
           selected: Mapping[str, bytes], prof: Profile = LT1) -> None:
    """Design §4.2-3: everything a push of `candidate` would send, checked before it is sent."""
    if verified is not None and not _is_ancestor(git, verified, candidate):
        raise Stop("the confirmed commit is not an ancestor of the commit to push")
    commits = git.out("rev-list", "--reverse", f"{verified}..{candidate}" if verified else candidate).split()
    added: set[str] = set()
    for i, raw in enumerate(commits):
        sha = raw.decode()
        parents, message = _commit_headers(git, sha)
        if not parents:
            if verified is not None or i != 0 or message != ROOT_MESSAGE:
                raise Stop(f"commit {sha[:12]} is a second root")
            entries = _raw_diff(git, "--root", sha)
            if sorted(p for *_, p in entries) != sorted(prof.root_files):
                raise Stop("the root commit does not hold exactly the two fixed files")
        elif len(parents) == 1:
            if message == ROOT_MESSAGE:
                raise Stop(f"commit {sha[:12]} has the root message")
            entries = _raw_diff(git, parents[0], sha)
            for _, _, _, path in entries:
                if not prof.layout_re.fullmatch(path):
                    raise Stop(f"commit {sha[:12]} adds {path}, not an evidence path")
            if not entries:
                raise Stop(f"commit {sha[:12]} adds nothing")
        else:
            raise Stop(f"commit {sha[:12]} is a merge")
        for old, new, status, path in entries:
            if status != "A" or old != "000000" or new != "100644":
                raise Stop(f"commit {sha[:12]}: {path} is {status} {old}->{new}; only adds of plain files")
            added.add(path)
    tree = git.tree(candidate)
    for path, (mode, typ, _) in tree.items():
        if mode != "100644" or typ != "blob":
            raise Stop(f"{path} is not a plain file in the commit to push")
    contents = git.blobs(obj for _, _, obj in tree.values())
    for path, (_, _, obj) in tree.items():
        data = contents[obj]
        if problem := check_layout_bytes(path, data, prof):
            raise Stop(f"{path} in the commit to push: {problem}")
        if path not in prof.root_files:
            try:
                src = read_source(source_of(path, data_dir, mirror, prof))
            except (OSError, Stop) as exc:
                raise Stop(f"{path}: the original cannot be read ({exc})") from exc
            if src != data:
                raise Stop(f"{path}: the backup and the original differ")
    for rel in prof.root_files:
        if rel not in tree:
            raise Stop(f"{rel} is missing from the commit to push")
    for rel in sorted(added - set(prof.root_files)):  # review M7: nothing new goes out that this run did not select
        if rel not in selected or contents[tree[rel][2]] != selected[rel]:
            raise Stop(f"{rel} is in a commit to push but not among the files selected now")
    for rel in selected:
        if rel not in tree:
            raise Stop(f"{rel} was selected but is not in the commit to push")


def check_root(git: Git, prof: Profile) -> None:
    """The clone's root files are this study's (its README names the study)."""
    tree = git.tree("HEAD")
    held = git.blobs(tree[rel][2] for rel in prof.root_files if rel in tree)
    for rel, data in prof.root_files.items():
        if rel not in tree or held[tree[rel][2]] != data:
            raise Stop(f"the clone's {rel} is not {prof.study_id}'s (another study's evidence clone?)")


def origin_url(git: Git) -> str | None:
    """The clone's origin URL, read from `git config --list` only; None without exactly one."""
    urls = []
    for entry in (e for e in git.out(*CONFIG_READ).decode("utf-8").split("\0") if e):
        key, _, value = entry.partition("\n")
        if key == "remote.origin.url":
            urls.append(value)
    return urls[0] if len(urls) == 1 else None


def origin_name(git: Git) -> str | None:
    """The repository name the clone's origin URL ends with (`git@host:owner/<name>.git`, `https://host/owner/<name>`,
    or a local path); None without exactly one origin URL."""
    url = origin_url(git)
    if url is None:
        return None
    name = re.split(r"[/\\:]", url.rstrip("/\\"))[-1]
    return name[:-4] if name.endswith(".git") else name


def check_origin(git: Git, prof: Profile) -> None:
    """Review 7: the clone is the study's own evidence repository by its origin URL, checked before anything is
    written, so init-root (whose clone is still empty, so has no root files to tell the study by) with the wrong
    --study, or left out, and a run with the wrong study on either clone, both stop. The message names only the
    expected repository, never the URL found (PR #97 review 8: a URL may carry a credential)."""
    if origin_name(git) != prof.repo:
        raise Stop(f"the clone's origin is not {prof.repo!r}: it is not {prof.study_id}'s evidence repository; "
                   "check --study and --clone")


def check_push_url(git: Git, push_url: str | None) -> None:
    """PR #97 review 8: the .cmd pushes to and reads the remote at its own %URL%, which the tool never sees unless it
    is passed as --push-url. Given, it must be exactly the clone's origin URL (checked by check_origin), so a wrong
    %URL% stops before the first push even while both evidence repositories are still empty. The message names no
    URL."""
    if push_url is not None and push_url != origin_url(git):
        raise Stop("--push-url is not the clone's origin URL; check URL in the .cmd and the clone")


def check_study(clone: Path, prof: Profile) -> Git:
    """Before the tool lock is made and before any cleanup or state change: the clone checks of check_clone, a
    commit on main (review 2: without one the study cannot be told, so nothing goes on), and root files that are
    this study's. Read only (git config --list, symbolic-ref, for-each-ref, rev-parse, ls-tree, cat-file), so a run
    with the other study's profile, or on the other study's clone, leaves that clone exactly as it was (no lock
    file, no removed git lock, no state file)."""
    git = check_clone(clone)
    check_origin(git, prof)
    if git.head() is None:
        raise Stop("the clone has no root commit; run init-root first")
    check_root(git, prof)
    return git


PLAN_NAME = "plan.txt"


def _git_dir_like(d: Path) -> bool:
    """A folder git would take as a repository folder (a bare repository or a .git folder)."""
    return os.path.isfile(d / "HEAD") and os.path.isdir(d / "objects") and os.path.isdir(d / "refs")


def _outside_repos(d: Path, what: str) -> None:
    """d and every folder above it hold no `.git` and are no repository folder."""
    for anc in (d, *d.parents):
        if os.path.lexists(anc / ".git") or _git_dir_like(anc):
            raise Stop(f"{what} is inside a git repository ({anc}); use a new folder outside every clone")


def run_plan_path(run_dir: Path) -> Path:
    """The plan file of this run (PR #97 redesign after review 4): the tool takes a run folder, not a file path, and
    creates <run folder>/plan.txt itself as a new file. The folder must exist, hold no link or junction on its path
    from the drive root, lie inside no git repository (no `.git` in it or above it, and neither it nor a folder
    above it a repository folder), and hold no plan.txt yet (a new folder per run, as the .cmd makes). So no file of
    any evidence clone, of either study, is ever opened or replaced for the plan, whatever path is given."""
    d = Path(os.path.abspath(run_dir))
    check_chain(d)
    if not stat.S_ISDIR(os.lstat(d).st_mode):
        raise Stop("--run-dir is not a folder")
    _outside_repos(d, "--run-dir")
    plan = d / PLAN_NAME
    if os.path.lexists(plan):
        raise Stop(f"--run-dir already holds {PLAN_NAME}; use a new folder for each run")
    return plan


def create_plan(plan: Path, text: str) -> None:
    """Create-new: the run's first plan (`stop`), so an existing file is never opened."""
    fd = os.open(plan, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o644)
    with os.fdopen(fd, "wb") as f:
        f.write(text.encode("ascii"))


def prepare(data_dir: Path, mirror: Path, clone: Path, remote_file: Path, out: Path,
            log: list[str], prof: Profile = LT1, push_url: str | None = None) -> int:
    check_dot(clone)
    check_push_url(check_study(clone, prof), push_url)
    with ToolLock(clone):
        git = check_clone(clone)
        check_origin(git, prof)
        check_push_url(git, push_url)
        clear_stale_git_locks(clone, log)
        if git.head() is None:
            raise Stop("the clone has no root commit; run init-root first")
        check_root(git, prof)
        remote = parse_remote(remote_file)
        verified = continuity(git, clone, remote, log)
        clean_tmp(clone)
        untracked, staged = worktree_state(git, prof)
        sel = select(data_dir, mirror, prof)
        head_tree = git.tree("HEAD")
        held = git.blobs(head_tree[rel][2] for rel in sel.files if rel in head_tree)
        to_add: list[str] = []
        for rel, data in sorted(sel.files.items()):
            if rel in head_tree:
                if held[head_tree[rel][2]] != data:
                    raise Stop(f"{rel}: the backup and the original differ")
                continue
            dst = clone / rel
            if os.path.lexists(dst):
                if read_regular(dst) != data:
                    raise Stop(f"{rel}: a file in the clone differs from the original")
            else:
                place(clone, rel, data)
            to_add.append(rel)
        leftover = (untracked | staged) - set(to_add)
        if leftover:
            raise Stop(f"the clone has evidence files that are no longer selected: {sorted(leftover)[:3]}")
        if to_add:  # review 5 M2: commit only when something is new
            # paths through stdin, not the command line (review N2: a long catch-up would pass its length limit)
            git.run("add", "--pathspec-from-file=-", "--pathspec-file-nul", stdin="\0".join(to_add).encode())
            cached = _raw_diff_cached(git)
            if sorted(cached) != sorted(to_add):
                raise Stop("the index does not hold exactly the new evidence files")
            n, k = len(to_add), len(sel.unpaired & set(to_add))
            message = f"lt-fwd-hash-backup: {n} file{'s' if n != 1 else ''}"
            if k:  # design §3.1: an intent whose marker has not been written yet is named as such
                message += f", {k} intent{'s' if k != 1 else ''} without a marker yet"
            git.run("commit", "-q", "--no-gpg-sign", "-m", message)
        candidate = git.head()
        assert candidate is not None
        verify(git, verified, candidate, data_dir, mirror, sel.files, prof)
        if remote == candidate:
            plan = "none"
            if read_state(clone, "pending") is not None:
                # candidate = R = V and the history only grows, so any P is V or behind it: nothing is waiting
                clear_state(clone, "pending")
        else:
            write_state(clone, "pending", candidate)  # replaces P only now, with a verified descendant of P
            plan = f"push {candidate}"
        write_plan(out, plan + "\n")
        log.append(f"selected {len(sel.files)} files, {len(to_add)} new, {len(sel.unpaired)} intents without a "
                   f"marker yet; plan: {plan}")
        log.extend(sel.problems)
        return 3 if sel.problems else 0


def _raw_diff_cached(git: Git) -> list[str]:
    recs = git.out("diff", "--cached", "--no-renames", "-z", "--raw", "HEAD").split(b"\0")
    out, it = [], iter(r for r in recs if r)
    for meta in it:
        fields = meta.decode().lstrip(":").split(" ")
        path = next(it).decode("utf-8")
        if fields[4] != "A" or fields[1] != "100644":
            raise Stop(f"the index changes {path} ({fields[4]} {fields[1]}); only adds of plain files")
        out.append(path)
    return out


def write_plan(out: Path, text: str) -> None:
    """Through a new file (review 3: create-new under a fresh name, so an existing file or a link left at the
    temporary path is never opened or truncated), then renamed over `out` (a rename replaces the directory entry,
    never the bytes of a file a link at `out` named)."""
    _write_new_then_replace(out, text.encode("ascii"), "plan")


def _write_new_then_replace(dest: Path, data: bytes, what: str, *, sync: bool = False) -> None:
    """Create-new a temporary file under a fresh random name next to dest, write, then rename it over dest. No
    existing file is ever opened for writing, so a link at any name never passes the bytes on."""
    for _ in range(8):
        tmp = dest.with_name(f"{dest.name}.{os.urandom(8).hex()}.tmp")
        try:
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o644)
        except FileExistsError:
            continue
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
                if sync:
                    f.flush()
                    os.fsync(f.fileno())
            os.replace(tmp, dest)
        except BaseException:
            if os.path.lexists(tmp):
                os.unlink(tmp)
            raise
        return
    raise Stop(f"cannot create a new temporary {what} file next to {dest}")


def confirm(clone: Path, remote_file: Path, sha: str, log: list[str], prof: Profile = LT1,
            push_url: str | None = None) -> int:
    if not SHA1_RE.fullmatch(sha):
        raise Stop("--sha is not a commit id")
    check_dot(clone)
    check_push_url(check_study(clone, prof), push_url)
    with ToolLock(clone):
        git = check_study(clone, prof)
        check_push_url(git, push_url)
        remote = parse_remote(remote_file)
        pending, verified = read_state(clone, "pending"), read_state(clone, "verified")
        if remote == sha and verified == sha and git.is_commit(sha):
            # code review 4 N11: another run (a prepare by hand) already recorded this push as arrived
            if pending == sha:
                clear_state(clone, "pending")
            log.append(f"already confirmed {sha}")
            return 0
        if remote != sha or pending is None or not _on_pending_chain(git, verified, sha, pending):
            raise Stop("the remote branch is not the pushed commit; nothing confirmed (the next run checks again)")
        write_state(clone, "verified", sha)
        if pending == sha:
            clear_state(clone, "pending")
        log.append(f"confirmed {sha}")
        return 0


def init_root(clone: Path, log: list[str], prof: Profile = LT1) -> int:
    check_dot(clone)
    # before the tool lock and the git-lock cleanup (reviews 2, 3): a clone that holds anything already, of either
    # study and even one that lost its main ref, is left exactly as it was
    git = check_clone(clone)
    check_origin(git, prof)
    if git.head() is not None:
        raise Stop("the clone already has commits")
    names = {e.name for e in _entries(clone)} - {".git"}
    if names:
        raise Stop(f"the clone is not empty: {sorted(names)}")
    if git.out("for-each-ref", "--format=%(refname)").strip():
        raise Stop("the clone has refs but no commit on main (a clone that lost its main ref?); refused")
    held = [n for n in ("pending", "verified") if os.path.lexists(_state(clone, n))]
    if held:
        raise Stop(f"the clone holds backup state {held}; refused")
    with ToolLock(clone):
        git = check_clone(clone)
        check_origin(git, prof)
        clear_stale_git_locks(clone, log)
        if git.head() is not None:
            raise Stop("the clone already has commits")
        names = {e.name for e in _entries(clone)} - {".git"}
        if names:
            raise Stop(f"the clone is not empty: {sorted(names)}")
        for rel, data in prof.root_files.items():
            place(clone, rel, data)
        git.run("add", "--", *prof.root_files)
        git.run("commit", "-q", "--no-gpg-sign", "-m", ROOT_MESSAGE.strip())
        log.append(f"root commit {git.head()}")
        return 0


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m moneylab.evidence.lt_fwd_hash_backup")
    ap.add_argument("--expect-module-root", type=Path,
                    help="stop unless this module is loaded from under this folder (the pinned tool checkout)")
    ap.add_argument("--study", choices=sorted(PROFILES), default=LT1.study_id,
                    help="the study whose evidence this clone holds (default LT-FWD-01)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_init = sub.add_parser("init-root")
    p_init.add_argument("--clone", type=Path, required=True)
    p_prep = sub.add_parser("prepare")
    for name in ("--data-dir", "--mirror", "--clone", "--remote", "--run-dir"):
        p_prep.add_argument(name, type=Path, required=True)
    p_conf = sub.add_parser("confirm")
    p_conf.add_argument("--clone", type=Path, required=True)
    p_conf.add_argument("--remote", type=Path, required=True)
    p_conf.add_argument("--sha", required=True)
    for p in (p_prep, p_conf):
        p.add_argument("--push-url", help="the URL the .cmd reads and pushes (its %%URL%%); must be the clone's origin")
    args = ap.parse_args(argv)
    prof = PROFILES[args.study]
    log: list[str] = [f"module {Path(__file__).resolve()}"]
    if prof is not LT1:  # LT-FWD-01's output stays as it was
        log.append(f"study {prof.study_id}")
    code = 2
    try:
        if args.expect_module_root is not None:
            root = Path(os.path.abspath(args.expect_module_root))
            if not Path(__file__).resolve().is_relative_to(root.resolve()):
                raise Stop(f"this module is not loaded from {root}")
        if args.cmd == "init-root":
            code = init_root(args.clone, log, prof)
        elif args.cmd == "prepare":
            plan = run_plan_path(args.run_dir)
            create_plan(plan, "stop\n")  # replaced only by a finished prepare: a stopped run plans no push
            code = prepare(args.data_dir, args.mirror, args.clone, args.remote, plan, log, prof, args.push_url)
        else:
            code = confirm(args.clone, args.remote, args.sha, log, prof, args.push_url)
    except Busy:
        log.append("another backup run holds the lock; skipped")
        code = 4
    except (Stop, OSError, UnicodeDecodeError) as exc:
        log.append(f"STOP: {exc}")
        code = 2
    for line in log:
        print(line)
    return code


if __name__ == "__main__":
    sys.exit(main())
