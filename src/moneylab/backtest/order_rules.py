"""Offline KRW order constraints for spot long/cash backtests (ORDER-CONSTRAINT-01, ERRATA-001).

SYNTHETIC / NOT_EVIDENCE / NOT_LIVE_READY. Nothing here places, signs or sends an order; it only plans
how much a backtest leg may trade under a minimum order amount and a quantity step.

Rates come only from a `costs.CostModel` (bp); `_ratios` is the single bp -> ratio conversion. With
reference price P, buy fee f_b, sell fee f_s, spread+slippage kappa, impact iota and step s:
  buy exec price E_b = P / (1 - kappa - iota), sell exec price E_s = P (1 - kappa - iota)
  buy, cash K, "inclusive": raw = K (1 - f_b) / E_b, Q = floor(raw / s) s, S = Q E_b / (1 - f_b), fee = S f_b
  buy, cash K, "on_top":    raw = K / ((1 + f_b) E_b), Q = floor(raw / s) s, S = Q E_b (1 + f_b), fee = Q E_b f_b
  exchanged N = Q E_b, slippage = N kappa, impact = N iota, residual cash = K - S
  sell, quantity q: Q_s = floor(q / s) s, remainder = q - Q_s, N = Q_s E_s, leg = CostModel.sell(Q_s, P)
The minimum order is checked on N (fee excluded; a modelling choice, unconfirmed). If 50-digit rounding
makes S > K, Q is reduced by one step once (step_backoff = 1); otherwise the leg is refused.

Rule provenance: SYNTHETIC_TEST, DOC_PUBLIC (https URL and "updatedAt YYYY-MM-DD" required),
UNCONFIRMED (a missing value is RuleMissing, never "no constraint") and SYNTHETIC_UNCONSTRAINED (only
from `OrderRules.synthetic_unconstrained()`: plain CostModel.buy / CostModel.sell legs). `readiness`
is NOT_LIVE_READY for every input. KRW amounts are not rounded (Upbit KRW rounding is unconfirmed).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import ROUND_FLOOR, Decimal, localcontext

from moneylab.backtest.costs import BP, PRECISION, CostModel, LegCost

SYNTHETIC_TEST = "SYNTHETIC_TEST"
DOC_PUBLIC = "DOC_PUBLIC"
UNCONFIRMED = "UNCONFIRMED"
SYNTHETIC_UNCONSTRAINED = "SYNTHETIC_UNCONSTRAINED"
STATUSES = (SYNTHETIC_TEST, DOC_PUBLIC, UNCONFIRMED, SYNTHETIC_UNCONSTRAINED)
RULE_FIELDS = ("min_order_krw", "qty_step", "price_tick")

NOT_LIVE_READY = "NOT_LIVE_READY"
FIXED_NOT_READY_REASONS = (
    "account_fee_unconfirmed",
    "partial_fill_not_implemented",
    "order_state_reconciliation_not_implemented",
    "duplicate_order_prevention_not_implemented",
    "failure_recovery_not_implemented",
)

REFUSED_BELOW_MIN_ORDER = "below_min_order"
REFUSED_INSUFFICIENT_CASH = "insufficient_cash_after_rounding"

_UPDATED_AT = re.compile(r"updatedAt \d{4}-\d{2}-\d{2}")


class InputError(ValueError):
    """An input is outside the order-constraint input contract."""


class RuleMissing(ValueError):
    """A rule needed for the constrained calculation is missing or has no value."""


class OrderRuleError(AssertionError):
    """A post-check of a planned leg failed (should never happen)."""


def require_decimal(value: object, name: str) -> Decimal:
    """A finite Decimal (float, int, bool and None are refused)."""
    if isinstance(value, bool) or not isinstance(value, Decimal):
        raise InputError(f"{name} must be a Decimal, got {type(value).__name__}")
    if not value.is_finite():
        raise InputError(f"{name} must be finite, got {value!r}")
    return value


def require_nonnegative(value: object, name: str) -> Decimal:
    d = require_decimal(value, name)
    if d < 0:
        raise InputError(f"{name} must be >= 0, got {d}")
    return d


def require_positive(value: object, name: str) -> Decimal:
    d = require_decimal(value, name)
    if d <= 0:
        raise InputError(f"{name} must be > 0, got {d}")
    return d


@dataclass(frozen=True)
class RuleValue:
    value: Decimal | None
    status: str
    source: str

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise InputError(f"unknown rule status {self.status!r}")
        if not isinstance(self.source, str) or not self.source:
            raise InputError("rule source must be a non-empty string")
        if self.value is not None:
            require_decimal(self.value, "rule value")
        if self.status == DOC_PUBLIC:
            if self.value is None:
                raise InputError("DOC_PUBLIC needs a value")
            if "https://" not in self.source or not _UPDATED_AT.search(self.source):
                raise InputError("DOC_PUBLIC source needs an https URL and 'updatedAt YYYY-MM-DD'")
        if self.status == SYNTHETIC_TEST and self.value is None:
            raise InputError("SYNTHETIC_TEST needs a value")


@dataclass(frozen=True)
class OrderRules:
    min_order_krw: RuleValue | None
    qty_step: RuleValue | None
    price_tick: RuleValue | None  # recorded only; market-order fills do not use it

    def __post_init__(self) -> None:
        values = (self.min_order_krw, self.qty_step, self.price_tick)
        for name, rv in zip(RULE_FIELDS, values):
            if rv is not None and not isinstance(rv, RuleValue):
                raise InputError(f"{name} must be a RuleValue or None")
        flags = [rv is not None and rv.status == SYNTHETIC_UNCONSTRAINED for rv in values]
        if any(flags):
            m, s, t = values
            if not all(flags) or m is None or s is None or t is None:
                raise InputError("SYNTHETIC_UNCONSTRAINED must be used for all three rules or none")
            if m.value is None or m.value != 0 or s.value is not None or t.value is not None:
                raise InputError("SYNTHETIC_UNCONSTRAINED is min_order_krw 0, qty_step None, price_tick None")
            return
        for name, rv in zip(RULE_FIELDS, values):
            if rv is None or rv.value is None:
                continue
            if name == "min_order_krw":
                require_nonnegative(rv.value, name)
            else:
                require_positive(rv.value, name)

    @classmethod
    def synthetic_unconstrained(cls) -> OrderRules:
        return cls(RuleValue(Decimal(0), SYNTHETIC_UNCONSTRAINED, "synthetic"),
                   RuleValue(None, SYNTHETIC_UNCONSTRAINED, "synthetic"),
                   RuleValue(None, SYNTHETIC_UNCONSTRAINED, "synthetic"))

    @property
    def unconstrained(self) -> bool:
        return self.min_order_krw is not None and self.min_order_krw.status == SYNTHETIC_UNCONSTRAINED


@dataclass(frozen=True)
class Readiness:
    status: str
    reasons: list[str]


def _require_rules(rules: object) -> OrderRules:
    if not isinstance(rules, OrderRules):
        raise InputError("rules must be an OrderRules")
    return rules


def require_complete(rules: object) -> OrderRules:
    """All three rules present with a value (SYNTHETIC_UNCONSTRAINED aside), else RuleMissing."""
    r = _require_rules(rules)
    missing = []
    for name in RULE_FIELDS:
        rv = getattr(r, name)
        if rv is None or (rv.value is None and rv.status != SYNTHETIC_UNCONSTRAINED):
            missing.append(name)
    if missing:
        raise RuleMissing(f"rules without a value: {missing}")
    return r


def rule_labels(rules: object) -> list[str]:
    r = _require_rules(rules)
    if r.unconstrained:
        return [SYNTHETIC_UNCONSTRAINED]
    statuses = {rv.status for rv in (r.min_order_krw, r.qty_step, r.price_tick) if rv is not None}
    out = []
    if SYNTHETIC_TEST in statuses:
        out.append("RULES_SYNTHETIC")
    if UNCONFIRMED in statuses:
        out.append("RULES_UNCONFIRMED")
    return out


def rule_sources(rules: object) -> dict[str, dict[str, str | None] | None]:
    r = _require_rules(rules)
    out: dict[str, dict[str, str | None] | None] = {}
    for name in RULE_FIELDS:
        rv = getattr(r, name)
        out[name] = None if rv is None else {"value": None if rv.value is None else str(rv.value),
                                             "status": rv.status, "source": rv.source}
    return out


def readiness(rules: object) -> Readiness:
    r = _require_rules(rules)
    reasons = []
    for name in RULE_FIELDS:
        rv = getattr(r, name)
        if rv is None:
            reasons.append(f"{name}:missing")
        elif rv.status != DOC_PUBLIC:
            reasons.append(f"{name}:{rv.status}")
    reasons.extend(FIXED_NOT_READY_REASONS)
    return Readiness(NOT_LIVE_READY, reasons)


@dataclass(frozen=True)
class Ratios:
    buy_fee: Decimal
    sell_fee: Decimal
    slippage: Decimal
    impact: Decimal


def _ratios(costs: object) -> Ratios:
    """The only bp -> ratio conversion. The CostModel constructor already guarantees each bp in
    [0, 10000) and slippage + impact < 10000 bp, so the ratios are in [0, 1) and kappa + iota < 1."""
    if not isinstance(costs, CostModel):
        raise InputError("costs must be a CostModel")
    with localcontext() as ctx:
        ctx.prec = PRECISION
        return Ratios(costs.buy_fee_bps / BP, costs.sell_fee_bps / BP, costs.slippage_bps / BP,
                      costs.impact_bps / BP)


def floor_to_step(x: Decimal, step: Decimal) -> Decimal:
    with localcontext() as ctx:
        ctx.prec = PRECISION
        return (x / step).to_integral_value(rounding=ROUND_FLOOR) * step


def _rule_value(rv: RuleValue | None, name: str) -> Decimal:
    if rv is None or rv.value is None:
        raise RuleMissing(f"{name} has no value")
    return rv.value


@dataclass(frozen=True)
class BuyPlan:
    leg: LegCost | None  # None when refused
    quantity: Decimal  # Q (the planned Q when refused below the minimum, else 0 when refused)
    spend: Decimal  # S, cash paid including the fee
    exchanged: Decimal  # N, fee excluded
    residual_cash: Decimal
    step_backoff: int
    refused: str | None


@dataclass(frozen=True)
class SellPlan:
    leg: LegCost | None  # None when refused
    quantity: Decimal  # Q_s (planned, also when refused)
    remainder: Decimal  # q - Q_s (all of q when refused)
    exchanged: Decimal  # N = Q_s * E_s, fee excluded
    refused: str | None


def _spend(q: Decimal, exec_price: Decimal, fee: Decimal, basis: str) -> Decimal:
    if basis == "inclusive":
        return q * exec_price / (1 - fee)
    return q * exec_price * (1 + fee)


def plan_buy(cash: object, ref_price: object, costs: object, rules: object) -> BuyPlan:
    """Buy with `cash` at reference price `ref_price` under `rules`."""
    k = require_nonnegative(cash, "cash")
    p = require_positive(ref_price, "ref_price")
    r = _ratios(costs)
    assert isinstance(costs, CostModel)
    ru = require_complete(rules)
    with localcontext() as ctx:
        ctx.prec = PRECISION
        if ru.unconstrained:
            if k <= 0:
                return BuyPlan(None, Decimal(0), Decimal(0), Decimal(0), k, 0, REFUSED_BELOW_MIN_ORDER)
            leg = costs.buy(k, p)
            return BuyPlan(leg, leg.quantity, k, leg.quantity * leg.exec_price, Decimal(0), 0, None)
        step = _rule_value(ru.qty_step, "qty_step")
        minimum = _rule_value(ru.min_order_krw, "min_order_krw")
        exec_price = p / (1 - r.slippage - r.impact)
        if costs.fee_basis == "inclusive":
            raw = k * (1 - r.buy_fee) / exec_price
        else:
            raw = k / ((1 + r.buy_fee) * exec_price)
        q = floor_to_step(raw, step)
        spend = _spend(q, exec_price, r.buy_fee, costs.fee_basis)
        backoff = 0
        if spend > k:
            backoff = 1
            q = q - step
            if q <= 0:
                return BuyPlan(None, Decimal(0), Decimal(0), Decimal(0), k, backoff, REFUSED_INSUFFICIENT_CASH)
            spend = _spend(q, exec_price, r.buy_fee, costs.fee_basis)
            if spend > k:
                return BuyPlan(None, Decimal(0), Decimal(0), Decimal(0), k, backoff, REFUSED_INSUFFICIENT_CASH)
        if q <= 0:
            return BuyPlan(None, Decimal(0), Decimal(0), Decimal(0), k, backoff, REFUSED_BELOW_MIN_ORDER)
        exchanged = q * exec_price
        if exchanged < minimum:
            return BuyPlan(None, q, Decimal(0), exchanged, k, backoff, REFUSED_BELOW_MIN_ORDER)
        residual = k - spend
        if not (q >= 0 and q % step == 0 and spend <= k and residual >= 0):
            raise OrderRuleError(f"buy post-check failed: q={q} step={step} spend={spend} cash={k}")
        fee = spend * r.buy_fee if costs.fee_basis == "inclusive" else exchanged * r.buy_fee
        leg = LegCost("buy", p, exec_price, q, spend, Decimal(0), fee, exchanged * r.slippage,
                      exchanged * r.impact, costs.fee_basis)
        return BuyPlan(leg, q, spend, exchanged, residual, backoff, None)


def plan_sell(quantity: object, ref_price: object, costs: object, rules: object) -> SellPlan:
    """Sell from account quantity `quantity` at reference price `ref_price` under `rules`."""
    q = require_nonnegative(quantity, "quantity")
    p = require_positive(ref_price, "ref_price")
    r = _ratios(costs)
    assert isinstance(costs, CostModel)
    ru = require_complete(rules)
    with localcontext() as ctx:
        ctx.prec = PRECISION
        if ru.unconstrained:
            if q <= 0:
                return SellPlan(None, Decimal(0), q, Decimal(0), REFUSED_BELOW_MIN_ORDER)
            leg = costs.sell(q, p)
            return SellPlan(leg, q, Decimal(0), q * leg.exec_price, None)
        step = _rule_value(ru.qty_step, "qty_step")
        minimum = _rule_value(ru.min_order_krw, "min_order_krw")
        qs = floor_to_step(q, step)
        exec_price = p * (1 - r.slippage - r.impact)
        exchanged = qs * exec_price
        if qs < step or exchanged < minimum:
            return SellPlan(None, qs, q, exchanged, REFUSED_BELOW_MIN_ORDER)
        remainder = q - qs
        if not (qs <= q and qs % step == 0 and remainder >= 0):
            raise OrderRuleError(f"sell post-check failed: q={q} qs={qs} step={step}")
        return SellPlan(costs.sell(qs, p), qs, remainder, exchanged, None)
