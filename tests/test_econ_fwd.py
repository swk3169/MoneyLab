"""ECON-FWD-M20 study identifiers, dates, quality, permit, computation, numerical checks, labels, buy-and-hold, result
and stop documents.

Offline. Inputs are SYNTHETIC: backtest.econ_screen.synthetic_bars and hand-made hourly price paths (rising, crash,
jump, falling) built in this file; collection worlds come from test_econ_fwd_collection (synthetic pulls in tmp_path,
tests/fixtures/README.md). T_go is in 2090. Nothing here is market data, evidence or a research result."""

from __future__ import annotations

import ast
import json
import math
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path

import pytest
from test_econ_fwd_collection import (
    CLEAN,
    DATES,
    MIN,
    PREREG,
    RESULT_T,
    T_GO,
    World,
)

from moneylab.backtest import econ_fwd as ef
from moneylab.backtest import econ_screen as es
from moneylab.backtest.data import BarSeries, DataIntegrityError, provenance_for
from moneylab.backtest.execution import SCENARIOS as ENGINE_SCENARIOS
from moneylab.backtest.ledger import AccountingError
from moneylab.backtest.metrics import daily_log_returns
from moneylab.backtest.performance import MetricError
from moneylab.backtest.portfolio import evaluation_boundary, simulate
from moneylab.backtest.round_trips import pair_round_trips, round_trip_report
from moneylab.backtest.settings import DEFAULT_SETTINGS_FILE
from moneylab.domain.bars import Bar
from moneylab.providers.upbit import fwd_pulls

ROOT = Path(__file__).resolve().parents[1]
DAY, HOUR = timedelta(days=1), timedelta(hours=1)
F = DATES.f
D0 = DATES.day_range[0]
GOOD_PULLS = {iv: {"verify_ok": True, "duplicates_conflicting": 0, "invalid": 0} for iv in ef.INTERVALS}
METRIC_KEYS = {"net_mean_log_return", "annualized_net_log_return", "cumulative_net_return", "mdd", "recovery_days",
               "round_trips", "holding_days", "exposure", "break_even_fee", "cost_analysis", "signal_none",
               "fill_kinds", "unfilled", "cancelled", "price_sources", "null_last_tick_bar_use", "buy_and_hold",
               "identity"}


@pytest.fixture(autouse=True)
def _injected_data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("MONEYLAB_DATA_DIR", str(tmp_path / "data"))


@pytest.fixture(scope="module")
def fwd_series():
    """The same synthetic series as test_econ_fwd_collection.fwd_series (seed 11, label FWD)."""
    d, h = es.synthetic_bars(DATES.day_range[0], DATES.g_end, seed=11, label="FWD", kind="fixture")
    return {"day": d, "hour": h}


def series_of(bars: list[Bar], what: str = "test") -> BarSeries:
    return BarSeries.build(bars, provenance_for(bars, "fixture", what))


def path_series(closes: list[int], drop_hour=None) -> tuple[BarSeries, BarSeries]:
    """Hourly bars from D0 with the given closes (open = previous close); daily bars aggregated exactly. drop_hour:
    predicate on an hourly start time; such hours are left out of the hourly series only."""
    hours, prev = [], closes[0]
    for i, c in enumerate(closes):
        o, cl = Decimal(prev), Decimal(c)
        hours.append(Bar("KRW-BTC", "hour", D0 + i * HOUR, o, max(o, cl), min(o, cl), cl, Decimal(1000), Decimal(1),
                         None))
        prev = c
    days = []
    for k in range(0, len(hours) - len(hours) % 24, 24):
        hs = hours[k:k + 24]
        days.append(Bar("KRW-BTC", "day", hs[0].start_utc, hs[0].open, max(h.high for h in hs),
                        min(h.low for h in hs), hs[-1].close, sum((h.value_krw for h in hs), Decimal(0)),
                        sum((h.volume for h in hs), Decimal(0)), None))
    kept = [h for h in hours if drop_hour is None or not drop_hour(h.start_utc)]
    return series_of(days, "path day"), series_of(kept, "path hour")


N_HOURS = ef.DAY_RANGE_DAYS * 24


def crash_jump_closes() -> list[int]:
    """Rising 0.01 %/h; x1e-6 on day F+200 12:00; x5 on day F+300 12:00 (synthetic, not a market path)."""
    crash = (ef.LOOKBACK_DAYS + 200) * 24 + 12
    jump = (ef.LOOKBACK_DAYS + 300) * 24 + 12
    out = []
    for i in range(N_HOURS):
        p = 50_000_000 * math.exp(1e-4 * i) * (1e-6 if i >= crash else 1.0) * (5.0 if i >= jump else 1.0)
        out.append(max(1, round(p)))
    return out


# --- identifiers and constants --------------------------------------------------------------------------

def test_tid_study_identifiers():
    assert (ef.STUDY_ID, ef.SCHEMA, ef.START_SCHEMA, ef.ATTEMPT_SCHEMA) == (
        "ECON-FWD-M20", "moneylab.econ_fwd/1", "moneylab.econ_fwd.start/1", "moneylab.econ_fwd.attempt/1")
    assert ef.PREREGISTRATION_PATH == "docs/research_econ_fwd_m20_preregistration.md"
    raw = (ROOT / ef.PREREGISTRATION_PATH).read_bytes()
    assert ef.lf_sha256(raw) == ef.PREREGISTRATION_SHA256 == es.lf_normalized_sha256(raw)
    assert ef.evidence_label("real") == "FORWARD_DESCRIPTIVE / NOT_CONFIRMATORY"
    assert ef.evidence_label("fixture") == ef.NOT_EVIDENCE == "SYNTHETIC / NOT_EVIDENCE"


def test_constants_match_contract():
    expected = {
        "STUDY_ID": "ECON-FWD-M20", "SCHEMA": "moneylab.econ_fwd/1", "START_SCHEMA": "moneylab.econ_fwd.start/1",
        "ATTEMPT_SCHEMA": "moneylab.econ_fwd.attempt/1",
        "PREREGISTRATION_PATH": "docs/research_econ_fwd_m20_preregistration.md",
        "PREREGISTRATION_SHA256": "383fe2e46bd16bd828dc8ca851763c360cb94c5f7b907089822fc1dd198b24b1",
        "EVIDENCE_REAL": "FORWARD_DESCRIPTIVE / NOT_CONFIRMATORY", "NOT_EVIDENCE": "SYNTHETIC / NOT_EVIDENCE",
        "MODES": ["real", "fixture"], "REAL_ROOT_NAME": "econ_fwd_m20", "FIXTURE_SUFFIX": "-fixture",
        "MARKET": "KRW-BTC", "RULES": ["M20", "M120"], "PRIMARY": ["M20", "E0"], "SCENARIOS": ["E0", "E1", "E2"],
        "FEE_BPS": 25, "FEE_BASIS": "inclusive", "CAPITAL_KRW": "10000000", "FILL_SUBSTITUTION": "prereg_6_3",
        "LOOKBACK_DAYS": 120, "SIGNAL_DAYS": 365, "LAST_OFFSET_DAYS": 364, "DAY_RANGE_DAYS": 487,
        "HOUR_RANGE_HOURS": 8784, "Q2_MAX": "1/200", "Q3_MAX": "1/100", "Q4_DAY_RUN": 3, "Q4_HOUR_RUN": 7,
        "Q4_MAX_EVENTS": 3, "Q7_MAX": "1/200", "MAX_RESERVATIONS": 3, "MAX_LIVE_CALLS": 3, "DEADLINE_START_DAYS": 3,
        "DEADLINE_END_DAYS": 10, "FORBIDDEN_WINDOWS": {"midnight_minutes": 5, "hourly_minutes": 3},
        "CONFIRM_SECONDS": 120, "RESERVATION_WINDOW_SECONDS": 900, "IDENTITY_ABS_TOL": 1e-12,
        "CANDLE_PAGE_COUNT": 200, "MIN_MAX_PAGES": {"day": 3, "hour": 44}, "RECOMMENDED_MAX_PAGES": {"day": 4, "hour": 45},
    }
    assert ef.constants() == expected
    assert ef.constants_sha256() == ef.sha256_bytes(es.json_bytes(expected))
    assert (ef.CAPITAL_KRW, ef.Q2_MAX, ef.Q3_MAX, ef.Q7_MAX) == (Decimal(10_000_000), Fraction(1, 200),
                                                                 Fraction(1, 100), Fraction(1, 200))


