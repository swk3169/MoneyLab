"""LT-FWD-02 recorder (providers/upbit/lt_fwd_02_recorder.py, prereg 9.1 - 9.5): offline, synthetic data only."""

import contextlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import requests
from requests.structures import CaseInsensitiveDict

from moneylab.backtest import lt_fwd as lf
from moneylab.backtest import lt_fwd_ddc as ddc
from moneylab.backtest import lt_fwd_ddc_eval as dev
from moneylab.backtest import lt_fwd_eval as ev
from moneylab.cli import build_parser
from moneylab.config import load_settings
from moneylab.core.exceptions import ProviderError
from moneylab.core.http import HttpClient
from moneylab.providers.upbit import lt_fwd_02_recorder as rec
from moneylab.providers.upbit.candles import UpbitCandleClient
from moneylab.providers.upbit.endpoints import REST_BASE_URL

DAY = timedelta(days=1)
R_DAY = datetime(2026, 6, 10, tzinfo=UTC)  # a Wednesday
COMMIT = "0" * 40


class Clock:
    """A virtual UTC clock and monotonic clock that move only by sleep (and `tick` per read, if set)."""

    def __init__(self, t, tick=timedelta(0)):
        self.t, self.mono, self.tick, self.sleeps = t, 1000.0, tick, []

    def now(self):
        self.t += self.tick
        return self.t

    def sleep(self, s):
        self.sleeps.append(s)
        self.t += timedelta(seconds=s)
        self.mono += s

    def monotonic(self):
        return self.mono


def roots(tmp_path, mode="fixture"):
    return rec.Roots(tmp_path / "raw", tmp_path / "processed", mode)


@contextlib.contextmanager
def held_by_other(ro):
    """The one LT-FWD-02 lock held by another process (its lock file exists; not this context's)."""
    path = rec.Lt2Lock(ro).path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{}", encoding="utf-8")
    try:
        yield path
    finally:
        path.unlink()


def candle_client(ro, kind, clk, *, inner=None, deadline=None):
    return rec.admitted_candle_client(ro, kind, timeout=5, user_agent="test", utcnow=clk.now, deadline=deadline,
                                      sleep=clk.sleep, monotonic=clk.monotonic,
                                      inner=inner if inner is not None else rec.fixture_candle_session(clk.t))


class BookSession(requests.Session):
    """Answers /v1/orderbook with a server time `server_ms(now)`, a status and a Remaining-Req header."""

    def __init__(self, clk, statuses=(), sec="9"):
        super().__init__()
        self.clk, self.statuses, self.sec, self.calls = clk, list(statuses), sec, []

    def request(self, method, url, params=None, **kw):  # type: ignore[override]
        self.calls.append(self.clk.t)
        status = self.statuses.pop(0) if self.statuses else 200
        sec = self.sec.pop(0) if isinstance(self.sec, list) else self.sec
        ms = int(self.clk.t.timestamp() * 1000)
        r = requests.Response()
        r.status_code, r.url = status, url
        r._content = ('[{"market":"KRW-BTC","timestamp":%d,"orderbook_units":[{"ask_price":90010000.0,'
                      '"bid_price":90000000.0,"ask_size":0.1,"bid_size":0.2}]}]' % ms).encode()
        r.headers = CaseInsensitiveDict({"Date": "Wed, 10 Jun 2026 00:59:03 GMT",
                                         "Remaining-Req": f"group=orderbook; min=1800; sec={sec}"})
        return r


def snap(tmp_path, start, **kw):
    clk = Clock(start)
    session = BookSession(clk, **kw)
    out = rec.snapshot_window(HttpClient(REST_BASE_URL, session=session), roots(tmp_path), utcnow=clk.now,
                              sleep=clk.sleep)
    return out, session


def requests_of(ro, day, prefix="req_"):
    return sorted(p.name for p in (ro.requests / day.strftime("%Y-%m-%d")).glob(f"{prefix}*.json"))


# --- 9.1 Remaining-Req ----------------------------------------------------------------------------------------

def test_remaining_sec_and_rate_limited():
    assert rec.remaining_sec("group=candles; min=1800; sec=9") == 9
    assert rec.remaining_sec("group=candles; min=1800; sec=0") == 0
    assert rec.remaining_sec("sec=3") == 3
    assert rec.remaining_sec(None) is None and rec.remaining_sec("group=x; min=5") is None
    assert rec.remaining_sec("group=x; secs=4") is None
    assert rec.rate_limited(429, 5) == "HTTP 429"
    assert rec.rate_limited(200, 0) == "Remaining-Req sec=0"
    assert rec.rate_limited(200, None) is None and rec.rate_limited(200, 1) is None


# --- 9.2 snapshot slots ---------------------------------------------------------------------------------------

def test_snapshot_slots_stop_at_the_first_valid(tmp_path):
    out, session = snap(tmp_path, datetime(2026, 6, 10, 0, 58, 50, tzinfo=UTC))
    assert len(out) == 1 and out[0]["valid"]
    assert session.calls == [datetime(2026, 6, 10, 0, 59, 10, tzinfo=UTC)]
    assert out[0]["remaining_req"].endswith("sec=9") and out[0]["rate_limited"] is None


@pytest.mark.parametrize(("start", "expected"), [
    (datetime(2026, 6, 10, 0, 59, 35, tzinfo=UTC), [(0, 59, 35), (0, 59, 50)]),  # late: :30 now, then :50
    (datetime(2026, 6, 10, 0, 59, 55, tzinfo=UTC), [(0, 59, 55)]),  # later: only the latest passed slot (:50)
    (datetime(2026, 6, 10, 0, 59, 57, tzinfo=UTC), [(0, 59, 57)]),
    (datetime(2026, 6, 10, 0, 59, 59, 999000, tzinfo=UTC), []),  # Y15: nothing after 00:59:58
])
def test_late_wake_takes_only_the_latest_passed_slot(tmp_path, start, expected):
    out, session = snap(tmp_path, start, statuses=[429, 429, 429])
    assert [(t.hour, t.minute, t.second) for t in session.calls] == expected
    assert all(not m["valid"] and m["rate_limited"] == "HTTP 429" for m in out)


def test_no_request_once_the_minute_is_over(tmp_path):
    with pytest.raises(rec.RecorderError):
        snap(tmp_path, datetime(2026, 6, 10, 1, 0, 0, tzinfo=UTC))
    with pytest.raises(rec.RecorderError):
        snap(tmp_path, datetime(2026, 6, 10, 0, 57, 59, tzinfo=UTC))


def test_snapshot_429_and_sec0_fail_the_slot_and_move_on(tmp_path):
    out, session = snap(tmp_path, datetime(2026, 6, 10, 0, 59, 0, tzinfo=UTC), statuses=[429, 200, 200],
                        sec=["5", "0", "4"])
    assert [m["rate_limited"] for m in out] == ["HTTP 429", "Remaining-Req sec=0", None]
    assert [m["valid"] for m in out] == [False, False, True]  # sec=0 is a failure even with a good body
    assert [t.second for t in session.calls] == [10, 30, 50]  # one request per slot, never resent in a slot
    ro = roots(tmp_path)
    assert len(requests_of(ro, R_DAY)) == 3 and len(requests_of(ro, R_DAY, "res_")) == 3
    res = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(
        (ro.requests / "2026-06-10").glob("res_*.json"))]
    assert [r["remaining_sec"] for r in res] == [5, 0, 4]


def test_a_restarted_snapshot_never_reuses_a_claimed_slot(tmp_path):
    ro = roots(tmp_path)

    def window(start, slots=rec.SNAPSHOT_SLOTS):
        clk = Clock(start)
        session = BookSession(clk, statuses=[429, 429, 429])
        rec.snapshot_window(HttpClient(REST_BASE_URL, session=session), ro, utcnow=clk.now, sleep=clk.sleep,
                            attempts_at=slots)
        return [t.second for t in session.calls]
    assert window(datetime(2026, 6, 10, 0, 59, 25, tzinfo=UTC), (30,)) == [30]  # 429 at :30, then the process stops
    assert window(datetime(2026, 6, 10, 0, 59, 35, tzinfo=UTC)) == [50]  # restarted: not :30 again, not :10 (MAJOR 6)
    assert window(datetime(2026, 6, 10, 0, 59, 55, tzinfo=UTC)) == []
    assert len(requests_of(ro, R_DAY)) == 2


@pytest.mark.parametrize("status", [401, 403, 451])
def test_snapshot_stops_at_once_on_401_403_451(tmp_path, status):
    with pytest.raises(rec.RecorderError, match=str(status)):
        snap(tmp_path, datetime(2026, 6, 10, 0, 59, 0, tzinfo=UTC), statuses=[status])


# --- 9.1 candle admission -------------------------------------------------------------------------------------

class CandleSession(requests.Session):
    """A candle endpoint stub: a fixed status / Remaining-Req per call, an empty list body."""

    def __init__(self, clk, answers):
        super().__init__()
        self.clk, self.answers, self.calls = clk, list(answers), []

    def request(self, method, url, params=None, **kw):  # type: ignore[override]
        self.calls.append((self.clk.t, self.clk.mono))
        status, sec = self.answers.pop(0) if self.answers else (200, "9")
        r = requests.Response()
        r.status_code, r.url, r._content = status, url, b"[]"
        r.request = requests.Request(method, url).prepare()
        r.headers = CaseInsensitiveDict({"Remaining-Req": f"group=candles; min=1800; sec={sec}"})
        return r


