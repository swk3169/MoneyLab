"""LT-FWD-02 DDC-20 engine (preregistration docs/research_lowturn_ddc20_preregistration.md, frozen at sha256 ce54e90a...).

Pure and offline: no network, no files. DDC-20 holds a fraction of the cell's equity in KRW-BTC so that the equity
stays above a floor of 80 % of its own peak: target = 0 when the cushion E - F is below 5 % of E, else
min(40 %, 2 (E - F) / E). It reduces on any day, increases only at month end, and locks (cash for the rest of the
period) when the target is 0, no order is open and the BTC left cannot be sold.

The rules the preregistration inherits from LT-FWD-01 (costs, fill timing and search, measurement, the exit plan,
the risk watch of stop rule 1) are taken from src/moneylab/backtest/lt_fwd.py, which is not changed. `step` copies
the order of LT-FWD-01 `_step` (finish an open fill search, decide, attempt the fill, measure); only the decision is
DDC-20's (sections 4.3 - 4.8), and the risk watch names DDC as the candidate. B2 and B3 run on the LT-FWD-01 engine
unchanged (lt_fwd.step with its deciders).

Choices the preregistration leaves open are listed in DECISIONS and docs/lt_fwd_02_implementation_decisions.md
(inherited "알려진 한계" 1).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, fields, replace
from datetime import datetime, timedelta
from decimal import Decimal, localcontext
from typing import Any

from moneylab.backtest import lt_fwd as lf
from moneylab.backtest.costs import PRECISION, CostModel
from moneylab.backtest.data import CONFIRM_DELAY, AsOfView, BarSeries
from moneylab.backtest.execution import SCENARIOS, find_fill
from moneylab.backtest.ledger import DailyRow, Ledger
from moneylab.backtest.order_rules import OrderRules, plan_buy, plan_sell
from moneylab.backtest.vt_m60 import fill_rules, order_rules
from moneylab.domain.bars import utc_iso

STUDY_ID = "LT-FWD-02"
PREREG_PATH = "docs/research_lowturn_ddc20_preregistration.md"
PREREG_SHA256 = "ce54e90ad89efdba2fd1c9a27382a67bb14299c89deb4130f33cf0400ea5eedb"
CANDIDATE = "DDC"
STRATEGIES = (CANDIDATE, "B2", "B3")  # the daily cells: DDC-20 and the daily baselines (section 5)
DAY = timedelta(days=1)

FLOOR_RATIO = Decimal("0.8")
MULTIPLIER = Decimal(2)
TARGET_CAP = Decimal("0.40")
ZERO_CUSHION = Decimal("0.05")  # target 0 when E - F < 0.05 E
CTRL_WEIGHT = Decimal("0.50")  # N_ctrl: 0.40 > w - 0.10, i.e. w < 0.50
BAND = lf.BAND

# strategy state (4.1)
INITIAL, ACTIVE_RISK, LOCKED = "INITIAL", "ACTIVE_RISK", "LOCKED"
# applied rule of a decision (4.8)
INITIAL_ENTRY, ZERO_EXIT, DAILY_REDUCE, MONTH_END, NO_ORDER_RULE, EXIT_PLAN_RULE = (
    "INITIAL_ENTRY", "ZERO_EXIT", "DAILY_REDUCE", "MONTH_END", "NO_ORDER", "EXIT_PLAN")
RULES = (INITIAL_ENTRY, ZERO_EXIT, DAILY_REDUCE, MONTH_END, NO_ORDER_RULE, EXIT_PLAN_RULE)
# keep reasons and cancel reasons (4.8, fixed lists)
SIGNAL_MISSING, INITIAL_PENDING, ZERO_EXIT_PENDING, SAME_DIRECTION = (
    "SIGNAL_MISSING", "INITIAL_PENDING", "ZERO_EXIT_PENDING", "SAME_DIRECTION")
KEEP_REASONS = (SIGNAL_MISSING, INITIAL_PENDING, ZERO_EXIT_PENDING, SAME_DIRECTION)
TARGET_POSITIVE, ZERO_EXIT_REPLACE, ZERO_EXIT_CANCEL, NO_ORDER_OR_OPPOSITE, VIRTUAL_EXIT_CANCEL = (
    "TARGET_POSITIVE", "ZERO_EXIT_REPLACE", "ZERO_EXIT", "NO_ORDER_OR_OPPOSITE", "VIRTUAL_EXIT")
CANCEL_REASONS = (TARGET_POSITIVE, ZERO_EXIT_REPLACE, ZERO_EXIT_CANCEL, NO_ORDER_OR_OPPOSITE, VIRTUAL_EXIT_CANCEL)

DECISIONS = (
    "X1 the INITIAL -> ACTIVE_RISK change happens in step 1 of the first decision after the entry fill is booked "
    "(also on a signal-missing day and on the exit day); its date is that decision's signal day",
    "X2 the 40 % cap is compared exactly (2 (E - F) >= 0.40 E); below the cap u = 2 (E - F) / E is one Decimal "
    "division at 50 digits, the only rounded value of the target",
    "X3 the peak date is the first signal day the peak value was reached (INIT while the initial capital is the "
    "peak); the peak is updated in step 4, so INITIAL and LOCKED days count and signal-missing and exit days do not",
    "X4 a decision of step 8 with Q = 0 records rule ZERO_EXIT and new NO_ORDER; with a refused full sale rule "
    "ZERO_EXIT and new REFUSED; both lock the cell in that decision",
    "X5 the lock record keeps the signal day, the decision drawdown 1 - E_D / H_D, the quantity left and the "
    "remaining signal days (J0 + 363 - lock day; the exit day included)",
    "X6 a new sell of DAILY_REDUCE or ZERO_EXIT (ORDER or REFUSED) records control.counted = (w_D < 0.50, i.e. "
    "0.40 > w_D - 0.10); N_ctrl counts filled non-virtual sells whose placing decision has counted = True",
    "X7 every ACTIVE_RISK month-end decision with target < 0.40 records month_end_40: B_DDC (KRW of the buy it "
    "placed, else 0) and B40 (the buy a 40 % target would place from the same ledger and open order, else 0)",
    "X8 the exit plan (J0 + 363) is LT-FWD-01 _exit_step unchanged: it uses C_D or the last measured price, "
    "cancels an open order with reason VIRTUAL_EXIT and records rule EXIT_PLAN; LOCKED cells run it too",
    "X9 the decision price of every other DDC decision is C_D only (4.4); no C_D is INPUT_MISSING no_daily_close",
    "X10 the stop rule 1 confirmation check is the first weekly check (9.3: a Monday M with M - D_0 >= 7 days) whose "
    "exclusive end is later than the exceeding measurement, or the final check if that Monday is not before "
    "J0 + 365 days (LT-FWD-01 D6 with the LT-FWD-02 first weekly check)",
)


class DdcError(lf.LtFwdError):
    """Input or state the DDC engine cannot use."""


@dataclass
class DdcState(lf.CellState):
    """LT-FWD-01 cell state plus the DDC items of the end state (4.8)."""

    ddc: str = INITIAL
    ddc_changed: datetime | None = None  # signal day of the last strategy-state change
    high: Decimal = lf.CAPITAL  # H_D: max(E_init, E_D of the decisions that reached step 4)
    high_day: datetime | None = None  # None: INIT
    pending_rule: str | None = None  # applied rule of the decision that placed the open order
    lock: dict[str, Any] | None = None

    @classmethod
    def initial_ddc(cls, scenario: str, capital: Decimal = lf.CAPITAL) -> DdcState:
        if scenario not in lf.SCENARIOS_DAILY:
            raise DdcError(f"unknown scenario {scenario}")
        return cls(CANDIDATE, scenario, capital, entry_phase=True, capital=capital, high=capital)


def first_weekly_monday(cal: lf.Calendar) -> datetime:
    """9.3: the first Monday whose window [D_0, Monday) has at least 7 expected daily buckets."""
    day = cal.d0 + 7 * DAY
    while day.weekday() != 0:
        day += DAY
    return day


def scheduled_check(cal: lf.Calendar, exceed_time: datetime) -> str:
    """X10: LT-FWD-01 Calendar.scheduled_check, never before the first weekly check."""
    day = exceed_time.replace(hour=0, minute=0, second=0, microsecond=0) + DAY
    while day.weekday() != 0:
        day += DAY
    day = max(day, first_weekly_monday(cal))
    return "final" if day >= cal.j0 + lf.PERIOD_DAYS * DAY else utc_iso(day)


def target_weight(equity: Decimal, high: Decimal) -> Decimal:
    """4.2: 0 when E - F < 0.05 E, else min(0.40, 2 (E - F) / E), F = 0.8 H (X2)."""
    cushion = equity - FLOOR_RATIO * high
    if cushion < ZERO_CUSHION * equity:
        return Decimal(0)
    if MULTIPLIER * cushion >= TARGET_CAP * equity:
        return TARGET_CAP
    return MULTIPLIER * cushion / equity


def regular_side(target: Decimal, w: Decimal, day: datetime) -> tuple[str | None, str]:
    """Steps 9 - 11 for a positive target: (side, rule)."""
    if target <= w - BAND:
        return "sell", DAILY_REDUCE
    if lf.month_end(day) and abs(target - w) >= BAND:
        return ("buy" if target > w else "sell"), MONTH_END
    return None, NO_ORDER_RULE


def _dt(t: datetime | None) -> str | None:
    return None if t is None else utc_iso(t)


def _order_ref(st: DdcState, reason: str) -> dict[str, Any]:
    assert st.pending is not None
    return lf._ref(st.pending) | {"reason": reason, "original_rule": st.pending_rule}


def _plan(st: DdcState, side: str, target: Decimal, equity: Decimal, price: Decimal, costs: CostModel,
          rules: OrderRules) -> tuple[Decimal | None, Decimal | None, str | None]:
    """Inherited order size (krw for a buy, quantity for a sell) and the minimum-order check at price C_D:
    (krw, quantity, refused)."""
    if side == "buy":
        krw = min(st.cash, target * equity - st.qty * price)
        bplan = plan_buy(krw if krw > 0 else Decimal(0), price, costs, rules)
        return (krw, None, None) if bplan.leg is not None else (None, None, str(bplan.refused))
    q_want = st.qty if target == 0 else min(st.qty, (st.qty * price - target * equity) / price)
    splan = plan_sell(q_want if q_want > 0 else Decimal(0), price, costs, rules)
    return (None, splan.quantity, None) if splan.leg is not None else (None, None, str(splan.refused))


def _buy40(st: DdcState, equity: Decimal, w: Decimal, price: Decimal, day: datetime, costs: CostModel,
           rules: OrderRules) -> Decimal:
    """B40 (X7): the KRW of the buy a 40 % target would place from this state (4.6 positive column, steps 9 - 11)."""
    pending = None if st.pending_rule == ZERO_EXIT else st.pending
    side, _ = regular_side(TARGET_CAP, w, day)
    if side != "buy" or (pending is not None and pending.side == "buy"):
        return Decimal(0)
    krw, _, refused = _plan(st, "buy", TARGET_CAP, equity, price, costs, rules)
    return Decimal(0) if refused is not None or krw is None else krw


def decide(st: DdcState, day: datetime, cal: lf.Calendar, c_d: Decimal | None, decided_at: datetime,
           costs: CostModel, rules: OrderRules, force_missing: str | None = None) -> dict[str, Any]:
    """Steps 3 - 11 of one regular DDC decision (4.3 - 4.7) on `st`, which is changed (open order, strategy state,
    peak, lock). Step 1 (fills, INITIAL -> ACTIVE_RISK) is done by the caller. Returns the decision-record items."""
    spec = SCENARIOS[st.scenario]
    out: dict[str, Any] = {"existing": lf.NONE, "new": lf.NO_ORDER}

    def keep(reason: str) -> None:
        out.update(existing=lf.KEPT, kept=_order_ref(st, reason))

    def cancel(reason: str) -> None:
        out.update(existing=lf.CANCELLED, cancelled=_order_ref(st, reason))
        st.pending, st.pending_rule = None, None

    def place(side: str, target: Decimal, equity: Decimal, rule: str) -> None:
        assert c_d is not None
        krw, qty, refused = _plan(st, side, target, equity, c_d, costs, rules)
        if refused is not None:
            out.update(new=lf.REFUSED, refused=refused)
            return
        st.pending = lf.Pending(day, side, decided_at, spec.order_time(day), c_d, krw=krw, quantity=qty,
                                entry=rule == INITIAL_ENTRY)
        st.pending_rule = rule
        out.update(new=lf.ORDER, order=lf._ref(st.pending))

    def lock(equity: Decimal) -> None:
        st.ddc, st.ddc_changed = LOCKED, day
        st.lock = {"day": utc_iso(day), "decision_drawdown": str(1 - equity / st.high), "quantity": str(st.qty),
                   "remaining_signal_days": (cal.final - day) // DAY}

    # step 3: no signal
    if force_missing is not None or c_d is None:
        out.update(result=lf.INPUT_MISSING, reason=force_missing or "no_daily_close", rule=None, target=None,
                   signal={})
        if st.pending is not None:
            keep(SIGNAL_MISSING)
        return out
    # step 4: equity, peak, target
    equity = st.cash + st.qty * c_d
    if equity > st.high:
        st.high, st.high_day = equity, day
    floor = FLOOR_RATIO * st.high
    target = target_weight(equity, st.high)
    w = st.qty * c_d / equity if equity > 0 else Decimal(0)
    out.update(result=lf.TARGET, target=str(target), current_weight=str(w), reason=None, signal={
        "equity": str(equity), "high": str(st.high), "high_day": _dt(st.high_day) or "INIT", "floor": str(floor),
        "cushion": str(equity - floor), "target": str(target), "weight": str(w)})
    # step 5: locked
    if st.ddc == LOCKED:
        if st.pending is not None:
            raise DdcError("a LOCKED cell has an open order")
        out["rule"] = NO_ORDER_RULE
        return out
    # step 6: initial entry
    if st.ddc == INITIAL:
        out["rule"] = INITIAL_ENTRY
        if st.pending is not None:
            keep(INITIAL_PENDING)
        else:
            place("buy", target, equity, INITIAL_ENTRY)
        return out
    month_end_buy = lf.month_end(day) and target < TARGET_CAP
    b40 = _buy40(st, equity, w, c_d, day, costs, rules) if month_end_buy else None
    # step 7: the open order (4.6)
    if st.pending is not None:
        if target == 0:
            if st.pending_rule == ZERO_EXIT:
                keep(ZERO_EXIT_PENDING)
                out["rule"] = ZERO_EXIT
                return _with_buy40(out, b40)
            cancel(ZERO_EXIT_REPLACE if st.pending.side == "sell" else ZERO_EXIT_CANCEL)
        elif st.pending_rule == ZERO_EXIT:
            cancel(TARGET_POSITIVE)
    if target == 0:  # step 8
        out["rule"] = ZERO_EXIT
        if st.qty == 0:
            lock(equity)
        else:
            place("sell", target, equity, ZERO_EXIT)
            if out["new"] == lf.REFUSED:
                lock(equity)
    else:  # steps 9 - 11
        side, rule = regular_side(target, w, day)
        out["rule"] = rule
        if st.pending is not None:  # R: inherited same-direction keep
            if side == st.pending.side:
                keep(SAME_DIRECTION)
                return _with_buy40(out, b40)
            cancel(NO_ORDER_OR_OPPOSITE)
        if side is not None:
            place(side, target, equity, rule)
    if out["rule"] in (DAILY_REDUCE, ZERO_EXIT) and out["new"] in (lf.ORDER, lf.REFUSED):  # a new sell (X6)
        out["control"] = {"weight": str(w), "counted": w < CTRL_WEIGHT}
    if b40 is not None:
        bought = st.pending.krw if out["new"] == lf.ORDER and st.pending is not None and st.pending.side == "buy" else None
        out["month_end_40"] = {"b_ddc": str(bought or Decimal(0)), "b40": str(b40),
                               "reduced": b40 > (bought or Decimal(0))}
    return out


def _with_buy40(out: dict[str, Any], b40: Decimal | None) -> dict[str, Any]:
    if b40 is not None:  # a kept order places nothing: B_DDC = 0
        out["month_end_40"] = {"b_ddc": "0", "b40": str(b40), "reduced": b40 > 0}
    return out


def step(st: DdcState, day: datetime, daily: BarSeries, hourly: BarSeries, cal: lf.Calendar, *,
         now: datetime | None, ledger: Ledger | None = None, costs: CostModel | None = None,
         rules: OrderRules | None = None, trial: bool = False, force_missing: str | None = None) -> lf.StepResult:
    """Signal day `day` of the DDC cell; the same contract as LT-FWD-01 `step` (`st` is not changed)."""
    with localcontext() as ctx:
        ctx.prec = PRECISION
        return _step(st, day, daily, hourly, cal, now, ledger if ledger is not None else Ledger(st.capital),
                     costs or lf.costs_for(st.scenario, lf.FEE_BPS, st.capital), rules or order_rules(), trial,
                     force_missing)


def _step(st0: DdcState, day: datetime, daily: BarSeries, hourly: BarSeries, cal: lf.Calendar, now: datetime | None,
          ledger: Ledger, costs: CostModel, rules: OrderRules, trial: bool, force_missing: str | None
          ) -> lf.StepResult:
    if not isinstance(st0, DdcState) or st0.strategy != CANDIDATE:
        raise DdcError("the DDC step needs a DDC state")
    day = lf._midnight(day, "day")
    if not cal.d0 <= day <= cal.final:
        raise DdcError(f"{utc_iso(day)} is outside D_0 .. J0 + 363")
    if st0.last_day is not None and day != st0.last_day + DAY:
        raise DdcError(f"step {utc_iso(day)} does not follow {utc_iso(st0.last_day)}")
    if st0.last_day is None and day != cal.d0:
        raise DdcError("the first step is D_0")
    st = replace(st0, pending=None if st0.pending is None else replace(st0.pending), g1_missing=list(st0.g1_missing),
                 lock=None if st0.lock is None else dict(st0.lock))
    spec = SCENARIOS[st.scenario]
    exec_rules = fill_rules(rules)
    decided_at = day + DAY + CONFIRM_DELAY
    next_decision = decided_at + DAY
    val_time = lf.MEASURE.ref_time(day)
    if now is not None and now < val_time + CONFIRM_DELAY:
        raise DdcError(f"run time {utc_iso(now)} is before the measurement bar is confirmed "
                       f"({utc_iso(val_time + CONFIRM_DELAY)})")

    def seen_by(t: datetime) -> datetime:
        return t if now is None else min(t, now - CONFIRM_DELAY)

    def search_over(deadline: datetime) -> bool:
        return now is None or now - CONFIRM_DELAY >= deadline
    progress0, risk0, ddc0 = st0.progress, st0.risk, st0.ddc
    rec: dict[str, Any] = {"signal_day": utc_iso(day), "record_date": utc_iso(day + DAY),
                           "decision_time": utc_iso(decided_at), "k": cal.k(day), "resolutions": []}
    fills: list[tuple[lf.Pending, Any, datetime, datetime, str, bool]] = []
    booked: list[dict[str, Any]] = []

    def book(order: lf.Pending, leg: Any, fill_time: datetime, bar_start: datetime, kind: str, virtual: bool) -> None:
        row = ledger.add_trade(leg=leg, day=order.day, signal_time=order.signal_time,
                               order_time=min(order.order_time, fill_time - timedelta(minutes=1)),
                               fill_time=fill_time, fill_bar_start=bar_start, cash_before=st.cash,
                               qty_before=st.qty, virtual=virtual, scenario=spec.name, fill_kind=kind)
        st.cash, st.qty = row.cash_after, row.qty_after
        if order.entry:
            st.entry_phase = False
        booked.append({"order": lf._ref(order), "fill_bar_start": utc_iso(bar_start), "fill_time": utc_iso(fill_time),
                       "exec_price": str(row.exec_price), "ref_price": str(row.ref_price),
                       "quantity": str(row.quantity), "fee": str(row.fee), "slippage_cost": str(row.slippage_cost),
                       "impact_cost": str(row.impact_cost), "kind": kind, "virtual": virtual})

    def leg_for(p: lf.Pending, price: Decimal) -> tuple[Any, str | None]:
        if p.side == "buy":
            assert p.krw is not None
            plan = plan_buy(p.krw, price, costs, exec_rules)
            return plan.leg, None if plan.leg is not None else str(plan.refused)
        assert p.quantity is not None
        return costs.sell(p.quantity, price), None

    # 0. finish the search an earlier run left open (LT-FWD-01 D1)
    if st.pending is not None and st.pending.attempt_day is not None:
        p = st.pending
        assert p.deadline is not None and p.attempt_day is not None
        found = find_fill(spec, daily, hourly, p.attempt_day, p.side, seen_by(p.deadline), lf.FILL_SUBSTITUTION)
        res: dict[str, Any] = {"order": lf._ref(p), "attempt_day": utc_iso(p.attempt_day),
                               "deadline": utc_iso(p.deadline)}
        if found is None:
            if search_over(p.deadline):
                res["status"] = lf.SEARCH_ENDED
                p.attempt_day, p.deadline = None, None
            else:
                res["status"] = lf.SEARCHING
        else:
            leg, refused = leg_for(p, found.price)
            if leg is None:
                res |= {"status": lf.FILL_REFUSED, "reason": refused}
            else:
                carried = p.day != p.attempt_day
                book(p, leg, found.fill_time, found.bar_start,
                     ("next_reference_" + found.kind) if carried else found.kind, False)
                res |= {"status": lf.FILLED if found.kind == "primary" else lf.SUBSTITUTED, "fill": booked[-1]}
            st.pending, st.pending_rule = None, None
        rec["resolutions"].append(res)
    if st.pending is not None and st.pending.attempt_day is not None:
        raise DdcError(f"the search of the {utc_iso(st.pending.day)} order is still open at "
                       f"{utc_iso(day)}: the run is before its deadline")

    # 1. the entry fill ends INITIAL (X1)
    transitions = []
    if st.ddc == INITIAL and not st.entry_phase:
        st.ddc, st.ddc_changed = ACTIVE_RISK, day
        transitions.append({"from": INITIAL, "to": ACTIVE_RISK, "step": 1})

    d_bar = daily.at_start(day)
    from_close = d_bar is not None and d_bar.end_utc + CONFIRM_DELAY <= decided_at
    c_d = d_bar.close if d_bar is not None and from_close else None
    view = AsOfView(daily, decided_at, horizon=next_decision, confirm_delay=CONFIRM_DELAY)
    window = view.last(1)
    decision_rec: dict[str, Any] = {"decision_day": utc_iso(day), "information_limit": utc_iso(decided_at),
                                    "input_bars": {"interval": "day", "count": len(window),
                                                   "first_start": utc_iso(window[0].start_utc) if window else None,
                                                   "last_start": utc_iso(window[-1].start_utc) if window else None,
                                                   "sha256": lf.bars_digest(window)}}
    fill_rec: dict[str, Any]
    if day == cal.final:  # 2. the exit plan (X8)
        p_exit = c_d if c_d is not None else st.last_price
        decision_rec |= {"decision_price": None if p_exit is None else str(p_exit),
                         "decision_price_source": "daily_close" if c_d is not None else (
                             "last_measured" if p_exit is not None else None)}
        rule0 = st.pending_rule
        decision_rec |= lf._exit_step(st, day, p_exit, decided_at, val_time, daily, hourly, costs, rules, fills, cal)
        st.pending_rule = None
        if "cancelled" in decision_rec:
            decision_rec["cancelled"] = decision_rec["cancelled"] | {"reason": VIRTUAL_EXIT_CANCEL,
                                                                     "original_rule": rule0}
        decision_rec["rule"] = EXIT_PLAN_RULE
        fill_rec = decision_rec.pop("_fill_rec")
    else:
        decision_rec |= {"decision_price": None if c_d is None else str(c_d),
                         "decision_price_source": "daily_close" if c_d is not None else None}
        decision_rec |= decide(st, day, cal, c_d, decided_at, costs, rules, force_missing)
        # fill attempt on this day's scheduled bar (LT-FWD-01 order)
        if st.pending is None:
            fill_rec = {"status": lf.NO_ORDER_DUE}
        else:
            p = st.pending
            carried = p.day != day
            found = find_fill(spec, daily, hourly, day, p.side, seen_by(next_decision), lf.FILL_SUBSTITUTION)
            if found is not None and found.kind == "primary":
                leg, refused = leg_for(p, found.price)
                if leg is None:
                    fill_rec = {"status": lf.FILL_REFUSED, "order": lf._ref(p), "reason": refused}
                else:
                    kind = ("next_reference_" + found.kind) if carried else found.kind
                    fills.append((p, leg, found.fill_time, found.bar_start, kind, False))
                    fill_rec = {"status": lf.FILLED, "order": lf._ref(p)}
                st.pending, st.pending_rule = None, None
            else:
                fill_rec = {"status": lf.SEARCHING, "order": lf._ref(p), "deadline": utc_iso(next_decision)}
                if found is not None:  # LT-FWD-01 D2: only a substitute bar
                    leg, refused = leg_for(p, found.price)
                    res = {"order": lf._ref(p), "attempt_day": utc_iso(day), "deadline": utc_iso(next_decision)}
                    if leg is None:
                        res |= {"status": lf.FILL_REFUSED, "reason": refused}
                        rec["resolutions"].append(res)
                    else:
                        kind = ("next_reference_" + found.kind) if carried else found.kind
                        fills.append((p, leg, found.fill_time, found.bar_start, kind, False))
                        res |= {"status": lf.SUBSTITUTED, "_pending_fill": True}
                        rec["resolutions"].append(res)
                    st.pending, st.pending_rule = None, None
                elif search_over(next_decision):
                    rec["resolutions"].append({"order": lf._ref(p), "attempt_day": utc_iso(day),
                                               "deadline": utc_iso(next_decision), "status": lf.SEARCH_ENDED})
                else:
                    p.attempt_day, p.deadline = day, next_decision
    if st.ddc != ddc0 and not any(t["to"] == st.ddc for t in transitions):
        transitions.append({"from": transitions[-1]["to"] if transitions else ddc0, "to": st.ddc, "step": 8})

    # measurement M_k at (day + 1) 01:00 UTC (LT-FWD-01 order)
    val_bar = hourly.last_ended_by(val_time)
    if val_bar is not None:
        price: Decimal | None = val_bar.close
        source = lf.BAR if val_bar.end_utc == val_time else lf.FALLBACK
        mark_end: datetime | None = val_bar.end_utc
    else:
        price, source, mark_end = st.last_price, lf.FALLBACK, st.last_price_end
    equity_before = st.cash + st.qty * price if price is not None and not trial else st.cash
    for f in sorted(fills, key=lambda x: x[2]):
        if f[2] <= val_time:
            book(*f)
    measure_rec: dict[str, Any] = {"status": source, "time": utc_iso(val_time),
                                   "mark_price": None if price is None else str(price),
                                   "mark_bar_end": None if mark_end is None else utc_iso(mark_end),
                                   "cash": str(st.cash), "quantity": str(st.qty)}
    if price is not None:
        st.last_price, st.last_price_end = price, mark_end
        if trial:  # LT-FWD-01 D11
            measure_rec |= {"equity": None, "weight": None, "performance": "NOT_COMPUTED_DRY_RUN"}
        else:
            equity = st.cash + st.qty * price
            ledger.add_daily(DailyRow(val_time, price, "fill_bar" if source == lf.BAR else "last_close",
                                      1 if st.qty > 0 else 0, st.cash, st.qty, equity_before, equity))
            measure_rec |= {"equity": str(equity), "weight": str(st.qty * price / equity) if equity > 0 else "0"}
            watch(st, equity, val_time, cal)
    else:  # LT-FWD-01 D10
        measure_rec |= {"equity": None, "weight": None, "reason": "no_price"}
    for f in sorted(fills, key=lambda x: x[2]):
        if f[2] > val_time:
            book(*f)
    for r in rec["resolutions"]:
        if r.pop("_pending_fill", False):
            r["fill"] = next(b for b in booked if b["order"] == r["order"])
    for_fill = [b for b in booked if fill_rec.get("order") == b["order"] and fill_rec["status"] in (
        lf.FILLED, lf.VIRTUAL_EXIT)]
    if for_fill:
        fill_rec["fill"] = for_fill[0]
    if day == cal.final and st.progress == lf.ACTIVE:
        st.progress = lf.TERMINAL
    st.last_day = day
    status = lf.status_record(st)
    if (st.progress, st.risk) != (progress0, risk0):
        reasons = (["e0_daily_mdd_above_30pct"] if st.risk != risk0 else []) + (
            ["final_record_date"] if st.progress != progress0 else [])
        basis = st.risk_exceed_time if st.risk != risk0 else val_time
        status["change"] = {"from": {"progress": progress0, "risk": risk0}, "reason": "+".join(reasons),
                            "measure_time": _dt(basis)}
    rec |= {"decision": decision_rec, "e0_fill" if st.scenario == "E0" else "fill": fill_rec,
            "measure": measure_rec, "status": status, "fills_booked": booked,
            "strategy_state": {"before": ddc0, "after": st.ddc, "transitions": transitions,
                               "high": str(st.high), "high_day": _dt(st.high_day) or "INIT",
                               "pending_rule": st.pending_rule, "lock": st.lock}}
    return lf.StepResult(st, rec)


def watch(st: lf.CellState, equity: Decimal, val_time: datetime, cal: lf.Calendar) -> None:
    """LT-FWD-01 `_watch` (stop rule 1, inherited) with DDC as the candidate and the X10 check date."""
    level = float(equity)
    prev = st.prev_equity if st.prev_equity is not None else float(st.capital)
    st.logcum += math.log(level / prev)
    if st.logcum > st.peak:
        st.peak, st.peak_time = st.logcum, val_time
    st.mdd = max(st.mdd, 1 - math.exp(-(st.peak - st.logcum)))
    st.prev_equity = level
    if (st.strategy == CANDIDATE and st.scenario == lf.SCENARIO_JUDGED and st.progress == lf.ACTIVE
            and st.risk == lf.RISK_NONE and st.mdd > lf.RISK_STOP_MDD):
        st.risk, st.risk_exceed_time = lf.RISK_STOP_PENDING, val_time
        st.risk_check = scheduled_check(cal, val_time)


# --- end state documents --------------------------------------------------------------------------------------

def state_to_doc(st: lf.CellState) -> dict[str, Any]:
    doc = lf.state_to_doc(st)
    if isinstance(st, DdcState):
        doc["ddc"] = {"state": st.ddc, "changed_day": _dt(st.ddc_changed), "high": str(st.high),
                      "high_day": _dt(st.high_day), "pending_rule": st.pending_rule, "lock": st.lock}
    return doc


def state_from_doc(d: dict[str, Any]) -> lf.CellState:
    base = lf.state_from_doc(d)
    x = d.get("ddc")
    if x is None:
        if base.strategy == CANDIDATE:
            raise DdcError("a DDC end state without its ddc items")
        return base
    return DdcState(**{f.name: getattr(base, f.name) for f in fields(base)}, ddc=x["state"],
                    ddc_changed=lf._pdt(x["changed_day"]), high=Decimal(x["high"]), high_day=lf._pdt(x["high_day"]),
                    pending_rule=x["pending_rule"], lock=x["lock"])


def initial_state(strategy: str, scenario: str, capital: Decimal = lf.CAPITAL) -> lf.CellState:
    if strategy == CANDIDATE:
        return DdcState.initial_ddc(scenario, capital)
    if strategy not in STRATEGIES or scenario not in lf.SCENARIOS_DAILY:
        raise DdcError(f"unknown cell {strategy}/{scenario}")
    return lf.CellState(strategy, scenario, capital, entry_phase=strategy == "B2", capital=capital)


def step_cell(st: lf.CellState, day: datetime, daily: BarSeries, hourly: BarSeries, cal: lf.Calendar, *,
              now: datetime | None, ledger: Ledger | None = None, costs: CostModel | None = None,
              trial: bool = False, force_missing: str | None = None) -> lf.StepResult:
    """One signal day of any LT-FWD-02 cell: DDC on this engine, B2 / B3 on the LT-FWD-01 engine."""
    if st.strategy == CANDIDATE:
        return step(st, day, daily, hourly, cal, now=now, ledger=ledger, costs=costs, trial=trial,  # type: ignore[arg-type]
                    force_missing=force_missing)
    return lf.step(st, day, daily, hourly, cal, now=now,
                   ledger=ledger if ledger is not None else Ledger(st.capital),
                   costs=costs or lf.costs_for(st.scenario, lf.FEE_BPS, st.capital), trial=trial)


def run_path(strategy: str, scenario: str, daily: BarSeries, hourly: BarSeries, cal: lf.Calendar, *,
             capital: Decimal = lf.CAPITAL, fee_bps: int = lf.FEE_BPS, costs: CostModel | None = None,
             until: datetime | None = None, now: datetime | None = None
             ) -> tuple[lf.CellState, Ledger, list[dict[str, Any]]]:
    """D_0 .. J0 + 363 (or through signal day `until`) of one cell with every bar: the final-ledger calculation.
    Each cell starts from its own initial state (4.1)."""
    last = cal.final if until is None else lf._midnight(until, "until")
    if not cal.d0 <= last <= cal.final:
        raise DdcError(f"until {utc_iso(last)} is outside D_0 .. J0 + 363")
    st = initial_state(strategy, scenario, capital)
    costs = costs or lf.costs_for(scenario, fee_bps, capital)
    led = Ledger(st.capital)
    records = []
    day = cal.d0
    while day <= last:
        r = step_cell(st, day, daily, hourly, cal, now=now, ledger=led, costs=costs)
        st = r.state
        records.append(r.records)
        day += DAY
    return st, led, records
