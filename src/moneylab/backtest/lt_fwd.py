"""LT-FWD-01 study engine (preregistration docs/research_lowturn_preregistration.md, frozen at sha256 7d444efe...).

Pure and offline: no network, no files. The recorder (providers/upbit/lt_fwd_recorder.py) reads bars and writes the
records; this module decides what they say.

One function, `step`, computes one signal day D of one cell (strategy x fill scenario) from the end state of the
day before and the bars a run has read: the decision of day D, the handling of an open order, the fill attempt,
and the measurement M at (D + 1) 01:00 UTC. The daily ledger calls it once per run with the run time; the final
ledger loops it over D_0 .. J0 + 363 with every bar and no run time. The loop body follows VT-M60 `_simulate`
(src/moneylab/backtest/vt_m60.py) step for step, so the final ledger is the VT-M60 calculation with the LT-FWD-01
deciders; the only addition is that a run which cannot yet see the end of a fill search records the order as
SEARCHING and the next run finishes that search with the same window (`find_fill`, prereg_6_3) before deciding.

Statuses are the preregistration's ("기록기와 운영 기준", 일별 기록 항목과 상태 값). Choices the preregistration leaves
open are listed in DECISIONS and in docs/lt_fwd_01_implementation_decisions.md ("알려진 한계" 1).
"""

from __future__ import annotations

import hashlib
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal, localcontext
from typing import Any

from moneylab.backtest.costs import PRECISION, CostModel
from moneylab.backtest.data import CONFIRM_DELAY, AsOfView, BarSeries
from moneylab.backtest.execution import SCENARIOS, FillSpec, find_fill, prereg_costs
from moneylab.backtest.ledger import DailyRow, Ledger
from moneylab.backtest.order_rules import OrderRules, plan_buy, plan_sell
from moneylab.backtest.vt_m60 import (
    fill_rules,
    order_rules,
    realized_vol,
    rebalance_side,
    target_for,
)
from moneylab.domain.bars import utc_iso

STUDY_ID = "LT-FWD-01"
PREREG_PATH = "docs/research_lowturn_preregistration.md"
PREREG_SHA256 = "7d444efe1c1cc4e9768e5174f5678d124d884c453de7e4bc915b221fc1a500e4"
MARKET = "KRW-BTC"
CAPITAL = Decimal(10_000_000)
FEE_BPS = 25
SCENARIOS_DAILY = ("E0", "E1", "E2")  # the daily cells: 25 bp, 10,000,000 KRW
SCENARIO_JUDGED = "E0"
FILL_SUBSTITUTION = "prereg_6_3"
MEASURE: FillSpec = SCENARIOS["E0"]  # every metric is measured at the E0 reference time, 01:00 UTC
BAND = Decimal("0.10")
MIN_ORDER_KRW = Decimal(5000)
A_WEIGHT = Decimal("0.5")
A_SMA_DAYS = 200
B_BASE = Decimal("0.30")
B_TARGET_VOL = Decimal("0.20")
B_RETURNS = 60
VT_TARGET_VOL = Decimal("0.20")
RISK_STOP_MDD = 0.30  # E0 daily MDD above this (not equal) starts RISK_STOP_PENDING
PERIOD_DAYS = 365
DAY = timedelta(days=1)

STRATEGIES = ("A", "B", "B2", "B3", "VT")  # A = TF-SMA200-M, B = FV-VC60, daily baselines B2, B3, VT-M60 reference
CANDIDATES = ("A", "B")
FIXED_BASELINES = ("B2", "B5")  # first entry phase, then hold (B2) or month-end adjustment (B5, final ledger only)
# daily closes a decision can read (the decision record's input bar range): A SMA200, B 61 closes, VT-M60 M60
INPUT_BARS = {"A": A_SMA_DAYS, "B": B_RETURNS + 1, "VT": 61, "B2": 1, "B3": 1}

# decision record
TARGET, NOT_DECISION_DAY, INPUT_MISSING, EXIT_PLAN = "TARGET", "NOT_DECISION_DAY", "INPUT_MISSING", "EXIT_PLAN"
NONE, KEPT, CANCELLED = "NONE", "KEPT", "CANCELLED"
ORDER, NO_ORDER, REFUSED = "ORDER", "NO_ORDER", "REFUSED"
# E0 fill record and the extra resolution records
FILLED, SEARCHING, NO_ORDER_DUE, FILL_REFUSED, VIRTUAL_EXIT = (
    "FILLED", "SEARCHING", "NO_ORDER_DUE", "FILL_REFUSED", "VIRTUAL_EXIT")
SUBSTITUTED, SEARCH_ENDED = "SUBSTITUTED", "SEARCH_ENDED"
# measurement record
BAR, FALLBACK = "BAR", "FALLBACK"
# candidate status
ACTIVE, STOPPED_RISK, NOT_EVALUABLE, TERMINAL = "ACTIVE", "STOPPED_RISK", "NOT_EVALUABLE", "TERMINAL"
RISK_NONE, RISK_STOP_PENDING = "NONE", "RISK_STOP_PENDING"
LIQUIDATED, UNLIQUIDATED, EXIT_BAR_MISSING = "LIQUIDATED", "UNLIQUIDATED", "EXIT_BAR_MISSING"