def test_t03_separate_from_econ_screen_v06_03():
    assert ef.STUDY_ID != es.STUDY_ID and ef.PREREGISTRATION_SHA256 != es.PREREGISTRATION_SHA256
    assert ef.PREREGISTRATION_PATH != es.PREREGISTRATION_PATH and ef.REAL_ROOT_NAME != es.REAL_ROOT_NAME
    for mode, name in (("real", "econ_screen_v06_03"), ("fixture", "econ_screen_v06_03-fixture")):
        with pytest.raises(ef.EconFwdError, match="ECON-SCREEN-V06-03"):
            ef.check_root_name(mode, Path("x") / name)
    tree = ast.parse((ROOT / "src/moneylab/backtest/econ_fwd.py").read_text(encoding="utf-8"))
    from_03 = {a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module == "moneylab.backtest.econ_screen"
               for a in n.names}
    assert from_03 == {"ScreenComputationError", "_missing_runs", "assert_finite", "json_bytes",
                       "null_last_tick_bar_use", "recovery_days"}


def test_priv_missing_runs():
    assert ef._missing_runs is es._missing_runs
    src = (ROOT / "src/moneylab/backtest/econ_fwd.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    private = {a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names
               if a.name.startswith("_")}
    assert private == {"_missing_runs"}
    starts = [D0 + i * DAY for i in range(10) if i not in (2, 3, 4, 8)]
    assert ef._missing_runs(starts, D0, D0 + 10 * DAY, DAY) == [(D0 + 2 * DAY, 3), (D0 + 8 * DAY, 1)]


# --- dates, windows, start record, permit ---------------------------------------------------------------

def test_tid_dates_and_ranges_midnight_boundary():
    d = ef.study_dates(datetime(2090, 3, 1, 0, 0, tzinfo=UTC))  # exactly midnight: F is still the next day
    assert d.f == datetime(2090, 3, 2, tzinfo=UTC) and d.l == d.f + 364 * DAY
    d = ef.study_dates(datetime(2090, 3, 1, 23, 59, 59, 999999, tzinfo=UTC))
    assert d.f == datetime(2090, 3, 2, tzinfo=UTC)
    assert (DATES.day_range[1] - DATES.day_range[0]) / DAY == ef.DAY_RANGE_DAYS
    assert (DATES.hour_range[1] - DATES.hour_range[0]) / HOUR == ef.HOUR_RANGE_HOURS
    assert DATES.day_range == (DATES.f - 120 * DAY, DATES.l + 3 * DAY)
    assert DATES.hour_range == (DATES.f + DAY, DATES.l + 3 * DAY)
    assert DATES.deadline == (DATES.l + 3 * DAY, DATES.l + 10 * DAY)
    assert DATES.required_utc == DATES.g_end + timedelta(seconds=120)
    assert len(DATES.signal_days()) == 365 and DATES.signal_days()[-1] == DATES.l
    leap = ef.study_dates(datetime(2091, 6, 1, tzinfo=UTC))  # the range crosses 2092-02-29
    assert (leap.hour_range[1] - leap.hour_range[0]) / HOUR == 8784
    with pytest.raises(ef.EconFwdError):
        ef.study_dates(datetime(2090, 3, 1))


def test_tid_start_record_rederived_and_tamper_stops():
    doc = ef.build_start("fixture", T_GO, "a" * 40, "b" * 40, CLEAN, ef.PREREGISTRATION_SHA256, T_GO)
    assert ef.check_start(doc, "fixture") == DATES
    with pytest.raises(ef.StartRecordError, match="mode"):
        ef.check_start(doc, "real")
    for key, bad in (("f", "2090-03-03"), ("l", "2091-03-02"), ("market", "KRW-ETH"),
                     ("hour_range", {"start": doc["day_range"]["start"], "end": doc["hour_range"]["end"]}),
                     ("prereg", doc["prereg"] | {"sha256": "0" * 64}), ("t_go", "not a time")):
        with pytest.raises(ef.StartRecordError):
            ef.check_start(doc | {key: bad}, "fixture")
    with pytest.raises(ef.StartRecordError, match="lacks"):
        ef.check_start({k: v for k, v in doc.items() if k != "approved_tree"}, "fixture")
    with pytest.raises(ef.EconFwdError):
        ef.build_start("fixture", T_GO, "A" * 40, "b" * 40, CLEAN, ef.PREREGISTRATION_SHA256, T_GO)


def test_tcol3_forbidden_window_and_deadline_functions():
    base = DATES.g_end
    assert ef.in_forbidden_window(base) and ef.in_forbidden_window(base + timedelta(minutes=4, seconds=59))
    assert not ef.in_forbidden_window(base + timedelta(minutes=5))
    assert ef.in_forbidden_window(base + timedelta(hours=7, minutes=2, seconds=59))
    assert not ef.in_forbidden_window(base + timedelta(hours=7, minutes=3))
    assert ef.within_deadline(base, DATES) and not ef.within_deadline(base - timedelta(microseconds=1), DATES)
    assert ef.within_deadline(DATES.deadline[1] - timedelta(microseconds=1), DATES)
    assert not ef.within_deadline(DATES.deadline[1], DATES)


def test_r6_reservation_command_text():
    cmd = ef.candles_pull_command("hour", DATES, 45, Path("raw-fixture"), "fixture")
    assert cmd.startswith("python -m moneylab candles-pull --interval hour --market KRW-BTC ")
    assert f"--start {DATES.hour_range[0].strftime('%Y-%m-%dT%H:%M:%SZ')}" in cmd
    assert f"--end {DATES.hour_range[1].strftime('%Y-%m-%dT%H:%M:%SZ')}" in cmd
    assert "--max-pages 45" in cmd and "--page-count" not in cmd and cmd.endswith("--source fixture")
    assert "--source" not in ef.candles_pull_command("day", DATES, 4, Path("raw"), "live")


def test_t03_root_names():
    ef.check_root_name("real", Path("p") / "econ_fwd_m20")
    ef.check_root_name("fixture", Path("p") / "anything-fixture")
    for mode, name in (("real", "econ_fwd_m20-fixture"), ("real", "other"), ("fixture", "econ_fwd_m20")):
        with pytest.raises(ef.EconFwdError):
            ef.check_root_name(mode, Path("p") / name)
    with pytest.raises(ef.EconFwdError):
        ef.check_root_name("paper", Path("p") / "econ_fwd_m20")


