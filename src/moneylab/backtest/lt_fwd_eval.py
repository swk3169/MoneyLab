"""LT-FWD-01 evaluation (preregistration docs/research_lowturn_preregistration.md, frozen at sha256 7d444efe...).

Pure and offline, like the engine (lt_fwd.py): no network, no files. The recorder and the commands read the
collections and records; this module computes

- quality        Q1, Q2, Q3, Q4, Q6, Q7 ("데이터 품질") over a window: the readiness lookback [R - 200 d, R),
                 a weekly check [J0 - 201 d, Monday) or the final check [J0 - 201 d, J0 + 365 d)
- final ledger   every cell recomputed from D_0 with all bars ("원장의 지위"): A, B, B2, B3, VT and B5-A / B5-B,
                 judged cells (25 bp, 10,000,000 KRW, E0 / E1 / E2) and sensitivity cells (5 / 15 bp,
                 1,000,000 KRW)
- metrics        net log return, daily MDD, Calmar, weights, trades, turnover, cost burden ("지표")
- f*             break_even_fee_curve of VT-M60 on full re-runs of the judged cell, and the P4 mapping
- G2, G3         order-book coverage and the E0 fill approximation against the snapshot mid price
- grade          P1 - P4, NOT_EVALUABLE conditions and the grade of each candidate ("판정 기준")
- interim        reports at J0 + 90 / 180 / 270 (report only, provisional B5 without a virtual exit)
- risk confirm   the recomputation that confirms or cancels a RISK_STOP_PENDING (stop rule 1)

Choices the preregistration leaves open are in EVAL_DECISIONS and docs/lt_fwd_01_implementation_decisions.md
("알려진 한계" 1). Floating point follows VT-M60: Decimal equity values become float one at a time, in order.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal, localcontext
from fractions import Fraction
from typing import Any

from moneylab.backtest import lt_fwd as lf
from moneylab.backtest.costs import PRECISION, CostModel
from moneylab.backtest.data import CONFIRM_DELAY, BarSeries
from moneylab.backtest.execution import SCENARIOS
from moneylab.backtest.ledger import Ledger
from moneylab.backtest.order_rules import plan_buy
from moneylab.backtest.performance import max_drawdown_log
from moneylab.backtest.vt_m60 import FeeEval, break_even_fee_curve, costs_with_fee, order_rules
from moneylab.domain.bars import Bar, utc_iso

PASS, FAIL, NOT_EVALUATED, INVALID = "PASS", "FAIL", "NOT_EVALUATED", "INVALID"
NOT_TESTED, NOT_ENOUGH_DATA = "NOT_TESTED", "NOT_ENOUGH_DATA"
NOT_EVALUABLE, LIVE_REVIEW_CANDIDATE, RISK_REVIEW, NOT_MET = (
    "NOT_EVALUABLE", "LIVE_REVIEW_CANDIDATE", "RISK_REVIEW", "NOT_MET")

DAY, HOUR = timedelta(days=1), timedelta(hours=1)
Q2_MAX = Fraction(1, 200)
Q3_MAX = Fraction(1, 100)
Q4_DAY_RUN, Q4_HOUR_RUN, Q4_MAX_EVENTS = 3, 7, 3
Q7_MAX = Fraction(1, 200)
READINESS_DAYS = 200
QUALITY_LOOKBACK_DAYS = 201  # weekly and final checks start at J0 - 201 d
FEES_SENSITIVITY = (15, 5)
CAPITAL_SENSITIVITY = Decimal(1_000_000)
G2_MIN = Fraction(95, 100)
G3_MIN_SAMPLES = 3
G3_MAX_BPS = float(SCENARIOS["E0"].kappa_bps)  # 5 bp, the E0 kappa
P2_B_MDD_MARGIN = 0.02
P2_B_NET_MARGIN = 0.005  # 0.5 %p of annualized net log return
P3_MAX_MDD = 0.20
RISK_REVIEW_MAX_MDD = 0.30
P4_MIN_BPS = 50.0
B_P2_MIN_CAPPED_DAYS = 10
INTERIM_DAYS = (90, 180, 270)
CALMAR_TIE = 0.1

EVAL_DECISIONS = (
    "E1 Q1 covers the complete pulls of the data set (status complete, finished before the check started); a "
    "failed or unfinished pull is listed as excluded with its reason and is not data (as recorder D7)",
    "E2 Q2 / Q3 expected buckets: starts in the window whose end + 120 s is not after the check time; a bucket "
    "exists when any pull has it, also when two pulls disagree (that is Q6)",
    "E3 Q4 gaps are runs of missing buckets measured over every pull, inside and outside the window, from the "
    "earliest collected bucket (or the window start) to the later of the window's last expected bucket and the "
    "latest collected bucket confirmed by the check time; a run counts when it overlaps the window; a run before "
    "the earliest collected bucket and a run reaching that upper end (nothing collected after it) are cut there "
    "and listed as truncated",
    "E4 Q6 counts buckets with different values in two pulls and invalid bars (low <= open, close <= high and "
    "low > 0 fail); Q7 compares days whose daily bar and 24 hourly bars all exist without a conflict",
    "E5 a check is INVALID when any of Q1, Q2, Q3, Q4, Q6, Q7 fails, NOT_EVALUATED when none fails and Q7 has no "
    "comparable day, else PASS; `refillable` is True when every failure is a missing-bucket failure (Q2, Q3, Q4)",
    "E6 sensitivity cells: fee 25 / 15 / 5 bp x capital 10,000,000 / 1,000,000 KRW x E0 / E1 / E2; the judged "
    "cell is E0, 25 bp, 10,000,000 KRW; P1 uses E0, E1, E2 at 25 bp and 10,000,000 KRW",
    "E7 B5 w-bar is the mean of the measured weights of the same cell (M_0 .. M_364, Decimal, no rounding); "
    "B5 is cash for the whole period when w-bar = 0 or when the D_0 buy of w-bar x capital at the D_0 decision "
    "price is refused (minimum order); with no D_0 decision price that check is skipped and the entry phase "
    "runs as for B2; a missing measurement (D10) leaves w-bar undefined and B5 unavailable",
    "E8 metrics follow VT-M60 describe(): unfilled attempts = SEARCH_ENDED records, cancelled orders = "
    "decisions with CANCELLED (the exit cancel included), fallback measurements = FALLBACK records",
    "E9 f* re-runs only the fee of the judged cell (kappa, iota, scenario and the decision rules fixed); the net "
    "of a re-run is the chronological float sum of its daily log returns (the metric order of 순수익); a re-run "
    "that does not end LIQUIDATED passes its terminal record (VT-M60 narrow liquidation rule)",
    "E10 G3 pairs the final ledger's judged-cell trades of kind primary (not virtual, substituted or carried) "
    "with the G2 snapshot of the fill's UTC date; s uses the reference (bar close) price and mid = (bid + ask) / 2",
    "E11 the risk-stop confirmation recomputes the candidate's E0 cell from D_0 through the last signal day "
    "whose measurement is before the check's exclusive end (Monday 00:00 UTC) with that check's data set",
    "E12 interim reports recompute the cells through signal day J0 + t - 1 (M_0 .. M_t) with the pulls finished "
    "before the commit of record date J0 + t's recording execution (D20; the report time only when no such commit "
    "exists), without a virtual exit; the provisional B5 uses w-bar of M_0 .. M_t",
    "E13 B capped days (P2 NOT_TESTED, cap report): decision days D_0 .. J0 + 362 of the judged cell with a "
    "computed sigma and capped = True; sigma-missing days are counted apart",
)


# --- quality --------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class PullData:
    """One collection: its directory name, interval, pull.json SHA-256, candles-verify result and bars."""

    dir: str
    interval: str
    pull_json_sha256: str
    verify_ok: bool
    bars: tuple[Bar, ...] = ()
    problems: tuple[str, ...] = ()


def readiness_window(cal: lf.Calendar) -> tuple[datetime, datetime]:
    return cal.r_day - READINESS_DAYS * DAY, cal.r_day


def weekly_window(cal: lf.Calendar, monday: datetime) -> tuple[datetime, datetime]:
    if monday.weekday() != 0:
        raise lf.LtFwdError(f"{utc_iso(monday)} is not a Monday")
    return cal.j0 - QUALITY_LOOKBACK_DAYS * DAY, monday


def final_window(cal: lf.Calendar) -> tuple[datetime, datetime]:
    return cal.j0 - QUALITY_LOOKBACK_DAYS * DAY, cal.j0 + lf.PERIOD_DAYS * DAY


def _valid(b: Bar) -> bool:
    return 0 < b.low <= min(b.open, b.close) and max(b.open, b.close) <= b.high


def _ratio(missing: int, expected: int, threshold: Fraction) -> dict[str, Any]:
    if expected == 0:
        return {"status": NOT_EVALUATED, "missing": missing, "expected": 0, "ratio": None,
                "threshold": str(threshold)}
    r = Fraction(missing, expected)
    return {"status": PASS if r <= threshold else FAIL, "missing": missing, "expected": expected,
            "ratio": str(r), "threshold": str(threshold)}


def _gaps(present: set[datetime], lo: datetime, hi: datetime, step: timedelta, last: datetime | None
          ) -> list[dict[str, Any]]:
    """Missing runs over [min(lo, earliest), last] that overlap [lo, hi) (E3); `last` is the upper end."""
    if last is None:
        return []
    earliest = min(present) if present else None
    start = lo if earliest is None else min(lo, earliest)
    out = []
    t = start
    run: list[datetime] = []
    while t <= last:
        if t in present:
            if run:
                out.append(run)
            run = []
        else:
            run.append(t)
        t += step
    if run:
        out.append(run)
    res = []
    for r in out:
        first, end = r[0], r[-1] + step
        if end <= lo or first >= hi:
            continue
        if earliest is None or first < earliest:
            cut = "before_first_collected"
        elif r[-1] == last:
            cut = "at_collected_end"
        else:
            cut = None
        res.append({"first_missing": utc_iso(first), "missing": len(r), "truncated": cut})
    return res


def quality(pulls: Sequence[PullData], lo: datetime, hi: datetime, *, now: datetime,
            excluded: Sequence[dict[str, Any]] = ()) -> dict[str, Any]:
    """Q1, Q2, Q3, Q4, Q6, Q7 over [lo, hi) with the buckets confirmed by `now` (E1 - E5)."""
    q1 = {"status": PASS if pulls and all(p.verify_ok for p in pulls) else FAIL,
          "pulls": len(pulls), "failed": [{"dir": p.dir, "problems": list(p.problems)} for p in pulls
                                          if not p.verify_ok]}
    merged: dict[str, dict[datetime, Bar | None]] = {"day": {}, "hour": {}}
    conflicts: dict[str, set[datetime]] = {"day": set(), "hour": set()}
    invalid: dict[str, set[datetime]] = {"day": set(), "hour": set()}
    for p in pulls:
        for b in p.bars:
            m = merged[p.interval]
            if not _valid(b):
                invalid[p.interval].add(b.start_utc)
            if b.start_utc in m and m[b.start_utc] is not None and m[b.start_utc] != b:
                conflicts[p.interval].add(b.start_utc)
                m[b.start_utc] = None
            elif b.start_utc not in m:
                m[b.start_utc] = b
    steps = {"day": DAY, "hour": HOUR}
    expected: dict[str, list[datetime]] = {}
    for iv, step in steps.items():
        t, ex = lo, []
        while t < hi and t + step + CONFIRM_DELAY <= now:
            ex.append(t)
            t += step
        expected[iv] = ex
    present = {iv: set(merged[iv]) for iv in steps}
    q2 = _ratio(sum(1 for t in expected["day"] if t not in present["day"]), len(expected["day"]), Q2_MAX)
    q3 = _ratio(sum(1 for t in expected["hour"] if t not in present["hour"]), len(expected["hour"]), Q3_MAX)
    events, truncated = [], []
    for iv, min_run in (("day", Q4_DAY_RUN), ("hour", Q4_HOUR_RUN)):
        confirmed = [t for t in present[iv] if t + steps[iv] + CONFIRM_DELAY <= now]
        ends = ([expected[iv][-1]] if expected[iv] else []) + ([max(confirmed)] if confirmed else [])
        last = max(ends) if expected[iv] else None
        for g in _gaps(present[iv], lo, hi, steps[iv], last):
            g = {"interval": iv} | g
            if g["truncated"]:
                truncated.append(g)
            if g["missing"] >= min_run:
                events.append(g)
    q4 = {"status": FAIL if len(events) >= Q4_MAX_EVENTS else PASS, "events": events, "count": len(events),
          "max_events": Q4_MAX_EVENTS, "truncated_gaps": truncated}
    bad = {iv: sorted(t for t in conflicts[iv] | invalid[iv] if lo <= t < hi) for iv in steps}
    q6 = {"status": PASS if not any(bad.values()) else FAIL,
          "buckets": {iv: [utc_iso(t) for t in v] for iv, v in bad.items()}}
    comparable = mismatched = vol_mismatched = 0
    first_mismatch = first_vol = None
    for d in expected["day"]:
        db = merged["day"].get(d)
        hs = [merged["hour"].get(d + h * HOUR) for h in range(24)]
        if db is None or any(h is None for h in hs):
            continue
        hb = [h for h in hs if h is not None]
        comparable += 1
        if (db.open, db.high, db.low, db.close) != (hb[0].open, max(h.high for h in hb), min(h.low for h in hb),
                                                    hb[-1].close):
            mismatched += 1
            first_mismatch = first_mismatch or utc_iso(d)
        if db.volume != sum((h.volume for h in hb), Decimal(0)):  # report only (prereg: 거래량 일치는 보고 전용)
            vol_mismatched += 1
            first_vol = first_vol or utc_iso(d)
    q7 = {"status": NOT_EVALUATED if comparable == 0 else (
        PASS if Fraction(mismatched, comparable) <= Q7_MAX else FAIL),
        "comparable_days": comparable, "mismatched_days": mismatched, "first_mismatch": first_mismatch,
        "threshold": str(Q7_MAX),
        "volume_report_only": {"comparable_days": comparable, "mismatched_days": vol_mismatched,
                               "first_mismatch": first_vol}}
    checks = {"Q1": q1, "Q2": q2, "Q3": q3, "Q4": q4, "Q6": q6, "Q7": q7}
    failed = [k for k, v in checks.items() if v["status"] == FAIL]
    status = INVALID if failed else (NOT_EVALUATED if any(v["status"] == NOT_EVALUATED for v in checks.values())
                                     else PASS)
    return {"window": [utc_iso(lo), utc_iso(hi)], "checked_utc": utc_iso(now), "status": status,
            "failed": failed, "refillable": bool(failed) and set(failed) <= {"Q2", "Q3", "Q4"},
            "expected": {iv: len(v) for iv, v in expected.items()}, **checks,
            "inputs": [{"dir": p.dir, "interval": p.interval, "pull_json_sha256": p.pull_json_sha256}
                       for p in pulls],
            "excluded": list(excluded), "decisions": [d for d in EVAL_DECISIONS if d[:3] in ("E1 ", "E2 ", "E3 ",
                                                                                          "E4 ", "E5 ")]}


# --- cells of the final ledger ---------------------------------------------------------------------------------

@dataclass
class CellRun:
    strategy: str
    scenario: str
    fee_bps: int
    capital: Decimal
    state: lf.CellState
    ledger: Ledger
    records: list[dict[str, Any]] = field(default_factory=list)
    weight: Decimal | None = None  # B5 only: w-bar


def run_cell(strategy: str, scenario: str, daily: BarSeries, hourly: BarSeries, cal: lf.Calendar, *,
             fee_bps: int = lf.FEE_BPS, capital: Decimal = lf.CAPITAL, until: datetime | None = None,
             costs: CostModel | None = None) -> CellRun:
    st, led, recs = lf.run_path(strategy, scenario, daily, hourly, cal, capital=capital, fee_bps=fee_bps,
                                until=until, costs=costs)
    return CellRun(strategy, scenario, fee_bps, capital, st, led, recs)


def mean_weight(run: CellRun, n: int | None = None) -> Decimal | None:
    """w-bar over the measurements (E7): None when a measurement has no value (D10)."""
    want = len(run.records) if n is None else n
    rows = run.ledger.daily
    if len(rows) != want:
        return None
    with localcontext() as ctx:
        ctx.prec = PRECISION
        w = [d.quantity * d.price / d.equity if d.equity > 0 else Decimal(0) for d in rows]
        return sum(w, Decimal(0)) / len(w)


def run_b5(cand: CellRun, daily: BarSeries, hourly: BarSeries, cal: lf.Calendar, *,
           until: datetime | None = None) -> CellRun | None:
    """B5 of a candidate cell (E7): fixed weight w-bar, first entry phase, month-end adjustment."""
    wbar = mean_weight(cand)
    if wbar is None:
        return None
    weight = wbar
    costs = lf.costs_for(cand.scenario, cand.fee_bps, cand.capital)
    d0_bar = daily.at_start(cal.d0)
    if weight > 0 and d0_bar is not None:  # the D_0 decision price C_R (confirmed at J0 00:02)
        with localcontext() as ctx:
            ctx.prec = PRECISION
            if plan_buy(weight * cand.capital, d0_bar.close, costs, order_rules()).leg is None:
                weight = Decimal(0)  # the D_0 entry is below the minimum order: cash for the whole period
    initial = lf.CellState("B5", cand.scenario, cand.capital, entry_phase=True, capital=cand.capital)
    st, led, recs = lf.run_path("B5", cand.scenario, daily, hourly, cal, decider=lf.fixed_decider(weight, True),
                                costs=costs, initial=initial, until=until)
    return CellRun("B5", cand.scenario, cand.fee_bps, cand.capital, st, led, recs, weight=wbar)


def equity_levels(run: CellRun) -> list[float]:
    return [float(run.capital)] + [float(d.equity) for d in run.ledger.daily]


def metrics(run: CellRun) -> dict[str, Any]:
    """The preregistration's metrics of one cell ("지표", E8)."""
    led = run.ledger
    levels = equity_levels(run)
    r = [math.log(b / a) for a, b in zip(levels, levels[1:])]
    n = len(r)
    if n == 0:
        return {"n_returns": 0, "annualized_net_log_return": None, "daily_mdd": None, "calmar": None}
    scale = lf.PERIOD_DAYS / n
    ann = scale * sum(r)
    mdd = max_drawdown_log(r)["value"]
    with localcontext() as ctx:
        ctx.prec = PRECISION
        weights = [float(d.quantity * d.price / d.equity) if d.equity > 0 else 0.0 for d in led.daily]
    mean_equity = sum(levels[1:]) / len(levels[1:])
    notional = sum(float(t.quantity * t.ref_price) for t in led.trades)
    cost = sum(float(t.fee) + float(t.slippage_cost) + float(t.impact_cost) for t in led.trades)
    statuses = [rec.get("e0_fill", rec.get("fill", {})).get("status") for rec in run.records]
    ended = sum(1 for rec in run.records for res in rec["resolutions"] if res.get("status") == lf.SEARCH_ENDED)
    cancelled = sum(1 for rec in run.records if rec["decision"].get("existing") == lf.CANCELLED)
    fallback = sum(1 for rec in run.records if rec["measure"].get("status") == lf.FALLBACK)
    return {
        "cell": {"strategy": run.strategy, "scenario": run.scenario, "fee_bps": run.fee_bps,
                 "capital": str(run.capital)},
        "n_returns": n, "first_measure": utc_iso(led.daily[0].ref_time), "last_measure": utc_iso(led.daily[-1].ref_time),
        "annualized_net_log_return": ann, "total_simple_return": math.expm1(sum(r)), "daily_mdd": mdd,
        "calmar": ann / mdd if mdd else None, "calmar_reason": None if mdd else "MDD 0",
        "monthly_log_returns": _monthly(led.daily, r),
        "mean_weight": sum(weights) / len(weights), "max_weight": max(weights),
        "trades": sum(1 for t in led.trades if not t.virtual), "legs_including_virtual_exit": len(led.trades),
        "unfilled_attempts": ended, "cancelled_orders": cancelled,
        "annual_turnover": notional / mean_equity * scale, "annual_cost_burden": cost / mean_equity * scale,
        "fallback_measurements": fallback, "searching_fill_records": statuses.count(lf.SEARCHING),
        "terminal": run.state.terminal, "final_equity_krw": str(led.daily[-1].equity),
        **({"b5_weight": str(run.weight)} if run.weight is not None else {}),
    }


