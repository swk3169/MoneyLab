"""Order state machine (design 4.4; checklist 4).

INTENDED -> SUBMITTED -> (PARTIAL)* -> CANCEL_PENDING? -> FILLED | CANCELLED | REJECTED, and UNKNOWN for
a submission or cancellation that was not confirmed.

Updates are cumulative (filled quantity, quote, fee). A cumulative value that goes down, or a fill
beyond the order quantity, is a `StateError` (the runner trips). Terminal confirmation needs an
exchange answer with a terminal status; "not found" never confirms anything, so an UNKNOWN
submission stays UNKNOWN until its order is found and confirmed terminal.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from decimal import Decimal

from moneylab.live.adapter import CANCELLED as X_CANCELLED
from moneylab.live.adapter import FILLED as X_FILLED
from moneylab.live.adapter import OPEN as X_OPEN
from moneylab.live.adapter import REJECTED as X_REJECTED
from moneylab.live.adapter import ExchangeOrder
from moneylab.backtest.order_rules import InputError
from moneylab.live.intent import OrderIntent, require_money, require_qty
from moneylab.live.kill import OpenFill

INTENDED = "INTENDED"
SUBMITTED = "SUBMITTED"
PARTIAL = "PARTIAL"
CANCEL_PENDING = "CANCEL_PENDING"
FILLED = "FILLED"
CANCELLED = "CANCELLED"
REJECTED = "REJECTED"
UNKNOWN = "UNKNOWN"
TERMINAL_STATES = (FILLED, CANCELLED, REJECTED)

_FROM_EXCHANGE = {X_FILLED: FILLED, X_CANCELLED: CANCELLED, X_REJECTED: REJECTED}


class StateError(Exception):
    """An exchange answer that the order's history makes impossible."""


@dataclass(frozen=True)
class OrderState:
    intent: OrderIntent
    status: str = INTENDED
    order_id: str | None = None
    filled: Decimal = Decimal(0)
    quote: Decimal = Decimal(0)
    fee: Decimal = Decimal(0)
    worst_price: Decimal | None = None
    best_price: Decimal | None = None
    cancel_requested: bool = False

    @property
    def terminal(self) -> bool:
        return self.status in TERMINAL_STATES

    def open_fill(self) -> OpenFill:
        return OpenFill(self.intent.side, self.filled, self.quote, self.fee, self.intent.limit_price,
                        self.worst_price, self.best_price)


def submitted(order: OrderState, order_id: str) -> OrderState:
    if order.status not in (INTENDED, UNKNOWN) or order.order_id is not None:
        raise StateError(f"cannot mark {order.status} as submitted")
    return replace(order, status=SUBMITTED, order_id=order_id)


def unknown(order: OrderState) -> OrderState:
    if order.terminal:
        raise StateError("a terminal order cannot become UNKNOWN")
    return replace(order, status=UNKNOWN)


def cancel_pending(order: OrderState) -> OrderState:
    if order.terminal:
        return order
    return replace(order, status=CANCEL_PENDING, cancel_requested=True)


def rejected(order: OrderState) -> OrderState:
    if order.status != INTENDED or order.filled != 0:
        raise StateError("only an unsent order can be rejected by the submission answer")
    return replace(order, status=REJECTED)


def apply_update(order: OrderState, snap: ExchangeOrder) -> OrderState:
    """Accumulate one exchange answer for this order."""
    i = order.intent
    if order.terminal:
        if (snap.filled, snap.quote, snap.fee) != (order.filled, order.quote, order.fee) or not snap.terminal:
            raise StateError("a terminal order changed afterwards")
        return order
    if snap.client_key != i.key or snap.side != i.side or snap.quantity != i.quantity or snap.limit_price != i.limit_price:
        raise StateError("exchange order does not match the intent")
    if order.order_id is not None and snap.order_id != order.order_id:
        raise StateError("exchange order id changed")
    if snap.filled < order.filled or snap.quote < order.quote or snap.fee < order.fee:
        raise StateError("cumulative fill went down")
    if snap.filled > i.quantity or snap.filled < 0:
        raise StateError("cumulative fill beyond the order quantity")
    if (snap.filled == 0) != (snap.quote == 0):
        raise StateError("fill quantity and quote disagree")
    if snap.status == X_FILLED and snap.filled != i.quantity:
        raise StateError("filled status with a partial quantity")
    if snap.status not in (X_OPEN, *_FROM_EXCHANGE):
        raise StateError(f"unknown exchange status {snap.status!r}")
    if snap.filled == 0 and (snap.worst_price is not None or snap.best_price is not None):
        raise StateError("execution prices without a fill")
    try:  # precision the journal can hold, and execution-price evidence consistent with the quote
        require_qty(snap.filled, "filled")
        require_money(snap.quote, "quote")
        require_money(snap.fee, "fee")
        for v in (snap.worst_price, snap.best_price):
            if v is not None:
                require_money(v, "execution price")
        if snap.filled == 0 and (snap.quote != 0 or snap.fee != 0):
            raise InputError("quote or fee without a fill")
        if snap.filled == order.filled and (snap.quote, snap.fee, snap.worst_price, snap.best_price) != (
                order.quote, order.fee, order.worst_price, order.best_price):
            raise InputError("fill values changed without more filled quantity")
        if snap.filled > 0:
            OpenFill(i.side, snap.filled, snap.quote, snap.fee, i.limit_price, snap.worst_price, snap.best_price)
            if order.filled > 0:
                assert order.worst_price is not None and order.best_price is not None
                assert snap.worst_price is not None and snap.best_price is not None
                if _regress(i.side, order.worst_price, order.best_price, snap.worst_price, snap.best_price):
                    raise InputError("cumulative execution-price extremes went back")
    except (InputError, ArithmeticError) as exc:
        raise StateError(f"fill evidence rejected: {exc}") from exc
    if snap.status in _FROM_EXCHANGE:
        status = _FROM_EXCHANGE[snap.status]
    elif order.cancel_requested:
        status = CANCEL_PENDING
    elif snap.filled > 0:
        status = PARTIAL
    else:
        status = SUBMITTED
    return replace(order, status=status, order_id=snap.order_id, filled=snap.filled, quote=snap.quote,
                   fee=snap.fee, worst_price=snap.worst_price, best_price=snap.best_price)


def _regress(side: str, worst0: Decimal, best0: Decimal, worst1: Decimal, best1: Decimal) -> bool:
    """Cumulative extremes only widen (same rule as journal.extremes_regress)."""
    if side == "BUY":
        return worst1 < worst0 or best1 > best0
    return worst1 > worst0 or best1 < best0