def test_t03_permit_admission_methods(tmp_path, fwd_series):
    root = tmp_path / ef.REAL_ROOT_NAME
    ranges = tuple((iv, ef.iso_us(DATES.range_for(iv)[0]), ef.iso_us(DATES.range_for(iv)[1])) for iv in ef.INTERVALS)
    permit = ef.EconFwdPermit("real", ef.STUDY_ID, ef.PREREGISTRATION_SHA256, "s" * 64, "KRW-BTC", ranges,
                              (("day", "pd", "1" * 64), ("hour", "ph", "2" * 64)), str(root.resolve()))
    doc = {"provenance": "real", "interval": "day", "pull_id": "pd", "market": "KRW-BTC",
           "requested_start": ef.iso_us(DATES.day_range[0]), "requested_end": ef.iso_us(DATES.day_range[1])}
    bars_root = root / "prepare-x" / "bars"
    assert permit.allows_pull(doc, "1" * 64, bars_root)
    assert not permit.allows_pull(doc, "0" * 64, bars_root)
    assert not permit.allows_pull(doc, "1" * 64, root / "prepare-x" / "elsewhere")
    assert not permit.allows_pull(doc | {"provenance": "fixture"}, "1" * 64, bars_root)
    assert not permit.allows_pull(doc | {"requested_start": ef.iso_us(DATES.day_range[0] + DAY)}, "1" * 64, bars_root)
    assert not replace(permit, mode="fixture").allows_pull(doc, "1" * 64, bars_root)
    d = BarSeries.build(fwd_series["day"].bars, provenance_for(fwd_series["day"].bars, "real", "t"))
    h = BarSeries.build(fwd_series["hour"].bars, provenance_for(fwd_series["hour"].bars, "real", "t"))
    assert not permit.admits(d, h)  # no bars hashes yet
    full = permit.with_bars(d.provenance.bars_sha256, h.provenance.bars_sha256)
    assert full.admits(d, h) and not replace(full, mode="fixture").admits(d, h)
    assert not full.admits(fwd_series["day"], fwd_series["hour"])  # fixture provenance
    manifest = {"provenance": "real", "interval": "day", "market": "KRW-BTC", "source_pull": {"pull_id": "pd"},
                "bars_sha256": d.provenance.bars_sha256}
    assert full.admits_bars_dir(manifest) and not permit.admits_bars_dir(manifest)
    assert not full.admits_bars_dir(manifest | {"source_pull": {"pull_id": "other"}})
    assert "not a security boundary" in full.to_dict()["note"]


# --- quality ----------------------------------------------------------------------------------------------

def _q(daily, hourly, pulls=GOOD_PULLS):
    return ef.quality_report(daily, hourly, DATES, pulls)


def test_tq_quality_passes_on_complete_synthetic_series(fwd_series):
    q = _q(fwd_series["day"], fwd_series["hour"])
    assert ef.quality_passed(q)
    assert (q["Q2"]["missing"], q["Q3"]["missing"], q["Q4"]["count"]) == (0, 0, 0)
    assert q["Q7"]["comparable_days"] == 366 and q["Q7"]["mismatched_days"] == 0
    assert q["report_only"]["volume_mismatched_days"] == 0
    assert q["Q2"]["ratio"] == "0" and q["Q2"]["threshold"] == "1/200"


def test_tq_q1_q6_pull_checks(fwd_series):
    d, h = fwd_series["day"], fwd_series["hour"]
    q = _q(d, h, GOOD_PULLS | {"day": {"verify_ok": False, "duplicates_conflicting": 0, "invalid": 0}})
    assert q["Q1"]["day"] == ef.FAIL and q["Q6"]["day"] == ef.NOT_EVALUATED and not ef.quality_passed(q)
    q = _q(d, h, GOOD_PULLS | {"hour": {"verify_ok": True, "duplicates_conflicting": 0, "invalid": 1}})
    assert q["Q6"]["hour"] == ef.FAIL and not ef.quality_passed(q)


def test_tq_q2_q3_q4_thresholds(fwd_series):
    d, h = list(fwd_series["day"].bars), list(fwd_series["hour"].bars)
    def drop_days(k):
        gone = set([10, 50, 90, 130][:k])
        return series_of([b for i, b in enumerate(d) if i not in gone])
    assert _q(drop_days(2), fwd_series["hour"])["Q2"]["status"] == ef.PASS  # 2/487 <= 1/200
    assert _q(drop_days(3), fwd_series["hour"])["Q2"]["status"] == ef.FAIL  # 3/487 > 1/200
    in_range = [i for i, b in enumerate(h) if DATES.hour_range[0] <= b.start_utc]
    def drop_hours(k):
        gone = set(in_range[5::50][:k])
        return series_of([b for i, b in enumerate(h) if i not in gone])
    assert _q(fwd_series["day"], drop_hours(87))["Q3"]["status"] == ef.PASS  # 87/8784 <= 1/100
    q = _q(fwd_series["day"], drop_hours(88))
    assert q["Q3"]["status"] == ef.FAIL and q["Q3"]["missing"] == 88
    def runs(k):
        gone = {in_range[1000 * j + x] for j in range(1, k + 1) for x in range(7)}
        return series_of([b for i, b in enumerate(h) if i not in gone])
    assert _q(fwd_series["day"], runs(2))["Q4"]["status"] == ef.PASS
    q = _q(fwd_series["day"], runs(3))
    assert q["Q4"]["status"] == ef.FAIL and q["Q4"]["count"] == 3
    six = {in_range[1000 + x] for x in range(6)}  # a run of 6 hours is not an event
    assert _q(fwd_series["day"], series_of([b for i, b in enumerate(h) if i not in six]))["Q4"]["count"] == 0
    day_run = series_of([b for i, b in enumerate(d) if i not in {200, 201, 202}])
    q = _q(day_run, runs(2))
    assert q["Q4"]["count"] == 3 and q["Q4"]["status"] == ef.FAIL


def test_tq_q7_exact_daily_hourly_match(fwd_series):
    d = list(fwd_series["day"].bars)
    idx = [i for i, b in enumerate(d) if DATES.hour_range[0] <= b.start_utc]
    def bumped(k):
        out = list(d)
        for i in idx[10:10 + k]:
            out[i] = replace(out[i], high=out[i].high + 1)
        return series_of(out)
    q = _q(bumped(1), fwd_series["hour"])
    assert q["Q7"]["status"] == ef.PASS and q["Q7"]["mismatched_days"] == 1  # 1/366 <= 1/200
    q = _q(bumped(2), fwd_series["hour"])
    assert q["Q7"]["status"] == ef.FAIL and q["Q7"]["first_mismatch"] == ef.iso_date(d[idx[10]].start_utc)
    no_full_day = series_of([b for b in fwd_series["hour"].bars
                             if not (b.start_utc >= DATES.hour_range[0] and b.start_utc.hour == 5)])
    q = _q(fwd_series["day"], no_full_day)
    assert q["Q7"]["status"] == ef.NOT_EVALUATED and q["Q7"]["comparable_days"] == 0 and not ef.quality_passed(q)


# --- computability, F1, computation -----------------------------------------------------------------------

@pytest.fixture
def count_simulate(monkeypatch):
    calls = []
    real = ef.simulate

    def counted(*a, **k):
        calls.append(a[2].rule + "/" + a[2].scenario)
        return real(*a, **k)

    monkeypatch.setattr(ef, "simulate", counted)
    return calls


def test_r1_rf_valuation_price_missing_is_not_computable(fwd_series, count_simulate):
    hourly = series_of([b for b in fwd_series["hour"].bars if b.start_utc >= F + DAY + 2 * HOUR])
    rows = ef.compute_study(fwd_series["day"], hourly, DATES, DEFAULT_SETTINGS_FILE)
    by = {(r["rule"], r["scenario"]): r for r in rows}
    for rule in ef.RULES:
        for s in ("E0", "E1"):
            assert (by[(rule, s)]["label"], by[(rule, s)]["reason"]) == (ef.NOT_COMPUTABLE, ef.RF_REASON)
            assert by[(rule, s)]["metrics"] is None and by[(rule, s)]["precheck"]["rf"]["bar_end"] is None
        assert by[(rule, "E2")]["label"] != ef.NOT_COMPUTABLE
    assert sorted(count_simulate) == ["M120/E2", "M20/E2"]


def test_f1_hourly_series_ends_before_valuation_end(fwd_series, count_simulate):
    hourly = series_of([b for b in fwd_series["hour"].bars if b.end_utc <= DATES.l + 2 * DAY])
    with pytest.raises(ef.StopCalculation) as exc:
        ef.compute_study(fwd_series["day"], hourly, DATES, DEFAULT_SETTINGS_FILE)
    assert exc.value.reason == ef.F1_REASON and exc.value.where == "f1_precheck"
    assert count_simulate == []


def test_tk1_signal_gap_is_not_computable(fwd_series, count_simulate):
    gap = F + 100 * DAY
    daily = series_of([b for b in fwd_series["day"].bars if b.start_utc != gap])
    rows = ef.compute_study(daily, fwd_series["hour"], DATES, DEFAULT_SETTINGS_FILE)
    for r in rows:
        assert (r["label"], r["reason"]) == (ef.NOT_COMPUTABLE, ef.SIGNAL_REASON)
        assert r["precheck"]["signals"]["none_days"] > 0 and r["metrics"] is None
    assert count_simulate == []


