"""PreToolUse guard for Claude Code in MoneyLab. Fail-closed: any internal error blocks the call.

Claude Code pipes one JSON object to stdin ({"tool_name", "tool_input", "cwd", ...}). This script
answers with one of:
  deny  exit code 2, reason on stderr (a hook denial is enforced in every permission mode)
  ask   exit code 0 + {"hookSpecificOutput": {"permissionDecision": "ask", ...}} on stdout
  pass  exit code 0 and no output; the normal permission flow decides

.claude/settings.json runs this script as `timeout -k 1 8 python guard.py || exit 2` under Git Bash,
so a crash, a missing interpreter, a hang or a kill also ends in exit 2. Claude Code's own failure
handling ("onFailure": "block", hook timeout) was observed NOT to block on v2.1.295, so it is not
relied on.

This is ONE layer, not a sandbox. Commands are matched as text, so a command can hide a path or a
verb from it (string concatenation, variables, scripts written to disk first). The other layers are
the permission rules in .claude/settings.json and tests/test_repo_hygiene.py, which pins the frozen
study hashes. Known gaps are kept as strict xfail tests in tests/test_agent_guard.py.

Operating rules v3 (CLAUDE.md): routine `git add`/`git commit`, `git push origin agent/<name>` and
`gh pr create|edit|comment|ready` pass when the command is a plain chain of those steps; a direct merge
(`gh pr merge`, the merge API) is denied, because only the merge gate (`python -I -m moneylab.ops.agent_merge`)
merges; a preregistration file is frozen once origin/main has it; C:/MoneyLab-state (one-run markers, ops
log) is written only by the runners and the gate.

Standard library only. Keep the rules in sync with docs/agent_workflow.md.
"""

from __future__ import annotations

import functools
import glob
import itertools
import json
import ntpath
import os
import posixpath
import re
import shlex
import stat
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DENY, ASK, PASS = "deny", "ask", "pass"

# Project-relative paths: lower case, forward slashes.
FROZEN = ("configs/research_v04.toml", "docs/research_v04_preregistration.md")
FROZEN_IF_EXISTS = ("configs/research_v05.toml", "docs/research_v05_preregistration.md")
ASK_EDIT_FILES = ("docs/research_v05_preregistration_draft.md", "claude.md", "pyproject.toml",
                  "requirements.txt", "requirements-dev.txt", ".gitignore", ".gitattributes",
                  "tests/test_agent_guard.py", "tests/test_skills.py", "tests/test_repo_hygiene.py",
                  "docs/agent_workflow.md")
ASK_EDIT_PREFIXES = (".claude/", ".github/", "data/processed/")
DENY_WRITE_PREFIXES = ("data/raw/", ".git/")
TASK_CONTRACT = re.compile(r"docs/tasks/[^/]+/(work_order\.md|errata-[^/]*\.md)")
PREREG_ONCE_EXISTS = re.compile(r"docs/research_[^/]*_preregistration(?!_draft\.md$)[^/]*\.md"
                                r"|configs/(research|bt4)_[^/]*\.toml")
PREREG_DRAFT = re.compile(r"docs/research_[^/]*_preregistration_draft\.md")
# One-run markers and the ops log (operating rules v3): written only by the runners and the merge gate.
STATE_DIR = re.compile(r"(^|/)moneylab-state(/|$)")

WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
READ_TOOLS = {"Read", "Grep"}
SHELL_TOOLS = {"Bash", "PowerShell"}


@dataclass(frozen=True)
class Decision:
    action: str
    rule: str = ""
    reason: str = ""


# ----------------------------------------------------------------------------------------- paths


def _resolved(path: str) -> str:
    return os.path.realpath(os.path.abspath(path))


def _real(path: str) -> str:
    """Absolute, symlink/junction-resolved, lower-case path with forward slashes."""
    return _resolved(path).replace("\\", "/").lower()


def _exists(path: str) -> bool:
    """True if the path exists as written or as _real() names it. POSIX fails a/missing/../b as written, and
    a/<symlink>/../b can name another file either way, so either existing keeps the stricter decision."""
    return os.path.exists(path) or os.path.exists(_resolved(path))


def _relative(path: str, root: Path) -> str | None:
    p, r = _real(path), _real(str(root)).rstrip("/")
    if p == r:
        return ""
    return p[len(r) + 1:] if p.startswith(r + "/") else None


def _is_env_file(name: str) -> bool:
    """`.env` and every `.env*` name (`.env.local`, `.envrc`, ...) except exactly `.env.example`."""
    return name.startswith(".env") and name != ".env.example"


def check_path(tool: str, path: str, root: Path) -> Decision:
    full = _real(path)
    if "/locked/" in full + "/":
        return Decision(DENY, "locked", "test split files under locked/ are opened only by research-final")
    if any(_is_env_file(part) for part in full.split("/")):
        return Decision(DENY, "env", ".env files hold secrets and are never read or written by the agent")
    if tool not in WRITE_TOOLS:
        return Decision(PASS)
    if any(x not in ("", ".", "..") and x.endswith((".", " ")) for x in path.replace("\\", "/").split("/")):
        return Decision(ASK, "rule-file", "a name ending in a dot or space is another name on Windows")
    if STATE_DIR.search(full):
        return Decision(DENY, "run-state", "one-run markers and the ops log are written only by the runners and the merge gate")
    rel = _relative(path, root)
    if rel is None:
        # Claude Code settings outside this project (user-wide ~/.claude, other projects) can switch
        # hooks off; the agent never changes them.
        if re.search(r"/\.claude/(settings[^/]*\.json$|hooks/)|/\.claude\.json$", full):
            return Decision(DENY, "claude-settings", "Claude Code settings outside this project are not changed")
        return _check_other_tree(path, full, root)
    return _check_relative(rel, path)


def _worktree_roots(root: Path) -> list[str]:
    """Every worktree of root's repository, as git lists them. Raises when git cannot tell."""
    r = subprocess.run(["git", "-C", str(root), "worktree", "list", "--porcelain", "-z"],
                       capture_output=True, timeout=5)
    if r.returncode != 0:
        raise OSError(f"git worktree list exited with {r.returncode}")
    records = r.stdout.decode("utf-8", errors="replace").split("\0")
    roots = [rec[len("worktree "):] for rec in records if rec.startswith("worktree ")]
    if not roots:
        raise OSError("git worktree list returned no worktree")
    return roots


def _check_other_tree(path: str, full: str, root: Path) -> Decision:
    """File tools only: a path outside root gets the same decision inside a sibling worktree. Both sides
    go through _real(), so junctions and symlinks cannot hide which worktree a path belongs to."""
    try:
        roots = _worktree_roots(root)
    except (OSError, subprocess.SubprocessError):
        parts = full.split("/")
        if any(_check_relative("/".join(parts[i:]), path).action != PASS for i in range(len(parts))):
            return Decision(DENY, "worktree-detect", "worktree lookup failed and the path has a protected name")
        return Decision(ASK, "worktree-detect", "worktree lookup failed; approve this write outside the session root")
    inside = [(rel, r) for r in roots if (rel := _relative(path, Path(r))) is not None]
    if not inside:
        return Decision(PASS)
    rel, _ = max(inside, key=lambda item: len(_real(item[1])))
    return _check_relative(rel, path)


def _check_relative(rel: str, path: str) -> Decision:
    """Write decision for path, whose location inside its worktree is rel."""
    if rel in FROZEN:
        return Decision(DENY, "frozen", f"{rel} is a frozen preregistration file (a change is a new study)")
    if rel in FROZEN_IF_EXISTS and _exists(path):
        return Decision(DENY, "frozen", f"{rel} is frozen once it exists")
    if rel.startswith(DENY_WRITE_PREFIXES):
        return Decision(DENY, "raw-or-git", f"{rel} is immutable raw data or git internals")
    if rel in FROZEN_IF_EXISTS or rel in ASK_EDIT_FILES or rel.startswith(ASK_EDIT_PREFIXES):
        return Decision(ASK, "protected-edit", f"{rel} needs user approval to change")
    if TASK_CONTRACT.fullmatch(rel) and _exists(path):
        return Decision(DENY, "task-contract", f"{rel} is an immutable contract file once it exists")
    if rel.startswith("docs/tasks/"):
        return Decision(ASK, "task-contract", f"{rel} is a task contract path and needs user approval")
    if PREREG_ONCE_EXISTS.fullmatch(rel):
        on_main = _on_origin_main(rel, path)
        if on_main:
            return Decision(DENY, "prereg-protected", f"{rel} is frozen: origin/main has it (a change is a new study)")
        if on_main is False:
            return Decision(PASS)  # a draft on a work branch; merging it into main is the freeze
        if _exists(path):
            return Decision(DENY, "prereg-protected", f"{rel} is a preregistration file and is fixed once it exists")
        return Decision(ASK, "prereg-protected", f"{rel} is a preregistration path and needs user approval")
    if PREREG_DRAFT.fullmatch(rel):
        return Decision(ASK, "prereg-protected", f"{rel} is a preregistration path and needs user approval")
    return Decision(PASS)


