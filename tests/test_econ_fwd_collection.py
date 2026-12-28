"""ECON-FWD-M20 collection records, attempt / interval / overall states, fixing, integrity, CLI and end to end.

Offline. Inputs are SYNTHETIC: backtest.econ_screen.synthetic_bars served as Upbit REST candle pages by an in-test fake
client and stored with pull_to_store into tmp_path (tests/fixtures/README.md). T_go is in 2090 so no real date is
touched. A "real" pull here is the same synthetic data with provenance "real" inside tmp_path. Every path (raw,
processed, study root) is injected under tmp_path; MONEYLAB_DATA_DIR points into tmp_path. Nothing here is market data
or evidence."""

from __future__ import annotations

import bisect
import json
import re
import socket
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from moneylab import cli as cli_module
from moneylab.backtest import econ_fwd as ef
from moneylab.backtest import econ_screen as es
from moneylab.backtest.code_state import classify_worktree
from moneylab.backtest.settings import DEFAULT_SETTINGS_FILE
from moneylab.cli import build_parser, main
from moneylab.core.exceptions import ProviderError
from moneylab.domain.bars import utc_iso
from moneylab.providers.upbit import fwd_pulls
from moneylab.providers.upbit.candle_store import PULL_FILE, pull_to_store
from moneylab.providers.upbit.candles import CandlePage

ROOT = Path(__file__).resolve().parents[1]
MIN = timedelta(minutes=1)
T_GO = datetime(2090, 3, 1, 10, 0, tzinfo=UTC)
DATES = ef.study_dates(T_GO)
L3 = DATES.g_end
RES_T = L3 + 10 * MIN
CREATED_T = L3 + 11 * MIN
RECV_T = L3 + 11 * MIN + timedelta(seconds=30)
RESULT_T = L3 + 12 * MIN
PAGES = ef.RECOMMENDED_MAX_PAGES
CLEAN = classify_worktree("a" * 40, [])
PREREG = (ef.PREREGISTRATION_SHA256, ef.PREREGISTRATION_SHA256)
TIME_RE = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}Z$")


@pytest.fixture(autouse=True)
def _injected_data_dir(tmp_path, monkeypatch):
    """D17: the settings data directory is always inside tmp_path."""
    monkeypatch.setenv("MONEYLAB_DATA_DIR", str(tmp_path / "data"))


# --- synthetic candle pulls -----------------------------------------------------------------------------

def _row(b, interval: str) -> str:
    kst = (b.start_utc + timedelta(hours=9)).strftime("%Y-%m-%dT%H:%M:%S")
    unit = ',"unit":60' if interval == "hour" else ""
    return (f'{{"market":"{b.market}","candle_date_time_utc":"{b.start_utc.strftime("%Y-%m-%dT%H:%M:%S")}",'
            f'"candle_date_time_kst":"{kst}","opening_price":{b.open},"high_price":{b.high},"low_price":{b.low},'
            f'"trade_price":{b.close},"timestamp":{b.last_tick_ms},"candle_acc_trade_price":{b.value_krw},'
            f'"candle_acc_trade_volume":{b.volume}{unit}}}')


class FakeCandleClient:
    """Serves synthetic bars as REST candle pages, newest first, strictly before `to`; empty when exhausted.
    fail_at: raise a ProviderError on that page index (a failed pull keeps its directory)."""

    def __init__(self, series, received: datetime, fail_at: int | None = None, attempts: int = 1):
        self.bars = {iv: list(s.bars) for iv, s in series.items()}
        self.starts = {iv: [b.start_utc for b in bs] for iv, bs in self.bars.items()}
        self.received = received
        self.fail_at = fail_at
        self.attempts = attempts  # the in-pull retry count a page meta records (not a separate call)
        self.served = 0

    def fetch_page(self, market: str, interval: str, to: datetime | None = None, count: int = 200) -> CandlePage:
        if self.fail_at is not None and self.served == self.fail_at:
            raise ProviderError("upbit", "synthetic failure")
        self.served += 1
        i = bisect.bisect_left(self.starts[interval], to)
        rows = [_row(b, interval) for b in reversed(self.bars[interval][max(0, i - count):i])]
        params = {"market": market, "count": count, "to": utc_iso(to)}
        return CandlePage(url="https://example.invalid/v1/candles", params=params, status_code=200, headers={},
                          body=("[" + ",".join(rows) + "]").encode("utf-8"), received_utc=self.received,
                          attempts=self.attempts)


def make_pull(raw: Path, series, interval: str, *, created: datetime = CREATED_T, received: datetime = RECV_T,
              max_pages: int | None = None, fail_at: int | None = None, provenance: str = "fixture",
              start: datetime | None = None, end: datetime | None = None, attempts: int = 1) -> Path:
    lo, hi = DATES.range_for(interval)
    seen: list[Path] = []
    try:
        _, store = pull_to_store(FakeCandleClient(series, received, fail_at, attempts), raw, ef.MARKET, interval,
                                 start or lo, end or hi, provenance=provenance, origin="test:synthetic",
                                 max_pages=max_pages or PAGES[interval], utcnow=lambda: created,
                                 on_created=lambda s: seen.append(s.dir))
    except ProviderError:
        return seen[0]
    return store.dir


@pytest.fixture(scope="module")
def fwd_series():
    d, h = es.synthetic_bars(DATES.day_range[0], DATES.g_end, seed=11, label="FWD", kind="fixture")
    return {"day": d, "hour": h}


# --- a study world: CLI in fixture mode -----------------------------------------------------------------

class World:
    def __init__(self, tmp_path: Path, series):
        self.tmp = tmp_path
        self.series = series
        self.out = tmp_path / "econ_fwd_m20-fixture"
        self.raw = tmp_path / "raw-fixture"
        self.start_record = self.out / ef.START_FILE

    def cli(self, cmd: str, *args, now: datetime | None = None) -> int:
        argv = [cmd, *[str(a) for a in args], "--source", "fixture", "--out", str(self.out)]
        if now is not None:
            argv += ["--now", ef.iso_us(now)]
        return main(argv)

    def start(self) -> None:
        assert self.cli("econ-fwd-start", "--t-go", ef.iso_us(T_GO), "--approved-commit", "a" * 40,
                        "--approved-tree", "b" * 40, now=T_GO + MIN) == 0

    def reserve(self, iv: str, now: datetime = RES_T, max_pages: int | None = None) -> int:
        return self.cli("econ-fwd-attempt-reserve", "--start-record", self.start_record, "--interval", iv,
                        "--max-pages", max_pages or PAGES[iv], "--approval-ref", "test-approval", "--raw-root",
                        self.raw, now=now)

    def reservation(self, iv: str, n: int) -> Path:
        return ef.attempt_path(self.out, iv, n, "reserve")

    def pull(self, iv: str, **kw) -> Path:
        return make_pull(self.raw, self.series, iv, **kw)

    def result(self, iv: str, n: int, pull_dir: Path | None, *, exit_code: int = 0, outcome: str = "executed",
               now: datetime = RESULT_T) -> int:
        where = ["--pull-dir", pull_dir] if pull_dir is not None else ["--no-pull-dir"]
        return self.cli("econ-fwd-attempt-result", "--start-record", self.start_record, "--reservation",
                        self.reservation(iv, n), *where, "--exit-code", exit_code, "--outcome", outcome, now=now)

    def ruling(self, iv: str, n: int, actual: str, disposition: str, now: datetime) -> int:
        return self.cli("econ-fwd-attempt-ruling", "--start-record", self.start_record, "--reservation",
                        self.reservation(iv, n), "--actual-call", actual, "--disposition", disposition,
                        "--evidence", "test evidence", "--ruling-ref", "test-ruling", now=now)

    def status(self, now: datetime) -> dict:
        return fwd_pulls.collection_view(self.out, self.start_record, "fixture", self.raw, now)[-1]

    def doc(self, iv: str, n: int, kind: str) -> dict:
        return json.loads(ef.attempt_path(self.out, iv, n, kind).read_text(encoding="utf-8"))

    def fixed(self, iv: str) -> Path:
        return ef.collection_dir(self.out, iv) / ef.FIXED_FILE

    def fix(self, iv: str, base: datetime = RES_T, n: int = 1) -> Path:
        assert self.reserve(iv, now=base) == 0
        d = self.pull(iv, created=base + MIN, received=base + MIN + timedelta(seconds=30))
        assert self.result(iv, n, d, now=base + 2 * MIN) == 0
        assert self.doc(iv, n, "result")["state"] == ef.EXECUTED
        assert self.fixed(iv).is_file()
        return d


@pytest.fixture
def world(tmp_path, fwd_series):
    w = World(tmp_path, fwd_series)
    w.start()
    return w


# --- crafted records for pure status tests --------------------------------------------------------------

@dataclass
class A:
    state: str | None = None  # None: no result
    pull: bool = False
    ruling: tuple[str, str] | None = None  # (actual_call, disposition)
    reserved: datetime = RES_T


def crafted(attempts: list[A], fixed: bool = False, iv: str = "day") -> ef.IntervalRecords:
    rec = ef.IntervalRecords(iv)
    for n, a in enumerate(attempts, 1):
        rec.reserves[n] = ef.Record({"reserved_utc": ef.iso_us(a.reserved)}, f"{n:064x}", Path(f"r{n}"))
        if a.state is not None:
            rec.results[n] = ef.Record({"state": a.state, "observed_state": a.state,
                                        "pull": {"dir": f"p{n}"} if a.pull else None}, "0" * 64, Path("x"))
        if a.ruling is not None:
            rec.rulings[n] = ef.Record({"actual_call": a.ruling[0], "disposition": a.ruling[1]}, "1" * 64, Path("y"))
    if fixed:
        rec.fixed = ef.Record({}, "2" * 64, Path("f"))
    return rec


# --- R6 / TCOL ------------------------------------------------------------------------------------------

def test_r6_records_are_create_new(world):
    before = world.start_record.read_bytes()
    assert world.cli("econ-fwd-start", "--t-go", ef.iso_us(T_GO), "--approved-commit", "a" * 40,
                     "--approved-tree", "b" * 40, now=T_GO + MIN) == 1
    assert world.start_record.read_bytes() == before
    with pytest.raises(ef.CollectionError):
        ef.create_record(world.start_record, {"x": 1})
    assert world.start_record.read_bytes() == before


def test_tcol1_first_executed_attempts_fix_both_intervals(world):
    assert world.status(RES_T)["overall"] == ef.COLLECTING
    world.fix("day")
    world.fix("hour")
    st = world.status(RESULT_T)
    assert st["overall"] == ef.READY
    assert {iv: st["per_interval"][iv]["status"] for iv in ef.INTERVALS} == {"day": ef.FIXED, "hour": ef.FIXED}
    fixed = json.loads(world.fixed("day").read_text(encoding="utf-8"))
    assert fixed["basis"] == "first_executed" and fixed["attempt_no"] == 1
    assert fixed["result_sha256"] == ef.sha256_bytes(ef.attempt_path(world.out, "day", 1, "result").read_bytes())
    assert world.reserve("day", now=RESULT_T + MIN) == 1  # a fixed interval takes no reservation


def test_tcol2_reserve_refused_outside_deadline_and_in_forbidden_windows(world):
    for t in (L3 - timedelta(hours=1), L3 + 2 * MIN, L3 + timedelta(days=1, minutes=4), L3 + timedelta(hours=5, minutes=1),
              DATES.deadline[1], DATES.deadline[1] + timedelta(hours=1, minutes=10)):
        assert world.reserve("day", now=t) == 1, t
    assert not ef.collection_dir(world.out, "day").exists()
    assert world.reserve("day", now=L3 + timedelta(days=6, hours=23, minutes=59)) == 0