def test_tk1_rule_m120_needs_full_lookback(fwd_series, count_simulate):
    daily = series_of([b for b in fwd_series["day"].bars if b.start_utc >= D0 + DAY])  # 119 days before F
    rows = ef.compute_study(daily, fwd_series["hour"], DATES, DEFAULT_SETTINGS_FILE)
    by = {(r["rule"], r["scenario"]): r for r in rows}
    for s in ef.SCENARIOS:
        assert by[("M120", s)]["label"] == ef.NOT_COMPUTABLE
        assert by[("M120", s)]["precheck"]["signals"]["by_reason"] == {"insufficient_history": 1}
        assert by[("M20", s)]["label"] != ef.NOT_COMPUTABLE
    assert sorted(count_simulate) == ["M20/E0", "M20/E1", "M20/E2"]


@pytest.fixture(scope="module")
def computed(fwd_series):
    return ef.compute_study(fwd_series["day"], fwd_series["hour"], DATES, DEFAULT_SETTINGS_FILE)


def test_tc1_six_combinations_in_fixed_order(computed):
    assert [(r["rule"], r["scenario"]) for r in computed] == [(r, s) for r in ef.RULES for s in ef.SCENARIOS]
    for r in computed:
        assert r["label"] in (ef.NO_POSITION, ef.OBSERVED_NET_POSITIVE, ef.OBSERVED_NET_NONPOSITIVE)
        assert (r["fee_bps"], r["capital_krw"], r["reason"]) == (25, "10000000", None)
        m = r["metrics"]
        assert m["identity"]["abs_error"]["value"] <= ef.IDENTITY_ABS_TOL
        assert m["price_sources"]["carried"] == 0 and m["signal_none"]["count"] == 0


def test_report_keys_metrics_exact(computed):
    for r in computed:
        assert set(r["metrics"]) == METRIC_KEYS
        assert set(r["metrics"]["round_trips"]) == {"including_virtual_exit", "completed_only"}
        assert set(r["metrics"]["fill_kinds"]) == {"primary", "substituted", "virtual_fallback"}
        assert set(r["metrics"]["price_sources"]) == {"ref_close", "last_close", "carried"}
        assert set(r["metrics"]["identity"]) == {"fsum", "ln_ratio", "abs_error", "tolerance"}
        assert r["metrics"]["break_even_fee"]["capital_krw"] == "10000000"


def _ledger(daily, hourly, rule="M20", s="E0"):
    res = simulate(daily, hourly, ef.run_config(rule, s, DATES, DEFAULT_SETTINGS_FILE))
    ef.post_checks(res, rule, s, ef.signal_precheck(daily, DATES, rule))
    return res


def test_tnum_identity_against_decimal_reference():
    """T-NUM: |r| > 1 days, equity near 1e-6 of the initial cash, 25 bp fee with slippage and impact, substituted
    fills (hours 00-02 removed after F) and a virtual_fallback exit; fsum and ln(final/initial) against a
    precision-100 Decimal reference. A miss is a STOP (PROPOSED_ERRATA), never a wider tolerance."""
    daily, hourly = path_series(crash_jump_closes(), drop_hour=lambda t: t >= F + DAY and t.hour < 3)
    checked = 0
    for s in ef.SCENARIOS:
        res = _ledger(daily, hourly, "M20", s)
        led = res.ledger
        r = daily_log_returns(led)
        with localcontext() as ctx:
            ctx.prec = 100
            ref_d = (led.daily[-1].equity / led.initial_cash).ln()
            ref_sum = sum((((led.daily[i + 1].equity if i + 1 == len(led.daily) - 1
                             else led.daily[i + 1].equity_before_trade) / led.daily[i].equity_before_trade).ln()
                           for i in range(len(led.daily) - 1)), Decimal(0))
            assert abs(ref_d - ref_sum) < Decimal("1e-90")
        ref = float(ref_d)
        assert abs(math.fsum(r) - ref) <= ef.IDENTITY_ABS_TOL
        assert abs(math.log(led.daily[-1].equity / led.initial_cash) - ref) <= ef.IDENTITY_ABS_TOL
        assert ef.identity_raw(led)["abs_error"] <= ef.IDENTITY_ABS_TOL
        assert ef.identity(led)["abs_error"] == {"value": ef.identity_raw(led)["abs_error"], "reason": None}
        if s == "E0":
            kinds = [t.fill_kind for t in led.trades]
            assert max(abs(x) for x in r) > 1
            assert min(d.equity for d in led.daily) / led.initial_cash < Decimal("1e-5")
            assert "substituted" in kinds and kinds[-1] == "virtual_fallback"
        checked += 1
    assert checked == 3


def test_tl_no_position_on_falling_path(count_simulate):
    closes = [max(1, round(50_000_000 * math.exp(-1e-4 * i))) for i in range(N_HOURS)]
    daily, hourly = path_series(closes)
    rows = ef.compute_study(daily, hourly, DATES, DEFAULT_SETTINGS_FILE)
    assert [r["label"] for r in rows] == [ef.NO_POSITION] * 6
    for r in rows:
        assert r["metrics"]["holding_days"] == 0 and r["metrics"]["round_trips"]["including_virtual_exit"] == 0
    assert len(count_simulate) == 6


def test_tl_label_sign_follows_net_mean(computed):
    for r in computed:
        if r["label"] != ef.NO_POSITION:
            positive = r["metrics"]["net_mean_log_return"]["value"] > 0
            assert r["label"] == (ef.OBSERVED_NET_POSITIVE if positive else ef.OBSERVED_NET_NONPOSITIVE)
    daily, hourly = path_series(crash_jump_closes())
    rows = ef.compute_study(daily, hourly, DATES, DEFAULT_SETTINGS_FILE)
    m20 = next(r for r in rows if (r["rule"], r["scenario"]) == ef.PRIMARY)
    assert m20["label"] in (ef.OBSERVED_NET_POSITIVE, ef.OBSERVED_NET_NONPOSITIVE)


def test_tl_partial_no_position_records_stop(fwd_series):
    res = _ledger(fwd_series["day"], fwd_series["hour"])
    led = res.ledger
    assert led.trades
    flat = replace(res, ledger=replace(led, daily=[replace(d, position=0) for d in led.daily]))
    with pytest.raises((ef.StopCalculation, AccountingError)):  # inconsistent ledger: calculation error, no label
        ef.post_checks(flat, "M20", "E0", ef.signal_precheck(fwd_series["day"], DATES, "M20"))


# --- buy and hold -----------------------------------------------------------------------------------------

def test_tb2_buy_and_hold_compared(fwd_series):
    from moneylab.backtest.benchmarks import b2_returns, leg_cost_logs, market_log_returns
    res = _ledger(fwd_series["day"], fwd_series["hour"])
    led = res.ledger
    r = daily_log_returns(led)
    t_days = (led.daily[-1].ref_time - led.daily[0].ref_time) / DAY
    bh = ef.buy_and_hold(led, r, t_days, res.config.costs)
    r_bh = b2_returns(market_log_returns(led), *leg_cost_logs(res.config.costs))
    assert bh["status"] == "compared"
    assert bh["net_mean_difference"]["value"] == pytest.approx(sum(r) / len(r) - sum(r_bh) / len(r_bh), abs=1e-15)
    assert bh["cumulative_difference"]["value"] == pytest.approx(math.expm1(sum(r)) - math.expm1(sum(r_bh)),
                                                                 abs=1e-12)
    assert bh["metrics"]["n_returns"] == 365
    assert ef.forbidden_tokens(bh) == []


