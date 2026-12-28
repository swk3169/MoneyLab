"""LT-FWD-02 evaluation (src/moneylab/backtest/lt_fwd_ddc_eval.py) on synthetic bars."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from moneylab.backtest import lt_fwd as lf
from moneylab.backtest import lt_fwd_ddc as ddc
from moneylab.backtest import lt_fwd_ddc_eval as dev
from moneylab.backtest import lt_fwd_eval as ev

from tests.test_lt_fwd_ddc import CAL, CRASH, DAY, FLAT, LOCK_PATH, R, REBOUND_PATH, bars, prices, series


@pytest.fixture(scope="module")
def flat_cells():
    cells = {}
    for e in lf.SCENARIOS_DAILY:
        cells[ev.cell_key("DDC", e)] = dev.run_cell("DDC", e, *FLAT, CAL)
    cells[ev.cell_key("B5-D", "E0")] = dev.run_b5d(cells[ev.cell_key("DDC", "E0")], *FLAT, CAL)
    cells[ev.cell_key("B2", "E0")] = dev.run_cell("B2", "E0", *FLAT, CAL)
    return cells


G3_OK = {"status": dev.PASS}
F_PASS = {"classification": "above_200"}
F_FAIL = {"classification": "net_nonpositive_at_zero_fee"}
F_NONE = {"classification": None}


def fake_metrics(values):
    def metrics(run):
        net, mdd = values[run.strategy if run.strategy != "DDC" else ("DDC", run.scenario)]
        return {"annualized_net_log_return": net, "daily_mdd": mdd, "n_returns": 365}
    return metrics


GOOD = {("DDC", "E0"): (0.10, 0.10), ("DDC", "E1"): (0.09, 0.10), ("DDC", "E2"): (0.08, 0.10),
        "B5-D": (0.10, 0.15), "B2": (0.2, 0.4)}


# --- windows ---------------------------------------------------------------------------------------------------

def test_quality_windows_of_section_9_3():
    assert dev.readiness_window(CAL) == (R - 30 * DAY, R)
    first = dev.first_weekly_monday(CAL)
    assert first.weekday() == 0 and first - CAL.d0 >= 7 * DAY and first - 7 * DAY - CAL.d0 < 7 * DAY
    assert dev.weekly_window(CAL, first) == (CAL.d0, first)
    with pytest.raises(lf.LtFwdError):
        dev.weekly_window(CAL, first - 7 * DAY)
    with pytest.raises(lf.LtFwdError):
        dev.weekly_window(CAL, first + DAY)
    assert dev.final_window(CAL) == (CAL.d0, CAL.j0 + 365 * DAY)


# --- DDC report --------------------------------------------------------------------------------------------------

def test_report_of_a_lock_after_a_full_exit():
    rep = dev.ddc_report(dev.run_cell("DDC", "E0", *LOCK_PATH, CAL, until=CRASH + 5 * DAY), CAL)
    assert rep["n_ctrl"] == 1 and rep["n_ctrl_unfilled"] == 0
    assert rep["fills_by_rule"][ddc.INITIAL_ENTRY] == 1 and rep["fills_by_rule"][ddc.ZERO_EXIT] == 1
    assert rep["locked"] and rep["lock"]["day"] == "2023-01-16T00:00:00Z"
    assert Decimal(rep["decision_basis_max_drawdown"]) > Decimal(3) / 19


def test_report_counts_the_reduced_month_end_buy():
    rep = dev.ddc_report(dev.run_cell("DDC", "E0", *REBOUND_PATH, CAL, until=datetime(2023, 2, 3, tzinfo=UTC)), CAL)
    assert rep["reduced_month_end_buys"] == 1 and rep["n_ctrl"] == 1 and not rep["locked"]
    assert rep["fills_by_rule"][ddc.MONTH_END] == 1


def test_report_counts_an_unfilled_counted_sell_and_unavailable():
    run = dev.run_cell("DDC", "E0", *LOCK_PATH, CAL, until=CRASH + 3 * DAY, capital=Decimal(20_000),
                       costs=lf.costs_for("E0", lf.FEE_BPS, Decimal(20_000)))
    rep = dev.ddc_report(run, CAL)
    assert rep["n_ctrl"] == 0 and rep["n_ctrl_unfilled"] == 1 and rep["refusals"] == 1 and rep["locked"]
    assert dev.ddc_report(None, CAL)["n_ctrl"] == dev.UNAVAILABLE


# --- grade ---------------------------------------------------------------------------------------------------------

def test_flat_year_grades_not_met_with_control_not_activated(flat_cells):
    g = dev.grade(flat_cells, CAL, quality_status=dev.PASS, g3=G3_OK, f=F_FAIL, facts=dev.Facts())
    assert g["criteria"]["P1"] == dev.FAIL and g["grade"] == dev.NOT_MET and g["grading_row"] == 5
    assert g["control_not_activated"] is True and dev.CONTROL_NOT_ACTIVATED in g["grade_label"]
    assert g["b2_e0"] is not None


def test_row_1_risk_stop_comes_first(flat_cells):
    g = dev.grade(flat_cells, CAL, quality_status="INVALID", g3=G3_OK, f=F_PASS,
                  facts=dev.Facts(progress=lf.STOPPED_RISK))
    assert (g["grade"], g["grading_row"]) == (dev.NOT_MET_RISK, 1)


def test_row_2_not_evaluable_conditions(flat_cells):
    g = dev.grade(flat_cells, CAL, quality_status="INVALID", g3=G3_OK, f=F_PASS, facts=dev.Facts())
    assert (g["grade"], g["grading_row"]) == (dev.NOT_EVALUABLE, 2)
    for facts in (dev.Facts(g1_missing_total=8), dev.Facts(g1_longest=3), dev.Facts(peeked=True),
                  dev.Facts(user_stopped=True), dev.Facts(risk_confirmation_unresolved=True),
                  dev.Facts(progress=lf.NOT_EVALUABLE), dev.Facts(ambiguity=True)):
        assert dev.grade(flat_cells, CAL, quality_status=dev.PASS, g3=G3_OK, f=F_PASS, facts=facts)["grading_row"] == 2
    assert dev.grade(flat_cells, CAL, quality_status=dev.PASS, g3={"status": dev.FAIL}, f=F_PASS,
                     facts=dev.Facts())["grading_row"] == 2
    # the ambiguity is left out when one interpretation is graded
    g = dev.grade(flat_cells, CAL, quality_status=dev.PASS, g3=G3_OK, f=F_PASS, facts=dev.Facts(ambiguity=True),
                  with_ambiguity=False)
    assert g["grading_row"] == 5


def test_row_2_measurement_count():
    short = {ev.cell_key("DDC", e): dev.run_cell("DDC", e, *FLAT, CAL, until=R + 10 * DAY) for e in lf.SCENARIOS_DAILY}
    g = dev.grade(short, CAL, quality_status=dev.PASS, g3=G3_OK, f=F_PASS, facts=dev.Facts())
    assert g["grading_row"] == 2 and any("N != 365" in r for r in g["not_evaluable_conditions"])
    # F12: no N_ctrl (and no CONTROL_NOT_ACTIVATED label) on an incomplete reconstruction (PR #86 review 2 MINOR)
    assert g["ddc"]["n_ctrl"] == dev.UNAVAILABLE and g["ddc"]["n_ctrl_on_incomplete_ledger"] == 0
    assert g["control_not_activated"] is None and g["grade_label"] == dev.NOT_EVALUABLE


def test_row_2_exit_bar_missing():
    exit_bar = lf.MEASURE.bar_start(CAL.final)  # the E0 exit fill bar J0 + 364 00:00
    path = series(*bars(prices([]), skip_hours=(exit_bar,)))
    cells = {ev.cell_key("DDC", e): dev.run_cell("DDC", e, *path, CAL) for e in lf.SCENARIOS_DAILY}
    assert cells[ev.cell_key("DDC", "E0")].state.terminal["status"] == lf.EXIT_BAR_MISSING
    g = dev.grade(cells, CAL, quality_status=dev.PASS, g3=G3_OK, f=F_PASS, facts=dev.Facts())
    assert g["grading_row"] == 2 and "exit_bar_missing" in g["not_evaluable_conditions"]


def test_grade_without_a_judged_final_ledger_keeps_the_row_order():
    g = dev.grade({}, CAL, quality_status=dev.PASS, g3=G3_OK, f=F_PASS, facts=dev.Facts(progress=lf.STOPPED_RISK))
    assert (g["grade"], g["grading_row"]) == (dev.NOT_MET_RISK, 1) and g["ddc"]["n_ctrl"] == dev.UNAVAILABLE
    assert g["control_not_activated"] is None
    g = dev.grade({}, CAL, quality_status=dev.PASS, g3=G3_OK, f=F_PASS, facts=dev.Facts())
    assert (g["grade"], g["grading_row"]) == (dev.NOT_EVALUABLE, 2)
    assert g["not_evaluable_conditions"][0].startswith("final_ledger_unavailable")


def test_rows_3_and_4_p2_not_evaluated(flat_cells, monkeypatch):
    cells = {k: v for k, v in flat_cells.items() if not k.startswith("B5-D")}
    g = dev.grade(cells, CAL, quality_status=dev.PASS, g3=G3_OK, f=F_PASS, facts=dev.Facts())
    assert g["P2"]["status"] == dev.NOT_EVALUATED and (g["grade"], g["grading_row"]) == (dev.NOT_MET, 3)
    monkeypatch.setattr(dev.ev, "metrics", fake_metrics(GOOD))
    g = dev.grade(cells, CAL, quality_status=dev.PASS, g3=G3_OK, f=F_PASS, facts=dev.Facts())
    assert (g["grade"], g["grading_row"]) == (dev.NOT_EVALUABLE, 4)


def test_row_5_the_lt_fwd_01_table(flat_cells, monkeypatch):
    monkeypatch.setattr(dev.ev, "metrics", fake_metrics(GOOD))
    g = dev.grade(flat_cells, CAL, quality_status=dev.PASS, g3=G3_OK, f=F_PASS, facts=dev.Facts())
    assert g["criteria"] == {"P1": "PASS", "P2": "PASS", "P3": "PASS", "P4": "PASS"}
    assert (g["grade"], g["grading_row"]) == (dev.LIVE_REVIEW_CANDIDATE, 5)
    risky = GOOD | {("DDC", "E0"): (0.10, 0.25), "B5-D": (0.10, 0.30)}
    monkeypatch.setattr(dev.ev, "metrics", fake_metrics(risky))
    assert dev.grade(flat_cells, CAL, quality_status=dev.PASS, g3=G3_OK, f=F_PASS, facts=dev.Facts())["grade"] == (
        dev.RISK_REVIEW)
    monkeypatch.setattr(dev.ev, "metrics", fake_metrics(GOOD))
    g = dev.grade(flat_cells, CAL, quality_status=dev.PASS, g3=G3_OK, f=F_NONE, facts=dev.Facts())
    assert (g["grade"], g["grading_row"]) == (dev.NOT_EVALUABLE, 5)
    p2_fail = GOOD | {"B5-D": (0.10, 0.11)}  # MDD not 2 %p below B5-D
    monkeypatch.setattr(dev.ev, "metrics", fake_metrics(p2_fail))
    g = dev.grade(flat_cells, CAL, quality_status=dev.PASS, g3=G3_OK, f=F_NONE, facts=dev.Facts())
    assert g["criteria"]["P2"] == dev.FAIL and g["grade"] == dev.NOT_MET


def test_interpretations_compare_grade_names_only():
    a = {"grade": dev.NOT_MET, "control_not_activated": True}
    b = {"grade": dev.NOT_MET, "control_not_activated": False}
    c = {"grade": dev.LIVE_REVIEW_CANDIDATE, "control_not_activated": True}
    out = dev.combine_interpretations([a, b])
    assert out["grade"] == dev.NOT_MET and out["control_not_activated"] == dev.DIFFERS_BY_INTERPRETATION
    out = dev.combine_interpretations([a, c])
    assert out["grade"] == dev.NOT_EVALUABLE and out["reason"] == "interpretation_dependent_grade"
    assert dev.combine_interpretations([a])["control_not_activated"] is True
    assert dev.combine_interpretations([{"grade": dev.NOT_MET_RISK, "control_not_activated": True}, a])["grade"] == (
        dev.NOT_EVALUABLE)


# --- final ledger, stop rule 1, interim, f* ---------------------------------------------------------------------------

def test_final_ledger_has_every_cell_of_section_6():
    cells = dev.final_ledger(*FLAT, CAL, until=R + 2 * DAY)
    assert len(cells) == 3 * 3 * 4 * 2 + 3 * 4 * 2
    assert ev.cell_key("B5-D", "E2", 50, Decimal(1_000_000)) in cells
    assert ev.cell_key("B3", "E1", 5, lf.CAPITAL) in cells


def test_risk_confirmation_recomputes_the_ddc_e0_cell():
    out = dev.confirm_risk(*LOCK_PATH, CAL, datetime(2023, 1, 30, tzinfo=UTC))
    assert out["candidate"] == "DDC" and out["exceeded"] is False and 0.15 < out["max_mdd"] < 0.30


def test_interim_report_has_the_daily_cells_and_a_provisional_b5d():
    out = dev.interim(*FLAT, CAL, 90)
    assert set(out["cells"]) == {"DDC", "B2", "B3", "B5-D"} and out["ddc"]["n_ctrl"] == 0
    with pytest.raises(lf.LtFwdError):
        dev.interim(*FLAT, CAL, 30)


def test_fstar_runs_on_the_ddc_judged_cell():
    f = dev.fstar(*FLAT, CAL)
    assert f["classification"] == "net_nonpositive_at_zero_fee"
    assert ev.p4(f)["status"] == dev.FAIL


def test_b5d_is_lt_fwd_01_b5_on_the_grid_and_runs_at_50bp():
    cand = dev.run_cell("DDC", "E0", *FLAT, CAL)
    mine, theirs = dev.run_b5d(cand, *FLAT, CAL), ev.run_b5(cand, *FLAT, CAL)
    assert mine.weight == theirs.weight and mine.ledger.daily == theirs.ledger.daily
    assert mine.ledger.trades == theirs.ledger.trades
    c50 = dev.run_cell("DDC", "E1", *FLAT, CAL, fee_bps=50, capital=Decimal(1_000_000), until=R + 5 * DAY)
    assert dev.cell_costs("E1", 50, Decimal(1_000_000)).buy_fee_bps == Decimal(50)
    assert c50.ledger.trades[0].fee > 0 and dev.run_b5d(c50, *FLAT, CAL, until=R + 5 * DAY) is not None
    assert dev.cell_costs("E0", 15, lf.CAPITAL) == lf.costs_for("E0", 15, lf.CAPITAL)
