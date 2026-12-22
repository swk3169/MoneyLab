"""Offline tests for the agent merge gate and the CI freeze check (operating rules v3)."""

from __future__ import annotations

import hashlib
import json
import subprocess
from collections.abc import Sequence
from pathlib import Path

import pytest

from moneylab.ops import agent_merge, freeze_check, policy

HEAD = "a" * 40
MAIN = "b" * 40
TREE = "c" * 40
MERGE = "d" * 40
Z = "0" * 40


def done(stdout: str = "", rc: int = 0, stderr: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess([], rc, stdout, stderr)


def raw(*changes: tuple) -> str:
    """git diff --raw -z records from (status, path[, new_mode[, old_mode]])."""
    out = []
    for ch in changes:
        status, path = ch[0], ch[1]
        new = ch[2] if len(ch) > 2 else ("000000" if status == "D" else "100644")
        old = ch[3] if len(ch) > 3 else ("000000" if status == "A" else "100644")
        out.append(f":{old} {new} {Z} {Z} {status}\0{path}\0")
    return "".join(out)


def ls_tree(paths: set[str]) -> str:
    """`git ls-tree -r -z --name-only` output for a base holding `paths` (plus one other file)."""
    return "".join(f"{p}\0" for p in sorted(paths | {"README.md"}))


# --------------------------------------------------------------------------- policy

@pytest.mark.parametrize("path, cls", [
    ("CLAUDE.md", policy.RULES), ("AGENTS.md", policy.RULES), ("docs/agent_workflow.md", policy.RULES),
    (".claude/hooks/guard.py", policy.RULES), (".claude/settings.json", policy.RULES), (".claude", policy.RULES),
    (".github/workflows/ci-tests.yml", policy.RULES), (".github", policy.RULES),
    ("src/moneylab/ops/agent_merge.py", policy.RULES), ("src/moneylab/ops", policy.RULES),
    ("tests/test_agent_guard.py", policy.RULES), ("docs/tasks/X-1/WORK_ORDER.md", policy.RULES),
    (".\\Claude.MD", policy.RULES), ("pyproject.toml", policy.RULES),
    ("requirements.txt", policy.RULES), ("requirements-dev.txt", policy.RULES), ("requirements-ci.txt", policy.RULES),
    ("data/raw/upbit/x.json", policy.RAW), ("data/raw", policy.RAW), ("Data/Raw/", policy.RAW),
    ("data/processed/r/locked/test.parquet", policy.RAW), ("data/processed/r/locked", policy.RAW),
    (".env", policy.RAW), (".env.local", policy.RAW), (".envrc", policy.RAW), ("sub/.env.prod", policy.RAW),
    (".env.local/key", policy.RAW), ("cfg/.envs/a.txt", policy.RAW),
    ("src/moneylab/__init__.py", policy.RULES), ("git.exe", policy.RULES), ("tools/x.CMD", policy.RULES),
    ("lib/evil.pth", policy.RULES), ("bin/a.dll", policy.RULES),
    ("src/sitecustomize.py", policy.RULES), ("src/usercustomize/__init__.py", policy.RULES),
    ("tools/sitecustomize.py", policy.RULES), ("src/other.py", policy.RULES), ("src/evilpkg/x.py", policy.RULES),
    ("src/moneylab/cli.py", policy.ORDINARY),
    ("src/moneylab/__init__.pyd", policy.RULES), ("src/moneylab/__init__.cp314-win_amd64.pyd", policy.RULES),
    ("src/moneylab/__pycache__/__init__.cpython-314.pyc", policy.RULES), ("src/moneylab/x.so", policy.RULES),
    ("src/moneylab/backtest/__pycache__", policy.RULES),
    ("docs/research_lowturn_preregistration.md", policy.PREREG),
    ("docs/research_v06_preregistration_draft.md", policy.PREREG), ("configs/research_v04.toml", policy.PREREG),
    ("configs/bt4_x.toml", policy.PREREG), ("DOCS/Research_X_Preregistration.md", policy.PREREG),
    (".env.example", policy.ORDINARY), ("src/moneylab/backtest/x.py", policy.ORDINARY),
    ("docs/research_vt_m60_impl_notes.md", policy.ORDINARY), ("tests/test_vt_m60.py", policy.ORDINARY),
    ("data/raw_notes.md", policy.ORDINARY), ("src/moneylab/opsx/y.py", policy.ORDINARY),
    ("docs/requirements.txt", policy.ORDINARY), ("data/processed/unlocked/x", policy.ORDINARY),
    # PR #76 review 8: pytest configuration files that pytest reads before pyproject.toml
    ("pytest.ini", policy.RULES), (".pytest.ini", policy.RULES), ("pytest.toml", policy.RULES),
    (".pytest.toml", policy.RULES), ("tox.ini", policy.RULES), ("setup.cfg", policy.RULES),
    ("docs/pytest.ini.md", policy.ORDINARY),
    # PR #76 review 9: other CI tool configurations, and root modules or packages that shadow the
    # installed tools CI starts with `python -m`
    ("mypy.ini", policy.RULES), (".mypy.ini", policy.RULES), ("ruff.toml", policy.RULES),
    (".ruff.toml", policy.RULES), (".coveragerc", policy.RULES), ("coverage.py", policy.RULES),
    ("pytest.py", policy.RULES), ("conftest.py", policy.RULES), ("coverage/__init__.py", policy.RULES),
    ("tests/conftest.py", policy.ORDINARY), ("scripts/run.py", policy.ORDINARY),
    ("docs/x/__init__.py", policy.ORDINARY),
])
def test_classify(path, cls):
    assert policy.classify(path) == cls


# --------------------------------------------------------------------------- freeze check

def fake_git(diff: str, base_files: set[str], diff_rc: int = 0, tree_rc: int = 0):
    calls: list[list[str]] = []

    def git(args: Sequence[str]) -> subprocess.CompletedProcess[str]:
        calls.append(list(args))
        if args[0] == "diff":
            return done(diff, diff_rc, "bad revision" if diff_rc else "")
        if args[0] == "ls-tree":
            return done(ls_tree(base_files), tree_rc, "fatal: bad object" if tree_rc else "")
        raise AssertionError(args)
    return git, calls


def test_freeze_allows_new_prereg_and_ordinary_changes():
    git, calls = fake_git(raw(("A", "docs/research_new_preregistration.md"), ("M", "src/x.py")), set())
    assert freeze_check.check(MAIN, "HEAD", git) == []
    assert calls[0] == ["diff", "--raw", "-z", "--no-renames", "--no-abbrev", "--no-relative",
                        "--ignore-submodules=none", MAIN, "HEAD"]
    assert ["ls-tree", "-r", "-z", "--name-only", "--full-tree", MAIN] in calls


@pytest.mark.parametrize("status", ["M", "D", "T"])
def test_freeze_blocks_changes_to_existing_prereg(status):
    path = "docs/research_vt_m60_preregistration.md"
    git, _ = fake_git(raw((status, path)), {path})
    problems = freeze_check.check(MAIN, "HEAD", git)
    assert len(problems) == 1 and path in problems[0]


def test_freeze_blocks_draft_and_config_changes():
    git, _ = fake_git(raw(("M", "docs/research_v06_preregistration_draft.md"), ("D", "configs/research_v04.toml")),
                      {"docs/research_v06_preregistration_draft.md", "configs/research_v04.toml"})
    assert len(freeze_check.check(MAIN, "HEAD", git)) == 2


def test_freeze_rename_is_delete_plus_add():
    old, new = "docs/research_a_preregistration.md", "docs/research_b_preregistration.md"
    git, _ = fake_git(raw(("D", old), ("A", new)), {old})
    problems = freeze_check.check(MAIN, "HEAD", git)
    assert len(problems) == 1 and old in problems[0]


def test_freeze_case_variant_of_frozen_file_is_frozen():
    git, _ = fake_git(raw(("A", "Docs/Research_VT_M60_Preregistration.md")),
                      {"docs/research_vt_m60_preregistration.md"})
    assert len(freeze_check.check(MAIN, "HEAD", git)) == 1


@pytest.mark.parametrize("mode", ["120000", "160000"])
def test_freeze_new_prereg_must_be_regular_file(mode):
    git, _ = fake_git(raw(("A", "docs/research_new_preregistration.md", mode)), set())
    problems = freeze_check.check(MAIN, "HEAD", git)
    assert len(problems) == 1 and "regular file" in problems[0]


def test_freeze_tree_lookup_failure_is_an_error_not_absence():
    git, _ = fake_git(raw(("A", "docs/research_new_preregistration.md")), set(), tree_rc=128)
    with pytest.raises(RuntimeError):
        freeze_check.check(MAIN, "HEAD", git)


def test_freeze_main_fails_closed(monkeypatch, capsys):
    def boom(base, head, git=None, repo=None):
        raise RuntimeError("no base commit")
    monkeypatch.setattr(freeze_check, "check", boom)
    assert freeze_check.main(["--base", MAIN]) == 2
    assert "cannot decide" in capsys.readouterr().err


def test_freeze_main_reports_violation(monkeypatch, capsys):
    monkeypatch.setattr(freeze_check, "check", lambda base, head, git=None, repo=None: ["M docs/x: frozen"])
    assert freeze_check.main(["--base", MAIN]) == 1
    assert "frozen" in capsys.readouterr().err


@pytest.mark.parametrize("text", ["M\0a\0D\0", ":100644 100644 x M\0a\0", "garbage\0a\0"])
def test_parse_raw_rejects_odd_output(text):
    with pytest.raises(ValueError):
        freeze_check.parse_raw(text)


def test_freeze_on_real_repo(tmp_path):
    def git(*a: str) -> str:
        return subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True, text=True).stdout.strip()
    git("init", "-q")
    git("config", "user.email", "t@example.invalid")
    git("config", "user.name", "t")
    (tmp_path / "docs").mkdir()
    prereg = tmp_path / "docs" / "research_x_preregistration.md"
    prereg.write_text("v1\n", encoding="utf-8")
    git("add", "docs/research_x_preregistration.md")
    git("commit", "-q", "-m", "freeze")
    base = git("rev-parse", "HEAD")
    (tmp_path / "docs" / "research_y_preregistration.md").write_text("new\n", encoding="utf-8")
    git("add", "docs/research_y_preregistration.md")
    git("commit", "-q", "-m", "add")
    run = lambda args: freeze_check.run_git(args, repo=tmp_path)  # noqa: E731
    assert freeze_check.check(base, "HEAD", run) == []
    prereg.write_text("v2\n", encoding="utf-8")
    git("add", "docs/research_x_preregistration.md")
    git("commit", "-q", "-m", "edit")
    assert len(freeze_check.check(base, "HEAD", run)) == 1
    assert freeze_check.path_in_tree(base, "docs/research_x_preregistration.md", run) is True
    assert freeze_check.path_in_tree(base, "docs/research_y_preregistration.md", run) is False
    with pytest.raises(RuntimeError):
        freeze_check.path_in_tree("f" * 40, "docs/research_x_preregistration.md", run)


