"""LT-FWD-02 DDC-20 engine (src/moneylab/backtest/lt_fwd_ddc.py) on synthetic bars and hand-made states."""

import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from moneylab.backtest import lt_fwd as lf
from moneylab.backtest import lt_fwd_ddc as ddc
from moneylab.backtest.data import BarSeries, provenance_for
from moneylab.backtest.vt_m60 import order_rules
from moneylab.domain.bars import Bar

DAY, HOUR = timedelta(days=1), timedelta(hours=1)
CONFIRM = timedelta(seconds=120)
START = datetime(2023, 1, 1, tzinfo=UTC)
R = START + 5 * DAY  # D_0 = 2023-01-06
CAL = lf.Calendar(R)
N = 5 + 366 + 4
P0 = 50_000_000
CRASH = datetime(2023, 1, 15, tzinfo=UTC)  # signal day of the drop (not a month end)
COSTS = lf.costs_for("E0")
RULES = order_rules()


def bars(closes, start=START, skip_days=(), skip_hours=()):
    days, hours = [], []
    for i, c in enumerate(closes):
        t = start + i * DAY
        p = Decimal(c)
        if t not in skip_days:
            days.append(Bar("KRW-BTC", "day", t, p, p, p, p, p, Decimal(1)))
        for h in range(24):
            if t + h * HOUR not in skip_hours:
                hours.append(Bar("KRW-BTC", "hour", t + h * HOUR, p, p, p, p, p, Decimal(1)))
    return days, hours


def series(days, hours):
    return (BarSeries.build(days, provenance_for(days, "synthetic", "test")),
            BarSeries.build(hours, provenance_for(hours, "synthetic", "test")))


def prices(events):
    """P0 every day; from each (signal day, factor) on, P0 x factor."""
    out = []
    for i in range(N):
        t = START + i * DAY
        f = 1.0
        for day, factor in events:
            if t >= day:
                f = factor
        out.append(int(P0 * f))
    return out


FLAT = series(*bars(prices([])))
LOCK_PATH = series(*bars(prices([(CRASH, 0.55)])))
REBOUND_PATH = series(*bars(prices([(CRASH, 0.55), (CRASH + DAY, 0.70)])))


def by_day(records, day):
    return next(r for r in records if r["signal_day"] == day.strftime("%Y-%m-%dT00:00:00Z"))


# --- target and the regular rules ---------------------------------------------------------------------------

def test_target_weight_boundaries():
    h = Decimal(10_000_000)
    assert ddc.target_weight(h, h) == Decimal("0.40")
    # the cap: 2 (E - F) >= 0.40 E <=> E >= 0.8 H / 0.8 = H; just below the peak u < 0.40
    e = Decimal(9_999_000)
    assert ddc.target_weight(e, h) == 2 * (e - Decimal("0.8") * h) / e < Decimal("0.40")
    # E - F = 0.05 E exactly (H 9,500,000, F 7,600,000, E 8,000,000): target 0.10 exactly; one KRW less is 0
    h2, e = Decimal(9_500_000), Decimal(8_000_000)
    assert e - Decimal("0.8") * h2 == Decimal("0.05") * e
    assert ddc.target_weight(e, h2) == Decimal("0.1")
    assert ddc.target_weight(e - Decimal(1), h2) == 0
    # the zero target starts at a decision drawdown above 3/19
    assert ddc.target_weight(h * (1 - Decimal(3) / 19) + Decimal(1), h) > 0
    assert ddc.target_weight(h * (1 - Decimal(3) / 19) - Decimal(1), h) == 0
    assert ddc.target_weight(Decimal(7_000_000), h) == 0  # below the floor


def test_month_end_sell_is_unreachable_and_daily_reduce_wins():
    me = datetime(2023, 1, 31, tzinfo=UTC)
    assert lf.month_end(me)
    for t in [Decimal(x) / 100 for x in range(10, 41)]:
        for w in [Decimal(x) / 100 for x in range(0, 101)]:
            side, rule = ddc.regular_side(t, w, me)
            assert not (rule == ddc.MONTH_END and side == "sell")
    # both 9 and 10 apply: recorded as DAILY_REDUCE (same order)
    assert ddc.regular_side(Decimal("0.20"), Decimal("0.35"), me) == ("sell", ddc.DAILY_REDUCE)
    assert ddc.regular_side(Decimal("0.30"), Decimal("0.10"), me) == ("buy", ddc.MONTH_END)
    assert ddc.regular_side(Decimal("0.30"), Decimal("0.10"), me - DAY) == (None, ddc.NO_ORDER_RULE)


