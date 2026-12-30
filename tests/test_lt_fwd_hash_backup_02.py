"""Offline tests of the study profiles of the hash-only backup (moneylab.evidence.lt_fwd_hash_backup --study).

LT-FWD-01 (the default) must behave and print exactly as before; LT-FWD-02 uses the same checks on its own study
folders, schema and README. The remote is a local bare repository in tmp_path (no network). The evidence files are
synthetic, in the recorders' format (lt_fwd_recorder / lt_fwd_02_recorder: json sort_keys, indent=1; stamps
%Y%m%dT%H%M%S%fZ; the same keys for markers, hash files and intents).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from types import ModuleType

import pytest

from moneylab.evidence import lt_fwd_hash_backup as hb
from moneylab.providers.upbit import lt_fwd_02_recorder as rec2
from moneylab.providers.upbit import lt_fwd_recorder as rec1

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git CLI not available")

SHA_A = "a" * 64

# The values of the tool before profiles existed (main bdaf29c), written out so a change to LT-FWD-01 shows here.
OLD_README = (b"# moneylab-lt-fwd-evidence\n\n"
              b"LT-FWD-01 commit markers, the hash files they name, and publication intents, copied unchanged by\n"
              b"moneylab.evidence.lt_fwd_hash_backup. Add-only: no file is ever changed or removed.\n")
OLD_LAYOUT = (r"(lt_fwd_01\-trial|lt_fwd_01)/(?:hashes/(\d{4}-\d{2}-\d{2})/((?:published|daily_hashes)_\d{8}T\d{12}Z"
              r"\.json)|intents/(intent_\d{8}T\d{12}Z\.json))")
OLD_MANIFEST = r"processed/(lt_fwd_01\-trial|lt_fwd_01)/hashes/(\d{4}-\d{2}-\d{2})/(daily_hashes_\d{8}T\d{12}Z\.json)"
# _lt1_run below, run with the module at main bdaf29c (before this change): the evidence tree pushed, what each run
# prints (module path as <module>, commit ids as <sha>), the exit codes and the commit messages
GOLDEN_TREE = "43b5c2eb959d509b619e7b1c2549dcd1521c582a"
M = "module <module>"
GOLDEN_OUT = [[M, "root commit <sha>"],
              [M, "selected 9 files, 9 new, 0 intents without a marker yet; plan: push <sha>", M, "confirmed <sha>"],
              [M, "selected 9 files, 0 new, 0 intents without a marker yet; plan: none"],
              [M, "selected 12 files, 3 new, 0 intents without a marker yet; plan: push <sha>",
               "lt_fwd_01-trial/hashes/2026-12-28/published_20261228T011013654321Z.json: Expecting property name "
               "enclosed in double quotes: line 1 column 2 (char 1); skipped",
               M, "confirmed <sha>"],
              [M, "another backup run holds the lock; skipped"],
              [M, "STOP: ls-remote output is not one line for refs/heads/main"]]
GOLDEN_CODES = [0, 0, 0, 3, 4, 2]
GOLDEN_MESSAGES = ["lt-fwd-hash-backup: 3 files", "lt-fwd-hash-backup: 9 files", "lt-fwd-hash-backup: root"]


def _bytes(doc: dict) -> bytes:
    return (json.dumps(doc, sort_keys=True, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def _put(path: Path, data: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def _git(cwd: Path | None, *args: str) -> subprocess.CompletedProcess[bytes]:
    cmd = ["git", *(["-C", str(cwd)] if cwd else []), *args]
    return subprocess.run(cmd, capture_output=True, env=hb.git_env(), check=True)


class Env:
    """A data folder, a mirror, a bare "remote" and its clone, for one study."""

    def __init__(self, tmp: Path, mod: ModuleType = hb, study: str | None = None) -> None:
        self.mod, self.study = mod, study
        self.data, self.mirror = tmp / "data", tmp / "mirror"
        # the bare "remote" is named as the study's evidence repository (check_origin); study "" is LT-FWD-01
        self.bare = tmp / f"{hb.PROFILES[study or 'LT-FWD-01'].repo}.git"
        self.clone = tmp / "clone"
        self.remote_file, self.plan = tmp / "remote.txt", tmp / "plan.txt"
        tmp.mkdir(parents=True, exist_ok=True)
        self.data.mkdir()
        self.mirror.mkdir()
        _git(None, "init", "-q", "--bare", str(self.bare))
        _git(None, "-C", str(self.bare), "symbolic-ref", "HEAD", "refs/heads/main")
        _git(None, "clone", "-q", str(self.bare), str(self.clone))
        _git(self.clone, "symbolic-ref", "HEAD", "refs/heads/main")

    def main(self, *args: str, study: str | None = None) -> int:
        """study None: this Env's study; "": no --study option (the default)."""
        s = self.study if study is None else study
        return self.mod.main([*(["--study", s] if s else []), *args])

    def confirm(self, sha: str, study: str | None = None) -> int:
        self.ls_remote()
        return self.main("confirm", "--clone", str(self.clone), "--remote", str(self.remote_file), "--sha", sha,
                         study=study)

    def day(self, schema: str, study_id: str, folder: str, mode: str, day: str, hhmmss: str = "011012",
            raw: str = "lt_fwd_01_orderbook") -> None:
        compact = day.replace("-", "")
        stamp = f"{compact}T{hhmmss}123456Z"
        runs = [[f"processed/{folder}/records/{day}/end_state_{stamp}.json",
                 f"processed/{folder}/records/{day}/run_{stamp}.json"]]
        hdoc = {"schema": schema, "study": study_id, "mode": mode, "date": f"{day}T00:00:00Z",
                "created_utc": f"{day}T{hhmmss[:2]}:{hhmmss[2:4]}:{hhmmss[4:]}Z",
                "files": [{"path": f"raw/upbit/{raw}/{day}/{stamp}.json", "sha256": SHA_A},
                          {"path": f"processed/{folder}/records/{day}/run_{stamp}.json", "sha256": SHA_A}]}
        hbytes = _bytes(hdoc)
        hrel = f"processed/{folder}/hashes/{day}/daily_hashes_{stamp}.json"
        _put(self.data / hrel, hbytes)
        mtime = f"{hhmmss[:2]}:{hhmmss[2:4]}:{int(hhmmss[4:]) + 1:02d}"
        mstamp = f"{compact}T{mtime.replace(':', '')}654321Z"
        digest = hashlib.sha256(hbytes).hexdigest()
        _put(self.mirror / folder / "intents" / f"intent_{mstamp}.json", _bytes(
            {"schema": schema, "study": study_id, "kind": "publication_intent", "manifest": hrel,
             "manifest_sha256": digest, "runs": runs, "intent_utc": f"{day}T{mtime}Z"}))
        _put(self.data / "processed" / folder / "hashes" / day / f"published_{mstamp}.json", _bytes(
            {"schema": schema, "study": study_id, "manifest": hrel, "manifest_sha256": digest, "runs": runs,
             "published_utc": f"{day}T{mtime}Z"}))

    def lt1(self, folder: str, day: str) -> None:
        self.day("moneylab.lt_fwd_01.recorder/1", "LT-FWD-01", folder, {"lt_fwd_01-trial": "trial",
                                                                         "lt_fwd_01": "study"}[folder], day)

    def lt2(self, folder: str, day: str) -> None:
        self.day("moneylab.lt_fwd_02.recorder/1", "LT-FWD-02", folder, {"lt_fwd_02-trial": "trial",
                                                                         "lt_fwd_02": "study"}[folder], day,
                 raw="lt_fwd_02_orderbook")

    def ls_remote(self) -> None:
        self.remote_file.write_bytes(_git(None, "ls-remote", str(self.bare), "refs/heads/main").stdout)

    def run_args(self) -> list[str]:
        """A new folder for one prepare, as the .cmd makes. This tool takes --run-dir; the module at main bdaf29c
        (the golden run) took --out <file>, given here as <run folder>/plan.txt."""
        self.runs = getattr(self, "runs", 0) + 1
        run = self.data.parent / f"run{self.runs}"
        run.mkdir()
        self.plan = run / "plan.txt"
        if hasattr(self.mod, "run_plan_path"):
            return ["--run-dir", str(run)]
        return ["--out", str(self.plan)]

    def prepare(self, study: str | None = None) -> int:
        self.ls_remote()
        return self.main("prepare", "--data-dir", str(self.data), "--mirror", str(self.mirror), "--clone",
                         str(self.clone), "--remote", str(self.remote_file), *self.run_args(), study=study)

    def planned(self) -> str | None:
        text = self.plan.read_text().strip()
        return text.split(" ")[1] if text.startswith("push ") else None

    def cycle(self) -> int:
        code = self.prepare()
        sha = self.planned()
        if sha is not None:
            _git(self.clone, "push", "-q", "origin", f"{sha}:refs/heads/main")
            self.ls_remote()
            assert self.main("confirm", "--clone", str(self.clone), "--remote", str(self.remote_file),
                             "--sha", sha) == 0
        return code

    def remote_files(self) -> set[str]:
        res = _git(None, "--git-dir", str(self.bare), "ls-tree", "-r", "--name-only", "main")
        return set(res.stdout.decode().split())

    def remote_tree(self) -> str:
        return _git(None, "--git-dir", str(self.bare), "rev-parse", "main^{tree}").stdout.decode().strip()