def test_freeze_on_real_repo_ignores_replacement_objects(tmp_path):
    def git(*a: str) -> str:
        return subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True, text=True).stdout.strip()
    git("init", "-q")
    git("config", "user.email", "t@example.invalid")
    git("config", "user.name", "t")
    (tmp_path / "docs").mkdir()
    prereg = tmp_path / "docs" / "research_x_preregistration.md"
    prereg.write_text("v1\n", encoding="utf-8")
    git("add", "docs/research_x_preregistration.md")
    git("commit", "-q", "-m", "freeze")
    base = git("rev-parse", "HEAD")
    prereg.write_text("v2\n", encoding="utf-8")
    git("add", "docs/research_x_preregistration.md")
    git("commit", "-q", "-m", "edit")
    head = git("rev-parse", "HEAD")
    git("replace", head, base)  # plain git now sees no change between base and head
    assert git("diff", "--name-only", base, head) == ""
    run = lambda args: freeze_check.run_git(args, repo=tmp_path)  # noqa: E731
    assert len(freeze_check.check(base, head, run)) == 1


def test_freeze_on_real_repo_from_a_subdirectory_with_relative_diff(tmp_path):
    def git(*a: str) -> str:
        return subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True, text=True).stdout.strip()
    git("init", "-q")
    git("config", "user.email", "t@example.invalid")
    git("config", "user.name", "t")
    git("config", "diff.relative", "true")
    (tmp_path / "docs").mkdir()
    (tmp_path / "src").mkdir()
    prereg = tmp_path / "docs" / "research_x_preregistration.md"
    prereg.write_text("v1\n", encoding="utf-8")
    (tmp_path / "src" / "a.py").write_text("x\n", encoding="utf-8")
    git("add", "docs/research_x_preregistration.md", "src/a.py")
    git("commit", "-q", "-m", "freeze")
    base = git("rev-parse", "HEAD")
    prereg.write_text("v2\n", encoding="utf-8")
    git("add", "docs/research_x_preregistration.md")
    git("commit", "-q", "-m", "edit")
    sub = tmp_path / "src"
    assert subprocess.run(["git", "-C", str(sub), "diff", "--name-only", base, "HEAD"],
                          capture_output=True, text=True).stdout.strip() == ""  # what plain git shows from src/
    run = lambda args: freeze_check.run_git(args, repo=sub)  # noqa: E731
    problems = freeze_check.check(base, "HEAD", run)
    assert len(problems) == 1 and "docs/research_x_preregistration.md" in problems[0]


