"""ECON-FWD-M20: forward observation of daily long/cash M20 (and M120) on Upbit KRW-BTC over the 365 signal days
after the start approval (preregistration docs/research_econ_fwd_m20_preregistration.md, r2; Work Order
docs/tasks/ECON-FWD-M20-IMPL).

A separate study from ECON-SCREEN-V06-03: its constants are defined here, not imported from the 03 module. Evidence
level of a real run: FORWARD_DESCRIPTIVE / NOT_CONFIRMATORY. Fixture and synthetic runs are SYNTHETIC / NOT_EVIDENCE.

This module is provider-free and offline (no provider, research, subprocess or network import). Pull inspection,
bar export and the git calls live in providers/upbit/fwd_pulls.py and cli.py. Pieces:
  constants and dates   D1, D2 of the Work Order: F, L, the day and hour request ranges, deadline, windows
  start record          start.json built and re-checked (a missing or inconsistent record is a STOP)
  collection records    reservation, result, ruling and fixed records (create-new only) and the attempt,
                        interval and overall collection states (D3, D4)
  quality               Q1, Q2, Q3, Q4, Q6, Q7 on the fixed pulls and their bars (D8)
  EconFwdPermit         study-only admission of provenance "real" pulls and bars (D7); a consistency check,
                        not a security boundary and not an approval
  computation           per-combination prechecks, the engine run, post-checks, labels and metrics (D9-D13)

Nothing here can prove who ran a command, whether it was approved, or that a record is authentic: the records
compare operator input with files on disk.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path
from typing import Any

from moneylab.backtest.benchmarks import b2_returns, leg_cost_logs, market_log_returns
from moneylab.backtest.code_state import code_state_problems
from moneylab.backtest.cost_analysis import cost_analysis
from moneylab.backtest.data import AsOfView, BarSeries, DataIntegrityError, LookAheadError
from moneylab.backtest.econ_screen import (
    ScreenComputationError,
    _missing_runs,
    assert_finite,
    json_bytes,
    null_last_tick_bar_use,
    recovery_days,
)
from moneylab.backtest.execution import SCENARIOS as ENGINE_SCENARIOS
from moneylab.backtest.ledger import AccountingError
from moneylab.backtest.metrics import cost_totals, daily_log_returns
from moneylab.backtest.performance import MetricError, exposure, max_drawdown_log, mean, series_metrics, value
from moneylab.backtest.portfolio import RunConfig, evaluation_boundary, simulate
from moneylab.backtest.round_trips import RoundTripError, pair_round_trips, round_trip_report
from moneylab.backtest.settings import cost_model, load_cost_settings
from moneylab.backtest.strategy import RULES as ENGINE_RULES
from moneylab.backtest.strategy import decide
from moneylab.domain.bars import NOT_EVIDENCE, Bar
from moneylab.storage.atomic import CreateNewError, atomic_create_new_bytes

# --- D1 identifiers and constants ---------------------------------------------------------------------------

STUDY_ID = "ECON-FWD-M20"
SCHEMA = "moneylab.econ_fwd/1"
START_SCHEMA = "moneylab.econ_fwd.start/1"
ATTEMPT_SCHEMA = "moneylab.econ_fwd.attempt/1"
PREREGISTRATION_PATH = "docs/research_econ_fwd_m20_preregistration.md"
PREREGISTRATION_SHA256 = "383fe2e46bd16bd828dc8ca851763c360cb94c5f7b907089822fc1dd198b24b1"
EVIDENCE_REAL = "FORWARD_DESCRIPTIVE / NOT_CONFIRMATORY"
MODES = ("real", "fixture")
REAL_ROOT_NAME = "econ_fwd_m20"
FIXTURE_SUFFIX = "-fixture"
MARKET = "KRW-BTC"
RULES = ("M20", "M120")
PRIMARY = ("M20", "E0")
SCENARIOS = ("E0", "E1", "E2")
FEE_BPS = 25
FEE_BASIS = "inclusive"
CAPITAL_KRW = Decimal("10000000")
FILL_SUBSTITUTION = "prereg_6_3"
LOOKBACK_DAYS = 120
SIGNAL_DAYS = 365
LAST_OFFSET_DAYS = 364
DAY_RANGE_DAYS = 487
HOUR_RANGE_HOURS = 8784
Q2_MAX = Fraction(1, 200)
Q3_MAX = Fraction(1, 100)
Q4_DAY_RUN = 3
Q4_HOUR_RUN = 7
Q4_MAX_EVENTS = 3
Q7_MAX = Fraction(1, 200)
MAX_RESERVATIONS = 3
MAX_LIVE_CALLS = 3
DEADLINE_START_DAYS = 3
DEADLINE_END_DAYS = 10
FORBIDDEN_WINDOWS = {"midnight_minutes": 5, "hourly_minutes": 3}  # UTC (hour 0 and minute < 5) or (minute < 3)
CONFIRM_SECONDS = 120
RESERVATION_WINDOW_SECONDS = 900
IDENTITY_ABS_TOL = 1e-12
CANDLE_PAGE_COUNT = 200
MIN_MAX_PAGES = {"day": 3, "hour": 44}
RECOMMENDED_MAX_PAGES = {"day": 4, "hour": 45}

OTHER_STUDY_ROOT_NAME = "econ_screen_v06_03"  # the 03 study root; refused as an FWD root in both modes
DAY, HOUR = timedelta(days=1), timedelta(hours=1)
INTERVALS = ("day", "hour")
SUMS_FILE = "SHA256SUMS.txt"
START_FILE = "start.json"
FIXED_FILE = "fixed.json"
PASS, FAIL, NOT_EVALUATED = "PASS", "FAIL", "NOT_EVALUATED"
QUALITY_PASS, DATA_QUALITY_STOP, COLLECTION_STOP = "QUALITY_PASS", "DATA_QUALITY_STOP", "COLLECTION_STOP"
STOP_CALCULATION_ERROR, STOP_INTEGRITY_AFTER_RUN, COMPUTED = (
    "STOP_CALCULATION_ERROR", "STOP_INTEGRITY_AFTER_RUN", "COMPUTED")
NOT_COMPUTABLE, NO_POSITION = "NOT_COMPUTABLE", "NO_POSITION"
OBSERVED_NET_POSITIVE, OBSERVED_NET_NONPOSITIVE = "OBSERVED_NET_POSITIVE", "OBSERVED_NET_NONPOSITIVE"
RF_REASON = "rf_valuation_price_missing"
SIGNAL_REASON = "signal_not_computable"
F1_REASON = "hourly_series_ends_before_valuation_end"
LABELS_NOTE = "SYNTHETIC/NOT_EVIDENCE or FORWARD_DESCRIPTIVE; FEE_UNCONFIRMED; COSTS_ASSUMED"

# attempt and collection states (D4)
RESERVED, STALE_RESERVATION = "RESERVED", "STALE_RESERVATION"
CONFLICT_AFTER_RULING, EXECUTED, FAILED, FAILED_NO_DIR = "CONFLICT_AFTER_RULING", "EXECUTED", "FAILED", "FAILED_NO_DIR"
UNKNOWN, UNVERIFIED, VIOLATION, STALE = "UNKNOWN", "UNVERIFIED", "VIOLATION", "STALE"
RESULT_STATES = (CONFLICT_AFTER_RULING, EXECUTED, FAILED, FAILED_NO_DIR, UNKNOWN, UNVERIFIED, VIOLATION, STALE)
OBSERVED_STATES = (EXECUTED, FAILED, FAILED_NO_DIR, UNKNOWN, UNVERIFIED, VIOLATION, STALE)
UNRESOLVED_STATES = (UNKNOWN, UNVERIFIED, VIOLATION, STALE, STALE_RESERVATION)
RULING_TARGETS = (STALE_RESERVATION, UNKNOWN, UNVERIFIED, VIOLATION, STALE)
CONTINUE_TARGETS = (UNKNOWN, STALE, STALE_RESERVATION)
DISPOSITIONS = ("continue", "halt")
ACTUAL_CALLS = ("yes", "no", "unknown")
OUTCOMES = ("executed", "unknown")
FIXED, HALTED, STOP_USER_DECISION = "FIXED", "HALTED", "STOP_USER_DECISION"
RESERVATION_EXHAUSTED, COLLECTING, READY = "RESERVATION_EXHAUSTED", "COLLECTING", "READY"
CHECK_KEYS = ("record_complete", "record_consistent", "args_match", "created_after_reservation",
              "within_reservation_window", "created_before_deadline", "created_outside_forbidden", "confirmation_met")
FORBIDDEN_OUTPUT_TOKENS = ("b1", "B1", "flag", "SCREEN_FLAG")

_CONSTANT_NAMES = (
    "STUDY_ID", "SCHEMA", "START_SCHEMA", "ATTEMPT_SCHEMA", "PREREGISTRATION_PATH", "PREREGISTRATION_SHA256",
    "EVIDENCE_REAL", "NOT_EVIDENCE", "MODES", "REAL_ROOT_NAME", "FIXTURE_SUFFIX", "MARKET", "RULES", "PRIMARY",
    "SCENARIOS", "FEE_BPS", "FEE_BASIS", "CAPITAL_KRW", "FILL_SUBSTITUTION", "LOOKBACK_DAYS", "SIGNAL_DAYS",
    "LAST_OFFSET_DAYS", "DAY_RANGE_DAYS", "HOUR_RANGE_HOURS", "Q2_MAX", "Q3_MAX", "Q4_DAY_RUN", "Q4_HOUR_RUN",
    "Q4_MAX_EVENTS", "Q7_MAX", "MAX_RESERVATIONS", "MAX_LIVE_CALLS", "DEADLINE_START_DAYS", "DEADLINE_END_DAYS",
    "FORBIDDEN_WINDOWS", "CONFIRM_SECONDS", "RESERVATION_WINDOW_SECONDS", "IDENTITY_ABS_TOL", "CANDLE_PAGE_COUNT",
    "MIN_MAX_PAGES", "RECOMMENDED_MAX_PAGES",
)


def _serial(v: Any) -> Any:
    if isinstance(v, (Decimal, Fraction)):
        return str(v)
    if isinstance(v, tuple):
        return [_serial(x) for x in v]
    if isinstance(v, dict):
        return {k: _serial(x) for k, x in v.items()}
    return v


def constants() -> dict[str, Any]:
    """D1 CONSTANTS: Decimal and Fraction as str(), tuples as lists, NOT_EVIDENCE as its string value."""
    g = globals()
    return {name: _serial(g[name]) for name in _CONSTANT_NAMES}


def constants_sha256() -> str:
    return sha256_bytes(json_bytes(constants()))


class EconFwdError(ValueError):
    """The study refuses to go on (record, order of steps, inconsistent input)."""


class StartRecordError(EconFwdError):
    """start.json is missing, altered or inconsistent with its T_go (preregistration 3.1: STOP)."""


class CollectionError(EconFwdError):
    """A collection record is refused (reservation, result, ruling) or the records are inconsistent."""


class PermitError(EconFwdError):
    """A permit cannot be issued or does not admit the given input."""


class StopCalculation(EconFwdError):
    """A calculation error (preregistration 6 step 5, 11): STOP without labels."""

    def __init__(self, reason: str, where: str, combination: tuple[str, str] | None = None):
        super().__init__(f"{where}: {reason}")
        self.reason, self.where, self.combination = reason, where, combination


# --- small helpers ------------------------------------------------------------------------------------------

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def lf_sha256(data: bytes) -> str:
    return sha256_bytes(data.replace(b"\r\n", b"\n").replace(b"\r", b"\n"))


def is_hex(text: Any, n: int) -> bool:
    return isinstance(text, str) and len(text) == n and all(c in "0123456789abcdef" for c in text)


def iso_us(t: datetime) -> str:
    """D15 time format: YYYY-MM-DDTHH:MM:SS.ffffffZ (UTC)."""
    if not isinstance(t, datetime) or t.tzinfo is None:
        raise EconFwdError(f"a timezone-aware UTC time is needed, got {t!r}")
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def iso_date(t: datetime) -> str:
    return t.astimezone(UTC).strftime("%Y-%m-%d")


def parse_utc(text: Any) -> datetime | None:
    """A timezone-aware time from an ISO string, or None when absent or not interpretable."""
    if not isinstance(text, str) or not text:
        return None
    try:
        t = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if t.tzinfo is None:
        return None
    return t.astimezone(UTC)


def require_utc_input(t: datetime, name: str) -> datetime:
    if not isinstance(t, datetime) or t.tzinfo is None:
        raise EconFwdError(f"{name} must be a timezone-aware UTC time")
    return t.astimezone(UTC)


def in_forbidden_window(t: datetime) -> bool:
    t = t.astimezone(UTC)
    return (t.hour == 0 and t.minute < FORBIDDEN_WINDOWS["midnight_minutes"]) or \
        t.minute < FORBIDDEN_WINDOWS["hourly_minutes"]


def evidence_label(mode: str) -> str:
    return EVIDENCE_REAL if mode == "real" else NOT_EVIDENCE


def check_root_name(mode: str, root: Path) -> None:
    """Real: the root is named econ_fwd_m20; fixture: the name ends with -fixture. The 03 root is refused."""
    name = Path(root).name
    if name == OTHER_STUDY_ROOT_NAME or name.removesuffix(FIXTURE_SUFFIX) == OTHER_STUDY_ROOT_NAME:
        raise EconFwdError(f"{name} is the ECON-SCREEN-V06-03 root, not an {STUDY_ID} root")
    if mode == "real":
        if name != REAL_ROOT_NAME:
            raise EconFwdError(f"real study root must be named {REAL_ROOT_NAME}, not {name}")
    elif mode == "fixture":
        if not name.endswith(FIXTURE_SUFFIX):
            raise EconFwdError(f"fixture study root must end with {FIXTURE_SUFFIX!r}, not {name}")
    else:
        raise EconFwdError(f"mode must be one of {MODES}")


# --- D2 dates and ranges ------------------------------------------------------------------------------------

@dataclass(frozen=True)
class StudyDates:
    t_go: datetime
    f: datetime
    l: datetime  # noqa: E741 - the preregistration's name

    @property
    def g_end(self) -> datetime:
        return self.l + 3 * DAY

    @property
    def day_range(self) -> tuple[datetime, datetime]:
        return self.f - LOOKBACK_DAYS * DAY, self.g_end

    @property
    def hour_range(self) -> tuple[datetime, datetime]:
        return self.f + DAY, self.g_end

    def range_for(self, interval: str) -> tuple[datetime, datetime]:
        if interval == "day":
            return self.day_range
        if interval == "hour":
            return self.hour_range
        raise EconFwdError(f"unknown interval {interval!r}")

    @property
    def deadline(self) -> tuple[datetime, datetime]:
        return self.l + DEADLINE_START_DAYS * DAY, self.l + DEADLINE_END_DAYS * DAY

    @property
    def required_utc(self) -> datetime:
        """The last needed candles end at L+3 00:00; they are confirmed CONFIRM_SECONDS later."""
        return self.g_end + timedelta(seconds=CONFIRM_SECONDS)

    def signal_days(self) -> list[datetime]:
        return [self.f + i * DAY for i in range(SIGNAL_DAYS)]


def study_dates(t_go: datetime) -> StudyDates:
    """F = the first UTC day that starts after T_go (a T_go of exactly 00:00:00 UTC still gives the next day)."""
    t = require_utc_input(t_go, "T_go")
    f = t.replace(hour=0, minute=0, second=0, microsecond=0) + DAY
    return StudyDates(t, f, f + LAST_OFFSET_DAYS * DAY)


def within_deadline(t: datetime, dates: StudyDates) -> bool:
    lo, hi = dates.deadline
    return lo <= t < hi


# --- start record (D2, D15) ---------------------------------------------------------------------------------

START_KEYS = ("schema", "kind", "study_id", "mode", "t_go", "f", "l", "day_range", "hour_range", "market",
              "approved_commit", "approved_tree", "code_state", "prereg", "constants_sha256", "created_utc")


def build_start(mode: str, t_go: datetime, approved_commit: str, approved_tree: str, code_state: dict[str, Any],
                prereg_blob_sha256: str, created_utc: datetime) -> dict[str, Any]:
    if mode not in MODES:
        raise EconFwdError(f"mode must be one of {MODES}")
    if not is_hex(approved_commit, 40) or not is_hex(approved_tree, 40):
        raise EconFwdError("approved commit and tree must be 40 lowercase hex characters")
    if not is_hex(prereg_blob_sha256, 64):
        raise EconFwdError("the preregistration blob SHA-256 is not known")
    d = study_dates(t_go)
    return {"schema": START_SCHEMA, "kind": "start", "study_id": STUDY_ID, "mode": mode, "t_go": iso_us(d.t_go),
            "f": iso_date(d.f), "l": iso_date(d.l),
            "day_range": {"start": iso_us(d.day_range[0]), "end": iso_us(d.day_range[1])},
            "hour_range": {"start": iso_us(d.hour_range[0]), "end": iso_us(d.hour_range[1])},
            "market": MARKET, "approved_commit": approved_commit, "approved_tree": approved_tree,
            "code_state": code_state,
            "prereg": {"path": PREREGISTRATION_PATH, "sha256": PREREGISTRATION_SHA256,
                       "blob_sha256": prereg_blob_sha256},
            "constants_sha256": constants_sha256(), "created_utc": iso_us(require_utc_input(created_utc, "now"))}


def check_start(doc: Any, mode: str) -> StudyDates:
    """Re-derive F, L and both ranges from t_go and compare them with the record (STOP on any difference)."""
    if not isinstance(doc, dict):
        raise StartRecordError("start record is not a JSON object")
    missing = [k for k in START_KEYS if k not in doc]
    if missing:
        raise StartRecordError(f"start record lacks {missing}")
    if (doc["schema"], doc["kind"], doc["study_id"]) != (START_SCHEMA, "start", STUDY_ID):
        raise StartRecordError("start record is not an ECON-FWD-M20 start record")
    if doc["mode"] != mode:
        raise StartRecordError(f"start record mode {doc['mode']!r} differs from {mode!r}")
    t_go = parse_utc(doc["t_go"])
    if t_go is None:
        raise StartRecordError("start record t_go cannot be read")
    d = study_dates(t_go)
    expected = {"t_go": iso_us(d.t_go), "f": iso_date(d.f), "l": iso_date(d.l),
                "day_range": {"start": iso_us(d.day_range[0]), "end": iso_us(d.day_range[1])},
                "hour_range": {"start": iso_us(d.hour_range[0]), "end": iso_us(d.hour_range[1])},
                "market": MARKET}
    for k, v in expected.items():
        if doc[k] != v:
            raise StartRecordError(f"start record {k} {doc[k]!r} differs from the value derived from t_go ({v!r})")
    prereg = doc["prereg"]
    if not isinstance(prereg, dict) or prereg.get("path") != PREREGISTRATION_PATH or \
            prereg.get("sha256") != PREREGISTRATION_SHA256:
        raise StartRecordError("start record preregistration identity differs from this study")
    if not is_hex(doc["approved_commit"], 40) or not is_hex(doc["approved_tree"], 40):
        raise StartRecordError("start record approved commit or tree is malformed")
    return d


def load_start(path: Path, mode: str) -> tuple[dict[str, Any], str, StudyDates]:
    path = Path(path)
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise StartRecordError(f"start record {path} cannot be read: {exc}") from exc
    try:
        doc = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise StartRecordError(f"start record {path} is not JSON: {exc}") from exc
    return doc, sha256_bytes(raw), check_start(doc, mode)


def create_record(path: Path, doc: dict[str, Any]) -> str:
    """Create-new (never overwrite). Returns the SHA-256 of the bytes written."""
    data = json_bytes(doc)
    try:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        atomic_create_new_bytes(Path(path), data)
    except CreateNewError as exc:
        raise CollectionError(f"{path} could not be created (it may exist already): {exc.cause}") from exc
    return sha256_bytes(data)


# --- collection records (D3, D4) ----------------------------------------------------------------------------

_ATTEMPT_FILE = re.compile(r"^attempt-(\d+)\.(reserve|result|ruling)\.json$")


def collection_dir(root: Path, interval: str) -> Path:
    if interval not in INTERVALS:
        raise CollectionError(f"interval must be one of {INTERVALS}")
    return Path(root) / "collection" / interval


def attempt_path(root: Path, interval: str, n: int, kind: str) -> Path:
    return collection_dir(root, interval) / f"attempt-{n}.{kind}.json"


@dataclass
class Record:
    doc: dict[str, Any]
    sha256: str
    path: Path


@dataclass
class IntervalRecords:
    interval: str
    reserves: dict[int, Record] = field(default_factory=dict)
    results: dict[int, Record] = field(default_factory=dict)
    rulings: dict[int, Record] = field(default_factory=dict)
    fixed: Record | None = None


def _read_record(path: Path) -> Record:
    try:
        raw = path.read_bytes()
        doc = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise CollectionError(f"collection record {path} cannot be read: {exc}") from exc
    if not isinstance(doc, dict):
        raise CollectionError(f"collection record {path} is not a JSON object")
    return Record(doc, sha256_bytes(raw), path)


def load_records(root: Path) -> dict[str, IntervalRecords]:
    out = {}
    for iv in INTERVALS:
        rec = IntervalRecords(iv)
        d = collection_dir(root, iv)
        if d.is_dir():
            for p in sorted(d.iterdir()):
                m = _ATTEMPT_FILE.match(p.name)
                if m:
                    n, kind = int(m.group(1)), m.group(2)
                    getattr(rec, {"reserve": "reserves", "result": "results", "ruling": "rulings"}[kind])[n] = \
                        _read_record(p)
                elif p.name == FIXED_FILE:
                    rec.fixed = _read_record(p)
        out[iv] = rec
    return out


def classify_no_pull(outcome: str, exit_code: int) -> str:
    if outcome == "unknown" or (outcome == "executed" and exit_code == 0):
        return UNKNOWN
    return FAILED_NO_DIR


def pull_checks_and_state(pull: dict[str, Any], reserve: dict[str, Any], dates: StudyDates) -> tuple[
        str, dict[str, bool | None], list[str]]:
    """D4 states 3-7 for a result with a pull directory: (observed_state, checks, reasons)."""
    reasons: list[str] = []
    created = parse_utc(pull.get("created_utc"))
    reserved = parse_utc(reserve.get("reserved_utc"))
    status = pull.get("status")
    req_start, req_end = parse_utc(pull.get("requested_start")), parse_utc(pull.get("requested_end"))
    max_pages = pull.get("settings_max_pages")
    needed = {"created_utc": created, "market": pull.get("market"), "interval": pull.get("interval"),
              "requested_start": req_start, "requested_end": req_end, "settings.max_pages": max_pages,
              "status": status}
    absent = [k for k, v in needed.items() if v is None]
    record_complete = not absent
    if absent:
        reasons.append(f"pull.json values missing or not interpretable: {absent}")
    conf = pull.get("confirmation") or {}
    ref = parse_utc(conf.get("page0_reference_utc"))
    received0 = parse_utc(conf.get("page0_received_utc"))
    consistent = True
    page_count = pull.get("settings_page_count")
    if not (isinstance(page_count, int) and not isinstance(page_count, bool) and 1 <= page_count <= CANDLE_PAGE_COUNT):
        consistent = False
        reasons.append("settings.page_count is not an integer 1..200")
    received = pull.get("pages_received")
    if not (isinstance(received, int) and not isinstance(received, bool)):
        consistent = False
        reasons.append("received page count is not an integer")
    elif isinstance(max_pages, int) and not 0 <= received <= max_pages:
        consistent = False
        reasons.append("received page count is outside 0..settings.max_pages")
    if len({received, pull.get("page_files"), pull.get("page_meta_files")}) != 1:
        consistent = False
        reasons.append("pull.json pages, page body files and page meta files differ in number")
    if status is not None and status not in ("complete", "failed"):
        consistent = False
        reasons.append(f"pull status {status!r} is neither complete nor failed")
    if created is not None and received0 is not None and created > received0:
        consistent = False
        reasons.append("created_utc is after the first page receive time")
    if status == "complete" and ref is None:
        consistent = False
        reasons.append("complete pull without a readable first page reference time")
    lo, hi = dates.range_for(reserve.get("interval", ""))
    checks: dict[str, bool | None] = {k: None for k in CHECK_KEYS}
    checks["record_complete"] = record_complete
    checks["record_consistent"] = consistent
    if record_complete:
        checks["args_match"] = (pull.get("market") == MARKET and pull.get("interval") == reserve.get("interval")
                                and req_start == lo and req_end == hi
                                and max_pages == (reserve.get("expected_args") or {}).get("max_pages"))
    if created is not None:
        checks["created_before_deadline"] = within_deadline(created, dates)
        checks["created_outside_forbidden"] = not in_forbidden_window(created)
        if reserved is not None:
            checks["created_after_reservation"] = created >= reserved
            checks["within_reservation_window"] = (created - reserved) <= timedelta(seconds=RESERVATION_WINDOW_SECONDS)
    if status == "complete" and ref is not None:
        checks["confirmation_met"] = ref >= dates.required_utc
    if not (record_complete and consistent):
        return UNVERIFIED, checks, reasons
    violations = [k for k in ("args_match", "created_after_reservation", "created_before_deadline",
                              "created_outside_forbidden", "confirmation_met") if checks[k] is False]
    if violations:
        return VIOLATION, checks, reasons + [f"violated: {violations}"]
    if checks["within_reservation_window"] is False:
        return STALE, checks, reasons + ["created more than 900 s after the reservation"]
    if status == "complete" and (pull.get("verify") or {}).get("ok") is True:
        return EXECUTED, checks, reasons
    return FAILED, checks, reasons + ["pull failed or did not verify"]


def attempt_rows(rec: IntervalRecords, now: datetime) -> list[dict[str, Any]]:
    """One row per reservation: state, observed_state, ruling, call class (D4)."""
    rows = []
    for n in sorted(rec.reserves):
        reserve = rec.reserves[n].doc
        result = rec.results.get(n)
        ruling = rec.rulings.get(n)
        if result is not None:
            state = result.doc.get("state")
            observed = result.doc.get("observed_state")
            has_pull = result.doc.get("pull") is not None
        else:
            reserved = parse_utc(reserve.get("reserved_utc"))
            fresh = reserved is not None and now - reserved <= timedelta(seconds=RESERVATION_WINDOW_SECONDS)
            state = observed = RESERVED if fresh else STALE_RESERVATION
            has_pull = False
        ruling_doc = ruling.doc if ruling is not None else None
        actual = ruling_doc.get("actual_call") if ruling_doc else None
        if has_pull or observed == FAILED_NO_DIR or actual == "yes":
            call = "called"
        elif actual == "no":
            call = "not_called"
        else:
            call = "undetermined"
        rows.append({"attempt_no": n, "state": state, "observed_state": observed, "ruled": ruling is not None,
                     "disposition": ruling_doc.get("disposition") if ruling_doc else None, "call_class": call,
                     "unresolved": state in UNRESOLVED_STATES and ruling is None,
                     "conflict": state == CONFLICT_AFTER_RULING})
    return rows


def interval_status(rec: IntervalRecords, dates: StudyDates, now: datetime, mismatch_dirs: int = 0) -> dict[str, Any]:
    rows = attempt_rows(rec, now)
    calls_min = sum(1 for r in rows if r["call_class"] == "called")
    calls_max = calls_min + sum(1 for r in rows if r["call_class"] == "undetermined")
    conflicts = [r["attempt_no"] for r in rows if r["conflict"]]
    reserved = any(r["state"] == RESERVED for r in rows)
    cap_observed = len(rec.reserves) > MAX_RESERVATIONS or calls_min + mismatch_dirs > MAX_LIVE_CALLS
    deadline_end = dates.deadline[1]
    if conflicts:
        status = STOP_USER_DECISION
    elif rec.fixed is not None:
        status = FIXED
    elif any(r["disposition"] == "halt" for r in rows):
        status = HALTED
    elif any(r["unresolved"] for r in rows):
        status = STOP_USER_DECISION
    elif not reserved and (calls_min >= MAX_LIVE_CALLS or now >= deadline_end):
        status = COLLECTION_STOP
    elif len(rec.reserves) == MAX_RESERVATIONS and calls_min < MAX_LIVE_CALLS and now < deadline_end:
        status = RESERVATION_EXHAUSTED
    else:
        status = COLLECTING
    return {"reservations": len(rec.reserves), "calls_min": calls_min, "calls_max": calls_max,
            "attempts": [{k: r[k] for k in ("attempt_no", "state", "observed_state", "ruled", "call_class")}
                         for r in rows],
            "conflicts": conflicts, "fixed": rec.fixed is not None, "status": status,
            "cap_exceeded_observed": cap_observed, "reserved_in_progress": reserved}


def collection_status(records: dict[str, IntervalRecords], dates: StudyDates, now: datetime,
                      mismatch_dirs: dict[str, list[str]] | None = None) -> dict[str, Any]:
    """D4 interval and overall status. mismatch_dirs: unrecorded pull directories per interval."""
    mismatch_dirs = mismatch_dirs or {}
    per = {iv: interval_status(records[iv], dates, now, len(mismatch_dirs.get(iv, []))) for iv in INTERVALS}
    statuses = [per[iv]["status"] for iv in INTERVALS]
    cap = any(per[iv]["cap_exceeded_observed"] for iv in INTERVALS)
    mismatched = sorted(d for iv in INTERVALS for d in mismatch_dirs.get(iv, []))
    if any(per[iv]["conflicts"] for iv in INTERVALS) or cap:
        overall = STOP_USER_DECISION
    elif COLLECTION_STOP in statuses:
        overall = COLLECTION_STOP
    elif HALTED in statuses:
        overall = HALTED
    elif STOP_USER_DECISION in statuses or RESERVATION_EXHAUSTED in statuses or mismatched:
        overall = STOP_USER_DECISION
    elif all(s == FIXED for s in statuses):
        overall = READY
    else:
        overall = COLLECTING
    return {"per_interval": per, "overall": overall, "cap_exceeded_observed": cap, "mismatch_dirs": mismatched}


def public_status(status: dict[str, Any]) -> dict[str, Any]:
    """The collect-status view (D15): no internal helper keys."""
    keys = ("reservations", "calls_min", "calls_max", "attempts", "conflicts", "fixed", "status")
    return {"per_interval": {iv: {k: status["per_interval"][iv][k] for k in keys} for iv in INTERVALS},
            "overall": status["overall"], "cap_exceeded_observed": status["cap_exceeded_observed"],
            "mismatch_dirs": status["mismatch_dirs"]}


def candles_pull_command(interval: str, dates: StudyDates, max_pages: int, raw_root: Path, source: str) -> str:
    lo, hi = dates.range_for(interval)
    cmd = (f"python -m moneylab candles-pull --interval {interval} --market {MARKET} "
           f"--start {lo.strftime('%Y-%m-%dT%H:%M:%SZ')} --end {hi.strftime('%Y-%m-%dT%H:%M:%SZ')} "
           f"--max-pages {max_pages} --out {Path(raw_root)}")
    return cmd + (" --source fixture" if source == "fixture" else "")


def build_reservation(root: Path, interval: str, *, mode: str, dates: StudyDates, start_sha256: str, now: datetime,
                      max_pages: int, approval_ref: str, raw_root: Path, mismatch_dirs: dict[str, list[str]]
                      ) -> tuple[Path, dict[str, Any]]:
    """Every D3 refusal is checked before anything is written. Returns (path, document)."""
    now = require_utc_input(now, "now")
    records = load_records(root)
    rec = records[interval]
    n = len(rec.reserves) + 1
    problems = []
    if n > MAX_RESERVATIONS:
        problems.append(f"{interval}: {len(rec.reserves)} reservations exist (limit {MAX_RESERVATIONS})")
    if not within_deadline(now, dates):
        problems.append("the reservation time is outside the collection deadline [L+3, L+10)")
    if in_forbidden_window(now):
        problems.append("the reservation time is inside a forbidden window (UTC 00:00-00:05, first 3 minutes)")
    if isinstance(max_pages, bool) or not isinstance(max_pages, int) or max_pages < MIN_MAX_PAGES[interval]:
        problems.append(f"--max-pages {max_pages} is below {MIN_MAX_PAGES[interval]} for {interval}")
    if not isinstance(approval_ref, str) or not approval_ref.strip():
        problems.append("--approval-ref is empty")
    st = collection_status(records, dates, now, mismatch_dirs)
    ist = st["per_interval"][interval]
    if rec.fixed is not None:
        problems.append(f"{interval} is already fixed")
    if ist["reserved_in_progress"]:
        problems.append(f"{interval} has a reservation in progress (RESERVED)")
    rows = attempt_rows(rec, now)
    if any(r["unresolved"] for r in rows) or ist["conflicts"]:
        problems.append(f"{interval} has an unresolved or conflicting attempt")
    if st["overall"] in (COLLECTION_STOP, HALTED, STOP_USER_DECISION):
        problems.append(f"overall collection status is {st['overall']}")
    if ist["calls_max"] >= MAX_LIVE_CALLS:
        problems.append(f"{interval}: calls_max {ist['calls_max']} reached the limit {MAX_LIVE_CALLS}")
    if st["mismatch_dirs"]:
        problems.append(f"unrecorded pull directories: {st['mismatch_dirs']}")
    if problems:
        raise CollectionError("; ".join(problems))
    lo, hi = dates.range_for(interval)
    source = "live" if mode == "real" else "fixture"
    doc = {"schema": ATTEMPT_SCHEMA, "kind": "reserve", "study_id": STUDY_ID, "mode": mode, "interval": interval,
           "attempt_no": n, "reserved_utc": iso_us(now), "start_sha256": start_sha256, "approval_ref": approval_ref,
           "raw_root": str(Path(raw_root).resolve()),
           "expected_args": {"market": MARKET, "interval": interval, "start": iso_us(lo), "end": iso_us(hi),
                             "max_pages": max_pages, "source": source},
           "command": candles_pull_command(interval, dates, max_pages, Path(raw_root).resolve(), source),
           "previous": [{"attempt_no": k, "reservation_sha256": rec.reserves[k].sha256} for k in sorted(rec.reserves)]}
    return attempt_path(root, interval, n, "reserve"), doc


def find_reservation(root: Path, reservation: Path, mode: str, start_sha256: str) -> tuple[str, int, Record]:
    """The reservation file given by path: it must be a reserve record of this study root."""
    reservation = Path(reservation)
    m = _ATTEMPT_FILE.match(reservation.name)
    if m is None or m.group(2) != "reserve":
        raise CollectionError(f"{reservation} is not a reservation file")
    interval = reservation.parent.name
    if interval not in INTERVALS or reservation.resolve().parent != collection_dir(root, interval).resolve():
        raise CollectionError(f"{reservation} is not a reservation of the study root {root}")
    rec = _read_record(reservation)
    doc = rec.doc
    if (doc.get("schema"), doc.get("kind"), doc.get("study_id"), doc.get("mode"), doc.get("interval"),
            doc.get("attempt_no")) != (ATTEMPT_SCHEMA, "reserve", STUDY_ID, mode, interval, int(m.group(1))):
        raise CollectionError(f"{reservation} is not a reservation record of this study and mode")
    if doc.get("start_sha256") != start_sha256:
        raise CollectionError("the reservation belongs to a different start record")
    return interval, int(m.group(1)), rec


def build_result(root: Path, reservation: Path, *, mode: str, dates: StudyDates, start_sha256: str, now: datetime,
                 pull: dict[str, Any] | None, exit_code: int, outcome: str) -> tuple[Path, dict[str, Any]]:
    """The first result of a reservation (a second one is refused). Always accepted otherwise (D3)."""
    if outcome not in OUTCOMES:
        raise CollectionError(f"--outcome must be one of {OUTCOMES}")
    if isinstance(exit_code, bool) or not isinstance(exit_code, int):
        raise CollectionError("--exit-code must be an integer")
    interval, n, res = find_reservation(root, reservation, mode, start_sha256)
    path = attempt_path(root, interval, n, "result")
    if path.exists():
        raise CollectionError(f"{path.name} exists: a reservation takes one result only")
    records = load_records(root)
    ruling = records[interval].rulings.get(n)
    checks: dict[str, bool | None]
    if pull is None:
        observed, checks, reasons = classify_no_pull(outcome, exit_code), {k: None for k in CHECK_KEYS}, \
            ["no pull directory"]
    else:
        observed, checks, reasons = pull_checks_and_state(pull, res.doc, dates)
    state = CONFLICT_AFTER_RULING if ruling is not None else observed
    if ruling is not None:
        reasons = [f"a ruling ({ruling.path.name}) was recorded before this result"] + reasons
    doc = {"schema": ATTEMPT_SCHEMA, "kind": "result", "study_id": STUDY_ID, "mode": mode, "interval": interval,
           "attempt_no": n, "reservation_sha256": res.sha256, "recorded_utc": iso_us(require_utc_input(now, "now")),
           "operator": {"exit_code": exit_code, "outcome": outcome}, "pull": pull, "checks": checks, "state": state,
           "state_reasons": reasons, "observed_state": observed,
           "prior_ruling_sha256": ruling.sha256 if ruling is not None else None}
    return path, doc


def fixed_doc_if_allowed(root: Path, interval: str, n: int, result_sha256: str, now: datetime) -> dict[str, Any] | None:
    """fixed.json (basis first_executed) when D3's conditions hold for the result just written, else None."""
    records = load_records(root)
    rec = records[interval]
    result = rec.results.get(n)
    if result is None or result.doc.get("state") != EXECUTED or rec.fixed is not None:
        return None
    if any(r.doc.get("state") == CONFLICT_AFTER_RULING for iv in INTERVALS for r in records[iv].results.values()):
        return None
    for k in sorted(rec.reserves):
        if k >= n:
            break
        prior = rec.results.get(k)
        ruling = rec.rulings.get(k)
        ok = (prior is not None and prior.doc.get("state") in (FAILED, FAILED_NO_DIR)) or \
            (ruling is not None and ruling.doc.get("disposition") == "continue")
        if not ok:
            return None
    pull = result.doc["pull"]
    return {"schema": ATTEMPT_SCHEMA, "kind": "fixed", "study_id": STUDY_ID, "mode": result.doc["mode"],
            "interval": interval, "attempt_no": n, "reservation_sha256": result.doc["reservation_sha256"],
            "result_sha256": result_sha256, "basis": "first_executed", "pull_dir": pull["dir"],
            "pull_id": pull["pull_id"], "pull_json_sha256": pull["pull_json_sha256"], "snapshot": pull["snapshot"],
            "snapshot_sha256": pull["snapshot_sha256"], "pull_checks": pull["pull_checks"],
            "fixed_utc": iso_us(require_utc_input(now, "now"))}


