"""DASH-01: a private, local, read-only operations page for LT-FWD-01 (never deployed or published).

It reads the recorder's outputs (start record, run records, hash files and commit markers, order-book metadata,
candle pull records, the hash mirror) and writes one static HTML file under C:/mltmp. It imports no recorder
code, opens the outputs for reading only, and writes nothing but the page (a new temporary file in the page's
folder, then swapped into place, so a link at the page's path is replaced and never written through).

What it shows: per record date the snapshot, the pulls, the runs and the commit that commits them, the hash
check of every listed file, the mirror copies, per candidate the progress, risk, decision result and fill
status, and the trial days that count toward the readiness record (R). What it never shows: prices, weights,
equity, returns or any other performance value. The preregistration computes no performance during the trial
and reports it only in the interim reports (J0 + 90 / 180 / 270) and the final report; a page that showed it
every day would be the peeking the preregistration forbids. Every value taken from a file is shown only when it
is one of the recorder's codes for that field, a date, a commit id or a report name of the recorder's form;
anything else shows as "?".

The page is an operations view, not the readiness evidence: the readiness record cites the files and hashes
themselves. A readiness day (prereg condition 2) here is a record date with exactly one committed, not recovered
daily run, made by the cited implementation commit under the current start record, whose commit (a marker that
matches its name, place and schema, published on the record date, naming a hash file whose every listed file
still has its SHA-256) holds (a) a VALID 00:59 snapshot of that date, (b) a complete day pull and a complete hour
pull of that date among the run's inputs, (c) a decision and E0 fill record in every candidate and baseline cell
with G1 recorded, and (d) that hash file; with no other hash problem for the date, no differing mirror copy and
no hash file only the mirror holds. Readiness days count when they are consecutive calendar days ending at the
latest record date.

LT-FWD-02 (DDC-20) is shown below LT-FWD-01 with the same checks (its recorder keeps the same layout, marker
predicate and status codes): per record date the snapshot, pulls, runs, hash check and mirror ("not set" until
its own mirror exists), the DDC statuses, and per UTC date the request journal counts against the 40-request
budget. Its runs must be made by the commit its start record names; its readiness is not counted here.

    python -m moneylab.dash.lt_fwd_dash [--data-dir C:/MoneyLab/data] [--mirror C:/MoneyLab-mirror]
                                        [--code-commit <sha>] [--lt2-mirror DIR] [--out C:/mltmp/dash-01/index.html]
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

STUDY_ID = "LT-FWD-01"
SCHEMA = "moneylab.lt_fwd_01.recorder/1"
STUDY_DIRS = {"trial": "lt_fwd_01-trial", "study": "lt_fwd_01"}
CANDIDATES = ("A", "B")
CELLS = tuple(f"{c}/{e}" for c in ("A", "B", "B2", "B3", "VT") for e in ("E0", "E1", "E2"))
JUDGED = "E0"
DEFAULT_CODE = "44a765ececd0199b10e81629f6798f3b10e44ec3"  # the implementation commit R cites
OUT_ROOT = "c:/mltmp/"
UNSHOWN = "?"
# the recorder's codes per field (moneylab.backtest.lt_fwd at 44a765e; a test keeps them equal)
PROGRESS = frozenset({"ACTIVE", "STOPPED_RISK", "NOT_EVALUABLE", "TERMINAL"})
RISK = frozenset({"NONE", "RISK_STOP_PENDING", "LIQUIDATED", "UNLIQUIDATED", "EXIT_BAR_MISSING"})
RESULT = frozenset({"TARGET", "NOT_DECISION_DAY", "INPUT_MISSING", "EXIT_PLAN"})
FILL = frozenset({"FILLED", "SEARCHING", "NO_ORDER_DUE", "FILL_REFUSED", "VIRTUAL_EXIT", "SUBSTITUTED",
                  "SEARCH_ENDED"})
KINDS = frozenset({"daily", "risk_confirmation"})
PULL_STATUS = frozenset({"complete", "failed", "partial", "running"})
INTERVALS = frozenset({"day", "hour"})
LABELS = frozenset({"DRY_RUN", "STUDY", "NOT_EVIDENCE"})
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,6})?Z")
_HEX = re.compile(r"[0-9a-f]{7,40}")
_REPORT = re.compile(r"(interim_\d{3}|final)_\d{8}T\d{6,12}Z\.json")  # the recorder's report names
# candle_store names; the recorders also accept them without microseconds (lt_fwd_recorder._PULL_DIR,
# lt_fwd_02_recorder._PULL_DIR; PR #93 Codex review 3 MINOR 1)
_PULL_DIR = re.compile(r"(day|hour)_KRW-BTC_\d{8}T\d{6}(\d{6})?Z")
_SHA = re.compile(r"[0-9a-f]{64}")
_KINDS_BY_PREFIX = (("raw/upbit/lt_fwd_01_orderbook/", "snapshot file"), ("raw/upbit/lt_fwd_01_candles/", "candle file"),
                    ("raw/upbit/lt_fwd_02_orderbook/", "snapshot file"), ("raw/upbit/lt_fwd_02_candles/", "candle file"),
                    ("/records/", "record file"), ("/hashes/", "hash file"), ("/quality/", "quality file"),
                    ("/reports/", "report file"), ("/intents/", "publication intent"))
TMP_SUFFIX = ".tmp"  # storage.atomic.TMP_SUFFIX: an unpublished temp file of the atomic writer


@dataclass(frozen=True)
class Spec:
    """What differs between the studies the page shows. The checks are the same: LT-FWD-02's recorder keeps
    LT-FWD-01's file layout, marker predicate and status codes (lt_fwd_02_recorder._commits)."""
    study_id: str
    schema: str
    study_dirs: dict[str, str]
    candidates: tuple[str, ...]
    cells: tuple[str, ...]
    orderbook: str  # raw/upbit/<orderbook>/<date>/
    candles: str  # raw/upbit/<candles>/<pull dir>/
    readiness: bool  # whether trial days are counted toward a readiness record on this page
    check_every_run: bool  # every committed run of a date (risk confirmations too) must be by the cited commit


