"""LT-FWD-02 evaluation (preregistration docs/research_lowturn_ddc20_preregistration.md, sections 5 - 7 and 9.3).

Pure and offline, like the engine (lt_fwd_ddc.py). The inherited calculations come from LT-FWD-01
(src/moneylab/backtest/lt_fwd_eval.py, not changed): the quality checks Q1 - Q7 (`quality`, with this study's
windows), the metrics, f* and P4, G2 and G3, and B5 (`run_b5` on the DDC cell is B5-D). This module adds

- windows        the readiness check [R - 30 d, R), weekly checks [D_0, Monday) from the first Monday with at
                 least 7 expected daily buckets, the final check [D_0, J0 + 365 d) (9.3)
- final ledger   DDC, B2, B3 and B5-D over E0 / E1 / E2 x 5 / 15 / 25 / 50 bp x 10,000,000 / 1,000,000 KRW (6)
- DDC report     fills by rule, refusals, cancels by reason, N_ctrl and its unfilled count, reduced month-end
                 buys, the lock, the decision-basis drawdown (6)
- grade          P1 - P4 and the grading order table of section 7, CONTROL_NOT_ACTIVATED, the comparison of
                 grades across interpretations
- risk confirm   stop rule 1 recomputation of the DDC E0 cell; interim reports (report only)

Choices the preregistration leaves open are in EVAL_DECISIONS and docs/lt_fwd_02_implementation_decisions.md.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal, localcontext
from typing import Any

from moneylab.backtest import lt_fwd as lf
from moneylab.backtest import lt_fwd_ddc as ddc
from moneylab.backtest import lt_fwd_eval as ev
from moneylab.backtest.costs import FEE_SCENARIOS_BPS, PRECISION, CostModel
from moneylab.backtest.data import BarSeries
from moneylab.backtest.order_rules import plan_buy
from moneylab.backtest.vt_m60 import FeeEval, break_even_fee_curve, costs_with_fee, order_rules
from moneylab.domain.bars import utc_iso

PASS, FAIL, NOT_EVALUATED = ev.PASS, ev.FAIL, ev.NOT_EVALUATED
NOT_EVALUABLE, LIVE_REVIEW_CANDIDATE, RISK_REVIEW, NOT_MET = (
    ev.NOT_EVALUABLE, ev.LIVE_REVIEW_CANDIDATE, ev.RISK_REVIEW, ev.NOT_MET)
NOT_MET_RISK = "NOT_MET(위험)"
UNAVAILABLE = "UNAVAILABLE"
CONTROL_NOT_ACTIVATED = ("CONTROL_NOT_ACTIVATED: 40% 고정 목표 대비 추가 축소 체결 없음, P2 결과는 H2의 근거가 아님")
DIFFERS_BY_INTERPRETATION = "해석마다 다름"

DAY = timedelta(days=1)
READINESS_DAYS = 30
FEES = (25, 5, 15, 50)
CAPITALS = (lf.CAPITAL, Decimal(1_000_000))
BASELINES = ("B2", "B3")

EVAL_DECISIONS = (
    "F1 quality windows (9.3): readiness [R - 30 d, R), weekly [D_0, Monday) from the first Monday M with "
    "M - D_0 >= 7 days (7 expected daily buckets), final [D_0, J0 + 365 d); Q1 - Q7 are LT-FWD-01 `quality`",
    "F2 final ledger cells (6): DDC, B2, B3 x E0 / E1 / E2 x 25 / 5 / 15 / 50 bp x 10,000,000 / 1,000,000 KRW, each "
    "from its own initial state, and B5-D of every DDC cell (LT-FWD-01 run_b5 / E7 on the DDC cell, with the cell's "
    "own cost model of F10)",
    "F3 N_ctrl counts the judged cell's filled non-virtual sells whose placing decision recorded control.counted "
    "(engine X6); with no judged-cell final ledger it is UNAVAILABLE, never 0",
    "F4 the unfilled count: decisions with control.counted whose new sell was REFUSED, or whose order has no "
    "non-virtual fill by the end of the period (cancelled, carried to the end, or cancelled by the exit)",
    "F5 the reduced month-end buy count: decisions with month_end_40.reduced (engine X7)",
    "F6 the decision-basis drawdown: max of 1 - E_D / H_D over TARGET decisions (INPUT_MISSING and the exit plan "
    "excluded), from the decision signal items",
    "F7 grading order (section 7): risk stop -> NOT_MET(위험); NOT_EVALUABLE conditions; P2 NOT_EVALUATED with P1 "
    "or P3 FAIL -> NOT_MET; P2 NOT_EVALUATED -> NOT_EVALUABLE; else the LT-FWD-01 table (P4 NOT_EVALUATED with no "
    "FAIL in P1 - P3 -> NOT_EVALUABLE, LIVE_REVIEW_CANDIDATE, RISK_REVIEW, NOT_MET)",
    "F8 the grade name compared across interpretations is `grade` (NOT_MET(위험) is its own name); the "
    "CONTROL_NOT_ACTIVATED flag is not part of the name",
    "F9 the NOT_EVALUABLE conditions are LT-FWD-01's without 'A never held'; 'ambiguity' is a caller's fact and is "
    "left out when grading one interpretation",
    "F11 with a DDC judged cell missing from the final ledger the grade keeps the row order: a confirmed risk stop "
    "is row 1, else row 2 (final_ledger_unavailable); P1 and P3 are FAIL, P2 NOT_EVALUATED, N_ctrl UNAVAILABLE",
    "F10 the cost grid of CostModel.scenario has no 50 bp; a 50 bp cell is the scenario's 25 bp cost model with only "
    "the fee changed (vt_m60.costs_with_fee, as the f* re-runs); 5 / 15 / 25 bp cells use the grid",
    "F12 a judged final ledger with N != 365 measured days (D10) is an incomplete reconstruction: in the grade "
    "N_ctrl is UNAVAILABLE (the partial count is reported as n_ctrl_on_incomplete_ledger) and no "
    "CONTROL_NOT_ACTIVATED label is added; interim reports count N_ctrl on their partial run as before",
)


# --- windows (9.3) ------------------------------------------------------------------------------------------------

def readiness_window(cal: lf.Calendar) -> tuple[datetime, datetime]:
    return cal.r_day - READINESS_DAYS * DAY, cal.r_day


first_weekly_monday = ddc.first_weekly_monday


def weekly_window(cal: lf.Calendar, monday: datetime) -> tuple[datetime, datetime]:
    if monday.weekday() != 0:
        raise lf.LtFwdError(f"{utc_iso(monday)} is not a Monday")
    if monday < first_weekly_monday(cal):
        raise lf.LtFwdError(f"{utc_iso(monday)} is before the first weekly check {utc_iso(first_weekly_monday(cal))}")
    return cal.d0, monday


def final_window(cal: lf.Calendar) -> tuple[datetime, datetime]:
    return cal.d0, cal.j0 + lf.PERIOD_DAYS * DAY


# --- cells ------------------------------------------------------------------------------------------------------

def cell_costs(scenario: str, fee_bps: int, capital: Decimal) -> CostModel:
    """F10: the grid model, or the 25 bp model with only the fee changed."""
    if fee_bps in FEE_SCENARIOS_BPS:
        return lf.costs_for(scenario, fee_bps, capital)
    return costs_with_fee(lf.costs_for(scenario, lf.FEE_BPS, capital), Decimal(fee_bps))


def run_cell(strategy: str, scenario: str, daily: BarSeries, hourly: BarSeries, cal: lf.Calendar, *,
             fee_bps: int = lf.FEE_BPS, capital: Decimal = lf.CAPITAL, until: datetime | None = None,
             costs: CostModel | None = None) -> ev.CellRun:
    costs = costs or cell_costs(scenario, fee_bps, capital)
    st, led, recs = ddc.run_path(strategy, scenario, daily, hourly, cal, capital=capital, fee_bps=fee_bps,
                                 until=until, costs=costs)
    return ev.CellRun(strategy, scenario, fee_bps, capital, st, led, recs)


def run_b5d(cand: ev.CellRun, daily: BarSeries, hourly: BarSeries, cal: lf.Calendar, *,
             until: datetime | None = None) -> ev.CellRun | None:
    """B5-D of a DDC cell: LT-FWD-01 run_b5 (E7) with the cell's own cost model (F10)."""
    wbar = ev.mean_weight(cand)
    if wbar is None:
        return None
    weight = wbar
    costs = cell_costs(cand.scenario, cand.fee_bps, cand.capital)
    d0_bar = daily.at_start(cal.d0)
    if weight > 0 and d0_bar is not None:
        with localcontext() as ctx:
            ctx.prec = PRECISION
            if plan_buy(weight * cand.capital, d0_bar.close, costs, order_rules()).leg is None:
                weight = Decimal(0)
    initial = lf.CellState("B5", cand.scenario, cand.capital, entry_phase=True, capital=cand.capital)
    st, led, recs = lf.run_path("B5", cand.scenario, daily, hourly, cal, decider=lf.fixed_decider(weight, True),
                                costs=costs, initial=initial, until=until)
    return ev.CellRun("B5-D", cand.scenario, cand.fee_bps, cand.capital, st, led, recs, weight=wbar)