# --- the decision table on hand-made states ------------------------------------------------------------------

DAY_X = datetime(2023, 2, 10, tzinfo=UTC)  # not a month end
ME = datetime(2023, 2, 28, tzinfo=UTC)
PRICE = Decimal(P0)


def state(cash, qty, *, high=Decimal(10_000_000), ddc_state=ddc.ACTIVE_RISK, pending=None, rule=None):
    return ddc.DdcState(ddc.CANDIDATE, "E0", Decimal(cash), qty=Decimal(qty), entry_phase=False, ddc=ddc_state,
                        high=high, pending=pending, pending_rule=rule)


def pending(side, day=DAY_X - DAY, krw=None, quantity=None):
    return lf.Pending(day, side, day + DAY + CONFIRM, day + DAY + timedelta(minutes=59), PRICE,
                      krw=None if krw is None else Decimal(krw), quantity=None if quantity is None else Decimal(quantity))


def decide(st, day=DAY_X, c_d=PRICE, force=None):
    return ddc.decide(st, day, CAL, c_d, day + DAY + CONFIRM, COSTS, RULES, force)


def test_initial_places_the_entry_and_keeps_an_open_one():
    st = ddc.DdcState.initial_ddc("E0")
    out = decide(st)
    assert (out["rule"], out["new"], st.pending.side, st.pending.entry) == (ddc.INITIAL_ENTRY, lf.ORDER, "buy", True)
    assert st.pending.krw == Decimal("4000000.0")
    out = decide(st, DAY_X + DAY)
    assert out["existing"] == lf.KEPT and out["kept"]["reason"] == ddc.INITIAL_PENDING and out["new"] == lf.NO_ORDER


def test_initial_refused_below_the_minimum_order_and_retried():
    st = ddc.DdcState.initial_ddc("E0", Decimal(10_000))  # 40 % = 4,000 KRW < 5,000
    st.high = Decimal(10_000)
    out = decide(st)
    assert out["new"] == lf.REFUSED and st.pending is None and st.ddc == ddc.INITIAL
    assert decide(st, DAY_X + DAY)["new"] == lf.REFUSED


def test_zero_target_keeps_an_open_zero_exit_and_does_not_lock():
    st = state(6_000_000, "0.04", pending=pending("sell", quantity="0.04"), rule=ddc.ZERO_EXIT)
    out = decide(st)  # E = 8,000,000 < floor + 5 %
    assert out["target"] == "0" and out["existing"] == lf.KEPT and out["kept"]["reason"] == ddc.ZERO_EXIT_PENDING
    assert out["rule"] == ddc.ZERO_EXIT and out["new"] == lf.NO_ORDER and st.ddc == ddc.ACTIVE_RISK


def test_zero_target_replaces_another_sell_and_cancels_a_buy():
    st = state(6_000_000, "0.04", pending=pending("sell", quantity="0.01"), rule=ddc.DAILY_REDUCE)
    out = decide(st)
    assert out["cancelled"]["reason"] == ddc.ZERO_EXIT_REPLACE and out["cancelled"]["original_rule"] == ddc.DAILY_REDUCE
    assert out["new"] == lf.ORDER and st.pending.quantity == Decimal("0.04") and st.pending_rule == ddc.ZERO_EXIT
    st = state(6_000_000, "0.04", pending=pending("buy", krw=1_000_000), rule=ddc.MONTH_END)
    out = decide(st)
    assert out["cancelled"]["reason"] == ddc.ZERO_EXIT_CANCEL and out["new"] == lf.ORDER
    assert st.pending.side == "sell" and st.pending_rule == ddc.ZERO_EXIT


def test_positive_target_cancels_an_open_zero_exit():
    st = state(9_000_000, "0.01", pending=pending("sell", quantity="0.01"), rule=ddc.ZERO_EXIT)
    out = decide(st)  # E = 9,500,000, target 0.3158, w 0.0526: no daily reduce, not a month end
    assert out["cancelled"]["reason"] == ddc.TARGET_POSITIVE and out["rule"] == ddc.NO_ORDER_RULE
    assert out["new"] == lf.NO_ORDER and st.pending is None


