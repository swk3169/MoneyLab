"""ORDER-CONSTRAINT-01 loop and report tests L1-L7, R1-R5 (with ERRATA-001 E1, E2).
SYNTHETIC / NOT_EVIDENCE / NOT_LIVE_READY.

All price paths below are synthetic test inputs chosen so the state transitions can be computed by
hand; they are not BTC prices or market observations. Expected values are hand-calculated literals.
dayN = 2020-01-01 00:00 UTC + N days. Signal day D: decision D+1 00:02, order D+1 00:59, fill at the
close of hour [00:00, 01:00) of D+1, fill and valuation time D+1 01:00 (scenario E0).
"""

from __future__ import annotations

import ast
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest
from backtest_helpers import DAY, HOUR, T0, daily_bars, flat_bar, hourly_bars, series

from moneylab.backtest import constrained_run, order_rules, portfolio
from moneylab.backtest.constrained_run import (
    C_NONPOSITIVE,
    DUST_AT_END,
    DUST_CARRIED_INTO_POSITION,
    DUST_FROM_MIN_ORDER_REFUSAL,
    FLAT,
    FLAT_WITH_DUST,
    INVALID,
    LONG,
    MDD_LABELS,
    MODEL_VALUE_NOT_REALIZABLE,
    NONPOSITIVE_REASON,
    ROUND_TRIPS_NOT_PAIRED_DUST,
    AccountRow,
    DustEvent,
    RefusedOrder,
    compare,
    opex_cumulative,
    simulate_constrained,
)
from moneylab.backtest.costs import CostModel
from moneylab.backtest.ledger import UnfilledRow
from moneylab.backtest.order_rules import (
    DOC_PUBLIC,
    SYNTHETIC_TEST,
    InputError,
    OrderRules,
    RuleValue,
)
from moneylab.backtest.portfolio import RunConfig, evaluation_boundary

D = Decimal
DOC_SRC = "https://docs.upbit.com/kr/docs/krw-market-info updatedAt 2026-05-04"
ZERO = CostModel.scenario(0, 0, 0)
SRC = Path(__file__).resolve().parents[1] / "src" / "moneylab" / "backtest"


def day(n: int) -> datetime:
    return T0 + n * DAY


def at(n: int, hour: int = 0, minute: int = 0) -> datetime:
    return T0 + n * DAY + timedelta(hours=hour, minutes=minute)


def rules(step: str) -> OrderRules:
    return OrderRules(RuleValue(D(5000), DOC_PUBLIC, DOC_SRC), RuleValue(D(step), SYNTHETIC_TEST, "synthetic test value"),
                      RuleValue(D(1000), DOC_PUBLIC, DOC_SRC))


def market(closes, days: int, price_of):
    return series(daily_bars(closes)), series(hourly_bars(days, lambda d, h: D(price_of(d))))


# --- markets --------------------------------------------------------------------------------------

def l1_market():
    # M20: D20 101 > 100 -> 1, D21 100 -> 0, D22 101 -> 1, D23 100 -> 0
    return market([100] * 20 + [101, 100, 101, 100], 26,
                  lambda d: 50000000 if d <= 21 else {22: 55000000, 23: 44000000}.get(d, 40000000))


def e1_market():
    # ERRATA-001 E1: M20 D20 1, D21 0, D22 0, D23 1, D24 0
    return market([100] * 20 + [101, 100, 100, 101, 100], 27,
                  lambda d: 4000000 if d <= 21 else 2400000 if d <= 23 else 3000000)


def l7_market():
    # ERRATA-001 E2 L7: one buy at 4,000,000, virtual exit at 2,400,000
    return market([100] * 20 + [101], 23, lambda d: 4000000 if d <= 21 else 2400000)


def e1_config(last: int = 24, cash: int = 14000) -> RunConfig:
    return RunConfig("M20", day(20), day(last), D(cash), ZERO)


# --- L1 exact case, A and B -----------------------------------------------------------------------

