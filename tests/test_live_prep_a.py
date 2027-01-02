"""LIVE-PREP-01 PR A: pure logic (intent, limits, kill, readiness). Offline, no keys, no orders.

Checklist items of docs/live_execution_upbit_design.md 7.1 are named in the test docstrings.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
from pathlib import Path

import pytest

from moneylab.backtest.order_rules import (
    DOC_PUBLIC,
    FIXED_NOT_READY_REASONS,
    NOT_LIVE_READY,
    SYNTHETIC_TEST,
    UNCONFIRMED,
    InputError,
    OrderRules,
    RuleMissing,
    RuleValue,
)
from moneylab.live import intent as it
from moneylab.live import kill as kl
from moneylab.live import limits as lm
from moneylab.live import readiness as rd

NOW = datetime(2027, 1, 5, 3, 0, tzinfo=UTC)
DOC = "https://docs.example/upbit updatedAt 2026-12-01"


def rules(status: str = SYNTHETIC_TEST, step: D | None = D("0.0001")) -> OrderRules:
    src = DOC if status == DOC_PUBLIC else "test"
    return OrderRules(RuleValue(D(5000), status, src), RuleValue(step, status, src), RuleValue(D(1000), status, src))


def cfg(fee: str = "0.0005", slip: str = "0.001") -> it.SizingConfig:
    return it.SizingConfig(rules(), D(fee), D(slip))


def decision(kind: str = it.BUY, w: str = "0.5", price: str = "100000000", version: int = 7,
             record_date: str = "2027-01-05") -> it.Decision:
    return it.Decision("LT-FWD-01", "B", "KRW-BTC", record_date, kind, D(w), D(price), NOW, version)


def state(cash: str = "300000", btc: str = "0", reserved: str = "0", version: int = 7) -> it.StrategyState:
    return it.StrategyState(D(cash), D(btc), D(reserved), version)


def limits(**kw: object) -> lm.Limits:
    base: dict[str, object] = dict(max_order_krw=D(200000), max_daily_krw=D(300000), max_position_weight=D("0.6"),
                                   max_capital_krw=D(300000), max_orders_per_day=4, daily_loss_stop=D("-0.05"),
                                   mdd_stop=D("0.2"))
    base.update(kw)
    return lm.Limits(**base)  # type: ignore[arg-type]


def chk(i: it.OrderIntent, st: it.StrategyState, use: lm.DayUsage, lim: lm.Limits,
        c: it.SizingConfig | None = None, fee: it.FeeConfirmation | None = None) -> list[str]:
    """The final check with the test sizing config and the owner-confirmed fee (0.0005)."""
    return lm.check(i, st, use, lim, c or cfg(), fee or FEE)


# --- intent ------------------------------------------------------------------------------------


@pytest.mark.parametrize("kind,reason", [(it.NO_ORDER, "no_order"), (it.LOCKED, "locked")])
def test_no_order_and_locked_make_no_intent(kind: str, reason: str) -> None:
    r = it.size_intent(decision(kind), state(), cfg(), NOW)
    assert r.intent is None and r.reason == reason


def test_buy_sizes_at_worst_case_and_stays_inside_available_cash() -> None:
    """Checklist 9: worst-case limit price and the confirmed fee."""
    r = it.size_intent(decision(w="0.5"), state(cash="300000", reserved="10000"), cfg(), NOW)
    i = r.intent
    assert i is not None and i.side == it.BUY
    assert i.limit_price == D(100100000)  # 1e8 * 1.001 floored to the 1,000 KRW tick
    assert i.quantity % D("0.0001") == 0
    assert i.worst_notional == i.quantity * i.limit_price
    assert i.worst_notional + i.worst_fee <= D(290000)
    # need = 0.5 * 300000 = 150000 -> Q * L * (1 + f) <= 150000 * (1 + f)
    assert i.worst_notional <= D(150000)


def test_buy_is_capped_by_available_cash_when_reservations_exist() -> None:
    r = it.size_intent(decision(w="1"), state(cash="300000", reserved="250000"), cfg(), NOW)
    assert r.intent is not None
    assert r.intent.worst_notional + r.intent.worst_fee <= D(50000)


def test_limit_price_rounding_directions() -> None:
    assert it.limit_price(it.BUY, D(100000500), D("0.001"), D(1000)) == D(100100000)
    assert it.limit_price(it.SELL, D(100000500), D("0.001"), D(1000)) == D(99901000)


def test_partial_reduction_sells_only_the_gap() -> None:
    """Checklist 9: 40% -> 25% sells 15% of equity, not everything."""
    st = state(cash="180000", btc="0.0012")  # BTC 120000 of 300000 = 40%
    r = it.size_intent(decision(it.SELL, w="0.25"), st, cfg(), NOW)
    assert r.intent is not None
    assert r.intent.quantity == D("0.0004")  # (120000 - 75000) / 1e8 = 0.00045 -> floor 0.0004
    full = it.size_intent(decision(it.SELL, w="0"), st, cfg(), NOW)
    assert full.intent is not None and full.intent.quantity == D("0.0012")


def test_minimum_order_boundary() -> None:
    # need 5000 KRW exactly at P -> with slippage the floored Q * L falls below 5000
    st = state(cash="9999", btc="0")
    r = it.size_intent(decision(w="0.5", price="10000000"), st, cfg(slip="0"), NOW)
    assert r.intent is None and r.reason == it.NO_INTENT_BELOW_MIN
    ok = it.size_intent(decision(w="0.6", price="10000000"), st, cfg(slip="0"), NOW)
    assert ok.intent is not None and ok.intent.worst_notional >= D(5000)


def test_buy_without_gap_and_sell_without_excess() -> None:
    st = state(cash="150000", btc="0.0015")  # 50%
    assert it.size_intent(decision(w="0.5"), st, cfg(), NOW).reason == it.NO_INTENT_NO_GAP
    assert it.size_intent(decision(it.SELL, w="0.5"), st, cfg(), NOW).reason == it.NO_INTENT_NO_GAP


def test_decision_key_ignores_balances_and_prices() -> None:
    a = decision(w="0.3", price="100000000")
    b = decision(w="0.9", price="50000000", version=99)
    assert it.decision_key(a) == it.decision_key(b)
    assert len(it.decision_key(a)) == 32
    assert it.decision_key(a) != it.decision_key(decision(record_date="2027-01-06"))
    assert it.decision_key(a) != it.decision_key(decision(it.SELL))


def test_stale_decision_is_refused() -> None:
    """Checklist 11: a decision made from another state version must be re-decided."""
    r = it.size_intent(decision(version=6), state(version=7), cfg(), NOW)
    assert r.intent is None and r.reason == it.NO_INTENT_STALE


def test_inputs_refuse_floats_and_bad_weights() -> None:
    with pytest.raises(InputError):
        it.Decision("s", "c", "m", "2027-01-05", it.BUY, 0.5, D(1), NOW, 0)  # type: ignore[arg-type]
    with pytest.raises(InputError):
        decision(w="1.1")
    with pytest.raises(InputError):
        it.Decision("s", "c", "m", "2027-01-05", it.BUY, D("0.5"), D(1), NOW.replace(tzinfo=None), 0)
    with pytest.raises(InputError):
        state(cash="100", reserved="200")


def test_sizing_refuses_unconstrained_or_missing_rules() -> None:
    with pytest.raises(RuleMissing):
        it.SizingConfig(OrderRules.synthetic_unconstrained(), D(0), D(0))
    with pytest.raises(RuleMissing):
        it.SizingConfig(OrderRules(RuleValue(D(5000), SYNTHETIC_TEST, "t"), None, RuleValue(D(1000), SYNTHETIC_TEST, "t")),
                        D(0), D(0))


# --- limits ------------------------------------------------------------------------------------


def _intent(**kw: str) -> it.OrderIntent:
    r = it.size_intent(decision(**kw), state(), cfg(), NOW)  # type: ignore[arg-type]
    assert r.intent is not None
    return r.intent


def usage(confirmed: str = "0", reserved: str = "0", orders: int = 0) -> lm.DayUsage:
    return lm.DayUsage(D(confirmed), D(reserved), orders)


def test_final_order_passes_inside_limits() -> None:
    assert chk(_intent(w="0.5"), state(), usage(), limits()) == []


@pytest.mark.parametrize("kw,use,expected", [
    (dict(max_order_krw=D(100000)), usage(), "max_order_krw"),
    ({}, usage(confirmed="100000", reserved="60000"), "max_daily_krw"),
    (dict(max_position_weight=D("0.3")), usage(), "max_position_weight"),
    ({}, usage(orders=4), "max_orders_per_day"),
])
def test_each_limit_is_reported(kw: dict[str, object], use: lm.DayUsage, expected: str) -> None:
    out = chk(_intent(w="0.5"), state(), use, limits(**kw))
    assert expected in out


def test_cash_and_stale_intent_are_reported() -> None:
    i = _intent(w="0.5")
    # an intent sized before a reservation no longer matches the state it is checked against
    assert chk(i, state(reserved="200000"), usage(), limits()) == ["intent_inconsistent"]
    assert chk(i, state(version=8), usage(), limits()) == ["stale_intent"]


def test_sells_have_no_amount_limits() -> None:
    st = state(cash="0", btc="0.003")
    r = it.size_intent(decision(it.SELL, w="0"), st, cfg(), NOW)
    assert r.intent is not None and r.intent.worst_notional > D(200000)
    assert chk(r.intent, st, usage(confirmed="300000"), limits(max_order_krw=D(1000))) == []
    assert chk(r.intent, state(cash="0", btc="0.001"), usage(), limits()) == ["intent_inconsistent"]


def test_limits_only_tighten_while_running() -> None:
    cur = limits()
    assert lm.tighten(cur, limits(max_order_krw=D(10000), daily_loss_stop=D("-0.03"))).max_order_krw == D(10000)
    for loose in (dict(max_order_krw=D(300000)), dict(daily_loss_stop=D("-0.10")), dict(mdd_stop=D("0.5")),
                  dict(max_orders_per_day=5)):
        with pytest.raises(InputError):
            lm.tighten(cur, limits(**loose))


def _approval(**kw: object) -> lm.Approval:
    base: dict[str, object] = dict(approved_on="2027-03-01", candidate="B", market="KRW-BTC",
                                   start_cash_krw=D(300000), limits=limits(), journal_id="J-1")
    base.update(kw)
    return lm.Approval(**base)  # type: ignore[arg-type]


def _run(**kw: object) -> lm.RunScope:
    base: dict[str, object] = dict(candidate="B", market="KRW-BTC", start_cash_krw=D(300000), limits=limits(),
                                   journal_id="J-1")
    base.update(kw)
    return lm.RunScope(**base)  # type: ignore[arg-type]


def test_approval_scope_must_match() -> None:
    assert lm.approval_mismatches(_approval(), _run()) == []
    assert lm.approval_mismatches(_approval(), _run(limits=limits(max_order_krw=D(1000)))) == []
    assert lm.approval_mismatches(None, _run()) == ["no_approval"]
    assert "candidate" in lm.approval_mismatches(_approval(), _run(candidate="DDC-20"))
    assert "market" in lm.approval_mismatches(_approval(), _run(market="KRW-ETH"))
    assert "journal_id" in lm.approval_mismatches(_approval(), _run(journal_id="J-2"))
    assert "start_cash_krw" in lm.approval_mismatches(_approval(start_cash_krw=D(100000)), _run())
    assert "limit:max_daily_krw" in lm.approval_mismatches(_approval(), _run(limits=limits(max_daily_krw=D(10**6))))
    with pytest.raises(InputError):
        _approval(start_cash_krw=D(400000))


# --- kill --------------------------------------------------------------------------------------


KCFG = kl.KillConfig(daily_loss_stop=D("-0.05"), mdd_stop=D("0.2"))


def kin(**kw: object) -> kl.KillInputs:
    base: dict[str, object] = dict(phase=kl.MONITOR, now=NOW, state=state(), open_fills=(), mark_price=D(100000000),
                                   mark_time=NOW, day_start_equity=D(300000), peak_equity=D(300000),
                                   consecutive_errors=0, reconcile_ok=True, state_error=False,
                                   unresolved_unknown=False, server_time=NOW, decision_price_time=NOW)
    base.update(kw)
    return kl.KillInputs(**base)  # type: ignore[arg-type]


def test_clean_inputs_do_not_trip() -> None:
    assert kl.evaluate(KCFG, kin()) == []
    assert kl.evaluate(KCFG, kin(phase=kl.SUBMIT)) == []


@pytest.mark.parametrize("kw,prefix", [
    (dict(reconcile_ok=False), "reconcile_mismatch"),
    (dict(state_error=True), "order_state_error"),
    (dict(unresolved_unknown=True), "unresolved_unknown"),
    (dict(consecutive_errors=3), "adapter_errors"),
    (dict(server_time=NOW - timedelta(seconds=6)), "clock_skew"),
    (dict(server_time=None), "clock_unverified"),
    (dict(mark_price=None), "mark_unavailable"),
    (dict(mark_time=NOW - timedelta(seconds=31)), "mark_stale"),
    (dict(day_start_equity=D(0)), "evaluation_failed"),
    (dict(now=NOW.replace(tzinfo=None)), "evaluation_failed"),
    (dict(phase="later"), "evaluation_failed"),
])
def test_each_condition_trips(kw: dict[str, object], prefix: str) -> None:
    """Checklist 5: failures to evaluate are trips too."""
    out = kl.evaluate(KCFG, kin(**kw))
    assert any(r.startswith(prefix) for r in out), out


def test_decision_price_staleness_gates_submission_only() -> None:
    old = NOW - timedelta(seconds=601)
    assert any(r.startswith("decision_price_stale") for r in kl.evaluate(KCFG, kin(phase=kl.SUBMIT,
                                                                                    decision_price_time=old)))
    assert kl.evaluate(KCFG, kin(phase=kl.MONITOR, decision_price_time=old)) == []


def test_manual_kill_flag_trips_in_both_phases(tmp_path: Path) -> None:
    flag = tmp_path / "KILL"
    c = kl.KillConfig(daily_loss_stop=D("-0.05"), mdd_stop=D("0.2"), kill_flag_path=flag)
    assert kl.evaluate(c, kin()) == []
    flag.write_text("stop", encoding="utf-8")
    for phase in (kl.SUBMIT, kl.MONITOR):
        assert any(r.startswith("manual_kill_flag") for r in kl.evaluate(c, kin(phase=phase)))


def test_partial_buy_then_price_drop_trips_daily_loss() -> None:
    """Checklist 6: the provisional valuation sees a partly filled buy falling."""
    fill = kl.OpenFill(it.BUY, D("0.0015"), D(150000), D(75), D(100100000), D(100000000), D(100000000))
    assert kl.evaluate(KCFG, kin(open_fills=(fill,), mark_price=D(100000000))) == []
    out = kl.evaluate(KCFG, kin(open_fills=(fill,), mark_price=D(89000000)))
    assert any(r.startswith("daily_loss") for r in out), out
    # the confirmed-only view would not see it: no fill -> all cash, no loss
    assert kl.evaluate(KCFG, kin(mark_price=D(89000000))) == []


def test_provisional_equity_counts_fills_once() -> None:
    st = state(cash="300000")
    fill = kl.OpenFill(it.BUY, D("0.001"), D(100000), D(50), D(100100000), D(100000000), D(100000000))
    assert kl.provisional_equity(st, (fill,), D(100000000)) == D(300000) - D(50)
    sell = kl.OpenFill(it.SELL, D("0.001"), D(99000), D(50), D(99000000), D(99000000), D(99000000))
    st2 = state(cash="0", btc="0.001")
    assert kl.provisional_equity(st2, (sell,), D(100000000)) == D(99000) - D(50)


def test_fill_outside_limit_trips() -> None:
    bad = kl.OpenFill(it.BUY, D("0.001"), D(101000), D(0), D(100100000), D(101000000), D(101000000))  # avg 101,000,000 > limit
    assert "fill_outside_limit" in kl.evaluate(KCFG, kin(open_fills=(bad,)))


def test_mdd_uses_the_provisional_peak() -> None:
    out = kl.evaluate(KCFG, kin(state=state(cash="0", btc="0.003"), mark_price=D(79000000),
                                day_start_equity=D(240000), peak_equity=D(300000)))
    assert any(r.startswith("mdd") for r in out), out


class _Steps:
    def __init__(self, cancel_fails: bool = False, record_fails: bool = False):
        self.calls: list[str] = []
        self.cancel_fails, self.record_fails = cancel_fails, record_fails

    def cancel(self) -> None:
        self.calls.append("cancel")
        if self.cancel_fails:
            raise OSError("adapter down")

    def record(self, reasons: list[str]) -> None:
        self.calls.append("record")
        if self.record_fails:
            raise OSError("disk full")


def test_trip_cancels_first_then_records() -> None:
    """Checklist 7: cancellation comes first and does not depend on the record."""
    s = _Steps()
    k = kl.LiveKill(s.cancel, s.record)
    out = k.trip(["manual_kill_flag"])
    assert s.calls == ["cancel", "record"] and out.cancel_ok and out.record_ok and not out.stop_required
    assert k.latched and not k.allows_new_orders


def test_record_failure_still_cancels_and_requires_stop() -> None:
    s = _Steps(record_fails=True)
    k = kl.LiveKill(s.cancel, s.record)
    out = k.trip(["mdd"])
    assert s.calls == ["cancel", "record"] and out.cancel_ok and out.stop_required
    # a second trip retries both the cancellation and the missing record
    s.record_fails = False
    out2 = k.trip(["mdd"])
    assert s.calls == ["cancel", "record", "cancel", "record"] and out2.record_ok


def test_cancel_failure_does_not_skip_the_record() -> None:
    s = _Steps(cancel_fails=True)
    out = kl.LiveKill(s.cancel, s.record).trip(["x"])
    assert s.calls == ["cancel", "record"] and not out.cancel_ok and out.record_ok


def test_reset_needs_terminal_orders_reconciliation_and_confirm() -> None:
    s = _Steps()
    k = kl.LiveKill(s.cancel, s.record)
    k.trip(["x"])
    with pytest.raises(InputError):
        k.reset("RESET", orders_terminal=False, reconcile_ok=True)
    with pytest.raises(InputError):
        k.reset("RESET", orders_terminal=True, reconcile_ok=False)
    with pytest.raises(ValueError):
        k.reset("yes", orders_terminal=True, reconcile_ok=True)
    assert k.latched
    k.reset("RESET", orders_terminal=True, reconcile_ok=True)
    assert not k.latched


def test_restore_latched_starts_locked() -> None:
    s = _Steps()
    k = kl.LiveKill(s.cancel, s.record)
    k.restore_latched(["unclean_previous_run"])
    assert k.latched and k.reasons == ["unclean_previous_run"]


# --- readiness ---------------------------------------------------------------------------------


FEE = rd.FeeConfirmation(D("0.0005"), "2027-03-01", rd.FEE_SOURCE_OWNER)


def test_best_case_still_not_live_ready() -> None:
    """Checklist 10: in this scope the adapter reason always remains. PR B implements the four
    component reasons (mock execution), so only `live_adapter_not_implemented` is left."""
    r = rd.live_readiness(rules(DOC_PUBLIC), FEE, _approval(), _run())
    assert r.status == NOT_LIVE_READY
    assert r.reasons == [rd.ADAPTER]
    for reason in rd.COMPONENT_REASONS:
        assert reason not in r.reasons
    assert set(FIXED_NOT_READY_REASONS) - {rd.ACCOUNT_FEE} == set(rd.IMPLEMENTED_COMPONENTS)


@pytest.mark.parametrize("bad", [
    rules(SYNTHETIC_TEST),
    rules(UNCONFIRMED, step=None),
    OrderRules.synthetic_unconstrained(),
    OrderRules(RuleValue(D(5000), DOC_PUBLIC, DOC), None, RuleValue(D(1000), DOC_PUBLIC, DOC)),
    OrderRules(RuleValue(D(0), DOC_PUBLIC, DOC), RuleValue(D("0.0001"), DOC_PUBLIC, DOC),
               RuleValue(D(1000), DOC_PUBLIC, DOC)),
])
def test_rules_must_all_be_doc_public_and_positive(bad: OrderRules) -> None:
    r = rd.live_readiness(bad, FEE, _approval(), _run())
    assert rd.RULES_UNCONFIRMED in r.reasons and r.details[rd.RULES_UNCONFIRMED]


@pytest.mark.parametrize("fee", [None, rd.FeeConfirmation(0.0005, "2027-03-01", "x"),
                                 rd.FeeConfirmation(D("0.0005"), "", "x"), rd.FeeConfirmation(D(1), "2027-03-01", "x"),
                                 rd.FeeConfirmation(D("0.0005"), "2027-03-01", " ")])
def test_fee_must_be_confirmed(fee: rd.FeeConfirmation | None) -> None:
    assert rd.ACCOUNT_FEE in rd.live_readiness(rules(DOC_PUBLIC), fee, _approval(), _run()).reasons


def test_approval_mismatch_keeps_owner_reason() -> None:
    r = rd.live_readiness(rules(DOC_PUBLIC), FEE, _approval(), _run(candidate="DDC-20"))
    assert rd.OWNER_APPROVAL in r.reasons and "candidate" in r.details[rd.OWNER_APPROVAL]
    assert rd.OWNER_APPROVAL in rd.live_readiness(rules(DOC_PUBLIC), FEE, None, _run()).reasons


def test_components_are_marked_implemented_only_by_pr_b() -> None:
    assert rd.IMPLEMENTED_COMPONENTS == frozenset(rd.COMPONENT_REASONS)


@pytest.mark.parametrize("bad", ["2027-01- 5", "2027-1-05", "2027-W01-1", "20270105  ", "2027-01-5 "])
def test_record_date_must_be_canonical_iso(bad: str) -> None:
    """Checklist 14: a non-canonical spelling of a date would give the same decision a second key."""
    with pytest.raises(InputError):
        decision(record_date=bad)
    assert it.decision_key(decision()) == it.decision_key(decision(record_date="2027-01-05"))


# --- review 1 regressions ----------------------------------------------------------------------


def test_intent_carries_its_creation_time() -> None:
    later = NOW + timedelta(minutes=5)
    r = it.size_intent(decision(), state(), cfg(), later)
    assert r.intent is not None and r.intent.created_at == later
    with pytest.raises(InputError):
        it.size_intent(decision(), state(), cfg(), later.replace(tzinfo=None))


def test_tiny_positive_target_never_liquidates_everything() -> None:
    """Checklist 9: only w = 0 sells the whole holding, whatever the rounding."""
    st = state(cash="0", btc="0.0012")
    r = it.size_intent(decision(it.SELL, w="1e-12"), st, cfg(), NOW)
    assert r.intent is not None and r.intent.quantity == D("0.0011")
    one = it.size_intent(decision(it.SELL, w="1e-12"), state(cash="0", btc="0.0001"), cfg(), NOW)
    assert one.intent is None and one.reason == it.NO_INTENT_NO_GAP


def test_unreadable_kill_flag_trips(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Checklist 5: a permission error is not 'no flag'."""
    c = kl.KillConfig(daily_loss_stop=D("-0.05"), mdd_stop=D("0.2"), kill_flag_path=tmp_path / "KILL")

    def denied(path: object, *a: object, **k: object) -> object:
        raise PermissionError("denied")

    monkeypatch.setattr(kl.os, "stat", denied)
    assert any(r.startswith("kill_flag_unreadable") for r in kl.evaluate(c, kin()))