def test_positive_target_keeps_the_same_direction_and_cancels_otherwise():
    st = state(5_000_000, "0.1", pending=pending("sell", quantity="0.01"), rule=ddc.DAILY_REDUCE)
    out = decide(st)  # E 10,000,000 at the peak: target 0.40, w 0.50 -> daily reduce, same side
    assert out["kept"]["reason"] == ddc.SAME_DIRECTION and out["rule"] == ddc.DAILY_REDUCE
    assert out["kept"]["original_rule"] == ddc.DAILY_REDUCE and st.pending.quantity == Decimal("0.01")
    st = state(6_000_000, "0.08", pending=pending("sell", quantity="0.01"), rule=ddc.DAILY_REDUCE)
    out = decide(st)  # w 0.40 = target: no order
    assert out["cancelled"]["reason"] == ddc.NO_ORDER_OR_OPPOSITE and out["new"] == lf.NO_ORDER


def test_lock_with_no_holding_and_with_a_refused_sale():
    st = state(8_000_000, 0)
    out = decide(st)
    assert (out["rule"], out["new"], st.ddc) == (ddc.ZERO_EXIT, lf.NO_ORDER, ddc.LOCKED)
    assert st.lock["day"] == "2023-02-10T00:00:00Z" and st.lock["quantity"] == "0"
    assert st.lock["remaining_signal_days"] == (CAL.final - DAY_X) // DAY
    assert "control" not in out
    st = state(8_000_000, "0.00005")  # 2,500 KRW of BTC: below the minimum order
    out = decide(st)
    assert (out["new"], st.ddc) == (lf.REFUSED, ddc.LOCKED) and out["control"]["counted"] is True
    # LOCKED: no order afterwards, also with a positive target (E = 8,500,000 > 16/19 H: target 0.1176)
    out = decide(st, DAY_X + DAY, c_d=PRICE * 200)
    assert Decimal(out["target"]) > 0 and out["result"] == lf.TARGET  # PR #86 review 2 MINOR: really positive
    assert out["rule"] == ddc.NO_ORDER_RULE and out["new"] == lf.NO_ORDER and st.ddc == ddc.LOCKED


def test_control_counts_below_half_and_not_at_exactly_half():
    st = state(5_000_000, "0.1")  # w = 0.50 at the peak: 40 % fixed would sell too
    out = decide(st)
    assert out["rule"] == ddc.DAILY_REDUCE and out["control"] == {"weight": "0.5", "counted": False}
    st = state(4_950_000, "0.081")  # E 9,000,000 below the peak: target 0.2222, w 0.45 -> reduce; 40 % would not
    out = decide(st)
    assert out["rule"] == ddc.DAILY_REDUCE and out["control"] == {"weight": "0.45", "counted": True}


def test_month_end_buy_records_the_40pct_counterfactual():
    st = state(9_000_000, 0, high=Decimal(10_000_000))  # target 0.2222, w 0
    out = decide(st, ME)
    assert out["rule"] == ddc.MONTH_END and out["new"] == lf.ORDER
    m = out["month_end_40"]
    assert Decimal(m["b_ddc"]) == st.pending.krw and Decimal(m["b40"]) == Decimal("3600000.0") and m["reduced"]
    # an open ZERO_EXIT is cancelled in the counterfactual too; a kept same-side buy places nothing
    st = state(9_000_000, 0, pending=pending("buy", krw=100_000), rule=ddc.MONTH_END)
    out = decide(st, ME)
    assert out["kept"]["reason"] == ddc.SAME_DIRECTION and out["month_end_40"]["b_ddc"] == "0"
    assert out["month_end_40"]["b40"] == "0"  # the 40 % rule keeps the same open buy as well
    # at the cap there is no counterfactual
    assert "month_end_40" not in decide(state(10_000_000, 0, high=Decimal(10_000_000)), ME)


def test_signal_missing_keeps_the_order_and_the_peak():
    st = state(6_000_000, "0.04", pending=pending("sell", quantity="0.04"), rule=ddc.ZERO_EXIT)
    high = st.high
    out = decide(st, c_d=None)
    assert out["result"] == lf.INPUT_MISSING and out["reason"] == "no_daily_close"
    assert out["kept"]["reason"] == ddc.SIGNAL_MISSING and st.pending is not None and st.high == high
    out = decide(state(20_000_000, 0, high=Decimal(10_000_000)), force="first_decision_check:Q7")
    assert out["result"] == lf.INPUT_MISSING and out["reason"] == "first_decision_check:Q7"


def test_peak_rises_with_the_equity_and_keeps_the_first_date():
    st = state(11_000_000, 0, high=Decimal(10_000_000))
    decide(st)
    assert st.high == Decimal(11_000_000) and st.high_day == DAY_X
    decide(st, DAY_X + DAY)
    assert st.high_day == DAY_X  # the same value again keeps the earlier date