def final_ledger(daily: BarSeries, hourly: BarSeries, cal: lf.Calendar, *, until: datetime | None = None
                 ) -> dict[str, ev.CellRun]:
    """Every cell of section 6 (F2), keyed strategy/scenario/fee/capital."""
    out: dict[str, ev.CellRun] = {}
    for s in ddc.STRATEGIES:
        for e in lf.SCENARIOS_DAILY:
            for fee in FEES:
                for cap in CAPITALS:
                    run = run_cell(s, e, daily, hourly, cal, fee_bps=fee, capital=cap, until=until)
                    out[ev.cell_key(s, e, fee, cap)] = run
                    if s == ddc.CANDIDATE:
                        b5 = run_b5d(run, daily, hourly, cal, until=until)
                        if b5 is not None:
                            out[ev.cell_key("B5-D", e, fee, cap)] = b5
    return out


# --- DDC report (6) ---------------------------------------------------------------------------------------------

def _decisions_by_day(run: ev.CellRun) -> dict[str, dict[str, Any]]:
    return {r["decision"]["decision_day"]: r["decision"] for r in run.records}


def _fills(run: ev.CellRun) -> list[dict[str, Any]]:
    return [b for r in run.records for b in r["fills_booked"]]


def ddc_report(run: ev.CellRun | None, cal: lf.Calendar) -> dict[str, Any]:
    if run is None:
        return {"n_ctrl": UNAVAILABLE, "reason": "no final ledger of the judged cell"}
    decisions = _decisions_by_day(run)
    fills = _fills(run)
    real = [f for f in fills if not f["virtual"]]
    filled_days = {f["order"]["decision_day"] for f in real}
    by_rule = dict.fromkeys((ddc.INITIAL_ENTRY, ddc.ZERO_EXIT, ddc.DAILY_REDUCE, ddc.MONTH_END), 0)
    for f in real:
        rule = str(decisions[f["order"]["decision_day"]].get("rule"))
        by_rule[rule] = by_rule.get(rule, 0) + 1
    cancels = dict.fromkeys(ddc.CANCEL_REASONS, 0)
    keeps = dict.fromkeys(ddc.KEEP_REASONS, 0)
    for d in decisions.values():
        if "cancelled" in d:
            cancels[d["cancelled"]["reason"]] += 1
        if "kept" in d:
            keeps[d["kept"]["reason"]] += 1
    n_ctrl = sum(1 for f in real if f["order"]["side"] == "sell"
                 and decisions[f["order"]["decision_day"]].get("control", {}).get("counted"))
    unfilled = sum(1 for day, d in decisions.items() if d.get("control", {}).get("counted") and (
        d["new"] == lf.REFUSED or (d["new"] == lf.ORDER and day not in filled_days)))
    reduced = sum(1 for d in decisions.values() if d.get("month_end_40", {}).get("reduced"))
    with localcontext() as ctx:
        ctx.prec = PRECISION
        dds = [1 - Decimal(d["signal"]["equity"]) / Decimal(d["signal"]["high"]) for d in decisions.values()
               if d.get("result") == lf.TARGET and d.get("signal")]
    st = run.state
    return {"n_ctrl": n_ctrl, "n_ctrl_unfilled": unfilled, "reduced_month_end_buys": reduced,
            "fills_by_rule": by_rule, "refusals": sum(1 for d in decisions.values() if d.get("new") == lf.REFUSED),
            "cancels_by_reason": cancels, "keeps_by_reason": keeps,
            "decision_basis_max_drawdown": str(max(dds)) if dds else None,
            "locked": getattr(st, "ddc", None) == ddc.LOCKED, "lock": getattr(st, "lock", None),
            "strategy_state": getattr(st, "ddc", None)}