DECISIONS = (
    "D1 a run that cannot see the end of a fill search records the order SEARCHING with the search deadline; "
    "the next run first repeats find_fill with the same window and its own inputs (SUBSTITUTED, FILLED if the "
    "scheduled bar arrived, else SEARCH_ENDED and the order is carried), then decides its own day",
    "D2 a first attempt that finds only a substitute bar records E0 SEARCHING and, in the same run, SUBSTITUTED",
    "D3 the daily cells are E0, E1, E2 at 25 bp and 10,000,000 KRW; E1 and E2 records are written but are not G1 "
    "items; sensitivity cells are computed only in the final ledger",
    "D4 month end = the last UTC daily bar of a calendar month (D + 1 day is in another month)",
    "D5 B's capped day: 3 * p > 2 * q for the exact ratio p / q of the Decimal sigma (no rounded product); "
    "sigma = 0 is not capped",
    "D6 the risk watch runs on the E0 cell of A and B; the scheduled confirmation check is the first Monday "
    "00:00 UTC later than the exceeding measurement time, or the final check if that Monday is not before "
    "J0 + 365 days",
    "D9 a run uses only bars confirmed (end + 120 s) by its run time; a fill search whose window is not yet "
    "visible stays SEARCHING, and a search ends only once its deadline + 120 s has passed",
    "D10 a measurement with no price at all (no hourly bar ended by M_k and no earlier measured price) records "
    "price, equity and weight as null and skips the risk watch (VT-M60 writes no daily row then); the first "
    "fallback may be an hourly close ended before J0 (prereg M66: the valuation is the last price known)",
    "D11 trial (DRY_RUN) records keep the decisions, orders and mock fills, with the decision-time equity (used "
    "internally) and current weight (recorded) the rules need, but no measured (01:00) equity, weight, return "
    "or risk watch (no performance is computed)",
)


class LtFwdError(ValueError):
    """Input the study cannot use."""


def _midnight(t: datetime, name: str) -> datetime:
    if t.tzinfo is None or t.utcoffset() != timedelta(0) or (t.hour, t.minute, t.second, t.microsecond) != (0, 0, 0, 0):
        raise LtFwdError(f"{name} must be 00:00 UTC")
    return t.astimezone(UTC)


def month_end(day: datetime) -> bool:
    return (day + DAY).month != day.month


@dataclass(frozen=True)
class Calendar:
    """Dates of the study from R, the UTC date the readiness record was merged."""

    r_day: datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "r_day", _midnight(self.r_day, "r_day"))

    @property
    def d0(self) -> datetime:  # first decision day D_0 = R
        return self.r_day

    @property
    def j0(self) -> datetime:
        return self.r_day + DAY

    @property
    def last_regular(self) -> datetime:  # last signal day J0 + 362
        return self.j0 + 362 * DAY

    @property
    def final(self) -> datetime:  # signal day J0 + 363: only the exit plan, decided at J0 + 364 00:02
        return self.j0 + 363 * DAY

    def k(self, day: datetime) -> int:
        """Index of the measurement M_k taken in the step of signal day `day`."""
        return (day - self.d0) // DAY

    def day_of_record_date(self, record_date: datetime) -> datetime:
        return _midnight(record_date, "record_date") - DAY

    def scheduled_check(self, exceed_time: datetime) -> str:
        """The first weekly check whose exclusive end (a Monday 00:00 UTC) is later than exceed_time."""
        day = exceed_time.replace(hour=0, minute=0, second=0, microsecond=0) + DAY
        while day.weekday() != 0:
            day += DAY
        return "final" if day >= self.j0 + PERIOD_DAYS * DAY else utc_iso(day)


# --- state --------------------------------------------------------------------------------------------------

@dataclass
class Pending:
    """An order fixed at its decision (a buy spends `krw`, fee included; a sell sells `quantity`)."""

    day: datetime  # signal day of the decision that placed it
    side: str
    signal_time: datetime
    order_time: datetime
    decision_price: Decimal
    krw: Decimal | None = None
    quantity: Decimal | None = None
    entry: bool = False  # the first entry order of a fixed baseline
    attempt_day: datetime | None = None  # signal day of the open search (SEARCHING), else None
    deadline: datetime | None = None


@dataclass
class CellState:
    """End state of one cell after a signal day (the "끝 상태 파일" items)."""

    strategy: str
    scenario: str
    cash: Decimal
    qty: Decimal = Decimal(0)
    last_price: Decimal | None = None
    last_price_end: datetime | None = None
    pending: Pending | None = None
    entry_phase: bool = True  # fixed baselines: until the first entry fills
    progress: str = ACTIVE
    risk: str = RISK_NONE
    risk_exceed_time: datetime | None = None
    risk_check: str | None = None
    deferred: str | None = None  # NOT_EVALUABLE reason held while RISK_STOP_PENDING (stop rule 1)
    not_evaluable: dict[str, Any] | None = None  # reason and record date once NOT_EVALUABLE is fixed
    g1_missing: list[str] = field(default_factory=list)  # G1 missing record dates of this candidate (E0 cell)
    g1_consecutive: int = 0
    g1_longest: int = 0
    logcum: float = 0.0  # running sum of daily log returns of the measured equity
    peak: float = 0.0
    peak_time: datetime | None = None  # measurement time of the peak (None: the initial capital)
    prev_equity: float | None = None  # None until M_0 (the initial cash is the level before M_0)
    mdd: float = 0.0
    last_day: datetime | None = None  # signal day of the last step
    terminal: dict[str, Any] | None = None
    version: int = 1
    capital: Decimal = CAPITAL  # initial cash: the level before M_0 (sensitivity cells: 1,000,000 KRW, D15)

    @classmethod
    def initial(cls, strategy: str, scenario: str) -> CellState:
        if strategy not in STRATEGIES or scenario not in SCENARIOS_DAILY:
            raise LtFwdError(f"unknown cell {strategy}/{scenario}")
        return cls(strategy, scenario, CAPITAL, entry_phase=strategy == "B2")


