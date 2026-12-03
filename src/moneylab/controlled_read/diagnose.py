"""AUTO-10-CONTROLLED-READ-DIAGNOSE (D1, D5-D8, ERRATA-001 E2): the first unsupported structure of a fixed
prefix.

`diagnose` reads exactly the approved prefix [0, N) of one session file, checks its SHA-256 and that it ends
with LF, runs the precheck scan checks in the same order and reports only where the first FORMAT_UNSUPPORTED
violation is: its line, check ID, applicability, fixed field path, expected type, actual JSON type and
block/item position. No string value, key name, uuid, tool_use_id or text is reported, no selector or values
are made and nothing is recorded. DIAGNOSE_NO_VIOLATION means only that the scan checks found nothing in the
fixed prefix: it is neither PRECHECK_OK nor a selector nor a run success."""

from __future__ import annotations

import hashlib
import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from moneylab.controlled_read import APPROVAL, AUTHORITY, BOUNDARY, DETAILS, ControlledReadError, transcript
from moneylab.controlled_read import selector as grammar
from moneylab.controlled_read import profiles
from moneylab.storage.atomic import CreateNewError, atomic_create_new_bytes
from moneylab.workstate import collect
from moneylab.workstate.collect import WorkstateError

DIAGNOSE_OPTIONS = ("--task", "--project-key", "--session", "--profile", "--expect-prefix-bytes",
                    "--expect-prefix-sha256")
DIAGNOSE_SCHEMA = "moneylab.controlled_read.diagnose/1"
DIAGNOSE_VIOLATION_FOUND = "DIAGNOSE_VIOLATION_FOUND"
DIAGNOSE_NO_VIOLATION = "DIAGNOSE_NO_VIOLATION"
# D8: diagnose-only codes. They never become a ControlledReadError and never overlap DETAILS.
DIAGNOSE_DETAILS: dict[str, str] = {
    DIAGNOSE_VIOLATION_FOUND: "the first unsupported structure in the fixed prefix is described in violation",
    DIAGNOSE_NO_VIOLATION: "no unsupported structure was found in the fixed prefix by the scan checks",
    "DIAGNOSE_PREFIX_MISMATCH": "the bytes at the expected prefix do not have the expected sha256",
    "DIAGNOSE_PREFIX_NOT_LINE_ALIGNED": "the expected prefix does not end with LF",
}
DIAGNOSE_KEYS = frozenset({"schema", "command", "status", "exit_code", "task_id", "target", "profile", "checks",
                           "violation", "error", "authority", "approval", "boundary"})
TARGET_KEYS = ("project_key", "session_id", "expected_prefix_bytes", "expected_prefix_sha256",
               "observed_size_at_open", "trailing_bytes_excluded", "line_count", "prefix_check")
VIOLATION_KEYS = frozenset({"check_id", "applicability", "field_path", "expected", "actual_json_type",
                            "block_index", "item_index", "line"})

PREFIX_LIMIT = 64 * 1024 * 1024  # D1: the largest N
PREFIX_BYTES = re.compile(r"[1-9][0-9]{0,7}", re.ASCII)
PREFIX_SHA256 = re.compile(r"[0-9a-f]{64}", re.ASCII)

GLOBAL = "GLOBAL"
SELECTOR_KIND_DEPENDENT = "SELECTOR_KIND_DEPENDENT"
SELECTED_ENTRY_ONLY = "SELECTED_ENTRY_ONLY"
# D4 and ERRATA-001 E2.1: the fixed applicability of each check ID (a report table, not a verdict).
APPLICABILITY: dict[str, str] = {
    "S1": GLOBAL, "S2": GLOBAL, "S3a": SELECTED_ENTRY_ONLY, "S3b": SELECTED_ENTRY_ONLY, "S3c": SELECTED_ENTRY_ONLY,
    "S4a": SELECTOR_KIND_DEPENDENT, "S4b": SELECTED_ENTRY_ONLY, "S4c": SELECTED_ENTRY_ONLY,
    "S4d": SELECTED_ENTRY_ONLY, "S4e": SELECTED_ENTRY_ONLY, "S4f": SELECTED_ENTRY_ONLY,  # AUTO-12 N6
}
# D5: the only (check_id, field_path, expected) triples that are ever printed.
FIELDS = frozenset({
    ("S1", "entry.uuid", "string"),
    ("S2", "user.content[]", "object"), ("S2", "user.content[].type", "string"),
    ("S3a", "assistant.message", "object"), ("S3a", "assistant.message.content", "array"),
    ("S3b", "assistant.content[]", "object"), ("S3b", "assistant.content[].type", "listed_block_type"),
    ("S3c", "assistant.content[].text", "string"),
    ("S4a", "tool_result.tool_use_id", "string"),
    ("S4b", "tool_result.is_error", "bool"),
    ("S4c", "tool_result.content", "string_or_array"),
    ("S4d", "tool_result.content[]", "object"), ("S4d", "tool_result.content[].type", "text_literal"),
    ("S4d", "tool_result.content[].text", "string"),
    ("S4e", "tool_result.content[]", "marker_free_nontext"),  # AUTO-12 N6: a whole marker in a non-text item
    ("S4f", "tool_result.content[]", "within_nontext_scan_limits"),  # AUTO-12 N6: a non-text scan limit
})
JSON_TYPES = frozenset({"missing", "null", "bool", "number", "string", "array", "object"})
UNLISTED_FIELDS = frozenset({"assistant.content[].type", "tool_result.content[].type"})  # string_unlisted
BLOCK_INDEX_CHECKS = frozenset({"S2", "S3b", "S3c", "S4a", "S4b", "S4c", "S4d", "S4e", "S4f"})
ITEM_INDEX_CHECKS = frozenset({"S4d", "S4e", "S4f"})
_NEVER = frozenset({"STORE_PATH_INVALID", "STORE_FAILED", "ATTEMPT_EXISTS"})


class DiagnoseError(Exception):
    """A diagnose-only defined failure (D3). Only DIAGNOSE_DETAILS codes; never used by run or precheck."""

    def __init__(self, code: str) -> None:
        if code not in DIAGNOSE_DETAILS:
            raise ValueError("undefined diagnose error code")
        super().__init__(code)
        self.code = code
        self.detail = DIAGNOSE_DETAILS[code]


@dataclass(frozen=True)
class DiagnoseArgs:
    task_id: str
    project_key: str
    session_id: str
    profile: str
    prefix_bytes: int
    prefix_sha256: str


def parse_diagnose(argv: list[str]) -> DiagnoseArgs:
    """D1: the fixed option order and the run value grammar, plus N and SHA."""
    task_id, project_key, session_id, profile, size, sha = grammar._values(argv, "diagnose", DIAGNOSE_OPTIONS)
    if not (grammar.valid_task_id(task_id) and grammar.valid_project_key(project_key)
            and grammar.valid_session(session_id) and grammar.valid_profile(profile)):
        raise ControlledReadError("ARGUMENT_INVALID")
    if PREFIX_BYTES.fullmatch(size) is None or not 1 <= int(size) <= PREFIX_LIMIT:
        raise ControlledReadError("ARGUMENT_INVALID")
    if PREFIX_SHA256.fullmatch(sha) is None:
        raise ControlledReadError("ARGUMENT_INVALID")
    return DiagnoseArgs(task_id, project_key, session_id, profile, int(size), sha)


def open_fixed_prefix(home: Path, project_key: str, session_id: str, size: int, sha: str,
                      target: dict[str, Any], deadline: transcript.Deadline) -> transcript.Session:
    """D6. Reads [0, size) only. The caller closes `Session.handle`; on any failure after the open the handle
    is closed here before the exception propagates."""
    rel = transcript.session_rel(project_key, session_id)
    try:
        before = collect.check_tree_path(home, rel, "SESSION_PATH_INVALID", require_regular=True)
    except WorkstateError:
        raise ControlledReadError("SESSION_PATH_INVALID") from None
    if before is None:
        raise ControlledReadError("SESSION_NOT_FOUND")
    try:
        handle = open(home / rel, "rb")  # noqa: SIM115 - closed by the caller or below
    except FileNotFoundError:
        raise ControlledReadError("SESSION_NOT_FOUND") from None
    except OSError:
        raise ControlledReadError("SESSION_PATH_INVALID") from None
    try:
        opened = transcript._fstat(handle.fileno())
        if (before.st_size, before.st_dev, before.st_ino) != (opened.st_size, opened.st_dev, opened.st_ino):
            raise ControlledReadError("SESSION_PATH_INVALID")
        observed = opened.st_size
        target["observed_size_at_open"] = observed
        if observed < size:
            raise ControlledReadError("SESSION_TRUNCATED")
        try:
            data = transcript._read_exactly(handle, size, deadline)
        except OSError:
            raise ControlledReadError("SESSION_UNREADABLE") from None
        if len(data) < size:
            raise ControlledReadError("SESSION_TRUNCATED")
        if hashlib.sha256(data).hexdigest() != sha:
            raise DiagnoseError("DIAGNOSE_PREFIX_MISMATCH")
        if data[-1:] != b"\n":
            raise DiagnoseError("DIAGNOSE_PREFIX_NOT_LINE_ALIGNED")
    except BaseException:
        handle.close()
        raise
    target.update(trailing_bytes_excluded=observed - size, line_count=data.count(b"\n"))
    return transcript.Session(handle, data, target)