# --- f* (P4) ----------------------------------------------------------------------------------------------------

def fstar(daily: BarSeries, hourly: BarSeries, cal: lf.Calendar) -> dict[str, Any]:
    """LT-FWD-01 E9 on the DDC judged cell: full re-runs with only the fee changed."""
    base = lf.costs_for(lf.SCENARIO_JUDGED)

    def net_at(fee_bps: Decimal) -> FeeEval:
        run = run_cell(ddc.CANDIDATE, lf.SCENARIO_JUDGED, daily, hourly, cal, costs=costs_with_fee(base, fee_bps))
        levels = ev.equity_levels(run)
        term = run.state.terminal or {}
        net = sum(math.log(b / a) for a, b in zip(levels, levels[1:]))
        return FeeEval(net, None if term.get("status") == lf.LIQUIDATED else dict(term))
    out = break_even_fee_curve(net_at)
    out.update(kappa_bps=str(base.slippage_bps), impact_bps=str(base.impact_bps))
    return out


# --- grade (7) --------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Facts:
    """What the grade needs from the daily ledger and operations (LT-FWD-01 DailyLedgerFacts)."""

    g1_missing_total: int = 0
    g1_longest: int = 0
    progress: str = lf.ACTIVE
    risk: str = lf.RISK_NONE
    risk_confirmation_unresolved: bool = False
    user_stopped: bool = False
    peeked: bool = False
    ambiguity: bool = False  # an interpretation-dependent grade; left out per interpretation (F9)