# --- deciders ------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Decision:
    result: str  # TARGET, NOT_DECISION_DAY, INPUT_MISSING
    target: Decimal | None = None
    side: str | None = None  # the side this decision wants; None: no trade
    rule: str | None = None
    signal: dict[str, Any] = field(default_factory=dict)
    reason: str | None = None


def _closes(view: AsOfView, day: datetime, n: int) -> list[Decimal] | None:
    window = view.last(n)
    if len(window) < n or window[-1].start_utc != day:
        return None
    if any(b.start_utc - a.start_utc != DAY for a, b in zip(window, window[1:])):
        return None
    return [b.close for b in window]


def decide_a(view: AsOfView, day: datetime, cal: Calendar, w: Decimal | None, in_cash: bool,
             st: CellState) -> Decision:
    """TF-SMA200-M: on D_0 and each month end, 50 % if C_D > SMA200_D, else cash; BAND 10 %p."""
    if day != cal.d0 and not month_end(day):
        return Decision(NOT_DECISION_DAY)
    closes = _closes(view, day, A_SMA_DAYS)
    if closes is None:
        return Decision(INPUT_MISSING, reason="200_contiguous_closes_missing")
    sma = sum(closes, Decimal(0)) / A_SMA_DAYS
    signal = 1 if closes[-1] > sma else 0
    target = A_WEIGHT * signal
    sig = {"close": str(closes[-1]), "sma200": str(sma), "signal": signal}
    if w is None:
        return Decision(INPUT_MISSING, signal=sig, reason="no_decision_price")
    side = rebalance_side(target, w, in_cash)
    if target == 0:
        rule = "sell_all" if side else "no_order"
    elif in_cash:
        rule = "enter"
    else:
        rule = "adjust" if side else "no_order"
    return Decision(TARGET, target, side, rule, sig)


def b_capped(sigma: Decimal) -> bool:
    """sigma > 2/3 exactly (D5): 3 p > 2 q for sigma = p / q; a rounded sigma * 3 could equal 2."""
    num, den = sigma.as_integer_ratio()
    return 3 * num > 2 * den


def decide_b(view: AsOfView, day: datetime, cal: Calendar, w: Decimal | None, in_cash: bool,
             st: CellState) -> Decision:
    """FV-VC60: target min(30 %, 20 % / sigma60); daily cash entry and daily sell, month-end adjustment."""
    closes = _closes(view, day, B_RETURNS + 1)
    if closes is None:
        return Decision(INPUT_MISSING, reason="61_contiguous_closes_missing")
    sigma = realized_vol(closes)
    capped = b_capped(sigma)
    target = B_TARGET_VOL / sigma if capped else B_BASE
    sig = {"sigma": str(sigma), "capped": capped}
    if w is None:
        return Decision(INPUT_MISSING, signal=sig, reason="no_decision_price")
    if in_cash:
        return Decision(TARGET, target, "buy", "cash_entry", sig)
    if target <= w - BAND:
        return Decision(TARGET, target, "sell", "daily_sell", sig)
    if month_end(day) and abs(target - w) >= BAND:
        return Decision(TARGET, target, "buy" if target > w else "sell", "month_end_adjust", sig)
    return Decision(TARGET, target, None, "no_order", sig)


def fixed_decider(weight: Decimal, month_end_adjust: bool) -> Callable[..., Decision]:
    """B2 (100 %, no adjustment) and B5 (w-bar, month-end adjustment): first entry phase, then hold."""
    def decide(view: AsOfView, day: datetime, cal: Calendar, w: Decimal | None, in_cash: bool,
               st: CellState) -> Decision:
        if st.entry_phase:
            if weight == 0:
                return Decision(TARGET, weight, None, "cash")
            if w is None:
                return Decision(TARGET, weight, None, "no_decision_price")
            return Decision(TARGET, weight, "buy", "initial_entry")
        if not month_end_adjust:
            return Decision(TARGET, weight, None, "hold")
        if not month_end(day):
            return Decision(NOT_DECISION_DAY)
        if w is None:
            return Decision(TARGET, weight, None, "no_decision_price")
        if abs(weight - w) >= BAND:
            return Decision(TARGET, weight, "buy" if weight > w else "sell", "month_end_adjust")
        return Decision(TARGET, weight, None, "no_order")
    return decide


def decide_b3(view: AsOfView, day: datetime, cal: Calendar, w: Decimal | None, in_cash: bool,
              st: CellState) -> Decision:
    return Decision(TARGET, Decimal(0), None, "cash")