def _printed(capsys: pytest.CaptureFixture[str]) -> list[str]:
    """What a run printed, with the module path (it differs between checkouts) as <module> and commit ids (they
    hold the commit time) as <sha>."""
    lines = capsys.readouterr().out.splitlines()
    lines = ["module <module>" if ln.startswith("module ") else ln for ln in lines]
    return [re.sub(r"\b[0-9a-f]{40}\b", "<sha>", ln) for ln in lines]


def _lt1_run(tmp: Path, capsys: pytest.CaptureFixture[str], mod: ModuleType,
             study: str | None) -> tuple[str, list, list[int], list[str]]:
    """init-root, two days of trial and study evidence, a push, a run with nothing new, a run with one bad file
    (exit 3), a run while the tool lock is held (exit 4) and one with a bad remote file (exit 2). Returns the
    pushed evidence tree, the printed lines of each run, the exit codes and the commit messages."""
    e = Env(tmp, mod, study)
    out, codes = [], []

    def step(code: int) -> None:
        codes.append(code)
        out.append([ln.replace(str(tmp), "<tmp>") for ln in _printed(capsys)])

    step(e.main("init-root", "--clone", str(e.clone)))
    e.lt1("lt_fwd_01-trial", "2026-12-26")
    e.lt1("lt_fwd_01-trial", "2026-12-27")
    e.lt1("lt_fwd_01", "2026-12-27")
    step(e.cycle())
    step(e.cycle())
    _put(e.data / "processed" / "lt_fwd_01-trial" / "hashes" / "2026-12-28" / "published_20261228T011013654321Z.json",
         b"{")  # a marker that is not JSON: left out, the rest goes (exit 3)
    e.lt1("lt_fwd_01", "2026-12-28")
    step(e.cycle())
    with mod.ToolLock(e.clone):
        step(e.prepare())
    e.remote_file.write_bytes(b"not ls-remote output\n")
    step(e.main("prepare", "--data-dir", str(e.data), "--mirror", str(e.mirror), "--clone", str(e.clone),
                "--remote", str(e.remote_file), *e.run_args()))
    messages = _git(None, "--git-dir", str(e.bare), "log", "--format=%B%x00", "main").stdout.decode().split("\0")
    return e.remote_tree(), out, codes, [m.strip("\n") for m in messages if m.strip("\n")]


# ------------------------------------------------------------------ LT-FWD-01 is unchanged