def _monthly(rows: Sequence[Any], r: Sequence[float]) -> dict[str, float]:
    """Report only: the daily log returns summed by the UTC month of their measurement."""
    out: dict[str, float] = {}
    for d, x in zip(rows, r):
        k = d.ref_time.strftime("%Y-%m")
        out[k] = out.get(k, 0.0) + x
    return out


def intraday_drawdown(run: CellRun, hourly: BarSeries) -> dict[str, Any]:
    """Report only ("지표": 장중 낙폭): the largest fall from the running peak of measured equity to cash plus BTC at
    an hourly low. Holdings are those in effect at each hourly bar's start: a fill whose time is at or before
    the bar start counts, a fill inside the bar counts from the next bar (review 2 MINOR-09)."""
    levels = equity_levels(run)
    rows = run.ledger.daily
    trades = sorted((t for t in run.ledger.trades if not t.virtual), key=lambda t: t.fill_time)
    if not rows:
        return {"intraday_mdd": None, "measure_time": None, "basis": "no measurement"}
    peak, worst, at = levels[0], 0.0, None
    cash, qty = run.capital, Decimal(0)
    ti = 0
    t = rows[0].ref_time - DAY
    for d, level in zip(rows, levels[1:]):
        while t < d.ref_time:
            while ti < len(trades) and trades[ti].fill_time <= t:
                cash, qty = trades[ti].cash_after, trades[ti].qty_after
                ti += 1
            b = hourly.at_start(t)
            if b is not None and qty > 0 and peak > 0:
                v = float(cash + qty * b.low)
                if 1 - v / peak > worst:
                    worst, at = 1 - v / peak, utc_iso(t)
            t += HOUR
        peak = max(peak, level)
    return {"intraday_mdd": worst, "bar_start": at, "basis": "hourly low with holdings at the bar start, "
            "reference only"}