def _on_origin_main(rel: str, path: str) -> bool | None:
    """True if origin/main of path's worktree has rel, False if it has not, None if git cannot tell
    (no origin/main, not a repository, git failure): the caller then keeps the pre-v3 decision."""
    full = _resolved(path).replace("\\", "/")
    if not full.lower().endswith("/" + rel):
        return None
    root, git_rel = full[:len(full) - len(rel) - 1], full[len(full) - len(rel):]
    try:
        # the full remote-tracking ref (a local branch or tag named origin/main cannot shadow it),
        # resolved once; replacement objects off, so the listing is of the real commit
        ref = subprocess.run(["git", "--no-replace-objects", "-C", root, "rev-parse", "--verify", "--quiet",
                              "--end-of-options", "refs/remotes/origin/main^{commit}"], capture_output=True, timeout=5)
        sha = ref.stdout.decode("ascii", "replace").strip()
        if ref.returncode != 0 or not re.fullmatch(r"[0-9a-f]{40}", sha):
            return None
        # list the whole tree and compare without case: absence must be shown by a successful
        # listing (an unreadable object is "cannot tell", not "absent"), and NTFS ignores case
        r = subprocess.run(["git", "--no-replace-objects", "-C", root, "ls-tree", "-r", "-z", "--name-only",
                            "--full-tree", sha], capture_output=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0 or not r.stdout:
        return None
    names = {n.decode("utf-8", "replace").lower() for n in r.stdout.split(b"\0") if n}
    return git_rel.lower() in names


# -------------------------------------------------------------------------------------- commands

_HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?\n.*?\n\s*\1\b", re.S)
# a quoted message that starts with '-' is kept: after `-m -m`, git reads "--no-verify" as an option
_AFTER_VALUE_OPTION = r"(?<!-m\s)(?<!-F\s)(?<!-C\s)(?<!-c\s)(?<!-t\s)(?<!--message\s)"
_COMMIT_MSG = re.compile(_AFTER_VALUE_OPTION + r"(?<![\w-])(-m|--message)(=|\s*)(\"(?!-)[^\"$`]*\"|'(?!-)[^']*')")
_SEGMENT_COMMIT_MSG = re.compile(r"(\bgit\s+commit\b(?:[^;&|\n\"']|\"[^\"]*\"|'[^']*')*?\s)" + _AFTER_VALUE_OPTION
                                 + r"(?:-m|--message)(?:=|\s*)"
                                 r"(?:\"(?!-)[^\"$`]*\"|'(?!-)[^']*')")


def _strip_commit_messages(cmd: str) -> str:
    """Drop `-m <quoted message>` that belongs to a `git commit` in the same segment."""
    while True:
        new = _SEGMENT_COMMIT_MSG.sub(lambda m: m.group(1) + " ", cmd, count=1)
        if new == cmd:
            return cmd
        cmd = new


# a quoted string right after one of these is a program to run, not prose
_RUNS_ARGUMENT = re.compile(r"(^|[\s;&|(])(-\w*c|-command|/c|eval|exec|iex|invoke-expression|xargs|watch|nohup"
                            r"|sudo|env|time|start|start-process|-exec|-execdir|-ex)(\s+--)?\s*$", re.I)


def _blank_prose(cmd: str) -> str:
    """Literal quoted prose (a title, a body, a message: a quoted string with whitespace) replaced by a
    blank token. Quoted strings are taken left to right, so two adjacent arguments never pair up.
    Kept as they are: a quoted single word (`gh pr "merge"` is still the command), a quoted
    executable path, anything with a command substitution, backtick or variable, and a string that
    is the program of bash -c, pwsh -Command, eval, xargs, find -exec, ..."""
    def blank(m: re.Match[str]) -> str:
        text = m.group(0)
        if not re.search(r"\s", text) or re.search(r"[$`]", text) or _RUNS_ARGUMENT.search(cmd[:m.start()]):
            return text
        # a quoted executable path ("C:\Program Files\GitHub CLI\gh.exe") is the command, not prose
        return text if re.search(r"[/\\](git|python[\d.]*|py|powershell|pwsh|bash|sh|cmd|node|gh)(\.exe)?['\"]$",
                                 text, re.I) else " _ "
    return re.sub(r"'[^']*'|\"[^\"]*\"", blank, cmd)


def _shell_segments(cmd: str) -> list[list[str]]:
    """Simple commands of a shell line as word lists, quotes resolved and kept as word boundaries.
    Operators (; & && | || newline, parentheses, backticks) end a command; a redirect's operator and
    target are dropped, attached (`-p>/dev/null`) or not, and a leading fd number (`2>`) with it.
    Heredoc bodies are removed first. Backslashes stay literal (Windows paths)."""
    cmd = _HEREDOC.sub(" ", cmd)
    segs: list[list[str]] = [[]]
    word: str | None = None
    skip_next = False  # the next word is a redirect target
    quote = ""
    i, n = 0, len(cmd)

    def flush() -> None:
        nonlocal word, skip_next
        if word is not None:
            if skip_next:
                skip_next = False
            else:
                segs[-1].append(word)
        word = None

    while i < n:
        ch = cmd[i]
        if quote:
            if ch == quote:
                quote = ""
            elif ch == "\\" and quote == '"' and i + 1 < n and cmd[i + 1] in '"\\$`':
                i += 1
                word = (word or "") + cmd[i]
            else:
                word = (word or "") + ch
        elif ch in "'\"":
            quote = ch
            word = word or ""
        elif ch.isspace():
            flush()
            if ch == "\n":
                segs.append([])
        elif ch in "<>" or (ch == "&" and cmd[i + 1:i + 2] == ">"):
            if word is not None and word.isdigit():
                word = None  # 2>file: the fd number belongs to the redirect
            flush()
            j = i
            while j < n and cmd[j] in "<>&|":
                j += 1
            op = cmd[i:j]
            i = j
            # >&2, 2>&1: the target is an fd number; otherwise the next word is the target
            m = re.match(r"\d+|-", cmd[i:]) if op.endswith("&") else None
            if m:
                i += m.end()
            else:
                skip_next = True
            continue
        elif ch in ";&|()`":
            flush()
            skip_next = False
            segs.append([])
        else:
            word = (word or "") + ch
        i += 1
    flush()
    return [s for s in segs if s]


_GIT_EXE = re.compile(r"(?:^|[/\\])(git|git-send-pack|git-http-push)(?:\.exe)?$", re.I)
# git global options that take the next word as their value
_GIT_GLOBAL_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env", "--super-prefix"}
_GIT_GLOBAL_KNOWN = {"--no-pager", "-p", "--paginate", "-P", "--bare", "--no-replace-objects", "--literal-pathspecs",
                     "--glob-pathspecs", "--noglob-pathspecs", "--icase-pathspecs", "--no-optional-locks",
                     "--no-lazy-fetch", "--no-advice", "--version", "--help"}
_GIT_ATTACHED_GLOBAL = ("--git-dir=", "--work-tree=", "--namespace=", "--super-prefix=", "--exec-path=")
_GIT_RUN_OPTIONS = ("--upload-pack", "--receive-pack", "--exec", "--ext-diff", "--textconv", "--prune",
                    "--prune-tags")
_COMMIT_VALUE = {"-m", "-F", "-C", "-c", "-t", "--author", "--date", "--cleanup", "--fixup", "--squash",
                 "--message", "--file", "--template", "--reuse-message", "--reedit-message", "--trailer",
                 "--pathspec-from-file"}
_COMMIT_DENY = {"--amend": 4, "--no-verify": 6, "--no-gpg-sign": 6}  # long option: shortest prefix git accepts
_PUSH_VALUE = {"-o", "--push-option", "--receive-pack", "--exec", "--repo"}
# real long options that are a prefix of a guarded one (git diff --text is not --textconv)
_GIT_EXACT_SAFE = {"--text", "--exit-code"}


def _short_flags(a: str, value_letters: str) -> str:
    """The flag letters of a short-option cluster (-fj4, -4f, -qfo x) up to the first letter that takes a
    value (the rest of the word is that value). Digits are flags too (-4, -6)."""
    out = ""
    for ch in a[1:]:
        if ch in value_letters:
            break
        out += ch
    return out


def _git_long(name: str, guarded: tuple[str, ...], shortest: int = 4) -> bool:
    """True when a long option name (without =value) is one of `guarded` or a prefix git may expand to
    one of them: git accepts any unambiguous prefix (--upload-p is --upload-pack). At least `shortest`
    characters after the dashes; an ambiguous prefix makes git refuse, so asking costs nothing."""
    if not name.startswith("--") or name in _GIT_EXACT_SAFE:
        return False
    return name in guarded or (len(name) - 2 >= shortest and any(g.startswith(name) for g in guarded))


def _git_options(sub: str, args: list[str]) -> list[str]:
    """The option words of a git subcommand: words after `--` and values of options that take the
    next word (a commit message, a push option) are not options."""
    takes_value = _COMMIT_VALUE if sub == "commit" else _PUSH_VALUE if sub == "push" else set()
    out, skip = [], False
    for a in args:
        if skip:
            skip = False
            continue
        if a == "--":
            break
        if a in takes_value:
            skip = True
        if a.startswith("-"):
            out.append(a)
    return out


def _git_without_globals(cmd: str) -> list[str]:
    """Each git invocation that has global options, rebuilt as `git <subcommand> <args>` with its
    words quoted, so every text rule can read it as if no global option had been given."""
    out = []
    for words in _shell_segments(cmd):
        k = next((i for i, w in enumerate(words) if _GIT_EXE.search(w)), None)
        if k is None:
            continue
        rest = words[k + 1:]
        i = 0
        while i < len(rest) and rest[i].startswith("-"):
            i += 2 if rest[i] in _GIT_GLOBAL_VALUE else 1
        if i and i < len(rest):
            out.append("git " + " ".join(shlex.quote(w) for w in rest[i:]))
    return out


def _checkout_path_operand(args: list[str], bases: list[Path]) -> bool:
    """True if `git checkout` may restore paths: a pattern, `.`, pathspec magic, patch mode, a path
    that exists, or a word that does not look like a branch (git takes it as a path then)."""
    skip = False
    positional = 0
    for a in args:
        if skip:
            skip = False
            continue
        if a == "--":
            return True
        if a in ("-b", "-B", "--orphan"):
            skip = True  # a new branch name
            continue
        if a.startswith("--"):
            if a in ("--patch", "--force", "--merge") or a.startswith("--pathspec-from-file"):
                return True
            continue
        if a.startswith("-") and len(a) > 1:
            if re.search(r"[pfm]", a[1:]):
                return True  # patch, force (discards local changes), merge
            skip = a[-1] in "bB"  # -qb <new branch>
            continue
        positional += 1
        if positional > 1:
            return True  # git checkout <tree-ish> <path>..., the path need not exist
        if re.search(r"[*?\[]", a) or a in (".", "..") or a.startswith(":"):
            return True
        try:
            if any((b / a).exists() for b in bases):
                return True
        except (OSError, ValueError):
            return True
        if not ("/" in a or a.lower() in ("main", "master", "head", "-") or a.startswith("@")
                or re.fullmatch(r"[0-9a-fA-F]{7,40}", a)):
            return True
    return False


def _git_argument_check(cmd: str, root: Path | None = None, cwd: str | None = None) -> tuple[str, str] | None:
    """(DENY or ASK, reason) for git invocations found word by word, else None. The text rules
    read a flattened line; this reads arguments with their quoting, so an unknown global option,
    a quoted option or an attached redirect cannot hide the subcommand or an option."""
    result: tuple[str, str] | None = None
    for words in _shell_segments(cmd):
        k = next((i for i, w in enumerate(words) if _GIT_EXE.search(w)), None)
        if k is None:
            continue
        exe = _GIT_EXE.search(words[k]).group(1).lower()  # type: ignore[union-attr]
        if exe != "git":
            return DENY, "remote ref write without the gate (send-pack/http-push)"
        rest = words[k + 1:]
        i, unknown, config = 0, False, False
        while i < len(rest) and rest[i].startswith("-"):
            o = rest[i]
            if o in _GIT_GLOBAL_VALUE:
                config = config or o in ("-c", "--config-env")
                i += 2
                continue
            if o.startswith("--config-env="):
                config = True
            elif not (o in _GIT_GLOBAL_KNOWN or o.startswith(_GIT_ATTACHED_GLOBAL)):
                unknown = True
            i += 1
        if i >= len(rest):
            continue
        sub, args = rest[i].lower(), rest[i + 1:]
        if sub in ("send-pack", "http-push"):
            return DENY, "remote ref write without the gate (send-pack/http-push)"
        options = _git_options(sub, args)
        names = [a.split("=", 1)[0] for a in options if a.startswith("--")]
        # git accepts an unambiguous prefix of a long option (git archive --out=x)
        names = ["--output" if len(n) >= 5 and "--output".startswith(n) else
                 "--output-directory" if len(n) >= 10 and "--output-directory".startswith(n) else n
                 for n in names]
        short_o = any(re.fullmatch(r"-[a-zA-Z0-9]*o.*", a) and not a.startswith("--") for a in options)
        if "--output" in names or (sub == "archive" and short_o) \
                or (sub == "format-patch" and (short_o or "--output-directory" in names)):
            return DENY, "git writes a file of its choosing (--output, archive -o); use a redirect"
        if sub == "push":
            positional = 0
            first_ref = 2  # the first positional word names the repository...
            skip = False
            for a in args:
                if skip:
                    skip = False
                    continue
                name = a.split("=", 1)[0]
                if len(name) >= 5 and "--repo".startswith(name):  # --repo and its prefixes --rep
                    first_ref = 1  # ...unless --repo did; then any word may be a refspec
                    skip = "=" not in a
                elif a in _PUSH_VALUE:
                    skip = True
                elif a.startswith("--force") or a in ("--mirror", "--all", "--prune") \
                        or (re.match(r"-[^-]", a) and "f" in _short_flags(a, "o")) or a.startswith("+"):
                    return DENY, "force push or a push that can rewrite main"
                elif not a.startswith("-"):
                    positional += 1
                    dst = a.split(":")[-1]
                    if positional >= first_ref and re.fullmatch(r"(refs/heads/)?(main|master)", dst, re.I):
                        return DENY, "push to main"
                    if positional >= first_ref and (a == ":" or "*" in a):
                        return DENY, "matching or wildcard push refspec (can update main)"
        if sub == "commit":
            skip = False
            for a in args:
                if skip:
                    skip = False
                    continue
                if a == "--":
                    break
                if a in _COMMIT_VALUE:
                    skip = True
                elif a.startswith("--"):
                    name = a.split("=", 1)[0]
                    if any(full.startswith(name) and len(name) >= m for full, m in _COMMIT_DENY.items()):
                        return DENY, "commit without hooks or signing, or amend"
                elif re.fullmatch(r"-[a-zA-Z].*", a):
                    for j, ch in enumerate(a[1:]):
                        if ch == "n":
                            return DENY, "commit without hooks (-n)"
                        if ch in "mFCct":
                            skip = j == len(a) - 2  # the value is the next word
                            break
        ask = None
        if sub == "switch" and any(_git_long(a.split("=", 1)[0], ("--force", "--discard-changes", "--merge"), 1)
                                   or (re.match(r"-[^-]", a) and re.search(r"[fm]", _short_flags(a, "cC")))
                                   for a in args):
            ask = "git switch that discards or merges local changes"
        elif sub == "checkout" and _checkout_path_operand(
                args, [Path(b) for b in (root, cwd) if b is not None]):
            ask = "git checkout of a path, directory or pattern (use git switch for branches)"
        elif config:
            ask = "git -c / --config-env can name a program"
        elif unknown:
            ask = "unknown git global option"
        elif sub in ("update-index", "bundle", "checkout-index", "read-tree", "sparse-checkout"):
            ask = f"git {sub} changes the index or writes files"
        elif any(_git_long(name, _GIT_RUN_OPTIONS, 2) for name in names):
            ask = "git option that runs a program or prunes refs"
        elif sub == "fetch":
            positional = 0
            for a in args:
                if a.startswith("--"):
                    if _git_long(a.split("=", 1)[0], ("--force", "--update-head-ok", "--refmap",
                                                       "--recurse-submodules", "--update-shallow"), 2):
                        ask = "git fetch that forces, prunes or updates local refs"
                elif re.match(r"-[^-]", a):
                    if re.search(r"[pPfu]", _short_flags(a, "jo")):
                        ask = "git fetch that forces, prunes or updates local refs"
                else:
                    positional += 1
                    if positional > 1 and re.search(r":(?![/\\])\S", a):
                        ask = "git fetch into a local ref"
        if ask and result is None:
            result = (ASK, ask)
    return result


def normalize(cmd: str) -> str:
    """Lower case, '/' separators, quotes/escapes removed, whitespace collapsed. Removing quotes
    joins split spellings such as "data"/"raw" or d'a'ta/raw back into one token."""
    cmd = re.sub(r"[ \t]+", " ", cmd)  # one space: the message lookbehinds are fixed width
    cmd = _strip_commit_messages(_basetemp_command(cmd))  # the message text is not a command
    c = short_executables(plain_text(cmd))
    # a shell operator ends an option as whitespace does (git fetch -p&&x, git diff --ext-diff|cat);
    # `2>&1`, `>&2` and `&>` stay redirects
    c = re.sub(r"\s*(&&|\|\||;|(?<!>)\||(?<![<>0-9])&(?!>))\s*", r" \1 ", c).strip()  # `>|` is a redirect
    # git global options before the subcommand (git -C . push, git -c k=v push, git --git-dir=x push)
    return re.sub(r"\bgit((\s+(-c\s+\S+|--git-dir(=|\s+)\S+|--work-tree(=|\s+)\S+|--namespace(=|\s+)\S+"
                  r"|--no-pager|-p|--paginate|--bare|--no-replace-objects|--literal-pathspecs|--glob-pathspecs"
                  r"|--noglob-pathspecs|--icase-pathspecs|--no-optional-locks|--no-lazy-fetch|--no-advice"
                  r"|--config-env(=|\s+)\S+|--super-prefix(=|\s+)\S+|--exec-path=\S+))+)(?=\s)", "git", c)


def plain_text(text: str) -> str:
    """The steps of normalize() that never delete text. The gh published body is checked with this
    alone: commit-message removal, executable shortening and git option folding can drop prose."""
    c = text.lower().replace("\\", "/")
    c = re.sub(r"[\"'`^]", "", c)
    c = re.sub(r"/+", "/", c)
    return re.sub(r"\s+", " ", c).strip()


# full-path executables (/usr/bin/git, c:/program files/git/cmd/git.exe, c:/tools/gh.exe) -> bare names
_EXE_PATH = r"[^\s;&|()]*/(git|python[\d.]*|py|powershell|pwsh|bash|sh|cmd|node|gh)(\.exe)?(?=[\s;&|)]|$)"
_EXE_SUFFIX = r"\b(git|python[\d.]*|py|powershell|pwsh|bash|cmd|node|gh)\.exe\b"


def short_executables(c: str) -> str:
    """c is lower case with '/' separators. Shared by normalize() and the gh check in gh_published_body()."""
    return re.sub(_EXE_SUFFIX, r"\1", re.sub(_EXE_PATH, r"\1", c))


# `gh pr|issue create|edit|comment --body-file -` (or -F -) publishes what it reads on stdin. A quoted
# heredoc feeding it is published text, not a command: only `env` and `trading` check it. Anything
# uncertain is not split, and then the whole command is checked as one text.
_HEREDOC_OP = r"(?<!<)<<(?!<)"
_QUOTED_HEREDOC = re.compile(r"<<(-?)[ \t]*(['\"])(\w+)\2(?=[ \t\n]|$)")
_SEPARATORS = ("&&", ";", "\n")


def _shell_words(text: str) -> list[tuple[int, int]] | None:
    """Spans of the shell words in text; an unquoted newline is a word of its own. None unless the text
    is plain: no open quote, comment, command substitution, $'..' / $".." or backslash continuation."""
    words: list[tuple[int, int]] = []
    start, quote, i = None, "", 0
    while i < len(text):
        ch = text[i]
        if quote == "'":
            quote = "" if ch == "'" else quote
        elif ch == "`" or (ch == "$" and text[i + 1:i + 2] in ("(", "'", "\"")):
            return None
        elif ch == "\\":
            if text[i + 1:i + 2] in ("", "\n"):
                return None
            start = i if start is None else start
            i += 1
        elif quote == "\"":
            quote = "" if ch == "\"" else quote
        elif ch == "#":
            return None
        elif ch in " \t\n":
            if start is not None:
                words.append((start, i))
                start = None
            if ch == "\n":
                words.append((i, i + 1))
        else:
            quote = ch if ch in "'\"" else ""
            start = i if start is None else start
        i += 1
    if quote:
        return None
    if start is not None:
        words.append((start, len(text)))
    return words


def _is_gh(word: str) -> bool:
    w = plain_text(word)
    short = short_executables(w)
    return short == "gh" or (short != w and short.endswith(" gh"))


def gh_published_body(cmd: str) -> tuple[str, str] | None:
    """(operational text, published body) for `[cd DIR && ...] gh pr|issue create|edit|comment ...
    --body-file -|-F - <<'WORD'` (or <<"WORD", <<-) with exactly one heredoc that closes; else None.
    Every byte outside the body stays in the operational text."""
    ops = [m.start() for m in re.finditer(_HEREDOC_OP, cmd)]
    if len(ops) != 1 or "@'" in cmd or "@\"" in cmd:  # one heredoc, no PowerShell here-string
        return None
    op = ops[0]
    spans = _shell_words(cmd[:op])
    if spans is None:
        return None
    words = [cmd[a:b] for a, b in spans]
    k = 0
    while True:  # only `cd DIR` may come before gh (nothing that can redefine gh)
        while k < len(words) and words[k] == "\n":
            k += 1
        if (k + 2 < len(words) and words[k] == "cd" and words[k + 2] in _SEPARATORS
                and not re.search(r"[(){}<>;&|\n]", words[k + 1])):
            k += 3
            continue
        break
    if k >= len(words) or not _is_gh(words[k]):
        return None
    if re.search(r"[;&|()`\n]|\$\(", cmd[spans[k][0]:op]):
        return None
    args = words[k + 1:]
    if len(args) < 2 or args[0] not in ("pr", "issue") or args[1] not in ("create", "edit", "comment"):
        return None
    if not any(a in ("--body-file", "-F") and b == "-" for a, b in zip(args, args[1:])):
        return None
    m = _QUOTED_HEREDOC.match(cmd, op)
    nl = cmd.find("\n", m.end()) if m else -1
    if nl < 0 or _shell_words(cmd[m.end():nl]) is None:
        return None
    dash, word = m.group(1), m.group(3)
    pos = nl + 1
    while pos < len(cmd):
        end = cmd.find("\n", pos)
        end = len(cmd) if end < 0 else end
        line = cmd[pos:end]
        if line == word or (dash and line.lstrip("\t") == word):  # a trailing \r never closes it
            return cmd[:nl + 1] + cmd[pos:], cmd[nl + 1:pos]
        pos = end + 1
    return None


PROTECTED = (r"(data/raw\b|/locked\b|locked/|research_v04\.toml|research_v04_preregistration"
             r"|research_v05\.toml|research_v05_preregistration\.md|\.claude/settings|\.claude/hooks"
             r"|docs/tasks/[^/\s]+/(work_order\.md|errata-[^/\s]*\.md)"
             r"|docs/research_[^/\s]*_preregistration[^/\s]*\.md|configs/(research|bt4)_[^/\s]*\.toml"
             r"|tests/test_(agent_guard|skills|repo_hygiene)\.py|docs/agent_workflow\.md|\.claude/skills"
             r"|moneylab-state\b)")
# pytest options that write a file at the given path
PYTEST_OUTPUT = r"--(junit-?xml|log-file|report-log|resultlog|html|debug|json-report-file)(=|\s+)\S*"
# pytest -o/--override-ini key=value (log_file=..., cache_dir=...): the value can be a path
PYTEST_INI = r"(?<!\S)(?:-[a-z]*o\s*|--override-ini(?:=|\s+))[\w.-]+="  # -o, -qo, -qokey=v
# pytest options that load another configuration or change it from the environment: approval
PYTEST_CONFIG = (r"\bpytest\b[^;&|\n]*\s(-[a-z]*[oc]\S*|--(override-ini|config-file|inifile|rootdir)\b)"
                 r"|\bpytest_addopts\b")

# The routine pytest forms that run without a prompt (settings.json allows pytest; this closes the list):
# -q/-x/-v flags, -p no:cacheprovider, --basetemp under C:/mltmp/pytest-bt/, -k <word>, --tb=<style>,
# and test paths under tests/. Anything else (a report file, a plugin, another rootdir) asks.
PYTEST_CALL = r"(?:^|\s)(?:\S*python[\w.]*(?:\s+-[a-z]+)*\s+-m\s+pytest|\S*pytest(?:\.exe)?)(?=\s|$)"
# --basetemp values are decided by the basetemp rule (allowed root, junctions, protected parents)
_PYTEST_FLAG = re.compile(r"-[qxvs]+|-r[a-z]+|--tb=(short|no|line|long|native)|--basetemp=\S+")
_PYTEST_VALUE = {"-p": re.compile(r"no:cacheprovider"), "-k": re.compile(r"[a-z0-9_]+"),
                 "--basetemp": re.compile(r"\S+")}
# a test selection: a path (relative or absolute, no option, no `=`) with optional ::node ids
_PYTEST_PATH = re.compile(r"([a-z]:)?[a-z0-9_./][a-z0-9_./-]*(::[a-z0-9_\[\]-]+)*")


_REDIRECTION = r"(?:\d*|&)(?:>>?\|?|<)\s*(?:&\s*\d+|[^\s;&|()<>]+)"


def _pytest_case_odd(raw: str) -> str | None:
    """A pytest option spelled with an upper-case letter (-V is --version and exits 0 without running tests;
    normalize() lower-cases it into -v). -r<chars> takes report letters (-rA) and is left to the grammar.
    Redirections are dropped first, as in _pytest_odd_argument, so an attached one (-VV>out) hides nothing."""
    raw = re.sub(_REDIRECTION, " ", raw)
    for seg in re.split(r"[;&|\n]", raw):
        m = re.search(PYTEST_CALL, seg, re.I)
        if m is None:
            continue
        for w in seg[m.end():].split():
            w = w.replace('"', "").replace("'", "")  # "-VV" and '-V' reach pytest without the quotes
            name = w.split("=", 1)[0]
            if name.startswith("--") and name != name.lower():
                return w
            if re.fullmatch(r"-[a-zA-Z]+", w) and not w.startswith("-r") and w != w.lower():
                return w
    return None


def _pytest_odd_argument(c: str) -> str | None:
    """The first argument of a pytest call in c (normalize()d, quoted words joined) that is not one of
    the routine forms, else None."""
    # drop redirections with their targets (checked as write destinations) before splitting on &:
    # 2>&1, &>f, >f, 2> f, < f may stand between arguments and pytest still reads the words after them
    c = re.sub(_REDIRECTION, " ", c)
    for seg in re.split(r"[;&|\n]", c):
        m = re.search(PYTEST_CALL, seg)
        if m is None:
            continue
        words = seg[m.end():].split()
        i = 0
        while i < len(words):
            w = words[i]
            if re.match(r"\d*[<>]|&", w):
                return w  # a redirection the line above could not read
            if w in _PYTEST_VALUE:
                if i + 1 >= len(words) or not _PYTEST_VALUE[w].fullmatch(words[i + 1]) or ".." in words[i + 1]:
                    return w
                i += 2
                continue
            if not ((_PYTEST_FLAG.fullmatch(w) or _PYTEST_PATH.fullmatch(w)) and ".." not in w):
                return w.replace(_SPACE, " ").replace(_META, "?")
            i += 1
    return None


# Gate G5 RULES (src/moneylab/ops/policy.py), mirrored here: the guard is standard library only and
# must not import working-tree code. tests/test_agent_guard.py compares the two classifiers.
_G5_RULE_FILES = frozenset({
    "src/moneylab/__init__.py", "claude.md", "agents.md", "docs/agent_workflow.md", "tests/test_agent_guard.py",
    "tests/test_skills.py", "tests/test_repo_hygiene.py", "tests/test_ops_agent_merge.py", "pyproject.toml",
    ".gitignore", ".gitattributes", "pytest.ini", ".pytest.ini", "pytest.toml", ".pytest.toml", "tox.ini",
    "setup.cfg", "mypy.ini", ".mypy.ini", "ruff.toml", ".ruff.toml", ".coveragerc"})
_G5_RULE_DIRS = (".claude", ".github", "src/moneylab/ops", "docs/tasks")
_G5_EXEC_SUFFIXES = (".exe", ".com", ".bat", ".cmd", ".dll", ".pth", ".pyd", ".pyc", ".pyo", ".so")
_G5_ANY_DEPTH = frozenset({"sitecustomize.py", "usercustomize.py", "sitecustomize", "usercustomize",
                           "__pycache__", ".gitattributes", ".gitignore"})


def g5_rule_path(p: str, anchored: bool = True) -> bool:
    """True if the repository path p (lower case, '/' separators) is a gate G5 RULES path. With
    anchored=False p may be only the tail of a longer path: the rules that hold only at the
    repository root (a module or package there shadows an installed one) are left out."""
    parts = p.split("/")
    return (p in _G5_RULE_FILES or any(p == d or p.startswith(d + "/") for d in _G5_RULE_DIRS)
            or re.fullmatch(r"requirements[^/]*\.txt", p) is not None or p.endswith(_G5_EXEC_SUFFIXES)
            or any(part in _G5_ANY_DEPTH for part in parts)
            or (p.startswith("src/") and not p.startswith("src/moneylab/"))
            or (anchored and ((len(parts) == 1 and p.endswith(".py"))
                              or (len(parts) == 2 and parts[1] == "__init__.py"))))


_SPACE = "\ue000"  # stands for a space inside a quoted word until the word is classified
_META = "\ue001"  # stands for a shell operator character (& ; | ( ) < >) inside a quoted word


def _join_quoted(cmd: str) -> str:
    """cmd with whitespace inside quotes (and an escaped space) replaced by _SPACE and shell operator
    characters inside quotes replaced by _META, so that a quoted path such as "tmp & dir/../x" stays
    one word after normalize() removes the quotes and spaces the operators."""
    cmd = re.sub(r"\\ ", _SPACE, cmd)
    return re.sub(r"\"[^\"]*\"|'[^']*'",
                  lambda m: re.sub(r"[&;|()<>]", _META, re.sub(r"\s", _SPACE, m.group(0))), cmd)


def _destination(token: str, base: str | None = None, root: str | None = None) -> tuple[str, str] | None:
    """(DENY, rule) for a protected path or git internals, (ASK, "rule-file") for a G5 rule path,
    else None. The token is a written path as the command spells it. `.` and `..` components are
    resolved first. It may be absolute or in another worktree, so every trailing part is tried;
    root-only rules apply when base (the repository path of the directory the command runs in,
    "" for the root, None if outside or unknown) places it, or when the path is absolute and
    lies under root (lower case, '/' separators)."""
    t = token.replace(_SPACE, " ").replace(_META, "_").strip("'\"").replace("\\", "/").lower()
    candidates = {t, t.split("=")[-1]}
    if ":" in t and not re.match(r"[a-z]:/", t):
        candidates.add(t.split(":")[-1])  # rev:path, key:path
    found = None
    for cand in candidates:
        parts: list[str] = []
        for x in cand.split("/"):
            if x in ("", "."):
                continue
            if x == ".." and parts and parts[-1] != "..":
                parts.pop()
                continue
            parts.append(x)
        joined = "/".join(parts)
        if re.search(PROTECTED, ("/" if cand.startswith("/") else "") + joined):
            return DENY, "protected-path"
        if ".git" in parts:
            return DENY, "raw-or-git"
        if any(x not in (".", "..") and x.endswith((".", " ")) for x in cand.split("/")):
            found = (ASK, "rule-file")  # Windows drops a trailing dot or space: CLAUDE.md. is CLAUDE.md
        if root and base is not None and not re.match(r"([a-z]:)?/", cand):
            # resolve against the directory the command runs in: ../<this repo>/x comes back into it
            full = posixpath.normpath(posixpath.join(root, base, cand)) if base else \
                posixpath.normpath(posixpath.join(root, cand))
            if full.startswith(root + "/"):
                rel = full[len(root) + 1:]
                if re.search(PROTECTED, rel):
                    return DENY, "protected-path"
                if g5_rule_path(rel):
                    found = (ASK, "rule-file")
        relative = not re.match(r"([a-z]:)?/", cand) and ".." not in parts
        if relative and base is not None and g5_rule_path((base + "/" + joined).strip("/")):
            found = (ASK, "rule-file")
        absolute = re.sub(r"^/([a-z])/", r"\1:/", ("/" if cand.startswith("/") else "") + joined)
        if root and ".." not in parts and absolute.startswith(root + "/") \
                and g5_rule_path(absolute[len(root) + 1:]):
            found = (ASK, "rule-file")
        if any(g5_rule_path("/".join(parts[i:]), anchored=False) for i in range(len(parts))):
            found = (ASK, "rule-file")
    return found


_UNKNOWN_BASE = "\ue002"  # a cd whose target the guard cannot place ($VAR, ~, -)


def _msys(path: str) -> str:
    """Git Bash spells C:/x as /c/x."""
    return re.sub(r"^/([a-z])(?=/|$)", r"\1:", path)


def _command_bases(c: str, root: Path, cwd: str | None, upto: int | None = None) -> list[str | None]:
    """The directories a relative path at position `upto` of line c may start from, as repository paths
    ("" for the root, None outside root, _UNKNOWN_BASE when a cd cannot be placed). The hook's cwd (else
    the root), changed by each `cd`/`pushd` before `upto` in order, a relative one resolved against the
    directories before it. After `cd X &&` the next command runs only in X; after `cd X;`, `||` or `|`
    (the cd may fail, or run in a pipe) both count. With parentheses or braces before `upto`, or with no
    position, every directory the line names counts."""
    r = str(root).replace("\\", "/").lower().rstrip("/")
    start = _msys((cwd or str(root)).replace("\\", "/").lower().rstrip("/"))
    every = upto is None or bool(re.search(r"[(){}]", c[:upto]))
    cur: list[str] = [start]
    seen: list[str] = [start]
    stack: list[list[str]] = []
    verbs = r"cd|pushd|popd|chdir|set-location|sl|push-location|pop-location"
    # cmd.exe `cd /d X` (the /d switch is a word of its own: Git Bash `cd /d/a/x` is the path D:/a/x)
    for m in re.finditer(r"(?:^|[;&|(\n]\s*)(?:(?:builtin|command)\s+)?(" + verbs + r")\b((?:\s+/d(?=\s))?)"
                         r"\s*([^\s;&|()]*)", c):
        if not every and m.start() >= upto:
            break
        verb = m.group(1)
        target = _msys(m.group(3).replace("\\", "/").rstrip("/"))
        if verb in ("popd", "pop-location"):
            new = stack.pop() if stack else [_UNKNOWN_BASE]  # back to the directory before the pushd
            cur = new if re.match(r"\s*&&", c[m.end():]) else cur + new
            seen += new
            continue
        if verb in ("pushd", "push-location"):
            stack.append(list(cur))
        if not target or target.startswith(("$", "~", "%", "-")) or "`" in target or re.search(r"[*?\[{]", target):
            new = [_UNKNOWN_BASE]
        elif re.match(r"[a-z]:/|/", target + "/"):
            new = [posixpath.normpath(target)]
        else:
            new = [_UNKNOWN_BASE if d == _UNKNOWN_BASE else posixpath.normpath(posixpath.join(d, target))
                   for d in cur]
        cur = new if re.match(r"\s*&&", c[m.end():]) else cur + new
        seen += new
    seg_start = 0 if upto is None else max(c.rfind(x, 0, upto) for x in ";&|(\n") + 1
    for m in re.finditer(r"\benv\b[^;&|()\n]*?\s(?:-[a-z]*c\s*|--c[a-z]*(?:=|\s+))([^\s;&|()]+)",
                         c[seg_start:] if upto is None else c[seg_start:upto]):
        target = _msys(m.group(1).replace("\\", "/").rstrip("/"))
        if target.startswith(("$", "~", "%", "-")) or "`" in target or re.search(r"[*?\[{]", target):
            new = [_UNKNOWN_BASE]
        elif re.match(r"[a-z]:/|/", target + "/"):
            new = [posixpath.normpath(target)]
        else:
            new = [_UNKNOWN_BASE if d == _UNKNOWN_BASE else posixpath.normpath(posixpath.join(d, target))
                   for d in cur]
        cur = cur + new
        seen += new
    out: list[str | None] = []
    for d in (seen if every else cur):
        b = _UNKNOWN_BASE if d == _UNKNOWN_BASE else "" if d == r else \
            d[len(r) + 1:] if d.startswith(r + "/") else None
        if b not in out:
            out.append(b)
    return out


def _worst(decisions: list[tuple[str, str] | None]) -> tuple[str, str] | None:
    for want in (DENY, ASK):
        for d in decisions:
            if d is not None and d[0] == want:
                return d
    return None


@functools.lru_cache(maxsize=8)
def _shell_worktree_roots(root: str) -> tuple[str, ...]:
    """The other registered worktrees of root's repository (lower case, '/' separators); () if git cannot
    tell (the suffix rules still apply then)."""
    try:
        roots = _worktree_roots(Path(root))
    except (OSError, subprocess.SubprocessError):
        return ()
    return tuple(r for x in roots if (r := _msys(x.replace("\\", "/").lower().rstrip("/"))) != root)


def _brace_alternatives(word: str, limit: int = 64) -> list[str] | None:
    """The words Bash brace expansion makes of word ({a,b} groups without nesting), iteratively; None when
    there would be more than limit (the caller asks)."""
    words = [word]
    for _ in range(16):
        nxt: list[str] = []
        changed = False
        for w in words:
            m = re.search(r"\{([^{}]*,[^{}]*)\}", w)
            if m is None:
                nxt.append(w)
                continue
            changed = True
            nxt += [w[:m.start()] + alt + w[m.end():] for alt in m.group(1).split(",")]
            if len(nxt) > limit:
                return None
        words = nxt
        if not changed:
            return words
    return None  # more than 16 groups


_UNSUPPORTED_EXPANSION = re.compile(r"\{[^{}]*\.\.[^{}]*\}|\[\[?[:=.]|\{[^{}]*\{")


def _destination_any(token: str, bases: list[str | None], root: str, expand: bool = False
                     ) -> tuple[str, str] | None:
    """_destination over every possible base and every brace alternative of token; a relative word under a
    cd the guard cannot place asks. expand (operands of a file-changing command): a glob is matched against
    the files that exist, and asks when its directory is unknown."""
    if len(token) > 4096 or token.count("{") > 16 or token.count("*") + token.count("?") > 64 \
            or _UNSUPPORTED_EXPANSION.search(token):
        return ASK, "rule-file"  # expansion the guard does not enumerate: {a..z}, [[:alpha:]], nesting, size
    alternatives = _brace_alternatives(token)
    if alternatives is None:
        return ASK, "rule-file"
    try:
        return _worst([_destination_one(t, bases, root, expand) for t in alternatives])
    except RecursionError:
        return ASK, "rule-file"


def _case_free(pattern: str) -> str:
    """pattern (lower-cased by normalize()) matching either case of every letter, on a case-sensitive file
    system (CLAUDE.m? finds CLAUDE.md, and the lower-cased root still finds the checkout); Windows file
    systems ignore case already, so the pattern is returned unchanged there."""
    if os.name == "nt":
        return pattern
    if re.search(r"\[[^\]]*-[^\]]*\]", pattern):
        # a range ([a-f], [!f-z]) changes meaning when both cases are added; the caller asks
        raise ValueError("bracket range in a glob on a case-sensitive file system")
    out: list[str] = []
    inside = False
    for ch in pattern:
        if ch == "[" and not inside:
            inside = True
            out.append(ch)
        elif ch == "]" and inside:
            inside = False
            out.append(ch)
        elif ch.isalpha():
            both = ch.lower() + ch.upper()
            out.append(both if inside else f"[{both}]")
        else:
            out.append(ch)
    return "".join(out)


def _destination_one(token: str, bases: list[str | None], root: str, expand: bool) -> tuple[str, str] | None:
    """One word. `~+` is the current directory; `~-` and `~N` (the directory stack) are a directory the
    guard cannot place. A Windows alternate-stream suffix (`CLAUDE.md::$DATA`, `x.md:s`) is dropped for a
    second reading. A path in another registered worktree is classified there too, root-only rules
    included (C:/MoneyLab/coverage.py)."""
    tilde = re.match(r"~(\+|-|[+-]?\d+)(?=/|$)", token.replace("\\", "/"))
    if tilde:
        token = token[tilde.end():].lstrip("/\\") or "."
        if tilde.group(1) != "+":
            bases = [_UNKNOWN_BASE]
    tokens = [token]
    if expand and re.search(r"[*?\[]", token):
        t = _msys(token.replace(_SPACE, " ").replace("\\", "/"))
        if re.match(r"([a-zA-Z]:)?/", t):
            patterns = [t]
        else:
            if _UNKNOWN_BASE in bases:
                return ASK, "rule-file"
            patterns = [posixpath.join(root, b, t) if b else posixpath.join(root, t) for b in bases if b is not None]
        try:
            for p in patterns:
                found_paths = list(itertools.islice(glob.iglob(_case_free(p)), 201))
                if len(found_paths) > 200:
                    return ASK, "rule-file"  # more matches than the guard classifies
                tokens += [x.replace("\\", "/").lower() for x in found_paths]
        except (OSError, ValueError, re.error, RecursionError):
            return ASK, "rule-file"
    m = re.match(r"((?:[a-zA-Z]:)?[^:]+):", token)
    if m:
        tokens.append(m.group(1))
    found = _worst([_destination(t, None if b == _UNKNOWN_BASE else b, root) for t in tokens for b in bases])
    for t in tokens:
        x = _msys(t.replace(_SPACE, " ").strip("'\"").replace("\\", "/").lower())
        fulls = [posixpath.normpath(x)] if re.match(r"[a-z]:/", x) else [
            posixpath.normpath(posixpath.join(root, b, x) if b else posixpath.join(root, x))
            for b in bases if b is not None and b != _UNKNOWN_BASE]
        for full in fulls:
            parts = full.split("/")
            if full.startswith(root + "/") or not (g5_rule_path(parts[-1]) or g5_rule_path("/".join(parts[-2:]))):
                continue  # only root-only rules (a root module or package) need the worktree's own root
            for wr in _shell_worktree_roots(root):
                if full.startswith(wr + "/"):
                    found = _worst([found, _destination(full[len(wr) + 1:], "", wr)])
    t = token.replace("\\", "/")
    if found is None and _UNKNOWN_BASE in bases and not re.match(r"([a-zA-Z]:)?/", t):
        return ASK, "rule-file"
    return found


def _write_destinations(c: str) -> tuple[list[str], list[str]]:
    """(paths a command certainly writes, words of commands that may write one of their operands).
    c is normalize()d: lower case, '/' separators, quotes removed, operators spaced."""
    sure = re.findall(r"(?<!>)>>?\|?\s*(?!&)([^\s;&|()<>]+)", c)  # >, >>, >|, 2>, &> (not 2>&1)
    # >& file and >&file write the file (bash); >&2, 2>&1 and >&- only move descriptors. Only the target
    # decides: a digit before >& (2>&1, or the 1 of HEAD~1>&f, which bash keeps in the word) changes nothing.
    sure += re.findall(r"(?<!>)>&\s*(?![\d-]+(?:[\s;&|)]|$))([^\s;&|()<>]+)", c)
    for m in re.finditer(r"\b(tee|out-file|set-content|add-content)\b((\s+[^\s;&|()<>]+)+)", c):
        sure += [w for w in m.group(2).split() if not w.startswith("-")]
    sure += re.findall(r"--(?:junit-?xml|log-file|report-log|resultlog|html|debug|json-report-file)(?:=|\s+)(\S+)", c)
    # curl -o FILE / --output FILE (also in a cluster: -so FILE, -oFILE); wget -O FILE / --output-document
    # (lower-cased here, so wget -O reads as -o too). No older rule reads these, so protected ones are kept.
    downloads: list[str] = []
    for seg in re.split(r"[;&|\n]", c):
        if re.search(r"(?:^|\s|/)(?:curl|wget)(?:\.exe)?(?=\s|$)", seg):
            downloads += re.findall(r"\s(?:-[a-z]*o\s*|--output(?:-document)?(?:=|\s+))([^\s;&|()<>]+)", seg)
    sure += re.findall(PYTEST_INI + r"(\S+)", c)
    maybe: list[str] = []
    for seg in re.split(r"[;&|\n]", c):
        if re.search(MUTATE, seg) or re.search(r"\bgit\s+checkout\b", seg):
            words = seg.split()
            while words and "=" in words[0]:
                words.pop(0)  # VAR=value before the command
            maybe += words[1:]  # the command word itself (python.exe, cp) is not an operand
    # PROTECTED paths keep their own, older rules (protected-path deny, the G4 operand check),
    # unless the word has a part those rules do not read (a quoted space, a `..`)
    def own(w: str) -> bool:
        return _SPACE in w or _META in w or "/.." in w or w.startswith("..")
    return ([w for w in sure if own(w) or not re.search(PROTECTED, w)] + downloads,
            [w for w in maybe if own(w) or not re.search(PROTECTED, w)])


MUTATE = (r"(\b(rm|rmdir|rd|del|erase|mv|move|ren|rename|cp|copy|xcopy|robocopy|tee|touch|truncate|shred"
          r"|attrib|icacls|takeown|chmod|chown|ln|mklink|sed|perl|dd|unlink|rmtree|gunzip)\b"
          r"|(?:(?:^|[;&|(\n])\s*(?:[\w.]+=\S*\s+)*|\b(?:sudo|doas|command|exec|nohup|nice|time|env)\s+)"
          r"(?:[^\s;&|()<>]*/)?patch(?:\.exe)?\s+\S"
          r"|\bgit\s+(checkout-index|read-tree)\b|(?:(?:^|[;&|(])\s*(?:[\w.]+=\S*\s+)*"
          r"|\b(?:sudo|doas|command|exec|nohup|nice|ionice|time|timeout|stdbuf|env)\b"
          r"(?:\s+(?:-[ucsnkpgd]|--(?:unset|chdir|split-string|signal|kill-after|adjustment|user|group))\s+\S+"
          r"|\s+(?!(?:[^\s;&|()<>]*/)?(?:pip\d*|npm|pnpm|yarn|make|apt|apt-get|brew|choco|winget|scoop|cargo|go"
          r"|gem|poetry|uv|conda|dotnet|py|python(?:\d[\d.]*)?)(?:\.exe)?(?=\s|$))\S+)*?\s+)"
          r"(?:[^\s;&|()<>]*/)?install(?:\.exe)?\s+\S"
          r"|\b(remove|move|rename|copy|set|clear|new)-item\b|\b(set|add|clear)-content\b|\bout-file\b"
          r"|\bopen\([^)]*,\s*(mode\s*=\s*)?[rwabxt+]*[wax+][rwabxt+]*\s*[,)]"
          r"|\.write\(|write_text|write_bytes|os\.replace|os\.rename|os\.remove)")
DELETE_MOVE = (r"(\b(rm|rmdir|rd|del|erase|mv|move|ren|rename|unlink|rmtree)\b|\b(remove|move|rename)-item\b"
               r"|os\.remove|shutil\.move)")
RECURSIVE_DELETE = (r"(\brm\s+(-\w*r\w*|--recursive)\b|\bremove-item\b.*-r(ecurse)?\b|\b(rmdir|rd)\s+/s\b"
                    r"|\brmtree\b|\bdel\s+/s\b)")

DENY_RULES: list[tuple[str, str]] = [
    # system clock, time service, registry, power (read-only queries stay allowed)
    ("clock", r"\bw32tm(\.exe)?\b(?!\s+[-/](query|stripchart|monitor|tz|ntte|ntpte|dumpreg)\b)"),
    ("clock", r"\bset-date\b|\bdate\s+(-s|--set)\b|\btimedatectl\s+set|\bhwclock\b"),
    ("clock", r"(^|[;&|(]\s*)(cmd(\.exe)?\s+/c\s+)?(date|time)\s+\d"),
    ("clock", r"\b(stop|start|restart|set)-service\b.*\bw32time\b|\bnet\s+(stop|start)\s+w32time\b"
              r"|\bsc(\.exe)?\s+(config|stop|start|delete|failure)\s+w32time\b"),
    ("registry", r"\breg(\.exe)?\s+(add|delete|import|restore|load|unload|copy|save)\b|\bregedit\b"
                 r"|\b(set|new|remove|rename|copy|move|clear)-item(property)?\b.*\b(hk(lm|cu|cr|u|cc):|registry::)"),
    ("power", r"\bpowercfg(\.exe)?\b(?!\s+[-/](q|query|a|availablesleepstates|requests|getactivescheme|l|list)\b)"),
    ("power", r"\b(shutdown|restart-computer|stop-computer|bcdedit|diskpart)\b|\bformat\s+[a-z]:"),
    # git history and working-tree destruction
    ("git", r"\bgit\s+push\b[^;&|\n]*(\s--force\b|\s--force-with-lease\b|\s-f\b|\s\+\S)"),
    ("git", r"\bgit\s+push\b[^;&|\n]*(\s(origin\s+)?(head:)?|:)(refs/heads/)?(main|master)\b"),
    ("git", r"\bgit\s+add\s+(.*\s)?(-a|--all|\.|\*)(\s|$)"),
    # plumbing that writes remote refs without git push
    ("git", r"\bgit(\s+|-)(send-pack|http-push)\b"),
    ("git", r"\bgit\s+(clean|filter-branch|filter-repo)\b|\bgit\s+reset\s+.*--hard\b|\bgit\s+reset\s+--hard\b"),
    ("git", r"\bgit\s+stash\s+(drop|clear)\b|\bgit\s+branch\s+.*--delete\s+--force\b|\bgit\s+update-ref\s+-d\b"),
    ("git", r"\bgit\s+commit\b[^;&|\n]*(--no-verify|\s-n\b|--no-gpg-sign)"
            r"|\bgit\s+commit\b[^;&|\n]*\s-(?!-)[a-z]*n[a-z]*(\s|$)"),  # -n inside a short option cluster
    ("git", r"\bgit\s+commit\b[^;&|\n]*\s--amend\b"),
    # git writes a file of its choosing; use a redirect (not a -m message, not a pathspec after --)
    ("git", r"\bgit\b(?:(?!\s--\s)[^;&|\n])*(?<!\s-m)(?<!\s--message)\s--output(=|\s)"),
    # trading, keys, secrets (the project is read-only; see CLAUDE.md absolute rules)
    ("trading", r"/v1/orders?\b|\b(place|create|submit|cancel)_order\b|\bupbit_(access|secret)_key\b"
                r"|\bprivate_key\b|\bseed[_ ]?phrase\b|\bmnemonic\b"),
    # .env, .env.local, .envrc, rev:.env, ... but not exactly .env.example
    ("env", r"(^|[\s/=<>:'\"])\.env(?!\.example(?=$|[\s/'\";&|<>)]))"),
    # remote code and obfuscation
    ("exec", r"\b(invoke-expression|iex)\b|\s-enc(odedcommand)?\s"
             r"|\b(curl|wget|iwr|invoke-webrequest|irm|invoke-restmethod)\b.*\|\s*(sh|bash|pwsh|powershell|python|py)\b"),
    ("hooks", r"disableallhooks"),
    # operating rules v3: only the merge gate merges
    # (the `gh pr merge` command form is MERGE_CLI, checked separately)
    ("merge-direct", # REST merge endpoints, a write to the main ref, GraphQL merge, queue and ref mutations,
                     # through gh api or any HTTP client
                     r"\b(gh\s+api|curl|wget|http|https|invoke-webrequest|invoke-restmethod|iwr|irm)\b[^;&|\n]*"
                     r"(/pulls/[^/\s]+/merge\b|/merges\b|/git/refs/heads/(main|master)\b"
                     r"|\b(mergepullrequest|enablepullrequestautomerge|mergebranch|enqueuepullrequest"
                     r"|updaterefs?|deleteref|createref|createcommitonbranch)\b)"),
]

# `gh [-R x | -Rx | --repo x] pr merge` as the command itself: only gh's repository option may stand
# between gh and `pr merge`.
MERGE_CLI = r"\bgh(\s+(-r\S+|(-r|--repo)(\s+|=)\S+))*\s+pr\s+merge\b"

# Inline code (python -c, python - <<EOF) is opaque to path matching. Read-only analysis passes;
# anything that can change files, start processes or run generated code needs approval.
INLINE_CODE = r"(^|[\s;&|(])(python[\d.]*|py)\s+(-[a-z]+\s+)*(-c|-)(\s|$)"
INLINE_EFFECT = (r"\bos\.(remove|unlink|rmdir|removedirs|rename|renames|replace|chmod|truncate|system|popen"
                 r"|exec\w*|spawn\w*|startfile|makedirs|mkdir|link|symlink)\b|\bshutil\.\w+"
                 r"|\.(unlink|rmdir|write_text|write_bytes|write|writelines|touch|rename|replace|chmod|mkdir"
                 r"|symlink_to|hardlink_to)\("
                 r"|\bopen\([^)]*,\s*(mode\s*=\s*)?[rwabxt+]*[wax+][rwabxt+]*\s*[,)]"
                 r"|\b(subprocess|ctypes|importlib|__import__|socket|urllib|requests|http\.client)\b"
                 r"|\b(exec|eval|compile)\(|\batomic_write\w*|\bdump\(|\bsave\w*\(")
# Running a script file: approval unless git tracks it (reviewed code).
SCRIPT_RUN = (r"(^|[\s;&|(])(python[\d.]*|py|bash|sh|node|pwsh|powershell)\s+((-[a-z]+\s+)*)"
              r"(-file\s+)?(?P<script>[^\s;&|()]+\.(py|sh|ps1|js|bat|cmd))(?=[\s;&|)]|$)"
              r"|(^|[;&|(]\s*)(&\s*)?(?P<direct>[^\s;&|()]+\.(ps1|sh|bat|cmd))(?=[\s;&|)]|$)")

ASK_RULES: list[tuple[str, str]] = [
    ("basetemp", r"(?<!\S)--basetemp(?==|\s|$)"),
    ("git-commit", r"\bgit\s+commit\b"),
    ("git-push", r"\bgit\s+push\b"),
    ("git-history", r"\bgit\s+(merge|rebase|pull|cherry-pick|revert|tag|am|apply|reset|restore|rm|stash"
                    r"|replace)\b"
                    r"|\bgit\s+checkout\s+(--|\.)|\bgit\s+branch\s+(-d|-m|--delete|--move)\b"
                    r"|\bgit\s+checkout\s+[^;&|]*\s--(\s|$)|\bgit\s+worktree\s+(remove|move|prune)\b"
                    r"|\bgit\s+branch\s+([^;&|]*\s)?(-f|--force)\b|\bgit\s+(update-ref|symbolic-ref)\b"),
    ("git-config", r"\bgit\s+(config|remote\s+(add|set-url|remove|rm))\b"),
    # staging beyond literal paths: any option (-u, -p, --update, ...), a `.` or `..` path component
    # (./  ././  x/..), pathspec magic (:/ :!x) or a glob
    ("git-add-broad", r"\bgit\s+add\b[^;&|\n]*\s['\"]?(-(?!-(\s|$))|:|\S*[*?\[]"
                      r"|(\S*[/\\])?\.\.?([/\\]\S*)?['\"]?(\s|$))"),
    # read-looking git that writes or runs programs: config overrides, transport programs, external
    # diff/textconv, pruning refs, a fetch into a named local ref (a URL scheme:/... is not a refspec)
    ("git-write", r"\bgit\s+-c\s|\bgit\b[^;&|\n]*\s(--upload-pack|--receive-pack|--exec|--ext-diff|--textconv"
                  r"|--prune|--prune-tags)(=|\s|$)"
                  r"|\bgit\s+fetch\b[^;&|\n]*\s\+?[^\s:]*:(?![/\\])\S"
                  # short fetch options (lower-cased): -p/-P prune, -f force, -u update the checked-out branch
                  r"|\bgit\s+fetch\b[^;&|\n]*\s-[a-z]*[pfu][a-z]*(\s|$)"
                  r"|\bgit\s+fetch\b[^;&|\n]*\s--(force|update-head-ok|refmap|recurse-submodules)\b"),
    ("github", r"\bgh\s+(?!(--version|auth\s+status|pr\s+(view|list|status|diff|checks)|run\s+(view|list))\b)"),
    ("deps", r"\b(pip|pip3|uv)\s+(install|uninstall)\b|-m\s+pip\s+(install|uninstall)\b"),
    ("schedule", r"\b(schtasks|register-scheduledtask|crontab)\b"),
    ("recursive-delete", RECURSIVE_DELETE),
]


_ROUTINE_FLAGS = {"-q", "--quiet", "-u", "--set-upstream"}
_AGENT_BRANCH = re.compile(r"agent/[A-Za-z0-9][A-Za-z0-9._/-]{0,100}")


def _routine_segment(words: list[str]) -> str | None:
    """'gh-pr' or 'git' for one allowed v3 routine step (words are unquoted), else None."""
    if words[:1] == ["cd"] and len(words) == 2:
        return "cd"
    if words[:2] == ["git", "add"] and len(words) > 2:
        rest = words[2:]
        paths = rest[1:] if rest[0] == "--" else rest
        # literal paths only: no options, no pathspec magic (:/ :!), no `.`/`..`/empty component
        if paths and all(not w.startswith(("-", ":"))
                         and all(part not in ("", ".", "..") for part in w.replace("\\", "/").rstrip("/").split("/"))
                         for w in paths):
            return "git"
        return None
    if words[:2] == ["git", "commit"]:
        # closed grammar: only -q/--quiet and a message (-m/-F/--message/--file); anything else
        # (-a, -n, --amend, combined short options, pathspecs) is not a routine commit
        rest = words[2:]
        i = 0
        while i < len(rest):
            w = rest[i]
            if w in ("-q", "--quiet"):
                i += 1
            elif w in ("-m", "-F", "--message", "--file") and i + 1 < len(rest):
                i += 2
            elif w.startswith(("--message=", "--file=")):
                i += 1
            else:
                return None
        return "git"
    if words[:2] == ["git", "push"]:
        rest = [w for w in words[2:] if w not in _ROUTINE_FLAGS]
        if len(rest) == 2 and rest[0] == "origin" and _AGENT_BRANCH.fullmatch(rest[1]) and ".." not in rest[1]:
            return "git"
        return None
    if words[:2] == ["gh", "pr"] and len(words) > 2 and words[2] in _GH_PR_OPTIONS:
        return "gh-pr" if _gh_pr_args_ok(words[2], words[3:]) else None
    return None


# Positive option grammar of the routine `gh pr` steps: an option and its value as two words or as
# `--long=value`; flags alone; at most one PR number (not for create). Anything else (another
# repository, retargeting with `gh pr edit --base`, editing or deleting a comment, attached short
# values such as `-Bmain`, unknown options) is not routine.
_GH_PR_OPTIONS: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    "create": (frozenset({"--title", "-t", "--body", "-b", "--body-file", "-F", "--base", "-B", "--head", "-H",
                          "--label", "-l"}), frozenset({"--draft", "-d"})),
    "edit": (frozenset({"--title", "-t", "--body", "-b", "--body-file", "-F", "--add-label", "--remove-label"}),
             frozenset()),
    "comment": (frozenset({"--body", "-b", "--body-file", "-F"}), frozenset()),
    "ready": (frozenset(), frozenset()),
}