def test_tcol3_reserve_refused_while_reserved_or_unresolved(world):
    assert world.reserve("day") == 0
    assert world.reserve("day", now=RES_T + MIN) == 1  # RESERVED
    late = RES_T + timedelta(seconds=ef.RESERVATION_WINDOW_SECONDS + 1)
    st = world.status(late)
    assert st["per_interval"]["day"]["attempts"][0]["state"] == ef.STALE_RESERVATION
    assert st["per_interval"]["day"]["status"] == ef.STOP_USER_DECISION and st["overall"] == ef.STOP_USER_DECISION
    assert world.reserve("day", now=late) == 1
    assert world.reserve("hour", now=late) == 1  # the overall STOP blocks the other interval too
    assert not world.reservation("day", 2).exists()


def test_tcol4_failed_attempt_then_retry_fixes(world):
    assert world.reserve("day") == 0
    assert world.result("day", 1, None, exit_code=1) == 0
    assert world.doc("day", 1, "result")["state"] == ef.FAILED_NO_DIR
    base = RES_T + timedelta(hours=1)
    world.fix("day", base=base, n=2)
    assert json.loads(world.fixed("day").read_text(encoding="utf-8"))["attempt_no"] == 2


def test_tcol5_three_calls_stop_collection(world):
    for n in (1, 2, 3):
        assert world.reserve("day", now=RES_T + n * timedelta(hours=1)) == 0
        assert world.result("day", n, None, exit_code=2, now=RES_T + n * timedelta(hours=1) + MIN) == 0
    st = world.status(RES_T + timedelta(hours=5))
    assert st["per_interval"]["day"]["calls_min"] == 3 and st["per_interval"]["day"]["status"] == ef.COLLECTION_STOP
    assert st["overall"] == ef.COLLECTION_STOP
    assert world.reserve("day", now=RES_T + timedelta(hours=6)) == 1
    assert world.reserve("hour", now=RES_T + timedelta(hours=6)) == 1


def test_tcol6_deadline_passed_stops_collection(world):
    st = world.status(DATES.deadline[1])
    assert st["per_interval"]["day"]["status"] == ef.COLLECTION_STOP and st["overall"] == ef.COLLECTION_STOP
    assert world.status(DATES.deadline[1] - MIN)["overall"] == ef.COLLECTING


def test_tcol7_halt_ruling_halts_collection(world):
    assert world.reserve("day") == 0
    assert world.result("day", 1, None, outcome="unknown") == 0
    assert world.doc("day", 1, "result")["state"] == ef.UNKNOWN
    assert world.status(RESULT_T)["overall"] == ef.STOP_USER_DECISION
    assert world.ruling("day", 1, "unknown", "halt", RESULT_T + MIN) == 0
    st = world.status(RESULT_T + 2 * MIN)
    assert st["per_interval"]["day"]["status"] == ef.HALTED and st["overall"] == ef.HALTED
    assert world.reserve("hour", now=RESULT_T + timedelta(hours=1)) == 1


def test_tcol8_failed_pull_directory_is_failed_and_snapshotted(world):
    assert world.reserve("day") == 0
    d = world.pull("day", fail_at=1)
    assert json.loads((d / PULL_FILE).read_text(encoding="utf-8"))["status"] == "failed"
    assert world.result("day", 1, d, exit_code=1) == 0
    doc = world.doc("day", 1, "result")
    assert doc["state"] == ef.FAILED and doc["pull"]["snapshot"] and not doc["pull"]["verify"]["ok"]
    assert doc["pull"]["snapshot_sha256"] == fwd_pulls.snapshot_sha256(fwd_pulls.snapshot(d))
    assert not world.fixed("day").exists()
    assert fwd_pulls.recheck_failed(doc) == []
    (d / "extra.txt").write_text("x", encoding="utf-8")
    assert fwd_pulls.recheck_failed(doc) == ["file snapshot differs"]


# --- attempt states ------------------------------------------------------------------------------------

def test_attempt_states_without_pull_directory(world):
    assert world.reserve("day") == 0
    assert world.result("day", 1, None, exit_code=0, outcome="executed") == 0
    assert world.doc("day", 1, "result")["state"] == ef.UNKNOWN
    assert ef.classify_no_pull("unknown", 1) == ef.UNKNOWN
    assert ef.classify_no_pull("executed", 0) == ef.UNKNOWN
    assert ef.classify_no_pull("executed", 3) == ef.FAILED_NO_DIR


def test_attempt_states_violation_cases(world):
    assert world.reserve("day") == 0
    d = world.pull("day", max_pages=5)  # args differ from the reservation (max_pages 4)
    assert world.result("day", 1, d) == 0
    doc = world.doc("day", 1, "result")
    assert doc["state"] == ef.VIOLATION and doc["checks"]["args_match"] is False
    reserve = world.doc("day", 1, "reserve")
    pull = fwd_pulls.pull_record(world.pull("day", created=RES_T - MIN, received=RES_T - MIN), DATES)
    state, checks, _ = ef.pull_checks_and_state(pull, reserve, DATES)
    assert state == ef.VIOLATION and checks["created_after_reservation"] is False
    t = L3 + timedelta(hours=1, minutes=1)
    pull = fwd_pulls.pull_record(world.pull("day", created=t, received=t + MIN), DATES)
    state, checks, _ = ef.pull_checks_and_state(pull, reserve, DATES)
    assert state == ef.VIOLATION and checks["created_outside_forbidden"] is False


def test_attempt_states_stale_unverified_and_confirmation(world):
    assert world.reserve("day") == 0
    reserve = world.doc("day", 1, "reserve")
    late = RES_T + timedelta(seconds=ef.RESERVATION_WINDOW_SECONDS + 60)
    pull = fwd_pulls.pull_record(world.pull("day", created=late, received=late + MIN), DATES)
    assert ef.pull_checks_and_state(pull, reserve, DATES)[0] == ef.STALE
    d = world.pull("day", created=RES_T + 2 * MIN, received=RES_T + 3 * MIN)
    good = fwd_pulls.pull_record(d, DATES)
    assert ef.pull_checks_and_state(good, reserve, DATES)[0] == ef.EXECUTED
    (d / "pages" / "0001.meta.json").unlink()  # page files and metas no longer agree
    assert ef.pull_checks_and_state(fwd_pulls.pull_record(d, DATES), reserve, DATES)[0] == ef.UNVERIFIED
    for change in ({"created_utc": None}, {"status": "running"}, {"pages_received": "3"},
                   {"created_utc": ef.iso_us(RES_T + 4 * MIN)}):
        assert ef.pull_checks_and_state(good | change, reserve, DATES)[0] == ef.UNVERIFIED, change
    early = good | {"confirmation": good["confirmation"] | {"page0_reference_utc": ef.iso_us(L3 + MIN)}}
    state, checks, _ = ef.pull_checks_and_state(early, reserve, DATES)
    assert state == ef.VIOLATION and checks["confirmation_met"] is False
    failed = good | {"status": "failed", "verify": {"ok": False, "problems": ["x"]}}
    assert ef.pull_checks_and_state(failed, reserve, DATES)[0] == ef.FAILED


def test_page_count_and_max_pages_bounds(world):
    assert world.reserve("day", max_pages=ef.MIN_MAX_PAGES["day"] - 1) == 1
    assert world.reserve("hour", max_pages=ef.MIN_MAX_PAGES["hour"] - 1) == 1
    assert world.reserve("day", max_pages=ef.MIN_MAX_PAGES["day"]) == 0
    reserve = world.doc("day", 1, "reserve")
    assert reserve["expected_args"]["max_pages"] == ef.MIN_MAX_PAGES["day"]
    assert "--page-count" not in reserve["command"] and f"--max-pages {ef.MIN_MAX_PAGES['day']}" in reserve["command"]
    good = fwd_pulls.pull_record(world.pull("day", max_pages=ef.MIN_MAX_PAGES["day"]), DATES)
    assert ef.pull_checks_and_state(good, reserve, DATES)[0] == ef.EXECUTED
    for bad in (0, 201, "200", None, True):
        assert ef.pull_checks_and_state(good | {"settings_page_count": bad}, reserve, DATES)[0] == ef.UNVERIFIED


# --- rulings, violations, mismatch, exhaustion ------------------------------------------------------------

def test_ruling_continue_requirements(world):
    assert world.reserve("day") == 0
    assert world.ruling("day", 1, "no", "continue", RES_T + MIN) == 1  # still RESERVED: no ruling
    late = RES_T + timedelta(seconds=ef.RESERVATION_WINDOW_SECONDS + 1)
    assert world.ruling("day", 1, "unknown", "continue", late) == 1
    assert world.ruling("day", 1, "no", "continue", late) == 0
    assert world.ruling("day", 1, "no", "halt", late) == 1  # one ruling per reservation
    st = world.status(late)
    assert st["per_interval"]["day"]["status"] == ef.COLLECTING and st["per_interval"]["day"]["calls_max"] == 0
    assert world.doc("day", 1, "ruling")["state_at_ruling"] == ef.STALE_RESERVATION
    assert world.reserve("day", now=late + MIN) == 0
    assert world.reservation("day", 2).is_file()


def test_violation_pull_never_fixed(world):
    assert world.reserve("day") == 0
    d = world.pull("day", max_pages=5)
    assert world.result("day", 1, d) == 0
    assert world.doc("day", 1, "result")["state"] == ef.VIOLATION
    assert not world.fixed("day").exists()
    assert world.ruling("day", 1, "yes", "continue", RESULT_T + MIN) == 1
    assert world.ruling("day", 1, "yes", "halt", RESULT_T + MIN) == 0
    assert not world.fixed("day").exists()
    assert world.status(RESULT_T + 2 * MIN)["overall"] == ef.HALTED


def test_unrecorded_dir_mismatch(world):
    world.pull("day")  # a pull with the study range that no result links
    st = world.status(RES_T)
    assert st["mismatch_dirs"] and st["overall"] == ef.STOP_USER_DECISION
    assert world.reserve("day") == 1 and world.reserve("hour") == 1
    other = make_pull(world.tmp / "raw-other-fixture", world.series, "day")
    assert other.is_dir()
    assert ef.unrecorded_dirs(fwd_pulls.scan_raw_root(world.tmp / "raw-other-fixture"),
                              ef.load_records(world.out), DATES)["day"] == [other.name]
    # a pull of another range is not this study's pull
    lo, hi = DATES.day_range
    make_pull(world.tmp / "raw-range-fixture", world.series, "day", start=lo + timedelta(days=1))
    assert ef.unrecorded_dirs(fwd_pulls.scan_raw_root(world.tmp / "raw-range-fixture"),
                              ef.load_records(world.out), DATES) == {"day": [], "hour": []}


def test_reservation_exhausted_not_collection_stop(world):
    t = RES_T
    for n in (1, 2, 3):
        assert world.reserve("day", now=t) == 0
        t = t + timedelta(seconds=ef.RESERVATION_WINDOW_SECONDS + 1)
        assert world.ruling("day", n, "no", "continue", t) == 0
        t = t + timedelta(hours=1)
    st = world.status(t)
    day = st["per_interval"]["day"]
    assert (day["reservations"], day["calls_min"], day["status"]) == (3, 0, ef.RESERVATION_EXHAUSTED)
    assert st["overall"] == ef.STOP_USER_DECISION
    assert world.reserve("day", now=t) == 1
    assert world.status(DATES.deadline[1])["per_interval"]["day"]["status"] == ef.COLLECTION_STOP