# --- paths ---------------------------------------------------------------------------------------------------

def run(path, until, scenario="E0", capital=lf.CAPITAL):
    return ddc.run_path(ddc.CANDIDATE, scenario, *path, CAL, until=until, capital=capital,
                        costs=lf.costs_for(scenario, lf.FEE_BPS, capital))


def test_entry_then_active_on_the_next_decision():
    st, led, recs = run(FLAT, R + 4 * DAY)
    r0, r1 = recs[0], recs[1]
    assert r0["decision"]["rule"] == ddc.INITIAL_ENTRY and r0["decision"]["new"] == lf.ORDER
    assert r0["strategy_state"]["after"] == ddc.INITIAL and r0["e0_fill"]["status"] == lf.FILLED
    assert r1["strategy_state"]["transitions"] == [{"from": ddc.INITIAL, "to": ddc.ACTIVE_RISK, "step": 1}]
    assert r1["decision"]["rule"] == ddc.NO_ORDER_RULE and st.ddc == ddc.ACTIVE_RISK
    assert r1["decision"]["signal"]["high_day"] == "INIT"  # costs keep E below the initial capital


def test_entry_fill_on_a_signal_missing_day_still_ends_initial():
    path = series(*bars(prices([]), skip_days=(R + DAY,)))
    st, led, recs = run(path, R + 3 * DAY)
    r1 = recs[1]
    assert r1["decision"]["result"] == lf.INPUT_MISSING and r1["decision"]["reason"] == "no_daily_close"
    assert r1["strategy_state"]["transitions"][0]["to"] == ddc.ACTIVE_RISK and r1["strategy_state"]["after"] == ddc.ACTIVE_RISK


def test_crash_exits_in_full_and_locks_with_no_holding():
    st, led, recs = run(LOCK_PATH, CRASH + 10 * DAY)
    rc, rn = by_day(recs, CRASH), by_day(recs, CRASH + DAY)
    assert rc["decision"]["target"] == "0" and rc["decision"]["rule"] == ddc.ZERO_EXIT and rc["decision"]["new"] == lf.ORDER
    assert rc["decision"]["control"]["counted"] is True
    assert rn["decision"]["rule"] == ddc.ZERO_EXIT and rn["decision"]["new"] == lf.NO_ORDER
    assert rn["strategy_state"]["after"] == ddc.LOCKED and st.ddc == ddc.LOCKED and st.qty == 0
    assert st.lock["day"] == "2023-01-16T00:00:00Z"
    later = by_day(recs, CRASH + 5 * DAY)["decision"]
    assert later["rule"] == ddc.NO_ORDER_RULE and later["new"] == lf.NO_ORDER


def test_a_favourable_fill_keeps_the_cell_active_and_month_end_reenters():
    st, led, recs = run(REBOUND_PATH, datetime(2023, 1, 31, tzinfo=UTC))
    rn = by_day(recs, CRASH + DAY)["decision"]
    assert Decimal(rn["target"]) > 0 and rn["rule"] == ddc.NO_ORDER_RULE
    assert by_day(recs, CRASH + DAY)["strategy_state"]["after"] == ddc.ACTIVE_RISK
    me = by_day(recs, datetime(2023, 1, 31, tzinfo=UTC))["decision"]
    assert me["rule"] == ddc.MONTH_END and me["new"] == lf.ORDER and me["month_end_40"]["reduced"] is True


def test_cells_keep_their_own_peaks():
    path = series(*bars(prices([(R + 3 * DAY, 1.2)])))
    cells = {(e, cap): run(path, R + 6 * DAY, e, cap) for e in ("E0", "E1", "E2")
             for cap in (lf.CAPITAL, Decimal(1_000_000))}
    for (e, cap), (st, _, recs) in cells.items():  # each peak is the cell's own (4.1)
        own = [Decimal(r["decision"]["signal"]["equity"]) for r in recs if r["decision"].get("result") == lf.TARGET]
        assert st.high == max([cap, *own]) and st.high_day is not None
    assert cells[("E0", lf.CAPITAL)][0].high != cells[("E1", lf.CAPITAL)][0].high
    assert cells[("E0", Decimal(1_000_000))][0].high < Decimal(1_000_000) * 2