def _gh_pr_args_ok(verb: str, rest: list[str]) -> bool:
    valued, flags = _GH_PR_OPTIONS[verb]
    numbers, i = 0, 0
    while i < len(rest):
        w = rest[i]
        if w in valued and i + 1 < len(rest):
            i += 2
        elif w.startswith("--") and "=" in w and w.split("=", 1)[0] in valued:
            i += 1
        elif w in flags:
            i += 1
        elif verb != "create" and re.fullmatch(r"\d+", w) and numbers == 0:
            numbers += 1
            i += 1
        else:
            return False
    return True


def _routine_chain(text: str) -> list[str] | None:
    """Kinds of the steps in text, a plain `a && b && c` chain of v3 routine steps; None otherwise."""
    bare = re.sub(r"'[^']*'|\"[^\"$`\\]*\"", "", text)
    if re.search(r"[;|<>`$\n\r\\(){}*?\[\]~]", bare):  # no operators, expansion or globbing outside quotes
        return None
    # `&&` is the only operator, and only as a separate word (`a&&b` is one shell operator too, but
    # shlex would keep it inside a word); a quoted "&&" must not be mistaken for the operator
    if "&" in re.sub(r"(?<=\s)&&(?=\s)", "", bare):
        return None
    try:
        words = shlex.split(text, posix=True)
    except ValueError:
        return None
    if words.count("&&") != len(re.findall(r"(?<=\s)&&(?=\s)", bare)):
        return None
    kinds, segment = [], []
    for word in words + ["&&"]:
        if word != "&&":
            segment.append(word)
            continue
        kind = _routine_segment(segment) if segment else None
        if kind is None:
            return None
        kinds.append(kind)
        segment = []
    return kinds


