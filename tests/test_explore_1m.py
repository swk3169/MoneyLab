"""EXPLORE-1M-01 offline tests (Work Order section 6).

Every input is built in memory: SYNTHETIC bars from tests/backtest_helpers, and series labelled provenance kind
"real" only as in-memory test doubles for the permit path (no market data, no file fixture, nothing under
data/). Call counts use monitors patched into the explore_1m namespace (or, for T-PS, the portfolio engine).
"""

from __future__ import annotations

import ast
import hashlib
import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Context, Decimal, localcontext
from pathlib import Path

import pytest
from backtest_helpers import DAY, HOUR, T0, daily_bars, flat_bar, hourly_bars, random_market, series

from moneylab.backtest import constrained_run, explore_1m, portfolio
from moneylab.backtest.code_state import classify_worktree
from moneylab.backtest.costs import CostModel, impact_bps_for_capital
from moneylab.backtest.data import DataIntegrityError
from moneylab.backtest.econ_screen import pull_stage
from moneylab.backtest.explore_1m import (
    ENGINE_A,
    ENGINE_B,
    EXPECTED_GRID_SHA256,
    FIXED_LABELS,
    GRID,
    Cell,
    ComputePermit,
    ExploreComputationError,
    ExportPermit,
    Grid,
    LoadPermit,
    Overlay,
    PermitError,
    canonical_json,
    grid_sha256,
    issue_compute_permit,
    issue_export_permit,
    prepare_record,
    register_exports,
    run_explore,
)
from moneylab.backtest.ledger import DailyRow, Ledger
from moneylab.backtest.order_rules import DOC_PUBLIC, SYNTHETIC_TEST, InputError, OrderRules, RuleValue
from moneylab.backtest.portfolio import RunConfig

D = Decimal
P50 = Context(prec=50)
DOC_SRC = "https://docs.upbit.com/kr/docs/krw-market-info updatedAt 2026-05-04"
ZERO = CostModel.scenario(0)
COMMIT = "0123456789abcdef0123456789abcdef01234567"
PULLS = {"day": ("pull-day-test-double", "a" * 64), "hour": ("pull-hour-test-double", "b" * 64)}
OUT_ROOT = Path("/explore-1m-01-test-double/explore_1m_01")  # a name only: never created, read or written
WATCHED = ("simulate", "_run", "plan_buy", "plan_sell", "opex_overlay", "drawdown_record")
REAL_D0 = datetime(2023, 11, 25, tzinfo=UTC)  # LOCKED_SPEC: F = 2024-03-24, E = 2024-03-29
REAL_F = datetime(2024, 3, 24, tzinfo=UTC)
REAL_E = datetime(2024, 3, 29, tzinfo=UTC)
BUMPS = {datetime(2024, 3, 24, tzinfo=UTC), datetime(2024, 3, 26, tzinfo=UTC), datetime(2024, 3, 29, tzinfo=UTC)}
INVALID_AFTER_OPEX = {"status": "INVALID", "reason": "nonpositive_equity_after_opex"}


def day(n: int) -> datetime:
    return T0 + n * DAY


def at(n: int, hour: int = 0) -> datetime:
    return T0 + n * DAY + timedelta(hours=hour)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def invalid(reason: str) -> dict[str, str]:
    return {"status": "INVALID", "reason": reason}


def monitor(monkeypatch, names=WATCHED):
    counts = dict.fromkeys(names, 0)
    for name in names:
        original = getattr(explore_1m, name)

        def wrapper(*args, _name=name, _original=original, **kwargs):
            counts[_name] += 1
            return _original(*args, **kwargs)

        monkeypatch.setattr(explore_1m, name, wrapper)
    return counts


# --- synthetic builders ---------------------------------------------------------------------------------


def rules(step: str = "0.00000001") -> OrderRules:
    return OrderRules(RuleValue(D(5000), DOC_PUBLIC, DOC_SRC), RuleValue(D(step), SYNTHETIC_TEST, "synthetic test value"),
                      RuleValue(D(1000), DOC_PUBLIC, DOC_SRC))


def a_cell(costs: CostModel = ZERO) -> Cell:
    return Cell("A0", ENGINE_A, costs, None)


def b_cell(costs: CostModel = ZERO, rule_set: OrderRules | None = None, name: str = "B0") -> Cell:
    return Cell(name, ENGINE_B, costs, rule_set if rule_set is not None else rules(), comparable_to_A0=name == "B0")


def grid(cells, overlays=(), first: int = 20, last: int = 21, cash: int = 1000000) -> Grid:
    return Grid("M20", "E0", "prereg_6_3", D(cash), tuple(cells), tuple(overlays), first_day=day(first),
                last_day=day(last))


def two_price_market(early: int, late: int, kind: str = "synthetic"):
    """M20: D20 close 101 -> 1 (buy at the day-21 00:00 bar), D21 close 100 -> 0 (sell at the day-22 bar).
    Hourly closes are `early` up to day 21 and `late` afterwards."""
    daily = series(daily_bars([100] * 20 + [101, 100]), kind)
    hourly = series(hourly_bars(24, lambda d, h: D(early if d <= 21 else late)), kind)
    return daily, hourly


# --- in-memory "real"-labelled test doubles and permit inputs -------------------------------------------


def real_close(start: datetime) -> Decimal:
    return D(50500000) if start in BUMPS else D(50000000)


def real_pair(*, hour_end: datetime = datetime(2024, 4, 1, tzinfo=UTC), market: str = "KRW-BTC", kind: str = "real",
              bump: Decimal = D(0)):
    days = []
    t = REAL_D0
    while t <= datetime(2024, 3, 31, tzinfo=UTC):
        days.append(flat_bar("day", t, real_close(t) + bump, market))
        t += DAY
    hours = []
    t = datetime(2024, 3, 15, tzinfo=UTC)
    while t < hour_end:
        hours.append(flat_bar("hour", t, real_close(t.replace(hour=0)) + bump, market))
        t += HOUR
    return series(days, kind, "in-memory test double"), series(hours, kind, "in-memory test double")


def pull_checks() -> dict:
    out = {}
    for iv in ("day", "hour"):
        pull_id, pull_sha = PULLS[iv]
        out[iv] = {"pull_id": pull_id, "pull_json_sha256": pull_sha, "interval": iv, "provenance": "real",
                   "market": "KRW-BTC", "requested_start": "2017-01-01T00:00:00Z",
                   "requested_end": "2024-04-01T00:00:00Z", "status": "complete", "verify_ok": True,
                   "reached_earliest": True, "first_start": "2017-09-25T00:00:00Z", "duplicates_conflicting": 0,
                   "duplicates_identical": 0, "invalid": 0, "excluded_out_of_range": 0,
                   "at_or_after_requested_end": 0}
    return out


def checks_with(iv: str, **changes) -> dict:
    c = pull_checks()
    c[iv].update(changes)
    return c


def code_state(commit: str = COMMIT, entries=()) -> dict:
    return classify_worktree(commit, list(entries))


def manifests(daily, hourly) -> dict:
    return {iv: {"schema": "moneylab.backtest.bars/1", "provenance": "real", "interval": iv, "market": "KRW-BTC",
                 "source_pull": {"pull_id": PULLS[iv][0]}, "bars_file": f"bars_{iv}.jsonl", "bars": len(s),
                 "bars_sha256": s.provenance.bars_sha256}
            for iv, s in (("day", daily), ("hour", hourly))}


def exports() -> dict:
    return {iv: {"dir_name": PULLS[iv][0], "bars_file_sha256": "c" * 64} for iv in ("day", "hour")}


def export_permit() -> ExportPermit:
    return issue_export_permit(PULLS, OUT_ROOT, COMMIT, pull_checks(), code_state())


def load_permit(daily, hourly) -> LoadPermit:
    return register_exports(export_permit(), manifests(daily, hourly))


def record_for(daily, hourly) -> bytes:
    checks = pull_checks()
    return prepare_record(load_permit(daily, hourly), checks, pull_stage(checks), exports(), daily, hourly, code_state())


