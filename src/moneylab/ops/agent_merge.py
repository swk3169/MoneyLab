"""Agent merge gate (operating rules v3). The only way an agent merges a pull request.

    python -I -m moneylab.ops.agent_merge --pr <N> --head <40-hex SHA> --codex-output <file> [--dry-run]

Run from a clean checkout of origin/main, with -I (the current directory and PYTHON* variables do
not reach the import path). The gate merges only when every check holds; any failure
or anything it cannot decide stops without merging.

  G1  this code runs from a clean checkout (no tracked or untracked changes, no git replacement
      refs; every git call runs with --no-replace-objects) whose origin is the
      GitHub repository (https or ssh form only) and whose HEAD is refs/remotes/origin/main, which
      equals GitHub's main; the gate modules are that checkout's src/moneylab/ops files. That
      commit is the base every later check uses.
  G2  the PR is open, targets main, is not a draft, GitHub reports it mergeable, head = --head
  G3  the newest run of the `ci-tests` workflow (.github/workflows/ci-tests.yml) for that head,
      triggered by this pull request while it targeted main, completed; its `pytest` job and that
      job's freeze-check step succeeded. The run may have tested an older main than the base (its
      base SHA is recorded); G5 checks the merge into the current base, CI does not rerun on it.
  G4  the newest `CODEX-REVIEW v1` comment on the PR is exactly
      `CODEX-REVIEW v1 head=<head> sha256=<SHA-256 of --codex-output> verdict=APPROVE`;
      the file has exactly one `Reviewed head: <head>` line and its last non-empty line is `APPROVE`
  G5  the merge of head into the base (git merge-tree) changes no raw/locked/.env path, no link or
      submodule, no binary or compiled file by name (policy.unreviewable: suffixes and
      __pycache__, not the content), and no preregistration file the base has; a new
      preregistration (a regular file) is allowed: that merge is the freeze. Rule/guard/CI/ops
      files (policy.RULES) are merged under the same checks (user decision 2026-12-21) and listed
      in the record as rule_files
  -   right before merging, main is fetched again and must still be the base, locally and on GitHub

After a merge the gate appends one JSON line to the ops log (C:/MoneyLab-state/ops_log.jsonl;
the command line cannot change it) and comments `AGENT-MERGE v1` on the
PR. Exit codes: 0 merged (or dry run passed), 1 not merged (a check failed or could not be
decided), 2 not merged (internal error before merging), 3 merge attempted but its outcome or the
audit record is incomplete: check the PR by hand and do not run the gate again blindly.

Limits: the gate checks that the stored Codex output and the PR comment agree; it cannot tell
whether the stored output was really produced by an independent Codex session. Between the last
base check and GitHub's merge there is a short window that only `--match-head-commit` and branch
protection cover. GitHub and git are reached through the `gh` and `git` command-line tools,
started by absolute path from PATH, never from the current directory.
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

from moneylab.ops import freeze_check, policy
from moneylab.ops.freeze_check import REGULAR_MODES, parse_raw, path_in_tree, trusted_executable
from moneylab.ops.policy import PREREG, RAW, RULES, classify

REPO = "swk3169/MoneyLab"
WORKFLOW_PATH = ".github/workflows/ci-tests.yml"
REQUIRED_JOB = "pytest"
DEFAULT_LOG = Path("C:/MoneyLab-state/ops_log.jsonl")
APPROVAL = "APPROVE"
SHA_RE = re.compile(r"[0-9a-f]{40}")
REVIEW_PREFIX = "CODEX-REVIEW"
REVIEW_RE = re.compile(r"CODEX-REVIEW v1 head=([0-9a-f]{40}) sha256=([0-9a-f]{64}) verdict=([A-Z_]+)")
GATE_MODULES = ("agent_merge.py", "policy.py", "freeze_check.py")
def blob_id(data: bytes) -> str:
    """git's object id of a blob with these bytes (SHA-1 repository format)."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


