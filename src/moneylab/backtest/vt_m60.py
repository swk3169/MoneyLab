"""VT-M60-01: volatility-targeted M60 on KRW-BTC, development-sample implementation check and the one judgment run.

Preregistration: docs/research_vt_m60_preregistration.md (FROZEN 2026-12-19, SHA-256 PREREG_SHA256), sections
"전략 정의", "비용과 체결", "비교 기준과 지표" and "개발 표본 구현 확인 계획". This module is the fractional-weight
loop the plan puts in a new module (portfolio.simulate supports weights 0 and 1 only). It reads no provider,
no file and no network; the run script (tools/vt_m60_dev_sample.py) does the I/O.

Scope: the development sample only (bars ending at or before DEV_END = 2024-04-01 00:00 UTC). Every series
handed to `simulate_vt` or `run_dev_sample` is refused (LookAheadError) if any bar starts at or after DEV_END
or ends after it. Development results are an implementation check (labels IMPLEMENTATION_CHECK, NOT_A_VERDICT):
no PAPER_CANDIDATE / RISK_REVIEW / NOT_MET label is computed, and return figures are never a reason to change a
value or a rule (preregistration).

Judgment run (preregistration step 6, `run_judgment`): the validation window 2024-04-01 .. 2026-10-02. Every
series must end by JUDGMENT_END = 2026-10-03 00:00 UTC (the excluded window is refused). Signal days
JUDGMENT_FIRST_DAY = 2024-03-31 (daily candle closes 2024-04-01 00:00, confirmed decision 00:02, E0 order 00:59,
fill/reference 01:00: the first fill is in the window; lookback from the
development pull, preregistration "구간 경계") .. JUDGMENT_LAST_DAY = 2026-09-30 (virtual exit at the E0 time of
2026-10-02, G_end = JUDGMENT_END). `judgment_verdict` applies P1..P4 and NOT_EVALUABLE ("통과·실패 기준").

Strategy (preregistration "전략 정의"; decision for daily bar D at D+1 00:00 UTC + confirm delay from an AsOfView):
  signal      strategy.decide(M60): 1 if C_D > C_{D-60} (61 contiguous closes), else 0; None = no decision
  sigma_D     sample sd (n - 1) of the 30 daily log returns r_{D-29} .. r_D (31 contiguous closes) * sqrt(365)
  target      w_D = signal * min(1, sigma* / sigma_D); sigma_D = 0 -> 1. sigma* = 20 % (judged), 40 % (reported)
  missing     signal None, or signal 1 with an incomplete 30-return window -> no weight change that day (counted)
Interpretation notes (user decision 2026-12-20 on review 1; docs/research_vt_m60_impl_notes.md; the verdict
rules are unchanged, the reading follows the preregistration's "no future information" intent):
  1 Decision price. The current weight and the order (buy: KRW amount, sell: BTC quantity) are computed at the
    decision price C_D, the daily close known at the decision. The fill price p_fill only executes the fixed
    order (quantity bought, cash, fees). The minimum order is checked once, at C_D when the order is placed;
    at the fill a buy keeps its KRW notional (quantity = notional / fill price, floored to the step) and is
    not checked against the minimum again (user decision on review 2 MAJOR-07).
  2 Measurement clock. Every metric of every scenario is measured at the E0 reference time (01:00 UTC of D+1).
    E1 (02:00) and E2 (D+2 00:00) fills are booked between two measurement times; the virtual exit of every
    scenario is at the last measurement time M(E + 1) with the E0 fill bar and the scenario's costs.
  3 Missing fill. With no v0.6 6.3 substitute (next hourly close before the next decision) the order is not
    dropped: it stays pending and fills at the scenario's next reference close (the next day's scheduled
    fill bar, again with substitution). A pending order is withdrawn when the next decision wants the current
    holding or the other side, and at the virtual exit.
Rebalancing (decision D3): trade to the target when the signal turns 0 (sell everything), when entering from
cash (BTC value at C_D below the 5,000 KRW minimum order counts as cash: it cannot be sold; user
decision on review 4 MAJOR-13), or when |target - w| >= 10 %p, w at the decision
price. A buy spends target * E - Q * C_D (fee included, capped at the cash) with E = cash + Q * C_D; a sell
sells (Q * C_D - target * E) / C_D, floored to QTY_STEP (UNCONFIRMED model assumption, as in EXPLORE-1M-01).
Orders below 5,000 KRW (fee-excluded exchanged amount, order_rules) are refused and counted.
Fills (preregistration "체결 규칙"): execution.SCENARIOS E0 (judged), E1 and E2 (stress). The run starts in cash
at the first signal day F (virtual entry) and sells everything at M(E + 1) (virtual exit, v0.6 8.1). A virtual
exit that order_rules refuses (below the minimum) is not silent: VtRun.terminal is UNLIQUIDATED and every
report carries it. A missing final E0 fill bar fails closed: VtRun.terminal is EXIT_BAR_MISSING (no earlier
close is used as the exit price), also in cash and when the hourly bars end early. The virtual exit
checks the minimum once, at the decision price (as every order). f* needs LIQUIDATED re-runs only where they
determine the crossing (FSTAR_LIQUIDATION_RULE). Costs: execution.prereg_costs (fee f, kappa of the scenario, iota(C)); every leg multiplies
its traded value by (1 - f)(1 - kappa - iota) (costs.CostModel, "inclusive").
Day outcomes: no_trade, missing:<reason>, refused:<reason> (at the decision), filled, fill_pending,
pending_kept, filled_carried, fill_refused:<reason>, virtual_exit, virtual_exit_refused:<reason>.

Benchmarks ("비교 기준과 지표"): B2 hold = fixed weight 1 (one entry, one exit), B3 cash = 0, B5 = fixed weight
equal to the mean daily weight of the VT-M60 run of the same cell with the same band and costs, M60 = unit
weight on the same signal (no volatility scaling).

Break-even fee f*: the symmetric one-way fee at which the net log return of the run is 0, with kappa, iota,
scenario and target weights fixed, over full re-runs (cost_analysis.break_even_fee assumes whole round trips of
a 0/1 position and does not apply to partial rebalancing legs). A 50 bp grid checks sign changes and
monotonicity, bisection refines the first crossing, the net at the returned fee must be within
FSTAR_RESIDUAL_TOL of 0, and the root is classified (see break_even_fee_curve). The grid can miss a crossing
pair between two grid points (FSTAR_GRID_CAVEAT).
Quality: ECON-SCREEN-V06-03 Q1..Q7 with locked thresholds and a 60-day warmup (quality_spec).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Any

from moneylab.backtest.costs import BP, PRECISION, CostModel, LegCost
from moneylab.backtest.data import CONFIRM_DELAY, AsOfView, BarSeries, DataIntegrityError, LookAheadError
from moneylab.backtest.econ_screen import LOCKED_SPEC, ScreenSpec
from moneylab.backtest.execution import SCENARIOS, find_fill, prereg_costs
from moneylab.backtest.ledger import DailyRow, Ledger, UnfilledRow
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
SCHEMA_JUDGMENT = "moneylab.vt_m60.judgment/1"
PREREG_PATH = "docs/research_vt_m60_preregistration.md"
PREREG_SHA256 = "a22b9e01206e60c243b1e7ed937fd20b79a3ee9a5fbecd0bd8603529b1240249"
MARKET = "KRW-BTC"
DEV_END = datetime(2024, 4, 1, tzinfo=UTC)  # first instant outside the development sample (validation start)
PULL_RANGE = ("2017-01-01T00:00:00Z", "2024-04-01T00:00:00Z")
JUDGMENT_END = datetime(2026, 10, 3, tzinfo=UTC)  # exclusive end of the validation window (excluded window starts)
JUDGMENT_FIRST_DAY = datetime(2024, 3, 31, tzinfo=UTC)  # decided 2024-04-01 00:02 UTC, first fill in the window
JUDGMENT_LAST_DAY = datetime(2026, 9, 30, tzinfo=UTC)  # = JUDGMENT_END - 3 days (G_end = JUDGMENT_END)
JUDGMENT_RANGE = ("2024-04-01T00:00:00Z", "2026-10-03T00:00:00Z")  # requested range of the two step-5 pulls
SAMPLE_ENDS = (DEV_END, JUDGMENT_END)
# Preregistration step 5: the two live pulls of 2026-12-20 approved by the user (pull.json SHA-256 as saved;
# candles-verify ok, Q1..Q7 PASS on branch agent/vt-m60-judgment-data).
JUDGMENT_PULLS: tuple[tuple[str, str, str], ...] = (
    ("day", "day_KRW-BTC_20261220T064540785397Z", "707b08ae0ee9d7d8ebaebcbcccd5a102bf6f34d805e37daf7dc29c3cb4be693d"),
    ("hour", "hour_KRW-BTC_20261220T064552120947Z", "10fc0e9454a72459e2146894e33c0f3ac30b89f08c2859f91f003a849044b1b7"),
)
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
FSTAR_GRID_STEP_BPS = Decimal(50)
FSTAR_ITERATIONS = 24
FSTAR_MONOTONE_TOL = 1e-6  # net log return may rise this much between grid points (quantity-step noise)
FSTAR_JUMP_TOL = 1e-4  # |net(lo) - net(hi)| above this at the final bracket is a jump, not a continuous root
MEASURE = SCENARIOS["E0"]  # common measurement clock (preregistration "E0 기준 시각(01:00 UTC)으로 잰다")
QUALITY_WARMUP_DAYS = 60  # = M60 lookback; first signal day of VT-M60
TERMINAL_LIQUIDATED = "LIQUIDATED"
TERMINAL_UNLIQUIDATED = "UNLIQUIDATED"  # the virtual exit sale was refused (minimum order)
TERMINAL_EXIT_BAR_MISSING = "EXIT_BAR_MISSING"  # the final E0 fill bar is absent (fail closed, MINOR-06)
FSTAR_RESIDUAL_TOL = 1e-6  # |net(f*)| at the returned fee; above it the crossing is a jump, not a root
INTERPRETATION_NOTES = (
    "1 decision price: current weight and order size (buy KRW, sell quantity) at C_D; minimum order checked "
    "once at C_D; p_fill only executes (buy quantity = KRW notional / p_fill, no second minimum check)",
    "2 measurement clock: all metrics of E0, E1, E2 at the E0 reference time 01:00 UTC; virtual exit at M(E+1)",
    "3 missing fill: no 6.3 substitute -> order pending, filled at the scenario's next reference close",
)

MODES = ("vt", "m60", "fixed")
LABELS_REAL = ("DEVELOPMENT_SAMPLE_L1", "IMPLEMENTATION_CHECK", "NOT_A_VERDICT", "COSTS_ASSUMED", "FEE_UNCONFIRMED",
               "NOT_LIVE_READY")
LABELS_SYNTHETIC = (NOT_EVIDENCE, "IMPLEMENTATION_CHECK", "NOT_A_VERDICT")
LABELS_JUDGMENT = ("VALIDATION_WINDOW_L2", "ONE_TIME_JUDGMENT", "COSTS_ASSUMED", "FEE_UNCONFIRMED", "NOT_LIVE_READY")
LABELS_JUDGMENT_SYNTHETIC = (NOT_EVIDENCE, "IMPLEMENTATION_CHECK", "NOT_A_VERDICT")
# Preregistration "통과·실패 기준" (sigma* 20 %, 25 bp, C = 10M KRW).
P3_MDD_MAX = 0.20
RISK_REVIEW_MDD_MAX = 0.30
P4_FEE_MULTIPLE = 2
NOT_EVALUABLE_HELD_FRACTION = 0.10
NOT_EVALUABLE_MIN_REBALANCES = 10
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


def require_sample_end(series: Any, sample_end: datetime) -> None:
    """DEV_END: require_dev_sample. JUDGMENT_END: no bar may start at or after it or end after it (the excluded
    window 2026-10-03 .. is never read). Any other end is refused."""
    if sample_end == DEV_END:
        require_dev_sample(series)
        return
    if sample_end != JUDGMENT_END:
        raise VtError(f"sample end {utc_iso(sample_end)} is not one of {[utc_iso(e) for e in SAMPLE_ENDS]}")
    for b in series.bars:
        if b.start_utc >= JUDGMENT_END or b.end_utc > JUDGMENT_END:
            raise LookAheadError(f"{series.interval} bar starting {utc_iso(b.start_utc)} lies outside the "
                                 f"validation window (ends after {utc_iso(JUDGMENT_END)})")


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


def issue_judgment_permit(checks: dict[str, dict[str, Any]], out_root: Path,
                          approved: Sequence[tuple[str, str, str]] = JUDGMENT_PULLS) -> VtPermit:
    """A permit for exporting the two step-5 pulls (requested range JUDGMENT_RANGE). Pull rows before the requested
    start are allowed (the last page of a backward pull); none may lie at or after JUDGMENT_END."""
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
        if (c.get("requested_start"), c.get("requested_end")) != JUDGMENT_RANGE:
            raise VtError(f"{interval} pull range differs from {JUDGMENT_RANGE}")
        if c.get("at_or_after_requested_end") != 0:
            raise VtError(f"{interval} pull holds candles at or after {JUDGMENT_RANGE[1]}")
        pulls.append((interval, str(c.get("pull_id")), sha))
    return VtPermit(tuple(pulls), str(Path(out_root).resolve()), requested_range=JUDGMENT_RANGE)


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


def fill_rules(rules: OrderRules) -> OrderRules:
    """The rules a fixed buy order executes under: the same quantity step, no minimum order. The minimum is
    checked once, at the decision on the C_D notional (review 2 MAJOR-07, user decision 1); at the fill the buy
    keeps its KRW notional and its quantity is notional / fill price (floored to the step, fee included)."""
    m = rules.min_order_krw
    if m is None or m.value is None or m.value == 0 or rules.unconstrained:
        return rules
    return replace(rules, min_order_krw=replace(m, value=Decimal(0)))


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
    sample_end: datetime = DEV_END  # DEV_END (development sample) or JUDGMENT_END (the judgment run)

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
        if self.sample_end not in SAMPLE_ENDS:
            raise VtError(f"sample_end must be one of {[utc_iso(e) for e in SAMPLE_ENDS]}")

    @property
    def g_end(self) -> datetime:
        return self.last_day + 3 * DAY


@dataclass
class Order:
    """An order fixed at the decision: a buy spends `krw` (fee included), a sell sells `quantity` BTC.
    Both come from the decision price (C_D); the fill price only executes them (interpretation note 1)."""
    day: datetime  # signal day D of the decision
    side: str
    signal_time: datetime
    order_time: datetime
    decision_price: Decimal
    krw: Decimal | None = None
    quantity: Decimal | None = None


@dataclass
class DayRecord:
    day: datetime
    ref_time: datetime  # common measurement time (E0 reference, 01:00 UTC of D+1)
    target: str | None
    weight_before: str  # at the decision, valued at the decision price
    side: str | None
    outcome: str  # see OUTCOMES in the module docstring
    weight_after: str  # at the measurement time
    decision_price: str | None = None
    order_krw: str | None = None  # buy order fixed at the decision
    order_qty: str | None = None  # sell order fixed at the decision
    fill_kind: str | None = None


@dataclass
class VtRun:
    config: VtConfig
    ledger: Ledger
    days: list[DayRecord] = field(default_factory=list)
    terminal: dict[str, Any] = field(default_factory=lambda: {"status": TERMINAL_LIQUIDATED})

    @property
    def terminal_ok(self) -> bool:
        return self.terminal.get("status") == TERMINAL_LIQUIDATED


def _check_inputs(daily: Any, hourly: Any, permit: Any,  # BarSeries (untyped slots)
                  sample_end: datetime = DEV_END) -> None:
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
    require_sample_end(daily, sample_end)
    require_sample_end(hourly, sample_end)


def simulate_vt(daily: BarSeries, hourly: BarSeries, cfg: VtConfig, targets: Sequence[Target], *,
                permit: Any = None, rules: OrderRules | None = None) -> VtRun:
    """Run one cell over F..E plus the virtual exit at M(E + 1). `targets` from compute_targets(F, E)."""
    with localcontext() as ctx:
        ctx.prec = PRECISION
        return _simulate(daily, hourly, cfg, targets, permit, rules or order_rules())


def _simulate(daily: BarSeries, hourly: BarSeries, cfg: VtConfig, targets: Sequence[Target], permit: Any,
              rules: OrderRules) -> VtRun:
    _check_inputs(daily, hourly, permit, cfg.sample_end)
    n_days = (cfg.last_day - cfg.first_day) // DAY + 1
    if len(targets) != n_days or any(t.day != cfg.first_day + i * DAY for i, t in enumerate(targets)):
        raise VtError("targets must cover first_day..last_day in order")
    spec = SCENARIOS[cfg.scenario]
    g_end = cfg.g_end
    final = cfg.last_day + DAY
    valuation_end = MEASURE.ref_time(final)
    if valuation_end > g_end:
        raise VtError(f"valuation end {utc_iso(valuation_end)} is after G_end {utc_iso(g_end)}")
    # hourly bars ending before the valuation end do not raise: the final E0 fill bar is then missing and the
    # run ends EXIT_BAR_MISSING with this reason (review 3 MAJOR-11, user decision 2)
    hourly_short = hourly.last_end < valuation_end
    ledger = Ledger(cfg.initial_cash)
    run = VtRun(cfg, ledger)
    exec_rules = fill_rules(rules)
    cash, qty = cfg.initial_cash, Decimal(0)
    last_price: Decimal | None = None
    pending: Order | None = None

    def bounded(t: datetime, what: str) -> None:
        if t > g_end:
            raise LookAheadError(f"{what} at {utc_iso(t)} is after G_end {utc_iso(g_end)}")

    def book(order: Order, leg: LegCost, fill_time: datetime, bar_start: datetime, kind: str, virtual: bool) -> None:
        nonlocal cash, qty
        row = ledger.add_trade(leg=leg, day=order.day, signal_time=order.signal_time,
                               order_time=min(order.order_time, fill_time - MINUTE), fill_time=fill_time,
                               fill_bar_start=bar_start, cash_before=cash, qty_before=qty, virtual=virtual,
                               scenario=spec.name, fill_kind=kind)
        cash, qty = row.cash_after, row.qty_after

    day = cfg.first_day
    while day <= final:
        last_step = day == final
        decided_at = day + DAY + cfg.confirm_delay
        next_decision = decided_at + DAY
        val_time = MEASURE.ref_time(day)
        bounded(decided_at, "decision time")

        # Decision price: the daily close C_D (confirmed before decided_at), else the last measured price.
        d_bar = daily.at_start(day)
        p_dec = d_bar.close if d_bar is not None and d_bar.end_utc + cfg.confirm_delay <= decided_at else last_price
        if p_dec is None:
            w_cur, in_cash = Decimal(0), True
        else:
            eq = cash + qty * p_dec
            w_cur = qty * p_dec / eq if eq > 0 else Decimal(0)
            in_cash = qty * p_dec < MIN_ORDER_KRW
        rec = DayRecord(day, val_time, None, str(w_cur), None, "no_trade", "0",
                        None if p_dec is None else str(p_dec))
        fills: list[tuple[Order, LegCost, datetime, datetime, str, bool]] = []

        if last_step:
            rec.target = "0"
            if pending is not None:
                ledger.cancelled.append(UnfilledRow(pending.day, pending.order_time, pending.side, "virtual_exit"))
                pending = None
            # 1. The exit plan at the decision (review 3 MAJOR-10, review 4 MINOR-08): eligibility once, at C_D;
            #    plan_sell fixes the quantity before the fill bar is looked up, and is recorded either way.
            splan = None
            plan_info: dict[str, Any] = {"decision_price": None if p_dec is None else str(p_dec)}
            if qty > 0:
                rec.side = "sell"
                splan = None if p_dec is None else plan_sell(qty, p_dec, cfg.costs, rules)
                if splan is None or splan.leg is None:
                    plan_info["refused"] = "no_decision_price" if splan is None else str(splan.refused)
                else:
                    plan_info["quantity"] = str(splan.quantity)
                    rec.order_qty = str(splan.quantity)
            # 2. The fill: the final E0 fill bar decides the terminal status whatever is held (review 3 MAJOR-11);
            #    without it the run is EXIT_BAR_MISSING, with BTC or in cash, and no earlier close is an exit price.
            found = find_fill(MEASURE, daily, hourly, day, "sell", val_time, "none")
            if found is None:
                why = "hourly_ends_before_valuation_end" if hourly_short else "exit_bar_missing"
                rec.outcome = f"virtual_exit_refused:{why}" if qty > 0 else f"no_trade:{why}"
                vb = hourly.last_ended_by(val_time)
                run.terminal = {"status": TERMINAL_EXIT_BAR_MISSING, "reason": why, "quantity": str(qty),
                                "value_krw": None if vb is None else str(qty * vb.close),
                                "mark_bar_end": None if vb is None else utc_iso(vb.end_utc),
                                "hourly_last_end": utc_iso(hourly.last_end), "exit_plan": plan_info,
                                "note": "the final E0 fill bar is missing: no virtual exit; the final equity marks "
                                        "any BTC at the last earlier close and no exit cost is charged"}
            elif qty > 0:
                if splan is None or splan.leg is None:
                    reason = str(plan_info["refused"])
                    rec.outcome = f"virtual_exit_refused:{reason}"
                    run.terminal = {"status": TERMINAL_UNLIQUIDATED, "reason": reason, "quantity": str(qty),
                                    "value_krw": str(qty * found.price), "exit_plan": plan_info,
                                    "note": "virtual exit refused at the decision price (minimum order): the final "
                                            "equity marks this BTC at the fill bar close and no exit cost is charged"}
                else:
                    assert p_dec is not None
                    exit_order = Order(day, "sell", decided_at, MEASURE.order_time(day), p_dec,
                                       quantity=splan.quantity)
                    exit_leg = cfg.costs.sell(splan.quantity, found.price)
                    fills.append((exit_order, exit_leg, found.fill_time, found.bar_start, "virtual_exit", True))
                    rec.outcome, rec.fill_kind = "virtual_exit", "virtual_exit"
                    if splan.remainder > 0:
                        run.terminal = {"status": TERMINAL_UNLIQUIDATED, "reason": "remainder_below_qty_step",
                                        "quantity": str(splan.remainder),
                                        "value_krw": str(splan.remainder * found.price), "exit_plan": plan_info,
                                        "note": "quantity below QTY_STEP left after the virtual exit"}
        else:
            tgt_obj = targets[(day - cfg.first_day) // DAY]
            tgt = tgt_obj.weight
            rec.target = None if tgt is None else str(tgt)
            side = None if tgt is None or p_dec is None else rebalance_side(tgt, w_cur, in_cash)
            if tgt is None:
                rec.outcome = "missing:" + str(tgt_obj.reason)
            if pending is not None:
                if tgt is None or side == pending.side:  # still wanted (or no new information): keep it
                    rec.outcome, rec.side = "pending_kept", pending.side
                    side = None
                else:  # the decision now wants the current holding or the other side: withdraw it
                    ledger.cancelled.append(UnfilledRow(pending.day, pending.order_time, pending.side,
                                                        "decision_changed"))
                    pending = None
            if side is not None and tgt is not None and p_dec is not None:
                rec.side = side
                eq = cash + qty * p_dec
                if side == "buy":
                    krw = min(cash, tgt * eq - qty * p_dec)
                    bsub = plan_buy(krw if krw > 0 else Decimal(0), p_dec, cfg.costs, rules)
                    if bsub.leg is None:
                        rec.outcome = f"refused:{bsub.refused}"
                    else:
                        pending = Order(day, "buy", decided_at, spec.order_time(day), p_dec, krw=krw)
                        rec.order_krw = str(krw)
                else:
                    q_want = qty if tgt == 0 else min(qty, (qty * p_dec - tgt * eq) / p_dec)
                    ssub = plan_sell(q_want if q_want > 0 else Decimal(0), p_dec, cfg.costs, rules)
                    if ssub.leg is None:
                        rec.outcome = f"refused:{ssub.refused}"
                    else:
                        pending = Order(day, "sell", decided_at, spec.order_time(day), p_dec, quantity=ssub.quantity)
                        rec.order_qty = str(ssub.quantity)

            if pending is not None:
                carried = pending.day != day
                found = find_fill(spec, daily, hourly, day, pending.side, next_decision, FILL_SUBSTITUTION)
                if found is None:
                    ledger.unfilled.append(UnfilledRow(pending.day, pending.order_time, pending.side,
                                                       "fill_bar_missing"))
                    rec.outcome = "fill_pending"
                else:
                    bounded(found.fill_time, "fill bar")
                    kind = ("next_reference_" + found.kind) if carried else found.kind
                    leg: LegCost | None
                    if pending.side == "buy":
                        assert pending.krw is not None
                        # no second minimum check at the fill price (MAJOR-07): only the step floor and the
                        # cash bound apply; a quantity that floors to 0 is still refused (fill_refused)
                        bplan = plan_buy(pending.krw, found.price, cfg.costs, exec_rules)
                        leg = bplan.leg
                        refused = bplan.refused
                    else:
                        assert pending.quantity is not None
                        leg, refused = cfg.costs.sell(pending.quantity, found.price), None
                    if leg is None:
                        ledger.unfilled.append(UnfilledRow(pending.day, pending.order_time, pending.side,
                                                           f"fill_refused:{refused}"))
                        rec.outcome = f"fill_refused:{refused}"
                    else:
                        fills.append((pending, leg, found.fill_time, found.bar_start, kind, False))
                        rec.outcome, rec.fill_kind = ("filled_carried" if carried else "filled"), kind
                    pending = None

        val_bar = hourly.last_ended_by(val_time)
        price: Decimal | None
        if val_bar is not None:
            bounded(val_bar.end_utc, "valuation bar")
            price = val_bar.close
            source = "ref_close" if val_bar.end_utc == val_time else "last_close"
        else:
            price, source = last_price, "carried"
        equity_before = cash + qty * price if price is not None else cash
        for f in sorted(fills, key=lambda x: x[2]):
            if f[2] <= val_time:
                book(*f)
        w_after = "0"
        if price is not None:
            equity = cash + qty * price
            ledger.add_daily(DailyRow(val_time, price, source, 1 if qty > 0 else 0, cash, qty, equity_before, equity))
            last_price = price
            w_after = str(qty * price / equity) if equity > 0 else "0"
        for f in sorted(fills, key=lambda x: x[2]):
            if f[2] > val_time:
                book(*f)  # E1 / E2 or substituted fill after the measurement time, before the next one
        rec.weight_after = w_after
        run.days.append(rec)
        day += DAY

    ledger.verify()
    return run


# --- metrics --------------------------------------------------------------------------------------------

def equity_path(run: VtRun) -> tuple[list[datetime], list[float]]:
    """Measurement times and equity levels: the initial cash one day before M(F), then each daily valuation."""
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
    """Drawdown from the running daily peak to the low of every hourly bar while BTC is held. Holdings inside
    a measurement interval follow the ledger fills (a bar uses the holdings after every fill at or before its
    start), so substituted, E1 and E2 fills between measurement times are reflected (review MAJOR-05)."""
    led = run.ledger
    times, levels = equity_path(run)
    trades = sorted(led.trades, key=lambda t: t.fill_time)
    ti = 0
    cash, qty = run.config.initial_cash, Decimal(0)
    peak = levels[0]
    worst = 0.0
    prev_time = times[0]
    for d in led.daily:
        lo_level = float(d.equity)
        bar = hourly.first_starting_at_or_after(prev_time)
        while bar is not None and bar.end_utc <= d.ref_time:
            while ti < len(trades) and trades[ti].fill_time <= bar.start_utc:
                cash, qty = trades[ti].cash_after, trades[ti].qty_after
                ti += 1
            if qty > 0:
                lo_level = min(lo_level, float(cash + qty * bar.low))
            bar = hourly.first_starting_at_or_after(bar.end_utc)
        while ti < len(trades) and trades[ti].fill_time <= d.ref_time:
            cash, qty = trades[ti].cash_after, trades[ti].qty_after
            ti += 1
        worst = max(worst, 1 - lo_level / peak)
        peak = max(peak, float(d.equity))
        prev_time = d.ref_time
    return worst


def daily_weights(run: VtRun) -> list[Decimal]:
    """BTC value / equity at every measurement time (exact Decimal)."""
    with localcontext() as ctx:
        ctx.prec = PRECISION
        return [d.quantity * d.price / d.equity if d.equity > 0 else Decimal(0) for d in run.ledger.daily]


def mean_weight(run: VtRun) -> Decimal:
    """Mean daily weight (exact Decimal, no rounding): the B5 fixed weight of the same cell."""
    w = daily_weights(run)
    with localcontext() as ctx:
        ctx.prec = PRECISION
        return sum(w, Decimal(0)) / len(w)


def weight_distribution(weights: Sequence[Decimal]) -> dict[str, Any]:
    """Quantiles (nearest rank) and a histogram of the daily weights (plan step 6, "비중 분포")."""
    s = sorted(float(w) for w in weights)
    n = len(s)

    def q(p: float) -> float:
        return s[min(n - 1, max(0, math.ceil(p * n) - 1))]

    bins = {"0": 0}
    edges = [i / 10 for i in range(11)]
    for lo, hi in zip(edges, edges[1:]):
        bins[f"({lo:.1f},{hi:.1f}]"] = 0
    for w in s:
        if w <= 0:
            bins["0"] += 1
        else:
            k = min(9, max(0, math.ceil(w * 10) - 1))
            bins[f"({edges[k]:.1f},{edges[k + 1]:.1f}]"] += 1
    return {"n_days": n, "quantiles": {f"p{int(p * 100):02d}": q(p) for p in (0.0, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0)},
            "histogram": bins, "rule": "nearest-rank quantiles; bins by daily weight at the measurement time"}


def describe(run: VtRun, hourly: BarSeries | None = None) -> dict[str, Any]:
    led = run.ledger
    times, levels = equity_path(run)
    r = log_returns(levels)
    t_days = float(len(r))
    scale = ANNUALIZATION_DAYS / t_days
    weights = daily_weights(run)
    wf = [float(w) for w in weights]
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
        key = rec.outcome.split(":")[0] if rec.outcome.startswith("missing:") else rec.outcome
        outcomes[key] = outcomes.get(key, 0) + 1
    kinds: dict[str, int] = {}
    for t in led.trades:
        kinds[t.fill_kind] = kinds.get(t.fill_kind, 0) + 1
    out: dict[str, Any] = {
        "first_ref": utc_iso(times[1]), "last_ref": utc_iso(times[-1]), "n_returns": len(r),
        "measurement_clock": "E0 reference time 01:00 UTC (all scenarios)",
        "annualized_net_log_return": value(ann_net),
        "total_return": value(math.expm1(sum(r))),
        "final_equity_krw": str(led.daily[-1].equity),
        "terminal": dict(run.terminal),
        "daily_mdd": value(mdd),
        "calmar": value(ann_net / mdd) if mdd else value(None, "zero_drawdown"),
        "top_drawdowns": drawdown_episodes(times, levels),
        "mean_weight": value(float(mean_weight(run))),
        "max_weight": value(max(wf)),
        "weight_distribution": weight_distribution(weights),
        "held_day_fraction": value(sum(held) / len(held)),
        "rebalances": len(trades),
        "legs_including_virtual_exit": len(led.trades),
        "fill_kinds": dict(sorted(kinds.items())),
        "unfilled_attempts": len(led.unfilled), "cancelled_orders": len(led.cancelled),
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


FSTAR_GRID_CAVEAT = ("the 50 bp grid can miss a down-and-up crossing pair between two grid points; "
                     "monotone_on_grid, the crossing counts and above_2000_bp hold on the grid only")
FSTAR_LIQUIDATION_RULE = ("only the re-runs that determine the crossing (the two grid points bracketing the first "
                          "downward crossing, bisection and residual) must end LIQUIDATED; other re-runs that do "
                          "not are recorded and do not void f* (user decision on review 3). Exception: any re-run "
                          "ending EXIT_BAR_MISSING (final E0 fill bar missing) makes f* unavailable, checked before "
                          "the grid is read and without crossing diagnostics (user decision on review 4)")


@dataclass(frozen=True)
class FeeEval:
    """One f* re-run: its net log return and, when it did not end LIQUIDATED, its terminal record."""
    net: float
    terminal: dict[str, Any] | None = None  # None = LIQUIDATED


def break_even_fee_curve(net_at: Callable[[Decimal], float | FeeEval]) -> dict[str, Any]:
    """f* with root checks (review 1 MAJOR-04, review 2 MAJOR-08/09, review 3 user decision 3).
    `net_at(fee_bps)` is the net log return of a full re-run: a float (LIQUIDATED) or a FeeEval whose `terminal`
    is set when the re-run did not end LIQUIDATED (its net then marks the BTC left without exit cost).

    0. Liquidation (narrow rule, user decision 3 on review 3): only the re-runs that determine the crossing
       must end LIQUIDATED: the two grid points bracketing the first downward crossing and every refinement
       evaluation between them (bisection and residual). One of those not LIQUIDATED makes f* unavailable
       (value None, classification "unavailable_unliquidated_rerun", `failed_stage`). Other re-runs that are not
       LIQUIDATED are recorded in `unliquidated_reruns` (fee, stage, status, reason, BTC value) and do not void
       f*; their marked net still enters the grid crossing counts and the monotonicity check.
    1. Grid 0, 50, ..., 2000 bp. Net at 0 must be > 0, else no f*.
    2. Sign changes on the grid (downward: > 0 then <= 0; upward: <= 0 then > 0) and monotonicity
       (net never rises by more than FSTAR_MONOTONE_TOL between grid points). Grid-only (FSTAR_GRID_CAVEAT).
    3. Bisection inside the first downward bracket; the result keeps net(lo) > 0 >= net(hi).
    4. Residual: net at the returned fee (the bracket midpoint) is re-run. A root needs |net(f*)| <=
       FSTAR_RESIDUAL_TOL and a bracket jump |net(lo) - net(hi)| <= FSTAR_JUMP_TOL; otherwise the crossing is a
       "jump" (a step of the curve, e.g. a trade path change), not a zero, and verified_root is False.
    classification: "root" (verified), "jump", "non_monotone" (residual passes but the grid is not monotone or
    has more than one crossing; value = first crossing), "above_2000_bp", "net_nonpositive_at_zero_fee" or
    "unavailable_unliquidated_rerun" or "unavailable_exit_bar_missing" (any re-run, grid or later, ending
    EXIT_BAR_MISSING; checked before the grid is read, review 4 MAJOR-12). `classification_reason` keeps the reason also when value is numeric
    (review 2 MINOR-05; performance.value() clears `reason` for numeric values)."""
    grid = [FSTAR_GRID_STEP_BPS * i for i in range(int(FSTAR_HI_BPS / FSTAR_GRID_STEP_BPS) + 1)]

    def ev(f: Decimal) -> FeeEval:
        r = net_at(f)
        return r if isinstance(r, FeeEval) else FeeEval(float(r))

    def record(f: Decimal, stage: str, e: FeeEval, determines: bool) -> dict[str, Any]:
        t = e.terminal or {}
        return {"fee_bps": float(f), "stage": stage, "determines_crossing": determines, "net": e.net,
                "status": t.get("status"), "reason": t.get("reason"), "quantity": t.get("quantity"),
                "value_krw": t.get("value_krw")}

    evals = [ev(f) for f in grid]
    nets = [e.net for e in evals]
    # A missing final E0 bar (EXIT_BAR_MISSING) leaves no valid terminal valuation on any re-run: f* is unavailable
    # before the grid is read, so no above_2000_bp / net_nonpositive label rests on marked values (review 4 MAJOR-12).
    missing_bar = [(f, e) for f, e in zip(grid, evals)
                   if e.terminal is not None and e.terminal.get("status") == TERMINAL_EXIT_BAR_MISSING]
    curve = [{"fee_bps": float(f), "net": e.net, "liquidated": e.terminal is None} for f, e in zip(grid, evals)]
    if missing_bar:
        # Returned before any crossing, monotonicity or bracket is computed from the invalid marked nets (review 5
        # MINOR-09): the raw evaluations and failure records stay for audit, no re-run determines a crossing.
        rmb = "exit_bar_missing_in_rerun"
        failed = [record(f, "grid", e, False) for f, e in zip(grid, evals) if e.terminal is not None]
        return value(None, rmb, value_bps=None, classification="unavailable_exit_bar_missing",
                     classification_reason=rmb, verified_root=False, failed_stage="grid",
                     exit_bar_missing_fees_bps=[float(f) for f, _ in missing_bar], net_at_zero_fee=nets[0],
                     grid=curve, grid_step_bps=float(FSTAR_GRID_STEP_BPS), downward_crossings=None,
                     upward_crossings=None, monotone_on_grid=None,
                     crossing_diagnostics="not computed: no valid terminal valuation (EXIT_BAR_MISSING)",
                     grid_caveat=FSTAR_GRID_CAVEAT, liquidation_rule=FSTAR_LIQUIDATION_RULE,
                     unliquidated_reruns=failed, unliquidated_fees_bps=[r["fee_bps"] for r in failed])
    down = [i for i in range(1, len(nets)) if nets[i - 1] > 0 >= nets[i]]
    up = [i for i in range(1, len(nets)) if nets[i - 1] <= 0 < nets[i]]
    monotone = all(nets[i] <= nets[i - 1] + FSTAR_MONOTONE_TOL for i in range(1, len(nets)))
    bracket_idx = {down[0] - 1, down[0]} if down and nets[0] > 0 else set()
    records = [record(f, "grid", e, k in bracket_idx) for k, (f, e) in enumerate(zip(grid, evals))
               if e.terminal is not None]

    def common() -> dict[str, Any]:
        return {"net_at_zero_fee": nets[0], "grid": curve, "grid_step_bps": float(FSTAR_GRID_STEP_BPS),
                "downward_crossings": len(down), "upward_crossings": len(up), "monotone_on_grid": monotone,
                "grid_caveat": FSTAR_GRID_CAVEAT, "liquidation_rule": FSTAR_LIQUIDATION_RULE,
                "unliquidated_reruns": list(records), "unliquidated_fees_bps": [r["fee_bps"] for r in records]}

    def unavailable(stage: str, **extra: Any) -> dict[str, Any]:
        reason = "unliquidated_rerun_determines_crossing"
        if any(r["status"] == TERMINAL_EXIT_BAR_MISSING for r in records):
            reason = "exit_bar_missing_in_rerun"
            return value(None, reason, value_bps=None, classification="unavailable_exit_bar_missing",
                         classification_reason=reason, verified_root=False, failed_stage=stage, **extra, **common())
        return value(None, reason, value_bps=None, classification="unavailable_unliquidated_rerun",
                     classification_reason=reason, verified_root=False, failed_stage=stage, **extra, **common())

    if nets[0] <= 0:
        r0 = "net_nonpositive_at_zero_fee"
        return value(None, r0, value_bps=None, classification=r0, classification_reason=r0, verified_root=False,
                     **common())
    if not down:
        r1 = f"above_{FSTAR_HI_BPS}_bp"
        return value(None, r1, value_bps=None, classification=r1, classification_reason=r1, verified_root=False,
                     **common())
    i = down[0]
    lo, hi, net_lo, net_hi = grid[i - 1], grid[i], nets[i - 1], nets[i]
    if evals[i - 1].terminal is not None or evals[i].terminal is not None:
        return unavailable("bracket", bracket_bps=[float(lo), float(hi)])
    for _ in range(FSTAR_ITERATIONS):
        mid = (lo + hi) / 2
        e = ev(mid)
        if e.terminal is not None:
            records.append(record(mid, "bisection", e, True))
            return unavailable("bisection", bracket_bps=[float(lo), float(hi)])
        if e.net > 0:
            lo, net_lo = mid, e.net
        else:
            hi, net_hi = mid, e.net
    # An evaluated fee with net exactly 0 is the crossing itself (first fee with net <= 0, every lower bracket
    # evaluation > 0): return it, not the bracket midpoint just below it (PR #74 review 1 MAJOR-01, e.g. an exact
    # 50 bp break-even reported as 49.9999985 bp). No tolerance is added.
    f_ret = hi if net_hi == 0 else (lo + hi) / 2
    e_res = ev(f_ret)
    if e_res.terminal is not None:
        records.append(record(f_ret, "residual", e_res, True))
        return unavailable("residual", bracket_bps=[float(lo), float(hi)])
    residual = e_res.net
    jump = net_lo - net_hi
    sign_ok = net_lo > 0 >= net_hi
    zero_ok = abs(residual) <= FSTAR_RESIDUAL_TOL and jump <= FSTAR_JUMP_TOL
    reason: str | None
    if not zero_ok:
        cls, reason = "jump", "residual_or_bracket_jump_above_tolerance"
    elif not monotone or len(down) > 1 or up:
        cls, reason = "non_monotone", "non_monotone_grid_first_crossing_reported"
    else:
        cls, reason = "root", None
    f_bps = float(f_ret)
    return value(f_bps / float(BP), reason, value_bps=f_bps, classification=cls, classification_reason=reason,
                 verified_root=cls == "root" and sign_ok, bracket_bps=[float(lo), float(hi)],
                 net_at_bracket=[net_lo, net_hi], jump=jump, residual_net_at_value=residual,
                 residual_tol=FSTAR_RESIDUAL_TOL, method="grid_then_bisection_then_residual",
                 iterations=FSTAR_ITERATIONS, **common())


def break_even_fee_vt(rerun: Callable[[CostModel], VtRun], base: CostModel) -> dict[str, Any]:
    """f*: symmetric one-way fee with net log return 0 over full re-runs (kappa, iota, scenario, targets fixed).
    Each re-run passes its terminal record when it did not end LIQUIDATED; break_even_fee_curve applies the
    narrow liquidation rule (review 3 user decision 3)."""
    def net_at(fee_bps: Decimal) -> FeeEval:
        run = rerun(costs_with_fee(base, fee_bps))
        return FeeEval(net_log_return(run), None if run.terminal_ok else dict(run.terminal))
    out = break_even_fee_curve(net_at)
    out.update(kappa_bps=str(base.slippage_bps), impact_bps=str(base.impact_bps))
    return out


# --- the development-sample run ----------------------------------------------------------------------------

def sample_days(daily: BarSeries) -> tuple[datetime, datetime]:
    """F = first daily bar + 60 days (first day with 61 closes); E = DEV_END - 3 days (G_end = DEV_END)."""
    first = daily.first_start + TREND_RULE.length * DAY
    last = DEV_END - 3 * DAY
    if last < first:
        raise VtError("the development sample is too short")
    return first, last


def quality_spec() -> ScreenSpec:
    """ECON-SCREEN-V06-03 quality checks with their locked thresholds and the VT-M60 warmup (60 days, the M60
    lookback) instead of the 120 days of the screen, so Q4 covers the VT-M60 evaluation (review MAJOR-06)."""
    return replace(LOCKED_SPEC, warmup_days=QUALITY_WARMUP_DAYS)


def _grid(daily: Any, hourly: Any, first: datetime, last: datetime, sample_end: datetime, permit: Any,
          note: Callable[[str], None]) -> dict[str, Any]:
    """The full grid: sigma* {20, 40} % x fee {25, 5, 15} bp x E0/E1/E2 x C {10M, 1M} KRW, benchmarks B2, B3, B5,
    M60 and f* per (sigma*, scenario, capital), signal days first..last."""
    tgt_cache: dict[str, list[Target]] = {}

    def targets(key: str, mode: str, vol: Decimal | None = None, w: Decimal | None = None) -> list[Target]:
        if key not in tgt_cache:
            tgt_cache[key] = compute_targets(daily, first, last, mode, vol, w)
        return tgt_cache[key]

    def cell(costs: CostModel, scenario: str, capital: Decimal, tg: list[Target]) -> VtRun:
        cfg = VtConfig(first, last, capital, costs, scenario, sample_end=sample_end)
        return simulate_vt(daily, hourly, cfg, tg, permit=permit)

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
    unliquidated = []
    for vol in TARGET_VOLS:
        for scenario in SCENARIOS_USED:
            for capital in CAPITALS:
                for fee in FEES_BPS:
                    costs, verified = prereg_costs(fee, scenario, capital)
                    note(f"sigma*={vol} {scenario} C={capital} fee={fee}")
                    vt_run = cell(costs, scenario, capital, vt_targets[str(vol)])
                    vt_desc = describe(vt_run, hourly)
                    w_mean = mean_weight(vt_run)  # exact, no rounding (review MINOR-03)
                    b5_run = cell(costs, scenario, capital, targets(f"fixed{w_mean}", "fixed", None, w_mean))
                    runs = {"vt_m60": vt_run, "b5_fixed_weight": b5_run,
                            "b2_hold": cell(costs, scenario, capital, hold_targets),
                            "m60_unit": cell(costs, scenario, capital, m60_targets)}
                    for name, rr in runs.items():
                        if not rr.terminal_ok:
                            unliquidated.append({"sigma_target": str(vol), "scenario": scenario,
                                                 "capital_krw": str(capital), "fee_bps": fee, "strategy": name,
                                                 **rr.terminal})
                    cells.append({
                        "sigma_target": str(vol), "judged_sigma": vol == TARGET_VOL_JUDGED, "scenario": scenario,
                        "capital_krw": str(capital), "fee_bps": fee, "judged_cell": (
                            vol == TARGET_VOL_JUDGED and scenario == SCENARIO_JUDGED and fee == FEE_JUDGED_BPS
                            and capital == CAPITAL_JUDGED),
                        "costs": costs.to_dict(), "capacity_verified": verified,
                        "vt_m60": vt_desc,
                        "b5_fixed_weight": {"weight": str(w_mean), "weight_source": "mean_weight(vt_m60 run, same cell)",
                                            **describe(b5_run, hourly)},
                        "b2_hold": describe(runs["b2_hold"], hourly),
                        "b3_cash": {"annualized_net_log_return": value(0.0), "total_return": value(0.0),
                                    "daily_mdd": value(0.0), "mean_weight": value(0.0), "rebalances": 0},
                        "m60_unit": describe(runs["m60_unit"], hourly),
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
    return {"missing": missing, "reasons": reasons, "unliquidated": unliquidated, "cells": cells, "fstar": fstar}


def run_dev_sample(daily: Any, hourly: Any, *, permit: Any = None,  # BarSeries (untyped slots)
                   progress: Callable[[str], None] | None = None) -> dict[str, Any]:
    """The full grid: sigma* {20, 40} % x fee {25, 5, 15} bp x E0/E1/E2 x C {10M, 1M} KRW, benchmarks B2, B3, B5,
    M60 and f* per (sigma*, scenario, capital). Implementation check only: no verdict."""
    _check_inputs(daily, hourly, permit)
    real = daily.provenance.kind == "real"
    first, last = sample_days(daily)
    note = progress or (lambda _msg: None)
    g = _grid(daily, hourly, first, last, DEV_END, permit, note)
    missing, reasons, unliquidated, cells, fstar = g["missing"], g["reasons"], g["unliquidated"], g["cells"], g["fstar"]
    return {
        "schema": SCHEMA, "study_id": STUDY_ID, "prereg": {"path": PREREG_PATH, "sha256": PREREG_SHA256},
        "labels": list(LABELS_REAL if real else LABELS_SYNTHETIC),
        "note": "development-sample implementation check (L1, prices already known); not a verdict. "
                "Return figures are not a reason to change any value or rule.",
        "interpretation_notes": list(INTERPRETATION_NOTES),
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
                      "target_vols": [str(v) for v in TARGET_VOLS], "measurement_clock": "E0 01:00 UTC",
                      "quality_warmup_days": QUALITY_WARMUP_DAYS,
                      "fstar": {"grid_step_bps": float(FSTAR_GRID_STEP_BPS), "hi_bps": float(FSTAR_HI_BPS),
                                "iterations": FSTAR_ITERATIONS, "monotone_tol": FSTAR_MONOTONE_TOL,
                                "jump_tol": FSTAR_JUMP_TOL, "residual_tol": FSTAR_RESIDUAL_TOL,
                                "grid_caveat": FSTAR_GRID_CAVEAT, "liquidation_rule": FSTAR_LIQUIDATION_RULE},
                      "terminal_statuses": [TERMINAL_LIQUIDATED, TERMINAL_UNLIQUIDATED, TERMINAL_EXIT_BAR_MISSING],
                      "fill_minimum_check": "once, at the decision on the C_D notional (no check at the fill)"},
        "missing_target_days": missing, "missing_target_reasons": reasons,
        "terminal_unliquidated": unliquidated,
        "cells": cells, "break_even_fee": fstar,
    }


# --- the judgment run (preregistration step 6) ---------------------------------------------------------------

def _judged(cells: Sequence[dict[str, Any]], scenario: str) -> dict[str, Any]:
    found = [c for c in cells if c["sigma_target"] == str(TARGET_VOL_JUDGED) and c["scenario"] == scenario
             and c["fee_bps"] == FEE_JUDGED_BPS and c["capital_krw"] == str(CAPITAL_JUDGED)]
    if len(found) != 1:
        raise VtError(f"expected one judged {scenario} cell, found {len(found)}")
    return found[0]


def judgment_verdict(cells: Sequence[dict[str, Any]], fstar: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Preregistration "통과·실패 기준" on sigma* 20 %, fee 25 bp, C = 10M KRW.

    P1 annualized net log return > 0 in E0, E1 and E2; P2 E0 annualized net log return > B5 (same cell);
    P3 E0 daily MDD <= 20 %; P4 f* (E0) >= 2 x 25 bp. PAPER_CANDIDATE: P1..P4. RISK_REVIEW: P1, P2, P4 and
    20 % < MDD <= 30 %. NOT_MET: otherwise. NOT_EVALUABLE (checked first): held days < 10 % of the run days or
    fewer than 10 rebalances (E0), plus the fail-closed cases below. Required quality checks are enforced by the
    run script before this function is reached.

    Implementation readings (documented in docs/research_vt_m60_impl_notes.md):
      J1 held day = BTC value at the E0 reference price >= the 5,000 KRW minimum (describe held_day_fraction);
         rebalances = filled non-virtual legs.
      J2 P2 compares annualized net log returns over the same days (same order as total net log return).
      J3 a judged run (VT-M60 E0/E1/E2 or B5 E0) not ending LIQUIDATED, or an unavailable f*, is NOT_EVALUABLE
         (the metric needed for the verdict does not exist); the reason is recorded.
      J4 P4 uses value_bps for root, non_monotone and jump (the first fee at which net turns non-positive);
         above_2000_bp passes; net_nonpositive_at_zero_fee fails.
    """
    e = {s: _judged(cells, s) for s in SCENARIOS_USED}
    fs = [f for f in fstar if f["sigma_target"] == str(TARGET_VOL_JUDGED) and f["scenario"] == SCENARIO_JUDGED
          and f["capital_krw"] == str(CAPITAL_JUDGED)]
    if len(fs) != 1:
        raise VtError(f"expected one judged f* entry, found {len(fs)}")
    f = fs[0]["break_even_fee"]
    e0 = e[SCENARIO_JUDGED]
    not_evaluable: list[str] = []
    for s in SCENARIOS_USED:
        status = e[s]["vt_m60"]["terminal"]["status"]
        if status != TERMINAL_LIQUIDATED:
            not_evaluable.append(f"vt_m60_{s}_terminal_{status}")
    b5_status = e0["b5_fixed_weight"]["terminal"]["status"]
    if b5_status != TERMINAL_LIQUIDATED:
        not_evaluable.append(f"b5_{SCENARIO_JUDGED}_terminal_{b5_status}")
    held = e0["vt_m60"]["held_day_fraction"]["value"]
    rebalances = e0["vt_m60"]["rebalances"]
    if held is None or held < NOT_EVALUABLE_HELD_FRACTION:
        not_evaluable.append("held_days_below_10_percent")
    if rebalances < NOT_EVALUABLE_MIN_REBALANCES:
        not_evaluable.append("fewer_than_10_rebalances")
    cls = f["classification"]
    if str(cls).startswith("unavailable"):
        not_evaluable.append(f"break_even_fee_{cls}")

    ann = {s: e[s]["vt_m60"]["annualized_net_log_return"]["value"] for s in SCENARIOS_USED}
    b5_ann = e0["b5_fixed_weight"]["annualized_net_log_return"]["value"]
    mdd = e0["vt_m60"]["daily_mdd"]["value"]
    fee_needed = float(P4_FEE_MULTIPLE * FEE_JUDGED_BPS)
    if cls == f"above_{FSTAR_HI_BPS}_bp":
        p4: bool | None = True
    elif cls in ("root", "non_monotone", "jump"):
        p4 = f["value_bps"] >= fee_needed
    elif cls == "net_nonpositive_at_zero_fee":
        p4 = False
    else:
        p4 = None
    p1 = all(v is not None and v > 0 for v in ann.values())
    p2 = ann[SCENARIO_JUDGED] is not None and b5_ann is not None and ann[SCENARIO_JUDGED] > b5_ann
    p3 = mdd is not None and mdd <= P3_MDD_MAX
    if not_evaluable:
        verdict = "NOT_EVALUABLE"
    elif p1 and p2 and p3 and p4:
        verdict = "PAPER_CANDIDATE"
    elif p1 and p2 and p4 and mdd is not None and P3_MDD_MAX < mdd <= RISK_REVIEW_MDD_MAX:
        verdict = "RISK_REVIEW"
    else:
        verdict = "NOT_MET"
    return {
        "verdict": verdict, "not_evaluable_reasons": not_evaluable,
        "conditions": {
            "P1": {"pass": p1, "annualized_net_log_return": ann, "rule": "> 0 in E0, E1 and E2"},
            "P2": {"pass": p2, "vt_m60_e0": ann[SCENARIO_JUDGED], "b5_e0": b5_ann,
                   "b5_weight": e0["b5_fixed_weight"]["weight"], "rule": "E0 annualized net log return > B5"},
            "P3": {"pass": p3, "daily_mdd_e0": mdd, "rule": f"<= {P3_MDD_MAX}",
                   "risk_review_band": [P3_MDD_MAX, RISK_REVIEW_MDD_MAX]},
            "P4": {"pass": p4, "classification": cls, "value_bps": f.get("value_bps"), "needed_bps": fee_needed,
                   "rule": f"f* >= {P4_FEE_MULTIPLE} x {FEE_JUDGED_BPS} bp"},
        },
        "evaluability": {"held_day_fraction": held, "rebalances": rebalances,
                         "min_held_fraction": NOT_EVALUABLE_HELD_FRACTION,
                         "min_rebalances": NOT_EVALUABLE_MIN_REBALANCES},
        "judged": {"sigma_target": str(TARGET_VOL_JUDGED), "fee_bps": FEE_JUDGED_BPS,
                   "capital_krw": str(CAPITAL_JUDGED), "scenario": SCENARIO_JUDGED,
                   "stress": [s for s in SCENARIOS_USED if s != SCENARIO_JUDGED]},
        "readings": ["J1 held day: BTC value >= 5,000 KRW at the E0 reference price; rebalances: filled legs",
                     "J2 P2 on annualized net log returns over the same days",
                     "J3 judged run not LIQUIDATED or f* unavailable -> NOT_EVALUABLE",
                     "J4 P4 on value_bps for root/non_monotone/jump; above_2000_bp passes; "
                     "net_nonpositive_at_zero_fee fails"],
    }