@pytest.mark.parametrize("offset,prefix", [(600, "decision_price_stale"), (-3600, "decision_price_future")])
def test_decision_price_boundary_and_future(offset: int, prefix: str) -> None:
    out = kl.evaluate(KCFG, kin(phase=kl.SUBMIT, decision_price_time=NOW - timedelta(seconds=offset)))
    assert any(r.startswith(prefix) for r in out), out
    assert kl.evaluate(KCFG, kin(phase=kl.SUBMIT, decision_price_time=NOW - timedelta(seconds=599))) == []


def test_single_execution_outside_limit_is_not_hidden_by_the_average() -> None:
    # two equal fills at 99,000,000 and 101,000,000 against a 100,000,000 limit: average on the limit
    f = kl.OpenFill(it.BUY, D("0.002"), D(200000), D(0), D(100000000), D(101000000), D(99000000))
    assert "fill_outside_limit" in kl.evaluate(KCFG, kin(open_fills=(f,)))
    s = kl.OpenFill(it.SELL, D("0.002"), D(200000), D(0), D(100000000), D(99000000), D(101000000))
    assert "fill_outside_limit" in kl.evaluate(KCFG, kin(state=state(cash="0", btc="0.003"), open_fills=(s,)))
    with pytest.raises(InputError):
        kl.OpenFill(it.BUY, D("0.001"), D(100000), D(0), D(100000000), None, None)


