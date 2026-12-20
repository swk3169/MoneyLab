"""Agent merge gate (operating rules v3). The only way an agent merges a pull request.

    python -m moneylab.ops.agent_merge --pr <N> --head <40-hex SHA> --codex-output <file> [--dry-run]

Run from a clean checkout of origin/main. The gate merges only when every check holds; any failure
or anything it cannot decide stops without merging (exit 1, or 2 for an internal error).

  G1  this code runs from a clean checkout whose HEAD is origin/main (a PR cannot judge itself)
  G2  the PR is open, targets main, is not a draft, GitHub reports it mergeable, head = --head
  G3  the required check `pytest` completed with success on exactly that head
  G4  the newest `CODEX-REVIEW v1` comment on the PR names that head and the SHA-256 of
      --codex-output; that file names the head and its last verdict line is an approval
  G5  the PR changes no rule/guard/CI/ops file, no raw/locked/.env path, and no preregistration
      file that origin/main already has (adding a new one is allowed: that merge is the freeze)

After a merge the gate comments `AGENT-MERGE v1` on the PR and appends one JSON line to the ops
log. Limits: the gate checks that the stored Codex output and the PR comment agree; it cannot tell
whether the stored output was really produced by an independent Codex session.

GitHub and git are reached through the `gh` and `git` command-line tools (subprocess), not HTTP.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from moneylab.ops.freeze_check import parse_name_status
from moneylab.ops.policy import PREREG, RAW, RULES, classify

REPO = "swk3169/MoneyLab"
REQUIRED_CHECK = "pytest"
DEFAULT_LOG = Path("C:/MoneyLab-state/ops_log.jsonl")
SHA_RE = re.compile(r"[0-9a-f]{40}")
REVIEW_RE = re.compile(r"CODEX-REVIEW v1 head=([0-9a-f]{40}) sha256=([0-9a-f]{64}) verdict=(\S+)")
VERDICT_RE = re.compile(r"^[\s*#`>]*(APPROVE_FOR_USER_REVIEW|APPROVE|CHANGES_REQUESTED)[\s*`.]*$")
APPROVALS = ("APPROVE", "APPROVE_FOR_USER_REVIEW")

Run = Callable[[Sequence[str]], "subprocess.CompletedProcess[str]"]


class GateError(Exception):
    """A check failed or could not be decided."""


def default_run(args: Sequence[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(list(args), capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300)


@dataclass
class Gate:
    pr: int
    head: str
    codex_output: Path
    root: Path
    run: Run = default_run
    repo: str = REPO
    log_path: Path = DEFAULT_LOG
    passed: list[str] = field(default_factory=list)

    # ------------------------------------------------------------------ helpers
    def _ok(self, args: Sequence[str], what: str) -> str:
        r = self.run(args)
        if r.returncode != 0:
            raise GateError(f"{what}: command failed ({r.returncode}): {r.stderr.strip()[:300]}")
        return r.stdout

    def _git(self, *args: str) -> str:
        return self._ok(["git", "-C", str(self.root), *args], "git " + args[0]).strip()

    def _json(self, args: Sequence[str], what: str) -> object:
        try:
            return json.loads(self._ok(args, what))
        except json.JSONDecodeError as exc:
            raise GateError(f"{what}: output is not JSON") from exc

    # ------------------------------------------------------------------ checks
    def g1_clean_main(self, module_file: Path) -> None:
        self._git("fetch", "--quiet", "origin", "main")
        if self._git("status", "--porcelain", "--untracked-files=no"):
            raise GateError("G1: the gate checkout has uncommitted changes")
        head, main = self._git("rev-parse", "HEAD"), self._git("rev-parse", "origin/main")
        if head != main:
            raise GateError(f"G1: checkout HEAD {head[:12]} is not origin/main {main[:12]}")
        top = Path(self._git("rev-parse", "--show-toplevel")).resolve()
        try:
            module_file.resolve().relative_to(top)
        except ValueError as exc:
            raise GateError(f"G1: the gate code is not inside the checked checkout {top}") from exc
        self.passed.append("G1")

    def g2_pull_request(self) -> dict:
        info = self._json(["gh", "pr", "view", str(self.pr), "-R", self.repo, "--json",
                           "state,isDraft,baseRefName,headRefOid,mergeable,headRefName"], "G2 gh pr view")
        if not isinstance(info, dict):
            raise GateError("G2: unexpected gh pr view output")
        if info.get("state") != "OPEN":
            raise GateError(f"G2: PR state is {info.get('state')}")
        if info.get("isDraft"):
            raise GateError("G2: PR is a draft")
        if info.get("baseRefName") != "main":
            raise GateError(f"G2: PR targets {info.get('baseRefName')}, not main")
        if info.get("headRefOid") != self.head:
            raise GateError(f"G2: PR head is {info.get('headRefOid')}, not {self.head}")
        if info.get("mergeable") != "MERGEABLE":
            raise GateError(f"G2: GitHub reports mergeable={info.get('mergeable')}")
        self.passed.append("G2")
        return info

    def g3_required_check(self) -> int:
        data = self._json(["gh", "api", f"repos/{self.repo}/commits/{self.head}/check-runs?check_name="
                           f"{REQUIRED_CHECK}&per_page=100"], "G3 check runs")
        runs = data.get("check_runs") if isinstance(data, dict) else None
        if not isinstance(runs, list):
            raise GateError("G3: unexpected check-runs output")
        runs = [r for r in runs if isinstance(r, dict) and r.get("name") == REQUIRED_CHECK
                and r.get("head_sha") == self.head]
        if not runs:
            raise GateError(f"G3: no `{REQUIRED_CHECK}` check run on {self.head}")
        latest = max(runs, key=lambda r: (str(r.get("started_at") or ""), int(r.get("id") or 0)))
        if latest.get("status") != "completed" or latest.get("conclusion") != "success":
            raise GateError(f"G3: latest `{REQUIRED_CHECK}` is {latest.get('status')}/{latest.get('conclusion')}")
        self.passed.append("G3")
        return int(latest.get("id") or 0)

    def g4_codex_review(self) -> str:
        try:
            raw = self.codex_output.read_bytes()
        except OSError as exc:
            raise GateError(f"G4: cannot read the Codex output {self.codex_output}") from exc
        digest = hashlib.sha256(raw).hexdigest()
        text = raw.decode("utf-8", errors="replace")
        if self.head not in text:
            raise GateError("G4: the Codex output does not name the PR head SHA")
        verdicts = [m.group(1) for line in text.splitlines() if (m := VERDICT_RE.match(line))]
        if not verdicts or verdicts[-1] not in APPROVALS:
            raise GateError(f"G4: last Codex verdict is {verdicts[-1] if verdicts else 'missing'}")
        data = self._json(["gh", "pr", "view", str(self.pr), "-R", self.repo, "--json", "comments"],
                          "G4 gh pr view comments")
        comments = data.get("comments") if isinstance(data, dict) else None
        if not isinstance(comments, list):
            raise GateError("G4: unexpected comments output")
        records = [m for c in comments if isinstance(c, dict)
                   for m in [REVIEW_RE.search(str(c.get("body") or ""))] if m]
        if not records:
            raise GateError("G4: no `CODEX-REVIEW v1` comment on the PR")
        last = records[-1]
        if last.group(1) != self.head:
            raise GateError(f"G4: newest Codex review is for {last.group(1)[:12]}, not the PR head")
        if last.group(2) != digest:
            raise GateError("G4: the review comment's SHA-256 does not match the stored Codex output")
        if last.group(3).strip("*`.") not in APPROVALS:
            raise GateError(f"G4: the review comment's verdict is {last.group(3)}")
        self.passed.append("G4")
        return digest

    def g5_paths(self) -> list[str]:
        self._git("fetch", "--quiet", "origin", f"pull/{self.pr}/head")
        if self._git("rev-parse", "FETCH_HEAD") != self.head:
            raise GateError("G5: fetched PR head differs from --head")
        base = self._git("merge-base", "origin/main", self.head)
        out = self._ok(["git", "-C", str(self.root), "diff", "--name-status", "--no-renames", "-z",
                        base, self.head], "G5 git diff")
        changes = parse_name_status(out)
        if not changes:
            raise GateError("G5: the PR changes no file")
        problems = []
        for ch in changes:
            cls = classify(ch.path)
            if cls == RULES:
                problems.append(f"{ch.path} is a rule/guard/CI/ops file (the user merges it)")
            elif cls == RAW:
                problems.append(f"{ch.path} is raw, locked or secret data")
            elif cls == PREREG:
                on_main = self.run(["git", "-C", str(self.root), "cat-file", "-e", f"origin/main:{ch.path}"]).returncode == 0
                if ch.status != "A" or on_main:
                    problems.append(f"{ch.path} is a preregistration file already on main (frozen)")
        if problems:
            raise GateError("G5: " + "; ".join(problems))
        self.passed.append("G5")
        return [f"{c.status} {c.path}" for c in changes]

    # ------------------------------------------------------------------ merge
    def merge(self, ci_run: int, digest: str, files: list[str]) -> str:
        self._ok(["gh", "pr", "merge", str(self.pr), "-R", self.repo, "--merge",
                  "--match-head-commit", self.head], "gh pr merge")
        data = self._json(["gh", "pr", "view", str(self.pr), "-R", self.repo, "--json", "state,mergeCommit"],
                          "gh pr view after merge")
        if not isinstance(data, dict) or data.get("state") != "MERGED":
            raise GateError("merge: GitHub does not report the PR as merged")
        merge_sha = str((data.get("mergeCommit") or {}).get("oid") or "")
        prereg_added = [f[2:] for f in files if f.startswith("A ") and classify(f[2:]) == PREREG]
        record = {"event": "AGENT-MERGE v1", "time_utc": datetime.now(UTC).isoformat(timespec="seconds"),
                  "pr": self.pr, "head": self.head, "merge_commit": merge_sha, "ci_check_run": ci_run,
                  "codex_output": str(self.codex_output), "codex_sha256": digest,
                  "checks": list(self.passed), "freeze": prereg_added}
        body = ("AGENT-MERGE v1\n" + "\n".join(f"- {k}: {v}" for k, v in record.items() if k != "event"))
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        self._ok(["gh", "pr", "comment", str(self.pr), "-R", self.repo, "--body", body], "gh pr comment")
        return merge_sha

    def evaluate(self, module_file: Path) -> tuple[int, str, list[str]]:
        self.g1_clean_main(module_file)
        self.g2_pull_request()
        ci_run = self.g3_required_check()
        digest = self.g4_codex_review()
        files = self.g5_paths()
        return ci_run, digest, files


def main(argv: Sequence[str] | None = None, run: Run = default_run, module_file: Path | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m moneylab.ops.agent_merge")
    parser.add_argument("--pr", type=int, required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--codex-output", type=Path, required=True)
    parser.add_argument("--repo", default=REPO)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--log", type=Path, default=DEFAULT_LOG)
    parser.add_argument("--dry-run", action="store_true", help="run every check, do not merge")
    args = parser.parse_args(argv)
    if not SHA_RE.fullmatch(args.head):
        print("agent_merge: --head must be a full 40-character lower-case SHA", file=sys.stderr)
        return 1
    gate = Gate(args.pr, args.head, args.codex_output, args.root, run, args.repo, args.log)
    try:
        ci_run, digest, files = gate.evaluate(module_file or Path(__file__))
        if args.dry_run:
            print(f"agent_merge: DRY RUN, all checks passed ({', '.join(gate.passed)}); not merged")
            return 0
        merge_sha = gate.merge(ci_run, digest, files)
    except GateError as exc:
        print(f"agent_merge: NOT MERGED. {exc} (passed: {', '.join(gate.passed) or 'none'})", file=sys.stderr)
        return 1
    except Exception as exc:  # fail closed
        print(f"agent_merge: NOT MERGED. internal error {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(f"agent_merge: merged PR #{args.pr} head {args.head[:12]} as {merge_sha[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
