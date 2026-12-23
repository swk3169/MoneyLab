"""LT-FWD-01 evaluation (src/moneylab/backtest/lt_fwd_eval.py) on synthetic bars."""

import math
from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

import pytest
from test_lt_fwd import CAL, DAY, START, YEAR_SERIES, bars, series

from moneylab.backtest import lt_fwd as lf
from moneylab.backtest import lt_fwd_eval as ev
from moneylab.backtest.performance import max_drawdown_log
from moneylab.domain.bars import Bar
from moneylab.providers.upbit import lt_fwd_recorder as rec

HOUR = timedelta(hours=1)


# --- quality --------------------------------------------------------------------------------------------------

def _pulls(days, hours, ok=True):
    return [ev.PullData("day_KRW-BTC_x", "day", "d" * 64, ok, tuple(days)),
            ev.PullData("hour_KRW-BTC_x", "hour", "h" * 64, ok, tuple(hours))]


def _ohlc_bars(n, start=START, skip_days=(), skip_hours=()):
    """Daily bars that are the exact aggregation of their 24 hourly bars (so Q7 compares equal)."""
    days, hours = [], []
    for i in range(n):
        t = start + i * DAY
        hs = []
        for h in range(24):
            p = Decimal(1000 + i * 24 + h)
            hs.append(Bar("KRW-BTC", "hour", t + h * HOUR, p, p + 1, p - 1, p, p, Decimal(1)))
        days.append(Bar("KRW-BTC", "day", t, hs[0].open, max(b.high for b in hs), min(b.low for b in hs),
                        hs[-1].close, hs[-1].close, Decimal(24)))
        hours += [b for b in hs if b.start_utc not in skip_hours]
    return [b for b in days if b.start_utc not in skip_days], hours


LO, HI = START + 10 * DAY, START + 110 * DAY
NOW = START + 200 * DAY


def test_quality_passes_on_complete_consistent_bars():
    q = ev.quality(_pulls(*_ohlc_bars(200)), LO, HI, now=NOW)
    assert q["status"] == ev.PASS and q["failed"] == [] and not q["refillable"]
    assert q["expected"] == {"day": 100, "hour": 2400}
    assert q["Q7"]["comparable_days"] == 100 and q["Q7"]["mismatched_days"] == 0
    assert q["Q7"]["volume_report_only"] == {"comparable_days": 100, "mismatched_days": 0, "first_mismatch": None}
    assert [i["pull_json_sha256"] for i in q["inputs"]] == ["d" * 64, "h" * 64]


def test_q2_allows_one_in_two_hundred_and_q4_counts_runs():
    one = ev.quality(_pulls(*_ohlc_bars(200, skip_days=(LO + 5 * DAY,))), LO, HI, now=NOW)
    assert one["Q2"]["status"] == ev.FAIL  # 1 / 100 > 1 / 200
    # three runs of three missing days in the window: Q4 INVALID, and missing candles can be re-collected
    gaps = tuple(LO + (k * 20 + j) * DAY for k in range(3) for j in range(3))
    q = ev.quality(_pulls(*_ohlc_bars(200, skip_days=gaps)), LO, HI, now=NOW)
    assert q["Q4"]["count"] == 3 and q["Q4"]["status"] == ev.FAIL
    assert q["status"] == ev.INVALID and q["refillable"] and set(q["failed"]) == {"Q2", "Q4"}


def test_q4_measures_gaps_outside_the_window_and_reports_truncation():
    # a run of 7 missing hours, 5 before the window start and 2 inside: it overlaps, so it counts at full length
    skip = tuple(LO - 5 * HOUR + k * HOUR for k in range(7))
    q = ev.quality(_pulls(*_ohlc_bars(200, skip_hours=skip)), LO, HI, now=NOW)
    ev_ = [e for e in q["Q4"]["events"] if e["interval"] == "hour"]
    assert ev_ == [{"interval": "hour", "first_missing": lf.utc_iso(LO - 5 * HOUR), "missing": 7, "truncated": None}]
    # nothing collected before the window: the run before the first bucket is cut at the window start, reported
    late = [b for b in _ohlc_bars(200)[1] if b.start_utc >= LO + 3 * HOUR]
    q = ev.quality(_pulls(_ohlc_bars(200)[0], late), LO, HI, now=NOW)
    assert q["Q4"]["truncated_gaps"][0]["truncated"] == "before_first_collected"
    assert q["Q4"]["truncated_gaps"][0]["missing"] == 3