@pytest.mark.parametrize("kw", [dict(state_error=None), dict(unresolved_unknown=None), dict(reconcile_ok="false"),
                                dict(consecutive_errors=-1), dict(consecutive_errors=True),
                                dict(open_fills=("x",)), dict(extra_reasons=("",))])
def test_malformed_safety_inputs_trip(kw: dict[str, object]) -> None:
    out = kl.evaluate(KCFG, kin(**kw))
    assert any(r.startswith("evaluation_failed") for r in out), out


# --- review 2 regressions ----------------------------------------------------------------------


@pytest.mark.parametrize("terminal,reconciled", [("false", "false"), (1, True), (True, None)])
def test_malformed_reset_inputs_keep_the_latch(terminal: object, reconciled: object) -> None:
    s = _Steps()
    k = kl.LiveKill(s.cancel, s.record)
    k.trip(["x"])
    with pytest.raises(InputError):
        k.reset("RESET", terminal, reconciled)  # type: ignore[arg-type]
    assert k.latched and not k.allows_new_orders


def test_check_uses_the_intents_own_fee() -> None:
    import dataclasses
    i = _intent(w="0.5")
    for tampered in (dataclasses.replace(i, worst_notional=i.worst_notional + 1),
                     dataclasses.replace(i, worst_fee=D(0)),
                     dataclasses.replace(i, fee_rate=D(0)),
                     dataclasses.replace(i, fee_rate=D(0), worst_fee=D(0))):
        assert chk(tampered, state(), usage(), limits()) == ["intent_inconsistent"]