L1_TRADES = [
    ("buy", day(20), at(21, 0, 2), at(21, 0, 59), at(21, 1), at(21), D("0.02"), D(1000000), D(0), D(0), D("0.02")),
    ("sell", day(21), at(22, 0, 2), at(22, 0, 59), at(22, 1), at(22), D("0.02"), D(0), D(1100000), D("0.02"), D(0)),
    ("buy", day(22), at(23, 0, 2), at(23, 0, 59), at(23, 1), at(23), D("0.025"), D(1100000), D(0), D(0), D("0.025")),
    ("sell", day(23), at(24, 0, 2), at(24, 0, 59), at(24, 1), at(24), D("0.025"), D(0), D(1000000), D("0.025"), D(0)),
]
L1_DAILY = [
    (at(21, 1), D(50000000), D(0), D("0.02"), D(1000000)),
    (at(22, 1), D(55000000), D(1100000), D(0), D(1100000)),
    (at(23, 1), D(44000000), D(0), D("0.025"), D(1100000)),
    (at(24, 1), D(40000000), D(1000000), D(0), D(1000000)),
    (at(25, 1), D(40000000), D(1000000), D(0), D(1000000)),
]


def trade_tuples(ledger):
    return [(t.side, t.day, t.signal_time, t.order_time, t.fill_time, t.fill_bar_start, t.quantity, t.cash_before,
             t.cash_after, t.qty_before, t.qty_after) for t in ledger.trades]


def daily_tuples(ledger):
    return [(r.ref_time, r.price, r.cash, r.quantity, r.equity) for r in ledger.daily]


def test_l1_exact_case_a_and_b_match_hand_values():
    daily, hourly = l1_market()
    config = RunConfig("M20", day(20), day(23), D(1000000), ZERO)
    b_ = evaluation_boundary(config)
    assert (b_.g_start, b_.g_end, b_.first_ref, b_.valuation_end) == (day(22), day(26), at(21, 1), at(25, 1))
    a = portfolio.simulate(daily, hourly, config)
    b = simulate_constrained(daily, hourly, config, rules("0.00000001"))
    assert a.ledger is not None
    assert [(s.day, s.decided_at, s.value) for s in a.signals] == [
        (day(20), at(21, 0, 2), 1), (day(21), at(22, 0, 2), 0), (day(22), at(23, 0, 2), 1), (day(23), at(24, 0, 2), 0)]
    assert [(s.day, s.decided_at, s.value) for s in b.signal_states] == [
        (day(20), at(21, 0, 2), 1), (day(21), at(22, 0, 2), 0), (day(22), at(23, 0, 2), 1), (day(23), at(24, 0, 2), 0),
        (day(24), at(25, 0, 2), None)]
    assert b.boundary == b_
    for led in (a.ledger, b.ledger):
        assert trade_tuples(led) == L1_TRADES
        assert daily_tuples(led) == L1_DAILY
        assert [t.fill_kind for t in led.trades] == ["primary"] * 4
        assert led.unfilled == [] and led.cancelled == []
    assert b.refused == [] and b.dust_events == []
    assert [o.residual_cash for o in b.orders if o.side == "buy"] == [D(0), D(0)]
    assert ROUND_TRIPS_NOT_PAIRED_DUST not in b.labels


# --- L2 unconstrained mode equals A ---------------------------------------------------------------

def l2_price(d: int, h: int) -> Decimal:
    return D(50000000 + 100000 * d + 1000 * h)


def l2_market():
    # M20: D20 1, D21 1, D22 0, D23 1, D24 1, D25 0, D26 1, D27 0, D28 1
    daily = series(daily_bars([100] * 20 + [101, 101, 100, 101, 101, 100, 101, 100, 101]))
    bars = [flat_bar("hour", T0 + d * DAY + h * HOUR, l2_price(d, h)) for d in range(30) for h in range(24)
            if not (d == 23 and h == 0) and d not in (24, 27)]
    bars.append(flat_bar("hour", T0 + 30 * DAY + HOUR, l2_price(30, 1)))
    return daily, series(bars)