def test_admission_keeps_half_a_second_and_the_window(tmp_path):
    ro = roots(tmp_path)
    clk = Clock(datetime(2026, 6, 10, 2, 20, tzinfo=UTC))
    stub = CandleSession(clk, [])
    c = candle_client(ro, "daily", clk, inner=stub)
    for _ in range(5):
        c.fetch_page("KRW-BTC", "hour", count=2)
    monos = [m for _, m in stub.calls]
    assert all(b - a >= rec.CANDLE_MIN_GAP for a, b in zip(monos, monos[1:]))
    assert all(sum(1 for x in monos if t <= x < t + 1.0) <= 2 for t in monos)  # sliding window (2, 1.0)
    assert len(requests_of(ro, R_DAY)) == 5


@pytest.mark.parametrize(("answers", "first_error"), [([(429, "3")], ProviderError), ([(200, "0")], None)])
def test_429_or_sec0_ends_the_run_without_retry(tmp_path, answers, first_error):
    ro = roots(tmp_path)
    clk = Clock(datetime(2026, 6, 10, 2, 20, tzinfo=UTC))
    stub = CandleSession(clk, answers)
    c = candle_client(ro, "daily", clk, inner=stub)
    if first_error is None:
        c.fetch_page("KRW-BTC", "day", count=2)  # the page itself is kept; the run ends after it
    else:
        with pytest.raises(first_error):
            c.fetch_page("KRW-BTC", "day", count=2)
    with pytest.raises(rec.RateLimited):
        c.fetch_page("KRW-BTC", "day", count=2)
    assert len(stub.calls) == 1  # never retried or resent in the run


def test_admission_spacing_holds_across_runs(tmp_path):
    ro = roots(tmp_path)
    clk = Clock(datetime(2026, 6, 10, 2, 20, tzinfo=UTC))
    first = CandleSession(clk, [])
    c = candle_client(ro, "daily", clk, inner=first)
    for _ in range(2):
        c.fetch_page("KRW-BTC", "hour", count=2)
    second = CandleSession(clk, [])  # a new run right after: its own client, limiter and gap
    candle_client(ro, "other", clk, inner=second).fetch_page("KRW-BTC", "hour", count=2)
    times = [t for t, _ in first.calls + second.calls]
    assert times[2] - times[1] >= timedelta(seconds=rec.CANDLE_MIN_GAP)  # MAJOR 2
    assert times[2] - times[0] >= timedelta(seconds=1)  # window (2, 1.0) over both runs


def test_no_redirect_is_followed(tmp_path, monkeypatch):
    ro = roots(tmp_path)
    clk = Clock(datetime(2026, 6, 10, 2, 20, tzinfo=UTC))
    seen = []

    class Stub(CandleSession):
        def request(self, method, url, params=None, **kw):  # type: ignore[override]
            seen.append(kw.get("allow_redirects"))
            return super().request(method, url, params, **kw)
    candle_client(ro, "daily", clk, inner=Stub(clk, [])).fetch_page("KRW-BTC", "day", count=2)
    got = {}
    monkeypatch.setattr(requests.Session, "request", lambda self, m, u, *a, **kw: got.update(kw))
    rec.NoRedirectSession().request("GET", "https://example.invalid/v1/orderbook")
    assert seen == [False] and got["allow_redirects"] is False  # MAJOR 5


def test_admission_checks_the_run_limit_and_blocked_windows(tmp_path):
    ro = roots(tmp_path)
    clk = Clock(datetime(2026, 6, 10, 3, 20, tzinfo=UTC))
    c = candle_client(ro, "daily", clk, inner=CandleSession(clk, []), deadline=clk.t)
    with pytest.raises(rec.RecorderError, match="run limit"):
        c.fetch_page("KRW-BTC", "day", count=2)
    clk2 = Clock(datetime(2026, 6, 10, 4, 1, tzinfo=UTC))
    with pytest.raises(rec.RecorderError, match="blocked window"):
        candle_client(ro, "daily", clk2, inner=CandleSession(clk2, [])).fetch_page("KRW-BTC", "day", count=2)
    assert requests_of(ro, R_DAY) == []  # nothing was counted or sent


def test_one_lt_fwd_02_run_at_a_time(tmp_path):
    ro = roots(tmp_path)
    assert rec.CandleRunLock is rec.StudyLock is rec.Lt2Lock  # one lock (Y16)
    with held_by_other(ro):
        with pytest.raises(rec.RecorderError, match="another LT-FWD-02 run"):
            with rec.Lt2Lock(ro):
                pass
    with rec.Lt2Lock(ro):  # re-entrant in the same context, released when the outer one ends
        with rec.Lt2Lock(ro):
            pass
        assert rec.Lt2Lock(ro).path.exists()
    assert not rec.Lt2Lock(ro).path.exists()


# --- 9.1 day budget -------------------------------------------------------------------------------------------

def _fill(ro, t, n, kind="other"):
    d = ro.requests / t.strftime("%Y-%m-%d")
    d.mkdir(parents=True, exist_ok=True)
    for i in range(n):
        (d / f"req_{(t + timedelta(microseconds=i)).strftime(rec.STAMP)}_{kind}.json").write_text("{}")


def test_budget_keeps_room_for_higher_priorities(tmp_path):
    ro = roots(tmp_path)
    early = datetime(2026, 6, 10, 0, 30, tzinfo=UTC)
    b = rec.RequestBudget(ro, utcnow=lambda: early)
    used = b.used(early)
    assert b.reserved_above("snapshot", early, used) == 0
    assert b.reserved_above("daily", early, used) == rec.SNAPSHOT_RESERVE
    assert b.reserved_above("risk_refill", early, used) == rec.SNAPSHOT_RESERVE + rec.daily_reserve()
    assert b.reserved_above("other", early, used) == rec.SNAPSHOT_RESERVE + rec.daily_reserve()
    late = datetime(2026, 6, 10, 15, 30, tzinfo=UTC)  # after the retry slot's limit: nothing is kept
    assert rec.RequestBudget(ro, utcnow=lambda: late).reserved_above("other", late, used) == 0


def test_budget_defers_and_records_lower_priority_work(tmp_path):
    ro = roots(tmp_path)
    t = datetime(2026, 6, 10, 5, 30, tzinfo=UTC)
    _fill(ro, t, rec.DAY_BUDGET - rec.daily_reserve())
    b = rec.RequestBudget(ro, utcnow=lambda: t)
    b.admit("daily", 2)  # the daily collection still fits
    with pytest.raises(rec.BudgetDeferred):
        b.admit("other", 1)  # the room left is kept for the daily collections
    (deferred,) = (ro.requests / "2026-06-10").glob("deferred_*_other.json")
    doc = json.loads(deferred.read_text(encoding="utf-8"))
    assert doc["need"] == 1 and doc["reserved_for_higher"] == rec.daily_reserve()
    _fill(ro, t + timedelta(seconds=1), rec.daily_reserve(), "daily")
    with pytest.raises(rec.BudgetDeferred):
        b.take("snapshot", "GET", "/v1/orderbook", {})  # 40 used: even the highest priority waits a day


def test_collect_is_deferred_before_any_request(tmp_path):
    ro = roots(tmp_path)
    t = datetime(2026, 6, 10, 2, 20, tzinfo=UTC)
    _fill(ro, t - timedelta(hours=1), rec.DAY_BUDGET - 3, "snapshot")
    clk = Clock(t)
    with pytest.raises(rec.BudgetDeferred):
        rec.collect(candle_client(ro, "daily", clk), ro, now=t, max_pages=2, utcnow=clk.now)
    assert not ro.candles.exists()  # no pull directory, no request
    assert list((ro.requests / "2026-06-10").glob("deferred_*_daily.json"))


def test_refill_priority_follows_the_pending_confirmation_window(tmp_path, monkeypatch):
    ro = roots(tmp_path)
    cal = lf.Calendar(R_DAY)
    monday = dev.first_weekly_monday(cal)
    lo, hi = dev.weekly_window(cal, monday)
    inside, outside = (lo, lo + DAY), (hi + DAY, hi + 2 * DAY)
    assert rec.request_kind(ro) == "daily" and rec.request_kind(ro, readiness=R_DAY) == "other"
    assert rec.request_kind(ro, refill=inside) == "other"
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    st = ddc.initial_state(ddc.CANDIDATE, "E0")
    st.risk, st.risk_check = lf.RISK_STOP_PENDING, rec.utc_iso(monday)
    monkeypatch.setattr(rec, "_candidate_states", lambda r: {ddc.CANDIDATE: ("2026-06-20T00:00:00Z", st)})
    assert rec.request_kind(ro, refill=inside) == "risk_refill"
    assert rec.request_kind(ro, refill=outside) == "other"  # unrelated dates do not take its priority (MAJOR 4)
    st.risk_check = "final"
    assert rec.request_kind(ro, refill=outside) == "risk_refill"  # the final window covers every date
    clk = Clock(datetime(2026, 6, 25, 5, 30, tzinfo=UTC))
    with pytest.raises(rec.RecorderError, match="admits other"):  # the client must carry the same priority
        rec.collect(candle_client(ro, "other", clk), ro, now=clk.t, max_pages=5, utcnow=clk.now, refill=inside)
    st.risk_check = rec.utc_iso(monday)
    with pytest.raises(rec.RecorderError, match="confirmation is pending"):  # option (a): ordinary refills wait
        rec.collect(candle_client(ro, "other", clk), ro, now=clk.t, max_pages=5, utcnow=clk.now, refill=outside)
    assert not list(ro.requests.glob("*/*.json")) and not ro.candles.exists()  # no record or request
    st.risk = lf.RISK_NONE
    st.risk_check = None
    assert rec.pending_risk_windows(ro) == []
    rec.collect(candle_client(ro, "other", clk), ro, now=clk.t, max_pages=5, utcnow=clk.now, refill=outside)