def mdd_path(run: CellRun) -> list[tuple[datetime, float]]:
    """The running daily MDD at every measurement (performance.max_drawdown_log order)."""
    levels = equity_levels(run)
    out, cum, peak, mdd = [], 0.0, 0.0, 0.0
    for d, a, b in zip(run.ledger.daily, levels, levels[1:]):
        cum += math.log(b / a)
        peak = max(peak, cum)
        mdd = max(mdd, 1 - math.exp(-(peak - cum)))
        out.append((d.ref_time, mdd))
    return out


def b_cap_report(run: CellRun, cal: lf.Calendar) -> dict[str, Any]:
    """B's cap report (E13): capped days, sell orders on capped days, cap-caused sells, sigma-missing days."""
    capped = sells_capped = cap_caused = missing = 0
    for rec in run.records:
        dec = rec["decision"]
        day = datetime.fromisoformat(rec["signal_day"].replace("Z", "+00:00"))
        if day > cal.last_regular:
            continue
        sig = dec.get("signal") or {}
        if sig.get("sigma") is None:
            missing += 1
            continue
        if not sig.get("capped"):
            continue
        capped += 1
        if dec.get("new") == lf.ORDER and (dec.get("order") or {}).get("side") == "sell":
            sells_capped += 1
            w = Decimal(dec["current_weight"]) if dec.get("current_weight") is not None else None
            if w is not None and lf.B_BASE > w - lf.BAND and Decimal(dec["target"]) <= w - lf.BAND:
                cap_caused += 1
    return {"capped_days": capped, "sell_orders_on_capped_days": sells_capped, "cap_caused_sell_orders": cap_caused,
            "sigma_missing_days": missing}