def test_blob_id_matches_git_and_ignores_clean_filters(tmp_path):
    """G1 hashes the bytes itself: a clean filter can make git hash-object and git status agree with
    HEAD while the file on disk differs."""
    def git(*a: str) -> str:
        return subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True, text=True).stdout.strip()
    git("init", "-q")
    git("config", "user.email", "t@example.invalid")
    git("config", "user.name", "t")
    (tmp_path / "src" / "moneylab").mkdir(parents=True)
    f = tmp_path / "src" / "moneylab" / "__init__.py"
    f.write_bytes(b"x = 1\n")
    git("add", "src/moneylab/__init__.py")
    git("commit", "-q", "-m", "base")
    rel = "src/moneylab/__init__.py"
    assert agent_merge.blob_id(f.read_bytes()) == git("rev-parse", f"HEAD:{rel}")
    assert agent_merge.blob_id(b"x = 1\n") == git("hash-object", "--no-filters", str(f))
    # a clean filter that always yields the committed text
    (tmp_path / ".git" / "info").mkdir(exist_ok=True)
    (tmp_path / ".git" / "info" / "attributes").write_text("*.py filter=same\n", encoding="utf-8")
    git("config", "filter.same.clean", "printf 'x = 1\\n'")
    f.write_bytes(b"x = 2\n")
    assert git("hash-object", f"--path={rel}", str(f)) == git("rev-parse", f"HEAD:{rel}")  # fooled
    assert agent_merge.blob_id(f.read_bytes()) != git("rev-parse", f"HEAD:{rel}")  # not fooled


def test_gate_refuses_a_non_isolated_command_line(tmp_path):
    import os
    import sys
    env = {**os.environ, "PYTHONPATH": str(Path(agent_merge.__file__).parents[2])}
    r = subprocess.run([sys.executable, "-m", "moneylab.ops.agent_merge", "--pr", "1", "--head", "a" * 40,
                        "--codex-output", "x", "--dry-run"], capture_output=True, text=True, env=env, cwd=tmp_path)
    assert r.returncode == 2 and "isolated mode" in r.stderr


@pytest.mark.parametrize("ignore", ["all", "dirty", "untracked"])
def test_real_repo_gitlink_is_listed_even_when_config_ignores_submodules(tmp_path, ignore):
    def git(*a: str) -> str:
        return subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True, text=True).stdout.strip()
    git("init", "-q")
    git("config", "user.email", "t@example.invalid")
    git("config", "user.name", "t")
    git("config", "diff.ignoreSubmodules", ignore)
    (tmp_path / "a.py").write_text("x\n", encoding="utf-8")
    git("add", "a.py")
    git("commit", "-q", "-m", "base")
    base = git("rev-parse", "HEAD")
    # an ordinary change next to an added gitlink
    (tmp_path / "a.py").write_text("y\n", encoding="utf-8")
    git("add", "a.py")
    git("update-index", "--add", "--cacheinfo", f"160000,{base},vendor/sub")
    git("commit", "-q", "-m", "gitlink")
    added = git("rev-parse", "HEAD")
    # a changed gitlink, then a deleted one
    git("update-index", "--cacheinfo", f"160000,{added},vendor/sub")
    git("commit", "-q", "-m", "move gitlink")
    moved = git("rev-parse", "HEAD")
    git("update-index", "--force-remove", "vendor/sub")
    git("commit", "-q", "-m", "drop gitlink")
    run = lambda args: freeze_check.run_git(args, repo=tmp_path)  # noqa: E731
    found = {c.path: (c.status, c.old_mode, c.new_mode) for c in freeze_check.changes_between(base, added, run)}
    assert found["vendor/sub"] == ("A", "000000", "160000") and "a.py" in found
    found = {c.path: (c.status, c.old_mode, c.new_mode) for c in freeze_check.changes_between(added, moved, run)}
    assert found["vendor/sub"][1:] == ("160000", "160000")
    found = {c.path: (c.status, c.old_mode, c.new_mode) for c in freeze_check.changes_between(moved, "HEAD", run)}
    assert found["vendor/sub"] == ("D", "160000", "000000")


def test_freeze_main_passes_repo(monkeypatch):
    seen = {}
    monkeypatch.setattr(freeze_check, "check", lambda base, head, git=None, repo=None: seen.update(repo=repo) or [])
    assert freeze_check.main(["--base", MAIN, "--repo", "C:/somewhere"]) == 0
    assert seen["repo"] == Path("C:/somewhere")