def test_removing_the_fee_no_longer_passes_cash() -> None:
    """Review 3: a fee set to 0 is inconsistent with the intent's confirmed rate."""
    import dataclasses
    i = _intent(w="0.5")
    no_fee = dataclasses.replace(i, worst_fee=D(0))
    assert chk(no_fee, state(), usage(), limits(max_position_weight=D(1))) == ["intent_inconsistent"]


@pytest.mark.parametrize("quote", [D(0), D(1), D(10**9)])
def test_inconsistent_fill_amounts_are_refused(quote: D) -> None:
    with pytest.raises(InputError):
        kl.OpenFill(it.BUY, D("0.0015"), quote, D(75), D(100100000), D(100000000), D(100000000))


def test_unfilled_order_has_no_amounts() -> None:
    kl.OpenFill(it.BUY, D(0), D(0), D(0), D(100000000), None, None)
    with pytest.raises(InputError):
        kl.OpenFill(it.BUY, D(0), D(5), D(0), D(100000000), None, None)
    with pytest.raises(InputError):  # inverted best/worst for a buy
        kl.OpenFill(it.BUY, D("0.001"), D(100000), D(0), D(100100000), D(99000000), D(101000000))


def test_partial_reduction_never_oversells_by_rounding() -> None:
    """Checklist 9: 0.5 + 1e-12 leaves at least the target; the gap bound is checked exactly."""
    st = state(cash="0", btc="0.0012")
    r = it.size_intent(decision(it.SELL, w="0.500000000001"), st, cfg(), NOW)
    assert r.intent is not None and r.intent.quantity == D("0.0005")
    exact = it.size_intent(decision(it.SELL, w="0.5"), st, cfg(), NOW)
    assert exact.intent is not None and exact.intent.quantity == D("0.0006")