def direct_permit(record: bytes) -> ComputePermit:
    """Test double binding a prepare record directly. issue_compute_permit needs a quality PASS the short
    in-memory series cannot reach; its conditions are tested on their own (T-PC)."""
    rec = json.loads(record)
    return ComputePermit(record_sha256=sha(record), pulls=tuple((iv, *PULLS[iv]) for iv in ("day", "hour")),
                         bars=(("day", rec["bars_sha256"]["day"]), ("hour", rec["bars_sha256"]["hour"])),
                         grid_sha256=EXPECTED_GRID_SHA256, commit=COMMIT, market="KRW-BTC", d0=rec["d0"],
                         first_signal_day=rec["first_signal_day"], last_signal_day=rec["last_signal_day"])


def edited(record: bytes, edit) -> bytes:
    rec = json.loads(record)
    edit(rec)
    return canonical_json(rec)


def good_doc(iv: str = "day") -> dict:
    return {"provenance": "real", "interval": iv, "pull_id": PULLS[iv][0], "market": "KRW-BTC",
            "requested_start": "2017-01-01T00:00:00Z", "requested_end": "2024-04-01T00:00:00Z"}


def real_config() -> RunConfig:
    return RunConfig("M20", REAL_F, REAL_E, D(1000000), CostModel.scenario(25, 5, 1), fill_substitution="prereg_6_3")


@pytest.fixture(scope="module")
def world():
    daily, hourly = real_pair()
    record = record_for(daily, hourly)
    return daily, hourly, record, direct_permit(record)


@pytest.fixture(scope="module")
def real_result(world):
    daily, hourly, record, permit = world
    return run_explore(daily, hourly, permit, record)


# --- T-I: imports ---------------------------------------------------------------------------------------

STDLIB = {"__future__", "dataclasses", "decimal", "datetime", "fractions", "hashlib", "json", "math", "typing"}
ALLOWED_FROM = {
    "moneylab.backtest.constrained_run": {
        "_run", "opex_overlay", "drawdown_record", "ConstrainedResult", "OpexOverlay", "DrawdownRecord", "C_OK",
        "C_NONPOSITIVE", "INVALID", "MDD_LABELS", "DUST_AT_END", "DUST_FROM_MIN_ORDER_REFUSAL", "DUST_FROM_ROUNDING",
        "DUST_CARRIED_INTO_POSITION", "ROUND_TRIPS_NOT_PAIRED_DUST", "MODEL_VALUE_NOT_REALIZABLE",
        "NONPOSITIVE_REASON", "DEFAULT_MDD_REF"},
    "moneylab.backtest.order_rules": {
        "InputError", "OrderRules", "plan_buy", "plan_sell", "require_complete", "rule_labels", "RuleValue",
        "RuleMissing", "BuyPlan", "SellPlan", "DOC_PUBLIC", "UNCONFIRMED", "SYNTHETIC_TEST", "SYNTHETIC_UNCONSTRAINED",
        "REFUSED_BELOW_MIN_ORDER", "REFUSED_INSUFFICIENT_CASH"},
    "moneylab.backtest.portfolio": {"simulate", "RunConfig", "EvaluationBoundary", "evaluation_boundary",
                                    "BacktestResult"},
    "moneylab.backtest.costs": {"PRECISION", "CostModel", "LegCost", "impact_bps_for_capital"},
    "moneylab.backtest.data": {"BarSeries", "DataIntegrityError", "LookAheadError"},
    "moneylab.backtest.ledger": {"DailyRow", "Ledger"},
    "moneylab.domain.bars": {"BarProvenance", "bars_sha256", "utc_iso"},
    "moneylab.backtest.code_state": {"code_state_problems", "classify_worktree"},
    "moneylab.backtest.econ_screen": {"LOCKED_SPEC", "ScreenSpec", "bar_quality", "pull_stage", "quality_summary",
                                      "PASS", "INVALID", "NOT_EVALUATED"},
}
FILE_IO_CALLS = {"open", "read_text", "write_text", "read_bytes", "write_bytes", "mkdir", "unlink", "rmdir", "touch",
                 "rename", "iterdir", "glob"}


def test_t_i_imports_stay_in_the_allowlist():
    assert {n for names in ALLOWED_FROM.values() for n in names if n.startswith("_")} == {"_run"}
    tree = ast.parse(Path(explore_1m.__file__).read_text(encoding="utf-8"))
    seen = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name in STDLIB, alias.name
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0 and node.module is not None
            if node.module in STDLIB:
                continue
            assert node.module in ALLOWED_FROM, node.module
            for alias in node.names:
                assert alias.name in ALLOWED_FROM[node.module], (node.module, alias.name)
                seen.add(alias.name)
        elif isinstance(node, ast.Call):
            func = node.func
            name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else None
            assert name not in FILE_IO_CALLS, name
    assert "_run" in seen
    assert not any(n in seen for n in ("_ratios", "_check_series", "_check_config", "require_synthetic"))


# --- T-PE: ExportPermit ---------------------------------------------------------------------------------


def test_t_pe_export_permit_allows_only_the_approved_pulls():
    p = export_permit()
    assert type(p) is ExportPermit
    bars_root = OUT_ROOT / "prepare" / "bars"
    assert p.allows_pull(good_doc("day"), PULLS["day"][1], bars_root) is True
    assert p.allows_pull(good_doc("hour"), PULLS["hour"][1], bars_root) is True
    refused = [
        (good_doc(), "f" * 64, bars_root),
        ({**good_doc(), "pull_id": "other"}, PULLS["day"][1], bars_root),
        ({**good_doc(), "provenance": "fixture"}, PULLS["day"][1], bars_root),
        ({**good_doc(), "market": "KRW-ETH"}, PULLS["day"][1], bars_root),
        ({**good_doc(), "requested_end": "2024-05-01T00:00:00Z"}, PULLS["day"][1], bars_root),
        ({**good_doc(), "interval": "week"}, PULLS["day"][1], bars_root),
        (good_doc("hour"), PULLS["day"][1], bars_root),
        ("not a dict", PULLS["day"][1], bars_root),
        (good_doc(), PULLS["day"][1], OUT_ROOT / "prepare" / "other"),
        (good_doc(), PULLS["day"][1], OUT_ROOT.parent / "elsewhere" / "prepare" / "bars"),
        (good_doc(), PULLS["day"][1], "a/str/has/no/resolve/bars"),
    ]
    for doc, pull_sha, root in refused:
        assert p.allows_pull(doc, pull_sha, root) is False


def test_t_pe_export_permit_never_loads_or_simulates(world):
    daily, hourly, _, _ = world
    p = export_permit()
    assert p.admits_bars_dir(manifests(daily, hourly)["day"]) is False
    assert p.admits(daily, hourly) is False


EXPORT_FAILURES = {
    "0-approved-pulls": dict(approved={"day": PULLS["day"]}),
    "0-commit": dict(commit=""),
    "1-not-dict": dict(checks=[]),
    "1-missing-hour": dict(checks={"day": pull_checks()["day"]}),
    "1-extra-key": dict(checks={**pull_checks(), "week": {}}),
    "1-value-not-dict": dict(checks={"day": pull_checks()["day"], "hour": "x"}),
    "2-dirty": dict(code_state=code_state(entries=[(" M", "src/moneylab/backtest/x.py")])),
    "2-other-commit": dict(code_state=code_state(commit="f" * 40)),
    "3-pull-sha": dict(checks=checks_with("day", pull_json_sha256="f" * 64)),
    "3-pull-id": dict(checks=checks_with("hour", pull_id="other")),
    "3-interval": dict(checks=checks_with("hour", interval="day")),
    "3-provenance": dict(checks=checks_with("day", provenance="fixture")),
    "3-market": dict(checks=checks_with("hour", market="KRW-ETH")),
    "3-range": dict(checks=checks_with("day", requested_start="2017-01-02T00:00:00Z")),
    "4-stage": dict(checks=checks_with("hour", verify_ok=False)),
    "5-root-name": dict(out_root=OUT_ROOT.parent / "elsewhere"),
    "5-root-not-path": dict(out_root="explore_1m_01"),
}


