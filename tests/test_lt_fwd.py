"""LT-FWD-01 study engine (src/moneylab/backtest/lt_fwd.py) on synthetic bars."""

import json
import math
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from moneylab.backtest import lt_fwd as lf
from moneylab.backtest import vt_m60 as vt
from moneylab.backtest.data import BarSeries, provenance_for
from moneylab.domain.bars import Bar

DAY, HOUR = timedelta(days=1), timedelta(hours=1)
START = datetime(2022, 1, 1, tzinfo=UTC)
CONFIRM = timedelta(seconds=120)


def bars(closes, start=START, skip_hours=(), skip_days=()):
    days, hours = [], []
    for i, c in enumerate(closes):
        t = start + i * DAY
        p = Decimal(c)
        if t not in skip_days:
            days.append(Bar("KRW-BTC", "day", t, p, p, p, p, p, Decimal(1)))
        for h in range(24):
            s = t + h * HOUR
            if s not in skip_hours:
                hours.append(Bar("KRW-BTC", "hour", s, p, p, p, p, p, Decimal(1)))
    return days, hours


def series(days, hours):
    return (BarSeries.build(days, provenance_for(days, "synthetic", "test")),
            BarSeries.build(hours, provenance_for(hours, "synthetic", "test")))


_SEEN: dict = {}


def visible(days, hours, now):
    """What a run at `now` can have collected: bars confirmed (end + 120 s) by then. A run needs only the last
    few days of hourly bars (fills, measurement); older ones are left out to keep the series small."""
    key = (id(days), id(hours), now)
    if key not in _SEEN:
        _SEEN.clear() if len(_SEEN) > 2000 else None
        _SEEN[key] = series([b for b in days if b.end_utc + CONFIRM <= now],
                            [b for b in hours if now - 4 * DAY <= b.start_utc and b.end_utc + CONFIRM <= now])
    return _SEEN[key]


def path(n, start=50_000_000, drift=0.002, swing=0.03, period=37):
    out, p = [], float(start)
    for i in range(n):
        p *= math.exp(drift + swing * math.sin(i * 2 * math.pi / period))
        out.append(int(p))
    return out


R = START + 260 * DAY
CAL = lf.Calendar(R)
N = 260 + 366 + 4
YEAR = bars(path(N))
YEAR_SERIES = series(*YEAR)


# --- calendar -------------------------------------------------------------------------------------------------

def test_calendar_dates_follow_the_preregistration():
    assert CAL.j0 == R + DAY and CAL.d0 == R
    assert CAL.last_regular == CAL.j0 + 362 * DAY and CAL.final == CAL.j0 + 363 * DAY
    assert CAL.k(CAL.d0) == 0 and CAL.k(CAL.final) == 364
    assert lf.MEASURE.ref_time(CAL.d0) == CAL.j0 + HOUR  # M_0 = J0 01:00 UTC
    assert lf.MEASURE.ref_time(CAL.final) == CAL.j0 + 364 * DAY + HOUR  # M_364


def test_scheduled_check_is_the_next_monday_or_final():
    t = datetime(2023, 3, 1, 1, tzinfo=UTC)  # a Wednesday
    assert CAL.scheduled_check(t) == "2023-03-06T00:00:00Z"
    monday = datetime(2023, 3, 6, 1, tzinfo=UTC)
    assert CAL.scheduled_check(monday) == "2023-03-13T00:00:00Z"
    assert CAL.scheduled_check(CAL.j0 + 364 * DAY + HOUR) == "final"  # M_364: no Monday before J0 + 365


def test_month_end():
    assert lf.month_end(datetime(2023, 1, 31, tzinfo=UTC)) and lf.month_end(datetime(2024, 2, 29, tzinfo=UTC))
    assert not lf.month_end(datetime(2023, 1, 30, tzinfo=UTC))


# --- deciders -------------------------------------------------------------------------------------------------

def _view(closes, day):
    d, h = series(*bars(closes))
    return lf.AsOfView(d, day + DAY + CONFIRM, horizon=day + 2 * DAY, confirm_delay=CONFIRM)


def test_a_decides_only_on_d0_and_month_ends():
    closes = [100] * 230 + [200] * 40
    st = lf.CellState.initial("A", "E0")
    cal = lf.Calendar(START + 240 * DAY)
    mid = START + 250 * DAY
    assert not lf.month_end(mid)
    assert lf.decide_a(_view(closes, mid), mid, cal, Decimal(0), True, st).result == lf.NOT_DECISION_DAY
    d = lf.decide_a(_view(closes, cal.d0), cal.d0, cal, Decimal(0), True, st)
    assert (d.result, d.target, d.side, d.rule, d.signal["signal"]) == (lf.TARGET, Decimal("0.5"), "buy", "enter", 1)