def test_l2_unconstrained_b_equals_a_on_every_branch():
    daily, hourly = l2_market()
    config = RunConfig("M20", day(20), day(28), D(1000000), CostModel.scenario(5, 5, 1), fill_substitution="prereg_6_3")
    a = portfolio.simulate(daily, hourly, config)
    b = simulate_constrained(daily, hourly, config, OrderRules.synthetic_unconstrained())
    assert a.ledger is not None
    assert b.ledger.trades == a.ledger.trades
    assert b.ledger.daily == a.ledger.daily
    assert b.ledger.unfilled == a.ledger.unfilled and b.ledger.cancelled == a.ledger.cancelled
    # hand-derived branch literals
    assert [(t.side, t.day, t.fill_time, t.fill_kind, t.virtual) for t in b.ledger.trades] == [
        ("buy", day(20), at(21, 1), "primary", False),
        ("sell", day(22), at(23, 2), "substituted", False),  # [00:00, 01:00) of day23 missing -> next hour close
        ("buy", day(24), at(25, 1), "primary", False),  # pending since D23 (day24 has no bars)
        ("sell", day(25), at(26, 1), "primary", False),
        ("buy", day(28), at(29, 1), "primary", False),
        ("sell", day(29), at(30, 1), "virtual_fallback", True),  # fill bar of day30 00:00 missing
    ]
    assert b.ledger.trades[1].ref_price == l2_price(23, 1)
    assert b.ledger.trades[5].ref_price == l2_price(29, 23)
    assert b.ledger.unfilled == [UnfilledRow(day(23), at(24, 0, 59), "buy", "fill_bar_missing"),
                                 UnfilledRow(day(26), at(27, 0, 59), "buy", "fill_bar_missing")]
    assert b.ledger.cancelled == [UnfilledRow(day(26), at(28, 0, 59), "buy", "signal_reverted")]
    sources = {r.ref_time: r.price_source for r in b.ledger.daily}
    assert [sources[t] for t in (at(23, 1), at(24, 1), at(27, 1), at(30, 1))] == ["last_close"] * 4
    assert sources[at(21, 1)] == "ref_close"
    assert b.refused == [] and b.dust_events == []
    assert "SYNTHETIC_UNCONSTRAINED" in b.labels


# --- L3 rounding: A versus B ----------------------------------------------------------------------

def test_l3_rounding_difference_against_a():
    # costs 0, step 0.003: buy at 40,000,000: raw 0.025 -> Q 0.024, S 960,000, residual 40,000;
    # sell at 50,000,000: B 1,240,000 versus A 0.025 * 50,000,000 = 1,250,000
    daily, hourly = market([100] * 20 + [101, 100], 24, lambda d: 40000000 if d <= 21 else 50000000)
    config = RunConfig("M20", day(20), day(21), D(1000000), ZERO)
    cmp = compare(daily, hourly, config, rules("0.003"), D(0))
    assert cmp.a.ledger is not None
    assert [t.quantity for t in cmp.a.ledger.trades] == [D("0.025"), D("0.025")]
    assert [t.quantity for t in cmp.b.ledger.trades] == [D("0.024"), D("0.024")]
    assert [(o.side, o.residual_cash, o.step_backoff) for o in cmp.b.orders] == [("buy", D(40000), 0),
                                                                                ("sell", D(0), 0)]
    assert [(x.ref_time, x.quantity_a, x.quantity_b, x.quantity_diff, x.cash_diff, x.equity_diff)
            for x in cmp.differences] == [
        (at(21, 1), D("0.025"), D("0.024"), D("-0.001"), D(40000), D(0)),
        (at(22, 1), D(0), D(0), D(0), D(-10000), D(-10000)),
        (at(23, 1), D(0), D(0), D(0), D(-10000), D(-10000)),
    ]
    assert cmp.b.dust_events == []


# --- L4 (ERRATA-001 E1) min-order refusal dust, carried into the next buy --------------------------