def test_q4_measures_a_gap_past_the_window_end_into_collected_data():
    # review 1 MAJOR-08: 6 missing hours before the window end and 1 after it, with later hours collected
    skip = tuple(HI - 6 * HOUR + k * HOUR for k in range(7))
    q = ev.quality(_pulls(*_ohlc_bars(200, skip_hours=skip)), LO, HI, now=NOW)
    hour = [e for e in q["Q4"]["events"] if e["interval"] == "hour"]
    assert hour == [{"interval": "hour", "first_missing": lf.utc_iso(HI - 6 * HOUR), "missing": 7, "truncated": None}]
    # nothing collected after the window: the run is cut at the window's last bucket and reported
    days, hours = _ohlc_bars(200, skip_hours=skip)
    q = ev.quality(_pulls([b for b in days if b.start_utc < HI], [h for h in hours if h.start_utc < HI]), LO, HI,
                   now=NOW)
    assert q["Q4"]["events"] == [] and q["Q4"]["truncated_gaps"][0]["truncated"] == "at_collected_end"


def test_q6_conflict_and_invalid_bar_are_not_refillable():
    days, hours = _ohlc_bars(200)
    other = replace(days[20], close=days[20].close + 1)
    pulls = _pulls(days, hours) + [ev.PullData("day_KRW-BTC_y", "day", "e" * 64, True, (other,))]
    q = ev.quality(pulls, LO, HI, now=NOW)
    assert q["Q6"]["status"] == ev.FAIL and q["Q6"]["buckets"]["day"] == [lf.utc_iso(days[20].start_utc)]
    assert q["status"] == ev.INVALID and not q["refillable"]


def test_q7_mismatch_and_not_evaluated_without_comparable_days():
    days, hours = _ohlc_bars(200)
    days = [replace(b, high=b.high + 5) if i == 30 else b for i, b in enumerate(days)]
    q = ev.quality(_pulls(days, hours), LO, HI, now=NOW)
    assert q["Q7"]["mismatched_days"] == 1 and q["Q7"]["status"] == ev.FAIL  # 1 / 100 > 1 / 200
    # no comparable day (each day misses one hour; Q3 = 1/24 also fails): NOT_EVALUATED Q7
    skip = tuple(START + i * DAY + 5 * HOUR for i in range(200))
    q = ev.quality(_pulls(*_ohlc_bars(200, skip_hours=skip)), LO, HI, now=NOW)
    assert q["Q7"]["status"] == ev.NOT_EVALUATED


def test_not_evaluated_overall_when_nothing_fails_but_q7_has_no_day():
    days, hours = _ohlc_bars(200)
    q = ev.quality(_pulls(days, [h for h in hours if h.start_utc < LO]), LO, LO + DAY, now=NOW)
    assert q["Q3"]["status"] == ev.FAIL  # sanity: the hours of the window are missing
    q = ev.quality(_pulls(days, hours), LO, LO + DAY, now=LO + DAY + 2 * HOUR)
    assert q["status"] == ev.PASS
    only_days = ev.quality([_pulls(days, hours)[0]], LO, LO + DAY, now=LO + DAY + 2 * HOUR)
    assert only_days["status"] == ev.INVALID  # Q3: every hourly bucket is missing


def test_q1_failed_pull_and_unconfirmed_buckets():
    q = ev.quality(_pulls(*_ohlc_bars(200), ok=False), LO, HI, now=NOW)
    assert q["Q1"]["status"] == ev.FAIL and q["status"] == ev.INVALID and not q["refillable"]
    # a bucket whose end + 120 s is after the check time is not expected
    q = ev.quality(_pulls(*_ohlc_bars(200)), LO, HI, now=LO + DAY + timedelta(seconds=119))
    assert q["expected"] == {"day": 0, "hour": 23}