def test_a_signal_is_zero_on_equality_and_missing_with_a_gap():
    closes = [100] * 260
    cal = lf.Calendar(START + 250 * DAY)
    st = lf.CellState.initial("A", "E0")
    d = lf.decide_a(_view(closes, cal.d0), cal.d0, cal, Decimal(0), True, st)
    assert d.signal["signal"] == 0 and d.target == 0 and d.side is None
    days, hours = bars(closes, skip_days=(START + 200 * DAY,))
    dd, _ = series(days, hours)
    view = lf.AsOfView(dd, cal.d0 + DAY + CONFIRM, horizon=cal.d0 + 2 * DAY, confirm_delay=CONFIRM)
    assert lf.decide_a(view, cal.d0, cal, Decimal(0), True, st).result == lf.INPUT_MISSING


def test_a_adjusts_only_beyond_the_band():
    closes = [100] * 230 + [200] * 40
    cal = lf.Calendar(START + 240 * DAY)
    st = lf.CellState.initial("A", "E0")
    v = _view(closes, cal.d0)
    assert lf.decide_a(v, cal.d0, cal, Decimal("0.41"), False, st).side is None
    assert lf.decide_a(v, cal.d0, cal, Decimal("0.40"), False, st).side == "buy"


def test_b_target_cap_and_asymmetric_rules():
    calm = [100] * 100
    cal = lf.Calendar(START + 90 * DAY)
    st = lf.CellState.initial("B", "E0")
    day = START + 95 * DAY
    assert not lf.month_end(day)
    d = lf.decide_b(_view(calm, day), day, cal, Decimal(0), True, st)
    assert (d.target, d.side, d.rule, d.signal["capped"]) == (Decimal("0.30"), "buy", "cash_entry", False)
    assert lf.decide_b(_view(calm, day), day, cal, Decimal("0.15"), False, st).side is None  # no mid-month increase
    assert lf.decide_b(_view(calm, day), day, cal, Decimal("0.40"), False, st).side == "sell"
    assert lf.decide_b(_view(calm, day), day, cal, Decimal("0.39"), False, st).side is None
    wild = [100 * (2 if i % 2 else 1) for i in range(100)]
    d = lf.decide_b(_view(wild, day), day, cal, Decimal("0.30"), False, st)
    assert d.signal["capped"] and d.target < Decimal("0.30") and d.side == "sell" and d.rule == "daily_sell"


def test_b_month_end_increase():
    calm = [100] * 100
    cal = lf.Calendar(START + 80 * DAY)
    st = lf.CellState.initial("B", "E0")
    day = datetime(2022, 3, 31, tzinfo=UTC)
    d = lf.decide_b(_view(calm, day), day, cal, Decimal("0.15"), False, st)
    assert (d.side, d.rule) == ("buy", "month_end_adjust")


def test_b2_enters_once_then_holds():
    st = lf.CellState.initial("B2", "E0")
    dec = lf.DECIDERS["B2"]
    assert dec(None, CAL.d0, CAL, Decimal(0), True, st).side == "buy"
    st.entry_phase = False
    assert dec(None, CAL.d0, CAL, Decimal("0.2"), False, st).side is None


# --- the step against VT-M60 ----------------------------------------------------------------------------------

def test_vt_reference_path_equals_vt_m60_simulate():
    closes = path(N)
    d, h = series(*bars(closes))
    st, led, recs = lf.run_path("VT", "E0", d, h, CAL)
    targets = vt.compute_targets(d, CAL.d0, CAL.last_regular, "vt", lf.VT_TARGET_VOL)
    # the synthetic dates lie in the VT-M60 development sample, so simulate_vt accepts them as they are
    ref = vt.simulate_vt(d, h, vt.VtConfig(CAL.d0, CAL.last_regular, lf.CAPITAL, lf.costs_for("E0")), targets)
    assert [(t.fill_time, t.side, t.quantity, t.cash_after) for t in led.trades] == [
        (t.fill_time, t.side, t.quantity, t.cash_after) for t in ref.ledger.trades]
    assert [Decimal(r["measure"]["equity"]) for r in recs] == [x.equity for x in ref.ledger.daily]
    assert st.terminal == {"status": lf.LIQUIDATED} and ref.terminal["status"] == vt.TERMINAL_LIQUIDATED


