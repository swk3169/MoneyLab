"""Order-constrained B loop, A/B/C comparison, operating-cost overlay and MDD record
(ORDER-CONSTRAINT-01 with ERRATA-001). SYNTHETIC / NOT_EVIDENCE / NOT_LIVE_READY.

A = `portfolio.simulate` (unchanged engine). B = `simulate_constrained`: the same signal, decision,
order, fill, pending / unfilled / cancel, substitution, valuation, boundary and virtual-exit rules as
`portfolio._simulate`, but each leg is planned by `order_rules.plan_buy` / `plan_sell` under the order
rules (minimum order on the fee-excluded amount N, quantity step floor). C = B minus a reporting-only
operating-cost overlay that never changes B's cash, quantity or signals.

Strategy state is FLAT, LONG or FLAT_WITH_DUST; the signal compares with LONG = 1, else 0. The account
quantity q is kept separately and the ledger flag stays `1 if q > 0`. Dust events:
  dust_from_min_order_refusal  a sell refused below the minimum; all of q stays as dust
  dust_from_rounding           a sell left q - Q_s > 0 (with a fixed qty_step and zero initial quantity
                               every account quantity is a multiple of the step, so the normal loop
                               cannot reach this branch; ERRATA-001 E2)
  dust_carried_into_position   a buy from FLAT_WITH_DUST adds the dust to the new position
  dust_at_end                  quantity left after the last step (a refused virtual exit or dust held),
                               valued at the valuation price and marked MODEL_VALUE_NOT_REALIZABLE
A dust event anywhere means round trips are not paired (ROUND_TRIPS_NOT_PAIRED_DUST).

Both public entry points first call `require_synthetic`: only series whose provenance kind is
"synthetic" are accepted (a label check; it cannot prove the bars are synthetic).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import ROUND_HALF_EVEN, Decimal, localcontext
from typing import Any

from moneylab.backtest import order_rules, portfolio
from moneylab.backtest.costs import PRECISION
from moneylab.backtest.data import AsOfView, BarSeries
from moneylab.backtest.execution import SCENARIOS, find_fill
from moneylab.backtest.ledger import DailyRow, Ledger, UnfilledRow
from moneylab.backtest.order_rules import InputError, OrderRules, Readiness
from moneylab.backtest.portfolio import RunConfig, evaluation_boundary, require_within_boundary
from moneylab.backtest.strategy import RULES, decide
from moneylab.domain.bars import BarProvenance, require_utc

FLAT = "FLAT"
LONG = "LONG"
FLAT_WITH_DUST = "FLAT_WITH_DUST"

DUST_FROM_MIN_ORDER_REFUSAL = "dust_from_min_order_refusal"
DUST_FROM_ROUNDING = "dust_from_rounding"
DUST_CARRIED_INTO_POSITION = "dust_carried_into_position"
DUST_AT_END = "dust_at_end"

BASE_LABELS = ("SYNTHETIC", "NOT_EVIDENCE", "NOT_LIVE_READY", "FEE_UNCONFIRMED", "COSTS_ASSUMED")
ROUND_TRIPS_NOT_PAIRED_DUST = "ROUND_TRIPS_NOT_PAIRED_DUST"
MODEL_VALUE_NOT_REALIZABLE = "MODEL_VALUE_NOT_REALIZABLE"
C_OK = "OK"
C_NONPOSITIVE = "C_NONPOSITIVE"
NONPOSITIVE_REASON = "nonpositive_equity_after_opex"
INVALID = "INVALID"
MDD_LABELS = ("NOT_A_LOSS_LIMIT", "DAILY_OBSERVATION_ONLY")
DEFAULT_MDD_REF = Decimal("0.20")


@dataclass(frozen=True)
class SignalState:
    day: datetime
    decided_at: datetime
    value: int | None  # None: no decision (reason) or the last step
    reason: str | None
    state: str  # strategy state at the end of the step


@dataclass(frozen=True)
class RefusedOrder:
    day: datetime
    side: str
    reason: str
    fill_time: datetime
    ref_price: Decimal
    quantity: Decimal  # planned Q or Q_s
    exchanged: Decimal  # N, fee excluded
    virtual: bool


@dataclass(frozen=True)
class OrderRecord:
    leg: int  # index of the ledger trade row
    side: str
    residual_cash: Decimal  # buy: K - S
    remainder: Decimal  # sell: q - Q_s
    step_backoff: int


@dataclass(frozen=True)
class AccountRow:
    ref_time: datetime
    day: datetime
    state: str
    cash: Decimal
    quantity: Decimal
    dust_quantity: Decimal
    dust_value: Decimal
    equity: Decimal


@dataclass(frozen=True)
class DustEvent:
    kind: str
    day: datetime
    time: datetime
    quantity: Decimal
    value: Decimal | None = None  # dust_at_end only


@dataclass
class ConstrainedResult:
    config: RunConfig
    rules: OrderRules
    readiness: Readiness
    boundary: portfolio.EvaluationBoundary
    provenance: dict[str, dict[str, str]]
    ledger: Ledger
    signal_states: list[SignalState] = field(default_factory=list)
    refused: list[RefusedOrder] = field(default_factory=list)
    orders: list[OrderRecord] = field(default_factory=list)
    account: list[AccountRow] = field(default_factory=list)
    dust_events: list[DustEvent] = field(default_factory=list)

    @property
    def rule_sources(self) -> dict[str, dict[str, str | None] | None]:
        return order_rules.rule_sources(self.rules)

    @property
    def labels(self) -> list[str]:
        out = list(BASE_LABELS) + order_rules.rule_labels(self.rules)
        if SCENARIOS[self.config.scenario].report_only:
            out.append("REPORT_ONLY")
        if not self.config.capacity_verified:
            out.append("CAPACITY_UNVERIFIED")
        if self.dust_events:
            out.append(ROUND_TRIPS_NOT_PAIRED_DUST)
        if any(e.kind == DUST_AT_END for e in self.dust_events):
            out.append(MODEL_VALUE_NOT_REALIZABLE)
        return out


@dataclass(frozen=True)
class _Pending:
    side: str
    since: datetime


def require_synthetic(daily: object, hourly: object) -> None:
    """Refuse anything whose provenance kind is not "synthetic" (real and fixture included)."""
    kinds = []
    for name, s in (("daily", daily), ("hourly", hourly)):
        prov = getattr(s, "provenance", None)
        if prov is None:
            raise InputError(f"{name} series has no provenance")
        kind = getattr(prov, "kind", None)
        if kind != "synthetic":
            raise InputError(f"{name} bars must have provenance kind 'synthetic', got {kind!r}")
        kinds.append(kind)
    if kinds[0] != kinds[1]:
        raise InputError("daily and hourly provenance kinds differ")


def _check_config(config: object) -> RunConfig:
    if not isinstance(config, RunConfig):
        raise InputError("config must be a RunConfig")
    order_rules._ratios(config.costs)  # InputError unless a CostModel
    return config


def _interval(s: BarSeries) -> str:
    """BarSeries.build stores interval and market from its first bar and refuses empty or mixed bars;
    its slots carry no annotations, so they are read through the typed `bars` property."""
    return s.bars[0].interval


def _market(s: BarSeries) -> str:
    return s.bars[0].market


def _provenance(s: BarSeries) -> BarProvenance:
    prov = getattr(s, "provenance", None)  # slot set by BarSeries.build from a BarProvenance
    if not isinstance(prov, BarProvenance):
        raise InputError("series provenance is not a BarProvenance")
    return prov


def _check_series(daily: object, hourly: object) -> tuple[BarSeries, BarSeries]:
    if not isinstance(daily, BarSeries) or not isinstance(hourly, BarSeries):
        raise InputError("daily and hourly must be BarSeries")
    if _interval(daily) != "day" or _interval(hourly) != "hour":
        raise InputError("need a daily series for signals and an hourly series for fills")
    if _market(daily) != _market(hourly):
        raise InputError("daily and hourly series are of different markets")
    daily.verify()
    hourly.verify()
    return daily, hourly


def simulate_constrained(daily: BarSeries, hourly: BarSeries, config: RunConfig,
                         rules: OrderRules) -> ConstrainedResult:
    """B: the M20 (or any registered rule) loop with order constraints."""
    require_synthetic(daily, hourly)
    cfg = _check_config(config)
    ru = order_rules.require_complete(rules)
    d, h = _check_series(daily, hourly)
    with localcontext() as ctx:
        ctx.prec = PRECISION
        return _run(d, h, cfg, ru)


def _run(daily: BarSeries, hourly: BarSeries, config: RunConfig, rules: OrderRules) -> ConstrainedResult:
    bound = evaluation_boundary(config)
    g_end = bound.g_end
    if hourly.last_end < bound.valuation_end:
        raise InputError(f"hourly bars end at {hourly.last_end}, before the valuation end {bound.valuation_end}")
    rule = RULES[config.rule]
    spec = SCENARIOS[config.scenario]
    ledger = Ledger(config.initial_cash)
    res = ConstrainedResult(config, rules, order_rules.readiness(rules), bound,
                            {_interval(s): {"kind": p.kind, "description": p.description,
                                            "bars_sha256": p.bars_sha256}
                             for s, p in ((daily, _provenance(daily)), (hourly, _provenance(hourly)))},
                            ledger)
    cash, qty = config.initial_cash, Decimal(0)
    state = FLAT
    one_day = timedelta(days=1)
    last_price: Decimal | None = None
    pending: _Pending | None = None

    def valuation(ref_time: datetime) -> tuple[Decimal | None, str, datetime | None]:
        bar = hourly.last_ended_by(ref_time)
        if bar is None:
            return None, "none", None
        require_within_boundary(bar.end_utc, g_end, "valuation bar")
        return bar.close, ("ref_close" if bar.end_utc == ref_time else "last_close"), bar.start_utc

    day = config.first_day
    final = config.last_day + one_day
    while day <= final:
        decided_at = day + one_day + config.confirm_delay
        next_decision = decided_at + one_day
        order_time = spec.order_time(day)
        ref_time = spec.ref_time(day)
        position = 1 if state == LONG else 0
        last_step = day == final
        require_within_boundary(decided_at, g_end, "decision time")

        sig_value: int | None
        sig_reason: str | None
        if last_step:
            target: int | None = 0  # end of the run: virtual exit of an open position
            sig_value, sig_reason = None, "end_of_run"
        else:
            sig = decide(rule, AsOfView(daily, decided_at, horizon=g_end, confirm_delay=config.confirm_delay), day)
            target = sig.value
            sig_value, sig_reason = sig.value, sig.reason

        if pending is not None and (last_step or (target is not None and target == position)):
            ledger.cancelled.append(UnfilledRow(pending.since, order_time, pending.side,
                                                "end_of_run" if last_step else "signal_reverted"))
            pending = None

        side: str | None = None
        if target is not None and target != position:
            side = "buy" if target == 1 else "sell"
        elif pending is not None:
            side = pending.side

        price, source, val_start = valuation(ref_time)
        if price is None:
            price, source = last_price, "carried"

        fill: tuple[Decimal, datetime, datetime, str] | None = None
        if side is not None:
            found = find_fill(spec, daily, hourly, day, side, next_decision,
                              "none" if last_step else config.fill_substitution)
            if found is not None:
                require_within_boundary(found.fill_time, g_end, "fill bar")
                fill = (found.price, found.fill_time, found.bar_start, found.kind)
            elif last_step and price is not None:
                require_within_boundary(ref_time, g_end, "virtual fallback fill")
                fill = (price, ref_time, val_start or ref_time, "virtual_fallback")
            elif not last_step:
                ledger.unfilled.append(UnfilledRow(day, order_time, side, "fill_bar_missing"))
                pending = _Pending(side, pending.since if pending is not None else day)

        def execute(f: tuple[Decimal, datetime, datetime, str], side: str) -> None:
            nonlocal cash, qty, state, pending
            fill_price, fill_time, bar_start, kind = f
            pending = None
            common: dict[str, Any] = dict(day=day, signal_time=decided_at,
                                          order_time=min(order_time, fill_time - timedelta(minutes=1)),
                                          fill_time=fill_time, fill_bar_start=bar_start, cash_before=cash,
                                          qty_before=qty, virtual=last_step, scenario=spec.name, fill_kind=kind)
            if side == "buy":
                bp = order_rules.plan_buy(cash, fill_price, config.costs, rules)
                if bp.leg is None:
                    assert bp.refused is not None
                    res.refused.append(RefusedOrder(day, side, bp.refused, fill_time, fill_price, bp.quantity,
                                                    bp.exchanged, last_step))
                    return
                dust_in = qty if state == FLAT_WITH_DUST else Decimal(0)
                row = ledger.add_trade(leg=bp.leg, **common)
                if dust_in > 0:
                    res.dust_events.append(DustEvent(DUST_CARRIED_INTO_POSITION, day, fill_time, dust_in))
                res.orders.append(OrderRecord(row.leg, side, bp.residual_cash, Decimal(0), bp.step_backoff))
                cash, qty, state = row.cash_after, row.qty_after, LONG
                return
            sp = order_rules.plan_sell(qty, fill_price, config.costs, rules)
            if sp.leg is None:
                assert sp.refused is not None
                res.refused.append(RefusedOrder(day, side, sp.refused, fill_time, fill_price, sp.quantity,
                                                sp.exchanged, last_step))
                if not last_step:
                    res.dust_events.append(DustEvent(DUST_FROM_MIN_ORDER_REFUSAL, day, fill_time, qty))
                state = FLAT_WITH_DUST if qty > 0 else FLAT
                return
            row = ledger.add_trade(leg=sp.leg, **common)
            res.orders.append(OrderRecord(row.leg, side, Decimal(0), sp.remainder, 0))
            cash, qty = row.cash_after, row.qty_after
            if qty > 0:
                state = FLAT_WITH_DUST
                if not last_step:
                    res.dust_events.append(DustEvent(DUST_FROM_ROUNDING, day, fill_time, qty))
            else:
                state = FLAT

        equity_before = cash + qty * price if price is not None else cash
        if fill is not None and side is not None and fill[1] <= ref_time:
            execute(fill, side)
        if price is not None:
            ledger.add_daily(DailyRow(ref_time, price, source, 1 if qty > 0 else 0, cash, qty, equity_before,
                                      cash + qty * price))
            dust = qty if state == FLAT_WITH_DUST else Decimal(0)
            res.account.append(AccountRow(ref_time, day, state, cash, qty, dust, dust * price, cash + qty * price))
            last_price = price
        if fill is not None and side is not None and fill[1] > ref_time:
            execute(fill, side)  # substituted fill after the reference time: booked at its own time
        res.signal_states.append(SignalState(day, decided_at, sig_value, sig_reason, state))
        day += one_day

    if qty > 0:
        value = qty * last_price if last_price is not None else None
        res.dust_events.append(DustEvent(DUST_AT_END, final, bound.valuation_end, qty, value))
    ledger.verify()
    return res


# --- C overlay and MDD record -------------------------------------------------------------------


def opex_cumulative(opex_krw_per_month: Decimal, t0: datetime, t: datetime) -> Decimal:
    """K(t) = M * 12 * D(t) / 365 with D(t) the number of UTC calendar days from t0 to t (prec 50,
    no rounding; leap days keep the denominator 365)."""
    m = order_rules.require_nonnegative(opex_krw_per_month, "opex_krw_per_month")
    require_utc(t0, "t0")
    require_utc(t, "t")
    d = (t.date() - t0.date()).days
    if d < 0:
        raise InputError("t is before t0")
    with localcontext() as ctx:
        ctx.prec = PRECISION
        return m * 12 * d / 365


def display_krw(x: Decimal) -> Decimal:
    """Display only (1 KRW, ROUND_HALF_EVEN); never fed back into a calculation."""
    with localcontext() as ctx:
        ctx.prec = PRECISION
        return x.quantize(Decimal(1), rounding=ROUND_HALF_EVEN)


@dataclass(frozen=True)
class OpexPoint:
    ref_time: datetime
    days: int
    opex: Decimal
    opex_display: Decimal
    equity_b: Decimal
    equity_c: Decimal
    simple_return: Decimal | None
    log_return: Decimal | None
    return_reason: str | None


@dataclass(frozen=True)
class OpexOverlay:
    opex_krw_per_month: Decimal
    t0: datetime
    points: list[OpexPoint]
    status: str  # C_OK or C_NONPOSITIVE
    first_nonpositive_time: datetime | None
    summary: dict[str, str | None]


@dataclass(frozen=True)
class DrawdownPoint:
    time: datetime | None  # None for the initial cash
    equity: Decimal
    peak: Decimal
    drawdown: Decimal  # dd_t = 1 - E_t / peak_t
    max_drawdown: Decimal  # mdd_t = max over u <= t of dd_u


@dataclass(frozen=True)
class DrawdownRecord:
    mdd_ref: Decimal
    points: list[DrawdownPoint]
    first_reach_time: datetime | None  # first time mdd_t >= mdd_ref
    labels: tuple[str, ...] = MDD_LABELS


def drawdown_record(initial_cash: Decimal, rows: list[DailyRow], mdd_ref: Decimal = DEFAULT_MDD_REF) -> DrawdownRecord:
    """Series [initial cash, daily equity after trades] (the basis of backtest.metrics.max_drawdown)."""
    ref = _check_mdd_ref(mdd_ref)
    points: list[DrawdownPoint] = []
    first: datetime | None = None
    with localcontext() as ctx:
        ctx.prec = PRECISION
        peak = Decimal(0)
        mdd = Decimal(0)
        series: list[tuple[datetime | None, Decimal]] = [(None, initial_cash)]
        series.extend((r.ref_time, r.equity) for r in rows)
        for t, e in series:
            peak = max(peak, e)
            dd = 1 - e / peak if peak > 0 else Decimal(0)
            mdd = max(mdd, dd)
            points.append(DrawdownPoint(t, e, peak, dd, mdd))
            if first is None and mdd >= ref and t is not None:
                first = t
    return DrawdownRecord(ref, points, first)


def _check_mdd_ref(mdd_ref: object) -> Decimal:
    ref = order_rules.require_decimal(mdd_ref, "mdd_ref")
    if not Decimal(0) < ref < Decimal(1):
        raise InputError(f"mdd_ref must be in (0, 1), got {ref}")
    return ref


def opex_overlay(b: ConstrainedResult, opex_krw_per_month: Decimal) -> OpexOverlay:
    m = order_rules.require_nonnegative(opex_krw_per_month, "opex_krw_per_month")
    t0 = b.boundary.first_ref
    points: list[OpexPoint] = []
    first_bad: datetime | None = None
    with localcontext() as ctx:
        ctx.prec = PRECISION
        for i, row in enumerate(b.ledger.daily):
            k = opex_cumulative(m, t0, row.ref_time)
            c = row.equity - k
            if first_bad is None and c <= 0:
                first_bad = row.ref_time
            simple: Decimal | None = None
            log: Decimal | None = None
            reason: str | None = None
            if i == 0:
                reason = "first_point"
            elif first_bad is not None:
                reason = NONPOSITIVE_REASON
            else:
                prev = points[-1].equity_c
                simple = c / prev - 1
                log = (c / prev).ln()
            points.append(OpexPoint(row.ref_time, (row.ref_time.date() - t0.date()).days, k, display_krw(k),
                                    row.equity, c, simple, log, reason))
        summary: dict[str, str | None]
        if first_bad is not None:
            summary = {"final_equity_c": INVALID, "max_drawdown_c": INVALID, "mean_simple_return_c": INVALID}
        else:
            rets = [p.simple_return for p in points if p.simple_return is not None]
            mdd_c = drawdown_record(b.ledger.initial_cash, [_c_row(p) for p in points]).points
            summary = {"final_equity_c": str(points[-1].equity_c) if points else None,
                       "max_drawdown_c": str(mdd_c[-1].max_drawdown),
                       "mean_simple_return_c": str(sum(rets, Decimal(0)) / len(rets)) if rets else None}
    return OpexOverlay(m, t0, points, C_NONPOSITIVE if first_bad is not None else C_OK, first_bad, summary)


def _c_row(p: OpexPoint) -> DailyRow:
    # only ref_time and equity are read by drawdown_record
    return DailyRow(p.ref_time, Decimal(1), "opex_overlay", 0, Decimal(0), Decimal(0), p.equity_c, p.equity_c)


# --- A / B / C comparison -----------------------------------------------------------------------


@dataclass(frozen=True)
class Difference:
    ref_time: datetime
    quantity_a: Decimal
    quantity_b: Decimal
    quantity_diff: Decimal  # B - A
    cash_diff: Decimal  # B - A
    equity_diff: Decimal  # B - A


@dataclass
class Comparison:
    a: portfolio.BacktestResult
    b: ConstrainedResult
    c: OpexOverlay
    differences: list[Difference]
    drawdown_a: DrawdownRecord
    drawdown_b: DrawdownRecord

    @property
    def labels(self) -> list[str]:
        return self.b.labels


def compare(daily: BarSeries, hourly: BarSeries, config: RunConfig, rules: OrderRules,
            opex_krw_per_month: Decimal, mdd_ref: Decimal = DEFAULT_MDD_REF) -> Comparison:
    """A (unchanged engine), B (constrained) and C (B with the operating-cost overlay), same RunConfig."""
    require_synthetic(daily, hourly)
    m = order_rules.require_nonnegative(opex_krw_per_month, "opex_krw_per_month")
    ref = _check_mdd_ref(mdd_ref)
    cfg = _check_config(config)
    ru = order_rules.require_complete(rules)
    d, h = _check_series(daily, hourly)
    a = portfolio.simulate(d, h, cfg)
    b = simulate_constrained(d, h, cfg, ru)
    assert a.ledger is not None
    a_rows = {r.ref_time: r for r in a.ledger.daily}
    diffs = []
    with localcontext() as ctx:
        ctx.prec = PRECISION
        for rb in b.ledger.daily:
            ra = a_rows.get(rb.ref_time)
            if ra is None:
                continue
            diffs.append(Difference(rb.ref_time, ra.quantity, rb.quantity, rb.quantity - ra.quantity,
                                    rb.cash - ra.cash, rb.equity - ra.equity))
    return Comparison(a, b, opex_overlay(b, m), diffs, drawdown_record(cfg.initial_cash, a.ledger.daily, ref),
                      drawdown_record(cfg.initial_cash, b.ledger.daily, ref))