def test_status_precedence_interval():
    now = RES_T + timedelta(hours=2)
    s = ef.interval_status
    assert s(crafted([A(ef.CONFLICT_AFTER_RULING, True, ("no", "continue"))], fixed=True), DATES, now)["status"] == \
        ef.STOP_USER_DECISION
    assert s(crafted([A(ef.EXECUTED, True)], fixed=True), DATES, now)["status"] == ef.FIXED
    assert s(crafted([A(ef.UNKNOWN, ruling=("unknown", "halt")), A(ef.UNKNOWN)]), DATES, now)["status"] == ef.HALTED
    assert s(crafted([A(ef.UNKNOWN)]), DATES, now)["status"] == ef.STOP_USER_DECISION
    assert s(crafted([A(ef.FAILED_NO_DIR)] * 3), DATES, now)["status"] == ef.COLLECTION_STOP
    assert s(crafted([A(ef.FAILED_NO_DIR), A(None, reserved=now - MIN)]), DATES,
             now)["status"] == ef.COLLECTING  # RESERVED in progress
    # three reservations, the last still RESERVED: rule 5 comes before rule 6 (first match)
    assert s(crafted([A(ef.FAILED_NO_DIR), A(ef.FAILED_NO_DIR), A(None, reserved=now - MIN)]), DATES,
             now)["status"] == ef.RESERVATION_EXHAUSTED
    assert s(crafted([A(None, ruling=("no", "continue"))] * 3), DATES, now)["status"] == ef.RESERVATION_EXHAUSTED
    assert s(crafted([]), DATES, DATES.deadline[1])["status"] == ef.COLLECTION_STOP


def test_status_precedence_overall():
    now = RES_T + timedelta(hours=2)
    fixed, stop = crafted([A(ef.EXECUTED, True)], fixed=True), crafted([A(ef.FAILED_NO_DIR)] * 3, iv="hour")
    halted = crafted([A(ef.UNKNOWN, ruling=("unknown", "halt"))], iv="hour")
    conflict = crafted([A(ef.CONFLICT_AFTER_RULING, True, ("no", "continue"))], iv="hour")
    o = lambda d, h, **kw: ef.collection_status({"day": d, "hour": h}, DATES, now, **kw)["overall"]  # noqa: E731
    assert o(fixed, conflict) == ef.STOP_USER_DECISION
    assert o(halted, stop) == ef.COLLECTION_STOP
    assert o(fixed, halted) == ef.HALTED
    assert o(fixed, crafted([A(ef.UNKNOWN)], iv="hour")) == ef.STOP_USER_DECISION
    assert o(fixed, crafted([], iv="hour"), mismatch_dirs={"hour": ["x"]}) == ef.STOP_USER_DECISION
    assert o(fixed, crafted([A(ef.EXECUTED, True)], fixed=True, iv="hour")) == ef.READY
    assert o(fixed, crafted([], iv="hour")) == ef.COLLECTING


# --- results: first only, conflicts, call counting, caps --------------------------------------------------

def test_result_first_only(world):
    assert world.reserve("day") == 0
    assert world.result("day", 1, None, outcome="unknown") == 0
    first = ef.attempt_path(world.out, "day", 1, "result").read_bytes()
    d = world.pull("day")
    assert world.result("day", 1, d) == 1
    assert ef.attempt_path(world.out, "day", 1, "result").read_bytes() == first
    assert not world.fixed("day").exists()


def test_result_duplicate_refused(world, capsys):
    world.fix("day")
    before = sorted(p.name for p in ef.collection_dir(world.out, "day").iterdir())
    capsys.readouterr()
    assert world.result("day", 1, None, outcome="unknown") == 1
    assert "one result only" in capsys.readouterr().out
    assert sorted(p.name for p in ef.collection_dir(world.out, "day").iterdir()) == before


def test_late_pull_after_no_call_ruling(world):
    assert world.reserve("day") == 0
    late = RES_T + timedelta(seconds=ef.RESERVATION_WINDOW_SECONDS + 1)
    assert world.ruling("day", 1, "no", "continue", late) == 0
    d = world.pull("day")
    assert world.result("day", 1, d, now=late + MIN) == 0
    doc = world.doc("day", 1, "result")
    assert doc["state"] == ef.CONFLICT_AFTER_RULING and doc["observed_state"] == ef.EXECUTED
    assert doc["prior_ruling_sha256"] == ef.sha256_bytes(ef.attempt_path(world.out, "day", 1, "ruling").read_bytes())
    assert not world.fixed("day").exists()
    assert world.status(late + 2 * MIN)["overall"] == ef.STOP_USER_DECISION


def test_result_after_yes_call_ruling(world):
    assert world.reserve("day") == 0
    late = RES_T + timedelta(seconds=ef.RESERVATION_WINDOW_SECONDS + 1)
    assert world.ruling("day", 1, "yes", "continue", late) == 0
    assert world.result("day", 1, None, outcome="unknown", now=late + MIN) == 0
    assert world.doc("day", 1, "result")["state"] == ef.CONFLICT_AFTER_RULING
    assert world.status(late + 2 * MIN)["per_interval"]["day"]["status"] == ef.STOP_USER_DECISION


def test_conflict_with_fixed_interval(world):
    world.fix("day")
    assert world.reserve("hour") == 0
    late = RES_T + timedelta(seconds=ef.RESERVATION_WINDOW_SECONDS + 1)
    assert world.ruling("hour", 1, "no", "continue", late) == 0
    assert world.result("hour", 1, world.pull("hour"), now=late + MIN) == 0
    st = world.status(late + 2 * MIN)
    assert st["per_interval"]["day"]["status"] == ef.FIXED and st["overall"] == ef.STOP_USER_DECISION
    assert not world.fixed("hour").exists()


def test_conflict_blocks_progress(world):
    assert world.reserve("day") == 0
    late = RES_T + timedelta(seconds=ef.RESERVATION_WINDOW_SECONDS + 1)
    assert world.ruling("day", 1, "no", "continue", late) == 0
    assert world.result("day", 1, None, outcome="unknown", now=late) == 0
    for iv in ef.INTERVALS:
        assert world.reserve(iv, now=late + timedelta(hours=1)) == 1
    # a later EXECUTED attempt in the other interval is not fixed while a conflict exists anywhere
    rec = ef.load_records(world.out)
    assert ef.fixed_doc_if_allowed(world.out, "day", 1, "0" * 64, late) is None
    assert rec["day"].fixed is None


def test_call_count_no_double_count():
    now = RES_T + timedelta(hours=2)
    st = ef.interval_status(crafted([A(ef.CONFLICT_AFTER_RULING, True, ("yes", "continue"))]), DATES, now)
    assert (st["calls_min"], st["calls_max"]) == (1, 1)
    st = ef.interval_status(crafted([A(ef.FAILED_NO_DIR), A(None, ruling=("no", "continue")), A(ef.UNKNOWN)]),
                            DATES, now)
    assert (st["calls_min"], st["calls_max"]) == (1, 2)
    assert [a["call_class"] for a in st["attempts"]] == ["called", "not_called", "undetermined"]


def test_cap_exceeded_observed_reserve_files(world):
    for n in (1, 2, 3):
        assert world.reserve("day", now=RES_T + n * timedelta(hours=1)) == 0
        assert world.result("day", n, None, exit_code=1, now=RES_T + n * timedelta(hours=1) + MIN) == 0
    doc = world.doc("day", 3, "reserve") | {"attempt_no": 4}
    ef.create_record(world.reservation("day", 4), doc)  # written around the command: observed, not allowed
    st = world.status(RES_T + timedelta(hours=6))
    assert st["cap_exceeded_observed"] is True and st["overall"] == ef.STOP_USER_DECISION


def test_cap_exceeded_observed_mismatch_dirs():
    now = RES_T + timedelta(hours=2)
    rec = crafted([A(ef.FAILED_NO_DIR)] * 3)
    assert ef.interval_status(rec, DATES, now)["cap_exceeded_observed"] is False
    assert ef.interval_status(rec, DATES, now, mismatch_dirs=1)["cap_exceeded_observed"] is True
    st = ef.collection_status({"day": rec, "hour": crafted([], iv="hour")}, DATES, now, {"day": ["x"]})
    assert st["cap_exceeded_observed"] and st["overall"] == ef.STOP_USER_DECISION


def test_reservation_invariant_calls_within_cap(world):
    t = RES_T
    outcomes = [("unknown", 0), ("executed", 1), ("unknown", 0)]
    for n, (outcome, code) in enumerate(outcomes, 1):
        assert world.reserve("day", now=t) == 0
        assert world.result("day", n, None, outcome=outcome, exit_code=code, now=t + MIN) == 0
        if outcome == "unknown":
            assert world.ruling("day", n, "yes", "continue", t + 2 * MIN) == 0
        t = t + timedelta(hours=1)
        st = world.status(t)["per_interval"]["day"]
        assert st["calls_max"] <= ef.MAX_LIVE_CALLS and st["reservations"] <= ef.MAX_RESERVATIONS
    assert world.reserve("day", now=t) == 1
    assert world.status(t)["per_interval"]["day"]["calls_min"] == 3


# --- paths, schema, output policy, offline ----------------------------------------------------------------

def _repo_data_listing() -> list[tuple[str, int]]:
    d = ROOT / "data"
    return sorted((p.relative_to(d).as_posix(), p.stat().st_size) for p in d.rglob("*") if p.is_file()) \
        if d.is_dir() else []


def test_paths_injected_everything_under_tmp(world, tmp_path):
    before = _repo_data_listing()
    world.fix("day")
    settings = cli_module.load_settings()
    assert Path(settings.data_dir).resolve() == (tmp_path / "data").resolve()
    for p in world.out.rglob("*"):
        assert tmp_path.resolve() in p.resolve().parents
    reserve = world.doc("day", 1, "reserve")
    assert Path(reserve["raw_root"]).resolve() == world.raw.resolve()
    assert _repo_data_listing() == before


def test_paths_injected_fixture_needs_out_and_raw_root(tmp_path, fwd_series):
    w = World(tmp_path, fwd_series)
    assert main(["econ-fwd-start", "--t-go", ef.iso_us(T_GO), "--approved-commit", "a" * 40, "--approved-tree",
                 "b" * 40, "--source", "fixture"]) == 1
    assert main(["econ-fwd-start", "--t-go", ef.iso_us(T_GO), "--approved-commit", "a" * 40, "--approved-tree",
                 "b" * 40, "--source", "fixture", "--out", str(tmp_path / "econ_fwd_m20")]) == 1
    w.start()
    assert main(["econ-fwd-attempt-reserve", "--start-record", str(w.start_record), "--interval", "day",
                 "--max-pages", "4", "--approval-ref", "x", "--source", "fixture", "--out", str(w.out), "--now",
                 ef.iso_us(RES_T)]) == 1
    assert not (tmp_path / "data").exists()