def test_l4_refusal_dust_then_carried_into_position():
    daily, hourly = e1_market()
    b = simulate_constrained(daily, hourly, e1_config(), rules("0.002"))
    b.ledger.verify()
    assert [(s.day, s.value, s.state) for s in b.signal_states] == [
        (day(20), 1, LONG), (day(21), 0, FLAT_WITH_DUST), (day(22), 0, FLAT_WITH_DUST), (day(23), 1, LONG),
        (day(24), 0, FLAT), (day(25), None, FLAT)]
    assert b.refused == [RefusedOrder(day(21), "sell", "below_min_order", at(22, 1), D(2400000), D("0.002"), D(4800),
                                      False)]
    assert [(t.side, t.fill_time, t.ref_price, t.quantity, t.cash_before, t.cash_after, t.qty_before, t.qty_after)
            for t in b.ledger.trades] == [
        ("buy", at(21, 1), D(4000000), D("0.002"), D(14000), D(6000), D(0), D("0.002")),
        ("buy", at(24, 1), D(3000000), D("0.002"), D(6000), D(0), D("0.002"), D("0.004")),
        ("sell", at(25, 1), D(3000000), D("0.004"), D(0), D(12000), D("0.004"), D(0)),
    ]
    assert b.account == [
        AccountRow(at(21, 1), day(20), LONG, D(6000), D("0.002"), D(0), D(0), D(14000)),
        AccountRow(at(22, 1), day(21), FLAT_WITH_DUST, D(6000), D("0.002"), D("0.002"), D(4800), D(10800)),
        AccountRow(at(23, 1), day(22), FLAT_WITH_DUST, D(6000), D("0.002"), D("0.002"), D(4800), D(10800)),
        AccountRow(at(24, 1), day(23), LONG, D(0), D("0.004"), D(0), D(0), D(12000)),
        AccountRow(at(25, 1), day(24), FLAT, D(12000), D(0), D(0), D(0), D(12000)),
        AccountRow(at(26, 1), day(25), FLAT, D(12000), D(0), D(0), D(0), D(12000)),
    ]
    assert [r.position for r in b.ledger.daily] == [1, 1, 1, 1, 0, 0]
    assert [r.price for r in b.ledger.daily] == [D(4000000), D(2400000), D(2400000), D(3000000), D(3000000),
                                                 D(3000000)]
    assert b.dust_events == [DustEvent(DUST_FROM_MIN_ORDER_REFUSAL, day(21), at(22, 1), D("0.002")),
                             DustEvent(DUST_CARRIED_INTO_POSITION, day(23), at(24, 1), D("0.002"))]
    assert b.ledger.unfilled == [] and b.ledger.cancelled == []
    assert ROUND_TRIPS_NOT_PAIRED_DUST in b.labels and "RULES_SYNTHETIC" in b.labels
    assert MODEL_VALUE_NOT_REALIZABLE not in b.labels


# --- L5 refused sell: no dust-only sell afterwards ------------------------------------------------

def test_l5_refused_sell_leaves_dust_and_never_sells_it(monkeypatch):
    sells = []
    real_sell = order_rules.plan_sell
    monkeypatch.setattr(order_rules, "plan_sell", lambda *a: sells.append(a) or real_sell(*a))
    daily, hourly = market([100] * 20 + [101, 100, 100], 25, lambda d: 4000000 if d <= 21 else 2400000)
    b = simulate_constrained(daily, hourly, e1_config(last=22), rules("0.002"))
    assert len(sells) == 1
    assert [t.side for t in b.ledger.trades] == ["buy"]
    assert [(r.day, r.side, r.reason) for r in b.refused] == [(day(21), "sell", "below_min_order")]
    assert [(a.state, a.dust_quantity, a.dust_value, a.equity) for a in b.account] == [
        (LONG, D(0), D(0), D(14000)), (FLAT_WITH_DUST, D("0.002"), D(4800), D(10800)),
        (FLAT_WITH_DUST, D("0.002"), D(4800), D(10800)), (FLAT_WITH_DUST, D("0.002"), D(4800), D(10800))]
    assert b.dust_events == [DustEvent(DUST_FROM_MIN_ORDER_REFUSAL, day(21), at(22, 1), D("0.002")),
                             DustEvent(DUST_AT_END, day(23), at(24, 1), D("0.002"), D(4800))]
    assert MODEL_VALUE_NOT_REALIZABLE in b.labels


