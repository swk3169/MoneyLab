"""Candidate decision -> order intent (design 4.1, 4.2 decision key; checklist 1, 9, 11).

The direction is never decided here. A `Decision` is what the candidate's own decision function
produced (BUY / SELL / NO_ORDER / LOCKED); this module only sizes it against the strategy state.

  E = strategy cash + strategy BTC * P,  target BTC value = w * E
  limit price L: buy  = floor_tick(P * (1 + slippage)),  sell = ceil_tick(P * (1 - slippage))
  buy:  need = w * E - BTC * P;  Q = floor_step(min(need * (1 + f), available cash) / (L * (1 + f)))
  sell: w = 0 -> Q = floor_step(BTC);  w > 0 -> Q = floor_step((BTC * P - w * E) / P), Q <= BTC
  minimum order on Q * L (fee excluded, the same choice as backtest.order_rules)

`available cash` is the strategy cash minus unreleased buy reservations (worst case, fee included).
The intent carries the state version it was sized from; a decision made from another state version
is refused as `stale_decision` and must be re-decided by the candidate (checklist 11).
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import ROUND_FLOOR, Context, Decimal, Inexact, localcontext

from moneylab.backtest.costs import PRECISION
from moneylab.backtest.order_rules import (
    InputError,
    OrderRules,
    RuleMissing,
    require_complete,
    require_decimal,
    require_nonnegative,
    require_positive,
)

BUY = "BUY"
SELL = "SELL"
NO_ORDER = "NO_ORDER"
LOCKED = "LOCKED"
KINDS = (BUY, SELL, NO_ORDER, LOCKED)

NO_INTENT_NO_ORDER = "no_order"
NO_INTENT_LOCKED = "locked"
NO_INTENT_STALE = "stale_decision"
NO_INTENT_NO_GAP = "no_gap"
NO_INTENT_BELOW_MIN = "below_min_order"

KEY_LENGTH = 32

# Input precision (review 4): inputs finer than these are refused, so every product and sum below
# fits the exact context and no rounding can move a value across a limit.
RATIO_PLACES = 12  # weights, fee rate, slippage, stop ratios
QTY_PLACES = 12  # BTC quantities and rule steps
MONEY_PLACES = 24  # KRW amounts and prices (fees of Q x L x f need up to 24)
MAX_ADJUSTED = 15  # magnitude below 1E16

# Exact checks: every input has bounded digits, so products and sums fit; Inexact is trapped.
EXACT = Context(prec=400, traps=[Inexact])


def require_places(value: object, name: str, places: int) -> Decimal:
    """A finite Decimal with at most `places` decimal places and magnitude below 1E16."""
    d = require_decimal(value, name)
    exp = d.as_tuple().exponent
    if not isinstance(exp, int) or (d != 0 and -exp > places) or (d != 0 and d.adjusted() > MAX_ADJUSTED):
        raise InputError(f"{name} must have at most {places} decimal places and be below 1E16, got {d}")
    if d == 0 and isinstance(exp, int) and -exp > places:
        raise InputError(f"{name} must have at most {places} decimal places")
    return d


def require_ratio(value: object, name: str) -> Decimal:
    return require_places(value, name, RATIO_PLACES)


def require_qty(value: object, name: str) -> Decimal:
    return require_places(value, name, QTY_PLACES)


def require_money(value: object, name: str) -> Decimal:
    return require_places(value, name, MONEY_PLACES)


def require_iso_date(value: object, name: str) -> str:
    """Canonical YYYY-MM-DD only (checklist 14): `%d` also accepts ' 5', which would give the same
    decision a second key, so the parsed date must print back to exactly the input."""
    if not isinstance(value, str) or len(value) != 10:
        raise InputError(f"{name} must be YYYY-MM-DD")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise InputError(f"{name} must be YYYY-MM-DD") from exc
    if parsed.isoformat() != value:
        raise InputError(f"{name} must be canonical YYYY-MM-DD, got {value!r}")
    return value


_require_date = require_iso_date


def _require_text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value or "|" in value:
        raise InputError(f"{name} must be a non-empty string without '|'")
    return value


def require_aware(value: object, name: str) -> datetime:
    """A timezone-aware datetime, normalised to UTC (same-zone subtraction ignores DST folds)."""
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise InputError(f"{name} must be a timezone-aware datetime")
    return value.astimezone(UTC)


def require_version(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise InputError(f"{name} must be an int >= 0")
    return value


@dataclass(frozen=True)
class Decision:
    """One candidate decision, as the candidate's decision function produced it."""

    study: str
    candidate: str
    market: str
    record_date: str
    kind: str
    target_weight: Decimal
    ref_price: Decimal
    price_time: datetime
    state_version: int  # the strategy state version the decision was made from

    def __post_init__(self) -> None:
        for name in ("study", "candidate", "market"):
            _require_text(getattr(self, name), name)
        _require_date(self.record_date, "record_date")
        if self.kind not in KINDS:
            raise InputError(f"kind must be one of {KINDS}, got {self.kind!r}")
        w = require_ratio(self.target_weight, "target_weight")
        if not 0 <= w <= 1:
            raise InputError(f"target_weight must be in [0, 1], got {w}")
        require_positive(require_money(self.ref_price, "ref_price"), "ref_price")
        require_aware(self.price_time, "price_time")
        require_version(self.state_version, "state_version")