def test_target_weight_precision_is_bounded() -> None:
    with pytest.raises(InputError):
        decision(it.SELL, w="0.5000000000001")  # 13 places


# --- review 3 regressions ----------------------------------------------------------------------


def test_sizing_respects_the_fee_inclusive_cash_exactly() -> None:
    st = it.StrategyState(D("10004." + "9" * 24), D(0), D(0), 7)  # 10005 - 1E-24, written exactly
    r = it.size_intent(decision(w="1", price="100000000"), st, cfg(slip="0"), NOW)
    assert r.intent is None or r.intent.worst_cost <= st.available_cash
    ok = it.StrategyState(D("10005"), D(0), D(0), 7)
    r2 = it.size_intent(decision(w="1", price="100000000"), ok, cfg(slip="0"), NOW)
    assert r2.intent is not None and r2.intent.worst_cost == D("10005")
    assert chk(r2.intent, st, usage(), limits(max_position_weight=D(1))) == ["intent_inconsistent"]


@pytest.mark.parametrize("side,quote", [(it.BUY, D(160000)), (it.BUY, D(200000)), (it.SELL, D(160000)),
                                        (it.SELL, D(200000))])
def test_average_must_lie_strictly_between_different_extremes(side: str, quote: D) -> None:
    worst, best = (D(100000000), D(80000000)) if side == it.BUY else (D(80000000), D(100000000))
    with pytest.raises(InputError):
        kl.OpenFill(side, D("0.002"), quote, D(80), D(100000000), worst, best)
    kl.OpenFill(side, D("0.002"), D(180000), D(80), D(100000000), worst, best)


