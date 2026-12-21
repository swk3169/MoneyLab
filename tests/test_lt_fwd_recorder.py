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


def day_run(ro, date, *, lookback=False):
    """collect at date 01:06, record at 01:10."""
    t_collect = date + timedelta(hours=1, minutes=6)
    rec.collect(candle_client(t_collect), ro, now=t_collect, lookback=lookback, max_pages=60,
                utcnow=lambda: t_collect)
    return rec.record(ro, now=date + timedelta(hours=1, minutes=10), code_commit="0" * 40, clean=False)


def test_parse_orderbook_and_window():
    t = datetime(2026, 6, 10, 0, 59, 3, tzinfo=UTC)
    p = rec.parse_orderbook(BookSession(int(t.timestamp() * 1000)).body)
    assert p == {"best_bid": "90000000.0", "best_ask": "90010000.0", "server_ms": int(t.timestamp() * 1000)}
    assert rec.snapshot_valid(p["server_ms"])
    assert not rec.snapshot_valid(int((t + timedelta(minutes=1)).timestamp() * 1000))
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
    assert run["signal_day"] == lf.utc_iso(cal.d0) and not run["recovered"] and run["start_state_sha256"] is None
    assert set(run["cells"]) == {f"{s}/{e}" for s in lf.STRATEGIES for e in lf.SCENARIOS_DAILY}
    a = run["cells"]["A/E0"]
    assert {"decision", "e0_fill", "measure", "status"} <= set(a)
    assert a["decision"]["result"] == lf.TARGET  # D_0 is a decision day for A
    assert {p["interval"] for p in run["inputs"]} == {"day", "hour"}
    hashes = json.loads(written[-1].read_text(encoding="utf-8"))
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
    assert runs[1]["start_state_sha256"] == sha256_file(first_end)
    end = json.loads([p for p in written if p.name.startswith("end_state_")][-1].read_text(encoding="utf-8"))
    assert end["g1"]["missing_dates"] == [(cal.j0 + 2 * DAY).strftime("%Y-%m-%d")]
    assert end["g1"]["current_consecutive"] == 1  # J0 + 2, the date just before this run's own date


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
    _, end = rec.last_end_state(ro)
    inputs = rec.load_inputs(ro, before=cal.j0 + 6 * DAY)
    st = lf.CellState.initial("B", "E0")
    day = cal.d0
    while day <= cal.d0 + 4 * DAY:
        st = lf.step(st, day, inputs.daily, inputs.hourly, cal, now=None).state
        day += DAY
    assert end["cells"]["B/E0"]["cash"] == str(st.cash) and end["cells"]["B/E0"]["quantity"] == str(st.qty)