@pytest.mark.parametrize("case", sorted(EXPORT_FAILURES))
def test_t_pe_each_issue_condition_refuses(case):
    args = dict(approved=PULLS, out_root=OUT_ROOT, commit=COMMIT, checks=pull_checks(), code_state=code_state())
    args.update(EXPORT_FAILURES[case])
    with pytest.raises(PermitError):
        issue_export_permit(args["approved"], args["out_root"], args["commit"], args["checks"], args["code_state"])


# --- T-PL: LoadPermit -----------------------------------------------------------------------------------


def test_t_pl_load_permit_admits_only_registered_bars(world):
    daily, hourly, _, _ = world
    load = load_permit(daily, hourly)
    assert type(load) is LoadPermit
    m = manifests(daily, hourly)
    assert load.admits_bars_dir(m["day"]) is True and load.admits_bars_dir(m["hour"]) is True
    for bad in ({**m["day"], "bars_sha256": "d" * 64}, {**m["day"], "source_pull": {"pull_id": "other"}},
                {**m["hour"], "provenance": "fixture"}, {**m["hour"], "market": "KRW-ETH"},
                {**m["hour"], "interval": "week"}, "not a dict"):
        assert load.admits_bars_dir(bad) is False
    assert load.allows_pull(good_doc(), PULLS["day"][1], OUT_ROOT / "prepare" / "bars") is False
    assert load.admits(daily, hourly) is False


def test_t_pl_conditions_1_and_2_refuse(world):
    daily, hourly, _, _ = world
    m = manifests(daily, hourly)
    for not_export in (load_permit(daily, hourly), None, {"pulls": PULLS}):
        with pytest.raises(PermitError):
            register_exports(not_export, m)
    for bad in ({"day": m["day"]}, {**m, "week": m["day"]}, [m["day"], m["hour"]]):
        with pytest.raises(PermitError):
            register_exports(export_permit(), bad)


REGISTER_FAILURES = {
    "schema": ("day", {"schema": "other/1"}),
    "provenance": ("hour", {"provenance": "fixture"}),
    "interval": ("day", {"interval": "hour"}),
    "market": ("hour", {"market": "KRW-ETH"}),
    "source-pull": ("day", {"source_pull": {"pull_id": "other"}}),
    "source-pull-missing": ("day", {"source_pull": None}),
    "bars-file": ("hour", {"bars_file": "bars.jsonl"}),
    "bars-zero": ("day", {"bars": 0}),
    "bars-bool": ("day", {"bars": True}),
    "bars-str": ("day", {"bars": "128"}),
    "sha-upper": ("hour", {"bars_sha256": "A" * 64}),
    "sha-short": ("hour", {"bars_sha256": "a" * 63}),
    "not-dict": ("day", None),
}


@pytest.mark.parametrize("case", sorted(REGISTER_FAILURES))
def test_t_pl_condition_3_each_field_refuses(world, case):
    daily, hourly, _, _ = world
    iv, change = REGISTER_FAILURES[case]
    m = manifests(daily, hourly)
    m[iv] = None if change is None else {**m[iv], **change}
    with pytest.raises(PermitError):
        register_exports(export_permit(), m)


# --- T-PR: prepare record -------------------------------------------------------------------------------


def test_t_pr_record_is_deterministic_and_labelled(world):
    daily, hourly, record, _ = world
    assert record_for(daily, hourly) == record
    rec = json.loads(record)
    assert rec["study_id"] == "EXPLORE-1M-01" and rec["bars_hash_origin"] == "COMPUTED_DURING_PREPARE"
    assert rec["code_state"]["source"] == "RUN_SCRIPT_SUPPLIED" and rec["code_state"]["value"]["commit"] == COMMIT
    for iv in ("day", "hour"):
        assert rec["exports"][iv]["dir_name"]["source"] == "RUN_SCRIPT_SUPPLIED"
        assert rec["exports"][iv]["bars_file_sha256"]["source"] == "RUN_SCRIPT_SUPPLIED"
    assert rec["bars_sha256"] == {"day": daily.provenance.bars_sha256, "hour": hourly.provenance.bars_sha256}
    assert (rec["d0"], rec["first_signal_day"], rec["last_signal_day"]) == (
        "2023-11-25T00:00:00Z", "2024-03-24T00:00:00Z", "2024-03-29T00:00:00Z")
    assert rec["grid_sha256"] == EXPECTED_GRID_SHA256 and rec["pull_stage"]["passed"] is True
    assert rec["labels"] == list(FIXED_LABELS) and not any("SYNTHETIC" in label for label in rec["labels"])
    assert record == canonical_json(rec) and not record.endswith(b"\n")


def test_t_pr_refuses_other_permits_and_unregistered_series(world):
    daily, hourly, _, permit = world
    checks = pull_checks()
    tail = (checks, pull_stage(checks), exports())
    for not_load in (export_permit(), permit, None):
        with pytest.raises(PermitError):
            prepare_record(not_load, *tail, daily, hourly, code_state())
    other_daily, other_hourly = real_pair(bump=D(1000))
    with pytest.raises(PermitError):
        prepare_record(load_permit(daily, hourly), *tail, other_daily, other_hourly, code_state())
    synthetic_daily, synthetic_hourly = real_pair(kind="synthetic")
    with pytest.raises(InputError):
        prepare_record(load_permit(daily, hourly), *tail, synthetic_daily, synthetic_hourly, code_state())
    with pytest.raises(PermitError):
        prepare_record(load_permit(daily, hourly), checks_with("day", pull_id="other"), pull_stage(checks), exports(),
                       daily, hourly, code_state())
    with pytest.raises(PermitError):
        prepare_record(load_permit(daily, hourly), checks, {"passed": True}, exports(), daily, hourly, code_state())


# --- T-PC: ComputePermit --------------------------------------------------------------------------------


def passing_record(record: bytes) -> bytes:
    """The short series cannot reach a quality PASS; issuance only reads these record fields."""

    def edit(rec):
        rec["quality_summary"]["required_all_pass"] = True
        rec["bar_quality"]["evaluation_period"]["status"] = "PASS"

    return edited(record, edit)


def pc_args(record: bytes, bars: dict) -> dict:
    return dict(approved_record_sha256=sha(record), approved_pulls=PULLS, approved_bars=dict(bars),
                approved_grid_sha256=EXPECTED_GRID_SHA256, commit=COMMIT, record=record, code_state=code_state())


def with_record(new: bytes) -> dict:
    return dict(record=new, approved_record_sha256=sha(new))


def test_t_pc_issue_binds_and_scopes(world):
    daily, hourly, record, _ = world
    good = passing_record(record)
    permit = issue_compute_permit(**pc_args(good, json.loads(record)["bars_sha256"]))
    assert type(permit) is ComputePermit
    assert (permit.record_sha256, permit.grid_sha256, permit.d0) == (sha(good), EXPECTED_GRID_SHA256,
                                                                     "2023-11-25T00:00:00Z")
    assert permit.admits(daily, hourly) is True
    assert permit.admits(hourly, daily) is False
    assert permit.admits(*real_pair(bump=D(1000))) is False
    m = manifests(daily, hourly)
    assert permit.admits_bars_dir(m["day"]) is True and permit.admits_bars_dir(m["hour"]) is True
    assert permit.admits_bars_dir({**m["day"], "bars_sha256": "d" * 64}) is False
    assert permit.allows_pull(good_doc(), PULLS["day"][1], OUT_ROOT / "prepare" / "bars") is False