@pytest.mark.parametrize("strategy", lf.STRATEGIES)
@pytest.mark.parametrize("scenario", lf.SCENARIOS_DAILY)
def test_daily_runs_reproduce_the_final_ledger(strategy, scenario):
    days, hours = YEAR
    full_d, full_h = YEAR_SERIES
    final_st, _, final_recs = lf.run_path(strategy, scenario, full_d, full_h, CAL)
    st = lf.CellState.initial(strategy, scenario)
    day = CAL.d0
    daily_recs = []
    while day <= CAL.final:
        now = day + DAY + timedelta(hours=1, minutes=5)
        d, h = visible(days, hours, now)
        r = lf.step(st, day, d, h, CAL, now=now)
        daily_recs.append(r.records)
        st = lf.state_from_doc(json.loads(json.dumps(lf.state_to_doc(r.state))))  # through the end-state file
        day += DAY
    # day by day: the same decisions, measurements and booked fills (bar, price, cost and kind) as the final
    # ledger; only when a fill is recorded differs (SEARCHING, then a later resolution)
    assert [r["decision"] for r in daily_recs] == [r["decision"] for r in final_recs]
    assert [r["measure"] for r in daily_recs] == [r["measure"] for r in final_recs]

    def fills(recs):
        return sorted((b for r in recs for b in r["fills_booked"]), key=lambda b: (b["fill_time"], b["kind"]))
    assert fills(daily_recs) == fills(final_recs)
    assert lf.state_to_doc(st) | {"logcum": 0, "peak": 0, "mdd": 0, "prev_equity": 0} == \
        lf.state_to_doc(final_st) | {"logcum": 0, "peak": 0, "mdd": 0, "prev_equity": 0}
    assert st.cash == final_st.cash and st.qty == final_st.qty
    assert math.isclose(st.mdd, final_st.mdd, rel_tol=0, abs_tol=1e-12)
    assert final_recs[-1]["status"]["progress"] == lf.TERMINAL


def test_missing_e0_bar_is_searching_then_substituted_by_the_next_run():
    closes = [100] * 230 + [200] * 400
    days, hours = bars(closes)
    cal = lf.Calendar(START + 240 * DAY)
    gone = cal.d0 + DAY  # E0 bar of D_0's order: [J0 00:00, 01:00)
    late_hours = [b for b in hours if b.start_utc != gone]
    st = lf.CellState.initial("A", "E0")
    now = cal.d0 + DAY + timedelta(hours=1, minutes=5)
    r = lf.step(st, cal.d0, *visible(days, late_hours, now), cal, now=now)
    assert r.records["decision"]["new"] == lf.ORDER and r.records["e0_fill"]["status"] == lf.SEARCHING
    assert r.records["measure"]["status"] == lf.FALLBACK and r.state.pending is not None
    now2 = now + DAY
    r2 = lf.step(r.state, cal.d0 + DAY, *visible(days, late_hours, now2), cal, now=now2)
    res = r2.records["resolutions"]
    assert [x["status"] for x in res] == [lf.SUBSTITUTED]
    assert res[0]["fill"]["fill_bar_start"] == lf.utc_iso(gone + HOUR)
    full = lf.run_path("A", "E0", *series(days, late_hours), cal)[0]
    st2 = r2.state
    day = cal.d0 + 2 * DAY
    while day <= cal.final:
        n = day + DAY + timedelta(hours=1, minutes=5)
        st2 = lf.step(st2, day, *visible(days, late_hours, n), cal, now=n).state
        day += DAY
    assert (st2.cash, st2.qty) == (full.cash, full.qty)


def test_late_scheduled_bar_fills_as_filled_on_resolution():
    closes = [100] * 230 + [200] * 30
    days, hours = bars(closes)
    cal = lf.Calendar(START + 240 * DAY)
    gone = cal.d0 + DAY
    st = lf.CellState.initial("A", "E0")
    now = cal.d0 + DAY + timedelta(hours=1, minutes=5)
    r = lf.step(st, cal.d0, *visible(days, [b for b in hours if b.start_utc not in (gone, gone + HOUR)], now), cal,
                now=now)
    assert r.records["e0_fill"]["status"] == lf.SEARCHING
    now2 = now + DAY
    r2 = lf.step(r.state, cal.d0 + DAY, *visible(days, hours, now2), cal, now=now2)
    assert r2.records["resolutions"][0]["status"] == lf.FILLED