def test_small_capital_crash_refuses_the_full_sale_and_locks_with_a_remainder():
    st, led, recs = run(LOCK_PATH, CRASH + 3 * DAY, capital=Decimal(20_000))
    d = by_day(recs, CRASH)["decision"]
    assert d["new"] == lf.REFUSED and st.ddc == ddc.LOCKED and st.qty > 0 and st.lock["quantity"] == str(st.qty)


def test_exit_plan_cancels_an_open_order_with_virtual_exit():
    day = CAL.final
    st = state(6_000_000, "0.08", pending=pending("sell", day=day - DAY, quantity="0.01"), rule=ddc.DAILY_REDUCE)
    st = replace(st, last_day=day - DAY, last_price=PRICE)
    r = ddc.step(st, day, *FLAT, CAL, now=None)
    dec = r.records["decision"]
    assert dec["result"] == lf.EXIT_PLAN and dec["rule"] == ddc.EXIT_PLAN_RULE
    assert dec["cancelled"]["reason"] == ddc.VIRTUAL_EXIT_CANCEL and dec["cancelled"]["original_rule"] == ddc.DAILY_REDUCE
    assert r.state.terminal == {"status": lf.LIQUIDATED} and r.state.progress == lf.TERMINAL


def test_exit_day_equity_does_not_enter_the_peak():
    st = state(5_000_000, "0.1")
    st = replace(st, last_day=CAL.final - DAY, last_price=PRICE)
    high_path = series(*bars([P0 * 3] * N))
    r = ddc.step(st, CAL.final, *high_path, CAL, now=None)
    assert r.state.high == st.high and r.state.high_day is None and "signal" not in r.records["decision"]


def test_a_searching_entry_resolved_on_a_signal_missing_day():
    days, hours = bars(prices([]), skip_days=(R + DAY,))
    late = R + DAY  # the entry's fill bars arrive only after the first run
    now0 = R + DAY + timedelta(hours=2, minutes=20)
    first = _visible(days, [b for b in hours if b.start_utc < late], now0)
    r0 = ddc.step(ddc.DdcState.initial_ddc("E0"), R, *first, CAL, now=now0)
    assert r0.records["e0_fill"]["status"] == lf.SEARCHING and r0.state.ddc == ddc.INITIAL
    now = R + 2 * DAY + timedelta(hours=2, minutes=20)
    r1 = ddc.step(r0.state, R + DAY, *_visible(days, hours, now), CAL, now=now)
    assert r1.records["resolutions"][0]["status"] == lf.FILLED
    assert r1.records["decision"]["result"] == lf.INPUT_MISSING
    assert r1.records["strategy_state"]["transitions"] == [{"from": ddc.INITIAL, "to": ddc.ACTIVE_RISK, "step": 1}]


def test_locked_cell_runs_the_exit_plan():
    st = state(8_000_000, "0.00005", ddc_state=ddc.LOCKED)
    st = replace(st, last_day=CAL.final - DAY, last_price=PRICE)
    r = ddc.step(st, CAL.final, *FLAT, CAL, now=None)
    assert r.records["decision"]["rule"] == ddc.EXIT_PLAN_RULE and r.state.terminal["status"] == lf.UNLIQUIDATED


def test_force_missing_on_d0_retries_the_entry_next_day():
    st = ddc.DdcState.initial_ddc("E0")
    r = ddc.step(st, R, *FLAT, CAL, now=None, force_missing="first_decision_check:Q6")
    assert r.records["decision"]["result"] == lf.INPUT_MISSING and r.state.pending is None
    r2 = ddc.step(r.state, R + DAY, *FLAT, CAL, now=None)
    assert r2.records["decision"]["rule"] == ddc.INITIAL_ENTRY and r2.records["decision"]["new"] == lf.ORDER


def test_risk_watch_names_ddc_e0_only_and_waits_for_the_first_weekly_check():
    for strategy, scenario, pending_ in (("DDC", "E0", True), ("DDC", "E1", False), ("B2", "E0", False)):
        st = (ddc.DdcState.initial_ddc(scenario) if strategy == "DDC"
              else lf.CellState(strategy, scenario, lf.CAPITAL))
        ddc.watch(st, Decimal(10_000_000), R + DAY + HOUR, CAL)
        ddc.watch(st, Decimal(6_500_000), R + 2 * DAY + HOUR, CAL)
        assert (st.risk == lf.RISK_STOP_PENDING) is pending_
        if pending_:  # exceeded Sunday 2023-01-08; the next Monday 01-09 has only 3 daily buckets since D_0
            assert st.risk_check == "2023-01-16T00:00:00Z" == lf.utc_iso(ddc.first_weekly_monday(CAL))