def test_windows():
    assert ev.readiness_window(CAL) == (CAL.r_day - 200 * DAY, CAL.r_day)
    monday = CAL.j0 + (7 - CAL.j0.weekday()) * DAY
    assert ev.weekly_window(CAL, monday) == (CAL.j0 - 201 * DAY, monday)
    assert ev.final_window(CAL) == (CAL.j0 - 201 * DAY, CAL.j0 + 365 * DAY)
    with pytest.raises(lf.LtFwdError):
        ev.weekly_window(CAL, monday + DAY)


# --- metrics, B5, f*, P4 ----------------------------------------------------------------------------------------

D, H = YEAR_SERIES


def test_metrics_follow_vt_m60_order():
    run = ev.run_cell("A", "E0", D, H, CAL)
    m = ev.metrics(run)
    levels = ev.equity_levels(run)
    r = [math.log(b / a) for a, b in zip(levels, levels[1:])]
    assert m["n_returns"] == 365 and m["annualized_net_log_return"] == pytest.approx(sum(r))
    assert m["daily_mdd"] == max_drawdown_log(r)["value"]
    assert ev.mdd_path(run)[-1][1] == pytest.approx(m["daily_mdd"], abs=1e-12)
    assert m["trades"] + 1 == m["legs_including_virtual_exit"]  # the virtual exit on M_364
    assert m["first_measure"] == lf.utc_iso(CAL.j0 + HOUR)


def test_b5_holds_the_mean_weight_of_its_candidate():
    a = ev.run_cell("A", "E0", D, H, CAL)
    b5 = ev.run_b5(a, D, H, CAL)
    assert b5 is not None and b5.weight == ev.mean_weight(a)
    w = [d.quantity * d.price / d.equity for d in b5.ledger.daily]
    assert abs(float(w[0]) - float(b5.weight)) < 0.01  # entered at D_0 near w-bar
    assert b5.state.entry_phase is False


def test_b5_is_cash_when_its_candidate_never_held():
    falling = [100_000_000 - 50_000 * i for i in range(260 + 370)]
    d, h = series(*bars(falling))
    a = ev.run_cell("A", "E0", d, h, CAL)
    assert ev.mean_weight(a) == 0
    b5 = ev.run_b5(a, d, h, CAL)
    assert b5 is not None and b5.ledger.trades == [] and ev.metrics(b5)["annualized_net_log_return"] == 0


def test_report_only_metrics_monthly_and_intraday():
    run = ev.run_cell("B2", "E0", D, H, CAL)
    m = ev.metrics(run)
    assert sum(m["monthly_log_returns"].values()) == pytest.approx(m["annualized_net_log_return"])
    intraday = ev.intraday_drawdown(run, H)
    assert intraday["intraday_mdd"] >= 0 and intraday["basis"].endswith("reference only")


def test_capital_cell_scales_the_ledger():
    small = ev.run_cell("B2", "E0", D, H, CAL, capital=ev.CAPITAL_SENSITIVITY, fee_bps=5)
    assert small.ledger.daily[0].equity < Decimal(1_000_000) * 2
    assert small.state.capital == ev.CAPITAL_SENSITIVITY and small.fee_bps == 5
    doc = lf.state_to_doc(small.state)
    assert doc["capital"] == "1000000" and lf.state_from_doc(doc).capital == ev.CAPITAL_SENSITIVITY
    assert "capital" not in lf.state_to_doc(ev.run_cell("B2", "E0", D, H, CAL, until=CAL.d0).state)


@pytest.mark.parametrize("f, status, basis", [
    ({"classification": "root", "value_bps": 55.0}, ev.PASS, 55.0),
    ({"classification": "root", "value_bps": 49.9}, ev.FAIL, 49.9),
    ({"classification": "non_monotone", "value_bps": 80.0}, ev.PASS, 80.0),
    ({"classification": "jump", "grid": [{"fee_bps": 0.0, "net": 0.1}, {"fee_bps": 50.0, "net": 0.05},
                                         {"fee_bps": 100.0, "net": -0.1}]}, ev.PASS, 50.0),
    ({"classification": "jump", "grid": [{"fee_bps": 0.0, "net": 0.1}, {"fee_bps": 50.0, "net": -0.05}]},
     ev.FAIL, 0.0),
    ({"classification": "above_2000_bp"}, ev.PASS, None),
    ({"classification": "net_nonpositive_at_zero_fee"}, ev.FAIL, None),
    ({"classification": "terminal_unliquidated"}, ev.NOT_EVALUATED, None),
])
def test_p4_mapping(f, status, basis):
    assert ev.p4(f) == {"status": status, "basis": basis, "classification": f["classification"]}