def test_trial_and_study_see_each_others_pending_risk_confirmations(tmp_path, monkeypatch):
    study, trial = roots(tmp_path, "study"), roots(tmp_path, "trial")
    assert study.requests == trial.requests  # one real budget (Y1)
    cal = lf.Calendar(R_DAY)
    monday = dev.first_weekly_monday(cal)
    rec.create_start(study, R_DAY, now=R_DAY, code_commit=COMMIT, hash_mirror=tmp_path / "mirror")
    st = ddc.initial_state(ddc.CANDIDATE, "E0")
    st.risk, st.risk_check = lf.RISK_STOP_PENDING, rec.utc_iso(monday)
    monkeypatch.setattr(rec, "_candidate_states", lambda r: {ddc.CANDIDATE: ("2026-06-20T00:00:00Z", st)}
                        if r.mode == "study" else {})
    window = dev.weekly_window(cal, monday)
    assert rec.pending_risk_windows(trial) == [window]  # review 5 MAJOR 1: the trial cannot bypass (a)
    outside = (window[1] + DAY, window[1] + 2 * DAY)
    with pytest.raises(rec.RecorderError, match="confirmation is pending"):
        rec.check_refill_priority(trial, "other", outside)
    assert rec.request_kind(trial, refill=(window[0], window[0] + DAY)) == "risk_refill"
    assert rec.pending_risk_windows(roots(tmp_path)) == []  # the fixture sees only its own


def test_no_trial_or_readiness_collection_after_the_study_start(tmp_path):
    study, trial = roots(tmp_path, "study"), roots(tmp_path, "trial")
    t = datetime(2026, 6, 25, 5, 30, tzinfo=UTC)
    clk = Clock(t)
    rec.check_mode_after_start(trial, readiness=R_DAY)  # before R: the trial and readiness may collect
    rec.create_start(study, R_DAY, now=R_DAY, code_commit=COMMIT, hash_mirror=tmp_path / "mirror")
    with pytest.raises(rec.RecorderError, match="the trial collects nothing more"):  # review 6 MAJOR 1, 2
        rec.collect(candle_client(trial, "daily", clk), trial, now=t, max_pages=2, utcnow=clk.now)
    with pytest.raises(rec.RecorderError, match="no readiness collection"):
        rec.collect(candle_client(study, "other", clk), study, now=t, max_pages=5, utcnow=clk.now,
                    readiness=R_DAY, hash_mirror=tmp_path / "mirror")
    assert not study.candles.exists() and not list(study.requests.glob("*/req_*.json"))
    rec.check_mode_after_start(roots(tmp_path), readiness=R_DAY)  # the fixture is separate


def test_the_study_start_waits_for_a_running_collection(tmp_path):
    study = roots(tmp_path, "study")
    with held_by_other(study):  # a trial or readiness collection holds the one lock (review 7 MAJOR 1)
        with pytest.raises(rec.RecorderError, match="another LT-FWD-02 run"):
            rec.create_start(study, R_DAY, now=R_DAY, code_commit=COMMIT, hash_mirror=tmp_path / "mirror")
    assert not (study.study / "start.json").exists()
    rec.create_start(study, R_DAY, now=R_DAY, code_commit=COMMIT, hash_mirror=tmp_path / "mirror")
    assert not rec.CandleRunLock(study).path.exists()


def test_a_slow_reservation_write_is_checked_before_the_send(tmp_path, monkeypatch):
    ro = roots(tmp_path)
    t = datetime(2026, 6, 10, 12, 59, 50, tzinfo=UTC)  # 10 s before the hour's blocked window
    clk = Clock(t)
    real_take = rec.RequestBudget.take

    def slow_take(self, *a, **k):  # the reservation write stalls 6 s (review 7 MAJOR 3, 4)
        out = real_take(self, *a, **k)
        clk.t += timedelta(seconds=6)
        return out
    monkeypatch.setattr(rec.RequestBudget, "take", slow_take)
    calls = []

    class Count(requests.Session):
        def request(self, method, url, **kw):  # type: ignore[override]
            calls.append(url)
            raise AssertionError("must not be sent")
    client = candle_client(ro, "other", clk, inner=Count())
    with pytest.raises(rec.RecorderError, match="blocked window"):
        client.http.session.request("GET", "https://x/v1/candles/days", params={})
    assert calls == []
    (res,) = requests_of(ro, t, "res_")
    assert json.loads((ro.requests / "2026-06-10" / res).read_text(encoding="utf-8"))["transport_error"].startswith(
        "not sent")


def test_a_refused_trial_daily_run_leaves_the_study_slot(tmp_path):
    study, trial = roots(tmp_path, "study"), roots(tmp_path, "trial")
    mirror = tmp_path / "mirror"
    rec.create_start(trial, R_DAY - 5 * DAY, now=R_DAY - 5 * DAY, code_commit=COMMIT)
    rec.create_start(study, R_DAY, now=R_DAY, code_commit=COMMIT, hash_mirror=mirror)
    t = lf.Calendar(R_DAY).j0 + timedelta(hours=2, minutes=20)
    clk = Clock(t)
    with pytest.raises(rec.RecorderError, match="the trial collects nothing more"):  # review 8 MAJOR 1
        rec.daily_run(trial, lambda k, dl: candle_client(trial, k, clk, deadline=dl), now=t, code_commit=COMMIT,
                      clean=True, max_pages=2, utcnow=clk.now)
    assert not list(trial.requests.glob("*/daily_*.json"))  # no claim of any mode
    claim = rec.RequestBudget(study, utcnow=lambda: t).day_dir(t) / "daily_study_regular.json"
    assert not claim.exists()


def test_a_slow_journal_read_is_checked_before_the_send(tmp_path, monkeypatch):
    ro = roots(tmp_path)
    t = datetime(2026, 6, 10, 12, 59, 54, 500000, tzinfo=UTC)  # 5.5 s before the hour's blocked window
    clk = Clock(t)
    real_wait = rec.CandleAdmission.journal_wait

    def slow_wait(self, now, skip=None):  # reading the day's journal takes 1 s (review 8 MAJOR 2)
        out = real_wait(self, now, skip=skip)
        if skip is not None:
            clk.t += timedelta(seconds=1)
        return out
    monkeypatch.setattr(rec.CandleAdmission, "journal_wait", slow_wait)

    class Never(requests.Session):
        def request(self, method, url, **kw):  # type: ignore[override]
            raise AssertionError("must not be sent")
    client = candle_client(ro, "other", clk, inner=Never())
    with pytest.raises(rec.RecorderError, match="blocked window"):
        client.http.session.request("GET", "https://x/v1/candles/days", params={})