def test_decisions_do_not_see_bars_after_the_information_limit():
    closes = [100] * 230 + [200] * 30
    days, hours = bars(closes)
    cal = lf.Calendar(START + 240 * DAY)
    st = lf.CellState.initial("A", "E0")
    d, h = series(days, hours)
    late = lf.step(st, cal.d0, d, h, cal, now=cal.d0 + 5 * DAY)
    now = cal.d0 + DAY + timedelta(hours=1, minutes=5)
    on_time = lf.step(st, cal.d0, *visible(days, hours, now), cal, now=now)
    assert late.records["decision"] == on_time.records["decision"]


def test_run_before_the_decision_time_is_refused():
    d, h = series(*bars([100] * 260))
    cal = lf.Calendar(START + 240 * DAY)
    with pytest.raises(lf.LtFwdError):
        lf.step(lf.CellState.initial("A", "E0"), cal.d0, d, h, cal, now=cal.d0 + DAY)


def test_steps_must_be_consecutive():
    d, h = series(*bars([100] * 260))
    cal = lf.Calendar(START + 240 * DAY)
    with pytest.raises(lf.LtFwdError):
        lf.step(lf.CellState.initial("A", "E0"), cal.d0 + DAY, d, h, cal, now=None)


def test_risk_watch_sets_pending_above_thirty_percent():
    closes = [100] * 70 + [100 * 0.97 ** i for i in range(1, 200)]
    days, hours = bars([int(c * 1000) for c in closes])
    cal = lf.Calendar(START + 70 * DAY)

    class Wide(lf.Calendar):
        @property
        def final(self):
            return self.d0 + 150 * DAY
    wide = Wide(cal.r_day)
    st = lf.CellState.initial("B2", "E0")
    st.strategy = "A"  # a candidate holding 100 %: the watch only runs for A and B
    d, h = series(days, hours)
    day = wide.d0
    seen = None
    while day < wide.d0 + 60 * DAY:
        r = lf.step(st, day, d, h, wide, now=None, decider=lf.DECIDERS["B2"])
        st = r.state
        if st.risk == lf.RISK_STOP_PENDING and seen is None:
            seen = r.records["status"]
        day += DAY
    assert seen is not None and seen["scheduled_check"].endswith("T00:00:00Z")
    assert st.mdd > lf.RISK_STOP_MDD and st.progress == lf.ACTIVE


def test_end_state_round_trips():
    st = lf.CellState.initial("B2", "E1")
    st.pending = lf.Pending(CAL.d0, "buy", CAL.d0 + DAY, CAL.d0 + DAY + HOUR, Decimal("123.4"), krw=Decimal(5),
                            entry=True, attempt_day=CAL.d0, deadline=CAL.d0 + 2 * DAY)
    assert lf.state_to_doc(lf.state_from_doc(lf.state_to_doc(st))) == lf.state_to_doc(st)


# --- review 1 regressions --------------------------------------------------------------------------------------

def test_b_cap_comparison_is_exact_at_two_thirds():
    from decimal import localcontext
    with localcontext() as ctx:
        ctx.prec = 50
        above = Decimal("0." + "6" * 49 + "7")  # > 2/3, but above * 3 rounds to exactly 2 at 50 digits
        assert above * 3 == 2
    below = Decimal("0." + "6" * 50)
    assert lf.b_capped(above) and not lf.b_capped(below) and not lf.b_capped(Decimal(0))


def test_a_run_never_books_a_bar_it_could_not_have_seen():
    days, hours = YEAR
    full_d, full_h = YEAR_SERIES  # every bar, deliberately not filtered to the run time
    st = lf.CellState.initial("B2", "E1")
    now = CAL.d0 + DAY + timedelta(hours=1, minutes=5)
    r = lf.step(st, CAL.d0, full_d, full_h, CAL, now=now)
    assert r.records["decision"]["new"] == lf.ORDER
    assert r.records["fill"]["status"] == lf.SEARCHING and not r.records["fills_booked"]  # 02:00 bar not seen
    r2 = lf.step(r.state, CAL.d0 + DAY, full_d, full_h, CAL, now=now + DAY)
    assert r2.records["resolutions"][0]["status"] == lf.FILLED


def test_carried_order_resolved_later_keeps_its_carried_kind():
    closes = [100] * 230 + [200] * 400
    days, hours = bars(closes)
    cal = lf.Calendar(START + 240 * DAY)
    st = lf.CellState.initial("B2", "E1")
    st.pending = lf.Pending(cal.d0 - DAY, "buy", cal.d0 + CONFIRM, cal.d0 + timedelta(hours=1), Decimal(100),
                            krw=Decimal(1_000_000), entry=True)
    st.last_day = cal.d0 - DAY
    st.entry_phase = True
    now = cal.d0 + DAY + timedelta(hours=1, minutes=5)
    cal2 = lf.Calendar(cal.d0 - DAY)
    r = lf.step(st, cal.d0, *visible(days, hours, now), cal2, now=now)
    assert r.records["fill"]["status"] == lf.SEARCHING
    r2 = lf.step(r.state, cal.d0 + DAY, *visible(days, hours, now + DAY), cal2, now=now + DAY)
    assert r2.records["resolutions"][0]["fill"]["kind"] == "next_reference_primary"