def decide_vt(view: AsOfView, day: datetime, cal: Calendar, w: Decimal | None, in_cash: bool,
              st: CellState) -> Decision:
    """VT-M60 reference (sigma* 20 %), reported only."""
    t = target_for(view, day, "vt", VT_TARGET_VOL)
    sig = {"signal": t.signal, "sigma": None if t.sigma is None else str(t.sigma)}
    if t.weight is None:
        return Decision(INPUT_MISSING, signal=sig, reason=t.reason)
    if w is None:
        return Decision(INPUT_MISSING, signal=sig, reason="no_decision_price")
    side = rebalance_side(t.weight, w, in_cash)
    return Decision(TARGET, t.weight, side, "rebalance" if side else "no_order", sig)


DECIDERS: dict[str, Callable[..., Decision]] = {
    "A": decide_a, "B": decide_b, "B2": fixed_decider(Decimal(1), False), "B3": decide_b3, "VT": decide_vt}


# --- the step ------------------------------------------------------------------------------------------------

@dataclass
class StepResult:
    state: CellState
    records: dict[str, Any]


def costs_for(scenario: str, fee_bps: int = FEE_BPS, capital: Decimal = CAPITAL) -> CostModel:
    return prereg_costs(fee_bps, scenario, capital)[0]


def bars_digest(bars: Sequence[Any]) -> str:
    """SHA-256 of a decision's input window (prereg "입력 봉 범위와 해시"): one line per bar, in order, with
    the bucket start and the OHLC as recorded ("start,open,high,low,close\\n"); an empty window hashes the
    empty text. A missing bucket inside the range shows as a gap in the starts."""
    text = "".join(f"{utc_iso(b.start_utc)},{b.open},{b.high},{b.low},{b.close}\n" for b in bars)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _ref(p: Pending) -> dict[str, Any]:
    return {"decision_day": utc_iso(p.day), "side": p.side, "krw": None if p.krw is None else str(p.krw),
            "quantity": None if p.quantity is None else str(p.quantity)}


def step(st: CellState, day: datetime, daily: BarSeries, hourly: BarSeries, cal: Calendar, *,
         now: datetime | None, ledger: Ledger | None = None, decider: Callable[..., Decision] | None = None,
         costs: CostModel | None = None, rules: OrderRules | None = None, trial: bool = False,
         force_missing: str | None = None) -> StepResult:
    """Signal day `day` of one cell. `now` is the run time (None: the final ledger, every search ends at once);
    with a run time no bar is used that was not confirmed (end + 120 s) by then. trial: DRY_RUN, no performance
    (decision-time equity and weight for the rules, but no measured equity, weight or risk watch). force_missing: the daily-ledger first-decision check failed, so a candidate
    records INPUT_MISSING with this reason. Returns a new state and the records; `st` is not changed."""
    with localcontext() as ctx:
        ctx.prec = PRECISION
        return _step(st, day, daily, hourly, cal, now, ledger if ledger is not None else Ledger(CAPITAL),
                     decider or DECIDERS[st.strategy], costs or costs_for(st.scenario), rules or order_rules(),
                     trial, force_missing)