def test_schema_collection_records(world):
    world.fix("day")
    assert world.reserve("hour") == 0
    late = RES_T + timedelta(seconds=ef.RESERVATION_WINDOW_SECONDS + 1)
    assert world.ruling("hour", 1, "no", "continue", late) == 0
    docs = {"start": json.loads(world.start_record.read_text(encoding="utf-8")),
            "reserve": world.doc("day", 1, "reserve"), "result": world.doc("day", 1, "result"),
            "ruling": world.doc("hour", 1, "ruling"),
            "fixed": json.loads(world.fixed("day").read_text(encoding="utf-8"))}
    for kind, doc in docs.items():
        assert doc["kind"] == kind and doc["study_id"] == ef.STUDY_ID and doc["mode"] == "fixture"
        assert doc["schema"] == (ef.START_SCHEMA if kind == "start" else ef.ATTEMPT_SCHEMA)
    assert set(docs["start"]) == set(ef.START_KEYS)
    assert (docs["start"]["f"], docs["start"]["l"]) == ("2090-03-02", "2091-03-01")
    assert docs["start"]["constants_sha256"] == ef.constants_sha256()
    for t in (docs["start"]["t_go"], docs["start"]["created_utc"], docs["reserve"]["reserved_utc"],
              docs["result"]["recorded_utc"], docs["ruling"]["recorded_utc"], docs["fixed"]["fixed_utc"],
              docs["reserve"]["expected_args"]["start"]):
        assert TIME_RE.match(t), t
    assert set(docs["result"]["checks"]) == set(ef.CHECK_KEYS)
    assert docs["reserve"]["expected_args"] | {} == {"market": "KRW-BTC", "interval": "day",
                                                     "start": ef.iso_us(DATES.day_range[0]),
                                                     "end": ef.iso_us(DATES.day_range[1]), "max_pages": 4,
                                                     "source": "fixture"}
    raw = ef.attempt_path(world.out, "day", 1, "reserve").read_bytes()
    assert raw == es.json_bytes(json.loads(raw))


def test_output_policy_collect_status_is_read_only(world, capsys):
    world.fix("day")
    listing = sorted(p.as_posix() for p in world.tmp.rglob("*"))
    capsys.readouterr()
    assert world.cli("econ-fwd-collect-status", "--start-record", world.start_record, "--raw-root", world.raw,
                     now=RESULT_T) == 0
    out = capsys.readouterr().out
    assert "econ-fwd-collect-status: COLLECTING" in out and "SYNTHETIC / NOT_EVIDENCE" in out
    assert sorted(p.as_posix() for p in world.tmp.rglob("*")) == listing


def test_output_policy_reserve_prints_command_and_runs_nothing(world, capsys, monkeypatch):
    calls = []
    monkeypatch.setattr(cli_module, "cmd_candles_pull", lambda *a, **k: calls.append(a) or 0)
    capsys.readouterr()
    assert world.reserve("day") == 0
    out = capsys.readouterr().out
    assert "python -m moneylab candles-pull --interval day --market KRW-BTC" in out
    assert "--source fixture" in out and calls == []
    assert not world.raw.exists()


def test_output_policy_reserve_command_stays_on_one_line(tmp_path, fwd_series, capsys, monkeypatch):
    """A long path and a narrow console do not wrap the printed candles-pull command."""
    calls = []
    monkeypatch.setattr(cli_module, "cmd_candles_pull", lambda *a, **k: calls.append(a) or 0)
    monkeypatch.setattr(cli_module.console, "_width", 40)
    w = World(tmp_path / ("long-path-" * 8), fwd_series)
    w.start()
    capsys.readouterr()
    assert w.reserve("day") == 0
    out = capsys.readouterr().out
    command = w.doc("day", 1, "reserve")["command"]
    assert len(command) > 2 * 40 and "--source fixture" in command
    assert command in [line.strip() for line in out.splitlines()]
    assert calls == []
    assert not w.raw.exists()


