"""VT-M60-01: volatility-targeted M60 on KRW-BTC, development-sample implementation check.

Preregistration: docs/research_vt_m60_preregistration.md (FROZEN 2026-12-19, SHA-256 PREREG_SHA256), sections
"전략 정의", "비용과 체결", "비교 기준과 지표" and "개발 표본 구현 확인 계획". This module is the fractional-weight
loop the plan puts in a new module (portfolio.simulate supports weights 0 and 1 only). It reads no provider,
no file and no network; the run script (tools/vt_m60_dev_sample.py) does the I/O.

Scope: the development sample only (bars ending at or before DEV_END = 2024-04-01 00:00 UTC). Every series
handed to `simulate_vt` or `run_dev_sample` is refused (LookAheadError) if any bar starts at or after DEV_END
or ends after it. The validation segment 2024-04-01 .. 2026-10-02 is not computable here. Results are an
implementation check (labels IMPLEMENTATION_CHECK, NOT_A_VERDICT): no PAPER_CANDIDATE / RISK_REVIEW / NOT_MET
label is computed, and return figures are never a reason to change a value or a rule (preregistration).

Strategy (preregistration "전략 정의"; decision for daily bar D at D+1 00:00 UTC + confirm delay from an AsOfView):
  signal      strategy.decide(M60): 1 if C_D > C_{D-60} (61 contiguous closes), else 0; None = no decision
  sigma_D     sample sd (n - 1) of the 30 daily log returns r_{D-29} .. r_D (31 contiguous closes) * sqrt(365)
  target      w_D = signal * min(1, sigma* / sigma_D); sigma_D = 0 -> 1. sigma* = 20 % (judged), 40 % (reported)
  missing     signal None, or signal 1 with an incomplete 30-return window -> no weight change that day (counted)
Rebalancing (decision D3): current weight w = BTC value / equity at the daily close C_D (the last confirmed price
at the decision; no later price). Trade to the target when the signal turns 0 (sell everything), when entering
from cash (BTC value below the minimum order counts as cash), or when |target - w| >= 10 %p. A buy spends
target * E - Q * P (fee included, capped at the cash) at the fill price P with E = cash + Q * P; a sell sells
(Q * P - target * E) / P. Orders below 5,000 KRW (fee-excluded exchanged amount, order_rules) are refused and
counted; quantities are floored to QTY_STEP (UNCONFIRMED model assumption, as in EXPLORE-1M-01).
Fills (preregistration "체결 규칙"): execution.SCENARIOS E0 (judged), E1 and E2 (stress) with the v0.6 6.3
substitution; an order whose fill bar is missing is dropped (no pending order: the next decision recomputes).
After the last signal day E the open position is sold at R(E + 1) (virtual exit, v0.6 8.1); the run starts in
cash at the first signal day F (virtual entry). Costs: execution.prereg_costs (fee f, kappa of the scenario,
iota(C)); every leg multiplies its traded value by (1 - f)(1 - kappa - iota) (costs.CostModel, "inclusive").

Benchmarks ("비교 기준과 지표"): B2 hold = fixed weight 1 (one entry, one exit), B3 cash = 0, B5 = fixed weight
equal to the mean daily weight of the VT-M60 run of the same cell with the same band and costs, M60 = unit
weight on the same signal (no volatility scaling).

Break-even fee f*: the symmetric one-way fee at which the net log return of the run is 0, with kappa, iota,
scenario and target weights fixed, found by bisection over full re-runs (cost_analysis.break_even_fee assumes
whole round trips of a 0/1 position and does not apply to partial rebalancing legs; see break_even_fee_vt).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Any

from moneylab.backtest.costs import BP, PRECISION, CostModel
from moneylab.backtest.data import CONFIRM_DELAY, AsOfView, BarSeries, DataIntegrityError, LookAheadError
from moneylab.backtest.execution import SCENARIOS, find_fill, prereg_costs
from moneylab.backtest.ledger import DailyRow, Ledger
from moneylab.backtest.order_rules import (
    DOC_PUBLIC,
    UNCONFIRMED,
    OrderRules,
    RuleValue,
    plan_buy,
    plan_sell,
)
from moneylab.backtest.performance import max_drawdown_log, value
from moneylab.backtest.strategy import RULES, decide
from moneylab.backtest.yearly import yearly_report
from moneylab.domain.bars import NOT_EVIDENCE, Bar, utc_iso

STUDY_ID = "VT-M60-01"
SCHEMA = "moneylab.vt_m60.dev_sample/1"
PREREG_PATH = "docs/research_vt_m60_preregistration.md"
PREREG_SHA256 = "a22b9e01206e60c243b1e7ed937fd20b79a3ee9a5fbecd0bd8603529b1240249"
MARKET = "KRW-BTC"
DEV_END = datetime(2024, 4, 1, tzinfo=UTC)  # first instant outside the development sample (validation start)
PULL_RANGE = ("2017-01-01T00:00:00Z", "2024-04-01T00:00:00Z")
# Preregistration "개발 표본 구현 확인 계획" 5: the two existing pulls; pull.json SHA-256 values approved for
# ECON-SCREEN-V06-02 and reused by ECON-SCREEN-V06-03-RUN.
APPROVED_PULLS: tuple[tuple[str, str, str], ...] = (
    ("day", "day_KRW-BTC_20261119T190841411418Z", "ec8c774506f9b6969eff8f3aa0e889d999c61f2dda5330073c4bbc06ee229a26"),
    ("hour", "hour_KRW-BTC_20261120T120317568468Z", "b938f2b6bec6e11c83d4ea9b3e819269574a49b9c749aa122861217df1ecc162"),
)

TREND_RULE = RULES["M60"]
VOL_RETURNS = 30
ANNUALIZATION_DAYS = 365
TARGET_VOL_JUDGED = Decimal("0.20")
TARGET_VOL_REPORTED = Decimal("0.40")
TARGET_VOLS = (TARGET_VOL_JUDGED, TARGET_VOL_REPORTED)
WEIGHT_CAP = Decimal(1)
BAND = Decimal("0.10")
FEE_JUDGED_BPS = 25
FEE_SENSITIVITY_BPS = (5, 15)
FEES_BPS = (FEE_JUDGED_BPS, *FEE_SENSITIVITY_BPS)
CAPITAL_JUDGED = Decimal(10_000_000)
CAPITAL_SENSITIVITY = Decimal(1_000_000)
CAPITALS = (CAPITAL_JUDGED, CAPITAL_SENSITIVITY)
SCENARIOS_USED = ("E0", "E1", "E2")
SCENARIO_JUDGED = "E0"
FILL_SUBSTITUTION = "prereg_6_3"
MIN_ORDER_KRW = Decimal(5000)
QTY_STEP = Decimal("0.00000001")
MIN_ORDER_SOURCE = "https://docs.upbit.com/kr/docs/krw-market-info updatedAt 2026-05-04"
QTY_STEP_SOURCE = "no source string given (UNCONFIRMED model assumption, as in EXPLORE-1M-01)"
PRICE_TICK_SOURCE = "https://docs.upbit.com/kr/docs/krw-market-info updatedAt 2026-05-04"
FSTAR_HI_BPS = Decimal(2000)
FSTAR_ITERATIONS = 24

MODES = ("vt", "m60", "fixed")
LABELS_REAL = ("DEVELOPMENT_SAMPLE_L1", "IMPLEMENTATION_CHECK", "NOT_A_VERDICT", "COSTS_ASSUMED", "FEE_UNCONFIRMED",
               "NOT_LIVE_READY")
LABELS_SYNTHETIC = (NOT_EVIDENCE, "IMPLEMENTATION_CHECK", "NOT_A_VERDICT")
DAY = timedelta(days=1)
MINUTE = timedelta(minutes=1)


class VtError(ValueError):
    """The study refuses the input (permit, range, configuration)."""


# --- development-sample guard -------------------------------------------------------------------------

def require_dev_sample(series: Any) -> None:
    """No bar may start at or after DEV_END or end after it (preregistration: validation prices stay closed).
    Typed Any because BarSeries sets interval, market and provenance as untyped slots."""
    for b in series.bars:
        if b.start_utc >= DEV_END or b.end_utc > DEV_END:
            raise LookAheadError(f"{series.interval} bar starting {utc_iso(b.start_utc)} lies outside the "
                                 f"development sample (ends after {utc_iso(DEV_END)})")


# --- permit (procedural consistency check, not authentication, not a security boundary) ------------------

@dataclass(frozen=True)
class VtPermit:
    pulls: tuple[tuple[str, str, str], ...]  # (interval, pull_id, pull.json SHA-256)
    out_root: str
    bars: tuple[tuple[str, str], ...] = ()  # (interval, bars_sha256) after the export
    market: str = MARKET
    requested_range: tuple[str, str] = PULL_RANGE

    def _pull(self, interval: str) -> tuple[str, str] | None:
        for iv, pull_id, sha in self.pulls:
            if iv == interval:
                return pull_id, sha
        return None

    def with_bars(self, day_sha256: str, hour_sha256: str) -> VtPermit:
        return VtPermit(self.pulls, self.out_root, (("day", day_sha256), ("hour", hour_sha256)), self.market,
                        self.requested_range)

    def allows_pull(self, doc: dict[str, Any], pull_json_sha256: str, out_root: Path) -> bool:
        """bar_export.export_bars: may this real pull be exported into out_root?"""
        if not isinstance(doc, dict) or doc.get("provenance") != "real":
            return False
        if self._pull(str(doc.get("interval"))) != (doc.get("pull_id"), pull_json_sha256):
            return False
        if (doc.get("market"), (doc.get("requested_start"), doc.get("requested_end"))) != \
                (self.market, self.requested_range):
            return False
        return Path(out_root).resolve() == Path(self.out_root).resolve()

    def admits_bars_dir(self, manifest: dict[str, Any]) -> bool:
        """bars_io.load_bars: may this real bar directory be loaded?"""
        interval = str(manifest.get("interval"))
        expected = self._pull(interval)
        source = manifest.get("source_pull") or {}
        return (manifest.get("provenance") == "real" and expected is not None
                and source.get("pull_id") == expected[0] and manifest.get("market") == self.market
                and dict(self.bars).get(interval) is not None
                and manifest.get("bars_sha256") == dict(self.bars).get(interval))

    def admits(self, daily: Any, hourly: Any) -> bool:
        """simulate_vt: may these real series be run?"""
        for s in (daily, hourly):
            if s.provenance.kind != "real" or s.market != self.market:
                return False
            if dict(self.bars).get(s.interval) != s.provenance.bars_sha256:
                return False
        return True

    def to_dict(self) -> dict[str, Any]:
        return {"study_id": STUDY_ID, "pulls": [list(p) for p in self.pulls], "out_root": self.out_root,
                "bars": [list(b) for b in self.bars], "market": self.market,
                "requested_range": list(self.requested_range),
                "note": "consistency check only: no approval message is authenticated; not a security boundary"}


def issue_permit(checks: dict[str, dict[str, Any]], out_root: Path,
                 approved: Sequence[tuple[str, str, str]] = APPROVED_PULLS) -> VtPermit:
    """A permit after the pull checks (bar_export.econ_screen_pull_checks) match the approved pulls."""
    pulls = []
    for interval, dir_name, sha in approved:
        c = checks.get(interval)
        if c is None:
            raise VtError(f"no {interval} pull check")
        if c.get("pull_dir_name") != dir_name:
            raise VtError(f"{interval} pull directory {c.get('pull_dir_name')!r} is not the approved {dir_name}")
        if c.get("verify_ok") is not True:
            raise VtError(f"{interval} pull does not pass candles-verify: {c.get('verify_problems')}")
        if c.get("pull_json_sha256") != sha:
            raise VtError(f"{interval} pull.json SHA-256 differs from the approved value")
        if (c.get("interval"), c.get("provenance"), c.get("market")) != (interval, "real", MARKET):
            raise VtError(f"{interval} pull is not a real {MARKET} {interval} pull")
        if (c.get("requested_start"), c.get("requested_end")) != PULL_RANGE:
            raise VtError(f"{interval} pull range differs from {PULL_RANGE}")
        if c.get("at_or_after_requested_end") not in (0, None) or c.get("excluded_out_of_range") not in (0, None):
            raise VtError(f"{interval} pull holds candles at or after its requested end")
        pulls.append((interval, str(c.get("pull_id")), sha))
    return VtPermit(tuple(pulls), str(Path(out_root).resolve()))


def order_rules() -> OrderRules:
    return OrderRules(RuleValue(MIN_ORDER_KRW, DOC_PUBLIC, MIN_ORDER_SOURCE),
                      RuleValue(QTY_STEP, UNCONFIRMED, QTY_STEP_SOURCE),
                      RuleValue(Decimal(1000), DOC_PUBLIC, PRICE_TICK_SOURCE))


# --- target weights ---------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Target:
    day: datetime
    signal: int | None
    sigma: Decimal | None  # annualized, None if not computed
    weight: Decimal | None  # None: no change today (see reason)
    reason: str | None = None


def realized_vol(closes: Sequence[Decimal]) -> Decimal:
    """Sample sd (n - 1) of the log returns of `closes` times sqrt(365)."""
    if len(closes) < 3:
        raise ValueError("need at least 3 closes")
    with localcontext() as ctx:
        ctx.prec = PRECISION
        r = [(b / a).ln() for a, b in zip(closes, closes[1:])]
        m = sum(r, Decimal(0)) / len(r)
        var = sum(((x - m) ** 2 for x in r), Decimal(0)) / (len(r) - 1)
        return var.sqrt() * Decimal(ANNUALIZATION_DAYS).sqrt()


def _contiguous(bars: Sequence[Bar]) -> bool:
    return all(b.start_utc - a.start_utc == DAY for a, b in zip(bars, bars[1:]))


def target_for(view: AsOfView, day: datetime, mode: str, target_vol: Decimal | None) -> Target:
    """Target weight of signal day D from what `view` shows (decision at D+1 00:00 UTC + confirm delay)."""
    sig = decide(TREND_RULE, view, day)
    if sig.value is None:
        return Target(day, None, None, None, sig.reason)
    if sig.value == 0:
        return Target(day, 0, None, Decimal(0))
    if mode == "m60":
        return Target(day, 1, None, WEIGHT_CAP)
    if target_vol is None:
        raise VtError("vt mode needs a target volatility")
    window = view.last(VOL_RETURNS + 1)
    if len(window) < VOL_RETURNS + 1 or window[-1].start_utc != day or not _contiguous(window):
        return Target(day, 1, None, None, "vol_window_incomplete")
    sigma = realized_vol([b.close for b in window])
    if sigma == 0:
        return Target(day, 1, sigma, WEIGHT_CAP)
    with localcontext() as ctx:
        ctx.prec = PRECISION
        return Target(day, 1, sigma, min(WEIGHT_CAP, target_vol / sigma))


def compute_targets(daily: BarSeries, first_day: datetime, last_day: datetime, mode: str,
                    target_vol: Decimal | None = None, fixed_weight: Decimal | None = None,
                    confirm_delay: timedelta = CONFIRM_DELAY) -> list[Target]:
    """Targets of every signal day F..E. They do not depend on costs, so one list serves every cost cell."""
    if mode not in MODES:
        raise VtError(f"mode must be one of {MODES}")
    out = []
    g_end = last_day + 3 * DAY
    day = first_day
    while day <= last_day:
        if mode == "fixed":
            if fixed_weight is None or not Decimal(0) <= fixed_weight <= WEIGHT_CAP:
                raise VtError("fixed mode needs a weight in [0, 1]")
            out.append(Target(day, None, None, fixed_weight))
        else:
            view = AsOfView(daily, day + DAY + confirm_delay, horizon=g_end, confirm_delay=confirm_delay)
            out.append(target_for(view, day, mode, target_vol))
        day += DAY
    return out


def rebalance_side(target: Decimal, current: Decimal, in_cash: bool) -> str | None:
    """Decision D3: sell all on target 0, enter from cash, else trade only when |target - current| >= BAND."""
    if target == 0:
        return None if in_cash else "sell"
    if in_cash:
        return "buy"
    diff = target - current
    if abs(diff) >= BAND:
        return "buy" if diff > 0 else "sell"
    return None


# --- the loop -----------------------------------------------------------------------------------------

@dataclass(frozen=True)
class VtConfig:
    first_day: datetime
    last_day: datetime
    initial_cash: Decimal
    costs: CostModel
    scenario: str = SCENARIO_JUDGED
    confirm_delay: timedelta = CONFIRM_DELAY

    def __post_init__(self) -> None:
        for name in ("first_day", "last_day"):
            t = getattr(self, name)
            if t.tzinfo is None or t.utcoffset() != timedelta(0) or t.hour or t.minute or t.second or t.microsecond:
                raise VtError(f"{name} must be 00:00 UTC")
        if self.last_day < self.first_day:
            raise VtError("last_day is before first_day")
        if self.scenario not in SCENARIOS_USED:
            raise VtError(f"scenario must be one of {SCENARIOS_USED}")
        if not isinstance(self.initial_cash, Decimal) or self.initial_cash <= 0:
            raise VtError("initial_cash must be a positive Decimal")

    @property
    def g_end(self) -> datetime:
        return self.last_day + 3 * DAY


@dataclass
class DayRecord:
    day: datetime
    ref_time: datetime
    target: str | None
    weight_before: str  # at the decision (daily close C_D)
    side: str | None
    outcome: str  # no_trade / filled / refused:<reason> / fill_bar_missing / missing:<reason> / virtual_exit
    weight_after: str  # at the reference time valuation


@dataclass
class VtRun:
    config: VtConfig
    ledger: Ledger
    days: list[DayRecord] = field(default_factory=list)


def _check_inputs(daily: Any, hourly: Any, permit: Any) -> None:  # BarSeries (untyped slots)
    if daily.interval != "day" or hourly.interval != "hour" or daily.market != hourly.market:
        raise DataIntegrityError("need daily and hourly series of one market")
    kinds = {daily.provenance.kind, hourly.provenance.kind}
    if kinds == {"real"}:
        if permit is None or not permit.admits(daily, hourly):
            raise DataIntegrityError("real bars need a VT-M60 permit that admits exactly these series")
    elif kinds != {"synthetic"}:
        raise DataIntegrityError(f"only synthetic bars, or real bars with a permit, are accepted; got {sorted(kinds)}")
    daily.verify()
    hourly.verify()
    require_dev_sample(daily)
    require_dev_sample(hourly)


def simulate_vt(daily: BarSeries, hourly: BarSeries, cfg: VtConfig, targets: Sequence[Target], *,
                permit: Any = None, rules: OrderRules | None = None) -> VtRun:
    """Run one cell over F..E plus the virtual exit at R(E + 1). `targets` from compute_targets(F, E)."""
    with localcontext() as ctx:
        ctx.prec = PRECISION
        return _simulate(daily, hourly, cfg, targets, permit, rules or order_rules())


def _simulate(daily: BarSeries, hourly: BarSeries, cfg: VtConfig, targets: Sequence[Target], permit: Any,
              rules: OrderRules) -> VtRun:
    _check_inputs(daily, hourly, permit)
    n_days = (cfg.last_day - cfg.first_day) // DAY + 1
    if len(targets) != n_days or any(t.day != cfg.first_day + i * DAY for i, t in enumerate(targets)):
        raise VtError("targets must cover first_day..last_day in order")
    spec = SCENARIOS[cfg.scenario]
    g_end = cfg.g_end
    valuation_end = spec.ref_time(cfg.last_day + DAY)
    if valuation_end > g_end or hourly.last_end < valuation_end:
        raise DataIntegrityError(f"hourly bars end at {utc_iso(hourly.last_end)}, before the valuation end "
                                 f"{utc_iso(valuation_end)}")
    ledger = Ledger(cfg.initial_cash)
    run = VtRun(cfg, ledger)
    cash, qty = cfg.initial_cash, Decimal(0)
    last_price: Decimal | None = None

    def bounded(t: datetime, what: str) -> None:
        if t > g_end:
            raise LookAheadError(f"{what} at {utc_iso(t)} is after G_end {utc_iso(g_end)}")

    final = cfg.last_day + DAY
    day = cfg.first_day
    while day <= final:
        last_step = day == final
        decided_at = day + DAY + cfg.confirm_delay
        next_decision = decided_at + DAY
        order_time = spec.order_time(day)
        ref_time = spec.ref_time(day)
        bounded(decided_at, "decision time")

        val_bar = hourly.last_ended_by(ref_time)
        if val_bar is not None:
            bounded(val_bar.end_utc, "valuation bar")
            price: Decimal | None = val_bar.close
            source = "ref_close" if val_bar.end_utc == ref_time else "last_close"
        else:
            price, source = last_price, "carried"

        # Current weight at the decision: daily close of D (confirmed before decided_at), else last valuation.
        d_bar = daily.at_start(day)
        p_dec = d_bar.close if d_bar is not None and d_bar.end_utc + cfg.confirm_delay <= decided_at else last_price
        if p_dec is None:
            w_cur, in_cash = Decimal(0), True
        else:
            eq = cash + qty * p_dec
            w_cur = qty * p_dec / eq if eq > 0 else Decimal(0)
            in_cash = qty * p_dec < MIN_ORDER_KRW

        if last_step:
            tgt: Decimal | None = Decimal(0)
            tgt_obj = None
        else:
            tgt_obj = targets[(day - cfg.first_day) // DAY]
            tgt = tgt_obj.weight
        side = None if tgt is None else rebalance_side(tgt, w_cur, in_cash)
        if last_step and qty > 0:
            side = "sell"
        outcome = ("missing:" + str(tgt_obj.reason)) if (tgt is None and tgt_obj is not None) else "no_trade"

        pending_trade: tuple[Any, datetime, datetime, str] | None = None
        if side is not None and tgt is not None:
            found = find_fill(spec, daily, hourly, day, side, next_decision, "none" if last_step else FILL_SUBSTITUTION)
            fill: tuple[Decimal, datetime, datetime, str] | None = None
            if found is not None:
                bounded(found.fill_time, "fill bar")
                fill = (found.price, found.fill_time, found.bar_start, found.kind)
            elif last_step and price is not None:
                fill = (price, ref_time, val_bar.start_utc if val_bar is not None else ref_time, "virtual_fallback")
            if fill is None:
                outcome = "fill_bar_missing"
            else:
                p_fill = fill[0]
                equity_f = cash + qty * p_fill
                if side == "buy":
                    spend = min(cash, tgt * equity_f - qty * p_fill)
                    bplan = plan_buy(spend if spend > 0 else Decimal(0), p_fill, cfg.costs, rules)
                    leg, refused = bplan.leg, bplan.refused
                else:
                    q_sell = qty if tgt == 0 else min(qty, (qty * p_fill - tgt * equity_f) / p_fill)
                    splan = plan_sell(q_sell if q_sell > 0 else Decimal(0), p_fill, cfg.costs, rules)
                    leg, refused = splan.leg, splan.refused
                if leg is None:
                    outcome = f"refused:{refused}"
                else:
                    pending_trade = (leg, fill[1], fill[2], fill[3])
                    outcome = "virtual_exit" if last_step else "filled"

        def book(trade: tuple[Any, datetime, datetime, str]) -> None:
            nonlocal cash, qty
            leg, fill_time, bar_start, kind = trade
            row = ledger.add_trade(leg=leg, day=day, signal_time=decided_at,
                                   order_time=min(order_time, fill_time - MINUTE), fill_time=fill_time,
                                   fill_bar_start=bar_start, cash_before=cash, qty_before=qty, virtual=last_step,
                                   scenario=spec.name, fill_kind=kind)
            cash, qty = row.cash_after, row.qty_after

        equity_before = cash + qty * price if price is not None else cash
        if pending_trade is not None and pending_trade[1] <= ref_time:
            book(pending_trade)
            pending_trade = None
        w_after = "0"
        if price is not None:
            equity = cash + qty * price
            ledger.add_daily(DailyRow(ref_time, price, source, 1 if qty > 0 else 0, cash, qty, equity_before, equity))
            last_price = price
            w_after = str(qty * price / equity) if equity > 0 else "0"
        if pending_trade is not None:
            book(pending_trade)  # substituted fill after the reference time
        run.days.append(DayRecord(day, ref_time, None if tgt is None else str(tgt), str(w_cur), side, outcome, w_after))
        day += DAY

    ledger.verify()
    return run


# --- metrics --------------------------------------------------------------------------------------------

def equity_path(run: VtRun) -> tuple[list[datetime], list[float]]:
    """Reference times and equity levels: the initial cash one day before R(F), then each daily valuation."""
    led = run.ledger
    if not led.daily:
        raise VtError("no daily valuation")
    times = [led.daily[0].ref_time - DAY] + [d.ref_time for d in led.daily]
    levels = [float(run.config.initial_cash)] + [float(d.equity) for d in led.daily]
    return times, levels


def log_returns(levels: Sequence[float]) -> list[float]:
    return [math.log(b / a) for a, b in zip(levels, levels[1:])]


def drawdown_episodes(times: Sequence[datetime], levels: Sequence[float], top: int = 3) -> list[dict[str, Any]]:
    """Peak-to-trough episodes of the daily level, deepest first; recovery = first level >= the peak."""
    episodes: list[dict[str, Any]] = []
    peak_i = 0
    i = 1
    n = len(levels)
    while i < n:
        if levels[i] >= levels[peak_i]:
            peak_i = i
            i += 1
            continue
        trough_i = i
        j = i
        while j < n and levels[j] < levels[peak_i]:
            if levels[j] < levels[trough_i]:
                trough_i = j
            j += 1
        rec = j if j < n else None
        episodes.append({
            "depth": 1 - levels[trough_i] / levels[peak_i],
            "peak": utc_iso(times[peak_i]), "trough": utc_iso(times[trough_i]),
            "recovery": utc_iso(times[rec]) if rec is not None else None,
            "days_peak_to_trough": (times[trough_i] - times[peak_i]).days,
            "days_trough_to_recovery": (times[rec] - times[trough_i]).days if rec is not None else None,
            "recovered": rec is not None,
        })
        if rec is None:
            break
        peak_i = rec
        i = rec + 1
    episodes.sort(key=lambda e: -e["depth"])
    return episodes[:top]


def intraday_mdd(run: VtRun, hourly: BarSeries) -> float:
    """Drawdown from the running daily peak to the low of every hourly bar inside a held interval."""
    led = run.ledger
    times, levels = equity_path(run)
    peak = levels[0]
    worst = 0.0
    for i, d in enumerate(led.daily):
        lo_level = float(d.equity)
        if i > 0:
            prev = led.daily[i - 1]
            if prev.quantity > 0:
                t = prev.ref_time
                bar = hourly.first_starting_at_or_after(t)
                while bar is not None and bar.end_utc <= d.ref_time:
                    lo_level = min(lo_level, float(prev.cash + prev.quantity * bar.low))
                    bar = hourly.first_starting_at_or_after(bar.end_utc)
        worst = max(worst, 1 - lo_level / peak)
        peak = max(peak, float(d.equity))
    return worst


def describe(run: VtRun, hourly: BarSeries | None = None) -> dict[str, Any]:
    led = run.ledger
    times, levels = equity_path(run)
    r = log_returns(levels)
    t_days = float(len(r))
    scale = ANNUALIZATION_DAYS / t_days
    weights = [float(d.quantity * d.price / d.equity) if d.equity > 0 else 0.0 for d in led.daily]
    held = [d.quantity * d.price >= MIN_ORDER_KRW for d in led.daily]
    mean_equity = sum(levels[1:]) / len(levels[1:])
    trades = [t for t in led.trades if not t.virtual]
    notional = sum(float(t.quantity * t.ref_price) for t in led.trades)
    fees = sum(float(t.fee) for t in led.trades)
    slip = sum(float(t.slippage_cost) for t in led.trades)
    impact = sum(float(t.impact_cost) for t in led.trades)
    ann_net = scale * sum(r)
    mdd = max_drawdown_log(r)["value"]
    outcomes: dict[str, int] = {}
    for rec in run.days:
        outcomes[rec.outcome] = outcomes.get(rec.outcome, 0) + 1
    out: dict[str, Any] = {
        "first_ref": utc_iso(times[1]), "last_ref": utc_iso(times[-1]), "n_returns": len(r),
        "annualized_net_log_return": value(ann_net),
        "total_return": value(math.expm1(sum(r))),
        "final_equity_krw": str(led.daily[-1].equity),
        "daily_mdd": value(mdd),
        "calmar": value(ann_net / mdd) if mdd else value(None, "zero_drawdown"),
        "top_drawdowns": drawdown_episodes(times, levels),
        "mean_weight": value(sum(weights) / len(weights)),
        "max_weight": value(max(weights)),
        "held_day_fraction": value(sum(held) / len(held)),
        "rebalances": len(trades),
        "legs_including_virtual_exit": len(led.trades),
        "annual_turnover": value(notional / mean_equity * scale),
        "costs_krw": {"fee": fees, "slippage": slip, "impact": impact},
        "annual_cost_burden": value((fees + slip + impact) / mean_equity * scale),
        "day_outcomes": dict(sorted(outcomes.items())),
        "yearly": yearly_report(times, r),
    }
    if hourly is not None:
        out["intraday_mdd_reference"] = value(intraday_mdd(run, hourly))
    return out


def net_log_return(run: VtRun) -> float:
    _, levels = equity_path(run)
    return math.log(levels[-1] / levels[0])


def costs_with_fee(base: CostModel, fee_bps: Decimal) -> CostModel:
    return CostModel(fee_bps, fee_bps, base.slippage_bps, impact_bps=base.impact_bps, fee_basis=base.fee_basis)


def break_even_fee_vt(rerun: Callable[[CostModel], VtRun], base: CostModel) -> dict[str, Any]:
    """f*: symmetric one-way fee with net log return 0 (bisection on full re-runs; kappa, iota fixed)."""
    net0 = net_log_return(rerun(costs_with_fee(base, Decimal(0))))
    if net0 <= 0:
        return value(None, "net_nonpositive_at_zero_fee", value_bps=None, net_at_zero_fee=net0)
    hi = FSTAR_HI_BPS
    if net_log_return(rerun(costs_with_fee(base, hi))) > 0:
        return value(None, f"above_{hi}_bp", value_bps=None, net_at_zero_fee=net0)
    lo = Decimal(0)
    for _ in range(FSTAR_ITERATIONS):
        mid = (lo + hi) / 2
        if net_log_return(rerun(costs_with_fee(base, mid))) > 0:
            lo = mid
        else:
            hi = mid
    f_bps = float((lo + hi) / 2)
    return value(f_bps / float(BP), value_bps=f_bps, net_at_zero_fee=net0, method="bisection",
                 iterations=FSTAR_ITERATIONS, kappa_bps=str(base.slippage_bps), impact_bps=str(base.impact_bps))


# --- the development-sample run ----------------------------------------------------------------------------

def sample_days(daily: BarSeries) -> tuple[datetime, datetime]:
    """F = first daily bar + 60 days (first day with 61 closes); E = DEV_END - 3 days (G_end = DEV_END)."""
    first = daily.first_start + TREND_RULE.length * DAY
    last = DEV_END - 3 * DAY
    if last < first:
        raise VtError("the development sample is too short")
    return first, last


def run_dev_sample(daily: Any, hourly: Any, *, permit: Any = None,  # BarSeries (untyped slots)
                   progress: Callable[[str], None] | None = None) -> dict[str, Any]:
    """The full grid: sigma* {20, 40} % x fee {25, 5, 15} bp x E0/E1/E2 x C {10M, 1M} KRW, benchmarks B2, B3, B5,
    M60 and f* per (sigma*, scenario, capital). Implementation check only: no verdict."""
    _check_inputs(daily, hourly, permit)
    real = daily.provenance.kind == "real"
    first, last = sample_days(daily)
    note = progress or (lambda _msg: None)
    tgt_cache: dict[str, list[Target]] = {}

    def targets(key: str, mode: str, vol: Decimal | None = None, w: Decimal | None = None) -> list[Target]:
        if key not in tgt_cache:
            tgt_cache[key] = compute_targets(daily, first, last, mode, vol, w)
        return tgt_cache[key]

    def cell(costs: CostModel, scenario: str, capital: Decimal, tg: list[Target]) -> VtRun:
        return simulate_vt(daily, hourly, VtConfig(first, last, capital, costs, scenario), tg, permit=permit)

    def rerun_for(scenario: str, capital: Decimal, tg: list[Target]) -> Callable[[CostModel], VtRun]:
        def rerun(costs: CostModel) -> VtRun:
            return cell(costs, scenario, capital, tg)
        return rerun

    vt_targets = {str(v): targets(f"vt{v}", "vt", v) for v in TARGET_VOLS}
    m60_targets = targets("m60", "m60")
    hold_targets = targets("hold", "fixed", None, WEIGHT_CAP)
    missing = {k: sum(1 for t in tg if t.weight is None) for k, tg in vt_targets.items()}
    reasons: dict[str, dict[str, int]] = {}
    for k, tg in vt_targets.items():
        acc: dict[str, int] = {}
        for t in tg:
            if t.weight is None:
                acc[str(t.reason)] = acc.get(str(t.reason), 0) + 1
        reasons[k] = acc

    cells = []
    for vol in TARGET_VOLS:
        for scenario in SCENARIOS_USED:
            for capital in CAPITALS:
                for fee in FEES_BPS:
                    costs, verified = prereg_costs(fee, scenario, capital)
                    note(f"sigma*={vol} {scenario} C={capital} fee={fee}")
                    vt_run = cell(costs, scenario, capital, vt_targets[str(vol)])
                    vt_desc = describe(vt_run, hourly)
                    w_mean = Decimal(repr(vt_desc["mean_weight"]["value"])).quantize(Decimal("0.000001"))
                    b5 = describe(cell(costs, scenario, capital, targets(f"fixed{w_mean}", "fixed", None, w_mean)))
                    b2 = describe(cell(costs, scenario, capital, hold_targets))
                    m60 = describe(cell(costs, scenario, capital, m60_targets))
                    cells.append({
                        "sigma_target": str(vol), "judged_sigma": vol == TARGET_VOL_JUDGED, "scenario": scenario,
                        "capital_krw": str(capital), "fee_bps": fee, "judged_cell": (
                            vol == TARGET_VOL_JUDGED and scenario == SCENARIO_JUDGED and fee == FEE_JUDGED_BPS
                            and capital == CAPITAL_JUDGED),
                        "costs": costs.to_dict(), "capacity_verified": verified,
                        "vt_m60": vt_desc, "b5_fixed_weight": {"weight": str(w_mean), **b5},
                        "b2_hold": b2, "b3_cash": {"annualized_net_log_return": value(0.0)}, "m60_unit": m60,
                    })
    fstar = []
    for vol in TARGET_VOLS:
        for scenario in SCENARIOS_USED:
            for capital in CAPITALS:
                base, _ = prereg_costs(FEE_JUDGED_BPS, scenario, capital)
                note(f"f* sigma*={vol} {scenario} C={capital}")
                fstar.append({"sigma_target": str(vol), "scenario": scenario, "capital_krw": str(capital),
                              "break_even_fee": break_even_fee_vt(rerun_for(scenario, capital, vt_targets[str(vol)]),
                                                                  base)})
    return {
        "schema": SCHEMA, "study_id": STUDY_ID, "prereg": {"path": PREREG_PATH, "sha256": PREREG_SHA256},
        "labels": list(LABELS_REAL if real else LABELS_SYNTHETIC),
        "note": "development-sample implementation check (L1, prices already known); not a verdict. "
                "Return figures are not a reason to change any value or rule.",
        "sample": {"first_signal_day": utc_iso(first), "last_signal_day": utc_iso(last),
                   "g_end": utc_iso(last + 3 * DAY), "dev_end": utc_iso(DEV_END),
                   "daily_bars": len(daily), "hourly_bars": len(hourly),
                   "daily_last_end": utc_iso(daily.last_end), "hourly_last_end": utc_iso(hourly.last_end)},
        "inputs": {s.interval: {"kind": s.provenance.kind, "description": s.provenance.description,
                                "bars_sha256": s.provenance.bars_sha256} for s in (daily, hourly)},
        "permit": permit.to_dict() if permit is not None else None,
        "constants": {"vol_returns": VOL_RETURNS, "band": str(BAND), "weight_cap": str(WEIGHT_CAP),
                      "min_order_krw": str(MIN_ORDER_KRW), "qty_step": str(QTY_STEP),
                      "fill_substitution": FILL_SUBSTITUTION, "fees_bps": list(FEES_BPS),
                      "capitals_krw": [str(c) for c in CAPITALS], "scenarios": list(SCENARIOS_USED),
                      "target_vols": [str(v) for v in TARGET_VOLS]},
        "missing_target_days": missing, "missing_target_reasons": reasons,
        "cells": cells, "break_even_fee": fstar,
    }
