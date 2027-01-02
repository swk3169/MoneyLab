"""Risk limits, owner approval scope and the final-order check (design 3, 4.3).

`check` tests the final, rounded order under the worst case (full fill at the limit price, the
confirmed fee) and returns every violated limit. An order that violates anything is not sent; it
is never shrunk to fit. Amount limits apply to buys only: a sell's limit price is a lower bound,
so a sell is bounded by the held quantity and the order count.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from datetime import datetime
from decimal import Decimal, localcontext

from moneylab.backtest.costs import PRECISION
from moneylab.backtest.order_rules import InputError, require_nonnegative, require_positive
from moneylab.live.intent import (
    BUY,
    EXACT,
    SELL,
    FeeConfirmation,
    OrderIntent,
    SizingConfig,
    StrategyState,
    decision_key,
    fee_problems,
    size_intent,
    require_money,
    require_ratio,
)

# field -> which direction is stricter: "lower" (a smaller value is stricter) or "higher"
_STRICTER = {
    "max_order_krw": "lower",
    "max_daily_krw": "lower",
    "max_position_weight": "lower",
    "max_capital_krw": "lower",
    "max_orders_per_day": "lower",
    "daily_loss_stop": "higher",  # -0.03 is stricter than -0.05
    "mdd_stop": "lower",  # 0.10 is stricter than 0.20
}


@dataclass(frozen=True)
class Limits:
    max_order_krw: Decimal
    max_daily_krw: Decimal
    max_position_weight: Decimal
    max_capital_krw: Decimal
    max_orders_per_day: int
    daily_loss_stop: Decimal  # a negative return ratio, e.g. -0.05
    mdd_stop: Decimal  # a drawdown ratio, e.g. 0.20

    def __post_init__(self) -> None:
        require_positive(require_money(self.max_order_krw, "max_order_krw"), "max_order_krw")
        require_positive(require_money(self.max_daily_krw, "max_daily_krw"), "max_daily_krw")
        w = require_positive(require_ratio(self.max_position_weight, "max_position_weight"), "max_position_weight")
        if w > 1:
            raise InputError("max_position_weight must be <= 1")
        require_positive(require_money(self.max_capital_krw, "max_capital_krw"), "max_capital_krw")
        n = self.max_orders_per_day
        if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
            raise InputError("max_orders_per_day must be an int > 0")
        d = require_ratio(self.daily_loss_stop, "daily_loss_stop")
        if not -1 < d < 0:
            raise InputError("daily_loss_stop must be in (-1, 0)")
        m = require_ratio(self.mdd_stop, "mdd_stop")
        if not 0 < m < 1:
            raise InputError("mdd_stop must be in (0, 1)")


def looser_fields(base: Limits, other: Limits) -> list[str]:
    """Fields where `other` is looser than `base`."""
    out = []
    for f in fields(Limits):
        a, b = getattr(base, f.name), getattr(other, f.name)
        if (_STRICTER[f.name] == "lower" and b > a) or (_STRICTER[f.name] == "higher" and b < a):
            out.append(f.name)
    return out


def tighten(current: Limits, new: Limits) -> Limits:
    """A running strategy may only make its limits stricter (design 4.3)."""
    loose = looser_fields(current, new)
    if loose:
        raise InputError(f"limits may only be tightened while running; looser: {loose}")
    return new


@dataclass(frozen=True)
class Approval:
    """The owner's written approval (design 3 owner_approval_missing, 5 item 5)."""

    approved_on: str
    candidate: str
    market: str
    start_cash_krw: Decimal
    limits: Limits
    journal_id: str  # checklist 13: the journal this approval belongs to

    def __post_init__(self) -> None:
        try:
            datetime.strptime(self.approved_on, "%Y-%m-%d")
        except (TypeError, ValueError) as exc:
            raise InputError("approved_on must be YYYY-MM-DD") from exc
        for name in ("candidate", "market", "journal_id"):
            v = getattr(self, name)
            if not isinstance(v, str) or not v:
                raise InputError(f"{name} must be a non-empty string")
        require_positive(require_money(self.start_cash_krw, "start_cash_krw"), "start_cash_krw")
        if not isinstance(self.limits, Limits):
            raise InputError("limits must be Limits")
        if self.start_cash_krw > self.limits.max_capital_krw:
            raise InputError("start_cash_krw exceeds the approved max_capital_krw")


@dataclass(frozen=True)
class RunScope:
    """What a run is configured to do."""

    candidate: str
    market: str
    start_cash_krw: Decimal
    limits: Limits
    journal_id: str