def not_evaluable_conditions(cells: dict[str, ev.CellRun], *, quality_status: str, g3: dict[str, Any],
                             facts: Facts, with_ambiguity: bool = True) -> list[str]:
    reasons = []
    missing = [e for e in lf.SCENARIOS_DAILY if ev.cell_key(ddc.CANDIDATE, e) not in cells]
    if missing:
        reasons.append(f"final_ledger_unavailable: {', '.join(missing)}")
    judged = cells.get(ev.cell_key(ddc.CANDIDATE, "E0"))
    if quality_status != PASS:
        reasons.append(f"final quality {quality_status}")
    if facts.g1_missing_total > 7:
        reasons.append("g1_missing_over_7")
    if facts.g1_longest >= 3:
        reasons.append("g1_missing_3_consecutive")
    if g3["status"] == FAIL:
        reasons.append("g3_fail")
    if judged is not None and (judged.state.terminal or {}).get("status") == lf.EXIT_BAR_MISSING:
        reasons.append("exit_bar_missing")
    if any(len(cells[ev.cell_key(ddc.CANDIDATE, e)].ledger.daily) != lf.PERIOD_DAYS for e in lf.SCENARIOS_DAILY
           if e not in missing):
        reasons.append("measurement_without_value (D10): N != 365")
    if facts.risk_confirmation_unresolved:
        reasons.append("risk_confirmation_unresolved")
    if facts.progress == lf.NOT_EVALUABLE:
        reasons.append("daily_ledger_not_evaluable")
    if facts.peeked:
        reasons.append("judgment_data_before_j0")
    if facts.user_stopped:
        reasons.append("user_stopped_after_quality_alert")
    if with_ambiguity and facts.ambiguity:
        reasons.append("interpretation_dependent_grade")
    return reasons