# files whose bytes on disk must be the committed main version before the gate trusts itself
TRUSTED_FILES = ("src/moneylab/__init__.py", "src/moneylab/ops/__init__.py",
                 *(f"src/moneylab/ops/{name}" for name in GATE_MODULES))
MAIN_REF = "refs/remotes/origin/main"
# Replacement objects (refs/replace/*) would let local git see other objects under the same SHAs
# than GitHub merges; every gate git call turns them off, and G1 refuses a checkout that has any.
GIT = ("git", "--no-replace-objects")
FREEZE_STEP_PREFIX = "Freeze check"
ORIGIN_FORMS = ("https://github.com/{r}", "git@github.com:{r}", "ssh://git@github.com/{r}")
REVIEWED_HEAD_RE = re.compile(r"reviewed head:\s*([0-9a-f]{40})", re.IGNORECASE)

Run = Callable[[Sequence[str]], "subprocess.CompletedProcess[str]"]


class GateError(Exception):
    """A check failed or could not be decided."""


class MergeIncomplete(Exception):
    """The merge was attempted, but its outcome or the audit record is not confirmed."""


def default_run(args: Sequence[str]) -> subprocess.CompletedProcess[str]:
    cmd = list(args)
    if cmd and cmd[0] in ("git", "gh"):
        cmd[0] = trusted_executable(cmd[0])
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300)