@pytest.fixture
def no_network(monkeypatch):
    """socket creation and core.http.HttpClient requests raise (T offline)."""
    from moneylab.core.http import HttpClient

    def refuse(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(HttpClient, "request", refuse)


def test_offline_guard_is_active(no_network):
    from moneylab.core.http import HttpClient
    with pytest.raises(AssertionError, match="network"):
        socket.socket()
    with pytest.raises(AssertionError, match="network"):
        HttpClient.request(None, "GET", "https://example.invalid")


def test_offline_collection_and_prepare_open_no_socket(world, no_network):
    world.fix("day")
    world.fix("hour")
    assert world.cli("econ-fwd-prepare", "--start-record", world.start_record, "--raw-root", world.raw,
                     now=RESULT_T + timedelta(hours=1)) == 0
    assert world.cli("econ-fwd-integrity", "--start-record", world.start_record) == 0


def test_offline_modules_import_no_network_library():
    import ast
    for rel in ("src/moneylab/backtest/econ_fwd.py", "src/moneylab/providers/upbit/fwd_pulls.py"):
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        names = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        names |= {(n.module or "").split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        mods = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        mods |= {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        assert not names & {"socket", "http", "urllib", "requests", "websocket", "websockets", "ssl", "asyncio",
                            "subprocess"}, rel
        assert "moneylab.core.http" not in mods and not any(m.startswith("moneylab.providers.polymarket") for m in mods)


# --- end to end ------------------------------------------------------------------------------------------

def _prepare_dir(out: Path) -> Path:
    found = sorted(out.glob("prepare-*"))
    assert len(found) == 1
    return found[0]


def _status_json(out: str) -> dict:
    """The collect-status JSON body (every line after the first)."""
    return json.loads(out.split("\n", 1)[1])


def test_e2e_fixture_full_flow(world, capsys, no_network):
    world.fix("day")
    world.fix("hour")
    t = RESULT_T + timedelta(hours=1)
    capsys.readouterr()
    assert world.cli("econ-fwd-collect-status", "--start-record", world.start_record, "--raw-root", world.raw,
                     now=t) == 0
    status = _status_json(capsys.readouterr().out)
    assert status["overall"] == ef.READY and status["mismatch_dirs"] == []
    assert all(status["per_interval"][iv]["fixed"] is True for iv in ef.INTERVALS)
    assert world.cli("econ-fwd-prepare", "--start-record", world.start_record, "--raw-root", world.raw, now=t) == 0
    prep = _prepare_dir(world.out)
    quality = json.loads((prep / "quality.json").read_text(encoding="utf-8"))
    assert quality["study_status"] == ef.QUALITY_PASS and quality["evidence"] == ef.NOT_EVIDENCE
    assert quality["reasons"] == [] and quality["integrity"] == {"ok": True, "failures": []}
    assert (prep / "bars-fixture").is_dir() and not (prep / "bars").exists()
    sha = ef.sha256_bytes((prep / "manifest.json").read_bytes())
    capsys.readouterr()
    assert world.cli("econ-fwd-run", "--prepare", prep, "--expect-prepare-manifest-sha256", sha, now=t + MIN) == 0
    out = capsys.readouterr().out
    run = sorted(world.out.glob("run-2*"))
    assert len(run) == 1 and (world.out / "run-lock").is_dir()
    res = json.loads((run[0] / "result.json").read_text(encoding="utf-8"))
    assert res["evidence"] == ef.NOT_EVIDENCE and res["study_status"] == ef.COMPUTED
    assert [(c["rule"], c["scenario"]) for c in res["combinations"]] == [(r, s) for r in ef.RULES
                                                                         for s in ef.SCENARIOS]
    assert ef.forbidden_tokens(res) == []
    es.verify_output(run[0])
    assert "combinations 6: completed" in out and "results are not printed" in out
    for word in ("OBSERVED_NET", "NO_POSITION", "NOT_COMPUTABLE", "net_mean", "mean"):
        assert word not in out
    assert world.cli("econ-fwd-run", "--prepare", prep, "--expect-prepare-manifest-sha256", sha, now=t + 2 * MIN) == 1
    assert world.cli("econ-fwd-integrity", "--start-record", world.start_record, "--run", run[0]) == 0


def test_e2e_fixture_prepare_refused_until_ready(world):
    world.fix("day")
    assert world.cli("econ-fwd-prepare", "--start-record", world.start_record, "--raw-root", world.raw,
                     now=RESULT_T) == 1
    assert not list(world.out.glob("prepare-*")) and not list(world.out.glob(".tmp-prepare-*"))


def _real_world(tmp_path: Path, series) -> tuple[Path, Path]:
    """Real-mode records written through the module functions (the CLI real path needs a clean git checkout)."""
    root, raw = tmp_path / ef.REAL_ROOT_NAME, tmp_path / "raw"
    root.mkdir()
    doc = ef.build_start("real", T_GO, "a" * 40, "b" * 40, CLEAN, ef.PREREGISTRATION_SHA256, T_GO)
    start_sha = ef.create_record(root / ef.START_FILE, doc)
    for iv in ef.INTERVALS:
        path, rdoc = ef.build_reservation(root, iv, mode="real", dates=DATES, start_sha256=start_sha, now=RES_T,
                                          max_pages=PAGES[iv], approval_ref="t", raw_root=raw,
                                          mismatch_dirs={"day": [], "hour": []})
        ef.create_record(path, rdoc)
        pull = fwd_pulls.pull_record(make_pull(raw, series, iv, provenance="real"), DATES)
        path, rdoc = ef.build_result(root, path, mode="real", dates=DATES, start_sha256=start_sha, now=RESULT_T,
                                     pull=pull, exit_code=0, outcome="executed")
        sha = ef.create_record(path, rdoc)
        fixed = ef.fixed_doc_if_allowed(root, iv, 1, sha, RESULT_T)
        assert fixed is not None
        ef.create_record(ef.collection_dir(root, iv) / ef.FIXED_FILE, fixed)
    return root, raw


def test_real_refusal_none_when_conditions_hold_module_path(tmp_path, fwd_series):
    root, raw = _real_world(tmp_path, fwd_series)
    out = fwd_pulls.prepare(root, root / ef.START_FILE, mode="real", raw_root=raw, now=RESULT_T, code_state=CLEAN,
                            prereg_hashes=PREREG)
    assert out["status"] == ef.QUALITY_PASS and out["reasons"] == [] and (out["dir"] / "bars").is_dir()
    run = fwd_pulls.run(root, out["dir"], out["manifest_sha256"], mode="real", now=RESULT_T + MIN,
                        code_state=CLEAN, prereg_hashes=PREREG, settings_file=DEFAULT_SETTINGS_FILE)
    res = json.loads((run["dir"] / "result.json").read_text(encoding="utf-8"))
    assert res["evidence"] == ef.EVIDENCE_REAL and run["stop_class"] is None
    with pytest.raises(ef.PermitError, match="clean"):
        ef.issue_permit("real", start_doc=json.loads((root / ef.START_FILE).read_text(encoding="utf-8")),
                        start_sha256="x", dates=DATES, overall=ef.READY, records=ef.load_records(root),
                        pulls={}, out_root=root, code_state=classify_worktree("a" * 40, [(" M", "x.py")]),
                        prereg_file_sha256=PREREG[0], prereg_blob_sha256=PREREG[1])


def test_real_refusal_fixture_pulls_and_wrong_roots(tmp_path, fwd_series):
    root, raw = _real_world(tmp_path, fwd_series)
    records = ef.load_records(root)
    start = json.loads((root / ef.START_FILE).read_text(encoding="utf-8"))
    pulls = {iv: fwd_pulls.pull_checks(Path(records[iv].fixed.doc["pull_dir"]), DATES) for iv in ef.INTERVALS}
    kw = dict(start_doc=start, start_sha256="x", dates=DATES, overall=ef.READY, records=records, code_state=CLEAN,
              prereg_file_sha256=PREREG[0], prereg_blob_sha256=PREREG[1])
    assert ef.issue_permit("real", pulls=pulls, out_root=root, **kw).mode == "real"
    with pytest.raises(ef.PermitError, match="provenance"):
        ef.issue_permit("real", pulls={iv: pulls[iv] | {"provenance": "fixture"} for iv in pulls}, out_root=root, **kw)
    for name in ("econ_screen_v06_03", "elsewhere"):
        with pytest.raises(ef.PermitError):
            ef.issue_permit("real", pulls=pulls, out_root=tmp_path / name, **kw)
    with pytest.raises(ef.PermitError, match="READY"):
        ef.issue_permit("real", pulls=pulls, out_root=root, **(kw | {"overall": ef.COLLECTING}))
    with pytest.raises(ef.PermitError, match="preregistration"):
        ef.issue_permit("real", pulls=pulls, out_root=root, **(kw | {"prereg_blob_sha256": None}))
    with pytest.raises(ef.PermitError, match="commit"):
        ef.issue_permit("real", pulls=pulls, out_root=root,
                        **(kw | {"code_state": classify_worktree("c" * 40, [])}))
    with pytest.raises(ef.PermitError, match="differs from the fixed record"):
        ef.issue_permit("real", pulls=pulls | {"day": pulls["day"] | {"pull_json_sha256": "0" * 64}}, out_root=root,
                        **kw)


def test_real_refusal_cli_root_and_now(tmp_path, capsys):
    base = ["econ-fwd-start", "--t-go", ef.iso_us(T_GO), "--approved-commit", "a" * 40, "--approved-tree", "b" * 40]
    assert main(base + ["--out", str(tmp_path / ef.REAL_ROOT_NAME)]) == 1
    assert "real output root must be" in capsys.readouterr().out
    assert main(base + ["--now", ef.iso_us(T_GO)]) == 1
    assert "--now is fixture-only" in capsys.readouterr().out
    assert not (tmp_path / "data").exists() and not (tmp_path / ef.REAL_ROOT_NAME).exists()


def _git(repo: Path, *args: str) -> str:
    out = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c",
                          "core.autocrlf=false", *args], cwd=repo, capture_output=True, check=True)
    return out.stdout.decode("ascii").strip()


def test_real_refusal_cli_start_needs_clean_approved_checkout(tmp_path, monkeypatch, capsys):
    repo = tmp_path / "repo"
    (repo / "docs").mkdir(parents=True)
    raw = (ROOT / ef.PREREGISTRATION_PATH).read_bytes().replace(b"\r\n", b"\n")
    (repo / ef.PREREGISTRATION_PATH).write_bytes(raw)
    (repo / "other.txt").write_bytes(b"a\n")
    _git(repo, "init", "-q")
    _git(repo, "add", ef.PREREGISTRATION_PATH, "other.txt")
    _git(repo, "commit", "-q", "-m", "prereg")
    head, tree = _git(repo, "rev-parse", "HEAD"), _git(repo, "rev-parse", "HEAD^{tree}")
    monkeypatch.setattr(cli_module, "REPO_ROOT", repo)
    base = ["econ-fwd-start", "--t-go", ef.iso_us(T_GO)]
    assert main(base + ["--approved-commit", "c" * 40, "--approved-tree", tree]) == 1
    assert "differs from --approved-commit" in capsys.readouterr().out
    assert main(base + ["--approved-commit", head, "--approved-tree", "d" * 40]) == 1  # tree mismatch (T-ID)
    assert "differs from --approved-commit" in capsys.readouterr().out
    assert not (tmp_path / "data" / "processed" / ef.REAL_ROOT_NAME / ef.START_FILE).exists()
    (repo / "other.txt").write_bytes(b"b\n")
    assert main(base + ["--approved-commit", head, "--approved-tree", tree]) == 1
    assert "clean" in capsys.readouterr().out
    (repo / "other.txt").write_bytes(b"a\n")
    assert main(base + ["--approved-commit", head, "--approved-tree", tree]) == 0
    start = tmp_path / "data" / "processed" / ef.REAL_ROOT_NAME / ef.START_FILE
    doc = json.loads(start.read_text(encoding="utf-8"))
    assert doc["mode"] == "real" and doc["approved_commit"] == head and doc["code_state"]["commit"] == head
    # a real reservation now (2026) is outside the 2091 collection window
    assert main(["econ-fwd-attempt-reserve", "--start-record", str(start), "--interval", "day", "--max-pages", "4",
                 "--approval-ref", "x", "--raw-root", str(tmp_path / "raw")]) == 1
    assert not (start.parent / "collection").exists()


def test_cli_registration_econ_fwd_commands():
    sub = next(a for a in build_parser()._actions if a.__class__.__name__ == "_SubParsersAction")
    names = {"econ-fwd-start", "econ-fwd-attempt-reserve", "econ-fwd-attempt-result", "econ-fwd-attempt-ruling",
             "econ-fwd-collect-status", "econ-fwd-prepare", "econ-fwd-run", "econ-fwd-integrity"}
    assert names <= set(sub.choices)
    for name in names:
        opts = {o for a in sub.choices[name]._actions for o in a.option_strings}
        assert {"--source", "--out", "--now"} <= opts, name
    existing = {"scan", "diagnose", "book", "simulate", "record", "clock-monitor", "record-verify", "replay-check",
                "candles-pull", "candles-verify", "research-v06-sim", "bars-export", "backtest", "backtest-segment",
                "backtest-verify", "backtest-report", "backtest-report-verify", "econ-screen-prepare",
                "econ-screen-run", "econ-screen-measure", "research-build", "research-stats", "research-final",
                # added later by LT-FWD-01 (lt_fwd_commands.register)
                "lt-fwd-init", "lt-fwd-snapshot", "lt-fwd-collect", "lt-fwd-record",
                # added by the LT-FWD-01 follow-up (quality checks, alerts, reports)
                "lt-fwd-quality", "lt-fwd-status", "lt-fwd-report", "lt-fwd-hold",
                # added by the LT-FWD-02 recorder (lt_fwd_02_commands.register)
                "lt-fwd2-init", "lt-fwd2-snapshot", "lt-fwd2-daily", "lt-fwd2-collect", "lt-fwd2-record",
                "lt-fwd2-plan", "lt-fwd2-quality", "lt-fwd2-status", "lt-fwd2-hold", "lt-fwd2-report",
                "lt-fwd2-refill-clear"}
    assert set(sub.choices) == existing | names  # the earlier command list is unchanged; only the 8 are added


# --- requirement completions (ERRATA-001 resume): R6, T-COL 1-8, states, rulings, conflicts, schema, policy ------

def _listing(path: Path) -> list[str]:
    return sorted(p.relative_to(path).as_posix() for p in path.rglob("*"))


def _permit_kw(world: World, now: datetime) -> dict:
    start_doc, start_sha, dates, records, status = fwd_pulls.collection_view(world.out, world.start_record,
                                                                             "fixture", world.raw, now)
    pulls = {iv: fwd_pulls.pull_checks(Path(records[iv].fixed.doc["pull_dir"]), DATES)
             for iv in ef.INTERVALS if records[iv].fixed is not None}
    return dict(start_doc=start_doc, start_sha256=start_sha, dates=dates, overall=status["overall"],
                records=records, pulls=pulls, out_root=world.out, code_state=CLEAN,
                prereg_file_sha256=PREREG[0], prereg_blob_sha256=PREREG[1])


def test_r6_pull_to_store_range_matches_reservation_command(world):
    assert world.reserve("hour") == 0
    cmd = world.doc("hour", 1, "reserve")["command"]
    args = dict(re.findall(r"--(start|end|max-pages|interval|market) (\S+)", cmd))
    start, end = ef.parse_utc(args["start"]), ef.parse_utc(args["end"])
    assert (start, end) == DATES.hour_range and (args["interval"], args["market"]) == ("hour", "KRW-BTC")
    d = world.pull("hour", start=start, end=end, max_pages=int(args["max-pages"]))
    doc = json.loads((d / PULL_FILE).read_text(encoding="utf-8"))
    assert (ef.parse_utc(doc["requested_start"]), ef.parse_utc(doc["requested_end"])) == (start, end)
    assert (doc["market"], doc["interval"], doc["provenance"], doc["status"]) == ("KRW-BTC", "hour", "fixture",
                                                                                 "complete")
    assert doc["settings"]["max_pages"] == ef.RECOMMENDED_MAX_PAGES["hour"]
    assert world.result("hour", 1, d) == 0 and world.doc("hour", 1, "result")["state"] == ef.EXECUTED


def test_r6_insufficient_max_pages_raises_and_keeps_failed_pull(tmp_path, fwd_series):
    raw = tmp_path / "raw-fixture"
    lo, hi = DATES.hour_range
    seen: list[Path] = []
    with pytest.raises(ProviderError, match="page limit"):
        pull_to_store(FakeCandleClient(fwd_series, RECV_T), raw, ef.MARKET, "hour", lo, hi, provenance="fixture",
                      origin="test:synthetic", max_pages=ef.MIN_MAX_PAGES["hour"] - 1, utcnow=lambda: CREATED_T,
                      on_created=lambda s: seen.append(s.dir))
    assert len(seen) == 1 and seen[0].is_dir()
    doc = json.loads((seen[0] / PULL_FILE).read_text(encoding="utf-8"))
    assert doc["status"] == "failed" and len(doc["pages"]) == ef.MIN_MAX_PAGES["hour"] - 1
    assert len(list((seen[0] / "pages").glob("*.meta.json"))) == ef.MIN_MAX_PAGES["hour"] - 1
    ok = make_pull(tmp_path / "raw2-fixture", fwd_series, "hour", max_pages=ef.MIN_MAX_PAGES["hour"])
    assert json.loads((ok / PULL_FILE).read_text(encoding="utf-8"))["status"] == "complete"


def test_tcol1_fourth_reservation_refused_and_failed_calls_counted(world, capsys):
    t = RES_T
    for n in (1, 2, 3):
        assert world.reserve("day", now=t) == 0
        if n == 1:  # a failed pull directory is a call
            d = world.pull("day", fail_at=1, created=t + MIN, received=t + MIN)
            assert world.result("day", n, d, exit_code=1, now=t + 2 * MIN) == 0
            assert world.doc("day", n, "result")["state"] == ef.FAILED
        else:  # a failed command without a directory is a call
            assert world.result("day", n, None, exit_code=n, now=t + 2 * MIN) == 0
            assert world.doc("day", n, "result")["state"] == ef.FAILED_NO_DIR
        day = world.status(t + 3 * MIN)["per_interval"]["day"]
        assert (day["calls_min"], day["calls_max"], day["reservations"]) == (n, n, n)
        t = t + timedelta(hours=1)
    capsys.readouterr()
    assert world.reserve("day", now=t) == 1
    out = capsys.readouterr().out
    assert "3 reservations exist (limit 3)" in out and "calls_max 3 reached the limit 3" in out
    assert not world.reservation("day", 4).exists()


def test_tcol2_page_meta_attempts_count_one_call(world):
    assert world.reserve("day") == 0
    d = world.pull("day", attempts=3)
    metas = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((d / "pages").glob("*.meta.json"))]
    assert metas and all(m["attempts"] == 3 for m in metas)
    assert world.result("day", 1, d) == 0
    assert world.doc("day", 1, "result")["state"] == ef.EXECUTED
    day = world.status(RESULT_T)["per_interval"]["day"]
    assert (day["calls_min"], day["calls_max"], day["reservations"]) == (1, 1, 1)


def test_tcol3_deadline_and_forbidden_window_boundaries(world, capsys):
    us = timedelta(microseconds=1)
    capsys.readouterr()
    assert world.reserve("day", now=L3 - us) == 1
    assert "outside the collection deadline" in capsys.readouterr().out
    assert world.reserve("day", now=DATES.deadline[1]) == 1
    assert "outside the collection deadline" in capsys.readouterr().out
    for t in (L3 + timedelta(days=1, minutes=4, seconds=59, microseconds=999999),
              L3 + timedelta(hours=5, minutes=2, seconds=59)):
        assert world.reserve("day", now=t) == 1
        assert "forbidden window" in capsys.readouterr().out
    assert not ef.collection_dir(world.out, "day").exists()
    assert world.reserve("day", now=L3 + 5 * MIN) == 0  # L+3 00:05 is allowed
    late = L3 + 5 * MIN + timedelta(seconds=ef.RESERVATION_WINDOW_SECONDS + 1)
    assert world.ruling("day", 1, "no", "continue", late) == 0
    assert world.reserve("day", now=DATES.deadline[1] - us) == 0  # L+10 - 1 us is allowed
    assert world.doc("day", 2, "reserve")["reserved_utc"] == ef.iso_us(DATES.deadline[1] - us)