def test_lt1_values_are_the_old_ones() -> None:
    assert (hb.SCHEMA, hb.STUDY_ID, hb.FOLDERS) == (
        "moneylab.lt_fwd_01.recorder/1", "LT-FWD-01", {"lt_fwd_01-trial": "trial", "lt_fwd_01": "study"})
    assert hb.README == OLD_README and hb.ROOT_FILES == {".gitattributes": b"* -text\n", "README.md": OLD_README}
    assert hb.LAYOUT_RE.pattern == OLD_LAYOUT and hb.MANIFEST_RE.pattern == OLD_MANIFEST
    assert hb.PROFILES["LT-FWD-01"] is hb.LT1 and hb.LT1.layout_re is hb.LAYOUT_RE


@pytest.mark.parametrize("study", [None, "LT-FWD-01"])
def test_lt1_run_matches_the_code_before_profiles(tmp_path: Path, capsys: pytest.CaptureFixture[str],
                                                  study: str | None) -> None:
    """Same evidence tree (git tree id: paths and bytes) and the same printed lines as main bdaf29c, with no
    --study and with --study LT-FWD-01."""
    tree, out, codes, messages = _lt1_run(tmp_path, capsys, hb, study)
    assert tree == GOLDEN_TREE
    assert out == GOLDEN_OUT
    assert codes == GOLDEN_CODES
    assert messages == GOLDEN_MESSAGES


# ------------------------------------------------------------------ LT-FWD-02

def test_lt2_profile_matches_its_recorder() -> None:
    assert hb.LT2.schema == rec2.SCHEMA and hb.LT1.schema == rec1.SCHEMA
    assert hb.LT2.study_id == "LT-FWD-02" and set(hb.LT2.folders) == {"lt_fwd_02-trial", "lt_fwd_02"}
    for mode in ("trial", "study"):
        assert hb.LT2.folders[rec2.Roots(Path("r"), Path("p"), mode).study.name] == mode
        assert hb.LT1.folders[rec1.Roots(Path("r"), Path("p"), mode).study.name] == mode


