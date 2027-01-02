"""Upbit kill conditions and the ordered trip (design 4.7; checklist 5, 6, 7).

`evaluate` is called right before every submission (phase "submit") and while an order is open
(phase "monitor": on every fill update and every kill_poll interval). Anything it cannot evaluate
counts as a trip (fail closed). Decision-price staleness only gates submission.

While an order is open the daily loss and drawdown use a provisional valuation: the confirmed
strategy balance plus the open orders' cumulative fills and fees, marked at a fresh price. It is
only used for evaluation and never enters the journal balance (fills are counted once, at terminal
confirmation).

`LiveKill.trip` latches through `risk.kill_switch.KillSwitch` (no callbacks registered), then calls
each step itself so that one failure cannot skip the next: (1) latch, (2) cancel the strategy's own
orders, (3) write the halt record. A failed record write returns `stop_required`; the caller stops,
and restart is blocked by the run records (design 4.6). A repeated trip while latched retries the
cancellation. Reset needs 'RESET', all orders confirmed terminal and a passing reconciliation.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Context, Decimal, Inexact, localcontext
from pathlib import Path

from moneylab.backtest.costs import PRECISION
from moneylab.backtest.order_rules import InputError, require_nonnegative, require_positive
from moneylab.live.intent import BUY, SELL, StrategyState, require_aware, require_money, require_qty, require_ratio
from moneylab.risk.kill_switch import KillSwitch

SUBMIT = "submit"
MONITOR = "monitor"

_EXACT = Context(prec=400, traps=[Inexact])


@dataclass(frozen=True)
class KillConfig:
    daily_loss_stop: Decimal  # negative ratio, e.g. -0.05
    mdd_stop: Decimal  # ratio, e.g. 0.20
    max_consecutive_errors: int = 3
    max_decision_age_s: int = 600
    mark_max_age_s: int = 30
    max_clock_skew_s: int = 5
    kill_flag_path: Path | None = None

    def __post_init__(self) -> None:
        d = require_ratio(self.daily_loss_stop, "daily_loss_stop")
        if not -1 < d < 0:
            raise InputError("daily_loss_stop must be in (-1, 0)")
        m = require_ratio(self.mdd_stop, "mdd_stop")
        if not 0 < m < 1:
            raise InputError("mdd_stop must be in (0, 1)")
        for name in ("max_consecutive_errors", "max_decision_age_s", "mark_max_age_s", "max_clock_skew_s"):
            v = getattr(self, name)
            if isinstance(v, bool) or not isinstance(v, int) or v <= 0:
                raise InputError(f"{name} must be an int > 0")


@dataclass(frozen=True)
class OpenFill:
    """Cumulative fills so far of one open order."""

    side: str
    quantity: Decimal
    quote: Decimal  # KRW paid (buy) or received (sell), fee excluded
    fee: Decimal
    limit_price: Decimal
    worst_price: Decimal | None  # highest single execution price (buy) / lowest (sell); None if no fill
    best_price: Decimal | None  # lowest single execution price (buy) / highest (sell); None if no fill

    def __post_init__(self) -> None:
        if self.side not in (BUY, SELL):
            raise InputError("side must be BUY or SELL")
        require_nonnegative(require_qty(self.quantity, "quantity"), "quantity")
        require_nonnegative(require_money(self.quote, "quote"), "quote")
        require_nonnegative(require_money(self.fee, "fee"), "fee")
        require_positive(require_money(self.limit_price, "limit_price"), "limit_price")
        if self.quantity == 0:
            if self.quote != 0 or self.fee != 0 or self.worst_price is not None or self.best_price is not None:
                raise InputError("an unfilled order has no quote, fee or execution prices")
            return
        worst = require_positive(require_money(self.worst_price, "worst_price"), "worst_price")
        best = require_positive(require_money(self.best_price, "best_price"), "best_price")
        # every execution lies between best and worst, so the quote is bounded by them
        lo, hi = (best, worst) if self.side == BUY else (worst, best)
        if lo > hi:
            raise InputError("best and worst execution prices are inverted")
        low, high = _EXACT.multiply(self.quantity, lo), _EXACT.multiply(self.quantity, hi)
        # with different extremes, some quantity filled at each: the average lies strictly between
        bounded = self.quote == low if lo == hi else low < self.quote < high
        if not bounded:
            raise InputError("quote is inconsistent with quantity and execution prices")


def provisional_equity(state: StrategyState, fills: Sequence[OpenFill], mark: Decimal) -> Decimal:
    """Confirmed balance plus open fills, marked; an impossible balance raises (evaluation fails)."""
    require_positive(require_money(mark, "mark"), "mark")
    c = _EXACT
    cash, btc = state.cash, state.btc
    for f in fills:
        if f.side == BUY:
            cash, btc = c.subtract(cash, c.add(f.quote, f.fee)), c.add(btc, f.quantity)
        else:
            cash, btc = c.subtract(c.add(cash, f.quote), f.fee), c.subtract(btc, f.quantity)
        if cash < 0 or btc < 0:
            raise InputError("open fills make the provisional strategy balance negative")
    return c.add(cash, c.multiply(btc, mark))


@dataclass(frozen=True)
class KillInputs:
    phase: str
    now: datetime
    state: StrategyState
    open_fills: Sequence[OpenFill]
    mark_price: Decimal | None
    mark_time: datetime | None
    day_start_equity: Decimal
    peak_equity: Decimal
    consecutive_errors: int
    reconcile_ok: bool
    state_error: bool
    unresolved_unknown: bool
    server_time: datetime | None
    decision_price_time: datetime | None = None  # required for phase "submit"
    extra_reasons: Sequence[str] = field(default_factory=tuple)


def _flag_reason(path: Path | None) -> str | None:
    if path is None:
        return None
    # os.stat, not Path.exists: exists() turns a permission error into False (fail open)
    try:
        os.stat(path)
    except FileNotFoundError:
        return None
    except OSError as exc:
        return f"kill_flag_unreadable: {type(exc).__name__}"
    return f"manual_kill_flag: {path}"


def _fill_outside_limit(f: OpenFill) -> bool:
    """Any single execution beyond the limit (an average can hide one), or an average beyond it."""
    if f.quantity == 0:
        return False
    assert f.worst_price is not None
    with localcontext() as ctx:
        ctx.prec = PRECISION
        avg = f.quote / f.quantity
    if f.side == BUY:
        return f.worst_price > f.limit_price or avg > f.limit_price
    return f.worst_price < f.limit_price or avg < f.limit_price


def _require_bool(value: object, name: str) -> bool:
    if not isinstance(value, bool):
        raise InputError(f"{name} must be a bool, got {type(value).__name__}")
    return value


def evaluate(cfg: KillConfig, inputs: KillInputs) -> list[str]:
    """Every violated condition; evaluation failures are reasons too (fail closed)."""
    try:
        return _evaluate(cfg, inputs)
    except Exception as exc:  # noqa: BLE001 - any failure to evaluate is a trip
        return [f"evaluation_failed: {type(exc).__name__}"]


def _evaluate(cfg: KillConfig, x: KillInputs) -> list[str]:
    if x.phase not in (SUBMIT, MONITOR):
        return [f"evaluation_failed: unknown phase {x.phase!r}"]
    now = require_aware(x.now, "now")
    reconcile_ok = _require_bool(x.reconcile_ok, "reconcile_ok")
    state_error = _require_bool(x.state_error, "state_error")
    unresolved_unknown = _require_bool(x.unresolved_unknown, "unresolved_unknown")
    errors = x.consecutive_errors
    if isinstance(errors, bool) or not isinstance(errors, int) or errors < 0:
        raise InputError("consecutive_errors must be an int >= 0")
    if not isinstance(x.state, StrategyState):
        raise InputError("state must be a StrategyState")
    fills = tuple(x.open_fills)
    if not all(isinstance(f, OpenFill) for f in fills):
        raise InputError("open_fills must be OpenFill values")
    extra = tuple(x.extra_reasons)
    if not all(isinstance(r, str) and r for r in extra):
        raise InputError("extra_reasons must be non-empty strings")
    out: list[str] = []
    flag = _flag_reason(cfg.kill_flag_path)
    if flag:
        out.append(flag)
    if x.server_time is None:
        out.append("clock_unverified: no server time")
    else:
        skew = abs((now - require_aware(x.server_time, "server_time")).total_seconds())
        if skew > cfg.max_clock_skew_s:
            out.append(f"clock_skew: {skew:.1f}s > {cfg.max_clock_skew_s}s")
    if x.phase == SUBMIT:
        if x.decision_price_time is None:
            out.append("decision_price_stale: no price time")
        else:
            age = (now - require_aware(x.decision_price_time, "decision_price_time")).total_seconds()
            if age >= cfg.max_decision_age_s:
                out.append(f"decision_price_stale: {age:.0f}s >= {cfg.max_decision_age_s}s")
            elif age < -cfg.max_clock_skew_s:
                out.append(f"decision_price_future: {-age:.0f}s ahead")
    if x.mark_price is None or x.mark_time is None:
        out.append("mark_unavailable")
        equity = None
    else:
        mark_age = (now - require_aware(x.mark_time, "mark_time")).total_seconds()
        if mark_age >= cfg.mark_max_age_s or mark_age < -cfg.max_clock_skew_s:
            out.append(f"mark_stale: {mark_age:.0f}s")
            equity = None
        else:
            equity = provisional_equity(x.state, fills, x.mark_price)
    day0 = require_positive(require_money(x.day_start_equity, "day_start_equity"), "day_start_equity")
    peak = require_positive(require_money(x.peak_equity, "peak_equity"), "peak_equity")
    if equity is not None:
        c = _EXACT  # cross-multiplied: no division, no rounding across the stop
        peak = max(peak, equity)
        # equity / day0 - 1 <= stop  <=>  equity - day0 <= stop * day0   (day0 > 0)
        if c.subtract(equity, day0) <= c.multiply(cfg.daily_loss_stop, day0):
            out.append(f"daily_loss: equity {equity} vs day start {day0}, stop {cfg.daily_loss_stop}")
        # (peak - equity) / peak >= mdd  <=>  peak - equity >= mdd * peak   (peak > 0)
        if c.subtract(peak, equity) >= c.multiply(cfg.mdd_stop, peak):
            out.append(f"mdd: equity {equity} vs peak {peak}, stop {cfg.mdd_stop}")
    if not reconcile_ok:
        out.append("reconcile_mismatch")
    if state_error:
        out.append("order_state_error")
    if unresolved_unknown:
        out.append("unresolved_unknown")
    if errors >= cfg.max_consecutive_errors:
        out.append(f"adapter_errors: {errors} consecutive")
    for f in fills:
        if _fill_outside_limit(f):
            out.append("fill_outside_limit")
            break
    out.extend(extra)
    return out


@dataclass(frozen=True)
class TripOutcome:
    cancel_ok: bool
    record_ok: bool
    errors: tuple[str, ...]

    @property
    def stop_required(self) -> bool:
        """The halt record is missing: stop; restart is blocked by the run records."""
        return not self.record_ok


class LiveKill:
    def __init__(self, cancel: Callable[[], object], record: Callable[[list[str]], None]):
        self._switch = KillSwitch()
        self._cancel = cancel
        self._record = record
        self._recorded = False
        self._latched = False  # own latch: set before anything that can raise
        self._reasons: list[str] = []

    @property
    def latched(self) -> bool:
        return self._latched or self._switch.tripped

    @property
    def allows_new_orders(self) -> bool:
        return not self.latched

    @property
    def reasons(self) -> list[str]:
        return list(self._reasons)

    def _latch(self, reasons: list[str]) -> list[str]:
        errors = []
        if not self._latched:
            self._latched, self._reasons = True, list(reasons)
        try:
            self._switch.trip(list(reasons))  # its logging may raise; our latch is already set
        except Exception as exc:  # noqa: BLE001
            errors.append(f"switch_trip_failed: {type(exc).__name__}")
        return errors

    def restore_latched(self, reasons: list[str]) -> None:
        """Start latched from the journal (an unreleased halt record or an unclean previous run)."""
        self._latch(list(reasons) or ["restored"])
        self._recorded = True

    def trip(self, reasons: list[str]) -> TripOutcome:
        reasons = list(reasons) or ["unspecified"]
        errors = self._latch(reasons)  # (1) latch; no callbacks registered
        cancel_ok = True
        try:
            self._cancel()  # (2) always attempted, also when already latched
        except Exception as exc:  # noqa: BLE001 - a failed cancel must not skip the record
            cancel_ok = False
            errors.append(f"cancel_failed: {type(exc).__name__}")
        record_ok = self._recorded
        if not self._recorded:
            try:
                self._record(list(self._reasons))  # (3)
                self._recorded = record_ok = True
            except Exception as exc:  # noqa: BLE001
                errors.append(f"record_failed: {type(exc).__name__}")
        return TripOutcome(cancel_ok, record_ok, tuple(errors))

    def reset(self, confirm: str, orders_terminal: bool, reconcile_ok: bool) -> None:
        if orders_terminal is not True or reconcile_ok is not True:
            if not isinstance(orders_terminal, bool) or not isinstance(reconcile_ok, bool):
                raise InputError("reset refused: orders_terminal and reconcile_ok must be bools")
        if not orders_terminal:
            raise InputError("reset refused: open strategy orders are not confirmed terminal")
        if not reconcile_ok:
            raise InputError("reset refused: reconciliation has not passed")
        self._switch.reset(confirm)
        self._recorded, self._latched, self._reasons = False, False, []