def _routine_v3(raw: str, split: tuple[str, str] | None, bash: bool) -> bool:
    """True for a plain chain of routine v3 steps (see the module docstring); such a command skips the
    git-commit, git-push and github approval rules. Every DENY and protected-path check still applies."""
    if not bash:
        return False
    if split is None:
        kinds = _routine_chain(raw)
        return bool(kinds) and any(k != "cd" for k in kinds)
    op_text = split[0]
    head, _, rest = op_text.partition("<<")
    lines = rest.rstrip("\n").split("\n")
    if len(lines) != 2:  # the `'EOF'` line and the closing word line, nothing after it
        return False
    kinds = _routine_chain(head.rstrip())
    return bool(kinds) and kinds[-1] == "gh-pr"


def _moneylab(c: str) -> Decision:
    if "moneylab" not in c:
        return Decision(PASS)
    if re.search(r"\bresearch-final\b", c):
        return Decision(ASK, "research-final", "research-final opens the test split exactly once per run")
    if re.search(r"\bresearch-build\b", c) and "--dry-run" not in c:
        return Decision(ASK, "research-build", "a non-dry-run research-build creates an evidence run")
    if re.search(r"\brecord(?![-\w])", c) and not re.search(r"--source\s+fixture\b", c):
        return Decision(ASK, "record-live", "live recording opens a real market connection")
    return Decision(PASS)