# --- f* --------------------------------------------------------------------------------------------------------

def fstar(strategy: str, daily: BarSeries, hourly: BarSeries, cal: lf.Calendar) -> dict[str, Any]:
    """f* of the judged cell (E9): VT-M60 break_even_fee_curve on full re-runs with only the fee changed."""
    base = lf.costs_for(lf.SCENARIO_JUDGED)

    def net_at(fee_bps: Decimal) -> FeeEval:
        run = run_cell(strategy, lf.SCENARIO_JUDGED, daily, hourly, cal, costs=costs_with_fee(base, fee_bps))
        levels = equity_levels(run)
        term = run.state.terminal or {}
        net = sum(math.log(b / a) for a, b in zip(levels, levels[1:]))  # E9: the metric order
        return FeeEval(net, None if term.get("status") == lf.LIQUIDATED else dict(term))
    out = break_even_fee_curve(net_at)
    out.update(kappa_bps=str(base.slippage_bps), impact_bps=str(base.impact_bps))
    return out


def p4(f: dict[str, Any]) -> dict[str, Any]:
    """P4 from the f* classification (preregistration table)."""
    cls = f.get("classification")
    if cls in ("root", "non_monotone"):
        v = f.get("value_bps")
        return {"status": PASS if v is not None and v >= P4_MIN_BPS else FAIL, "basis": v, "classification": cls}
    if cls == "jump":
        # the lower end of the 50 bp grid interval of the first downward crossing: the grid point with net > 0
        # before it, not the bisected bracket_bps
        grid = f.get("grid") or []
        grid_lo = next((grid[i - 1]["fee_bps"] for i in range(1, len(grid))
                        if grid[i - 1]["net"] > 0 >= grid[i]["net"]), None)
        return {"status": PASS if grid_lo is not None and grid_lo >= P4_MIN_BPS else FAIL, "basis": grid_lo,
                "classification": cls}
    if cls is not None and str(cls).startswith("above_"):
        return {"status": PASS, "basis": None, "classification": cls}
    if cls == "net_nonpositive_at_zero_fee":
        return {"status": FAIL, "basis": None, "classification": cls}
    return {"status": NOT_EVALUATED, "basis": None, "classification": cls}