LT1 = Spec(STUDY_ID, SCHEMA, STUDY_DIRS, CANDIDATES, CELLS, "lt_fwd_01_orderbook", "lt_fwd_01_candles", True,
           False)
# LT-FWD-02 (prereg docs/research_lowturn_ddc20_preregistration.md): one candidate, DDC, and the baselines B2 and B3. Its
# readiness is not counted here (its own rule; the page only shows the checks).
LT2 = Spec("LT-FWD-02", "moneylab.lt_fwd_02.recorder/1", {"trial": "lt_fwd_02-trial", "study": "lt_fwd_02"},
           ("DDC",), tuple(f"{c}/{e}" for c in ("DDC", "B2", "B3") for e in ("E0", "E1", "E2")),
           "lt_fwd_02_orderbook", "lt_fwd_02_candles", False, True)
LT2_DAY_BUDGET = 40  # lt_fwd_02_recorder.DAY_BUDGET (prereg 9.1; a test keeps them equal)
LT2_REQUEST_KINDS = frozenset({"snapshot", "daily", "risk_refill", "other"})
_REQ = re.compile(r"req_(\d{8}T\d{12}Z)_([a-z_]+)\.json")


def _read_json(path: Path) -> Any:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _doc(path: Path) -> dict[str, Any] | None:
    try:
        doc = _read_json(path)
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def _sha256(path: Path) -> str | None:
    h = hashlib.sha256()
    try:
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
    except OSError:
        return None
    return h.hexdigest()