def test_the_hash_file_rechecks_after_its_mirror_copy(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    late = lf.Calendar(R_DAY).j0 + DAY + timedelta(hours=3)
    reads = iter([late - timedelta(seconds=1), late + timedelta(seconds=5)])  # the mirror copy stalls
    journal = tmp_path / "journal"
    token = rec._JOURNAL.set((ro.study, journal))
    try:
        with pytest.raises(rec.RecorderError, match="before the hash file"):  # review 8 MAJOR 3
            rec.write_daily_hashes(ro, utcnow=lambda: next(reads), deadline=late + rec.RUN_MARGIN)
    finally:
        rec._JOURNAL.reset(token)
    assert not list(journal.glob("**/daily_hashes_*.json")) and not list(ro.study.glob("hashes/**/daily_*.json"))


def test_real_runs_refuse_other_data_folders(tmp_path):
    parser = build_parser()
    common = ["--raw-root", str(tmp_path / "raw"), "--processed-root", str(tmp_path / "p")]
    for argv in (["lt-fwd2-collect", "--readiness", "2026-06-10", *common],  # review 9 / 10 MAJOR 1
                 ["lt-fwd2-daily", "--mode", "study", *common], ["lt-fwd2-snapshot", *common],
                 ["lt-fwd2-init", "--mode", "trial", "--r-day", "2026-06-10", "--raw-root", str(tmp_path / "raw")],
                 ["lt-fwd2-quality", "--mode", "study", "--kind", "recheck", "--monday", "2026-06-15", *common],
                 ["lt-fwd2-record", "--mode", "trial", "--raw-root", str(tmp_path / "raw")],
                 ["lt-fwd2-refill-clear", "--mode", "study", *common], ["lt-fwd2-status", "--mode", "study", *common]):
        args = parser.parse_args(argv)
        with pytest.raises(rec.RecorderError, match="configured data folders"):
            args.func(args, None)
    assert not (tmp_path / "raw").exists() and not (tmp_path / "p").exists()
    args = parser.parse_args(["lt-fwd2-collect", "--readiness", "2026-06-10", "--dry-run", *common])
    assert args.func(args, None) == 0  # a dry run may point anywhere


def test_a_refillable_weekly_recheck_waits_for_a_recollection(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    cal = lf.Calendar(R_DAY)
    monday = dev.first_weekly_monday(cal)
    lo, hi = dev.weekly_window(cal, monday)
    checked = monday + rec.QUALITY_AFTER
    label = monday.strftime("%Y-%m-%d")
    (ro.study / "quality" / label).mkdir(parents=True)
    (ro.study / "quality" / label / f"weekly_{rec._stamp(checked)}.json").write_text(json.dumps(
        {"kind": "weekly", "label": label, "status": "INVALID", "refillable": True,
         "input_cutoff_utc": checked.isoformat()}), encoding="utf-8")
    now = checked + timedelta(hours=2)
    with pytest.raises(rec.RecorderError, match="collect again first"):  # review 9 MAJOR 2
        rec.write_quality(ro, "recheck", now=now, cal=cal, monday=monday)
    assert not list((ro.study / "quality" / label).glob("recheck_*.json"))  # the one recheck is not used up
    pulls = _refill_pull(ro, checked + timedelta(hours=1, minutes=10), (lo, lo + DAY))  # collected again
    assert set(rec.refill_pulls_since(ro, checked, (lo, hi))) == set(pulls)
    assert rec.refill_pulls_since(ro, checked, (hi, hi + DAY)) == []  # a range outside the window does not count
    with pytest.raises(rec.RecorderError, match="collect again first"):  # finished after this recheck's cutoff
        rec.write_quality(ro, "recheck", now=checked + timedelta(hours=1, minutes=10), cal=cal, monday=monday)
    path, doc = rec.write_quality(ro, "recheck", now=now, cal=cal, monday=monday)  # review 10 MINOR 1
    assert path.exists() and doc["kind"] == "recheck"
    assert set(pulls) <= {x["dir"] for x in doc["inputs"]}  # the refill is in the recheck's own inputs


def test_the_final_check_and_rechecks_are_serialized(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    cal = lf.Calendar(R_DAY)
    now = cal.j0 + rec.FINAL_AFTER + DAY
    with held_by_other(ro):  # a collection is admitted: the final check waits (review 11 MAJOR 1)
        with pytest.raises(rec.RecorderError, match="another LT-FWD-02 run"):
            rec.write_quality(ro, "final", now=now, cal=cal)
    monday = dev.first_weekly_monday(cal)
    with held_by_other(ro):  # another process's recheck (or record run) is running (review 11 MAJOR 2)
        with pytest.raises(rec.RecorderError, match="another LT-FWD-02 run"):
            rec.write_quality(ro, "recheck", now=monday + DAY, cal=cal, monday=monday)
    assert not rec.Lt2Lock(ro).path.exists()


def test_an_overlapping_snapshot_process_stops_after_the_others_success(tmp_path, monkeypatch):
    answers = iter([False, True])  # no valid snapshot at entry; another process stored one before our slot
    monkeypatch.setattr(rec, "has_valid_snapshot", lambda r, d: next(answers, True))
    out, session = snap(tmp_path, datetime(2026, 6, 10, 0, 59, 5, tzinfo=UTC))
    assert out == [] and session.calls == []  # review 11 MINOR 1: nothing sent after the success


def test_weekly_checks_share_the_study_lock_reentrantly(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    cal = lf.Calendar(R_DAY)
    monday = dev.first_weekly_monday(cal)
    lock = rec.StudyLock(ro)  # review 12 MAJOR 1
    lock.path.parent.mkdir(parents=True, exist_ok=True)
    lock.path.write_text("{}", encoding="utf-8")  # another process holds it
    with pytest.raises(rec.RecorderError, match="another LT-FWD-02 run"):
        rec.write_quality(ro, "weekly", now=monday + rec.QUALITY_AFTER, cal=cal, monday=monday)
    lock.path.unlink()
    with rec.StudyLock(ro):  # our own record run: the weekly check inside it reuses the lock
        with rec.StudyLock(ro):
            assert lock.path.exists()
        assert lock.path.exists()
    assert not lock.path.exists()


def test_a_non_deferred_refill_after_the_final_collection_time_is_accounted(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    cal = lf.Calendar(R_DAY)
    now = cal.j0 + rec.FINAL_AFTER + timedelta(hours=1)
    clk = Clock(now, tick=timedelta(milliseconds=1))
    rng = (cal.j0 + 10 * DAY, cal.j0 + 12 * DAY)
    out = rec.collect(candle_client(ro, "other", clk), ro, now=now, max_pages=5, utcnow=clk.now, refill=rng,
                      hash_mirror=tmp_path / "mirror")  # fits the budget: never deferred (review 12 MAJOR 2)
    assert rec.uncleared_refill_deferrals(ro) == []
    assert rec.unaccounted_final_refills(ro, cal) == []  # the run's own outstanding record explains it
    assert rec.final_collection_state(ro, cal) is None
    (doc,) = [d for d in rec.refill_handling_records(ro) if d["kind"] == "outstanding_refill"]
    assert set(doc["pulls"]) == {o["dir"] for o in out}


def test_a_snapshot_reserved_after_anothers_success_is_not_sent(tmp_path, monkeypatch):
    answers = iter([False, False, True])  # entry, slot check, then success appears before the send
    monkeypatch.setattr(rec, "has_valid_snapshot", lambda r, d: next(answers, True))
    out, session = snap(tmp_path, datetime(2026, 6, 10, 0, 59, 5, tzinfo=UTC))
    assert out == [] and session.calls == []  # review 12 MINOR 1


def test_a_refill_crossing_the_final_collection_time_is_accounted(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    cal = lf.Calendar(R_DAY)
    threshold = cal.j0 + rec.FINAL_AFTER
    start = threshold - timedelta(milliseconds=6)  # starts before 01:05, its later pull after (review 13 MAJOR 1)
    clk = Clock(start, tick=timedelta(milliseconds=1))
    rng = (cal.j0 + 10 * DAY, cal.j0 + 12 * DAY)
    out = rec.collect(candle_client(ro, "other", clk), ro, now=start, max_pages=5, utcnow=clk.now, refill=rng,
                      hash_mirror=tmp_path / "mirror")
    created = [rec._pull_created(o["dir"]) for o in out]
    assert min(created) < threshold <= max(created), created
    assert rec.unaccounted_final_refills(ro, cal) == [] and rec.final_collection_state(ro, cal) is None


def test_the_snapshot_reads_the_clock_after_its_success_check(tmp_path, monkeypatch):
    clk = Clock(datetime(2026, 6, 10, 0, 59, 55, tzinfo=UTC))
    calls = []

    def slow_check(r, d):  # the third read (just before the send) takes until 00:59:58.2 (review 13 MINOR 1)
        calls.append(clk.t)
        if len(calls) == 3:
            clk.t = clk.t.replace(second=58, microsecond=200000)
        return False
    monkeypatch.setattr(rec, "has_valid_snapshot", slow_check)
    session = BookSession(clk)
    out = rec.snapshot_window(HttpClient(REST_BASE_URL, session=session), roots(tmp_path), utcnow=clk.now,
                              sleep=clk.sleep)
    assert len(calls) == 3 and out == [] and session.calls == []


def test_writing_commands_read_the_clock_only_under_the_lock(tmp_path, monkeypatch):
    import moneylab.lt_fwd_02_commands as cmds
    reads = []

    class Clockless(datetime):
        @classmethod
        def now(cls, tz=None):  # every clock read of the command records whether the one lock is held (Y16)
            reads.append(bool(rec._HELD_LOCKS.get()))
            return datetime(2026, 6, 20, 16, 0, tzinfo=UTC)
    monkeypatch.setattr(cmds, "datetime", Clockless)
    monkeypatch.setattr(cmds, "_git_state", lambda: (COMMIT, True))
    parser = build_parser()
    common = ["--raw-root", str(tmp_path / "raw"), "--processed-root", str(tmp_path / "p")]
    (tmp_path / "i.json").write_text("[]", encoding="utf-8")
    for argv in (["lt-fwd2-report", "--mode", "fixture", "--interim", "90", *common],  # review 14 MAJOR 1
                 ["lt-fwd2-hold", "--mode", "fixture", "--candidate", "DDC", "--reason", "x", "--interpretations",
                  str(tmp_path / "i.json"), *common],
                 ["lt-fwd2-refill-clear", "--mode", "fixture", "--deferral", "deferred_x.json", "--note", "n", *common],
                 ["lt-fwd2-record", "--mode", "fixture", *common],  # review 15 MINOR 2: the plan's reads too
                 ["lt-fwd2-daily", "--mode", "fixture", "--source", "fixture", *common],
                 ["lt-fwd2-collect", "--mode", "fixture", "--source", "fixture", "--readiness", "2026-06-20",
                  *common]):
        args = parser.parse_args(argv)
        try:
            args.func(args, load_settings())
        except (rec.RecorderError, lf.LtFwdError, OSError, ValueError):
            pass  # the fixture folders are empty; only the order of lock and clock matters here
    assert reads and all(reads)


def test_an_out_of_range_server_time_is_an_invalid_attempt(tmp_path):
    clk = Clock(datetime(2026, 6, 10, 0, 59, 5, tzinfo=UTC))

    class Huge(BookSession):
        def request(self, method, url, params=None, **kw):  # type: ignore[override]
            r = super().request(method, url, params=params, **kw)
            r._content = r._content.replace(b'"timestamp":', b'"timestamp":9' + b"9" * 30 + b",\"x\":")
            return r
    session = Huge(clk)
    out = rec.snapshot_window(HttpClient(REST_BASE_URL, session=session), roots(tmp_path), utcnow=clk.now,
                              sleep=clk.sleep)
    assert len(out) == 3 and not any(m["valid"] for m in out)  # review 14 MINOR 1: recorded, next slot tried
    assert all(m["parse_error"] for m in out)


@pytest.mark.parametrize("ts", [b"1e5000", b"253402300800000", b"1e15", b"1e1000000000000000000"])
def test_a_huge_server_time_is_refused_before_conversion(tmp_path, ts):
    clk = Clock(datetime(2026, 6, 10, 0, 59, 5, tzinfo=UTC))

    class Huge(BookSession):
        def request(self, method, url, params=None, **kw):  # type: ignore[override]
            r = super().request(method, url, params=params, **kw)
            r._content = r._content.replace(b'"timestamp":', b'"timestamp":' + ts + b',"x":')
            return r
    out = rec.snapshot_window(HttpClient(REST_BASE_URL, session=Huge(clk)), roots(tmp_path), utcnow=clk.now,
                              sleep=clk.sleep)
    assert len(out) == 3 and not any(m["valid"] for m in out)  # review 15 MINOR 1: metadata written each time
    assert all("out of range" in m["parse_error"] for m in out)


def test_cross_run_spacing_counts_from_the_response(tmp_path):
    ro = roots(tmp_path)
    t = datetime(2026, 6, 10, 12, 10, tzinfo=UTC)
    b = rec.RequestBudget(ro, utcnow=lambda: t)
    stamp = b.take("other", "GET", "/v1/candles/days", {})
    b.utcnow = lambda: t + timedelta(milliseconds=450)  # the previous run's write and send took 450 ms
    b.result(stamp, "other", 200, "group=candles; min=600; sec=9")
    adm = rec.CandleAdmission(ro, "other", utcnow=lambda: t, deadline=None, sleep=lambda s: None,
                              monotonic=lambda: 0.0)
    wait = adm.journal_wait(t + timedelta(milliseconds=550))
    assert wait == pytest.approx(0.4)  # 0.5 s from the response at .450, not from the reservation (Y15)


def test_the_final_recheck_takes_exactly_the_initial_inputs_and_the_refill():
    pd = [ev.PullData(d, "day", "h", True) for d in ("a", "b", "refill", "trial_readiness")]
    first = {"inputs": [{"dir": "a"}, {"dir": "b"}]}
    done = {"pulls": [{"dir": "refill"}]}
    kept, ignored = rec.final_recheck_pulls(pd, first, done)
    assert [p.dir for p in kept] == ["a", "b", "refill"] and ignored == ["trial_readiness"]  # review 6 MAJOR 2


def test_an_ordinary_deferral_blocks_only_the_checks_it_overlaps(tmp_path):
    ro = roots(tmp_path)
    cal = lf.Calendar(R_DAY)
    lo, hi = dev.weekly_window(cal, dev.first_weekly_monday(cal))
    t = hi + 2 * DAY + timedelta(hours=16, minutes=10)
    _fill(ro, t - timedelta(hours=1), rec.DAY_BUDGET)
    with pytest.raises(rec.BudgetDeferred):
        rec.RequestBudget(ro, utcnow=lambda: t).admit("other", 4, refill=(hi + DAY, hi + 2 * DAY))
    assert len(rec.uncleared_refill_deferrals(ro)) == 1
    assert rec.uncleared_refill_deferrals(ro, (lo, hi)) == []  # that Monday's recheck does not wait for it
    assert len(rec.uncleared_refill_deferrals(ro, dev.final_window(cal))) == 1  # the final check does


def test_collect_takes_only_an_admitted_client_of_its_own_roots(tmp_path):
    ro, other = roots(tmp_path), roots(tmp_path / "elsewhere")
    t = datetime(2026, 6, 10, 2, 20, tzinfo=UTC)
    clk = Clock(t)
    plain = UpbitCandleClient(HttpClient("https://example.invalid", session=rec.fixture_candle_session(t)),
                              max_retries=0, sleep=clk.sleep, utcnow=clk.now)
    with pytest.raises(rec.RecorderError, match="admission device"):  # review 4 MAJOR 2
        rec.collect(plain, ro, now=t, max_pages=2, utcnow=clk.now)
    with pytest.raises(rec.RecorderError, match="budget is"):
        rec.collect(candle_client(other, "daily", clk), ro, now=t, max_pages=2, utcnow=clk.now)
    assert not ro.candles.exists() and not list(ro.requests.glob("*/*.json"))


def test_fixture_mode_never_sends_a_real_request(tmp_path, capsys):
    ro = roots(tmp_path)
    with pytest.raises(rec.RecorderError, match="fixture mode is offline"):  # review 4 BLOCKER 1
        rec.admitted_candle_client(ro, "other", timeout=5, user_agent="t", utcnow=lambda: R_DAY, deadline=None)
    parser = build_parser()
    common = ["--raw-root", str(tmp_path / "raw"), "--processed-root", str(tmp_path / "p")]
    for argv in (["lt-fwd2-collect", "--mode", "fixture", "--readiness", "2026-06-10", *common],
                 ["lt-fwd2-daily", "--mode", "fixture", *common]):
        args = parser.parse_args(argv)
        assert args.func(args, None) == 1
    assert capsys.readouterr().out.count("--mode fixture runs only with --source fixture") == 2
    assert not (tmp_path / "raw").exists() and not (tmp_path / "p").exists()


def _refill_pull(ro, at, rng):
    clk = Clock(at, tick=timedelta(milliseconds=1))
    out = rec.collect(candle_client(ro, "other", clk), ro, now=at, max_pages=5, utcnow=clk.now, refill=rng)
    return [o["dir"] for o in out]


def test_refill_deferral_waits_for_the_operator_clear(tmp_path):
    ro = roots(tmp_path)
    t = datetime(2026, 6, 10, 16, 10, tzinfo=UTC)  # after the retry slot: no snapshot or daily room kept
    rng = (R_DAY - 3 * DAY, R_DAY - DAY)
    b = rec.RequestBudget(ro, utcnow=lambda: t)
    with pytest.raises(rec.RecorderError, match="split its range"):  # too large for any day: refused, no record
        b.admit("other", rec.MAX_REFILL + 1, refill=rng)
    assert rec.refill_deferrals(ro) == []
    _fill(ro, t - timedelta(hours=1), rec.DAY_BUDGET - 2)
    with pytest.raises(rec.BudgetDeferred):
        b.admit("other", 4, refill=rng)
    later = rec.RequestBudget(ro, utcnow=lambda: t + timedelta(hours=2))
    with pytest.raises(rec.BudgetDeferred, match="already deferred"):  # not again that UTC day (R3 MAJOR 3)
        later.admit("other", 1, refill=rng)
    later.admit("daily", 1)  # other work is not held
    waiting = rec.uncleared_refill_deferrals(ro)
    assert len(waiting) == 2 and all(w["refill"] == [rec.utc_iso(rng[0]), rec.utc_iso(rng[1])] for w in waiting)
    pulls = _refill_pull(ro, datetime(2026, 6, 11, 5, 30, tzinfo=UTC), rng)  # the operator collects again
    first, second = (w["file"] for w in waiting)
    with pytest.raises(rec.RecorderError, match="needs a note"):
        rec.clear_refill_deferral(ro, first, pulls=pulls, note=" ", now=t + DAY)
    with pytest.raises(rec.RecorderError, match="no refill deferral"):
        rec.clear_refill_deferral(ro, "deferred_x.json", pulls=pulls, note="x", now=t + DAY)
    with pytest.raises(rec.RecorderError, match="not a complete pull"):
        rec.clear_refill_deferral(ro, first, pulls=["day_KRW-BTC_20260611T000000Z"], note="x", now=t + DAY)
    rec.clear_refill_deferral(ro, first, pulls=pulls, note="collected again 2026-06-11", now=t + DAY)
    with pytest.raises(rec.RecorderError, match="already cleared"):
        rec.clear_refill_deferral(ro, first, pulls=pulls, note="again", now=t + DAY)
    assert [w["file"] for w in rec.uncleared_refill_deferrals(ro)] == [second]
    rec.clear_refill_deferral(ro, second, pulls=[], note="the same range, answered by the first clear", now=t + DAY)
    assert rec.uncleared_refill_deferrals(ro) == []


def test_an_uncleared_refill_deferral_keeps_the_final_check_waiting(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    cal = lf.Calendar(R_DAY)
    now = cal.j0 + rec.FINAL_AFTER + DAY
    rng = (cal.j0, cal.j0 + DAY)
    _fill(ro, now - timedelta(minutes=5), rec.DAY_BUDGET)
    with pytest.raises(rec.BudgetDeferred):
        rec.RequestBudget(ro, utcnow=lambda: now).admit("other", 4, refill=rng)
    with pytest.raises(rec.RecorderError, match="not cleared"):  # 9.1: the check stays pending
        rec.write_quality(ro, "final", now=now, cal=cal)
    assert not (ro.study / "quality" / "final").exists()
    (w,) = rec.uncleared_refill_deferrals(ro)
    rec.clear_refill_deferral(ro, w["file"], pulls=[], note="not needed", now=now)
    with pytest.raises(rec.RecorderError) as exc:
        rec.write_quality(ro, "final", now=now, cal=cal)
    assert "not cleared" not in str(exc.value)  # it now fails only on what a final check needs


def test_day_plan_fits_the_budget(tmp_path):
    doc = rec.day_plan(roots(tmp_path), datetime(2026, 6, 10, 0, 10, tzinfo=UTC))
    assert doc["planned_max"] == rec.SNAPSHOT_RESERVE + rec.daily_reserve() <= rec.DAY_BUDGET
    assert doc["kept_for_higher_by_other"] == rec.SNAPSHOT_RESERVE + rec.daily_reserve()
    assert {"01:40", "11:00", "02:20"}.isdisjoint(rec.HASH_BACKUP_TIMES)


# --- 9.2 slots, 9.3 windows -----------------------------------------------------------------------------------

def test_daily_slot(tmp_path):
    ro = roots(tmp_path)
    d = R_DAY
    assert rec.daily_slot(ro, d + timedelta(hours=2, minutes=20)) == "regular"
    assert rec.daily_slot(ro, d + timedelta(hours=3, minutes=19)) == "regular"
    assert rec.daily_slot(ro, d + timedelta(hours=14, minutes=20)) == "retry"
    for bad in (timedelta(hours=1, minutes=10), timedelta(hours=3, minutes=20), timedelta(hours=15, minutes=20)):
        with pytest.raises(rec.RecorderError):
            rec.daily_slot(ro, d + bad)
    hashes = ro.study / "hashes" / "2026-06-10"
    hashes.mkdir(parents=True)
    (hashes / "daily_hashes_x.json").write_text("{}")
    with pytest.raises(rec.RecorderError, match="retry slot"):
        rec.daily_slot(ro, d + timedelta(hours=14, minutes=30))


def test_readiness_plan_and_weekly_mondays():
    plan = rec.collect_plan(R_DAY + timedelta(hours=1), readiness=R_DAY)
    assert [(p["start"], p["end"]) for p in plan] == [(R_DAY - 32 * DAY, R_DAY)] * 2
    assert [rec.pages_needed(p) for p in plan] == [2, 5]
    with pytest.raises(rec.RecorderError):
        rec.collect_plan(R_DAY + timedelta(minutes=4), readiness=R_DAY)
    cal = lf.Calendar(R_DAY)  # D_0 = R = Wednesday 2026-06-10: the first weekly Monday is 06-22 (12 days)
    ms = rec.weekly_mondays(cal, datetime(2026, 6, 29, 3, 30, tzinfo=UTC))
    assert ms == [datetime(2026, 6, 22, tzinfo=UTC), datetime(2026, 6, 29, tzinfo=UTC)]
    assert rec.weekly_mondays(cal, datetime(2026, 6, 29, 3, 29, tzinfo=UTC)) == ms[:1]


# --- daily runs, DDC records and recovery ---------------------------------------------------------------------

def daily(ro, date, *, at=timedelta(hours=2, minutes=20), answers=None, enforce=True):
    clk = Clock(date + at, tick=timedelta(milliseconds=1))  # time moves on between steps

    def make(kind, deadline):
        inner = CandleSession(clk, answers) if answers is not None else rec.fixture_candle_session(clk.t)
        return candle_client(ro, kind, clk, inner=inner, deadline=deadline)
    return rec.daily_run(ro, make, now=clk.t, code_commit=COMMIT, clean=False, max_pages=2, utcnow=clk.now,
                         enforce_slot=enforce)


def _run_doc(written):
    return json.loads(next(p for p in written if p.name.startswith("run_")).read_text(encoding="utf-8"))


def _end_doc(written):
    return json.loads([p for p in written if p.name.startswith("end_state_")][-1].read_text(encoding="utf-8"))


def test_daily_run_records_the_ddc_cells(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    cal = lf.Calendar(R_DAY)
    out = daily(ro, cal.j0)
    assert out["slot"] == "regular" and out["collect_error"] is None and len(out["collect"]) == 2
    run = _run_doc(out["written"])
    assert set(run["cells"]) == {f"{s}/{e}" for s in ddc.STRATEGIES for e in lf.SCENARIOS_DAILY}
    assert run["decisions"] == list(rec.DECISIONS) and any(d.startswith("X1 ") for d in run["decisions"])
    cell = run["cells"]["DDC/E0"]
    assert cell["strategy_state"]["before"] == ddc.INITIAL
    assert rec.candidate_problems(cell, "DDC", trial=False) == []
    assert run["g1"] == {"DDC": {"recorded": True, "problems": []}}
    end = _end_doc(out["written"])
    assert end["cells"]["DDC/E0"]["ddc"]["state"] in (ddc.INITIAL, ddc.ACTIVE_RISK)
    manifest = next(p for p in out["written"] if p.name.startswith("daily_hashes_"))
    listed = {f["path"] for f in json.loads(manifest.read_text(encoding="utf-8"))["files"]}
    assert any("/lt_fwd_02_requests-fixture/" in p for p in listed)  # the budget journal is evidence too
    out2 = daily(ro, cal.j0 + DAY)
    cell2 = _run_doc(out2["written"])["cells"]["DDC/E0"]
    assert cell2["decision"]["result"] == lf.TARGET and cell2["decision"]["rule"] in ddc.RULES
    assert rec.candidate_problems(cell2, "DDC") == []


def test_candidate_problems_needs_the_ddc_strategy_state(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    out = daily(ro, lf.Calendar(R_DAY).j0)
    cell = _run_doc(out["written"])["cells"]["DDC/E0"]
    assert "strategy_state" in rec.candidate_problems({k: v for k, v in cell.items() if k != "strategy_state"}, "DDC")
    bad = json.loads(json.dumps(cell))
    bad["strategy_state"]["after"] = "SOMETHING"
    assert "strategy_state" in rec.candidate_problems(bad, "DDC")
    sig = json.loads(json.dumps(cell))
    sig["decision"] |= {"result": lf.TARGET, "target": "0.4", "current_weight": "0", "decision_price": "1",
                        "rule": ddc.INITIAL_ENTRY, "signal": {"equity": "1"}}
    assert "decision TARGET fields" in rec.candidate_problems(sig, "DDC")


def test_regular_slot_failure_leaves_no_records_and_the_retry_records(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    j0 = lf.Calendar(R_DAY).j0
    daily(ro, j0)
    d1 = j0 + DAY
    out = daily(ro, d1, answers=[(429, "2")])
    assert "429" in out["collect_error"] and out["written"] == []
    assert not (ro.study / "hashes" / "2026-06-12").exists()  # the regular slot published nothing
    retry = daily(ro, d1, at=timedelta(hours=14, minutes=20), answers=[(429, "2")])
    assert retry["slot"] == "retry" and "429" in retry["collect_error"]
    run = _run_doc(retry["written"])  # no later slot that day: recorded with the data there is
    assert run["cells"]["DDC/E0"]["decision"]["result"] == lf.INPUT_MISSING
    with pytest.raises(rec.RecorderError, match="retry slot"):
        daily(ro, d1, at=timedelta(hours=14, minutes=40))


def test_sec0_on_the_last_page_fails_the_regular_run(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    j0 = lf.Calendar(R_DAY).j0
    start = j0 + timedelta(hours=2, minutes=20)

    class LastSecZero(requests.Session):
        def __init__(self, last=None):
            super().__init__()
            self.inner, self.n, self.last = rec.fixture_candle_session(start), 0, last

        def request(self, method, url, *a, **kw):  # type: ignore[override]
            r = self.inner.request(method, url, *a, **kw)
            self.n += 1
            if self.n == self.last:  # a good last page that still says sec=0
                r.headers["Remaining-Req"] = "group=candles; min=1800; sec=0"
            return r
    count, cro, cclk = LastSecZero(), roots(tmp_path / "count"), Clock(start, tick=timedelta(milliseconds=1))
    rec.collect(candle_client(cro, "daily", cclk, inner=count), cro, now=start, max_pages=2, utcnow=cclk.now)
    clk = Clock(start, tick=timedelta(milliseconds=1))
    out = rec.daily_run(ro, lambda k, dl: candle_client(ro, k, clk, inner=LastSecZero(count.n), deadline=dl), now=clk.t,
                        code_commit=COMMIT, clean=False, max_pages=2, utcnow=clk.now)
    assert "sec=0" in out["collect_error"] and out["written"] == []  # MAJOR 1: the retry slot stays open
    assert rec.daily_slot(ro, j0 + timedelta(hours=14, minutes=20)) == "retry"


@pytest.mark.parametrize("status", [401, 403, 451])
def test_the_retry_slot_stops_on_401_403_451(tmp_path, status):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    j0 = lf.Calendar(R_DAY).j0
    with pytest.raises(rec.RecorderError, match=str(status)):  # MAJOR 7: no records on top of a stop status
        daily(ro, j0, at=timedelta(hours=14, minutes=20), answers=[(status, "5")])
    assert not (ro.study / "records").exists() or not list((ro.study / "records").rglob("run_*.json"))


def test_run_limit_stops_before_publication(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    j0 = lf.Calendar(R_DAY).j0
    clk = Clock(j0 + timedelta(hours=2, minutes=20), tick=timedelta(minutes=20))  # a slow run
    out = rec.daily_run(ro, lambda k, dl: candle_client(ro, k, clk, deadline=dl), now=clk.t, code_commit=COMMIT,
                        clean=False, max_pages=2, utcnow=clk.now)
    assert "run limit" in out["collect_error"] and out["written"] == []  # no request past start + 1 h
    daily(ro, j0, enforce=False)  # a normal run (the regular slot was used), then late records are not published
    late = j0 + DAY + timedelta(hours=3)  # the next date (INPUT_MISSING records), past its run limit
    with pytest.raises(rec.RecorderError, match="run limit"):
        rec.record(ro, now=late, code_commit=COMMIT, clean=False, utcnow=lambda: late,
                   deadline=late - timedelta(seconds=1))
    assert len(list((ro.study / "hashes").glob("**/published_*.json"))) == 1  # only the normal run's


def test_the_run_limit_holds_through_hashing_and_publication(tmp_path, monkeypatch):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    j0 = lf.Calendar(R_DAY).j0
    daily(ro, j0, enforce=False)
    hashes = ro.study / "hashes"
    before = sorted(hashes.glob("**/*.json"))
    late = j0 + DAY + timedelta(hours=3)
    (ro.study / "holds").mkdir(parents=True, exist_ok=True)
    (ro.study / "holds" / "x.json").write_text("{}", encoding="utf-8")  # an unlisted file to hash
    with pytest.raises(rec.RecorderError, match="before the hash file"):  # the hashing took past the limit
        rec.write_daily_hashes(ro, utcnow=lambda: late, deadline=late)
    with pytest.raises(rec.RecorderError, match="before the hash file"):  # Y15: inside the margin
        rec.write_daily_hashes(ro, utcnow=lambda: late, deadline=late + rec.RUN_MARGIN)
    manifest = rec.write_daily_hashes(ro, utcnow=lambda: late, deadline=late + rec.RUN_MARGIN + timedelta(seconds=1))
    with pytest.raises(rec.RecorderError, match="before the commit marker"):  # review 4 MAJOR 3
        rec.commit_run(ro, manifest, [], utcnow=lambda: late + timedelta(seconds=1), deadline=late)
    clock = [late - timedelta(seconds=1)]
    real_sha = rec.sha256_file

    def slow_sha(f):  # reading the hash file stalls past the limit (review 5 MAJOR 3)
        clock[0] = late + timedelta(seconds=5)
        return real_sha(f)
    monkeypatch.setattr(rec, "sha256_file", slow_sha)
    with pytest.raises(rec.RecorderError, match="before the commit marker"):
        rec.commit_run(ro, manifest, [], utcnow=lambda: clock[0], deadline=late + rec.RUN_MARGIN)
    monkeypatch.setattr(rec, "sha256_file", real_sha)
    reads = iter([late - timedelta(seconds=1), late + timedelta(seconds=5)])  # the mirror copy stalls
    journal = tmp_path / "journal"
    token = rec._JOURNAL.set((ro.study, journal))
    try:
        with pytest.raises(rec.RecorderError, match="before the commit marker"):  # review 6 MAJOR 4
            rec.commit_run(ro, manifest, [], utcnow=lambda: next(reads), deadline=late + rec.RUN_MARGIN)
    finally:
        rec._JOURNAL.reset(token)
    assert not list(journal.glob("**/published_*.json"))  # its journal copy is taken back: no restore evidence
    assert not [f for f in sorted(hashes.glob("**/published_*.json")) if f not in before]
    seen = []
    real = rec.commit_run
    monkeypatch.setattr(rec, "commit_run", lambda *a, **k: (seen.append(k.get("deadline")), real(*a, **k))[1])
    clk = Clock(late + timedelta(minutes=1), tick=timedelta(milliseconds=1))
    rec.record(ro, now=clk.t, code_commit=COMMIT, clean=False, utcnow=clk.now, deadline=late + rec.RUN_LIMIT)
    assert seen == [late + rec.RUN_LIMIT]  # record passes its deadline to the publication steps


def test_ddc_state_after_recovery_equals_the_uninterrupted_run(tmp_path):
    cal = lf.Calendar(R_DAY)
    ends = {}
    for name, dates in (("all", [0, 1, 2, 3, 4]), ("gap", [0, 1, 4])):
        ro = roots(tmp_path / name)
        rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
        for k in dates:
            out = daily(ro, cal.j0 + k * DAY)
        ends[name] = _end_doc(out["written"])["cells"]
    for key in ends["all"]:
        a, b = ends["all"][key], ends["gap"][key]
        assert a.get("ddc") == b.get("ddc"), key  # 4.8: the DDC state is restored and continued
        assert (a["cash"], a["quantity"], a["pending"]) == (b["cash"], b["quantity"], b["pending"]), key
    assert ends["gap"]["DDC/E0"]["g1"]["missing_dates"] == ["2026-06-13", "2026-06-14"]  # recovered (G1)


def test_cli_registers_the_lt_fwd2_commands(tmp_path, capsys):
    parser = build_parser()
    for argv in (["lt-fwd2-daily", "--mode", "trial", "--dry-run"], ["lt-fwd2-snapshot", "--dry-run"],
                 ["lt-fwd2-collect", "--readiness", "2026-06-10", "--dry-run"], ["lt-fwd2-plan"],
                 ["lt-fwd2-status", "--mode", "study"], ["lt-fwd2-hold", "--mode", "study", "--candidate", "DDC",
                                                         "--reason", "x", "--interpretations", "f.json"]):
        assert parser.parse_args(argv).func is not None
    with pytest.raises(SystemExit):
        parser.parse_args(["lt-fwd2-hold", "--mode", "study", "--candidate", "A", "--reason", "x",
                           "--interpretations", "f.json"])
    args = parser.parse_args(["lt-fwd2-snapshot", "--dry-run", "--source", "fixture", "--raw-root",
                              str(tmp_path / "raw"), "--processed-root", str(tmp_path / "p")])
    assert args.func(args, None) == 0
    assert "00:59:10, 00:59:30, 00:59:50" in capsys.readouterr().out
    assert not (tmp_path / "raw").exists()  # a dry run writes nothing


def test_status_says_when_the_next_record_date_is_due(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    j0 = lf.Calendar(R_DAY).j0
    before = rec.status_report(ro, now=j0 + timedelta(hours=2, minutes=36))  # the run is done, its limit is not
    assert before["expected_record_date"] == R_DAY.strftime("%Y-%m-%d")  # the threshold itself is unchanged
    assert before["next_record_due_utc"] == rec.utc_iso(j0 + timedelta(hours=3, minutes=20))
    assert not [a for a in before["alerts"] if a["kind"] == "RECORD_MISSING"]
    after = rec.status_report(ro, now=j0 + timedelta(hours=3, minutes=21))
    assert after["expected_record_date"] == j0.strftime("%Y-%m-%d")
    assert after["next_record_due_utc"] == rec.utc_iso(j0 + DAY + timedelta(hours=3, minutes=20))
    assert [a for a in after["alerts"] if a["kind"] == "RECORD_MISSING"]  # same alert rule as before
    at = rec.status_report(ro, now=j0 + timedelta(hours=3, minutes=20))  # due from 03:20 exactly
    assert at["expected_record_date"] == j0.strftime("%Y-%m-%d")
    r_day = rec.status_report(ro, now=R_DAY + timedelta(hours=2, minutes=36))  # R day: the next date is J0, not R
    assert r_day["expected_record_date"] == (R_DAY - DAY).strftime("%Y-%m-%d")
    assert r_day["next_record_due_utc"] == rec.utc_iso(j0 + timedelta(hours=3, minutes=20))
    last = lf.Calendar(R_DAY).final + DAY
    near = rec.status_report(ro, now=last + timedelta(hours=3, minutes=19))
    assert near["next_record_due_utc"] == rec.utc_iso(last + timedelta(hours=3, minutes=20))
    end = rec.status_report(ro, now=last + timedelta(hours=3, minutes=20))
    assert end["expected_record_date"] == last.strftime("%Y-%m-%d")
    assert end["next_record_due_utc"] is None  # nothing after the last record date
    assert rec.status_report(ro, now=last + 3 * DAY)["next_record_due_utc"] is None


def test_status_line_reads_records_due_through(tmp_path, capsys, monkeypatch):
    rep = {"label": "NOT_EVIDENCE", "mode": "fixture", "now_utc": "2026-12-30T02:36:24Z",
           "expected_record_date": "2026-12-29", "next_record_due_utc": "2026-12-30T03:20:00Z",
           "candidates": {}, "weekly_quality": [], "alerts": []}
    monkeypatch.setattr(rec, "status_report", lambda ro, now, hash_mirror=None: rep)
    args = build_parser().parse_args(["lt-fwd2-status", "--mode", "fixture", "--raw-root", str(tmp_path / "raw"),
                                      "--processed-root", str(tmp_path / "p")])
    assert args.func(args, None) == 0
    out = capsys.readouterr().out
    assert "records due through 2026-12-29; 2026-12-30 is due after 2026-12-30T03:20:00Z (KST 2026-12-30 12:20)" \
        in out
    assert "expected record date" not in out


def test_the_lt_fwd_01_recorder_is_not_imported_for_state():
    src = Path(rec.__file__).read_text(encoding="utf-8")
    assert "import lt_fwd_recorder" not in src and "lt_fwd_01" not in src
    assert "MONEYLAB_LT_FWD_HASH_MIRROR" not in src.replace("MONEYLAB_LT_FWD2_HASH_MIRROR", "")


# --- reports (the adapted DDC evaluation calls) -----------------------------------------------------------------

DECL = {"peeked_before_j0": False, "user_stopped_after_quality_alert": False, "ambiguities": []}


def test_interim_report_runs_on_the_ddc_evaluation(tmp_path, monkeypatch):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    cal = lf.Calendar(R_DAY)
    daily(ro, cal.j0)
    fake = ddc.initial_state(ddc.CANDIDATE, "E0")
    monkeypatch.setattr(rec, "_require_records_through", lambda *a: {c: ("x", fake) for c in rec.CANDIDATES})
    path, doc = rec.write_interim_report(ro, 90, now=cal.j0 + 90 * DAY + timedelta(hours=2), code_commit=COMMIT,
                                         clean=False)
    assert set(doc["cells"]) == {"DDC", "B2", "B3", "B5-D"} and "ddc" in doc and path.is_file()
    assert set(doc["operational_review"]["g3_provisional"]) == {"DDC"}


def test_final_report_grades_ddc_with_the_ddc_order_table(tmp_path, monkeypatch):
    ro, mirror = roots(tmp_path), tmp_path / "mirror"
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    cal = lf.Calendar(R_DAY)
    daily(ro, cal.j0)
    end = cal.j0 + lf.PERIOD_DAYS * DAY
    clk = Clock(end + timedelta(hours=2, minutes=20), tick=timedelta(milliseconds=1))  # the quality-only collection
    rec.collect(candle_client(ro, "daily", clk), ro, now=clk.t, max_pages=2, utcnow=clk.now, hash_mirror=mirror)
    _, q = rec.write_quality(ro, "final", now=end + timedelta(hours=4), cal=cal, hash_mirror=mirror)
    assert q["window"] == [lf.utc_iso(cal.d0), lf.utc_iso(end)]  # 9.3: [D_0, J0 + 365 d)
    fake = ddc.initial_state(ddc.CANDIDATE, "E0")
    monkeypatch.setattr(rec, "_require_records_through", lambda *a: {c: ("x", fake) for c in rec.CANDIDATES})
    _, doc = rec.write_final_report(ro, now=end + timedelta(hours=5), code_commit=COMMIT, clean=False,
                                    declaration=DECL, hash_mirror=mirror)
    g = doc["grades"]["DDC"]
    assert set(doc["grades"]) == {"DDC"} and "promotion_order" not in doc
    assert g["grade"] == "NOT_EVALUABLE" and g["grading_row"] == 2  # final quality INVALID (sparse synthetic data)
    assert "ddc" in g and "b5_d" in g and len(doc["cells"]) == 96


# --- review 2 and 3 -------------------------------------------------------------------------------------------

def test_an_outstanding_refill_after_the_final_collection_time_is_accounted(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    cal = lf.Calendar(R_DAY)
    mirror = tmp_path / "mirror"
    now = cal.j0 + rec.FINAL_AFTER + timedelta(hours=1)
    clk = Clock(now, tick=timedelta(milliseconds=1))
    rng = (cal.j0 + 10 * DAY, cal.j0 + 12 * DAY)
    _fill(ro, now - DAY - timedelta(minutes=5), rec.DAY_BUDGET)
    with pytest.raises(rec.BudgetDeferred):  # deferred the day before the final-collection time
        rec.RequestBudget(ro, utcnow=lambda: now - DAY).admit("other", 4, refill=rng)
    out = rec.collect(candle_client(ro, "other", clk), ro, now=now, max_pages=5, utcnow=clk.now, refill=rng,
                      hash_mirror=mirror)
    assert rec.refill_pulls_after(ro, cal.j0 + rec.FINAL_AFTER)  # a refill pull after the threshold ...
    assert rec.final_collection_state(ro, cal) is None  # ... explained by the run's own record (R12 MAJOR 2)
    assert rec.uncleared_refill_deferrals(ro)  # the deferral itself still waits for the operator's clear
    (w,) = rec.uncleared_refill_deferrals(ro)
    rec.clear_refill_deferral(ro, w["file"], pulls=[o["dir"] for o in out], note="outstanding refill", now=clk.t)
    assert rec.unaccounted_final_refills(ro, cal) == []  # the operator's clear accounts for it (R2 MAJOR 3)
    assert rec.final_collection_state(ro, cal) is None


def test_a_deferred_refill_collected_in_pieces_after_the_final_collection_time(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    cal = lf.Calendar(R_DAY)
    mirror = tmp_path / "mirror"
    now = cal.j0 + rec.FINAL_AFTER + timedelta(hours=1)
    clk = Clock(now, tick=timedelta(milliseconds=1))
    a, b, c = cal.j0 + 10 * DAY, cal.j0 + 11 * DAY, cal.j0 + 12 * DAY
    _fill(ro, now - DAY - timedelta(minutes=5), rec.DAY_BUDGET)
    with pytest.raises(rec.BudgetDeferred):
        rec.RequestBudget(ro, utcnow=lambda: now - DAY).admit("other", 4, refill=(a, c))
    (w,) = rec.uncleared_refill_deferrals(ro)
    first = [o["dir"] for o in rec.collect(candle_client(ro, "other", clk), ro, now=clk.t, max_pages=5,
                                           utcnow=clk.now, refill=(a, b), hash_mirror=mirror)]
    assert rec.final_collection_state(ro, cal) is None  # the run's own outstanding record (R12 MAJOR 2)
    with pytest.raises(rec.RecorderError, match="at least one pull"):
        rec.clear_refill_deferral(ro, w["file"], pulls=[], note="piece", now=clk.t, partial=True)
    rec.clear_refill_deferral(ro, w["file"], pulls=first, note="piece 1 of 2", now=clk.t, partial=True)
    assert rec.final_collection_state(ro, cal) is None  # the progress record accounts for piece 1 (R4 MAJOR 1)
    assert len(rec.uncleared_refill_deferrals(ro)) == 1  # ... and the deferral still waits
    later = clk.t + timedelta(minutes=10)
    clk2 = Clock(later, tick=timedelta(milliseconds=1))
    second = [o["dir"] for o in rec.collect(candle_client(ro, "other", clk2), ro, now=later, max_pages=5,
                                            utcnow=clk2.now, refill=(b, c), hash_mirror=mirror)]
    failed = f"hour_KRW-BTC_{(later + timedelta(minutes=5)).strftime('%Y%m%dT%H%M%S')}000000Z"
    (ro.candles / failed).mkdir()  # a piece that failed (transport error): not evidence, but explained
    (ro.candles / failed / "pull.json").write_text(json.dumps(
        {"status": "failed", "finished_utc": rec.utc_iso(later), "origin": rec.REFILL_ORIGIN}), encoding="utf-8")
    assert rec.final_collection_state(ro, cal) == rec.FINAL_REFILL_UNRESOLVED
    with pytest.raises(rec.RecorderError, match="not a complete pull"):
        rec.clear_refill_deferral(ro, w["file"], pulls=[failed], note="x", now=clk2.t, partial=True)
    with pytest.raises(rec.RecorderError, match="not a failed attempt"):
        rec.clear_refill_deferral(ro, w["file"], pulls=[], failed_pulls=second, note="x", now=clk2.t, partial=True)
    rec.clear_refill_deferral(ro, w["file"], pulls=[], failed_pulls=[failed], note="piece 2 failed", now=clk2.t,
                              partial=True)
    assert failed not in rec.unaccounted_final_refills(ro, cal)  # review 5 MAJOR 2: explained, not evidence
    (ro.candles / failed / "pull.json").write_text(json.dumps(
        {"status": "complete", "finished_utc": rec.utc_iso(later), "origin": rec.REFILL_ORIGIN}), encoding="utf-8")
    assert failed in rec.unaccounted_final_refills(ro, cal)  # review 6 MAJOR 3: rechecked, complete is not failed
    (ro.candles / failed / "pull.json").write_text(json.dumps(
        {"status": "failed", "finished_utc": rec.utc_iso(later), "origin": rec.REFILL_ORIGIN}), encoding="utf-8")
    absent = f"day_KRW-BTC_{(later + timedelta(minutes=6)).strftime('%Y%m%dT%H%M%S')}000000Z"
    (ro.candles / absent).mkdir()  # creation interrupted before pull.json
    unreadable = f"day_KRW-BTC_{(later + timedelta(minutes=7)).strftime('%Y%m%dT%H%M%S')}000000Z"
    (ro.candles / unreadable / "pull.json").mkdir(parents=True)  # pull.json that cannot be read as a file
    with pytest.raises(rec.RecorderError, match="not a failed attempt"):
        rec.clear_refill_deferral(ro, w["file"], pulls=[], failed_pulls=[unreadable], note="x", now=clk2.t,
                                  partial=True)
    rec.clear_refill_deferral(ro, w["file"], pulls=[], failed_pulls=[absent], note="interrupted", now=clk2.t + timedelta(seconds=1),
                              partial=True)
    assert absent not in rec.unaccounted_final_refills(ro, cal)
    assert unreadable in rec.unaccounted_final_refills(ro, cal)  # still unexplained: the user reconciles
    rec.clear_refill_deferral(ro, w["file"], pulls=second, note="piece 2 of 2", now=clk2.t)
    assert rec.unaccounted_final_refills(ro, cal) == [unreadable] and rec.uncleared_refill_deferrals(ro) == []
    with pytest.raises(rec.RecorderError, match="already cleared"):
        rec.clear_refill_deferral(ro, w["file"], pulls=second, note="more", now=clk2.t, partial=True)


def test_the_regular_slot_runs_once(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit=COMMIT)
    j0 = lf.Calendar(R_DAY).j0
    out = daily(ro, j0, answers=[(429, "2")])
    assert "429" in out["collect_error"]
    with pytest.raises(rec.RecorderError, match="already ran"):  # MAJOR 6: not again at 02:21
        daily(ro, j0, at=timedelta(hours=2, minutes=21))
    assert daily(ro, j0, at=timedelta(hours=14, minutes=20))["slot"] == "retry"


def test_standalone_record_runs_only_after_the_daily_slots():
    d = R_DAY
    for bad in (timedelta(hours=1, minutes=10), timedelta(hours=2, minutes=30), timedelta(hours=10),
                timedelta(hours=15, minutes=19), timedelta(hours=23, minutes=50)):
        with pytest.raises(rec.RecorderError, match="15:20 and 23:50"):  # MAJOR 5
            rec.check_standalone_record_time(d + bad)
    rec.check_standalone_record_time(d + timedelta(hours=15, minutes=20))
    rec.check_standalone_record_time(d + timedelta(hours=23, minutes=49))


def test_a_restarted_snapshot_after_a_valid_one_sends_nothing(tmp_path):
    out, session = snap(tmp_path, datetime(2026, 6, 10, 0, 59, 5, tzinfo=UTC))
    assert out[0]["valid"] and len(session.calls) == 1
    again, session2 = snap(tmp_path, datetime(2026, 6, 10, 0, 59, 15, tzinfo=UTC))
    assert again == [] and session2.calls == []  # MINOR 1


def test_a_snapshot_rerun_after_a_valid_one_exits_0(tmp_path, capsys):
    parser = build_parser()
    argv = ["lt-fwd2-snapshot", "--source", "fixture", "--raw-root", str(tmp_path / "raw"), "--processed-root",
            str(tmp_path / "p")]
    for _ in range(2):
        args = parser.parse_args(argv)
        assert args.func(args, None) == 0  # R3 MINOR 1: the rerun sends nothing and is not a failure
    assert "already has a valid snapshot" in capsys.readouterr().out
