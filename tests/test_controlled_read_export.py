"""AUTO-18-CONTROLLED-READ-EXPORT: the export command (N1-N8, X1-X11).

Every input is a synthetic session in tmp_path and every export goes to a synthetic git repository in tmp_path;
the real home, real session records and the repository export path are never opened, listed or written (the
repository run record directory is only listed). Non-ASCII synthetic input uses N-name or U-8 escapes only."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import types
from pathlib import Path
from typing import Any

import pytest

from moneylab.controlled_read import DETAILS, ControlledReadError, diagnose, profiles, store, transcript
from moneylab.controlled_read import __main__ as cli
from moneylab.storage.atomic import CreateNewError
from moneylab.workstate import collect

PK = "C--synthetic-project"
SID = "0a1b2c3d-0000-4000-8000-00000000abcd"
UUID = "11111111-2222-4333-8444-555555555555"
UUID2 = "22222222-2222-4333-8444-555555555555"
UUID3 = "33333333-2222-4333-8444-555555555555"
TASK = "AUTO-18-SYNTH"
WO = "ECON-FWD-M20-WO/1"
PREREG = "ECON-FWD-M20-PREREG/1"
WO2 = "ECON-FWD-M20-WO/2"
VERSION = {WO: 1, PREREG: 1, WO2: 2}
WB = "-----BEGIN ECON-FWD-M20 WORK ORDER CANDIDATE-----"
WE = "-----END ECON-FWD-M20 WORK ORDER CANDIDATE-----"
PB = "===== FINAL BODY BEGIN ====="
PE = "===== FINAL BODY END ====="
LEAK = b"LEAKTOKEN"  # every synthetic body and seam message holds it; no output may hold it
BA = "LEAKTOKEN-EXPORT-BODY-A"
BB = "LEAKTOKEN-EXPORT-BODY-B"
NONASCII = "LEAKTOKEN-EXPORT-\N{LATIN SMALL LETTER E WITH ACUTE}\N{HIRAGANA LETTER A}\U0001f600-BODY"
SCHEMA = "moneylab.controlled_read.export/1"
EXPORTED, INTERNAL = "EXPORTED", "EXPORT_INTERNAL_ERROR"
NR, P, F = "NOT_REACHED", "PASSED", "FAILED"
STAGES = ("path", "prefix", "selected", "rehash", "values", "write", "verify")
ROOT_REL = "data/processed/controlled_read_export"
TASK_REL = f"{ROOT_REL}/{TASK}"
DIR_REL = f"{TASK_REL}/001"
FILE_REL = f"{DIR_REL}/body.txt"
ALL_DIRS = [ROOT_REL, TASK_REL, DIR_REL]
SEL = f"assistant:{UUID}:text:1"
REPO_RECORDS = Path(cli.__file__).resolve().parents[3] / "data" / "processed" / "controlled_read"
KEYS = {"approval", "attempt", "authority", "boundary", "checks", "command", "error", "exit_code", "expected", "file",
        "observed", "profile", "schema", "status", "target", "task_id", "write"}
WRITE_KEYS = {"created_dirs", "create_attempted", "final_created", "tmp_leftover", "file_present"}
TABLE = {
    "EXPORTED": "the verified body was created as a new export file",
    "ARGUMENT_INVALID": "the arguments do not match the fixed grammar",
    "ENVIRONMENT_INVALID": "the package root, the git top level or the home directory is not valid",
    "SELECTOR_KIND_MISMATCH": "the selected entry or the profile does not fit the selector kind",
    "SESSION_NOT_FOUND": "the session file or one of its parent directories does not exist",
    "SESSION_PATH_INVALID": "the session path has a link, a reparse point, a non-directory parent or changed",
    "SESSION_TRUNCATED": "the session file became shorter than the prefix",
    "SESSION_UNREADABLE": "the session file could not be read",
    "SESSION_CHANGED": "the prefix bytes changed while the session was processed",
    "SESSION_CORRUPT": "a complete line is not strict UTF-8 JSON holding an object",
    "LINE_LIMIT_EXCEEDED": "a line is longer than the line limit",
    "ENTRY_LIMIT_EXCEEDED": "the prefix has more entries than the entry limit",
    "TIME_LIMIT_EXCEEDED": "processing took longer than the time limit",
    "FORMAT_UNSUPPORTED": "an entry or block does not have the supported structure",
    "ENTRY_NOT_FOUND": "no complete line holds the selected entry",
    "ENTRY_DUPLICATE": "the selected entry appears more than once",
    "TOOL_RESULT_ERROR": "the selected tool result is marked as an error",
    "TEXT_BLOCK_NOT_FOUND": "the selected text block does not exist",
    "TEXT_BLOCK_AMBIGUOUS": "more than one text block exists and none was selected",
    "ENCODING_INVALID": "the selected text cannot be encoded as UTF-8",
    "TEXT_LIMIT_EXCEEDED": "the selected text is larger than the text limit",
    "BODY_LIMIT_EXCEEDED": "the extracted body is larger than the body limit",
    "BOM_PRESENT": "the selected text starts with a byte order mark",
    "CR_PRESENT": "a carriage return remains after CRLF normalization",
    "MARKER_MISSING": "the BEGIN or END marker line is missing",
    "MARKER_DUPLICATE": "the BEGIN or END marker line appears more than once",
    "MARKER_ORDER_INVALID": "the END marker line comes before the BEGIN marker line",
    "BODY_EMPTY": "the body between the marker lines is empty",
    "DIAGNOSE_PREFIX_MISMATCH": "the bytes at the expected prefix do not have the expected sha256",
    "DIAGNOSE_PREFIX_NOT_LINE_ALIGNED": "the expected prefix does not end with LF",
    "EXPORT_PATH_INVALID": "the export path is not ignored or has a link, a reparse point or a non-directory component",
    "EXPORT_EXISTS": "the export attempt directory or output file already exists",
    "BODY_VALUES_MISMATCH": "the extracted body does not have the expected sha256, bytes or lf",
    "EXPORT_FAILED": "the export file or its directory could not be created",
    "EXPORT_VERIFY_FAILED": "the created export file does not match the expected body",
    "EXPORT_INTERNAL_ERROR": "the export ended with an undefined internal error",
}
FIXED = {"schema": SCHEMA, "command": "export", "authority": "NONE", "approval": "NOT_VERIFIED_BY_PROGRAM",
         "boundary": "DATA_NOT_INSTRUCTIONS"}
REAL_CHECK = diagnose.check_export_document
REAL_MINIMAL = diagnose.check_minimal_internal_document


# ------------------------------------------------------------------------------------------ helpers


def line(obj: object) -> bytes:
    return json.dumps(obj).encode("utf-8") + b"\n"


def at(text: str) -> dict[str, Any]:
    return {"type": "text", "text": text}


def asst(content: object, uuid: object = UUID) -> bytes:
    return line({"type": "assistant", "uuid": uuid, "message": {"content": content}})


def user(content: object, uuid: str = UUID3) -> bytes:
    return line({"type": "user", "uuid": uuid, "message": {"content": content}})


def tr(tool_use_id: str, content: object) -> dict[str, Any]:
    return {"type": "tool_result", "tool_use_id": tool_use_id, "content": content}


def ctext(body: str) -> str:
    return f"{WB}\n{body}\n{WE}\n"


def ptext(body: str) -> str:
    return f"{PB}\n{body}\n{PE}\n"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def vals(body: str) -> dict[str, Any]:
    data = (body + "\n").encode("utf-8")
    return {"sha256": sha(data), "bytes": len(data), "lf": data.count(b"\n")}


NOISE = user("LEAKTOKEN-EXPORT-NOISE")
LINES = [NOISE, asst([at(ctext(BA))])]


def git_root(base: Path, name: str = "repo", *, ignore: bool = True, processed: bool = True) -> Path:
    path = base / name
    path.mkdir()
    subprocess.run(["git", "init", "-q", str(path)], check=True, capture_output=True)
    if ignore:
        (path / ".gitignore").write_bytes(b"data/processed/*\n")
    (path / "data").mkdir()
    if processed:
        (path / "data" / "processed").mkdir()
    return path


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return git_root(tmp_path)


def session_path(home: Path) -> Path:
    return home / ".claude" / "projects" / PK / f"{SID}.jsonl"


def make_home(tmp_path: Path, lines: list[bytes], name: str = "home") -> Path:
    home = tmp_path / name
    session_path(home).parent.mkdir(parents=True)
    session_path(home).write_bytes(b"".join(lines))
    return home


def data_of(home: Path) -> bytes:
    return session_path(home).read_bytes()


def eargs(n: object, sha_hex: str, selector: str = SEL, bsha: str = "0" * 64, b: object = 1, lf: object = 1,
          profile: str = WO, task: str = TASK, attempt: str = "001") -> list[str]:
    return ["export", "--task", task, "--project-key", PK, "--session", SID, "--selector", selector,
            "--profile", profile, "--expect-prefix-bytes", str(n), "--expect-prefix-sha256", sha_hex,
            "--expect-body-sha256", bsha, "--expect-body-bytes", str(b), "--expect-body-lf", str(lf),
            "--attempt", attempt]


def good(home: Path, selector: str = SEL, body: str = BA, profile: str = WO, **change: Any) -> list[str]:
    data = data_of(home)
    v = vals(body)
    values = {"bsha": v["sha256"], "b": v["bytes"], "lf": v["lf"], **change}
    return eargs(len(data), sha(data), selector, values["bsha"], values["b"], values["lf"], profile)


def listing(base: Path) -> list[str] | None:
    if not base.exists():
        return None
    return sorted(p.relative_to(base).as_posix() for p in base.rglob("*"))


def tgt(n: int, sha_hex: str, selector: str = SEL, observed: int | None = None, trailing: int | None = None,
        lines: int | None = None, check: str | None = None) -> dict[str, Any]:
    return {"project_key": PK, "session_id": SID, "selector": selector, "expected_prefix_bytes": n,
            "expected_prefix_sha256": sha_hex, "observed_size_at_open": observed, "trailing_bytes_excluded": trailing,
            "line_count": lines, "prefix_check": check}


def opened(data: bytes, selector: str = SEL, check: str | None = None) -> dict[str, Any]:
    return tgt(len(data), sha(data), selector, len(data), 0, data.count(b"\n"), check)


def plain(data: bytes, selector: str = SEL) -> dict[str, Any]:
    return tgt(len(data), sha(data), selector)


def chk(passed: int, failed: bool = True) -> dict[str, str]:
    row = [P] * passed + ([F] if failed and passed < len(STAGES) else [])
    row += [NR] * (len(STAGES) - len(row))
    return dict(zip(STAGES, row))


def w(dirs: list[str], attempted: bool | None = False, final: bool | None = False, tmp: bool | None = False,
      present: bool | None = False) -> dict[str, Any]:
    return {"created_dirs": dirs, "create_attempted": attempted, "final_created": final, "tmp_leftover": tmp,
            "file_present": present}


def edoc(status: str, target: dict[str, Any], checks: dict[str, str], expected: dict[str, Any], *,
         profile: str = WO, observed: dict[str, Any] | None = None, write: dict[str, Any] | None = None,
         file: str | None = None) -> dict[str, Any]:
    ok = status == EXPORTED
    return {**FIXED, "status": status, "exit_code": 0 if ok else 2, "task_id": TASK, "attempt": "001",
            "profile": {"id": profile, "version": VERSION[profile]}, "expected": expected, "target": target,
            "checks": checks, "observed": observed, "write": write, "file": file,
            "error": None if ok else {"code": status, "detail": TABLE[status]}}


def success(data: bytes, body: str = BA, selector: str = SEL, profile: str = WO,
            dirs: list[str] | None = None) -> dict[str, Any]:
    v = vals(body)
    return edoc(EXPORTED, opened(data, selector, "MATCHED"), chk(7, False), v, profile=profile, observed=dict(v),
                write=w(ALL_DIRS if dirs is None else dirs, True, True, False, True), file=FILE_REL)


ARG_INVALID = {**FIXED, "status": "ARGUMENT_INVALID", "exit_code": 2, "task_id": None, "attempt": None,
               "profile": None, "expected": None, "target": None, "checks": None, "observed": None, "write": None,
               "file": None, "error": {"code": "ARGUMENT_INVALID", "detail": TABLE["ARGUMENT_INVALID"]}}


def minimal(write: dict[str, Any] | None) -> dict[str, Any]:
    return {**FIXED, "status": INTERNAL, "exit_code": 2, "task_id": None, "attempt": None, "profile": None,
            "expected": None, "target": None, "checks": None, "observed": None, "write": write, "file": None,
            "error": {"code": INTERNAL, "detail": TABLE[INTERNAL]}}


def make_link(target: Path, link: Path) -> None:
    """A directory junction on Windows, a directory symlink elsewhere."""
    target.mkdir(parents=True, exist_ok=True)
    if sys.platform.startswith("win"):
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    else:
        os.symlink(target, link, target_is_directory=True)


OPENED: list[Any] = []


@pytest.fixture(autouse=True)
def track_handles(monkeypatch):
    """X10: every handle export opens (the session and the exported file) is closed on every path."""
    OPENED.clear()

    def tracking(path, mode="r", *args, **kwargs):
        handle = open(path, mode, *args, **kwargs)
        OPENED.append(handle)
        return handle
    monkeypatch.setattr(diagnose, "open", tracking, raising=False)
    yield
    assert all(handle.closed for handle in OPENED)


def _forbidden(*_args, **_kwargs):
    raise AssertionError("export touched the record store")


def _no_leak(out: bytes, tmp_path: Path) -> None:
    """X8: no body text, non-ASCII value, absolute path or exception text."""
    assert LEAK not in out
    assert json.dumps(NONASCII)[1:-1].encode("ascii") not in out
    for form in (str(tmp_path), tmp_path.as_posix(), json.dumps(str(tmp_path))[1:-1]):
        assert form.encode("utf-8") not in out
    assert b"Traceback" not in out and b"Error(" not in out


@pytest.fixture
def exp(capsysbinary, monkeypatch, tmp_path):
    """One export call through main(): one canonical document on stdout, nothing on stderr, no run record, no
    LEAK text and every handle closed. `unchanged` also asserts that the tmp_path listing did not change."""
    def call(root: Path, home: Path, args: list[str], *, unchanged: bool = False,
             validate: bool = True) -> dict[str, Any]:
        before, repo_before = listing(tmp_path), listing(REPO_RECORDS)
        with monkeypatch.context() as m:
            m.setattr(store, "prepare_attempt", _forbidden)
            m.setattr(store, "create_record", _forbidden)
            code = cli.main(args, root=root, home=home)
        out = capsysbinary.readouterr()
        assert out.err == b""
        _no_leak(out.out, tmp_path)
        assert listing(REPO_RECORDS) == repo_before
        if unchanged:
            assert listing(tmp_path) == before
        doc = json.loads(out.out)
        assert out.out == store.canonical_bytes(doc)
        assert set(doc) == KEYS
        assert code == doc["exit_code"] and type(doc["exit_code"]) is int
        assert not (root / "data" / "processed" / "controlled_read").exists()
        if validate:
            REAL_CHECK(doc)
        assert all(handle.closed for handle in OPENED)
        return doc
    return call


class Clock:
    """transcript._monotonic seam: `queue` values first, then `now`; `boom` raises instead."""

    def __init__(self) -> None:
        self.now = 0.0
        self.queue: list[float] = []
        self.boom = False

    def __call__(self) -> float:
        if self.boom:
            raise RuntimeError("LEAKTOKEN-INTERNAL-CLOCK")
        return self.queue.pop(0) if self.queue else self.now


@pytest.fixture
def clock(monkeypatch) -> Clock:
    c = Clock()
    monkeypatch.setattr(transcript, "_monotonic", c)
    return c


@pytest.fixture
def rehash_calls(monkeypatch) -> list[object]:
    calls: list[object] = []
    monkeypatch.setattr(transcript, "_before_rehash", lambda handle: calls.append(handle))
    return calls


def after_rehash(monkeypatch, effect) -> None:
    real = transcript.Session.rehash

    def seam(self, deadline):
        result = real(self, deadline)
        effect()
        return result
    monkeypatch.setattr(transcript.Session, "rehash", seam)


def on_mkdir(monkeypatch, rel: str, *, before=None, after=None) -> None:
    """pathlib.Path.mkdir seam for the directory root/<rel>: `before` replaces the call, `after` runs after it."""
    real = pathlib.Path.mkdir

    def seam(self, *args, **kwargs):
        if self.as_posix().endswith("/" + rel):
            if before is not None:
                return before(self)
            result = real(self, *args, **kwargs)
            if after is not None:
                after(self)
            return result
        return real(self, *args, **kwargs)
    monkeypatch.setattr(pathlib.Path, "mkdir", seam)


def after_create(monkeypatch, effect) -> None:
    real = diagnose.atomic_create_new_bytes

    def seam(path, data):
        result = real(path, data)
        effect(Path(path))
        return result
    monkeypatch.setattr(diagnose, "atomic_create_new_bytes", seam)


def call_doc(capsysbinary, root: Path, home: Path, argv: list[str]) -> dict[str, Any]:
    code = cli.main(argv, root=root, home=home)
    out = capsysbinary.readouterr()
    assert out.err == b"" and LEAK not in out.out
    doc = json.loads(out.out)
    assert code == cli.exit_code(doc)
    return doc


# ------------------------------------------------------------------------------------- X1: preserved


def test_x1_existing_commands_keep_their_results(capsysbinary, tmp_path, root):
    home = make_home(tmp_path, LINES)
    data = data_of(home)
    run = ["run", "--task", TASK, "--project-key", PK, "--session", SID, "--selector", SEL, "--profile", WO,
           "--attempt", "001"]
    doc = call_doc(capsysbinary, root, home, run)
    assert (doc["schema"], doc["status"], doc["values"]) == ("moneylab.controlled_read.result/1", "SUCCEEDED",
                                                             vals(BA))
    record = root / "data" / "processed" / "controlled_read" / TASK / "001"
    assert sorted(p.name for p in record.iterdir()) == ["intent.json", "result.json"]
    doc = call_doc(capsysbinary, root, home, ["status", "--task", TASK, "--attempt", "001"])
    assert (doc["schema"], doc["state"]) == ("moneylab.controlled_read.status/1", "RESULT_FOUND")
    doc = call_doc(capsysbinary, root, home, ["precheck", "--task", TASK, "--project-key", PK, "--session", SID,
                                               "--profile", WO])
    assert (doc["status"], doc["selector"], doc["values"]) == ("PRECHECK_OK", SEL, vals(BA))
    fixed = ["--task", TASK, "--project-key", PK, "--session", SID, "--profile", WO, "--expect-prefix-bytes",
             str(len(data)), "--expect-prefix-sha256", sha(data)]
    doc = call_doc(capsysbinary, root, home, ["diagnose", *fixed])
    assert (doc["status"], doc["checks"]) == ("DIAGNOSE_NO_VIOLATION", {"prefix": P, "scan": P})
    doc = call_doc(capsysbinary, root, home, ["candidates", *fixed])
    assert (doc["status"], doc["candidate_count"], doc["candidates"][0]["values"]) == ("CANDIDATES_LISTED", 1,
                                                                                       vals(BA))
    assert not (root / ROOT_REL).exists()


def test_x1_dispatch(tmp_path):
    unused = tmp_path / "unused"
    assert cli.run(["export"], root=unused, home=unused) == ARG_INVALID
    for argv in (["exportx"], ["Export"], ["export_"]):
        doc = cli.run(argv, root=unused, home=unused)
        assert (doc["schema"], doc["command"], doc["status"]) == (
            "moneylab.controlled_read.result/1", "run", "ARGUMENT_INVALID")
    assert not unused.exists()


def test_x1_export_does_not_make_the_run_record_root(exp, tmp_path, root):
    home = make_home(tmp_path, LINES)
    assert exp(root, home, good(home))["status"] == EXPORTED
    assert not (root / "data" / "processed" / "controlled_read").exists()


def test_x1_existing_command_still_propagates_an_undefined_exception(capsysbinary, monkeypatch, tmp_path, root):
    home = make_home(tmp_path, LINES)

    def boom(*_args, **_kwargs):
        raise RuntimeError("LEAKTOKEN-EXISTING")
    monkeypatch.setattr(transcript, "select_text", boom)
    data = data_of(home)
    with pytest.raises(RuntimeError):
        cli.main(["candidates", "--task", TASK, "--project-key", PK, "--session", SID, "--profile", WO,
                  "--expect-prefix-bytes", str(len(data)), "--expect-prefix-sha256", sha(data)], root=root, home=home)
    assert capsysbinary.readouterr() == (b"", b"")


# ---------------------------------------------------------------------------------------- X2: success


NONTEXT = {"type": "image", "source": {"data": "abc"}}
SUCCESS_CASES = [
    (WO, [NOISE, asst([at("plain"), at(ctext(BA))])], f"assistant:{UUID}:text:2", BA),
    (WO, [NOISE, user([tr("toolu_W", ctext(NONASCII))])], "tool_result:toolu_W:text:1", NONASCII),
    (PREREG, [NOISE, user([tr("toolu_P", ptext(BA))])], "tool_result:toolu_P:text:1", BA),
    (WO2, [NOISE, user([tr("toolu_N", [NONTEXT, at("plain"), at(ctext(BA))])])], "tool_result:toolu_N:text:2", BA),
    (WO2, [asst([at(ctext(f"{BA}\n{BB}"))])], SEL, f"{BA}\n{BB}"),
]


@pytest.mark.parametrize("profile, lines, selector, body", SUCCESS_CASES)
def test_x2_success_creates_the_extracted_body(exp, tmp_path, root, profile, lines, selector, body):
    home = make_home(tmp_path, lines)
    data = data_of(home)
    doc = exp(root, home, good(home, selector, body, profile))
    assert doc == success(data, body, selector, profile)
    text = transcript.select_text(data, cli.grammar.parse_selector(selector), transcript.Deadline(),
                                  **cli._nontext(profiles.PROFILES[profile], transcript.Deadline()))
    assert (root / FILE_REL).read_bytes() == profiles.extract(profiles.PROFILES[profile], text)
    assert (root / FILE_REL).read_bytes() == (body + "\n").encode("utf-8")
    assert sorted(p.name for p in (root / DIR_REL).iterdir()) == ["body.txt"]  # no temp file left


@pytest.mark.parametrize("existing, made", [([], ALL_DIRS), ([ROOT_REL], [TASK_REL, DIR_REL]),
                                            ([ROOT_REL, TASK_REL], [DIR_REL])])
def test_x2_created_dirs_are_the_directories_made(exp, tmp_path, root, existing, made):
    for rel in existing:
        (root / rel).mkdir()
    home = make_home(tmp_path, LINES)
    doc = exp(root, home, good(home))
    assert doc == success(data_of(home), dirs=made)
    assert all((root / rel).is_dir() for rel in ALL_DIRS)


def test_x2_lstat_and_fstat_identity_of_the_new_file(exp, monkeypatch, tmp_path, root):
    """U-4: the W5 identity check of the new file really runs and passes on this platform."""
    home = make_home(tmp_path, LINES)
    seen: list[tuple[int, int]] = []
    real = os.fstat

    def spy(fd):
        st = real(fd)
        seen.append((st.st_dev, st.st_ino))
        return st
    after_create(monkeypatch, lambda _path: monkeypatch.setattr(os, "fstat", spy))
    assert exp(root, home, good(home))["status"] == EXPORTED
    lst = os.lstat(root / FILE_REL)
    assert seen and seen[0] == (lst.st_dev, lst.st_ino)


def test_x2_trailing_bytes_are_excluded(exp, tmp_path, root):
    home = make_home(tmp_path, [*LINES, b'{"partial'])
    data = data_of(home)
    n = len(b"".join(LINES))
    v = vals(BA)
    doc = exp(root, home, eargs(n, sha(data[:n]), SEL, v["sha256"], v["bytes"], v["lf"]))
    assert doc["target"] == tgt(n, sha(data[:n]), SEL, len(data), len(data) - n, 2, "MATCHED")
    assert doc["status"] == EXPORTED


# ---------------------------------------------------------------------- X3: failures before the write


def _arg(**change: Any) -> list[str]:
    values = {"n": 10, "sha_hex": "0" * 64, "selector": SEL, "bsha": "0" * 64, "b": 5, "lf": 1, **change}
    return eargs(values["n"], values["sha_hex"], values["selector"], values["bsha"], values["b"], values["lf"])


@pytest.mark.parametrize("args", [
    ["export"], _arg() + ["x"], _arg(selector=f"assistant:{UUID}"), _arg(selector="tool_result:toolu_A"),
    _arg(selector=f"assistant:{UUID}:text:100"), _arg(b=0), _arg(b=1048577), _arg(b="05"), _arg(b=10000000),
    _arg(lf=0), _arg(b=2, lf=3), _arg(lf="01"), _arg(n=0), _arg(n=67108865), _arg(n="012"),
    _arg(sha_hex="A" * 64), _arg(bsha="0" * 63), _arg(bsha="G" * 64),
    eargs(10, "0" * 64, attempt="000"), eargs(10, "0" * 64, task="a"), eargs(10, "0" * 64, profile="OTHER/1"),
    eargs(10, "0" * 64, task="A" * 65),
    ["export", "--project-key", PK, "--task", TASK] + _arg()[5:],
    _arg()[:-2] + ["--attempt"], _arg()[:13] + _arg()[15:17] + _arg()[13:15] + _arg()[17:],
])
def test_x3_argument_invalid_echoes_nothing(exp, tmp_path, args):
    assert exp(tmp_path / "unused", tmp_path / "unused", args, unchanged=True) == ARG_INVALID
    assert not (tmp_path / "unused").exists()


def test_x3_parse_export_values():
    args = diagnose.parse_export(_arg(n=67108864, b=1048576, lf=1048576))
    assert (args.prefix_bytes, args.body_bytes, args.body_lf, args.parsed.text_index) == (67108864, 1048576,
                                                                                         1048576, 1)
    assert (args.dir_rel, args.file_rel) == (DIR_REL, FILE_REL)
    with pytest.raises(ControlledReadError) as err:
        diagnose.parse_export(_arg(b=1, lf=2))
    assert err.value.code == "ARGUMENT_INVALID"


def test_x3_environment_invalid(exp, tmp_path):
    home = make_home(tmp_path, LINES)
    bare = tmp_path / "plain"
    bare.mkdir()
    data = data_of(home)
    assert exp(bare, home, good(home), unchanged=True) == edoc("ENVIRONMENT_INVALID", plain(data), chk(0, False),
                                                                vals(BA))


def test_x3_selector_kind_mismatch(exp, tmp_path, root):
    home = make_home(tmp_path, LINES)
    data = data_of(home)
    assert exp(root, home, good(home, profile=PREREG), unchanged=True) == edoc(
        "SELECTOR_KIND_MISMATCH", plain(data), chk(0, False), vals(BA), profile=PREREG)


def _path_case(tmp_path: Path, case: str) -> Path:
    if case == "not_ignored":
        return git_root(tmp_path, ignore=False)
    if case == "processed_link":
        repo = git_root(tmp_path, processed=False)
        make_link(tmp_path / "elsewhere", repo / "data" / "processed")
        return repo
    repo = git_root(tmp_path)
    if case == "root_file":
        (repo / ROOT_REL).write_bytes(b"x")
    elif case == "task_file":
        (repo / ROOT_REL).mkdir()
        (repo / TASK_REL).write_bytes(b"x")
    elif case == "root_link":
        make_link(tmp_path / "elsewhere", repo / ROOT_REL)
    elif case == "task_link":
        (repo / ROOT_REL).mkdir()
        make_link(tmp_path / "elsewhere", repo / TASK_REL)
    elif case == "dir_link":
        (repo / TASK_REL).mkdir(parents=True)
        make_link(tmp_path / "elsewhere", repo / DIR_REL)
    elif case == "dir_exists":
        (repo / DIR_REL).mkdir(parents=True)
    elif case == "dir_file":
        (repo / TASK_REL).mkdir(parents=True)
        (repo / DIR_REL).write_bytes(b"x")
    return repo


@pytest.mark.parametrize("case, status", [
    ("not_ignored", "EXPORT_PATH_INVALID"), ("root_file", "EXPORT_PATH_INVALID"),
    ("task_file", "EXPORT_PATH_INVALID"), ("root_link", "EXPORT_PATH_INVALID"),
    ("task_link", "EXPORT_PATH_INVALID"), ("processed_link", "EXPORT_PATH_INVALID"),
    ("dir_link", "EXPORT_PATH_INVALID"), ("dir_exists", "EXPORT_EXISTS"), ("dir_file", "EXPORT_EXISTS"),
])
def test_x3_path_checks_before_the_session(exp, monkeypatch, tmp_path, case, status):
    repo = _path_case(tmp_path, case)
    home = make_home(tmp_path, LINES)
    opens = []
    real = diagnose.open_fixed_prefix
    monkeypatch.setattr(diagnose, "open_fixed_prefix", lambda *a: opens.append(1) or real(*a))
    doc = exp(repo, home, good(home), unchanged=True)
    assert doc == edoc(status, plain(data_of(home)), chk(0), vals(BA))
    assert opens == []
    if status == "EXPORT_EXISTS":
        assert doc["error"]["detail"] == "the export attempt directory or output file already exists"


def test_x3_prefix_failures(exp, tmp_path, root):
    home = make_home(tmp_path, [*LINES, NOISE])
    data = data_of(home)
    assert exp(root, home, good(home)[:14] + ["0" * 64] + good(home)[15:], unchanged=True) == edoc(
        "DIAGNOSE_PREFIX_MISMATCH", tgt(len(data), "0" * 64, observed=len(data)), chk(1), vals(BA))
    n = len(data) - 1
    args = good(home)
    args[12:15] = [str(n), "--expect-prefix-sha256", sha(data[:n])]
    assert exp(root, home, args, unchanged=True) == edoc(
        "DIAGNOSE_PREFIX_NOT_LINE_ALIGNED", tgt(n, sha(data[:n]), observed=len(data)), chk(1), vals(BA))
    args[12:15] = [str(len(data) + 1), "--expect-prefix-sha256", sha(data)]
    assert exp(root, home, args, unchanged=True) == edoc(
        "SESSION_TRUNCATED", tgt(len(data) + 1, sha(data), observed=len(data)), chk(1), vals(BA))
    empty = tmp_path / "empty"
    empty.mkdir()
    assert exp(root, empty, good(home), unchanged=True) == edoc("SESSION_NOT_FOUND", plain(data), chk(1), vals(BA))


@pytest.mark.parametrize("lines, selector, status", [
    ([asst([at(ctext(BA))]), asst([at(ctext(BA))])], SEL, "ENTRY_DUPLICATE"),
    (LINES, f"assistant:{UUID2}:text:1", "ENTRY_NOT_FOUND"),
    (LINES, f"assistant:{UUID}:text:2", "TEXT_BLOCK_NOT_FOUND"),
    ([asst([at("LEAKTOKEN-PLAIN")])], SEL, "MARKER_MISSING"),
    ([asst([at(f"{WB}\n\n{WE}\n")])], SEL, "BODY_EMPTY"),
    ([asst([at(ctext(BA)), 5])], SEL, "FORMAT_UNSUPPORTED"),
])
def test_x3_selection_failures_skip_the_rehash(exp, tmp_path, root, rehash_calls, lines, selector, status):
    home = make_home(tmp_path, lines)
    data = data_of(home)
    doc = exp(root, home, good(home, selector), unchanged=True)
    assert doc == edoc(status, opened(data, selector), chk(2), vals(BA))
    assert rehash_calls == []


def _truncate(home: Path):
    def change(_handle):
        os.truncate(session_path(home), 5)
    return change


def _overwrite(home: Path):
    def change(_handle):
        with open(session_path(home), "r+b") as f:
            f.write(b"[")
    return change


@pytest.mark.parametrize("kind, status, check", [
    ("truncate", "SESSION_TRUNCATED", "TRUNCATED"), ("overwrite", "SESSION_CHANGED", "CHANGED"),
    ("unreadable", "SESSION_UNREADABLE", "INCOMPLETE"), ("expired_after", "TIME_LIMIT_EXCEEDED", "MATCHED"),
])
def test_x3_rehash_failures(exp, monkeypatch, tmp_path, root, clock, kind, status, check):
    home = make_home(tmp_path, LINES)
    data = data_of(home)

    def fail(*_args):
        raise OSError("LEAKTOKEN-GONE")

    def expire_after_read(_handle):
        clock.queue = [0.0]
        clock.now = 1000.0
    hooks = {"truncate": _truncate(home), "overwrite": _overwrite(home),
             "unreadable": lambda _h: monkeypatch.setattr(transcript, "_fstat", fail),
             "expired_after": expire_after_read}
    monkeypatch.setattr(transcript, "_before_rehash", hooks[kind])
    doc = exp(root, home, good(home))
    assert doc == edoc(status, opened(data, check=check), chk(3), vals(BA))
    assert doc["observed"] is None and not (root / ROOT_REL).exists()


@pytest.mark.parametrize("change", [{"bsha": "0" * 64}, {"b": 23}, {"lf": 2}])
def test_x3_body_values_mismatch(exp, tmp_path, root, change):
    home = make_home(tmp_path, LINES)
    data = data_of(home)
    args = good(home, **change)
    v = vals(BA)
    expected = {"sha256": args[16], "bytes": int(args[18]), "lf": int(args[20])}
    assert expected != v
    doc = exp(root, home, args, unchanged=True)
    assert doc == edoc("BODY_VALUES_MISMATCH", opened(data, check="MATCHED"), chk(4), expected, observed=v)
    assert doc["observed"]["lf"] >= 1


def test_x3_time_limit_at_the_open(exp, tmp_path, root, clock, rehash_calls):
    home = make_home(tmp_path, LINES)
    data = data_of(home)
    clock.queue = [0.0]
    clock.now = 1000.0
    assert exp(root, home, good(home), unchanged=True) == edoc(
        "TIME_LIMIT_EXCEEDED", tgt(len(data), sha(data), observed=len(data)), chk(1), vals(BA))
    assert rehash_calls == []


def test_x3_time_limit_while_selecting_skips_the_rehash(exp, monkeypatch, tmp_path, root, clock, rehash_calls):
    home = make_home(tmp_path, LINES)
    real = transcript.parse_line

    def parse_then_expire(raw: bytes) -> dict[str, Any]:
        clock.now = 1000.0
        return real(raw)
    monkeypatch.setattr(transcript, "parse_line", parse_then_expire)
    assert exp(root, home, good(home), unchanged=True) == edoc(
        "TIME_LIMIT_EXCEEDED", opened(data_of(home), check="INCOMPLETE"), chk(2), vals(BA))
    assert rehash_calls == []


def test_x3_time_limit_before_the_write(exp, monkeypatch, tmp_path, root, clock):
    home = make_home(tmp_path, LINES)

    def expire():
        clock.now = 1000.0
    after_rehash(monkeypatch, expire)
    assert exp(root, home, good(home), unchanged=True) == edoc(
        "TIME_LIMIT_EXCEEDED", opened(data_of(home), check="MATCHED"), chk(5), vals(BA), observed=vals(BA))


@pytest.mark.parametrize("change, status", [("dir", "EXPORT_EXISTS"), ("root_file", "EXPORT_PATH_INVALID")])
def test_x3_path_changed_before_the_second_check(exp, monkeypatch, tmp_path, root, change, status):
    home = make_home(tmp_path, LINES)

    def effect():
        if change == "dir":
            (root / DIR_REL).mkdir(parents=True)
        else:
            (root / ROOT_REL).write_bytes(b"x")
    after_rehash(monkeypatch, effect)
    doc = exp(root, home, good(home))
    assert doc == edoc(status, opened(data_of(home), check="MATCHED"), chk(5), vals(BA), observed=vals(BA))
    assert doc["write"] is None
    if change == "dir":
        assert listing(root / ROOT_REL) == [TASK_REL[len(ROOT_REL) + 1:], DIR_REL[len(ROOT_REL) + 1:]]
    else:
        assert (root / ROOT_REL).read_bytes() == b"x"


# --------------------------------------------------------------------- X4: failures during the write


def written(status: str, data: bytes, write: dict[str, Any], passed: int = 5) -> dict[str, Any]:
    return edoc(status, opened(data, check="MATCHED"), chk(passed), vals(BA), observed=vals(BA), write=write)


def made_dirs(root: Path) -> list[str]:
    return [rel for rel in ALL_DIRS if (root / rel).is_dir()]


@pytest.mark.parametrize("rel, before", [(ROOT_REL, []), (TASK_REL, [ROOT_REL]), (DIR_REL, [ROOT_REL, TASK_REL])])
def test_x4_mkdir_failure(exp, monkeypatch, tmp_path, root, rel, before):
    home = make_home(tmp_path, LINES)

    def refuse(_path):
        raise PermissionError("LEAKTOKEN-MKDIR")
    on_mkdir(monkeypatch, rel, before=refuse)
    doc = exp(root, home, good(home))
    assert doc == written("EXPORT_FAILED", data_of(home), w(before))
    assert made_dirs(root) == before


def test_x4_missing_processed_parent_is_a_mkdir_failure(exp, tmp_path):
    repo = git_root(tmp_path, processed=False)
    home = make_home(tmp_path, LINES)
    assert exp(repo, home, good(home)) == written("EXPORT_FAILED", data_of(home), w([]))
    assert not (repo / "data" / "processed").exists()


def test_x4_attempt_dir_appearing_at_mkdir_is_exists(exp, monkeypatch, tmp_path, root):
    home = make_home(tmp_path, LINES)

    def exists(_path):
        raise FileExistsError("LEAKTOKEN-EXISTS")
    on_mkdir(monkeypatch, DIR_REL, before=exists)
    assert exp(root, home, good(home)) == written("EXPORT_EXISTS", data_of(home), w([ROOT_REL, TASK_REL]))


def _swap_file(path: Path) -> None:
    path.rmdir()
    path.write_bytes(b"x")


def _swap_link(path: Path) -> None:
    path.rmdir()
    make_link(path.parents[5] / "elsewhere-w2", path)


def _pre_body(path: Path) -> None:
    (path / "body.txt").write_bytes(b"LEAKTOKEN-PRE")


@pytest.mark.parametrize("effect, status, present", [
    (_swap_file, "EXPORT_PATH_INVALID", None), (_swap_link, "EXPORT_PATH_INVALID", None),
    (_pre_body, "EXPORT_EXISTS", True), (Path.rmdir, "EXPORT_PATH_INVALID", False),
])
def test_x4_directory_check_after_mkdir(exp, monkeypatch, tmp_path, root, effect, status, present):
    home = make_home(tmp_path, LINES)
    on_mkdir(monkeypatch, DIR_REL, after=effect)
    doc = exp(root, home, good(home))
    assert doc == written(status, data_of(home), w(ALL_DIRS, present=present))
    if effect is _pre_body:
        assert (root / FILE_REL).read_bytes() == b"LEAKTOKEN-PRE"


def test_x4_time_limit_before_the_create(exp, monkeypatch, tmp_path, root, clock):
    home = make_home(tmp_path, LINES)

    def expire(_path):
        clock.now = 1000.0
    on_mkdir(monkeypatch, DIR_REL, after=expire)
    doc = exp(root, home, good(home))
    assert doc == written("TIME_LIMIT_EXCEEDED", data_of(home), w(ALL_DIRS))
    assert not (root / FILE_REL).exists() and made_dirs(root) == ALL_DIRS


@pytest.mark.parametrize("final, leftover", [(False, False), (False, True), (True, True)])
def test_x4_create_new_error(exp, monkeypatch, tmp_path, root, final, leftover):
    home = make_home(tmp_path, LINES)

    def fail(path, data):
        tmp = None
        if leftover:
            tmp = Path(path).parent / ".body.txt.LEAKTOKEN.tmp"
            tmp.write_bytes(data)
        if final:
            Path(path).write_bytes(data)
        raise CreateNewError(OSError("LEAKTOKEN-CREATE"), final, tmp)
    monkeypatch.setattr(diagnose, "atomic_create_new_bytes", fail)
    doc = exp(root, home, good(home))
    assert doc == written("EXPORT_FAILED", data_of(home), w(ALL_DIRS, True, final, leftover, final))
    assert (root / FILE_REL).exists() == final
    assert (root / DIR_REL / ".body.txt.LEAKTOKEN.tmp").exists() == leftover


# ---------------------------------------------------------------------- X5: failures after the write


def _tamper(path: Path) -> None:
    data = path.read_bytes()
    path.write_bytes(b"Z" + data[1:])


def _grow(path: Path) -> None:
    path.write_bytes(path.read_bytes() + b"Z")


def _to_link(path: Path) -> None:
    path.unlink()
    make_link(path.parents[6] / "elsewhere-w5", path)


def _to_dir(path: Path) -> None:
    path.unlink()
    path.mkdir()


@pytest.mark.parametrize("effect, present", [(_tamper, True), (_grow, True), (_to_link, None), (_to_dir, None),
                                             (Path.unlink, False)])
def test_x5_verify_failure_keeps_the_file(exp, monkeypatch, tmp_path, root, effect, present):
    home = make_home(tmp_path, LINES)
    after_create(monkeypatch, effect)
    doc = exp(root, home, good(home))
    assert doc == written("EXPORT_VERIFY_FAILED", data_of(home), w(ALL_DIRS, True, True, False, present), 6)
    assert (doc["file"], doc["exit_code"]) == (None, 2)


def test_x5_identity_mismatch(exp, monkeypatch, tmp_path, root):
    home = make_home(tmp_path, LINES)
    real = os.fstat

    def other(fd):
        st = real(fd)
        return types.SimpleNamespace(st_dev=st.st_dev, st_ino=st.st_ino + 1, st_size=st.st_size)
    after_create(monkeypatch, lambda _path: monkeypatch.setattr(os, "fstat", other))
    doc = exp(root, home, good(home))
    assert doc == written("EXPORT_VERIFY_FAILED", data_of(home), w(ALL_DIRS, True, True, False, True), 6)
    assert (root / FILE_REL).read_bytes() == (BA + "\n").encode("ascii")


def test_x5_time_limit_after_the_write_is_no_success(exp, monkeypatch, tmp_path, root, clock):
    home = make_home(tmp_path, LINES)

    def expire(_path):
        clock.now = 1000.0
    after_create(monkeypatch, expire)
    doc = exp(root, home, good(home))
    assert doc == written("TIME_LIMIT_EXCEEDED", data_of(home), w(ALL_DIRS, True, True, False, True), 6)
    assert (doc["file"], doc["exit_code"]) == (None, 2)
    assert (root / FILE_REL).read_bytes() == (BA + "\n").encode("ascii")


# ---------------------------------------------------------------------------- X6: internal errors


def boom(*_args, **_kwargs):
    raise RuntimeError("LEAKTOKEN-INTERNAL")


class Explosive(str):
    """A sha256 value whose comparison fails (an E7 seam)."""

    def __eq__(self, other):
        raise RuntimeError("LEAKTOKEN-INTERNAL-VALUES")

    def __ne__(self, other):
        raise RuntimeError("LEAKTOKEN-INTERNAL-VALUES")

    __hash__ = str.__hash__


def _internal_case(monkeypatch, clock, case: str) -> None:
    real_check = collect.check_tree_path
    real_values = profiles.values
    real_git = collect.run_git
    if case == "e1":
        monkeypatch.setattr(cli, "confirmed_root", boom)
    elif case == "e2":
        monkeypatch.setattr(profiles, "check_kind", boom)
    elif case == "e3":
        monkeypatch.setattr(collect, "run_git", lambda root, sub, *a, **k: boom() if sub == "check-ignore"
                            else real_git(root, sub, *a, **k))
    elif case == "before_select":
        monkeypatch.setattr(transcript, "NontextPolicy", boom)
    elif case == "e5":
        monkeypatch.setattr(transcript, "select_text", boom)
    elif case == "rehash_raises":
        monkeypatch.setattr(transcript.Session, "rehash", boom)
    elif case == "rehash_returned":
        monkeypatch.setattr(transcript.Session, "rehash", lambda self, deadline: (None, "CHANGED"))
    elif case == "e7":
        def explosive(body):
            values = real_values(body)
            return {**values, "sha256": Explosive(values["sha256"])}
        monkeypatch.setattr(profiles, "values", explosive)
    elif case == "invariant":
        monkeypatch.setattr(profiles, "values", lambda body: {**real_values(body), "bytes": 0, "lf": 0})
    elif case == "e8":
        def arm():
            clock.boom = True
        after_rehash(monkeypatch, arm)
    elif case == "w1":
        on_mkdir(monkeypatch, ROOT_REL, before=boom)
    elif case == "w2":
        monkeypatch.setattr(collect, "check_tree_path", lambda root, rel, code, *, require_regular: boom()
                            if rel == FILE_REL and not require_regular
                            else real_check(root, rel, code, require_regular=require_regular))
    elif case == "w3":
        def arm_path(_path):
            clock.boom = True
        on_mkdir(monkeypatch, DIR_REL, after=arm_path)
    elif case == "w4":
        monkeypatch.setattr(diagnose, "atomic_create_new_bytes", boom)
    elif case == "w5":
        calls: list[int] = []

        def once(root, rel, code, *, require_regular):
            if rel == FILE_REL and require_regular and not calls:
                calls.append(1)
                boom()
            return real_check(root, rel, code, require_regular=require_regular)
        monkeypatch.setattr(collect, "check_tree_path", once)


INTERNAL_CASES = [
    ("e1", WO, chk(0, False), "none", None, None),
    ("e2", WO, chk(0, False), "none", None, None),
    ("e3", WO, chk(0), "none", None, None),
    ("before_select", WO2, chk(2), "open", None, None),
    ("e5", WO, chk(2), "open", None, None),
    ("invariant", WO, chk(2), "open", None, None),
    ("rehash_raises", WO, chk(3), "open", None, None),
    ("rehash_returned", WO, chk(3), "CHANGED", None, None),
    ("e7", WO, chk(4), "MATCHED", "observed", None),
    ("e8", WO, chk(5), "MATCHED", "observed", None),
    ("w1", WO, chk(5), "MATCHED", "observed", w([])),
    ("w2", WO, chk(5), "MATCHED", "observed", w(ALL_DIRS)),
    ("w3", WO, chk(5), "MATCHED", "observed", w(ALL_DIRS)),
    ("w4", WO, chk(5), "MATCHED", "observed", w(ALL_DIRS, True, None, None, False)),
    ("w5", WO, chk(6), "MATCHED", "observed", w(ALL_DIRS, True, True, False, True)),
]


@pytest.mark.parametrize("case, profile, checks, check, observed, write", INTERNAL_CASES)
def test_x6_internal_error_is_the_general_document(exp, monkeypatch, tmp_path, root, clock, case, profile, checks,
                                                   check, observed, write):
    lines = [NOISE, user([tr("toolu_N", [NONTEXT, at(ctext(BA))])])] if profile == WO2 else LINES
    selector = "tool_result:toolu_N:text:1" if profile == WO2 else SEL
    home = make_home(tmp_path, lines)
    data = data_of(home)
    _internal_case(monkeypatch, clock, case)
    doc = exp(root, home, good(home, selector, profile=profile))
    target = plain(data, selector) if check == "none" else opened(data, selector,
                                                                   None if check == "open" else check)
    assert doc == edoc(INTERNAL, target, checks, vals(BA), profile=profile,
                       observed=vals(BA) if observed else None, write=write)
    assert doc["checks"] is not None and doc["file"] is None  # N5.10a, never the minimal document
    if write is not None:
        assert made_dirs(root) == write["created_dirs"]
        assert (root / FILE_REL).exists() == bool(write["file_present"])


def test_x6_internal_error_text_never_leaves(capsysbinary, monkeypatch, tmp_path, root):
    home = make_home(tmp_path, LINES)
    monkeypatch.setattr(transcript, "select_text", boom)
    code = cli.main(good(home), root=root, home=home)
    out = capsysbinary.readouterr()
    assert code == 2 and out.err == b""
    _no_leak(out.out, tmp_path)
    assert b"RuntimeError" not in out.out


# -------------------------------------------------------------------- X6b: minimal internal documents


def test_x6b_exception_while_parsing_is_minimal(exp, monkeypatch, tmp_path):
    monkeypatch.setattr(diagnose, "parse_export", boom)
    assert exp(tmp_path / "unused", tmp_path / "unused", _arg(), unchanged=True) == minimal(None)


def test_x6b_document_check_failure_after_the_write_is_minimal(exp, monkeypatch, tmp_path, root):
    home = make_home(tmp_path, LINES)

    def refuse_written(doc):
        if doc["write"] is not None:
            raise ValueError("LEAKTOKEN-CHECK")
        REAL_CHECK(doc)
    monkeypatch.setattr(diagnose, "check_export_document", refuse_written)
    doc = exp(root, home, good(home), validate=False)
    assert doc == minimal({"created_dirs": None, "create_attempted": True, "final_created": True,
                           "tmp_leftover": False, "file_present": True})
    REAL_CHECK(doc)
    REAL_MINIMAL(doc)
    assert (root / FILE_REL).read_bytes() == (BA + "\n").encode("ascii")


def test_x6b_document_check_failure_before_the_path_check_is_minimal(exp, monkeypatch, tmp_path, root):
    home = make_home(tmp_path, LINES)
    monkeypatch.setattr(diagnose, "check_export_document", boom)
    doc = exp(root, home, good(home, profile=PREREG), unchanged=True, validate=False)
    assert doc == minimal(None)
    REAL_MINIMAL(doc)


def test_x6b_minimal_check_failure_is_the_unknown_constant(exp, monkeypatch, tmp_path, root):
    home = make_home(tmp_path, LINES)
    monkeypatch.setattr(diagnose, "check_export_document", boom)
    monkeypatch.setattr(diagnose, "check_minimal_internal_document", boom)
    doc = exp(root, home, good(home), validate=False)
    assert doc == diagnose.EXPORT_INTERNAL_UNKNOWN
    assert doc == minimal({key: None for key in WRITE_KEYS})


# ----------------------------------------------------------------------------- X7: document check


def base_success() -> dict[str, Any]:
    data = b"x\n"
    return success(data)


def base_values() -> dict[str, Any]:
    v = vals(BA)
    return edoc("BODY_VALUES_MISMATCH", opened(b"x\n", check="MATCHED"), chk(4), {**v, "lf": 2}, observed=v)


def base_rehash() -> dict[str, Any]:
    return edoc("SESSION_CHANGED", opened(b"x\n", check="CHANGED"), chk(3), vals(BA))


def base_path() -> dict[str, Any]:
    return edoc("EXPORT_PATH_INVALID", plain(b"x\n"), chk(0), vals(BA))


def base_written() -> dict[str, Any]:
    return written("EXPORT_FAILED", b"x\n", w([ROOT_REL]))


def _set(path: tuple[Any, ...], value: Any):
    def change(doc):
        node = doc
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = value
    return change


def _drop(key: str):
    def change(doc):
        del doc[key]
    return change


REFUSED = [
    (base_success, _set(("extra",), None)), (base_success, _drop("file")),
    (base_success, _set(("schema",), "moneylab.controlled_read.candidates/1")),
    (base_success, _set(("command",), "run")), (base_success, _set(("authority",), "ALL")),
    (base_success, _set(("approval",), "VERIFIED")), (base_success, _set(("boundary",), "INSTRUCTIONS")),
    (base_values, _set(("status",), "SUCCEEDED")), (base_values, _set(("status",), "STORE_FAILED")),
    (base_values, _set(("status",), "ATTEMPT_EXISTS")), (base_values, _set(("status",), "CANDIDATES_LISTED")),
    (base_values, _set(("status",), "PRECHECK_OK")), (base_values, _set(("status",), "DIAGNOSE_NO_VIOLATION")),
    (base_values, _set(("status",), "SESSION_LIMIT_EXCEEDED")),
    (base_values, _set(("error", "detail"), "other")), (base_values, _set(("exit_code",), 0)),
    (base_success, _set(("exit_code",), 2)), (base_success, _set(("exit_code",), False)),
    (base_values, _set(("exit_code",), True)), (base_success, _set(("error",), {"code": EXPORTED, "detail": "x"})),
    (base_values, _set(("error",), None)),
    (base_values, _set(("checks", "rehash"), F)), (base_values, _set(("checks", "write"), P)),
    (base_values, _set(("checks", "path"), NR)), (base_values, _set(("checks", "values"), "SKIPPED")),
    (base_values, _drop("checks")), (base_path, _set(("checks",), chk(0, False))),
    (base_path, _set(("status",), "BODY_VALUES_MISMATCH")), (base_path, _set(("error",), {
        "code": "BODY_VALUES_MISMATCH", "detail": TABLE["BODY_VALUES_MISMATCH"]})),
    (base_success, _set(("checks", "verify"), F)),
    (base_success, _set(("target", "prefix_check"), "CHANGED")),
    (base_success, _set(("target", "trailing_bytes_excluded"), 1)), (base_success, _set(("target", "line_count"), 0)),
    (base_success, _set(("target", "observed_size_at_open"), 1)),
    (base_success, _set(("target", "selector"), f"assistant:{UUID}")),
    (base_success, _set(("target", "expected_prefix_bytes"), True)),
    (base_path, _set(("target", "observed_size_at_open"), 2)), (base_path, _set(("target", "prefix_check"), "MATCHED")),
    (base_rehash, _set(("target", "prefix_check"), "TRUNCATED")), (base_rehash, _set(("target", "prefix_check"), None)),
    (base_rehash, _set(("observed",), vals(BA))),
    (base_values, _set(("observed", "lf"), 0)), (base_values, _set(("observed", "lf"), 100)),
    (base_values, _set(("observed", "bytes"), True)), (base_values, _set(("observed",), None)),
    (base_values, _set(("expected", "bytes"), 0)), (base_values, _set(("expected", "lf"), 1000)),
    (base_values, _set(("expected", "sha256"), "A" * 64)),
    (base_success, _set(("write",), None)), (base_path, _set(("write",), w([]))), (base_written, _set(("write",), None)),
    (base_written, lambda doc: doc["write"].pop("tmp_leftover")),
    (base_written, _set(("write", "created_dirs"), [TASK_REL, ROOT_REL])),
    (base_written, _set(("write", "created_dirs"), [ROOT_REL, ROOT_REL])),
    (base_written, _set(("write", "created_dirs"), ["data/processed/controlled_read"])),
    (base_written, _set(("write", "created_dirs"), [1])), (base_written, _set(("write", "created_dirs"), None)),
    (base_written, _set(("write", "create_attempted"), 1)), (base_written, _set(("write", "final_created"), True)),
    (base_written, _set(("write", "file_present"), 0)),
    (base_success, _set(("file",), None)), (base_values, _set(("file",), FILE_REL)),
    (base_success, _set(("file",), "body.txt")),
    (base_success, _set(("write", "created_dirs"), [ROOT_REL, TASK_REL])),
    (base_success, _set(("write", "file_present"), False)), (base_success, _set(("write", "file_present"), None)),
    (base_success, _set(("write", "tmp_leftover"), True)), (base_success, _set(("write", "final_created"), None)),
    (base_success, _set(("observed", "lf"), 2)), (base_success, _set(("observed", "sha256"), "0" * 64)),
    (base_success, _set(("profile", "version"), True)), (base_success, _set(("profile", "version"), 2)),
    (base_success, _set(("task_id",), "bad")), (base_success, _set(("attempt",), "1")),
]


@pytest.mark.parametrize("base, change", REFUSED)
def test_x7_document_check_refuses(base, change):
    doc = copy.deepcopy(base())
    REAL_CHECK(copy.deepcopy(doc))
    change(doc)
    with pytest.raises(ValueError):
        REAL_CHECK(doc)


@pytest.mark.parametrize("doc", [
    ARG_INVALID, minimal(None), minimal(w(None, True, None, None, True)),
    minimal({key: None for key in WRITE_KEYS}), *(edoc(INTERNAL, plain(b"x\n") if c[3] == "none"
                                                       else opened(b"x\n", check=None if c[3] == "open" else c[3]),
                                                       c[2], vals(BA), observed=vals(BA) if c[4] else None,
                                                       write=c[5]) for c in INTERNAL_CASES if c[1] == WO),
    base_values(), base_rehash(), base_path(), base_written(), base_success(),
])
def test_x7_document_check_accepts(doc):
    REAL_CHECK(copy.deepcopy(doc))


@pytest.mark.parametrize("change", [_set(("task_id",), TASK), _set(("write", "created_dirs"), []),
                                    _set(("status",), "EXPORT_FAILED"), _set(("write", "file_present"), 1),
                                    _set(("exit_code",), 0), _drop("write")])
def test_x7_minimal_check_refuses(change):
    doc = minimal(w(None, True, True, False, True))
    doc["write"]["created_dirs"] = None
    REAL_MINIMAL(copy.deepcopy(doc))
    change(doc)
    with pytest.raises(ValueError):
        REAL_MINIMAL(doc)


def test_x7_argument_invalid_passes_only_without_identifying_fields():
    REAL_CHECK(copy.deepcopy(ARG_INVALID))
    for key in ("task_id", "attempt", "profile", "target", "expected", "observed", "checks", "write", "file"):
        doc = copy.deepcopy(ARG_INVALID)
        doc[key] = "x"
        with pytest.raises(ValueError):
            REAL_CHECK(doc)


# ----------------------------------------------------------------------------- X8: no leak, any state


def test_x8_non_ascii_body_and_failures_leak_nothing(exp, monkeypatch, tmp_path, root):
    home = make_home(tmp_path, [NOISE, asst([at(ctext(NONASCII))])])
    assert exp(root, home, good(home, body=NONASCII, lf=1, b=99))["status"] == "BODY_VALUES_MISMATCH"
    doc = exp(root, home, good(home, body=NONASCII))
    assert doc["status"] == EXPORTED
    assert (root / FILE_REL).read_bytes() == (NONASCII + "\n").encode("utf-8")
    assert exp(root, home, good(home, body=NONASCII))["status"] == "EXPORT_EXISTS"


# ------------------------------------------------------------------------------- X9: no retry or delete


def test_x9_success_then_the_same_call_is_exists(exp, tmp_path, root):
    home = make_home(tmp_path, LINES)
    assert exp(root, home, good(home))["status"] == EXPORTED
    before = (root / FILE_REL).read_bytes()
    stat_before = os.stat(root / FILE_REL)
    doc = exp(root, home, good(home), unchanged=True)
    assert doc == edoc("EXPORT_EXISTS", plain(data_of(home)), chk(0), vals(BA))
    assert (root / FILE_REL).read_bytes() == before
    assert os.stat(root / FILE_REL).st_mtime_ns == stat_before.st_mtime_ns


def test_x9_failure_with_directories_then_the_same_call_is_exists(exp, monkeypatch, tmp_path, root, clock):
    home = make_home(tmp_path, LINES)
    with monkeypatch.context() as m:
        def expire(_path):
            clock.now = 1000.0
        on_mkdir(m, DIR_REL, after=expire)
        assert exp(root, home, good(home))["status"] == "TIME_LIMIT_EXCEEDED"
    clock.now = 0.0
    assert exp(root, home, good(home), unchanged=True)["status"] == "EXPORT_EXISTS"
    assert made_dirs(root) == ALL_DIRS and not (root / FILE_REL).exists()


def test_x9_left_file_bytes_do_not_change(exp, monkeypatch, tmp_path, root):
    home = make_home(tmp_path, LINES)
    with monkeypatch.context() as m:
        after_create(m, _tamper)
        assert exp(root, home, good(home))["status"] == "EXPORT_VERIFY_FAILED"
    left = (root / FILE_REL).read_bytes()
    assert exp(root, home, good(home), unchanged=True)["status"] == "EXPORT_EXISTS"
    assert (root / FILE_REL).read_bytes() == left


# --------------------------------------------------------------------------------------- X10: handles


def test_x10_success_closes_the_session_and_the_export_handle(exp, tmp_path, root):
    home = make_home(tmp_path, LINES)
    assert exp(root, home, good(home))["status"] == EXPORTED
    assert len(OPENED) == 2 and all(handle.closed for handle in OPENED)
    assert Path(OPENED[1].name).resolve() == (root / FILE_REL).resolve()


@pytest.mark.parametrize("case", ["e5", "rehash_raises", "e7", "w4", "w5"])
def test_x10_internal_errors_close_every_handle(exp, monkeypatch, tmp_path, root, clock, case):
    home = make_home(tmp_path, LINES)
    _internal_case(monkeypatch, clock, case)
    assert exp(root, home, good(home))["status"] == INTERNAL
    assert OPENED and all(handle.closed for handle in OPENED)


# ------------------------------------------------------------------------------------- X11: constants


def test_x11_constants():
    assert diagnose.EXPORT_OPTIONS == (
        "--task", "--project-key", "--session", "--selector", "--profile", "--expect-prefix-bytes",
        "--expect-prefix-sha256", "--expect-body-sha256", "--expect-body-bytes", "--expect-body-lf", "--attempt")
    assert diagnose.EXPORT_SCHEMA == SCHEMA
    assert diagnose.EXPORT_ROOT == ROOT_REL and diagnose.EXPORT_FILE_NAME == "body.txt"
    assert diagnose.export_file_rel(TASK, "001") == FILE_REL
    assert diagnose.EXPORT_KEYS == KEYS and diagnose.EXPORT_WRITE_KEYS == WRITE_KEYS
    assert diagnose.EXPORT_STAGES == STAGES
    assert set(diagnose.EXPORT_DETAILS) == {EXPORTED, "EXPORT_PATH_INVALID", "EXPORT_EXISTS", "BODY_VALUES_MISMATCH",
                                            "EXPORT_FAILED", "EXPORT_VERIFY_FAILED", INTERNAL}
    for other in (DETAILS, store.PRECHECK_DETAILS, diagnose.DIAGNOSE_DETAILS, diagnose.CANDIDATES_DETAILS):
        assert not set(diagnose.EXPORT_DETAILS) & set(other)
    assert diagnose.EXPORT_STATUS_DETAILS == TABLE and list(diagnose.EXPORT_STATUS_DETAILS) == list(TABLE)
    for code in TABLE:
        if code in DETAILS:
            assert TABLE[code] == DETAILS[code]
    assert diagnose.EXPORT_INTERNAL_UNKNOWN == minimal({key: None for key in WRITE_KEYS})