def judgment_preflight(daily: Any, hourly: Any, permit: Any = None) -> None:  # BarSeries (untyped slots)
    """Every deterministic input check of run_judgment, callable before the one run is claimed (PR #74 review 2
    MAJOR-02): series kind, market, permit and provenance SHA-256, no bar at or after JUDGMENT_END, the window
    constants, the daily lookback for the first signal day, and hourly bars from the first E0 fill bar through
    the final E0 valuation bar. Raises VtError / DataIntegrityError / LookAheadError; computes no return."""
    _check_inputs(daily, hourly, permit, JUDGMENT_END)
    first, last = JUDGMENT_FIRST_DAY, JUDGMENT_LAST_DAY
    if last + 3 * DAY != JUDGMENT_END or first > last:
        raise VtError("judgment window constants are inconsistent")
    if daily.first_start > first - TREND_RULE.length * DAY:
        raise VtError(f"daily bars start {utc_iso(daily.first_start)}: no {TREND_RULE.length}-day lookback for "
                      f"the first signal day {utc_iso(first)}")
    first_fill_bar = MEASURE.ref_time(first) - timedelta(hours=1)
    if hourly.first_start > first_fill_bar:
        raise VtError(f"hourly bars start {utc_iso(hourly.first_start)}, after the first E0 fill bar "
                      f"{utc_iso(first_fill_bar)}")
    valuation_end = MEASURE.ref_time(last + DAY)
    if hourly.last_end < valuation_end:
        raise VtError(f"hourly bars end {utc_iso(hourly.last_end)}, before the final E0 valuation "
                      f"{utc_iso(valuation_end)}")