# AUTO-08-CONTROLLED-READ D13: moneylab.controlled_read runs only in the exact D2 form from the Bash tool.
# The guard judges the call form only; approval, target, path safety and format are checked by the tool,
# and neither authenticates the chat approval.
_CR_TASK = r"(?P<task>[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*)"
_CR_SESSION = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
_CR_ATTEMPT = r"(?:00[1-9]|0[1-9][0-9]|[1-9][0-9]{2})"
_CR_EXE = r"\.venv/Scripts/python\.exe -B -m moneylab\.controlled_read "
CONTROLLED_READ_FORMS = (
    re.compile(_CR_EXE + r"run --task " + _CR_TASK + r" --project-key [A-Za-z0-9-]{1,200} --session " + _CR_SESSION
               + r" --selector (?:assistant:" + _CR_SESSION + r"|tool_result:[A-Za-z0-9_]{1,128})"
               + r"(?::text:[1-9][0-9]?)? --profile (?:ECON-FWD-M20-WO/1|ECON-FWD-M20-PREREG/1|ECON-FWD-M20-WO/2)"
               + r" --attempt " + _CR_ATTEMPT, re.ASCII),
    re.compile(_CR_EXE + r"status --task " + _CR_TASK + r" --attempt " + _CR_ATTEMPT, re.ASCII),
)
# AUTO-09-CONTROLLED-READ-PRECHECK D11 (a): the one precheck form (no record, its own approval message).
CONTROLLED_READ_PRECHECK_FORM = re.compile(_CR_EXE + r"precheck --task " + _CR_TASK + r" --project-key [A-Za-z0-9-]{1,200} --session " + _CR_SESSION + r" --profile (?:ECON-FWD-M20-WO/1|ECON-FWD-M20-PREREG/1|ECON-FWD-M20-WO/2)", re.ASCII)
CONTROLLED_READ_DIAGNOSE_FORM = re.compile(_CR_EXE + r"diagnose --task " + _CR_TASK + r" --project-key [A-Za-z0-9-]{1,200} --session " + _CR_SESSION + r" --profile (?:ECON-FWD-M20-WO/1|ECON-FWD-M20-PREREG/1|ECON-FWD-M20-WO/2) --expect-prefix-bytes (?P<bytes>[1-9][0-9]{0,7}) --expect-prefix-sha256 [0-9a-f]{64}", re.ASCII)
CONTROLLED_READ_CANDIDATES_FORM = re.compile(_CR_EXE + r"candidates --task " + _CR_TASK + r" --project-key [A-Za-z0-9-]{1,200} --session " + _CR_SESSION + r" --profile (?:ECON-FWD-M20-WO/1|ECON-FWD-M20-PREREG/1|ECON-FWD-M20-WO/2) --expect-prefix-bytes (?P<bytes>[1-9][0-9]{0,7}) --expect-prefix-sha256 [0-9a-f]{64}", re.ASCII)
CONTROLLED_READ_EXPORT_FORM = re.compile(_CR_EXE + r"export --task " + _CR_TASK + r" --project-key [A-Za-z0-9-]{1,200} --session " + _CR_SESSION + r" --selector (?:assistant:" + _CR_SESSION + r"|tool_result:[A-Za-z0-9_]{1,128}):text:[1-9][0-9]? --profile (?:ECON-FWD-M20-WO/1|ECON-FWD-M20-PREREG/1|ECON-FWD-M20-WO/2) --expect-prefix-bytes (?P<bytes>[1-9][0-9]{0,7}) --expect-prefix-sha256 [0-9a-f]{64} --expect-body-sha256 [0-9a-f]{64} --expect-body-bytes (?P<body>[1-9][0-9]{0,6}) --expect-body-lf (?P<lf>[1-9][0-9]{0,6}) --attempt " + _CR_ATTEMPT, re.ASCII)
# ERRATA-001 E5 (a): a module execution spelling on the normalized text: -m, -mmoneylab..., -bm, .__main__.
# A string rule for known spellings only; it is not isolation against every way to run or import Python.
_CR_MODULE = r"(?<![\w./-])-[a-z]*m\s*moneylab\.controlled_read(?!\w)"