def codex_verdict(text: str) -> str:
    """The last non-empty line of a Codex output, as written (only surrounding blanks removed)."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return lines[-1] if lines else ""


def reviewed_heads(text: str) -> list[str]:
    """Every `Reviewed head:` line of a Codex output (Markdown `*` and backticks ignored); the value
    is the SHA when the line is exactly `Reviewed head: <40-hex>`, else the raw line."""
    out = []
    for ln in text.splitlines():
        plain = ln.replace("*", "").replace("`", "").strip()
        if plain.lower().startswith("reviewed head"):
            m = REVIEWED_HEAD_RE.fullmatch(plain)
            out.append(m.group(1) if m else plain)
    return out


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
    base: str = ""
    ci_base: str = ""  # the main commit the accepted CI run was triggered against (recorded, see G3)
    merge_attempted: bool = False
    rule_files: list[str] = field(default_factory=list)  # G5 RULES paths the merge changes (recorded)

    # ------------------------------------------------------------------ helpers
    def _ok(self, args: Sequence[str], what: str) -> str:
        r = self.run(args)
        if r.returncode != 0:
            raise GateError(f"{what}: command failed ({r.returncode}): {r.stderr.strip()[:300]}")
        return r.stdout

    def _git(self, *args: str) -> str:
        return self._ok([*GIT, "-C", str(self.root), *args], "git " + args[0]).strip()

    def _gitrun(self, args: Sequence[str]) -> subprocess.CompletedProcess[str]:
        return self.run([*GIT, "-C", str(self.root), *args])

    def _json(self, args: Sequence[str], what: str) -> object:
        try:
            return json.loads(self._ok(args, what))
        except json.JSONDecodeError as exc:
            raise GateError(f"{what}: output is not JSON") from exc

    # ------------------------------------------------------------------ checks
    def _main_sha(self, what: str) -> str:
        """Fetch main into its full remote-tracking ref; that ref must equal GitHub's main."""
        self._git("fetch", "--quiet", "origin", f"+refs/heads/main:{MAIN_REF}")
        local = self._git("rev-parse", "--verify", "--end-of-options", MAIN_REF + "^{commit}")
        data = self._json(["gh", "api", f"repos/{self.repo}/git/ref/heads/main"], f"{what} GitHub main")
        remote = str(((data if isinstance(data, dict) else {}).get("object") or {}).get("sha") or "")
        if not SHA_RE.fullmatch(local) or local != remote:
            raise GateError(f"{what}: local {MAIN_REF} {local[:12]} is not GitHub's main {remote[:12] or '?'}")
        return local

    def g1_clean_main(self, module_files: Sequence[Path]) -> None:
        url = self._git("remote", "get-url", "origin").removesuffix(".git").rstrip("/")
        if url.lower() not in {f.format(r=self.repo).lower() for f in ORIGIN_FORMS}:
            raise GateError(f"G1: origin is {url}, not the GitHub repository {self.repo}")
        main = self._main_sha("G1")
        if self._git("status", "--porcelain", "--untracked-files=all"):
            raise GateError("G1: the gate checkout has uncommitted or untracked files")
        if self._git("for-each-ref", "--format=%(refname)", "refs/replace/"):
            raise GateError("G1: the gate checkout has git replacement refs (refs/replace/)")
        head = self._git("rev-parse", "--verify", "--end-of-options", "HEAD^{commit}")
        if head != main:
            raise GateError(f"G1: checkout HEAD {head[:12]} is not origin/main {main[:12]}")
        top = Path(self._git("rev-parse", "--show-toplevel")).resolve()
        expected = {(top / "src" / "moneylab" / "ops" / name).resolve() for name in GATE_MODULES}
        actual = {Path(f).resolve() for f in module_files}
        if actual != expected:
            raise GateError(f"G1: the gate code is not this checkout's src/moneylab/ops ({top})")
        # every later git call runs at the repository root (paths are root-relative, not --root-relative)
        self.root = top
        # git status trusts index flags: assume-unchanged (lower-case tag) and skip-worktree (S) hide edits
        hidden = [line[2:] for line in self._git("ls-files", "-v").splitlines()
                  if line[:1].islower() or line[:1] == "S"]
        if hidden:
            raise GateError(f"G1: files are hidden from git status (assume-unchanged or skip-worktree): {hidden[:3]}")
        for rel in TRUSTED_FILES:
            # the bytes on disk, hashed here: git hash-object would apply configured clean filters.
            # Only CRLF line endings (the Windows checkout of an LF blob) are allowed to differ.
            want = self._git("rev-parse", "--verify", "--end-of-options", f"HEAD:{rel}")
            try:
                data = (top / rel).read_bytes()
            except OSError as exc:
                raise GateError(f"G1: cannot read {rel}: {exc}") from exc
            if not SHA_RE.fullmatch(want) or want not in {blob_id(data), blob_id(data.replace(b"\r\n", b"\n"))}:
                raise GateError(f"G1: {rel} on disk is not the committed main version")
        self.base = main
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
        data = self._json(["gh", "api", f"repos/{self.repo}/actions/runs?head_sha={self.head}"
                           "&event=pull_request&per_page=100"], "G3 workflow runs")
        if not isinstance(data, dict) or not isinstance(data.get("workflow_runs"), list):
            raise GateError("G3: unexpected workflow-runs output")
        runs = data["workflow_runs"]
        if not isinstance(data.get("total_count"), int) or data["total_count"] > len(runs):
            raise GateError("G3: more workflow runs than one page; cannot see them all")
        mine = [r for r in runs if isinstance(r, dict) and r.get("path") == WORKFLOW_PATH
                and r.get("head_sha") == self.head and r.get("event") == "pull_request"
                and str((r.get("repository") or {}).get("full_name", "")).lower() == self.repo.lower()
                and any(isinstance(p, dict) and p.get("number") == self.pr
                        and (p.get("base") or {}).get("ref") == "main" for p in r.get("pull_requests") or [])]
        if not mine:
            raise GateError(f"G3: no {WORKFLOW_PATH} pull_request run for PR #{self.pr} into main on {self.head}")
        latest = max(mine, key=lambda r: (str(r.get("created_at") or ""), int(r.get("run_attempt") or 0),
                                          int(r.get("id") or 0)))
        assoc = [p for p in latest.get("pull_requests") or [] if isinstance(p, dict) and p.get("number") == self.pr
                 and (p.get("base") or {}).get("ref") == "main"]
        bases = {str((p.get("base") or {}).get("sha") or "") for p in assoc}
        if len(bases) != 1 or not SHA_RE.fullmatch(next(iter(bases))):
            raise GateError(f"G3: run {latest.get('id')} does not name one full base SHA for PR #{self.pr}")
        self.ci_base = bases.pop()
        if latest.get("status") != "completed":
            raise GateError(f"G3: the newest ci-tests run is {latest.get('status')}")
        jobs_data = self._json(["gh", "api", f"repos/{self.repo}/actions/runs/{latest.get('id')}/attempts/"
                                f"{latest.get('run_attempt')}/jobs?per_page=100"], "G3 jobs")
        if not isinstance(jobs_data, dict) or not isinstance(jobs_data.get("jobs"), list):
            raise GateError("G3: unexpected jobs output")
        jobs = jobs_data["jobs"]
        if not isinstance(jobs_data.get("total_count"), int) or jobs_data["total_count"] > len(jobs):
            raise GateError("G3: more jobs than one page; cannot see them all")
        named = [j for j in jobs if isinstance(j, dict) and j.get("name") == REQUIRED_JOB]
        if len(named) != 1:
            raise GateError(f"G3: expected one `{REQUIRED_JOB}` job in run {latest.get('id')}, found {len(named)}")
        job = named[0]
        if job.get("head_sha") != self.head or job.get("status") != "completed" or job.get("conclusion") != "success":
            raise GateError(f"G3: `{REQUIRED_JOB}` job is {job.get('status')}/{job.get('conclusion')}")
        steps = [st for st in job.get("steps") or [] if isinstance(st, dict)
                 and str(st.get("name") or "").startswith(FREEZE_STEP_PREFIX)]
        if len(steps) != 1 or steps[0].get("status") != "completed" or steps[0].get("conclusion") != "success":
            raise GateError(f"G3: the `{REQUIRED_JOB}` job has no single successful `{FREEZE_STEP_PREFIX}` step")
        self.passed.append("G3")
        return int(latest.get("id") or 0)

    def g4_codex_review(self) -> str:
        try:
            raw = self.codex_output.read_bytes()
        except OSError as exc:
            raise GateError(f"G4: cannot read the Codex output {self.codex_output}") from exc
        digest = hashlib.sha256(raw).hexdigest()
        text = raw.decode("utf-8", errors="replace")
        heads = reviewed_heads(text)
        if heads != [self.head]:
            raise GateError(f"G4: the Codex output must have exactly one `Reviewed head: {self.head}` line "
                            f"(found {len(heads)}: {', '.join(h[:16] for h in heads) or 'none'})")
        verdict = codex_verdict(text)
        if verdict != APPROVAL:
            raise GateError(f"G4: the Codex output's last line is {verdict[:60]!r}, not {APPROVAL}")
        out = self._ok(["gh", "api", "--paginate", f"repos/{self.repo}/issues/{self.pr}/comments?per_page=100",
                        "--jq", ".[] | {id, created_at, body}"], "G4 PR comments")
        records = []
        for line in out.splitlines():
            if not line.strip():
                continue
            try:
                c = json.loads(line)
            except json.JSONDecodeError as exc:
                raise GateError("G4: unexpected comments output") from exc
            body = str(c.get("body") or "").strip()
            if body.startswith(REVIEW_PREFIX):
                records.append((str(c.get("created_at") or ""), int(c.get("id") or 0), body))
        if not records:
            raise GateError("G4: no `CODEX-REVIEW v1` comment on the PR")
        body = max(records)[2]
        m = REVIEW_RE.fullmatch(body)
        if not m:
            raise GateError("G4: the newest CODEX-REVIEW comment is not a well-formed record")
        if m.group(1) != self.head:
            raise GateError(f"G4: newest Codex review is for {m.group(1)[:12]}, not the PR head")
        if m.group(2) != digest:
            raise GateError("G4: the review comment's SHA-256 does not match the stored Codex output")
        if m.group(3) != APPROVAL:
            raise GateError(f"G4: the review comment's verdict is {m.group(3)}, not {APPROVAL}")
        self.passed.append("G4")
        return digest

    def g5_paths(self) -> list[str]:
        self._git("fetch", "--quiet", "origin", f"pull/{self.pr}/head")
        if self._git("rev-parse", "FETCH_HEAD") != self.head:
            raise GateError("G5: fetched PR head differs from --head")
        merged = self._gitrun(["merge-tree", "--write-tree", self.base, self.head])
        tree = merged.stdout.split("\n", 1)[0].strip()
        if merged.returncode != 0 or not re.fullmatch(r"[0-9a-f]{40}", tree):
            raise GateError(f"G5: the PR does not merge cleanly into {self.base[:12]}")
        out = self._ok([*GIT, "-C", str(self.root), *freeze_check.diff_args(self.base, tree)], "G5 git diff")
        try:
            changes = parse_raw(out)
        except ValueError as exc:
            raise GateError(f"G5: {exc}") from exc
        if not changes:
            raise GateError("G5: the PR changes no file")
        problems = []
        for ch in changes:
            cls = classify(ch.path)
            if ch.status != "D" and ch.new_mode not in REGULAR_MODES:
                problems.append(f"{ch.path} is a link or submodule (mode {ch.new_mode})")
            elif ch.status != "A" and ch.old_mode not in REGULAR_MODES:
                problems.append(f"{ch.path} changes or removes a link or submodule (mode {ch.old_mode})")
            elif ch.status != "D" and policy.unreviewable(ch.path):
                problems.append(f"{ch.path} is a binary or compiled file (a review cannot read it)")
            elif cls == RULES:
                self.rule_files.append(ch.path)  # merged like any other file; named in the record
            elif cls == RAW:
                problems.append(f"{ch.path} is raw, locked or secret data")
            elif cls == PREREG:
                try:
                    on_main = path_in_tree(self.base, ch.path, self._gitrun)
                except RuntimeError as exc:
                    raise GateError(f"G5: cannot tell whether {ch.path} is frozen: {exc}") from exc
                if ch.status != "A" or on_main:
                    problems.append(f"{ch.path} is a preregistration file already on main (frozen)")
        if problems:
            raise GateError("G5: " + "; ".join(problems))
        self.passed.append("G5")
        return [f"{c.status} {c.path}" for c in changes]

    def recheck_base(self) -> None:
        now = self._main_sha("base recheck")
        if now != self.base:
            raise GateError(f"main moved from {self.base[:12]} to {now[:12]} during the checks; run the gate again")

    # ------------------------------------------------------------------ merge
    def merge(self, ci_run: int, digest: str, files: list[str]) -> str:
        """Merge, confirm, log, comment. Raises MergeIncomplete for anything after the merge call."""
        self.merge_attempted = True
        r = self.run(["gh", "pr", "merge", str(self.pr), "-R", self.repo, "--merge",
                      "--match-head-commit", self.head])
        try:
            data = self._json(["gh", "pr", "view", str(self.pr), "-R", self.repo, "--json", "state,mergeCommit"],
                              "gh pr view after merge")
        except GateError as exc:
            raise MergeIncomplete(f"merge call exit {r.returncode}; state unknown: {exc}") from exc
        if not isinstance(data, dict) or data.get("state") != "MERGED":
            if r.returncode != 0:
                raise GateError(f"gh pr merge failed ({r.returncode}): {r.stderr.strip()[:300]}")
            raise MergeIncomplete("merge call succeeded but GitHub does not report the PR as merged")
        merge_sha = str((data.get("mergeCommit") or {}).get("oid") or "")
        if not SHA_RE.fullmatch(merge_sha):
            raise MergeIncomplete("GitHub reports the PR as merged but gives no merge commit SHA; nothing logged")
        prereg_added = [f[2:] for f in files if f.startswith("A ") and classify(f[2:]) == PREREG]
        record = {"event": "AGENT-MERGE v1", "time_utc": datetime.now(UTC).isoformat(timespec="seconds"),
                  "pr": self.pr, "head": self.head, "base": self.base, "merge_commit": merge_sha,
                  "ci_run": ci_run, "ci_base": self.ci_base, "codex_output": str(self.codex_output),
                  "codex_sha256": digest,
                  "checks": list(self.passed), "freeze": prereg_added, "rule_files": list(self.rule_files)}
        body = ("AGENT-MERGE v1\n" + "\n".join(f"- {k}: {v}" for k, v in record.items() if k != "event"))
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        except OSError as exc:
            raise MergeIncomplete(f"merged as {merge_sha[:12]} but the ops log was not written: {exc}") from exc
        c = self.run(["gh", "pr", "comment", str(self.pr), "-R", self.repo, "--body", body])
        if c.returncode != 0:
            raise MergeIncomplete(f"merged as {merge_sha[:12]} and logged, but the PR comment failed: "
                                  f"{c.stderr.strip()[:200]}")
        return merge_sha

    def evaluate(self, module_files: Sequence[Path]) -> tuple[int, str, list[str]]:
        self.g1_clean_main(module_files)
        self.g2_pull_request()
        ci_run = self.g3_required_check()
        digest = self.g4_codex_review()
        files = self.g5_paths()
        return ci_run, digest, files