# --- G2, G3 -----------------------------------------------------------------------------------------------------

def g2(snapshots: dict[str, dict[str, Any]], cal: lf.Calendar, through: datetime) -> dict[str, Any]:
    """Record dates J0 .. `through` with a VALID snapshot / record dates (>= 95 % is PASS)."""
    days, have, t = 0, 0, cal.j0
    missing = []
    while t <= through and t <= cal.j0 + 364 * DAY:
        days += 1
        if (snapshots.get(t.strftime("%Y-%m-%d")) or {}).get("status") == "VALID":
            have += 1
        else:
            missing.append(t.strftime("%Y-%m-%d"))
        t += DAY
    ratio = Fraction(have, days) if days else None
    return {"status": (PASS if ratio is not None and ratio >= G2_MIN else FAIL) if days else NOT_EVALUATED,
            "days": days, "with_snapshot": have, "ratio": None if ratio is None else str(ratio),
            "missing_dates": missing, "threshold": str(G2_MIN)}


def g3_pairs(fills: Sequence[dict[str, Any]], snapshots: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """G3 from regular E0 fills on the scheduled bar (E10): each fill is {side, ref_price, fill_time}."""
    pairs, no_snapshot = [], 0
    for f in fills:
        snap = snapshots.get(str(f["fill_time"])[:10]) or {}
        if snap.get("status") != "VALID":
            no_snapshot += 1
            continue
        mid = (Decimal(snap["best_bid"]) + Decimal(snap["best_ask"])) / 2
        sign = 1 if f["side"] == "buy" else -1
        pairs.append({"fill_time": f["fill_time"], "side": f["side"], "ref_price": str(f["ref_price"]),
                      "mid": str(mid), "s_bps": float(sign * (Decimal(str(f["ref_price"])) - mid) / mid * 10_000)})
    n = len(pairs)
    mean = sum(p["s_bps"] for p in pairs) / n if n else None
    status = NOT_ENOUGH_DATA if n < G3_MIN_SAMPLES else (PASS if mean is not None and mean <= G3_MAX_BPS else FAIL)
    return {"status": status, "samples": n, "mean_bps": mean, "threshold_bps": G3_MAX_BPS,
            "fills_without_snapshot": no_snapshot, "pairs": pairs}


def regular_e0_fills(run: CellRun) -> list[dict[str, Any]]:
    return [{"side": t.side, "ref_price": t.ref_price, "fill_time": utc_iso(t.fill_time)}
            for t in run.ledger.trades if not t.virtual and t.fill_kind == "primary"]


# --- final ledger and grade -----------------------------------------------------------------------------------

def final_ledger(daily: BarSeries, hourly: BarSeries, cal: lf.Calendar, *, until: datetime | None = None
                 ) -> dict[str, CellRun]:
    """Every cell (E6) and B5 of the candidates' cells, keyed strategy/scenario/fee/capital."""
    out: dict[str, CellRun] = {}
    for s in lf.STRATEGIES:
        for e in lf.SCENARIOS_DAILY:
            for fee in (lf.FEE_BPS, *FEES_SENSITIVITY):
                for cap in (lf.CAPITAL, CAPITAL_SENSITIVITY):
                    run = run_cell(s, e, daily, hourly, cal, fee_bps=fee, capital=cap, until=until)
                    out[cell_key(s, e, fee, cap)] = run
                    if s in lf.CANDIDATES:
                        b5 = run_b5(run, daily, hourly, cal, until=until)
                        if b5 is not None:
                            out[cell_key(f"B5-{s}", e, fee, cap)] = b5
    return out


def cell_key(strategy: str, scenario: str, fee_bps: int = lf.FEE_BPS, capital: Decimal = lf.CAPITAL) -> str:
    return f"{strategy}/{scenario}/{fee_bps}bp/{int(capital)}"


@dataclass(frozen=True)
class DailyLedgerFacts:
    """What the grade needs from the daily ledger (committed end states) and from operations."""

    g1_missing_total: int = 0
    g1_longest: int = 0
    progress: str = lf.ACTIVE  # E0 cell progress at the end of the daily ledger
    risk: str = lf.RISK_NONE
    deferred_not_evaluable: str | None = None
    risk_confirmation_unresolved: bool = False  # INVALID twice, or the final check NOT_EVALUATED as confirmation
    user_stopped: bool = False  # stop rule 2: the user stopped the study after a quality alert
    peeked: bool = False  # judgment data computed or seen before J0


def grade_candidate(c: str, cells: dict[str, CellRun], cal: lf.Calendar, *, quality_status: str, g3: dict[str, Any],
                    f: dict[str, Any], facts: DailyLedgerFacts) -> dict[str, Any]:
    """P1 - P4, the NOT_EVALUABLE conditions and the grade of candidate `c` ("판정 기준", "판정 등급")."""
    judged = cells[cell_key(c, "E0")]
    m = {e: metrics(cells[cell_key(c, e)]) for e in lf.SCENARIOS_DAILY}
    b5 = cells.get(cell_key(f"B5-{c}", "E0"))
    m_b5 = metrics(b5) if b5 is not None else None
    p1 = PASS if all((m[e]["annualized_net_log_return"] or 0) > 0 for e in lf.SCENARIOS_DAILY) else FAIL
    net, mdd = m["E0"]["annualized_net_log_return"], m["E0"]["daily_mdd"]
    cap = b_cap_report(judged, cal) if c == "B" else None
    if m_b5 is None:
        p2: dict[str, Any] = {"status": NOT_EVALUATED, "reason": "B5 unavailable (a measurement has no value)"}
    elif c == "A":
        p2 = {"status": PASS if net > m_b5["annualized_net_log_return"] else FAIL,
              "net": net, "b5_net": m_b5["annualized_net_log_return"]}
    else:
        ok = mdd <= m_b5["daily_mdd"] - P2_B_MDD_MARGIN and net >= m_b5["annualized_net_log_return"] - P2_B_NET_MARGIN
        p2 = {"status": PASS if ok else FAIL, "mdd": mdd, "b5_mdd": m_b5["daily_mdd"], "net": net,
              "b5_net": m_b5["annualized_net_log_return"]}
        if cap is not None and cap["capped_days"] < B_P2_MIN_CAPPED_DAYS:
            p2 = p2 | {"status": NOT_TESTED, "computed": p2["status"]}
    p3 = PASS if mdd is not None and mdd <= P3_MAX_MDD else FAIL
    p4r = p4(f)
    reasons = []
    if quality_status != PASS:
        reasons.append(f"final quality {quality_status}")
    if facts.g1_missing_total > 7:
        reasons.append("g1_missing_over_7")
    if facts.g1_longest >= 3:
        reasons.append("g1_missing_3_consecutive")
    if g3["status"] == FAIL:
        reasons.append("g3_fail")
    term = (judged.state.terminal or {}).get("status")
    if term == lf.EXIT_BAR_MISSING:
        reasons.append("exit_bar_missing")
    if any(m[e]["n_returns"] != lf.PERIOD_DAYS for e in lf.SCENARIOS_DAILY):
        reasons.append("measurement_without_value (D10): N != 365")
    if facts.risk_confirmation_unresolved:
        reasons.append("risk_confirmation_unresolved")
    if facts.progress == lf.NOT_EVALUABLE:
        reasons.append("daily_ledger_not_evaluable")
    if c == "A" and not any((r["decision"].get("signal") or {}).get("signal") == 1 for r in judged.records
                            if datetime.fromisoformat(r["signal_day"].replace("Z", "+00:00")) <= cal.last_regular):
        reasons.append("a_never_held (하락장 회피)")
    if facts.peeked:
        reasons.append("judgment_data_before_j0")
    if facts.user_stopped:
        reasons.append("user_stopped_after_quality_alert")
    p_status = {"P1": p1, "P2": p2["status"], "P3": p3, "P4": p4r["status"]}
    risk_stop = facts.progress == lf.STOPPED_RISK
    p2_ok = p2["status"] in (PASS, NOT_TESTED)
    if risk_stop:
        grade, why = NOT_MET, "stop rule 1: risk stop confirmed"
    elif reasons:
        grade, why = NOT_EVALUABLE, "; ".join(reasons)
    elif p4r["status"] == NOT_EVALUATED and FAIL not in (p1, p2["status"], p3):
        grade, why = NOT_EVALUABLE, "P4 NOT_EVALUATED and no FAIL in P1 - P3"
    elif p1 == PASS and p2_ok and p3 == PASS and p4r["status"] == PASS:
        grade, why = LIVE_REVIEW_CANDIDATE, None
    elif p1 == PASS and p2_ok and p4r["status"] == PASS and mdd is not None and P3_MAX_MDD < mdd <= RISK_REVIEW_MAX_MDD:
        grade, why = RISK_REVIEW, None
    else:
        grade, why = NOT_MET, None
    suffix = " (P2 NOT_TESTED, 고정 비중 보유로 판정)" if p2["status"] == NOT_TESTED and grade in (
        LIVE_REVIEW_CANDIDATE, RISK_REVIEW) else ""
    return {"candidate": c, "grade": grade + suffix, "grade_reason": why, "criteria": p_status, "P2": p2, "P4": p4r,
            "f_star": f, "metrics": m, "b5": m_b5, "b_cap": cap, "terminal": judged.state.terminal,
            "not_evaluable_conditions": reasons, "calmar": m["E0"]["calmar"],
            "annual_turnover": m["E0"]["annual_turnover"]}


def promotion_order(grades: dict[str, dict[str, Any]]) -> list[str]:
    """Both LIVE_REVIEW_CANDIDATE: higher E0 Calmar first (MDD 0 counts highest); undefined or within 0.1:
    lower annual turnover, then B."""
    both = [c for c in lf.CANDIDATES if grades[c]["grade"].startswith(LIVE_REVIEW_CANDIDATE)]
    if len(both) < 2:
        return both

    def cal_(c: str) -> float | None:
        m = grades[c]["metrics"]["E0"]
        return math.inf if m["daily_mdd"] == 0 else m["calmar"]
    a, b = cal_("A"), cal_("B")
    if a is not None and b is not None and (math.isinf(a) != math.isinf(b) or abs(a - b) >= CALMAR_TIE):
        return ["A", "B"] if a > b else ["B", "A"]
    ta, tb = grades["A"]["annual_turnover"], grades["B"]["annual_turnover"]
    return ["A", "B"] if ta < tb else ["B", "A"]


# --- risk-stop confirmation (stop rule 1) ----------------------------------------------------------------------

def confirmation_last_day(cal: lf.Calendar, check_end: datetime) -> datetime:
    """The last signal day whose measurement ((D + 1) 01:00 UTC) is before the check's exclusive end (E11)."""
    day = check_end - 2 * DAY
    while lf.MEASURE.ref_time(day) >= check_end:
        day -= DAY
    return max(cal.d0, min(day, cal.final))


def confirm_risk(candidate: str, daily: BarSeries, hourly: BarSeries, cal: lf.Calendar,
                 check_end: datetime) -> dict[str, Any]:
    """Recompute the candidate's E0 cell from D_0 through the check window with that check's data (E11):
    `exceeded` when the recomputed daily MDD is above 30 % at any measurement (stop confirmed)."""
    last = confirmation_last_day(cal, check_end)
    run = run_cell(candidate, lf.SCENARIO_JUDGED, daily, hourly, cal, until=last)
    path = mdd_path(run)
    over = [t for t, v in path if v > lf.RISK_STOP_MDD]
    return {"candidate": candidate, "check_end": utc_iso(check_end), "last_signal_day": utc_iso(last),
            "last_measure": utc_iso(path[-1][0]) if path else None, "max_mdd": max((v for _, v in path), default=None),
            "exceeded": bool(over), "first_exceed_time": utc_iso(over[0]) if over else None, "run": run}


def interim(daily: BarSeries, hourly: BarSeries, cal: lf.Calendar, t: int) -> dict[str, Any]:
    """Interim report t (90 / 180 / 270): M_0 .. M_t, provisional B5 (E12). Report only."""
    if t not in INTERIM_DAYS:
        raise lf.LtFwdError(f"interim reports are at {INTERIM_DAYS}, not {t}")
    until = cal.j0 + (t - 1) * DAY
    out: dict[str, Any] = {"t": t, "through_measure": utc_iso(lf.MEASURE.ref_time(until)), "cells": {}}
    for s in lf.STRATEGIES:
        run = run_cell(s, lf.SCENARIO_JUDGED, daily, hourly, cal, until=until)
        out["cells"][s] = metrics(run)
        if s in lf.CANDIDATES:
            b5 = run_b5(run, daily, hourly, cal, until=until)
            out["cells"][f"B5-{s}"] = metrics(b5) if b5 is not None else {"unavailable": "a measurement has no value"}
    out["label"] = "INTERIM_REPORT_ONLY (no pass is declared; values and rules do not change)"
    return out


def evaluation_runner(daily: BarSeries, hourly: BarSeries, cal: lf.Calendar) -> Callable[[str], dict[str, Any]]:
    """f* per candidate, cached (the most expensive part of the final evaluation)."""
    cache: dict[str, dict[str, Any]] = {}

    def get(c: str) -> dict[str, Any]:
        if c not in cache:
            cache[c] = fstar(c, daily, hourly, cal)
        return cache[c]
    return get