def test_fstar_reruns_the_judged_cell_with_only_the_fee():
    f = ev.fstar("B", D, H, CAL)
    assert f["classification"] in ("root", "jump", "non_monotone") or f["classification"].startswith("above_")
    assert f["kappa_bps"] == "5" and ev.p4(f)["status"] in (ev.PASS, ev.FAIL)


# --- G2, G3 ------------------------------------------------------------------------------------------------------

def _snap(bid, ask):
    return {"status": "VALID", "best_bid": str(bid), "best_ask": str(ask)}


def test_g2_counts_valid_snapshots_over_record_dates():
    snaps = {(CAL.j0 + i * DAY).strftime("%Y-%m-%d"): _snap(99, 101) for i in range(365) if i % 25}
    g = ev.g2(snaps, CAL, CAL.j0 + 364 * DAY)
    assert (g["days"], g["with_snapshot"]) == (365, 350) and g["status"] == ev.PASS  # 350 / 365 > 95 %
    snaps.pop(next(iter(snaps)))
    snaps = {k: v for i, (k, v) in enumerate(snaps.items()) if i % 10}
    assert ev.g2(snaps, CAL, CAL.j0 + 364 * DAY)["status"] == ev.FAIL


def test_g3_pairs_primary_fills_with_same_day_snapshots():
    fills = [{"side": "buy", "ref_price": Decimal(101), "fill_time": "2023-01-02T00:00:00Z"},
             {"side": "sell", "ref_price": Decimal(99), "fill_time": "2023-01-03T00:00:00Z"},
             {"side": "buy", "ref_price": Decimal(100), "fill_time": "2023-01-04T00:00:00Z"}]
    snaps = {"2023-01-02": _snap(99, 101), "2023-01-03": _snap(99, 101)}
    g = ev.g3_pairs(fills, snaps)
    assert g["samples"] == 2 and g["fills_without_snapshot"] == 1 and g["status"] == ev.NOT_ENOUGH_DATA
    snaps["2023-01-04"] = _snap(99, 101)
    g = ev.g3_pairs(fills, snaps)
    assert [p["s_bps"] for p in g["pairs"]] == [100.0, 100.0, 0.0] and g["status"] == ev.FAIL
    run = ev.run_cell("B2", "E0", D, H, CAL)
    assert all(t.fill_kind == "primary" for t in run.ledger.trades if not t.virtual)
    assert len(ev.regular_e0_fills(run)) == sum(1 for t in run.ledger.trades if not t.virtual)


# --- grade -------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def cells():
    out = {}
    for c in lf.CANDIDATES:
        for e in lf.SCENARIOS_DAILY:
            out[ev.cell_key(c, e)] = ev.run_cell(c, e, D, H, CAL)
        out[ev.cell_key(f"B5-{c}", "E0")] = ev.run_b5(out[ev.cell_key(c, "E0")], D, H, CAL)
    return out


G3_OK = {"status": ev.PASS}
F_OK = {"classification": "above_2000_bp"}