def pc_case(case: str, good: bytes, bars: dict, monkeypatch) -> dict:
    if case == "1-sha":
        return dict(approved_record_sha256="d" * 64)
    if case == "1-not-bytes":
        return dict(record=good.decode("ascii"))
    if case == "2-duplicate-key":
        return with_record(b'{"study_id":"EXPLORE-1M-01","study_id":"EXPLORE-1M-01"}')
    if case == "2-nan":
        return with_record(b'{"study_id":NaN}')
    if case == "2-float":
        return with_record(b'{"study_id":1.5}')
    if case == "2-study":
        return with_record(edited(good, lambda r: r.update(study_id="OTHER")))
    if case == "2-grid-in-record":
        return with_record(edited(good, lambda r: r.update(grid_sha256="e" * 64)))
    if case == "2-grid-approved":
        return dict(approved_grid_sha256="e" * 64)
    if case == "2-pulls":
        return with_record(edited(good, lambda r: r["pulls"]["day"].update(pull_id="other")))
    if case == "2-bars":
        return dict(approved_bars={**bars, "hour": "d" * 64})
    if case == "3-required":
        return with_record(edited(good, lambda r: r["quality_summary"].update(required_all_pass=False)))
    if case == "3-period":
        return with_record(edited(good, lambda r: r["bar_quality"]["evaluation_period"].update(status="SAMPLE_NOT_MET")))
    if case == "3-stage":
        return with_record(edited(good, lambda r: r["pull_stage"].update(passed=False)))
    if case == "4-grid-tampered":
        monkeypatch.setattr(explore_1m, "GRID", replace(GRID, overlays=GRID.overlays[:-1]))
        return {}
    if case == "5-dirty":
        return dict(code_state=code_state(entries=[("??", "src/moneylab/new.py")]))
    if case == "5-commit":
        return dict(commit="f" * 40)
    if case == "6-f-inconsistent":
        return with_record(edited(good, lambda r: r.update(first_signal_day="2024-03-25T00:00:00Z")))
    raise AssertionError(case)


PC_CASES = ["1-sha", "1-not-bytes", "2-duplicate-key", "2-nan", "2-float", "2-study", "2-grid-in-record",
            "2-grid-approved", "2-pulls", "2-bars", "3-required", "3-period", "3-stage", "4-grid-tampered", "5-dirty",
            "5-commit", "6-f-inconsistent"]


@pytest.mark.parametrize("case", PC_CASES)
def test_t_pc_each_issue_condition_refuses(world, monkeypatch, case):
    _, _, record, _ = world
    good = passing_record(record)
    bars = json.loads(record)["bars_sha256"]
    args = pc_args(good, bars)
    args.update(pc_case(case, good, bars, monkeypatch))
    with pytest.raises(PermitError):
        issue_compute_permit(**args)


# --- T-P1, T-P1s: run_explore pre-checks ------------------------------------------------------------------

P1_CASES = ["1-export-permit", "1-load-permit", "1-none", "2-bytes-differ", "2-not-bytes", "3-record-field",
            "4-not-series", "4-swapped", "4-kind", "4-market", "4-verify", "4-bars-hash", "5-admits", "6-d0",
            "7-quality", "8-grid", "9-hourly-short", "9-cell-table"]


def p1_case(case: str, world, monkeypatch):
    daily, hourly, record, permit = world
    if case == "1-export-permit":
        return daily, hourly, export_permit(), record, PermitError
    if case == "1-load-permit":
        return daily, hourly, load_permit(daily, hourly), record, PermitError
    if case == "1-none":
        return daily, hourly, None, record, PermitError
    if case == "2-bytes-differ":
        return daily, hourly, permit, record + b" ", PermitError
    if case == "2-not-bytes":
        return daily, hourly, permit, record.decode("ascii"), PermitError
    if case == "3-record-field":
        changed = edited(record, lambda r: r.update(d0="2023-11-26T00:00:00Z"))
        return daily, hourly, replace(permit, record_sha256=sha(changed)), changed, PermitError
    if case == "4-not-series":
        return "daily", hourly, permit, record, InputError
    if case == "4-swapped":
        return hourly, daily, permit, record, InputError
    if case == "4-kind":
        return (*real_pair(kind="synthetic"), permit, record, InputError)
    if case == "4-market":
        return (*real_pair(market="KRW-ETH"), permit, record, InputError)
    if case == "4-verify":
        d, h = real_pair()
        rec = record_for(d, h)
        bar = d.bars[30]
        object.__setattr__(bar, "close", bar.close + 1)  # altered after build: verify() must catch it
        return d, h, direct_permit(rec), rec, InputError
    if case == "4-bars-hash":
        return (*real_pair(bump=D(1000)), permit, record, PermitError)
    if case == "5-admits":
        monkeypatch.setattr(ComputePermit, "admits", lambda self, d, h: False)
        return daily, hourly, permit, record, PermitError
    if case == "6-d0":
        changed = edited(record, lambda r: r.update(d0="2023-11-26T00:00:00Z", first_signal_day="2024-03-25T00:00:00Z"))
        return daily, hourly, direct_permit(changed), changed, PermitError
    if case == "7-quality":
        changed = edited(record, lambda r: r["bar_quality"]["Q2"].update(missing=r["bar_quality"]["Q2"]["missing"] + 1))
        return daily, hourly, direct_permit(changed), changed, PermitError
    if case == "8-grid":
        monkeypatch.setattr(explore_1m, "GRID", replace(GRID, overlays=GRID.overlays[:-1]))
        return daily, hourly, permit, record, PermitError
    if case == "9-hourly-short":
        d, h = real_pair(hour_end=datetime(2024, 3, 31, tzinfo=UTC))
        rec = record_for(d, h)
        return d, h, direct_permit(rec), rec, InputError
    if case == "9-cell-table":
        table = (("A0", ENGINE_A, 15, "inclusive", 5, None),) + explore_1m._CELL_TABLE[1:]
        monkeypatch.setattr(explore_1m, "_CELL_TABLE", table)
        return daily, hourly, permit, record, InputError
    raise AssertionError(case)


@pytest.mark.parametrize("case", P1_CASES)
def test_t_p1_each_precheck_failure_runs_nothing(world, monkeypatch, case):
    daily, hourly, permit, record, error = p1_case(case, world, monkeypatch)
    counts = monitor(monkeypatch)
    with pytest.raises(error):
        run_explore(daily, hourly, permit, record)
    assert counts == dict.fromkeys(WATCHED, 0)


def test_t_p1_monitors_see_a_full_run(world, monkeypatch):
    daily, hourly, record, permit = world
    counts = monitor(monkeypatch)
    run_explore(daily, hourly, permit, record)
    # A0 once, B0-B5, eight overlays, BH-B once, MDD of 7 cells + 8 overlays (all C_OK here)
    assert counts == {"simulate": 1, "_run": 6, "plan_buy": 1, "plan_sell": 1, "opex_overlay": 8,
                      "drawdown_record": 15}


def test_t_p1s_structure_is_checked_before_bar_quality(world, monkeypatch):
    daily, hourly, record, permit = world
    counts = monitor(monkeypatch, ("bar_quality",))
    for d, h in (("not a series", hourly), (daily, object()), (hourly, daily), (daily, daily)):
        with pytest.raises(InputError):
            run_explore(d, h, permit, record)
    assert counts["bar_quality"] == 0


# --- T-PS, T-P2, T-P3 -------------------------------------------------------------------------------------


def test_t_ps_simulate_refuses_state_1_and_2_permits_in_its_input_check(world, monkeypatch):
    daily, hourly, _, permit = world
    calls = {"evaluation_boundary": 0, "Ledger": 0}
    original_boundary = portfolio.evaluation_boundary

    def boundary(config):
        calls["evaluation_boundary"] += 1
        return original_boundary(config)

    def ledger(*args, **kwargs):
        calls["Ledger"] += 1
        return Ledger(*args, **kwargs)

    monkeypatch.setattr(portfolio, "evaluation_boundary", boundary)
    monkeypatch.setattr(portfolio, "Ledger", ledger)
    for state in (export_permit(), load_permit(daily, hourly)):
        with pytest.raises(DataIntegrityError):
            portfolio.simulate(daily, hourly, real_config(), real_permit=state)
    assert calls == {"evaluation_boundary": 0, "Ledger": 0}
    result = portfolio.simulate(daily, hourly, real_config(), real_permit=permit)  # control: the monitors are live
    assert result.ledger is not None and calls == {"evaluation_boundary": 1, "Ledger": 1}