def test_lt2_cycle_backs_up_its_own_folders_only(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    e = Env(tmp_path, study="LT-FWD-02")
    assert e.main("init-root", "--clone", str(e.clone)) == 0
    e.lt2("lt_fwd_02-trial", "2026-12-30")
    e.lt2("lt_fwd_02", "2027-01-02")
    e.lt1("lt_fwd_01", "2026-12-30")  # LT-FWD-01 files in the same data folder are not this study's
    before = {p: p.read_bytes() for p in sorted(tmp_path.rglob("*")) if p.is_file() and "clone" not in p.parts
              and "remote.git" not in p.parts and p.name not in ("remote.txt", "plan.txt")}
    assert e.cycle() == 0
    files = e.remote_files()
    assert files == {".gitattributes", "README.md",
                     "lt_fwd_02-trial/hashes/2026-12-30/daily_hashes_20261230T011012123456Z.json",
                     "lt_fwd_02-trial/hashes/2026-12-30/published_20261230T011013654321Z.json",
                     "lt_fwd_02-trial/intents/intent_20261230T011013654321Z.json",
                     "lt_fwd_02/hashes/2027-01-02/daily_hashes_20270102T011012123456Z.json",
                     "lt_fwd_02/hashes/2027-01-02/published_20270102T011013654321Z.json",
                     "lt_fwd_02/intents/intent_20270102T011013654321Z.json"}
    readme = _git(None, "--git-dir", str(e.bare), "show", "main:README.md").stdout
    assert readme == hb.LT2.readme and b"LT-FWD-02 commit markers" in readme
    assert "study LT-FWD-02" in capsys.readouterr().out
    after = {p: p.read_bytes() for p in before}
    assert after == before  # nothing in the study folders or the mirror changed
    assert e.cycle() == 0 and e.planned() is None


def test_lt2_refuses_lt1_content() -> None:
    hrel = "processed/lt_fwd_02-trial/hashes/2026-12-30/daily_hashes_20261230T011012123456Z.json"
    doc = {"schema": "moneylab.lt_fwd_01.recorder/1", "study": "LT-FWD-02", "manifest": hrel,
           "manifest_sha256": SHA_A, "runs": [], "quality_only": True, "published_utc": "2026-12-30T01:10:13Z"}
    name = "published_20261230T011013654321Z.json"
    assert hb.check_marker(doc, name, "2026-12-30", "lt_fwd_02-trial", hb.LT2) == "schema is not the recorder's"
    doc["schema"] = "moneylab.lt_fwd_02.recorder/1"
    assert hb.check_marker(doc, name, "2026-12-30", "lt_fwd_02-trial", hb.LT2) is None
    assert hb.check_marker({**doc, "study": "LT-FWD-01"}, name, "2026-12-30", "lt_fwd_02-trial",
                           hb.LT2) == "study is not LT-FWD-02"
    # the default (LT-FWD-01) profile refuses it, with its old message
    assert hb.check_marker(doc, name, "2026-12-30", "lt_fwd_02-trial") is not None
    assert hb.check_layout_bytes("lt_fwd_02-trial/intents/intent_20261230T011013654321Z.json", b"{}") \
        == "not an evidence path"


def test_lt2_documents_naming_other_study_paths_are_refused() -> None:
    """Review 5 MINOR: runs and files[].path of an LT-FWD-02 document must be LT-FWD-02 paths (its recorder's
    Roots). LT-FWD-01's check is unchanged: any path of the right form."""
    lt1_paths = ["processed/lt_fwd_01-trial/records/2026-12-30/run_20261230T011012123456Z.json",
                 "processed/lt_fwd_01/records/2026-12-30/run_20261230T011012123456Z.json",
                 "raw/upbit/lt_fwd_01_orderbook/2026-12-30/x.json", "raw/upbit/candles_v06/x.json",
                 "processed/lt_fwd_02-fixture/records/x.json", "raw/upbit/lt_fwd_02_orderbook-fixture/x.json"]
    good = ["processed/lt_fwd_02-trial/records/2026-12-30/run_20261230T011012123456Z.json",
            "processed/lt_fwd_02/records/2026-12-30/end_state_20261230T011012123456Z.json",
            "raw/upbit/lt_fwd_02_orderbook/2026-12-30/x.json", "raw/upbit/lt_fwd_02_candles/day_x/pages/0001.json",
            "raw/upbit/lt_fwd_02_requests/2026-12-30/x.json"]
    for p in good:
        assert hb._runs_ok([[p, p]], hb.LT2)
    for p in lt1_paths:
        assert not hb._runs_ok([[good[0], p]], hb.LT2), p
        assert hb._runs_ok([[good[0], p]]) and hb._runs_ok([[good[0], p]], hb.LT1), p  # LT-FWD-01 as before
    hdoc = {"schema": "moneylab.lt_fwd_02.recorder/1", "study": "LT-FWD-02", "mode": "trial",
            "date": "2026-12-30T00:00:00Z", "created_utc": "2026-12-30T01:10:12Z",
            "files": [{"path": p, "sha256": SHA_A} for p in good]}
    assert hb.check_hash_file(hdoc, "lt_fwd_02-trial", hb.LT2) is None
    for p in lt1_paths:
        bad = {**hdoc, "files": [*hdoc["files"], {"path": p, "sha256": SHA_A}]}
        assert hb.check_hash_file(bad, "lt_fwd_02-trial", hb.LT2) == "files is not a list of {path, sha256}"


def test_an_lt2_hash_file_naming_lt1_raw_data_is_skipped(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    e = Env(tmp_path, study="LT-FWD-02")
    assert e.main("init-root", "--clone", str(e.clone)) == 0
    e.day("moneylab.lt_fwd_02.recorder/1", "LT-FWD-02", "lt_fwd_02-trial", "trial", "2026-12-30",
          raw="lt_fwd_01_orderbook")
    capsys.readouterr()
    assert e.cycle() == 3
    assert "files is not a list of {path, sha256}; marker " in capsys.readouterr().out
    assert not any("/hashes/" in f for f in e.remote_files())  # neither the hash file nor its marker


ORIGIN_STOP = "evidence repository; check --study and --clone"


def _stopped_for(reason: str, capsys: pytest.CaptureFixture[str]) -> bool:
    """The run stopped for reason, or, with the other study, earlier at the origin check (review 7)."""
    out = capsys.readouterr().out
    return reason in out or ORIGIN_STOP in out


def _clone_bytes(clone: Path) -> dict[str, bytes]:
    """Every file of the clone, its git folder included (state files, locks, index, refs, objects)."""
    return {p.relative_to(clone).as_posix(): p.read_bytes() for p in sorted(clone.rglob("*")) if p.is_file()}


def _stale_git_lock(clone: Path) -> None:
    """An old git index lock, which the clone's own run would remove (clear_stale_git_locks)."""
    lock = clone / ".git" / "index.lock"
    lock.write_bytes(b"")
    old = time.time() - 2 * hb.GIT_LOCK_STALE_S
    os.utime(lock, (old, old))


# made_for / run_as: the study the clone was made for and the --study of the run ("" = no --study, the default)
WRONG = [("", "LT-FWD-02"), ("LT-FWD-01", "LT-FWD-02"), ("LT-FWD-02", ""), ("LT-FWD-02", "LT-FWD-01")]


@pytest.mark.parametrize(("made_for", "run_as"), WRONG)
def test_prepare_on_the_other_study_clone_changes_nothing(
        tmp_path: Path, capsys: pytest.CaptureFixture[str], made_for: str, run_as: str) -> None:
    e = Env(tmp_path, study=made_for)
    assert e.main("init-root", "--clone", str(e.clone)) == 0
    e.lt1("lt_fwd_01-trial", "2026-12-30")
    e.lt2("lt_fwd_02-trial", "2026-12-30")
    assert e.cycle() == 0  # the clone's own study: verified state written, nothing pending
    e.lt1("lt_fwd_01-trial", "2026-12-31")
    e.lt2("lt_fwd_02-trial", "2026-12-31")
    _stale_git_lock(e.clone)
    before = _clone_bytes(e.clone)
    capsys.readouterr()
    assert e.prepare(study=run_as) == 2
    assert e.plan.read_text() == "stop\n"
    assert "is not LT-FWD-0" in capsys.readouterr().out
    assert _clone_bytes(e.clone) == before  # no tool lock file, git lock kept, no state, no new object


@pytest.mark.parametrize(("made_for", "run_as"), WRONG)
def test_confirm_on_the_other_study_clone_changes_nothing(
        tmp_path: Path, capsys: pytest.CaptureFixture[str], made_for: str, run_as: str) -> None:
    e = Env(tmp_path, study=made_for)
    assert e.main("init-root", "--clone", str(e.clone)) == 0
    e.lt1("lt_fwd_01-trial", "2026-12-30")
    e.lt2("lt_fwd_02-trial", "2026-12-30")
    assert e.prepare() == 0
    sha = e.planned()
    assert sha is not None
    _git(e.clone, "push", "-q", "origin", f"{sha}:refs/heads/main")  # pushed, pending, not yet confirmed
    _stale_git_lock(e.clone)
    before = _clone_bytes(e.clone)
    capsys.readouterr()
    assert e.confirm(sha, study=run_as) == 2
    assert "is not LT-FWD-0" in capsys.readouterr().out
    assert _clone_bytes(e.clone) == before  # pending stays, verified not written
    assert e.confirm(sha) == 0  # the clone's own study confirms it


@pytest.mark.parametrize(("made_for", "run_as"), WRONG)
def test_init_root_on_an_existing_clone_changes_nothing(
        tmp_path: Path, capsys: pytest.CaptureFixture[str], made_for: str, run_as: str) -> None:
    e = Env(tmp_path, study=made_for)
    assert e.main("init-root", "--clone", str(e.clone)) == 0
    _stale_git_lock(e.clone)
    before = _clone_bytes(e.clone)
    capsys.readouterr()
    assert e.main("init-root", "--clone", str(e.clone), study=run_as) == 2
    assert _stopped_for("already has commits", capsys)
    assert _clone_bytes(e.clone) == before


@pytest.mark.parametrize("run_as", ["", "LT-FWD-02"])
def test_confirm_without_a_main_ref_changes_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str],
                                                   run_as: str) -> None:
    """Review 2: the clone lost its local main after a push was planned (pending state and objects intact). The
    study cannot be told from the root files, so no confirm of either study changes the state."""
    e = Env(tmp_path, study="")
    assert e.main("init-root", "--clone", str(e.clone)) == 0
    e.lt1("lt_fwd_01-trial", "2026-12-30")
    assert e.prepare() == 0
    sha = e.planned()
    assert sha is not None
    _git(e.clone, "push", "-q", "origin", f"{sha}:refs/heads/main")
    _git(e.clone, "update-ref", "-d", "refs/heads/main")
    before = _clone_bytes(e.clone)
    capsys.readouterr()
    assert e.confirm(sha, study=run_as) == 2
    assert _stopped_for("no root commit", capsys)
    assert _clone_bytes(e.clone) == before