def grade(cells: dict[str, ev.CellRun], cal: lf.Calendar, *, quality_status: str, g3: dict[str, Any],
          f: dict[str, Any], facts: Facts, with_ambiguity: bool = True) -> dict[str, Any]:
    """P1 - P4 and the grade of DDC-20 by the section 7 order table (F7)."""
    judged = cells.get(ev.cell_key(ddc.CANDIDATE, "E0"))
    m = {e: ev.metrics(cells[ev.cell_key(ddc.CANDIDATE, e)]) for e in lf.SCENARIOS_DAILY
         if ev.cell_key(ddc.CANDIDATE, e) in cells}
    b5 = cells.get(ev.cell_key("B5-D", "E0"))
    m_b5 = ev.metrics(b5) if b5 is not None else None
    p1 = PASS if len(m) == len(lf.SCENARIOS_DAILY) and all(
        (m[e]["annualized_net_log_return"] or 0) > 0 for e in lf.SCENARIOS_DAILY) else FAIL
    net, mdd = (m["E0"]["annualized_net_log_return"], m["E0"]["daily_mdd"]) if "E0" in m else (None, None)
    if m_b5 is None or m_b5["daily_mdd"] is None or net is None or mdd is None:
        p2: dict[str, Any] = {"status": NOT_EVALUATED, "reason": "B5-D cannot be computed"}
    else:
        ok = mdd <= m_b5["daily_mdd"] - ev.P2_B_MDD_MARGIN and net >= m_b5["annualized_net_log_return"] - ev.P2_B_NET_MARGIN
        p2 = {"status": PASS if ok else FAIL, "mdd": mdd, "b5_mdd": m_b5["daily_mdd"], "net": net,
              "b5_net": m_b5["annualized_net_log_return"]}
    p3 = PASS if mdd is not None and mdd <= ev.P3_MAX_MDD else FAIL
    p4r = ev.p4(f)
    reasons = not_evaluable_conditions(cells, quality_status=quality_status, g3=g3, facts=facts,
                                       with_ambiguity=with_ambiguity)
    report = ddc_report(judged, cal)
    if judged is not None and len(judged.ledger.daily) != lf.PERIOD_DAYS:  # F12: an incomplete reconstruction
        report = report | {"n_ctrl": UNAVAILABLE, "n_ctrl_on_incomplete_ledger": report["n_ctrl"],
                           "reason": f"the judged final ledger has {len(judged.ledger.daily)} of {lf.PERIOD_DAYS} "
                                     "measured days (D10): N_ctrl is not counted on it"}
    if facts.progress == lf.STOPPED_RISK:
        name, row, why = NOT_MET_RISK, 1, "stop rule 1: risk stop confirmed"
    elif reasons:
        name, row, why = NOT_EVALUABLE, 2, "; ".join(reasons)
    elif p2["status"] == NOT_EVALUATED and FAIL in (p1, p3):
        name, row, why = NOT_MET, 3, "P2 NOT_EVALUATED and P1 or P3 FAIL"
    elif p2["status"] == NOT_EVALUATED:
        name, row, why = NOT_EVALUABLE, 4, "P2 NOT_EVALUATED"
    elif p4r["status"] == NOT_EVALUATED and FAIL not in (p1, p2["status"], p3):
        name, row, why = NOT_EVALUABLE, 5, "P4 NOT_EVALUATED and no FAIL in P1 - P3"
    elif p1 == PASS and p2["status"] == PASS and p3 == PASS and p4r["status"] == PASS:
        name, row, why = LIVE_REVIEW_CANDIDATE, 5, None
    elif (p1 == PASS and p2["status"] == PASS and p4r["status"] == PASS and mdd is not None
          and ev.P3_MAX_MDD < mdd <= ev.RISK_REVIEW_MAX_MDD):
        name, row, why = RISK_REVIEW, 5, None
    else:
        name, row, why = NOT_MET, 5, None
    control = report["n_ctrl"] == 0
    label = name + (f" ({CONTROL_NOT_ACTIVATED})" if control else "")
    return {"candidate": ddc.CANDIDATE, "grade": name, "grade_label": label, "grading_row": row,
            "grade_reason": why, "control_not_activated": control if report["n_ctrl"] != UNAVAILABLE else None,
            "criteria": {"P1": p1, "P2": p2["status"], "P3": p3, "P4": p4r["status"]}, "P2": p2, "P4": p4r,
            "f_star": f, "metrics": m, "b5_d": m_b5, "ddc": report,
            "terminal": None if judged is None else judged.state.terminal,
            "b2_e0": ev.metrics(cells[ev.cell_key("B2", "E0")]) if ev.cell_key("B2", "E0") in cells else None,
            "not_evaluable_conditions": reasons}