def test_tcol4_first_executed_fixed_no_replacement(world):
    world.fix("day")
    fixed = world.fixed("day").read_bytes()
    assert world.reserve("day", now=RESULT_T + MIN) == 1
    assert ef.fixed_doc_if_allowed(world.out, "day", 1, "0" * 64, RESULT_T + MIN) is None
    with pytest.raises(ef.CollectionError):
        ef.create_record(world.fixed("day"), {"kind": "fixed"})
    other = world.pull("day", created=RESULT_T, received=RESULT_T + MIN)
    assert world.result("day", 1, other, now=RESULT_T + 2 * MIN) == 1  # the fixed attempt takes no new result
    assert world.fixed("day").read_bytes() == fixed
    assert sorted(p.name for p in ef.collection_dir(world.out, "day").iterdir()) == [
        "attempt-1.reserve.json", "attempt-1.result.json", "fixed.json"]


def test_tcol5_one_side_fixed_not_ready_prepare_refused(world):
    world.fix("day")
    st = world.status(RESULT_T)
    assert st["overall"] == ef.COLLECTING and st["per_interval"]["hour"]["status"] == ef.COLLECTING
    assert world.cli("econ-fwd-prepare", "--start-record", world.start_record, "--raw-root", world.raw,
                     now=RESULT_T) == 1
    assert not list(world.out.glob("prepare-*")) and not list(world.out.glob(".tmp-prepare-*"))
    with pytest.raises(ef.PermitError, match="not READY"):
        ef.issue_permit("fixture", **_permit_kw(world, RESULT_T))


def test_tcol6_collection_stop_no_export_no_simulate(world, monkeypatch, capsys):
    exports, sims = [], []
    real_export, real_sim = fwd_pulls.export_bars, ef.simulate
    monkeypatch.setattr(fwd_pulls, "export_bars", lambda *a, **k: exports.append(a) or real_export(*a, **k))
    monkeypatch.setattr(ef, "simulate", lambda *a, **k: sims.append(a) or real_sim(*a, **k))
    for n in (1, 2, 3):
        t = RES_T + n * timedelta(hours=1)
        assert world.reserve("day", now=t) == 0
        assert world.result("day", n, None, exit_code=2, now=t + MIN) == 0
    t = RES_T + timedelta(hours=5)
    assert world.status(t)["overall"] == ef.COLLECTION_STOP
    capsys.readouterr()
    assert world.cli("econ-fwd-prepare", "--start-record", world.start_record, "--raw-root", world.raw, now=t) == 1
    assert "COLLECTION_STOP" in capsys.readouterr().out
    prep = _prepare_dir(world.out)
    q = json.loads((prep / "quality.json").read_text(encoding="utf-8"))
    assert (q["study_status"], q["reasons"], q["quality"], q["pulls"]) == (ef.COLLECTION_STOP, ["collection_stop"],
                                                                          None, None)
    assert q["collection"]["overall"] == ef.COLLECTION_STOP and set(q["collection"]) == {"overall", "per_interval"}
    manifest = json.loads((prep / "manifest.json").read_text(encoding="utf-8"))
    assert (manifest["bars"], manifest["permit"], manifest["fixed"]) == ({}, None, None)
    assert not list(prep.glob("bars*"))
    sha = ef.sha256_bytes((prep / "manifest.json").read_bytes())
    assert world.cli("econ-fwd-run", "--prepare", prep, "--expect-prepare-manifest-sha256", sha, now=t + MIN) == 1
    assert not (world.out / "run-lock").exists() and not list(world.out.glob("run-*"))
    assert exports == [] and sims == []


def test_tcol7_failed_pull_bytes_unchanged_and_integrity(world, capsys):
    assert world.reserve("day") == 0
    failed = world.pull("day", fail_at=1)
    snap = fwd_pulls.snapshot(failed)
    assert world.result("day", 1, failed, exit_code=1) == 0
    assert world.doc("day", 1, "result")["state"] == ef.FAILED
    world.fix("day", base=RES_T + timedelta(hours=1), n=2)
    world.fix("hour", base=RES_T + timedelta(hours=2))
    t = RES_T + timedelta(hours=3)
    assert world.cli("econ-fwd-integrity", "--start-record", world.start_record) == 0
    assert world.cli("econ-fwd-prepare", "--start-record", world.start_record, "--raw-root", world.raw, now=t) == 0
    assert fwd_pulls.snapshot(failed) == snap  # nothing rewrote the failed pull
    (failed / PULL_FILE).write_bytes((failed / PULL_FILE).read_bytes() + b"\n")  # synthetic tampering
    capsys.readouterr()
    assert world.cli("econ-fwd-integrity", "--start-record", world.start_record) == 1
    out = capsys.readouterr().out
    assert "FAILED" in out and "day attempt 1 (failed): file snapshot differs" in out
    assert world.cli("econ-fwd-prepare", "--start-record", world.start_record, "--raw-root", world.raw,
                     now=t + timedelta(hours=1)) == 1
    q = json.loads((sorted(world.out.glob("prepare-*"))[-1] / "quality.json").read_text(encoding="utf-8"))
    assert (q["study_status"], q["reasons"]) == (ef.DATA_QUALITY_STOP, ["integrity_before_run"])