def _module_files() -> list[Path]:
    return [Path(m.__file__ or "") for m in (sys.modules[__name__], policy, freeze_check)]


def main(argv: Sequence[str] | None = None, run: Run = default_run,
         module_files: Sequence[Path] | None = None, log_path: Path = DEFAULT_LOG) -> int:
    """Command line entry. `log_path` is for tests only; the command line has no option for it."""
    parser = argparse.ArgumentParser(prog="python -m moneylab.ops.agent_merge")
    parser.add_argument("--pr", type=int, required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--codex-output", type=Path, required=True)
    parser.add_argument("--repo", default=REPO)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--dry-run", action="store_true", help="run every check, do not merge")
    args = parser.parse_args(argv)
    if not SHA_RE.fullmatch(args.head):
        print("agent_merge: --head must be a full 40-character lower-case SHA", file=sys.stderr)
        return 1
    gate = Gate(args.pr, args.head, args.codex_output, args.root, run, args.repo, log_path)
    try:
        ci_run, digest, files = gate.evaluate(module_files if module_files is not None else _module_files())
        if args.dry_run:
            print(f"agent_merge: DRY RUN, all checks passed ({', '.join(gate.passed)}); not merged")
            return 0
        gate.recheck_base()
        merge_sha = gate.merge(ci_run, digest, files)
    except MergeIncomplete as exc:
        print(f"agent_merge: MERGE INCOMPLETE. {exc}. Check PR #{args.pr} by hand; do not rerun blindly.",
              file=sys.stderr)
        return 3
    except GateError as exc:
        print(f"agent_merge: NOT MERGED. {exc} (passed: {', '.join(gate.passed) or 'none'})", file=sys.stderr)
        return 1
    except Exception as exc:  # fail closed
        if gate.merge_attempted:
            print(f"agent_merge: MERGE INCOMPLETE. internal error {type(exc).__name__}: {exc}. "
                  f"Check PR #{args.pr} by hand; do not rerun blindly.", file=sys.stderr)
            return 3
        print(f"agent_merge: NOT MERGED. internal error {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(f"agent_merge: merged PR #{args.pr} head {args.head[:12]} as {merge_sha[:12]}")
    return 0


if __name__ == "__main__":
    if not sys.flags.isolated:
        # -I keeps the current directory and PYTHON* variables off the import path before G1 runs
        print("agent_merge: run as `python -I -m moneylab.ops.agent_merge ...` (isolated mode); not run",
              file=sys.stderr)
        sys.exit(2)
    sys.exit(main())