def test_t_p2_evaluate_paths_refuse_wrong_admission(world, monkeypatch):
    daily, hourly, _, permit = world
    counts = monitor(monkeypatch)
    bars = (("day", daily.provenance.bars_sha256), ("hour", hourly.provenance.bars_sha256))
    with pytest.raises(InputError):  # real input on the synthetic path (no admission)
        explore_1m._evaluate(daily, hourly, GRID)
    same_daily, same_hourly = real_pair()  # equal content, other objects
    for admitted in (explore_1m._Admitted(same_daily, same_hourly, bars, EXPECTED_GRID_SHA256, permit),
                     explore_1m._Admitted(daily, hourly, (("day", "d" * 64), bars[1]), EXPECTED_GRID_SHA256, permit),
                     explore_1m._Admitted(daily, hourly, bars, "e" * 64, permit),
                     {"daily": daily, "hourly": hourly}):
        with pytest.raises(PermitError):
            explore_1m._evaluate(daily, hourly, GRID, admitted)
    good = explore_1m._Admitted(daily, hourly, bars, EXPECTED_GRID_SHA256, permit)
    for cells in (replace(GRID, overlays=()), grid([a_cell()]), list(GRID.cells)):
        with pytest.raises(PermitError):
            explore_1m._evaluate(daily, hourly, cells, good)
    for kind in ("real", "fixture"):
        d, h = two_price_market(30000000, 50000000, kind=kind)
        with pytest.raises(InputError):
            explore_1m._evaluate(d, h, grid([a_cell(), b_cell()]))
    assert counts == dict.fromkeys(WATCHED, 0)


def test_t_p3_synthetic_only_entry_points_still_refuse_real(world):
    daily, hourly, _, _ = world
    with pytest.raises(InputError):
        constrained_run.simulate_constrained(daily, hourly, real_config(), rules())
    with pytest.raises(InputError):
        constrained_run.compare(daily, hourly, real_config(), rules(), D(0))


# --- T-G: fixed grid ------------------------------------------------------------------------------------

GRID_LITERALS = [  # name, engine, fee bp, basis, kappa bp, qty_step, comparable_to_A0
    ("A0", "portfolio.simulate", 25, "inclusive", 5, None, False),
    ("B0", "constrained_run._run", 25, "inclusive", 5, "0.00000001", True),
    ("B1", "constrained_run._run", 5, "inclusive", 5, "0.00000001", False),
    ("B2", "constrained_run._run", 25, "on_top", 5, "0.00000001", False),
    ("B3", "constrained_run._run", 25, "inclusive", 10, "0.00000001", False),
    ("B4", "constrained_run._run", 25, "inclusive", 20, "0.00000001", False),
    ("B5", "constrained_run._run", 25, "inclusive", 5, "0.0001", False),
]
OVERLAY_LITERALS = [("C0", "B0", 5000), ("C1", "B1", 5000), ("C2", "B2", 5000), ("C3", "B3", 5000),
                    ("C4", "B4", 5000), ("C5", "B5", 5000), ("C0_M0", "B0", 0), ("C0_M10000", "B0", 10000)]


def test_t_g_grid_equals_independent_literals():
    assert impact_bps_for_capital(D(1000000)) == (D(1), True)
    assert (GRID.rule, GRID.scenario, GRID.fill_substitution, GRID.initial_cash, GRID.first_day, GRID.last_day,
            GRID.impact_model) == ("M20", "E0", "prereg_6_3", D(1000000), None, None, "ASSUMED_CAPITAL_SCALED_1BP")
    assert len(GRID.cells) == len(GRID_LITERALS)
    for cell, (name, engine, fee, basis, kappa, step, comparable) in zip(GRID.cells, GRID_LITERALS):
        c = cell.costs
        assert (cell.name, cell.engine, cell.comparable_to_A0) == (name, engine, comparable)
        assert (c.buy_fee_bps, c.sell_fee_bps, c.slippage_bps, c.impact_bps, c.fee_basis) == (
            D(fee), D(fee), D(kappa), D(1), basis)
        if step is None:
            assert cell.rules is None
            continue
        r = cell.rules
        assert (r.min_order_krw.value, r.min_order_krw.status, r.min_order_krw.source) == (D(5000), "DOC_PUBLIC", DOC_SRC)
        assert (r.qty_step.value, r.qty_step.status) == (D(step), "UNCONFIRMED")
        assert (r.price_tick.value, r.price_tick.status) == (D(1000), "DOC_PUBLIC")
    assert [(o.name, o.cell, o.opex_krw_per_month) for o in GRID.overlays] == [
        (n, c, D(m)) for n, c, m in OVERLAY_LITERALS]
    assert grid_sha256() == EXPECTED_GRID_SHA256
    assert len(EXPECTED_GRID_SHA256) == 64 and set(EXPECTED_GRID_SHA256) <= set("0123456789abcdef")
    explore_1m._check_fixed(GRID)


def _appendix_cell(name: str, engine: str, fee: str, basis: str, kappa: str, step, comparable: bool) -> dict:
    return {"name": name, "engine": engine, "fee_bps": fee, "fee_basis": basis, "slippage_bps": kappa,
            "impact_bps": "1", "qty_step": step, "comparable_to_A0": comparable}


# The test's own copy of ERRATA-001 appendix A (all values strings, array order as in the appendix).
APPENDIX_A = {
    "schema": "moneylab.explore_1m.grid/1",
    "rule": "M20",
    "scenario": "E0",
    "fill_substitution": "prereg_6_3",
    "initial_cash": "1000000",
    "impact_model": "ASSUMED_CAPITAL_SCALED_1BP",
    "order_rules": {
        "min_order_krw": {"value": "5000", "status": "DOC_PUBLIC",
                          "source": "https://docs.upbit.com/kr/docs/krw-market-info updatedAt 2026-05-04"},
        "qty_step": {"status": "UNCONFIRMED"},
        "price_tick": {"value": "1000", "status": "DOC_PUBLIC"},
    },
    "cells": [
        _appendix_cell("A0", "portfolio.simulate", "25", "inclusive", "5", None, False),
        _appendix_cell("B0", "constrained_run._run", "25", "inclusive", "5", "0.00000001", True),
        _appendix_cell("B1", "constrained_run._run", "5", "inclusive", "5", "0.00000001", False),
        _appendix_cell("B2", "constrained_run._run", "25", "on_top", "5", "0.00000001", False),
        _appendix_cell("B3", "constrained_run._run", "25", "inclusive", "10", "0.00000001", False),
        _appendix_cell("B4", "constrained_run._run", "25", "inclusive", "20", "0.00000001", False),
        _appendix_cell("B5", "constrained_run._run", "25", "inclusive", "5", "0.0001", False),
    ],
    "overlays": [
        {"name": "C0", "cell": "B0", "opex_krw_per_month": "5000"},
        {"name": "C1", "cell": "B1", "opex_krw_per_month": "5000"},
        {"name": "C2", "cell": "B2", "opex_krw_per_month": "5000"},
        {"name": "C3", "cell": "B3", "opex_krw_per_month": "5000"},
        {"name": "C4", "cell": "B4", "opex_krw_per_month": "5000"},
        {"name": "C5", "cell": "B5", "opex_krw_per_month": "5000"},
        {"name": "C0_M0", "cell": "B0", "opex_krw_per_month": "0"},
        {"name": "C0_M10000", "cell": "B0", "opex_krw_per_month": "10000"},
    ],
}
AUX_G_HASH = "f04d1f30ed32397e7e5d0230da678db95d92033f72324a325424a63727ee4874"  # AUX-G output, IMPLEMENTATION round 2
AUX_G_BYTES = 2044