# --- L6 refused buy: re-planned once on the next decision day -------------------------------------

def test_l6_refused_buy_is_replanned_only_on_the_next_decision_day(monkeypatch):
    buys = []
    real_buy = order_rules.plan_buy
    monkeypatch.setattr(order_rules, "plan_buy", lambda *a: buys.append((a[0], a[1])) or real_buy(*a))
    # D20 at 4,000,000: raw 6,000 / 4,000,000 = 0.0015 -> Q 0 -> refused; D21 at 3,000,000: Q 0.002, S 6,000
    daily, hourly = market([100] * 20 + [101, 101], 24, lambda d: 4000000 if d <= 21 else 3000000)
    b = simulate_constrained(daily, hourly, e1_config(last=21, cash=6000), rules("0.002"))
    assert buys == [(D(6000), D(4000000)), (D(6000), D(3000000))]
    assert b.refused == [RefusedOrder(day(20), "buy", "below_min_order", at(21, 1), D(4000000), D(0), D(0), False)]
    assert [(t.side, t.day, t.fill_time, t.quantity, t.cash_after, t.virtual) for t in b.ledger.trades] == [
        ("buy", day(21), at(22, 1), D("0.002"), D(0), False),
        ("sell", day(22), at(23, 1), D("0.002"), D(6000), True)]
    assert [(s.day, s.value, s.state) for s in b.signal_states] == [
        (day(20), 1, FLAT), (day(21), 1, LONG), (day(22), None, FLAT)]
    assert b.dust_events == []


# --- L7 (ERRATA-001 E2) refused virtual exit leaves dust_at_end -----------------------------------

def test_l7_refused_virtual_exit_leaves_dust_at_end():
    daily, hourly = l7_market()
    b = simulate_constrained(daily, hourly, e1_config(last=20), rules("0.002"))
    b.ledger.verify()
    assert [(t.side, t.quantity, t.cash_after) for t in b.ledger.trades] == [("buy", D("0.002"), D(6000))]
    assert b.refused == [RefusedOrder(day(21), "sell", "below_min_order", at(22, 1), D(2400000), D("0.002"), D(4800),
                                      True)]
    assert b.account == [
        AccountRow(at(21, 1), day(20), LONG, D(6000), D("0.002"), D(0), D(0), D(14000)),
        AccountRow(at(22, 1), day(21), FLAT_WITH_DUST, D(6000), D("0.002"), D("0.002"), D(4800), D(10800)),
    ]
    assert b.dust_events == [DustEvent(DUST_AT_END, day(21), at(22, 1), D("0.002"), D(4800))]
    assert MODEL_VALUE_NOT_REALIZABLE in b.labels and ROUND_TRIPS_NOT_PAIRED_DUST in b.labels


def test_other_registered_rules_are_not_refused():
    daily, hourly = l1_market()
    b = simulate_constrained(daily, hourly, RunConfig("R5", day(20), day(23), D(1000000), ZERO), rules("0.00000001"))
    assert b.ledger.daily and all(s.reason != "unknown" for s in b.signal_states)


# --- R1 operating cost ----------------------------------------------------------------------------
# M = 5,000: K(D) = 60,000 * D / 365 (prec 50, no rounding)
K1 = D("164.38356164383561643835616438356164383561643835616")  # 12,000 / 73
K2 = D("328.76712328767123287671232876712328767123287671233")  # 24,000 / 73
K10 = D("1643.8356164383561643835616438356164383561643835616")  # 120,000 / 73