def _controlled_read(raw: str, c: str, bash: bool) -> Decision | None:
    """D13 on the raw command and the normalized one (c). None when it is not a controlled_read call."""
    if not re.search(_CR_MODULE, c) and not (re.search(INLINE_CODE, c) and "moneylab.controlled_read" in c):
        return None
    if bash:
        for form in CONTROLLED_READ_FORMS:
            m = form.fullmatch(raw)
            if m is not None and len(m.group("task")) <= 64:
                return Decision(ASK, "controlled-read",
                                "controlled read call; confirm the CONTROLLED_READ_AUTHORIZATION message first")
        m = CONTROLLED_READ_PRECHECK_FORM.fullmatch(raw)
        if m is not None and len(m.group("task")) <= 64:
            return Decision(ASK, "controlled-read",
                            "controlled read precheck; confirm the CONTROLLED_READ_PRECHECK_AUTHORIZATION message first")
        m = CONTROLLED_READ_DIAGNOSE_FORM.fullmatch(raw)
        if m is not None and len(m.group("task")) <= 64 and int(m.group("bytes")) <= 67108864:
            return Decision(ASK, "controlled-read",
                            "controlled read diagnose; confirm the CONTROLLED_READ_DIAGNOSE_AUTHORIZATION message first")
        m = CONTROLLED_READ_CANDIDATES_FORM.fullmatch(raw)
        if m is not None and len(m.group("task")) <= 64 and int(m.group("bytes")) <= 67108864:
            return Decision(ASK, "controlled-read",
                            "controlled read candidates; confirm the CONTROLLED_READ_CANDIDATES_AUTHORIZATION message first")
        m = CONTROLLED_READ_EXPORT_FORM.fullmatch(raw)
        if (m is not None and len(m.group("task")) <= 64 and int(m.group("bytes")) <= 67108864
                and int(m.group("body")) <= 1048576 and int(m.group("lf")) <= int(m.group("body"))):
            return Decision(ASK, "controlled-read",
                            "controlled read export; confirm the CONTROLLED_READ_EXPORT_AUTHORIZATION message first")
    return Decision(DENY, "controlled-read-form",
                    "moneylab.controlled_read runs only in the exact documented form from the Bash tool")


def _tracked_files(root: Path) -> set[str] | None:
    try:
        r = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return {p.lower() for p in r.stdout.decode("utf-8", errors="replace").split("\0") if p}


def _untracked_scripts(c: str, root: Path, cwd: str | None) -> list[str]:
    scripts = [m.group("script") or m.group("direct") for m in re.finditer(SCRIPT_RUN, c)]
    scripts = [s for s in scripts if s]
    if not scripts:
        return []
    tracked = _tracked_files(root)
    base = cwd or str(root)
    out = []
    for s in scripts:
        rel = _relative(s if os.path.isabs(s) or re.match(r"[a-z]:/", s) else os.path.join(base, s), root)
        if tracked is None or rel is None or rel not in tracked:
            out.append(s)
    return out