def build_ruling(root: Path, reservation: Path, *, mode: str, start_sha256: str, now: datetime, actual_call: str,
                 disposition: str, evidence: str, ruling_ref: str) -> tuple[Path, dict[str, Any]]:
    interval, n, res = find_reservation(root, reservation, mode, start_sha256)
    now = require_utc_input(now, "now")
    path = attempt_path(root, interval, n, "ruling")
    problems = []
    if path.exists():
        problems.append("this reservation already has a ruling (one ruling per reservation)")
    if actual_call not in ACTUAL_CALLS:
        problems.append(f"--actual-call must be one of {ACTUAL_CALLS}")
    if disposition not in DISPOSITIONS:
        problems.append(f"--disposition must be one of {DISPOSITIONS}")
    if not isinstance(evidence, str) or not evidence.strip():
        problems.append("--evidence is empty")
    if not isinstance(ruling_ref, str) or not ruling_ref.strip():
        problems.append("--ruling-ref is empty")
    records = load_records(root)
    result = records[interval].results.get(n)
    if result is not None:
        state = result.doc.get("state")
        pull = result.doc.get("pull")
    else:
        reserved = parse_utc(res.doc.get("reserved_utc"))
        state = RESERVED if reserved is not None and now - reserved <= timedelta(seconds=RESERVATION_WINDOW_SECONDS) \
            else STALE_RESERVATION
        pull = None
    if state not in RULING_TARGETS:
        problems.append(f"attempt state {state} cannot take a ruling")
    if disposition == "continue":
        if state not in CONTINUE_TARGETS:
            problems.append(f"continue is not allowed for {state} (halt only)")
        if actual_call == "unknown":
            problems.append("continue needs actual_call yes or no")
        if pull is not None:
            if actual_call != "yes":
                problems.append("a pull directory exists: actual_call must be yes")
            if pull.get("status") == "complete" and (pull.get("verify") or {}).get("ok") is True:
                problems.append("continue is not allowed for a complete, verified pull")
            checks = result.doc.get("checks") or {} if result is not None else {}
            bad = [k for k in ("args_match", "created_after_reservation", "created_before_deadline",
                               "created_outside_forbidden") if checks.get(k) is not True]
            if bad:
                problems.append(f"continue needs these checks true: {bad}")
    if pull is not None and actual_call == "no":
        problems.append("a pull directory exists: actual_call no is refused")
    if problems:
        raise CollectionError("; ".join(problems))
    doc = {"schema": ATTEMPT_SCHEMA, "kind": "ruling", "study_id": STUDY_ID, "mode": mode, "interval": interval,
           "attempt_no": n, "reservation_sha256": res.sha256,
           "result_sha256": result.sha256 if result is not None else None, "state_at_ruling": state,
           "actual_call": actual_call, "disposition": disposition, "evidence": evidence, "ruling_ref": ruling_ref,
           "recorded_utc": iso_us(now)}
    return path, doc