@pytest.mark.parametrize("t0, t, expected", [
    (at(21, 1), at(31, 1), K10),  # partial period, D = 10
    (at(21, 1), at(23, 1), K2),  # a missing valuation row: D still counts dates (2)
    (datetime(2020, 12, 31, 1, tzinfo=UTC), datetime(2021, 1, 1, 1, tzinfo=UTC), K1),  # year boundary
    (datetime(2020, 2, 28, 1, tzinfo=UTC), datetime(2020, 3, 1, 1, tzinfo=UTC), K2),  # leap day inside: D = 2
    (at(21, 1), at(21, 1), D(0)),
])
def test_r1_opex_hand_values(t0, t, expected):
    assert opex_cumulative(D(5000), t0, t) == expected


def test_r1_display_is_round_half_even():
    t0, t = datetime(2021, 1, 1, tzinfo=UTC), datetime(2022, 1, 1, tzinfo=UTC)  # D = 365
    assert opex_cumulative(D("0.125"), t0, t) == D("1.5")
    assert constrained_run.display_krw(D("1.5")) == D(2)
    assert opex_cumulative(D("0.375"), t0, t) == D("4.5")
    assert constrained_run.display_krw(D("4.5")) == D(4)
    assert constrained_run.display_krw(K10) == D(1644)


def test_r1_overlay_series_and_trades_unchanged():
    daily, hourly = e1_market()
    with_opex = compare(daily, hourly, e1_config(), rules("0.002"), D(5000))
    without = compare(daily, hourly, e1_config(), rules("0.002"), D(0))
    assert with_opex.b.ledger.trades == without.b.ledger.trades
    assert with_opex.a.ledger is not None and without.a.ledger is not None
    assert with_opex.a.ledger.trades == without.a.ledger.trades
    pts = with_opex.c.points
    assert [p.days for p in pts] == [0, 1, 2, 3, 4, 5]
    assert [p.opex for p in pts[:3]] == [D(0), K1, K2]
    assert [p.opex_display for p in pts] == [D(0), D(164), D(329), D(493), D(658), D(822)]
    assert [p.equity_b for p in pts] == [D(14000), D(10800), D(10800), D(12000), D(12000), D(12000)]
    assert pts[0].equity_c == D(14000)
    assert with_opex.c.t0 == at(21, 1) and with_opex.c.status == "OK"


# --- R2 C <= 0 -------------------------------------------------------------------------------------

def test_r2_nonpositive_c_invalidates_returns_and_summary():
    # M = 365,000: K(1) = 365,000 * 12 / 365 = 12,000; C = 14,000, then 10,800 - 12,000 = -1,200
    daily, hourly = l7_market()
    cmp = compare(daily, hourly, e1_config(last=20), rules("0.002"), D(365000))
    c = cmp.c
    assert c.status == C_NONPOSITIVE and c.first_nonpositive_time == at(22, 1)
    assert [p.equity_c for p in c.points] == [D(14000), D(-1200)]
    assert [(p.simple_return, p.log_return, p.return_reason) for p in c.points] == [
        (None, None, "first_point"), (None, None, NONPOSITIVE_REASON)]
    assert set(c.summary.values()) == {INVALID}
    assert [p.equity_b for p in c.points] == [D(14000), D(10800)]


# --- R3 drawdown record ---------------------------------------------------------------------------

DD_10800 = D("0.22857142857142857142857142857142857142857142857143")  # 1 - 27/35 at 50 digits
DD_12000 = D("0.14285714285714285714285714285714285714285714285714")  # 1 - 6/7 at 50 digits