def _simple_bash_words(raw: str, bash: bool, allow_markers: bool = False) -> list[str] | None:
    """Recognize only one plain Bash command, retaining case and quote context."""
    forbidden = set(";&|<>()$*?[]{}") | {chr(92), chr(96), chr(13), chr(10)}
    if not bash or chr(13) in raw or chr(10) in raw:
        return None
    quote = ""
    word_start = True
    for index, ch in enumerate(raw):
        if quote:
            if ch == quote:
                quote = ""
            continue
        if ch in ("'", '"'):
            quote = ch
            word_start = False
        elif ch in " \t":  # Bash blanks; Unicode whitespace remains inside the word.
            word_start = True
        elif ch in "~!#":
            if not allow_markers:
                return None
            if ch == "#" and word_start:
                raw = raw[:index]
                break
            word_start = False
        else:
            word_start = False
    if quote or any(ch in forbidden for ch in raw):
        return None
    try:
        return shlex.split(raw, comments=False, posix=True) or None
    except ValueError:
        return None


def _protected_word(word: str) -> bool:
    """A word retains spaces inside a pathname, unlike the legacy whole-command regex."""
    path = plain_text(word)
    return bool(re.search(PROTECTED, path)
                or re.search(r"docs/tasks/[^/]+/(work_order\.md|errata-[^/]*\.md)", path))


BASETEMP_ROOT = Path("C:/mltmp/pytest-bt")
_BT_OPTION = re.compile(r"(?<![\w-])--basetemp(?==|\s|$)", re.I)


def _ordinary(path: Path):
    # lstat each component before descending. Windows reparse tags include junctions
    # which are not necessarily symlinks. Missing components need no further probes.
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return None
    if (stat.S_ISLNK(info.st_mode)
            or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise OSError("indirect path")
    return info


def _basetemp_location(value: str, root: Path | None) -> str:
    path = Path(os.path.normpath(value))
    # On POSIX the synthetic Windows drive used by the policy cannot exist.
    if os.name != "nt" and re.match(r"^[a-z]:/", value, re.I):
        return PASS
    if not path.is_absolute() or value.startswith("//"):
        return ASK
    if root is not None and (path == root or path in root.parents):
        return DENY
    try:
        for part in (*reversed(path.parents), path):
            if _ordinary(part) is None:
                return PASS
        if root is None:
            return PASS
        # Only V/.git and V/child/.git count, including worktree marker files.
        # Never recurse into grandchildren or traverse an indirect child.
        def marker(folder):
            info = _ordinary(folder / ".git")
            return info and (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode))

        if marker(path):
            return DENY
        result = PASS
        with os.scandir(path) as entries:
            for entry in entries:
                try:
                    child = Path(entry.path)
                    info = _ordinary(child)
                    if info and stat.S_ISDIR(info.st_mode) and marker(child):
                        return DENY
                except OSError:
                    result = ASK
        return result
    except (OSError, ValueError):
        return ASK


def _allowed_basetemp(value: str) -> bool:
    # R1 checks original components: plain_text would hide backslashes and //.
    if "\\" in value or "//" in value:
        return False
    prefix = BASETEMP_ROOT.as_posix().lower() + "/"
    if not value.lower().startswith(prefix):
        return False
    parts = value[len(prefix):].removesuffix("/").split("/")
    return (all(re.fullmatch(r"[a-zA-Z0-9._-]+", part) for part in parts)
            and not any(part.lower() in (".", "..", ".claude", ".git", ".venv") for part in parts)
            and not _protected_word(value)
            and _basetemp_location(value, None) == PASS)


def _word_end(text: str, start: int) -> int:
    # R7: closing a quote does not end the word. Keep the original spelling
    # for R1, including unmatched quotes, without evaluating substitutions.
    quote = ""
    i = start
    while i < len(text):
        ch = text[i]
        if ch == "\\" and quote != "'" and i + 1 < len(text):
            i += 2
            continue
        if quote:
            if ch == quote:
                quote = ""
        elif ch in "'\"":
            quote = ch
        elif ch.isspace() or ch in ";&|<>()":
            break
        i += 1
    return i


def _basetemp_command(cmd: str) -> str:
    # R6: reuse normalize's leading git commit and message patterns, not -F.
    # Limit removal to that command so later programs' -m arguments survive.
    if not re.match(r"\s*git\s+commit\b", cmd):
        return cmd
    i = 0
    while i < len(cmd):
        if cmd[i] in ";&|\r\n":
            break
        heredoc = _HEREDOC.match(cmd, i)
        if heredoc:
            i = heredoc.end()
        elif cmd[i].isspace() or cmd[i] in "<>()":
            i += 1
        else:
            i = _word_end(cmd, i)
    return _COMMIT_MSG.sub(" ", _HEREDOC.sub(" ", cmd[:i])) + cmd[i:]


def _basetemp_values(text: str) -> list[str]:
    values = []
    for option in _BT_OPTION.finditer(text):
        start = option.end()
        if text.startswith("=", start):
            start += 1
        else:
            while start < len(text) and text[start].isspace():
                start += 1
        values.append(text[start:_word_end(text, start)])
    return values


def _protected_basetemp_name(path: str) -> bool:
    # Prefixes of PROTECTED: settings/hooks/skills, raw, config and test
    # files, workflow/preregistration and task contracts (one variable ID).
    # Include .github as required by R3(a2-i).
    return _protected_word(path) or bool(re.search(
        r"(?:^|/)(?:\.claude|\.github|configs|tests|data|docs(?:/tasks(?:/[^/]+)?)?)$", path))


def _basetemp_decision(cmd: str, root: Path) -> str:
    # Extract before executable shortening and git folding. Keep raw spelling for
    # R1 and quoted paths, and detect options revealed only by plain_text.
    cmd = _basetemp_command(cmd)
    plain = plain_text(cmd)
    if "--basetemp" not in plain and "--basetemp" not in cmd.lower():
        return PASS
    raw = _basetemp_values(cmd)
    folded = _basetemp_values(plain)
    result = ASK if not raw or len(raw) != len(folded) else PASS
    for value in raw + (folded if len(raw) != len(folded) else []):
        # V' drops empty and dot components. V" also folds parents lexically
        # with Windows drive semantics. Neither check resolves filesystem links.
        spelling = value.replace('"', "").replace("'", "").replace("\\", "/")
        parts = [p for p in plain_text(value).split("/") if p not in ("", ".")]
        path = "/".join(parts)
        if _protected_word(value) or _protected_basetemp_name(path):
            return DENY
        if ".." in parts:
            if _protected_basetemp_name(ntpath.normpath(path).replace("\\", "/")):
                return DENY
            result = ASK
        location = _basetemp_location(spelling, root)
        if location == DENY:
            return DENY
        if location == ASK or not _allowed_basetemp(value):
            result = ASK
    return result


def _literal_path(word: str, *, allow_dash: bool = False, allow_colon: bool = False) -> bool:
    return bool(word) and (allow_dash or not word.startswith("-")) and (allow_colon or not word.startswith(":"))


def _path_operation_text(words: list[str], root: Path, cwd: str | None) -> str | None:
    """Exclude only the contract's supported path positions, retaining other words."""
    replacements: dict[int, str] = {}
    program = words[0]
    if program in ("sha256sum", "wc", "cmp"):
        start = 1
        if program == "wc":
            if len(words) < 2 or words[1] != "-c":
                return None
            start = 2
        has_separator = len(words) > start and words[start] == "--"
        if has_separator:
            start += 1
        count = 2 if program == "cmp" else 1
        if len(words) != start + count or not all(
                _literal_path(word, allow_dash=has_separator, allow_colon=True) for word in words[start:]):
            return None
        replacements.update((index, "") for index in range(start, len(words)))
    elif program == "git":
        index = 1
        if len(words) > 2 and words[1] == "-C":
            if not words[2]:  # -C consumes a directory argument, not an option or pathspec.
                return None
            replacements[2] = ""
            index = 3
        if index >= len(words):
            return None
        command, args = words[index], words[index + 1:]
        if command == "status" and not args:
            pass
        elif command in ("diff", "log") and len(args) == 2 and args[0] == "--":
            operand = args[1]
            if not _literal_path(operand, allow_dash=True):
                return None
            replacements[index + 2] = ""
        elif ((command == "show" and len(args) == 1)
              or (command == "cat-file" and len(args) == 2 and args[0] == "-p")):
            object_index = len(words) - 1
            revision, separator, path = words[object_index].partition(":")
            if not separator or not revision or revision.startswith("-") or not _literal_path(path, allow_dash=True):
                return None
            replacements[object_index] = revision + ":"
        elif command == "ls-tree" and len(args) == 3 and args[1] == "--":
            if not args[0] or args[0].startswith("-") or not _literal_path(args[2], allow_dash=True):
                return None
            replacements[index + 3] = ""
        else:
            return None
    else:
        return None
    return plain_text(" ".join(replacements.get(index, word) for index, word in enumerate(words)))


def _base_command(cmd: str, root: Path = ROOT, cwd: str | None = None, bash: bool = True, path_operation: str | None = None) -> Decision:
    raw = cmd
    split = gh_published_body(cmd) if bash else None  # heredocs are bash syntax
    if split is not None:
        cmd, body = split
    if re.search(r"\bgit\s+branch\s+(.*\s)?-[a-zA-Z]*D", cmd):  # case matters: -D force-deletes, -d does not
        return Decision(DENY, "git", "blocked by guard rule 'git' (force branch delete)")
    c = normalize(cmd)
    c_code = normalize(_blank_prose(cmd))  # literal quoted prose blanked; programs and $(...) kept
    if re.search(MERGE_CLI, c_code):
        return Decision(DENY, "merge-direct", "blocked by guard rule 'merge-direct'")
    for rule, pattern in DENY_RULES:
        if re.search(pattern, c_code if rule == "git" else c):
            return Decision(DENY, rule, f"blocked by guard rule '{rule}'")
    git_args = _git_argument_check(cmd, root, cwd)
    if git_args is not None and git_args[0] == DENY:
        return Decision(DENY, "git", f"blocked by guard rule 'git' ({git_args[1]})")
    if split is not None:
        b = plain_text(body)
        for rule, pattern in DENY_RULES:
            if rule in ("env", "trading") and re.search(pattern, b):
                return Decision(DENY, rule, f"blocked by guard rule '{rule}' (published body)")
    controlled = _controlled_read(raw, c, bash)
    if controlled is not None:
        return controlled
    basetemp = _basetemp_decision(cmd, root)
    if basetemp == DENY:
        return Decision(DENY, "protected-path", "basetemp would replace a protected path")
    if re.search(PROTECTED, c):
        # locked/: hashing or listing is allowed, any other access is not
        if re.search(r"/locked\b|locked/", c) and not re.fullmatch(
                r"(sha256sum|certutil -hashfile|get-filehash|ls|dir|get-childitem)\s[^;|&><]*", c):
            return Decision(DENY, "locked", "test split files under locked/ are opened only by research-final")
        if re.search(MUTATE, c if path_operation is None else path_operation) or re.search(r">>?\|?&?\s*\S*" + PROTECTED, c) \
                or re.search(PYTEST_OUTPUT + PROTECTED, c) or re.search(PYTEST_INI + r"\S*?" + PROTECTED, c):
            return Decision(DENY, "protected-path", "command would change a protected path")
    sure, maybe = _write_destinations(normalize(_join_quoted(cmd)))
    rootn = str(root).replace("\\", "/").lower().rstrip("/")
    # for placing writes, an unquoted newline separates commands like `;` (normalize() makes it a space);
    # a backslash-newline is a continuation, read by the Bash-decoded check
    line = normalize(re.sub(r"(?<!\\)\n", " ; ", _join_quoted(cmd)))

    def placed(w: str, expand: bool = False) -> tuple[str, str] | None:
        ats: list[int | None] = [m.start() for m in re.finditer(re.escape(w), line)] or [None]
        bases: list[str | None] = []
        for at in ats:
            for b in _command_bases(line, root, cwd, at):
                if b not in bases:
                    bases.append(b)
        return _destination_any(w, bases, rootn, expand)

    sure_d = [d for w in sure if (d := placed(w)) is not None]
    sure_d += [(ASK, "rule-file") for w in sure if re.search(r"[*?\[]", w)]  # a glob may expand to a rule file
    maybe_d = [d for w in maybe if (d := placed(w, expand=True)) is not None]
    for action, rule in sure_d + maybe_d:
        if action == DENY:
            return Decision(DENY, rule, "command would write a protected path or git internals")
    # asked after the older ask rules, so that a command they already ask about keeps its rule name
    late_ask = None
    if sure_d or maybe_d:
        late_ask = Decision(ASK, "rule-file", "command would write a rule file (gate G5 RULES)")
    elif re.search(PYTEST_CONFIG, c):
        late_ask = Decision(ASK, "pytest-config", "pytest with another configuration or an ini override")
    elif (odd := _pytest_odd_argument(normalize(_join_quoted(cmd)))) is not None \
            or (odd := _pytest_case_odd(_join_quoted(cmd))) is not None:
        late_ask = Decision(ASK, "pytest-args", f"pytest argument outside the routine forms: {odd}")
    if re.search(DELETE_MOVE, c) and re.search(r"\b(raw|locked)\b", c):
        return Decision(DENY, "protected-word", "delete/move next to 'raw' or 'locked' (path may be hidden)")
    routine = _routine_v3(raw, split, bash)
    for rule, pattern in ASK_RULES:
        if routine and rule in ("git-commit", "git-push", "github"):
            continue
        matches = basetemp == ASK if rule == "basetemp" else re.search(pattern, c)
        if rule == "git-write" and not matches and git_args is not None:
            matches = True
        if rule == "git-write" and not matches:
            # normalize() folds `git -c key=value` away so that the rules see the subcommand; a config
            # override can still name a program (core.pager, diff.external, ...)
            # case matters here: `-C <dir>` is not `-c`
            matches = re.search(r"\b[gG][iI][tT](\.exe)?(\s+(-C\s+\S+|--?[\w-]+(=\S+)?))*\s+-c\s",
                                re.sub(r"[\"'`^]", "", raw.replace("\\", "/")))
        if matches:
            return Decision(ASK, rule, f"guard rule '{rule}' needs user approval")
    if re.search(INLINE_CODE, c) and re.search(INLINE_EFFECT, c):
        return Decision(ASK, "inline-code", "inline code that can change files or run other code")
    untracked = _untracked_scripts(c, root, cwd)
    if untracked:
        return Decision(ASK, "untracked-script", f"runs a script git does not track: {', '.join(untracked)}")
    final = _moneylab(c)
    if late_ask is not None and final.action != DENY:
        return late_ask
    return final