def _exe(d: Path, name: str) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    f = d / (name + (".EXE" if freeze_check.os.name == "nt" else ""))
    f.write_bytes(b"")
    return f


def test_trusted_executable_skips_cwd_relative_and_checkout(tmp_path, monkeypatch):
    cwd, repo, good = tmp_path / "cwd", tmp_path / "repo", tmp_path / "tools"
    _exe(cwd, "git")
    _exe(repo / "bin", "git")
    want = _exe(good, "git")
    monkeypatch.chdir(cwd)
    monkeypatch.setenv("PATHEXT", ".COM;.EXE")
    monkeypatch.setenv("PATH", freeze_check.os.pathsep.join([str(cwd), "bin", str(repo / "bin"), "", str(good)]))
    assert Path(freeze_check.trusted_executable("git", [repo])) == want


def test_trusted_executable_missing_is_an_error(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(RuntimeError):
        freeze_check.trusted_executable("git")


def test_default_run_starts_git_by_absolute_path(monkeypatch):
    seen = {}
    monkeypatch.setattr(agent_merge, "trusted_executable", lambda name: "C:/trusted/" + name + ".exe")
    monkeypatch.setattr(agent_merge.subprocess, "run", lambda cmd, **kw: seen.update(cmd=cmd) or done())
    agent_merge.default_run(["git", "status"])
    assert seen["cmd"] == ["C:/trusted/git.exe", "status"]


# --------------------------------------------------------------------------- merge gate

class FakeWorld:
    """Answers the git and gh calls the gate makes; each field can be changed per test."""

    def __init__(self, tmp_path: Path):
        self.root = tmp_path / "main"
        self.root.mkdir()
        ops = self.root / "src" / "moneylab" / "ops"
        self.modules = [ops / name for name in agent_merge.GATE_MODULES]
        self.origin = "https://github.com/swk3169/MoneyLab.git"
        self.status = ""
        self.replace_refs = ""
        self.ls_files_v = "H src/moneylab/ops/agent_merge.py\nH README.md\n"
        for rel in agent_merge.TRUSTED_FILES:  # the committed bytes, checked out with CRLF
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_bytes(b"code = 1\r\n")
        self.head_rev = MAIN
        self.main_revs = [MAIN]  # successive answers for refs/remotes/origin/main; the last one repeats
        self.last_main = MAIN
        self.gh_main: str | None = None  # GitHub's main; None = same as the local answer
        self.pr = {"state": "OPEN", "isDraft": False, "baseRefName": "main", "headRefOid": HEAD,
                   "mergeable": "MERGEABLE", "headRefName": "agent/x"}
        self.runs = [self.wf_run(9, "2026-12-20T10:00:00Z")]
        self.jobs = [{"name": "pytest", "head_sha": HEAD, "status": "completed", "conclusion": "success",
                      "steps": [{"name": "Set up job", "status": "completed", "conclusion": "success"},
                                {"name": "Freeze check (preregistrations, validator from the base commit)",
                                 "status": "completed", "conclusion": "success"}]},
                     {"name": "pytest-linux-experimental", "head_sha": HEAD, "status": "completed",
                      "conclusion": "failure"}]
        self.fetched = HEAD
        self.merge_tree = done(TREE + "\n")
        self.diff = raw(("M", "src/moneylab/backtest/x.py"))
        self.on_main: set[str] = set()
        self.tree_rc = 0
        self.codex = tmp_path / "codex.txt"
        self.codex.write_text(f"Reviewed head: {HEAD}\n\nno findings\n\nAPPROVE\n", encoding="utf-8")
        self.comments: list[dict] = []
        self.add_review()
        self.merge_rc = 0
        self.merged = False
        self.comment_rc = 0
        self.merge_oid: str | None = MERGE
        self.runs_total: int | None = None
        self.jobs_total: int | None = None
        self.calls: list[list[str]] = []
        self.log = tmp_path / "state" / "ops_log.jsonl"

    def wf_run(self, rid: int, created: str, **kw) -> dict:
        r = {"id": rid, "path": agent_merge.WORKFLOW_PATH, "head_sha": HEAD, "event": "pull_request",
             "repository": {"full_name": "swk3169/MoneyLab"},
             "pull_requests": [{"number": 77, "base": {"ref": "main", "sha": MAIN}}],
             "status": "completed", "conclusion": "success", "created_at": created, "run_attempt": 1}
        r.update(kw)
        return r

    def digest(self) -> str:
        return hashlib.sha256(self.codex.read_bytes()).hexdigest()

    def add_review(self, head: str = HEAD, digest: str | None = None, verdict: str = "APPROVE",
                   body: str | None = None, created: str | None = None):
        n = len(self.comments) + 1
        self.comments.append({"id": n, "created_at": created or f"2026-12-20T11:{n:02d}:00Z",
                              "body": body or f"CODEX-REVIEW v1 head={head} sha256={digest or self.digest()} verdict={verdict}"})

    def __call__(self, args: Sequence[str]) -> subprocess.CompletedProcess[str]:
        a = list(args)
        self.calls.append(a)
        if a[0] == "git":
            assert a[1:3] == ["--no-replace-objects", "-C"], a
            sub = a[4:]
            if sub[:2] == ["remote", "get-url"]:
                return done(self.origin + "\n")
            if sub[0] == "fetch":
                return done()
            if sub[:1] == ["status"]:
                return done(self.status)
            if sub[:1] == ["for-each-ref"]:
                return done(self.replace_refs)
            if sub[:2] == ["ls-files", "-v"]:
                return done(self.ls_files_v)
            if sub[:1] == ["rev-parse"] and sub[-1].startswith("HEAD:"):
                return done(agent_merge.blob_id(b"code = 1\n") + "\n")
            if sub[:1] == ["rev-parse"]:
                if sub[-1] == agent_merge.MAIN_REF + "^{commit}":
                    self.last_main = self.main_revs.pop(0) if len(self.main_revs) > 1 else self.main_revs[0]
                    return done(self.last_main + "\n")
                return done({"HEAD^{commit}": self.head_rev, "FETCH_HEAD": self.fetched,
                             "--show-toplevel": str(self.root)}[sub[-1]] + "\n")
            if sub[:1] == ["merge-tree"]:
                return self.merge_tree
            if sub[:1] == ["diff"]:
                return done(self.diff)
            if sub[:1] == ["ls-tree"]:
                return done(ls_tree(self.on_main), self.tree_rc)
        if a[:3] == ["gh", "pr", "view"]:
            fields = a[a.index("--json") + 1]
            if "mergeCommit" in fields:
                return done(json.dumps({"state": "MERGED" if self.merged else "OPEN",
                                        "mergeCommit": {"oid": self.merge_oid}}))
            return done(json.dumps(self.pr))
        if a[:2] == ["gh", "api"]:
            if "--paginate" in a:
                return done("".join(json.dumps(c) + "\n" for c in self.comments))
            if a[2].endswith("/git/ref/heads/main"):
                return done(json.dumps({"ref": "refs/heads/main",
                                        "object": {"sha": self.gh_main or self.last_main, "type": "commit"}}))
            if "/jobs" in a[2]:
                total = len(self.jobs) if self.jobs_total is None else self.jobs_total
                return done(json.dumps({"total_count": total, "jobs": self.jobs}))
            total = len(self.runs) if self.runs_total is None else self.runs_total
            return done(json.dumps({"total_count": total, "workflow_runs": self.runs}))
        if a[:3] == ["gh", "pr", "merge"]:
            self.merged = self.merge_rc == 0
            return done(rc=self.merge_rc, stderr="merge refused" if self.merge_rc else "")
        if a[:3] == ["gh", "pr", "comment"]:
            return done(rc=self.comment_rc)
        raise AssertionError(f"unexpected call {a}")

    def argv(self, *extra: str) -> list[str]:
        return ["--pr", "77", "--head", HEAD, "--codex-output", str(self.codex), "--root", str(self.root), *extra]

    def main(self, *extra: str) -> int:
        return agent_merge.main(self.argv(*extra), run=self, module_files=self.modules, log_path=self.log)


@pytest.fixture
def world(tmp_path):
    return FakeWorld(tmp_path)


def test_gate_merges_when_all_checks_pass(world, capsys):
    assert world.main() == 0
    assert world.merged
    merge_call = next(c for c in world.calls if c[:3] == ["gh", "pr", "merge"])
    assert merge_call == ["gh", "pr", "merge", "77", "-R", agent_merge.REPO, "--merge", "--match-head-commit", HEAD]
    record = json.loads(world.log.read_text(encoding="utf-8").splitlines()[-1])
    assert record["merge_commit"] == MERGE and record["codex_sha256"] == world.digest()
    assert record["base"] == MAIN and record["ci_run"] == 9 and record["ci_base"] == MAIN
    assert record["checks"] == ["G1", "G2", "G3", "G4", "G5"] and record["freeze"] == []
    comment = next(c for c in world.calls if c[:3] == ["gh", "pr", "comment"])
    assert comment[-1].startswith("AGENT-MERGE v1")
    assert ["git", "--no-replace-objects", "-C", str(world.root), "merge-tree", "--write-tree", MAIN, HEAD] in world.calls
    assert "merged PR #77" in capsys.readouterr().out


def test_dry_run_never_merges(world, capsys):
    assert world.main("--dry-run") == 0
    assert not world.merged and not world.log.exists()
    assert not any(c[:3] in (["gh", "pr", "merge"], ["gh", "pr", "comment"]) for c in world.calls)
    assert "DRY RUN" in capsys.readouterr().out


@pytest.mark.parametrize("path", [
    "CLAUDE.md", "AGENTS.md", ".claude/hooks/guard.py", ".claude/settings.json", ".github/workflows/ci-tests.yml",
    "src/moneylab/ops/extra.py", "requirements-extra.txt", "src/moneylab/__init__.py", "src/sitecustomize.py",
    "docs/tasks/X-1/WORK_ORDER.md", "pyproject.toml", "tools/run.cmd",
])
def test_rule_file_pr_is_merged_and_named_in_the_record(world, path):
    # user decision 2026-12-21: the agent merges rule-file PRs through the same gate (CI + Codex APPROVE)
    world.diff = raw(("M", path), ("A", "src/moneylab/research/x.py"))
    assert world.main() == 0 and world.merged
    record = json.loads(world.log.read_text(encoding="utf-8"))
    assert record["rule_files"] == [path]
    comment = next(c for c in world.calls if c[:3] == ["gh", "pr", "comment"])
    assert f"rule_files: ['{path}']" in comment[-1]


def test_deleting_a_compiled_file_is_merged(world):
    world.diff = raw(("D", "tools/old.exe"))
    assert world.main() == 0


def test_binary_refusal_is_by_name_not_content(world):
    # PR #76 review 12 F17: G5 refuses the named binary/compiled classes only; another binary name is
    # left to the Codex review (docs/agent_workflow.md G5)
    from moneylab.ops import policy
    assert policy.unreviewable("tools/x.exe") and policy.unreviewable("a/__pycache__/m.txt")
    assert not policy.unreviewable("assets/model.bin")
    world.diff = raw(("A", "assets/model.bin"))
    assert world.main() == 0 and world.merged


def test_ordinary_pr_records_no_rule_files(world):
    assert world.main() == 0
    assert json.loads(world.log.read_text(encoding="utf-8"))["rule_files"] == []


def test_new_prereg_is_merged_and_logged_as_freeze(world):
    world.diff = raw(("A", "docs/research_lowturn_preregistration.md"))
    assert world.main() == 0
    record = json.loads(world.log.read_text(encoding="utf-8"))
    assert record["freeze"] == ["docs/research_lowturn_preregistration.md"]


def test_older_ci_base_is_accepted_and_recorded(world):
    world.runs[0]["pull_requests"] = [{"number": 77, "base": {"ref": "main", "sha": "e" * 40}}]
    assert world.main() == 0
    assert json.loads(world.log.read_text(encoding="utf-8"))["ci_base"] == "e" * 40


def test_git_runs_at_the_repository_root_after_g1(world, tmp_path):
    sub = world.root / "src"  # FakeWorld already wrote the trusted files under it
    assert sub.is_dir()
    gate = agent_merge.Gate(77, HEAD, world.codex, sub, world, log_path=world.log)
    gate.g1_clean_main(world.modules)
    assert gate.root == world.root.resolve()
    gate.g5_paths()
    diff = next(c for c in world.calls if c[4:5] == ["diff"])
    assert diff[3] == str(world.root.resolve()) and "--no-relative" in diff


def test_ssh_origin_is_accepted(world):
    world.origin = "git@github.com:swk3169/MoneyLab.git"
    assert world.main("--dry-run") == 0


def _refused(world, capsys, fragment: str) -> None:
    assert world.main() == 1
    assert not world.merged and not world.log.exists()
    assert not any(c[:3] == ["gh", "pr", "merge"] for c in world.calls)
    err = capsys.readouterr().err
    assert "NOT MERGED" in err and fragment in err, err


def _second_run(w, **kw):
    w.runs.append(w.wf_run(10, "2026-12-20T12:00:00Z", **kw))


@pytest.mark.parametrize("change, fragment", [
    (lambda w: setattr(w, "origin", "https://github.com/someone/fork.git"), "G1: origin is"),
    (lambda w: setattr(w, "origin", "https://evil.example/swk3169/MoneyLab.git"), "G1: origin is"),
    (lambda w: setattr(w, "origin", "git@evil.example:swk3169/MoneyLab.git"), "G1: origin is"),
    (lambda w: setattr(w, "gh_main", "e" * 40), "is not GitHub's main"),
    (lambda w: setattr(w, "status", " M src/x.py\n"), "G1: the gate checkout has uncommitted"),
    (lambda w: setattr(w, "status", "?? src/moneylab/ops/evil.py\n"), "G1: the gate checkout has uncommitted"),
    (lambda w: setattr(w, "replace_refs", "refs/replace/" + HEAD + "\n"), "G1: the gate checkout has git replacement"),
    (lambda w: setattr(w, "head_rev", "e" * 40), "G1: checkout HEAD"),
    (lambda w: setattr(w, "ls_files_v", "S src/moneylab/ops/policy.py\n"), "G1: files are hidden from git status"),
    (lambda w: setattr(w, "ls_files_v", "h src/moneylab/ops/agent_merge.py\n"), "G1: files are hidden from git status"),
    (lambda w: (w.root / "src/moneylab/ops/policy.py").write_bytes(b"code = 2\n"), "policy.py on disk is not the committed"),
    (lambda w: (w.root / "src/moneylab/__init__.py").write_bytes(b"code = 1\n\n"), "__init__.py on disk is not the committed"),
    (lambda w: (w.root / "src/moneylab/ops/__init__.py").unlink(), "cannot read src/moneylab/ops/__init__.py"),
    (lambda w: setattr(w, "modules", [w.root.parent / "elsewhere" / "agent_merge.py", *w.modules[1:]]),
     "G1: the gate code"),
    (lambda w: setattr(w, "modules", w.modules[:2]), "G1: the gate code"),
    (lambda w: w.pr.update(state="CLOSED"), "G2: PR state"),
    (lambda w: w.pr.update(isDraft=True), "G2: PR is a draft"),
    (lambda w: w.pr.update(baseRefName="release"), "G2: PR targets"),
    (lambda w: w.pr.update(headRefOid="f" * 40), "G2: PR head"),
    (lambda w: w.pr.update(mergeable="CONFLICTING"), "G2: GitHub reports"),
    (lambda w: w.pr.update(mergeable="UNKNOWN"), "G2: GitHub reports"),
    (lambda w: setattr(w, "runs", []), "G3: no"),
    (lambda w: w.runs[0].update(path=".github/workflows/other.yml"), "G3: no"),
    (lambda w: w.runs[0].update(event="push"), "G3: no"),
    (lambda w: w.runs[0].update(head_sha="f" * 40), "G3: no"),
    (lambda w: w.runs[0].update(pull_requests=[{"number": 5}]), "G3: no"),
    (lambda w: w.runs[0].update(repository={"full_name": "someone/fork"}), "G3: no"),
    (lambda w: w.runs[0].update(pull_requests=[{"number": 77, "base": {"ref": "release"}}]), "G3: no"),
    (lambda w: w.runs[0].update(pull_requests=[{"number": 77}]), "G3: no"),
    (lambda w: w.runs[0].update(pull_requests=[{"number": 77, "base": {"ref": "main"}}]), "one full base SHA"),
    (lambda w: w.runs[0].update(pull_requests=[{"number": 77, "base": {"ref": "main", "sha": "abc"}}]),
     "one full base SHA"),
    (lambda w: w.runs[0].update(pull_requests=[{"number": 77, "base": {"ref": "main", "sha": MAIN}},
                                               {"number": 77, "base": {"ref": "main", "sha": "e" * 40}}]),
     "one full base SHA"),
    (lambda w: setattr(w, "runs_total", 101), "G3: more workflow runs"),
    (lambda w: setattr(w, "jobs_total", 101), "G3: more jobs"),
    (lambda w: w.jobs[0].update(steps=w.jobs[0]["steps"][:1]), "`Freeze check` step"),
    (lambda w: w.jobs[0]["steps"][1].update(conclusion="skipped"), "`Freeze check` step"),
    (lambda w: w.jobs[0].update(steps=w.jobs[0]["steps"] + w.jobs[0]["steps"][1:]), "`Freeze check` step"),
    (lambda w: w.runs[0].update(status="in_progress"), "G3: the newest ci-tests run"),
    (lambda w: _second_run(w, status="queued", conclusion=None), "G3: the newest ci-tests run"),
    (lambda w: w.jobs[0].update(conclusion="failure"), "G3: `pytest` job"),
    (lambda w: w.jobs[0].update(head_sha="f" * 40), "G3: `pytest` job"),
    (lambda w: setattr(w, "jobs", w.jobs[1:]), "G3: expected one `pytest` job"),
    (lambda w: setattr(w, "jobs", w.jobs + w.jobs[:1]), "G3: expected one `pytest` job"),
    (lambda w: setattr(w, "fetched", "f" * 40), "G5: fetched PR head"),
    (lambda w: setattr(w, "merge_tree", done("CONFLICT (content)\n", rc=1)), "G5: the PR does not merge cleanly"),
    (lambda w: setattr(w, "diff", ""), "G5: the PR changes no file"),
    (lambda w: setattr(w, "diff", "garbage\0x\0"), "G5: unexpected"),
    # user decision 2026-12-21: rule files merge under the same checks; compiled files a review cannot read do not
    (lambda w: setattr(w, "diff", raw(("A", "git.exe"))), "binary or compiled"),
    (lambda w: setattr(w, "diff", raw(("A", "bin/a.DLL"))), "binary or compiled"),
    (lambda w: setattr(w, "diff", raw(("M", "src/moneylab/x.cp314-win_amd64.pyd"))), "binary or compiled"),
    (lambda w: setattr(w, "diff", raw(("A", "src/moneylab/__pycache__/x.cpython-314.pyc"))), "binary or compiled"),
    (lambda w: setattr(w, "diff", raw(("A", "lib/x.so.1"))), "binary or compiled"),
    (lambda w: setattr(w, "diff", raw(("M", "CLAUDE.md"), ("A", "tools/a.exe"))), "binary or compiled"),
    (lambda w: setattr(w, "diff", raw(("A", ".env.local/key"))), "raw, locked or secret"),
    (lambda w: setattr(w, "diff", raw(("T", "docs/link.md", "100644", "120000"))), "changes or removes a link"),
    (lambda w: setattr(w, "diff", raw(("D", "vendor/lib", "000000", "160000"))), "changes or removes a link"),
    (lambda w: setattr(w, "diff", raw(("A", "data/raw/upbit/x.json"))), "raw, locked or secret"),
    (lambda w: setattr(w, "diff", raw(("A", "data/raw"))), "raw, locked or secret"),
    (lambda w: setattr(w, "diff", raw(("A", "docs/link.md", "120000"))), "link or submodule"),
    (lambda w: setattr(w, "diff", raw(("A", "vendor/lib", "160000"))), "link or submodule"),
    (lambda w: setattr(w, "diff", raw(("A", "docs/research_new_preregistration.md", "120000"))), "link or submodule"),
    (lambda w: setattr(w, "diff", raw(("M", "docs/research_vt_m60_preregistration.md"))), "already on main"),
    (lambda w: setattr(w, "diff", raw(("D", "docs/research_vt_m60_preregistration.md"))), "already on main"),
])
def test_gate_refuses(world, capsys, change, fragment):
    change(world)
    _refused(world, capsys, fragment)


def test_added_prereg_that_main_already_has_is_refused(world, capsys):
    path = "docs/research_lowturn_preregistration.md"
    world.diff = raw(("A", path))
    world.on_main = {path}
    _refused(world, capsys, "already on main")


def test_prereg_lookup_failure_refuses(world, capsys):
    world.diff = raw(("A", "docs/research_lowturn_preregistration.md"))
    world.tree_rc = 128
    _refused(world, capsys, "cannot tell whether")


def test_main_moving_during_checks_refuses(world, capsys):
    world.main_revs = [MAIN, "e" * 40]
    _refused(world, capsys, "main moved")


@pytest.mark.parametrize("text", [
    "APPROVE\n",
    f"compared with {HEAD}\nAPPROVE\n",  # an incidental mention is not the reviewed head
    f"Reviewed head: {HEAD}0\nAPPROVE\n",
    f"Reviewed head: {HEAD[:12]}\nAPPROVE\n",
    f"Reviewed head: {'f' * 40}\nprevious head {HEAD}\nAPPROVE\n",
    f"Reviewed head: {HEAD}\nReviewed head: {'f' * 40}\nAPPROVE\n",
    f"Reviewed head: {HEAD}\nReviewed head: {HEAD}\nAPPROVE\n",
])
def test_codex_output_needs_one_reviewed_head_line(world, capsys, text):
    world.codex.write_text(text, encoding="utf-8")
    world.comments = []
    world.add_review()
    _refused(world, capsys, "exactly one `Reviewed head:")


def test_markdown_reviewed_head_is_accepted(world):
    world.codex.write_text(f"**Reviewed head:** `{HEAD}`\nbase {'f' * 40}\n\nAPPROVE\n", encoding="utf-8")
    world.comments = []
    world.add_review()
    assert world.main() == 0


@pytest.mark.parametrize("text", [
    f"Reviewed head: {HEAD}\nCHANGES_REQUESTED\n",
    f"Reviewed head: {HEAD}\nAPPROVE_FOR_USER_REVIEW\n",
    f"Reviewed head: {HEAD}\nAPPROVE\nlater a problem was found\n",
    f"Reviewed head: {HEAD}\n> APPROVE\n",
    f"Reviewed head: {HEAD}\nAPPROVE.\n",
    f"Reviewed head: {HEAD}\n**APPROVE**\n",
    f"Reviewed head: {HEAD}\n*APPROVE\n",
    f"Reviewed head: {HEAD}\n`APPROVE`\n",
    f"Reviewed head: {HEAD}\nno verdict here\n",
])
def test_codex_output_must_end_in_exact_approve(world, capsys, text):
    world.codex.write_text(text, encoding="utf-8")
    world.comments = []
    world.add_review()
    _refused(world, capsys, "G4: the Codex output's last line")


def test_approve_with_surrounding_blank_lines_is_accepted(world):
    world.codex.write_text(f"Reviewed head: {HEAD}\n\n  APPROVE  \n\n", encoding="utf-8")
    world.comments = []
    world.add_review()
    assert world.main() == 0


def test_review_comment_required(world, capsys):
    world.comments = [{"id": 1, "created_at": "2026-12-20T11:00:00Z", "body": "looks good"}]
    _refused(world, capsys, "no `CODEX-REVIEW v1` comment")


def test_newest_review_must_be_for_head(world, capsys):
    world.add_review(head="f" * 40)
    _refused(world, capsys, "newest Codex review is for")


def test_newest_review_is_by_time_not_list_order(world, capsys):
    world.add_review(head="f" * 40, created="2026-12-20T12:00:00Z")
    world.comments.reverse()  # the API returned the newer comment first
    _refused(world, capsys, "newest Codex review is for")


def test_malformed_newest_review_refuses(world, capsys):
    world.add_review(body=f"CODEX-REVIEW v1 head={HEAD} sha256={world.digest()} verdict=APPROVE extra")
    _refused(world, capsys, "not a well-formed record")


def test_quoted_review_inside_discussion_is_not_a_record(world, capsys):
    world.comments = [{"id": 1, "created_at": "2026-12-20T11:00:00Z",
                       "body": f"see: CODEX-REVIEW v1 head={HEAD} sha256={world.digest()} verdict=APPROVE"}]
    _refused(world, capsys, "no `CODEX-REVIEW v1` comment")


def test_review_hash_must_match_file(world, capsys):
    world.comments = []
    world.add_review(digest="0" * 64)
    _refused(world, capsys, "SHA-256 does not match")


def test_file_changed_after_review_is_refused(world, capsys):
    world.codex.write_text(f"Reviewed head: {HEAD}\nedited later\nAPPROVE\n", encoding="utf-8")
    _refused(world, capsys, "SHA-256 does not match")


@pytest.mark.parametrize("verdict", ["CHANGES_REQUESTED", "APPROVE_FOR_USER_REVIEW"])
def test_review_comment_verdict_must_be_approve(world, capsys, verdict):
    world.comments = []
    world.add_review(verdict=verdict)
    _refused(world, capsys, "comment's verdict")


def test_missing_codex_file(world, capsys):
    world.codex.unlink()
    _refused(world, capsys, "cannot read the Codex output")


def test_short_head_rejected(world, capsys):
    assert agent_merge.main(["--pr", "77", "--head", "abc123", "--codex-output", str(world.codex)], run=world) == 1
    assert world.calls == []


def test_command_failure_stops(world, capsys):
    def failing(args):
        if list(args)[:3] == ["gh", "pr", "view"]:
            return done(rc=1, stderr="HTTP 502")
        return world(args)
    assert agent_merge.main(world.argv(), run=failing, module_files=world.modules, log_path=world.log) == 1
    assert not world.merged
    assert "command failed" in capsys.readouterr().err


def test_internal_error_before_merge_fails_closed(world, capsys):
    def broken(args):
        raise OSError("gh not found")
    assert agent_merge.main(world.argv(), run=broken, module_files=world.modules, log_path=world.log) == 2
    assert "NOT MERGED. internal error" in capsys.readouterr().err


def test_refused_merge_call_is_not_merged(world, capsys):
    world.merge_rc = 1
    assert world.main() == 1
    assert not world.log.exists()
    assert "gh pr merge failed" in capsys.readouterr().err


def test_merge_not_confirmed_is_incomplete(world, capsys):
    original = world.__call__

    def no_merge(args):
        if list(args)[:3] == ["gh", "pr", "merge"]:
            return done()
        return original(args)
    assert agent_merge.main(world.argv(), run=no_merge, module_files=world.modules, log_path=world.log) == 3
    assert "MERGE INCOMPLETE" in capsys.readouterr().err


def test_merged_without_merge_commit_sha_is_incomplete(world, capsys):
    world.merge_oid = None
    assert world.main() == 3
    assert world.merged and not world.log.exists()
    assert "no merge commit SHA" in capsys.readouterr().err


def test_main_moving_on_github_before_merge_refuses(world, capsys):
    original = world.__call__
    state = {"n": 0}

    def moving(args):
        a = list(args)
        if a[:2] == ["gh", "api"] and a[2].endswith("/git/ref/heads/main"):
            state["n"] += 1
            if state["n"] > 1:
                return done(json.dumps({"object": {"sha": "e" * 40}}))
        return original(args)
    assert agent_merge.main(world.argv(), run=moving, module_files=world.modules, log_path=world.log) == 1
    assert not world.merged
    assert "is not GitHub's main" in capsys.readouterr().err


def test_log_option_is_not_on_the_command_line(world):
    with pytest.raises(SystemExit):
        agent_merge.main([*world.argv(), "--log", "elsewhere.jsonl"], run=world, module_files=world.modules)
    assert not world.merged


def test_log_failure_after_merge_is_incomplete(world, capsys):
    world.log = world.codex / "ops_log.jsonl"  # parent is a file, so the log cannot be written
    assert world.main() == 3
    assert world.merged
    assert "ops log was not written" in capsys.readouterr().err


def test_comment_failure_after_merge_is_incomplete(world, capsys):
    world.comment_rc = 1
    assert world.main() == 3
    assert world.log.exists()
    assert "PR comment failed" in capsys.readouterr().err


def test_crash_after_merge_call_is_incomplete(world, capsys):
    original = world.__call__

    def crash(args):
        if list(args)[:3] == ["gh", "pr", "merge"]:
            raise OSError("connection reset")
        return original(args)
    assert agent_merge.main(world.argv(), run=crash, module_files=world.modules, log_path=world.log) == 3
    assert "MERGE INCOMPLETE" in capsys.readouterr().err


def test_default_module_files_are_the_ops_package():
    names = sorted(p.name for p in agent_merge._module_files())
    assert names == sorted(agent_merge.GATE_MODULES)


def test_required_lint_pins_its_configuration():
    # PR #76 review 10: a ruff.toml nested under src/ or tests/ is an ordinary file; ruff would use
    # it for the files below it unless the required step names the configuration
    workflow = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "ci-tests.yml"
    lines = [x for x in workflow.read_text(encoding="utf-8").splitlines() if "-m ruff check" in x]
    assert lines and all("--config pyproject.toml" in x for x in lines)
    # PR #76 review 11: an .ignore or .gitignore file under src/ or tests/ cannot exclude files either
    assert all("--no-respect-gitignore" in x for x in lines)