def _dirs(base: Path) -> list[Path]:
    return sorted(p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []


def _files(base: Path, pattern: str) -> list[Path]:
    return sorted(p for p in base.glob(pattern) if p.is_file()) if base.is_dir() else []


def _sub(doc: Any, key: str) -> dict[str, Any]:
    v = doc.get(key) if isinstance(doc, dict) else None
    return v if isinstance(v, dict) else {}


def _one(v: Any, allowed: frozenset[str]) -> str:
    """A value only when it is one of the field's codes."""
    return v if isinstance(v, str) and v in allowed else UNSHOWN


def _fmt(v: Any, pattern: re.Pattern[str], cut: int = 40) -> str:
    return v[:cut] if isinstance(v, str) and pattern.fullmatch(v) else UNSHOWN


def _parse_utc(v: Any) -> datetime | None:
    if not (isinstance(v, str) and _UTC.fullmatch(v)):
        return None
    try:
        return datetime.fromisoformat(v.replace("Z", "+00:00"))
    except ValueError:
        return None


@dataclass
class Commit:
    marker: str
    published: str  # the marker's publication date (YYYY-MM-DD), "" if unknown
    manifest: str  # data-relative path of the hash file it names, "" unless its SHA-256 matches
    files: dict[str, str]  # data-relative path -> listed SHA-256
    problems: list[str]  # anything wrong with the marker, its hash file, a listed file or a run pair
    valid: bool  # the marker matches the recorder's predicate and names its hash file with that SHA-256
    runs: list[tuple[str, str]]  # (end state, run) pairs that passed the pair checks


@dataclass
class Day:
    date: str
    snapshot: str = "missing"  # VALID / INVALID / missing
    pulls: list[str] = field(default_factory=list)
    runs: list[str] = field(default_factory=list)
    hash_files: int = 0
    listed: int = 0
    mismatches: list[str] = field(default_factory=list)
    mirror: str = "no mirror"  # ok / missing copy / differs / only in mirror / no hash files / no mirror
    counts: bool = False
    why_not: list[str] = field(default_factory=list)
    candidates: dict[str, dict[str, str]] = field(default_factory=dict)


def _ref(rel: str) -> str:
    """A file named in a problem message: its kind and a short hash of its path, never text from the data (a
    malformed name could carry a number); lt-fwd-status names the file itself."""
    kind = next((k for pre, k in _KINDS_BY_PREFIX if pre in rel), "file")
    return f"{kind} #{hashlib.sha256(rel.encode('utf-8')).hexdigest()[:8]}"


def _listed(man: Path) -> tuple[dict[str, str], list[str]]:
    """The (path -> SHA-256) entries of a hash file; malformed or repeated entries are problems."""
    listed = (_doc(man) or {}).get("files")
    if not isinstance(listed, list):
        return {}, [f"{_ref(man.as_posix())}: unreadable or no file list"]
    files: dict[str, str] = {}
    problems = []
    for item in listed:
        path, sha = (item.get("path"), item.get("sha256")) if isinstance(item, dict) else (None, None)
        if not (isinstance(path, str) and path and isinstance(sha, str) and _SHA.fullmatch(sha)):
            problems.append(f"{_ref(man.as_posix())}: a malformed entry")
        elif path in files:
            problems.append(f"{_ref(path)}: listed twice")
        else:
            files[path] = sha
    return files, problems


def _verify_listed(data: Path, files: dict[str, str]) -> list[str]:
    out = []
    for rel, want in files.items():
        got = _sha256(data / rel)
        if got is None:
            out.append(f"{_ref(rel)}: missing or unreadable")
        elif got != want:
            out.append(f"{_ref(rel)}: bytes differ")
    return out


def _confirmation_ok(data: Path, run: dict[str, Any], study_rel: str, spec: Spec) -> bool:
    """As lt_fwd_02_recorder._committed_runs for a risk confirmation: its check record (under quality/) still has
    the recorded SHA-256, and every input pull of that record still has its pull.json SHA-256 (check_hashes)."""
    chk = _sub(run, "check_file")
    rel, want = chk.get("file"), chk.get("sha256")
    if not (isinstance(rel, str) and rel.startswith(f"{study_rel}/quality/") and ".." not in rel.split("/")
            and isinstance(want, str) and _sha256(data / rel) == want):
        return False
    inputs = (_doc(data / rel) or {}).get("inputs")
    if not isinstance(inputs, list):
        return False
    for inp in inputs:
        name = inp.get("dir") if isinstance(inp, dict) else None
        sha = inp.get("pull_json_sha256") if isinstance(inp, dict) else None
        if not (isinstance(name, str) and _PULL_DIR.fullmatch(name) and isinstance(sha, str)
                and _sha256(data / "raw" / "upbit" / spec.candles / name / "pull.json") == sha):
            return False
    return True


def commits(data: Path, study: Path, start_sha: str | None, spec: Spec = LT1) -> list[Commit]:
    """Every commit marker of the study, checked as the recorder checks it (lt_fwd_recorder._commits and
    _committed_runs): the marker matches its name, place and schema; it names a hash file with that SHA-256; every
    file that hash file lists still has its SHA-256; each (end state, run) pair is listed there with its current
    bytes, the end state names the run, both belong to the same run of this study, and the run was made under the
    current start record."""
    out = []
    study_rel = study.relative_to(data).as_posix()
    for mk in _files(study / "hashes", "*/published_*.json"):
        rel = mk.relative_to(data).as_posix()
        doc = _doc(mk) or {}
        published = _parse_utc(doc.get("published_utc"))
        runs = doc.get("runs")
        problems: list[str] = []
        valid = True
        # lt_fwd_recorder._commits: an empty run list only for a quality-only marker, and no quality_only key
        # beside runs; a marker that fails commits nothing
        if doc.get("schema") != spec.schema or doc.get("study") != spec.study_id or published is None \
                or mk.name[len("published_"):][:15] != published.strftime("%Y%m%dT%H%M%S") \
                or mk.parent.name != published.strftime("%Y-%m-%d") or not isinstance(runs, list) \
                or (not runs and doc.get("quality_only") is not True) or (runs and "quality_only" in doc) \
                or not all(isinstance(r, list) and len(r) == 2 for r in runs):
            problems.append(f"{_ref(rel)}: does not match its name, place or schema")
            valid = False
            runs = []
        man_rel = str(doc.get("manifest", ""))
        files: dict[str, str] = {}
        want = doc.get("manifest_sha256")  # a missing sha must not match a missing file (None == None)
        if not man_rel.startswith(f"{study_rel}/hashes/") or not isinstance(want, str) \
                or _sha256(data / man_rel) != want:
            problems.append(f"{_ref(rel)}: its hash file is missing or differs")
            man_rel, valid = "", False
        else:
            files, bad = _listed(data / man_rel)
            problems += bad + _verify_listed(data, files)
        pairs = []
        for end_rel, run_rel in ((str(a), str(b)) for a, b in runs):
            if any(r not in files or _sha256(data / r) != files[r] for r in (end_rel, run_rel)):
                problems.append(f"{_ref(rel)}: a run it commits is not in its hash file or changed")
                continue
            end, run = _doc(data / end_rel) or {}, _doc(data / run_rel) or {}
            if end.get("run_file") != run_rel or end.get("run_sha256") != files[run_rel] \
                    or run.get("record_date") != end.get("record_date") or run.get("run_utc") != end.get("run_utc") \
                    or run.get("study") != spec.study_id or end.get("study") != spec.study_id \
                    or not all(_parse_utc(run.get(k)) for k in ("record_date", "run_utc")):  # real times only
                problems.append(f"{_ref(rel)}: an end state and run of it do not belong to the same run")
            elif start_sha is None or run.get("start_record_sha256") != start_sha:
                problems.append(f"{_ref(rel)}: a run of it was made under another start record")
            elif spec.check_every_run and run.get("kind") == "risk_confirmation" \
                    and not _confirmation_ok(data, run, study_rel, spec):
                problems.append(f"{_ref(rel)}: a risk confirmation of it has a missing or changed check record")
            else:
                pairs.append((end_rel, run_rel))
        out.append(Commit(rel, published.strftime("%Y-%m-%d") if published else "", man_rel if valid else "",
                          files, problems, valid, pairs))
    return out


def _mirror_check(data: Path, study: Path, d: str, day: Day, mirror: Path | None) -> None:
    if mirror is None:
        return
    local = {f.name: f for f in _files(study / "hashes" / d, "*.json")}
    copies = {f.name: f for f in _files(mirror / study.name / "hashes" / d, "*.json")}
    if set(copies) - set(local):
        day.mirror = "only in mirror"
        day.mismatches += [f"{_ref((study / 'hashes' / d / n).as_posix())}: only in the mirror (hashes/ lost or "
                           "rolled back?)" for n in sorted(set(copies) - set(local))]
        return
    status = "ok" if local else "no hash files"
    for name, f in local.items():
        if name not in copies:
            status = "missing copy"
        else:
            a, b = _sha256(copies[name]), _sha256(f)
            if a is None or b is None or a != b:  # two unreadable files are not a match (None == None)
                day.mirror = "differs"
                return
    day.mirror = status


def _is_tmp(p: Path) -> bool:
    return p.name.startswith(".") and p.name.endswith(TMP_SUFFIX)


def _journal_files(journal: Path) -> list[Path]:
    """The published journal copies: an unpublished temporary file of the atomic writer is neither checked nor
    counted (PR #80 Codex review 7 MINOR 2)."""
    return [m for m in _files(journal, "**/*") if not _is_tmp(m)]


def mirror_evidence(data: Path, study: Path, mirror: Path | None) -> list[str]:
    """As lt_fwd_recorder.journal_problems and intent_problems: journal copies whose study file is missing or
    has other bytes, and publication intents whose hash file the study folder lacks, holds with other bytes, or
    that cannot be read. Any of them means the study folder was restored or changed on its own."""
    if mirror is None:
        return []
    base = mirror / study.name
    study_rel = study.relative_to(data).as_posix()
    out = []
    journal = base / "journal"
    for m in _journal_files(journal):
        rel = f"{study_rel}/{m.relative_to(journal).as_posix()}"
        got = _sha256(data / rel)
        if got is None:
            out.append(f"{_ref(rel)}: in the mirror journal, not in the study folder")
        elif got != _sha256(m):
            out.append(f"{_ref(rel)}: differs from its mirror journal copy")
    for f in _files(base / "intents", "intent_*.json"):
        doc = _doc(f) or {}
        man = doc.get("manifest")
        want = doc.get("manifest_sha256")
        ok = isinstance(man, str) and man.startswith(f"{study_rel}/hashes/") and isinstance(want, str) \
            and _sha256(data / man) == want  # a missing sha must not match a missing file (None == None)
        if not ok:
            out.append(f"{_ref(f'{study.name}/intents/{f.name}')}: its hash file is missing from the study folder, "
                       "differs, or the intent is unreadable")
    return out


def _is_date(name: str) -> bool:
    if not _DATE.fullmatch(name):
        return False
    try:
        date.fromisoformat(name)
    except ValueError:
        return False
    return True


def _cell_ok(key: str, cell: dict[str, Any]) -> bool:
    """A decision and a fill record (E0 cells: `e0_fill`, E1 / E2 cells: `fill`) with the recorder's codes."""
    fill = "e0_fill" if key.endswith(f"/{JUDGED}") else "fill"
    return _one(_sub(cell, "decision").get("result"), RESULT) != UNSHOWN \
        and _one(_sub(cell, fill).get("status"), FILL) != UNSHOWN \
        and _one(_sub(cell, "status").get("progress"), PROGRESS) != UNSHOWN


def _ready(data: Path, d: str, run: dict[str, Any], commit: Commit, code_commit: str, spec: Spec = LT1
           ) -> list[str]:
    """Why a committed daily run does not meet condition 2 (empty = it does)."""
    why = []
    if commit.problems:
        why.append("its commit has problems")
    if commit.published != d:
        why.append("published after the record date")
    if not code_commit or run.get("code_commit") != code_commit:  # an unknown cited commit matches nothing
        why.append("not made by the cited commit")
    if run.get("recovered") is not False:
        why.append("recovered")
    snap = _sub(run, "orderbook_snapshot")
    snap_rel = str(snap.get("file", ""))
    meta = _doc(data / snap_rel) if snap_rel else None
    if not (snap.get("status") == "VALID" and snap_rel.startswith(f"raw/upbit/{spec.orderbook}/{d}/")
            and meta is not None and meta.get("valid") is True and snap_rel in commit.files):
        why.append("no valid 00:59 snapshot of the date in its commit")
    stamp = f"_{d.replace('-', '')}T"
    have = set()
    for inp in run.get("inputs") or []:
        name = inp.get("dir") if isinstance(inp, dict) else None
        if not (isinstance(name, str) and _PULL_DIR.fullmatch(name) and stamp in name):
            continue
        rel = f"raw/upbit/{spec.candles}/{name}/pull.json"
        pull = _doc(data / rel) or {}
        interval = name.split("_", 1)[0]
        # the interval agrees in the input, the stored pull and its folder name (lt_fwd_recorder.pull_data)
        if pull.get("status") == "complete" and pull.get("market") == "KRW-BTC" \
                and pull.get("interval") == inp.get("interval") == interval \
                and isinstance(commit.files.get(rel), str) \
                and commit.files.get(rel) == inp.get("pull_json_sha256") == _sha256(data / rel):  # no None match
            have.add(interval)
    why += [f"no complete {i} pull of the date among its inputs" for i in ("day", "hour") if i not in have]
    cells = _sub(run, "cells")
    if bad := [c for c in spec.cells if not _cell_ok(c, _sub(cells, c))]:
        why.append(f"cells missing or without decision / fill records: {', '.join(bad)}")
    if not all(_sub(_sub(run, "g1"), c).get("recorded") is True for c in spec.candidates):
        why.append("G1 not recorded for both candidates" if len(spec.candidates) == 2 else "G1 not recorded")
    return why


def collect(data: Path, mode: str, mirror: Path | None, code_commit: str | None, spec: Spec = LT1
            ) -> dict[str, Any]:
    """code_commit: the implementation commit runs must be made by; None (LT-FWD-02) = the start record's."""
    raw, study = data / "raw", data / "processed" / spec.study_dirs[mode]
    out: dict[str, Any] = {"mode": mode, "study_dir": str(study), "start": None, "days": [], "reports": [],
                           "journal": None, "intents": None, "commit_problems": [], "start_problem": None,
                           "mirror_problems": []}
    start = _doc(study / "start.json")
    if start is None:
        # not started, unless the study folder or the mirror already holds evidence: then the start record was
        # lost or damaged, and every check still runs (no run can count without it)
        evidence = (study / "start.json").exists() or any(
            _dirs(p) or _files(p, "*") for p in (study / "records", study / "hashes", study / "quality",
                                                 study / "reports")) \
            or (mirror is not None and (mirror / study.name).is_dir())
        if not evidence:
            return out
        out["start_problem"] = "the start record is missing or unreadable, but study evidence exists"
        start_sha = None
    else:
        out["start"] = {"label": _one(start.get("label"), LABELS), "r_day": _fmt(start.get("r_day"), _UTC, 10),
                        "j0": _fmt(start.get("j0"), _UTC, 10),
                        "code_commit": _fmt(start.get("code_commit"), _HEX, 12)}
        start_sha = _sha256(study / "start.json")
    if code_commit is None:  # a full commit id from the start record, else nothing matches
        sc = (start or {}).get("code_commit")
        code_commit = sc if isinstance(sc, str) and re.fullmatch(r"[0-9a-f]{40}", sc) else ""
    out["code_commit"] = code_commit
    cs = commits(data, study, start_sha, spec)
    out["commit_problems"] = [p for c in cs for p in c.problems]
    out["mirror_problems"] = mirror_evidence(data, study, mirror)
    committed = {run_rel: c for c in cs for _end, run_rel in c.runs}
    good_manifests = {c.manifest for c in cs if c.valid}
    mirror_dates = {p.name for p in _dirs(mirror / study.name / "hashes")} if mirror is not None else set()
    dates = sorted(n for n in ({p.name for p in _dirs(study / "records")} | {p.name for p in _dirs(study / "hashes")}
                               | mirror_dates) if _is_date(n))
    for d in dates:
        day = Day(d)
        metas = _files(raw / "upbit" / spec.orderbook / d, "*.json")
        day.snapshot = "VALID" if any((_doc(m) or {}).get("valid") is True for m in metas) else \
            ("INVALID" if metas else "missing")
        for p in _dirs(raw / "upbit" / spec.candles):
            if f"_{d.replace('-', '')}T" in p.name:
                status = (_doc(p / "pull.json") or {}).get("status")
                day.pulls.append(f"{_one(p.name.split('_', 1)[0], INTERVALS)}:{_one(status, PULL_STATUS)}")
        daily: list[tuple[dict[str, Any], Commit]] = []
        other_code = False  # a committed run of any kind not made by the cited commit (spec.check_every_run)
        for rf in _files(study / "records" / d, "run_*.json"):
            rel = rf.relative_to(data).as_posix()
            run = _doc(rf) or {}
            c = committed.get(rel)
            if c is not None and (not code_commit or run.get("code_commit") != code_commit):
                other_code = True
            kind = run.get("kind", "daily")
            day.runs.append(f"{_one(kind, KINDS)} {_fmt(run.get('code_commit'), _HEX, 8)}"
                            f"{' recovered' if run.get('recovered') else ''}"
                            + (f" (committed {c.published or UNSHOWN})" if c else " (not committed)"))
            if c is not None and kind == "daily" and run.get("record_date") == f"{d}T00:00:00Z":
                daily.append((run, c))
        manifests = _files(study / "hashes" / d, "daily_hashes_*.json")
        day.hash_files = len(manifests)
        for man in manifests:
            man_rel = man.relative_to(data).as_posix()
            if man_rel not in good_manifests:
                day.mismatches.append(f"{_ref(man_rel)}: no valid commit marker names it with these bytes")
            files, bad = _listed(man)
            day.listed += len(files)
            day.mismatches += bad + _verify_listed(data, files)
        _mirror_check(data, study, d, day, mirror)
        if len(daily) == 1:
            run, c = daily[0]
            for cand in spec.candidates:
                cell = _sub(_sub(run, "cells"), f"{cand}/{JUDGED}")
                day.candidates[cand] = {"progress": _one(_sub(cell, "status").get("progress"), PROGRESS),
                                        "risk": _one(_sub(cell, "status").get("risk"), RISK),
                                        "decision": _one(_sub(cell, "decision").get("result"), RESULT),
                                        "fill": _one(_sub(cell, "e0_fill").get("status"), FILL)}
            day.why_not = _ready(data, d, run, c, code_commit, spec)
        else:
            day.why_not = ["no committed daily run" if not daily else "more than one committed daily run"]
        if spec.check_every_run and other_code and "not made by the cited commit" not in day.why_not:
            day.why_not.append("a committed run not made by the cited commit")
        if day.mismatches:
            day.why_not.append("hash problems")
        if day.hash_files == 0:
            day.why_not.append("no hash file")
        if day.mirror in ("differs", "only in mirror"):
            day.why_not.append(f"mirror: {day.mirror}")
        elif mode == "study" and day.mirror in ("missing copy", "no mirror"):
            # the recorder requires the hash mirror in study mode (D22); a study row must not read "ok" without it
            day.why_not.append(f"mirror: {day.mirror} (required in study mode)")
        if out["mirror_problems"]:
            day.why_not.append("mirror journal or publication intent problems")
        if out["start_problem"]:
            day.why_not.append("no start record")
        day.counts = spec.readiness and mode == "trial" and not day.why_not
        out["days"].append(day)
    out["reports"] = [p.name if _REPORT.fullmatch(p.name) else "(unexpected file name)"
                      for p in _files(study / "reports", "*")]
    if mirror is not None:
        base = mirror / study.name
        out["journal"] = len(_journal_files(base / "journal"))
        out["intents"] = len(_files(base / "intents", "*.json"))
    return out


_RES = re.compile(r"res_(\d{8}T\d{12}Z)_([a-z_]+)\.json")


LT2_REQUEST_DAYS = 14  # the request table's window (the page says so)


def lt2_requests(data: Path, last: int = LT2_REQUEST_DAYS) -> list[dict[str, Any]]:
    """The LT-FWD-02 request journal per UTC date (trial and study share it, prereg 9.1): the requests recorded
    before they were sent, by kind; responses that were not HTTP 200, were rate limited, failed or cannot be read;
    and requests with no response record. Counts only: no response body or value is read. Files in folders below
    a date count too, as the recorder's budget counts them (lt_fwd_02_recorder._files walks the date folder; PR #93
    Codex review 3 MINOR 2); a request is answered only by the response in its own folder, as the recorder looks
    for it."""
    out = []
    for p in [p for p in _dirs(data / "raw" / "upbit" / "lt_fwd_02_requests") if _is_date(p.name)][-last:]:
        kinds: dict[str, int] = {}
        sent = set()
        malformed = 0  # req_ / res_ files whose name is not the recorder's (the recorder stops on them)
        for f in _files(p, "**/req_*.json"):
            m = _REQ.fullmatch(f.name)
            kind = m.group(2) if m and m.group(2) in LT2_REQUEST_KINDS else UNSHOWN
            kinds[kind] = kinds.get(kind, 0) + 1
            if m:
                sent.add((f.parent.relative_to(p).as_posix(), *m.groups()))  # a response sits beside its request
            else:
                malformed += 1
        answered, not_ok, odd_res = set(), 0, 0
        for f in _files(p, "**/res_*.json"):
            if m := _RES.fullmatch(f.name):
                answered.add((f.parent.relative_to(p).as_posix(), *m.groups()))
            else:
                odd_res += 1
            doc = _doc(f) or {}
            if doc.get("status_code") != 200 or doc.get("rate_limited") or doc.get("transport_error"):
                not_ok += 1
        # a request whose name cannot be matched to a response counts as unanswered (conservative)
        out.append({"date": p.name, "kinds": kinds, "total": sum(kinds.values()), "not_ok": not_ok,
                    "unanswered": len(sent - answered) + malformed, "malformed": malformed + odd_res})
    return out


def readiness_streak(days: list[Day]) -> int:
    """Readiness days on consecutive calendar dates ending at the latest record date (condition 2 needs 3)."""
    n, nxt = 0, None
    for day in reversed(days):
        cur = date.fromisoformat(day.date)
        if not day.counts or (nxt is not None and cur != nxt - timedelta(days=1)):
            break
        n, nxt = n + 1, cur
    return n


def _e(x: Any) -> str:
    return html.escape(str(x), quote=True)


def _count(n: Any, one: str, many: str) -> str:
    return f"{_e(n)} {one if n == 1 else many}"


def _day_verdict(mode: str, d: Day) -> str:
    """Trial: whether the date counts toward the readiness record. Study (PR #80 Codex review 7 MINOR 1): readiness
    does not apply, so the column shows the same checks as "ok" or the problems found."""
    reasons = f": {_e('; '.join(d.why_not))}" if d.why_not else ""
    if mode == "trial":
        return "yes" if d.counts else "no" + reasons
    return "ok" if not d.why_not else "problems" + reasons


def render(summaries: list[dict[str, Any]], *, now: datetime, code_commit: str,
           lt2: list[dict[str, Any]] | None = None, lt2_reqs: list[dict[str, Any]] | None = None) -> str:
    parts = ["<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>LT-FWD-01 ops (private)</title>",
             "<style>body{font-family:system-ui,sans-serif;margin:24px;color:#1f2328}table{border-collapse:collapse;"
             "margin:8px 0 20px}td,th{border:1px solid #d0d7de;padding:4px 8px;font-size:13px;text-align:left}"
             "th{background:#f6f8fa}.ok{color:#1a7f37}.bad{color:#cf222e;font-weight:600}.muted{color:#57606a}"
             "</style></head><body>",
             "<h1>LT-FWD-01 operations (private, local, read-only)</h1>",
             f"<p class='muted'>Generated {_e(now.strftime('%Y-%m-%d %H:%M UTC'))}. Cited implementation commit "
             f"{_e(code_commit[:12])}. No performance values are shown (preregistration: none during the trial; "
             "interim and final reports only). An operations view: the readiness record cites the files and "
             "hashes themselves.</p>"]
    for s in summaries:
        parts += _study_html(s, code_commit, LT1)
    if lt2 is not None:
        parts.append("<h1>LT-FWD-02 operations (private, local, read-only)</h1>"
                     "<p class='muted'>The same checks as above; runs must be made by the commit their start record "
                     "names. Readiness is not counted on this page. No performance values are shown.</p>")
        for s in lt2:
            parts += _study_html(s, s.get("code_commit") or "", LT2)
        parts += _requests_html(lt2_reqs or [])
    parts.append("</body></html>")
    return "\n".join(parts)


def _study_html(s: dict[str, Any], code_commit: str, spec: Spec) -> list[str]:
    title = s["mode"] if spec is LT1 else f"{spec.study_id} {s['mode']}"
    parts = [f"<h2>{_e(title)}</h2>"]
    if s.get("start_problem"):
        parts.append(f"<p class='bad'>{_e(s['start_problem'])} ({_e(s['study_dir'])}). The checks below still "
                     "ran; no day counts.</p>")
    elif s["start"] is None:
        parts.append(f"<p class='muted'>No start record in {_e(s['study_dir'])}.</p>")
        return parts
    else:
        st = s["start"]
        parts.append(f"<p>{_e(st['label'])}: R {_e(st['r_day'])}, J0 {_e(st['j0'])}, start code "
                     f"{_e(st['code_commit'])}</p>")
    trial_counts = s["mode"] == "trial" and spec.readiness
    if trial_counts:
        streak = readiness_streak(s["days"])
        parts.append(f"<p class='{'ok' if streak >= 3 else 'muted'}'>Readiness days on {_e(code_commit[:12])} "
                     f"in a row: <b>{streak} of 3</b></p>")
    if s["journal"] is not None:
        intents = _count(s["intents"], "publication intent", "publication intents")
        parts.append(f"<p class='muted'>Mirror: {intents}, {_count(s['journal'], 'journal copy', 'journal copies')}"
                     "</p>")
    elif spec is not LT1:
        parts.append("<p class='muted'>Hash mirror: not set (required before the study starts).</p>")
    if s.get("mirror_problems"):
        parts.append("<p class='bad'>Mirror journal / intent problems: "
                     + "<br>".join(_e(p) for p in s["mirror_problems"][:10]) + "</p>")
    if s["commit_problems"]:
        parts.append("<p class='bad'>Commit problems: " + "<br>".join(_e(p) for p in s["commit_problems"][:10])
                     + "</p>")
    parts.append("<table><tr><th>date</th><th>snapshot</th><th>pulls</th><th>runs</th><th>hash files</th>"
                 "<th>files checked</th><th>problems</th><th>mirror</th>"
                 f"<th>{'counts' if trial_counts else 'checks'}</th></tr>")
    for d in s["days"]:
        runs = "<br>".join(_e(r) for r in d.runs) or "—"
        bad = "<br>".join(_e(m) for m in d.mismatches[:10]) or "0"
        counts = _day_verdict(s["mode"] if spec.readiness else "study", d)
        mirror = "not set" if spec is not LT1 and d.mirror == "no mirror" else d.mirror
        mcls = "ok" if d.mirror == "ok" else "muted" if d.mirror in ("no mirror", "missing copy") else "bad"
        parts.append(
            f"<tr><td>{_e(d.date)}</td><td class='{'ok' if d.snapshot == 'VALID' else 'bad'}'>{_e(d.snapshot)}</td>"
            f"<td>{_e(', '.join(d.pulls) or '—')}</td><td>{runs}</td><td>{d.hash_files}</td><td>{d.listed}</td>"
            f"<td class='{'bad' if d.mismatches else 'ok'}'>{bad}</td><td class='{mcls}'>{_e(mirror)}</td>"
            f"<td>{counts}</td></tr>")
    parts.append("</table><h3>Candidates (committed daily run, judged scenario E0, statuses only)</h3><table>"
                 "<tr><th>date</th>" + "".join(f"<th>{c} progress</th><th>{c} risk</th><th>{c} decision</th>"
                                               f"<th>{c} fill</th>" for c in spec.candidates) + "</tr>")
    for d in s["days"]:
        row = f"<tr><td>{_e(d.date)}</td>"
        for c in spec.candidates:
            v = d.candidates.get(c, {})
            row += "".join(f"<td>{_e(v.get(k, '—'))}</td>" for k in ("progress", "risk", "decision", "fill"))
        parts.append(row + "</tr>")
    parts.append("</table>")
    parts.append("<h3>Reports</h3><p>" + (", ".join(_e(r) for r in s["reports"]) or
                                          "<span class='muted'>none yet (first interim report at J0 + 90)"
                                          "</span>") + "</p>")
    return parts


def _requests_html(reqs: list[dict[str, Any]]) -> list[str]:
    parts = [f"<h2>LT-FWD-02 requests (UTC day, budget {LT2_DAY_BUDGET}; trial and study share it)</h2>",
             f"<p class='muted'>The latest {LT2_REQUEST_DAYS} UTC dates with request records; older dates are not "
             "shown.</p>"]
    if not reqs:
        return parts + ["<p class='muted'>No request records.</p>"]
    parts.append("<table data-rows='requests'><tr><th>UTC date</th><th>requests</th><th>by kind</th><th>not ok responses</th>"
                 "<th>no response record</th><th>unexpected file names</th></tr>")
    for r in reqs:
        kinds = ", ".join(f"{_e(k)} {_e(n)}" for k, n in sorted(r["kinds"].items())) or "—"
        over = r["total"] > LT2_DAY_BUDGET
        parts.append(f"<tr><td>{_e(r['date'])}</td><td class='{'bad' if over else 'ok'}'>{_e(r['total'])} of "
                     f"{LT2_DAY_BUDGET}</td><td>{kinds}</td><td class='{'bad' if r['not_ok'] else 'ok'}'>"
                     f"{_e(r['not_ok'])}</td><td class='{'bad' if r['unanswered'] else 'ok'}'>{_e(r['unanswered'])}"
                     f"</td><td class='{'bad' if r['malformed'] else 'ok'}'>{_e(r['malformed'])}</td></tr>")
    return parts + ["</table>"]


def _norm(p: str | Path) -> str:
    return os.path.realpath(p).replace("\\", "/").lower().rstrip("/") + "/"


def _out_ok(out: Path, data: Path, mirror: Path | None) -> bool:
    """The page goes under C:/mltmp, never into the data folder or the mirror, and never through a link at its
    own path or in any folder above it."""
    if os.path.islink(out) or (os.path.lexists(out) and not os.path.isfile(out)):
        return False
    # nor through a linked folder on the way (a symlink or a Windows junction in any parent, PR #93 review 2)
    if any(os.path.islink(a) or os.path.isjunction(a) for a in (out.parent, *out.parent.parents)):
        return False
    o = _norm(out.parent)
    return o.startswith(OUT_ROOT) and not o.startswith(_norm(data)) \
        and (mirror is None or not o.startswith(_norm(mirror)))


def write_page(out: Path, text: str) -> None:
    """A new file in the page's folder, then swapped into place: an existing hard link or link at the page's path
    is replaced, never written through. A failed write leaves no temporary file."""
    tmp = out.with_name(f".{out.name}.{os.getpid()}.tmp")
    fh = open(tmp, "x", encoding="utf-8")  # an existing file of that name is an error and is never touched
    try:
        with fh:
            fh.write(text)
        os.replace(tmp, out)
    except BaseException:
        if os.path.lexists(tmp):  # only the file this call created
            os.remove(tmp)
        raise


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m moneylab.dash.lt_fwd_dash", description=__doc__.splitlines()[0])
    p.add_argument("--data-dir", type=Path, default=Path(os.environ.get("MONEYLAB_DATA_DIR", "C:/MoneyLab/data")))
    p.add_argument("--mirror", type=Path, default=Path(os.environ.get("MONEYLAB_LT_FWD_HASH_MIRROR",
                                                                      "C:/MoneyLab-mirror")))
    p.add_argument("--code-commit", default=DEFAULT_CODE)
    lt2_env = os.environ.get("MONEYLAB_LT_FWD2_HASH_MIRROR")
    p.add_argument("--lt2-mirror", type=Path, default=Path(lt2_env) if lt2_env else None,
                   help="the LT-FWD-02 hash mirror (default: $MONEYLAB_LT_FWD2_HASH_MIRROR; none = not set)")
    p.add_argument("--out", type=Path, default=Path("C:/mltmp/dash-01/index.html"))
    args = p.parse_args(argv)
    if not _out_ok(args.out, args.data_dir, args.mirror) or (
            args.lt2_mirror is not None and not _out_ok(args.out, args.data_dir, args.lt2_mirror)):
        print(f"refused: the page is written only under {OUT_ROOT}, never into the data folder or the mirror, "
              "and never through a link")
        return 1
    mirror = args.mirror if args.mirror.is_dir() else None
    summaries = [collect(args.data_dir, m, mirror, args.code_commit) for m in ("trial", "study")]
    lt2_mirror = args.lt2_mirror if args.lt2_mirror is not None and args.lt2_mirror.is_dir() else None
    lt2 = [collect(args.data_dir, m, lt2_mirror, None, LT2) for m in ("trial", "study")]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_page(args.out, render(summaries, now=datetime.now(UTC), code_commit=args.code_commit, lt2=lt2,
                                lt2_reqs=lt2_requests(args.data_dir)))
    print(f"wrote {args.out}; trial readiness days in a row: {readiness_streak(summaries[0]['days'])} of 3")
    return 0


if __name__ == "__main__":
    sys.exit(main())