def run_judgment(daily: Any, hourly: Any, *, permit: Any = None,  # BarSeries (untyped slots)
                 progress: Callable[[str], None] | None = None) -> dict[str, Any]:
    """The one judgment run: the same grid as run_dev_sample on signal days JUDGMENT_FIRST_DAY ..
    JUDGMENT_LAST_DAY (bars up to JUDGMENT_END; daily lookback from the development pull), then
    judgment_verdict. Labels VALIDATION_WINDOW_L2 / ONE_TIME_JUDGMENT for real bars."""
    judgment_preflight(daily, hourly, permit)
    real = daily.provenance.kind == "real"
    first, last = JUDGMENT_FIRST_DAY, JUDGMENT_LAST_DAY
    g = _grid(daily, hourly, first, last, JUDGMENT_END, permit, progress or (lambda _msg: None))
    return {
        "schema": SCHEMA_JUDGMENT, "study_id": STUDY_ID, "prereg": {"path": PREREG_PATH, "sha256": PREREG_SHA256},
        "labels": list(LABELS_JUDGMENT if real else LABELS_JUDGMENT_SYNTHETIC),
        "note": "preregistration step 6: the one judgment run on the validation window. The verdict is not "
                "re-run with changed values on the same window (preregistration NOT_MET rule).",
        "interpretation_notes": list(INTERPRETATION_NOTES),
        "verdict": judgment_verdict(g["cells"], g["fstar"]),
        "sample": {"first_signal_day": utc_iso(first), "last_signal_day": utc_iso(last),
                   "g_end": utc_iso(last + 3 * DAY), "judgment_end": utc_iso(JUDGMENT_END),
                   "daily_bars": len(daily), "hourly_bars": len(hourly),
                   "daily_first_start": utc_iso(daily.first_start), "hourly_first_start": utc_iso(hourly.first_start),
                   "daily_last_end": utc_iso(daily.last_end), "hourly_last_end": utc_iso(hourly.last_end)},
        "inputs": {s.interval: {"kind": s.provenance.kind, "description": s.provenance.description,
                                "bars_sha256": s.provenance.bars_sha256} for s in (daily, hourly)},
        "permit": permit.to_dict() if permit is not None else None,
        "constants": {"vol_returns": VOL_RETURNS, "band": str(BAND), "weight_cap": str(WEIGHT_CAP),
                      "min_order_krw": str(MIN_ORDER_KRW), "qty_step": str(QTY_STEP),
                      "fill_substitution": FILL_SUBSTITUTION, "fees_bps": list(FEES_BPS),
                      "capitals_krw": [str(c) for c in CAPITALS], "scenarios": list(SCENARIOS_USED),
                      "target_vols": [str(v) for v in TARGET_VOLS], "measurement_clock": "E0 01:00 UTC",
                      "fstar": {"grid_step_bps": float(FSTAR_GRID_STEP_BPS), "hi_bps": float(FSTAR_HI_BPS),
                                "iterations": FSTAR_ITERATIONS, "monotone_tol": FSTAR_MONOTONE_TOL,
                                "jump_tol": FSTAR_JUMP_TOL, "residual_tol": FSTAR_RESIDUAL_TOL,
                                "grid_caveat": FSTAR_GRID_CAVEAT, "liquidation_rule": FSTAR_LIQUIDATION_RULE},
                      "terminal_statuses": [TERMINAL_LIQUIDATED, TERMINAL_UNLIQUIDATED, TERMINAL_EXIT_BAR_MISSING],
                      "fill_minimum_check": "once, at the decision on the C_D notional (no check at the fill)"},
        "missing_target_days": g["missing"], "missing_target_reasons": g["reasons"],
        "terminal_unliquidated": g["unliquidated"],
        "cells": g["cells"], "break_even_fee": g["fstar"],
    }