def _two_clones(tmp_path: Path) -> tuple[Env, Env]:
    """LT-FWD-01's and LT-FWD-02's clones side by side, each with a pushed and confirmed backup."""
    e1, e2 = Env(tmp_path / "s1", study=""), Env(tmp_path / "s2", study="LT-FWD-02")
    for e in (e1, e2):
        assert e.main("init-root", "--clone", str(e.clone)) == 0
    e1.lt1("lt_fwd_01-trial", "2026-12-30")
    e2.lt2("lt_fwd_02-trial", "2026-12-30")
    assert e1.cycle() == 0 and e2.cycle() == 0
    return e1, e2


def _bad_run_dirs(e1: Env, e2: Env) -> list[Path]:
    """Run folders the tool must refuse: inside either clone (worktree, git folder, deep under it) or a bare
    repository, or a folder that already holds a plan.txt."""
    used = e1.data.parent / "used"
    used.mkdir()
    (used / "plan.txt").write_bytes(b"keep\n")
    return [e1.clone, e1.clone / ".git", e1.clone / ".git" / "refs" / "heads", e2.clone, e2.clone / ".git",
            e2.clone / ".git" / "objects", e1.bare, e1.bare / "refs", used]


@pytest.mark.parametrize("run_as", ["", "LT-FWD-02"])
def test_run_folders_inside_any_clone_are_refused_and_nothing_changes(
        tmp_path: Path, capsys: pytest.CaptureFixture[str], run_as: str) -> None:
    """Review 4 and the redesign: a run of either study, with its own correct clone, given a run folder inside
    the other study's clone (or its own, or any repository, or a used folder): refused before anything is
    written; no byte of either clone changes."""
    e1, e2 = _two_clones(tmp_path)
    e = e1 if run_as == "" else e2
    e.ls_remote()
    for bad in _bad_run_dirs(e1, e2):
        before = (_clone_bytes(e1.clone), _clone_bytes(e2.clone), _clone_bytes(e1.bare), _clone_bytes(e2.bare))
        capsys.readouterr()
        assert e.main("prepare", "--data-dir", str(e.data), "--mirror", str(e.mirror), "--clone", str(e.clone),
                      "--remote", str(e.remote_file), "--run-dir", str(bad), study=run_as) == 2, bad
        assert "--run-dir" in capsys.readouterr().out
        after = (_clone_bytes(e1.clone), _clone_bytes(e2.clone), _clone_bytes(e1.bare), _clone_bytes(e2.bare))
        assert after == before, bad
    assert (e1.data.parent / "used" / "plan.txt").read_bytes() == b"keep\n"


def test_a_run_folder_through_a_junction_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    e = Env(tmp_path, study="")
    assert e.main("init-root", "--clone", str(e.clone)) == 0
    run = tmp_path / "run"
    run.mkdir()
    real = hb._is_link
    monkeypatch.setattr(hb, "_is_link", lambda st: real(st) or os.path.samestat(st, os.lstat(run)))
    with pytest.raises(hb.Stop, match="link or reparse point"):
        hb.run_plan_path(run)
    assert not (run / "plan.txt").exists()


def test_the_plan_is_made_in_the_run_folder_only(tmp_path: Path) -> None:
    """A good run: the only new files outside the clones are the run folder's plan.txt (no temporary file left)."""
    e = Env(tmp_path, study="LT-FWD-02")
    assert e.main("init-root", "--clone", str(e.clone)) == 0
    e.lt2("lt_fwd_02-trial", "2026-12-30")
    assert e.prepare() == 0
    assert [p.name for p in e.plan.parent.iterdir()] == ["plan.txt"]
    assert e.plan.read_text().startswith("push ")


def test_write_plan_never_opens_an_existing_file(tmp_path: Path) -> None:
    out = tmp_path / "plan.txt"
    target = tmp_path / "other.txt"
    target.write_bytes(b"keep\n")
    out.with_name("plan.txt.tmp").hardlink_to(target)
    out.hardlink_to(target)
    hb.write_plan(out, "stop\n")
    assert out.read_bytes() == b"stop\n" and target.read_bytes() == b"keep\n"


@pytest.mark.parametrize("run_as", ["", "LT-FWD-02"])
def test_init_root_on_a_clone_that_lost_its_main_ref_changes_nothing(
        tmp_path: Path, capsys: pytest.CaptureFixture[str], run_as: str) -> None:
    """Review 3: no commit on main, but files, refs and backup state remain. init-root of either study stops
    before the tool lock and the git-lock cleanup."""
    e = Env(tmp_path, study="")
    assert e.main("init-root", "--clone", str(e.clone)) == 0
    e.lt1("lt_fwd_01-trial", "2026-12-30")
    assert e.cycle() == 0
    _git(e.clone, "update-ref", "-d", "refs/heads/main")
    _stale_git_lock(e.clone)
    before = _clone_bytes(e.clone)
    capsys.readouterr()
    assert e.main("init-root", "--clone", str(e.clone), study=run_as) == 2
    assert _stopped_for("the clone is not empty", capsys)
    assert _clone_bytes(e.clone) == before
    for p in sorted(e.clone.iterdir()):  # worktree files gone too: the refs and the state still stop it
        if p.name != ".git":
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    before = _clone_bytes(e.clone)
    assert e.main("init-root", "--clone", str(e.clone), study=run_as) == 2
    assert _stopped_for("refs but no commit on main", capsys)
    assert _clone_bytes(e.clone) == before


