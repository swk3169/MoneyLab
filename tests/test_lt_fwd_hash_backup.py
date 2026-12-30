"""Offline tests of the LT-FWD-01 hash-only backup (moneylab.evidence.lt_fwd_hash_backup).

The "remote" is a local bare repository in tmp_path; the push and ls-remote steps the user's .cmd does are done
here by the test with the git CLI on that local path. Nothing reaches a network. The study and mirror files are
synthetic, in the recorder's format at 44a765e (json sort_keys, indent=1; stamps %Y%m%dT%H%M%S%fZ).
"""
from __future__ import annotations

import ast
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from moneylab.evidence import lt_fwd_hash_backup as hb

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="git CLI not available")

SHA_A = "a" * 64
TRIAL, STUDY = "lt_fwd_01-trial", "lt_fwd_01"


def _bytes(doc: dict) -> bytes:
    return (json.dumps(doc, sort_keys=True, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def _sha(b: bytes) -> str:
    import hashlib
    return hashlib.sha256(b).hexdigest()


def _put(path: Path, data: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


class Env:
    def __init__(self, tmp: Path) -> None:
        self.tmp = tmp
        self.data, self.mirror = tmp / "data", tmp / "mirror"
        # named as LT-FWD-01's evidence repository: the clone's origin URL ends with it (PR #97, check_origin)
        self.bare, self.clone = tmp / "moneylab-lt-fwd-evidence.git", tmp / "clone"
        self.remote_file, self.plan = tmp / "remote.txt", tmp / "plan.txt"
        self.runs = 0
        self.data.mkdir()
        self.mirror.mkdir()
        _git(None, "init", "-q", "--bare", str(self.bare))
        _git(None, "-C", str(self.bare), "symbolic-ref", "HEAD", "refs/heads/main")
        _git(None, "clone", "-q", str(self.bare), str(self.clone))
        _git(self.clone, "symbolic-ref", "HEAD", "refs/heads/main")

    # the recorder's three kinds of evidence for one record execution
    def day(self, folder: str, day: str, hhmmss: str = "011012", runs: list | None = None,
            marker_day: str | None = None, marker_time: str | None = None, marker: bool = True,
            intent: bool = True, extra: dict | None = None) -> dict[str, Path]:
        mode = hb.FOLDERS[folder]
        compact = day.replace("-", "")
        stamp = f"{compact}T{hhmmss}123456Z"
        if runs is None:
            runs = [[f"processed/{folder}/records/{day}/end_state_{stamp}.json",
                     f"processed/{folder}/records/{day}/run_{stamp}.json"]]
        hdoc = {"schema": hb.SCHEMA, "study": hb.STUDY_ID, "mode": mode, "date": f"{day}T00:00:00Z",
                "created_utc": f"{day}T{hhmmss[:2]}:{hhmmss[2:4]}:{hhmmss[4:]}Z",
                "files": [{"path": f"raw/upbit/lt_fwd_01_orderbook/{day}/{stamp}.json", "sha256": SHA_A},
                          {"path": f"processed/{folder}/records/{day}/run_{stamp}_confirm-A.json", "sha256": SHA_A},
                          {"path": f"processed/{folder}/holds/hold_A_{stamp}.json", "sha256": SHA_A}]}
        hbytes = _bytes(hdoc)
        hrel = f"processed/{folder}/hashes/{day}/daily_hashes_{stamp}.json"
        out = {"hash": _put(self.data / hrel, hbytes)}
        mday = marker_day or day
        mtime = marker_time or f"{hhmmss[:2]}:{hhmmss[2:4]}:{int(hhmmss[4:]) + 1:02d}"
        mstamp = f"{mday.replace('-', '')}T{mtime.replace(':', '')}654321Z"
        if intent:
            idoc = {"schema": hb.SCHEMA, "study": hb.STUDY_ID, "kind": "publication_intent", "manifest": hrel,
                    "manifest_sha256": _sha(hbytes), "runs": runs, "intent_utc": f"{mday}T{mtime}Z"}
            out["intent"] = _put(self.mirror / folder / "intents" / f"intent_{mstamp}.json", _bytes(idoc))
        if marker:
            mdoc = {"schema": hb.SCHEMA, "study": hb.STUDY_ID, "manifest": hrel, "manifest_sha256": _sha(hbytes),
                    "runs": runs, "published_utc": f"{mday}T{mtime}Z"}
            if not runs:
                mdoc["quality_only"] = True
            mdoc.update(extra or {})
            out["marker"] = _put(self.data / "processed" / folder / "hashes" / mday / f"published_{mstamp}.json",
                                 _bytes(mdoc))
        return out

    def ls_remote(self) -> None:
        res = _git(None, "ls-remote", str(self.bare), "refs/heads/main")
        self.remote_file.write_bytes(res.stdout)

    def run_dir(self) -> str:
        """A new folder for one prepare, as the .cmd makes (PR #97: --run-dir; the plan is <run>/plan.txt)."""
        self.runs += 1
        run = self.tmp / f"run{self.runs}"
        run.mkdir()
        self.plan = run / "plan.txt"
        return str(run)

    def prepare(self) -> int:
        self.ls_remote()
        return hb.main(["prepare", "--data-dir", str(self.data), "--mirror", str(self.mirror), "--clone",
                        str(self.clone), "--remote", str(self.remote_file), "--run-dir", self.run_dir()])

    def planned(self) -> str | None:
        text = self.plan.read_text().strip()
        return text.split(" ")[1] if text.startswith("push ") else None

    def push(self, sha: str) -> None:
        _git(self.clone, "push", "-q", "origin", f"{sha}:refs/heads/main")

    def confirm(self, sha: str) -> int:
        self.ls_remote()
        return hb.main(["confirm", "--clone", str(self.clone), "--remote", str(self.remote_file), "--sha", sha])

    def cycle(self) -> int:
        code = self.prepare()
        sha = self.planned()
        if sha is not None:
            self.push(sha)
            assert self.confirm(sha) == 0
        return code

    def remote_files(self) -> set[str]:
        res = _git(None, "--git-dir", str(self.bare), "ls-tree", "-r", "--name-only", "main")
        return set(res.stdout.decode().split())

    def state(self, name: str) -> str | None:
        p = self.clone / ".git" / f"lt_fwd_backup_{name}"
        return p.read_text().strip() if p.exists() else None


def _git(cwd: Path | None, *args: str, check: bool = True) -> subprocess.CompletedProcess[bytes]:
    env = hb.git_env()
    cmd = ["git", *(["-C", str(cwd)] if cwd else []), *args]
    return subprocess.run(cmd, capture_output=True, env=env, check=check)


@pytest.fixture
def env(tmp_path: Path) -> Env:
    e = Env(tmp_path)
    assert hb.main(["init-root", "--clone", str(e.clone)]) == 0
    return e


def _snapshot(*roots: Path) -> dict[str, bytes]:
    return {str(p.relative_to(r)): p.read_bytes() for r in roots for p in sorted(r.rglob("*")) if p.is_file()}


# ------------------------------------------------------------------ content checks (§3.2, review 5 M1)

def test_marker_time_field_belongs_to_the_marker(env: Env) -> None:
    files = env.day(TRIAL, "2026-12-27")
    doc = json.loads(files["marker"].read_bytes())
    name, folder = files["marker"].name, TRIAL
    assert hb.check_marker(doc, name, "2026-12-27", folder) is None
    swapped = dict(doc)
    swapped["created_utc"] = swapped.pop("published_utc")
    assert hb.check_marker(swapped, name, "2026-12-27", folder) is not None
    hdoc = json.loads(files["hash"].read_bytes())
    assert hb.check_hash_file(hdoc, folder) is None
    hdoc2 = dict(hdoc)
    hdoc2["published_utc"] = hdoc2.pop("created_utc")
    assert hb.check_hash_file(hdoc2, folder) is not None
    idoc = json.loads(files["intent"].read_bytes())
    assert hb.check_intent(idoc, files["intent"].name, folder) is None
    idoc2 = dict(idoc)
    idoc2["published_utc"] = idoc2.pop("intent_utc")
    assert hb.check_intent(idoc2, files["intent"].name, folder) is not None


@pytest.mark.parametrize("change", [
    {"extra": 1}, {"runs": [[1, 2]]}, {"runs": [["processed/x", "processed/y", "processed/z"]]},
    {"runs": [["processed/../x", "processed/y"]]}, {"runs": [["C:/x", "processed/y"]]},
    {"manifest_sha256": "A" * 64}, {"schema": "other"}, {"study": "OTHER"}, {"quality_only": True},
    {"manifest": "processed/lt_fwd_01/hashes/2026-12-27/daily_hashes_20261227T011012123456Z.json"},
])
def test_marker_refuses_other_content(env: Env, change: dict) -> None:
    files = env.day(TRIAL, "2026-12-27")
    doc = json.loads(files["marker"].read_bytes())
    doc.update(change)
    assert hb.check_marker(doc, files["marker"].name, "2026-12-27", TRIAL) is not None


def test_hash_file_refuses_numbers_and_nested_values(env: Env) -> None:
    hdoc = json.loads(env.day(TRIAL, "2026-12-27")["hash"].read_bytes())
    for bad in ({"path": "processed/x", "sha256": SHA_A, "price": 1}, {"path": 5, "sha256": SHA_A},
                {"path": "processed/x", "sha256": {"v": 1}}):
        assert hb.check_hash_file({**hdoc, "files": [bad]}, TRIAL) is not None
    assert hb.check_hash_file({**hdoc, "mode": "study"}, TRIAL) is not None
    assert hb.check_hash_file({**hdoc, "date": "2026-12-27T01:00:00Z"}, TRIAL) is not None


def test_parse_json_refuses_duplicates_and_nan() -> None:
    with pytest.raises(ValueError):
        hb.parse_json(b'{"a": 1, "a": 2}')
    with pytest.raises(ValueError):
        hb.parse_json(b'{"a": NaN}')


# ------------------------------------------------------------------ the full cycle

def test_first_run_pushes_root_and_evidence_then_confirms(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    before = _snapshot(env.data, env.mirror)
    assert env.cycle() == 0
    assert env.state("pending") is None
    assert env.state("verified") == _git(None, "--git-dir", str(env.bare), "rev-parse", "main").stdout.decode().strip()
    files = env.remote_files()
    assert {".gitattributes", "README.md"} <= files
    assert sum(f.startswith(f"{TRIAL}/hashes/2026-12-26/") for f in files) == 2
    assert sum(f.startswith(f"{TRIAL}/intents/") for f in files) == 1
    assert _snapshot(env.data, env.mirror) == before  # the sources are never written


def test_run_with_nothing_new_makes_no_commit_and_no_push(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    assert env.cycle() == 0
    head = _git(env.clone, "rev-parse", "HEAD").stdout
    assert env.prepare() == 0  # review 5 M2: no empty commit, no failing commit
    assert env.plan.read_text() == "none\n"
    assert _git(env.clone, "rev-parse", "HEAD").stdout == head


def test_next_day_adds_only_new_files(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    env.cycle()
    env.day(TRIAL, "2026-12-27")
    assert env.cycle() == 0
    diff = _git(env.clone, "diff-tree", "--no-commit-id", "-r", "--name-status", "HEAD~1", "HEAD").stdout.decode()
    assert all(line.startswith("A\t") for line in diff.strip().splitlines())
    assert len(diff.strip().splitlines()) == 3


def test_normal_recorder_cases_are_sent(env: Env) -> None:
    env.day(STUDY, "2026-12-28")
    env.day(STUDY, "2026-12-29", hhmmss="020500", runs=[])  # quality-only execution
    env.day(STUDY, "2026-12-30", hhmmss="235959", marker_day="2026-12-31", marker_time="00:00:01")  # past midnight
    stamp = "20261231T091000000001Z"
    env.day(STUDY, "2026-12-31", hhmmss="091000", runs=[  # risk confirmation and a recovered date
        [f"processed/{STUDY}/records/2026-12-31/end_state_{stamp}_confirm-B.json",
         f"processed/{STUDY}/records/2026-12-31/run_{stamp}_confirm-B.json"],
        [f"processed/{STUDY}/records/2026-12-29/end_state_{stamp}.json",
         f"processed/{STUDY}/records/2026-12-29/run_{stamp}.json"]])
    assert env.cycle() == 0
    files = env.remote_files()
    assert sum("/published_" in f for f in files) == 4
    assert sum("/daily_hashes_" in f for f in files) == 4
    assert sum("/intents/" in f for f in files) == 4


def test_bad_marker_is_left_out_and_the_rest_is_sent(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    env.day(TRIAL, "2026-12-27", extra={"equity": 1.5})
    assert env.cycle() == 3
    files = env.remote_files()
    assert not any("2026-12-27/published_" in f or "2026-12-27/daily_hashes_" in f for f in files)
    assert any("2026-12-26/published_" in f for f in files)


def test_intent_without_its_hash_file_is_left_out_unpaired_intent_is_sent(env: Env) -> None:
    lost = env.day(TRIAL, "2026-12-26", marker=False)
    lost["hash"].unlink()
    env.day(TRIAL, "2026-12-27", marker=False)  # stopped before its marker: intent sent, hash file not
    assert env.cycle() == 3
    files = env.remote_files()
    assert sum("/intents/" in f for f in files) == 1
    assert not any("/hashes/" in f for f in files)


# ------------------------------------------------------------------ interrupted runs (review 5 M3, M4)

def test_copy_before_add_is_resumed(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    sel = hb.select(env.data, env.mirror)
    for rel, data in sel.files.items():  # a run that stopped after copying
        hb.place(env.clone, rel, data)
    assert env.cycle() == 0
    assert len([f for f in env.remote_files() if f.startswith(TRIAL)]) == 3


def test_add_before_commit_is_resumed(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    sel = hb.select(env.data, env.mirror)
    for rel, data in sel.files.items():
        hb.place(env.clone, rel, data)
    _git(env.clone, "add", "--", *sel.files)  # a run that stopped after git add
    assert env.cycle() == 0
    assert len([f for f in env.remote_files() if f.startswith(TRIAL)]) == 3


def test_temporary_copy_is_cleaned_and_never_at_the_final_path(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    tmpdir = env.clone / ".git" / "lt_fwd_backup_tmp"
    _put(tmpdir / "123_partial", b"{\"half")  # a run killed while writing
    assert env.cycle() == 0
    assert list(tmpdir.iterdir()) == []


def _leave_git_lock(env: Env, name: str, age_s: float) -> Path:
    """What git leaves when it is killed mid-write: its lock file, which git itself never removes."""
    p = _put(env.clone / ".git" / name, b"")
    t = time.time() - age_s
    os.utime(p, (t, t))
    return p


def _stage_selection(env: Env) -> list[str]:
    sel = hb.select(env.data, env.mirror)
    for rel, data in sel.files.items():
        hb.place(env.clone, rel, data)
    _git(env.clone, "add", "--", *sel.files)
    return sorted(sel.files)


def test_index_lock_left_by_a_killed_git_add_is_removed(env: Env) -> None:
    """Code review 4 M14: git killed during `git add` leaves .git/index.lock; without removal every later
    `git add` fails and no run could ever back up again."""
    env.day(TRIAL, "2026-12-26")
    sel = hb.select(env.data, env.mirror)
    for rel, data in sel.files.items():  # the copy finished, then git add was killed
        hb.place(env.clone, rel, data)
    lock = _leave_git_lock(env, "index.lock", hb.GIT_LOCK_STALE_S + 60)
    assert _git(env.clone, "add", "--", *sel.files, check=False).returncode != 0  # git itself is blocked
    assert env.cycle() == 0
    assert not lock.exists()
    assert len([f for f in env.remote_files() if f.startswith(TRIAL)]) == 3
    env.day(TRIAL, "2026-12-27")
    assert env.cycle() == 0


def test_ref_and_index_locks_left_by_a_killed_git_commit_are_removed(env: Env) -> None:
    """Git killed during `git commit`, after taking the branch ref lock: refs/heads/main.lock and index.lock stay,
    HEAD and the index are as before the commit (the staged adds), and the next run commits them."""
    env.day(TRIAL, "2026-12-26")
    staged = _stage_selection(env)
    locks = [_leave_git_lock(env, n, hb.GIT_LOCK_STALE_S + 60) for n in ("refs/heads/main.lock", "index.lock")]
    assert _git(env.clone, "commit", "-q", "-m", "x", check=False).returncode != 0  # git itself is blocked
    assert env.cycle() == 0
    assert not any(p.exists() for p in locks)
    assert set(staged) <= env.remote_files()


@pytest.mark.parametrize("name", hb.GIT_LOCKS)
def test_every_known_git_lock_is_removed_once_stale(env: Env, name: str) -> None:
    env.day(TRIAL, "2026-12-26")
    lock = _leave_git_lock(env, name, hb.GIT_LOCK_STALE_S + 1)
    assert env.cycle() == 0
    assert not lock.exists()


def test_recent_git_lock_stops_and_is_kept(env: Env) -> None:
    """A lock younger than any run takes may belong to a git still running (by hand): never removed."""
    env.day(TRIAL, "2026-12-26")
    staged = _stage_selection(env)
    lock = _leave_git_lock(env, "index.lock", 5)
    assert env.prepare() == 2
    assert env.plan.read_text() == "stop\n" and lock.exists()
    t = time.time() - hb.GIT_LOCK_STALE_S - 1  # the next run, later
    os.utime(lock, (t, t))
    assert env.cycle() == 0
    assert set(staged) <= env.remote_files()


def test_git_lock_is_not_removed_without_the_tool_lock(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    lock = _leave_git_lock(env, "index.lock", hb.GIT_LOCK_STALE_S + 60)
    with hb.ToolLock(env.clone):
        assert env.prepare() == 4
    assert lock.exists()


def test_git_lock_that_is_not_a_plain_file_stops(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    (env.clone / ".git" / "index.lock").mkdir()
    assert env.prepare() == 2
    assert (env.clone / ".git" / "index.lock").is_dir()


def test_git_runs_without_automatic_gc(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[list[str]] = []
    real = subprocess.run

    def spy(cmd: list[str], **kw: object) -> subprocess.CompletedProcess[bytes]:
        seen.append(list(cmd))
        return real(cmd, **kw)
    monkeypatch.setattr(hb.subprocess, "run", spy)
    env.day(TRIAL, "2026-12-26")
    assert env.prepare() == 0
    commits = [c for c in seen if "commit" in c]
    assert commits and all("gc.auto=0" in c and "maintenance.auto=false" in c for c in commits)


def test_differing_file_in_the_clone_stops(env: Env) -> None:
    files = env.day(TRIAL, "2026-12-26")
    _put(env.clone / TRIAL / "hashes" / "2026-12-26" / files["marker"].name, b"{\"half")
    assert env.prepare() == 2
    assert env.plan.read_text() == "stop\n"


def test_other_change_in_the_clone_stops(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    _put(env.clone / "notes.txt", b"x")
    assert env.prepare() == 2


# ------------------------------------------------------------------ remote state (review 4 M3/M4)

def test_push_accepted_but_not_confirmed_is_recovered(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    assert env.prepare() == 0
    sha = env.planned()
    env.push(sha)  # the confirm step never ran
    assert env.state("pending") == sha and env.state("verified") is None
    env.day(TRIAL, "2026-12-27")
    assert env.cycle() == 0
    assert env.state("verified") is not None and env.state("pending") is None


def test_failed_push_is_planned_again(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    assert env.prepare() == 0
    first = env.planned()  # the push failed: remote still empty
    assert env.confirm(first) == 2  # nothing confirmed
    assert env.prepare() == 0
    assert env.planned() == first
    env.push(first)
    assert env.confirm(first) == 0


def test_remote_moved_back_or_deleted_stops(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    env.cycle()
    root = _git(env.clone, "rev-list", "--max-parents=0", "HEAD").stdout.decode().strip()
    env.day(TRIAL, "2026-12-27")
    env.cycle()
    _git(env.clone, "push", "-q", "--force", "origin", f"{root}:refs/heads/main")  # rewound by someone
    assert env.prepare() == 2
    _git(None, "--git-dir", str(env.bare), "update-ref", "-d", "refs/heads/main")  # deleted
    assert env.prepare() == 2


def test_unknown_remote_commit_stops(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    env.cycle()
    env.remote_file.write_text("b" * 40 + "\trefs/heads/main\n")
    code = hb.main(["prepare", "--data-dir", str(env.data), "--mirror", str(env.mirror), "--clone",
                    str(env.clone), "--remote", str(env.remote_file), "--run-dir", env.run_dir()])
    assert code == 2


@pytest.mark.parametrize("text", ["garbage\n", "b" * 40 + "\trefs/heads/other\n",
                                  ("b" * 40 + "\trefs/heads/main\n") * 2])
def test_bad_ls_remote_output_stops(tmp_path: Path, text: str) -> None:
    p = tmp_path / "r.txt"
    p.write_text(text)
    with pytest.raises(hb.Stop):
        hb.parse_remote(p)


def test_confirmed_commit_must_be_an_ancestor(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    env.cycle()
    other = _git(env.clone, "commit-tree", "-m", "x", _git(env.clone, "rev-parse", "HEAD^{tree}").stdout.decode().strip())
    git = hb.Git(env.clone)
    with pytest.raises(hb.Stop, match="ancestor"):
        hb.verify(git, other.stdout.decode().strip(), git.head(), env.data, env.mirror, {})


# ------------------------------------------------------------------ what a push may carry (review 3 M4/M6, 5 M5)

def _manual_commit(env: Env, rel: str, data: bytes, mode: str | None = None) -> None:
    _put(env.clone / rel, data)
    _git(env.clone, "add", "--", rel)
    if mode:
        _git(env.clone, "update-index", f"--chmod={mode}", "--", rel)
    _git(env.clone, "commit", "-q", "-m", "lt-fwd-hash-backup: 1 file")


def test_commit_with_another_path_stops(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    env.cycle()
    _manual_commit(env, "data.txt", b"price 1\n")
    assert env.prepare() == 2


def test_commit_with_executable_mode_stops(env: Env) -> None:
    files = env.day(TRIAL, "2026-12-26")
    rel = f"{TRIAL}/hashes/2026-12-26/{files['marker'].name}"
    _manual_commit(env, rel, files["marker"].read_bytes(), mode="+x")
    assert env.prepare() == 2


def test_modifying_commit_stops(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    env.cycle()
    _put(env.clone / "README.md", b"changed\n")
    _git(env.clone, "commit", "-q", "-am", "lt-fwd-hash-backup: 1 file")
    assert env.prepare() == 2


def test_commit_by_another_identity_stops(env: Env) -> None:
    files = env.day(TRIAL, "2026-12-26")
    rel = f"{TRIAL}/hashes/2026-12-26/{files['hash'].name}"
    _put(env.clone / rel, files["hash"].read_bytes())
    _git(env.clone, "add", "--", rel)
    _git(env.clone, "-c", "user.name=Someone", "-c", "user.email=someone@example.com", "commit", "-q",
         "--author=Someone <someone@example.com>", "-m", "lt-fwd-hash-backup: 1 file")
    assert env.prepare() == 2


def test_replacement_ref_stops(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    env.cycle()
    head = _git(env.clone, "rev-parse", "HEAD").stdout.decode().strip()
    root = _git(env.clone, "rev-list", "--max-parents=0", "HEAD").stdout.decode().strip()
    _git(env.clone, "update-ref", "refs/replace/" + head, root)
    assert env.prepare() == 2


def test_active_hook_in_the_clone_stops(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    _put(env.clone / ".git" / "hooks" / "pre-push", b"#!/bin/sh\nexit 0\n")
    assert env.prepare() == 2


def test_git_runs_only_local_subcommands_without_replace_objects(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[list[str], dict]] = []
    real = subprocess.run

    def spy(cmd, **kw):  # type: ignore[no-untyped-def]
        calls.append((list(cmd), kw.get("env") or {}))
        return real(cmd, **kw)

    env.day(TRIAL, "2026-12-26")
    env.ls_remote()  # the .cmd's network step, before the spy: every call recorded below is the tool's
    monkeypatch.setattr(hb.subprocess, "run", spy)
    assert hb.main(["prepare", "--data-dir", str(env.data), "--mirror", str(env.mirror), "--clone",
                    str(env.clone), "--remote", str(env.remote_file), "--run-dir", env.run_dir()]) == 0
    assert len(calls) > 5
    for cmd, e in calls:
        i = cmd.index("-C") + 2
        while cmd[i] == "-c":
            i += 2
        assert cmd[i] in hb.GIT_SUBCOMMANDS
        assert cmd[i] not in {"push", "fetch", "pull", "clone", "ls-remote", "remote", "submodule"}
        assert e.get("GIT_NO_REPLACE_OBJECTS") == "1" and "--no-replace-objects" in cmd
        assert e.get("GIT_CONFIG_GLOBAL") == os.devnull and e.get("GIT_CONFIG_NOSYSTEM") == "1"
        assert e.get("GIT_NO_LAZY_FETCH") == "1" and "protocol.allow=never" in cmd
    with pytest.raises(hb.Stop):
        hb.Git(env.clone).run("push", "origin", "main")


def test_module_makes_no_network_imports() -> None:
    tree = ast.parse(Path(hb.__file__).read_text(encoding="utf-8"))
    names = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    names |= {(n.module or "").split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not names & {"socket", "http", "urllib", "requests", "ssl", "ftplib", "moneylab"}


# ------------------------------------------------------------------ source side (§4.3)

def test_linked_source_folder_stops(env: Env, tmp_path: Path) -> None:
    env.day(TRIAL, "2026-12-26")
    real = env.mirror / TRIAL / "intents"
    moved = tmp_path / "elsewhere"
    real.rename(moved)
    try:
        if sys.platform == "win32":
            import _winapi
            _winapi.CreateJunction(str(moved), str(real))
        else:
            os.symlink(moved, real, target_is_directory=True)
    except OSError:
        pytest.skip("cannot create a link here")
    assert env.prepare() == 2


def test_lock_held_by_another_handle_skips_the_run(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    with hb.ToolLock(env.clone):
        assert env.prepare() == 4
        assert env.plan.read_text() == "stop\n"
    assert env.prepare() == 0


def test_lock_of_an_ended_process_is_free(env: Env) -> None:
    """Code review 2 M12: a run killed while holding the lock leaves nothing to take over."""
    src = Path(hb.__file__).resolve().parents[2]
    code = ("import os, sys; from pathlib import Path; from moneylab.evidence import lt_fwd_hash_backup as hb; "
            "hb.ToolLock(Path(sys.argv[1])).__enter__(); os._exit(0)")
    subprocess.run([sys.executable, "-c", code, str(env.clone)], check=True,
                   env={**os.environ, "PYTHONPATH": str(src)})
    env.day(TRIAL, "2026-12-26")
    assert env.cycle() == 0


def test_lock_is_released_after_every_command(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    assert env.prepare() == 0
    with hb.ToolLock(env.clone):
        pass
    sha = env.planned()
    env.push(sha)
    assert env.confirm(sha) == 0
    with hb.ToolLock(env.clone):
        pass


def test_prepare_between_an_older_prepare_and_its_push_is_recovered_by_confirm(env: Env) -> None:
    """Code review 2 M11: a second prepare (by hand) between a run's prepare and its push replaces the pending
    commit; the older push and its confirm still count, and the newer commit is pushed next."""
    env.day(TRIAL, "2026-12-26")
    assert env.prepare() == 0
    first = env.planned()
    env.day(TRIAL, "2026-12-27")
    assert env.prepare() == 0
    second = env.planned()
    assert second != first and env.state("pending") == second
    env.push(first)
    assert env.confirm(first) == 0
    assert env.state("verified") == first and env.state("pending") == second
    assert env.cycle() == 0
    assert env.state("verified") == second and env.state("pending") is None


def test_prepare_between_an_older_prepare_and_its_push_is_recovered_by_the_next_run(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    assert env.prepare() == 0
    first = env.planned()
    env.day(TRIAL, "2026-12-27")
    assert env.prepare() == 0
    second = env.planned()
    env.push(first)  # the older run pushed, then died before confirm
    assert env.prepare() == 0
    assert env.state("verified") == first and env.planned() == second
    env.push(second)
    assert env.confirm(second) == 0


def _stop_after_continuity(monkeypatch: pytest.MonkeyPatch) -> None:
    """A prepare (run by hand) that stops right after the continuity step, before any new pending commit."""
    def stop(*args: object, **kwargs: object) -> None:
        raise hb.Stop("simulated stop after continuity")
    monkeypatch.setattr(hb, "select", stop)


def test_prepare_stopping_after_continuity_keeps_the_pending_commit_for_confirm(
        env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """Code review 3 M13, Codex's sequence: run A plans P1; a hand-run prepare B sees R = V and stops; A pushes
    P1; A's confirm must still confirm it (P1 was not deleted by B)."""
    env.day(TRIAL, "2026-12-26")
    assert env.prepare() == 0
    first = env.planned()
    with monkeypatch.context() as m:
        _stop_after_continuity(m)
        assert env.prepare() == 2  # B
    assert env.state("pending") == first
    env.push(first)  # A's push
    assert env.confirm(first) == 0
    assert env.state("verified") == first and env.state("pending") is None
    env.day(TRIAL, "2026-12-27")
    assert env.cycle() == 0


def test_prepare_stopping_after_continuity_keeps_the_pending_commit_for_the_next_run(
        env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    env.day(TRIAL, "2026-12-26")
    assert env.prepare() == 0
    first = env.planned()
    with monkeypatch.context() as m:
        _stop_after_continuity(m)
        assert env.prepare() == 2
    env.push(first)  # A pushed, then died before confirm
    env.day(TRIAL, "2026-12-27")
    assert env.cycle() == 0
    assert env.state("pending") is None
    assert env.state("verified") == _git(None, "--git-dir", str(env.bare), "rev-parse", "main").stdout.decode().strip()


def test_confirm_after_another_run_recorded_the_push_succeeds(env: Env) -> None:
    """Code review 4 N11: run A pushes P; a prepare by hand sees R = P, records V <- P and clears P; A's confirm
    then finds R = V = sha and reports success, not a failure."""
    env.day(TRIAL, "2026-12-26")
    assert env.prepare() == 0
    sha = env.planned()
    env.push(sha)
    assert env.prepare() == 0  # by hand: recovers V <- sha, nothing new
    assert env.state("verified") == sha and env.state("pending") is None
    assert env.confirm(sha) == 0
    assert env.confirm("b" * 40) == 2  # any other sha still fails


def test_lock_failure_other_than_contention_stops(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """Code review 3 N8: only a lock held by another handle is exit 4; any other failure stops (2)."""
    import errno

    def broken(fd: int) -> None:
        raise OSError(errno.EIO, "simulated I/O error")
    monkeypatch.setattr(hb, "_lock_fd", broken)
    env.day(TRIAL, "2026-12-26")
    assert env.prepare() == 2


def test_intent_without_a_marker_is_named_in_the_commit_message(env: Env) -> None:
    env.day(TRIAL, "2026-12-26", marker=False)
    assert env.cycle() == 0
    message = _git(env.clone, "log", "-1", "--format=%B").stdout.decode().strip()
    assert message == "lt-fwd-hash-backup: 1 file, 1 intent without a marker yet"


# ------------------------------------------------------------------ Codex code review 1 (M6-M8, N1)

def test_hash_file_reached_through_a_linked_date_folder_is_left_out(env: Env, tmp_path: Path) -> None:
    """M6: a marker published after midnight names a hash file in the previous date folder; that folder is a
    junction the listing skipped, so the hash file must not be read through it."""
    env.day(TRIAL, "2026-12-30", hhmmss="235959", marker_day="2026-12-31", marker_time="00:00:01")
    real = env.data / "processed" / TRIAL / "hashes" / "2026-12-30"
    moved = tmp_path / "elsewhere"
    real.rename(moved)
    try:
        if sys.platform == "win32":
            import _winapi
            _winapi.CreateJunction(str(moved), str(real))
        else:
            os.symlink(moved, real, target_is_directory=True)
    except OSError:
        pytest.skip("cannot create a link here")
    sel = hb.select(env.data, env.mirror)
    assert sel.files == {} and sel.problems
    assert env.prepare() == 3
    assert not any("/hashes/" in f or "/intents/" in f for f in _git(
        env.clone, "ls-tree", "-r", "--name-only", "HEAD").stdout.decode().split())


def test_unconfirmed_commit_with_an_unselected_file_stops(env: Env) -> None:
    """M7: a well-formed hash file no marker names, committed by hand with the tool's identity and message."""
    files = env.day(TRIAL, "2026-12-26", marker=False, intent=False)
    _manual_commit(env, f"{TRIAL}/hashes/2026-12-26/{files['hash'].name}", files["hash"].read_bytes())
    assert env.prepare() == 2
    assert env.plan.read_text() == "stop\n"


@pytest.mark.parametrize("setting", [("filter.x.clean", "cmd /c exit 0"), ("include.path", "other.cfg"),
                                     ("extensions.partialClone", "origin"), ("core.autocrlf", "true"),
                                     ("url.https://example.invalid/.insteadOf", "git@github-evidence:")])
def test_clone_config_outside_the_allowlist_stops(env: Env, setting: tuple[str, str]) -> None:
    """M8: config that could run a program, fetch, or redirect is refused."""
    env.day(TRIAL, "2026-12-26")
    _git(env.clone, "config", "--local", *setting)
    assert env.prepare() == 2


def test_attributes_outside_the_tree_stop(env: Env) -> None:
    env.day(TRIAL, "2026-12-26")
    _put(env.clone / ".git" / "info" / "attributes", b"* filter=x\n")
    assert env.prepare() == 2


def test_git_config_runs_only_as_a_read(env: Env) -> None:
    with pytest.raises(hb.Stop):
        hb.Git(env.clone).run("config", "--local", "core.autocrlf", "true")


@pytest.mark.parametrize("value", ["2026-13-01T00:00:00Z", "2026-02-30T01:00:00Z", "2026-12-27T24:00:00Z",
                                   "2026-12-27T23:60:00Z"])
def test_impossible_times_are_refused(value: str) -> None:
    assert not hb.time_ok(value)
    assert hb.time_ok("2026-12-27T23:59:59Z")
    assert not hb.date_ok("2026-02-30") and hb.date_ok("2026-02-28")


def test_expect_module_root(tmp_path: Path) -> None:
    assert hb.main(["--expect-module-root", str(tmp_path), "confirm", "--clone", str(tmp_path),
                    "--remote", str(tmp_path / "r"), "--sha", "a" * 40]) == 2


def test_init_root_refuses_a_used_clone(env: Env) -> None:
    assert hb.main(["init-root", "--clone", str(env.clone)]) == 2
