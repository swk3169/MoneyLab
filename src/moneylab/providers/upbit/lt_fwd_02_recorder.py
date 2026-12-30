"""LT-FWD-02 recorder (preregistration docs/research_lowturn_ddc20_preregistration.md, section 9).

A separate copy of the LT-FWD-01 recorder (`lt_fwd_recorder.py`, which is not changed). LT-FWD-02 reads none of
LT-FWD-01's pulls, records, end states, locks, mirror or backups (9.1, 9.2). This copy runs on the DDC-20 engine
(`backtest.lt_fwd_ddc`) and evaluation (`backtest.lt_fwd_ddc_eval`) with the LT-FWD-02 operating rules:

- snapshot  slots 00:59:10, :30, :50 UTC, at most one request each (9.2).
- collect   confirmed daily and hourly candles, with no price lookback (9.3). The regular run collects the recent
            buckets; --readiness collects [R - 30 d, R) for the readiness check.
- record    the DDC, B2 and B3 cells, each recovered from its own checkpoint with the DDC state (4.8).
- admission every public REST request passes one admission device (9.1):
            - one candle run at a time;
            - a sliding window (2, 1.0) and >= 0.5 s between candle requests;
            - no same-run retry;
            - HTTP 429 or `Remaining-Req` sec = 0 ends the slot or the run;
            - a budget of 40 requests per UTC day, priority snapshot > daily record > risk refill > other. A
              request that does not fit is deferred, and the deferral is recorded.

Upbit public REST only: GET /v1/orderbook and the candle endpoints. No API key, no order, no account call. Every
file is created new; nothing is overwritten or deleted. Layout (relative to the data roots):

    <raw>/upbit/lt_fwd_02_orderbook[-fixture]/<UTC date>/<UTC stamp>.body|.json  snapshot bytes and meta
    <raw>/upbit/lt_fwd_02_candles[-fixture]/<interval>_<market>_<UTC stamp>/      candles-pull layout
    <raw>/upbit/lt_fwd_02_requests[-fixture]/<UTC date>/                          request budget journal
    <processed>/lt_fwd_02[-fixture|-trial]/start.json, records/, quality/, holds/, reports/, hashes/
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import stat as _stat
import functools
import time
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
from email.utils import format_datetime
from pathlib import Path
from typing import Any

import requests
from requests.structures import CaseInsensitiveDict

from moneylab.backtest import lt_fwd as lf
from moneylab.backtest import lt_fwd_ddc as ddc
from moneylab.backtest import lt_fwd_ddc_eval as dev
from moneylab.backtest import lt_fwd_eval as ev
from moneylab.backtest.data import CONFIRM_DELAY, BarSeries, provenance_for
from moneylab.backtest.econ_fwd import in_forbidden_window
from moneylab.core.exceptions import NetworkError, ProviderError
from moneylab.core.http import HttpClient
from moneylab.core.ratelimit import SlidingWindowLimiter
from moneylab.domain.bars import Bar, utc_iso
from moneylab.providers.upbit.bar_export import candle_to_bar
from moneylab.providers.upbit.candle_store import (
    PULL_FILE,
    SETTING_KEYS,
    StoredPageClient,
    pull_to_store,
    verify_candle_pull,
)
from moneylab.providers.upbit.candles import UpbitCandleClient, pull_candles
from moneylab.providers.upbit.endpoints import REST_BASE_URL
from moneylab.storage.atomic import TMP_SUFFIX, CreateNewError, atomic_create_new_bytes, sha256_file, sha256_of

SCHEMA = "moneylab.lt_fwd_02.recorder/1"
MODES = ("trial", "study", "fixture")  # trial = DRY_RUN before R; study = from R; fixture = synthetic, offline
ORDERBOOK_PATH = "/v1/orderbook"
SNAPSHOT_MINUTE = (0, 59)
SNAPSHOT_SLOTS = (10, 30, 50)  # 00:59:10, :30, :50 UTC (9.2; LT-FWD-01 uses :02, :20, :40)
RECORD_NOT_BEFORE = timedelta(hours=1, minutes=5)
DAILY_RECENT_DAYS = 8  # a recovery run after up to a week of missed runs sees the same bars (still 2 pages)
HOURLY_RECENT_HOURS = 24 * 8  # 192 <= 200 rows: one page plus the boundary page, as 48 h
READINESS_MARGIN_DAYS = 2  # collected beyond [R - 30 d, R) on both sides (Q4 gaps may use pulls outside it)
STAMP = "%Y%m%dT%H%M%S%fZ"
CANDIDATES = (ddc.CANDIDATE,)  # the one judged candidate (DDC-20); B2 and B3 are baselines
DECISIONS = (*lf.DECISIONS, *ddc.DECISIONS)
EVAL_DECISIONS = (*ev.EVAL_DECISIONS, *dev.EVAL_DECISIONS)

# --- 9.1 / 9.2 operating rules --------------------------------------------------------------------------------
DAILY_SLOT = timedelta(hours=2, minutes=20)  # the regular daily record (collect + record), 02:20 UTC
RETRY_SLOT = timedelta(hours=14, minutes=20)  # only when that day has no daily hash file yet
RUN_LIMIT = timedelta(hours=1)  # every run stops at its start + 1 h
WEEKLY_CHECK_AFTER = timedelta(hours=3, minutes=30)  # Monday 03:30 UTC, after the 02:20 run's limit
HASH_BACKUP_TIMES = ("04:10", "15:40")  # UTC, proposed: clear of LT-FWD-01 01:40 / 11:00 and of every slot here
DAY_BUDGET = 40  # every LT-FWD-02 public REST request of one UTC day
PRIORITIES = ("snapshot", "daily", "risk_refill", "other")  # highest first (9.1)
SNAPSHOT_RESERVE = len(SNAPSHOT_SLOTS)
CANDLE_WINDOW = ((2, 1.0),)  # sliding window of the admission device
CANDLE_MIN_GAP = 0.5  # seconds between two candle requests
# Y15 safety margins (user decision 2026-12-28 after review 7): every time limit is kept with a margin, the clock
# is read again after each disk write just before the action, and spacing runs from the actual send (the
# response record). The margins only stop earlier than the preregistered limits.
RUN_MARGIN = timedelta(seconds=5)  # no request or publication in the last 5 s before a run limit
SNAPSHOT_MARGIN = timedelta(seconds=2)  # no snapshot request after 00:59:58 UTC
WINDOW_MARGIN = timedelta(seconds=5)  # no candle request within 5 s before a blocked window


class RecorderError(ValueError):
    """A step that must not run, or input it cannot use."""


def _now_utc(t: datetime) -> datetime:
    if t.tzinfo is None:
        raise RecorderError("times must be timezone-aware UTC")
    return t.astimezone(UTC)


def _stamp(t: datetime) -> str:
    return t.strftime(STAMP)


# the evidence journal (D22, user's decision after review 16): while a study command runs with a hash mirror, every
# create-once file of the study folder is first written, byte for byte, to <mirror>/<study>/journal/<same path>
_JOURNAL: ContextVar[tuple[Path, Path] | None] = ContextVar("lt_fwd_02_journal", default=None)
_NOT_JOURNALED = frozenset({"record.lock"})  # the run lock is removed when the run ends


def _create(path: Path, data: bytes, *, before_local: Callable[[], None] | None = None) -> Path:
    """Create-new (never overwrites); the parent directory is made first. An existing file raises
    FileExistsError. Inside a journaled command, a study file goes to the journal first (D22). `before_local`
    runs just before the study file is written (after the journal copy): if it raises, the copy is removed and
    nothing is published (the run limit at the publication boundary, review 6 MAJOR 4)."""
    j = _JOURNAL.get()
    if j is not None and path.name not in _NOT_JOURNALED and path.is_relative_to(j[0]):
        if _exists(path):
            raise FileExistsError(str(path))
        copy = _create_plain(j[1] / path.relative_to(j[0]), data)
        try:
            if before_local is not None:
                before_local()
            return _create_plain(path, data)
        except Exception as exc:
            # the copy goes only when the study file is known not to exist; a failure after the file was made
            # (CreateNewError.final_created: its temp file could not be removed) keeps the evidence (review 17)
            made = isinstance(exc, CreateNewError) and exc.final_created
            try:
                there = made or _exists(path)
            except RecorderError:
                there = True  # unknown: keep the evidence
            if not there:
                copy.unlink(missing_ok=True)
            raise
    if before_local is not None:
        before_local()
    return _create_plain(path, data)


def _create_plain(path: Path, data: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        return atomic_create_new_bytes(path, data)
    except CreateNewError as exc:
        if isinstance(exc.cause, FileExistsError):
            raise FileExistsError(str(path)) from exc
        raise


def _json_bytes(doc: Any) -> bytes:
    return (json.dumps(doc, sort_keys=True, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


@dataclass(frozen=True)
class Roots:
    raw: Path
    processed: Path
    mode: str

    @property
    def suffix(self) -> str:
        """Raw data: real (trial and study share it) or synthetic."""
        return "-fixture" if self.mode == "fixture" else ""

    @property
    def orderbook(self) -> Path:
        return self.raw / "upbit" / f"lt_fwd_02_orderbook{self.suffix}"

    @property
    def candles(self) -> Path:
        return self.raw / "upbit" / f"lt_fwd_02_candles{self.suffix}"

    @property
    def requests(self) -> Path:
        """The request budget journal (9.1): one create-new file per request, written before it is sent."""
        return self.raw / "upbit" / f"lt_fwd_02_requests{self.suffix}"

    @property
    def study(self) -> Path:
        """Records: the DRY_RUN trial and the study never share a directory."""
        return self.processed / ("lt_fwd_02" + {"fixture": "-fixture", "trial": "-trial"}.get(self.mode, ""))


# --- synthetic sources (--source fixture) ---------------------------------------------------------------------

FIXTURE_SPEC = {"day": {"first_start": "2025-01-01T00:00:00Z", "open": "50000000", "step": "20000"},
                "hour": {"first_start": "2025-01-01T00:00:00Z", "open": "50000000", "step": "800"}}


def fixture_candle_session(now: datetime) -> requests.Session:
    """SYNTHETIC candles up to `now` (a straight line); no network. Used as the admission device's inner
    session, so fixture runs pass the same admission and budget as live ones."""
    from moneylab.providers.upbit.candle_fixture import CandleFixture
    rows = {iv: CandleFixture._rows(lf.MARKET, iv, spec, now) for iv, spec in FIXTURE_SPEC.items()}
    fx = CandleFixture(Path("synthetic-lt-fwd-02"), lf.MARKET, now, False, rows)
    return fx.session()


class FixtureBookSession(requests.Session):
    """SYNTHETIC /v1/orderbook answer stamped with the clock's time; no network."""

    def __init__(self, utcnow: Callable[[], datetime]):
        super().__init__()
        self.utcnow = utcnow

    def request(self, method, url, params=None, **kwargs):  # type: ignore[no-untyped-def,override]
        ms = int(_now_utc(self.utcnow()).timestamp() * 1000)
        r = requests.Response()
        r.status_code, r.url = 200, url
        r._content = ('[{"market":"KRW-BTC","timestamp":%d,"orderbook_units":[{"ask_price":50001000.0,'
                      '"bid_price":50000000.0,"ask_size":0.1,"bid_size":0.1}]}]' % ms).encode("utf-8")
        r.headers = CaseInsensitiveDict({"Date": format_datetime(_now_utc(self.utcnow()), usegmt=True)})
        return r


# --- start record ---------------------------------------------------------------------------------------------

def _create_start(roots: Roots, r_day: datetime, *, now: datetime, code_commit: str) -> Path:
    """start.json (create-new): the mode and R; the first record date is R + 1. trial records are DRY_RUN."""
    if roots.mode not in MODES:
        raise RecorderError(f"mode must be one of {MODES}")
    cal = lf.Calendar(r_day)
    doc = {"schema": SCHEMA, "study": ddc.STUDY_ID, "prereg_sha256": ddc.PREREG_SHA256, "mode": roots.mode,
           "label": "DRY_RUN" if roots.mode == "trial" else ("NOT_EVIDENCE" if roots.mode == "fixture" else "STUDY"),
           "r_day": utc_iso(cal.r_day), "j0": utc_iso(cal.j0), "created_utc": utc_iso(_now_utc(now)),
           "code_commit": code_commit}
    if roots.mode == "fixture":
        return _create(roots.study / "start.json", _json_bytes(doc))
    with CandleRunLock(roots):  # the trial and the study share it: no collection runs while R is set (Y15)
        return _create(roots.study / "start.json", _json_bytes(doc))


def load_start(roots: Roots) -> tuple[dict[str, Any], lf.Calendar]:
    path = roots.study / "start.json"
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RecorderError(f"cannot read {path}: {exc}") from exc
    if doc.get("study") != ddc.STUDY_ID or doc.get("mode") != roots.mode \
            or doc.get("prereg_sha256") != ddc.PREREG_SHA256:
        raise RecorderError(f"{path} is not a {ddc.STUDY_ID} {roots.mode} start record of the frozen preregistration")
    return doc, lf.Calendar(datetime.fromisoformat(doc["r_day"].replace("Z", "+00:00")))


# --- request admission and the day budget (9.1) ---------------------------------------------------------------

_SEC = re.compile(r"(?:^|;)\s*sec\s*=\s*(\d+)\s*(?:;|$)")


def remaining_sec(value: str | None) -> int | None:
    """`sec` of a `Remaining-Req` header value such as "group=candles; min=1800; sec=9". UNVERIFIED: the format
    follows the Upbit rate-limits documentation, not a stored response (CLAUDE.md rule 5); the raw value is
    recorded with every request. None when the header is absent or has no readable `sec`."""
    if not value:
        return None
    m = _SEC.search(value)
    return int(m.group(1)) if m else None


def rate_limited(status: int | None, sec: int | None) -> str | None:
    """Why a response ends its slot or run (9.1): HTTP 429 or `Remaining-Req` sec = 0."""
    if status == 429:
        return "HTTP 429"
    if sec == 0:
        return "Remaining-Req sec=0"
    return None


class RateLimited(RecorderError):
    """HTTP 429 or sec = 0 was seen: the slot or run ends and nothing is sent again in it (9.1)."""


class BudgetDeferred(RecorderError):
    """The UTC day's request budget has no room for this work: deferred to a later UTC day, and recorded (9.1)."""


_REQ_NAME = re.compile(r"^req_(?P<stamp>\d{8}T\d{12}Z)_(?P<kind>[a-z_]+)\.json$")


class RequestBudget:
    """The one UTC-day budget of every LT-FWD-02 public REST request (9.1). Each request is recorded first as
    create-new `<requests>/<UTC date>/req_<stamp>_<kind>.json`, then its outcome as `res_<stamp>_<kind>.json`
    (status and `Remaining-Req`); the day's count is the number of `req_` files, so it is shared by separate
    processes (the snapshot and the daily run). Work of a lower priority leaves room for the higher priorities
    that are still to come that day: the three snapshot slots until 01:00 UTC and the regular and retry daily
    collections until the retry slot's limit. Work that does not fit is deferred: a create-new
    `deferred_<stamp>_<kind>.json` records it and BudgetDeferred is raised before any request."""

    def __init__(self, roots: Roots, *, utcnow: Callable[[], datetime]):
        self.roots, self.utcnow = roots, utcnow

    def day_dir(self, t: datetime) -> Path:
        return self.roots.requests / t.strftime("%Y-%m-%d")

    def used(self, t: datetime) -> dict[str, int]:
        out = dict.fromkeys(PRIORITIES, 0)
        for f in _files(self.day_dir(t), "req_*.json"):
            m = _REQ_NAME.match(f.name)
            if m is None:
                raise RecorderError(f"integrity: unexpected request record {f.name}")
            out[m.group("kind")] = out.get(m.group("kind"), 0) + 1
        return out

    def reserved_above(self, kind: str, t: datetime, used: dict[str, int]) -> int:
        """Requests kept for work of a higher priority than `kind` that may still come today: the snapshot
        slots until 01:00 UTC and the regular and retry daily collections until the retry slot's limit."""
        rank, day = PRIORITIES.index(kind), _day0(t)
        out = 0
        if rank > 0 and t < day + timedelta(hours=1):
            out += max(0, SNAPSHOT_RESERVE - used["snapshot"])
        if rank > 1 and t < day + RETRY_SLOT + RUN_LIMIT:
            out += max(0, daily_reserve() - used["daily"])
        return out

    def refill_deferred_today(self, t: datetime) -> bool:
        return any(_read_json(f).get("refill") is not None for f in _files(self.day_dir(t), "deferred_*.json"))

    def admit(self, kind: str, need: int, *, refill: tuple[datetime, datetime] | None = None) -> None:
        """Room for `need` more requests of `kind` today, else the deferral record and BudgetDeferred (9.1). A
        refill larger than MAX_REFILL is refused without a record: the operator splits its range. After a refill
        was deferred, no refill is admitted again that UTC day (deferred to a later UTC day). A refill deferral
        blocks the recheck and final checks until the operator clears it (clear_refill_deferral, decision Y7)."""
        if kind not in PRIORITIES:
            raise RecorderError(f"request kind must be one of {PRIORITIES}")
        if refill is not None and need > MAX_REFILL:
            raise RecorderError(f"the refill needs {need} requests, more than {MAX_REFILL} (the day budget less the "
                                "snapshot and daily plan): split its range; nothing recorded or requested")
        t = _now_utc(self.utcnow())
        used = self.used(t)
        above = self.reserved_above(kind, t, used)
        total = sum(used.values())
        again = refill is not None and self.refill_deferred_today(t)
        if total + above + need <= DAY_BUDGET and not again:
            return
        rng = None if refill is None else [utc_iso(refill[0]), utc_iso(refill[1])]
        doc = {"schema": SCHEMA, "study": ddc.STUDY_ID, "kind": "request_deferred", "request_kind": kind,
               "need": need, "used": used, "reserved_for_higher": above, "budget": DAY_BUDGET,
               "refill": rng, "deferred_utc": utc_iso(t), "deferred_to": "a later UTC day",
               "note": "a deferral alone does not end a check; a refill deferral blocks the recheck and final "
                       "checks until the operator collects again and clears it (9.1, decision Y7)"}
        _create_plain(self.day_dir(t) / f"deferred_{_stamp(t)}_{kind}.json", _json_bytes(doc))
        why = "a refill was already deferred this UTC day" if again else (
            f"{total} used today and {above} kept for higher priorities of {DAY_BUDGET}")
        raise BudgetDeferred(f"request budget: {kind} needs {need}, {why}: deferred to a later UTC day (recorded)")

    def candle_sends(self, t: datetime, skip: str | None = None) -> list[datetime]:
        """Times no earlier than each send of the day's candle requests (every kind but snapshot), oldest first:
        the admission spacing holds across runs and processes, not only inside one run (review 1 MAJOR 2). A
        request with a response record counts from its `received_utc` (after the actual send, Y15); one without
        counts from its reservation. The UTC day is enough: no candle request is sent in 00:00-00:05."""
        out = []
        for f in _files(self.day_dir(t), "req_*.json"):
            m = _REQ_NAME.match(f.name)
            if m is None or m.group("kind") == "snapshot" or m.group("stamp") == skip:
                continue
            at = datetime.strptime(m.group("stamp"), STAMP).replace(tzinfo=UTC)
            res = f.with_name("res" + f.name[3:])
            if _is_file(res):  # full precision (received_utc is whole seconds)
                doc = _read_json(res)
                got = doc.get("received_stamp")
                at = max(at, datetime.strptime(got, STAMP).replace(tzinfo=UTC) if got
                         else _parse(doc["received_utc"]) + timedelta(seconds=1))  # whole seconds: the upper bound
            out.append(at)
        return sorted(out)

    def take(self, kind: str, method: str, url: str, params: Any,
             refill: tuple[datetime, datetime] | None = None) -> str:
        """Record one request before it is sent (counts against the day); returns its stamp."""
        self.admit(kind, 1, refill=refill)
        t = _now_utc(self.utcnow())
        stamp = _stamp(t)
        _create_plain(self.day_dir(t) / f"req_{stamp}_{kind}.json", _json_bytes(
            {"schema": SCHEMA, "study": ddc.STUDY_ID, "kind": kind, "method": method, "url": url,
             "params": params, "sent_utc": utc_iso(t)}))
        return stamp

    def result(self, stamp: str, kind: str, status: int | None, remaining: str | None, error: str | None = None
               ) -> None:
        t = datetime.strptime(stamp, STAMP).replace(tzinfo=UTC)
        _create_plain(self.day_dir(t) / f"res_{stamp}_{kind}.json", _json_bytes(
            {"schema": SCHEMA, "study": ddc.STUDY_ID, "kind": kind, "status_code": status,
             "remaining_req": remaining, "remaining_sec": remaining_sec(remaining),
             "rate_limited": rate_limited(status, remaining_sec(remaining)), "transport_error": error,
             "received_utc": utc_iso(got := _now_utc(self.utcnow())), "received_stamp": _stamp(got)}))


_HELD_LOCKS: ContextVar[frozenset[Path]] = ContextVar("lt_fwd_02_locks", default=frozenset())


class Lt2Lock:
    """The one LT-FWD-02 lock (user decision 2026-12-28 after review 13, Y16): every command that sends a request
    or writes a record (start record, snapshot, collection, daily run, records, quality checks, refill clears,
    holds, reports) takes it first, and reads the clock and the study state only after it. A create-new file in
    the request folder, which the trial and the study share (the fixture has its own), removed when the command
    ends. Re-entrant in the same context (a weekly check inside a record run, a collection inside a daily run).
    A lock left by a stopped run is not taken over: the operator checks that no run is active and removes it."""

    def __init__(self, roots: Roots):
        self.path = roots.requests / "lt_fwd_02.lock"
        self.outer = False

    def __enter__(self) -> Lt2Lock:
        if self.path in _HELD_LOCKS.get():
            return self
        try:
            _create_plain(self.path, _json_bytes({"pid": os.getpid(), "started_utc": utc_iso(datetime.now(UTC))}))
        except FileExistsError as exc:
            raise RecorderError(f"another LT-FWD-02 run holds {self.path} (or a stopped run left it): check that no "
                                "run is active, then remove the file") from exc
        self.outer = True
        self.token = _HELD_LOCKS.set(_HELD_LOCKS.get() | {self.path})
        return self

    def __exit__(self, *exc: object) -> None:
        if self.outer:
            _HELD_LOCKS.reset(self.token)
            self.path.unlink(missing_ok=True)


CandleRunLock = StudyLock = Lt2Lock  # the former two locks are this one lock (Y16)