def test_grade_uses_the_preregistration_order(cells):
    g = ev.grade_candidate("A", cells, CAL, quality_status=ev.PASS, g3=G3_OK, f=F_OK, facts=ev.DailyLedgerFacts())
    assert g["criteria"]["P1"] == ev.PASS and g["criteria"]["P4"] == ev.PASS
    m = g["metrics"]["E0"]
    expect_p3 = ev.PASS if m["daily_mdd"] <= 0.20 else ev.FAIL
    assert g["criteria"]["P3"] == expect_p3
    if g["criteria"]["P2"] == ev.PASS and expect_p3 == ev.PASS:
        assert g["grade"] == ev.LIVE_REVIEW_CANDIDATE
    bad = ev.grade_candidate("A", cells, CAL, quality_status=ev.INVALID, g3=G3_OK, f=F_OK,
                             facts=ev.DailyLedgerFacts())
    assert bad["grade"] == ev.NOT_EVALUABLE and "final quality INVALID" in bad["grade_reason"]
    for facts, reason in ((ev.DailyLedgerFacts(g1_longest=3), "g1_missing_3_consecutive"),
                          (ev.DailyLedgerFacts(g1_missing_total=8), "g1_missing_over_7"),
                          (ev.DailyLedgerFacts(risk_confirmation_unresolved=True), "risk_confirmation_unresolved")):
        g = ev.grade_candidate("A", cells, CAL, quality_status=ev.PASS, g3=G3_OK, f=F_OK, facts=facts)
        assert g["grade"] == ev.NOT_EVALUABLE and reason in g["not_evaluable_conditions"]
    g = ev.grade_candidate("A", cells, CAL, quality_status=ev.PASS, g3={"status": ev.FAIL}, f=F_OK,
                           facts=ev.DailyLedgerFacts())
    assert "g3_fail" in g["not_evaluable_conditions"]
    # stop rule 1: a confirmed risk stop stays NOT_MET whatever the quality
    g = ev.grade_candidate("A", cells, CAL, quality_status=ev.INVALID, g3=G3_OK, f=F_OK,
                           facts=ev.DailyLedgerFacts(progress=lf.STOPPED_RISK))
    assert g["grade"] == ev.NOT_MET
    # P4 NOT_EVALUATED without a FAIL in P1 - P3 is NOT_EVALUABLE
    g = ev.grade_candidate("A", cells, CAL, quality_status=ev.PASS, g3=G3_OK,
                           f={"classification": "terminal_unliquidated"}, facts=ev.DailyLedgerFacts())
    p13 = [g["criteria"][k] for k in ("P1", "P2", "P3")]
    assert g["grade"] == (ev.NOT_EVALUABLE if ev.FAIL not in p13 else ev.NOT_MET)


def test_b_p2_is_not_tested_with_few_capped_days(cells):
    g = ev.grade_candidate("B", cells, CAL, quality_status=ev.PASS, g3=G3_OK, f=F_OK, facts=ev.DailyLedgerFacts())
    assert g["b_cap"]["capped_days"] < ev.B_P2_MIN_CAPPED_DAYS  # the synthetic year is calm
    assert g["P2"]["status"] == ev.NOT_TESTED and g["P2"]["computed"] in (ev.PASS, ev.FAIL)


def test_promotion_order():
    def g(cal, mdd, turn):
        return {"grade": ev.LIVE_REVIEW_CANDIDATE, "annual_turnover": turn,
                "metrics": {"E0": {"calmar": cal, "daily_mdd": mdd}}}
    assert ev.promotion_order({"A": g(2.0, 0.1, 1.0), "B": g(1.5, 0.1, 0.5)}) == ["A", "B"]
    assert ev.promotion_order({"A": g(2.0, 0.1, 1.0), "B": g(1.95, 0.1, 0.5)}) == ["B", "A"]  # within 0.1
    assert ev.promotion_order({"A": g(None, 0.0, 1.0), "B": g(9.0, 0.1, 0.5)}) == ["A", "B"]  # MDD 0 highest
    assert ev.promotion_order({"A": g(2.0, 0.1, 1.0), "B": {"grade": ev.NOT_MET}}) == ["A"]


# --- risk-stop confirmation and interim ---------------------------------------------------------------------------

def _crash():
    closes = [int(50_000_000 * 1.003 ** i) for i in range(260)]
    closes += [int(closes[-1] * 1.002 ** i) for i in range(1, 41)]
    closes += [int(closes[-1] * 0.97 ** i) for i in range(1, 60)]
    closes += [closes[-1]] * 400
    return series(*bars(closes))


CD, CH = _crash()
CRASH_PENDING_MONDAY = START + 260 * DAY + DAY + 70 * DAY  # J0 + 70 d, rounded down to its Monday below


def _monday(t):
    return t - t.weekday() * DAY


def test_confirm_risk_recomputes_through_the_check_window():
    conf = ev.confirm_risk("A", CD, CH, CAL, _monday(CRASH_PENDING_MONDAY))
    assert conf["exceeded"] and conf["first_exceed_time"] == "2022-11-25T01:00:00Z"
    assert conf["last_measure"] < lf.utc_iso(_monday(CRASH_PENDING_MONDAY))
    early = ev.confirm_risk("A", CD, CH, CAL, _monday(CAL.j0 + 35 * DAY))
    assert not early["exceeded"] and early["max_mdd"] < 0.30


