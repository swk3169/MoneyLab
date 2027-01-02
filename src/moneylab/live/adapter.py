"""Exchange adapter interface and the in-memory mock (design 4.8).

Nothing here talks to a network, reads a key or signs anything. `MockUpbitAdapter` is driven by
the test's script; its results depend only on its inputs. There is no real adapter in this scope.

Real Upbit facts (order states, client order id field, duplicate-id behaviour, request limits)
are UNVERIFIED; the mock's statuses are this package's own vocabulary, not Upbit's.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Protocol

from moneylab.backtest.order_rules import InputError
from moneylab.live.intent import BUY, EXACT, SELL, KEY_LENGTH, OrderIntent

OPEN = "open"
FILLED = "filled"
CANCELLED = "cancelled"
REJECTED = "rejected"
EXCHANGE_TERMINAL = (FILLED, CANCELLED, REJECTED)

_KEY_RE = re.compile(rf"^[0-9a-f]{{{KEY_LENGTH}}}$")


def is_decision_key(text: object) -> bool:
    """A client order id in decision-key format (design 4.5: strategy orders carry one)."""
    return isinstance(text, str) and bool(_KEY_RE.match(text))


class AdapterError(Exception):
    """A query or request failed with a known failure (the request did not take effect)."""


class AdapterTimeout(AdapterError):
    """No response: the request may or may not have taken effect (UNKNOWN)."""


class AdapterRejected(AdapterError):
    """The exchange refused the request. `duplicate` marks a duplicate client id refusal, which is not
    evidence that no order exists (design 4.4)."""

    def __init__(self, message: str, duplicate: bool = False) -> None:
        super().__init__(message)
        self.duplicate = duplicate


@dataclass(frozen=True)
class ExchangeOrder:
    """One order as the exchange reports it: cumulative fills, fee excluded from `quote`."""

    order_id: str
    client_key: str | None
    side: str
    quantity: Decimal
    limit_price: Decimal
    status: str
    filled: Decimal
    quote: Decimal
    fee: Decimal
    worst_price: Decimal | None
    best_price: Decimal | None

    @property
    def terminal(self) -> bool:
        return self.status in EXCHANGE_TERMINAL


@dataclass(frozen=True)
class Balances:
    krw: Decimal  # total, including amounts held for open orders
    btc: Decimal


@dataclass(frozen=True)
class Trade:
    order_id: str
    quantity: Decimal
    price: Decimal
    fee: Decimal


class ExchangeAdapter(Protocol):
    """Decimal, decision-key interface. There is no account-wide cancel (design 4.5)."""

    def place_limit(self, intent: OrderIntent) -> str: ...

    def cancel(self, order_id: str) -> None: ...

    def cancel_strategy_orders(self, keys: Iterable[str]) -> int: ...

    def mark_price(self) -> tuple[Decimal, datetime]: ...

    def get_order(self, order_id: str | None = None, client_key: str | None = None) -> ExchangeOrder | None: ...

    def open_orders(self) -> list[ExchangeOrder]: ...

    def balances(self) -> Balances: ...

    def trades(self, order_id: str) -> list[Trade]: ...

    def server_time(self) -> datetime: ...


# place script entries
ACCEPT = "accept"
REJECT = "reject"
DUPLICATE_REJECT = "duplicate_reject"
TIMEOUT_ACCEPTED = "timeout_accepted"  # no response, but the order was accepted
TIMEOUT_LOST = "timeout_lost"  # no response, the request never arrived
TIMEOUT_LATE = "timeout_late"  # no response now; the request is accepted later, at the next query
# query / cancel script entries
OK = "ok"
ERROR = "error"
TIMEOUT = "timeout"
HIDE = "hide"  # the query answers "not found" although the order exists (inconclusive exchange)


class MockUpbitAdapter:
    """In-memory exchange. Balances are totals (held amounts included), as a reconciliation reads them."""

    def __init__(self, krw: Decimal, btc: Decimal, fee_rate: Decimal, now: Callable[[], datetime]) -> None:
        self._krw, self._btc = krw, btc
        self._fee_rate = fee_rate
        self._now = now
        self._orders: dict[str, ExchangeOrder] = {}
        self._trades: dict[str, list[Trade]] = {}
        self._cancel_requested: set[str] = set()
        self._late: list[OrderIntent] = []
        self._seq = 0
        self.place_script: list[str] = []
        self.query_script: list[str] = []
        self.cancel_script: list[str] = []
        self.on_query: list[Callable[[MockUpbitAdapter], None]] = []  # one action per get_order call
        self.hold_cancels = False  # keep cancel requests pending (late fills can still arrive)
        self.mark: tuple[Decimal, datetime] | None = None
        self.server_clock_offset_s = 0.0
        self.server_time_fails = False
        self.trade_fee_skew = Decimal(0)  # added to every reported trade fee (fee mismatch scenario)
        self.trade_price_skew = Decimal(0)  # added to every reported trade price (execution mismatch scenario)
        self.calls: list[tuple[str, object]] = []

    # ---- test drivers -------------------------------------------------------------------------
    def _new_id(self) -> str:
        self._seq += 1
        return f"mock-{self._seq}"

    def _create(self, intent: OrderIntent) -> str:
        oid = self._new_id()
        self._orders[oid] = ExchangeOrder(oid, intent.key, intent.side, intent.quantity, intent.limit_price, OPEN,
                                          Decimal(0), Decimal(0), Decimal(0), None, None)
        self._trades[oid] = []
        return oid

    def add_external_order(self, client_key: str | None, side: str = BUY, quantity: Decimal = Decimal("0.001"),
                           price: Decimal = Decimal(1000)) -> str:
        """An order the strategy did not place (a manual order, or a key-format order not in the journal)."""
        oid = self._new_id()
        self._orders[oid] = ExchangeOrder(oid, client_key, side, quantity, price, OPEN, Decimal(0), Decimal(0),
                                          Decimal(0), None, None)
        self._trades[oid] = []
        return oid

    def order_id_for(self, key: str) -> str:
        for o in self._orders.values():
            if o.client_key == key:
                return o.order_id
        raise KeyError(key)

    def fill(self, key: str, quantity: Decimal, price: Decimal) -> None:
        """Execute `quantity` of the order with client key `key` at `price` (fee at the mock rate)."""
        oid = self.order_id_for(key)
        o = self._orders[oid]
        if o.terminal:
            raise InputError("cannot fill a terminal order")
        if EXACT.add(o.filled, quantity) > o.quantity:
            raise InputError("fill beyond the order quantity")
        quote = EXACT.multiply(quantity, price)
        fee = EXACT.multiply(quote, self._fee_rate)
        if o.side == BUY:
            self._krw = EXACT.subtract(self._krw, EXACT.add(quote, fee))
            self._btc = EXACT.add(self._btc, quantity)
            worst = price if o.worst_price is None else max(o.worst_price, price)
            best = price if o.best_price is None else min(o.best_price, price)
        else:
            self._krw = EXACT.add(self._krw, EXACT.subtract(quote, fee))
            self._btc = EXACT.subtract(self._btc, quantity)
            worst = price if o.worst_price is None else min(o.worst_price, price)
            best = price if o.best_price is None else max(o.best_price, price)
        filled = EXACT.add(o.filled, quantity)
        status = FILLED if filled == o.quantity else o.status
        self._orders[oid] = replace(o, filled=filled, quote=EXACT.add(o.quote, quote), fee=EXACT.add(o.fee, fee),
                                    worst_price=worst, best_price=best, status=status)
        self._trades[oid].append(Trade(oid, quantity, price, fee))

    def fill_rest(self, key: str, price: Decimal | None = None) -> None:
        """Fill what is left of the order at `price` (default: its limit price)."""
        o = self._orders[self.order_id_for(key)]
        self.fill(key, EXACT.subtract(o.quantity, o.filled), o.limit_price if price is None else price)

    def set_status(self, key: str, status: str) -> None:
        oid = self.order_id_for(key)
        self._orders[oid] = replace(self._orders[oid], status=status)

    def release_cancels(self) -> None:
        self.hold_cancels = False
        self._settle_cancels()

    def shift_balances(self, krw: Decimal = Decimal(0), btc: Decimal = Decimal(0)) -> None:
        """An outside change (manual trade, withdrawal) for the balance-mismatch scenario."""
        self._krw, self._btc = EXACT.add(self._krw, krw), EXACT.add(self._btc, btc)

    def _settle_cancels(self) -> None:
        if self.hold_cancels:
            return
        for oid in list(self._cancel_requested):
            o = self._orders[oid]
            if not o.terminal:
                self._orders[oid] = replace(o, status=CANCELLED)
            self._cancel_requested.discard(oid)

    def _arrive_late(self) -> None:
        while self._late:
            self._create(self._late.pop(0))

    # ---- adapter interface ----------------------------------------------------------------------
    def place_limit(self, intent: OrderIntent) -> str:
        self.calls.append(("place_limit", intent.key))
        if intent.side not in (BUY, SELL):
            raise AdapterRejected("side")
        step = self.place_script.pop(0) if self.place_script else ACCEPT
        if step == ACCEPT:
            return self._create(intent)
        if step == REJECT:
            raise AdapterRejected("rejected by script")
        if step == DUPLICATE_REJECT:
            raise AdapterRejected("duplicate client order id", duplicate=True)
        if step == TIMEOUT_ACCEPTED:
            self._create(intent)
            raise AdapterTimeout("no response (accepted)")
        if step == TIMEOUT_LOST:
            raise AdapterTimeout("no response (lost)")
        if step == TIMEOUT_LATE:
            self._late.append(intent)
            raise AdapterTimeout("no response (arrives late)")
        raise InputError(f"unknown place script step {step!r}")

    def cancel(self, order_id: str) -> None:
        self.calls.append(("cancel", order_id))
        step = self.cancel_script.pop(0) if self.cancel_script else OK
        if step == TIMEOUT:
            raise AdapterTimeout("cancel: no response")
        if step == ERROR:
            raise AdapterError("cancel failed")
        if order_id not in self._orders:
            raise AdapterError("cancel: unknown order")
        self._cancel_requested.add(order_id)

    def cancel_strategy_orders(self, keys: Iterable[str]) -> int:
        wanted = set(keys)
        self.calls.append(("cancel_strategy_orders", tuple(sorted(wanted))))
        n = 0
        for o in list(self._orders.values()):
            if o.client_key in wanted and not o.terminal:
                self.cancel(o.order_id)
                n += 1
        return n

    def mark_price(self) -> tuple[Decimal, datetime]:
        if self.mark is None:
            raise AdapterError("no mark price")
        return self.mark

    def get_order(self, order_id: str | None = None, client_key: str | None = None) -> ExchangeOrder | None:
        self.calls.append(("get_order", order_id or client_key))
        if self.on_query:
            self.on_query.pop(0)(self)
        self._arrive_late()
        step = self.query_script.pop(0) if self.query_script else OK
        if step == ERROR:
            raise AdapterError("query failed")
        if step == TIMEOUT:
            raise AdapterTimeout("query: no response")
        self._settle_cancels()
        if step == HIDE:
            return None
        if order_id is not None:
            return self._orders.get(order_id)
        for o in self._orders.values():
            if o.client_key == client_key:
                return o
        return None

    def open_orders(self) -> list[ExchangeOrder]:
        self._arrive_late()
        self._settle_cancels()
        return [o for o in self._orders.values() if not o.terminal]

    def balances(self) -> Balances:
        return Balances(self._krw, self._btc)

    def trades(self, order_id: str) -> list[Trade]:
        return [replace(t, fee=EXACT.add(t.fee, self.trade_fee_skew), price=EXACT.add(t.price, self.trade_price_skew))
                for t in self._trades.get(order_id, [])]

    def server_time(self) -> datetime:
        if self.server_time_fails:
            raise AdapterError("server time unavailable")
        return self._now() + timedelta(seconds=self.server_clock_offset_s)
