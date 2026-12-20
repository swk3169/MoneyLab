"""Path classes for the agent merge gate and the CI freeze check (operating rules v3).

Paths are repository-relative with forward slashes. Matching is case-insensitive, because the
working copies live on Windows (NTFS is case-insensitive) and a case change must not slip a
protected path past the gate.
"""

from __future__ import annotations

import re

RULES = "rules"
RAW = "raw"
PREREG = "prereg"
ORDINARY = "ordinary"

# Files that define how agents work, what the guard allows and what CI requires. A PR that
# touches any of them is merged by the user, never by the gate.
RULE_FILES = frozenset({
    "claude.md",
    "agents.md",
    "docs/agent_workflow.md",
    "tests/test_agent_guard.py",
    "tests/test_skills.py",
    "tests/test_repo_hygiene.py",
    "tests/test_ops_agent_merge.py",
    "pyproject.toml",
    "requirements.txt",
    "requirements-dev.txt",
    ".gitignore",
    ".gitattributes",
})
RULE_PREFIXES = (".claude/", ".github/", "src/moneylab/ops/", "docs/tasks/")

RAW_PREFIXES = ("data/raw/",)
PREREG_PATTERN = re.compile(
    r"docs/research_[^/]*_preregistration[^/]*\.md|configs/(research|bt4)_[^/]*\.toml")


def normalize(path: str) -> str:
    p = path.replace("\\", "/").strip()
    while p.startswith("./"):
        p = p[2:]
    return p.lower()


def _is_env(name: str) -> bool:
    return name == ".env" or (name.startswith(".env.") and name != ".env.example")


def classify(path: str) -> str:
    """RULES, RAW, PREREG or ORDINARY for one repository path."""
    p = normalize(path)
    name = p.rsplit("/", 1)[-1]
    if p.startswith(RAW_PREFIXES) or "/locked/" in "/" + p + "/" or _is_env(name):
        return RAW
    if p in RULE_FILES or p.startswith(RULE_PREFIXES):
        return RULES
    if PREREG_PATTERN.fullmatch(p):
        return PREREG
    return ORDINARY
