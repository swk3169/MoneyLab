"""CI freeze check: a change must not modify or delete a preregistration file that the base has.

Adding a new preregistration file is allowed: merging that addition into main is the freeze.
Offline; reads only the local git object database.

    python -m moneylab.ops.freeze_check --base <commit> [--head <commit>]
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from moneylab.ops.policy import PREREG, classify


@dataclass(frozen=True)
class Change:
    status: str  # first letter of git's status: A, M, D, T, ...
    path: str


def run_git(args: Sequence[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=60)


def parse_name_status(text: str) -> list[Change]:
    """Parse `git diff --name-status --no-renames -z` output."""
    fields = [f for f in text.split("\0")]
    if fields and fields[-1] == "":
        fields.pop()
    if len(fields) % 2:
        raise ValueError("unexpected git name-status output")
    return [Change(fields[i][:1].upper(), fields[i + 1]) for i in range(0, len(fields), 2)]


def changes_between(base: str, head: str, git: Callable[[Sequence[str]], subprocess.CompletedProcess[str]]) -> list[Change]:
    r = git(["diff", "--name-status", "--no-renames", "-z", base, head])
    if r.returncode != 0:
        raise RuntimeError(f"git diff failed ({r.returncode}): {r.stderr.strip()}")
    return parse_name_status(r.stdout)


def frozen_violations(changes: Sequence[Change], exists_in_base: Callable[[str], bool]) -> list[str]:
    """Messages for each preregistration file the base has that the change modifies or deletes."""
    problems = []
    for ch in changes:
        if classify(ch.path) != PREREG:
            continue
        if ch.status == "A" and not exists_in_base(ch.path):
            continue
        problems.append(f"{ch.status} {ch.path}: preregistration files on the base are frozen")
    return problems


def _exists_in(base: str, git: Callable[[Sequence[str]], subprocess.CompletedProcess[str]]) -> Callable[[str], bool]:
    def exists(path: str) -> bool:
        r = git(["cat-file", "-e", f"{base}:{path}"])
        return r.returncode == 0
    return exists


def check(base: str, head: str, git: Callable[[Sequence[str]], subprocess.CompletedProcess[str]] | None = None) -> list[str]:
    g = git or run_git
    return frozen_violations(changes_between(base, head, g), _exists_in(base, g))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m moneylab.ops.freeze_check")
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", default="HEAD")
    args = parser.parse_args(argv)
    try:
        problems = check(args.base, args.head)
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
