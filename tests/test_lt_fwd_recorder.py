"""LT-FWD-01 recorder (providers/upbit/lt_fwd_recorder.py): offline, synthetic candles and order book."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import requests
from requests.structures import CaseInsensitiveDict

from moneylab.backtest import lt_fwd as lf
from moneylab.core.http import HttpClient
from moneylab.providers.upbit import lt_fwd_recorder as rec
from moneylab.providers.upbit.candle_fixture import CandleFixture
from moneylab.providers.upbit.candles import UpbitCandleClient
from moneylab.providers.upbit.endpoints import REST_BASE_URL
from moneylab.storage.atomic import sha256_file

DAY = timedelta(days=1)
R_DAY = datetime(2026, 6, 10, tzinfo=UTC)
SPEC = {"day": {"first_start": "2025-01-01T00:00:00Z", "open": "50000000", "step": "20000"},
        "hour": {"first_start": "2025-01-01T00:00:00Z", "open": "50000000", "step": "800"}}


def candle_client(now):
    rows = {iv: CandleFixture._rows("KRW-BTC", iv, spec, now) for iv, spec in SPEC.items()}
    fx = CandleFixture(Path("synthetic"), "KRW-BTC", now, False, rows)
    return UpbitCandleClient(HttpClient(REST_BASE_URL, session=fx.session()), sleep=lambda s: None,
                             utcnow=lambda: now)


class BookSession(requests.Session):
    def __init__(self, server_ms, body=None):
        super().__init__()
        self.body = body if body is not None else (
            '[{"market":"KRW-BTC","timestamp":%d,"total_ask_size":1.5,"total_bid_size":2.5,'
            '"orderbook_units":[{"ask_price":90010000.0,"bid_price":90000000.0,"ask_size":0.1,"bid_size":0.2}]}]'
            % server_ms).encode()

    def request(self, method, url, params=None, **kw):  # type: ignore[override]
        r = requests.Response()
        r.status_code, r._content, r.url = 200, self.body, url
        r.headers = CaseInsensitiveDict({"Date": "Wed, 10 Jun 2026 00:59:03 GMT"})
        return r


def roots(tmp_path):
    return rec.Roots(tmp_path / "raw", tmp_path / "processed", "fixture")


def day_run(ro, date, *, lookback=False, at=timedelta(hours=1, minutes=10), published=None):
    """collect at date 01:06, record at `at` (01:10); the hash file is made at `published` (default: then)."""
    t_collect = date + timedelta(hours=1, minutes=6)
    rec.collect(candle_client(t_collect), ro, now=t_collect, lookback=lookback, max_pages=60,
                utcnow=lambda: t_collect)
    t = date + at
    return rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: published or t)


def test_parse_orderbook_and_window():
    t = datetime(2026, 6, 10, 0, 59, 3, tzinfo=UTC)
    p = rec.parse_orderbook(BookSession(int(t.timestamp() * 1000)).body)
    assert p == {"best_bid": "90000000.0", "best_ask": "90010000.0", "server_ms": int(t.timestamp() * 1000)}
    assert rec.snapshot_valid(p["server_ms"], t)
    assert not rec.snapshot_valid(int((t + timedelta(minutes=1)).timestamp() * 1000), t)
    assert not rec.snapshot_valid(p["server_ms"], t + DAY)  # a stale (yesterday's) 00:59 is not today's
    with pytest.raises(rec.RecorderError):
        rec.parse_orderbook(b'[{"market":"KRW-BTC"}]')


def test_snapshot_writes_body_and_meta_and_never_overwrites(tmp_path):
    ro = roots(tmp_path)
    t = datetime(2026, 6, 10, 0, 59, 3, tzinfo=UTC)
    client = HttpClient(REST_BASE_URL, session=BookSession(int(t.timestamp() * 1000)))
    path, meta = rec.take_snapshot(client, ro, utcnow=lambda: t)
    assert meta["valid"] and meta["parsed"]["best_bid"] == "90000000.0"
    body = path.with_suffix(".body")
    assert sha256_file(body) == meta["body_sha256"]
    with pytest.raises(FileExistsError):
        rec.take_snapshot(client, ro, utcnow=lambda: t)


def test_snapshot_window_refuses_outside_the_minute(tmp_path):
    t = datetime(2026, 6, 10, 1, 30, tzinfo=UTC)
    with pytest.raises(rec.RecorderError):
        rec.snapshot_window(HttpClient(REST_BASE_URL, session=BookSession(0)), roots(tmp_path), utcnow=lambda: t,
                            sleep=lambda s: None)


def test_snapshot_window_stops_at_the_first_valid(tmp_path):
    clock = [datetime(2026, 6, 10, 0, 58, 50, tzinfo=UTC)]

    def sleep(s):
        clock[0] += timedelta(seconds=s)
    t_ms = int(datetime(2026, 6, 10, 0, 59, 2, tzinfo=UTC).timestamp() * 1000)
    out = rec.snapshot_window(HttpClient(REST_BASE_URL, session=BookSession(t_ms)), roots(tmp_path),
                              utcnow=lambda: clock[0], sleep=sleep)
    assert len(out) == 1 and out[0]["valid"]


def test_collect_refuses_blocked_windows(tmp_path):
    for t in (datetime(2026, 6, 10, 0, 3, tzinfo=UTC), datetime(2026, 6, 10, 5, 2, tzinfo=UTC)):
        with pytest.raises(rec.RecorderError):
            rec.collect(candle_client(t), roots(tmp_path), now=t, lookback=False, max_pages=5, utcnow=lambda: t)


def test_record_days_hashes_and_recovery(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    with pytest.raises(FileExistsError):
        rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    written = day_run(ro, cal.j0, lookback=True)  # record date J0: signal day D_0
    run = json.loads(written[0].read_text(encoding="utf-8"))
    assert run["signal_day"] == lf.utc_iso(cal.d0) and not run["recovered"]
    assert set(run["start_states"].values()) == {None}  # every cell starts from its initial state
    assert set(run["cells"]) == {f"{s}/{e}" for s in lf.STRATEGIES for e in lf.SCENARIOS_DAILY}
    a = run["cells"]["A/E0"]
    assert {"decision", "e0_fill", "measure", "status"} <= set(a)
    # the synthetic day and hour lines do not aggregate to each other: the first-decision check fails on Q7, so
    # both candidates record INPUT_MISSING on D_0 (the baselines decide as usual)
    assert run["first_decision_check"]["q7"] == "MISMATCH" and not run["first_decision_check"]["passed"]
    assert a["decision"]["result"] == lf.INPUT_MISSING and "q7_mismatch" in a["decision"]["reason"]
    assert run["cells"]["B2/E0"]["decision"]["result"] == lf.TARGET
    assert run["g1"]["A"] == {"recorded": True, "problems": []}
    assert run["orderbook_snapshot"] == {"status": "NONE"}
    assert {p["interval"] for p in run["inputs"]} == {"day", "hour"}
    hashes = json.loads(written[-2].read_text(encoding="utf-8"))
    listed = {f["path"]: f["sha256"] for f in hashes["files"]}
    assert any(p.startswith("processed/lt_fwd_01-fixture/records/") for p in listed)
    assert any(p.startswith("raw/upbit/lt_fwd_01_candles-fixture/") for p in listed)
    for rel, sha in listed.items():
        base = tmp_path / ("raw" if rel.startswith("raw/") else "processed")
        assert sha256_file(base / rel.split("/", 1)[1]) == sha
    # J0 + 1 runs normally; J0 + 2 is skipped; J0 + 3 recovers J0 + 2 first
    day_run(ro, cal.j0 + DAY)
    written = day_run(ro, cal.j0 + 3 * DAY)
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in written if p.name.startswith("run_")]
    assert [(r["record_date"], r["recovered"]) for r in runs] == [
        (lf.utc_iso(cal.j0 + 2 * DAY), True), (lf.utc_iso(cal.j0 + 3 * DAY), False)]
    first_end = [p for p in written if p.name.startswith("end_state_")][0]
    assert {v["sha256"] for v in runs[1]["start_states"].values()} == {sha256_file(first_end)}
    assert runs[0]["g1"]["A"] == {"recorded": False, "problems": ["recovered"]}
    assert runs[0]["cells"]["A/E0"]["status"]["recovered"]["marker"] == "RECOVERED"
    end = json.loads([p for p in written if p.name.startswith("end_state_")][-1].read_text(encoding="utf-8"))
    g1 = end["cells"]["A/E0"]["g1"]
    assert g1["missing_dates"] == [(cal.j0 + 2 * DAY).strftime("%Y-%m-%d")]
    assert (g1["current_consecutive"], g1["longest_consecutive"]) == (0, 1)  # J0 + 3 itself was recorded


def test_record_refuses_before_0105_and_dirty_code_outside_fixture(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    with pytest.raises(rec.RecorderError):
        rec.record(ro, now=R_DAY + DAY + timedelta(minutes=50), code_commit="0" * 40, clean=True)
    trial = rec.Roots(tmp_path / "raw", tmp_path / "processed", "trial")
    rec.create_start(trial, R_DAY, now=R_DAY, code_commit="0" * 40)
    with pytest.raises(rec.RecorderError):
        rec.record(trial, now=R_DAY + DAY + timedelta(hours=2), code_commit="0" * 40, clean=False)


def test_daily_records_equal_the_final_ledger_on_the_same_bars(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    day_run(ro, cal.j0, lookback=True)
    for i in range(1, 5):
        day_run(ro, cal.j0 + i * DAY)
    end = {"cells": {k: v[2] for k, v in rec.cell_checkpoints(ro).items()}}
    inputs = rec.load_inputs(ro, before=cal.j0 + 6 * DAY)
    st = lf.CellState.initial("B", "E0")
    day = cal.d0
    force = "first_decision_check:q7_mismatch"  # the one daily-ledger-only input (prereg "원장의 지위")
    while day <= cal.d0 + 4 * DAY:
        st = lf.step(st, day, inputs.daily, inputs.hourly, cal, now=None,
                     force_missing=force if day == cal.d0 else None).state
        day += DAY
    assert end["cells"]["B/E0"]["cash"] == str(st.cash) and end["cells"]["B/E0"]["quantity"] == str(st.qty)


# --- review 1 regressions --------------------------------------------------------------------------------------

class CountingSession(requests.Session):
    def __init__(self, status):
        super().__init__()
        self.status, self.calls = status, 0

    def request(self, method, url, params=None, **kw):  # type: ignore[override]
        self.calls += 1
        r = requests.Response()
        r.status_code, r._content, r.url = self.status, b'{"error":"x"}', url
        r.headers = CaseInsensitiveDict({"Date": "Wed, 10 Jun 2026 00:59:03 GMT"})
        return r


@pytest.mark.parametrize("status", [401, 403, 451])
def test_snapshot_window_stops_at_once_on_401_403_451(tmp_path, status):
    clock = [datetime(2026, 6, 10, 0, 58, 50, tzinfo=UTC)]

    def sleep(s):
        clock[0] += timedelta(seconds=s)
    session = CountingSession(status)
    with pytest.raises(rec.RecorderError, match=str(status)):
        rec.snapshot_window(HttpClient(REST_BASE_URL, session=session), roots(tmp_path), utcnow=lambda: clock[0],
                            sleep=sleep)
    assert session.calls == 1
    metas = list((roots(tmp_path).orderbook / "2026-06-10").glob("*.json"))
    assert len(metas) == 1 and json.loads(metas[0].read_text(encoding="utf-8"))["status_code"] == status


def test_collect_checks_the_page_budget_before_any_request(tmp_path):
    t = datetime(2026, 6, 10, 1, 6, tzinfo=UTC)
    ro = roots(tmp_path)
    with pytest.raises(rec.RecorderError, match="max-pages"):
        rec.collect(candle_client(t), ro, now=t, lookback=True, max_pages=5, utcnow=lambda: t)
    assert not ro.candles.exists()
    with pytest.raises(rec.RecorderError, match="01:05"):  # a daily collection waits for 01:05
        rec.collect(candle_client(t), ro, now=t - timedelta(minutes=50), lookback=False, max_pages=5,
                    utcnow=lambda: t)


def test_window_guard_checks_every_request():
    clock = [datetime(2026, 6, 10, 1, 59, 59, tzinfo=UTC)]
    s = rec.WindowGuardSession(lambda: clock[0])
    clock[0] = datetime(2026, 6, 10, 2, 0, 30, tzinfo=UTC)
    with pytest.raises(rec.RecorderError, match="blocked"):
        s.request("GET", "https://invalid.example/")


def test_failed_pull_is_excluded_and_does_not_block_recording(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    failed = ro.candles / "hour_KRW-BTC_20260611T005000000000Z"
    failed.mkdir(parents=True)
    (failed / "pull.json").write_text(json.dumps({"status": "failed", "error": "page limit"}), encoding="utf-8")
    written = day_run(ro, cal.j0, lookback=True)
    run = json.loads(written[0].read_text(encoding="utf-8"))
    assert run["inputs_excluded"] == [{"dir": failed.name, "reason": "status 'failed': page limit"}]


def test_fixture_pull_in_a_real_root_is_refused(tmp_path):
    import shutil
    fx = roots(tmp_path)
    t = datetime(2026, 6, 11, 1, 6, tzinfo=UTC)
    rec.collect(candle_client(t), fx, now=t, lookback=False, max_pages=5, utcnow=lambda: t)
    trial = rec.Roots(tmp_path / "raw", tmp_path / "processed", "trial")
    for d in fx.candles.iterdir():
        shutil.copytree(d, trial.candles / d.name)
    with pytest.raises(rec.RecorderError, match="provenance"):
        rec.load_inputs(trial, before=t + DAY)


def _checkpoint_files(ro):
    return {v[0] for v in rec.cell_checkpoints(ro).values()}


def test_end_state_without_a_commit_marker_is_not_a_checkpoint(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    day_run(ro, cal.j0, lookback=True)
    written = day_run(ro, cal.j0 + DAY)
    good = [p for p in written if p.name.startswith("end_state_")][0]
    assert _checkpoint_files(ro) == {good}
    # a later run that stopped after its end state but before its commit marker; a later hash file lists the
    # stray file, but no marker names it, so it never starts a run
    stray = good.parent.parent / (cal.j0 + 2 * DAY).strftime("%Y-%m-%d") / "end_state_20990101T000000000000Z.json"
    stray.parent.mkdir(parents=True)
    stray.write_text(good.read_text(encoding="utf-8"), encoding="utf-8")
    rec.write_daily_hashes(ro, utcnow=lambda: cal.j0 + 2 * DAY + timedelta(hours=2))
    assert _checkpoint_files(ro) == {good}


def test_g1_fixes_not_evaluable_at_three_consecutive_or_eight_total():
    st = lf.CellState.initial("A", "E0")
    d = datetime(2026, 7, 1, tzinfo=UTC)
    assert rec.g1_update(st, d, False) is None and rec.g1_update(st, d + DAY, False) is None
    change = rec.g1_update(st, d + 2 * DAY, False)
    assert st.progress == lf.NOT_EVALUABLE and change["reason"] == "g1_missing_3_consecutive"
    assert rec.g1_update(st, d + 3 * DAY, False) is None and len(st.g1_missing) == 3  # not counted any more
    st = lf.CellState.initial("B", "E0")
    for i in range(8):
        rec.g1_update(st, d + 2 * i * DAY, False)
        rec.g1_update(st, d + (2 * i + 1) * DAY, True)
    assert st.progress == lf.NOT_EVALUABLE and st.not_evaluable["reason"] == "g1_missing_over_7"
    st = lf.CellState.initial("A", "E0")
    st.risk = lf.RISK_STOP_PENDING
    for i in range(3):
        rec.g1_update(st, d + i * DAY, False)
    assert st.progress == lf.ACTIVE and st.deferred == "g1_missing_3_consecutive"


def test_candidate_problems_finds_empty_items():
    good = {"decision": {"result": lf.NOT_DECISION_DAY, "existing": lf.NONE, "new": lf.NO_ORDER,
                         "decision_day": "d", "information_limit": "t",
                         "input_bars": {"count": 1, "first_start": "a", "last_start": "a", "sha256": "h"}},
            "e0_fill": {"status": lf.NO_ORDER_DUE},
            "measure": {"status": lf.BAR, "equity": "1", "cash": "1", "quantity": "0", "weight": "0",
                        "mark_price": "5", "mark_bar_end": "t"},
            "status": {"progress": lf.ACTIVE, "risk": lf.RISK_NONE}}
    assert rec.candidate_problems(good, "A") == []
    bad = json.loads(json.dumps(good))
    bad["measure"]["mark_price"] = None
    bad["e0_fill"] = {"status": lf.FILLED, "order": {"side": "buy"}}
    bad["decision"]["result"] = lf.INPUT_MISSING
    assert rec.candidate_problems(bad, "A") == ["decision INPUT_MISSING reason", "e0_fill order", "e0_fill fill",
                                                 "measure"]
    target = json.loads(json.dumps(good))
    target["decision"] |= {"result": lf.TARGET, "target": "0.5", "current_weight": "0", "decision_price": "1",
                           "rule": "enter", "signal": {"close": "1"}}
    assert rec.candidate_problems(target, "A") == ["decision TARGET fields"]  # A needs sma200 and the signal
    target["decision"]["signal"] |= {"sma200": "1", "signal": 0}
    assert rec.candidate_problems(target, "A") == []


def test_first_decision_check_q6_q7_and_missing_hours():
    from decimal import Decimal as D

    from moneylab.backtest.data import BarSeries, provenance_for
    from moneylab.domain.bars import Bar

    def inputs(day_high="10", hours=24, conflicts=()):
        r = R_DAY
        days = [Bar("KRW-BTC", "day", r, D(5), D(day_high), D(4), D(6), D(1), D(1))]
        hrs = [Bar("KRW-BTC", "hour", r + timedelta(hours=h), D(5) if h == 0 else D(6), D(10) if h == 5 else D(7),
                   D(4) if h == 9 else D(5), D(6), D(1), D(1)) for h in range(hours)]
        return rec.Inputs(BarSeries.build(days, provenance_for(days, "synthetic", "t")),
                          BarSeries.build(hrs, provenance_for(hrs, "synthetic", "t")), [{"dir": "x"}],
                          list(conflicts), [])
    cal = lf.Calendar(R_DAY)
    assert rec.first_decision_check(inputs(), cal) | {"input_hashes": None} == {
        "r_day": lf.utc_iso(R_DAY), "daily_bar": True, "q6_buckets": [], "q7": "MATCH", "hourly_missing": 0,
        "passed": True, "failures": [], "input_hashes": None}
    assert rec.first_decision_check(inputs(day_high="11"), cal)["failures"] == ["q7_mismatch"]
    c = rec.first_decision_check(inputs(day_high="11", hours=20), cal)
    assert c["passed"] and c["q7"] == "NOT_COMPARABLE" and c["hourly_missing"] == 4
    q6 = rec.first_decision_check(inputs(conflicts=[f"hour {lf.utc_iso(R_DAY + timedelta(hours=3))}"]), cal)
    assert q6["failures"] == ["q6"]


def test_trial_records_have_no_performance(tmp_path):
    trial = rec.Roots(tmp_path / "raw", tmp_path / "processed", "trial")
    rec.create_start(trial, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    t = cal.j0 + timedelta(hours=1, minutes=6)
    rec.collect(candle_client(t), trial, now=t, lookback=True, max_pages=60, utcnow=lambda: t)
    written = rec.record(trial, now=t + timedelta(minutes=4), code_commit="0" * 40, clean=True)
    run = json.loads(written[0].read_text(encoding="utf-8"))
    assert run["label"] == "DRY_RUN" and str(written[0]).count("lt_fwd_01-trial") == 1
    m = run["cells"]["B2/E0"]["measure"]
    assert m["equity"] is None and m["weight"] is None and m["performance"] == "NOT_COMPUTED_DRY_RUN"
    end = json.loads(written[1].read_text(encoding="utf-8"))
    assert end["cells"]["B2/E0"]["mdd"] == 0.0 and end["cells"]["B2/E0"]["logcum"] == 0.0


# --- review 2 regressions --------------------------------------------------------------------------------------

def test_g1_thresholds_apply_on_the_final_date_too():
    d = datetime(2027, 6, 1, tzinfo=UTC)
    st = lf.CellState.initial("A", "E0")
    st.g1_missing = [f"2027-01-{i:02d}" for i in range(1, 8)]
    st.progress, st.terminal = lf.TERMINAL, {"status": lf.LIQUIDATED}
    change = rec.g1_update(st, d, False)
    assert st.progress == lf.NOT_EVALUABLE and change["reason"] == "g1_missing_over_7"
    assert st.terminal == {"status": lf.LIQUIDATED}  # the exit stays recorded
    st = lf.CellState.initial("B", "E0")
    st.g1_missing = [f"2027-01-{i:02d}" for i in range(1, 8)]
    st.progress, st.risk, st.risk_exceed_time, st.risk_check = lf.TERMINAL, lf.RISK_STOP_PENDING, d, "final"
    assert rec.g1_update(st, d, False) is None and st.deferred == "g1_missing_over_7"
    status = rec._final_status({"recovered": {"marker": "RECOVERED"}}, st, None)
    assert status["deferred_not_evaluable"] == "g1_missing_over_7" and status["recovered"]["marker"] == "RECOVERED"


def test_final_status_merges_engine_and_g1_changes():
    st = lf.CellState.initial("A", "E0")
    st.progress, st.not_evaluable, st.terminal = lf.NOT_EVALUABLE, {"reason": "g1_missing_3_consecutive"}, {
        "status": lf.LIQUIDATED}
    before = {"change": {"from": {"progress": lf.ACTIVE, "risk": lf.RISK_NONE}, "reason": "final_record_date",
                         "measure_time": "t0"}, "recovered": {"marker": "RECOVERED"}}
    out = rec._final_status(before, st, {"from": {"progress": lf.TERMINAL, "risk": lf.RISK_NONE},
                                         "reason": "g1_missing_3_consecutive", "measure_time": "t1"})
    assert out["change"] == {"from": {"progress": lf.ACTIVE, "risk": lf.RISK_NONE},
                             "reason": "final_record_date+g1_missing_3_consecutive", "measure_time": "t1"}
    assert out["progress"] == lf.NOT_EVALUABLE and out["recovered"]["marker"] == "RECOVERED"


def test_incomplete_original_is_recovered_by_the_next_run(tmp_path, monkeypatch):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    day_run(ro, cal.j0, lookback=True)
    real = rec.candidate_problems
    monkeypatch.setattr(rec, "candidate_problems", lambda cell, c, trial=False: ["measure"] if c == "A" else
                        real(cell, c, trial=trial))
    incomplete = day_run(ro, cal.j0 + DAY)  # an original of J0 + 1 whose A record is empty
    monkeypatch.setattr(rec, "candidate_problems", real)
    written = day_run(ro, cal.j0 + 2 * DAY)
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in written if p.name.startswith("run_")]
    assert [(r["record_date"], r["recovered"]) for r in runs] == [
        (lf.utc_iso(cal.j0 + DAY), True), (lf.utc_iso(cal.j0 + 2 * DAY), False)]
    assert all(p.exists() for p in incomplete)  # the original stays
    # review 3: only A's judged cell is recomputed for J0 + 1; B's complete original and A's E1/E2 sensitivity
    # cells stand (G1 counts the judged E0 items per candidate)
    assert set(runs[0]["cells"]) == {"A/E0"} and set(runs[0]["g1"]) == {"A"}
    original_end = [p for p in incomplete if p.name.startswith("end_state_")][0]
    assert runs[1]["start_states"]["B/E0"]["file"].endswith(original_end.name)
    end = json.loads([p for p in written if p.name.startswith("end_state_")][-1].read_text(encoding="utf-8"))
    assert end["cells"]["A/E0"]["g1"]["missing_dates"] == [(cal.j0 + DAY).strftime("%Y-%m-%d")]
    assert end["cells"]["B/E0"]["g1"]["missing_dates"] == []


def test_hash_file_made_after_midnight_does_not_count_for_the_record_date(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    late = day_run(ro, cal.j0, lookback=True, at=timedelta(hours=23, minutes=49),
                   published=cal.j0 + DAY + timedelta(seconds=30))
    assert late[-2].parent.name == late[-1].parent.name == (cal.j0 + DAY).strftime("%Y-%m-%d")
    assert rec.cell_checkpoints(ro) == {}
    written = day_run(ro, cal.j0 + DAY)
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in written if p.name.startswith("run_")]
    assert [(r["record_date"], r["recovered"]) for r in runs] == [
        (lf.utc_iso(cal.j0), True), (lf.utc_iso(cal.j0 + DAY), False)]
    with pytest.raises(rec.RecorderError, match="23:50"):
        rec.record(ro, now=cal.j0 + DAY + timedelta(hours=23, minutes=51), code_commit="0" * 40, clean=False)


def test_a_pull_still_being_written_is_hashed_only_once_finished(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    running = ro.candles / "hour_KRW-BTC_20260611T010700000000Z"
    running.mkdir(parents=True)
    (running / "pull.json").write_text(json.dumps({"status": "running"}), encoding="utf-8")
    first = day_run(ro, cal.j0, lookback=True)
    listed = json.loads(first[-2].read_text(encoding="utf-8"))["files"]
    assert not any(running.name in f["path"] for f in listed)
    run = json.loads(first[0].read_text(encoding="utf-8"))
    assert {"dir": running.name, "reason": "status 'running': None"} in run["inputs_excluded"]
    # the pull ends (candle_store rewrites its pull.json in place while a pull runs)
    (running / "pull.json").write_text(json.dumps({"status": "failed", "error": "x", "finished_utc": "t"}),
                                       encoding="utf-8")
    second = day_run(ro, cal.j0 + DAY)
    listed = json.loads(second[-2].read_text(encoding="utf-8"))["files"]
    assert any(f["path"].endswith(running.name + "/pull.json") for f in listed)


def test_three_trial_days_stay_active_without_performance(tmp_path):
    trial = rec.Roots(tmp_path / "raw", tmp_path / "processed", "trial")
    rec.create_start(trial, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    for i in range(3):
        t = cal.j0 + i * DAY + timedelta(hours=1, minutes=6)
        rec.collect(candle_client(t), trial, now=t, lookback=i == 0, max_pages=60, utcnow=lambda: t)
        t_rec = t + timedelta(minutes=4)
        written = rec.record(trial, now=t_rec, code_commit="0" * 40, clean=True, utcnow=lambda: t_rec)
        run = json.loads(written[0].read_text(encoding="utf-8"))
        assert run["g1"]["A"]["recorded"] and run["g1"]["B"]["recorded"], run["g1"]
    end = json.loads(written[1].read_text(encoding="utf-8"))
    for c in ("A/E0", "B/E0"):
        assert end["cells"][c]["progress"] == lf.ACTIVE and end["cells"][c]["g1"]["missing_total"] == 0
        assert end["cells"][c]["mdd"] == 0.0 and end["cells"][c]["prev_equity"] is None


# --- review 3 regressions --------------------------------------------------------------------------------------

def _b_cells(ro):
    return {k: v for k, v in rec.cell_checkpoints(ro).items() if k.startswith("B/")}


def test_recovering_one_candidate_leaves_the_other_candidates_originals(tmp_path, monkeypatch):
    # BLOCKER-01: A's records fail on three dates; B's originals are complete and stay B's history
    clean, broken = roots(tmp_path / "clean"), roots(tmp_path / "broken")
    for ro in (clean, broken):
        rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    real = rec.candidate_problems
    for i in range(5):
        day_run(clean, cal.j0 + i * DAY, lookback=i == 0)
        if 1 <= i <= 3:
            monkeypatch.setattr(rec, "candidate_problems", lambda cell, c, trial=False: ["measure"] if c == "A"
                                else real(cell, c, trial=trial))
        day_run(broken, cal.j0 + i * DAY, lookback=i == 0)  # later runs see more candles than the originals did
        monkeypatch.setattr(rec, "candidate_problems", real)
    a = rec.cell_checkpoints(broken)["A/E0"][2]
    assert a["progress"] == lf.NOT_EVALUABLE and a["g1"]["missing_total"] >= 3
    b_clean, b_broken = _b_cells(clean), _b_cells(broken)
    for key in b_clean:
        for field in ("cash", "quantity", "mdd", "logcum", "peak", "progress", "risk", "g1"):
            assert b_broken[key][2][field] == b_clean[key][2][field], (key, field)
    assert b_broken["B/E0"][2]["g1"]["missing_dates"] == []
    # every recovery run recomputed only A's cells
    for p in (broken.study / "records").rglob("run_*.json"):
        run = json.loads(p.read_text(encoding="utf-8"))
        if run["recovered"]:
            assert {k.split("/")[0] for k in run["cells"]} == {"A"} and set(run["g1"]) == {"A"}


def test_changed_listed_run_or_end_state_stops_the_recorder(tmp_path):
    # MAJOR-01: a listed record whose bytes changed is an integrity error, never a reason to go back further
    for target in ("run_", "end_state_"):
        ro = roots(tmp_path / target)
        rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
        cal = lf.Calendar(R_DAY)
        written = day_run(ro, cal.j0, lookback=True)
        f = next(p for p in written if p.name.startswith(target))
        doc = json.loads(f.read_text(encoding="utf-8"))
        doc["changed"] = True
        f.write_text(json.dumps(doc), encoding="utf-8")
        with pytest.raises(rec.RecorderError, match="integrity"):
            day_run(ro, cal.j0 + DAY)


def test_publication_is_dated_by_the_commit_marker_after_the_hash_file(tmp_path, monkeypatch):
    # review 4 MAJOR-02: the whole record date counts (no 23:59 cutoff); the date is the marker's, whose
    # clock is read after the hash file is written
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    order = []
    listing = rec.unlisted_files
    monkeypatch.setattr(rec, "unlisted_files", lambda r: order.append("list") or listing(r))
    t = datetime(2026, 6, 11, 23, 0, tzinfo=UTC)
    rec.write_daily_hashes(ro, utcnow=lambda: order.append("clock") or t)
    assert order == ["list", "clock"]
    monkeypatch.setattr(rec, "unlisted_files", listing)
    run = {"recovered": False, "record_date": "2026-06-11T00:00:00Z", "g1": {}}
    assert rec._cell_good("B2/E0", run, "2026-06-11T23:59:59Z")
    assert not rec._cell_good("B2/E0", run, "2026-06-12T00:00:01Z")
    assert not rec._cell_good("A/E0", run | {"g1": {"A": {"recorded": False}}}, "2026-06-11T02:00:00Z")
    assert rec._cell_good("A/E0", run | {"g1": {"A": {"required": False}}}, "2026-06-11T02:00:00Z")
    # a run whose hash file is written at 23:59:58 and whose marker is dated 23:59:59 counts; one whose marker
    # is dated after midnight does not
    cal = lf.Calendar(R_DAY)
    for marker, counted in ((cal.j0 + timedelta(hours=23, minutes=59, seconds=59), True),
                            (cal.j0 + DAY + timedelta(seconds=1), False)):
        r = roots(tmp_path / str(counted))
        rec.create_start(r, R_DAY, now=R_DAY, code_commit="0" * 40)
        clock = iter([cal.j0 + timedelta(hours=23, minutes=59, seconds=58), marker])
        t_collect = cal.j0 + timedelta(hours=1, minutes=6)
        rec.collect(candle_client(t_collect), r, now=t_collect, lookback=True, max_pages=60,
                    utcnow=lambda: t_collect)
        rec.record(r, now=cal.j0 + timedelta(hours=23, minutes=49), code_commit="0" * 40, clean=False,
                   utcnow=lambda: next(clock))
        assert bool(rec.cell_checkpoints(r)) is counted


def test_missing_committed_end_state_stops_the_recorder(tmp_path):
    # review 4 MAJOR-01: an end state a commit marker names must exist; it is never silently passed over
    for which in (0, 1):  # the latest, or an earlier (intermediate) committed end state
        ro = roots(tmp_path / str(which))
        rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
        cal = lf.Calendar(R_DAY)
        ends = [p for i in range(2) for p in day_run(ro, cal.j0 + i * DAY, lookback=i == 0)
                if p.name.startswith("end_state_")]
        gone = ends[-1 - which]
        gone.rename(gone.with_name("moved_aside.json"))
        with pytest.raises(rec.RecorderError, match="integrity"):
            rec.cell_checkpoints(ro)


def test_missing_committed_recovery_end_state_stops_the_recorder(tmp_path, monkeypatch):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    day_run(ro, cal.j0, lookback=True)
    real = rec.candidate_problems
    monkeypatch.setattr(rec, "candidate_problems", lambda cell, c, trial=False: ["measure"] if c == "A" else
                        real(cell, c, trial=trial))
    day_run(ro, cal.j0 + DAY)
    monkeypatch.setattr(rec, "candidate_problems", real)
    written = day_run(ro, cal.j0 + 2 * DAY)
    recovery = [p for p in written if p.name.startswith("end_state_")][0]
    assert set(json.loads(recovery.read_text(encoding="utf-8"))["cells"]) == {"A/E0"}
    recovery.rename(recovery.with_name("moved_aside.json"))
    with pytest.raises(rec.RecorderError, match="integrity"):
        rec.cell_checkpoints(ro)


def test_a_second_run_while_one_holds_the_study_lock_is_refused(tmp_path):
    # review 4 MAJOR-03: one record run per study; the second neither computes nor writes
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    t_collect = cal.j0 + timedelta(hours=1, minutes=6)
    rec.collect(candle_client(t_collect), ro, now=t_collect, lookback=True, max_pages=60, utcnow=lambda: t_collect)
    with rec.StudyLock(ro):
        with pytest.raises(rec.RecorderError, match="record.lock"):
            rec.record(ro, now=cal.j0 + timedelta(hours=1, minutes=10), code_commit="0" * 40, clean=False)
    assert not (ro.study / "records").exists()
    rec.record(ro, now=cal.j0 + timedelta(hours=1, minutes=10), code_commit="0" * 40, clean=False)
    assert not (ro.study / "record.lock").exists()


def test_uncommitted_run_never_advances_a_cell(tmp_path, monkeypatch):
    # review 4 MAJOR-03: a run that stops after its records but before its commit marker is abandoned; the
    # next run starts from the last committed state and its own records are the ones that count
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    day_run(ro, cal.j0, lookback=True)
    committed = _checkpoint_files(ro)

    def stop(*a, **k):
        raise RuntimeError("stopped before the commit marker")
    monkeypatch.setattr(rec, "commit_run", stop)
    with pytest.raises(RuntimeError):
        day_run(ro, cal.j0 + DAY)
    monkeypatch.undo()
    assert _checkpoint_files(ro) == committed and not (ro.study / "record.lock").exists()
    t = cal.j0 + DAY + timedelta(hours=2)
    written = rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t)
    assert _checkpoint_files(ro) == {p for p in written if p.name.startswith("end_state_")}


def test_mixed_predecessor_runs_replay_exactly(tmp_path, monkeypatch):
    # review 4 MINOR-02: after A alone is recovered, the next run starts A from the recovery file and the other
    # cells from their originals; replaying every committed run from its start_states reproduces it
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    day_run(ro, cal.j0, lookback=True)
    real = rec.candidate_problems
    monkeypatch.setattr(rec, "candidate_problems", lambda cell, c, trial=False: ["measure"] if c == "A" else
                        real(cell, c, trial=trial))
    day_run(ro, cal.j0 + DAY)
    monkeypatch.setattr(rec, "candidate_problems", real)
    written = day_run(ro, cal.j0 + 2 * DAY)
    last_run = [p for p in written if p.name.startswith("run_")][-1]
    sources = {v["file"] for v in json.loads(last_run.read_text(encoding="utf-8"))["start_states"].values()}
    assert len(sources) == 2  # A/E0 from the recovery file, the rest from the J0 + 1 original
    runs = [p for p in written if p.name.startswith("run_")]  # the A recovery of J0 + 1 and J0 + 2
    assert len(runs) == 2
    for p in runs + [sorted((ro.study / "records").rglob("run_*.json"))[0]]:  # and J0 itself
        assert rec.replay_run(ro, p, code_commit="0" * 40) == [], p
    # a start state that changed after the run is refused
    src = rec._abs(json.loads(last_run.read_text(encoding="utf-8"))["start_states"]["B2/E0"]["file"], ro)
    src.write_text(src.read_text(encoding="utf-8") + " ", encoding="utf-8")
    with pytest.raises(rec.RecorderError, match="integrity"):
        rec.replay_run(ro, last_run, code_commit="0" * 40)


def test_terminal_records_need_a_registered_status_and_their_fields():
    # MINOR-02: field removal from terminal records and side-specific order fields
    base = {"decision": {"result": lf.EXIT_PLAN, "existing": lf.NONE, "new": lf.REFUSED, "refused": "below_min",
                         "decision_price": "1", "decision_day": "d", "information_limit": "t",
                         "input_bars": {"count": 1, "first_start": "a", "last_start": "a", "sha256": "h"}},
            "e0_fill": {"status": lf.NO_ORDER_DUE, "reason": "below_min"},
            "measure": {"status": lf.BAR, "equity": "1", "cash": "1", "quantity": "0", "weight": "0",
                        "mark_price": "5", "mark_bar_end": "t"},
            "status": {"progress": lf.TERMINAL, "risk": lf.RISK_NONE,
                       "terminal": {"status": lf.UNLIQUIDATED, "reason": "below_min", "quantity": "1",
                                    "value_krw": "1"}}}
    assert rec.candidate_problems(base, "B") == []
    no_reason = json.loads(json.dumps(base))
    del no_reason["e0_fill"]["reason"]
    assert rec.candidate_problems(no_reason, "B") == ["e0_fill NO_ORDER_DUE reason"]
    for bad in ({"status": "DONE"}, {"status": lf.UNLIQUIDATED, "quantity": "1"}, {"status": lf.EXIT_BAR_MISSING}):
        t = json.loads(json.dumps(base))
        t["status"]["terminal"] = bad
        assert rec.candidate_problems(t, "B") == ["status TERMINAL fields"], bad
    assert rec._order_ok({"decision_day": "d", "side": "buy", "krw": "5000"})
    assert not rec._order_ok({"decision_day": "d", "side": "buy", "quantity": "1"})
    assert rec._order_ok({"decision_day": "d", "side": "sell", "quantity": "1"})
    assert not rec._order_ok({"decision_day": "d", "side": "sell", "krw": "5000"})


def test_pull_directory_without_pull_json_is_listed_as_excluded(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    empty = ro.candles / "day_KRW-BTC_20260611T010500000000Z"
    empty.mkdir(parents=True)
    run = json.loads(day_run(ro, cal.j0, lookback=True)[0].read_text(encoding="utf-8"))
    assert {"dir": empty.name, "reason": "pull.json missing (stopped before its first write)"} in run["inputs_excluded"]


# --- review 5 regressions --------------------------------------------------------------------------------------

def _set_finished(pull_dir, finished):
    meta = pull_dir / "pull.json"
    doc = json.loads(meta.read_text(encoding="utf-8"))
    doc["finished_utc"] = finished.isoformat()
    meta.write_text(json.dumps(doc), encoding="utf-8")


@pytest.mark.parametrize("offset_us, included", [(-1, True), (0, False), (1, False)])
def test_input_cutoff_keeps_microseconds_and_replay_uses_it(tmp_path, offset_us, included):
    # review 5 MAJOR-01: a pull finishing within the run's second is selected the same way by run and replay
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    t_collect = cal.j0 + timedelta(hours=1, minutes=6)
    rec.collect(candle_client(t_collect), ro, now=t_collect, lookback=True, max_pages=60, utcnow=lambda: t_collect)
    run_at = cal.j0 + timedelta(hours=1, minutes=10, microseconds=800_000)
    import shutil
    late = ro.candles / "hour_KRW-BTC_20260611T011000000000Z"
    shutil.copytree(next(d for d in ro.candles.iterdir() if d.name.startswith("hour_")), late)
    _set_finished(late, run_at + timedelta(microseconds=offset_us))
    written = rec.record(ro, now=run_at, code_commit="0" * 40, clean=False, utcnow=lambda: run_at)
    run = json.loads(written[0].read_text(encoding="utf-8"))
    assert run["input_cutoff_utc"] == run_at.isoformat()
    assert any(p["dir"] == late.name for p in run["inputs"]) is included
    assert rec.replay_run(ro, written[0], code_commit="0" * 40) == []


def _two_committed_days(tmp_path, name):
    ro = roots(tmp_path / name)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    for i in range(3):
        day_run(ro, cal.j0 + i * DAY, lookback=i == 0)
    markers = sorted((ro.study / "hashes").rglob("published_*.json"))
    return ro, markers


def test_lost_or_edited_commit_marker_stops_the_recorder(tmp_path):
    # review 5 MAJOR-02: a marker a later hash file lists must exist with the same bytes
    ro, markers = _two_committed_days(tmp_path, "lost")
    markers[1].rename(markers[1].with_name("moved_aside.json"))  # the intermediate marker
    with pytest.raises(rec.RecorderError, match="commit marker"):
        rec.cell_checkpoints(ro)
    ro, markers = _two_committed_days(tmp_path, "edited")
    doc = json.loads(markers[0].read_text(encoding="utf-8"))
    doc["published_utc"] = "2099-01-01T00:00:00Z"
    markers[0].write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(rec.RecorderError, match="commit marker"):
        rec.cell_checkpoints(ro)


def test_committed_pair_must_be_in_its_own_commits_hash_file(tmp_path):
    ro, markers = _two_committed_days(tmp_path, "pair")
    newest = markers[-1]  # no later hash file lists it yet
    doc = json.loads(newest.read_text(encoding="utf-8"))
    first = json.loads(markers[0].read_text(encoding="utf-8"))
    doc["runs"] = doc["runs"] + first["runs"]  # a run committed by another marker's hash file
    newest.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(rec.RecorderError, match="not in its commit's hash file"):
        rec.cell_checkpoints(ro)


def test_decision_input_window_has_a_digest_checked_by_g1(tmp_path):
    # review 5 MINOR-01: the decision records the hash of its input window, and G1 requires it
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    day_run(ro, cal.j0, lookback=True)
    run = json.loads(day_run(ro, cal.j0 + DAY)[0].read_text(encoding="utf-8"))
    ib = run["cells"]["B/E0"]["decision"]["input_bars"]
    inputs = rec.load_inputs(ro, before=cal.j0 + 2 * DAY)
    window = [b for b in inputs.daily.bars if ib["first_start"] <= lf.utc_iso(b.start_utc) <= ib["last_start"]]
    assert len(window) == ib["count"] and ib["sha256"] == lf.bars_digest(window)
    cell = run["cells"]["B/E0"]
    del cell["decision"]["input_bars"]["sha256"]
    assert "decision" in rec.candidate_problems(cell, "B")


def test_replay_reports_code_commit_and_start_record_differences(tmp_path):
    # review 5 MINOR-02: economic equality alone is not a full G4 reproduction
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    run_file = day_run(ro, cal.j0, lookback=True)[0]
    assert rec.replay_run(ro, run_file, code_commit="1" * 40) == ["code_commit"]
    start = ro.study / "start.json"
    start.write_text(start.read_text(encoding="utf-8") + " ", encoding="utf-8")
    assert rec.replay_run(ro, run_file, code_commit="0" * 40) == ["start_record"]


# --- review 6 regressions --------------------------------------------------------------------------------------

def _rewrite_start(ro, **change):
    start = ro.study / "start.json"
    doc = json.loads(start.read_text(encoding="utf-8"))
    doc.update(change)
    start.write_text(json.dumps(doc), encoding="utf-8")


@pytest.mark.parametrize("change", [
    {"r_day": "2026-06-09T00:00:00Z", "j0": "2026-06-10T00:00:00Z"},  # another R
    {"code_commit": "1" * 40},  # same R, other provenance
])
def test_changed_start_record_stops_the_recorder(tmp_path, change):
    # review 6 MAJOR-01: the study clock is never restarted; committed runs pin the start record
    ro, _ = _two_committed_days(tmp_path, "start")
    _rewrite_start(ro, **change)
    with pytest.raises(rec.RecorderError, match="another start.json|hash file lists"):
        rec.cell_checkpoints(ro)


def test_start_record_of_another_preregistration_is_refused(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    _rewrite_start(ro, prereg_sha256="0" * 64)
    with pytest.raises(rec.RecorderError, match="frozen preregistration"):
        rec.load_start(ro)


def _first_inputs(ro):
    run = sorted((ro.study / "records").rglob("run_*.json"))[0]
    return [ro.candles / p["dir"] for p in json.loads(run.read_text(encoding="utf-8"))["inputs"]]


@pytest.mark.parametrize("damage", ["delete_dir", "delete_pull_json", "change_pull_json"])
def test_lost_or_changed_committed_pull_stops_the_recorder(tmp_path, damage):
    # review 6 MAJOR-02: a pull a committed run used is accepted evidence, not an optional input
    import shutil
    ro, _ = _two_committed_days(tmp_path, damage)
    victim = _first_inputs(ro)[0]
    if damage == "delete_dir":
        shutil.rmtree(victim)
    elif damage == "delete_pull_json":
        (victim / "pull.json").unlink()
    else:
        (victim / "pull.json").write_text((victim / "pull.json").read_text(encoding="utf-8") + " ", encoding="utf-8")
    cal = lf.Calendar(R_DAY)
    with pytest.raises(rec.RecorderError, match="pulls used by committed runs"):
        day_run(ro, cal.j0 + 3 * DAY)


def test_unrelated_unfinished_pull_is_still_only_excluded(tmp_path):
    ro, _ = _two_committed_days(tmp_path, "unfinished")
    cal = lf.Calendar(R_DAY)
    (ro.candles / "day_KRW-BTC_20260613T010500000000Z").mkdir()
    run = json.loads(day_run(ro, cal.j0 + 3 * DAY)[0].read_text(encoding="utf-8"))
    assert {"dir": "day_KRW-BTC_20260613T010500000000Z",
            "reason": "pull.json missing (stopped before its first write)"} in run["inputs_excluded"]


def test_edited_newest_marker_is_caught_by_its_own_name(tmp_path):
    # review 6 MINOR-01: the newest marker is not listed yet, but its name and folder carry its publication time
    ro, markers = _two_committed_days(tmp_path, "newest")
    newest = markers[-1]
    doc = json.loads(newest.read_text(encoding="utf-8"))
    doc["published_utc"] = (rec._parse(doc["published_utc"]) + DAY).strftime("%Y-%m-%dT%H:%M:%SZ")
    newest.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(rec.RecorderError, match="does not match its name"):
        rec.cell_checkpoints(ro)


# --- review 7 regressions --------------------------------------------------------------------------------------

def test_replay_reads_only_the_recorded_pulls(tmp_path):
    # review 7 MAJOR-01: a valid pull that appears later (restore, clock correction) with an earlier finish time
    # is not an input of an existing record; replay still reproduces it
    import shutil
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    written = day_run(ro, cal.j0, lookback=True)
    run = json.loads(written[0].read_text(encoding="utf-8"))
    hour = next(ro.candles / p["dir"] for p in run["inputs"] if p["dir"].startswith("hour_"))
    late = ro.candles / "hour_KRW-BTC_20260611T010700000000Z"
    shutil.copytree(hour, late)
    _set_finished(late, cal.j0 + timedelta(hours=1, minutes=7))  # before the run's 01:10 cutoff
    assert late.name not in {p["dir"] for p in run["inputs"]}
    assert rec.replay_run(ro, written[0], code_commit="0" * 40) == []
    shutil.rmtree(hour)  # a recorded pull that is gone still stops the replay
    with pytest.raises(rec.RecorderError, match="recorded input pulls"):
        rec.replay_run(ro, written[0], code_commit="0" * 40)


def test_trial_decisions_keep_decision_values_but_no_measured_performance(tmp_path):
    # review 7 MINOR-01 (D11): decision-time equity/weight drive the real rules; measured performance is not made
    trial = rec.Roots(tmp_path / "raw", tmp_path / "processed", "trial")
    rec.create_start(trial, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    written = []
    for i in range(2):
        t = cal.j0 + i * DAY + timedelta(hours=1, minutes=6)
        rec.collect(candle_client(t), trial, now=t, lookback=i == 0, max_pages=60, utcnow=lambda t=t: t)
        t2 = t + timedelta(minutes=4)
        written = rec.record(trial, now=t2, code_commit="0" * 40, clean=True, utcnow=lambda t2=t2: t2)
    run = json.loads(written[0].read_text(encoding="utf-8"))
    cell = run["cells"]["B2/E0"]
    assert cell["decision"]["current_weight"] is not None
    assert cell["measure"]["equity"] is None and cell["measure"]["performance"] == "NOT_COMPUTED_DRY_RUN"


def test_computing_a_missing_date_leaves_the_predecessor_state_unchanged(tmp_path):
    # review 7 MINOR-02: the new state has its own G1 missing-date list
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    day_run(ro, cal.j0, lookback=True)
    states = {k: lf.state_from_doc(c[2]) for k, c in rec.cell_checkpoints(ro).items()}
    before = {k: json.dumps(lf.state_to_doc(s), sort_keys=True) for k, s in states.items()}
    now = cal.j0 + 2 * DAY + timedelta(hours=1, minutes=10)
    inputs = rec.load_inputs(ro, before=now)
    _, new_states, _, _ = rec._compute_date(states, cal.j0 + DAY, inputs, cal, now=now, today=rec._day0(now),
                                            trial=False)
    assert {k: json.dumps(lf.state_to_doc(s), sort_keys=True) for k, s in states.items()} == before
    assert any(s.g1_missing for s in new_states.values())  # the recovered date counted in the new states only


# --- review 8 regressions --------------------------------------------------------------------------------------

def _deny_listing(monkeypatch, blocked):
    """os.scandir raises PermissionError for `blocked` (a directory), as a restore or ACL problem would."""
    import os
    real = os.scandir

    def scandir(path="."):
        if Path(path) == blocked:
            raise PermissionError(13, "Access is denied", str(path))
        return real(path)

    monkeypatch.setattr(os, "scandir", scandir)


@pytest.mark.parametrize("which", ["hashes_root", "newest_date_dir"])
def test_unlistable_evidence_directory_stops_the_recorder(tmp_path, monkeypatch, which):
    # review 8 MAJOR-01: an unreadable directory is not an empty one; nothing is recomputed or published
    ro, markers = _two_committed_days(tmp_path, which)
    blocked = ro.study / "hashes" if which == "hashes_root" else markers[-1].parent
    before = sorted(p for p in ro.study.rglob("*") if p.is_file())
    _deny_listing(monkeypatch, blocked)
    with pytest.raises(rec.RecorderError, match="cannot list"):
        rec.cell_checkpoints(ro)
    with pytest.raises(rec.RecorderError, match="cannot list"):
        rec.unlisted_files(ro)
    cal = lf.Calendar(R_DAY)
    t = cal.j0 + 3 * DAY + timedelta(hours=1, minutes=10)
    with pytest.raises(rec.RecorderError, match="cannot list"):
        rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t)
    monkeypatch.undo()
    assert sorted(p for p in ro.study.rglob("*") if p.is_file()) == before  # nothing written
    assert rec.cell_checkpoints(ro)  # access back: the earlier history is intact


def test_trial_run_embeds_the_corrected_d11(tmp_path):
    # review 8 MINOR-01: the decision declaration serialized in every run matches the trial behaviour
    d11 = next(d for d in lf.DECISIONS if d.startswith("D11"))
    assert "decision-time equity (used internally) and current weight (recorded)" in d11 and "no measured" in d11


# --- review 9 regressions --------------------------------------------------------------------------------------

def _four_committed_days(tmp_path, name, keep_hashes_after=None):
    """Four committed days; with keep_hashes_after=k, a copy of hashes/ as it was after day k is returned."""
    import shutil
    ro = roots(tmp_path / name)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    stale = None
    for i in range(4):
        day_run(ro, cal.j0 + i * DAY, lookback=i == 0)
        if keep_hashes_after == i:
            stale = tmp_path / f"{name}-hashes-backup"
            shutil.copytree(ro.study / "hashes", stale)
    return ro, stale


def test_restore_without_hash_files_stops_instead_of_restarting(tmp_path):
    # review 9 MAJOR-01: surviving records that started from committed end states prove lost history
    ro, _ = _four_committed_days(tmp_path, "nohashes")
    (ro.study / "hashes").rename(ro.study / "hashes-not-restored")
    before = sorted(p for p in ro.study.rglob("*") if p.is_file())
    with pytest.raises(rec.RecorderError, match="no longer a committed end state"):
        rec.cell_checkpoints(ro)
    cal = lf.Calendar(R_DAY)
    t = cal.j0 + 4 * DAY + timedelta(hours=1, minutes=10)
    with pytest.raises(rec.RecorderError, match="no longer a committed end state"):
        rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t)
    assert sorted(p for p in ro.study.rglob("*") if p.is_file()) == before


def test_stale_hash_files_with_newer_records_stop(tmp_path):
    ro, stale = _four_committed_days(tmp_path, "stale", keep_hashes_after=1)
    (ro.study / "hashes").rename(ro.study / "hashes-newer")
    stale.rename(ro.study / "hashes")
    with pytest.raises(rec.RecorderError, match="no longer a committed end state"):
        rec.cell_checkpoints(ro)


def test_interrupted_first_run_is_not_lost_history(tmp_path):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    cal = lf.Calendar(R_DAY)
    written = day_run(ro, cal.j0, lookback=True)
    written[-1].rename(written[-1].with_name("marker-never-written.txt"))  # stopped before its commit marker
    assert rec.cell_checkpoints(ro) == {}  # the first run's start states are null: nothing proves a loss


@pytest.mark.parametrize("start, expected", [((0, 59, 45), 1), ((0, 59, 25), 2), ((0, 58, 50), 3)])
def test_snapshot_slots_are_never_a_burst(tmp_path, start, expected):
    # review 9 MINOR-02: one request per slot; a late start takes only the latest passed slot
    clock = [datetime(2026, 6, 10, *start, tzinfo=UTC)]

    def sleep(s):
        clock[0] += timedelta(seconds=s)
    out = rec.snapshot_window(HttpClient(REST_BASE_URL, session=BookSession(0)), roots(tmp_path),
                              utcnow=lambda: clock[0], sleep=sleep)
    assert len(out) == expected and not any(o["valid"] for o in out)