def combine_interpretations(grades: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Section 7 / inherited known limit 3: one grade per interpretation (each graded without the ambiguity
    condition), then compared once by grade name only (F8)."""
    if not grades:
        raise lf.LtFwdError("no interpretation to compare")
    names = {g["grade"] for g in grades}
    flags = {g["control_not_activated"] for g in grades}
    name = grades[0]["grade"] if len(names) == 1 else NOT_EVALUABLE
    flag: Any = grades[0]["control_not_activated"] if len(flags) == 1 else DIFFERS_BY_INTERPRETATION
    return {"grade": name, "names_by_interpretation": [g["grade"] for g in grades],
            "reason": None if len(names) == 1 else "interpretation_dependent_grade",
            "control_not_activated": flag,
            "control_by_interpretation": [g["control_not_activated"] for g in grades]}


# --- stop rule 1 and interim reports ------------------------------------------------------------------------------

def confirm_risk(daily: BarSeries, hourly: BarSeries, cal: lf.Calendar, check_end: datetime) -> dict[str, Any]:
    """LT-FWD-01 E11 on the DDC E0 cell."""
    last = ev.confirmation_last_day(cal, check_end)
    run = run_cell(ddc.CANDIDATE, lf.SCENARIO_JUDGED, daily, hourly, cal, until=last)
    path = ev.mdd_path(run)
    over = [t for t, v in path if v > lf.RISK_STOP_MDD]
    return {"candidate": ddc.CANDIDATE, "check_end": utc_iso(check_end), "last_signal_day": utc_iso(last),
            "last_measure": utc_iso(path[-1][0]) if path else None, "max_mdd": max((v for _, v in path), default=None),
            "exceeded": bool(over), "first_exceed_time": utc_iso(over[0]) if over else None, "run": run}


def interim(daily: BarSeries, hourly: BarSeries, cal: lf.Calendar, t: int) -> dict[str, Any]:
    """LT-FWD-01 E12 for DDC, B2, B3 and a provisional B5-D (report only)."""
    if t not in ev.INTERIM_DAYS:
        raise lf.LtFwdError(f"interim reports are at {ev.INTERIM_DAYS}, not {t}")
    until = cal.j0 + (t - 1) * DAY
    out: dict[str, Any] = {"t": t, "through_measure": utc_iso(lf.MEASURE.ref_time(until)), "cells": {}}
    for s in ddc.STRATEGIES:
        run = run_cell(s, lf.SCENARIO_JUDGED, daily, hourly, cal, until=until)
        out["cells"][s] = ev.metrics(run)
        if s == ddc.CANDIDATE:
            b5 = run_b5d(run, daily, hourly, cal, until=until)
            out["cells"]["B5-D"] = ev.metrics(b5) if b5 is not None else {"unavailable": "a measurement has no value"}
            out["ddc"] = ddc_report(run, cal)
    out["label"] = "INTERIM_REPORT_ONLY (no pass is declared; values and rules do not change)"
    return out


def evaluation_runner(daily: BarSeries, hourly: BarSeries, cal: lf.Calendar) -> Callable[[], dict[str, Any]]:
    cache: dict[str, dict[str, Any]] = {}

    def get() -> dict[str, Any]:
        if "f" not in cache:
            cache["f"] = fstar(daily, hourly, cal)
        return cache["f"]
    return get