def decision_key(d: Decision) -> str:
    """Same logical decision -> same key, whatever balances or prices are (design 4.2)."""
    text = "|".join((d.study, d.candidate, d.market, d.record_date, d.kind))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:KEY_LENGTH]


@dataclass(frozen=True)
class StrategyState:
    """The strategy's own balance (design 4.1), read while holding the market lock.

    `version` changes only with confirmed fills, reservations and releases (checklist 12).
    `reserved_buy` is the worst-case cash (fee included) of unreleased buy reservations.
    """

    cash: Decimal
    btc: Decimal
    reserved_buy: Decimal
    version: int

    def __post_init__(self) -> None:
        require_nonnegative(require_money(self.cash, "cash"), "cash")
        require_nonnegative(require_qty(self.btc, "btc"), "btc")
        r = require_nonnegative(require_money(self.reserved_buy, "reserved_buy"), "reserved_buy")
        if r > self.cash:
            raise InputError("reserved_buy exceeds strategy cash")
        require_version(self.version, "version")

    @property
    def available_cash(self) -> Decimal:
        return EXACT.subtract(self.cash, self.reserved_buy)


FEE_SOURCE_OWNER = "owner_account_screen"  # the only accepted source (design 3)


@dataclass(frozen=True)
class FeeConfirmation:
    """The owner's confirmed KRW-BTC fee for their own account (design 3)."""

    rate: object
    confirmed_at: str
    source: str


def fee_problems(fee: FeeConfirmation | None) -> list[str]:
    if fee is None:
        return ["missing"]
    out = []
    try:
        r = require_ratio(fee.rate, "rate")
        if not 0 <= r < 1:
            out.append("rate_out_of_range")
    except InputError:
        out.append("rate_not_decimal")
    try:
        datetime.strptime(fee.confirmed_at, "%Y-%m-%d")
    except (TypeError, ValueError):
        out.append("confirmed_at")
    if fee.source != FEE_SOURCE_OWNER:
        out.append("source_not_owner_account_screen")
    return out


@dataclass(frozen=True)
class SizingConfig:
    rules: OrderRules
    fee_rate: Decimal  # the owner-confirmed account fee (ratio)
    slippage: Decimal  # allowed slippage (ratio) for the limit price

    def __post_init__(self) -> None:
        require_live_rules(self.rules)
        f = require_ratio(self.fee_rate, "fee_rate")
        if not 0 <= f < 1:
            raise InputError(f"fee_rate must be in [0, 1), got {f}")
        s = require_ratio(self.slippage, "slippage")
        if not 0 <= s < 1:
            raise InputError(f"slippage must be in [0, 1), got {s}")


def require_live_rules(rules: object) -> OrderRules:
    """Complete rules with positive values; SYNTHETIC_UNCONSTRAINED is refused for sizing.

    Sizing accepts SYNTHETIC_TEST values so the logic can be tested; `live_readiness` separately
    requires DOC_PUBLIC for every rule.
    """
    r = require_complete(rules)
    for name in ("min_order_krw", "qty_step", "price_tick"):
        rv = getattr(r, name)
        if rv.value is None or rv.value <= 0:
            raise RuleMissing(f"{name} must have a positive value for live sizing")
        (require_qty if name == "qty_step" else require_money)(rv.value, name)
    return r


@dataclass(frozen=True)
class OrderIntent:
    key: str
    decision: Decision
    side: str  # BUY or SELL
    quantity: Decimal
    limit_price: Decimal
    worst_notional: Decimal  # Q * L (the buy's upper bound; a sell's lower bound)
    worst_fee: Decimal  # Q * L * f, exact
    fee_rate: Decimal  # the confirmed rate the intent was sized with
    state_version: int
    created_at: datetime

    @property
    def worst_cost(self) -> Decimal:
        """A buy's worst-case cash out, exact: Q * L * (1 + f)."""
        return EXACT.add(self.worst_notional, self.worst_fee)


@dataclass(frozen=True)
class SizingResult:
    intent: OrderIntent | None
    reason: str | None  # why there is no intent


def _to_step(x: Decimal, step: Decimal, rounding: str) -> Decimal:
    return (x / step).to_integral_value(rounding=rounding) * step


def limit_price(side: str, ref_price: Decimal, slippage: Decimal, tick: Decimal) -> Decimal:
    """Exact: a buy never above P(1 + s), a sell never below P(1 - s), on the tick grid."""
    c = EXACT
    if side == BUY:
        bound = c.multiply(ref_price, c.add(Decimal(1), slippage))
        return c.multiply(c.divide_int(bound, tick), tick)  # positive: truncation is floor
    bound = c.multiply(ref_price, c.subtract(Decimal(1), slippage))
    steps = c.divide_int(bound, tick)
    if c.multiply(steps, tick) < bound:
        steps = c.add(steps, Decimal(1))
    return c.multiply(steps, tick)