def test_init_root_on_an_existing_clone_stops_even_while_a_run_holds_the_lock(tmp_path: Path) -> None:
    """Documented change (section 8.1): init-root on a clone with commits now stops (2) before the tool lock, so a
    held lock no longer turns it into 4, and no stale git lock is removed on that path."""
    e = Env(tmp_path, study="")
    assert e.main("init-root", "--clone", str(e.clone)) == 0
    with hb.ToolLock(e.clone):
        assert e.main("init-root", "--clone", str(e.clone)) == 2


@pytest.mark.parametrize("where", ["worktree", "git-folder", "bare"])
def test_a_clone_nested_in_another_repository_is_refused_and_nothing_changes(
        tmp_path: Path, capsys: pytest.CaptureFixture[str], where: str) -> None:
    """Review 5 MAJOR: an empty, ordinary clone on main placed inside LT-FWD-01's worktree, its .git folder or its
    bare repository. init-root, prepare and confirm of LT-FWD-02 stop before any write; the enclosing repository
    keeps every byte."""
    e1, _ = _two_clones(tmp_path)
    outer = {"worktree": e1.clone, "git-folder": e1.clone / ".git", "bare": e1.bare}[where]
    empty = tmp_path / "empty.git"
    _git(None, "init", "-q", "--bare", str(empty))
    _git(None, "-C", str(empty), "symbolic-ref", "HEAD", "refs/heads/main")
    nested = outer / "nested"
    _git(None, "clone", "-q", str(empty), str(nested))
    _git(nested, "symbolic-ref", "HEAD", "refs/heads/main")
    before = _clone_bytes(outer)
    e2 = Env(tmp_path / "s3", study="LT-FWD-02")
    e2.lt2("lt_fwd_02-trial", "2026-12-30")
    e2.remote_file.write_bytes(b"")
    run = tmp_path / "s3" / "run-nested"
    run.mkdir()
    calls = [("init-root", "--clone", str(nested)),
             ("prepare", "--data-dir", str(e2.data), "--mirror", str(e2.mirror), "--clone", str(nested),
              "--remote", str(e2.remote_file), "--run-dir", str(run)),
             ("confirm", "--clone", str(nested), "--remote", str(e2.remote_file), "--sha", "a" * 40)]
    for args in calls:
        capsys.readouterr()
        assert e2.main(*args) == 2, args[0]
        assert "inside another git repository" in capsys.readouterr().out, args[0]
        assert _clone_bytes(outer) == before, args[0]


def test_state_files_are_never_written_through_a_link(tmp_path: Path) -> None:
    """Review 5 MAJOR: hard links at the state files' old fixed temporary names (and at the state files) to a
    file of the other study's clone. A full cycle (pending, then verified) leaves that file as it was."""
    e1, e2 = _two_clones(tmp_path)
    target = e1.clone / "README.md"
    keep = target.read_bytes()
    dot = e2.clone / ".git"
    for name in ("lt_fwd_backup_pending.tmp", "lt_fwd_backup_verified.tmp"):
        os.link(target, dot / name)
    (dot / "lt_fwd_backup_verified").unlink()
    os.link(target, dot / "lt_fwd_backup_verified")  # not a commit id: read_state would stop, so test write only
    hb.write_state(e2.clone, "verified", "c" * 40)
    assert target.read_bytes() == keep
    assert (dot / "lt_fwd_backup_verified").read_bytes() == b"c" * 40 + b"\n"
    hb.write_state(e2.clone, "pending", "d" * 40)
    assert target.read_bytes() == keep
    assert not [p.name for p in dot.iterdir() if p.name.startswith("lt_fwd_backup_") and p.name.endswith(".tmp")
                and p.name not in ("lt_fwd_backup_pending.tmp", "lt_fwd_backup_verified.tmp")]


def test_a_full_cycle_with_links_at_the_old_state_names_keeps_the_other_clone(tmp_path: Path) -> None:
    e1, e2 = _two_clones(tmp_path)
    for name in ("lt_fwd_backup_pending.tmp", "lt_fwd_backup_verified.tmp"):
        os.link(e1.clone / "README.md", e2.clone / ".git" / name)
    before = _clone_bytes(e1.clone)
    e2.lt2("lt_fwd_02-trial", "2026-12-31")
    # since review 6 a second name of any .git file outside objects/ stops the run before any write (and the
    # unit test above shows the state writer itself never writes through such a link)
    assert e2.prepare() == 2
    assert e2.plan.read_text() == "stop\n"
    assert _clone_bytes(e1.clone) == before


def _dir_link(target: Path, link: Path) -> None:
    """A junction on Windows (no privilege needed), a symbolic link elsewhere."""
    if sys.platform == "win32":
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    else:
        os.symlink(target, link, target_is_directory=True)


@pytest.mark.parametrize("what", ["bare-repo", "foreign-file"])
def test_the_temporary_folder_is_cleaned_only_of_the_tool_s_own_copies(tmp_path: Path, what: str) -> None:
    """Review 6 MAJOR: .git/lt_fwd_backup_tmp holding a bare repository, or a file this tool did not make
    (another clone's README). prepare stops (2) and removes nothing."""
    e1, e2 = _two_clones(tmp_path)
    tmpdir = e2.clone / ".git" / "lt_fwd_backup_tmp"
    tmpdir.mkdir(exist_ok=True)
    if what == "bare-repo":
        _git(None, "init", "-q", "--bare", str(tmpdir))
    else:
        (tmpdir / "README.md").write_bytes(e1.clone.joinpath("README.md").read_bytes())
    leftover = tmpdir / f"123_{'0' * 16}"
    leftover.write_bytes(b"tool copy\n")
    before = _clone_bytes(tmpdir)
    e2.lt2("lt_fwd_02-trial", "2026-12-31")
    assert e2.prepare() == 2
    assert e2.plan.read_text() == "stop\n"
    assert _clone_bytes(tmpdir) == before