def linked_pull_dirs(records: dict[str, IntervalRecords]) -> set[str]:
    out = set()
    for iv in INTERVALS:
        for r in records[iv].results.values():
            pull = r.doc.get("pull")
            if isinstance(pull, dict) and isinstance(pull.get("dir"), str):
                out.add(str(Path(pull["dir"]).resolve()))
    return out


def unrecorded_dirs(headers: Sequence[dict[str, Any]], records: dict[str, IntervalRecords],
                    dates: StudyDates) -> dict[str, list[str]]:
    """Pull directories in the raw root with this study's market, interval and range that no result links."""
    linked = linked_pull_dirs(records)
    out: dict[str, list[str]] = {iv: [] for iv in INTERVALS}
    for h in headers:
        iv = h.get("interval")
        if iv not in INTERVALS or h.get("market") != MARKET:
            continue
        if (parse_utc(h.get("requested_start")), parse_utc(h.get("requested_end"))) != dates.range_for(iv):
            continue
        if str(Path(h["dir"]).resolve()) not in linked:
            out[iv].append(str(h["dir_name"]))
    return out


# --- D8 quality -----------------------------------------------------------------------------------------------

def _ratio(missing: int, expected: int, threshold: Fraction) -> dict[str, Any]:
    ratio = Fraction(missing, expected)
    return {"status": PASS if ratio <= threshold else FAIL, "missing": missing, "expected": expected,
            "ratio": str(ratio), "threshold": str(threshold)}