def test_equal_extremes_require_the_exact_quote() -> None:
    kl.OpenFill(it.BUY, D("0.001"), D(100000), D(0), D(100100000), D(100000000), D(100000000))
    with pytest.raises(InputError):
        kl.OpenFill(it.BUY, D("0.001"), D(100001), D(0), D(100100000), D(100000000), D(100000000))


def test_impossible_provisional_balance_trips() -> None:
    sell = kl.OpenFill(it.SELL, D("0.001"), D(100000), D(50), D(100000000), D(100000000), D(100000000))
    out = kl.evaluate(KCFG, kin(state=state(cash="300000", btc="0"), open_fills=(sell,)))
    assert any(r.startswith("evaluation_failed") for r in out), out
    buy = kl.OpenFill(it.BUY, D("0.004"), D(400000), D(200), D(100100000), D(100000000), D(100000000))
    out2 = kl.evaluate(KCFG, kin(state=state(cash="300000"), open_fills=(buy,)))
    assert any(r.startswith("evaluation_failed") for r in out2), out2


# --- review 4 regressions ----------------------------------------------------------------------


@pytest.mark.parametrize("make", [
    lambda: decision(w="0.5000000000001"),
    lambda: it.SizingConfig(rules(), D("0.0005"), D("0.001") - D("1E-13")),
    lambda: kl.KillConfig(daily_loss_stop=D("-0.05") - D("5E-13"), mdd_stop=D("0.2")),
    lambda: limits(mdd_stop=D("0.2") + D("1E-13")),
    lambda: state(cash="1E+16"),
    lambda: it.StrategyState(D("1." + "0" * 24 + "1"), D(0), D(0), 0),
])
def test_inputs_finer_than_the_caps_are_refused(make: object) -> None:
    with pytest.raises(InputError):
        make()  # type: ignore[operator]