def test_r3_drawdown_series_and_first_reach():
    daily, hourly = e1_market()
    alone = simulate_constrained(daily, hourly, e1_config(), rules("0.002"))
    cmp = compare(daily, hourly, e1_config(), rules("0.002"), D(0))
    rec = cmp.drawdown_b
    assert [p.time for p in rec.points] == [None, at(21, 1), at(22, 1), at(23, 1), at(24, 1), at(25, 1), at(26, 1)]
    assert [p.equity for p in rec.points] == [D(14000), D(14000), D(10800), D(10800), D(12000), D(12000), D(12000)]
    assert all(p.peak == D(14000) for p in rec.points)
    assert [p.drawdown for p in rec.points] == [D(0), D(0), DD_10800, DD_10800, DD_12000, DD_12000, DD_12000]
    assert [p.max_drawdown for p in rec.points] == [D(0), D(0)] + [DD_10800] * 5
    assert rec.first_reach_time == at(22, 1) and rec.mdd_ref == D("0.20")
    assert rec.labels == MDD_LABELS == ("NOT_A_LOSS_LIMIT", "DAILY_OBSERVATION_ONLY")
    assert cmp.b.ledger.trades == alone.ledger.trades and cmp.b.account == alone.account
    later = compare(daily, hourly, e1_config(), rules("0.002"), D(0), D("0.25"))
    assert later.drawdown_b.first_reach_time is None
    assert later.b.ledger.trades == alone.ledger.trades


# --- R4 input blocking ----------------------------------------------------------------------------

def bad_inputs():
    good_d, good_h = l7_market()
    bars_d, bars_h = list(good_d.bars), list(good_h.bars)
    return {
        "real": (series(bars_d, kind="real"), series(bars_h, kind="real")),
        "fixture": (series(bars_d, kind="fixture"), series(bars_h, kind="fixture")),
        "provenance_none": (SimpleNamespace(provenance=None), good_h),
        "no_provenance_attribute": (good_d, object()),
        "mixed": (good_d, series(bars_h, kind="fixture")),
    }


@pytest.mark.parametrize("case", ["real", "fixture", "provenance_none", "no_provenance_attribute", "mixed"])
@pytest.mark.parametrize("entry", ["compare", "simulate_constrained"])
def test_r4_non_synthetic_input_is_refused_before_any_run(monkeypatch, case, entry):
    calls = []
    monkeypatch.setattr(portfolio, "simulate", lambda *a, **k: calls.append("simulate"))
    monkeypatch.setattr(order_rules, "plan_buy", lambda *a: calls.append("plan_buy"))
    monkeypatch.setattr(order_rules, "plan_sell", lambda *a: calls.append("plan_sell"))
    daily, hourly = bad_inputs()[case]
    with pytest.raises(InputError):
        if entry == "compare":
            compare(daily, hourly, e1_config(last=20), rules("0.002"), D(0))
        else:
            simulate_constrained(daily, hourly, e1_config(last=20), rules("0.002"))
    assert calls == []


def test_r4_compare_refuses_bad_opex_and_mdd_ref_before_running(monkeypatch):
    calls = []
    monkeypatch.setattr(portfolio, "simulate", lambda *a, **k: calls.append("simulate"))
    daily, hourly = l7_market()
    for opex, ref in ((D(-1), D("0.2")), (5000.0, D("0.2")), (D(0), D(1)), (D(0), D(0))):
        with pytest.raises(InputError):
            compare(daily, hourly, e1_config(last=20), rules("0.002"), opex, ref)
    assert calls == []


# --- R5 import boundary ---------------------------------------------------------------------------

FORBIDDEN = ("moneylab.providers", "moneylab.core.http", "requests", "urllib", "socket", "http", "ssl",
             "websocket", "websockets", "asyncio", "subprocess")


def imported(path: Path) -> set[str]:
    mods: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            mods.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.add(node.module)
    return mods


@pytest.mark.parametrize("name", ["order_rules.py", "constrained_run.py"])
def test_r5_new_modules_import_no_provider_http_or_network(name):
    mods = imported(SRC / name)
    assert not {m for m in mods if any(m == p or m.startswith(p + ".") for p in FORBIDDEN)}
    allowed = {"moneylab.backtest", "moneylab.backtest.costs", "moneylab.backtest.data", "moneylab.backtest.execution",
               "moneylab.backtest.ledger", "moneylab.backtest.order_rules", "moneylab.backtest.portfolio",
               "moneylab.backtest.strategy", "moneylab.backtest.metrics", "moneylab.domain.bars"}
    assert {m for m in mods if m.startswith("moneylab")} <= allowed