def _step(st0: CellState, day: datetime, daily: BarSeries, hourly: BarSeries, cal: Calendar, now: datetime | None,
          ledger: Ledger, decider: Callable[..., Decision], costs: CostModel, rules: OrderRules,
          trial: bool = False, force_missing: str | None = None) -> StepResult:
    day = _midnight(day, "day")
    if not cal.d0 <= day <= cal.final:
        raise LtFwdError(f"{utc_iso(day)} is outside D_0 .. J0 + 363")
    if st0.last_day is not None and day != st0.last_day + DAY:
        raise LtFwdError(f"step {utc_iso(day)} does not follow {utc_iso(st0.last_day)}")
    if st0.last_day is None and day != cal.d0:
        raise LtFwdError("the first step is D_0")
    # a new state: the pending order and the G1 missing-date list are copied, so `st0` is never changed
    st = replace(st0, pending=None if st0.pending is None else replace(st0.pending), g1_missing=list(st0.g1_missing))
    spec = SCENARIOS[st.scenario]
    exec_rules = fill_rules(rules)
    decided_at = day + DAY + CONFIRM_DELAY
    next_decision = decided_at + DAY
    val_time = MEASURE.ref_time(day)
    if now is not None and now < val_time + CONFIRM_DELAY:
        raise LtFwdError(f"run time {utc_iso(now)} is before the measurement bar is confirmed "
                         f"({utc_iso(val_time + CONFIRM_DELAY)})")

    def seen_by(t: datetime) -> datetime:
        """A fill search window ends at t, or earlier at what the run can have seen (end + 120 s <= now, D9);
        find_fill never returns a bar ending after it."""
        return t if now is None else min(t, now - CONFIRM_DELAY)

    def search_over(deadline: datetime) -> bool:
        return now is None or now - CONFIRM_DELAY >= deadline
    progress0, risk0 = st0.progress, st0.risk
    rec: dict[str, Any] = {"signal_day": utc_iso(day), "record_date": utc_iso(day + DAY),
                           "decision_time": utc_iso(decided_at), "k": cal.k(day), "resolutions": []}
    fills: list[tuple[Pending, Any, datetime, datetime, str, bool]] = []
    booked: list[dict[str, Any]] = []

    def book(order: Pending, leg: Any, fill_time: datetime, bar_start: datetime, kind: str, virtual: bool) -> None:
        row = ledger.add_trade(leg=leg, day=order.day, signal_time=order.signal_time,
                               order_time=min(order.order_time, fill_time - timedelta(minutes=1)),
                               fill_time=fill_time, fill_bar_start=bar_start, cash_before=st.cash,
                               qty_before=st.qty, virtual=virtual, scenario=spec.name, fill_kind=kind)
        st.cash, st.qty = row.cash_after, row.qty_after
        if order.entry:
            st.entry_phase = False
        booked.append({"order": _ref(order), "fill_bar_start": utc_iso(bar_start), "fill_time": utc_iso(fill_time),
                       "exec_price": str(row.exec_price), "ref_price": str(row.ref_price),
                       "quantity": str(row.quantity), "fee": str(row.fee), "slippage_cost": str(row.slippage_cost),
                       "impact_cost": str(row.impact_cost), "kind": kind, "virtual": virtual})

    def leg_for(p: Pending, price: Decimal) -> tuple[Any, str | None]:
        if p.side == "buy":
            assert p.krw is not None
            plan = plan_buy(p.krw, price, costs, exec_rules)
            return plan.leg, None if plan.leg is not None else str(plan.refused)
        assert p.quantity is not None
        return costs.sell(p.quantity, price), None

    # 0. finish the search an earlier run left open (D1)
    if st.pending is not None and st.pending.attempt_day is not None:
        p = st.pending
        assert p.deadline is not None and p.attempt_day is not None
        found = find_fill(spec, daily, hourly, p.attempt_day, p.side, seen_by(p.deadline), FILL_SUBSTITUTION)
        res: dict[str, Any] = {"order": _ref(p), "attempt_day": utc_iso(p.attempt_day),
                               "deadline": utc_iso(p.deadline)}
        if found is None:
            if search_over(p.deadline):
                res["status"] = SEARCH_ENDED
                p.attempt_day, p.deadline = None, None
            else:
                res["status"] = SEARCHING
        else:
            leg, refused = leg_for(p, found.price)
            if leg is None:
                res |= {"status": FILL_REFUSED, "reason": refused}
            else:
                carried = p.day != p.attempt_day  # same classification as an immediate fill (VT-M60)
                book(p, leg, found.fill_time, found.bar_start,
                     ("next_reference_" + found.kind) if carried else found.kind, False)
                res |= {"status": FILLED if found.kind == "primary" else SUBSTITUTED, "fill": booked[-1]}
            st.pending = None
        rec["resolutions"].append(res)
    if st.pending is not None and st.pending.attempt_day is not None:
        raise LtFwdError(f"the search of the {utc_iso(st.pending.day)} order is still open at "
                         f"{utc_iso(day)}: the run is before its deadline")

    # 1. decision price C_D (confirmed before the decision time), else the last measured price
    d_bar = daily.at_start(day)
    from_close = d_bar is not None and d_bar.end_utc + CONFIRM_DELAY <= decided_at
    p_dec = d_bar.close if d_bar is not None and from_close else st.last_price
    if p_dec is None:
        w_cur: Decimal | None = None
        in_cash = True
    else:
        eq = st.cash + st.qty * p_dec
        w_cur = st.qty * p_dec / eq if eq > 0 else Decimal(0)
        in_cash = st.qty * p_dec < MIN_ORDER_KRW
    decision_rec: dict[str, Any] = {
        "decision_day": utc_iso(day), "information_limit": utc_iso(decided_at),
        "decision_price": None if p_dec is None else str(p_dec),
        "decision_price_source": "daily_close" if from_close else ("last_measured" if p_dec is not None else None),
        "current_weight": None if w_cur is None else str(w_cur)}
    fill_rec: dict[str, Any]
    view = AsOfView(daily, decided_at, horizon=next_decision, confirm_delay=CONFIRM_DELAY)
    window = view.last(1 if day == cal.final else INPUT_BARS.get(st.strategy, 1))  # the exit reads only C_D
    decision_rec["input_bars"] = {"interval": "day", "count": len(window),
                                  "first_start": utc_iso(window[0].start_utc) if window else None,
                                  "last_start": utc_iso(window[-1].start_utc) if window else None,
                                  "sha256": bars_digest(window)}

    if day == cal.final:
        decision_rec |= _exit_step(st, day, p_dec, decided_at, val_time, daily, hourly, costs, rules, fills, cal)
        fill_rec = decision_rec.pop("_fill_rec")
    else:
        if force_missing is not None and st.strategy in CANDIDATES:
            dec = Decision(INPUT_MISSING, reason=force_missing)  # the daily-ledger first-decision check failed
        else:
            dec = decider(view, day, cal, w_cur, in_cash, st)
        existing, new = NONE, NO_ORDER
        side = dec.side if dec.result == TARGET and p_dec is not None else None
        decision_rec |= {"result": dec.result, "signal": dec.signal, "target": None if dec.target is None else str(
            dec.target), "rule": dec.rule, "reason": dec.reason}
        if st.pending is not None:
            if dec.result != TARGET or side == st.pending.side:
                existing, side = KEPT, None
                decision_rec["kept"] = _ref(st.pending)
            else:
                existing = CANCELLED
                decision_rec["cancelled"] = _ref(st.pending) | {"reason": "decision_changed"}
                st.pending = None
        if side is not None and dec.target is not None and p_dec is not None:
            eq = st.cash + st.qty * p_dec
            if side == "buy":
                krw = min(st.cash, dec.target * eq - st.qty * p_dec)
                bplan = plan_buy(krw if krw > 0 else Decimal(0), p_dec, costs, rules)
                if bplan.leg is None:
                    new = REFUSED
                    decision_rec["refused"] = str(bplan.refused)
                else:
                    new = ORDER
                    st.pending = Pending(day, "buy", decided_at, spec.order_time(day), p_dec, krw=krw,
                                         entry=st.entry_phase and st.strategy in FIXED_BASELINES)
            else:
                q_want = st.qty if dec.target == 0 else min(st.qty, (st.qty * p_dec - dec.target * eq) / p_dec)
                splan = plan_sell(q_want if q_want > 0 else Decimal(0), p_dec, costs, rules)
                if splan.leg is None:
                    new = REFUSED
                    decision_rec["refused"] = str(splan.refused)
                else:
                    new = ORDER
                    st.pending = Pending(day, "sell", decided_at, spec.order_time(day), p_dec,
                                         quantity=splan.quantity)
            if new == ORDER:
                assert st.pending is not None
                decision_rec["order"] = _ref(st.pending)
        decision_rec |= {"existing": existing, "new": new}

        # fill attempt on this day's scheduled bar
        if st.pending is None:
            fill_rec = {"status": NO_ORDER_DUE}
        else:
            p = st.pending
            carried = p.day != day
            found = find_fill(spec, daily, hourly, day, p.side, seen_by(next_decision), FILL_SUBSTITUTION)
            if found is not None and found.kind == "primary":
                leg, refused = leg_for(p, found.price)
                if leg is None:
                    fill_rec = {"status": FILL_REFUSED, "order": _ref(p), "reason": refused}
                else:
                    kind = ("next_reference_" + found.kind) if carried else found.kind
                    fills.append((p, leg, found.fill_time, found.bar_start, kind, False))
                    fill_rec = {"status": FILLED, "order": _ref(p)}
                st.pending = None
            else:
                fill_rec = {"status": SEARCHING, "order": _ref(p), "deadline": utc_iso(next_decision)}
                if found is not None:  # D2: only a substitute bar
                    leg, refused = leg_for(p, found.price)
                    res = {"order": _ref(p), "attempt_day": utc_iso(day), "deadline": utc_iso(next_decision)}
                    if leg is None:
                        res |= {"status": FILL_REFUSED, "reason": refused}
                        rec["resolutions"].append(res)
                    else:
                        kind = ("next_reference_" + found.kind) if carried else found.kind
                        fills.append((p, leg, found.fill_time, found.bar_start, kind, False))
                        res |= {"status": SUBSTITUTED, "_pending_fill": True}
                        rec["resolutions"].append(res)
                    st.pending = None
                elif search_over(next_decision):
                    rec["resolutions"].append({"order": _ref(p), "attempt_day": utc_iso(day),
                                               "deadline": utc_iso(next_decision), "status": SEARCH_ENDED})
                else:
                    p.attempt_day, p.deadline = day, next_decision

    # measurement M_k at (day + 1) 01:00 UTC
    val_bar = hourly.last_ended_by(val_time)
    if val_bar is not None:
        price: Decimal | None = val_bar.close
        source = BAR if val_bar.end_utc == val_time else FALLBACK
        mark_end: datetime | None = val_bar.end_utc
    else:
        price, source, mark_end = st.last_price, FALLBACK, st.last_price_end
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
        if trial:  # D11: no performance in the DRY_RUN trial (no equity, valuation row or risk watch)
            measure_rec |= {"equity": None, "weight": None, "performance": "NOT_COMPUTED_DRY_RUN"}
        else:
            equity = st.cash + st.qty * price
            ledger.add_daily(DailyRow(val_time, price, "fill_bar" if source == BAR else "last_close",
                                      1 if st.qty > 0 else 0, st.cash, st.qty, equity_before, equity))
            measure_rec |= {"equity": str(equity), "weight": str(st.qty * price / equity) if equity > 0 else "0"}
            _watch(st, equity, val_time, cal)
    else:  # D10: nothing to value with; never valued at zero
        measure_rec |= {"equity": None, "weight": None, "reason": "no_price"}
    for f in sorted(fills, key=lambda x: x[2]):
        if f[2] > val_time:
            book(*f)
    for r in rec["resolutions"]:  # D2 fills are booked with the others; attach their rows
        if r.pop("_pending_fill", False):
            r["fill"] = next(b for b in booked if b["order"] == r["order"])
    for_fill = [b for b in booked if fill_rec.get("order") == b["order"] and fill_rec["status"] in (
        FILLED, VIRTUAL_EXIT)]
    if for_fill:
        fill_rec["fill"] = for_fill[0]
    if day == cal.final and st.progress == ACTIVE:  # a fixed NOT_EVALUABLE or STOPPED_RISK stays
        st.progress = TERMINAL
    st.last_day = day
    status = status_record(st)
    if (st.progress, st.risk) != (progress0, risk0):
        # both transitions of one date are kept: the risk exceedance and the final record date
        reasons = (["e0_daily_mdd_above_30pct"] if st.risk != risk0 else []) + (
            ["final_record_date"] if st.progress != progress0 else [])
        basis = st.risk_exceed_time if st.risk != risk0 else val_time
        status["change"] = {"from": {"progress": progress0, "risk": risk0}, "reason": "+".join(reasons),
                            "measure_time": _dt(basis)}
    rec |= {"decision": decision_rec, "e0_fill" if st.scenario == "E0" else "fill": fill_rec,
            "measure": measure_rec, "status": status, "fills_booked": booked}
    return StepResult(st, rec)