def test_t_g_appendix_a_and_literal_hash():
    assert EXPECTED_GRID_SHA256 == AUX_G_HASH
    appendix = json.dumps(APPENDIX_A, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    assert len(appendix) == AUX_G_BYTES and hashlib.sha256(appendix).hexdigest() == EXPECTED_GRID_SHA256
    grid_bytes = canonical_json(explore_1m._grid_dict(GRID))
    assert json.loads(grid_bytes) == APPENDIX_A and grid_bytes == appendix
    assert grid_sha256() == EXPECTED_GRID_SHA256
    module_text = Path(explore_1m.__file__).read_text(encoding="utf-8")
    assert f'EXPECTED_GRID_SHA256 = "{AUX_G_HASH}"' in module_text and "_GRID_LITERAL" not in module_text


def test_t_g_tampering_is_detected(monkeypatch):
    tampered = replace(GRID, cells=(replace(GRID.cells[0], costs=CostModel.scenario(15, 5, 1)),) + GRID.cells[1:])
    monkeypatch.setattr(explore_1m, "GRID", tampered)
    assert grid_sha256() != EXPECTED_GRID_SHA256
    with pytest.raises(InputError):
        explore_1m._check_fixed(tampered)
    for other in (replace(GRID, overlays=GRID.overlays[:-1]), replace(GRID, fill_substitution="none"),
                  replace(GRID, first_day=day(20))):
        with pytest.raises(InputError):
            explore_1m._check_fixed(other)


# --- T-H, T-E: hand values and unconstrained equality (synthetic path) -------------------------------------


def test_t_h_zero_cost_hand_values():
    daily, hourly = two_price_market(30000000, 50000000)
    res = explore_1m._evaluate(daily, hourly, grid([a_cell(), b_cell()]))
    b, a = res["cells"]["B0"], res["cells"]["A0"]
    # buy: 1,000,000 / 30,000,000 = 0.0333... -> Q 0.03333333, spend 999,999.9, residual cash 0.1
    # sell: 0.03333333 * 50,000,000 = 1,666,666.5 -> final cash 1,666,666.6
    assert b["cost_totals"]["buy_residual_cash_total"] == D("0.1")
    assert b["final_cash"] == D("1666666.6") and b["final_quantity"] == 0 and b["final_equity"] == D("1666666.6")
    assert b["cost_totals"]["fee_total"] == 0 and b["counts"]["orders"] == 2 and b["counts"]["refused"] == {}
    with localcontext(P50):
        assert a["final_cash"] == D(1000000) / D(30000000) * D(50000000)
    assert a["final_cash"] > b["final_cash"]
    assert res["path"] == "synthetic" and "SYNTHETIC" in res["labels"]


def test_t_h_cost_hand_values():
    costs = CostModel.scenario(25, 5, 1)
    daily, hourly = two_price_market(40000000, 50000000)
    b = explore_1m._evaluate(daily, hourly, grid([a_cell(costs), b_cell(costs)]))["cells"]["B0"]
    with localcontext(P50):
        q = D("0.02492253")  # floor(1,000,000 * 0.9975 * 0.9994 / 40,000,000 = 0.0249225375, 1e-8)
        e_buy = D(40000000) / (1 - D("0.0005") - D("0.0001"))
        n_buy = q * e_buy
        spend = n_buy / (1 - D("0.0025"))
        fee_buy = spend * D("0.0025")
        n_sell = q * (D(50000000) * (1 - D("0.0005") - D("0.0001")))
        fee_sell = n_sell * D("0.0025")
        residual = D(1000000) - spend
        final_cash = residual + (n_sell - fee_sell)
        kappa = n_buy * D("0.0005") + q * D(50000000) * D("0.0005")
        iota = n_buy * D("0.0001") + q * D(50000000) * D("0.0001")
        fees = fee_buy + fee_sell
    assert b["cost_totals"]["buy_residual_cash_total"] == residual
    assert b["final_cash"] == final_cash
    assert b["cost_totals"]["fee_total"] == fees
    assert b["cost_totals"]["slippage_kappa_total"] == kappa
    assert b["cost_totals"]["impact_iota_total"] == iota


def test_t_e_unconstrained_b_equals_a_row_by_row():
    day_bars, hour_bars = random_market(60, 7)
    daily, hourly = series(day_bars), series(hour_bars)
    costs = CostModel.scenario(5, 5, 1)
    g = grid([a_cell(costs), b_cell(costs, OrderRules.synthetic_unconstrained())], first=25, last=55)
    res = explore_1m._evaluate(daily, hourly, g)
    a, b = res["cells"]["A0"], res["cells"]["B0"]
    assert a["counts"]["trades"] > 0
    assert a["ledger_sha256"] == b["ledger_sha256"]  # trades, unfilled, cancelled and daily rows
    for key in ("final_equity", "final_cash", "cumulative_net_return", "annualised_net_return", "max_drawdown"):
        assert a[key] == b[key]
    for key in ("fee_total", "slippage_kappa_total", "impact_iota_total"):
        assert a["cost_totals"][key] == b["cost_totals"][key]
    assert b["labels"] == ["SYNTHETIC_UNCONSTRAINED"]


# --- T-L: conservation checks -----------------------------------------------------------------------------


def b_run(costs: CostModel, rule_set: OrderRules):
    daily, hourly = two_price_market(40000000, 50000000)
    config = RunConfig("M20", day(20), day(21), D(1000000), costs, fill_substitution="prereg_6_3")
    return constrained_run.simulate_constrained(daily, hourly, config, rule_set)


def test_t_l_checks_pass_on_engine_ledgers():
    k0 = D(1000000)
    for basis in ("inclusive", "on_top"):
        costs = CostModel.scenario(25, 5, 1, basis)
        b = b_run(costs, rules())
        assert len(explore_1m._conserve_ab("B", b.ledger, costs, False, k0)) == 2
        explore_1m._c6_overlay("C", b.ledger.daily, constrained_run.opex_overlay(b, D(5000)))
        unconstrained = b_run(costs, OrderRules.synthetic_unconstrained())
        explore_1m._conserve_ab("B-unconstrained", unconstrained.ledger, costs, True, k0)
        daily, hourly = two_price_market(40000000, 50000000)
        a = portfolio.simulate(daily, hourly, RunConfig("M20", day(20), day(21), k0, costs,
                                                        fill_substitution="prereg_6_3"))
        explore_1m._conserve_ab("A", a.ledger, costs, True, k0)


def test_t_l_each_check_detects_a_violation():
    k0 = D(1000000)
    costs = CostModel.scenario(25, 5, 1)
    b = b_run(costs, rules())
    t0, t1 = b.ledger.trades
    rows = list(b.ledger.daily)
    flows = explore_1m._c2_trade_recompute("B", b.ledger.trades, costs, False)
    overlay = constrained_run.opex_overlay(b, D(5000))
    with localcontext(P50):
        bad_ledger = Ledger(k0, trades=[replace(t0, cash_after=t0.cash_after + 1), t1], daily=rows)
        bad_fee = [replace(t0, fee=t0.fee + D("1e-40")), t1]
        bad_continuity = [t0, replace(t1, cash_before=t1.cash_before + D("1e-40"))]
        bad_rows = [replace(rows[0], equity=rows[0].equity + D("1e-40"))] + rows[1:]
        near_flows = [(flows[0][0] + D("1e-40"), flows[0][1])] + flows[1:]
        far_flows = [(flows[0][0] + D("1e-20"), flows[0][1])] + flows[1:]
        points = list(overlay.points)
        points[1] = replace(points[1], equity_c=points[1].equity_c + D("1e-40"))
    with pytest.raises(ExploreComputationError, match="check 1"):
        explore_1m._c1_ledger_verify("B", bad_ledger)
    with pytest.raises(ExploreComputationError, match="check 2"):
        explore_1m._c2_trade_recompute("B", bad_fee, costs, False)
    with pytest.raises(ExploreComputationError, match="check 2"):
        explore_1m._c2_trade_recompute("B", b.ledger.trades, costs, True)  # a planned buy is not an all-cash buy
    with pytest.raises(ExploreComputationError, match="check 3"):
        explore_1m._c3_continuity("B", bad_continuity, k0)
    with pytest.raises(ExploreComputationError, match="check 4"):
        explore_1m._c4_row_equity("B", bad_rows)
    explore_1m._c5_cash_flow("B", rows, flows, k0)
    explore_1m._c5_cash_flow("B", rows, near_flows, k0)  # within 1e-30 relative: a tolerance, not exactness
    with pytest.raises(ExploreComputationError, match="check 5"):
        explore_1m._c5_cash_flow("B", rows, far_flows, k0)
    with pytest.raises(ExploreComputationError, match="check 6"):
        explore_1m._c6_overlay("C", rows, replace(overlay, points=points))
    with pytest.raises(ExploreComputationError, match="check 6"):
        explore_1m._c6_overlay("C", rows[:-1], overlay)


def test_t_l_annualised_tolerance_check_7():
    seconds = 86400 * 100
    with localcontext(P50):
        actual = explore_1m._annualised("X", D("1.5"), seconds)
        near, far = actual + D("1e-45"), actual + D("1e-35")
    explore_1m._c7_annualised("X", near, D("1.5"), seconds)
    with pytest.raises(ExploreComputationError, match="check 7"):
        explore_1m._c7_annualised("X", far, D("1.5"), seconds)
    explore_1m._c7_annualised("X", D(0), D(1), 86400 * 3)  # near zero
    with pytest.raises(ExploreComputationError, match="check 7"):
        explore_1m._c7_annualised("X", D("1e-39"), D(1), 86400 * 3)


# --- T-D, T-O, T-R, T-B ----------------------------------------------------------------------------------


def test_t_d_min_order_refusal_dust_and_labels():
    daily, hourly = two_price_market(4000000, 2400000)
    res = explore_1m._evaluate(daily, hourly, grid([a_cell(), b_cell()], cash=6000))
    b = res["cells"]["B0"]
    # buy 6,000 KRW at 4,000,000 -> 0.0015; the sell at 2,400,000 is 3,600 KRW < 5,000: refused, dust
    assert b["counts"]["refused"] == {"below_min_order": 1} and b["counts"]["orders"] == 1
    assert b["dust"] == {"quantity": D("0.0015"), "value": D(3600),
                         "events": {"dust_from_min_order_refusal": 1, "dust_at_end": 1}}
    assert b["labels"] == ["RULES_SYNTHETIC", "ROUND_TRIPS_NOT_PAIRED_DUST", "MODEL_VALUE_NOT_REALIZABLE"]
    assert b["final_equity"] == D(3600) and b["final_cash"] == 0
    assert {"ROUND_TRIPS_NOT_PAIRED_DUST", "MODEL_VALUE_NOT_REALIZABLE"} <= set(res["labels"])
    assert res["cells"]["A0"]["labels"] == [] and res["cells"]["A0"]["final_cash"] == D(3600)


def test_t_o_overlays():
    daily, hourly = two_price_market(30000000, 50000000)
    overlays = [Overlay("C0_M0", "B0", D(0)), Overlay("C0", "B0", D(5000)), Overlay("C0_M10000", "B0", D(10000)),
                Overlay("C0_M365", "B0", D(365)), Overlay("C0_NEG", "B0", D(10) ** 12)]
    with_overlays = explore_1m._evaluate(daily, hourly, grid([b_cell()], overlays))
    without = explore_1m._evaluate(daily, hourly, grid([b_cell()]))
    assert canonical_json(with_overlays["cells"]) == canonical_json(without["cells"])  # B unchanged by C
    b, ov = with_overlays["cells"]["B0"], with_overlays["overlays"]
    zero = ov["C0_M0"]
    assert zero["status"] == "OK" and zero["opex_total"] == 0 and zero["final_equity_c"] == b["final_equity"]
    for key in ("cumulative_net_return", "annualised_net_return", "max_drawdown", "mdd_first_reach_time"):
        assert zero[key] == b[key]
    with localcontext(P50):
        assert ov["C0_M10000"]["opex_total"] == 2 * ov["C0"]["opex_total"]
    assert ov["C0_M365"]["opex_days"] == 2 and ov["C0_M365"]["opex_total"] == 24  # 365 * 12 * 2 / 365
    neg = ov["C0_NEG"]
    assert neg["status"] == "C_NONPOSITIVE" and neg["first_nonpositive_time"] == at(22, 1)
    for key in ("final_equity_c", "cumulative_net_return", "annualised_net_return", "max_drawdown",
                "mdd_first_reach_time"):
        assert neg[key] == INVALID_AFTER_OPEX
    assert neg["opex_total"] > 0 and "mean_simple_return_c" not in neg


def rows_of(equities, step: timedelta = DAY):
    start = at(21, 1)
    return [DailyRow(start + i * step, D(1), "ref_close", 0, D(e), D(0), D(e), D(e)) for i, e in enumerate(equities)]


def test_t_r_invalid_cases():
    m = explore_1m._series_metrics("X", D(100), rows_of([100, 0]))
    assert m["final_equity"] == 0
    assert m["cumulative_net_return"] == invalid("nonpositive_final_equity") == m["annualised_net_return"]
    assert m["max_drawdown"] == invalid("nonpositive_equity") == m["mdd_first_reach_time"]
    single = explore_1m._series_metrics("X", D(100), rows_of([110]))
    assert single["annualised_net_return"] == invalid("nonpositive_duration")
    assert single["cumulative_net_return"] == D("0.1")
    dip = explore_1m._series_metrics("X", D(100), rows_of([100, -5, 120]))
    assert dip["max_drawdown"] == invalid("nonpositive_equity") and dip["cumulative_net_return"] == D("0.2")
    assert isinstance(dip["annualised_net_return"], Decimal)


def test_t_r_mdd_and_first_reach_time():
    m = explore_1m._series_metrics("X", D(100), rows_of([100, 120, 90, 130]))
    assert m["max_drawdown"] == D("0.25") and m["mdd_first_reach_time"] == at(23, 1)
    assert m["observed_mdd_vs_20pct"] == "REACHED_OR_EXCEEDED"
    assert m["mdd_labels"] == ["NOT_A_LOSS_LIMIT", "DAILY_OBSERVATION_ONLY"]
    shallow = explore_1m._series_metrics("X", D(100), rows_of([100, 110, 95]))
    assert shallow["mdd_first_reach_time"] is None and shallow["observed_mdd_vs_20pct"] == "NOT_REACHED"


def test_t_r_annualised_values():
    m = explore_1m._series_metrics("X", D(100), rows_of([100, 300], step=timedelta(days=365)))
    with localcontext(P50):
        assert abs(m["annualised_net_return"] - 2) <= D("1e-40")
    assert m["observed_annual_vs_100pct"] == "REACHED_OR_EXCEEDED"
    flat = explore_1m._series_metrics("X", D(100), rows_of([100, 100]))
    assert flat["annualised_net_return"] == 0 and flat["observed_annual_vs_100pct"] == "NOT_REACHED"


def bh_rows(p0: int, pn: int, source_n: str = "ref_close"):
    return (DailyRow(at(21, 1), D(p0), "ref_close", 0, D(0), D(0), D(0), D(0)),
            DailyRow(at(30, 1), D(pn), source_n, 0, D(0), D(0), D(0), D(0)))


def bh_monitors(monkeypatch):
    counts = monitor(monkeypatch, ("plan_buy", "plan_sell"))
    for name in ("buy", "sell"):
        original = getattr(CostModel, name)
        counts["CostModel." + name] = 0

        def wrapper(self, *args, _name=name, _original=original):
            counts["CostModel." + _name] += 1
            return _original(self, *args)

        monkeypatch.setattr(CostModel, name, wrapper)
    return counts


def test_t_b_costs_charged_once_per_leg(monkeypatch):
    costs = CostModel.scenario(25)
    first, last = bh_rows(40000000, 50000000)
    counts = bh_monitors(monkeypatch)
    out = explore_1m._buy_and_hold(first, last, costs, rules(), D(1000000))
    # BH-A: one CostModel.buy and one CostModel.sell; BH-B: one plan_buy, one plan_sell (whose leg is CostModel.sell)
    assert counts == {"plan_buy": 1, "plan_sell": 1, "CostModel.buy": 1, "CostModel.sell": 2}
    with localcontext(P50):
        fee_buy = D(1000000) * D("0.0025")
        q_a = (D(1000000) - fee_buy) / D(40000000)
        notional = q_a * D(50000000)
        fee_sell = notional * D("0.0025")
        bh_a = notional - fee_sell
        fees_a = fee_buy + fee_sell
        q_b = D("0.0249375")  # 1,000,000 * 0.9975 / 40,000,000, already a multiple of 1e-8
        spend = q_b * D(40000000) / D("0.9975")
        n_b = q_b * D(50000000)
        bh_b = (D(1000000) - spend) + (n_b - n_b * D("0.0025"))
    assert out["BH-A"]["final_value"] == bh_a and out["BH-A"]["fee_total"] == fees_a
    assert out["BH-B"]["final_value"] == bh_b and out["BH-B"]["dust_quantity"] == 0 and out["BH-B"]["labels"] == []


def test_t_b_refusal_and_dust():
    first, last = bh_rows(4000000, 2400000)
    out = explore_1m._buy_and_hold(first, last, ZERO, rules(), D(6000))
    b = out["BH-B"]
    assert b["sell_refused"] == "below_min_order" and b["dust_quantity"] == D("0.0015") and b["dust_value"] == D(3600)
    assert b["labels"] == ["MODEL_VALUE_NOT_REALIZABLE"] and b["final_value"] == D(3600)
    assert out["BH-A"]["final_value"] == D(3600)
    refused_buy = explore_1m._buy_and_hold(first, last, ZERO, rules(), D(4000))["BH-B"]
    assert refused_buy["buy_refused"] == "below_min_order" and refused_buy["final_value"] == D(4000)


def test_t_b_not_comparable_without_reference_closes(monkeypatch):
    counts = bh_monitors(monkeypatch)
    for first, last in (bh_rows(40000000, 50000000, "last_close"),
                        (replace(bh_rows(1, 1)[0], price_source="carried"), bh_rows(1, 1)[1])):
        out = explore_1m._buy_and_hold(first, last, ZERO, rules(), D(1000000))
        assert out["BH-A"]["status"] == out["BH-B"]["status"] == "NOT_COMPARABLE"
    assert all(v == 0 for v in counts.values())


# --- T-X, T-J, T-P: real-path result ------------------------------------------------------------------------


def test_t_x_real_result_labels_and_comparability(world, real_result):
    _, _, _, permit = world
    res = json.loads(real_result)
    assert res["path"] == "real" and res["record_sha256"] == permit.record_sha256
    assert res["labels"] == list(FIXED_LABELS) + ["RULES_UNCONFIRMED"]
    assert not any("SYNTHETIC" in label for label in res["labels"])
    assert "MARKET_CAPACITY_NOT_VERIFIED" in res["labels"] and res["impact_model"] == "ASSUMED_CAPITAL_SCALED_1BP"
    assert {n: c["comparable_to_A0"] for n, c in res["cells"].items()} == {
        "A0": False, "B0": True, "B1": False, "B2": False, "B3": False, "B4": False, "B5": False}
    assert b"CAPACITY_UNVERIFIED" not in real_result and b"verified_range" not in real_result
    assert set(res["overlays"]) == {"C0", "C1", "C2", "C3", "C4", "C5", "C0_M0", "C0_M10000"}
    assert res["cells"]["B0"]["counts"]["trades"] > 0 and res["buy_and_hold"]["BH-A"]["status"] == "COMPUTED"
    assert "B1-B5 differ from A0" in res["comparison_note"]
    assert res["grid_sha256"] == EXPECTED_GRID_SHA256


def test_t_j_result_bytes_and_hash(world, real_result):
    daily, hourly, record, permit = world
    assert not real_result.endswith(b"\n")
    real_result.decode("ascii")
    obj = json.loads(real_result)
    assert json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8") == real_result
    assert b"NaN" not in real_result and b"Infinity" not in real_result
    assert sha(run_explore(daily, hourly, permit, record)) == sha(real_result)


def test_t_j_canonical_json_rules():
    value = {"b": D("1E+3"), "a": datetime(2024, 1, 2, 3, tzinfo=UTC), "c": [D("-0.50"), None, True, 7]}
    assert canonical_json(value) == b'{"a":"2024-01-02T03:00:00Z","b":"1000","c":["-0.50",null,true,7]}'
    for bad in (1.5, D("NaN"), D("Infinity"), datetime(2024, 1, 1), {1: "x"}, object()):
        with pytest.raises((TypeError, ValueError)):
            canonical_json({"x": bad})


def test_t_p_caller_precision_does_not_change_bytes(world, real_result):
    costs = CostModel.scenario(25, 5, 1)
    daily, hourly = two_price_market(40000000, 50000000)
    g = grid([a_cell(costs), b_cell(costs)], [Overlay("C0", "B0", D(5000))])
    base = canonical_json(explore_1m._evaluate(daily, hourly, g))
    real_daily, real_hourly, record, permit = world
    with localcontext(Context(prec=12)):
        assert canonical_json(explore_1m._evaluate(daily, hourly, g)) == base
        assert run_explore(real_daily, real_hourly, permit, record) == real_result


# --- T-INT: issuance to result bytes (ERRATA-001 4) -------------------------------------------------------

INT_D0 = datetime(2018, 11, 1, tzinfo=UTC)  # g_start 2019-03-03 -> 1856 evaluation days >= min_eval_days 1825
INT_END = datetime(2024, 4, 1, tzinfo=UTC)  # LOCKED_SPEC.requested_end (exclusive)


def int_price(i: int) -> Decimal:
    return D(50000000) + D(1000000) * ((i * 7) % 11 - 5)


@pytest.fixture(scope="module")
def int_world():
    """In-memory SYNTHETIC bars labelled provenance kind "real" only as a test double for the permit path; no file,
    provider or data/ access. Complete daily and hourly coverage of [d0, requested_end) with flat bars, so the
    unchanged LOCKED_SPEC quality rules (Q2, Q3, Q4, Q7, evaluation period) pass on their own."""
    n = (INT_END - INT_D0) // DAY
    days = [flat_bar("day", INT_D0 + i * DAY, int_price(i)) for i in range(n)]
    hours = [flat_bar("hour", INT_D0 + i * DAY + h * HOUR, int_price(i)) for i in range(n) for h in range(24)]
    return series(days, "real", "in-memory test double"), series(hours, "real", "in-memory test double")


def test_t_int_normal_issuance_to_result_bytes(int_world):
    # No monkeypatch, no permit constructor, no record edits: every permit comes from its issuing function and the
    # quality results come from the real bar_quality / quality_summary / pull_stage / verify calls.
    daily, hourly = int_world
    checks = pull_checks()
    export = issue_export_permit(PULLS, OUT_ROOT, COMMIT, checks, code_state())
    load = register_exports(export, manifests(daily, hourly))
    record = prepare_record(load, checks, pull_stage(checks), exports(), daily, hourly, code_state())
    rec = json.loads(record)
    assert rec["quality_summary"]["required_all_pass"] is True
    assert rec["bar_quality"]["evaluation_period"]["status"] == "PASS"
    assert rec["bar_quality"]["required"] == {"Q2": "PASS", "Q3": "PASS", "Q4": "PASS", "Q7": "PASS"}
    assert rec["d0"] == "2018-11-01T00:00:00Z" and rec["last_signal_day"] == "2024-03-29T00:00:00Z"
    # Test double of the user's approval step: the approved values are the outputs of the steps above.
    approved_bars = {iv: m["bars_sha256"] for iv, m in manifests(daily, hourly).items()}
    compute = issue_compute_permit(approved_record_sha256=sha(record), approved_pulls=PULLS, approved_bars=approved_bars,
                                   approved_grid_sha256=EXPECTED_GRID_SHA256, commit=COMMIT, record=record,
                                   code_state=code_state())
    assert type(compute) is ComputePermit and compute.admits(daily, hourly) is True
    first = run_explore(daily, hourly, compute, record)
    second = run_explore(daily, hourly, compute, record)
    assert first == second and not first.endswith(b"\n")
    res = json.loads(first)
    assert json.dumps(res, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8") == first
    assert res["path"] == "real" and res["record_sha256"] == sha(record)
    assert res["grid_sha256"] == EXPECTED_GRID_SHA256 and res["bars_sha256"] == approved_bars
    assert (res["d0"], res["first_signal_day"], res["last_signal_day"]) == (
        rec["d0"], rec["first_signal_day"], rec["last_signal_day"])
    assert res["labels"][:len(FIXED_LABELS)] == list(FIXED_LABELS)
    assert not any("SYNTHETIC" in label for label in res["labels"])
    assert set(res["cells"]) == {"A0", "B0", "B1", "B2", "B3", "B4", "B5"}
    assert set(res["overlays"]) == {"C0", "C1", "C2", "C3", "C4", "C5", "C0_M0", "C0_M10000"}
