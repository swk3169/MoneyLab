"""Path classes for the agent merge gate and the CI freeze check (operating rules v3).

Paths are repository-relative with forward slashes. Matching is case-insensitive, because the
working copies live on Windows (NTFS is case-insensitive) and a case change must not slip a
protected path past the gate. A protected directory is protected as an entry of its own name too
(`data/raw` as a file or link, not only `data/raw/...`).
"""

from __future__ import annotations

import re

RULES = "rules"
RAW = "raw"
PREREG = "prereg"
ORDINARY = "ordinary"

# Files that define how agents work, what the guard allows and what CI requires. Since the user's
# decision of 2026-12-21 the gate merges a PR that touches them under the same checks as any other
# (CI, an independent Codex APPROVE on the exact head) and names them in its record; compiled files
# (UNREVIEWABLE_SUFFIXES) stay refused, because a review cannot read them. The guard keeps a copy of these
# rules (g5_rule_path in .claude/hooks/guard.py); tests/test_agent_guard.py checks that both agree.
RULE_FILES = frozenset({
    "src/moneylab/__init__.py",  # runs before the gate modules when the gate starts (-m moneylab.ops...)
    "claude.md",
    "agents.md",
    "docs/agent_workflow.md",
    "tests/test_agent_guard.py",
    "tests/test_skills.py",
    "tests/test_repo_hygiene.py",
    "tests/test_ops_agent_merge.py",
    "pyproject.toml",
    ".gitignore",
    ".gitattributes",
    # pytest reads these before pyproject.toml: one at the root could narrow the required CI run
    "pytest.ini",
    ".pytest.ini",
    "pytest.toml",
    ".pytest.toml",
    "tox.ini",
    "setup.cfg",
    # alternative configurations of the other required CI tools (they would replace pyproject.toml's)
    "mypy.ini",
    ".mypy.ini",
    "ruff.toml",
    ".ruff.toml",
    ".coveragerc",
})
RULE_DIRS = (".claude", ".github", "src/moneylab/ops", "docs/tasks")
RULE_PATTERN = re.compile(r"requirements[^/]*\.txt")  # every pinned requirements file at the root
# Files Windows or Python can run from a checkout without being asked by name (a git.exe or .pth
# planted in a working copy). Wherever they are, they are RULES: text ones (.bat, .cmd, .pth) merge
# through the gate like other rule files; binary or compiled ones are refused by G5 (unreviewable).
EXEC_SUFFIXES = (".exe", ".com", ".bat", ".cmd", ".dll", ".pth",
                 # compiled Python that an import can pick up instead of the .py source
                 ".pyd", ".pyc", ".pyo", ".so")
# Python imports these by itself at startup (site), from anywhere on the import path, before the
# gate runs; and everything directly under src/ besides the moneylab package is on that path.
STARTUP_NAMES = frozenset({"sitecustomize.py", "usercustomize.py", "sitecustomize", "usercustomize"})

RAW_DIRS = ("data/raw",)
PREREG_PATTERN = re.compile(
    r"docs/research_[^/]*_preregistration[^/]*\.md|configs/(research|bt4)_[^/]*\.toml")


def normalize(path: str) -> str:
    p = path.replace("\\", "/").strip()
    while p.startswith("./"):
        p = p[2:]
    return p.rstrip("/").lower()


# at any depth: compiled-module caches, and git files that change checkout or status behaviour in
# their subtree (a nested .gitattributes can change the working-tree bytes of frozen files)
NESTED_RULE_NAMES = frozenset({"__pycache__", ".gitattributes", ".gitignore"})


def _in_dir(p: str, dirs: tuple[str, ...]) -> bool:
    return any(p == d or p.startswith(d + "/") for d in dirs)


def _is_env(name: str) -> bool:
    """`.env` and every `.env*` name (`.env.local`, `.envrc`, ...) except `.env.example`."""
    return name.startswith(".env") and name != ".env.example"


# binary or compiled files: a Codex review of the diff cannot read them, so the gate never merges them
UNREVIEWABLE_SUFFIXES = (".exe", ".com", ".dll", ".pyd", ".pyc", ".pyo", ".so")


def unreviewable(path: str) -> bool:
    """True for a binary or compiled file (or a __pycache__ entry) that the gate refuses to merge."""
    p = normalize(path)
    return p.endswith(UNREVIEWABLE_SUFFIXES) or "__pycache__" in p.split("/") \
        or re.search(r"\.so(\.\d+)*$|\.cpython-[^/]*\.pyd$", p) is not None


def classify(path: str) -> str:
    """RULES, RAW, PREREG or ORDINARY for one repository path."""
    p = normalize(path)
    parts = p.split("/")
    if _in_dir(p, RAW_DIRS) or "locked" in parts or any(_is_env(part) for part in parts):
        return RAW
    if (p in RULE_FILES or _in_dir(p, RULE_DIRS) or RULE_PATTERN.fullmatch(p) or p.endswith(EXEC_SUFFIXES)
            or any(part in STARTUP_NAMES or part in NESTED_RULE_NAMES for part in parts)
            or (p.startswith("src/") and not p.startswith("src/moneylab/"))
            # CI runs `python -m pytest|coverage|mypy|ruff` from the root, which is first on the import
            # path: a root module (coverage.py, pytest.py, conftest.py) or package (x/__init__.py) can
            # shadow the installed tool
            or (len(parts) == 1 and p.endswith(".py")) or (len(parts) == 2 and parts[1] == "__init__.py")):
        return RULES
    if PREREG_PATTERN.fullmatch(p):
        return PREREG
    return ORDINARY