def _watch(st: CellState, equity: Decimal, val_time: datetime, cal: Calendar) -> None:
    """Running log-return path of the measured equity (VT-M60 equity_path / max_drawdown_log order)."""
    level = float(equity)
    prev = st.prev_equity if st.prev_equity is not None else float(st.capital)
    st.logcum += math.log(level / prev)
    if st.logcum > st.peak:
        st.peak, st.peak_time = st.logcum, val_time
    st.mdd = max(st.mdd, 1 - math.exp(-(st.peak - st.logcum)))
    st.prev_equity = level
    if (st.strategy in CANDIDATES and st.scenario == SCENARIO_JUDGED and st.progress == ACTIVE
            and st.risk == RISK_NONE and st.mdd > RISK_STOP_MDD):
        st.risk, st.risk_exceed_time = RISK_STOP_PENDING, val_time
        st.risk_check = cal.scheduled_check(val_time)


def _exit_step(st: CellState, day: datetime, p_dec: Decimal | None, decided_at: datetime, val_time: datetime,
               daily: BarSeries, hourly: BarSeries, costs: CostModel, rules: OrderRules,
               fills: list[tuple[Pending, Any, datetime, datetime, str, bool]], cal: Calendar) -> dict[str, Any]:
    """Signal day J0 + 363: cancel any open order, plan the exit at C_D once, fill only on the E0 exit bar."""
    out: dict[str, Any] = {"result": EXIT_PLAN, "existing": NONE, "new": NO_ORDER}
    if st.pending is not None:
        out |= {"existing": CANCELLED, "cancelled": _ref(st.pending) | {"reason": "virtual_exit"}}
        st.pending = None
    splan = None
    if st.qty == 0:
        out |= {"exit_quantity": "0", "reason": "no_holding"}
    else:
        if p_dec is None:
            out |= {"new": REFUSED, "refused": "no_decision_price"}
        else:
            splan = plan_sell(st.qty, p_dec, costs, rules)
            if splan.leg is None:
                out |= {"new": REFUSED, "refused": str(splan.refused)}  # a refused liquidation, not a flat book
                splan = None
            else:
                exit_order = Pending(day, "sell", decided_at, MEASURE.order_time(day), p_dec,
                                     quantity=splan.quantity)
                out |= {"new": ORDER, "exit_quantity": str(splan.quantity), "order": _ref(exit_order)}
    found = find_fill(MEASURE, daily, hourly, day, "sell", val_time, "none")
    if found is None:
        out["_fill_rec"] = {"status": NO_ORDER_DUE, "reason": "exit_bar_missing"}
        vb = hourly.last_ended_by(val_time)
        st.terminal = {"status": EXIT_BAR_MISSING, "quantity": str(st.qty),
                       "reference_value_krw": None if vb is None else str(st.qty * vb.close)}
    elif splan is None:
        reason = out.get("refused", "no_holding")
        out["_fill_rec"] = {"status": NO_ORDER_DUE, "reason": reason}
        if st.qty > 0:
            st.terminal = {"status": UNLIQUIDATED, "reason": reason, "quantity": str(st.qty),
                           "value_krw": str(st.qty * found.price)}
        else:
            st.terminal = {"status": LIQUIDATED}
    else:
        order = exit_order
        fills.append((order, costs.sell(splan.quantity, found.price), found.fill_time, found.bar_start,
                      "virtual_exit", True))
        out["_fill_rec"] = {"status": VIRTUAL_EXIT, "order": _ref(order)}
        st.terminal = ({"status": LIQUIDATED} if splan.remainder == 0 else
                       {"status": UNLIQUIDATED, "reason": "remainder_below_qty_step",
                        "quantity": str(splan.remainder), "value_krw": str(splan.remainder * found.price)})
    return out


