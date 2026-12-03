"""Repository hygiene: frozen study files, test locks, raw data and what git may track.

Read-only against the real repository. The detectors themselves are exercised on temporary files
and a temporary git repository, never on the protected files.

Two layers are checked separately, because .gitignore cannot protect a file that is already tracked:
  tracking  - what git tracks or could add (forbidden paths, secrets, hidden-change flags)
  content   - the bytes of the frozen files, against pinned hashes and every run manifest

Local-only checks (data/ is git-ignored, so CI has none) skip when the data is absent.
"""

import fnmatch
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
RUNS = REPO / "data" / "processed" / "research"

# sha256 of the committed (LF) content. Changing a frozen file starts a new study: never edit these
# pins to make a test pass. The v0.5 DRAFT pin changes only together with an approved draft edit.
PINNED_BLOB = {
    "configs/research_v04.toml": "83866d83ae2247f9c94c4682e24ce9dc15d9db4208fedab06c26e137f824af1a",
    "docs/research_v04_preregistration.md": "6e6045e87fd6a82534dee7641bd2aa9b6ff89e9e3ac7605d5d7b0b7116139cfa",
    "docs/research_v05_preregistration_draft.md": "33e57a265acf5cd995773c0b2bfeaa260405385e5cdd4566673f80cf456fa17b",
}
# sha256 of the exact working-tree bytes (CRLF checkout) that every v0.4 run manifest records and
# that research-final compares against.
PINNED_WORKTREE = {
    "configs/research_v04.toml": "c16b22a3fe820e0f234e0c04e9ceff135cfeabb941519c6b44d47eb18229cd5f",
    "docs/research_v04_preregistration.md": "f86792c0ffa95b9f39b9f707c07b991f4a2795c87d8a7409e4aadcf84f181e74",
}
V04_RESEARCH_RUN = "session_20261009T2206KST__20261010T062347Z"  # test split never opened

FORBIDDEN_TRACKED = [
    "data/*", ".env", ".env.*", "*.bak", "*.orig", "*.backup", "*.rej", "*.reg", "*.swp", "*~", "*.log",
    "*.tmp", ".claude/settings.local.json", "*.pem", "*.key", "*.sqlite", "*.sqlite3", "*.db",
    "*.jsonl", "*.jsonl.gz", "*.parquet", "*keystore*", "*wallet*.json", "secrets/*",
]
ALLOWED_TRACKED = {"data/raw/.gitkeep", "data/processed/.gitkeep", ".env.example"}
MAX_TRACKED_BYTES = 1_000_000

