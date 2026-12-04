"""ORDER-CONSTRAINT-01 unit tests U1-U8 (order_rules). SYNTHETIC / NOT_EVIDENCE / NOT_LIVE_READY.

Every expected value is a hand-calculated Decimal literal (derivation in the comments); nothing is
copied from an engine run. Rule values marked SYNTHETIC_TEST are test inputs, not Upbit rules.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from backtest_helpers import DAY, T0, daily_bars, hourly_bars, series

from moneylab.backtest import constrained_run, order_rules
from moneylab.backtest.costs import CostModel
from moneylab.backtest.ledger import Ledger
from moneylab.backtest.order_rules import (
    DOC_PUBLIC,
    FIXED_NOT_READY_REASONS,
    NOT_LIVE_READY,
    REFUSED_BELOW_MIN_ORDER,
    REFUSED_INSUFFICIENT_CASH,
    SYNTHETIC_TEST,
    SYNTHETIC_UNCONSTRAINED,
    UNCONFIRMED,
    InputError,
    OrderRules,
    RuleMissing,
    RuleValue,
    plan_buy,
    plan_sell,
    readiness,
    rule_labels,
    rule_sources,
)
from moneylab.backtest.portfolio import RunConfig

DOC_SRC = "https://docs.upbit.com/kr/docs/krw-market-info updatedAt 2026-05-04"
D = Decimal
ZERO_COST = CostModel.scenario(0)


def rules(min_krw: str = "5000", step: str = "0.002", tick: str = "1000", step_status: str = SYNTHETIC_TEST,
          min_status: str = DOC_PUBLIC) -> OrderRules:
    min_src = DOC_SRC if min_status == DOC_PUBLIC else "synthetic test value"
    return OrderRules(RuleValue(D(min_krw), min_status, min_src),
                      RuleValue(D(step), step_status, "synthetic test value"),
                      RuleValue(D(tick), DOC_PUBLIC, DOC_SRC))


def close(a: Decimal, b: Decimal) -> bool:
    return abs(a - b) <= D("1e-30") * max(abs(a), abs(b), D(1))


# --- U1 input contract --------------------------------------------------------------------------

@pytest.mark.parametrize("bad", [1000.0, 1000, True, D("NaN"), D("Infinity"), D("-Infinity"), D(-1), None])
def test_u1_cash_must_be_finite_nonnegative_decimal(bad):
    with pytest.raises(InputError):
        plan_buy(bad, D(4000000), ZERO_COST, rules())


@pytest.mark.parametrize("bad", [4000000.0, 4000000, False, D("NaN"), D("Infinity"), D(0), D(-1)])
def test_u1_price_must_be_positive_decimal(bad):
    with pytest.raises(InputError):
        plan_buy(D(10000), bad, ZERO_COST, rules())
    with pytest.raises(InputError):
        plan_sell(D("0.002"), bad, ZERO_COST, rules())


@pytest.mark.parametrize("bad", [0.002, 1, True, D("NaN"), D(-1)])
def test_u1_quantity_must_be_nonnegative_decimal(bad):
    with pytest.raises(InputError):
        plan_sell(bad, D(4000000), ZERO_COST, rules())


@pytest.mark.parametrize("step", [D(0), D("-0.002"), D("NaN")])
def test_u1_qty_step_must_be_positive(step):
    with pytest.raises(InputError):
        OrderRules(RuleValue(D(5000), DOC_PUBLIC, DOC_SRC), RuleValue(step, SYNTHETIC_TEST, "t"),
                   RuleValue(D(1000), DOC_PUBLIC, DOC_SRC))


def test_u1_min_order_must_be_nonnegative_and_rule_values_decimal():
    with pytest.raises(InputError):
        OrderRules(RuleValue(D(-1), SYNTHETIC_TEST, "t"), RuleValue(D("0.002"), SYNTHETIC_TEST, "t"),
                   RuleValue(D(1000), SYNTHETIC_TEST, "t"))
    for bad in (5000.0, 5000, True):
        with pytest.raises(InputError):
            RuleValue(bad, SYNTHETIC_TEST, "t")


@pytest.mark.parametrize("bad", [D(0), D(1), D("1.5"), D(-1), 0.2, D("NaN")])
def test_u1_mdd_ref_must_be_in_open_unit_interval(bad):
    with pytest.raises(InputError):
        constrained_run.drawdown_record(D(1000), [], bad)


@pytest.mark.parametrize("bad", [D(-1), 5000.0, 5000, D("Infinity")])
def test_u1_opex_must_be_nonnegative_decimal(bad):
    t = datetime(2020, 1, 2, 1, tzinfo=UTC)
    with pytest.raises(InputError):
        constrained_run.opex_cumulative(bad, t, t)


def test_u1_bad_rates_are_refused_by_the_real_cost_model():
    with pytest.raises(ValueError):
        CostModel(D(10000), D(0), D(0))
    with pytest.raises(ValueError):
        CostModel(D(0), D(-1), D(0))
    with pytest.raises(ValueError):
        CostModel(D(0), D(0), D(5000), impact_bps=D(5000))  # slippage + impact = 10000 bp


def test_u1_costs_must_be_a_cost_model():
    with pytest.raises(InputError):
        plan_buy(D(10000), D(4000000), object(), rules())
    with pytest.raises(InputError):
        plan_sell(D("0.002"), D(4000000), {"buy_fee_bps": 0}, rules())


def test_u1_unconfirmed_without_value_or_missing_rule_is_rule_missing():
    missing_value = OrderRules(RuleValue(None, UNCONFIRMED, "not confirmed"), RuleValue(D("0.002"), SYNTHETIC_TEST, "t"),
                               RuleValue(D(1000), DOC_PUBLIC, DOC_SRC))
    missing_field = OrderRules(RuleValue(D(5000), DOC_PUBLIC, DOC_SRC), None, RuleValue(D(1000), DOC_PUBLIC, DOC_SRC))
    for r in (missing_value, missing_field):
        with pytest.raises(RuleMissing):
            plan_buy(D(10000), D(4000000), ZERO_COST, r)
        with pytest.raises(RuleMissing):
            plan_sell(D("0.002"), D(4000000), ZERO_COST, r)


def test_u1_rule_missing_stops_the_loop_before_any_plan(monkeypatch):
    calls = []
    monkeypatch.setattr(order_rules, "plan_buy", lambda *a: calls.append(a))
    monkeypatch.setattr(order_rules, "plan_sell", lambda *a: calls.append(a))
    daily = series(daily_bars([100] * 20 + [101]))
    hourly = series(hourly_bars(23, lambda d, h: D(4000000)))
    config = RunConfig("M20", T0 + 20 * DAY, T0 + 20 * DAY, D(14000), ZERO_COST)
    missing = OrderRules(RuleValue(D(5000), DOC_PUBLIC, DOC_SRC), RuleValue(None, UNCONFIRMED, "not confirmed"),
                         RuleValue(D(1000), DOC_PUBLIC, DOC_SRC))
    with pytest.raises(RuleMissing):
        constrained_run.simulate_constrained(daily, hourly, config, missing)
    assert calls == []


# --- U2 buy with costs ----------------------------------------------------------------------------
# fee 5 bp, kappa 5 bp, iota 1 bp: f = 0.0005, 1 - kappa - iota = 0.9994. P = 49,970,000 so
# E_b = 49,970,000 / 0.9994 = 50,000,000. K = 1,000,100, s = 0.00001.

U2_P = D(49970000)
U2_K = D(1000100)


def test_u2_buy_inclusive_hand_values_and_cost_model_identity():
    cm = CostModel.scenario(5, 5, 1)
    p = plan_buy(U2_K, U2_P, cm, rules(step="0.00001"))
    # raw = 1,000,100 * 0.9995 / 50,000,000 = 0.019991999 -> Q = 0.01999
    # S = 0.01999 * 50,000,000 / 0.9995 = 999,500 / 0.9995 = 1,000,000; fee = S * f = 500
    # N = 999,500; slippage = N * 0.0005 = 499.75; impact = N * 0.0001 = 99.95; residual = 100
    assert p.refused is None and p.step_backoff == 0 and p.leg is not None
    assert p.quantity == D("0.01999") and p.spend == D(1000000) and p.exchanged == D(999500)
    assert p.residual_cash == D(100)
    leg = p.leg
    assert (leg.exec_price, leg.quantity, leg.cash_out, leg.fee) == (D(50000000), D("0.01999"), D(1000000), D(500))
    assert (leg.slippage_cost, leg.impact_cost, leg.fee_basis) == (D("499.75"), D("99.95"), "inclusive")
    ref = cm.buy(p.spend, U2_P)
    for name in ("quantity", "fee", "slippage_cost", "impact_cost", "exec_price", "cash_out"):
        assert close(getattr(leg, name), getattr(ref, name)), name


def test_u2_buy_on_top_hand_values_and_cost_model_identity():
    cm = CostModel.scenario(5, 5, 1, "on_top")
    p = plan_buy(U2_K, U2_P, cm, rules(step="0.00001"))
    # raw = 1,000,100 / (1.0005 * 50,000,000) = 0.0199920039... -> Q = 0.01999
    # S = 0.01999 * 50,000,000 * 1.0005 = 999,999.75; fee = N * f = 999,500 * 0.0005 = 499.75
    # residual = 1,000,100 - 999,999.75 = 100.25
    assert p.refused is None and p.leg is not None
    assert p.quantity == D("0.01999") and p.spend == D("999999.75") and p.residual_cash == D("100.25")
    leg = p.leg
    assert (leg.fee, leg.slippage_cost, leg.impact_cost, leg.fee_basis) == (D("499.75"), D("499.75"), D("99.95"),
                                                                            "on_top")
    ref = cm.buy(p.spend, U2_P)
    for name in ("quantity", "fee", "slippage_cost", "impact_cost", "exec_price", "cash_out"):
        assert close(getattr(leg, name), getattr(ref, name)), name


def test_u2_planned_leg_passes_the_ledger_identity():
    cm = CostModel.scenario(5, 5, 1)
    p = plan_buy(U2_K, U2_P, cm, rules(step="0.00001"))
    assert p.leg is not None
    led = Ledger(U2_K)
    row = led.add_trade(leg=p.leg, day=datetime(2020, 1, 21, tzinfo=UTC),
                        signal_time=datetime(2020, 1, 22, 0, 2, tzinfo=UTC),
                        order_time=datetime(2020, 1, 22, 0, 59, tzinfo=UTC),
                        fill_time=datetime(2020, 1, 22, 1, tzinfo=UTC),
                        fill_bar_start=datetime(2020, 1, 22, tzinfo=UTC), cash_before=U2_K, qty_before=D(0))
    assert row.cash_after == D(100) and row.qty_after == D("0.01999")


# --- U3 minimum order boundary --------------------------------------------------------------------
# costs 0, P = 2,500,000, s = 0.002, min 10,000 (SYNTHETIC_TEST): s * E_b = 5,000.

def test_u3_minimum_order_boundary():
    r = rules(min_krw="10000", min_status=SYNTHETIC_TEST)
    ok = plan_buy(D(10000), D(2500000), ZERO_COST, r)  # raw 0.004, Q 0.004, N 10,000 = min
    assert ok.refused is None and ok.quantity == D("0.004") and ok.exchanged == D(10000)
    low = plan_buy(D(9999), D(2500000), ZERO_COST, r)  # raw 0.0039996 -> Q 0.002, N 5,000 = min - s*E_b
    assert low.leg is None and low.refused == REFUSED_BELOW_MIN_ORDER
    assert low.quantity == D("0.002") and low.exchanged == D(5000) and low.residual_cash == D(9999)
    sell_ok = plan_sell(D("0.004"), D(2500000), ZERO_COST, r)
    assert sell_ok.refused is None and sell_ok.exchanged == D(10000)
    sell_low = plan_sell(D("0.0039"), D(2500000), ZERO_COST, r)  # Q_s 0.002, N 5,000
    assert sell_low.leg is None and sell_low.refused == REFUSED_BELOW_MIN_ORDER and sell_low.remainder == D("0.0039")


# --- U4 sell floor, remainder and the fee-excluded N --------------------------------------------

def test_u4_sell_floor_remainder_without_costs():
    # ERRATA-001 E2: q = 0.0035 is not a multiple of s = 0.002 (unreachable in the B loop, so tested here)
    p = plan_sell(D("0.0035"), D(4000000), ZERO_COST, rules())
    assert p.refused is None and p.leg is not None
    assert (p.quantity, p.remainder, p.exchanged) == (D("0.002"), D("0.0015"), D(8000))
    assert p.leg.cash_in == D(8000)


def test_u4_sell_with_costs_decides_on_fee_excluded_n():
    cm = CostModel.scenario(5, 5, 1)
    # E_s = 5,000,000 * 0.9994 = 4,997,000; Q_s = 0.002; N = 9,994; fee = 9,994 * 0.0005 = 4.997
    # proceeds = 9,989.003; slippage = 0.002 * 5,000,000 * 0.0005 = 5; impact = 0.002 * 5,000,000 * 0.0001 = 1
    p = plan_sell(D("0.0035"), D(5000000), cm, rules(min_krw="9994", min_status=SYNTHETIC_TEST))
    assert p.refused is None and p.leg is not None
    assert (p.quantity, p.remainder, p.exchanged) == (D("0.002"), D("0.0015"), D(9994))
    leg = p.leg
    assert (leg.exec_price, leg.fee, leg.cash_in) == (D(4997000), D("4.997"), D("9989.003"))
    assert (leg.slippage_cost, leg.impact_cost) == (D(5), D(1))
    # Q_s * P = 10,000 would pass a 9,995 minimum; N = 9,994 does not
    refused = plan_sell(D("0.0035"), D(5000000), cm, rules(min_krw="9995", min_status=SYNTHETIC_TEST))
    assert refused.leg is None and refused.refused == REFUSED_BELOW_MIN_ORDER and refused.exchanged == D(9994)


# --- U5 post-checks and the one-step backoff -----------------------------------------------------
# costs 0, P = 3, K = 3 - 1e-51 (52 digits). K * (1 - 0) rounds to 3 at 50 digits, so raw = 1 and
# Q = 1 (s = 0.5) or 1 (s = 1); S = Q * 3 = 3 > K.

K_EDGE = D("2." + "9" * 51)


def test_u5_rounding_overrun_is_resolved_by_one_step():
    r = rules(min_krw="0", step="0.5", tick="1", min_status=SYNTHETIC_TEST)
    p = plan_buy(K_EDGE, D(3), ZERO_COST, r)
    assert p.refused is None and p.step_backoff == 1
    assert p.quantity == D("0.5") and p.spend == D("1.5")
    assert p.quantity % D("0.5") == 0 and p.spend <= K_EDGE and p.residual_cash >= 0


def test_u5_unresolvable_overrun_is_refused():
    r = rules(min_krw="0", step="1", tick="1", min_status=SYNTHETIC_TEST)
    p = plan_buy(K_EDGE, D(3), ZERO_COST, r)
    assert p.leg is None and p.refused == REFUSED_INSUFFICIENT_CASH and p.step_backoff == 1
    assert p.residual_cash == K_EDGE and p.spend == 0


def test_u5_post_check_invariants_hold_on_normal_plans():
    for k in (D(10000), D(9999), D(14000), D(6000)):
        p = plan_buy(k, D(4000000), ZERO_COST, rules())
        assert p.quantity % D("0.002") == 0 and p.spend <= k and p.residual_cash >= 0
    s = plan_sell(D("0.0035"), D(4000000), ZERO_COST, rules())
    assert s.quantity <= D("0.0035") and s.quantity % D("0.002") == 0 and s.remainder >= 0


# --- U6 rule provenance ---------------------------------------------------------------------------

@pytest.mark.parametrize("source", ["krw-market-info updatedAt 2026-05-04",
                                    "https://docs.upbit.com/kr/docs/krw-market-info",
                                    "http://docs.upbit.com/kr/docs/krw-market-info updatedAt 2026-05-04",
                                    "https://docs.upbit.com/kr/docs/krw-market-info updatedAt 2026-5-4"])
def test_u6_doc_public_needs_https_url_and_updated_at(source):
    with pytest.raises(InputError):
        RuleValue(D(5000), DOC_PUBLIC, source)


def test_u6_doc_public_needs_a_value():
    with pytest.raises(InputError):
        RuleValue(None, DOC_PUBLIC, DOC_SRC)


def test_u6_labels_and_sources_keep_the_rule_status():
    synth = rules()
    assert rule_labels(synth) == ["RULES_SYNTHETIC"]
    assert rule_sources(synth)["qty_step"] == {"value": "0.002", "status": SYNTHETIC_TEST,
                                               "source": "synthetic test value"}
    assert rule_sources(synth)["min_order_krw"] == {"value": "5000", "status": DOC_PUBLIC, "source": DOC_SRC}
    unconf = rules(step_status=UNCONFIRMED)
    assert rule_labels(unconf) == ["RULES_UNCONFIRMED"]
    assert rule_sources(unconf)["qty_step"] == {"value": "0.002", "status": UNCONFIRMED,
                                                "source": "synthetic test value"}
    p = plan_buy(D(10000), D(4000000), ZERO_COST, unconf)  # an UNCONFIRMED value is used, not dropped
    assert p.quantity == D("0.002")


# --- U7 unconstrained synthetic mode --------------------------------------------------------------

def su(value):
    return RuleValue(value, SYNTHETIC_UNCONSTRAINED, "synthetic")


@pytest.mark.parametrize("fields", [
    (su(D(0)), RuleValue(D("0.002"), SYNTHETIC_TEST, "t"), RuleValue(D(1000), DOC_PUBLIC, DOC_SRC)),  # partial
    (su(D(0)), su(None), RuleValue(D(1000), DOC_PUBLIC, DOC_SRC)),  # partial
    (su(D(0)), su(D("0.002")), su(None)),  # qty_step value
    (su(D(0)), su(None), su(D(1000))),  # price_tick value
    (su(D(5000)), su(None), su(None)),  # min_order not 0
    (su(None), su(None), su(None)),  # min_order None
])
def test_u7_unconstrained_validation_exceptions(fields):
    with pytest.raises(InputError):
        OrderRules(*fields)


def test_u7_unconfirmed_or_missing_never_becomes_unconstrained():
    none_step = OrderRules(RuleValue(D(5000), DOC_PUBLIC, DOC_SRC), RuleValue(None, UNCONFIRMED, "n/a"),
                           RuleValue(D(1000), DOC_PUBLIC, DOC_SRC))
    assert not none_step.unconstrained
    with pytest.raises(RuleMissing):
        plan_buy(D(10000), D(4000000), ZERO_COST, none_step)
    missing = OrderRules(None, None, None)
    assert not missing.unconstrained
    with pytest.raises(RuleMissing):
        plan_sell(D("0.002"), D(4000000), ZERO_COST, missing)


def test_u7_unconstrained_uses_cost_model_legs_as_is():
    cm = CostModel.scenario(5, 5, 1)
    u = OrderRules.synthetic_unconstrained()
    assert u.unconstrained and rule_labels(u) == [SYNTHETIC_UNCONSTRAINED]
    b = plan_buy(D(1000000), D(49970000), cm, u)
    assert b.leg == cm.buy(D(1000000), D(49970000)) and b.residual_cash == 0
    s = plan_sell(D("0.0123"), D(50000000), cm, u)
    assert s.leg == cm.sell(D("0.0123"), D(50000000)) and s.remainder == 0


# --- U8 readiness ---------------------------------------------------------------------------------

@pytest.mark.parametrize("r", [
    OrderRules.synthetic_unconstrained(),
    rules(),
    rules(step_status=UNCONFIRMED),
    OrderRules(RuleValue(D(5000), DOC_PUBLIC, DOC_SRC), RuleValue(D("0.00000001"), DOC_PUBLIC, DOC_SRC),
               RuleValue(D(1000), DOC_PUBLIC, DOC_SRC)),
    OrderRules(None, None, None),
])
def test_u8_readiness_is_never_live_ready(r):
    out = readiness(r)
    assert out.status == NOT_LIVE_READY
    for reason in FIXED_NOT_READY_REASONS:
        assert reason in out.reasons


def test_u8_readiness_names_the_unconfirmed_rules():
    assert "qty_step:SYNTHETIC_TEST" in readiness(rules()).reasons
    assert "qty_step:UNCONFIRMED" in readiness(rules(step_status=UNCONFIRMED)).reasons
    assert "min_order_krw:missing" in readiness(OrderRules(None, None, None)).reasons