def _protected_mutation_operand(words: list[str]) -> bool:
    """G4: examine operands of the listed mutators, never arbitrary command prose."""
    program = words[0]
    if program == "git":
        index = 1
        if len(words) > 2 and words[1] == "-C":
            index = 3
        if index >= len(words) or words[index] not in ("rm", "mv", "checkout", "restore"):
            return False
        operands = words[index + 1:]
    elif program in ("rm", "rmdir", "unlink", "mv", "cp", "ln", "tee", "touch",
                     "truncate", "shred", "chmod", "chown", "dd", "sed", "perl"):
        operands = words[1:]
    else:
        return False
    return any(_protected_word(word) for word in operands)


def _check_path_token(word: str) -> bool:
    """N1 PATH: literal ASCII path, without a parent component or extra colon."""
    return bool(re.fullmatch(r"(?:[A-Za-z]:/[A-Za-z0-9._/-]+|[A-Za-z0-9_.][A-Za-z0-9._/-]*)", word)
                and ".." not in word.split("/"))


def _check_python_token(word: str) -> bool:
    return word == "python" or bool(
        re.match(r"[A-Za-z]:/", word) and _check_path_token(word)
        and word.lower().endswith("/python.exe"))


def _check_node_token(word: str) -> bool:
    path, *selectors = word.split("::")
    return (_check_path_token(path) and path.endswith(".py")
            and all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", selector) for selector in selectors))


def _check_command_operation(raw: str, bash: bool) -> str | None:
    """N1: mask only path positions in the Work Order's closed check grammar."""
    forbidden = set("'\"\\$`;|<>()*?[]{}~!#\r\n")
    if not bash or any(ch in forbidden for ch in raw):
        return None
    words = re.split(r"[ \t]+", raw.strip(" \t"))
    if not words or words.count("&&") > 1 or any("&" in word and word != "&&" for word in words):
        return None
    replacements: dict[int, str] = {}
    index = 0
    if "&&" in words:
        if (words.index("&&") != 2 or words[0] != "cd"
                or not _check_path_token(words[1]) or _protected_word(words[1])):
            return None
        replacements[1] = ""
        index = 3
    env_names: set[str] = set()
    while index < len(words) and "=" in words[index]:
        name, value = words[index].split("=", 1)
        if name in env_names:
            return None
        if name == "COLUMNS":
            if not re.fullmatch(r"[1-9][0-9]{0,3}", value):
                return None
        elif name == "PYTHONDONTWRITEBYTECODE":
            if value != "1":
                return None
        else:
            return None
        env_names.add(name)
        index += 1
    if index >= len(words):
        return None
    if words[index] == "git":
        if env_names:
            return None
        index += 1
        if index < len(words) and words[index] == "-C":
            if index + 1 >= len(words) or not _check_path_token(words[index + 1]):
                return None
            replacements[index + 1] = ""
            index += 2
        if (words[index:index + 2] != ["hash-object", "--no-filters"]
                or len(words) != index + 3 or not _check_path_token(words[index + 2])):
            return None
        replacements[index + 2] = ""
    else:
        if not _check_python_token(words[index]):
            return None
        index += 1
        # ruff has no interpreter flags in this grammar.
        if words[index:index + 4] == ["-m", "ruff", "check", "--no-cache"]:
            index += 4
            if index >= len(words) or not all(_check_node_token(w) and "::" not in w for w in words[index:]):
                return None
            replacements.update((pos, "") for pos in range(index, len(words)))
        else:
            for flag in ("-P", "-B"):
                if index < len(words) and words[index] == flag:
                    index += 1
            if words[index:index + 2] != ["-m", "pytest"]:
                return None
            index += 2
            options: set[str] = set()
            while index < len(words) and words[index].startswith("-"):
                option = words[index]
                key = "--basetemp" if option.startswith("--basetemp=") else option
                if key in options:
                    return None
                options.add(key)
                if option == "-p":
                    if words[index + 1:index + 2] != ["no:cacheprovider"]:
                        return None
                    index += 2
                elif option in ("-q", "-rA"):
                    index += 1
                elif key == "--basetemp":
                    path = option[len("--basetemp="):]
                    if not _allowed_basetemp(path):
                        return None
                    replacements[index] = "--basetemp="
                    index += 1
                else:
                    return None
            for pos in range(index, len(words)):
                if not _check_node_token(words[pos]):
                    return None
                _path, *selectors = words[pos].split("::")
                replacements[pos] = "".join("::" + selector for selector in selectors)
    return plain_text(" ".join(replacements.get(pos, word) for pos, word in enumerate(words)))


def _compound_protected_mutation(raw: str, bash: bool) -> bool:
    """N2: apply existing G4 only after every compound segment parses."""
    if not bash:
        return False
    segments: list[str] = []
    quote, start, index = "", 0, 0
    while index < len(raw):
        ch = raw[index]
        if quote:
            if ch == quote:
                quote = ""
        elif ch in ("'", '"'):
            quote = ch
        elif ch in "|<>()$`\\\r\n":
            return False
        elif ch == ";" or raw[index:index + 2] == "&&":
            segments.append(raw[start:index])
            index += 1 if ch == ";" else 2
            start = index
            continue
        elif ch == "&":
            return False
        index += 1
    if quote:
        return False
    segments.append(raw[start:])
    if len(segments) > 1 and not segments[-1].strip() and raw.rstrip(" \t").endswith(";"):
        segments.pop()  # Only the final semicolon gap; internal gaps still fail.
    parsed = [_simple_bash_words(segment, bash, allow_markers=True) for segment in segments]
    if any(words is None for words in parsed):
        return False
    return any(_protected_mutation_operand(words) for words in parsed if words is not None)


def _bash_unescaped(cmd: str) -> str:
    """cmd with Bash backslash escapes decoded: outside quotes a backslash before a character is dropped
    (an escaped space is kept as it is, which _join_quoted keeps as one word); inside double quotes only a
    backslash before $, backtick, double quote or backslash is dropped; single quotes keep everything."""
    out: list[str] = []
    quote = ""
    i = 0
    while i < len(cmd):
        ch = cmd[i]
        nxt = cmd[i + 1] if i + 1 < len(cmd) else ""
        if quote == "'":
            quote = "" if ch == "'" else quote
        elif ch == "\\" and nxt == "\n":
            i += 2  # a line continuation: Bash removes both characters (`> \<newline>CLAUDE.md`)
            continue
        elif ch == "\\" and nxt:
            if quote == "" and nxt != " ":
                out.append(nxt)
                i += 2
                continue
            if quote == '"' and nxt in '$`"\\':
                out.append(nxt)
                i += 2
                continue
            out.append(ch + nxt)
            i += 2
            continue
        elif ch == "$" and quote == "" and nxt in "'\"":
            i += 1  # $'...' and $"..." quote like '...' and "..."
            continue
        elif ch in "'\"" and quote in ("", ch):
            quote = "" if quote == ch else ch
        out.append(ch)
        i += 1
    return "".join(out)


# rules about the paths a command writes or opens: the only ones the Bash-decoded re-check may tighten
_DECODED_RULES = frozenset({"protected-path", "rule-file", "raw-or-git", "locked", "claude-settings", "env",
                            "frozen", "prereg-protected", "protected-edit", "task-contract", "protected-word"})


def check_command(cmd: str, root: Path = ROOT, cwd: str | None = None, bash: bool = True) -> Decision:
    """The decision for a command line. A git invocation with global options is checked once more
    rebuilt without them, and a Bash command with a backslash once more as Bash decodes it
    (CLAUDE\\.md is CLAUDE.md); the stricter decision wins."""
    first = _check_command_once(cmd, root, cwd, bash)
    decoded = _bash_unescaped(cmd) if bash and ("\\" in cmd or "$'" in cmd or '$"' in cmd) else cmd
    extra = [decoded] if decoded != cmd else []
    plain_forms = [(p, False) for p in _git_without_globals(cmd)]
    plain_forms += [(d, True) for d in extra] + [(p, True) for d in extra for p in _git_without_globals(d)]
    for plain, is_decoded in [] if first.action == DENY else plain_forms:
        again = _check_command_once(plain, root, cwd, bash)
        if is_decoded and again.rule not in _DECODED_RULES:
            continue  # the decoded form is read for the paths it writes only
        if again.action == DENY or (again.action == ASK and first.action == PASS):
            first = again
            if first.action == DENY:
                break
    if first.action == PASS and bash and re.search(r"\$'(?:[^'\\]|\\.)*\\", cmd):
        sure, maybe = _write_destinations(normalize(_join_quoted(decoded)))
        if sure or maybe:
            return Decision(ASK, "rule-file", "a written path in $'...' with an escape the guard does not decode")
    return first


def _check_command_once(cmd: str, root: Path = ROOT, cwd: str | None = None, bash: bool = True) -> Decision:
    original = _base_command(cmd, root, cwd, bash)
    if original.action != DENY:
        mutation_words = _simple_bash_words(cmd, bash, allow_markers=True)
        if mutation_words is not None and _protected_mutation_operand(mutation_words):
            return Decision(DENY, "protected-path", "command would change a protected path")
        if mutation_words is None and _compound_protected_mutation(cmd, bash):
            return Decision(DENY, "protected-path", "command would change a protected path")
        return original
    if original.rule != "protected-path":
        return original
    words = _simple_bash_words(cmd, bash)
    operation = _path_operation_text(words, root, cwd) if words is not None else None
    if operation is not None:
        candidate = _base_command(cmd, root, cwd, bash, path_operation=operation)
        if candidate.action == PASS:
            return candidate
    operation = _check_command_operation(cmd, bash)
    if operation is None:
        return original
    candidate = _base_command(cmd, root, cwd, bash, path_operation=operation)
    if candidate.action == DENY:
        return original
    if _compound_protected_mutation(cmd, bash):
        return Decision(DENY, "protected-path", "command would change a protected path")
    return candidate


# ----------------------------------------------------------------------------------------- entry


def decide(payload: dict, root: Path = ROOT) -> Decision:
    tool = payload.get("tool_name")
    tool_input = payload.get("tool_input")
    if not isinstance(tool, str) or not isinstance(tool_input, dict):
        return Decision(DENY, "malformed", "hook input has no tool_name/tool_input")
    if tool in SHELL_TOOLS:
        cmd = tool_input.get("command")
        if not isinstance(cmd, str):
            return Decision(DENY, "malformed", "shell tool call without a command")
        cwd = payload.get("cwd")
        return check_command(cmd, root, cwd if isinstance(cwd, str) else None, bash=tool == "Bash")
    if tool in WRITE_TOOLS or tool in READ_TOOLS:
        path = tool_input.get("file_path") or tool_input.get("notebook_path") or tool_input.get("path")
        if not path:
            return Decision(DENY, "malformed", f"{tool} call without a path") if tool in WRITE_TOOLS \
                else Decision(PASS)
        return check_path(tool, str(path), root)
    return Decision(PASS)


def main(stdin=None, stdout=None, stderr=None, root: Path | None = None) -> int:
    stdin, stdout, stderr = stdin or sys.stdin, stdout or sys.stdout, stderr or sys.stderr
    try:
        raw = stdin.buffer.read() if hasattr(stdin, "buffer") else stdin.read()
        text = raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else raw
        payload = json.loads(text)
        d = decide(payload) if root is None else decide(payload, root)
    except Exception as exc:  # fail closed
        stderr.write(f"MoneyLab guard error ({type(exc).__name__}); call blocked\n")
        return 2
    if d.action == DENY:
        stderr.write(f"MoneyLab guard [{d.rule}]: {d.reason}\n")
        return 2
    if d.action == ASK:
        stdout.write(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "ask",
            "permissionDecisionReason": f"MoneyLab guard [{d.rule}]: {d.reason}"}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