def test_tb2a_carried_synthetic_ledger(fwd_series):
    res = _ledger(fwd_series["day"], fwd_series["hour"])
    led = res.ledger
    carried = replace(led, daily=[replace(d, price_source="carried") if i == 5 else d
                                  for i, d in enumerate(led.daily)])
    r = daily_log_returns(carried)
    bh = ef.buy_and_hold(carried, r, 365.0, res.config.costs)
    assert bh == {"status": "not_comparable_carried", "net_mean_difference": None, "cumulative_difference": None,
                  "metrics": None}


def test_tb2b_carried_unreachable_after_rf_precheck(fwd_series):
    late = series_of([b for b in fwd_series["hour"].bars if b.start_utc >= F + DAY + 5 * HOUR])
    for s in ef.SCENARIOS:
        assert ef.rf_precheck(late, DATES, s)["ok"] is (s == "E2")
    res = simulate(fwd_series["day"], late, ef.run_config("M20", "E2", DATES, DEFAULT_SETTINGS_FILE))
    assert all(d.price_source != "carried" for d in res.ledger.daily)


# --- result and stop documents, STOP evidence --------------------------------------------------------------

def test_schema_result_and_stop_documents(computed):
    start = ef.build_start("fixture", T_GO, "a" * 40, "b" * 40, CLEAN, ef.PREREGISTRATION_SHA256, T_GO)
    doc = ef.result_document("fixture", start, "5" * 64, "prepare-x", "6" * 64, {"settings": "h"}, computed)
    assert (doc["schema"], doc["kind"], doc["study_id"], doc["mode"]) == (ef.SCHEMA, "run_result", ef.STUDY_ID,
                                                                         "fixture")
    assert doc["evidence"] == ef.NOT_EVIDENCE and doc["primary"]["rule"] == "M20" and doc["primary"]["scenario"] == "E0"
    assert doc["study_status"] == ef.COMPUTED and len(doc["combinations"]) == 6
    assert ef.forbidden_tokens(doc) == []
    with pytest.raises(ef.StopCalculation):
        ef.result_document("fixture", start, "5" * 64, "p", "6" * 64, {}, computed[:5])
    with pytest.raises(ef.StopCalculation, match="forbidden"):
        ef.result_document("fixture", start, "5" * 64, "p", "6" * 64, {"b1": 1}, computed)
    stop = ef.stop_document("real", ef.STOP_CALCULATION_ERROR, "r", "w", ("M20", "E0"))
    assert stop == {"schema": ef.SCHEMA, "kind": "run_stop", "study_id": ef.STUDY_ID, "mode": "real",
                    "stop_class": ef.STOP_CALCULATION_ERROR, "reason": "r", "where": "w",
                    "combination": {"rule": "M20", "scenario": "E0"}}

def test_tb2_forbidden_substrings_and_hex_exception_paths(computed):
    """ERRATA-001 E1: "b1" / "flag" anywhere in keys or string values, except a 64-hex value at five paths."""
    from moneylab.backtest.settings import settings_hashes
    hexb1 = "b1" + "0" * 62
    assert set(settings_hashes(DEFAULT_SETTINGS_FILE)) == {"path", "file_name", "normalization",
                                                          "sha256_lf_normalized", "sha256_raw_bytes"}
    start = ef.build_start("fixture", T_GO, "a" * 40, "b" * 40, CLEAN, ef.PREREGISTRATION_SHA256, T_GO)
    settings = {"path": "s.toml", "file_name": "s.toml", "normalization": "lf", "sha256_lf_normalized": hexb1,
                "sha256_raw_bytes": hexb1}
    doc = ef.result_document("fixture", start, hexb1, "prepare-x", hexb1, settings, computed)
    assert ef.forbidden_tokens(doc) == []  # b1 inside a 64-hex value at the exception paths passes
    assert ef.forbidden_tokens(doc | {"constants_sha256": hexb1}) == []
    # the same value elsewhere is a violation
    assert ef.forbidden_tokens(doc | {"labels_note": hexb1}) == ["$.labels_note"]
    with pytest.raises(ef.StopCalculation) as exc:
        ef.result_document("fixture", start, "5" * 64, "prepare-x", "6" * 64, settings | {"path": hexb1}, computed)
    assert exc.value.where == "result" and "$.settings.path" in str(exc.value)
    # at an exception path: not hex, upper-case hex, or "flag" is a violation
    for bad in ("not-a-sha", hexb1.upper(), "flag" + "0" * 60, hexb1[:-1]):
        assert ef.forbidden_tokens(doc | {"start": doc["start"] | {"sha256": bad}}) == ["$.start.sha256"]
    assert ef.forbidden_tokens(doc | {"settings": settings | {"sha256_raw_bytes": 5}}) == ["$.settings.sha256_raw_bytes"]
    # keys and other strings
    assert ef.forbidden_tokens({"b1_x": 1}) == ["${key}"]
    assert ef.forbidden_tokens({"x": "SCREEN_FLAG"}) == ["$.x"]
    assert ef.forbidden_tokens({"x": ["ok", {"B1": 2}]}) == ["$.x[1]{key}"]
    assert ef.forbidden_tokens({"settings": {"file_name": hexb1}}) == ["$.settings.file_name"]


def _ready_prepared(world: World) -> tuple[Path, str]:
    world.fix("day")
    world.fix("hour")
    t = RESULT_T + timedelta(hours=1)
    assert world.cli("econ-fwd-prepare", "--start-record", world.start_record, "--raw-root", world.raw, now=t) == 0
    prep = sorted(world.out.glob("prepare-*"))[0]
    return prep, ef.sha256_bytes((prep / "manifest.json").read_bytes())


@pytest.fixture
def world(tmp_path, fwd_series):
    w = World(tmp_path, fwd_series)
    w.start()
    return w


def test_stop_keeps_evidence_calculation_error(world, monkeypatch, capsys):
    prep, sha = _ready_prepared(world)

    def boom(*a, **k):
        raise ef.StopCalculation("synthetic calculation error", "combination", ("M20", "E1"))

    monkeypatch.setattr(ef, "compute_study", boom)
    capsys.readouterr()
    assert world.cli("econ-fwd-run", "--prepare", prep, "--expect-prepare-manifest-sha256", sha,
                     now=RESULT_T + timedelta(hours=2)) == 1
    out = capsys.readouterr().out
    assert f"STOP {ef.STOP_CALCULATION_ERROR}" in out
    run = sorted(world.out.glob("run-2*"))[0]
    assert not (run / "result.json").exists() and (world.out / "run-lock").is_dir()
    stop = json.loads((run / "stop.json").read_text(encoding="utf-8"))
    assert stop["stop_class"] == ef.STOP_CALCULATION_ERROR and stop["combination"] == {"rule": "M20", "scenario": "E1"}
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["output"] == {"file": "stop.json", "sha256": ef.sha256_bytes((run / "stop.json").read_bytes())}
    assert manifest["prepare_manifest_sha256"] == sha and "status" not in manifest
    es.verify_output(run)
    assert world.cli("econ-fwd-run", "--prepare", prep, "--expect-prepare-manifest-sha256", sha,
                     now=RESULT_T + timedelta(hours=3)) == 1  # the lock stays: no second run


def test_stop_keeps_evidence_integrity_after_run(world):
    prep, sha = _ready_prepared(world)
    day_pull = Path(json.loads(world.fixed("day").read_text(encoding="utf-8"))["pull_dir"])
    out = fwd_pulls.run(world.out, prep, sha, mode="fixture", now=RESULT_T + timedelta(hours=2), code_state=CLEAN,
                        prereg_hashes=PREREG, settings_file=DEFAULT_SETTINGS_FILE,
                        on_before_output=lambda: (day_pull / "late.txt").write_text("x", encoding="utf-8"))
    assert out["stop_class"] == ef.STOP_INTEGRITY_AFTER_RUN
    assert sorted(out["files"]) == ["manifest.json", "stop.json"]
    assert not (out["dir"] / "result.json").exists()