def test_limit_price_respects_the_exact_slippage_bound() -> None:
    s = D("0.001") - D("1E-12")
    assert it.limit_price(it.BUY, D(100000000), s, D(1000)) == D(100099000)
    assert it.limit_price(it.SELL, D(100000000), s, D(1000)) == D(99901000)  # bound 99,900,000.0001 -> up
    assert it.limit_price(it.BUY, D(100000000), D("0.001"), D(1000)) == D(100100000)


def test_loss_and_drawdown_are_compared_exactly() -> None:
    c = kl.KillConfig(daily_loss_stop=D("-0.05"), mdd_stop=D("0.2"))
    # equity exactly at the stop trips; one won above does not
    at = kin(state=state(cash="285000"), day_start_equity=D(300000), peak_equity=D(300000))
    assert any(r.startswith("daily_loss") for r in kl.evaluate(c, at))
    above = kin(state=state(cash="285001"), day_start_equity=D(300000), peak_equity=D(300000))
    assert not any(r.startswith("daily_loss") for r in kl.evaluate(c, above))
    fine = kin(state=state(cash="284999.999999999999"), day_start_equity=D(300000), peak_equity=D(300000))
    assert any(r.startswith("daily_loss") for r in kl.evaluate(c, fine))
    dd = kin(state=state(cash="240000"), day_start_equity=D(240000), peak_equity=D(300000))
    assert any(r.startswith("mdd") for r in kl.evaluate(c, dd))