SECRET_PATTERNS = [
    ("private key block", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("aws access key", r"\bAKIA[0-9A-Z]{16}\b"),
    ("github token", r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),
    ("slack token", r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    ("anthropic/openai key", r"\bsk-(ant-)?[A-Za-z0-9_-]{20,}"),
    ("jwt", r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    ("assigned secret", r"(?i)[a-z0-9_]*(secret|api[_-]?key|access[_-]?key|token|password|passwd)[a-z0-9_]*"
                        r"\s*[:=]\s*['\"][A-Za-z0-9/+_.=-]{16,}['\"]"),
    ("personal email", r"[\w.+-]+@(gmail|naver|daum|hanmail|kakao|outlook|hotmail|yahoo)\.[a-z.]+"),
    ("user home path", r"(?i)\b[a-z]:[\\/]+users[\\/]+[^\\/\s'\"]+"),
]
SCAN_EXCLUDE = {"tests/test_repo_hygiene.py"}  # holds the patterns themselves
# ECON-FWD-M20-IMPL ERRATA-001 E5: approved single-line exceptions (path, line prefix, SHA-256 of the line
# bytes without the newline, the one detector the line is excused from). Fixed by the ERRATA; never extend.
APPROVED_LINE_EXCEPTIONS = (
    ("docs/tasks/ECON-FWD-M20-IMPL/WORK_ORDER.md", "TASK_TEMP_ROOT: ",
     "48ef8eadec1559807e2de9632233c6605a9a107e59e97e50fdd0bcbeac5e428e", "user home path"),
    ("docs/tasks/ECON-FWD-M20/WORK_ORDER.md", "PREREGISTRATION_SOURCE_FILE: ",
     "a8d381d00829133392b6e2f1c3e589962e938bcf9301f337ba74e245d3cc4b76", "user home path"),
)
LINE_EXCEPTION_MISMATCH = "approved line exception not matched exactly once"
# AUTO-10-CONTROLLED-READ-DIAGNOSE ERRATA-002 F1: these two immutable contract files name the approval folder,
# a user home path, by design. Only that one label is accepted, and only for exactly these LF-normalized bytes.
HOME_PATH_ACCEPTED = {
    "docs/tasks/AUTO-10-CONTROLLED-READ-DIAGNOSE/WORK_ORDER.md":
        "a147275224462d7cd3493cb2231b16468a1a0f0e5a64f215c00838a52d47abaf",
    "docs/tasks/AUTO-10-CONTROLLED-READ-DIAGNOSE/ERRATA-001.md":
        "1e9f312749807a370077d11ad9e7b64cb4e820a1335c2283af77a5a25996e4b2",
}


# ------------------------------------------------------------------------------------------ helpers


def git(*args, repo: Path = REPO, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=check)


def _has_git(repo: Path = REPO) -> bool:
    try:
        return git("rev-parse", "--is-inside-work-tree", repo=repo, check=False).returncode == 0
    except OSError:
        return False


needs_git = pytest.mark.skipif(not _has_git(), reason="not a git work tree")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_path(path: Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def forbidden_reason(path: str) -> str | None:
    """Why `path` (repo-relative, '/' separators) must not be tracked, or None."""
    if path in ALLOWED_TRACKED:
        return None
    name = path.rsplit("/", 1)[-1]
    for pattern in FORBIDDEN_TRACKED:
        if fnmatch.fnmatchcase(path, pattern) or ("/" not in pattern and fnmatch.fnmatchcase(name, pattern)):
            return pattern
    return None


def secret_hits(text: str) -> list[str]:
    return [label for label, pattern in SECRET_PATTERNS if re.search(pattern, text)]


def _line_without_crlf_cr(line: bytes, ended_by_lf: bool) -> bytes:
    """A line split on b"\\n", without its line ending: drops the one CR of a CRLF ending and nothing else.

    Only a line that the split ended at an LF and whose last byte is CR lost a CRLF ending. Any other CR (a second
    CR before the CRLF, a CR inside the line, a CR at the end of the file without an LF) stays in the bytes."""
    return line[:-1] if ended_by_lf and line.endswith(b"\r") else line


def secret_hits_with_line_exceptions(path: str, data: bytes, exceptions) -> list[str]:
    """secret_hits on a file's bytes, with the given approved line exceptions (ERRATA-001 E5).

    Only for a file named in `exceptions`, and only on a line that starts with the entry's prefix and whose
    bytes (split on b"\\n", without the newline; for a CRLF ending, also without its one CR) hash to the entry's
    SHA-256, the entry's one detector is not counted; every other detector still sees the whole file, that line
    included. A listed file without exactly one such line fails. Every other file gets plain secret_hits."""
    text = data.decode("utf-8", errors="ignore")
    entries = [e for e in exceptions if e[0] == path]
    if not entries:
        return secret_hits(text)
    lines = data.split(b"\n")
    last = len(lines) - 1
    excused: dict[str, set[int]] = {}
    mismatch = False
    for _path, prefix, line_sha, label in entries:
        idx = [i for i, ln in enumerate(lines)
               if ln.startswith(prefix.encode("utf-8"))
               and sha256_bytes(_line_without_crlf_cr(ln, i < last)) == line_sha]
        if len(idx) != 1:
            mismatch = True
        excused.setdefault(label, set()).update(idx)
    found = []
    for label in secret_hits(text):
        if label in excused:
            rest = b"\n".join(b"" if i in excused[label] else ln for i, ln in enumerate(lines))
            if label not in secret_hits(rest.decode("utf-8", errors="ignore")):
                continue
        found.append(label)
    return found + ([LINE_EXCEPTION_MISMATCH] if mismatch else [])


def accepted_hits(path: str, data: bytes, found: list[str]) -> list[str]:
    """`found` without "user home path" when `path` is a HOME_PATH_ACCEPTED key and the CRLF->LF bytes have
    exactly its sha256; otherwise `found` unchanged. Every other label is always kept."""
    expected = HOME_PATH_ACCEPTED.get(path)
    if expected is None or sha256_bytes(data.replace(b"\r\n", b"\n")) != expected:
        return found
    return [label for label in found if label != "user home path"]


def file_secret_hits(path: str, data: bytes) -> list[str]:
    """The addable-file scan: the ERRATA-001 E5 line exceptions first, then the AUTO-10 ERRATA-002 F1 whole-file
    acceptance. Each removes only its own "user home path" label for its own listed files; neither removes another
    label, and the line-exception mismatch label is never removed."""
    return accepted_hits(path, data, secret_hits_with_line_exceptions(path, data, APPROVED_LINE_EXCEPTIONS))


def hidden_change_flags(repo: Path, paths) -> dict[str, str]:
    """Tracked paths whose changes git would hide: assume-unchanged (lower-case tag) or skip-worktree (S)."""
    out = git("ls-files", "-v", "--", *paths, repo=repo).stdout.decode()
    flags = {}
    for line in out.splitlines():
        tag, path = line[0], line[2:]
        if tag.islower() or tag == "S":
            flags[path] = tag
    return flags


def modified_against_head(repo: Path, path: str) -> bool:
    return git("diff", "--quiet", "HEAD", "--", path, repo=repo, check=False).returncode != 0


def line_ending_only_difference(data: bytes, expected_lf_sha: str) -> bool:
    return sha256_bytes(data.replace(b"\r\n", b"\n")) == expected_lf_sha


def addable_files() -> list[str]:
    """Tracked files plus untracked files that `git add` would pick up (not ignored)."""
    tracked = git("ls-files", "-z").stdout.decode().split("\0")
    others = git("ls-files", "-z", "--others", "--exclude-standard").stdout.decode().split("\0")
    return [p for p in tracked + others if p]


def run_manifests() -> list[tuple[Path, dict]]:
    if not RUNS.is_dir():
        return []
    return [(m.parent, json.loads(m.read_text(encoding="utf-8"))) for m in sorted(RUNS.glob("*/manifest.json"))]


needs_runs = pytest.mark.skipif(not run_manifests(), reason="no local research runs (data/ is git-ignored)")


# ------------------------------------------------------------------- detectors on temporary fixtures


@pytest.mark.parametrize("path, bad", [
    ("data/raw/upbit/x/segments/1.jsonl.gz", True), ("data/processed/research/r/manifest.json", True),
    ("data/raw/.gitkeep", False), (".env", True), (".env.local", True), (".env.example", False),
    ("docs/x.md.bak", True), ("backup.reg", True), ("notes.orig", True), (".claude/settings.local.json", True),
    ("logs/run.log", True), ("src/moneylab/cli.py", False), (".claude/settings.json", False),
    ("tests/fixtures/upbit_ws_timeline_synthetic.json", False), ("keys/id.pem", True),
])
def test_forbidden_reason_detector(path, bad):
    assert (forbidden_reason(path) is not None) == bad


@pytest.mark.parametrize("text, bad", [
    ("api_key = 'AbCdEfGhIjKlMnOpQrStUv'", True), ("UPBIT_SECRET_KEY: \"abcdefghijklmnop1234\"", True),
    ("-----BEGIN RSA PRIVATE KEY-----", True), ("token=ghp_" + "a" * 36, True), ("mail me: someone@gmail.com", True),
    ("path C:\\Users\\alice\\x", True), ("api_key = os.environ['UPBIT_KEY']", False),
    ("noreply@anthropic.com", False), ("bootstrap_seed = 20261006", False), ("C:\\MoneyLab\\.venv", False),
])
def test_secret_detector(text, bad):
    assert bool(secret_hits(text)) == bad


def test_line_ending_diagnosis(tmp_path):
    lf = b"a = 1\nb = 2\n"
    f = tmp_path / "x.toml"
    f.write_bytes(lf.replace(b"\n", b"\r\n"))
    assert sha256_path(f) != sha256_bytes(lf)
    assert line_ending_only_difference(f.read_bytes(), sha256_bytes(lf))
    f.write_bytes(b"a = 1\r\nb = 3\r\n")
    assert not line_ending_only_difference(f.read_bytes(), sha256_bytes(lf))


@pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")
def test_tracking_checks_on_temporary_repo(tmp_path):
    """.gitignore does not protect a tracked file; the diff and flag checks do."""
    repo = tmp_path / "repo"
    repo.mkdir()
    for args in (("init", "-q"), ("config", "user.email", "t@example.invalid"), ("config", "user.name", "t"),
                 ("config", "core.autocrlf", "false")):
        git(*args, repo=repo)
    (repo / "frozen.toml").write_text("x = 1\n", encoding="utf-8")
    git("add", "frozen.toml", repo=repo)
    git("commit", "-q", "-m", "init", repo=repo)
    (repo / ".gitignore").write_text("frozen.toml\n", encoding="utf-8")  # ignoring a tracked file changes nothing
    assert not modified_against_head(repo, "frozen.toml")
    (repo / "frozen.toml").write_text("x = 2\n", encoding="utf-8")
    assert modified_against_head(repo, "frozen.toml")
    git("update-index", "--assume-unchanged", "frozen.toml", repo=repo)
    assert git("status", "--porcelain", "--", "frozen.toml", repo=repo).stdout == b""  # git now hides it
    assert hidden_change_flags(repo, ["frozen.toml"]) == {"frozen.toml": "h"}
    git("update-index", "--no-assume-unchanged", "frozen.toml", repo=repo)
    git("update-index", "--skip-worktree", "frozen.toml", repo=repo)
    assert hidden_change_flags(repo, ["frozen.toml"]) == {"frozen.toml": "S"}


# ---------------------------------------------------------------- frozen study files (real repo)


@needs_git
@pytest.mark.parametrize("path", sorted(PINNED_BLOB))
def test_frozen_files_tracked_unmodified_and_not_hidden(path):
    assert git("ls-files", "--error-unmatch", "--", path, check=False).returncode == 0, f"{path} is not tracked"
    assert hidden_change_flags(REPO, [path]) == {}, f"{path} has assume-unchanged/skip-worktree set"
    assert not modified_against_head(REPO, path), f"{path} differs from HEAD"


@needs_git
@pytest.mark.parametrize("path", sorted(PINNED_BLOB))
def test_frozen_committed_content_is_pinned(path):
    blob = git("show", f"HEAD:{path}").stdout
    assert sha256_bytes(blob) == PINNED_BLOB[path], f"committed {path} changed: a change is a new study"


@pytest.mark.parametrize("path", sorted(PINNED_WORKTREE))
def test_frozen_worktree_bytes_match_recorded_hash(path):
    data = (REPO / path).read_bytes()
    if sha256_bytes(data) == PINNED_WORKTREE[path]:
        return
    if line_ending_only_difference(data, PINNED_BLOB[path]):
        pytest.fail(f"{path}: only line endings differ from the hash the v0.4 runs recorded; research-final "
                    "would refuse. Check out with core.autocrlf=true (CRLF) instead of changing anything.")
    pytest.fail(f"{path}: content differs from the frozen v0.4 study")


@needs_git
@pytest.mark.parametrize("path", sorted(PINNED_WORKTREE))
def test_frozen_files_check_out_with_crlf_everywhere(path):
    """Without eol=crlf a core.autocrlf=false clone gets LF bytes and research-final would refuse."""
    out = git("check-attr", "text", "eol", "--", path).stdout.decode()
    assert f"{path}: eol: crlf" in out and f"{path}: text: set" in out, out


# ------------------------------------------------------------- run manifests, test locks, raw data


@needs_runs
def test_run_manifests_match_current_study_files():
    prereg = sha256_path(REPO / "docs/research_v04_preregistration.md")
    config = sha256_path(REPO / "configs/research_v04.toml")
    for run, m in run_manifests():
        assert m["preregistration_sha256"] == prereg, run.name
        assert m["config_sha256"] == config, run.name


@needs_runs
def test_locked_test_splits_match_manifest_and_stay_unopened():
    """Hashes the locked files' bytes only; the rows are never decoded."""
    for run, m in run_manifests():
        outputs = m["outputs"]
        assert sha256_path(run / outputs["test_file"]) == outputs["test_sha256"], run.name
        assert sha256_path(run / outputs["trainval_file"]) == outputs["trainval_sha256"], run.name
        assert isinstance(m.get("test_access_count"), int), run.name
    research = dict((r.name, m) for r, m in run_manifests())
    if V04_RESEARCH_RUN in research:
        assert research[V04_RESEARCH_RUN]["test_access_count"] == 0


@needs_runs
def test_raw_datasets_match_recorded_raw_manifest():
    from moneylab.providers.upbit.research_export import raw_manifest

    current: dict[Path, str] = {}  # several runs share one dataset; hash it once
    for run, m in run_manifests():
        dataset = REPO / m["source"]["raw_dataset"].replace("\\", "/")
        if not dataset.is_dir():
            continue
        recorded = m["source"]["raw_manifest_sha256"]
        if dataset not in current:
            current[dataset] = raw_manifest(dataset)["manifest_sha256"]
        assert current[dataset] == recorded, f"raw data of {run.name} changed"
        capture = json.loads((dataset / "capture_manifest.json").read_text(encoding="utf-8"))
        if capture.get("raw_manifest_sha256"):
            assert capture["raw_manifest_sha256"] == recorded, run.name


# ------------------------------------------------------------------------ what git tracks or adds


@needs_git
def test_no_forbidden_or_large_tracked_files():
    tracked = [p for p in git("ls-files", "-z").stdout.decode().split("\0") if p]
    bad = {p: forbidden_reason(p) for p in tracked if forbidden_reason(p)}
    assert not bad, f"forbidden tracked files: {bad}"
    large = {p: (REPO / p).stat().st_size for p in tracked
             if (REPO / p).is_file() and (REPO / p).stat().st_size > MAX_TRACKED_BYTES}
    assert not large, f"tracked files over {MAX_TRACKED_BYTES} bytes: {large}"


@needs_git
def test_no_forbidden_untracked_files_that_git_add_would_pick_up():
    others = [p for p in git("ls-files", "-z", "--others", "--exclude-standard").stdout.decode().split("\0") if p]
    bad = {p: forbidden_reason(p) for p in others if forbidden_reason(p)}
    assert not bad, f"not ignored and would be added by `git add`: {bad}"


@needs_git
@pytest.mark.parametrize("path, ignored", [
    ("data/raw/upbit/research/s/KRW-BTC/state.json", True), ("data/processed/research/r/manifest.json", True),
    ("data/raw/.gitkeep", False), ("data/processed/.gitkeep", False),
    (".env", True), (".env.local", True), (".env.example", False),
    (".claude/settings.local.json", True), (".claude/settings.json", False), (".claude/hooks/guard.py", False),
    ("docs/notes.md.bak", True), ("x.orig", True), ("w32time_backup.reg", True), ("y.backup", True),
    ("logs/recorder.log", True), ("keys/a.pem", True),
])
def test_gitignore_rules(path, ignored):
    r = git("check-ignore", "-q", "--no-index", "--", path, check=False)
    assert (r.returncode == 0) == ignored, f"{path}: expected ignored={ignored}"


@needs_git
def test_no_secrets_or_personal_data_in_addable_files():
    hits = {}
    for p in addable_files():
        if p in SCAN_EXCLUDE:
            continue
        f = REPO / p
        if not f.is_file() or f.stat().st_size > MAX_TRACKED_BYTES:
            continue
        data = f.read_bytes()
        if b"\0" in data:
            continue
        found = file_secret_hits(p, data)
        if found:
            hits[p] = found
    assert not hits, f"possible secrets or personal data: {hits}"


# ---------------------------------------------- ERRATA-001 E5: approved line exceptions (synthetic lines)


def _synthetic_line(prefix: str = "FIELD_X: ", extra: str = "") -> bytes:
    """A home-path-shaped line built at run time from a fake drive and a fake user name."""
    return (prefix + "Q" + ":" + "/" + "Users" + "/" + "synthetic-nobody" + "/work" + extra).encode("utf-8")


def _exceptions_for(line: bytes, prefix: str = "FIELD_X: ", path: str = "docs/synthetic.md"):
    return ((path, prefix, sha256_bytes(line), "user home path"),)


def test_line_exception_matching_line_passes():
    line = _synthetic_line()
    data = b"head\n" + line + b"\ntail\n"
    assert secret_hits(data.decode("utf-8")) == ["user home path"]  # the detector fires without the exception
    assert secret_hits_with_line_exceptions("docs/synthetic.md", data, _exceptions_for(line)) == []


def test_line_exception_one_byte_change_fails():
    line = _synthetic_line()
    changed = line[:-1] + b"X"
    found = secret_hits_with_line_exceptions("docs/synthetic.md", b"head\n" + changed + b"\n",
                                             _exceptions_for(line))
    assert "user home path" in found and LINE_EXCEPTION_MISMATCH in found


def test_line_exception_other_prefix_fails():
    line = _synthetic_line()
    other = _synthetic_line(prefix="OTHER_FIELD: ")
    found = secret_hits_with_line_exceptions("docs/synthetic.md", other + b"\n", _exceptions_for(line))
    assert "user home path" in found and LINE_EXCEPTION_MISMATCH in found
    # the same bytes under a listed prefix but a hash taken for another prefix also fail
    found = secret_hits_with_line_exceptions("docs/synthetic.md", other + b"\n",
                                             _exceptions_for(other, prefix="FIELD_X: "))
    assert "user home path" in found and LINE_EXCEPTION_MISMATCH in found


def test_line_exception_duplicate_line_fails():
    line = _synthetic_line()
    found = secret_hits_with_line_exceptions("docs/synthetic.md", line + b"\n" + line + b"\n",
                                             _exceptions_for(line))
    assert LINE_EXCEPTION_MISMATCH in found


def test_line_exception_other_detector_on_the_line_still_applies():
    aws = "AKIA" + "Q" * 16  # synthetic aws-key shape
    line = _synthetic_line(extra=" " + aws)
    found = secret_hits_with_line_exceptions("docs/synthetic.md", line + b"\n", _exceptions_for(line))
    assert found == ["aws access key"]


def test_line_exception_unlisted_file_fails():
    line = _synthetic_line()
    found = secret_hits_with_line_exceptions("docs/elsewhere.md", line + b"\n", _exceptions_for(line))
    assert found == ["user home path"]


def test_line_exception_missing_line_fails():
    line = _synthetic_line()
    found = secret_hits_with_line_exceptions("docs/synthetic.md", b"nothing here\n", _exceptions_for(line))
    assert found == [LINE_EXCEPTION_MISMATCH]


def test_line_exception_crlf_line_passes_like_lf():
    """A CRLF checkout of the same approved line passes; the LF form still passes."""
    line = _synthetic_line()
    for data in (b"head\n" + line + b"\ntail\n", b"head\r\n" + line + b"\r\ntail\r\n", line + b"\r\n"):
        assert secret_hits_with_line_exceptions("docs/synthetic.md", data, _exceptions_for(line)) == []


def test_line_exception_crlf_does_not_excuse_other_changes():
    line = _synthetic_line()
    bad = {
        "second CR before the CRLF": b"head\r\n" + line + b"\r\r\ntail\r\n",
        "CR at the end of the file without LF": b"head\r\n" + line + b"\r",
        "CR inside the line": b"head\r\n" + line[:5] + b"\r" + line[5:] + b"\r\n",
        "one byte changed": b"head\r\n" + line[:-1] + b"X\r\n",
        "other prefix": b"head\r\n" + _synthetic_line(prefix="OTHER_FIELD: ") + b"\r\n",
    }
    for case, data in bad.items():
        found = secret_hits_with_line_exceptions("docs/synthetic.md", data, _exceptions_for(line))
        assert "user home path" in found and LINE_EXCEPTION_MISMATCH in found, case


def test_line_exception_crlf_duplicate_missing_and_unlisted_still_fail():
    line = _synthetic_line()
    mixed = line + b"\r\n" + line + b"\n"
    assert LINE_EXCEPTION_MISMATCH in secret_hits_with_line_exceptions("docs/synthetic.md", mixed,
                                                                       _exceptions_for(line))
    assert secret_hits_with_line_exceptions("docs/synthetic.md", b"nothing here\r\n",
                                            _exceptions_for(line)) == [LINE_EXCEPTION_MISMATCH]
    assert secret_hits_with_line_exceptions("docs/elsewhere.md", line + b"\r\n",
                                            _exceptions_for(line)) == ["user home path"]


def test_line_exception_crlf_other_detector_still_applies():
    aws = "AKIA" + "Q" * 16  # synthetic aws-key shape
    line = _synthetic_line(extra=" " + aws)
    found = secret_hits_with_line_exceptions("docs/synthetic.md", b"head\r\n" + line + b"\r\n",
                                             _exceptions_for(line))
    assert found == ["aws access key"]


def test_approved_line_exceptions_are_exactly_the_errata_entries():
    assert APPROVED_LINE_EXCEPTIONS == (
        ("docs/tasks/ECON-FWD-M20-IMPL/WORK_ORDER.md", "TASK_TEMP_ROOT: ",
         "48ef8eadec1559807e2de9632233c6605a9a107e59e97e50fdd0bcbeac5e428e", "user home path"),
        ("docs/tasks/ECON-FWD-M20/WORK_ORDER.md", "PREREGISTRATION_SOURCE_FILE: ",
         "a8d381d00829133392b6e2f1c3e589962e938bcf9301f337ba74e245d3cc4b76", "user home path"),
    )
    assert len(APPROVED_LINE_EXCEPTIONS) == 2
    assert {e[3] for e in APPROVED_LINE_EXCEPTIONS} <= {label for label, _ in SECRET_PATTERNS}


# ------------------ both mechanisms together (ERRATA-001 E5 line exceptions + AUTO-10 ERRATA-002 F1 acceptance)


AWS_SHAPE_LINE = ("AKIA" + "Q" * 16 + "\n").encode("utf-8")  # synthetic aws-key shape


def _lf_bytes(path: str) -> bytes:
    """A tracked contract file's bytes with CRLF turned into LF, the bytes Git stores."""
    return (REPO / path).read_bytes().replace(b"\r\n", b"\n")


def _crlf(data: bytes) -> bytes:
    return data.replace(b"\n", b"\r\n")


def _approved_line(data: bytes, prefix: str, line_sha: str) -> bytes:
    (line,) = [ln for ln in data.split(b"\n")
               if ln.startswith(prefix.encode("utf-8")) and sha256_bytes(ln) == line_sha]
    assert data.count(line) == 1
    return line


def test_combined_scan_accepts_each_approved_file_in_lf_and_crlf():
    assert not set(HOME_PATH_ACCEPTED) & {e[0] for e in APPROVED_LINE_EXCEPTIONS}
    for path in HOME_PATH_ACCEPTED:
        lf = _lf_bytes(path)
        assert "user home path" in secret_hits(lf.decode("utf-8", errors="ignore"))  # detector fires
        assert file_secret_hits(path, lf) == [] and file_secret_hits(path, _crlf(lf)) == [], path
    for path, _prefix, _sha, label in APPROVED_LINE_EXCEPTIONS:
        lf = _lf_bytes(path)
        assert label in secret_hits(lf.decode("utf-8", errors="ignore"))  # detector fires
        assert file_secret_hits(path, lf) == [] and file_secret_hits(path, _crlf(lf)) == [], path


def test_combined_scan_rejects_changed_approved_lines():
    for path, prefix, line_sha, _label in APPROVED_LINE_EXCEPTIONS:
        lf = _lf_bytes(path)
        line = _approved_line(lf, prefix, line_sha)
        bad = {
            "one byte changed": lf.replace(line, line[:-1] + b"X"),
            "other field": lf.replace(line, b"OTHER_" + line),
            "extra CR before the CRLF": _crlf(lf).replace(line + b"\r\n", line + b"\r\r\n"),
        }
        for case, data in bad.items():
            found = file_secret_hits(path, data)
            assert "user home path" in found and LINE_EXCEPTION_MISMATCH in found, (path, case)
        assert LINE_EXCEPTION_MISMATCH in file_secret_hits(path, lf.replace(line, line + b"\n" + line)), path
        assert file_secret_hits(path, lf.replace(line + b"\n", b"")) == [LINE_EXCEPTION_MISMATCH], path


def test_combined_scan_rejects_changed_or_moved_accepted_files():
    fwd_path = APPROVED_LINE_EXCEPTIONS[0][0]
    fwd_lf = _lf_bytes(fwd_path)
    for path in HOME_PATH_ACCEPTED:
        lf = _lf_bytes(path)
        for data in (lf + b"x\n", _crlf(lf + b"x\n"), lf.replace(b"\n", b"\n\n", 1)):
            assert file_secret_hits(path, data) == ["user home path"], path
        assert file_secret_hits("docs/elsewhere.md", lf) == ["user home path"], path
        found = file_secret_hits(fwd_path, lf)  # accepted bytes under a line-exception path
        assert "user home path" in found and LINE_EXCEPTION_MISMATCH in found, path
        assert "user home path" in file_secret_hits(path, fwd_lf), path  # line-exception bytes under an F1 path
    assert file_secret_hits("docs/elsewhere.md", fwd_lf) == ["user home path"]


def test_neither_mechanism_removes_other_labels_or_the_mismatch():
    assert len(HOME_PATH_ACCEPTED) == 2
    for path in HOME_PATH_ACCEPTED:
        lf = _lf_bytes(path)
        given = ["user home path", LINE_EXCEPTION_MISMATCH, "aws access key"]
        assert accepted_hits(path, lf, given) == [LINE_EXCEPTION_MISMATCH, "aws access key"]
        assert accepted_hits(path, lf + b"x\n", given) == given
        assert (secret_hits_with_line_exceptions(path, lf, APPROVED_LINE_EXCEPTIONS)
                == secret_hits(lf.decode("utf-8", errors="ignore")))  # no line exception reaches an F1 file
        found = file_secret_hits(path, lf + AWS_SHAPE_LINE)
        assert "aws access key" in found and "user home path" in found, path
    for path, _prefix, _sha, _label in APPROVED_LINE_EXCEPTIONS:
        lf = _lf_bytes(path)
        assert accepted_hits(path, lf, [LINE_EXCEPTION_MISMATCH]) == [LINE_EXCEPTION_MISMATCH]
        for data in (lf + AWS_SHAPE_LINE, _crlf(lf + AWS_SHAPE_LINE)):
            assert file_secret_hits(path, data) == ["aws access key"], path