def status_record(st: CellState) -> dict[str, Any]:
    out: dict[str, Any] = {"progress": st.progress, "risk": st.risk}
    if st.risk == RISK_STOP_PENDING:
        out |= {"exceed_time": None if st.risk_exceed_time is None else utc_iso(st.risk_exceed_time),
                "scheduled_check": st.risk_check, "deferred_not_evaluable": st.deferred}
    if st.progress == NOT_EVALUABLE and st.not_evaluable is not None:
        out["not_evaluable"] = st.not_evaluable
    if st.terminal is not None:
        out["terminal"] = st.terminal
    return out


# --- (de)serialization of the end state ----------------------------------------------------------------------

def _dt(t: datetime | None) -> str | None:
    return None if t is None else utc_iso(t)


def _pdt(s: Any) -> datetime | None:
    return None if s is None else datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(UTC)


def _dec(s: Any) -> Decimal | None:
    return None if s is None else Decimal(str(s))


def state_to_doc(st: CellState) -> dict[str, Any]:
    p = st.pending
    return {
        "strategy": st.strategy, "scenario": st.scenario, "cash": str(st.cash), "quantity": str(st.qty),
        "last_price": None if st.last_price is None else str(st.last_price), "last_price_end": _dt(st.last_price_end),
        "pending": None if p is None else {
            "day": _dt(p.day), "side": p.side, "signal_time": _dt(p.signal_time), "order_time": _dt(p.order_time),
            "decision_price": str(p.decision_price), "krw": None if p.krw is None else str(p.krw),
            "quantity": None if p.quantity is None else str(p.quantity), "entry": p.entry,
            "attempt_day": _dt(p.attempt_day), "deadline": _dt(p.deadline)},
        "entry_phase": st.entry_phase, "progress": st.progress, "risk": st.risk,
        "risk_exceed_time": _dt(st.risk_exceed_time), "risk_check": st.risk_check,
        "deferred_not_evaluable": st.deferred, "not_evaluable": st.not_evaluable,
        "g1": {"missing_dates": list(st.g1_missing), "missing_total": len(st.g1_missing),
               "current_consecutive": st.g1_consecutive, "longest_consecutive": st.g1_longest},
        "logcum": st.logcum, "peak": st.peak, "peak_time": _dt(st.peak_time), "prev_equity": st.prev_equity,
        "mdd": st.mdd, "last_day": _dt(st.last_day), "terminal": st.terminal, "version": st.version,
        **({} if st.capital == CAPITAL else {"capital": str(st.capital)})}  # daily cells: unchanged documents