def quality_report(daily: BarSeries, hourly: BarSeries, dates: StudyDates,
                   pulls: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Q1, Q2, Q3, Q4, Q6, Q7 and the report-only values (Work Order D8). `pulls`: per interval
    verify_ok, duplicates_conflicting, invalid (from the provider-side pull checks)."""
    q1 = {iv: PASS if pulls[iv].get("verify_ok") is True else FAIL for iv in INTERVALS}
    q6 = {}
    for iv in INTERVALS:
        if q1[iv] != PASS:
            q6[iv] = NOT_EVALUATED
        else:
            bad = int(pulls[iv].get("duplicates_conflicting") or 0) + int(pulls[iv].get("invalid") or 0)
            q6[iv] = PASS if bad == 0 else FAIL
    d_lo, d_hi = dates.day_range
    h_lo, h_hi = dates.hour_range
    day_starts = sorted({b.start_utc for b in daily.bars if d_lo <= b.start_utc < d_hi})
    hour_starts = sorted({b.start_utc for b in hourly.bars if h_lo <= b.start_utc < h_hi})
    q2 = _ratio(DAY_RANGE_DAYS - len(day_starts), DAY_RANGE_DAYS, Q2_MAX)
    q3 = _ratio(HOUR_RANGE_HOURS - len(hour_starts), HOUR_RANGE_HOURS, Q3_MAX)
    events = []
    for iv, starts, lo, hi, step, min_run in (("day", day_starts, d_lo, d_hi, DAY, Q4_DAY_RUN),
                                              ("hour", hour_starts, h_lo, h_hi, HOUR, Q4_HOUR_RUN)):
        for first, n in _missing_runs(starts, lo, hi, step):
            if n >= min_run:
                events.append({"interval": iv, "first_missing": iso_us(first), "missing": n})
    q4 = {"status": FAIL if len(events) >= Q4_MAX_EVENTS else PASS, "events": events, "count": len(events),
          "max_events": Q4_MAX_EVENTS}
    hours: dict[datetime, list[Bar]] = {}
    for b in hourly.bars:
        if h_lo <= b.start_utc < h_hi:
            hours.setdefault(b.start_utc.replace(hour=0), []).append(b)
    comparable = mismatched = volume_mismatched = 0
    first_mismatch = None
    for d in daily.bars:
        if not h_lo <= d.start_utc < h_hi:
            continue
        hs = sorted(hours.get(d.start_utc, []), key=lambda b: b.start_utc)
        if len(hs) != 24:
            continue
        comparable += 1
        same = (d.open == hs[0].open and d.close == hs[-1].close and d.high == max(h.high for h in hs)
                and d.low == min(h.low for h in hs))
        if not same:
            mismatched += 1
            first_mismatch = first_mismatch or iso_date(d.start_utc)
        with localcontext() as ctx:
            ctx.prec = 100
            vol = sum((h.volume for h in hs), Decimal(0))
        if d.volume != vol:
            volume_mismatched += 1
    if comparable == 0:
        q7_status = NOT_EVALUATED
    else:
        q7_status = PASS if Fraction(mismatched, comparable) <= Q7_MAX else FAIL
    q7 = {"status": q7_status, "comparable_days": comparable, "mismatched_days": mismatched,
          "first_mismatch": first_mismatch, "threshold": str(Q7_MAX)}
    report_only = {"volume_mismatched_days": volume_mismatched if comparable else None,
                   "last_tick_missing": {
                       "day": sum(1 for b in daily.bars if d_lo <= b.start_utc < d_hi and b.last_tick_ms is None),
                       "hour": sum(1 for b in hourly.bars if h_lo <= b.start_utc < h_hi and b.last_tick_ms is None)}}
    return {"Q1": q1, "Q2": q2, "Q3": q3, "Q4": q4, "Q6": q6, "Q7": q7, "report_only": report_only}


def quality_passed(q: dict[str, Any]) -> bool:
    return (all(q["Q1"][iv] == PASS and q["Q6"][iv] == PASS for iv in INTERVALS)
            and all(q[k]["status"] == PASS for k in ("Q2", "Q3", "Q4", "Q7")))


def quality_failures(q: dict[str, Any]) -> list[str]:
    """The required gates that are not PASS, e.g. "Q1 day FAIL", "Q7 NOT_EVALUATED" (quality.json reasons)."""
    out = [f"{k} {iv} {q[k][iv]}" for k in ("Q1", "Q6") for iv in INTERVALS if q[k][iv] != PASS]
    out += [f"{k} {q[k]['status']}" for k in ("Q2", "Q3", "Q4", "Q7") if q[k]["status"] != PASS]
    return out


# --- D7 permit ------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class EconFwdPermit:
    mode: str
    study_id: str
    prereg_sha256: str
    start_sha256: str
    market: str
    ranges: tuple[tuple[str, str, str], ...]  # (interval, start, end) in iso_us
    pulls: tuple[tuple[str, str, str], ...]  # (interval, pull_id, pull.json SHA-256)
    out_root: str
    bars: tuple[tuple[str, str], ...] = ()  # (interval, bars_sha256)

    def pull_for(self, interval: str) -> tuple[str, str] | None:
        for iv, pull_id, sha in self.pulls:
            if iv == interval:
                return pull_id, sha
        return None

    def range_for(self, interval: str) -> tuple[datetime | None, datetime | None] | None:
        for iv, lo, hi in self.ranges:
            if iv == interval:
                return parse_utc(lo), parse_utc(hi)
        return None

    def bars_for(self, interval: str) -> str | None:
        return dict(self.bars).get(interval)

    def with_bars(self, day_sha256: str, hour_sha256: str) -> EconFwdPermit:
        return replace(self, bars=(("day", day_sha256), ("hour", hour_sha256)))

    def allows_pull(self, doc: dict[str, Any], pull_json_sha256: str, out_root: Path) -> bool:
        """bar_export: may this real pull be exported into out_root?"""
        if self.mode != "real" or not isinstance(doc, dict) or doc.get("provenance") != "real":
            return False
        interval = str(doc.get("interval"))
        expected = self.pull_for(interval)
        if expected is None or expected != (doc.get("pull_id"), pull_json_sha256):
            return False
        if doc.get("market") != self.market:
            return False
        if (parse_utc(doc.get("requested_start")), parse_utc(doc.get("requested_end"))) != self.range_for(interval):
            return False
        out_root = Path(out_root)
        return out_root.name == "bars" and Path(self.out_root).resolve() == out_root.resolve().parent.parent

    def admits_bars_dir(self, manifest: dict[str, Any]) -> bool:
        """bars_io.load_bars: may this real bar directory be loaded?"""
        if self.mode != "real" or manifest.get("provenance") != "real":
            return False
        interval = str(manifest.get("interval"))
        expected = self.pull_for(interval)
        source = manifest.get("source_pull") or {}
        return (expected is not None and source.get("pull_id") == expected[0] and manifest.get("market") == self.market
                and self.bars_for(interval) is not None and manifest.get("bars_sha256") == self.bars_for(interval))

    def admits(self, daily: Any, hourly: Any) -> bool:
        """portfolio.simulate: may these real series be simulated?"""
        if self.mode != "real":
            return False
        for s in (daily, hourly):
            if s.provenance.kind != "real" or s.market != self.market:
                return False
            if self.bars_for(s.interval) is None or s.provenance.bars_sha256 != self.bars_for(s.interval):
                return False
        return True

    def to_dict(self) -> dict[str, Any]:
        return {"mode": self.mode, "study_id": self.study_id, "prereg_sha256": self.prereg_sha256,
                "start_sha256": self.start_sha256, "market": self.market,
                "ranges": {iv: [lo, hi] for iv, lo, hi in self.ranges},
                "pulls": [list(p) for p in self.pulls], "out_root": self.out_root, "bars": [list(b) for b in self.bars],
                "note": "consistency check only: no approval message is authenticated; not a security boundary"}


def issue_permit(mode: str, *, start_doc: dict[str, Any], start_sha256: str, dates: StudyDates, overall: str,
                 records: dict[str, IntervalRecords], pulls: dict[str, dict[str, Any]], out_root: Path,
                 code_state: dict[str, Any], prereg_file_sha256: str, prereg_blob_sha256: str | None) -> EconFwdPermit:
    """A permit after every D7 condition; PermitError names the first that fails. `pulls`: per interval the
    provider-side facts (pull_id, pull_json_sha256, provenance, market, interval, requested_start/end)."""
    if mode not in MODES:
        raise PermitError(f"mode must be one of {MODES}")
    if prereg_file_sha256 != PREREGISTRATION_SHA256 or prereg_blob_sha256 != PREREGISTRATION_SHA256:
        raise PermitError("the preregistration (working file or HEAD blob) does not hash to the fixed SHA-256")
    check_start(start_doc, mode)
    if overall != READY:
        raise PermitError(f"collection status is {overall}, not READY")
    out_root = Path(out_root)
    try:
        check_root_name(mode, out_root)
    except EconFwdError as exc:
        raise PermitError(str(exc)) from exc
    if mode == "real":
        problems = code_state_problems(code_state)
        if problems:
            raise PermitError(f"real mode needs committed, clean code: {problems}")
        if code_state.get("commit") != start_doc.get("approved_commit"):
            raise PermitError("code commit differs from the start record's approved commit")
    out = []
    for iv in INTERVALS:
        fixed = records[iv].fixed
        if fixed is None:
            raise PermitError(f"no fixed {iv} pull")
        c = pulls.get(iv) or {}
        if c.get("pull_json_sha256") != fixed.doc.get("pull_json_sha256") or c.get("pull_id") != fixed.doc.get("pull_id"):
            raise PermitError(f"the {iv} pull differs from the fixed record")
        if c.get("provenance") != mode:
            raise PermitError(f"{iv} pull provenance {c.get('provenance')!r} does not match mode {mode!r}")
        if c.get("market") != MARKET or c.get("interval") != iv:
            raise PermitError(f"{iv} pull market or interval differs")
        if (parse_utc(c.get("requested_start")), parse_utc(c.get("requested_end"))) != dates.range_for(iv):
            raise PermitError(f"{iv} pull range differs from the study range")
        out.append((iv, str(c["pull_id"]), str(c["pull_json_sha256"])))
    ranges = tuple((iv, iso_us(dates.range_for(iv)[0]), iso_us(dates.range_for(iv)[1])) for iv in INTERVALS)
    return EconFwdPermit(mode, STUDY_ID, PREREGISTRATION_SHA256, start_sha256, MARKET, ranges, tuple(out),
                         str(out_root.resolve()))


# --- D9-D13 computation ---------------------------------------------------------------------------------------

CALC_ERRORS = (DataIntegrityError, LookAheadError, AccountingError, RoundTripError, MetricError,
               ScreenComputationError, ValueError, ArithmeticError)


def rf_precheck(hourly: BarSeries, dates: StudyDates, scenario: str) -> dict[str, Any]:
    """R(F) valuation price by the engine's rule (BarSeries.last_ended_by), bar end <= G_end."""
    ref = ENGINE_SCENARIOS[scenario].ref_time(dates.f)
    bar = hourly.last_ended_by(ref)
    if bar is None or bar.end_utc > dates.g_end:
        return {"ref_utc": iso_us(ref), "bar_start": None, "bar_end": None, "source": None, "ok": False}
    return {"ref_utc": iso_us(ref), "bar_start": iso_us(bar.start_utc), "bar_end": iso_us(bar.end_utc),
            "source": "ref_close" if bar.end_utc == ref else "last_close", "ok": True, "price": bar.close}


def signal_precheck(daily: BarSeries, dates: StudyDates, rule: str) -> list[tuple[int | None, str | None]]:
    """The decision for every signal day F..L from the same view the engine uses."""
    out = []
    for d in dates.signal_days():
        sig = decide(ENGINE_RULES[rule], AsOfView(daily, d + DAY + timedelta(seconds=CONFIRM_SECONDS),
                                                  horizon=dates.g_end), d)
        out.append((sig.value, sig.reason))
    return out


def run_config(rule: str, scenario: str, dates: StudyDates, settings_file: Path) -> RunConfig:
    settings, _ = load_cost_settings(settings_file)
    costs, verified = cost_model(settings, FEE_BPS, scenario, CAPITAL_KRW, fee_basis=FEE_BASIS)
    return RunConfig(rule, dates.f, dates.l, CAPITAL_KRW, costs, scenario=scenario,
                     fill_substitution=FILL_SUBSTITUTION, capacity_verified=verified)


def _counts(items: Sequence[str], keys: Sequence[str]) -> dict[str, int]:
    out = {k: 0 for k in keys}
    for x in items:
        if x not in out:
            raise ScreenComputationError(f"unknown kind {x!r}")
        out[x] += 1
    return out


def identity_raw(ledger: Any) -> dict[str, float]:
    """D11 float identity on the raw floats; the check uses these values, never the serialized form."""
    r = daily_log_returns(ledger)
    fsum = math.fsum(r)
    ln_ratio = math.log(ledger.daily[-1].equity / ledger.initial_cash)
    err = abs(fsum - ln_ratio)
    return {"fsum": fsum, "ln_ratio": ln_ratio, "abs_error": err, "tolerance": IDENTITY_ABS_TOL}


def identity(ledger: Any) -> dict[str, Any]:
    """E12: each of the four values as performance.value(v) -> {"value": float, "reason": null}. A non-finite
    value raises MetricError (a StopCalculation of the combination)."""
    return {k: value(v) for k, v in identity_raw(ledger).items()}


def post_checks(res: Any, rule: str, scenario: str, expected_signals: list[tuple[int | None, str | None]]) -> None:
    """D9 step 6 checks other than the exceptions; StopCalculation on the first that fails."""
    where = f"{rule}/{scenario}"
    led = res.ledger
    combo = (rule, scenario)
    if led is None:
        raise StopCalculation("no ledger", where, combo)
    if len(led.daily) != SIGNAL_DAYS + 1:
        raise StopCalculation(f"{len(led.daily)} daily rows, expected {SIGNAL_DAYS + 1}", where, combo)
    r = daily_log_returns(led)
    if len(r) != SIGNAL_DAYS:
        raise StopCalculation(f"{len(r)} daily returns, expected {SIGNAL_DAYS}", where, combo)
    if [(s.value, s.reason) for s in res.signals] != expected_signals:
        raise StopCalculation("engine signals differ from the precheck", where, combo)
    led.verify()
    rep = round_trip_report(led)
    if rep["invariant"]["holds"] is not True:
        raise StopCalculation("round-trip sum differs from final minus initial equity", where, combo)
    if led.daily[0].equity_before_trade != led.initial_cash or led.initial_cash != CAPITAL_KRW:
        raise StopCalculation("first equity before trade is not the initial cash", where, combo)
    if any(d.equity_before_trade <= 0 or d.equity <= 0 for d in led.daily):
        raise StopCalculation("non-positive equity", where, combo)
    rts, open_at_end = pair_round_trips(led)
    if open_at_end or len(led.trades) != 2 * len(rts):
        raise StopCalculation("trades, round trips and the final position do not match", where, combo)
    positions = [d.position for d in led.daily]
    held = sum(positions[:-1])
    ex = exposure(positions[:-1])
    if ex["value"] is None or abs(ex["value"] * SIGNAL_DAYS - held) > 1e-9:
        raise StopCalculation("exposure differs from the holding series", where, combo)
    flags = (len(led.trades) == 0, all(p == 0 for p in positions), held == 0)
    if any(flags) and not all(flags):
        raise StopCalculation(f"no-position records disagree (no trades, all flat, zero holding days) = {flags}",
                              where, combo)
    ident = identity_raw(led)
    if not ident["abs_error"] <= IDENTITY_ABS_TOL:
        raise StopCalculation(f"identity |fsum(r) - ln(final/initial)| = {ident['abs_error']!r} > {IDENTITY_ABS_TOL}",
                              where, combo)


def buy_and_hold(led: Any, r: Sequence[float], t_days: float, costs: Any) -> dict[str, Any]:
    """D12: the strategy against buying at the first valuation and holding to the last (B2 returns with the
    same leg costs). Any carried valuation makes the two series incomparable: the differences stay null."""
    if any(d.price_source == "carried" for d in led.daily):
        return {"status": "not_comparable_carried", "net_mean_difference": None, "cumulative_difference": None,
                "metrics": None}
    c_b, c_s = leg_cost_logs(costs)
    r_bh = b2_returns(market_log_returns(led), c_b, c_s)
    return {"status": "compared", "net_mean_difference": value(mean(r) - mean(r_bh)),
            "cumulative_difference": value(math.expm1(sum(r)) - math.expm1(sum(r_bh))),
            "metrics": series_metrics(r_bh, t_days)}


def metrics_for(res: Any, daily: BarSeries, hourly: BarSeries, scenario: str) -> dict[str, Any]:
    """D13 metrics of one computed combination (after post_checks)."""
    led, cfg = res.ledger, res.config
    r = daily_log_returns(led)
    refs = [d.ref_time for d in led.daily]
    t_days = (refs[-1] - refs[0]) / DAY
    m = mean(r)
    rts, open_at_end = pair_round_trips(led)
    costs_krw = {k: str(v) for k, v in cost_totals(led).items()}
    ca = cost_analysis(rts, open_at_end, r, cfg.costs, t_days, costs_krw)
    bef = dict(ca["break_even_fee"])
    bef["capital_krw_module_constant"] = bef.get("capital_krw")
    bef["capital_krw"] = str(CAPITAL_KRW)
    positions = [d.position for d in led.daily[:-1]]
    sources = _counts([d.price_source for d in led.daily], ("ref_close", "last_close", "carried"))
    reasons: dict[str, int] = {}
    for s in res.signals:
        if s.value is None:
            reasons[s.reason or "none"] = reasons.get(s.reason or "none", 0) + 1
    bh = buy_and_hold(led, r, t_days, cfg.costs)
    out = {
        "net_mean_log_return": value(m),
        "annualized_net_log_return": value(365 * m),
        "cumulative_net_return": value(math.expm1(sum(r))),
        "mdd": max_drawdown_log(r),
        "recovery_days": recovery_days(r, refs),
        "round_trips": {"including_virtual_exit": len(rts), "completed_only": sum(1 for x in rts if not x.virtual_close)},
        "holding_days": sum(positions),
        "exposure": exposure(positions),
        "break_even_fee": bef,
        "cost_analysis": {k: ca[k] for k in ("consistent", "gross_log_return", "cost_log", "net_log_return",
                                               "gross_to_cost_ratio", "annual_cost_log", "annual_cost_fraction",
                                               "annual_round_trips", "costs_krw")},
        "signal_none": {"count": sum(reasons.values()), "by_reason": reasons},
        "fill_kinds": _counts([t.fill_kind for t in led.trades], ("primary", "substituted", "virtual_fallback")),
        "unfilled": len(led.unfilled),
        "cancelled": len(led.cancelled),
        "price_sources": sources,
        "null_last_tick_bar_use": null_last_tick_bar_use(led, daily, hourly, scenario),
        "buy_and_hold": bh,
        "identity": identity(led),
    }
    assert_finite(out, f"{cfg.rule}/{scenario}")
    return out


def label_for(metrics: dict[str, Any] | None, ledger: Any) -> str:
    if metrics is None:
        return NOT_COMPUTABLE
    if len(ledger.trades) == 0 and all(d.position == 0 for d in ledger.daily) and metrics["holding_days"] == 0:
        return NO_POSITION
    return OBSERVED_NET_POSITIVE if metrics["net_mean_log_return"]["value"] > 0 else OBSERVED_NET_NONPOSITIVE


def compute_study(daily: BarSeries, hourly: BarSeries, dates: StudyDates, settings_file: Path, *,
                  real_permit: EconFwdPermit | None = None) -> list[dict[str, Any]]:
    """The six combinations in the fixed order (D9). Raises StopCalculation for a calculation error; no
    combination is labelled then. simulate is not called for NOT_COMPUTABLE combinations or after F1."""
    combos = [(rule, s) for rule in RULES for s in SCENARIOS]
    try:
        rf = {(rule, s): rf_precheck(hourly, dates, s) for rule, s in combos}
        signals = {rule: signal_precheck(daily, dates, rule) for rule in RULES}
        for rule, s in combos:  # D9 step 3: F1 detection before any simulate
            if rf[(rule, s)]["ok"]:
                cfg = run_config(rule, s, dates, settings_file)
                if evaluation_boundary(cfg).valuation_end > hourly.last_end:
                    raise StopCalculation(F1_REASON, "f1_precheck", (rule, s))
    except StopCalculation:
        raise
    except CALC_ERRORS as exc:
        raise StopCalculation(f"{type(exc).__name__}: {exc}", "f1_precheck") from exc
    out = []
    for rule, s in combos:
        none_days = [reason or "none" for v, reason in signals[rule] if v is None]
        by_reason: dict[str, int] = {}
        for reason in none_days:
            by_reason[reason] = by_reason.get(reason, 0) + 1
        info = rf[(rule, s)]
        precheck = {"rf": {k: info[k] for k in ("ref_utc", "bar_start", "bar_end", "source")},
                    "signals": {"none_days": len(none_days), "by_reason": by_reason}}
        row: dict[str, Any] = {"rule": rule, "scenario": s, "fee_bps": FEE_BPS, "capital_krw": str(CAPITAL_KRW),
                               "precheck": precheck}
        if not info["ok"]:
            out.append(row | {"label": NOT_COMPUTABLE, "reason": RF_REASON, "metrics": None})
            continue
        if none_days:
            out.append(row | {"label": NOT_COMPUTABLE, "reason": SIGNAL_REASON, "metrics": None})
            continue
        try:
            cfg = run_config(rule, s, dates, settings_file)
            res = simulate(daily, hourly, cfg, real_permit=real_permit)
            post_checks(res, rule, s, signals[rule])
            metrics = metrics_for(res, daily, hourly, s)
            label = label_for(metrics, res.ledger)
        except StopCalculation:
            raise
        except CALC_ERRORS as exc:
            raise StopCalculation(f"{type(exc).__name__}: {exc}", "combination", (rule, s)) from exc
        out.append(row | {"label": label, "reason": None, "metrics": metrics})
    return out


FORBIDDEN_SUBSTRINGS = ("b1", "flag")
HEX_EXCEPTION_PATHS = ("$.constants_sha256", "$.start.sha256", "$.prepare.manifest_sha256",
                       "$.settings.sha256_raw_bytes", "$.settings.sha256_lf_normalized")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


def forbidden_tokens(obj: Any) -> list[str]:
    """ERRATA-001 E1 (D12): every key and every string value of a result must not contain "b1" or "flag"
    (case ignored). The only exception: a value at one of HEX_EXCEPTION_PATHS that is exactly 64 lowercase
    hex characters may contain "b1". Returns the offending JSON paths (keys as `<path>{key}`)."""
    hits: list[str] = []

    def bad(text: str) -> bool:
        low = text.lower()
        return any(s in low for s in FORBIDDEN_SUBSTRINGS)

    def walk(x: Any, path: str) -> None:
        if isinstance(x, dict):
            for k, v in x.items():
                if bad(str(k)):
                    hits.append(f"{path}{{key}}")
                walk(v, f"{path}.{k}")
        elif isinstance(x, (list, tuple)):
            for i, v in enumerate(x):
                walk(v, f"{path}[{i}]")
        elif path in HEX_EXCEPTION_PATHS:
            if not (isinstance(x, str) and _HEX64.fullmatch(x)):
                hits.append(path)  # an exception path holds a 64-hex SHA-256 or it is a violation
        elif isinstance(x, str) and bad(x):
            hits.append(path)

    walk(obj, "$")
    return hits


def result_document(mode: str, start_doc: dict[str, Any], start_sha256: str, prepare_dir_name: str,
                    prepare_manifest_sha256: str, settings: dict[str, Any], combos: list[dict[str, Any]]) -> dict[str, Any]:
    if [(c["rule"], c["scenario"]) for c in combos] != [(r, s) for r in RULES for s in SCENARIOS]:
        raise StopCalculation("combinations are not the six fixed ones in order", "result")
    primary = next(c for c in combos if (c["rule"], c["scenario"]) == PRIMARY)
    doc = {"schema": SCHEMA, "kind": "run_result", "study_id": STUDY_ID, "mode": mode, "evidence": evidence_label(mode),
           "labels_note": LABELS_NOTE,
           "start": {"t_go": start_doc["t_go"], "f": start_doc["f"], "l": start_doc["l"], "sha256": start_sha256},
           "prepare": {"dir_name": prepare_dir_name, "manifest_sha256": prepare_manifest_sha256},
           "settings": settings, "constants_sha256": constants_sha256(), "study_status": COMPUTED,
           "primary": {"rule": PRIMARY[0], "scenario": PRIMARY[1], "label": primary["label"]},
           "combinations": combos}
    hits = forbidden_tokens(doc)
    if hits:
        raise StopCalculation(f"forbidden keys or strings in the result: {hits[:5]}", "result")
    return doc


def stop_document(mode: str, stop_class: str, reason: str, where: str,
                  combination: tuple[str, str] | None) -> dict[str, Any]:
    return {"schema": SCHEMA, "kind": "run_stop", "study_id": STUDY_ID, "mode": mode, "stop_class": stop_class,
            "reason": reason, "where": where,
            "combination": {"rule": combination[0], "scenario": combination[1]} if combination else None}


__all__ = [
    "CollectionError", "EconFwdError", "EconFwdPermit", "PermitError", "StartRecordError", "StopCalculation",
    "StudyDates", "build_reservation", "build_result", "build_ruling", "build_start", "check_start",
    "collection_status", "compute_study", "constants", "constants_sha256", "create_record", "fixed_doc_if_allowed",
    "issue_permit", "load_records", "load_start", "quality_report", "study_dates",
]