def test_tcol8_never_switches_to_another_pull(world):
    world.fix("day")
    world.fix("hour", base=RES_T + timedelta(hours=1))
    fixed = world.fixed("day").read_bytes()
    fixed_doc = json.loads(fixed)
    (Path(fixed_doc["pull_dir"]) / "pages" / "0000.json").write_bytes(b"[]")  # synthetic tampering
    spare = make_pull(world.tmp / "raw-spare-fixture", world.series, "day")  # a clean pull elsewhere
    assert spare.is_dir()
    t = RES_T + timedelta(hours=2)
    assert world.cli("econ-fwd-prepare", "--start-record", world.start_record, "--raw-root", world.raw, now=t) == 1
    prep = _prepare_dir(world.out)
    q = json.loads((prep / "quality.json").read_text(encoding="utf-8"))
    assert (q["study_status"], q["reasons"]) == (ef.DATA_QUALITY_STOP, ["integrity_before_run"])
    manifest = json.loads((prep / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["fixed"]["day"]["pull_json_sha256"] == fixed_doc["pull_json_sha256"]
    assert world.fixed("day").read_bytes() == fixed and not (world.out / "run-lock").exists()
    assert sorted(p.name for p in ef.collection_dir(world.out, "day").iterdir()) == [
        "attempt-1.reserve.json", "attempt-1.result.json", "fixed.json"]


def test_attempt_states_order_and_created_outside_deadline(world):
    assert world.reserve("day") == 0
    reserve = world.doc("day", 1, "reserve")
    good = fwd_pulls.pull_record(world.pull("day"), DATES)
    assert ef.pull_checks_and_state(good, reserve, DATES)[0] == ef.EXECUTED

    def at(t: datetime) -> dict:
        return good | {"created_utc": ef.iso_us(t), "confirmation": good["confirmation"] | {
            "page0_received_utc": ef.iso_us(t + MIN), "page0_reference_utc": ef.iso_us(t + MIN)}}

    after = at(DATES.deadline[1] + 10 * MIN)
    state, checks, _ = ef.pull_checks_and_state(after, reserve, DATES)
    assert state == ef.VIOLATION and checks["created_before_deadline"] is False
    assert checks["within_reservation_window"] is False  # VIOLATION comes before STALE
    early_reserve = reserve | {"reserved_utc": ef.iso_us(L3 - 60 * MIN)}
    state, checks, _ = ef.pull_checks_and_state(at(L3 - 50 * MIN), early_reserve, DATES)
    assert state == ef.VIOLATION and checks["created_before_deadline"] is False
    # UNVERIFIED comes before VIOLATION; VIOLATION before FAILED; STALE before FAILED
    assert ef.pull_checks_and_state(after | {"status": "running"}, reserve, DATES)[0] == ef.UNVERIFIED
    failed = {"status": "failed", "verify": {"ok": False, "problems": ["x"]}}
    assert ef.pull_checks_and_state(after | failed, reserve, DATES)[0] == ef.VIOLATION
    assert ef.pull_checks_and_state(at(RES_T + 20 * MIN) | failed, reserve, DATES)[0] == ef.STALE
    assert ef.pull_checks_and_state(at(RES_T + 2 * MIN) | failed, reserve, DATES)[0] == ef.FAILED


def test_page_count_received_pages_above_max_pages_unverified(world):
    assert world.reserve("day") == 0
    reserve = world.doc("day", 1, "reserve")
    good = fwd_pulls.pull_record(world.pull("day"), DATES)
    assert good["settings_max_pages"] == reserve["expected_args"]["max_pages"] == 4
    assert good["settings_page_count"] == ef.CANDLE_PAGE_COUNT  # differs from max_pages: not a violation
    over = good | {"pages_received": 5, "page_files": 5, "page_meta_files": 5}
    state, _, reasons = ef.pull_checks_and_state(over, reserve, DATES)
    assert state == ef.UNVERIFIED and any("outside 0..settings.max_pages" in r for r in reasons)


def test_ruling_dispositions_and_records_unchanged(world, capsys):
    assert world.reserve("day") == 0
    d = world.pull("day")
    (d / "pages" / "0001.meta.json").unlink()
    assert world.result("day", 1, d) == 0
    assert world.doc("day", 1, "result")["state"] == ef.UNVERIFIED
    cdir = ef.collection_dir(world.out, "day")
    before = {p.name: p.read_bytes() for p in cdir.iterdir()}
    t = RESULT_T + MIN
    st0 = world.status(t)["per_interval"]["day"]
    assert world.ruling("day", 1, "yes", "continue", t) == 1  # UNVERIFIED: halt only
    assert world.ruling("day", 1, "no", "halt", t) == 1  # a pull directory exists: actual_call no is refused
    with pytest.raises(SystemExit):
        world.cli("econ-fwd-attempt-ruling", "--start-record", world.start_record, "--reservation",
                  world.reservation("day", 1), "--actual-call", "yes", "--disposition", "fix_literal",
                  "--evidence", "e", "--ruling-ref", "r", now=t)
    start_sha = ef.sha256_bytes(world.start_record.read_bytes())
    with pytest.raises(ef.CollectionError, match="--disposition must be one of"):
        ef.build_ruling(world.out, world.reservation("day", 1), mode="fixture", start_sha256=start_sha, now=t,
                        actual_call="yes", disposition="fix_literal", evidence="e", ruling_ref="r")
    assert {p.name: p.read_bytes() for p in cdir.iterdir()} == before
    assert world.ruling("day", 1, "yes", "halt", t) == 0
    after = {p.name: p.read_bytes() for p in cdir.iterdir()}
    assert {k: v for k, v in after.items() if k in before} == before
    assert set(after) - set(before) == {"attempt-1.ruling.json"}
    st = world.status(t + MIN)["per_interval"]["day"]
    assert (st["reservations"], st["calls_min"]) == (st0["reservations"], st0["calls_min"]) == (1, 1)
    assert st["status"] == ef.HALTED and not world.fixed("day").exists()


def test_ruling_complete_verified_pull_continue_refused(world, capsys):
    assert world.reserve("day") == 0
    late = RES_T + timedelta(seconds=ef.RESERVATION_WINDOW_SECONDS + 60)
    d = world.pull("day", created=late, received=late + MIN)
    assert world.result("day", 1, d, now=late + 2 * MIN) == 0
    doc = world.doc("day", 1, "result")
    assert doc["state"] == ef.STALE and doc["pull"]["verify"]["ok"] is True
    capsys.readouterr()
    assert world.ruling("day", 1, "yes", "continue", late + 3 * MIN) == 1
    assert "complete, verified pull" in capsys.readouterr().out
    assert world.ruling("day", 1, "yes", "halt", late + 3 * MIN) == 0
    assert not world.fixed("day").exists()


def test_violation_pull_never_fixed_nor_replaced(world):
    assert world.reserve("day") == 0
    bad = world.pull("day", max_pages=5)
    assert world.result("day", 1, bad) == 0 and world.doc("day", 1, "result")["state"] == ef.VIOLATION
    assert world.ruling("day", 1, "yes", "halt", RESULT_T + MIN) == 0
    clean = world.pull("day", created=RESULT_T + 2 * MIN, received=RESULT_T + 3 * MIN)  # a clean pull appears
    t = RESULT_T + timedelta(hours=1)
    st = world.status(t)
    assert st["overall"] in (ef.HALTED, ef.STOP_USER_DECISION) and clean.name in st["mismatch_dirs"]
    assert world.reserve("day", now=t) == 1 and world.reserve("hour", now=t) == 1
    assert world.cli("econ-fwd-prepare", "--start-record", world.start_record, "--raw-root", world.raw, now=t) == 1
    assert not world.fixed("day").exists() and not list(world.out.glob("prepare-*"))


def test_status_precedence_collection_stop_with_other_interval_collecting(world):
    assert world.reserve("hour", now=RES_T) == 0  # in progress
    for n in (1, 2, 3):
        t = RES_T + n * MIN
        assert world.reserve("day", now=t) == 0
        assert world.result("day", n, None, exit_code=1, now=t + timedelta(seconds=30)) == 0
    t = RES_T + 4 * MIN
    st = world.status(t)
    assert st["per_interval"]["day"]["status"] == ef.COLLECTION_STOP
    assert st["per_interval"]["hour"]["status"] == ef.COLLECTING and st["overall"] == ef.COLLECTION_STOP
    assert world.reserve("hour", now=t) == 1
    d = world.pull("hour", created=RES_T + MIN, received=RES_T + 2 * MIN)
    assert world.result("hour", 1, d, now=t + MIN) == 0  # an in-progress call's result is still recorded
    assert world.doc("hour", 1, "result")["state"] == ef.EXECUTED
    assert world.status(t + 2 * MIN)["overall"] == ef.COLLECTION_STOP


def test_status_precedence_halted_or_user_decision_blocks_other_interval(world):
    assert world.reserve("day") == 0
    assert world.result("day", 1, None, outcome="unknown") == 0
    t = RESULT_T + MIN
    assert world.status(t)["overall"] == ef.STOP_USER_DECISION
    assert world.reserve("hour", now=t) == 1
    assert world.ruling("day", 1, "unknown", "halt", t) == 0
    assert world.status(t + MIN)["overall"] == ef.HALTED
    assert world.reserve("hour", now=t + MIN) == 1
    assert not ef.collection_dir(world.out, "hour").exists()


def test_late_pull_after_no_call_ruling_counts_as_called(world):
    assert world.reserve("day") == 0
    late = RES_T + timedelta(seconds=ef.RESERVATION_WINDOW_SECONDS + 1)
    assert world.ruling("day", 1, "no", "continue", late) == 0
    ruling = ef.attempt_path(world.out, "day", 1, "ruling").read_bytes()
    assert world.status(late)["per_interval"]["day"]["calls_min"] == 0
    assert world.result("day", 1, world.pull("day"), now=late + MIN) == 0
    day = world.status(late + 2 * MIN)["per_interval"]["day"]
    assert day["attempts"][0]["call_class"] == "called" and (day["calls_min"], day["calls_max"]) == (1, 1)
    assert ef.attempt_path(world.out, "day", 1, "ruling").read_bytes() == ruling


def test_result_after_yes_call_ruling_counts_once(world):
    assert world.reserve("day") == 0
    late = RES_T + timedelta(seconds=ef.RESERVATION_WINDOW_SECONDS + 1)
    assert world.ruling("day", 1, "yes", "continue", late) == 0
    assert world.result("day", 1, world.pull("day"), now=late + MIN) == 0
    day = world.status(late + 2 * MIN)["per_interval"]["day"]
    assert world.doc("day", 1, "result")["state"] == ef.CONFLICT_AFTER_RULING
    assert (day["calls_min"], day["calls_max"], day["attempts"][0]["call_class"]) == (1, 1, "called")


def _day_fixed_on_attempt_2(world: World) -> datetime:
    assert world.reserve("day") == 0
    late = RES_T + timedelta(seconds=ef.RESERVATION_WINDOW_SECONDS + 1)
    assert world.ruling("day", 1, "no", "continue", late) == 0
    base = RES_T + timedelta(hours=1)
    world.fix("day", base=base, n=2)
    return base


def test_conflict_with_fixed_interval_same_interval(world, capsys):
    base = _day_fixed_on_attempt_2(world)
    world.fix("hour", base=base + timedelta(hours=1))
    assert world.status(base + timedelta(hours=1, minutes=5))["overall"] == ef.READY
    fixed = world.fixed("day").read_bytes()
    t = base + timedelta(hours=2)
    assert world.result("day", 1, world.pull("day", created=t, received=t + MIN), now=t + 2 * MIN) == 0
    assert world.doc("day", 1, "result")["state"] == ef.CONFLICT_AFTER_RULING
    st = world.status(t + 3 * MIN)
    day = st["per_interval"]["day"]
    assert (day["status"], day["fixed"], day["conflicts"]) == (ef.STOP_USER_DECISION, True, [1])
    assert st["overall"] == ef.STOP_USER_DECISION and world.fixed("day").read_bytes() == fixed
    capsys.readouterr()
    assert world.cli("econ-fwd-collect-status", "--start-record", world.start_record, "--raw-root", world.raw,
                     now=t + 3 * MIN) == 0
    shown = _status_json(capsys.readouterr().out)
    assert shown["per_interval"]["day"]["fixed"] is True and shown["overall"] == ef.STOP_USER_DECISION


def test_conflict_blocks_progress_executed_result_not_fixed(world):
    assert world.reserve("day") == 0
    late = RES_T + timedelta(seconds=ef.RESERVATION_WINDOW_SECONDS + 1)
    assert world.ruling("day", 1, "no", "continue", late) == 0
    assert world.reserve("hour", now=late + MIN) == 0
    assert world.result("day", 1, None, outcome="unknown", now=late + 2 * MIN) == 0  # conflict
    d = world.pull("hour", created=late + 2 * MIN, received=late + 3 * MIN)
    assert world.result("hour", 1, d, now=late + 4 * MIN) == 0
    assert world.doc("hour", 1, "result")["state"] == ef.EXECUTED
    assert not world.fixed("hour").exists()


def test_conflict_blocks_progress_after_prepare(world):
    base = _day_fixed_on_attempt_2(world)
    world.fix("hour", base=base + timedelta(hours=1))
    t = base + timedelta(hours=2)
    assert world.cli("econ-fwd-prepare", "--start-record", world.start_record, "--raw-root", world.raw, now=t) == 0
    prep = _prepare_dir(world.out)
    sha = ef.sha256_bytes((prep / "manifest.json").read_bytes())
    assert world.result("day", 1, None, outcome="unknown", now=t + MIN) == 0  # late result: conflict
    listing = _listing(world.out)
    assert world.cli("econ-fwd-prepare", "--start-record", world.start_record, "--raw-root", world.raw,
                     now=t + 2 * MIN) == 1
    assert world.cli("econ-fwd-run", "--prepare", prep, "--expect-prepare-manifest-sha256", sha,
                     now=t + 3 * MIN) == 1
    assert _listing(world.out) == listing and not (world.out / "run-lock").exists()
    for iv in ef.INTERVALS:
        assert world.reserve(iv, now=t + 4 * MIN) == 1
    assert world.ruling("day", 1, "no", "halt", t + 4 * MIN) == 1  # a second ruling is refused
    with pytest.raises(ef.PermitError, match="not READY"):
        ef.issue_permit("fixture", **_permit_kw(world, t + 5 * MIN))
    assert _listing(world.out) == listing


def test_call_count_failed_no_dir_with_yes_ruling_once():
    now = RES_T + timedelta(hours=2)
    st = ef.interval_status(crafted([A(ef.FAILED_NO_DIR, ruling=("yes", "halt")),
                                     A(ef.STALE, True, ("yes", "halt"))]), DATES, now)
    assert (st["calls_min"], st["calls_max"]) == (2, 2)
    assert [a["call_class"] for a in st["attempts"]] == ["called", "called"]


def test_cap_exceeded_observed_states_no_cause(world, capsys):
    for n in (1, 2, 3):
        assert world.reserve("day", now=RES_T + n * timedelta(hours=1)) == 0
        assert world.result("day", n, None, exit_code=1, now=RES_T + n * timedelta(hours=1) + MIN) == 0
    ef.create_record(world.reservation("day", 4), world.doc("day", 3, "reserve") | {"attempt_no": 4})
    t = RES_T + timedelta(hours=6)
    capsys.readouterr()
    assert world.cli("econ-fwd-collect-status", "--start-record", world.start_record, "--raw-root", world.raw,
                     now=t) == 0
    out = capsys.readouterr().out
    shown = _status_json(out)
    assert set(shown) == {"per_interval", "overall", "cap_exceeded_observed", "mismatch_dirs"}
    assert shown["cap_exceeded_observed"] is True and shown["overall"] == ef.STOP_USER_DECISION
    for word in ("cause", "tamper", "manipulat", "because"):
        assert word not in out.lower()


def test_schema_result_pull_keys_and_null_rules(world, tmp_path):
    world.fix("day")
    pull = world.doc("day", 1, "result")["pull"]
    assert set(pull) == {"dir", "dir_name", "pull_id", "pull_json_sha256", "created_utc", "status", "market",
                         "interval", "requested_start", "requested_end", "settings_max_pages", "settings_page_count",
                         "pages_received", "page_files", "page_meta_files", "snapshot", "snapshot_sha256", "verify",
                         "pull_checks", "confirmation"}
    assert Path(pull["dir"]).is_absolute() and isinstance(pull["pull_id"], str) and pull["pull_id"]
    for k in ("created_utc", "requested_start", "requested_end"):
        assert TIME_RE.match(pull[k]), k
    for k in ("pull_json_sha256", "snapshot_sha256", *pull["snapshot"].values()):
        assert ef.is_hex(pull.get(k, k), 64), k
    assert all(isinstance(pull[k], int) for k in ("settings_max_pages", "settings_page_count", "pages_received",
                                                  "page_files", "page_meta_files"))
    assert set(pull["verify"]) == {"ok", "problems"} and pull["snapshot"]
    assert "pull_dir" not in pull["pull_checks"] and "pull_dir_name" not in pull["pull_checks"]
    conf = pull["confirmation"]
    assert set(conf) == {"page0_received_utc", "page0_server_date", "page0_reference_utc", "required_utc", "met"}
    assert conf["met"] is True and conf["required_utc"] == ef.iso_us(DATES.required_utc)
    # values missing or not interpretable in pull.json are null and the state is UNVERIFIED
    import shutil
    copy = tmp_path / "copy-fixture" / Path(pull["dir"]).name
    shutil.copytree(pull["dir"], copy)
    doc = json.loads((copy / PULL_FILE).read_text(encoding="utf-8"))
    del doc["created_utc"]
    doc["requested_start"], doc["status"] = "not a time", 7
    (copy / PULL_FILE).write_text(json.dumps(doc), encoding="utf-8")
    rec = fwd_pulls.pull_record(copy, DATES)
    assert (rec["created_utc"], rec["requested_start"], rec["status"]) == (None, None, None)
    assert rec["confirmation"]["met"] is None
    state, checks, _ = ef.pull_checks_and_state(rec, world.doc("day", 1, "reserve"), DATES)
    assert state == ef.UNVERIFIED and checks["record_complete"] is False and checks["confirmation_met"] is None


def test_schema_prepare_and_run_documents(world):
    world.fix("day")
    world.fix("hour", base=RES_T + timedelta(hours=1))
    t = RES_T + timedelta(hours=2)
    assert world.cli("econ-fwd-prepare", "--start-record", world.start_record, "--raw-root", world.raw, now=t) == 0
    prep = _prepare_dir(world.out)
    q = json.loads((prep / "quality.json").read_text(encoding="utf-8"))
    assert set(q) == {"schema", "kind", "study_id", "mode", "evidence", "collection", "integrity", "pulls", "quality",
                      "study_status", "reasons"}
    assert (q["schema"], q["kind"], q["study_id"], q["mode"]) == (ef.SCHEMA, "prepare_quality", ef.STUDY_ID,
                                                                  "fixture")
    assert set(q["collection"]) == {"overall", "per_interval"} and set(q["integrity"]) == {"ok", "failures"}
    assert set(q["collection"]["per_interval"]["day"]) == {"reservations", "calls_min", "calls_max", "attempts",
                                                           "conflicts", "fixed", "status"}
    for iv in ef.INTERVALS:
        p = q["pulls"][iv]
        assert set(p) == {"pull_id", "verify_ok", "status", "duplicates_conflicting", "invalid",
                          "duplicates_identical", "excluded_out_of_range", "at_or_after_requested_end",
                          "warnings_count"}
        assert all(isinstance(p[k], int) for k in ("duplicates_conflicting", "invalid", "warnings_count"))
    assert set(q["quality"]) == {"Q1", "Q2", "Q3", "Q4", "Q6", "Q7", "report_only"}
    assert set(q["quality"]["Q2"]) == {"status", "missing", "expected", "ratio", "threshold"}
    assert set(q["quality"]["Q4"]) == {"status", "events", "count", "max_events"}
    assert set(q["quality"]["Q7"]) == {"status", "comparable_days", "mismatched_days", "first_mismatch", "threshold"}
    assert set(q["quality"]["report_only"]) == {"volume_mismatched_days", "last_tick_missing"}
    m = json.loads((prep / "manifest.json").read_text(encoding="utf-8"))
    assert set(m) == {"schema", "kind", "study_id", "mode", "evidence", "created_utc", "start_sha256", "start",
                      "prereg", "constants_sha256", "fixed", "bars", "permit", "code_state", "python",
                      "quality_sha256"}
    assert m["kind"] == "prepare" and m["start"] == json.loads(world.start_record.read_text(encoding="utf-8"))
    assert m["start_sha256"] == ef.sha256_bytes(world.start_record.read_bytes())
    assert m["quality_sha256"] == ef.sha256_bytes((prep / "quality.json").read_bytes())
    for iv in ef.INTERVALS:
        assert set(m["fixed"][iv]) == {"fixed_sha256", "pull_json_sha256", "snapshot_sha256"}
        assert m["fixed"][iv]["fixed_sha256"] == ef.sha256_bytes(world.fixed(iv).read_bytes())
        assert set(m["bars"][iv]) == {"dir", "bars", "bars_sha256"}
    assert TIME_RE.match(m["created_utc"])
    sha = ef.sha256_bytes((prep / "manifest.json").read_bytes())
    assert world.cli("econ-fwd-run", "--prepare", prep, "--expect-prepare-manifest-sha256", sha, now=t + MIN) == 0
    run = sorted(world.out.glob("run-2*"))[0]
    rm = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    assert set(rm) == {"schema", "kind", "study_id", "mode", "evidence", "created_utc", "start_sha256",
                       "prepare_manifest_sha256", "permit", "code_state", "python", "constants_sha256", "output"}
    assert rm["kind"] == "run" and rm["prepare_manifest_sha256"] == sha
    assert rm["output"] == {"file": "result.json", "sha256": ef.sha256_bytes((run / "result.json").read_bytes())}
    assert not (run / "stop.json").exists()
    res = json.loads((run / "result.json").read_text(encoding="utf-8"))
    assert set(res) == {"schema", "kind", "study_id", "mode", "evidence", "labels_note", "start", "prepare",
                        "settings", "constants_sha256", "study_status", "primary", "combinations"}
    for c in res["combinations"]:
        assert set(c) == {"rule", "scenario", "fee_bps", "capital_krw", "label", "reason", "precheck", "metrics"}
        assert (c["metrics"] is None) == (c["label"] == ef.NOT_COMPUTABLE)
        assert set(c["precheck"]["rf"]) == {"ref_utc", "bar_start", "bar_end", "source"}


def test_schema_collect_status_shape(world, capsys):
    world.fix("day")
    capsys.readouterr()
    assert world.cli("econ-fwd-collect-status", "--start-record", world.start_record, "--raw-root", world.raw,
                     now=RESULT_T) == 0
    shown = _status_json(capsys.readouterr().out)
    assert set(shown) == {"per_interval", "overall", "cap_exceeded_observed", "mismatch_dirs"}
    assert set(shown["per_interval"]) == {"day", "hour"}
    for iv in ef.INTERVALS:
        assert set(shown["per_interval"][iv]) == {"reservations", "calls_min", "calls_max", "attempts", "conflicts",
                                                  "fixed", "status"}
    assert shown["per_interval"]["day"]["attempts"] == [{"attempt_no": 1, "state": ef.EXECUTED,
                                                         "observed_state": ef.EXECUTED, "ruled": False,
                                                         "call_class": "called"}]


def test_output_policy_run_and_prepare_print_no_values(world, capsys):
    world.fix("day")
    world.fix("hour", base=RES_T + timedelta(hours=1))
    t = RES_T + timedelta(hours=2)
    capsys.readouterr()
    assert world.cli("econ-fwd-prepare", "--start-record", world.start_record, "--raw-root", world.raw, now=t) == 0
    prep = _prepare_dir(world.out)
    sha = ef.sha256_bytes((prep / "manifest.json").read_bytes())
    assert world.cli("econ-fwd-run", "--prepare", prep, "--expect-prepare-manifest-sha256", sha, now=t + MIN) == 0
    assert world.cli("econ-fwd-integrity", "--start-record", world.start_record) == 0
    out = capsys.readouterr().out
    prices = {str(v) for s in world.series.values() for b in s.bars for v in (b.open, b.high, b.low, b.close,
                                                                               b.volume, b.value_krw)
              if len(str(v)) >= 5}  # short values ("6") could equal a count, which may be printed
    tokens = set(re.split(r"[\s,():|]+", out))
    assert not tokens & prices
    for word in ("OBSERVED_NET", "NO_POSITION", "NOT_COMPUTABLE", "net_mean", "positive", "negative", "buy_and_hold",
                 "mean"):
        assert word not in out


def test_real_refusal_permitless_bars_and_missing_start(tmp_path, fwd_series):
    from moneylab.backtest.bars_io import load_bars
    from moneylab.backtest.data import DataIntegrityError
    root, raw = _real_world(tmp_path, fwd_series)
    out = fwd_pulls.prepare(root, root / ef.START_FILE, mode="real", raw_root=raw, now=RESULT_T, code_state=CLEAN,
                            prereg_hashes=PREREG)
    manifest = json.loads((out["dir"] / "manifest.json").read_text(encoding="utf-8"))
    for iv in ef.INTERVALS:
        with pytest.raises(DataIntegrityError, match="refused"):
            load_bars(out["dir"] / manifest["bars"][iv]["dir"])
    other = tmp_path / "second" / ef.REAL_ROOT_NAME
    other.mkdir(parents=True)
    with pytest.raises(ef.StartRecordError):
        fwd_pulls.prepare(other, other / ef.START_FILE, mode="real", raw_root=raw, now=RESULT_T, code_state=CLEAN,
                          prereg_hashes=PREREG)
    assert _listing(other) == []


def test_t03_permits_do_not_cross(tmp_path, fwd_series):
    root, raw = _real_world(tmp_path, fwd_series)
    records = ef.load_records(root)
    checks = {iv: fwd_pulls.pull_checks(Path(records[iv].fixed.doc["pull_dir"]), DATES) for iv in ef.INTERVALS}
    # the 03 permit does not take FWD pulls (range differs from its spec)
    with pytest.raises(es.PermitError, match="range"):
        es.issue_permit("fixture", es.LOCKED_SPEC, prereg_file_sha256=es.PREREGISTRATION_SHA256,
                        prereg_blob_sha256=es.PREREGISTRATION_SHA256, code_state=CLEAN,
                        checks={iv: checks[iv] | {"provenance": "fixture"} for iv in ef.INTERVALS},
                        expected_pull_sha256={iv: checks[iv]["pull_json_sha256"] for iv in ef.INTERVALS},
                        out_root=tmp_path / "econ_screen_v06_03-fixture")
    p03 = es.EconScreenPermit("real", es.STUDY_ID, es.LOCKED_SPEC.sha256(), es.PREREGISTRATION_SHA256, "KRW-BTC",
                              utc_iso(es.LOCKED_SPEC.requested_start), utc_iso(es.LOCKED_SPEC.requested_end),
                              tuple((iv, checks[iv]["pull_id"], checks[iv]["pull_json_sha256"]) for iv in ef.INTERVALS),
                              str(root.resolve()))
    day_doc = json.loads((Path(records["day"].fixed.doc["pull_dir"]) / PULL_FILE).read_text(encoding="utf-8"))
    bars_root = root / "prepare-x" / "bars"
    assert not p03.allows_pull(day_doc, checks["day"]["pull_json_sha256"], bars_root)
    # the FWD permit does not take 03 pulls or bars, nor unfixed pulls
    permit = ef.issue_permit("real", start_doc=json.loads((root / ef.START_FILE).read_text(encoding="utf-8")),
                             start_sha256="s" * 64, dates=DATES, overall=ef.READY, records=records, pulls=checks,
                             out_root=root, code_state=CLEAN, prereg_file_sha256=PREREG[0],
                             prereg_blob_sha256=PREREG[1])
    assert permit.allows_pull(day_doc, checks["day"]["pull_json_sha256"], bars_root)
    doc03 = day_doc | {"requested_start": utc_iso(es.LOCKED_SPEC.requested_start),
                       "requested_end": utc_iso(es.LOCKED_SPEC.requested_end)}
    assert not permit.allows_pull(doc03, checks["day"]["pull_json_sha256"], bars_root)
    assert not permit.allows_pull(day_doc | {"pull_id": "p03"}, "3" * 64, bars_root)
    bars03 = {"provenance": "real", "interval": "day", "market": "KRW-BTC", "source_pull": {"pull_id": "p03"},
              "bars_sha256": "4" * 64}
    assert not permit.with_bars("4" * 64, "5" * 64).admits_bars_dir(bars03)
    unfixed = dict(records) | {"hour": ef.IntervalRecords("hour")}
    with pytest.raises(ef.PermitError, match="no fixed hour pull"):
        ef.issue_permit("real", start_doc=json.loads((root / ef.START_FILE).read_text(encoding="utf-8")),
                        start_sha256="s" * 64, dates=DATES, overall=ef.READY, records=unfixed, pulls=checks,
                        out_root=root, code_state=CLEAN, prereg_file_sha256=PREREG[0], prereg_blob_sha256=PREREG[1])
