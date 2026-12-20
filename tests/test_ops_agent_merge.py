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
BASE = "c" * 40
MERGE = "d" * 40


def done(stdout: str = "", rc: int = 0, stderr: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess([], rc, stdout, stderr)


def ns(*changes: tuple[str, str]) -> str:
    return "".join(f"{s}\0{p}\0" for s, p in changes)


# --------------------------------------------------------------------------- policy

@pytest.mark.parametrize("path, cls", [
    ("CLAUDE.md", policy.RULES), ("AGENTS.md", policy.RULES), ("docs/agent_workflow.md", policy.RULES),
    (".claude/hooks/guard.py", policy.RULES), (".claude/settings.json", policy.RULES),
    (".github/workflows/ci-tests.yml", policy.RULES), ("src/moneylab/ops/agent_merge.py", policy.RULES),
    ("tests/test_agent_guard.py", policy.RULES), ("docs/tasks/X-1/WORK_ORDER.md", policy.RULES),
    (".\\Claude.MD", policy.RULES), ("pyproject.toml", policy.RULES),
    ("data/raw/upbit/x.json", policy.RAW), ("data/processed/r/locked/test.parquet", policy.RAW),
    (".env", policy.RAW), (".env.local", policy.RAW),
    ("docs/research_lowturn_preregistration.md", policy.PREREG),
    ("docs/research_v06_preregistration_draft.md", policy.PREREG), ("configs/research_v04.toml", policy.PREREG),
    ("configs/bt4_x.toml", policy.PREREG), ("DOCS/Research_X_Preregistration.md", policy.PREREG),
    (".env.example", policy.ORDINARY), ("src/moneylab/backtest/x.py", policy.ORDINARY),
    ("docs/research_vt_m60_impl_notes.md", policy.ORDINARY), ("tests/test_vt_m60.py", policy.ORDINARY),
])
def test_classify(path, cls):
    assert policy.classify(path) == cls


# --------------------------------------------------------------------------- freeze check

def fake_git(diff: str, base_files: set[str], diff_rc: int = 0):
    calls: list[list[str]] = []

    def git(args: Sequence[str]) -> subprocess.CompletedProcess[str]:
        calls.append(list(args))
        if args[0] == "diff":
            return done(diff, diff_rc, "bad revision" if diff_rc else "")
        if args[0] == "cat-file":
            return done(rc=0 if args[2].split(":", 1)[1] in base_files else 1)
        raise AssertionError(args)
    return git, calls


def test_freeze_allows_new_prereg_and_ordinary_changes():
    git, calls = fake_git(ns(("A", "docs/research_new_preregistration.md"), ("M", "src/x.py")), set())
    assert freeze_check.check(BASE, "HEAD", git) == []
    assert calls[0] == ["diff", "--name-status", "--no-renames", "-z", BASE, "HEAD"]


@pytest.mark.parametrize("status", ["M", "D", "T"])
def test_freeze_blocks_changes_to_existing_prereg(status):
    path = "docs/research_vt_m60_preregistration.md"
    git, _ = fake_git(ns((status, path)), {path})
    problems = freeze_check.check(BASE, "HEAD", git)
    assert len(problems) == 1 and path in problems[0]


def test_freeze_blocks_draft_and_config_changes():
    git, _ = fake_git(ns(("M", "docs/research_v06_preregistration_draft.md"), ("D", "configs/research_v04.toml")),
                      {"docs/research_v06_preregistration_draft.md", "configs/research_v04.toml"})
    assert len(freeze_check.check(BASE, "HEAD", git)) == 2


def test_freeze_rename_is_delete_plus_add():
    old, new = "docs/research_a_preregistration.md", "docs/research_b_preregistration.md"
    git, _ = fake_git(ns(("D", old), ("A", new)), {old})
    problems = freeze_check.check(BASE, "HEAD", git)
    assert len(problems) == 1 and old in problems[0]


def test_freeze_main_fails_closed(monkeypatch, capsys):
    def boom(base, head, git=None):
        raise RuntimeError("no base commit")
    monkeypatch.setattr(freeze_check, "check", boom)
    assert freeze_check.main(["--base", BASE]) == 2
    assert "cannot decide" in capsys.readouterr().err


def test_freeze_main_reports_violation(monkeypatch, capsys):
    monkeypatch.setattr(freeze_check, "check", lambda base, head, git=None: ["M docs/x: frozen"])
    assert freeze_check.main(["--base", BASE]) == 1
    assert "frozen" in capsys.readouterr().err


def test_parse_name_status_rejects_odd_output():
    with pytest.raises(ValueError):
        freeze_check.parse_name_status("M\0a\0D\0")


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
    run = lambda args: freeze_check.run_git(args, cwd=tmp_path)  # noqa: E731
    assert freeze_check.check(base, "HEAD", run) == []
    prereg.write_text("v2\n", encoding="utf-8")
    git("add", "docs/research_x_preregistration.md")
    git("commit", "-q", "-m", "edit")
    assert len(freeze_check.check(base, "HEAD", run)) == 1


# --------------------------------------------------------------------------- merge gate

class FakeWorld:
    """Answers the git and gh calls the gate makes; each field can be changed per test."""

    def __init__(self, tmp_path: Path):
        self.root = tmp_path / "main"
        self.root.mkdir()
        self.module = self.root / "src" / "moneylab" / "ops" / "agent_merge.py"
        self.status = ""
        self.head_rev = MAIN
        self.main_rev = MAIN
        self.pr = {"state": "OPEN", "isDraft": False, "baseRefName": "main", "headRefOid": HEAD,
                   "mergeable": "MERGEABLE", "headRefName": "agent/x"}
        self.checks = [{"id": 7, "name": "pytest", "head_sha": HEAD, "status": "completed",
                        "conclusion": "success", "started_at": "2026-12-20T10:00:00Z"}]
        self.fetched = HEAD
        self.diff = ns(("M", "src/moneylab/backtest/x.py"))
        self.on_main: set[str] = set()
        self.codex = tmp_path / "codex.txt"
        self.codex.write_text(f"review of {HEAD}\n\nAPPROVE_FOR_USER_REVIEW\nexit=0\n", encoding="utf-8")
        self.comments: list[dict] = []
        self.add_review()
        self.merged = False
        self.calls: list[list[str]] = []
        self.log = tmp_path / "state" / "ops_log.jsonl"

    def digest(self) -> str:
        return hashlib.sha256(self.codex.read_bytes()).hexdigest()

    def add_review(self, head: str = HEAD, digest: str | None = None, verdict: str = "APPROVE_FOR_USER_REVIEW"):
        self.comments.append({"body": f"CODEX-REVIEW v1 head={head} sha256={digest or self.digest()} verdict={verdict}"})

    def __call__(self, args: Sequence[str]) -> subprocess.CompletedProcess[str]:
        a = list(args)
        self.calls.append(a)
        if a[0] == "git":
            sub = a[3:]
            if sub[0] == "fetch":
                return done()
            if sub[:1] == ["status"]:
                return done(self.status)
            if sub[:1] == ["rev-parse"]:
                return done({"HEAD": self.head_rev, "origin/main": self.main_rev, "FETCH_HEAD": self.fetched,
                             "--show-toplevel": str(self.root)}[sub[1]] + "\n")
            if sub[:1] == ["merge-base"]:
                return done(BASE + "\n")
            if sub[:1] == ["diff"]:
                return done(self.diff)
            if sub[:1] == ["cat-file"]:
                return done(rc=0 if sub[2].split(":", 1)[1] in self.on_main else 1)
        if a[:3] == ["gh", "pr", "view"]:
            fields = a[a.index("--json") + 1]
            if fields == "comments":
                return done(json.dumps({"comments": self.comments}))
            if "mergeCommit" in fields:
                return done(json.dumps({"state": "MERGED" if self.merged else "OPEN", "mergeCommit": {"oid": MERGE}}))
            return done(json.dumps(self.pr))
        if a[:2] == ["gh", "api"]:
            return done(json.dumps({"check_runs": self.checks}))
        if a[:3] == ["gh", "pr", "merge"]:
            self.merged = True
            return done()
        if a[:3] == ["gh", "pr", "comment"]:
            return done()
        raise AssertionError(f"unexpected call {a}")

    def argv(self, *extra: str) -> list[str]:
        return ["--pr", "77", "--head", HEAD, "--codex-output", str(self.codex), "--root", str(self.root),
                "--log", str(self.log), *extra]

    def main(self, *extra: str) -> int:
        return agent_merge.main(self.argv(*extra), run=self, module_file=self.module)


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
    assert record["checks"] == ["G1", "G2", "G3", "G4", "G5"] and record["freeze"] == []
    comment = next(c for c in world.calls if c[:3] == ["gh", "pr", "comment"])
    assert comment[-1].startswith("AGENT-MERGE v1")
    assert "merged PR #77" in capsys.readouterr().out


def test_dry_run_never_merges(world, capsys):
    assert world.main("--dry-run") == 0
    assert not world.merged and not world.log.exists()
    assert not any(c[:3] in (["gh", "pr", "merge"], ["gh", "pr", "comment"]) for c in world.calls)
    assert "DRY RUN" in capsys.readouterr().out


def test_new_prereg_is_merged_and_logged_as_freeze(world):
    world.diff = ns(("A", "docs/research_lowturn_preregistration.md"))
    assert world.main() == 0
    record = json.loads(world.log.read_text(encoding="utf-8"))
    assert record["freeze"] == ["docs/research_lowturn_preregistration.md"]


def _refused(world, capsys, fragment: str) -> None:
    assert world.main() == 1
    assert not world.merged and not world.log.exists()
    assert not any(c[:3] == ["gh", "pr", "merge"] for c in world.calls)
    err = capsys.readouterr().err
    assert "NOT MERGED" in err and fragment in err, err


@pytest.mark.parametrize("change, fragment", [
    (lambda w: setattr(w, "status", " M src/x.py\n"), "G1: the gate checkout has uncommitted"),
    (lambda w: setattr(w, "head_rev", "e" * 40), "G1: checkout HEAD"),
    (lambda w: setattr(w, "module", w.root.parent / "elsewhere" / "agent_merge.py"), "G1: the gate code"),
    (lambda w: w.pr.update(state="CLOSED"), "G2: PR state"),
    (lambda w: w.pr.update(isDraft=True), "G2: PR is a draft"),
    (lambda w: w.pr.update(baseRefName="release"), "G2: PR targets"),
    (lambda w: w.pr.update(headRefOid="f" * 40), "G2: PR head"),
    (lambda w: w.pr.update(mergeable="CONFLICTING"), "G2: GitHub reports"),
    (lambda w: w.pr.update(mergeable="UNKNOWN"), "G2: GitHub reports"),
    (lambda w: setattr(w, "checks", []), "G3: no `pytest`"),
    (lambda w: w.checks[0].update(conclusion="failure"), "G3: latest"),
    (lambda w: w.checks[0].update(status="in_progress", conclusion=None), "G3: latest"),
    (lambda w: w.checks[0].update(head_sha="f" * 40), "G3: no `pytest`"),
    (lambda w: w.checks.append({"id": 8, "name": "pytest", "head_sha": HEAD, "status": "completed",
                                "conclusion": "failure", "started_at": "2026-12-20T11:00:00Z"}), "G3: latest"),
    (lambda w: setattr(w, "fetched", "f" * 40), "G5: fetched PR head"),
    (lambda w: setattr(w, "diff", ""), "G5: the PR changes no file"),
    (lambda w: setattr(w, "diff", ns(("M", "CLAUDE.md"))), "rule/guard/CI/ops"),
    (lambda w: setattr(w, "diff", ns(("M", ".claude/hooks/guard.py"))), "rule/guard/CI/ops"),
    (lambda w: setattr(w, "diff", ns(("M", ".github/workflows/ci-tests.yml"))), "rule/guard/CI/ops"),
    (lambda w: setattr(w, "diff", ns(("A", "src/moneylab/ops/extra.py"))), "rule/guard/CI/ops"),
    (lambda w: setattr(w, "diff", ns(("A", "data/raw/upbit/x.json"))), "raw, locked or secret"),
    (lambda w: setattr(w, "diff", ns(("M", "docs/research_vt_m60_preregistration.md"))), "already on main"),
    (lambda w: setattr(w, "diff", ns(("D", "docs/research_vt_m60_preregistration.md"))), "already on main"),
])
def test_gate_refuses(world, capsys, change, fragment):
    change(world)
    _refused(world, capsys, fragment)


def test_added_prereg_that_main_already_has_is_refused(world, capsys):
    path = "docs/research_lowturn_preregistration.md"
    world.diff = ns(("A", path))
    world.on_main = {path}
    _refused(world, capsys, "already on main")


def test_codex_output_must_name_head(world, capsys):
    world.codex.write_text("APPROVE_FOR_USER_REVIEW\n", encoding="utf-8")
    world.comments = []
    world.add_review()
    _refused(world, capsys, "does not name the PR head")


@pytest.mark.parametrize("text", [
    f"{HEAD}\nCHANGES_REQUESTED\n",
    f"{HEAD}\nAPPROVE_FOR_USER_REVIEW\nlater\n**CHANGES_REQUESTED**\n",
    f"{HEAD}\nno verdict here\n",
])
def test_codex_output_must_end_in_approval(world, capsys, text):
    world.codex.write_text(text, encoding="utf-8")
    world.comments = []
    world.add_review()
    _refused(world, capsys, "G4: last Codex verdict")


def test_markdown_bold_approval_is_accepted(world):
    world.codex.write_text(f"head {HEAD}\n\n**APPROVE_FOR_USER_REVIEW**\n", encoding="utf-8")
    world.comments = []
    world.add_review()
    assert world.main() == 0


def test_review_comment_required(world, capsys):
    world.comments = [{"body": "looks good"}]
    _refused(world, capsys, "no `CODEX-REVIEW v1` comment")


def test_newest_review_must_be_for_head(world, capsys):
    world.add_review(head="f" * 40)
    _refused(world, capsys, "newest Codex review is for")


def test_review_hash_must_match_file(world, capsys):
    world.comments = []
    world.add_review(digest="0" * 64)
    _refused(world, capsys, "SHA-256 does not match")


def test_file_changed_after_review_is_refused(world, capsys):
    world.codex.write_text(f"{HEAD}\nAPPROVE\nedited later\n", encoding="utf-8")
    _refused(world, capsys, "SHA-256 does not match")


def test_review_comment_verdict_must_approve(world, capsys):
    world.comments = []
    world.add_review(verdict="CHANGES_REQUESTED")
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
    assert agent_merge.main(world.argv(), run=failing, module_file=world.module) == 1
    assert not world.merged
    assert "command failed" in capsys.readouterr().err


def test_internal_error_fails_closed(world, capsys):
    def broken(args):
        raise OSError("gh not found")
    assert agent_merge.main(world.argv(), run=broken, module_file=world.module) == 2
    assert "internal error" in capsys.readouterr().err


def test_merge_not_confirmed_is_reported(world, capsys):
    original = world.__call__

    def no_merge(args):
        if list(args)[:3] == ["gh", "pr", "merge"]:
            return done()
        return original(args)
    assert agent_merge.main(world.argv(), run=no_merge, module_file=world.module) == 1
    assert "does not report the PR as merged" in capsys.readouterr().err