def size_intent(decision: object, state: object, cfg: object, now: object) -> SizingResult:
    created_at = require_aware(now, "now")
    if not isinstance(decision, Decision):
        raise InputError("decision must be a Decision")
    if not isinstance(state, StrategyState):
        raise InputError("state must be a StrategyState")
    if not isinstance(cfg, SizingConfig):
        raise InputError("cfg must be a SizingConfig")
    if decision.kind == NO_ORDER:
        return SizingResult(None, NO_INTENT_NO_ORDER)
    if decision.kind == LOCKED:
        return SizingResult(None, NO_INTENT_LOCKED)
    if decision.state_version != state.version:
        return SizingResult(None, NO_INTENT_STALE)
    rules = cfg.rules
    step = rules.qty_step.value  # type: ignore[union-attr]
    tick = rules.price_tick.value  # type: ignore[union-attr]
    minimum = rules.min_order_krw.value  # type: ignore[union-attr]
    assert step is not None and tick is not None and minimum is not None
    p, w, f = decision.ref_price, decision.target_weight, cfg.fee_rate
    with localcontext() as ctx:
        ctx.prec = PRECISION
        equity = state.cash + state.btc * p
        target = w * equity
        lim = limit_price(decision.kind, p, cfg.slippage, tick)
        if lim <= 0:
            return SizingResult(None, NO_INTENT_BELOW_MIN)
        if decision.kind == BUY:
            need = target - state.btc * p
            if need <= 0:
                return SizingResult(None, NO_INTENT_NO_GAP)
            budget = min(need * (1 + f), state.available_cash)
            q = _to_step(budget / (lim * (1 + f)), step, ROUND_FLOOR)
            if q > 0 and q * lim * (1 + f) > state.available_cash:
                q -= step  # 50-digit rounding guard
        else:
            if w == 0:
                q = _to_step(state.btc, step, ROUND_FLOOR)
            else:
                excess = (state.btc * p - target) / p
                if excess <= 0:
                    return SizingResult(None, NO_INTENT_NO_GAP)
                q = min(_to_step(excess, step, ROUND_FLOOR), _to_step(state.btc, step, ROUND_FLOOR))
                if q >= state.btc:
                    # w > 0 must leave BTC: the excess is strictly below the holding, so a stepped
                    # quantity equal to it only comes from rounding the subtraction (checklist 9)
                    q -= step
        q = _exact_gap_bound(decision.kind, q, step, lim, state, p, w, f)
        if q <= 0:
            return SizingResult(None, NO_INTENT_NO_GAP if decision.kind == SELL else NO_INTENT_BELOW_MIN)
        notional = EXACT.multiply(q, lim)
        if notional < minimum:
            return SizingResult(None, NO_INTENT_BELOW_MIN)
        intent = OrderIntent(decision_key(decision), decision, decision.kind, q, lim, notional,
                             EXACT.multiply(notional, f), f, state.version, created_at)
    _post_check(intent, state, cfg)
    return SizingResult(intent, None)


def _exact_gap_bound(kind: str, q: Decimal, step: Decimal, lim: Decimal, state: StrategyState, p: Decimal,
                     w: Decimal, f: Decimal) -> Decimal:
    """Step q down until it respects the target gap and the cash exactly (no rounding can overshoot).

    buy:  q * L <= w * E - BTC * P  and  q * L * (1 + f) <= available cash
    sell: (BTC - q) * P >= w * E             (the holding left is at least the target)
    """
    c = EXACT
    equity = c.add(state.cash, c.multiply(state.btc, p))
    target = c.multiply(w, equity)
    while q > 0:
        if kind == BUY:
            notional = c.multiply(q, lim)
            ok = (notional <= c.subtract(target, c.multiply(state.btc, p))
                  and c.add(notional, c.multiply(notional, f)) <= state.available_cash)
        else:
            ok = c.multiply(c.subtract(state.btc, q), p) >= target
        if ok:
            return q
        q = c.subtract(q, step)
    return q


def _post_check(intent: OrderIntent, state: StrategyState, cfg: SizingConfig) -> None:
    step = cfg.rules.qty_step.value  # type: ignore[union-attr]
    tick = cfg.rules.price_tick.value  # type: ignore[union-attr]
    assert step is not None and tick is not None
    c = EXACT
    ok = (intent.quantity > 0 and c.remainder(intent.quantity, step) == 0
          and c.remainder(intent.limit_price, tick) == 0)
    if intent.side == BUY:
        ok = ok and intent.worst_cost <= state.available_cash
    else:
        ok = ok and intent.quantity <= state.btc
        if intent.decision.target_weight > 0:
            ok = ok and intent.quantity < state.btc
    if not ok:
        raise AssertionError(f"intent post-check failed: {intent}")