def state_from_doc(d: dict[str, Any]) -> CellState:
    p = d.get("pending")
    pending = None if p is None else Pending(
        _pdt(p["day"]), p["side"], _pdt(p["signal_time"]), _pdt(p["order_time"]),  # type: ignore[arg-type]
        Decimal(p["decision_price"]), _dec(p["krw"]), _dec(p["quantity"]), bool(p["entry"]),
        _pdt(p["attempt_day"]), _pdt(p["deadline"]))
    g1 = d["g1"]
    return CellState(
        strategy=d["strategy"], scenario=d["scenario"], cash=Decimal(d["cash"]), qty=Decimal(d["quantity"]),
        last_price=_dec(d["last_price"]), last_price_end=_pdt(d["last_price_end"]), pending=pending,
        entry_phase=bool(d["entry_phase"]), progress=d["progress"], risk=d["risk"],
        risk_exceed_time=_pdt(d["risk_exceed_time"]), risk_check=d["risk_check"],
        deferred=d["deferred_not_evaluable"], not_evaluable=d["not_evaluable"],
        g1_missing=list(g1["missing_dates"]), g1_consecutive=int(g1["current_consecutive"]),
        g1_longest=int(g1["longest_consecutive"]), logcum=float(d["logcum"]), peak=float(d["peak"]),
        peak_time=_pdt(d["peak_time"]), prev_equity=None if d["prev_equity"] is None else float(d["prev_equity"]),
        mdd=float(d["mdd"]), last_day=_pdt(d["last_day"]), terminal=d["terminal"], version=int(d["version"]),
        capital=Decimal(str(d.get("capital", CAPITAL))))


# --- whole-path runs (final ledger, development sample) -------------------------------------------------------

def run_path(strategy: str, scenario: str, daily: BarSeries, hourly: BarSeries, cal: Calendar, *,
             decider: Callable[..., Decision] | None = None, costs: CostModel | None = None,
             initial: CellState | None = None, capital: Decimal = CAPITAL, fee_bps: int = FEE_BPS,
             until: datetime | None = None, now: datetime | None = None
             ) -> tuple[CellState, Ledger, list[dict[str, Any]]]:
    """D_0 .. J0 + 363 (or through signal day `until`) with every bar and no run time: the final-ledger
    calculation of one cell. `capital` and `fee_bps` select a sensitivity cell (costs and initial cash, D15);
    `until` stops before the exit for interim reports and the risk-stop confirmation (no virtual exit). `now`: the
    run time every step sees (None: every bar is there and every fill search is over); the risk-stop
    cancellation rebuild passes its check's input cutoff, so a fill search open then stays open (D9)."""
    last = cal.final if until is None else _midnight(until, "until")
    if not cal.d0 <= last <= cal.final:
        raise LtFwdError(f"until {utc_iso(last)} is outside D_0 .. J0 + 363")
    if initial is None:
        if strategy not in STRATEGIES + ("B5",) or scenario not in SCENARIOS_DAILY:
            raise LtFwdError(f"unknown cell {strategy}/{scenario}")
        initial = CellState(strategy, scenario, capital, entry_phase=strategy in FIXED_BASELINES, capital=capital)
    st = initial
    costs = costs or costs_for(scenario, fee_bps, capital)
    led = Ledger(st.capital)
    records = []
    day = cal.d0
    while day <= last:
        r = step(st, day, daily, hourly, cal, now=now, ledger=led, decider=decider, costs=costs)
        st = r.state
        records.append(r.records)
        day += DAY
    return st, led, records