def test_intent_must_agree_with_its_decision() -> None:
    import dataclasses
    i = _intent(w="0.5")
    st = state(cash="300000", btc="0.01")
    for bad in (dataclasses.replace(i, side=it.SELL), dataclasses.replace(i, state_version=8),
                dataclasses.replace(i, key="0" * 32)):
        assert "intent_inconsistent" in chk(bad, st if bad.state_version == 7 else state(version=8), usage(),
                                                 limits())


def test_fee_source_must_be_the_owner_account_screen() -> None:
    est = rd.FeeConfirmation(D("0.0005"), "2027-03-01", "synthetic backtest estimate")
    r = rd.live_readiness(rules(DOC_PUBLIC), est, _approval(), _run())
    assert rd.ACCOUNT_FEE in r.reasons and "source_not_owner_account_screen" in r.details[rd.ACCOUNT_FEE]


# --- review 5 regressions ----------------------------------------------------------------------


def test_sizing_fee_must_be_the_owner_confirmed_fee() -> None:
    """Review 5: a zero-fee sizing config cannot pass when the confirmed fee is 0.0005."""
    zero = cfg(fee="0")
    st = state(cash="100000")
    r = it.size_intent(decision(w="1"), st, zero, NOW)
    assert r.intent is not None
    assert chk(r.intent, st, usage(), limits(max_position_weight=D(1)), c=zero) == ["fee_not_confirmed_rate"]
    assert chk(r.intent, st, usage(), limits(max_position_weight=D(1)), c=zero,
               fee=it.FeeConfirmation(D(0), "2027-03-01", "estimate")) == ["fee_not_confirmed_rate"]


def test_swapped_sell_quantity_is_refused() -> None:
    """Review 5: a partial-reduction sell cannot be swapped for a full liquidation."""
    import dataclasses
    st = state(cash="0", btc="0.002")
    r = it.size_intent(decision(it.SELL, w="0.5"), st, cfg(), NOW)
    assert r.intent is not None and r.intent.quantity == D("0.001")
    n = D("0.002") * r.intent.limit_price
    swapped = dataclasses.replace(r.intent, quantity=D("0.002"), worst_notional=n, worst_fee=n * D("0.0005"))
    assert chk(swapped, st, usage(), limits()) == ["intent_inconsistent"]
    assert chk(r.intent, st, usage(), limits()) == []


def test_switch_logging_failure_still_cancels_and_records(monkeypatch: pytest.MonkeyPatch) -> None:
    import moneylab.risk.kill_switch as ks

    def boom(*a: object, **k: object) -> None:
        raise OSError("log disk full")

    monkeypatch.setattr(ks.log, "warning", boom)
    s = _Steps()
    k = kl.LiveKill(s.cancel, s.record)
    out = k.trip(["manual_kill_flag"])
    assert s.calls == ["cancel", "record"] and out.record_ok and k.latched and not k.allows_new_orders
    assert any(e.startswith("switch_trip_failed") for e in out.errors)


def test_times_are_compared_in_utc_across_a_dst_fold() -> None:
    from datetime import tzinfo

    class FoldZone(tzinfo):
        """Fall-back hour: fold 0 is UTC-4, fold 1 is UTC-5 (no tzdata needed)."""

        def utcoffset(self, dt: datetime | None) -> timedelta:
            return timedelta(hours=-5 if dt is not None and dt.fold else -4)

        def dst(self, dt: datetime | None) -> timedelta:
            return timedelta(0)

    ny = FoldZone()
    mark = datetime(2026, 11, 1, 1, 30, 0, tzinfo=ny, fold=0)  # EDT
    now = datetime(2026, 11, 1, 1, 30, 1, tzinfo=ny, fold=1)  # EST, 3601 s later
    out = kl.evaluate(KCFG, kin(now=now, mark_time=mark, server_time=now))
    assert any(r.startswith("mark_stale") for r in out), out


def test_post_check_grid_uses_exact_arithmetic() -> None:
    fine = OrderRules(RuleValue(D(5000), SYNTHETIC_TEST, "t"), RuleValue(D("0.0001"), SYNTHETIC_TEST, "t"),
                      RuleValue(D("1E-24"), SYNTHETIC_TEST, "t"))
    r = it.size_intent(decision(w="0.5"), state(), it.SizingConfig(fine, D("0.0005"), D("0.001")), NOW)
    assert r.intent is not None