def _pending_state(record_date):
    st, _, _ = lf.run_path("A", "E0", CD, CH, CAL, until=CAL.day_of_record_date(record_date))
    assert st.risk == lf.RISK_STOP_PENDING
    return st


def _q(kind, status):
    # a check made long after the window: every fill search of the rebuilt path is over at its cutoff
    return {"kind": kind, "label": "x", "status": status, "input_cutoff_utc": "2100-01-01T00:00:00+00:00"}


def _inputs():
    return rec.Inputs(CD, CH, [], [], [])


def test_confirmation_pass_confirms_the_stop():
    cur = _pending_state(CAL.j0 + 70 * DAY)
    st, outcome, extra = rec.apply_confirmation("A", cur, _q("weekly", ev.PASS), _inputs(), CAL, CAL.j0 + 70 * DAY)
    assert outcome == rec.CONFIRMED and st.progress == lf.STOPPED_RISK
    assert (st.risk, st.risk_check) == (lf.RISK_NONE, None)  # settled: no further confirmation
    assert st.risk_exceed_time == cur.risk_exceed_time  # the evidence stays
    assert extra["measure_time"] == "2022-11-25T01:00:00Z"
    assert cur.progress == lf.ACTIVE  # the input state is not changed


def test_confirmation_pass_cancels_and_rewatches_after_the_window():
    cur = _pending_state(CAL.j0 + 70 * DAY)
    cur.risk_check = lf.utc_iso(_monday(CAL.j0 + 35 * DAY))  # pretend the check window ended before the crash
    cur.deferred = "g1_missing_3_consecutive"
    st, outcome, extra = rec.apply_confirmation("A", cur, _q("weekly", ev.PASS), _inputs(), CAL, CAL.j0 + 70 * DAY)
    assert outcome == rec.CANCELLED_STOP and st.version == cur.version + 1
    # the corrected path crosses 30 % after the window: a new pending stop with the new first exceedance
    assert st.risk == lf.RISK_STOP_PENDING and st.risk_exceed_time == cur.risk_exceed_time
    assert st.deferred == "g1_missing_3_consecutive"  # still held: the new pending stop decides it
    # corrections: the whole corrected version, J0 (signal day D_0) .. the last record date (review 2 MINOR-08)
    assert min(extra["corrections"]) == lf.utc_iso(CAL.j0)
    assert max(extra["corrections"]) == lf.utc_iso(CAL.j0 + 70 * DAY)


def test_confirmation_cancel_without_a_new_exceedance_fixes_the_held_not_evaluable():
    cur = _pending_state(CAL.j0 + 70 * DAY)
    cur.risk_check = lf.utc_iso(_monday(CAL.j0 + 35 * DAY))
    cur.deferred = "g1_missing_3_consecutive"
    st, outcome, _ = rec.apply_confirmation("A", cur, _q("weekly", ev.PASS), _inputs(), CAL, CAL.j0 + 40 * DAY)
    assert outcome == rec.CANCELLED_STOP and st.risk == lf.RISK_NONE
    assert st.progress == lf.NOT_EVALUABLE and st.not_evaluable["reason"] == "g1_missing_3_consecutive"


def test_cancel_fixes_the_held_not_evaluable_when_the_g1_condition_came_first():
    # review 1 MAJOR-04: the G1 condition (3rd consecutive missing date) arose before the corrected path's new
    # exceedance (2022-11-25): the cancel fixes NOT_EVALUABLE and the later exceedance does not take its place
    cur = _pending_state(CAL.j0 + 70 * DAY)
    cur.risk_check = lf.utc_iso(_monday(CAL.j0 + 35 * DAY))
    cur.deferred = "g1_missing_3_consecutive"
    cur.g1_missing = ["2022-11-01", "2022-11-02", "2022-11-03"]
    st, outcome, _ = rec.apply_confirmation("A", cur, _q("weekly", ev.PASS), _inputs(), CAL, CAL.j0 + 70 * DAY)
    assert outcome == rec.CANCELLED_STOP and st.progress == lf.NOT_EVALUABLE
    assert (st.risk, st.risk_check, st.deferred) == (lf.RISK_NONE, None, None)
    # the same condition after the new exceedance stays held for the new pending stop
    cur.g1_missing = ["2022-11-26", "2022-11-27", "2022-11-28"]
    st, _, _ = rec.apply_confirmation("A", cur, _q("weekly", ev.PASS), _inputs(), CAL, CAL.j0 + 70 * DAY)
    assert st.progress == lf.ACTIVE and st.risk == lf.RISK_STOP_PENDING and st.deferred == cur.deferred