def test_stop_keeps_evidence_integrity_before_run_refuses_without_lock(world, capsys):
    prep, sha = _ready_prepared(world)
    day_pull = Path(json.loads(world.fixed("day").read_text(encoding="utf-8"))["pull_dir"])
    (day_pull / "late.txt").write_text("x", encoding="utf-8")
    capsys.readouterr()
    assert world.cli("econ-fwd-run", "--prepare", prep, "--expect-prepare-manifest-sha256", sha,
                     now=RESULT_T + timedelta(hours=2)) == 1
    assert "DATA_QUALITY_STOP (integrity_before_run)" in capsys.readouterr().out
    assert not (world.out / "run-lock").exists() and not list(world.out.glob("*run-2*"))
    assert world.cli("econ-fwd-integrity", "--start-record", world.start_record) == 1


def test_stop_keeps_evidence_prepare_integrity(world):
    world.fix("day")
    world.fix("hour")
    hour_pull = Path(json.loads(world.fixed("hour").read_text(encoding="utf-8"))["pull_dir"])
    (hour_pull / "pages" / "0000.json").write_bytes(b"[]")
    assert world.cli("econ-fwd-prepare", "--start-record", world.start_record, "--raw-root", world.raw,
                     now=RESULT_T + timedelta(hours=1)) == 1
    prep = sorted(world.out.glob("prepare-*"))[0]
    q = json.loads((prep / "quality.json").read_text(encoding="utf-8"))
    assert (q["study_status"], q["reasons"], q["quality"], q["pulls"]) == (
        ef.DATA_QUALITY_STOP, ["integrity_before_run"], None, None)
    assert q["integrity"]["ok"] is False and q["integrity"]["failures"]
    manifest = json.loads((prep / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["bars"] == {} and manifest["permit"] is None
    assert not (prep / "bars-fixture").exists()


def test_stop_keeps_evidence_wrong_manifest_sha_refused(world, capsys):
    prep, sha = _ready_prepared(world)
    assert world.cli("econ-fwd-run", "--prepare", prep, "--expect-prepare-manifest-sha256", "0" * 64,
                     now=RESULT_T + timedelta(hours=2)) == 1
    assert not (world.out / "run-lock").exists()
    assert world.cli("econ-fwd-run", "--prepare", prep, "--expect-prepare-manifest-sha256", sha.upper(),
                     now=RESULT_T + timedelta(hours=2)) == 1
    assert "refused before computation" in capsys.readouterr().out
    assert MIN == timedelta(minutes=1)


# --- requirement completions (ERRATA-001 resume) ------------------------------------------------------------

def test_tid_prepare_and_run_stop_on_missing_or_altered_start(world, capsys):
    prep, sha = _ready_prepared(world)
    original = world.start_record.read_bytes()
    t = RESULT_T + timedelta(hours=2)

    def refused(k: int) -> None:
        n = len(list(world.out.glob("prepare-*")))
        assert world.cli("econ-fwd-prepare", "--start-record", world.start_record, "--raw-root", world.raw,
                         now=t + k * MIN) == 1
        assert world.cli("econ-fwd-run", "--prepare", prep, "--expect-prepare-manifest-sha256", sha,
                         now=t + k * MIN) == 1
        assert len(list(world.out.glob("prepare-*"))) == n and not (world.out / "run-lock").exists()

    altered = json.loads(original)
    altered["l"] = "2091-03-02"  # inconsistent with t_go
    world.start_record.write_bytes(es.json_bytes(altered))  # synthetic tampering in tmp_path
    refused(0)
    world.start_record.write_bytes(original + b"\n")  # same content, other bytes: SHA differs from the prepare
    capsys.readouterr()
    assert world.cli("econ-fwd-run", "--prepare", prep, "--expect-prepare-manifest-sha256", sha, now=t + MIN) == 1
    assert "start record differs from the prepare record" in capsys.readouterr().out
    assert not (world.out / "run-lock").exists()
    world.start_record.unlink()
    refused(2)


@pytest.fixture(scope="module")
def boundary_runs():
    """M20 on the synthetic crash/jump path for E0, E1, E2. Hours 00-02 are removed after F+1 (E0 and E1 fill
    later than their reference bar; their last exit has no bar); for E2 the day bar of L+2 (its exit bar) is
    removed. post_checks passes for each."""
    daily, hourly = path_series(crash_jump_closes(), drop_hour=lambda t: t >= F + DAY and t.hour < 3)
    no_exit_day = series_of([b for b in daily.bars if b.start_utc != DATES.l + 2 * DAY], "path day")
    out = {}
    for s in ef.SCENARIOS:
        d = no_exit_day if s == "E2" else daily
        res = simulate(d, hourly, ef.run_config("M20", s, DATES, DEFAULT_SETTINGS_FILE))
        ef.post_checks(res, "M20", s, ef.signal_precheck(d, DATES, "M20"))
        out[s] = res
    return out


@pytest.mark.parametrize("s", ef.SCENARIOS)
def test_tb1_rows_and_returns(boundary_runs, s):
    led = boundary_runs[s].ledger
    assert len(led.daily) == 366 and len(daily_log_returns(led)) == 365
    assert led.daily[0].ref_time == ENGINE_SCENARIOS[s].ref_time(F)
    assert led.daily[-1].ref_time == ENGINE_SCENARIOS[s].ref_time(DATES.l + DAY)


@pytest.mark.parametrize("s", ef.SCENARIOS)
def test_tb2_first_equity_before_trade_is_initial_cash(boundary_runs, s):
    led = boundary_runs[s].ledger
    assert led.daily[0].equity_before_trade == led.initial_cash == ef.CAPITAL_KRW


@pytest.mark.parametrize("s", ef.SCENARIOS)
def test_tb3_identity_holds_and_is_serialized_as_values(boundary_runs, s):
    led = boundary_runs[s].ledger
    raw = ef.identity_raw(led)
    expected = abs(math.fsum(daily_log_returns(led)) - math.log(led.daily[-1].equity / led.initial_cash))
    assert raw["abs_error"] == expected <= ef.IDENTITY_ABS_TOL and raw["tolerance"] == 1e-12
    assert ef.identity(led) == {k: {"value": v, "reason": None} for k, v in raw.items()}


@pytest.mark.parametrize("s", ef.SCENARIOS)
def test_tb4_entry_at_f_and_exit_at_l_plus_1_carry_costs(boundary_runs, s):
    led = boundary_runs[s].ledger
    first, last = led.trades[0], led.trades[-1]
    assert first.side.lower() == "buy" and first.day == F
    assert last.side.lower() == "sell" and last.virtual and last.day == DATES.l + DAY
    for t in (first, last):
        assert t.fee > 0 and t.slippage_cost > 0


@pytest.mark.parametrize("s", ef.SCENARIOS)
def test_tb5_substituted_fill_after_reference_time(boundary_runs, s):
    led = boundary_runs[s].ledger
    subs = [t for t in led.trades if t.fill_kind == "substituted"]
    for t in subs:
        assert t.fill_bar_start > t.order_time and t.fill_time > t.order_time
    if s in ("E0", "E1"):
        assert subs and subs[0].day == F  # the entry bar at F+1 00:00-02:00 is missing
    else:  # E2 fills on the day bar; a missing day bar makes the signal NOT_COMPUTABLE instead (T-K1)
        assert subs == []


@pytest.mark.parametrize("s", ef.SCENARIOS)
def test_tb6_virtual_fallback_exit(boundary_runs, s):
    last = boundary_runs[s].ledger.trades[-1]
    assert last.virtual and last.fill_kind == "virtual_fallback"


@pytest.mark.parametrize("s", ef.SCENARIOS)
def test_tb7_round_trip_pnl_sum_equals_equity_change(boundary_runs, s):
    led = boundary_runs[s].ledger
    rts, open_at_end = pair_round_trips(led)
    assert rts and not open_at_end and rts[-1].virtual_close
    with localcontext() as ctx:
        ctx.prec = 100
        total = sum((rt.net_pnl for rt in rts), Decimal(0))
        assert total == led.daily[-1].equity - led.initial_cash
    assert round_trip_report(led)["invariant"]["holds"] is True


def test_r1_lookback_bars_and_range_lengths(fwd_series, count_simulate):
    assert DATES.day_range[0] == F - 120 * DAY
    assert (DATES.day_range[1] - DATES.day_range[0]) / DAY == 487
    assert (DATES.hour_range[1] - DATES.hour_range[0]) / HOUR == 8784
    bars = fwd_series["day"].bars

    def without(*days):
        return series_of([b for b in bars if b.start_utc not in days])

    assert ef.signal_precheck(fwd_series["day"], DATES, "M120")[0][0] is not None  # F-120 present: computed
    assert ef.signal_precheck(without(F - 120 * DAY), DATES, "M120")[0] == (None, "insufficient_history")
    for gap in (F - 20 * DAY, F + 100 * DAY, DATES.l):  # a missing day in [F-20, L]
        assert any(v is None for v, _ in ef.signal_precheck(without(gap), DATES, "M20")), gap
    assert all(v is not None for v, _ in ef.signal_precheck(without(F - 21 * DAY), DATES, "M20"))
    rows = ef.compute_study(without(F - 21 * DAY), fwd_series["hour"], DATES, DEFAULT_SETTINGS_FILE)
    for r in rows:  # F-21 is outside the M20 window and inside the M120 window
        if r["rule"] == "M120":
            assert (r["label"], r["reason"], r["metrics"]) == (ef.NOT_COMPUTABLE, ef.SIGNAL_REASON, None)
        else:
            assert r["label"] != ef.NOT_COMPUTABLE
    assert sorted(count_simulate) == ["M20/E0", "M20/E1", "M20/E2"]
    count_simulate.clear()
    rows = ef.compute_study(without(F - 20 * DAY), fwd_series["hour"], DATES, DEFAULT_SETTINGS_FILE)
    assert [(r["label"], r["reason"]) for r in rows] == [(ef.NOT_COMPUTABLE, ef.SIGNAL_REASON)] * 6
    assert count_simulate == []


def test_tq_q2_q3_count_leading_and_trailing_missing(fwd_series):
    d_lo, d_hi = DATES.day_range
    h_lo, h_hi = DATES.hour_range
    days = [b.start_utc for b in fwd_series["day"].bars if d_lo <= b.start_utc < d_hi]
    hours = [b.start_utc for b in fwd_series["hour"].bars if h_lo <= b.start_utc < h_hi]
    assert (len(days), len(hours)) == (487, 8784)

    def drop(series, gone):
        return series_of([b for b in series.bars if b.start_utc not in gone])

    q = _q(drop(fwd_series["day"], {days[0], days[-1]}), fwd_series["hour"])
    assert (q["Q2"]["missing"], q["Q2"]["expected"], q["Q2"]["status"]) == (2, 487, ef.PASS)
    q = _q(drop(fwd_series["day"], {days[0], days[1], days[-1]}), fwd_series["hour"])
    assert (q["Q2"]["missing"], q["Q2"]["status"], q["Q2"]["ratio"]) == (3, ef.FAIL, "3/487")
    q = _q(fwd_series["day"], drop(fwd_series["hour"], set(hours[:44] + hours[-43:])))
    assert (q["Q3"]["missing"], q["Q3"]["expected"], q["Q3"]["status"]) == (87, 8784, ef.PASS)
    q = _q(fwd_series["day"], drop(fwd_series["hour"], set(hours[:44] + hours[-44:])))
    assert (q["Q3"]["missing"], q["Q3"]["status"]) == (88, ef.FAIL)


def test_tq_q4_lookback_runs_count_and_event_boundary(fwd_series):
    days = [b.start_utc for b in fwd_series["day"].bars]
    hours = [b.start_utc for b in fwd_series["hour"].bars if b.start_utc >= DATES.hour_range[0]]
    lookback_run = series_of([b for b in fwd_series["day"].bars if b.start_utc not in set(days[10:13])])
    assert days[12] < F  # the run is in the lookback, before the signal days
    q = _q(lookback_run, fwd_series["hour"])
    assert q["Q4"]["events"] == [{"interval": "day", "first_missing": ef.iso_us(days[10]), "missing": 3}]
    one_hour_run = series_of([b for b in fwd_series["hour"].bars if b.start_utc not in set(hours[500:507])])
    two_hour_runs = series_of([b for b in fwd_series["hour"].bars
                               if b.start_utc not in set(hours[500:507] + hours[3000:3007])])
    q = _q(lookback_run, one_hour_run)
    assert (q["Q4"]["count"], q["Q4"]["status"]) == (2, ef.PASS)
    q = _q(lookback_run, two_hour_runs)
    assert (q["Q4"]["count"], q["Q4"]["status"]) == (3, ef.FAIL)
    leading = series_of([b for b in fwd_series["day"].bars if b.start_utc not in set(days[:3])])
    assert _q(leading, fwd_series["hour"])["Q4"]["events"][0] == {"interval": "day",
                                                                   "first_missing": ef.iso_us(days[0]), "missing": 3}


def test_tq_q7_comparable_day_definition(fwd_series):
    d = list(fwd_series["day"].bars)
    lookback = [i for i, b in enumerate(d) if b.start_utc < DATES.hour_range[0]]
    bumped_lookback = series_of([replace(b, high=b.high + 1) if i in lookback else b for i, b in enumerate(d)])
    q = _q(bumped_lookback, fwd_series["hour"])
    assert (q["Q7"]["comparable_days"], q["Q7"]["mismatched_days"]) == (366, 0)  # lookback days are not compared
    day = DATES.hour_range[0] + 10 * DAY
    hour_gone = series_of([b for b in fwd_series["hour"].bars if b.start_utc != day + 5 * HOUR])
    bumped = series_of([replace(b, high=b.high + 1) if b.start_utc == day else b for b in d])
    q = _q(bumped, hour_gone)  # a day with 23 hours is not comparable, so its mismatch is not counted
    assert (q["Q7"]["comparable_days"], q["Q7"]["mismatched_days"]) == (365, 0)


def test_tq_03_conditions_not_applied(fwd_series):
    pulls = {iv: GOOD_PULLS[iv] | {"reached_earliest": False, "first_start": "2001-01-01T00:00:00",
                                   "pull_stage": "other"} for iv in ef.INTERVALS}
    q = _q(fwd_series["day"], fwd_series["hour"], pulls)
    assert q["Q1"] == {"day": ef.PASS, "hour": ef.PASS} and q["Q6"] == {"day": ef.PASS, "hour": ef.PASS}
    assert set(q) == {"Q1", "Q2", "Q3", "Q4", "Q6", "Q7", "report_only"} and ef.quality_passed(q)
    assert ef.quality_failures(q) == []


def test_tq_q7_no_comparable_day_is_data_quality_stop_and_no_simulate(tmp_path, fwd_series, count_simulate):
    hour = series_of([b for b in fwd_series["hour"].bars
                      if not (b.start_utc >= DATES.hour_range[0] and b.start_utc.hour == 5)])
    w = World(tmp_path, {"day": fwd_series["day"], "hour": hour})
    w.start()
    w.fix("day")
    w.fix("hour", base=RESULT_T + timedelta(hours=1))
    t = RESULT_T + timedelta(hours=2)
    assert w.cli("econ-fwd-prepare", "--start-record", w.start_record, "--raw-root", w.raw, now=t) == 1
    prep = sorted(w.out.glob("prepare-*"))[0]
    q = json.loads((prep / "quality.json").read_text(encoding="utf-8"))
    assert q["study_status"] == ef.DATA_QUALITY_STOP and "Q7 NOT_EVALUATED" in q["reasons"]
    assert q["quality"]["Q7"]["comparable_days"] == 0
    sha = ef.sha256_bytes((prep / "manifest.json").read_bytes())
    assert w.cli("econ-fwd-run", "--prepare", prep, "--expect-prepare-manifest-sha256", sha, now=t + MIN) == 1
    assert not (w.out / "run-lock").exists() and count_simulate == []


def test_tk1_tampered_row_or_return_counts_stop(fwd_series, monkeypatch):
    res = _ledger(fwd_series["day"], fwd_series["hour"])
    sig = ef.signal_precheck(fwd_series["day"], DATES, "M20")
    short = replace(res, ledger=replace(res.ledger, daily=res.ledger.daily[:-1]))
    with pytest.raises(ef.StopCalculation, match="daily rows"):
        ef.post_checks(short, "M20", "E0", sig)
    monkeypatch.setattr(ef, "daily_log_returns", lambda led: daily_log_returns(led)[:-1])
    with pytest.raises(ef.StopCalculation, match="daily returns"):
        ef.post_checks(res, "M20", "E0", sig)


@pytest.mark.parametrize("s", ef.SCENARIOS)
def test_tk1_rule_precheck_equals_engine_first_row(fwd_series, s):
    ref = ENGINE_SCENARIOS[s].ref_time(F)
    hourly, daily = fwd_series["hour"], fwd_series["day"]
    cfg = ef.run_config("M20", s, DATES, DEFAULT_SETTINGS_FILE)
    rf = ef.rf_precheck(hourly, DATES, s)
    row = simulate(daily, hourly, cfg).ledger.daily[0]
    assert (rf["source"], rf["bar_end"], rf["ref_utc"]) == ("ref_close", ef.iso_us(ref), ef.iso_us(ref))
    assert (row.ref_time, row.price, row.price_source) == (ref, rf["price"], "ref_close")
    gap = series_of([b for b in hourly.bars if b.end_utc != ref])  # the bar ending at the reference time is gone
    rf = ef.rf_precheck(gap, DATES, s)
    row = simulate(daily, gap, cfg).ledger.daily[0]
    assert (rf["source"], rf["bar_end"]) == ("last_close", ef.iso_us(ref - HOUR))
    assert (row.price, row.price_source) == (rf["price"], "last_close")
    none = series_of([b for b in hourly.bars if b.end_utc > ref])  # no bar ends by the reference time
    assert ef.rf_precheck(none, DATES, s) | {} == {"ref_utc": ef.iso_us(ref), "bar_start": None, "bar_end": None,
                                                   "source": None, "ok": False}
    bar = hourly.last_ended_by(ref)
    at = ef.StudyDates(DATES.t_go, DATES.f, bar.end_utc - 3 * DAY)  # G_end == the bar end: admitted
    assert at.g_end == bar.end_utc and ef.rf_precheck(hourly, at, s)["ok"] is True
    before = ef.StudyDates(DATES.t_go, DATES.f, bar.end_utc - 3 * DAY - timedelta(microseconds=1))
    assert ef.rf_precheck(hourly, before, s)["ok"] is False


def test_tc1_data_shortage_versus_cash_signal(count_simulate):
    closes = [max(1, round(50_000_000 * math.exp(-1e-4 * i))) for i in range(N_HOURS)]
    daily, hourly = path_series(closes)
    rows = ef.compute_study(daily, hourly, DATES, DEFAULT_SETTINGS_FILE)
    assert all(r["label"] == ef.NO_POSITION and r["metrics"] is not None for r in rows)  # cash: computed
    count_simulate.clear()
    short = series_of([b for b in daily.bars if b.start_utc != F + 50 * DAY])
    rows = ef.compute_study(short, hourly, DATES, DEFAULT_SETTINGS_FILE)
    assert all((r["label"], r["reason"], r["metrics"]) == (ef.NOT_COMPUTABLE, ef.SIGNAL_REASON, None) for r in rows)
    assert count_simulate == []


def test_f1_direct_simulate_raises_engine_error_on_same_condition(fwd_series):
    hourly = series_of([b for b in fwd_series["hour"].bars if b.end_utc <= DATES.l + 2 * DAY])
    for s in ef.SCENARIOS:
        cfg = ef.run_config("M20", s, DATES, DEFAULT_SETTINGS_FILE)
        assert evaluation_boundary(cfg).valuation_end > hourly.last_end  # the precheck's condition
        with pytest.raises(DataIntegrityError):
            simulate(fwd_series["day"], hourly, cfg)


def test_report_keys_value_formats(computed):
    for r in computed:
        m = r["metrics"]
        for k in ("net_mean_log_return", "annualized_net_log_return", "cumulative_net_return", "exposure"):
            assert {"value", "reason"} <= set(m[k]) and isinstance(m[k]["value"], float), k
        assert {"value", "reason"} <= set(m["mdd"])
        for k in ("fsum", "ln_ratio", "abs_error", "tolerance"):
            assert m["identity"][k] == {"value": m["identity"][k]["value"], "reason": None}
            assert isinstance(m["identity"][k]["value"], float)
        assert m["identity"]["tolerance"]["value"] == ef.IDENTITY_ABS_TOL
        counts = [m["holding_days"], m["unfilled"], m["cancelled"], m["signal_none"]["count"],
                  *m["fill_kinds"].values(), *m["price_sources"].values(), *m["round_trips"].values()]
        assert all(isinstance(c, int) and not isinstance(c, bool) for c in counts)
        costs = m["cost_analysis"]["costs_krw"]
        assert costs and all(isinstance(v, str) and Decimal(v) >= 0 for v in costs.values())
        bef = m["break_even_fee"]
        assert bef["capital_krw"] == "10000000" and "capital_krw_module_constant" in bef
        bh = m["buy_and_hold"]
        assert bh["status"] == "compared" and {"value", "reason"} <= set(bh["net_mean_difference"])
        assert r["capital_krw"] == "10000000" and isinstance(r["fee_bps"], int)


def test_report_keys_identity_check_uses_raw_floats(fwd_series, monkeypatch):
    res = simulate(fwd_series["day"], fwd_series["hour"], ef.run_config("M20", "E0", DATES, DEFAULT_SETTINGS_FILE))
    sig = ef.signal_precheck(fwd_series["day"], DATES, "M20")
    raw = ef.identity_raw(res.ledger)
    monkeypatch.setattr(ef, "identity_raw", lambda led: raw | {"abs_error": 1.5e-12})
    with pytest.raises(ef.StopCalculation, match="identity"):
        ef.post_checks(res, "M20", "E0", sig)
    monkeypatch.setattr(ef, "identity_raw", lambda led: raw | {"fsum": float("nan")})
    with pytest.raises(MetricError):
        ef.identity(res.ledger)


def test_tl_priority_order_and_primary_position(computed, fwd_series):
    closes = [max(1, round(50_000_000 * math.exp(-1e-4 * i))) for i in range(N_HOURS)]
    flat = _ledger(*path_series(closes)).ledger
    traded = _ledger(fwd_series["day"], fwd_series["hour"]).ledger
    assert flat.trades == [] and traded.trades

    def m(v, held):
        return {"holding_days": held, "net_mean_log_return": {"value": v, "reason": None}}

    assert ef.label_for(None, flat) == ef.label_for(None, traded) == ef.NOT_COMPUTABLE
    assert ef.label_for(m(1.0, 0), flat) == ef.NO_POSITION  # NO_POSITION before the sign
    assert ef.label_for(m(1e-12, 5), traded) == ef.OBSERVED_NET_POSITIVE
    assert ef.label_for(m(0.0, 5), traded) == ef.OBSERVED_NET_NONPOSITIVE
    start = ef.build_start("fixture", T_GO, "a" * 40, "b" * 40, CLEAN, ef.PREREGISTRATION_SHA256, T_GO)
    doc = ef.result_document("fixture", start, "5" * 64, "p", "6" * 64, {}, computed)
    assert (doc["combinations"][0]["rule"], doc["combinations"][0]["scenario"]) == ef.PRIMARY
    assert doc["primary"]["label"] == doc["combinations"][0]["label"]
    alt = [dict(c) for c in computed]
    alt[0] = alt[0] | {"label": ef.NOT_COMPUTABLE, "reason": ef.RF_REASON, "metrics": None}
    doc = ef.result_document("fixture", start, "5" * 64, "p", "6" * 64, {}, alt)
    assert doc["primary"]["label"] == ef.NOT_COMPUTABLE  # never replaced by an M120 result