def _count(value: object, low: int, high: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and low <= value <= high


def violation_object(exc: transcript.FormatViolation) -> dict[str, Any]:
    """D5 violation object of one FormatViolation (checked again by diagnose_document)."""
    return {"check_id": exc.check_id, "applicability": APPLICABILITY.get(exc.check_id), "field_path": exc.field_path,
            "expected": exc.expected, "actual_json_type": exc.actual_json_type, "block_index": exc.block_index,
            "item_index": exc.item_index, "line": exc.line}


def check_violation(violation: dict[str, Any]) -> None:
    """D5 and ERRATA-001 E2.2: every value must be on the fixed lists and in range; ValueError otherwise."""
    if set(violation) != VIOLATION_KEYS:
        raise ValueError("violation keys")
    check_id = violation["check_id"]
    if (check_id, violation["field_path"], violation["expected"]) not in FIELDS:
        raise ValueError("violation field")
    if violation["applicability"] != APPLICABILITY[check_id]:
        raise ValueError("violation applicability")
    actual = violation["actual_json_type"]
    if not (actual in JSON_TYPES or (actual == "string_unlisted" and violation["field_path"] in UNLISTED_FIELDS)):
        raise ValueError("violation actual type")
    limit = transcript.LINE_LIMIT
    if check_id in BLOCK_INDEX_CHECKS:
        if not _count(violation["block_index"], 1, limit):
            raise ValueError("violation block_index")
    elif violation["block_index"] is not None:
        raise ValueError("violation block_index")
    if check_id in ITEM_INDEX_CHECKS:
        if not _count(violation["item_index"], 1, limit):
            raise ValueError("violation item_index")
    elif violation["item_index"] is not None:
        raise ValueError("violation item_index")
    if not _count(violation["line"], 1, transcript.ENTRY_LIMIT):
        raise ValueError("violation line")


def diagnose_document(status: str, *, task_id: str | None = None, target: dict[str, Any] | None = None,
                      profile: dict[str, Any] | None = None, checks: dict[str, str] | None = None,
                      violation: dict[str, Any] | None = None) -> dict[str, Any]:
    """D7 diagnose/1. Nothing is written: this document only goes to stdout. `target`, `checks` and
    `violation` are copied so a later change of the caller's dicts cannot alter this document."""
    ok = status == DIAGNOSE_NO_VIOLATION
    found = status == DIAGNOSE_VIOLATION_FOUND
    if found != (violation is not None):
        raise ValueError("violation must be given exactly when one was found")
    if (ok or found) and (target is None or target["prefix_check"] != transcript.MATCHED):
        raise ValueError("a diagnosis needs a matched prefix")
    if status in DIAGNOSE_DETAILS:
        detail = DIAGNOSE_DETAILS[status]
    elif status in DETAILS and status not in _NEVER:
        detail = DETAILS[status]
    else:
        raise ValueError("not a diagnose status")
    if violation is not None:
        check_violation(violation)
    if target is not None and tuple(target) != TARGET_KEYS:
        raise ValueError("target keys")
    return {"schema": DIAGNOSE_SCHEMA, "command": "diagnose", "status": status, "exit_code": 0 if ok else 2,
            "task_id": task_id, "target": None if target is None else dict(target), "profile": profile,
            "checks": None if checks is None else dict(checks),
            "violation": None if violation is None else dict(violation),
            "error": None if ok else {"code": status, "detail": detail},
            "authority": AUTHORITY, "approval": APPROVAL, "boundary": BOUNDARY}


# ------------------------------------------------------- candidates/1 (AUTO-15-CONTROLLED-READ-CANDIDATES)
# N3-N6: list every candidate text string of the fixed prefix (at most CANDIDATE_LIMIT) with its position,
# whether its run selector can be written, the verdict of the existing run selection and extraction path,
# and the hash and lengths of its body. No text, context, marker line, key name, type name or unwritable
# identifier is printed, nothing is recorded and no candidate is chosen. A digest match only says that the
# text the run path selected has the candidate's content; it is not evidence of the same position, which
# rests on the selector being unique among the candidates and on _find accepting exactly one target.

CANDIDATES_OPTIONS = ("--task", "--project-key", "--session", "--profile", "--expect-prefix-bytes",
                      "--expect-prefix-sha256")
CANDIDATES_SCHEMA = "moneylab.controlled_read.candidates/1"
CANDIDATES_LISTED = "CANDIDATES_LISTED"
CANDIDATES_LIMIT_EXCEEDED = "CANDIDATES_LIMIT_EXCEEDED"
CANDIDATES_DETAILS: dict[str, str] = {
    CANDIDATES_LISTED: "every candidate of the fixed prefix is listed with its selection result",
    CANDIDATES_LIMIT_EXCEEDED: "the scan stopped because the fixed prefix holds more candidates than the candidate limit",
}
CANDIDATE_LIMIT = 8
CANDIDATES_KEYS = frozenset({"approval", "authority", "boundary", "candidate_count", "candidate_count_at_least",
                             "candidates", "checks", "command", "error", "exit_code", "profile", "schema", "status",
                             "target", "task_id"})
CANDIDATE_ITEM_KEYS = frozenset({"block_index", "index", "is_error", "kind", "line", "selected", "selector",
                                 "text_index", "values"})
# N4: the ControlledReadError codes of parse_selector, select_text and extract, by class.
CANDIDATE_LOCAL_CODES = frozenset({
    "ENTRY_NOT_FOUND", "ENTRY_DUPLICATE", "TOOL_RESULT_ERROR", "TEXT_BLOCK_NOT_FOUND", "ENCODING_INVALID",
    "TEXT_LIMIT_EXCEEDED", "BOM_PRESENT", "CR_PRESENT", "MARKER_MISSING", "MARKER_DUPLICATE",
    "MARKER_ORDER_INVALID", "BODY_EMPTY", "BODY_LIMIT_EXCEEDED"})
CANDIDATES_GLOBAL_CODES = frozenset({
    "TIME_LIMIT_EXCEEDED", "SESSION_CORRUPT", "LINE_LIMIT_EXCEEDED", "ENTRY_LIMIT_EXCEEDED", "FORMAT_UNSUPPORTED",
    "SELECTOR_KIND_MISMATCH", "TEXT_BLOCK_AMBIGUOUS"})
CANDIDATE_OK = "OK"
SELECTOR_UNREPRESENTABLE = "SELECTOR_UNREPRESENTABLE"
SELECTOR_DUPLICATE = "SELECTOR_DUPLICATE"
SELECTION_MISMATCH = "SELECTION_MISMATCH"
CANDIDATE_STATES = frozenset({CANDIDATE_OK, SELECTOR_UNREPRESENTABLE, SELECTOR_DUPLICATE,
                              SELECTION_MISMATCH}) | CANDIDATE_LOCAL_CODES
LIMIT_STOPPED = "LIMIT_STOPPED"
# N6: every status besides CANDIDATES_LISTED with its error detail. Any other status is refused.
CANDIDATES_ERROR_DETAILS: dict[str, str] = {
    CANDIDATES_LIMIT_EXCEEDED: CANDIDATES_DETAILS[CANDIDATES_LIMIT_EXCEEDED],
    "DIAGNOSE_PREFIX_MISMATCH": DIAGNOSE_DETAILS["DIAGNOSE_PREFIX_MISMATCH"],
    "DIAGNOSE_PREFIX_NOT_LINE_ALIGNED": DIAGNOSE_DETAILS["DIAGNOSE_PREFIX_NOT_LINE_ALIGNED"],
    **{code: DETAILS[code] for code in (
        "ARGUMENT_INVALID", "ENVIRONMENT_INVALID", "SESSION_NOT_FOUND", "SESSION_PATH_INVALID", "SESSION_TRUNCATED",
        "SESSION_UNREADABLE", "SESSION_CHANGED", "SESSION_CORRUPT", "LINE_LIMIT_EXCEEDED", "ENTRY_LIMIT_EXCEEDED",
        "TIME_LIMIT_EXCEEDED", "FORMAT_UNSUPPORTED", "SELECTOR_KIND_MISMATCH", "TEXT_BLOCK_AMBIGUOUS")},
}
_OPEN_CODES = frozenset({"SESSION_PATH_INVALID", "SESSION_NOT_FOUND", "SESSION_TRUNCATED", "SESSION_UNREADABLE",
                         "TIME_LIMIT_EXCEEDED", "DIAGNOSE_PREFIX_MISMATCH", "DIAGNOSE_PREFIX_NOT_LINE_ALIGNED"})
_SCAN_CODES = frozenset({"SESSION_CORRUPT", "LINE_LIMIT_EXCEEDED", "ENTRY_LIMIT_EXCEEDED", "TIME_LIMIT_EXCEEDED",
                         "FORMAT_UNSUPPORTED"})
_REHASH_CODES = frozenset({"TIME_LIMIT_EXCEEDED", "SESSION_UNREADABLE", "SESSION_TRUNCATED", "SESSION_CHANGED"})
_SELECTION_CODES = frozenset(CANDIDATES_ERROR_DETAILS) - {
    CANDIDATES_LIMIT_EXCEEDED, "ARGUMENT_INVALID", "DIAGNOSE_PREFIX_MISMATCH", "DIAGNOSE_PREFIX_NOT_LINE_ALIGNED"}
_CHECK_STATUSES = {"TRUNCATED": frozenset({"SESSION_TRUNCATED"}), "CHANGED": frozenset({"SESSION_CHANGED"}),
                   "INCOMPLETE": frozenset({"TIME_LIMIT_EXCEEDED", "SESSION_UNREADABLE"}),
                   "MATCHED": frozenset(CANDIDATES_ERROR_DETAILS) | {CANDIDATES_LISTED}}
_NR, _PASSED, _FAILED = "NOT_REACHED", "PASSED", "FAILED"
_TEXT_INDEX_LIMIT = 8388608
_VALUES_BYTES_LIMIT = 1048576
_CHECK_ROWS: dict[tuple[str, str, str], frozenset[str]] = {
    (_NR, _NR, _NR): frozenset({"ENVIRONMENT_INVALID"}),
    (_FAILED, _NR, _NR): _OPEN_CODES,
    (_PASSED, _FAILED, _NR): _SCAN_CODES | _REHASH_CODES,
    (_PASSED, LIMIT_STOPPED, _NR): frozenset({CANDIDATES_LIMIT_EXCEEDED}) | _REHASH_CODES,
    (_PASSED, _PASSED, _FAILED): _SELECTION_CODES | _REHASH_CODES,
    (_PASSED, _PASSED, _PASSED): frozenset({CANDIDATES_LISTED}) | _REHASH_CODES,
}


def parse_candidates(argv: list[str]) -> DiagnoseArgs:
    """N3 1: the fixed option order and the diagnose value grammar."""
    task_id, project_key, session_id, profile, size, sha = grammar._values(argv, "candidates", CANDIDATES_OPTIONS)
    if not (grammar.valid_task_id(task_id) and grammar.valid_project_key(project_key)
            and grammar.valid_session(session_id) and grammar.valid_profile(profile)):
        raise ControlledReadError("ARGUMENT_INVALID")
    if PREFIX_BYTES.fullmatch(size) is None or not 1 <= int(size) <= PREFIX_LIMIT:
        raise ControlledReadError("ARGUMENT_INVALID")
    if PREFIX_SHA256.fullmatch(sha) is None:
        raise ControlledReadError("ARGUMENT_INVALID")
    return DiagnoseArgs(task_id, project_key, session_id, profile, int(size), sha)


def _local_candidate_code(code: str) -> bool:
    """N4: True for a candidate-level code, False for a code that fails the whole selection. ARGUMENT_INVALID
    cannot come from a selector written by format_selector: it ends the call without a document."""
    if code == "ARGUMENT_INVALID":
        raise RuntimeError("candidate selection reached an impossible state")
    return code in CANDIDATE_LOCAL_CODES


def select_candidates(prefix: bytes, profile: profiles.Profile, found: list[transcript.Candidate],
                      positions: list[tuple[int, int | None, bytes]], deadline: transcript.Deadline,
                      nontext_kwargs: Any) -> tuple[list[dict[str, Any]] | None, str | None]:
    """N3 6 and N5: the items of every candidate in prefix order, or (None, code) when a code fails the whole
    selection (every state and value found so far is dropped). `nontext_kwargs()` gives the keyword arguments
    of one select_text call (a new policy object each time, or nothing)."""
    if len(found) != len(positions):
        raise RuntimeError("candidate positions do not match the candidates")
    written = [grammar.format_selector(c.kind, c.ident, c.text_index) for c in found]
    uses: dict[str, int] = {}
    for selector in written:
        if selector is not None:
            uses[selector] = uses.get(selector, 0) + 1
    items: list[dict[str, Any]] = []
    for index, (candidate, selector, position) in enumerate(zip(found, written, positions), start=1):
        line_no, block_index, digest = position
        values: dict[str, Any] | None = None
        if selector is None:
            state = SELECTOR_UNREPRESENTABLE
        elif uses[selector] > 1:
            state = SELECTOR_DUPLICATE  # the run path cannot tell these apart: select_text is not called
        else:
            try:
                parsed = grammar.parse_selector(selector)
                text = transcript.select_text(prefix, parsed, deadline, **nontext_kwargs())
            except ControlledReadError as exc:
                if not _local_candidate_code(exc.code):
                    return None, exc.code
                state = exc.code
            else:
                if hashlib.sha256(text.encode("utf-8", "surrogatepass")).digest() != digest:
                    state = SELECTION_MISMATCH
                else:
                    try:
                        body = profiles.extract(profile, text)
                    except ControlledReadError as exc:
                        if not _local_candidate_code(exc.code):
                            return None, exc.code
                        state = exc.code
                    else:
                        state = CANDIDATE_OK
                        values = profiles.values(body)
        items.append({"index": index, "line": line_no, "kind": candidate.kind, "block_index": block_index,
                      "text_index": candidate.text_index, "is_error": candidate.is_error, "selector": selector,
                      "selected": state, "values": values})
    return items, None


def _int_in(value: object, low: int, high: int) -> bool:
    return type(value) is int and low <= value <= high


def _check_target(target: object, checks: dict[str, Any], status: str) -> int | None:
    """N6 target rules; returns line_count (None before the prefix was fixed)."""
    if not isinstance(target, dict) or set(target) != set(TARGET_KEYS):
        raise ValueError("candidates target keys")
    if not (grammar.valid_project_key(target["project_key"]) and grammar.valid_session(target["session_id"])):
        raise ValueError("candidates target identity")
    size = target["expected_prefix_bytes"]
    if not _int_in(size, 1, PREFIX_LIMIT):
        raise ValueError("candidates expected prefix bytes")
    if not (isinstance(target["expected_prefix_sha256"], str)
            and PREFIX_SHA256.fullmatch(target["expected_prefix_sha256"]) is not None):
        raise ValueError("candidates expected prefix sha256")
    observed = target["observed_size_at_open"]
    if observed is not None and not _int_in(observed, 0, 2 ** 63):
        raise ValueError("candidates observed size")
    check = target["prefix_check"]
    if checks["prefix"] != _PASSED:
        if not (target["trailing_bytes_excluded"] is None and target["line_count"] is None and check is None):
            raise ValueError("candidates target before the prefix")
        if checks["prefix"] == _NR and observed is not None:
            raise ValueError("candidates observed size before the open")
        return None
    if (observed is None or not _int_in(target["trailing_bytes_excluded"], 0, 2 ** 63)
            or target["trailing_bytes_excluded"] != observed - size):
        raise ValueError("candidates trailing bytes")
    if not _int_in(target["line_count"], 1, size):
        raise ValueError("candidates line count")
    if check not in _CHECK_STATUSES or status not in _CHECK_STATUSES[check]:
        raise ValueError("candidates prefix check")
    if status in (CANDIDATES_LISTED, CANDIDATES_LIMIT_EXCEEDED) and check != "MATCHED":
        raise ValueError("candidates need a matched prefix")
    line_count: int = target["line_count"]
    return line_count


def _check_items(items: object, count: object, line_count: int | None, kinds: frozenset[str]) -> None:
    """N6 candidate items."""
    if not isinstance(items, list) or not _int_in(count, 0, CANDIDATE_LIMIT) or len(items) != count:
        raise ValueError("candidates count")
    if items and line_count is None:
        raise ValueError("candidates without a line count")
    uses: dict[str, int] = {}
    for item in items:
        if not isinstance(item, dict) or set(item) != CANDIDATE_ITEM_KEYS:
            raise ValueError("candidate item keys")
        if type(item["selector"]) is str:
            uses[item["selector"]] = uses.get(item["selector"], 0) + 1
    previous = 0
    for index, item in enumerate(items, start=1):
        kind, state, selector = item["kind"], item["selected"], item["selector"]
        if type(item["index"]) is not int or item["index"] != index:
            raise ValueError("candidate index")
        if line_count is None or not _int_in(item["line"], max(previous, 1), line_count):
            raise ValueError("candidate line")
        previous = item["line"]
        if kind not in (grammar.ASSISTANT, grammar.TOOL_RESULT) or kind not in kinds:
            raise ValueError("candidate kind")
        if kind == grammar.TOOL_RESULT:
            if not _int_in(item["block_index"], 1, _TEXT_INDEX_LIMIT):
                raise ValueError("candidate block index")
        elif item["block_index"] is not None:
            raise ValueError("candidate block index")
        if not _int_in(item["text_index"], 1, _TEXT_INDEX_LIMIT):
            raise ValueError("candidate text index")
        if type(item["is_error"]) is not bool or (kind == grammar.ASSISTANT and item["is_error"]):
            raise ValueError("candidate is_error")
        if not isinstance(state, str) or state not in CANDIDATE_STATES:
            raise ValueError("candidate selected")
        if state == SELECTOR_UNREPRESENTABLE:
            if selector is not None:
                raise ValueError("candidate selector")
        else:
            if type(selector) is not str or grammar.SELECTOR.fullmatch(selector) is None:
                raise ValueError("candidate selector")
            parsed = grammar.parse_selector(selector)
            if parsed.kind != kind or parsed.text_index != item["text_index"]:
                raise ValueError("candidate selector position")
            if (uses[selector] > 1) != (state == SELECTOR_DUPLICATE):
                raise ValueError("candidate selector uniqueness")
        values = item["values"]
        if state == CANDIDATE_OK:
            if not isinstance(values, dict) or set(values) != {"bytes", "lf", "sha256"}:
                raise ValueError("candidate values keys")
            if not (_int_in(values["bytes"], 1, _VALUES_BYTES_LIMIT)
                    and _int_in(values["lf"], 1, values["bytes"]) and isinstance(values["sha256"], str)
                    and PREFIX_SHA256.fullmatch(values["sha256"]) is not None):
                raise ValueError("candidate values")
        elif values is not None:
            raise ValueError("candidate values without OK")


def check_candidates_document(doc: dict[str, Any]) -> None:
    """N6: every rule of candidates/1; ValueError otherwise. Integers are `type(x) is int` (never bool)."""
    if not isinstance(doc, dict) or set(doc) != CANDIDATES_KEYS:
        raise ValueError("candidates keys")
    if (doc["schema"], doc["command"], doc["authority"], doc["approval"], doc["boundary"]) != (
            CANDIDATES_SCHEMA, "candidates", AUTHORITY, APPROVAL, BOUNDARY):
        raise ValueError("candidates fixed values")
    status = doc["status"]
    listed = status == CANDIDATES_LISTED
    if not isinstance(status, str) or not (listed or status in CANDIDATES_ERROR_DETAILS):
        raise ValueError("not a candidates status")
    if type(doc["exit_code"]) is not int or doc["exit_code"] != (0 if listed else 2):
        raise ValueError("candidates exit code")
    if doc["error"] != (None if listed else {"code": status, "detail": CANDIDATES_ERROR_DETAILS[status]}):
        raise ValueError("candidates error")
    limited = status == CANDIDATES_LIMIT_EXCEEDED
    if not listed and (doc["candidate_count"] is not None or doc["candidates"] is not None):
        raise ValueError("candidates outside CANDIDATES_LISTED")
    if doc["candidate_count_at_least"] != (CANDIDATE_LIMIT + 1 if limited else None) or (
            limited and type(doc["candidate_count_at_least"]) is not int):
        raise ValueError("candidates lower bound")
    if status == "ARGUMENT_INVALID":
        if any(doc[key] is not None for key in ("task_id", "target", "profile", "checks", "candidate_count",
                                               "candidate_count_at_least", "candidates")):
            raise ValueError("candidates ARGUMENT_INVALID carries no identifying field")
        return
    if not grammar.valid_task_id(doc["task_id"]):
        raise ValueError("candidates task_id")
    profile = doc["profile"]
    if not (isinstance(profile, dict) and set(profile) == {"id", "version"}
            and grammar.valid_profile(profile["id"]) and type(profile["version"]) is int
            and profile["version"] == profiles.PROFILES[profile["id"]].version):
        raise ValueError("candidates profile")
    checks = doc["checks"]
    if not isinstance(checks, dict) or set(checks) != {"prefix", "scan", "selected"}:
        raise ValueError("candidates checks keys")
    row = (checks["prefix"], checks["scan"], checks["selected"])
    if row not in _CHECK_ROWS or status not in _CHECK_ROWS[row]:
        raise ValueError("candidates checks")
    line_count = _check_target(doc["target"], checks, status)
    if listed:
        _check_items(doc["candidates"], doc["candidate_count"], line_count, profiles.PROFILES[profile["id"]].kinds)


def candidates_document(status: str, *, task_id: str | None = None, target: dict[str, Any] | None = None,
                        profile: dict[str, Any] | None = None, checks: dict[str, str] | None = None,
                        candidates: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """N6 candidates/1, checked before it is returned. Nothing is written: this document only goes to stdout.
    Every given dict and list is copied so a later change of the caller's objects cannot alter it."""
    listed = status == CANDIDATES_LISTED
    items = None if candidates is None else [
        {**item, "values": None if item.get("values") is None else dict(item["values"])} for item in candidates]
    detail = CANDIDATES_ERROR_DETAILS.get(status)
    doc = {"schema": CANDIDATES_SCHEMA, "command": "candidates", "status": status, "exit_code": 0 if listed else 2,
           "task_id": task_id, "target": None if target is None else dict(target),
           "profile": None if profile is None else dict(profile), "checks": None if checks is None else dict(checks),
           "candidate_count": len(items) if listed and items is not None else None,
           "candidate_count_at_least": CANDIDATE_LIMIT + 1 if status == CANDIDATES_LIMIT_EXCEEDED else None,
           "candidates": items if listed else None,
           "error": None if listed else {"code": status, "detail": detail},
           "authority": AUTHORITY, "approval": APPROVAL, "boundary": BOUNDARY}
    check_candidates_document(doc)
    return doc


# ------------------------------------------------------------- export/1 (AUTO-18-CONTROLLED-READ-EXPORT)
# N2-N6: fix the prefix [0, N), select and extract the body on the run path, re-hash the prefix, compare the
# body with the expected sha256, bytes and lf, and only then create one new ignored file body.txt under
# EXPORT_ROOT/<TASK_ID>/<NNN>/ and verify it. Nothing goes to the run records and nothing is deleted, restored
# or retried. EXPORTED is not the acceptance of an instruction, an approval, a canonical choice or a candidate
# choice. The path checks only detect a change at the moment they run (TOCTOU is not prevented).

EXPORT_OPTIONS = ("--task", "--project-key", "--session", "--selector", "--profile", "--expect-prefix-bytes",
                  "--expect-prefix-sha256", "--expect-body-sha256", "--expect-body-bytes", "--expect-body-lf",
                  "--attempt")
EXPORT_SCHEMA = "moneylab.controlled_read.export/1"
EXPORT_ROOT = "data/processed/controlled_read_export"
EXPORT_FILE_NAME = "body.txt"
EXPORTED = "EXPORTED"
EXPORT_PATH_INVALID = "EXPORT_PATH_INVALID"
EXPORT_EXISTS = "EXPORT_EXISTS"
BODY_VALUES_MISMATCH = "BODY_VALUES_MISMATCH"
EXPORT_FAILED = "EXPORT_FAILED"
EXPORT_VERIFY_FAILED = "EXPORT_VERIFY_FAILED"
EXPORT_INTERNAL_ERROR = "EXPORT_INTERNAL_ERROR"
# N5.4: export-only codes. They never become a ControlledReadError and never overlap the other detail tables.
EXPORT_DETAILS: dict[str, str] = {
    EXPORTED: "the verified body was created as a new export file",
    EXPORT_PATH_INVALID: "the export path is not ignored or has a link, a reparse point or a non-directory component",
    EXPORT_EXISTS: "the export attempt directory or output file already exists",
    BODY_VALUES_MISMATCH: "the extracted body does not have the expected sha256, bytes or lf",
    EXPORT_FAILED: "the export file or its directory could not be created",
    EXPORT_VERIFY_FAILED: "the created export file does not match the expected body",
    EXPORT_INTERNAL_ERROR: "the export ended with an undefined internal error",
}
_EXPORT_SHARED_CODES = (
    "ARGUMENT_INVALID", "ENVIRONMENT_INVALID", "SELECTOR_KIND_MISMATCH", "SESSION_NOT_FOUND", "SESSION_PATH_INVALID",
    "SESSION_TRUNCATED", "SESSION_UNREADABLE", "SESSION_CHANGED", "SESSION_CORRUPT", "LINE_LIMIT_EXCEEDED",
    "ENTRY_LIMIT_EXCEEDED", "TIME_LIMIT_EXCEEDED", "FORMAT_UNSUPPORTED", "ENTRY_NOT_FOUND", "ENTRY_DUPLICATE",
    "TOOL_RESULT_ERROR", "TEXT_BLOCK_NOT_FOUND", "TEXT_BLOCK_AMBIGUOUS", "ENCODING_INVALID", "TEXT_LIMIT_EXCEEDED",
    "BODY_LIMIT_EXCEEDED", "BOM_PRESENT", "CR_PRESENT", "MARKER_MISSING", "MARKER_DUPLICATE", "MARKER_ORDER_INVALID",
    "BODY_EMPTY")
# N5.4: every export status with its detail (EXPORTED has error null). Any other status is refused.
EXPORT_STATUS_DETAILS: dict[str, str] = {
    EXPORTED: EXPORT_DETAILS[EXPORTED],
    **{code: DETAILS[code] for code in _EXPORT_SHARED_CODES},
    "DIAGNOSE_PREFIX_MISMATCH": DIAGNOSE_DETAILS["DIAGNOSE_PREFIX_MISMATCH"],
    "DIAGNOSE_PREFIX_NOT_LINE_ALIGNED": DIAGNOSE_DETAILS["DIAGNOSE_PREFIX_NOT_LINE_ALIGNED"],
    **{code: EXPORT_DETAILS[code] for code in (EXPORT_PATH_INVALID, EXPORT_EXISTS, BODY_VALUES_MISMATCH,
                                               EXPORT_FAILED, EXPORT_VERIFY_FAILED, EXPORT_INTERNAL_ERROR)},
}
EXPORT_KEYS = frozenset({"approval", "attempt", "authority", "boundary", "checks", "command", "error", "exit_code",
                         "expected", "file", "observed", "profile", "schema", "status", "target", "task_id", "write"})
EXPORT_TARGET_KEYS = ("project_key", "session_id", "selector", "expected_prefix_bytes", "expected_prefix_sha256",
                      "observed_size_at_open", "trailing_bytes_excluded", "line_count", "prefix_check")
EXPORT_WRITE_KEYS = frozenset({"created_dirs", "create_attempted", "final_created", "tmp_leftover", "file_present"})
EXPORT_VALUE_KEYS = frozenset({"sha256", "bytes", "lf"})
EXPORT_STAGES = ("path", "prefix", "selected", "rehash", "values", "write", "verify")
BODY_COUNT = re.compile(r"[1-9][0-9]{0,6}", re.ASCII)
BODY_COUNT_LIMIT = 1048576
_EXPORT_SELECT_CODES = frozenset({
    "TIME_LIMIT_EXCEEDED", "SESSION_CORRUPT", "LINE_LIMIT_EXCEEDED", "ENTRY_LIMIT_EXCEEDED", "FORMAT_UNSUPPORTED",
    "ENTRY_NOT_FOUND", "ENTRY_DUPLICATE", "SELECTOR_KIND_MISMATCH", "TOOL_RESULT_ERROR", "TEXT_BLOCK_NOT_FOUND",
    "TEXT_BLOCK_AMBIGUOUS", "ENCODING_INVALID", "TEXT_LIMIT_EXCEEDED", "BODY_LIMIT_EXCEEDED", "BOM_PRESENT",
    "CR_PRESENT", "MARKER_MISSING", "MARKER_DUPLICATE", "MARKER_ORDER_INVALID", "BODY_EMPTY"})
# N5.8: the stage that FAILED (None: every stage NOT_REACHED) and the statuses it allows.
EXPORT_ROWS: dict[str | None, frozenset[str]] = {
    None: frozenset({"ENVIRONMENT_INVALID", "SELECTOR_KIND_MISMATCH", EXPORT_INTERNAL_ERROR}),
    "path": frozenset({EXPORT_PATH_INVALID, EXPORT_EXISTS, EXPORT_INTERNAL_ERROR}),
    "prefix": frozenset({"SESSION_PATH_INVALID", "SESSION_NOT_FOUND", "SESSION_TRUNCATED", "SESSION_UNREADABLE",
                         "TIME_LIMIT_EXCEEDED", "DIAGNOSE_PREFIX_MISMATCH", "DIAGNOSE_PREFIX_NOT_LINE_ALIGNED",
                         EXPORT_INTERNAL_ERROR}),
    "selected": _EXPORT_SELECT_CODES | {EXPORT_INTERNAL_ERROR},
    "rehash": frozenset({"TIME_LIMIT_EXCEEDED", "SESSION_UNREADABLE", "SESSION_TRUNCATED", "SESSION_CHANGED",
                         EXPORT_INTERNAL_ERROR}),
    "values": frozenset({BODY_VALUES_MISMATCH, EXPORT_INTERNAL_ERROR}),
    "write": frozenset({"TIME_LIMIT_EXCEEDED", EXPORT_PATH_INVALID, EXPORT_EXISTS, EXPORT_FAILED,
                        EXPORT_INTERNAL_ERROR}),
    "verify": frozenset({EXPORT_VERIFY_FAILED, "TIME_LIMIT_EXCEEDED", EXPORT_INTERNAL_ERROR}),
}
# N5.6: a defined re-hash failure and its prefix_check.
_EXPORT_REHASH_CHECKS = {"TRUNCATED": frozenset({"SESSION_TRUNCATED"}), "CHANGED": frozenset({"SESSION_CHANGED"}),
                         "INCOMPLETE": frozenset({"TIME_LIMIT_EXCEEDED", "SESSION_UNREADABLE"}),
                         "MATCHED": frozenset({"TIME_LIMIT_EXCEEDED"})}
_PREFIX_CHECK_VALUES = frozenset({"MATCHED", "TRUNCATED", "CHANGED", "INCOMPLETE"})
_SIZE_LIMIT = 2 ** 63
_EXPORT_FIXED = {"schema": EXPORT_SCHEMA, "command": "export", "authority": AUTHORITY, "approval": APPROVAL,
                 "boundary": BOUNDARY}
_EXPORT_INTERNAL_FIELDS = ("task_id", "attempt", "profile", "target", "expected", "observed", "checks", "file")
# N5.10c: the last internal error document, returned without any check.
EXPORT_INTERNAL_UNKNOWN: dict[str, Any] = {
    **_EXPORT_FIXED, "status": EXPORT_INTERNAL_ERROR, "exit_code": 2,
    "error": {"code": EXPORT_INTERNAL_ERROR, "detail": EXPORT_DETAILS[EXPORT_INTERNAL_ERROR]},
    **{key: None for key in _EXPORT_INTERNAL_FIELDS},
    "write": {"created_dirs": None, "create_attempted": None, "final_created": None, "tmp_leftover": None,
              "file_present": None},
}


def export_dir_rel(task_id: str, attempt: str) -> str:
    """N6: computed from grammar-checked TASK_ID and NNN only (neither holds '/', '\\' or '..')."""
    return f"{EXPORT_ROOT}/{task_id}/{attempt}"


def export_file_rel(task_id: str, attempt: str) -> str:
    return f"{export_dir_rel(task_id, attempt)}/{EXPORT_FILE_NAME}"


@dataclass(frozen=True)
class ExportArgs:
    task_id: str
    project_key: str
    session_id: str
    selector: str
    parsed: grammar.Selector
    profile: str
    prefix_bytes: int
    prefix_sha256: str
    body_sha256: str
    body_bytes: int
    body_lf: int
    attempt: str

    @property
    def dir_rel(self) -> str:
        return export_dir_rel(self.task_id, self.attempt)

    @property
    def file_rel(self) -> str:
        return export_file_rel(self.task_id, self.attempt)


def parse_export(argv: list[str]) -> ExportArgs:
    """N2: the fixed option order, the run value grammar with :text:<k> required, N, SHA, BSHA, B and L."""
    (task_id, project_key, session_id, selector, profile, size, sha, body_sha, body_bytes, body_lf,
     attempt) = grammar._values(argv, "export", EXPORT_OPTIONS)
    if not (grammar.valid_task_id(task_id) and grammar.valid_project_key(project_key)
            and grammar.valid_session(session_id) and grammar.valid_profile(profile)
            and grammar.valid_attempt(attempt)):
        raise ControlledReadError("ARGUMENT_INVALID")
    m = grammar.SELECTOR.fullmatch(selector)
    if m is None or m.group("k") is None:
        raise ControlledReadError("ARGUMENT_INVALID")
    parsed = grammar.parse_selector(selector)
    if PREFIX_BYTES.fullmatch(size) is None or not 1 <= int(size) <= PREFIX_LIMIT:
        raise ControlledReadError("ARGUMENT_INVALID")
    if PREFIX_SHA256.fullmatch(sha) is None or PREFIX_SHA256.fullmatch(body_sha) is None:
        raise ControlledReadError("ARGUMENT_INVALID")
    if BODY_COUNT.fullmatch(body_bytes) is None or not 1 <= int(body_bytes) <= BODY_COUNT_LIMIT:
        raise ControlledReadError("ARGUMENT_INVALID")
    if BODY_COUNT.fullmatch(body_lf) is None or not 1 <= int(body_lf) <= int(body_bytes):
        raise ControlledReadError("ARGUMENT_INVALID")
    return ExportArgs(task_id, project_key, session_id, selector, parsed, profile, int(size), sha, body_sha,
                      int(body_bytes), int(body_lf), attempt)


class ExportState:
    """N3: what one export call has established so far. The internal error documents (N4) are built from it;
    a side effect that cannot be confirmed is None, never False."""

    def __init__(self) -> None:
        self.args: ExportArgs | None = None
        self.root: Path | None = None
        self.checks: dict[str, str] = {stage: _NR for stage in EXPORT_STAGES}
        self.stage: str | None = None
        self.target: dict[str, Any] | None = None
        self.observed: dict[str, Any] | None = None
        self.write_started: bool = False
        self.created_dirs: list[str] = []
        self.create_attempted: bool | None = False
        self.final_created: bool | None = False
        self.tmp_leftover: bool | None = False


def _export_values_valid(values: object) -> bool:
    """N5.5: sha256 lowercase hex 64, bytes 1-1048576, lf 1-bytes (integers, never bool)."""
    return (isinstance(values, dict) and set(values) == EXPORT_VALUE_KEYS and isinstance(values["sha256"], str)
            and PREFIX_SHA256.fullmatch(values["sha256"]) is not None
            and _int_in(values["bytes"], 1, BODY_COUNT_LIMIT) and _int_in(values["lf"], 1, values["bytes"]))


def _export_path_status(root: Path, args: ExportArgs) -> str | None:
    """E3 and E9 (no write): FILE_REL must be ignored, DIR_REL must not exist and every existing component of
    it must be a directory that is not a link. A failed check is reported as it is, never followed again."""
    try:
        code, _out = collect.run_git(root, "check-ignore", ["-q", "--no-index", args.file_rel], ok_codes=(0, 1))
    except WorkstateError:
        return EXPORT_PATH_INVALID
    if code != 0:
        return EXPORT_PATH_INVALID
    try:
        existing = collect.check_tree_path(root, args.dir_rel, EXPORT_PATH_INVALID, require_regular=False)
    except WorkstateError:
        return EXPORT_PATH_INVALID
    if existing is not None:
        return EXPORT_EXISTS
    return None


def _export_file_matches(root: Path, args: ExportArgs) -> bool:
    """W5 in this order: lstat of every component (regular file), open read-only, fstat identity and size, then
    size, hash and LF count of the bytes read. This detects a change; it does not prevent one."""
    try:
        lst = collect.check_tree_path(root, args.file_rel, EXPORT_VERIFY_FAILED, require_regular=True)
    except WorkstateError:
        return False
    if lst is None:
        return False
    try:
        with open(root / args.file_rel, "rb") as handle:
            fst = os.fstat(handle.fileno())
            if (fst.st_dev, fst.st_ino) != (lst.st_dev, lst.st_ino) or fst.st_size != args.body_bytes:
                return False
            data = handle.read(args.body_bytes + 1)
    except OSError:
        return False
    return (len(data) == args.body_bytes and hashlib.sha256(data).hexdigest() == args.body_sha256
            and data.count(b"\n") == args.body_lf)


def _export_file_present(state: ExportState) -> bool | None:
    """N5.7: None for a link, a reparse point, a non-regular file, a non-directory parent or a check error."""
    if state.root is None or state.args is None:
        return None
    try:
        found = collect.check_tree_path(state.root, state.args.file_rel, EXPORT_VERIFY_FAILED, require_regular=True)
    except WorkstateError:
        return None
    return found is not None


def _bool_or_none(value: object) -> bool | None:
    return value if type(value) is bool else None


def _export_document(state: ExportState, status: str, checks: dict[str, str] | None = None) -> dict[str, Any]:
    """N5 export/1 from the state. Every dict is copied so a later change of the state cannot alter it."""
    ok = status == EXPORTED
    doc: dict[str, Any] = {**_EXPORT_FIXED, "status": status, "exit_code": 0 if ok else 2,
                           "error": None if ok else {"code": status, "detail": EXPORT_STATUS_DETAILS[status]}}
    args = state.args
    if args is None or state.target is None:
        if status != "ARGUMENT_INVALID":
            raise ValueError("only ARGUMENT_INVALID has no arguments")
        return {**doc, **{key: None for key in _EXPORT_INTERNAL_FIELDS}, "write": None}
    stages = dict(state.checks) if checks is None else dict(checks)
    write: dict[str, Any] | None = None
    if state.write_started is not False:
        write = {"created_dirs": list(state.created_dirs), "create_attempted": _bool_or_none(state.create_attempted),
                 "final_created": _bool_or_none(state.final_created),
                 "tmp_leftover": _bool_or_none(state.tmp_leftover), "file_present": _export_file_present(state)}
    observed = state.observed
    return {**doc, "task_id": args.task_id, "attempt": args.attempt,
            "profile": {"id": args.profile, "version": profiles.PROFILES[args.profile].version},
            "expected": {"sha256": args.body_sha256, "bytes": args.body_bytes, "lf": args.body_lf},
            "target": dict(state.target), "checks": stages,
            "observed": dict(observed) if stages["rehash"] == _PASSED and observed is not None else None,
            "write": write, "file": args.file_rel if ok else None}


def _export_minimal(state: ExportState) -> dict[str, Any]:
    """N4 steps 2 and 3: the N5.10b document, or EXPORT_INTERNAL_UNKNOWN when it cannot be made or checked."""
    try:
        write: dict[str, Any] | None = None
        if state.write_started is not False:
            try:
                present = _export_file_present(state)
            except Exception:
                present = None
            write = {"created_dirs": None, "create_attempted": _bool_or_none(state.create_attempted),
                     "final_created": _bool_or_none(state.final_created),
                     "tmp_leftover": _bool_or_none(state.tmp_leftover), "file_present": present}
        doc = {**_EXPORT_FIXED, "status": EXPORT_INTERNAL_ERROR, "exit_code": 2,
               "error": {"code": EXPORT_INTERNAL_ERROR, "detail": EXPORT_DETAILS[EXPORT_INTERNAL_ERROR]},
               **{key: None for key in _EXPORT_INTERNAL_FIELDS}, "write": write}
        check_minimal_internal_document(doc)
    except Exception:
        return EXPORT_INTERNAL_UNKNOWN
    return doc


def export_finish(state: ExportState, status: str) -> dict[str, Any]:
    """The document of EXPORTED or a defined failure. A document that fails its check falls back to N4 step 2."""
    try:
        doc = _export_document(state, status)
        check_export_document(doc)
    except Exception:
        return _export_minimal(state)
    return doc


def export_internal_document(state: ExportState) -> dict[str, Any]:
    """N4: an undefined exception. Step 1 is the N5.10a document (the current stage FAILED, every later stage
    NOT_REACHED); steps 2 and 3 follow when it cannot be made or checked. No exception text is used."""
    try:
        if state.args is None:
            raise ValueError("the arguments were not established")
        checks = dict(state.checks)
        if state.stage is not None:
            checks[state.stage] = _FAILED
        doc = _export_document(state, EXPORT_INTERNAL_ERROR, checks)
        check_export_document(doc)
    except Exception:
        return _export_minimal(state)
    return doc


def _export_pass(state: ExportState, following: str) -> None:
    """N3 stage boundary: the stage PASSED and the next one is current at once."""
    if state.stage is None:
        raise RuntimeError("no current export stage")
    state.checks[state.stage] = _PASSED
    state.stage = following


def _export_fail(state: ExportState, status: str) -> dict[str, Any]:
    if state.stage is None:
        raise RuntimeError("no current export stage")
    state.checks[state.stage] = _FAILED
    return export_finish(state, status)


def export_run(argv: list[str], state: ExportState, confirm_root: Callable[[], Path],
               confirm_home: Callable[[], Path]) -> dict[str, Any]:
    """N3 E0-W7. An undefined exception propagates to the caller, which turns it into N4 with `state`."""
    try:
        args = parse_export(argv)  # E0
    except ControlledReadError:  # N5.9: nothing is echoed
        return export_finish(state, "ARGUMENT_INVALID")
    state.target = {"project_key": args.project_key, "session_id": args.session_id, "selector": args.selector,
                    "expected_prefix_bytes": args.prefix_bytes, "expected_prefix_sha256": args.prefix_sha256,
                    "observed_size_at_open": None, "trailing_bytes_excluded": None, "line_count": None,
                    "prefix_check": None}
    state.args = args
    target = state.target
    try:  # E1
        root = confirm_root()
        home = confirm_home()
    except ControlledReadError:
        return export_finish(state, "ENVIRONMENT_INVALID")
    state.root = root
    profile = profiles.PROFILES[args.profile]
    try:  # E2
        profiles.check_kind(profile, args.parsed.kind)
    except ControlledReadError:
        return export_finish(state, "SELECTOR_KIND_MISMATCH")
    state.stage = "path"  # E3
    blocked = _export_path_status(root, args)
    if blocked is not None:
        return _export_fail(state, blocked)
    _export_pass(state, "prefix")
    deadline = transcript.Deadline()  # E4: one deadline for every later step, never extended
    try:
        session = open_fixed_prefix(home, args.project_key, args.session_id, args.prefix_bytes, args.prefix_sha256,
                                    target, deadline)
    except (ControlledReadError, DiagnoseError) as exc:
        return _export_fail(state, exc.code)
    _export_pass(state, "selected")
    try:
        nontext: dict[str, Any] = {}
        if profile.skip_marker_free_nontext:
            nontext = {"nontext": transcript.NontextPolicy(profile.begin, profile.end, deadline)}
        try:  # E5
            text = transcript.select_text(session.prefix, args.parsed, deadline, **nontext)
            body = profiles.extract(profile, text)
        except ControlledReadError as exc:
            if exc.code not in _EXPORT_SELECT_CODES:
                raise RuntimeError("the selection ended with a code outside the selected row") from None
            if exc.code == "TIME_LIMIT_EXCEEDED":  # no re-hash
                target["prefix_check"] = transcript.INCOMPLETE
            return _export_fail(state, exc.code)
        values = profiles.values(body)
        if not _export_values_valid(values):
            raise RuntimeError("the extracted body values break their invariant")
        state.observed = dict(values)  # kept in the state only; a document holds it after the re-hash passed
        _export_pass(state, "rehash")
        replaced, check = session.rehash(deadline)  # E6
        target["prefix_check"] = check
        if replaced is not None:
            return _export_fail(state, replaced)
        if check != transcript.MATCHED:
            raise RuntimeError("the re-hash returned no replacing status without a match")
    finally:
        session.handle.close()
    _export_pass(state, "values")
    if (values["sha256"], values["bytes"], values["lf"]) != (args.body_sha256, args.body_bytes, args.body_lf):
        return _export_fail(state, BODY_VALUES_MISMATCH)  # E7
    _export_pass(state, "write")
    if deadline.expired():  # E8
        return _export_fail(state, "TIME_LIMIT_EXCEEDED")
    blocked = _export_path_status(root, args)  # E9
    if blocked is not None:
        return _export_fail(state, blocked)
    state.write_started = True  # W1
    for rel in (EXPORT_ROOT, f"{EXPORT_ROOT}/{args.task_id}", args.dir_rel):
        try:
            found = collect.check_tree_path(root, rel, EXPORT_PATH_INVALID, require_regular=False)
        except WorkstateError:
            return _export_fail(state, EXPORT_PATH_INVALID)
        if found is None:
            try:
                Path(root / rel).mkdir()
            except FileExistsError:
                return _export_fail(state, EXPORT_EXISTS if rel == args.dir_rel else EXPORT_FAILED)
            except OSError:
                return _export_fail(state, EXPORT_FAILED)
            state.created_dirs.append(rel)
    try:  # W2a
        made = collect.check_tree_path(root, args.dir_rel, EXPORT_PATH_INVALID, require_regular=False)
    except WorkstateError:
        return _export_fail(state, EXPORT_PATH_INVALID)
    if made is None:
        return _export_fail(state, EXPORT_PATH_INVALID)
    try:  # W2b: DIR_REL is a non-last component here, so it must be a directory that is not a link
        present = collect.check_tree_path(root, args.file_rel, EXPORT_PATH_INVALID, require_regular=False)
    except WorkstateError:
        return _export_fail(state, EXPORT_PATH_INVALID)
    if present is not None:
        return _export_fail(state, EXPORT_EXISTS)
    if deadline.expired():  # W3
        return _export_fail(state, "TIME_LIMIT_EXCEEDED")
    state.create_attempted = True  # W4: until the call returns, the side effects are not known
    state.final_created = None
    state.tmp_leftover = None
    try:
        atomic_create_new_bytes(root / args.file_rel, body)
    except CreateNewError as exc:
        state.final_created = _bool_or_none(exc.final_created)
        state.tmp_leftover = exc.tmp_leftover is not None
        return _export_fail(state, EXPORT_FAILED)
    state.final_created = True
    state.tmp_leftover = False
    _export_pass(state, "verify")
    if not _export_file_matches(root, args):  # W5: the file stays
        return _export_fail(state, EXPORT_VERIFY_FAILED)
    if deadline.expired():  # W6: never a success
        return _export_fail(state, "TIME_LIMIT_EXCEEDED")
    state.checks["verify"] = _PASSED  # W7
    return export_finish(state, EXPORTED)


def check_minimal_internal_document(doc: dict[str, Any]) -> None:
    """N5.10b: keys, fixed values, status, exit_code, error, the null fields and the write object. It never calls
    check_export_document."""
    if not isinstance(doc, dict) or set(doc) != EXPORT_KEYS:
        raise ValueError("export keys")
    if any(doc[key] != value for key, value in _EXPORT_FIXED.items()):
        raise ValueError("export fixed values")
    if doc["status"] != EXPORT_INTERNAL_ERROR or type(doc["exit_code"]) is not int or doc["exit_code"] != 2:
        raise ValueError("minimal export status")
    if doc["error"] != {"code": EXPORT_INTERNAL_ERROR, "detail": EXPORT_DETAILS[EXPORT_INTERNAL_ERROR]}:
        raise ValueError("minimal export error")
    if any(doc[key] is not None for key in _EXPORT_INTERNAL_FIELDS):
        raise ValueError("minimal export carries no identifying field")
    write = doc["write"]
    if write is None:
        return
    if not isinstance(write, dict) or set(write) != EXPORT_WRITE_KEYS or write["created_dirs"] is not None:
        raise ValueError("minimal export write")
    if any(write[key] is not None and type(write[key]) is not bool for key in EXPORT_WRITE_KEYS - {"created_dirs"}):
        raise ValueError("minimal export write values")


def _check_export_checks(checks: object, status: str) -> dict[str, str]:
    """N5.7 and N5.8: PASSED* FAILED? NOT_REACHED*, and the FAILED stage allows the status."""
    if not isinstance(checks, dict) or set(checks) != set(EXPORT_STAGES):
        raise ValueError("export checks keys")
    row = [checks[stage] for stage in EXPORT_STAGES]
    if any(not isinstance(value, str) or value not in (_NR, _PASSED, _FAILED) for value in row):
        raise ValueError("export checks values")
    passed = 0
    while passed < len(row) and row[passed] == _PASSED:
        passed += 1
    failed = 1 if passed < len(row) and row[passed] == _FAILED else 0
    if any(value != _NR for value in row[passed + failed:]):
        raise ValueError("export checks order")
    if status == EXPORTED:
        if passed != len(row):
            raise ValueError("EXPORTED needs every stage PASSED")
        return checks
    if failed:
        stage: str | None = EXPORT_STAGES[passed]
    elif passed == 0:
        stage = None
    else:
        raise ValueError("a failure needs one FAILED stage or none reached")
    if status not in EXPORT_ROWS[stage]:
        raise ValueError("export stage and status")
    return checks


def _check_export_target(target: object, checks: dict[str, str], status: str) -> None:
    """N5.6."""
    if not isinstance(target, dict) or set(target) != set(EXPORT_TARGET_KEYS):
        raise ValueError("export target keys")
    if not (grammar.valid_project_key(target["project_key"]) and grammar.valid_session(target["session_id"])):
        raise ValueError("export target identity")
    selector = target["selector"]
    m = grammar.SELECTOR.fullmatch(selector) if isinstance(selector, str) else None
    if m is None or m.group("k") is None:
        raise ValueError("export target selector")
    size = target["expected_prefix_bytes"]
    if not _int_in(size, 1, PREFIX_LIMIT):
        raise ValueError("export expected prefix bytes")
    sha = target["expected_prefix_sha256"]
    if not (isinstance(sha, str) and PREFIX_SHA256.fullmatch(sha) is not None):
        raise ValueError("export expected prefix sha256")
    observed = target["observed_size_at_open"]
    if observed is not None and not _int_in(observed, 0, _SIZE_LIMIT):
        raise ValueError("export observed size")
    check = target["prefix_check"]
    if check is not None and not (isinstance(check, str) and check in _PREFIX_CHECK_VALUES):
        raise ValueError("export prefix check value")
    if checks["prefix"] != _PASSED:
        if checks["prefix"] == _NR and observed is not None:
            raise ValueError("export observed size before the open")
        if not (target["trailing_bytes_excluded"] is None and target["line_count"] is None and check is None):
            raise ValueError("export target before the prefix")
        return
    if observed is None or observed < size:
        raise ValueError("export observed size of a fixed prefix")
    trailing = target["trailing_bytes_excluded"]
    if not _int_in(trailing, 0, _SIZE_LIMIT) or trailing != observed - size:
        raise ValueError("export trailing bytes")
    if not _int_in(target["line_count"], 1, size):
        raise ValueError("export line count")
    if checks["rehash"] == _PASSED:
        if check != "MATCHED":
            raise ValueError("export prefix check after a passed re-hash")
    elif checks["rehash"] == _FAILED:
        if status == EXPORT_INTERNAL_ERROR:
            return
        if check is None or check not in _EXPORT_REHASH_CHECKS or status not in _EXPORT_REHASH_CHECKS[check]:
            raise ValueError("export prefix check of a failed re-hash")
    elif checks["selected"] == _FAILED:
        if status == "TIME_LIMIT_EXCEEDED":
            if check != "INCOMPLETE":
                raise ValueError("export prefix check of a selection time-out")
        elif check is not None:
            raise ValueError("export prefix check of a failed selection")
    else:
        raise ValueError("export prefix passed without a selection result")


def _check_export_write(write: object, checks: dict[str, str], status: str, task_id: str, dir_rel: str) -> None:
    """N5.7 write."""
    if write is None:
        if checks["write"] == _PASSED or (checks["write"] == _FAILED and status == EXPORT_FAILED):
            raise ValueError("export write must be an object")
        return
    if checks["write"] == _NR:
        raise ValueError("export write before the write stage")
    if not isinstance(write, dict) or set(write) != EXPORT_WRITE_KEYS:
        raise ValueError("export write keys")
    order = [EXPORT_ROOT, f"{EXPORT_ROOT}/{task_id}", dir_rel]
    dirs = write["created_dirs"]
    if not isinstance(dirs, list) or any(type(entry) is not str or entry not in order for entry in dirs):
        raise ValueError("export created dirs")
    places = [order.index(entry) for entry in dirs]
    if any(later <= earlier for earlier, later in zip(places, places[1:])):
        raise ValueError("export created dirs order")
    if any(write[key] is not None and type(write[key]) is not bool for key in EXPORT_WRITE_KEYS - {"created_dirs"}):
        raise ValueError("export write values")
    if write["create_attempted"] is False and not (write["final_created"] is False
                                                   and write["tmp_leftover"] is False):
        raise ValueError("export write before the create attempt")
    if checks["write"] == _PASSED and not (write["create_attempted"] is True and write["final_created"] is True
                                           and write["tmp_leftover"] is False):
        raise ValueError("export write of a created file")


def check_export_document(doc: dict[str, Any]) -> None:
    """N5: every rule of export/1; ValueError otherwise. Integers are `type(x) is int` (never bool). The N5.10b
    form is accepted as EXPORT_INTERNAL_ERROR."""
    if not isinstance(doc, dict) or set(doc) != EXPORT_KEYS:
        raise ValueError("export keys")
    if any(doc[key] != value for key, value in _EXPORT_FIXED.items()):
        raise ValueError("export fixed values")
    status = doc["status"]
    if not isinstance(status, str) or status not in EXPORT_STATUS_DETAILS:
        raise ValueError("not an export status")
    ok = status == EXPORTED
    if type(doc["exit_code"]) is not int or doc["exit_code"] != (0 if ok else 2):
        raise ValueError("export exit code")
    if doc["error"] != (None if ok else {"code": status, "detail": EXPORT_STATUS_DETAILS[status]}):
        raise ValueError("export error")
    if status == "ARGUMENT_INVALID":
        if any(doc[key] is not None for key in (*_EXPORT_INTERNAL_FIELDS, "write")):
            raise ValueError("export ARGUMENT_INVALID carries no identifying field")
        return
    if status == EXPORT_INTERNAL_ERROR and doc["checks"] is None:
        check_minimal_internal_document(doc)
        return
    task_id, attempt = doc["task_id"], doc["attempt"]
    if not (grammar.valid_task_id(task_id) and grammar.valid_attempt(attempt)):
        raise ValueError("export task_id or attempt")
    profile = doc["profile"]
    if not (isinstance(profile, dict) and set(profile) == {"id", "version"}
            and grammar.valid_profile(profile["id"]) and type(profile["version"]) is int
            and profile["version"] == profiles.PROFILES[profile["id"]].version):
        raise ValueError("export profile")
    if not _export_values_valid(doc["expected"]):
        raise ValueError("export expected")
    checks = _check_export_checks(doc["checks"], status)
    _check_export_target(doc["target"], checks, status)
    if checks["rehash"] == _PASSED:
        if not _export_values_valid(doc["observed"]):
            raise ValueError("export observed")
    elif doc["observed"] is not None:
        raise ValueError("export observed before a passed re-hash")
    dir_rel = export_dir_rel(task_id, attempt)
    write = doc["write"]
    _check_export_write(write, checks, status, task_id, dir_rel)
    if not ok:
        if doc["file"] is not None:
            raise ValueError("export file outside EXPORTED")
        return
    if doc["observed"] != doc["expected"]:
        raise ValueError("EXPORTED needs the expected values")
    if not (isinstance(write, dict) and write["file_present"] is True and dir_rel in write["created_dirs"]):
        raise ValueError("EXPORTED needs the created file and directory")
    if doc["file"] != export_file_rel(task_id, attempt):
        raise ValueError("EXPORTED file")