def test_g1_condition_time():
    assert rec.g1_condition_time(["2023-01-01", "2023-01-03", "2023-01-04"]) is None
    assert rec.g1_condition_time(["2023-01-01", "2023-01-02", "2023-01-03"]) == rec._parse("2023-01-04T00:00:00Z")
    eight = [f"2023-01-{d:02d}" for d in range(1, 30, 3)][:8]
    assert rec.g1_condition_time(eight) == rec._parse("2023-01-23T00:00:00Z")


def test_confirmation_invalid_waits_once_then_not_evaluable_and_not_evaluated_defers():
    cur = _pending_state(CAL.j0 + 70 * DAY)
    assert rec.apply_confirmation("A", cur, _q("weekly", ev.INVALID), None, CAL, CAL.j0 + 70 * DAY) is None
    st, outcome, _ = rec.apply_confirmation("A", cur, _q("recheck", ev.INVALID), None, CAL, CAL.j0 + 70 * DAY)
    assert outcome == rec.INVALID_TWICE and st.progress == lf.NOT_EVALUABLE
    assert (st.risk, st.risk_check) == (lf.RISK_NONE, None) and rec.confirmation_check(None, st) is None
    st, outcome, _ = rec.apply_confirmation("A", cur, _q("weekly", ev.NOT_EVALUATED), None, CAL, CAL.j0 + 70 * DAY)
    assert outcome == rec.DEFERRED_CHECK and st.risk == lf.RISK_STOP_PENDING
    assert st.risk_check == lf.utc_iso(rec._parse(cur.risk_check) + 7 * DAY)
    late = lf.state_from_doc(lf.state_to_doc(cur))
    late.risk_check = lf.utc_iso(_monday(CAL.j0 + 364 * DAY))  # the last Monday before J0 + 365 d
    st, _, _ = rec.apply_confirmation("A", late, _q("weekly", ev.NOT_EVALUATED), None, CAL, CAL.j0 + 362 * DAY)
    assert st.risk_check == "final"


def test_interim_report_covers_m0_to_mt():
    rep = ev.interim(D, H, CAL, 90)
    assert rep["cells"]["A"]["n_returns"] == 91 and rep["cells"]["B5-A"]["n_returns"] == 91
    assert rep["cells"]["A"]["terminal"] is None  # no virtual exit in an interim report
    assert rep["through_measure"] == lf.utc_iso(CAL.j0 + 90 * DAY + HOUR)
    with pytest.raises(lf.LtFwdError):
        ev.interim(D, H, CAL, 100)


def test_cancel_rebuild_after_a_delayed_recovery_uses_the_run_time(monkeypatch):
    # review 8 MAJOR-01: the check was made long before the dates being rebuilt (an interrupted run, recovered
    # later): rebuilding at the check's cutoff cannot measure those dates; the confirming run's time can
    cur = _pending_state(CAL.j0 + 70 * DAY)
    cur.risk_check = lf.utc_iso(_monday(CAL.j0 + 35 * DAY))
    early = _q("weekly", ev.PASS) | {"input_cutoff_utc": lf.utc_iso(_monday(CAL.j0 + 35 * DAY) + timedelta(hours=2))}
    with pytest.raises(lf.LtFwdError):
        rec.apply_confirmation("A", cur, early, _inputs(), CAL, CAL.j0 + 70 * DAY)
    run_time = CAL.j0 + 71 * DAY + timedelta(hours=1, minutes=10)
    st, outcome, extra = rec.apply_confirmation("A", cur, early, _inputs(), CAL, CAL.j0 + 70 * DAY,
                                                rebuild=(_inputs(), run_time))
    assert outcome == rec.CANCELLED_STOP and extra["rebuild"]["input_cutoff_utc"] == run_time.isoformat()
    assert max(extra["corrections"]) == lf.utc_iso(CAL.j0 + 70 * DAY)