def approval_mismatches(approval: Approval | None, run: RunScope) -> list[str]:
    """Empty when the run is inside the approval; a wider run needs a new approval."""
    if approval is None:
        return ["no_approval"]
    out = []
    if run.candidate != approval.candidate:
        out.append("candidate")
    if run.market != approval.market:
        out.append("market")
    if run.journal_id != approval.journal_id:
        out.append("journal_id")
    if run.start_cash_krw > approval.start_cash_krw:
        out.append("start_cash_krw")
    if run.start_cash_krw > run.limits.max_capital_krw:
        out.append("start_cash_over_max_capital")
    out.extend(f"limit:{name}" for name in looser_fields(approval.limits, run.limits))
    return out


@dataclass(frozen=True)
class DayUsage:
    """Today's (UTC) usage: confirmed buy fills plus unreleased buy reservations, and order count."""

    buy_confirmed_krw: Decimal
    buy_reserved_krw: Decimal
    orders: int  # submitted plus reserved orders

    def __post_init__(self) -> None:
        require_nonnegative(require_money(self.buy_confirmed_krw, "buy_confirmed_krw"), "buy_confirmed_krw")
        require_nonnegative(require_money(self.buy_reserved_krw, "buy_reserved_krw"), "buy_reserved_krw")
        if isinstance(self.orders, bool) or not isinstance(self.orders, int) or self.orders < 0:
            raise InputError("orders must be an int >= 0")


def check(intent: object, state: object, usage: object, limits: object, cfg: object,
          fee: FeeConfirmation | None) -> list[str]:
    """Every limit the final order would violate (empty = may be sent).

    The intent is not trusted: it must equal what `size_intent` computes again from its own
    decision, the current state and `cfg`, and `cfg.fee_rate` must be the owner-confirmed fee.
    Any difference is `intent_inconsistent` (no field of the intent can be swapped).
    """
    if not isinstance(intent, OrderIntent):
        raise InputError("intent must be an OrderIntent")
    if not isinstance(state, StrategyState):
        raise InputError("state must be a StrategyState")
    if not isinstance(usage, DayUsage):
        raise InputError("usage must be a DayUsage")
    if not isinstance(limits, Limits):
        raise InputError("limits must be Limits")
    if not isinstance(cfg, SizingConfig):
        raise InputError("cfg must be a SizingConfig")
    out = []
    if fee_problems(fee) or fee is None or fee.rate != cfg.fee_rate:
        out.append("fee_not_confirmed_rate")
        return out
    if intent.state_version != state.version:
        out.append("stale_intent")
        return out
    try:
        again = size_intent(intent.decision, state, cfg, intent.created_at).intent
    except (InputError, ArithmeticError, AssertionError):
        again = None
    if again != intent:
        out.append("intent_inconsistent")
        return out
    try:
        f = require_ratio(intent.fee_rate, "fee_rate")
        consistent = (0 <= f < 1
                      and intent.side == intent.decision.kind
                      and intent.state_version == intent.decision.state_version
                      and intent.key == decision_key(intent.decision)
                      and intent.decision.market != ""
                      and intent.worst_notional == EXACT.multiply(intent.quantity, intent.limit_price)
                      and intent.worst_fee == EXACT.multiply(intent.worst_notional, f))
    except (InputError, ArithmeticError):
        consistent = False
    if not consistent:
        out.append("intent_inconsistent")
        return out
    if intent.state_version != state.version:
        out.append("stale_intent")
    if usage.orders + 1 > limits.max_orders_per_day:
        out.append("max_orders_per_day")
    q, lim = intent.quantity, intent.limit_price
    with localcontext() as ctx:
        ctx.prec = PRECISION
        if intent.side == BUY:
            c = EXACT  # exact comparisons: rounding must not hide an excess
            cost = intent.worst_cost
            notional = intent.worst_notional
            if notional > limits.max_order_krw:
                out.append("max_order_krw")
            if c.add(c.add(usage.buy_confirmed_krw, usage.buy_reserved_krw), notional) > limits.max_daily_krw:
                out.append("max_daily_krw")
            if cost > state.available_cash:
                out.append("cash")
            cash_after = c.subtract(state.cash, cost)
            btc_value_after = c.multiply(c.add(state.btc, q), lim)
            equity_after = c.add(cash_after, btc_value_after)
            if equity_after <= 0 or btc_value_after > c.multiply(limits.max_position_weight, equity_after):
                out.append("max_position_weight")
        elif intent.side == SELL:
            if q > state.btc:
                out.append("exceeds_holding")
        else:
            out.append("side")
    return out