def _locked(roots_at: int) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Run the command under the one lock (Y16), taken before anything else (journal and restore checks too)."""
    def wrap(fn: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(fn)
        def run(*args: Any, **kwargs: Any) -> Any:
            with Lt2Lock(args[roots_at]):
                return fn(*args, **kwargs)
        return run
    return wrap


REFILL_ORIGIN = f"{ddc.STUDY_ID} refill"


def refill_deferrals(roots: Roots) -> list[tuple[Path, dict[str, Any]]]:
    """Every deferral record of a refill (any UTC day), oldest first."""
    out = []
    for d in _subdirs(roots.requests):
        for f in _files(d, "deferred_*.json"):
            doc = _read_json(f)
            if doc.get("refill") is not None:
                out.append((f, doc))
    return sorted(out, key=lambda x: x[0].name)


def clear_record(roots: Roots, deferral: Path) -> Path:
    return roots.requests / "refills" / f"cleared_{deferral.stem}.json"


def uncleared_refill_deferrals(roots: Roots, window: tuple[datetime, datetime] | None = None
                               ) -> list[dict[str, Any]]:
    """Refill deferrals the operator has not cleared: the recheck and final checks wait for them (9.1). With
    `window`, only those whose range overlaps it (the deferrals that check depends on)."""
    out = []
    for f, doc in refill_deferrals(roots):
        if _is_file(clear_record(roots, f)):
            continue
        if window is not None and not (_parse(doc["refill"][0]) < window[1] and window[0] < _parse(doc["refill"][1])):
            continue
        out.append(doc | {"file": f.name})
    return out


def refill_handling_records(roots: Roots) -> list[dict[str, Any]]:
    """Every clear record and partial progress record of the operator (raw request folder, outside the study)."""
    base = roots.requests / "refills"
    return [_read_json(f) for f in [*_files(base, "cleared_*.json"), *_files(base, "progress_*.json"),
                                    *_files(base, "outstanding_*.json")]]


def write_outstanding_record(roots: Roots, run_start: datetime, refill: tuple[datetime, datetime],
                             now: datetime) -> Path:
    """An ordinary (outstanding) refill run after the final-collection time and before the initial final check
    (9.1: outstanding re-collections finish before the final check) records the pulls it made, so the
    final-refill accounting explains them whether or not the refill was ever deferred (review 12 MAJOR 2).
    The run holds the candle lock, which the final checks also take, so every refill pull created since the
    run started is this run's. Complete pulls are listed as pulls, known failed attempts as failed_pulls; an
    unreadable pull.json is not listed (fail closed: the user reconciles)."""
    dirs = refill_pulls_after(roots, run_start)
    done = [d for d in dirs if _pull_complete(roots.candles / d)]
    failed = [d for d in dirs if d not in done and failed_attempt(roots.candles / d)]
    t = _now_utc(now)
    return _create_plain(roots.requests / "refills" / f"outstanding_{_stamp(t)}.json", _json_bytes(
        {"schema": SCHEMA, "study": ddc.STUDY_ID, "kind": "outstanding_refill", "deferral": None,
         "refill": [utc_iso(refill[0]), utc_iso(refill[1])], "pulls": sorted(done), "failed_pulls": sorted(failed),
         "note": "recorded by the refill run itself (before the initial final check)", "cleared_utc": utc_iso(t)}))


def failed_attempt(d: Path) -> bool:
    """A refill pull that is known not to be evidence (review 6 MAJOR 3): its pull.json is absent (creation
    interrupted before it) or readable and says failed, with this study's refill origin. An unreadable pull.json
    is not known to be either, so it is refused (fail closed)."""
    f = d / PULL_FILE
    if not _exists(f):
        return True
    try:
        doc = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return doc.get("status") == "failed" and doc.get("origin") == REFILL_ORIGIN


def _pull_complete(d: Path) -> bool:
    try:
        doc = json.loads((d / PULL_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return doc.get("status") == "complete" and bool(doc.get("finished_utc"))


@_locked(0)
def clear_refill_deferral(roots: Roots, name: str, *, pulls: list[str], note: str, now: datetime,
                          partial: bool = False, failed_pulls: list[str] | None = None) -> Path:
    """The operator's record that a deferred refill was handled (decision Y7, manual): after collecting the range
    again with `lt-fwd2-collect --refill-start/--refill-end` (in one or more ranges), the operator names the
    deferral and the refill pulls that answer it, or none with a note (e.g. no longer needed). Each pull must be
    a complete (not failed) refill pull of this study made after the deferral (review 4 MINOR 1). Create-new;
    never changed. `partial`: a progress record of the pulls of one piece of a range collected in several pieces
    (`progress_<deferral>_<stamp>.json`, any number, at least one pull each); it accounts for those pulls but
    does not clear the deferral, so the next piece can be collected (review 4 MAJOR 1). `failed_pulls`: refill
    pulls of this study made after the deferral that did not complete (failed, or left unfinished by a stopped
    run, none running now); they are listed as failed attempts, so the final-refill accounting can explain them,
    and are never evidence of a collection (review 5 MAJOR 2)."""
    failed_pulls = failed_pulls or []
    now = _now_utc(now)
    match = [(f, doc) for f, doc in refill_deferrals(roots) if f.name == name]
    if not match:
        raise RecorderError(f"no refill deferral record named {name}")
    f, doc = match[0]
    if not note.strip():
        raise RecorderError("a clear record needs a note (what was collected again, or why nothing is needed)")
    if _is_file(clear_record(roots, f)):
        raise RecorderError(f"{name} is already cleared")
    if partial and not pulls and not failed_pulls:
        raise RecorderError("a partial (progress) record names at least one pull")
    if set(pulls) & set(failed_pulls):
        raise RecorderError("a pull is either complete evidence or a failed attempt, not both")
    deferred = _parse(doc["deferred_utc"])
    for p in pulls:
        d = roots.candles / p
        if _PULL_DIR.match(p) is None or not _pull_complete(d):
            raise RecorderError(f"{p}: not a complete pull under {roots.candles} (a failed pull answers nothing)")
        if _read_json(d / PULL_FILE).get("origin") != REFILL_ORIGIN or _pull_created(p) < deferred:
            raise RecorderError(f"{p}: not a refill pull of this study made after the deferral")
    for p in failed_pulls:
        d = roots.candles / p
        if _PULL_DIR.match(p) is None or not _is_dir(d) or _pull_created(p) < deferred:
            raise RecorderError(f"{p}: not a pull under {roots.candles} made after the deferral")
        if not failed_attempt(d):
            raise RecorderError(f"{p}: not a failed attempt (pull.json must say failed with this study's refill "
                                "origin, or be absent; an unreadable one is refused)")
    body = {"schema": SCHEMA, "study": ddc.STUDY_ID, "deferral": f.name, "refill": doc["refill"],
            "pulls": sorted(pulls), "failed_pulls": sorted(failed_pulls), "note": note,
            "cleared_utc": utc_iso(now)}
    if partial:
        return _create_plain(roots.requests / "refills" / f"progress_{f.stem}_{_stamp(now)}.json",
                             _json_bytes(body | {"kind": "refill_deferral_progress"}))
    try:
        return _create_plain(clear_record(roots, f), _json_bytes(body | {"kind": "refill_deferral_cleared"}))
    except FileExistsError as exc:
        raise RecorderError(f"{name} is already cleared") from exc




class CandleAdmission(requests.Session):
    """The admission device of every candle request of one run (9.1): before each request the blocked windows
    and the run limit are checked, at least CANDLE_MIN_GAP s since the previous request and the sliding window
    CANDLE_WINDOW are kept (waiting if needed), and the request is recorded in the day budget; after it the
    status and `Remaining-Req` are recorded. HTTP 429 or sec = 0 ends the run: every later request of it raises
    RateLimited (the candle client runs with max_retries=0, so nothing is retried in the run). `inner`: the
    session that sends (a synthetic one in fixture mode); default this session."""

    def __init__(self, roots: Roots, kind: str, *, utcnow: Callable[[], datetime], deadline: datetime | None,
                 sleep: Callable[[float], None], monotonic: Callable[[], float],
                 inner: requests.Session | None = None):
        super().__init__()
        self.budget = RequestBudget(roots, utcnow=utcnow)
        self.kind, self.utcnow, self.deadline = kind, utcnow, deadline
        self.sleep, self.monotonic, self.inner = sleep, monotonic, inner
        self.limiter = SlidingWindowLimiter(CANDLE_WINDOW, clock=monotonic, sleep=sleep)
        self.last: float | None = None
        self.ended: str | None = None
        self.refill: tuple[datetime, datetime] | None = None  # set by collect: the refill range it serves
        self.sent = 0

    def request(self, method, url, *args, **kwargs):  # type: ignore[no-untyped-def,override]
        if self.ended is not None:
            raise RateLimited(f"{self.ended} earlier in this run: the run ends, nothing is sent again in it (9.1)")
        if self.last is not None and (wait := self.last + CANDLE_MIN_GAP - self.monotonic()) > 0:
            self.sleep(wait)
        self.limiter.acquire()
        while (wait := self.journal_wait(_now_utc(self.utcnow()))) > 0:  # the earlier runs of the day too
            self.sleep(wait)
        self.check_time(_now_utc(self.utcnow()))
        stamp = self.budget.take(self.kind, method, url, kwargs.get("params"), refill=self.refill)
        try:  # Y15: the clock again after the reservation write, just before the send
            self.check_time(_now_utc(self.utcnow()))
            if self.journal_wait(_now_utc(self.utcnow()), skip=stamp) > 0:
                raise RecorderError(f"the previous candle request answered less than {CANDLE_MIN_GAP} s ago")
            self.check_time(_now_utc(self.utcnow()))  # after the journal read: nothing read between it and the send
        except RecorderError as exc:
            self.budget.result(stamp, self.kind, None, None, f"not sent: {exc}")
            raise
        self.last = self.monotonic()
        self.sent += 1
        send = self.inner.request if self.inner is not None else super().request
        kwargs["allow_redirects"] = False  # a redirect would be a second request outside the device (MAJOR 5)
        try:
            resp = send(method, url, *args, **kwargs)
        except requests.RequestException as exc:
            self.budget.result(stamp, self.kind, None, None, f"{type(exc).__name__}: {exc}")
            raise
        remaining = resp.headers.get("Remaining-Req")
        self.budget.result(stamp, self.kind, resp.status_code, remaining)
        self.ended = rate_limited(resp.status_code, remaining_sec(remaining))
        return resp

    def check_time(self, now: datetime) -> None:
        """Blocked windows and the run limit, each with its Y15 margin."""
        check_collect_time(now)
        check_collect_time(now + WINDOW_MARGIN)
        if self.deadline is not None and now >= self.deadline - RUN_MARGIN:
            raise RecorderError(f"run limit: no request after {utc_iso(self.deadline - RUN_MARGIN)} (start + 1 h "
                                "less the Y15 margin, 9.2)")

    def journal_wait(self, now: datetime, skip: str | None = None) -> float:
        """Seconds to wait so that the day's journaled candle requests (every run) keep the 0.5 s gap and the
        window (2, 1.0) (review 1 MAJOR 2), measured from each request's response record, which is after its
        actual send (Y15, review 7 MAJOR 4). `skip`: the stamp of the request being sent now."""
        sends = self.budget.candle_sends(now, skip=skip)
        waits = [0.0]
        if sends:
            waits.append((sends[-1] - now).total_seconds() + CANDLE_MIN_GAP)
        (n, per), = CANDLE_WINDOW
        if len(sends) >= n:
            waits.append((sends[-n] - now).total_seconds() + per)
        return max(waits)


class NoRedirectSession(requests.Session):
    """The snapshot session: no redirect is followed, so one call is one request (review 1 MAJOR 5)."""

    def request(self, method, url, *args, **kwargs):  # type: ignore[no-untyped-def,override]
        kwargs["allow_redirects"] = False
        return super().request(method, url, *args, **kwargs)


def admitted_candle_client(roots: Roots, kind: str, *, timeout: float, user_agent: str,
                           utcnow: Callable[[], datetime], deadline: datetime | None,
                           sleep: Callable[[float], None] = time.sleep,
                           monotonic: Callable[[], float] = time.monotonic,
                           inner: requests.Session | None = None) -> UpbitCandleClient:
    """A candle client whose every request passes the admission device; no same-run retry (max_retries=0).
    HttpClient with a given session mounts no retry adapter and sends no Origin header. Fixture-mode roots need
    the synthetic `inner` session: a fixture run never sends a real request (review 4 BLOCKER 1)."""
    if roots.mode == "fixture" and inner is None:
        raise RecorderError("fixture mode is offline: the candle client needs the synthetic session (--source "
                            "fixture); nothing requested")
    session = CandleAdmission(roots, kind, utcnow=utcnow, deadline=deadline, sleep=sleep, monotonic=monotonic,
                              inner=inner)
    return UpbitCandleClient(HttpClient(REST_BASE_URL, timeout=timeout, retries=0, user_agent=user_agent,
                                        session=session), max_retries=0, sleep=sleep, utcnow=utcnow)


# --- order-book snapshot --------------------------------------------------------------------------------------

def parse_orderbook(body: bytes) -> dict[str, Any]:
    """Best bid / ask and the server time of a REST /v1/orderbook response. UNVERIFIED: the structure (a list
    of one object with market, timestamp in ms and orderbook_units[0].bid_price / ask_price) follows the
    documentation and the verified WebSocket message, not a stored real REST response; the body is kept as
    received so it can be parsed again once a real response has been checked (CLAUDE.md rule 5)."""
    try:
        doc = json.loads(body.decode("utf-8"), parse_float=Decimal, parse_int=Decimal)
    except InvalidOperation as exc:  # a number beyond Decimal's exponent range, e.g. 1e1000000000000000000
        raise RecorderError("orderbook response has a number out of range") from exc
    if not isinstance(doc, list) or len(doc) != 1 or not isinstance(doc[0], dict):
        raise RecorderError("orderbook response is not a list of one object")
    o = doc[0]
    units = o.get("orderbook_units")
    if o.get("market") != lf.MARKET or not isinstance(units, list) or not units or not isinstance(units[0], dict):
        raise RecorderError("orderbook response lacks market or orderbook_units")
    bid, ask, ts = units[0].get("bid_price"), units[0].get("ask_price"), o.get("timestamp")
    if not all(isinstance(v, Decimal) and v > 0 for v in (bid, ask, ts)):
        raise RecorderError("orderbook best bid, best ask or timestamp is missing or not positive")
    assert isinstance(ts, Decimal)
    if not ts.is_finite() or ts >= MAX_SERVER_MS:  # checked before int(): 1e5000 would not serialize (R15 MINOR 1)
        raise RecorderError("orderbook timestamp is out of range")
    return {"best_bid": str(bid), "best_ask": str(ask), "server_ms": int(ts)}


MAX_SERVER_MS = Decimal(253402300800000)  # 10000-01-01T00:00:00Z in ms: no datetime reaches it
STOP_STATUSES = (401, 403, 451)  # CLAUDE.md: never retried; the step stops at once


def snapshot_valid(server_ms: int, date: datetime) -> bool:
    """Server time in [date 00:59:00.000, date 00:59:59.999] UTC."""
    t = datetime.fromtimestamp(server_ms / 1000, UTC)
    return t.date() == date.date() and (t.hour, t.minute) == SNAPSHOT_MINUTE


def take_snapshot(client: HttpClient, roots: Roots, *, utcnow: Callable[[], datetime]) -> tuple[Path, dict[str, Any]]:
    """One GET /v1/orderbook?markets=KRW-BTC, recorded first in the day budget (kind snapshot); the body and its
    meta are written whatever the outcome. A transport failure (timeout, connection; no HTTP status) is written
    as a meta record with `transport_error` and no body file: it is not retried in the same slot, and
    snapshot_window moves on to the next slot. HTTP 429 or `Remaining-Req` sec = 0 makes the attempt a failure
    (`rate_limited`, never valid) and nothing is sent again in that slot (9.1)."""
    budget = RequestBudget(roots, utcnow=utcnow)
    req = budget.take("snapshot", "GET", ORDERBOOK_PATH, {"markets": lf.MARKET})
    sent = _now_utc(utcnow())  # Y15: after the slot claim and the reservation writes, just before the send
    if (sent.hour, sent.minute) != SNAPSHOT_MINUTE or sent.second * 1_000_000 + sent.microsecond >= (
            60 * 1_000_000 - SNAPSHOT_MARGIN // timedelta(microseconds=1)):
        budget.result(req, "snapshot", None, None, "not sent: past 00:59 less the Y15 margin")
        raise SnapshotTooLate(f"{utc_iso(sent)}: past 00:59:58 UTC (Y15); not sent")
    if has_valid_snapshot(roots, sent):  # another process stored one meanwhile: stop after success (9.2)
        budget.result(req, "snapshot", None, None, "not sent: the date has a valid snapshot")
        raise SnapshotTooLate(f"{utc_iso(sent)}: the date already has a valid snapshot (review 12 MINOR 1); not sent")
    sent = _now_utc(utcnow())  # after that read too (review 13 MINOR 1)
    if (sent.hour, sent.minute) != SNAPSHOT_MINUTE or sent.second * 1_000_000 + sent.microsecond >= (
            60 * 1_000_000 - SNAPSHOT_MARGIN // timedelta(microseconds=1)):
        budget.result(req, "snapshot", None, None, "not sent: past 00:59 less the Y15 margin")
        raise SnapshotTooLate(f"{utc_iso(sent)}: past 00:59:58 UTC (Y15); not sent")
    meta: dict[str, Any] = {"schema": SCHEMA, "kind": "orderbook_snapshot", "mode": roots.mode,
                            "url": ORDERBOOK_PATH, "params": {"markets": lf.MARKET}, "sent_utc": utc_iso(sent),
                            "body_sha256": None, "parsed": None, "parse_error": None, "valid": False,
                            "remaining_req": None, "rate_limited": None,
                            "structure": "UNVERIFIED (documentation and WebSocket message; no stored REST capture)"}
    try:
        resp = client.request("GET", ORDERBOOK_PATH, params={"markets": lf.MARKET})
    except NetworkError as exc:
        budget.result(req, "snapshot", None, None, str(exc))
        received = _now_utc(utcnow())
        meta |= {"received_utc": utc_iso(received), "status_code": None, "server_date": None,
                 "transport_error": str(exc)}
        path = _create(roots.orderbook / received.strftime("%Y-%m-%d") / f"{_stamp(received)}.json",
                       _json_bytes(meta))
        return path, meta
    remaining = resp.headers.get("Remaining-Req")
    budget.result(req, "snapshot", resp.status_code, remaining)
    received = _now_utc(utcnow())
    body = bytes(resp.content or b"")
    meta |= {"received_utc": utc_iso(received), "status_code": resp.status_code,
             "server_date": resp.headers.get("Date"), "remaining_req": remaining,
             "rate_limited": rate_limited(resp.status_code, remaining_sec(remaining))}
    day_dir = roots.orderbook / received.strftime("%Y-%m-%d")
    stamp = _stamp(received)
    body_path = _create(day_dir / f"{stamp}.body", body)
    meta["body_sha256"] = sha256_file(body_path)
    if resp.status_code == 200:
        try:
            meta["parsed"] = parse_orderbook(body)
            meta["valid"] = snapshot_valid(meta["parsed"]["server_ms"], sent) and meta["rate_limited"] is None
        except (RecorderError, ValueError, UnicodeDecodeError, OverflowError, OSError) as exc:  # R14 MINOR 1
            meta["parse_error"] = f"{type(exc).__name__}: {exc}"
    meta_path = _create(day_dir / f"{stamp}.json", _json_bytes(meta))
    return meta_path, meta


class SnapshotTooLate(RecorderError):
    """The writes before a snapshot request ended past 00:59 less the Y15 margin: nothing was sent."""


def has_valid_snapshot(roots: Roots, date: datetime) -> bool:
    return any(_read_json(f).get("valid") is True
               for f in _files(roots.orderbook / date.strftime("%Y-%m-%d"), "*.json"))


@_locked(1)
def snapshot_window(client: HttpClient, roots: Roots, *, utcnow: Callable[[], datetime],
                    sleep: Callable[[float], None], attempts_at: tuple[int, ...] = SNAPSHOT_SLOTS
                    ) -> list[dict[str, Any]]:
    """Attempts at 00:59:10, :30 and :50 UTC (local clock) until one is valid (9.2). Refuses outside
    00:58-00:59. At most one request per slot. The slot is chosen again from the clock before every request,
    also after a wait: a wait that ends late (a slow sleep, a suspended PC) takes only the latest slot that has
    passed, and nothing is requested once the minute 00:59 of that date is over. A transport failure, HTTP 429
    or sec = 0 is recorded and the next slot is tried; HTTP 401, 403 and 451 stop at once. A deferral by the
    day budget (BudgetDeferred) ends the window."""
    now = _now_utc(utcnow())
    if (now.hour, now.minute) not in ((0, 58), SNAPSHOT_MINUTE):
        raise RecorderError(f"snapshot runs at 00:58-00:59 UTC, not {utc_iso(now)}")
    base = now.replace(minute=59, second=0, microsecond=0)
    slots = [base + timedelta(seconds=sec) for sec in attempts_at]
    claims = RequestBudget(roots, utcnow=utcnow).day_dir(base)

    def claim_of(t: datetime) -> Path:
        return claims / f"slot_{t.strftime('%H%M%S')}.json"

    # a slot is claimed on disk before its request, so a restarted process never sends in it again (MAJOR 6)
    if has_valid_snapshot(roots, base):
        return []  # the date has its valid snapshot: a restarted window sends nothing (review 2 MINOR 1)
    claimed = [t for t in slots if _is_file(claim_of(t))]
    used: set[datetime] = {t for t in slots if claimed and t <= max(claimed)}
    out = []
    while True:
        now = _now_utc(utcnow())
        if now >= base + timedelta(minutes=1) - SNAPSHOT_MARGIN:  # Y15
            break
        passed = [t for t in slots if t <= now and t not in used]
        if not passed:
            ahead = [t for t in slots if t > now and t not in used]
            if not ahead:
                break
            sleep((ahead[0] - now).total_seconds())
            continue  # re-check the clock after waking (R1)
        used.update(t for t in slots if t <= max(passed))  # the latest passed slot only, never a burst
        if has_valid_snapshot(roots, base):  # another process got it meanwhile: stop after success (review 11 MINOR 1)
            break
        try:
            _create_plain(claim_of(max(passed)), _json_bytes({"schema": SCHEMA, "study": ddc.STUDY_ID,
                                                              "kind": "snapshot_slot", "slot_utc": utc_iso(max(passed)),
                                                              "claimed_utc": utc_iso(now), "pid": os.getpid()}))
        except FileExistsError:
            continue  # another process took this slot
        try:
            out.append(take_snapshot(client, roots, utcnow=utcnow)[1])
        except SnapshotTooLate:
            break
        if out[-1]["status_code"] in STOP_STATUSES:
            raise RecorderError(f"HTTP {out[-1]['status_code']} from {ORDERBOOK_PATH}: stopped, not retried "
                                "(the response is kept; the cause is not assumed)")
        if out[-1]["valid"]:
            break
    return out


# --- candles --------------------------------------------------------------------------------------------------

def collect_plan(now: datetime, *, readiness: datetime | None = None,
                 refill: tuple[datetime, datetime] | None = None) -> list[dict[str, Any]]:
    """The two pulls of one collect run: confirmed daily and hourly buckets up to the current bucket (DDC-20 has
    no price lookback, 9.3). `readiness` R: the readiness collection, both intervals over
    [R - 30 d - margin, R) (9.3; collector check only, its prices are never a signal or a result). `refill`
    [start, end) (whole UTC days): a re-collection of a period a check found missing (stop rule 1), both
    intervals over that period only."""
    now = _now_utc(now)
    if readiness is not None:
        if refill is not None:
            raise RecorderError("a readiness collection is not a refill")
        r = readiness
        if r.tzinfo is None or r != _day0(r):
            raise RecorderError("R is a whole UTC day")
        if now < r + timedelta(minutes=5):
            raise RecorderError(f"the readiness collection runs after {utc_iso(r + timedelta(minutes=5))}")
        lo = r - (dev.READINESS_DAYS + READINESS_MARGIN_DAYS) * lf.DAY
        return [{"interval": "day", "start": lo, "end": r}, {"interval": "hour", "start": lo, "end": r}]
    if refill is not None:
        lo, hi = refill
        if lo.tzinfo is None or hi.tzinfo is None or lo != lo.replace(hour=0, minute=0, second=0, microsecond=0) \
                or hi != hi.replace(hour=0, minute=0, second=0, microsecond=0) or not lo < hi:
            raise RecorderError("a refill range is whole UTC days with start < end")
        hi = min(hi, now.replace(hour=0, minute=0, second=0, microsecond=0))
        if not lo < hi:
            raise RecorderError("the refill range has no completed day yet")
        return [{"interval": "day", "start": lo, "end": hi}, {"interval": "hour", "start": lo, "end": hi}]
    day_end = now.replace(hour=0, minute=0, second=0, microsecond=0)
    hour_end = now.replace(minute=0, second=0, microsecond=0)
    return [{"interval": "day", "start": day_end - DAILY_RECENT_DAYS * lf.DAY, "end": day_end},
            {"interval": "hour", "start": hour_end - timedelta(hours=HOURLY_RECENT_HOURS), "end": hour_end}]


def check_collect_time(now: datetime, *, daily: bool = False) -> None:
    """Blocked windows (00:00-00:05 UTC, the first 3 minutes of an hour) for every request; a daily collection
    also waits for 01:05 UTC, after the E0 bar and M_k are confirmed."""
    now = _now_utc(now)
    if in_forbidden_window(now):
        raise RecorderError(f"{utc_iso(now)} is in a blocked window (00:00-00:05 UTC or the first 3 minutes of "
                            "an hour)")
    if daily and now < now.replace(hour=0, minute=0, second=0, microsecond=0) + RECORD_NOT_BEFORE:
        raise RecorderError(f"a daily collection runs after 01:05 UTC, not {utc_iso(now)}")


def pages_needed(plan: dict[str, Any], page_count: int = 200) -> int:
    """Pages a pull may need: one per page_count buckets, plus one (a page can end exactly at the start)."""
    step = lf.DAY if plan["interval"] == "day" else timedelta(hours=1)
    return -(-((plan["end"] - plan["start"]) // step) // page_count) + 1


def daily_reserve() -> int:
    """Requests the day budget keeps for the regular and the retry daily collection (two runs of the regular
    plan; the plan's page counts do not depend on the time)."""
    plan = collect_plan(datetime(2026, 1, 1, 2, 20, tzinfo=UTC))
    return 2 * sum(pages_needed(p) for p in plan)


# the largest refill: it always fits a UTC day after the retry slot, once the snapshots and the daily plan ran
MAX_REFILL = DAY_BUDGET - SNAPSHOT_RESERVE - daily_reserve()


def daily_slot(roots: Roots, now: datetime) -> str:
    """The daily run's slot (9.2): "regular" in [02:20, 03:20) UTC; "retry" in [14:20, 15:20) UTC, only when the
    mode's study folder has no daily hash file of that UTC day. Any other time is refused."""
    now = _now_utc(now)
    day = _day0(now)
    if day + DAILY_SLOT <= now < day + DAILY_SLOT + RUN_LIMIT:
        return "regular"
    if day + RETRY_SLOT <= now < day + RETRY_SLOT + RUN_LIMIT:
        if _files(roots.study / "hashes" / day.strftime("%Y-%m-%d"), "daily_hashes_*.json"):
            raise RecorderError("the retry slot runs only when the day has no daily hash file; this day has one")
        return "retry"
    raise RecorderError(f"the daily run starts in [02:20, 03:20) or, without a daily hash file that day, "
                        f"[14:20, 15:20) UTC, not {utc_iso(now)}")


def journal_dir(roots: Roots, mirror: Path) -> Path:
    return mirror / roots.study.name / "journal"


def _journaled(roots_at: int) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """A study command (D22): in study mode it needs the hash mirror; with a mirror it refuses on restore
    evidence first, then journals every create-once study file it writes. A command called inside another
    (the weekly check inside a record run) uses the outer journal."""
    def wrap(fn: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(fn)
        def run(*args: Any, **kwargs: Any) -> Any:
            if _JOURNAL.get() is not None:
                return fn(*args, **kwargs)
            roots: Roots = args[roots_at]
            mirror = kwargs.get("hash_mirror")
            if roots.mode == "study" and mirror is None:
                raise RecorderError("study commands need the hash mirror (--hash-mirror or "
                                    "$MONEYLAB_LT_FWD2_HASH_MIRROR): its journal is the evidence outside the "
                                    "study folder (D22)")
            if mirror is None:
                return fn(*args, **kwargs)
            _refuse_rollback(roots, mirror)
            token = _JOURNAL.set((roots.study, journal_dir(roots, mirror)))
            try:
                return fn(*args, **kwargs)
            finally:
                _JOURNAL.reset(token)
        return run
    return wrap


def journal_problems(roots: Roots, mirror: Path) -> list[str]:
    """Journal copies whose study file is missing or has other bytes: the study folder was restored or changed
    on its own (or a run was killed between the two writes; the user reconciles either way)."""
    base = journal_dir(roots, mirror)
    out = []
    for m in _files(base):  # strict: a directory that cannot be listed stops the command (review 18)
        if m.name.startswith(".") and m.name.endswith(TMP_SUFFIX):
            continue  # an unpublished temp file of the atomic writer (killed mid-write), not a journal record
        f = roots.study / m.relative_to(base)
        if not _is_file(f):
            out.append(f"{_rel(f, roots)}: in the journal, not in the study folder (journal)")
        elif f.read_bytes() != m.read_bytes():
            out.append(f"{_rel(f, roots)}: differs from its journal copy (journal)")
    return out


@_locked(0)
@_journaled(0)
def create_start(roots: Roots, r_day: datetime, *, now: datetime, code_commit: str,
                 hash_mirror: Path | None = None) -> Path:
    """See _create_start; a study command (D22): in study mode it needs the hash mirror, refuses on restore
    evidence (a journaled start.json the study folder lacks) and journals the start record (review 17)."""
    return _create_start(roots, r_day, now=now, code_commit=code_commit)


def request_kind(roots: Roots, *, readiness: datetime | None = None,
                  refill: tuple[datetime, datetime] | None = None) -> str:
    """The budget priority of a collection (9.1): the regular daily collection is "daily"; a refill that
    overlaps the check window of a pending risk stop's confirmation check (its Monday's weekly window, or the
    final window) is "risk_refill"; any other refill and the readiness collection are "other" (review 1
    MAJOR 4: a refill of unrelated dates does not take the risk confirmation's priority)."""
    if refill is None:
        return "other" if readiness is not None else "daily"
    if any(refill[0] < hi and lo < refill[1] for lo, hi in pending_risk_windows(roots)):
        return "risk_refill"
    return "other"


def pending_risk_windows(roots: Roots) -> list[tuple[datetime, datetime]]:
    """The check windows of the pending risk stops' confirmation checks (their Monday's weekly window, or the
    final window). The trial and the study share the real candles, request budget and lock (Y1), so either
    real mode sees the pending confirmations of both (review 5 MAJOR 1); the fixture only its own."""
    modes = ("trial", "study") if roots.mode in ("trial", "study") else (roots.mode,)
    return [w for m in modes for w in _own_pending_windows(Roots(roots.raw, roots.processed, m))]


def _own_pending_windows(roots: Roots) -> list[tuple[datetime, datetime]]:
    if not _is_file(roots.study / "start.json"):
        return []
    cal = load_start(roots)[1]
    out = []
    for v in _candidate_states(roots).values():
        if v is None or v[1].risk != lf.RISK_STOP_PENDING or v[1].risk_check is None:
            continue
        check = str(v[1].risk_check)
        try:
            out.append(dev.final_window(cal) if check == "final" else dev.weekly_window(cal, _parse(check)))
        except lf.LtFwdError:  # not a weekly check Monday: no weekly check decides it
            continue
    return out


def check_mode_after_start(roots: Roots, *, readiness: datetime | None) -> None:
    """Once the study's start record exists (R), the trial (the DRY_RUN before R) collects nothing and no
    readiness collection runs in either real mode: they share the real candles and budget with the study and
    would take its priority room or enter its data set (user decision 2026-12-28 after review 6 MAJOR 1, 2)."""
    study_start = Roots(roots.raw, roots.processed, "study").study / "start.json"
    if roots.mode not in ("trial", "study") or not _is_file(study_start):
        return
    if roots.mode == "trial":
        raise RecorderError("the study has started (its start record exists): the trial collects nothing more; "
                            "nothing recorded or requested")
    if readiness is not None:
        raise RecorderError("the study has started: no readiness collection after its start record; nothing "
                            "recorded or requested")


def check_refill_priority(roots: Roots, kind: str, refill: tuple[datetime, datetime] | None) -> None:
    """9.1, risk-confirmation refills ahead of ordinary ones (user decision 2026-12-28, option (a) after review 4
    MAJOR 4): while a risk stop's confirmation is pending, an ordinary refill (one outside every pending check
    window) is refused before any request or record. The operator still chooses when and which ranges to collect;
    the refused range waits until no risk stop is pending. Nothing a pending check needs is refused: a refill
    overlapping its window is risk_refill, and an ordinary deferral outside it does not block that check."""
    if refill is not None and kind == "other" and (windows := pending_risk_windows(roots)):
        raise RecorderError("a risk stop's confirmation is pending (check window "
                            f"{', '.join(f'[{utc_iso(lo)}, {utc_iso(hi)})' for lo, hi in windows)}): an ordinary "
                            "refill outside it waits until no risk stop is pending (9.1); nothing recorded or "
                            "requested")


@_locked(1)
@_journaled(1)
def collect(client: UpbitCandleClient, roots: Roots, *, now: datetime, max_pages: int,
            utcnow: Callable[[], datetime], readiness: datetime | None = None,
            refill: tuple[datetime, datetime] | None = None, hash_mirror: Path | None = None
            ) -> list[dict[str, Any]]:
    """The daily collection, the readiness collection (`readiness` R) or one refill. One candle run at a time
    (CandleRunLock). The plan's pages must fit the day budget at the collection's priority before any request
    (else BudgetDeferred, recorded). A refill after the final check runs under the study lock from the state
    check to its done record, so the final recheck and the final report cannot run while it is open."""
    check_collect_time(now, daily=readiness is None and refill is None)
    if _is_file(roots.study / "start.json") and now >= load_start(roots)[1].j0 + FINAL_AFTER \
            and (problem := boundary_problem(roots, hash_mirror)):
        raise RecorderError(problem)
    kind = request_kind(roots, readiness=readiness, refill=refill)
    session = getattr(getattr(client, "http", None), "session", None)
    if not isinstance(session, CandleAdmission):  # every candle request passes the device (9.1, review 4 MAJOR 2)
        raise RecorderError("the candle client must be admitted_candle_client(...): every request passes the "
                            "admission device and the day budget (9.1)")
    if session.budget.roots.requests.absolute() != roots.requests.absolute():
        raise RecorderError(f"the candle client's budget is {session.budget.roots.requests}, not this collection's "
                            f"{roots.requests}")
    if session.kind != kind:
        raise RecorderError(f"the candle client admits {session.kind} requests; this collection is {kind}")
    check_refill_priority(roots, kind, refill)
    session.refill = refill
    with CandleRunLock(roots):
        # inside the lock the study start also takes: it cannot be created between this check and the
        # requests (review 7 MAJOR 1)
        check_mode_after_start(roots, readiness=readiness)
        if refill is not None and _is_file(roots.study / "start.json") \
                and latest_quality(roots, "final", "final") is not None:
            with StudyLock(roots):
                return _collect(client, roots, now=now, max_pages=max_pages, utcnow=utcnow, kind=kind,
                                readiness=readiness, refill=refill)
        return _collect(client, roots, now=now, max_pages=max_pages, utcnow=utcnow, kind=kind,
                        readiness=readiness, refill=refill)


def _collect(client: UpbitCandleClient, roots: Roots, *, now: datetime, max_pages: int,
             utcnow: Callable[[], datetime], kind: str, readiness: datetime | None = None,
             refill: tuple[datetime, datetime] | None = None) -> list[dict[str, Any]]:
    state = final_collection_state(roots, load_start(roots)[1]) if _is_file(roots.study / "start.json") else None
    if state is not None and (state != FINAL_REFILL_OPEN or refill is None):
        raise RecorderError("the final check has started: nothing more is collected for this study (the one "
                            "exception is a single --refill for a pending risk confirmation, not yet used)")
    plans = collect_plan(now, readiness=readiness, refill=refill)
    short = [f"{p['interval']} needs {pages_needed(p)}" for p in plans if pages_needed(p) > max_pages]
    if short:
        raise RecorderError(f"--max-pages {max_pages} is too small ({', '.join(short)} pages); nothing requested")
    RequestBudget(roots, utcnow=utcnow).admit(kind, sum(pages_needed(p) for p in plans), refill=refill)
    provenance = "fixture" if roots.mode == "fixture" else "real"
    if state == FINAL_REFILL_OPEN:  # consume the one permitted final re-collection before any request
        assert refill is not None
        try:  # one fixed create-new name per study: two overlapping invocations cannot both reserve
            _create(roots.study / "quality" / "final" / REFILL_SLOT, _json_bytes({"reserved_utc": utc_iso(now)}))
        except FileExistsError as exc:
            raise RecorderError("the final re-collection is already reserved (once only)") from exc
        _create(roots.study / "quality" / "final" / f"{REFILL_RESERVED}_{_stamp(now)}.json", _json_bytes(
            {"schema": SCHEMA, "study": ddc.STUDY_ID, "kind": REFILL_RESERVED, "reserved_utc": utc_iso(now),
             "range": [utc_iso(refill[0]), utc_iso(refill[1])]}))
    out = []
    # every refill run before the initial final check: the record is written when any of its pulls was created at
    # or after the final-collection time, whenever the run started (review 13 MAJOR 1)
    outstanding = state is None and refill is not None and _is_file(roots.study / "start.json")
    try:
        for p in plans:
            pull, store = pull_to_store(client, roots.candles, lf.MARKET, p["interval"], p["start"], p["end"],
                                        provenance=provenance,
                                        origin=f"{ddc.STUDY_ID} {'refill' if refill else ('readiness' if readiness else 'collect')}",
                                        max_pages=max_pages, utcnow=utcnow)
            out.append({"interval": p["interval"], "dir": store.dir.name, "candles": len(pull.candles)})
        session = getattr(getattr(client, "http", None), "session", None)
        if isinstance(session, CandleAdmission) and session.ended is not None:
            # the pages are kept, but a run that saw 429 or sec = 0 is a failed collection (9.1, review 1 MAJOR
            # 1), with no done record: a final re-collection stopped this way is left unresolved for the user
            # (FINAL_REFILL_UNRESOLVED, as one stopped by a transport error; review 2 MAJOR 4)
            raise RateLimited(f"{session.ended} in this run: the collection failed (its pages are kept)")
    finally:
        if outstanding:
            assert refill is not None
            threshold = load_start(roots)[1].j0 + FINAL_AFTER
            if any(_pull_created(d) >= threshold for d in refill_pulls_after(roots, now)):
                write_outstanding_record(roots, now, refill, utcnow())
    if state == FINAL_REFILL_OPEN:
        _create(roots.study / "quality" / "final" / f"{REFILL_DONE}_{_stamp(now)}.json", _json_bytes(
            {"schema": SCHEMA, "study": ddc.STUDY_ID, "kind": REFILL_DONE, "pulls": [
                {"dir": o["dir"], "interval": o["interval"],
                 "pull_json_sha256": sha256_file(roots.candles / o["dir"] / PULL_FILE)} for o in out]}))
    return out


def read_pull(pull_dir: Path) -> tuple[dict[str, Any], list[Bar], str]:
    """(pull.json, its closed candles as bars, SHA-256 of pull.json): verify, then replay the stored pages
    with the stored settings, as export_bars does. A pull that does not verify is refused."""
    rep = verify_candle_pull(pull_dir)
    if not rep.ok:
        raise RecorderError(f"{pull_dir.name}: candles-verify failed: {rep.problems}")
    doc = json.loads((pull_dir / PULL_FILE).read_text(encoding="utf-8"))
    metas = [json.loads((pull_dir / "pages" / f"{p['index']:04d}.meta.json").read_text(encoding="utf-8"))
             for p in doc["pages"]]
    replay = pull_candles(StoredPageClient(pull_dir, metas), doc["market"], doc["interval"],  # type: ignore[arg-type]
                          datetime.fromisoformat(doc["requested_start"].replace("Z", "+00:00")),
                          datetime.fromisoformat(doc["requested_end"].replace("Z", "+00:00")),
                          **{k: doc["settings"][k] for k in SETTING_KEYS})
    return doc, [candle_to_bar(c) for c in replay.candles], sha256_file(pull_dir / PULL_FILE)


_PULL_DIR = re.compile(r"^(day|hour)_KRW-BTC_(\d{8}T\d{6})(\d{6})?Z$")  # candle_store names, with microseconds


def _pull_created(name: str) -> datetime:
    m = _PULL_DIR.match(name)
    assert m is not None
    return datetime.strptime(m.group(2) + (m.group(3) or "000000"), "%Y%m%dT%H%M%S%f").replace(tzinfo=UTC)


@dataclass
class Inputs:
    daily: BarSeries
    hourly: BarSeries
    pulls: list[dict[str, Any]]  # name, interval, pull_json_sha256, candles
    conflicts: list[str]  # "<interval> <start>": different values in two pulls, left out (decision D7)
    excluded: list[dict[str, Any]]  # pull directories not used, with the reason (kept on disk as evidence)


def _bar_valid(b: Bar) -> bool:
    return 0 < b.low <= min(b.open, b.close) and max(b.open, b.close) <= b.high


def load_inputs(roots: Roots, *, before: datetime, only: set[str] | None = None) -> Inputs:
    """Every complete pull under the study's candle root that finished before `before` and matches the mode's
    provenance, merged by bucket. Identical duplicates collapse; a bucket whose pulls disagree, or an invalid
    bar, is left out and listed. A failed or unfinished pull is listed as excluded and not used (D7).
    `only` (replay, D14): exactly these pull directories, the run's recorded list; any other pull found later
    (a restore, a clock correction) is not an input of that run, and a named pull that is not usable stops."""
    by: dict[str, dict[datetime, Bar | None]] = {"day": {}, "hour": {}}
    pulls: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    conflicts = []
    want = "fixture" if roots.mode == "fixture" else "real"
    for d in _subdirs(roots.candles):
        if not _PULL_DIR.match(d.name) or (only is not None and d.name not in only):
            continue
        try:
            os.stat(d / PULL_FILE)
        except FileNotFoundError:
            excluded.append({"dir": d.name, "reason": "pull.json missing (stopped before its first write)"})
            continue
        except OSError as exc:
            raise RecorderError(f"{d.name}: cannot read pull.json ({exc}); its completion is unknown, so no "
                                "check is made now (retry when the file is readable, D17)") from exc
        try:
            head = json.loads((d / PULL_FILE).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:  # review 18: never a silent exclusion that could consume a recheck
            raise RecorderError(f"{d.name}: cannot read pull.json ({exc}); its completion is unknown, so no "
                                "check is made now (retry when the file is readable; the user checks a damaged "
                                "file, D17)") from exc
        finished = head.get("finished_utc")
        if head.get("status") != "complete" or not finished:
            excluded.append({"dir": d.name, "reason": f"status {head.get('status')!r}: {head.get('error')}"})
            continue
        if datetime.fromisoformat(str(finished).replace("Z", "+00:00")) >= before:
            continue  # finished after this run started: not an input of this run
        if (head.get("provenance"), head.get("market"), head.get("interval")) != (want, lf.MARKET,
                                                                                 d.name.split("_")[0]):
            raise RecorderError(f"{d.name}: provenance {head.get('provenance')!r}, market or interval does not "
                                f"match the {roots.mode} candle root")
        doc, bars, sha = read_pull(d)
        pulls.append({"dir": d.name, "interval": doc["interval"], "pull_json_sha256": sha, "candles": len(bars)})
        for b in bars:
            have = by[doc["interval"]].get(b.start_utc, b)
            if have is None or have != b or not _bar_valid(b):
                conflicts.append(f"{doc['interval']} {utc_iso(b.start_utc)}")
                by[doc["interval"]][b.start_utc] = None
            else:
                by[doc["interval"]][b.start_utc] = b
    if only is not None and {p["dir"] for p in pulls} != only:
        raise RecorderError(f"recorded input pulls are not all usable: {sorted(only - {p['dir'] for p in pulls})}")
    kind = "synthetic" if roots.mode == "fixture" else "real"
    series = {}
    for iv in ("day", "hour"):
        bars = sorted((b for b in by[iv].values() if b is not None), key=lambda b: b.start_utc)
        if not bars:
            raise RecorderError(f"no {iv} candles under {roots.candles}: run lt-fwd2-collect first")
        series[iv] =BarSeries.build(bars, provenance_for(bars, kind, f"{ddc.STUDY_ID} pulls"))
    return Inputs(series["day"], series["hour"], pulls, sorted(set(conflicts)), excluded)


# --- quality checks ("데이터 품질") -------------------------------------------------------------------------------

QUALITY_KINDS = ("readiness", "weekly", "recheck", "final", "final_recheck")
QUALITY_AFTER = WEEKLY_CHECK_AFTER  # weekly checks run after Monday 03:30 UTC (9.2)
FINAL_AFTER = timedelta(days=lf.PERIOD_DAYS, hours=1, minutes=5)  # J0 + 365 d 01:05 UTC


def pull_data(roots: Roots, *, before: datetime, only: set[str] | None = None
              ) -> tuple[list[ev.PullData], list[dict[str, Any]]]:
    """The data set of a quality check: every complete pull finished before `before` with its candles-verify
    result and bars (E1); failed or unfinished pulls are listed as excluded. `only`: exactly these pulls."""
    want = "fixture" if roots.mode == "fixture" else "real"
    out: list[ev.PullData] = []
    excluded: list[dict[str, Any]] = []
    for d in _subdirs(roots.candles):
        if not _PULL_DIR.match(d.name) or (only is not None and d.name not in only):
            continue
        try:
            os.stat(d / PULL_FILE)
        except FileNotFoundError:
            excluded.append({"dir": d.name, "reason": "pull.json missing (stopped before its first write)"})
            continue
        except OSError as exc:
            raise RecorderError(f"{d.name}: cannot read pull.json ({exc}); its completion is unknown, so no "
                                "check is made now (retry when the file is readable, D17)") from exc
        try:
            head = json.loads((d / PULL_FILE).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:  # review 18: never a silent exclusion that could consume a recheck
            raise RecorderError(f"{d.name}: cannot read pull.json ({exc}); its completion is unknown, so no "
                                "check is made now (retry when the file is readable; the user checks a damaged "
                                "file, D17)") from exc
        finished = head.get("finished_utc")
        if head.get("status") != "complete" or not finished:
            excluded.append({"dir": d.name, "reason": f"status {head.get('status')!r}: {head.get('error')}"})
            continue
        if _parse(str(finished)) >= before:
            continue
        iv = d.name.split("_")[0]
        if (head.get("provenance"), head.get("market"), head.get("interval")) != (want, lf.MARKET, iv):
            raise RecorderError(f"{d.name}: provenance, market or interval does not match the {roots.mode} root")
        sha = sha256_file(d / PULL_FILE)
        rep = verify_candle_pull(d)
        if rep.io_errors:  # review 19: a read error is not a failed verification (Q1); nothing is recorded now
            raise RecorderError(f"{d.name}: cannot read the pull's files ({rep.io_errors[:3]}); no check is made "
                                "now (retry when the files are readable, D17)")
        if not rep.ok:
            out.append(ev.PullData(d.name, iv, sha, False, (), tuple(str(x) for x in rep.problems)))
            continue
        _, bars, sha = read_pull(d)
        out.append(ev.PullData(d.name, iv, sha, True, tuple(bars)))
    if only is not None and {p.dir for p in out} != only:
        raise RecorderError(f"recorded check inputs are not all usable: {sorted(only - {p.dir for p in out})}")
    return out, excluded


def check_hashes(roots: Roots, q: dict[str, Any]) -> None:
    """Every input pull of a check record still has its recorded pull.json SHA-256 (any outcome, also a pull
    that failed candles-verify: its bytes are evidence too)."""
    bad = [i["dir"] for i in q["inputs"] if not _is_file(roots.candles / i["dir"] / PULL_FILE)
           or sha256_file(roots.candles / i["dir"] / PULL_FILE) != i["pull_json_sha256"]]
    if bad:
        raise RecorderError(f"integrity: pulls of the check record are missing or changed: {bad}")


def check_inputs(roots: Roots, q: dict[str, Any]) -> Inputs:
    """The inputs of a quality check record, verified (MAJOR 6): the same pulls by name with the same pull.json
    SHA-256, else the recorder stops (integrity)."""
    check_hashes(roots, q)
    want = {i["dir"]: i["pull_json_sha256"] for i in q["inputs"]}
    inputs = load_inputs(roots, before=datetime.fromisoformat(q["input_cutoff_utc"]), only=set(want))
    got = {i["dir"]: i["pull_json_sha256"] for i in inputs.pulls}
    if got != want:
        bad = sorted(k for k in want if got.get(k) != want[k])
        raise RecorderError(f"integrity: pulls of the check record changed since the check: {bad}")
    return inputs


_QUALITY_NAME = re.compile(r"^(?P<kind>[a-z_]+)_\d{8}T\d{12}Z\.json$")


def quality_files(roots: Roots, label: str, kind: str) -> list[Path]:
    """Records of exactly this kind (`final` does not match `final_recheck_*` or the refill records)."""
    out = []
    for f in _files(roots.study / "quality" / label, f"{kind}_*.json"):
        m = _QUALITY_NAME.match(f.name)
        if m and m.group("kind") == kind:
            out.append(f)
    return out


def latest_quality(roots: Roots, label: str, kind: str) -> tuple[Path, dict[str, Any]] | None:
    files = quality_files(roots, label, kind)
    return (files[-1], _read_json(files[-1])) if files else None


@_locked(0)
@_journaled(0)
def write_quality(roots: Roots, kind: str, *, now: datetime, cal: lf.Calendar | None = None,
                  r_day: datetime | None = None, monday: datetime | None = None,
                  code_commit: str = "unknown", clean: bool = False, hash_mirror: Path | None = None
                  ) -> tuple[Path, dict[str, Any]]:
    """See _write_quality. The final checks hold the candle lock and then the study lock: no collection can be
    admitted between their state check and their publication (review 11 MAJOR 1), and they cannot overlap a
    final refill or the final report (review 7 MINOR-03). A recheck holds the study lock, so two rechecks of
    one Monday never both pass the once-only check (review 11 MAJOR 2). The weekly kind runs inside a record
    run (which holds the study lock) as before. Locks are always taken in that order (candle, then study)."""
    if kind in ("final", "final_recheck"):
        with CandleRunLock(roots), StudyLock(roots):
            return _write_quality(roots, kind, now=now, cal=cal, r_day=r_day, monday=monday,
                                  code_commit=code_commit, clean=clean, hash_mirror=hash_mirror)
    if kind in ("weekly", "recheck"):  # inside a record run this is the run's own lock (re-entrant)
        with StudyLock(roots):
            return _write_quality(roots, kind, now=now, cal=cal, r_day=r_day, monday=monday,
                                  code_commit=code_commit, clean=clean, hash_mirror=hash_mirror)
    return _write_quality(roots, kind, now=now, cal=cal, r_day=r_day, monday=monday, code_commit=code_commit,
                          clean=clean, hash_mirror=hash_mirror)


def _write_quality(roots: Roots, kind: str, *, now: datetime, cal: lf.Calendar | None = None,
                   r_day: datetime | None = None, monday: datetime | None = None,
                   code_commit: str = "unknown", clean: bool = False, hash_mirror: Path | None = None
                   ) -> tuple[Path, dict[str, Any]]:
    """One quality check record (create-new) under <study>/quality/<label>/<kind>_<stamp>.json with its data set
    (every complete pull finished before `now`), the window and Q1 - Q7. A recheck follows a weekly check of the
    same Monday (stop rule 1: re-collect once, check once more); final_recheck follows the final check once."""
    now = _now_utc(now)
    if kind == "recheck" and latest_quality(roots, "final", "final") is not None:
        raise RecorderError("the final check has started: no weekly recheck after it (D17); a confirmation still "
                            "open is decided by the final check")
    if kind in ("final", "final_recheck"):
        _refuse_rollback(roots, hash_mirror)
    if kind not in QUALITY_KINDS:
        raise RecorderError(f"quality kind must be one of {QUALITY_KINDS}")
    if roots.mode != "fixture" and (not clean or code_commit == "unknown"):
        raise RecorderError("quality records are made only from committed code (a clean worktree, known commit)")
    if kind == "readiness":
        if r_day is None:
            raise RecorderError("the readiness check needs R")
        lo, hi = dev.readiness_window(lf.Calendar(r_day))
        label = r_day.strftime("%Y-%m-%d")
        if now < hi + CONFIRM_ALL:
            raise RecorderError(f"the readiness window ends {utc_iso(hi)}; check after {utc_iso(hi + CONFIRM_ALL)}")
    elif kind in ("weekly", "recheck"):
        if cal is None or monday is None:
            raise RecorderError("weekly checks need the study calendar and the Monday")
        lo, hi = dev.weekly_window(cal, monday)
        label = monday.strftime("%Y-%m-%d")
        if now < monday + QUALITY_AFTER:
            raise RecorderError(f"the weekly check of {label} runs after {utc_iso(monday + QUALITY_AFTER)}")
        weekly = latest_quality(roots, label, "weekly")
        if kind == "weekly" and weekly is not None:
            raise RecorderError(f"the weekly check of {label} exists (one per Monday)")
        if kind == "recheck" and weekly is None:
            raise RecorderError(f"no weekly check of {label} to recheck")
        if kind == "recheck" and weekly is not None and weekly[1]["status"] != ev.INVALID:
            raise RecorderError(f"the weekly check of {label} is {weekly[1]['status']}: only an INVALID check is "
                                "rechecked (stop rule 1)")
        if kind == "recheck" and quality_files(roots, label, "recheck"):
            raise RecorderError(f"the weekly check of {label} was already rechecked once")

    else:
        if cal is None:
            raise RecorderError("the final check needs the study calendar")
        lo, hi = dev.final_window(cal)
        label = "final"
        if now < cal.j0 + FINAL_AFTER:
            raise RecorderError(f"the final check runs after {utc_iso(cal.j0 + FINAL_AFTER)} and the quality-only "
                                "collection")
        if quality_files(roots, label, kind):
            raise RecorderError(f"the {kind} check exists (once only; no collection after the final check)")
        if kind == "final_recheck" and final_collection_state(roots, cal) != FINAL_REFILL_DONE:
            raise RecorderError("a final recheck is allowed only once, after the one final re-collection, when the "
                                "final check doubles as a risk confirmation and is INVALID with missing candles "
                                "(prereg 데이터 품질)")
    if kind in ("recheck", "final", "final_recheck") and (waiting := uncleared_refill_deferrals(roots, (lo, hi))):
        raise RecorderError(f"refill deferrals not cleared ({[w['file'] for w in waiting]}): the {kind} check stays "
                            "pending; collect the range again and run lt-fwd2-refill-clear (9.1, decision Y7)")
    if kind == "final" and cal is not None and final_collection_state(roots, cal) == FINAL_REFILL_UNRESOLVED:
        raise RecorderError("refill pulls after the final-collection time exist that no done record accounts for "
                            "(the study folder restored?): the user reconciles the evidence first (D17)")
    if kind in ("final", "final_recheck") and (lost := history_problems(roots)):
        raise RecorderError(f"integrity: committed evidence is missing or changed (a partial restore?): {lost[:5]}"
                            f"{' ...' if len(lost) > 5 else ''} ({len(lost)} files)")
    pulls, excluded = pull_data(roots, before=now)
    if kind == "recheck":
        weekly_doc = latest_quality(roots, label, "weekly")
        assert weekly_doc is not None
        if weekly_doc[1].get("refillable") and not (set(refill_pulls_since(
                roots, datetime.fromisoformat(weekly_doc[1]["input_cutoff_utc"]), (lo, hi))) & {p.dir for p in pulls}):
            # 9.1: the one re-collection counts through a recheck after its requests finished, so the refill must
            # be in this recheck's own data set (finished before its cutoff; review 10 MAJOR 2); the operator
            # still chooses the ranges (option B), but a recheck of unchanged data would use it up for nothing
            raise RecorderError(f"the weekly check of {label} is INVALID with refillable gaps and no complete "
                                "refill pull overlapping its window finished after it and before this recheck: "
                                "collect again first (lt-fwd2-collect --refill-start/--refill-end), then recheck "
                                "(9.1)")
    if kind == "final":
        assert cal is not None
        if missing := final_collection_problems(roots, pulls, cal):
            raise RecorderError(f"the final check needs the quality-only collection: {missing}")
    if kind == "final_recheck":
        done = _read_json(quality_files(roots, "final", REFILL_DONE)[-1])
        have = {p.dir: p.pull_json_sha256 for p in pulls}
        if any(have.get(x["dir"]) != x["pull_json_sha256"] for x in done["pulls"]):
            raise RecorderError("integrity: the final re-collection's pulls are missing or changed")
        if lost := recheck_lost_inputs(roots, {d: x for d, x in have.items()}):
            raise RecorderError(f"integrity: pulls of the initial final check are missing or changed: {lost}")
        first = latest_quality(roots, "final", "final")
        assert first is not None
        extra_refills = set(refill_pulls_after(roots, datetime.fromisoformat(first[1]["input_cutoff_utc"]))) - {
            x["dir"] for x in done["pulls"]}
        if extra_refills:  # only the one authorized refill joins the initial data set
            raise RecorderError(f"integrity: refill pulls not of the recorded final re-collection: "
                                f"{sorted(extra_refills)}")
        # exactly the initial data set plus the one re-collection: any other pull (e.g. from another mode on the
        # shared real candles) is left out and named (review 6 MAJOR 2)
        pulls, ignored = final_recheck_pulls(pulls, first[1], done)
    if kind == "final":  # the boundary outside the study folder first (user's decision 2026-12-23)
        if hash_mirror is None:
            raise RecorderError(str(boundary_problem(roots, None)))
        write_final_boundary(roots, hash_mirror, now)
    if kind == "final_recheck" and (problem := boundary_problem(roots, hash_mirror)):
        raise RecorderError(problem)
    if kind == "final_recheck" and hash_mirror is not None and read_boundary(roots, hash_mirror) is None:
        raise RecorderError("the final-check boundary is missing from the hash mirror: the user reconciles (D17)")
    res = ev.quality(pulls, lo, hi, now=now, excluded=excluded)
    doc = {"schema": SCHEMA, "study": ddc.STUDY_ID, "mode": roots.mode, "kind": kind, "label": label,
           "input_cutoff_utc": now.isoformat(), "code_commit": code_commit} | res
    if kind == "final_recheck":
        doc["ignored_pulls"] = ignored
    return _create(roots.study / "quality" / label / f"{kind}_{_stamp(now)}.json", _json_bytes(doc)), doc


CONFIRM_ALL = timedelta(hours=1, minutes=2)  # the last hourly bucket of a window is confirmed at end + 120 s


def final_recheck_pulls(pulls: list[ev.PullData], first: dict[str, Any], done: dict[str, Any]
                        ) -> tuple[list[ev.PullData], list[str]]:
    """The final recheck's data set: exactly the initial final check's inputs plus the one re-collection's pulls,
    and the names of every other pull left out (review 6 MAJOR 2)."""
    allowed = {x["dir"] for x in first["inputs"]} | {x["dir"] for x in done["pulls"]}
    return [p for p in pulls if p.dir in allowed], sorted(p.dir for p in pulls if p.dir not in allowed)


def refill_pulls_since(roots: Roots, t: datetime, window: tuple[datetime, datetime]) -> list[str]:
    """Complete refill pulls of this study created at or after `t` whose requested range overlaps `window`."""
    out = []
    for d in _subdirs(roots.candles):
        if _PULL_DIR.match(d.name) is None or _pull_created(d.name) < t or not _pull_complete(d):
            continue
        head = _read_json(d / PULL_FILE)
        if head.get("origin") != REFILL_ORIGIN:
            continue
        if _parse(head["requested_start"]) < window[1] and window[0] < _parse(head["requested_end"]):
            out.append(d.name)
    return out


def recheck_lost_inputs(roots: Roots, have: dict[str, str]) -> list[str]:
    """Pulls of the initial final check that are not in `have` (dir -> pull.json SHA-256) with the same SHA-256
    (review 6 MAJOR-01): the final recheck is the initial data set plus the one re-collection."""
    first = latest_quality(roots, "final", "final")
    if first is None:
        return []
    return sorted(x["dir"] for x in first[1]["inputs"] if have.get(x["dir"]) != x["pull_json_sha256"])


def history_problems(roots: Roots) -> list[str]:
    """Files some daily hash file lists (snapshots, pulls, records, quality, holds) that are no longer there with
    the listed SHA-256 (review 5 MAJOR-01/02). Listed evidence is never changed or removed, so any entry is a
    lost or edited file: the final check and the final report stop instead of grading on the rest."""
    out = []
    for rel, sha in _listed(roots).items():
        f = _abs(rel, roots)
        if not _is_file(f) or sha256_file(f) != sha:
            out.append(rel)
    return sorted(out)


def final_collection_problems(roots: Roots, pulls: list[ev.PullData], cal: lf.Calendar) -> list[str]:
    """The quality-only collection after J0 + 365 d 01:05 UTC (prereg 데이터 품질): a verified daily and a verified
    hourly pull of a regular collect run (not a refill) created after that time whose requested range reaches
    J0 + 365 d 00:00 UTC (the last daily bucket [J0 + 364 d, J0 + 365 d) and the last hourly bucket)."""
    after, end = cal.j0 + FINAL_AFTER, cal.j0 + lf.PERIOD_DAYS * lf.DAY
    found = set()
    for p in pulls:
        if not p.verify_ok or _pull_created(p.dir) < after:
            continue
        head = _read_json(roots.candles / p.dir / PULL_FILE)
        lo, hi = _parse(head["requested_start"]), _parse(head["requested_end"])
        last = end - (lf.DAY if p.interval == "day" else timedelta(hours=1))
        if str(head.get("origin", "")).endswith(" collect") and lo <= last and hi >= end:
            found.add(p.interval)
    return [f"no {iv} pull covering {utc_iso(end)}" for iv in ("day", "hour") if iv not in found]


FINAL_REFILL_OPEN, FINAL_REFILL_DONE, FINAL_FROZEN = "refill_open", "refill_done", "frozen"
FINAL_REFILL_UNRESOLVED = "refill_unresolved"  # reserved, no done record, but refill pulls exist (review 10)
REFILL_RESERVED, REFILL_DONE = "final_refill_reserved", "final_refill_done"
REFILL_SLOT = "final_refill_slot.json"  # fixed name: the single reservation (review 6 MINOR-02)


def final_collection_state(roots: Roots, cal: lf.Calendar) -> str | None:
    """None before the final check. The one permitted final re-collection (prereg 데이터 품질, stop rule 1): when
    the final check doubles as a pending risk confirmation (risk_check final) and is INVALID with only missing
    candles, FINAL_REFILL_OPEN until a --refill reserves it (a create-new reservation written before any
    request), then FINAL_REFILL_DONE once that refill finished (its pulls recorded) until the final recheck.
    Else FINAL_FROZEN: nothing more is collected or rechecked. A reservation without a done record and without
    any refill pull made after it (stopped before its first request) leaves FROZEN: the exception is used and
    the initial final check stands. FINAL_REFILL_UNRESOLVED when refill pulls exist that no done record accounts
    for: after a reservation without a done record (stopped mid-refill, or the done record lost), or after the
    initial final check with no reservation at all (the reservation lost in a restore); the final steps refuse
    until the user reconciles the evidence (D17)."""
    final = latest_quality(roots, "final", "final")
    if final is None:
        # a refill made after the final-collection time (only a final re-collection is) that no done record
        # accounts for: the study folder lost the final check in a restore (review 12 MAJOR-01)
        return FINAL_REFILL_UNRESOLVED if unaccounted_final_refills(roots, cal) else None
    if quality_files(roots, "final", "final_recheck"):
        return FINAL_FROZEN
    if quality_files(roots, "final", REFILL_DONE):
        return FINAL_REFILL_DONE
    reserved = quality_files(roots, "final", REFILL_RESERVED)
    slot = roots.study / "quality" / "final" / REFILL_SLOT
    if reserved or _exists(slot):
        # an interruption before any request leaves the initial final check standing (FROZEN); a refill pull
        # made after the reservation without the done record (stopped mid-refill, or the done record lost in a
        # restore) cannot be told apart automatically: UNRESOLVED, the final steps refuse (review 10 MAJOR-01)
        times = [_reserved_time(f) for f in [*reserved, *([slot] if _exists(slot) else [])]]
        return FINAL_REFILL_UNRESOLVED if refill_pulls_after(roots, min(times)) else FINAL_FROZEN
    q = final[1]
    if unaccounted_final_refills(roots, cal):
        return FINAL_REFILL_UNRESOLVED  # a final refill whose reservation is gone (review 11, 12)
    if q["status"] != ev.INVALID or not q["refillable"]:
        return FINAL_FROZEN
    cps = cell_checkpoints(roots)
    pending = [c for c in CANDIDATES if f"{c}/{lf.SCENARIO_JUDGED}" in cps
               and cps[f"{c}/{lf.SCENARIO_JUDGED}"][2].get("risk") == lf.RISK_STOP_PENDING
               and cps[f"{c}/{lf.SCENARIO_JUDGED}"][2].get("risk_check") == "final"]
    return FINAL_REFILL_OPEN if pending else FINAL_FROZEN


def _reserved_time(f: Path) -> datetime:
    """The reservation time: its `reserved_utc`, else the stamp in its name, else the earliest time (every refill
    pull then counts: an unreadable reservation never lets the initial final check stand by itself)."""
    try:
        return _parse(str(_read_json(f)["reserved_utc"]))
    except (KeyError, ValueError, RecorderError):
        pass
    m = re.search(r"_(\d{8}T\d{12})Z\.json$", f.name)
    if m:
        return datetime.strptime(m.group(1), "%Y%m%dT%H%M%S%f").replace(tzinfo=UTC)
    return datetime.min.replace(tzinfo=UTC)


FINAL_BOUNDARY = "final_boundary.json"


def boundary_path(roots: Roots, mirror: Path) -> Path:
    """The final-check boundary in the hash mirror (R5 folder, outside the study folder; user's decision
    2026-12-23 after review 13): one create-new file per study."""
    return mirror / roots.study.name / "final" / FINAL_BOUNDARY


def read_boundary(roots: Roots, mirror: Path) -> dict[str, Any] | None:
    f = boundary_path(roots, mirror)
    return _read_json(f) if _is_file(f) else None


def write_final_boundary(roots: Roots, mirror: Path, cutoff: datetime) -> Path:
    """Written before the initial final check is evaluated: the study, its start record and the check's input
    cutoff. A study folder restored to before the final check cannot then collect or check again."""
    try:
        return _create(boundary_path(roots, mirror), _json_bytes(
            {"schema": SCHEMA, "study": ddc.STUDY_ID, "kind": "final_boundary",
             "start_record_sha256": sha256_file(roots.study / "start.json"), "input_cutoff_utc": cutoff.isoformat()}))
    except FileExistsError as exc:
        raise RecorderError("the final check has started (its boundary is in the hash mirror); the study folder "
                            "lacks it or it ran before: the user reconciles the evidence (D17)") from exc


def boundary_problem(roots: Roots, mirror: Path | None) -> str | None:
    """After the final-collection time: the hash mirror is required, and a boundary there whose final check
    the study folder lacks (the folder restored on its own) stops collection, a new final check and reports."""
    if mirror is None:
        return (f"after J0 + 365 d 01:05 the hash mirror is required (--hash-mirror or ${'MONEYLAB_LT_FWD2_HASH_MIRROR'})"
                " for the final-check boundary")
    b = read_boundary(roots, mirror)
    if b is None:
        return None
    if b.get("study") != ddc.STUDY_ID or b.get("start_record_sha256") != sha256_file(roots.study / "start.json"):
        return "the final-check boundary in the hash mirror belongs to another study or start record"
    first = latest_quality(roots, "final", "final")
    if first is None or first[1].get("input_cutoff_utc") != b.get("input_cutoff_utc"):
        return ("the final check has started (its boundary is in the hash mirror) but the study folder lacks that "
                "final check (restored on its own?): the user reconciles the evidence (D17)")
    return None


def unaccounted_final_refills(roots: Roots, cal: lf.Calendar) -> list[str]:
    """Refill pulls created at or after J0 + 365 d 01:05 (the final-collection time; a refill then can only be
    the final re-collection) that no done record lists. Anchored on the raw pulls, not on study files, so a
    restore of the study folder cannot reopen the one final re-collection (review 11, 12)."""
    listed = {x["dir"] for f in quality_files(roots, "final", REFILL_DONE) for x in _read_json(f).get("pulls", [])}
    # an outstanding (deferred) refill finished before the final check starts (9.1) is not the final
    # re-collection: the operator's clear record, in the raw request folder outside the study folder, names its
    # pulls (review 2 MAJOR 3), as do its partial progress records of a range collected in pieces (review 4
    # MAJOR 1); a record made after the initial final check does not account for anything
    first = latest_quality(roots, "final", "final")
    cutoff = None if first is None else datetime.fromisoformat(first[1]["input_cutoff_utc"])
    for doc in refill_handling_records(roots):
        if cutoff is None or _parse(doc["cleared_utc"]) < cutoff:
            listed |= set(doc.get("pulls", []))
            # failed attempts: explained, not evidence; checked again now, so a pull that reads complete later
            # (or cannot be read) is unexplained again (review 6 MAJOR 3)
            listed |= {x for x in doc.get("failed_pulls", []) if failed_attempt(roots.candles / x)}
    return [d for d in refill_pulls_after(roots, cal.j0 + FINAL_AFTER) if d not in listed]


def refill_pulls_after(roots: Roots, t: datetime) -> list[str]:
    """Pull directories of this study's --refill (pull.json origin, complete or not) created at or after `t`."""
    out = []
    for d in _subdirs(roots.candles):
        if _PULL_DIR.match(d.name) is None or _pull_created(d.name) < t:
            continue
        try:
            origin = json.loads((d / PULL_FILE).read_text(encoding="utf-8")).get("origin")
        except (OSError, ValueError):
            origin = None
        if origin is None or origin == f"{ddc.STUDY_ID} refill":  # unreadable: it may be one, so it counts
            out.append(d.name)
    return out


def weekly_mondays(cal: lf.Calendar, now: datetime) -> list[datetime]:
    """Mondays from the first weekly check (9.3) before J0 + 365 d whose check is due (m + 3 h 30 min <= now)."""
    out, m = [], dev.first_weekly_monday(cal)
    while m.weekday() != 0:
        m += lf.DAY
    while m < cal.j0 + lf.PERIOD_DAYS * lf.DAY and m + QUALITY_AFTER <= now:
        out.append(m)
        m += 7 * lf.DAY
    return out


# --- risk-stop confirmation (stop rule 1) ----------------------------------------------------------------------

CONFIRMED, CANCELLED_STOP, DEFERRED_CHECK, INVALID_TWICE = (
    "risk_stop_confirmed", "risk_stop_cancelled", "risk_check_deferred", "risk_confirmation_invalid_after_recollection")


def apply_confirmation(c: str, cur: lf.CellState, q: dict[str, Any], inputs: Inputs | None, cal: lf.Calendar,
                       record_date: datetime) -> tuple[lf.CellState, str, dict[str, Any]] | None:
    """The outcome of a RISK_STOP_PENDING candidate's confirmation check `q` (stop rule 1, R3), or None (wait):
    PASS -> recompute D_0 .. the check window with the check's data: above 30 % confirms (STOPPED_RISK); else
    the stop would be cancelled: CANCELLED_STOP with the state unchanged (still pending). The corrected path after
    a cancel (version + 1, correction records, the re-watch and a held NOT_EVALUABLE) is not automated in this
    implementation (D18, user's decision 2026-12-23): the recorder writes a cancel hold, stops recording that
    candidate and leaves the rest to the user's procedure. INVALID on a recheck -> NOT_EVALUABLE; INVALID on the
    first check -> wait for the recheck; NOT_EVALUATED -> the next weekly check (or the final check) becomes the
    confirmation check. A settled outcome (confirmed, NOT_EVALUABLE) clears the pending state (risk NONE, no
    check), so it is never decided again (prereg line 345, 368); the exceedance time stays as evidence."""
    monday = _parse(str(cur.risk_check))
    status = q["status"]
    st = ddc.state_from_doc(ddc.state_to_doc(cur))  # a copy
    extra: dict[str, Any] = {"check": {"kind": q["kind"], "label": q["label"], "status": status}}
    if status == ev.PASS:
        assert inputs is not None
        conf = dev.confirm_risk(inputs.daily, inputs.hourly, cal, monday)
        extra["confirmation"] = {k: v for k, v in conf.items() if k != "run"}
        if conf["exceeded"]:
            st.progress, st.deferred = lf.STOPPED_RISK, None
            st.risk, st.risk_check = lf.RISK_NONE, None
            extra["measure_time"] = conf["first_exceed_time"]
            return st, CONFIRMED, extra
        extra["measure_time"] = conf["last_measure"]
        extra["window_last_signal_day"] = conf["last_signal_day"]
        extra["user_procedure"] = ("risk stop cancelled by the confirmation; the corrected path, its version and "
                                   "the re-watch are the user's procedure (D18)")
        return st, CANCELLED_STOP, extra
    if status == ev.INVALID:
        if q["kind"] != "recheck":
            return None  # re-collect what can be collected again, then `lt-fwd2-quality --kind recheck`
        st.progress, st.deferred = lf.NOT_EVALUABLE, None
        st.risk, st.risk_check = lf.RISK_NONE, None
        st.not_evaluable = {"reason": INVALID_TWICE, "record_date": utc_iso(record_date)}
        extra["measure_time"] = utc_iso(record_date + timedelta(hours=1))
        return st, INVALID_TWICE, extra
    nxt = monday + 7 * lf.DAY
    st.risk_check = "final" if nxt >= cal.j0 + lf.PERIOD_DAYS * lf.DAY else utc_iso(nxt)
    extra["measure_time"] = utc_iso(record_date + timedelta(hours=1))
    return st, DEFERRED_CHECK, extra


def g1_condition_time(missing: list[str]) -> datetime | None:
    """When the G1 NOT_EVALUABLE condition arose: the end of the UTC day of the 3rd consecutive or the 8th
    missing date (prereg: a missing date is fixed when its day ends)."""
    run, prev = 0, None
    for i, d in enumerate(missing):
        t = datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=UTC)
        run = run + 1 if prev is not None and t - prev == lf.DAY else 1
        prev = t
        if run >= 3 or i + 1 >= 8:
            return t + lf.DAY
    return None


def confirmation_check(roots: Roots, cur: lf.CellState) -> tuple[Path, dict[str, Any]] | None:
    """The check that decides a pending stop: the recheck of its Monday if there is one, else the weekly check.
    An unsettled candidate (ACTIVE, or TERMINAL after its final record date) with a pending weekly check has
    one; there is one weekly check per Monday and a recheck only after it was INVALID (write_quality)."""
    if cur.progress not in (lf.ACTIVE, lf.TERMINAL) or cur.risk != lf.RISK_STOP_PENDING \
            or cur.risk_check in (None, "final"):
        return None
    label = str(cur.risk_check)[:10]
    return latest_quality(roots, label, "recheck") or latest_quality(roots, label, "weekly")


def holds(roots: Roots, c: str) -> list[Path]:
    return _files(roots.study / "holds", f"hold_{c}_*.json")


CANCEL_HOLD = "cancelled_stop"


def recording_stopped(roots: Roots, c: str) -> bool:
    """A cancel hold (D18) exists for candidate `c`: the recorder no longer records it."""
    return any(_read_json(h).get("kind") == CANCEL_HOLD for h in holds(roots, c))


def write_cancel_hold(roots: Roots, c: str, qc: tuple[Path, dict[str, Any]], extra: dict[str, Any], *,
                      record_date: datetime, now: datetime, code_commit: str) -> Path:
    """The recorder's hold when a confirmation would cancel candidate `c`'s risk stop (D18, user's decision
    2026-12-23): the check record (SHA-256), the recomputed values and the last record date, create-new; listed
    by this run's hash file. From then on `c` is not recorded or confirmed again, lt-fwd2-status shows HOLD and
    the final report refuses: the corrected path and the rest of the study for `c` are the user's procedure."""
    doc = {"schema": SCHEMA, "study": ddc.STUDY_ID, "kind": CANCEL_HOLD, "candidate": c,
           "created_utc": utc_iso(_now_utc(now)), "code_commit": code_commit,
           "record_date": utc_iso(record_date),
           "check_file": {"file": _rel(qc[0], roots), "sha256": sha256_file(qc[0])},
           "confirmation": extra.get("confirmation"), "window_last_signal_day": extra.get("window_last_signal_day"),
           "reason": extra.get("user_procedure")}
    return _create(roots.study / "holds" / f"hold_{c}_{_stamp(_now_utc(now))}.json", _json_bytes(doc))


@_locked(0)
@_journaled(0)
def write_hold(roots: Roots, c: str, *, reason: str, interpretations: Path, now: datetime, code_commit: str,
               clean: bool, hash_mirror: Path | None = None) -> Path:
    """A user-operated hold (D18, prereg 알려진 한계 2 and stop rule 1): an ambiguity that decides whether the
    candidate's risk stop is confirmed. While a hold exists the recorder does not apply that candidate's
    confirmation; the stop stays pending and the candidate stays recorded. The interpretation list file is
    hashed into the hold (create-new; listed by the next hash file). The final report refuses while a hold
    exists: the per-interpretation procedure is the user's."""
    if c not in CANDIDATES:
        raise RecorderError(f"hold: candidate must be one of {CANDIDATES}")
    if roots.mode != "fixture" and (not clean or code_commit == "unknown"):
        raise RecorderError("holds are made only from committed code (a clean worktree, known commit)")
    now = _now_utc(now)
    doc = {"schema": SCHEMA, "study": ddc.STUDY_ID, "kind": "hold", "candidate": c, "reason": reason,
           "created_utc": utc_iso(now), "code_commit": code_commit,
           "interpretations": {"file": str(interpretations.name), "sha256": sha256_file(interpretations),
                               "list": json.loads(interpretations.read_text(encoding="utf-8"))}}
    return _create(roots.study / "holds" / f"hold_{c}_{_stamp(now)}.json", _json_bytes(doc))


# --- records --------------------------------------------------------------------------------------------------

def _read_json(f: Path) -> dict[str, Any]:
    try:
        doc = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RecorderError(f"cannot read {f}: {exc}") from exc
    if not isinstance(doc, dict):
        raise RecorderError(f"{f} is not a JSON object")
    return doc


def _probe(p: Path) -> os.stat_result | None:
    """os.stat that tells absence (None) from an access error (RecorderError, review 20): evidence lookups never
    read an unreadable path as a missing one (Path.exists / is_file / is_dir return False for both)."""
    try:
        return os.stat(p)
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError as exc:
        raise RecorderError(f"integrity: cannot inspect {p}: {exc} (nothing is decided now; retry when it is "
                            "readable, D17)") from exc


def _exists(p: Path) -> bool:
    return _probe(p) is not None


def _is_file(p: Path) -> bool:
    st = _probe(p)
    return st is not None and _stat.S_ISREG(st.st_mode)


def _is_dir(p: Path) -> bool:
    st = _probe(p)
    return st is not None and _stat.S_ISDIR(st.st_mode)


def _subdirs(base: Path) -> list[Path]:
    """The directories directly under `base`, sorted; strict like _files (an unlistable base or entry stops)."""
    if not _is_dir(base):
        return []
    try:
        names = os.listdir(base)
    except OSError as exc:
        raise RecorderError(f"integrity: cannot list {base}: {exc} (retry when it is readable, D17)") from exc
    return sorted(base / n for n in names if _is_dir(base / n))


def _files(base: Path, pattern: str = "*") -> list[Path]:
    """Every file under `base` whose name matches `pattern`, sorted. Strict (D14): Path.rglob hides scanning
    errors (an unreadable directory looks empty), so evidence is listed with os.walk and any error stops the
    recorder. Only a base that does not exist is empty."""
    try:
        os.stat(base)
    except FileNotFoundError:
        return []
    except OSError as exc:
        raise RecorderError(f"integrity: cannot read {base}: {exc}") from exc

    def fail(exc: OSError) -> None:
        raise RecorderError(f"integrity: cannot list {exc.filename}: {exc}") from exc

    out = [Path(d) / n for d, _, names in os.walk(base, onerror=fail) for n in names if fnmatch.fnmatch(n, pattern)]
    return sorted(out)


def _manifests(roots: Roots) -> list[tuple[Path, dict[str, Any]]]:
    return [(f, _read_json(f)) for f in _files(roots.study / "hashes", "daily_hashes_*.json")]


def _listed(roots: Roots) -> dict[str, str]:
    """Every file path listed in the study's daily hash files, with its SHA-256."""
    out: dict[str, str] = {}
    for _, doc in _manifests(roots):
        for item in doc.get("files", []):
            out.setdefault(item["path"], item["sha256"])
    return out


def _abs(rel: str, roots: Roots) -> Path:
    name, _, rest = rel.partition("/")
    return (roots.raw if name == "raw" else roots.processed) / rest


def _commits(roots: Roots, listed: dict[str, str]) -> list[tuple[dict[str, Any], dict[str, str]]]:
    """The study's commit markers (D14) with the files of the hash file each names. A marker is written after
    its hash file; a run without one (stopped, or overlapping and refused) has no committed records. Every
    marker a later hash file lists must still exist with the same bytes (a lost or edited marker stops the
    recorder); only the newest marker(s), which no hash file lists yet, rest on their own hash file's check."""
    base = roots.study / "hashes"
    for rel, sha in listed.items():
        if rel.startswith(_rel(base, roots) + "/") and Path(rel).name.startswith("published_"):
            p = _abs(rel, roots)
            if not _is_file(p) or sha256_file(p) != sha:
                raise RecorderError(f"integrity: commit marker {rel} is missing or changed")
    out = []
    for f in _files(base, "published_*.json"):
        doc = _read_json(f)
        # the marker's own fields agree with its name and place (the stamp is the clock read for it): an edited
        # newest marker, which no hash file lists yet, is caught where it contradicts them (D14)
        try:
            published = _parse(str(doc.get("published_utc")))
        except ValueError:
            published = None
        runs = doc.get("runs")
        if doc.get("schema") != SCHEMA or doc.get("study") != ddc.STUDY_ID or published is None \
                or f.name[len("published_"):][:15] != published.strftime("%Y%m%dT%H%M%S") \
                or f.parent.name != published.strftime("%Y-%m-%d") \
                or not isinstance(runs, list) or (not runs and doc.get("quality_only") is not True) \
                or (runs and "quality_only" in doc) \
                or not all(isinstance(r, list) and len(r) == 2 for r in runs):
            raise RecorderError(f"integrity: commit marker {f.name} does not match its name, place or schema")
        man = _abs(doc.get("manifest", ""), roots)
        if not _is_file(man) or sha256_file(man) != doc.get("manifest_sha256"):
            raise RecorderError(f"integrity: the hash file named by {f.name} is missing or changed")
        files = {item["path"]: item["sha256"] for item in _read_json(man).get("files", [])}
        out.append((doc, files))
    return out


def _committed_runs(roots: Roots) -> list[tuple[dict[str, Any], dict[str, Any], str, Path]]:
    """(end state, run, publication time, end-state path) of every committed run, after checking its evidence.
    A committed end state or run file that is missing, changed, unlisted or not of the same run stops the
    recorder: a broken record is reported, never skipped (prereg G4). The start record must be the one every
    committed run was made under (and, once a hash file lists it, the listed bytes): the study clock is never
    restarted (prereg) and a changed R or start provenance is a G4 mismatch."""
    listed = _listed(roots)
    start = roots.study / "start.json"
    start_sha = sha256_file(start) if _is_file(start) else None
    start_rel = _rel(start, roots)
    if start_rel in listed and listed[start_rel] != start_sha:
        raise RecorderError("integrity: start.json differs from the bytes a hash file lists")
    out = []
    for c, files in _commits(roots, listed):
        for end_rel, run_rel in c.get("runs", []):
            end_path, run_path = _abs(end_rel, roots), _abs(run_rel, roots)
            for rel, p in ((end_rel, end_path), (run_rel, run_path)):
                # listed in the hash file of this very commit, with the same bytes
                if not _is_file(p) or files.get(rel) != sha256_file(p):
                    raise RecorderError(f"integrity: committed file {rel} is missing, not in its commit's hash "
                                        "file, or changed")
            doc, run = _read_json(end_path), _read_json(run_path)
            if doc.get("run_file") != run_rel or doc.get("run_sha256") != sha256_file(run_path) \
                    or run.get("record_date") != doc.get("record_date") or run.get("run_utc") != doc.get("run_utc") \
                    or run.get("study") != ddc.STUDY_ID or doc.get("study") != ddc.STUDY_ID:
                raise RecorderError(f"integrity: {end_rel} and {run_rel} do not belong to the same run")
            if run.get("start_record_sha256") != start_sha:
                raise RecorderError(f"integrity: {run_rel} was made under another start.json (the study clock "
                                    "is never restarted)")
            if run.get("kind") == "risk_confirmation":  # its check record and that record's inputs (G4)
                chk = run.get("check_file") or {}
                qf = _abs(str(chk.get("file", "")), roots)
                if not _is_file(qf) or sha256_file(qf) != chk.get("sha256"):
                    raise RecorderError(f"integrity: the check record of {run_rel} is missing or changed (a "
                                        "restore without quality/?); the confirmation is not reproducible")
                check_hashes(roots, _read_json(qf))
            out.append((doc, run, str(c["published_utc"]), end_path))
    _check_surviving_predecessors(roots, {_rel(r[3], roots) for r in out})
    return out


def _check_surviving_predecessors(roots: Roots, committed_ends: set[str]) -> None:
    """A run starts only from committed end states (or from its own batch's earlier dates). So a surviving run
    record whose start_states names an end state that is not committed now proves lost history: a restore
    without hashes/, or a stale hashes/ with newer records. The recorder stops instead of starting the cells
    again from J0 (D14). An interrupted first run (all start states null) or an unpublished batch that starts
    from its own files is not such evidence; its own files include the batch's risk-confirmation end states
    (`end_state_<stamp>_confirm-<candidate>.json`, same stamp), when they exist (review 3 MAJOR-02)."""
    for run_path in _files(roots.study / "records", "run_*.json"):
        run = _read_json(run_path)
        stamp = run_path.name[len("run_"):-len(".json")].split("_confirm-")[0]
        for src in (run.get("start_states") or {}).values():
            if not src:
                continue
            ref = str(src.get("file", ""))
            name = Path(ref).name
            own = name == f"end_state_{stamp}.json" or (
                name in {f"end_state_{stamp}_confirm-{c}.json" for c in CANDIDATES} and _is_file(_abs(ref, roots)))
            if ref in committed_ends or own:
                continue
            raise RecorderError(f"integrity: {_rel(run_path, roots)} started from {ref}, which is no longer a "
                                "committed end state (a restore without its hash files?)")


def _cell_good(key: str, run: dict[str, Any], published: str) -> bool:
    """An end-state cell of a committed run may start the next run (D14): a recovery run's cells, or an
    original's cell whose commit was published within the record date (prereg G1: the hash file made that day)
    and, for a judged candidate cell, whose candidate was recorded (or no longer required). Candidates are
    judged one by one (prereg G1 per candidate)."""
    if run["recovered"] or run.get("kind") == "risk_confirmation":
        return True
    if published[:10] != run["record_date"][:10]:
        return False  # published after the record date
    strategy, scenario = key.split("/")
    if strategy in CANDIDATES and scenario == lf.SCENARIO_JUDGED:
        return run["g1"].get(strategy, {}).get("recorded", True) is not False
    return True


def committed_inputs_problems(committed: list[tuple[dict[str, Any], dict[str, Any], str, Path]],
                              inputs: Inputs) -> list[str]:
    """Pulls a committed run used that are no longer available with the same pull.json SHA-256 (deleted,
    unreadable, no longer complete, or changed). Accepted evidence is never dropped silently: the caller stops
    (prereg G4). A pull no committed run used may still be excluded as unfinished or failed (D7)."""
    have = {p["dir"]: p["pull_json_sha256"] for p in inputs.pulls}
    used: dict[str, str] = {}
    for _, run, _, _ in committed:
        for p in run.get("inputs", []):
            used.setdefault(p["dir"], p["pull_json_sha256"])
    return sorted(d for d, sha in used.items() if have.get(d) != sha)


def _superseded(runs: list[tuple[dict[str, Any], dict[str, Any], str, Path]], roots: Roots) -> set[tuple[str, str]]:
    """(end-state file, cell) pairs that a committed run of the same record date started from (a risk
    confirmation's predecessor). Its successor governs the cell whatever the run clocks say (review 21b): the
    order of same-date states is the committed start_states relation, not run_utc (D14)."""
    ends = {_rel(r[3], roots): r[0]["record_date"] for r in runs}
    out: set[tuple[str, str]] = set()
    for doc, run, _, _ in runs:
        for key, src in (run.get("start_states") or {}).items():
            ref = str((src or {}).get("file", ""))
            if ends.get(ref) == doc["record_date"]:
                out.add((ref, key))
    return out


def clock_problem(committed: list[tuple[dict[str, Any], dict[str, Any], str, Path]], now: datetime) -> str | None:
    """A record run must be later than every committed run and commit (review 21b): after a backward clock
    correction a new run would sort before evidence it builds on. The run waits until the clock passes them."""
    times = [t for _, run, published, _ in committed for t in (run.get("run_utc"), published) if t]
    latest = max((_parse(str(t)) for t in times), default=None)
    if latest is not None and now <= latest:
        return (f"the clock reads {utc_iso(now)}, not after the latest committed run or commit {utc_iso(latest)} "
                "(a backward clock correction?): record again after that time (D14)")
    return None


def cell_checkpoints(roots: Roots, committed: list[tuple[dict[str, Any], dict[str, Any], str, Path]] | None = None
                     ) -> dict[str, tuple[Path, str, dict[str, Any]]]:
    """For every cell: (end-state file, record date, cell state) of its latest good committed end state (latest
    record date, then latest run). Each cell has its own checkpoint, so recovering one candidate never recomputes
    another candidate's complete originals. A record date's accepted state can span several files; the run
    record's start_states names them per cell."""
    runs = sorted(_committed_runs(roots) if committed is None else committed,
                  key=lambda r: (r[0]["record_date"], r[0]["run_utc"], r[3].name), reverse=True)
    out: dict[str, tuple[Path, str, dict[str, Any]]] = {}
    gone = _superseded(runs, roots)
    for doc, run, published, path in runs:
        for key, cell in doc["cells"].items():
            if key not in out and _cell_good(key, run, published) and (_rel(path, roots), key) not in gone:
                out[key] = (path, doc["record_date"], cell)
    return out


# required fields of the four G1 items by status ("일별 기록 항목과 상태 값"); a missing, null or empty field,
# or a status not in the table, makes the item empty
_DECISION_RESULTS = {lf.TARGET, lf.NOT_DECISION_DAY, lf.INPUT_MISSING, lf.EXIT_PLAN}
_FILL_STATUSES = {lf.FILLED, lf.SEARCHING, lf.NO_ORDER_DUE, lf.FILL_REFUSED, lf.VIRTUAL_EXIT}
_SIGNAL_FIELDS = {ddc.CANDIDATE: ("equity", "high", "high_day", "floor", "cushion", "target", "weight")}  # 4.8
_STRATEGY_STATE_FIELDS = ("before", "after", "high", "high_day")  # 4.8 (pending_rule and lock may be null)
_DDC_STATES = (ddc.INITIAL, ddc.ACTIVE_RISK, ddc.LOCKED)
_FILL_FIELDS = ("fill_bar_start", "fill_time", "exec_price", "quantity", "fee", "slippage_cost", "impact_cost")


def _present(d: Any, *keys: str) -> bool:
    return isinstance(d, dict) and all(d.get(k) not in (None, "", [], {}) for k in keys)


def _order_ok(o: Any) -> bool:
    """An order reference: a buy is sized in KRW, a sell in BTC quantity (lt_fwd._ref)."""
    if not _present(o, "decision_day", "side"):
        return False
    return (o["side"] == "buy" and _present(o, "krw")) or (o["side"] == "sell" and _present(o, "quantity"))


_TERMINAL = {lf.LIQUIDATED: (), lf.UNLIQUIDATED: ("reason", "quantity", "value_krw"),
             lf.EXIT_BAR_MISSING: ("quantity",)}


def candidate_problems(cell: dict[str, Any], strategy: str, *, trial: bool = False) -> list[str]:
    """Why a candidate's E0 record is not complete (empty list: complete). trial: the DRY_RUN schema, in which
    the measurement has no equity or weight (D11)."""
    out = []
    dec, fill, meas, st = (cell.get(k) for k in ("decision", "e0_fill", "measure", "status"))
    ss = cell.get("strategy_state")
    if strategy == ddc.CANDIDATE and not (isinstance(ss, dict) and _present(ss, *_STRATEGY_STATE_FIELDS)
                                          and ss["before"] in _DDC_STATES and ss["after"] in _DDC_STATES):
        out.append("strategy_state")  # 4.8: the DDC state before and after, the peak and its date
    if not isinstance(dec, dict) or dec.get("result") not in _DECISION_RESULTS \
            or dec.get("existing") not in (lf.NONE, lf.KEPT, lf.CANCELLED) \
            or dec.get("new") not in (lf.ORDER, lf.NO_ORDER, lf.REFUSED) \
            or not _present(dec, "decision_day", "information_limit") \
            or not _present(dec.get("input_bars"), "count", "first_start", "last_start", "sha256"):
        out.append("decision")
    else:
        r = dec["result"]
        if r == lf.TARGET and not (_present(dec, "target", "current_weight", "decision_price", "rule")
                                   and _present(dec.get("signal"), *_SIGNAL_FIELDS.get(strategy, ()))):
            out.append("decision TARGET fields")
        if r == lf.INPUT_MISSING and not _present(dec, "reason"):
            out.append("decision INPUT_MISSING reason")
        if r == lf.EXIT_PLAN and not (_present(dec, "decision_price") and (
                _present(dec, "exit_quantity") or _present(dec, "refused"))):
            out.append("decision EXIT_PLAN fields")
        if dec["existing"] == lf.KEPT and not _order_ok(dec.get("kept")):
            out.append("decision KEPT reference")
        if dec["existing"] == lf.CANCELLED and not (_order_ok(dec.get("cancelled"))
                                                    and _present(dec["cancelled"], "reason")):
            out.append("decision CANCELLED reference")
        if dec["new"] == lf.ORDER and not _order_ok(dec.get("order")):
            out.append("decision ORDER")
        if dec["new"] == lf.REFUSED and not _present(dec, "refused"):
            out.append("decision REFUSED reason")
    if not isinstance(fill, dict) or fill.get("status") not in _FILL_STATUSES:
        out.append("e0_fill")
    else:
        s = fill["status"]
        if s != lf.NO_ORDER_DUE and not _order_ok(fill.get("order")):
            out.append("e0_fill order")
        if s in (lf.FILLED, lf.VIRTUAL_EXIT) and not _present(fill.get("fill"), *_FILL_FIELDS):
            out.append("e0_fill fill")
        if s == lf.SEARCHING and not _present(fill, "deadline"):
            out.append("e0_fill deadline")
        if s in (lf.FILL_REFUSED,) and not _present(fill, "reason"):
            out.append("e0_fill reason")
        if s == lf.NO_ORDER_DUE and isinstance(dec, dict) and dec.get("result") == lf.EXIT_PLAN \
                and not _present(fill, "reason"):
            out.append("e0_fill NO_ORDER_DUE reason")  # the terminal rule requires the reason
    need = ("cash", "quantity", "mark_price", "mark_bar_end") + (() if trial else ("equity", "weight"))
    if not isinstance(meas, dict) or meas.get("status") not in (lf.BAR, lf.FALLBACK) or not _present(
            meas, *need) or (trial and meas.get("performance") != "NOT_COMPUTED_DRY_RUN"):
        out.append("measure")
    if not isinstance(st, dict) or st.get("progress") not in (lf.ACTIVE, lf.STOPPED_RISK, lf.NOT_EVALUABLE,
                                                               lf.TERMINAL) \
            or st.get("risk") not in (lf.RISK_NONE, lf.RISK_STOP_PENDING):
        out.append("status")
    else:
        if st["risk"] == lf.RISK_STOP_PENDING and not _present(st, "exceed_time", "scheduled_check"):
            out.append("status RISK_STOP_PENDING fields")
        term = st.get("terminal")
        term_ok = isinstance(term, dict) and term.get("status") in _TERMINAL and _present(
            term, "status", *_TERMINAL[term["status"]])
        if st["progress"] == lf.TERMINAL and not term_ok:
            out.append("status TERMINAL fields")
        if "change" in st and not _present(st["change"], "from", "reason", "measure_time"):
            out.append("status change fields")
    return out


def g1_update(st: lf.CellState, date: datetime, recorded: bool, *, trial: bool = False) -> dict[str, Any] | None:
    """G1 for one candidate and one record date (E0 cell state): count a missing date, then fix NOT_EVALUABLE
    at the 3rd consecutive or the 8th missing date (also on the final date: the terminal fields stay), or hold
    the reason while RISK_STOP_PENDING. Dates after STOPPED_RISK or NOT_EVALUABLE are not counted. The DRY_RUN
    trial counts but never changes a status. Returns the status change, if any."""
    if st.progress in (lf.STOPPED_RISK, lf.NOT_EVALUABLE):
        return None
    if recorded:
        st.g1_consecutive = 0
        return None
    st.g1_missing.append(date.strftime("%Y-%m-%d"))
    st.g1_consecutive += 1
    st.g1_longest = max(st.g1_longest, st.g1_consecutive)
    reason = ("g1_missing_3_consecutive" if st.g1_consecutive >= 3 else
              "g1_missing_over_7" if len(st.g1_missing) > 7 else None)
    if reason is None or trial:
        return None
    if st.risk == lf.RISK_STOP_PENDING:
        st.deferred = st.deferred or reason
        return None
    before = {"progress": st.progress, "risk": st.risk}
    st.progress, st.not_evaluable = lf.NOT_EVALUABLE, {"reason": reason, "record_date": utc_iso(date)}
    return {"from": before, "reason": reason, "measure_time": utc_iso(date + timedelta(hours=1))}


def first_decision_check(inputs: Inputs, cal: lf.Calendar) -> dict[str, Any]:
    """The daily ledger's check of R before the D_0 decision ("첫 판단 확인"): the R daily bar, Q6 (conflicting
    or invalid buckets of that day) and Q7 (the 24 hourly bars aggregate to the daily OHLC exactly). Missing
    hourly bars are not a failure: Q7 is then NOT_COMPARABLE with the missing count."""
    r = cal.r_day
    hours = [r + timedelta(hours=h) for h in range(24)]
    d_bar = inputs.daily.at_start(r)
    q6 = [c for c in inputs.conflicts if c == f"day {utc_iso(r)}" or c in {f"hour {utc_iso(h)}" for h in hours}]
    h_bars = [inputs.hourly.at_start(h) for h in hours]
    have = [b for b in h_bars if b is not None]
    if d_bar is None or len(have) < 24:
        q7 = "NOT_COMPARABLE"
    else:
        agg = (have[0].open, max(b.high for b in have), min(b.low for b in have), have[-1].close)
        q7 = "MATCH" if agg == (d_bar.open, d_bar.high, d_bar.low, d_bar.close) else "MISMATCH"
    failures = (["r_daily_bar_missing"] if d_bar is None else []) + (["q6"] if q6 else []) + (
        ["q7_mismatch"] if q7 == "MISMATCH" else [])
    return {"r_day": utc_iso(r), "daily_bar": d_bar is not None, "q6_buckets": q6, "q7": q7,
            "hourly_missing": 24 - len(have), "passed": not failures, "failures": failures,
            "input_hashes": inputs.pulls}


def snapshot_record(roots: Roots, date: datetime) -> dict[str, Any]:
    """The record date's order-book snapshot (G2): of the valid snapshots, the earliest server time
    (ties: the first received); VALID or NONE."""
    best: tuple[int, str, Path, dict[str, Any]] | None = None
    day_dir = roots.orderbook / date.strftime("%Y-%m-%d")
    for f in (p for p in _files(day_dir, "*.json") if p.parent == day_dir):
        m = json.loads(f.read_text(encoding="utf-8"))
        if m.get("valid") and m.get("parsed"):
            key = (int(m["parsed"]["server_ms"]), m["received_utc"], f, m)
            if best is None or key[:2] < best[:2]:
                best = key
    if best is None:
        return {"status": "NONE"}
    return {"status": "VALID", "file": _rel(best[2], roots), "sha256": sha256_file(best[2])} | best[3]["parsed"]




RECORD_NOT_AFTER = timedelta(hours=23, minutes=50)  # leaves the run time to make its hash file within the day


def _final_status(before: dict[str, Any], st: lf.CellState, g1_change: dict[str, Any] | None) -> dict[str, Any]:
    """The status record after every transition of the date (engine, then G1), keeping the recovery marker."""
    out = lf.status_record(st)
    change = before.get("change")
    if g1_change is not None:
        change = g1_change if change is None else {
            "from": change["from"], "reason": f"{change['reason']}+{g1_change['reason']}",
            "measure_time": g1_change["measure_time"]}
    if change is not None:
        out["change"] = change
    if "recovered" in before:
        out["recovered"] = before["recovered"]
    return out


def _compute_date(states: dict[str, lf.CellState], date: datetime, inputs: Inputs, cal: lf.Calendar, *,
                  now: datetime, today: datetime, trial: bool) -> tuple[dict[str, Any], dict[str, lf.CellState],
                                                                        dict[str, Any], dict[str, Any] | None]:
    """One record date for the given cells (each at its state after the previous date): the cell records, the
    new states, the G1 entries of the candidates among them and the first-decision check. record() and
    replay_run() both use it, so a run is reproduced from its start states and inputs (prereg G4)."""
    day = cal.day_of_record_date(date)
    recovered = date < today
    check = first_decision_check(inputs, cal) if day == cal.d0 else None
    force = None if check is None or check["passed"] else "first_decision_check:" + "+".join(check["failures"])
    cells: dict[str, Any] = {}
    new_states: dict[str, lf.CellState] = {}
    for key, st in states.items():
        r = ddc.step_cell(st, day, inputs.daily, inputs.hourly, cal, now=now, trial=trial, force_missing=force)
        new_states[key] = r.state
        cells[key] = r.records
        if recovered:
            cells[key]["status"]["recovered"] = {"marker": "RECOVERED", "recovery_run_date": utc_iso(today)}
    g1: dict[str, Any] = {}
    for c in CANDIDATES:
        key = f"{c}/{lf.SCENARIO_JUDGED}"
        if key not in new_states:
            continue  # this date's original record of the candidate stands
        if states[key].progress in (lf.STOPPED_RISK, lf.NOT_EVALUABLE):
            g1[c] = {"required": False, "reason": states[key].progress}
            continue
        problems = ["recovered"] if recovered else candidate_problems(cells[key], c, trial=trial)
        if not inputs.pulls:
            problems.append("input hashes")
        change = g1_update(new_states[key], date, not problems, trial=trial)
        cells[key]["status"] = _final_status(cells[key]["status"], new_states[key], change)
        g1[c] = {"recorded": not problems, "problems": problems}
    return cells, new_states, g1, check


def _day0(t: datetime) -> datetime:
    return t.replace(hour=0, minute=0, second=0, microsecond=0)


def _parse(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


@_locked(0)
@_journaled(0)
def record(roots: Roots, *, now: datetime, code_commit: str, clean: bool,
           utcnow: Callable[[], datetime] = lambda: datetime.now(UTC), hash_mirror: Path | None = None,
           deadline: datetime | None = None) -> list[Path]:
    """Records of every record date from each cell's checkpoint through today (UTC). `deadline`: the run limit
    (9.2); past it nothing is published (no hash file, no commit marker; the records written stay uncommitted,
    D14). Earlier dates are
    recovered (RECOVERED with today's date; G1 missing dates). Then the daily hash file, which lists every
    finished file of the study not listed before, and the commit marker that makes this run's records count
    (D14). One run per study at a time (StudyLock). Before the dates: the weekly quality checks that are due
    (R4). Then the missed dates before today (recovered while a stop is still pending), then the confirmation
    of a pending risk stop whose check is there (R3), then today; a candidate whose stop is confirmed is no
    longer stepped (stop rule 1: its records stop). After the commit marker: copies of the hash
    file and the marker under `hash_mirror` (R5)."""
    now = _now_utc(now)
    if roots.mode != "fixture" and (not clean or code_commit == "unknown"):
        raise RecorderError("records are made only from committed code (a clean worktree, known commit)")
    if roots.mode == "study" and hash_mirror is None:
        raise RecorderError("study records need the hash mirror (--hash-mirror or $MONEYLAB_LT_FWD2_HASH_MIRROR): its "
                            "publication intents and copies are the evidence outside the study folder (D22)")
    start_doc, cal = load_start(roots)
    today = _day0(now)
    if not today + RECORD_NOT_BEFORE <= now < today + RECORD_NOT_AFTER:
        raise RecorderError(f"record runs between 01:05 and 23:50 UTC, not {utc_iso(now)}")
    with StudyLock(roots):
        _refuse_rollback(roots, hash_mirror)
        committed = _committed_runs(roots)
        late = clock_problem(committed, now)
        if late is not None:
            raise RecorderError(late)
        cps = cell_checkpoints(roots, committed)
        keys = [f"{s}/{e}" for s in ddc.STRATEGIES for e in lf.SCENARIOS_DAILY]
        states: dict[str, lf.CellState] = {}
        done: dict[str, datetime] = {}  # the last record date each cell has
        source: dict[str, dict[str, str]] = {}  # the end state each cell starts the next date from (G4)
        for key in keys:
            if key in cps:
                f, rdate, cell = cps[key]
                states[key], done[key] = ddc.state_from_doc(cell), _parse(rdate)
                source[key] = {"file": _rel(f, roots), "sha256": sha256_file(f)}
            else:
                s, e = key.split("/")
                states[key], done[key] = ddc.initial_state(s, e), cal.j0 - lf.DAY
        written: list[Path] = []
        runs: list[list[str]] = []
        for monday in weekly_mondays(cal, now):  # R4: due weekly checks (create-new, once per Monday)
            if not quality_files(roots, monday.strftime("%Y-%m-%d"), "weekly"):
                written.append(write_quality(roots, "weekly", now=now, cal=cal, monday=monday,
                                             code_commit=code_commit, clean=clean)[0])
        last_date = min(today, cal.final + lf.DAY)
        inputs = load_inputs(roots, before=now)
        if lost := committed_inputs_problems(committed, inputs):
            raise RecorderError(f"integrity: pulls used by committed runs are missing or changed: {lost}")
        trial = roots.mode == "trial"

        def stepping() -> list[str]:  # a confirmed stop (stop rule 1) or a cancel hold (D18) ends the records
            stopped = {c for c in CANDIDATES if states[f"{c}/{lf.SCENARIO_JUDGED}"].progress == lf.STOPPED_RISK
                       or recording_stopped(roots, c)}
            return [k for k in keys if k.split("/")[0] not in stopped]

        def step_dates(until: datetime) -> None:
            cells_now = stepping()
            if not cells_now:
                return
            date = min(done[k] for k in cells_now) + lf.DAY
            while date <= until:
                stepped = [k for k in cells_now if done[k] < date]  # cells whose own checkpoint is before it
                cells, new_states, g1, check = _compute_date({k: states[k] for k in stepped}, date, inputs, cal,
                                                             now=now, today=today, trial=trial)
                stamp = _stamp(now)
                date_dir = roots.study / "records" / date.strftime("%Y-%m-%d")
                recovered = date < today
                run_doc = {"schema": SCHEMA, "study": ddc.STUDY_ID, "label": start_doc["label"],
                           "mode": roots.mode, "record_date": utc_iso(date),
                           "signal_day": utc_iso(cal.day_of_record_date(date)),
                           "run_utc": utc_iso(now), "recovered": recovered,
                           "recovery_run_date": utc_iso(today) if recovered else None,
                           "code_commit": code_commit,
                           "start_record_sha256": sha256_file(roots.study / "start.json"),
                           "start_states": {k: source.get(k) for k in stepped},  # None: the initial state
                           # the exact cutoff (microseconds): pulls finished strictly before it are the inputs
                           "input_cutoff_utc": now.isoformat(),
                           "inputs": inputs.pulls, "inputs_excluded": inputs.excluded,
                           "input_conflicts": inputs.conflicts, "first_decision_check": check,
                           "orderbook_snapshot": snapshot_record(roots, date), "g1": g1,
                           "decisions": list(DECISIONS), "cells": cells}
                run_file = _create(date_dir / f"run_{stamp}.json", _json_bytes(run_doc))
                end_doc = {"schema": SCHEMA, "study": ddc.STUDY_ID, "record_date": utc_iso(date),
                           "run_utc": utc_iso(now), "run_file": _rel(run_file, roots),
                           "run_sha256": sha256_file(run_file),
                           "cells": {k: ddc.state_to_doc(v) for k, v in new_states.items()}}
                end_path = _create(date_dir / f"end_state_{stamp}.json", _json_bytes(end_doc))
                written.extend([run_file, end_path])
                runs.append([_rel(end_path, roots), _rel(run_file, roots)])
                end_ref = {"file": _rel(end_path, roots), "sha256": sha256_file(end_path)}
                for key in stepped:
                    states[key], done[key], source[key] = new_states[key], date, end_ref
                date += lf.DAY

        # review 7 MAJOR-01: the missed dates before today are recovered first, while a stop is still pending
        # (their G1 entries count); then the confirmations that are due; then today's date
        step_dates(min(today - lf.DAY, last_date))
        for c in CANDIDATES:  # R3: a pending stop whose confirmation check is there
            key = f"{c}/{lf.SCENARIO_JUDGED}"
            qc = confirmation_check(roots, states[key])
            if qc is None or holds(roots, c):
                continue  # a hold (D18) keeps the stop pending and the candidate recorded
            check_hashes(roots, qc[1])
            q_inputs = check_inputs(roots, qc[1]) if qc[1]["status"] == ev.PASS else None
            out = apply_confirmation(c, states[key], qc[1], q_inputs, cal, done[key])
            if out is None:
                continue
            new, outcome, extra = out
            if outcome == CANCELLED_STOP:  # D18: a cancel hold; the candidate is no longer recorded from here
                written.append(write_cancel_hold(roots, c, qc, extra, record_date=done[key], now=now,
                                                 code_commit=code_commit))
                continue
            run_file, end_path = _write_confirmation(roots, start_doc, key, states[key], new, outcome, extra,
                                                     qc, now=now, code_commit=code_commit, source=source.get(key),
                                                     record_date=done[key])
            written += [run_file, end_path]
            runs.append([_rel(end_path, roots), _rel(run_file, roots)])
            states[key], source[key] = new, {"file": _rel(end_path, roots), "sha256": sha256_file(end_path)}
        step_dates(last_date)
        held_new = [f for f in unlisted_files(roots) if f.is_relative_to(roots.study / "holds")]
        if not written and not held_new:
            last = max(done[k] for k in stepping()) if stepping() else max(done.values())
            raise RecorderError(f"nothing to record: the checkpoint is for {utc_iso(last)}")
        if deadline is not None and _now_utc(utcnow()) >= deadline:
            raise RecorderError(f"run limit: {utc_iso(deadline)} passed before the hash file; nothing is published "
                                "(the retry slot or the next run recovers, 9.2)")
        manifest = write_daily_hashes(roots, utcnow=utcnow, deadline=deadline)
        if hash_mirror is not None:  # outside the study folder before the local publication (review 15)
            written.append(write_publication_intent(roots, manifest, runs, hash_mirror, utcnow=utcnow))
        marker = commit_run(roots, manifest, runs, utcnow=utcnow, deadline=deadline)
        written += [manifest, marker]
    if hash_mirror is not None:
        written += mirror_hashes(roots, [manifest, marker], hash_mirror)
    return written


@_locked(0)
def daily_run(roots: Roots, client_for: Callable[[str, datetime], UpbitCandleClient], *, now: datetime,
              code_commit: str, clean: bool, max_pages: int, utcnow: Callable[[], datetime] = lambda: datetime.now(UTC),
              hash_mirror: Path | None = None, enforce_slot: bool = True) -> dict[str, Any]:
    """One daily run (9.2): the daily collection, then the records. The slot is checked first (enforce_slot):
    the regular 02:20 run, or the 14:20 retry when the day has no daily hash file. The run limit is start + 1 h
    for every request (admission device) and before the hash file. A failed collection (HTTP 429, sec = 0, a
    deferral, a transport or server error) in the regular slot ends the run without records, so the retry slot
    collects again; in the retry slot (no later slot that day) the records are made with the data there is
    (a missing close is INPUT_MISSING by the engine). `client_for(kind, deadline)`: the admitted candle client."""
    now = _now_utc(now)
    slot = daily_slot(roots, now) if enforce_slot else "unchecked"
    check_mode_after_start(roots, readiness=None)  # a refused trial claims nothing (review 8 MAJOR 1)
    if enforce_slot:  # one run per slot: a second invocation never sends in the same slot (review 2 MAJOR 6)
        # the claim names the mode: the trial and the study share the request folder, and a trial run that is
        # refused inside the lock (the study started meanwhile) never takes the study's slot (review 8 MAJOR 1)
        claim = RequestBudget(roots, utcnow=lambda: now).day_dir(now) / f"daily_{roots.mode}_{slot}.json"
        try:
            _create_plain(claim, _json_bytes({"schema": SCHEMA, "study": ddc.STUDY_ID, "kind": "daily_slot",
                                              "slot": slot, "claimed_utc": utc_iso(now), "pid": os.getpid()}))
        except FileExistsError as exc:
            raise RecorderError(f"the {slot} slot of {now.strftime('%Y-%m-%d')} already ran ({claim.name}): not "
                                "run again in the same slot (9.1)") from exc
    deadline = now + RUN_LIMIT
    out: dict[str, Any] = {"slot": slot, "deadline_utc": utc_iso(deadline), "collect": None, "collect_error": None,
                           "written": []}
    try:
        out["collect"] = collect(client_for("daily", deadline), roots, now=now, max_pages=max_pages, utcnow=utcnow,
                                 hash_mirror=hash_mirror)
    except (RecorderError, ProviderError) as exc:
        status = getattr(exc.diagnostics, "status_code", None) if isinstance(exc, ProviderError) else None
        if status in STOP_STATUSES:  # never retried, and no records on top (CLAUDE.md, 9.1; review 1 MAJOR 7)
            raise RecorderError(f"HTTP {status} from the candle endpoint: stopped, not retried and nothing "
                                "recorded (the cause is not assumed)") from exc
        out["collect_error"] = f"{type(exc).__name__}: {exc}"
        if slot != "retry":
            return out
    out["written"] = record(roots, now=_now_utc(utcnow()), code_commit=code_commit, clean=clean, utcnow=utcnow,
                            hash_mirror=hash_mirror, deadline=deadline)
    return out


def check_standalone_record_time(now: datetime) -> None:
    """`lt-fwd2-record` on its own (recovery) runs only after the day's daily slots: from the retry slot's run
    limit (15:20 UTC) to 23:50. Earlier it could publish the day's records before the 02:20 collection, or make
    the daily hash file that closes the 14:20 retry slot (9.2, review 2 MAJOR 5)."""
    now = _now_utc(now)
    day = _day0(now)
    if not day + RETRY_SLOT + RUN_LIMIT <= now < day + RECORD_NOT_AFTER:
        raise RecorderError(f"lt-fwd2-record on its own runs between 15:20 and 23:50 UTC (after the daily slots; "
                            f"the daily run records at 02:20 and 14:20), not {utc_iso(now)}")


def day_plan(roots: Roots, now: datetime) -> dict[str, Any]:
    """The day's request plan (9.1, shown by a dry run before readiness): the slots, the most requests each may
    send, the budget and what it keeps for higher priorities. Reads the day's request records; no request."""
    now = _now_utc(now)
    day = _day0(now)
    budget = RequestBudget(roots, utcnow=lambda: now)
    used = budget.used(now)
    regular = sum(pages_needed(p) for p in collect_plan(day + DAILY_SLOT))
    rows = [{"kind": "snapshot", "utc": "00:59:10 / :30 / :50", "max_requests": SNAPSHOT_RESERVE},
            {"kind": "daily", "utc": "02:20 (limit 03:20)", "max_requests": regular},
            {"kind": "daily", "utc": "14:20 retry, only without that day's hash file (limit 15:20)",
             "max_requests": regular},
            {"kind": "weekly quality", "utc": "Monday 03:30 (offline)", "max_requests": 0},
            {"kind": "hash backup", "utc": " / ".join(HASH_BACKUP_TIMES) + " (proposed; outside this recorder)",
             "max_requests": 0}]
    return {"study": ddc.STUDY_ID, "date": day.strftime("%Y-%m-%d"), "budget": DAY_BUDGET,
            "planned_max": sum(r["max_requests"] for r in rows), "used_so_far": used,
            "kept_for_higher_by_risk_refill": budget.reserved_above("risk_refill", now, used),
            "kept_for_higher_by_other": budget.reserved_above("other", now, used),
            "candle_admission": {"window": CANDLE_WINDOW, "min_gap_seconds": CANDLE_MIN_GAP, "retries": 0},
            "slots": rows}


def intent_dir(roots: Roots, mirror: Path) -> Path:
    return mirror / roots.study.name / "intents"


def write_publication_intent(roots: Roots, manifest: Path, runs: list[list[str]], mirror: Path, *,
                             utcnow: Callable[[], datetime] = lambda: datetime.now(UTC)) -> Path:
    """Create-new, in the hash mirror, after the day's hash file and before the commit marker (D22, review 15):
    the hash file this run is about to publish (path, SHA-256) and its runs. A publication the study folder later
    lacks is then visible even if the run stopped before its mirror copies."""
    t = _now_utc(utcnow())
    return _create(intent_dir(roots, mirror) / f"intent_{_stamp(t)}.json", _json_bytes(
        {"schema": SCHEMA, "study": ddc.STUDY_ID, "kind": "publication_intent", "manifest": _rel(manifest, roots),
         "manifest_sha256": sha256_file(manifest), "runs": runs, "intent_utc": utc_iso(t)}))


def intent_problems(roots: Roots, mirror: Path) -> list[str]:
    """Publication intents whose hash file the study folder lacks or holds with other bytes. An intent whose hash
    file is there unchanged is either published (a marker names it) or a run that stopped before its marker
    (D14: its files are listed later, it never counts); neither is a problem. Unreadable intents are."""
    out = []
    for f in _files(intent_dir(roots, mirror), "intent_*.json"):
        try:
            doc = _read_json(f)
            m = _abs(doc["manifest"], roots)
            ok = _is_file(m) and sha256_file(m) == doc["manifest_sha256"]
        except (OSError, ValueError, KeyError, TypeError):
            ok, doc = False, {"manifest": "?"}
        if not ok:
            out.append(f"{f.name}: the study folder lacks the hash file {doc.get('manifest')} this intent was about "
                       "to publish, or it differs (publication intent)")
    return out


def mirror_path(roots: Roots, f: Path, mirror: Path) -> Path:
    return mirror / roots.study.name / f.relative_to(roots.study)


def mirror_hashes(roots: Roots, files: list[Path], mirror: Path) -> list[Path]:
    """R5: create-new copies of the day's hash file and commit marker under `mirror` (a second disk or folder),
    written after the commit, so a lost or edited hashes/ can be detected (lt-fwd2-status compares the bytes).
    A copy that fails does not undo the committed run; the error is raised after the run is complete."""
    out = []
    for f in files:
        out.append(_create(mirror_path(roots, f, mirror), f.read_bytes()))
    return out


def rollback_evidence(roots: Roots, mirror: Path) -> list[str]:
    """mirror_problems without the missing mirror copies (a failed copy is allowed, D22): hash files that only
    the mirror has or whose copy differs. They mean the study folder was restored or changed on its own; recording
    and the final steps refuse then, and both histories stay for the user's reconciliation (review 14)."""
    return [p for p in mirror_problems(roots, mirror) if not p.endswith(": no mirror copy")]


def _refuse_rollback(roots: Roots, mirror: Path | None) -> None:
    if mirror is not None and (bad := rollback_evidence(roots, mirror)):
        raise RecorderError(f"the hash mirror holds publication evidence the study folder lacks or that differs "
                            f"(the study folder restored on its own?): {bad[:3]}{' ...' if len(bad) > 3 else ''} "
                            f"({len(bad)}); nothing is recorded or graded until the user reconciles both (D22)")


def mirror_problems(roots: Roots, mirror: Path) -> list[str]:
    """hashes/ files whose mirror copy is missing or differs, mirror copies whose hashes/ file is missing
    (a rolled-back hashes/) (R5), publication intents the study folder does not hold and journal copies whose
    study file is missing or differs (D22)."""
    out = []
    base = roots.study / "hashes"
    for f in _files(base, "*.json"):
        m = mirror_path(roots, f, mirror)
        if not _is_file(m):
            out.append(f"{_rel(f, roots)}: no mirror copy")
        elif m.read_bytes() != f.read_bytes():
            out.append(f"{_rel(f, roots)}: mirror copy differs")
    mbase = mirror / roots.study.name / "hashes"
    for m in _files(mbase, "*.json"):
        if not _is_file(base / m.relative_to(mbase)):
            out.append(f"{_rel(base / m.relative_to(mbase), roots)}: only in the mirror (hashes/ lost or rolled "
                       "back)")
    return out + intent_problems(roots, mirror) + journal_problems(roots, mirror)


def _write_confirmation(roots: Roots, start_doc: dict[str, Any], key: str, before: lf.CellState,
                        new: lf.CellState, outcome: str, extra: dict[str, Any], qc: tuple[Path, dict[str, Any]], *,
                        now: datetime, code_commit: str, source: dict[str, str] | None,
                        record_date: datetime) -> tuple[Path, Path]:
    """A risk-confirmation run (R3) for a confirmed stop, NOT_EVALUABLE or a deferred check: the outcome, the
    check it used and the status change; its end state is the cell's checkpoint from then on. A cancel writes a
    cancel hold instead (D18). The original records and their hashes stay as they are."""
    status = lf.status_record(new)
    status["change"] = {"from": {"progress": before.progress, "risk": before.risk}, "reason": outcome,
                        "measure_time": extra.get("measure_time")}
    stamp = f"{_stamp(now)}_confirm-{key.split('/')[0]}"  # both candidates can be confirmed in one run
    date_dir = roots.study / "records" / record_date.strftime("%Y-%m-%d")
    run_doc = {"schema": SCHEMA, "study": ddc.STUDY_ID, "label": start_doc["label"], "mode": roots.mode,
               "kind": "risk_confirmation", "record_date": utc_iso(record_date),
               "signal_day": utc_iso(record_date - lf.DAY), "run_utc": utc_iso(now), "recovered": False,
               "recovery_run_date": None, "code_commit": code_commit,
               "start_record_sha256": sha256_file(roots.study / "start.json"), "start_states": {key: source},
               "check_file": {"file": _rel(qc[0], roots), "sha256": sha256_file(qc[0])},
               "input_cutoff_utc": qc[1]["input_cutoff_utc"], "inputs": qc[1]["inputs"], "outcome": outcome,
               "confirmation": extra.get("confirmation"), "corrections": extra.get("corrections", {}),
               "version": new.version, "g1": {}, "decisions": list(DECISIONS),
               "cells": {key: {"status": status}}}
    run_file = _create(date_dir / f"run_{stamp}.json", _json_bytes(run_doc))
    end_doc = {"schema": SCHEMA, "study": ddc.STUDY_ID, "kind": "risk_confirmation", "record_date": utc_iso(record_date),
               "run_utc": utc_iso(now), "run_file": _rel(run_file, roots), "run_sha256": sha256_file(run_file),
               "cells": {key: ddc.state_to_doc(new)}}
    return run_file, _create(date_dir / f"end_state_{stamp}.json", _json_bytes(end_doc))


def _check_deadline(deadline: datetime | None, t: datetime, what: str) -> None:
    if deadline is not None and t >= deadline - RUN_MARGIN:  # Y15
        raise RecorderError(f"run limit: {utc_iso(deadline)} passed before the {what}; nothing is published (the "
                            "retry slot or the next run recovers, 9.2)")


def commit_run(roots: Roots, manifest: Path, runs: list[list[str]], *,
               utcnow: Callable[[], datetime] = lambda: datetime.now(UTC), deadline: datetime | None = None
               ) -> Path:
    """The commit marker (D14): written after the hash file, with the clock read after that write, so its
    `published_utc` is not before the hash file was complete. A run's records count only through a marker; a
    run that stops before it leaves files that are listed later but never start a run. With `deadline` (the run
    limit) no marker is written at or after it (review 4 MAJOR 3)."""
    digest = sha256_file(manifest)  # every read before the clock: nothing slow between the check and the write
    published = _now_utc(utcnow())
    _check_deadline(deadline, published, "commit marker")
    doc: dict[str, Any] = {"schema": SCHEMA, "study": ddc.STUDY_ID, "manifest": _rel(manifest, roots),
           "manifest_sha256": digest, "runs": runs, "published_utc": utc_iso(published)}
    if not runs:  # an execution that wrote only quality checks (e.g. a Monday check after 03:30): no run is committed
        doc["quality_only"] = True
    return _create(roots.study / "hashes" / published.strftime("%Y-%m-%d") / f"published_{_stamp(published)}.json",
                   _json_bytes(doc),  # again after the mirror copy, at the local publication (review 6 MAJOR 4)
                   before_local=lambda: _check_deadline(deadline, _now_utc(utcnow()), "commit marker"))


def replay_run(roots: Roots, run_file: Path, *, code_commit: str) -> list[str]:
    """Differences between a committed run record and its replay (empty: fully reproduced, prereg G4). Checked:
    the code commit the caller runs (`code_commit`) and the start record's SHA-256 against the run's; each
    stepped cell starts from the end-state file its `start_states` names (SHA-256, the cell, the preceding
    record date) or from the initial state; the inputs are the pulls finished strictly before the recorded
    `input_cutoff_utc`, which must equal the run's list. The replayed cells, G1 entries, first-decision check
    and end states must equal the recorded ones. A difference in "code_commit" or "start_record" means the
    economic equality of the rest is not a full G4 reproduction."""
    run = _read_json(run_file)
    end = _read_json(run_file.with_name(run_file.name.replace("run_", "end_state_", 1)))
    _, cal = load_start(roots)
    if run.get("kind") == "risk_confirmation":
        return _replay_confirmation(roots, run, end, cal, code_commit)
    diffs = []
    if code_commit != run["code_commit"]:
        diffs.append("code_commit")
    if sha256_file(roots.study / "start.json") != run["start_record_sha256"]:
        diffs.append("start_record")
    date, now = _parse(run["record_date"]), datetime.fromisoformat(run["input_cutoff_utc"])
    states: dict[str, lf.CellState] = {}
    for key, src in run["start_states"].items():
        if src is None:
            s, e = key.split("/")
            states[key] = ddc.initial_state(s, e)
            continue
        f = _abs(src["file"], roots)
        if not _is_file(f) or sha256_file(f) != src["sha256"]:
            raise RecorderError(f"integrity: start state {src['file']} of {key} is missing or changed")
        doc = _read_json(f)
        if key not in doc["cells"] or _parse(doc["record_date"]) != date - lf.DAY:
            raise RecorderError(f"start state {src['file']} has no {key} for the preceding record date")
        states[key] = ddc.state_from_doc(doc["cells"][key])
    # exactly the recorded pulls (prereg G4 "기록된 입력 목록"), each still finished before the run's cutoff and
    # with the same pull.json digest; a pull that appears later is never applied to an existing record
    inputs = load_inputs(roots, before=now, only={p["dir"] for p in run["inputs"]})
    if inputs.pulls != run["inputs"]:
        raise RecorderError("the recorded input pulls differ from the run's input list (digest or content)")
    cells, new_states, g1, check = _compute_date(states, date, inputs, cal, now=now, today=_day0(now),
                                                 trial=run["mode"] == "trial")
    if json.loads(_json_bytes(cells)) != run["cells"]:
        diffs.append("cells")
    if g1 != run["g1"]:
        diffs.append("g1")
    if json.loads(_json_bytes(check)) != run["first_decision_check"]:
        diffs.append("first_decision_check")
    if {k: ddc.state_to_doc(v) for k, v in new_states.items()} != end["cells"]:
        diffs.append("end state")
    return diffs


def _replay_confirmation(roots: Roots, run: dict[str, Any], end: dict[str, Any], cal: lf.Calendar,
                         code_commit: str) -> list[str]:
    """G4 of a risk-confirmation run: the same start state, the same check record (SHA-256) and its inputs give
    the same outcome, status, version and end state."""
    diffs = []
    if code_commit != run["code_commit"]:
        diffs.append("code_commit")
    if sha256_file(roots.study / "start.json") != run["start_record_sha256"]:
        diffs.append("start_record")
    (key, src), = run["start_states"].items()
    f = _abs(src["file"], roots)
    if not _is_file(f) or sha256_file(f) != src["sha256"]:
        raise RecorderError(f"integrity: start state {src['file']} of {key} is missing or changed")
    cur = ddc.state_from_doc(_read_json(f)["cells"][key])
    qf = _abs(run["check_file"]["file"], roots)
    if not _is_file(qf) or sha256_file(qf) != run["check_file"]["sha256"]:
        raise RecorderError(f"integrity: check record {run['check_file']['file']} is missing or changed")
    q = _read_json(qf)
    if q["inputs"] != run["inputs"] or q["input_cutoff_utc"] != run["input_cutoff_utc"]:
        diffs.append("inputs")
    check_hashes(roots, q)
    inputs = check_inputs(roots, q) if q["status"] == ev.PASS else None
    out = apply_confirmation(key.split("/")[0], cur, q, inputs, cal, _parse(run["record_date"]))
    if out is None:
        return diffs + ["outcome"]
    new, outcome, extra = out
    if outcome != run["outcome"]:
        diffs.append("outcome")
    for name in ("corrections", "confirmation"):
        if json.loads(_json_bytes(extra.get(name, {} if name == "corrections" else None))) != run.get(name):
            diffs.append(name)
    status = lf.status_record(new)
    status["change"] = {"from": {"progress": cur.progress, "risk": cur.risk}, "reason": outcome,
                        "measure_time": extra.get("measure_time")}
    if json.loads(_json_bytes(status)) != run["cells"][key]["status"]:
        diffs.append("status")
    if new.version != run["version"]:
        diffs.append("version")
    if ddc.state_to_doc(new) != end["cells"][key]:
        diffs.append("end state")
    return diffs


def _pull_finished(d: Path) -> bool:
    """A pull directory no longer changes: pull.json says complete or failed and has a finish time."""
    try:
        doc = json.loads((d / PULL_FILE).read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return False  # not written yet, or being written
    except OSError as exc:
        raise RecorderError(f"integrity: cannot read {d / PULL_FILE}: {exc} (retry when it is readable)") from exc
    return doc.get("status") in ("complete", "failed") and bool(doc.get("finished_utc"))


def unlisted_files(roots: Roots) -> list[Path]:
    """Files of the study (snapshots, finished pulls, start record, records) that no earlier daily hash file
    lists. A pull still being written is left for a later hash file (its pull.json changes until it ends)."""
    listed = _listed(roots)
    out: list[Path] = []
    out += _files(roots.orderbook)
    out += _files(roots.requests, "*.json")  # the request budget journal (9.1); the run lock is not evidence
    for d in _subdirs(roots.candles):
        if _pull_finished(d):
            out += _files(d)
    if _exists(roots.study / "start.json"):
        out.append(roots.study / "start.json")
    out += _files(roots.study / "records", "*.json")
    out += _files(roots.study / "quality", "*.json")  # quality check records (R4)
    out += _files(roots.study / "holds", "*.json")  # user holds (D18)
    out += _files(roots.study / "reports", "*.json")  # interim and final reports
    # earlier commit markers (each names its own hash file's SHA-256)
    out += _files(roots.study / "hashes", "published_*.json")
    return sorted(p for p in out if _rel(p, roots) not in listed)


def write_daily_hashes(roots: Roots, *, utcnow: Callable[[], datetime] = lambda: datetime.now(UTC),
                       deadline: datetime | None = None) -> Path:
    """The daily hash file. Files are listed and hashed first, then the clock is read for its date and
    `created_utc`. G1 credit comes from the commit marker written after it (commit_run, D14). With `deadline`
    no hash file is written at or after it, however long the hashing took (review 4 MAJOR 3)."""
    files = [{"path": _rel(p, roots), "sha256": sha256_file(p)} for p in unlisted_files(roots)]
    now = _now_utc(utcnow())
    _check_deadline(deadline, now, "hash file")
    doc = {"schema": SCHEMA, "study": ddc.STUDY_ID, "mode": roots.mode, "date": utc_iso(_day0(now)),
           "created_utc": utc_iso(now), "files": files}
    return _create(roots.study / "hashes" / now.strftime("%Y-%m-%d") / f"daily_hashes_{_stamp(now)}.json",
                   _json_bytes(doc),  # again after the mirror copy (review 8 MAJOR 3)
                   before_local=lambda: _check_deadline(deadline, _now_utc(utcnow()), "hash file"))


# --- interim and final reports ---------------------------------------------------------------------------------

def _report_guard(roots: Roots, code_commit: str, clean: bool) -> None:
    if roots.mode == "trial":
        raise RecorderError("the DRY_RUN trial has no performance (D11): no report")
    if roots.mode != "fixture" and (not clean or code_commit == "unknown"):
        raise RecorderError("reports are made only from committed code (a clean worktree, known commit)")


def _candidate_states(roots: Roots) -> dict[str, tuple[str, lf.CellState] | None]:
    cps = cell_checkpoints(roots)
    out: dict[str, tuple[str, lf.CellState] | None] = {}
    for c in CANDIDATES:
        key = f"{c}/{lf.SCENARIO_JUDGED}"
        out[c] = (cps[key][1], ddc.state_from_doc(cps[key][2])) if key in cps else None
    return out


def _require_records_through(roots: Roots, through: datetime, what: str) -> dict[str, tuple[str, lf.CellState]]:
    """Every candidate still recorded (ACTIVE) has committed records through `through`: missed dates are
    recovered by lt-fwd2-record first, so their G1 missing dates are counted (MAJOR 5)."""
    states = _candidate_states(roots)
    out = {}
    for c, v in states.items():
        if v is None:
            raise RecorderError(f"{what}: candidate {c} has no committed record")
        rdate, st = v
        if st.progress == lf.ACTIVE and _parse(rdate) < through:
            raise RecorderError(f"{what}: candidate {c} is recorded through {rdate[:10]}, not "
                                f"{through.strftime('%Y-%m-%d')}; run lt-fwd2-record first (missed dates are "
                                "recovered and counted)")
        out[c] = v
    return out


def snapshots_through(roots: Roots, cal: lf.Calendar, through: datetime) -> dict[str, dict[str, Any]]:
    out, t = {}, cal.j0
    while t <= through:
        out[t.strftime("%Y-%m-%d")] = snapshot_record(roots, t)
        t += lf.DAY
    return out


def day_cutoff(roots: Roots, record_date: datetime) -> str | None:
    """The publication time of the recording execution of `record_date` (review 3 MINOR-04): the earliest
    commit that has a run of that date for every candidate still recorded then (the latest of the candidates'
    earliest such commits)."""
    first: dict[str, str] = {}
    for doc, run, published, _ in _committed_runs(roots):
        if run.get("kind") == "risk_confirmation" or run["record_date"] != utc_iso(record_date):
            continue
        for c in CANDIDATES:
            key = f"{c}/{lf.SCENARIO_JUDGED}"
            # only an eligible cell (review 11 MINOR-02): a late original is not the day's record, its recovery is
            if key in doc["cells"] and _cell_good(key, run, published) and (c not in first or published < first[c]):
                first[c] = published
    return max(first.values()) if first else None


def replay_all(roots: Roots, code_commit: str, through: datetime, published_by: str | None = None
               ) -> dict[str, Any]:
    """G4 over every committed run (dates, recoveries, confirmations) with record date <= `through` (and, with
    `published_by`, published by then)."""
    runs = sorted((r for r in _committed_runs(roots) if _parse(r[1]["record_date"]) <= through
                   and (published_by is None or r[2] <= published_by)),
                  key=lambda r: (r[1]["run_utc"], r[3].name))
    out = []
    for doc, _, _, _ in runs:
        diffs = replay_run(roots, _abs(doc["run_file"], roots), code_commit=code_commit)
        if diffs:
            out.append({"run_file": doc["run_file"], "differences": diffs})
    return {"runs": len(runs), "mismatches": out, "status": "MATCH" if runs and not out else (
        "MISMATCH" if out else "NO_COMMITTED_RUN")}


def states_at(roots: Roots, through: datetime, published_by: str | None = None) -> dict[str, lf.CellState]:
    """The candidates' E0 states of the latest committed end state with record date <= `through` (published by
    `published_by`)."""
    runs = sorted((r for r in _committed_runs(roots) if _parse(r[0]["record_date"]) <= through
                   and (published_by is None or r[2] <= published_by)),
                  key=lambda r: (r[0]["record_date"], r[0]["run_utc"], r[3].name), reverse=True)
    out: dict[str, lf.CellState] = {}
    gone = _superseded(runs, roots)
    for doc, run, published, path in runs:
        for c in CANDIDATES:
            key = f"{c}/{lf.SCENARIO_JUDGED}"
            if c not in out and key in doc["cells"] and _cell_good(key, run, published) \
                    and (_rel(path, roots), key) not in gone:
                out[c] = ddc.state_from_doc(doc["cells"][key])
    return out


def daily_fills(daily: dict[str, dict[str, Any]], through: datetime) -> list[dict[str, Any]]:
    """Regular E0 fills on the scheduled bar booked in the (corrected) daily ledger through `through`."""
    out = []
    for rdate in sorted(daily):
        if _parse(rdate) > through:
            continue
        for b in daily[rdate].get("fills_booked", []):
            if b.get("kind") == "primary" and not b.get("virtual"):
                out.append({"side": b["order"]["side"], "ref_price": Decimal(b["ref_price"]),
                            "fill_time": b["fill_time"]})
    return out


@_locked(0)
@_journaled(0)
def write_interim_report(roots: Roots, t: int, *, now: datetime, code_commit: str, clean: bool,
                         hash_mirror: Path | None = None) -> tuple[Path, dict[str, Any]]:
    """Interim report t (E12), once per t, after that day's record run (prereg: 그날 기록 실행 뒤): the candidates'
    committed records reach record date J0 + t (M_t). t = 90 adds the operational review from what was committed
    by that day's recording run (D20): G1 per candidate from the states then, G2, a provisional G3 from the
    corrected daily-ledger fills, and G4 replay of every committed run through J0 + t. Report only: it declares
    no pass and changes no value or rule."""
    now = _now_utc(now)
    _report_guard(roots, code_commit, clean)
    start, cal = load_start(roots)
    after = cal.j0 + t * lf.DAY + RECORD_NOT_BEFORE
    if now < after:
        raise RecorderError(f"interim report {t} runs after {utc_iso(after)}")
    if _files(roots.study / "reports", f"interim_{t:03d}_*.json"):
        raise RecorderError(f"interim report {t} exists (once per point)")
    _require_records_through(roots, cal.j0 + t * lf.DAY, f"interim report {t}")
    cutoff = day_cutoff(roots, cal.j0 + t * lf.DAY)  # the data and records of that day's recording execution
    inputs = load_inputs(roots, before=_parse(cutoff) if cutoff else now)
    doc = {"schema": SCHEMA, "study": ddc.STUDY_ID, "mode": roots.mode, "kind": "interim", "start_label": start["label"],
           "input_cutoff_utc": cutoff or now.isoformat(), "inputs": inputs.pulls, "code_commit": code_commit,
           "decisions": [d for d in EVAL_DECISIONS if d.startswith(("E7 ", "E8 ", "E12 "))]
           } | dev.interim(inputs.daily, inputs.hourly, cal, t)
    if t == ev.INTERIM_DAYS[0]:  # 운영 점검: from the committed daily ledger through record date J0 + t
        through = cal.j0 + t * lf.DAY
        snaps = snapshots_through(roots, cal, through)
        at = states_at(roots, through, cutoff)
        doc["operational_review"] = {
            "through_record_date": through.strftime("%Y-%m-%d"),
            "g1": {c: {"missing_dates": list(st.g1_missing), "longest_consecutive": st.g1_longest,
                       "progress": st.progress, "risk": st.risk} for c, st in at.items()},
            "g2": ev.g2(snaps, cal, through),
            "published_by": cutoff,
            "g3_provisional": {c: ev.g3_pairs(daily_fills(daily_ledger_records(
                roots, f"{c}/{lf.SCENARIO_JUDGED}", published_by=cutoff), through), snaps) for c in CANDIDATES},
            "g4": replay_all(roots, code_commit, through, cutoff)}
    return _create(roots.study / "reports" / f"interim_{t:03d}_{_stamp(now)}.json", _json_bytes(doc)), doc


def final_quality(roots: Roots) -> tuple[Path, dict[str, Any]] | None:
    """The final data set: the final recheck if there is one (it exists only under the stop rule 1
    exception and is then the final result for every candidate), else the final check."""
    return latest_quality(roots, "final", "final_recheck") or latest_quality(roots, "final", "final")


DECLARATION_KEYS = ("peeked_before_j0", "user_stopped_after_quality_alert", "ambiguities")


def daily_ledger_records(roots: Roots, key: str, *, with_time: bool = False, published_by: str | None = None
                         ) -> dict[str, Any]:
    """The daily ledger of one cell by record date: committed run records, later runs and the corrected
    version of risk confirmations replacing earlier ones (the latest version of each date), using only commits
    published by `published_by` when given. `with_time`: (record, run_utc of the run that wrote it)."""
    out: dict[str, Any] = {}
    for _, run, published, _ in sorted(_committed_runs(roots), key=lambda r: (r[1]["run_utc"], r[3].name)):
        if published_by is not None and published > published_by:
            continue
        if run.get("kind") == "risk_confirmation":
            if key in run["cells"]:
                out.update({k: (v, run["run_utc"]) for k, v in run.get("corrections", {}).items()})
            continue
        if key in run["cells"]:
            out[run["record_date"]] = (run["cells"][key], run["run_utc"])
    return out if with_time else {k: v[0] for k, v in out.items()}


def bucket_arrivals(roots: Roots, before: datetime) -> dict[tuple[str, datetime], datetime]:
    """(interval, bucket start) -> the creation time of the earliest complete pull that has it."""
    out: dict[tuple[str, datetime], datetime] = {}
    for pdat in pull_data(roots, before=before)[0]:
        t = _pull_created(pdat.dir)
        for b in pdat.bars:
            k = (pdat.interval, b.start_utc)
            if k not in out or t < out[k]:
                out[k] = t
    return out


LEDGER_METADATA = frozenset({"recorded_utc", "run_utc", "recovered", "recovery_run_date"})
LOOKBACK_FOR: dict[str, int] = {}  # DDC-20, B2 and B3 read one daily close (no lookback, 9.3)


def ledger_differences(daily: dict[str, Any], final: list[dict[str, Any]],
                       arrivals: dict[tuple[str, datetime], datetime] | None = None, strategy: str = ddc.CANDIDATE
                       ) -> list[dict[str, Any]]:
    """Dates whose decision, E0 fill or measured equity differ between the daily and the final ledger. With
    `daily` from daily_ledger_records(with_time=True) and `arrivals`, each difference lists the buckets of its
    windows (daily: the strategy's lookback of closes through the signal day; hourly: signal day - 1 d .. record
    date + 2 d) that were confirmed by the daily run's time but collected only after it, as possible causes
    (late or re-collected bars). A later difference without such a bucket names the first earlier difference
    it may follow from (a changed position carries forward); otherwise the cause is another one (e.g. the
    first-decision check D12). These are candidates for a cause, not a verified one."""
    timed = bool(daily) and isinstance(next(iter(daily.values())), tuple)
    def view(r: dict[str, Any]) -> dict[str, Any]:
        # every field of the decision, the E0 fill and the measurement (review 13 MINOR-01), without the
        # operational metadata of when and by which run a record was made (LEDGER_METADATA)
        def strip(x: Any) -> Any:
            if isinstance(x, dict):
                return {k: strip(v) for k, v in x.items() if k not in LEDGER_METADATA}
            if isinstance(x, list):
                return [strip(v) for v in x]
            return x
        return {"decision": strip(r.get("decision", {})), "e0_fill": strip(r.get("e0_fill", r.get("fill", {}))),
                "measure": strip(r.get("measure", {}))}
    out: list[dict[str, Any]] = []
    first_diff: str | None = None
    for r in final:
        got = daily.get(r["record_date"])
        if got is None:
            out.append({"record_date": r["record_date"], "fields": ["no daily record"]})
            continue
        dr, run_utc = got if timed else (got, None)
        a, b = view(dr), view(json.loads(_json_bytes(r)))
        diff = [k for k in a if a[k] != b[k]]
        if diff:
            item: dict[str, Any] = {"record_date": r["record_date"], "fields": diff,
                                    "daily": {k: a[k] for k in diff}, "final": {k: b[k] for k in diff}}
            if arrivals is not None and run_utc is not None:
                sig, rd = _parse(r["signal_day"]), _parse(r["record_date"])
                windows = {"day": (sig - (LOOKBACK_FOR.get(strategy, 1) - 1) * lf.DAY, rd + 2 * lf.DAY),
                           "hour": (sig - lf.DAY, rd + 2 * lf.DAY)}
                ran = _parse(run_utc)
                # late = confirmed by the daily run's time (end + 120 s) but collected only after it
                item["possible_late_buckets"] = sorted(
                    f"{iv} {utc_iso(t)}" for (iv, t), arr in arrivals.items()
                    if windows[iv][0] <= t < windows[iv][1] and arr > ran
                    and t + (lf.DAY if iv == "day" else timedelta(hours=1)) + CONFIRM_DELAY <= ran)
                if not item["possible_late_buckets"] and first_diff is not None:
                    item["may_follow_from"] = first_diff
            first_diff = first_diff or r["record_date"]
            out.append(item)
    return out


@_locked(0)
@_journaled(0)
def write_final_report(roots: Roots, *, now: datetime, code_commit: str, clean: bool,
                       declaration: dict[str, Any], hash_mirror: Path | None = None) -> tuple[Path, dict[str, Any]]:
    """See _write_final_report; under the study lock, so it cannot run during a final refill or check."""
    with StudyLock(roots):
        return _write_final_report(roots, now=now, code_commit=code_commit, clean=clean, declaration=declaration,
                                   hash_mirror=hash_mirror)


def _write_final_report(roots: Roots, *, now: datetime, code_commit: str, clean: bool,
                        declaration: dict[str, Any], hash_mirror: Path | None = None
                        ) -> tuple[Path, dict[str, Any]]:
    """The final judgment (once): the final ledger on the final check's data set (verified pull hashes), metrics
    of every cell, B5, f*, G2, G3, P1 - P4, NOT_EVALUABLE conditions and grades. Refused until the candidates'
    records reach J0 + 364 (missed dates recovered), while a weekly risk confirmation is unresolved, and while
    the one permitted final re-collection is open. A pending stop whose confirmation is the final check is
    decided here (E11). `declaration` is the user's statement (DECLARATION_KEYS): judgment data before J0, a
    stop after a quality alert, and the interpretation list of 알려진 한계 2 (a non-empty list is refused: the
    interpretation grades are computed by the user's procedure, D18)."""
    now = _now_utc(now)
    _report_guard(roots, code_commit, clean)
    if set(declaration) != set(DECLARATION_KEYS) or not all(
            isinstance(declaration[k], bool) for k in DECLARATION_KEYS[:2]):
        raise RecorderError(f"the final report needs the declaration {DECLARATION_KEYS}")
    if declaration["ambiguities"] or any(holds(roots, c) for c in CANDIDATES):
        raise RecorderError("an interpretation list or a hold exists (알려진 한계 2): the per-interpretation grades "
                            "are not automated; follow the D18 procedure and report to the user")
    start, cal = load_start(roots)
    if _files(roots.study / "reports", "final_*.json"):
        raise RecorderError("the final report exists (the judgment is made once)")
    fq = final_quality(roots)
    if fq is None:
        raise RecorderError("no final quality check (lt-fwd2-quality --kind final)")
    if (problem := boundary_problem(roots, hash_mirror)) or read_boundary(roots, hash_mirror) is None:  # type: ignore[arg-type]
        raise RecorderError(problem or "the final-check boundary is missing from the hash mirror: the user "
                            "reconciles the evidence first (D17)")
    _refuse_rollback(roots, hash_mirror)
    if final_collection_state(roots, cal) == FINAL_REFILL_UNRESOLVED:
        raise RecorderError("the final re-collection was reserved and refill pulls exist, but its done record is "
                            "missing (stopped mid-refill or lost in a restore): the user reconciles the evidence "
                            "first (D17); nothing is graded")
    if final_collection_state(roots, cal) in (FINAL_REFILL_OPEN, FINAL_REFILL_DONE):
        raise RecorderError("the final check is INVALID with missing candles and doubles as a risk confirmation: "
                            "re-collect once (--refill) if not done, then lt-fwd2-quality --kind final_recheck")
    states = _require_records_through(roots, cal.j0 + 364 * lf.DAY, "final report")
    for c, (_, st) in states.items():
        if st.risk == lf.RISK_STOP_PENDING and st.risk_check != "final":
            raise RecorderError(f"candidate {c}: the weekly risk confirmation {st.risk_check} is unresolved; "
                                "run lt-fwd2-record (and the recheck) first")
    qpath, q = fq
    if lost := history_problems(roots):
        raise RecorderError(f"integrity: committed evidence is missing or changed (a partial restore?): {lost[:5]}"
                            f"{' ...' if len(lost) > 5 else ''} ({len(lost)} files)")
    g4 = replay_all(roots, code_commit, cal.j0 + 364 * lf.DAY)
    if g4["mismatches"]:
        raise RecorderError(f"G4: committed runs do not replay ({len(g4['mismatches'])}: "
                            f"{g4['mismatches'][:3]}); the final report runs from the study's code commit and "
                            "grades nothing while any run differs")
    inputs = check_inputs(roots, q)
    if q["kind"] == "final_recheck" and (lost_first := recheck_lost_inputs(
            roots, {x["dir"]: x["pull_json_sha256"] for x in inputs.pulls})):
        raise RecorderError(f"integrity: the final recheck lacks pulls of the initial final check: {lost_first}")
    if lost_inputs := committed_inputs_problems(_committed_runs(roots), inputs):
        raise RecorderError(f"integrity: pulls used by committed runs are not in the final data set: {lost_inputs}")
    cells = dev.final_ledger(inputs.daily, inputs.hourly, cal)
    snaps = snapshots_through(roots, cal, cal.j0 + 364 * lf.DAY)
    g2 = ev.g2(snaps, cal, cal.j0 + 364 * lf.DAY)
    grades, g3s, risk, diffs, intraday = {}, {}, {}, {}, {}
    arrivals = bucket_arrivals(roots, datetime.fromisoformat(q["input_cutoff_utc"]))
    for c, (_, st) in states.items():
        progress, unresolved = st.progress, False
        if st.risk == lf.RISK_STOP_PENDING:  # risk_check == "final"
            if q["status"] == ev.PASS:
                conf = dev.confirm_risk(inputs.daily, inputs.hourly, cal, cal.j0 + lf.PERIOD_DAYS * lf.DAY)
                risk[c] = {k: v for k, v in conf.items() if k != "run"}
                if conf["exceeded"]:
                    progress = lf.STOPPED_RISK
                    risk[c] |= {"outcome": CONFIRMED, "version": st.version}
                else:
                    # cancelled at the final check (review 4 MINOR-05): the corrected version is the recomputed
                    # path, persisted here with its version and record digest; the final ledger's judged cell is it
                    corrected = [json.loads(_json_bytes(r)) for r in conf["run"].records]
                    risk[c] |= {"outcome": CANCELLED_STOP, "version": st.version + 1,
                                "corrected_records": corrected,
                                "corrected_records_sha256": sha256_of(corrected)}
                    if st.deferred:
                        progress = lf.NOT_EVALUABLE  # cancelled: the held NOT_EVALUABLE is fixed
            else:
                unresolved = True
                risk[c] = {"check": q["status"], "outcome": "NOT_EVALUABLE (final check as confirmation)"}
        facts = dev.Facts(g1_missing_total=len(st.g1_missing), g1_longest=st.g1_longest, progress=progress,
                          risk=st.risk, risk_confirmation_unresolved=unresolved,
                          user_stopped=declaration["user_stopped_after_quality_alert"],
                          peeked=declaration["peeked_before_j0"])
        judged = cells[ev.cell_key(c, lf.SCENARIO_JUDGED)]
        g3s[c] = ev.g3_pairs(ev.regular_e0_fills(judged), snaps)
        grades[c] = dev.grade(cells, cal, quality_status=q["status"], g3=g3s[c],
                              f=dev.fstar(inputs.daily, inputs.hourly, cal), facts=facts)
        diffs[c] = ledger_differences(daily_ledger_records(roots, f"{c}/{lf.SCENARIO_JUDGED}", with_time=True),
                                      judged.records, arrivals, c)
        intraday[c] = ev.intraday_drawdown(judged, inputs.hourly)
    doc = {"schema": SCHEMA, "study": ddc.STUDY_ID, "mode": roots.mode, "kind": "final", "start_label": start["label"],
           "code_commit": code_commit, "quality_file": {"file": _rel(qpath, roots), "sha256": sha256_file(qpath)},
           "quality_status": q["status"], "input_cutoff_utc": q["input_cutoff_utc"], "inputs": inputs.pulls,
           "declaration": declaration, "g4": {"runs": g4["runs"], "status": g4["status"]}, "g2": g2, "g3": g3s,
           "risk_confirmation_at_final": risk, "grades": grades, "daily_vs_final_ledger": diffs,
           "intraday_drawdown_reference": intraday,
           "known_limits": {"ambiguities": [], "note": "the declaration lists no interpretation (알려진 한계 2)"},
           "cells": {k: ev.metrics(v) for k, v in cells.items()}, "decisions": list(EVAL_DECISIONS)}
    return _create(roots.study / "reports" / f"final_{_stamp(now)}.json", _json_bytes(doc)), doc


# --- status and alerts (R6) ------------------------------------------------------------------------------------

def status_report(roots: Roots, *, now: datetime, hash_mirror: Path | None = None) -> dict[str, Any]:
    """What the operator must be told now (prereg: "즉시 사용자에게 보고"), read-only: a missing record or hash file,
    a G1 missing date, RISK_STOP_PENDING, STOPPED_RISK, NOT_EVALUABLE, a weekly check that is INVALID or due and
    absent, no valid snapshot for today after 01:00 UTC, and hash mirror differences. Performance values are not
    shown (only statuses), so the report can be read before the final evaluation."""
    now = _now_utc(now)
    alerts: list[dict[str, Any]] = []
    start, cal = load_start(roots)
    today = _day0(now)
    try:
        cps = cell_checkpoints(roots)
    except RecorderError as exc:
        alerts.append({"kind": "INTEGRITY", "detail": str(exc)})
        cps = {}
    want = today if now >= today + DAILY_SLOT + RUN_LIMIT else today - lf.DAY  # after the 02:20 run's limit
    want = min(want, cal.final + lf.DAY)
    # display only: the next date becomes due after its own 02:20 run's limit (want itself is unchanged)
    # (the first record date is J0 = R + 1: before 03:20 on R day want is R - 1, but the next date is J0)
    next_due = None if want >= cal.final + lf.DAY else max(want + lf.DAY, cal.j0) + DAILY_SLOT + RUN_LIMIT
    cells: dict[str, Any] = {}
    for c in CANDIDATES:
        key = f"{c}/{lf.SCENARIO_JUDGED}"
        if key not in cps:
            cells[c] = None
            if want >= cal.j0:
                alerts.append({"kind": "RECORD_MISSING", "candidate": c, "detail": "no committed record"})
            continue
        st = ddc.state_from_doc(cps[key][2])
        last = _parse(cps[key][1])
        cells[c] = {"last_record_date": cps[key][1], "progress": st.progress, "risk": st.risk,
                    "risk_check": st.risk_check, "g1_missing": len(st.g1_missing), "g1_longest": st.g1_longest,
                    "version": st.version}
        if st.progress == lf.ACTIVE and last < want:
            alerts.append({"kind": "RECORD_MISSING", "candidate": c,
                           "detail": f"last record date {cps[key][1][:10]}, expected {want.strftime('%Y-%m-%d')}"})
        if st.g1_missing:
            alerts.append({"kind": "G1_MISSING", "candidate": c, "dates": list(st.g1_missing)})
        if st.risk == lf.RISK_STOP_PENDING:
            alerts.append({"kind": "RISK_STOP_PENDING", "candidate": c, "check": st.risk_check})
        if st.progress in (lf.STOPPED_RISK, lf.NOT_EVALUABLE):
            alerts.append({"kind": st.progress, "candidate": c, "detail": st.not_evaluable})
        if holds(roots, c):
            alerts.append({"kind": "HOLD", "candidate": c, "files": [_rel(h, roots) for h in holds(roots, c)]})
    quality = []
    for m in weekly_mondays(cal, now):
        label = m.strftime("%Y-%m-%d")
        q = latest_quality(roots, label, "recheck") or latest_quality(roots, label, "weekly")
        if q is None:
            if m + QUALITY_AFTER + lf.DAY <= now:  # the next record run would have written it
                alerts.append({"kind": "QUALITY_MISSING", "monday": label})
            continue
        quality.append({"monday": label, "kind": q[1]["kind"], "status": q[1]["status"]})
    final_started = latest_quality(roots, "final", "final") is not None
    for item in quality:  # every INVALID result, not only the latest (review 7 MINOR-04)
        if item["status"] != ev.INVALID:
            continue
        if item["kind"] == "weekly" and final_started:
            alerts.append({"kind": "QUALITY_INVALID", "monday": item["monday"], "check": "weekly",
                           "detail": "the final check has started: no weekly re-collection or recheck any more "
                                     "(D17); an open weekly confirmation is the user's reconciliation (the final "
                                     "report refuses until then)"})
        elif item["kind"] == "weekly":
            alerts.append({"kind": "QUALITY_INVALID", "monday": item["monday"], "check": "weekly",
                           "detail": "stop rule 2: collection continues; re-collect what can be collected again "
                                     "(lt-fwd2-collect --refill-start/--refill-end), then lt-fwd2-quality --kind "
                                     "recheck; the user decides whether the study continues"})
        else:
            alerts.append({"kind": "QUALITY_RECHECK_INVALID", "monday": item["monday"], "check": item["kind"],
                           "detail": "the one recheck is INVALID too: no further recheck; the user decides "
                                     "whether the study continues"})
    if cal.j0 <= today <= cal.j0 + 364 * lf.DAY and now >= today + timedelta(hours=1):
        if snapshot_record(roots, today)["status"] != "VALID":
            alerts.append({"kind": "SNAPSHOT_MISSING", "date": today.strftime("%Y-%m-%d")})
    mirror = None
    if hash_mirror is not None:
        mirror = mirror_problems(roots, hash_mirror)
        if mirror:
            alerts.append({"kind": "HASH_MIRROR", "problems": mirror})
    return {"study": ddc.STUDY_ID, "mode": roots.mode, "label": start["label"], "now_utc": utc_iso(now),
            "j0": utc_iso(cal.j0), "expected_record_date": want.strftime("%Y-%m-%d"),
            "next_record_due_utc": None if next_due is None else utc_iso(next_due), "candidates": cells,
            "weekly_quality": quality, "hash_mirror_problems": mirror, "alerts": alerts}


def _rel(p: Path, roots: Roots) -> str:
    for name, base in (("raw", roots.raw), ("processed", roots.processed)):
        try:
            return f"{name}/{p.relative_to(base).as_posix()}"
        except ValueError:
            continue
    return p.as_posix()