def test_flat_exit_states_quantity_zero_and_reason():
    full_d, full_h = YEAR_SERIES
    _, _, recs = lf.run_path("B3", "E0", full_d, full_h, CAL)
    dec = recs[-1]["decision"]
    assert dec["result"] == lf.EXIT_PLAN and dec["exit_quantity"] == "0" and dec["reason"] == "no_holding"
    assert recs[-1]["status"]["change"]["reason"] == "final_record_date"


def test_refused_liquidation_is_recorded_as_refused():
    # review 3 MINOR-01: a holding below the minimum order at the exit is a refused plan, not a flat book
    full_d, full_h = YEAR_SERIES
    st = lf.CellState.initial("B2", "E0")
    st.qty, st.last_day = Decimal("0.00000001"), CAL.final - DAY
    r = lf.step(st, CAL.final, full_d, full_h, CAL, now=None)
    dec, fill = r.records["decision"], r.records["e0_fill"]
    assert dec["result"] == lf.EXIT_PLAN and dec["new"] == lf.REFUSED and dec["refused"]
    assert fill["status"] == lf.NO_ORDER_DUE and fill["reason"] == dec["refused"]
    assert r.state.terminal["status"] == lf.UNLIQUIDATED


def test_risk_and_final_date_on_one_measurement_keep_both_reasons():
    # review 3 MINOR-03: the first exceedance at M_364 records both transitions
    full_d, full_h = YEAR_SERIES
    st = lf.CellState.initial("A", "E0")
    st.last_day, st.peak, st.prev_equity = CAL.final - DAY, 1.0, float(lf.CAPITAL)
    r = lf.step(st, CAL.final, full_d, full_h, CAL, now=None)
    assert (r.state.progress, r.state.risk) == (lf.TERMINAL, lf.RISK_STOP_PENDING)
    assert r.records["status"]["change"]["reason"] == "e0_daily_mdd_above_30pct+final_record_date"


def test_measurement_without_any_price_is_null_not_zero():
    closes = [100] * 230 + [200] * 400
    days, hours = bars(closes)
    cal = lf.Calendar(START + 240 * DAY)
    late = [b for b in hours if b.start_utc >= cal.d0 + DAY + timedelta(hours=1)]  # nothing ends by M_0
    st = lf.CellState.initial("B2", "E0")
    st.qty = Decimal("0.5")
    r = lf.step(st, cal.d0, *series(days, late), cal, now=None)
    m = r.records["measure"]
    assert m["mark_price"] is None and m["equity"] is None and m["weight"] is None and m["reason"] == "no_price"
    assert r.state.prev_equity is None and r.state.logcum == 0.0


def test_peak_time_is_kept_and_round_trips():
    full_d, full_h = YEAR_SERIES
    st, _, recs = lf.run_path("B2", "E0", full_d, full_h, CAL)
    eq = [float(r["measure"]["equity"]) for r in recs]
    best = max(range(len(eq)), key=lambda i: (eq[i], -i))
    assert st.peak_time == datetime.fromisoformat(recs[best]["measure"]["time"].replace("Z", "+00:00"))
    assert lf.state_from_doc(json.loads(json.dumps(lf.state_to_doc(st)))).peak_time == st.peak_time


def test_every_candidate_record_of_a_year_passes_the_g1_check():
    from moneylab.providers.upbit import lt_fwd_recorder as rec
    full_d, full_h = YEAR_SERIES
    for strategy in lf.CANDIDATES:
        _, _, recs = lf.run_path(strategy, "E0", full_d, full_h, CAL)
        assert [i for i, r in enumerate(recs) if rec.candidate_problems(r, strategy)] == []
        assert recs[-1]["decision"]["result"] == lf.EXIT_PLAN
    # the exit bar missing: NO_ORDER_DUE with the reason, still complete
    days, hours = YEAR
    exit_bar = CAL.final + DAY
    d, h = series(days, [b for b in hours if b.start_utc != exit_bar])
    _, _, recs = lf.run_path("A", "E0", d, h, CAL)
    assert recs[-1]["e0_fill"] == {"status": lf.NO_ORDER_DUE, "reason": "exit_bar_missing"}
    assert rec.candidate_problems(recs[-1], "A") == []