def test_the_tool_s_own_leftover_copies_are_still_cleaned(tmp_path: Path) -> None:
    e = Env(tmp_path, study="LT-FWD-02")
    assert e.main("init-root", "--clone", str(e.clone)) == 0
    tmpdir = e.clone / ".git" / "lt_fwd_backup_tmp"
    tmpdir.mkdir(exist_ok=True)
    (tmpdir / f"4242_{'a' * 16}").write_bytes(b"left by a killed run\n")
    e.lt2("lt_fwd_02-trial", "2026-12-30")
    assert e.cycle() == 0
    assert list(tmpdir.iterdir()) == []


@pytest.mark.parametrize("how", ["junction-logs", "hardlink-reflog"])
def test_git_metadata_reaching_the_other_clone_is_refused(
        tmp_path: Path, capsys: pytest.CaptureFixture[str], how: str) -> None:
    """Review 6 MAJOR: LT-FWD-02's .git/logs is a junction to LT-FWD-01's, or its reflog a hard link to
    LT-FWD-01's. git commit would append there; the tool stops before any git write and LT-FWD-01 keeps every
    byte."""
    e1, e2 = _two_clones(tmp_path)
    logs2, logs1 = e2.clone / ".git" / "logs", e1.clone / ".git" / "logs"
    if how == "junction-logs":
        shutil.rmtree(logs2)
        _dir_link(logs1, logs2)
    else:
        (logs2 / "HEAD").unlink()
        os.link(logs1 / "HEAD", logs2 / "HEAD")
    before = _clone_bytes(e1.clone)
    e2.lt2("lt_fwd_02-trial", "2026-12-31")
    capsys.readouterr()
    assert e2.prepare() == 2
    assert "refused" in capsys.readouterr().out
    assert e2.confirm("a" * 40) == 2
    assert _clone_bytes(e1.clone) == before


@pytest.mark.parametrize("cmd", ["prepare", "confirm"])
def test_a_remote_file_inside_a_repository_is_never_opened(
        tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, cmd: str) -> None:
    """Review 6 MINOR: --remote naming a file of the other clone (.git/HEAD) or of a bare repository (config) is
    refused before it is read."""
    e1, e2 = _two_clones(tmp_path)
    opened: list[str] = []
    real = hb.read_regular
    monkeypatch.setattr(hb, "read_regular", lambda p: opened.append(str(p)) or real(p))
    for remote in (e1.clone / ".git" / "HEAD", e1.bare / "config", e1.clone / "README.md"):
        capsys.readouterr()
        args = (["prepare", "--data-dir", str(e2.data), "--mirror", str(e2.mirror), "--clone", str(e2.clone),
                 "--remote", str(remote), *e2.run_args()] if cmd == "prepare" else
                ["confirm", "--clone", str(e2.clone), "--remote", str(remote), "--sha", "a" * 40])
        assert e2.main(*args) == 2, remote
        assert "--remote is inside a git repository" in capsys.readouterr().out, remote
    assert not [p for p in opened if "s1" in Path(p).parts]


@pytest.mark.parametrize(("made_for", "run_as"), [("LT-FWD-02", ""), ("LT-FWD-02", "LT-FWD-01"),
                                                  ("LT-FWD-01", "LT-FWD-02"), ("", "LT-FWD-02")])
def test_init_root_with_the_wrong_or_missing_study_changes_nothing(
        tmp_path: Path, capsys: pytest.CaptureFixture[str], made_for: str, run_as: str) -> None:
    """Review 7 MAJOR: the new, empty clone of one study's evidence repository and init-root with the other
    study (or --study left out on LT-FWD-02's). The origin URL tells the study; nothing is written."""
    e = Env(tmp_path, study=made_for)
    _stale_git_lock(e.clone)
    before = _clone_bytes(e.clone)
    capsys.readouterr()
    assert e.main("init-root", "--clone", str(e.clone), study=run_as) == 2
    assert "evidence repository; check --study and --clone" in capsys.readouterr().out
    assert _clone_bytes(e.clone) == before
    assert e.main("init-root", "--clone", str(e.clone), study=made_for) == 0  # the right study still sets it up


@pytest.mark.parametrize("cmd", ["prepare", "confirm"])
def test_a_clone_whose_origin_is_another_repository_is_refused(
        tmp_path: Path, capsys: pytest.CaptureFixture[str], cmd: str) -> None:
    e = Env(tmp_path, study="LT-FWD-02")
    assert e.main("init-root", "--clone", str(e.clone)) == 0
    assert e.cycle() == 0
    _git(e.clone, "remote", "set-url", "origin", "git@github-evidence:owner/moneylab-lt-fwd-evidence.git")
    e.lt2("lt_fwd_02-trial", "2026-12-30")
    before = _clone_bytes(e.clone)
    capsys.readouterr()
    assert (e.prepare() if cmd == "prepare" else e.confirm("a" * 40)) == 2
    assert "not 'moneylab-lt-fwd2-evidence'" in capsys.readouterr().out
    assert _clone_bytes(e.clone) == before


@pytest.mark.parametrize(("url", "name"), [
    ("git@github-evidence:owner/moneylab-lt-fwd-evidence.git", "moneylab-lt-fwd-evidence"),
    ("git@github-evidence2:owner/moneylab-lt-fwd2-evidence.git", "moneylab-lt-fwd2-evidence"),
    ("https://github.com/owner/moneylab-lt-fwd2-evidence", "moneylab-lt-fwd2-evidence"),
    ("https://github.com/owner/moneylab-lt-fwd2-evidence.git/", "moneylab-lt-fwd2-evidence"),
    ("C:\\x\\moneylab-lt-fwd-evidence.git", "moneylab-lt-fwd-evidence"),
    ("git@github-evidence:owner/moneylab-lt-fwd2-evidence-copy.git", "moneylab-lt-fwd2-evidence-copy"),
])
def test_origin_name_forms(tmp_path: Path, url: str, name: str) -> None:
    e = Env(tmp_path, study="")
    _git(e.clone, "remote", "set-url", "origin", url)
    assert hb.origin_name(hb.Git(e.clone)) == name


