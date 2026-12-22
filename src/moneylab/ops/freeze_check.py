"""CI freeze check: a change must not modify or delete a preregistration file that the base has.

Adding a new preregistration file is allowed, as a regular file: merging that addition into main
is the freeze. Offline; reads only the local git object database. Anything git cannot answer
plainly (failed command, odd output) is an error, never "not frozen".

    python -m moneylab.ops.freeze_check --base <commit> [--head <commit>] [--repo <dir>]

Git is started by absolute path, found on PATH outside the current directory and the repository
(Windows CreateProcess would otherwise also run a git.exe from the current directory).
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from moneylab.ops.policy import PREREG, classify

Git = Callable[[Sequence[str]], "subprocess.CompletedProcess[str]"]
REGULAR_MODES = ("100644", "100755")


@dataclass(frozen=True)
class Change:
    status: str  # first letter of git's status: A, M, D, T, ...
    path: str
    new_mode: str = "100644"  # git mode of the new side ("000000" when deleted)
    old_mode: str = "100644"  # git mode of the old side ("000000" when added)


def trusted_executable(name: str, untrusted: Sequence[Path] = ()) -> str:
    """Absolute path of `name` from an absolute PATH entry that is not the current directory and
    not inside an untrusted tree (a checkout). RuntimeError when there is none."""
    exts = [e for e in os.environ.get("PATHEXT", ".EXE").split(";") if e] if os.name == "nt" else [""]
    cwd = Path.cwd().resolve()
    roots = [Path(u).resolve() for u in untrusted]
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if not entry.strip() or not Path(entry).is_absolute():
            continue
        d = Path(entry).resolve()
        if d == cwd or any(d == r or r in d.parents for r in roots):
            continue
        for ext in exts:
            candidate = d / (name + ext)
            if candidate.is_file():
                return str(candidate)
    raise RuntimeError(f"{name} not found on PATH outside the current directory and the checkout")


def run_git(args: Sequence[str], repo: Path | None = None) -> subprocess.CompletedProcess[str]:
    exe = trusted_executable("git", [repo] if repo else [])
    prefix = ["-C", str(repo)] if repo else []
    # replacement objects off: compare the real objects, not what refs/replace/* maps them to
    return subprocess.run([exe, "--no-replace-objects", *prefix, *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=60)


def parse_raw(text: str) -> list[Change]:
    """Parse `git diff --raw -z --no-renames --no-abbrev` output (`:old new oldsha newsha S\\0path\\0`)."""
    fields = text.split("\0")
    if fields and fields[-1] == "":
        fields.pop()
    if len(fields) % 2:
        raise ValueError("unexpected git diff --raw output")
    changes = []
    for i in range(0, len(fields), 2):
        meta = fields[i].split()
        if len(meta) != 5 or not meta[0].startswith(":"):
            raise ValueError(f"unexpected git diff --raw record {fields[i]!r}")
        changes.append(Change(meta[4][:1].upper(), fields[i + 1], meta[1], meta[0][1:]))
    return changes


def diff_args(base: str, head: str) -> list[str]:
    # --no-relative: paths from the repository root even if diff.relative is configured;
    # --ignore-submodules=none: diff.ignoreSubmodules cannot hide a gitlink change
    return ["diff", "--raw", "-z", "--no-renames", "--no-abbrev", "--no-relative", "--ignore-submodules=none",
            base, head]


def changes_between(base: str, head: str, git: Git) -> list[Change]:
    r = git(diff_args(base, head))
    if r.returncode != 0:
        raise RuntimeError(f"git diff failed ({r.returncode}): {r.stderr.strip()}")
    return parse_raw(r.stdout)


def path_in_tree(rev: str, path: str, git: Git) -> bool:
    """True if `rev` has `path` (ignoring case: the working copies are on NTFS, so a case variant
    would overwrite the frozen file), False if a successful full listing shows it has not;
    RuntimeError when git cannot tell."""
    r = git(["ls-tree", "-r", "-z", "--name-only", "--full-tree", rev])
    if r.returncode != 0 or not r.stdout:
        raise RuntimeError(f"git ls-tree {rev} failed ({r.returncode}): {r.stderr.strip()}")
    return path.lower() in {n.lower() for n in r.stdout.split("\0") if n}


def frozen_violations(changes: Sequence[Change], exists_in_base: Callable[[str], bool]) -> list[str]:
    """Messages for each preregistration file the base has that the change modifies or deletes,
    and for a preregistration whose old or new side is not a regular file (link, submodule)."""
    problems = []
    for ch in changes:
        if classify(ch.path) != PREREG:
            continue
        if ch.status == "A" and not exists_in_base(ch.path):
            if ch.new_mode not in REGULAR_MODES or ch.old_mode != "000000":
                problems.append(f"A {ch.path}: a new preregistration must be a regular file (mode {ch.new_mode})")
            continue
        problems.append(f"{ch.status} {ch.path}: preregistration files on the base are frozen")
    return problems


def check(base: str, head: str, git: Git | None = None, repo: Path | None = None) -> list[str]:
    g: Git = git or (lambda args: run_git(args, repo))
    return frozen_violations(changes_between(base, head, g), lambda p: path_in_tree(base, p, g))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m moneylab.ops.freeze_check")
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--repo", type=Path, default=None, help="repository (default: current directory)")
    args = parser.parse_args(argv)
    try:
        problems = check(args.base, args.head, repo=args.repo)
    except Exception as exc:  # fail closed
        print(f"freeze_check: cannot decide ({type(exc).__name__}: {exc})", file=sys.stderr)
        return 2
    if problems:
        for p in problems:
            print(f"freeze_check: {p}", file=sys.stderr)
        return 1
    print("freeze_check: ok (no frozen preregistration file changed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