def test_scheduled_check_dates():
    assert ddc.first_weekly_monday(CAL) == datetime(2023, 1, 16, tzinfo=UTC)  # D_0 Friday 01-06 + 7 d -> Monday
    assert ddc.scheduled_check(CAL, datetime(2023, 1, 13, 1, tzinfo=UTC)) == "2023-01-16T00:00:00Z"
    assert ddc.scheduled_check(CAL, datetime(2023, 1, 16, 1, tzinfo=UTC)) == "2023-01-23T00:00:00Z"
    assert ddc.scheduled_check(CAL, CAL.j0 + 362 * DAY + HOUR) == "final"
    wed = lf.Calendar(datetime(2027, 1, 6, tzinfo=UTC))  # the reviewer's case: D_0 Wednesday, exceeded Friday
    assert ddc.scheduled_check(wed, datetime(2027, 1, 8, 1, tzinfo=UTC)) == "2027-01-18T00:00:00Z"


def test_end_state_documents_round_trip():
    st, _, _ = run(REBOUND_PATH, datetime(2023, 1, 31, tzinfo=UTC))
    doc = json.loads(json.dumps(ddc.state_to_doc(st)))
    assert ddc.state_from_doc(doc) == st
    locked, _, _ = run(LOCK_PATH, CRASH + 3 * DAY)
    assert ddc.state_from_doc(json.loads(json.dumps(ddc.state_to_doc(locked)))) == locked
    b2, _, _ = ddc.run_path("B2", "E0", *FLAT, CAL, until=R + 3 * DAY)
    assert ddc.state_from_doc(json.loads(json.dumps(ddc.state_to_doc(b2)))) == b2
    bad = ddc.state_to_doc(st)
    del bad["ddc"]
    with pytest.raises(ddc.DdcError):
        ddc.state_from_doc(bad)


def _visible(days, hours, now):
    return series([b for b in days if b.end_utc + CONFIRM <= now],
                  [b for b in hours if now - 4 * DAY <= b.start_utc and b.end_utc + CONFIRM <= now])


@pytest.mark.parametrize("strategy", ["DDC", "B2", "B3"])
def test_daily_runs_from_end_states_match_the_final_ledger(strategy):
    raw = bars(prices([(CRASH, 0.55), (CRASH + DAY, 0.70)]))
    last = datetime(2023, 2, 3, tzinfo=UTC)
    for scenario in ("E0", "E1", "E2"):
        _, final_led, final = ddc.run_path(strategy, scenario, *series(*raw), CAL, until=last)
        st = ddc.initial_state(strategy, scenario)
        daily = []
        day = R
        while day <= last:
            now = day + DAY + timedelta(hours=2, minutes=20)  # the LT-FWD-02 record run (9.2)
            r = ddc.step_cell(st, day, *_visible(*raw, now), CAL, now=now)
            daily.append(r.records)
            st = ddc.state_from_doc(json.loads(json.dumps(ddc.state_to_doc(r.state))))
            day += DAY
        for a, b in zip(daily, final):
            assert a["decision"] == b["decision"]
            assert a["measure"] == b["measure"]
            if strategy == "DDC":
                assert {k: a["strategy_state"][k] for k in ("after", "high", "high_day", "lock")} == {
                    k: b["strategy_state"][k] for k in ("after", "high", "high_day", "lock")}
        fills_daily = [(f["order"], f["fill_time"], f["exec_price"]) for r in daily for f in r["fills_booked"]]
        fills_final = [(f["order"], f["fill_time"], f["exec_price"]) for r in final for f in r["fills_booked"]]
        assert sorted(map(str, fills_daily)) == sorted(map(str, fills_final))


def test_full_year_flat_path_ends_liquidated():
    st, led, recs = ddc.run_path(ddc.CANDIDATE, "E0", *FLAT, CAL)
    assert len(recs) == 365 and len(led.daily) == 365
    assert recs[-1]["decision"]["rule"] == ddc.EXIT_PLAN_RULE and st.terminal == {"status": lf.LIQUIDATED}
    assert st.ddc == ddc.ACTIVE_RISK and st.progress == lf.TERMINAL


def test_prereg_hash_is_the_frozen_document():
    import hashlib
    from pathlib import Path
    text = (Path(__file__).resolve().parents[1] / ddc.PREREG_PATH).read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(text).hexdigest() == ddc.PREREG_SHA256