def test_a_clone_without_an_origin_is_refused(tmp_path: Path) -> None:
    e = Env(tmp_path, study="")
    _git(e.clone, "remote", "remove", "origin")
    assert hb.origin_name(hb.Git(e.clone)) is None
    assert e.main("init-root", "--clone", str(e.clone)) == 2


def test_unknown_study_is_refused(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        hb.main(["--study", "LT-FWD-03", "init-root", "--clone", str(tmp_path)])


# --- PR #97 review 8 follow-ups ---------------------------------------------------------------------------------

@pytest.mark.parametrize("mode", ["trial", "study"])
def test_evidence_written_by_the_lt2_recorder_itself_is_selected_and_backed_up(tmp_path: Path, mode: str) -> None:
    """Review 8 MINOR: the LT-FWD-02 recorder's own writers (write_daily_hashes, write_publication_intent,
    commit_run), in their order, make evidence the LT-FWD-02 profile selects with no problem and backs up whole; a
    later change of the recorder's formats breaks this test."""
    from datetime import UTC, datetime
    e = Env(tmp_path, study="LT-FWD-02")
    assert e.main("init-root", "--clone", str(e.clone)) == 0
    roots = rec2.Roots(e.data / "raw", e.data / "processed", mode)
    (roots.orderbook / "2026-12-30").mkdir(parents=True)
    (roots.orderbook / "2026-12-30" / "orderbook_20261230T011000123456Z.json").write_bytes(b"{}\n")
    rec_dir = roots.study / "records" / "2026-12-30"
    rec_dir.mkdir(parents=True)
    for name in ("end_state_20261230T011000123456Z.json", "run_20261230T011000123456Z.json"):
        (rec_dir / name).write_bytes(b"{}\n")
    runs = [[f"processed/{roots.study.name}/records/2026-12-30/end_state_20261230T011000123456Z.json",
             f"processed/{roots.study.name}/records/2026-12-30/run_20261230T011000123456Z.json"]]
    t = [datetime(2026, 12, 30, 2, 20, s, 100000 * s, tzinfo=UTC) for s in (5, 6, 7)]
    manifest = rec2.write_daily_hashes(roots, utcnow=lambda: t[0])
    intent = rec2.write_publication_intent(roots, manifest, runs, e.mirror, utcnow=lambda: t[1])
    marker = rec2.commit_run(roots, manifest, runs, utcnow=lambda: t[2])
    sel = hb.select(e.data, e.mirror, hb.LT2)
    assert sel.problems == []
    folder = roots.study.name
    want = {f"{folder}/hashes/2026-12-30/{manifest.name}", f"{folder}/hashes/2026-12-30/{marker.name}",
            f"{folder}/intents/{intent.name}"}
    assert set(sel.files) == want
    assert sel.files[f"{roots.study.name}/hashes/2026-12-30/{manifest.name}"] == manifest.read_bytes()
    assert e.cycle() == 0
    assert e.remote_files() == want | {".gitattributes", "README.md"}
    for rel, src in ((f"{folder}/hashes/2026-12-30/{manifest.name}", manifest),
                     (f"{folder}/hashes/2026-12-30/{marker.name}", marker), (f"{folder}/intents/{intent.name}", intent)):
        blob = _git(None, "--git-dir", str(e.bare), "cat-file", "blob", f"main:{rel}").stdout
        assert blob == src.read_bytes(), rel


def test_push_url_equal_to_the_origin_passes_and_any_other_stops_before_any_write(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Review 8 MINOR: the .cmd's %URL% given as --push-url must be the clone's origin URL. A wrong one (the other
    study's repository) stops prepare and confirm before the lock, even with both repositories empty; the message
    names no URL."""
    e = Env(tmp_path, study="LT-FWD-02")
    assert e.main("init-root", "--clone", str(e.clone)) == 0
    url = hb.origin_url(hb.Git(e.clone))
    assert url is not None
    e.lt2("lt_fwd_02-trial", "2026-12-30")
    wrong = "git@github-evidence:owner/moneylab-lt-fwd-evidence.git?secret=XYZ"
    e.ls_remote()
    before = _clone_bytes(e.clone)
    for cmd in ("prepare", "confirm"):
        args = (["prepare", "--data-dir", str(e.data), "--mirror", str(e.mirror), "--clone", str(e.clone),
                 "--remote", str(e.remote_file), *e.run_args()] if cmd == "prepare" else
                ["confirm", "--clone", str(e.clone), "--remote", str(e.remote_file), "--sha", "a" * 40])
        capsys.readouterr()
        assert e.main(*args, "--push-url", wrong) == 2, cmd
        out = capsys.readouterr().out
        assert "--push-url is not the clone's origin URL" in out and "XYZ" not in out and "github-evidence:" not in out
        assert _clone_bytes(e.clone) == before, cmd
    assert e.main("prepare", "--data-dir", str(e.data), "--mirror", str(e.mirror), "--clone", str(e.clone),
                  "--remote", str(e.remote_file), *e.run_args(), "--push-url", url) == 0
    sha = e.planned()
    assert sha is not None
    _git(e.clone, "push", "-q", "origin", f"{sha}:refs/heads/main")
    e.ls_remote()
    assert e.main("confirm", "--clone", str(e.clone), "--remote", str(e.remote_file), "--sha", sha,
                  "--push-url", url) == 0


def test_the_origin_mismatch_message_never_shows_the_url_found(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Review 8 MINOR: a credential in a wrongly set origin URL is not written to the log."""
    e = Env(tmp_path, study="LT-FWD-02")
    _git(e.clone, "remote", "set-url", "origin", "https://user:TOKEN123@example.invalid/x/other-repo?k=SECRET")
    capsys.readouterr()
    assert e.main("init-root", "--clone", str(e.clone)) == 2
    out = capsys.readouterr().out
    assert "not 'moneylab-lt-fwd2-evidence'" in out
    assert "TOKEN123" not in out and "SECRET" not in out and "other-repo" not in out
