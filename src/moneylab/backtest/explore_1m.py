"""EXPLORE-1M-01: fixed-grid exploration of M20 with 1,000,000 KRW under order constraints.

Labels of every real result: EXPLORATORY, NOT_CONFIRMATORY, COSTS_ASSUMED, FEE_UNCONFIRMED, NOT_LIVE_READY,
MARKET_CAPACITY_NOT_VERIFIED (plus the order-rule and dust labels when they apply). The evaluation period is
the sample M20 was selected on; nothing here is evidence of profitability, adoption or live readiness.

Permit states (procedural consistency checks against externally approved values; not authentication, not
a proof of the data's origin, not a security boundary):
  ExportPermit  issue_export_permit(...)   allows_pull only (bar export of the approved pulls)
  LoadPermit    register_exports(...)      admits_bars_dir only (loading the registered bar files)
  prepare_record(load_permit, ...)         canonical prepare record bytes (quality, identities, code state)
  ComputePermit issue_compute_permit(...)  admits / admits_bars_dir on the bound hashes
  run_explore(daily, hourly, permit, record_bytes)   the fixed GRID only, after pre-checks 1-9
Values handed over by the RUN script (code state, export directory names, bars file hashes) are recorded as
RUN_SCRIPT_SUPPLIED, never as independent observations of this module.

`_evaluate(daily, hourly, cells, admitted=None)` is the computation: the synthetic path (admitted None) takes
only provenance kind "synthetic" with explicit test settings; the real path needs the private `_Admitted`
that `run_explore` builds after its pre-checks, and the fixed GRID. `constrained_run._run` checks neither kind
nor permit, so the run_explore pre-checks are the only guard of its real input.

No file is read or written here and nothing touches a network; the RUN script does the I/O.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from decimal import Context, Decimal, localcontext
from typing import Any

from moneylab.backtest.code_state import code_state_problems
from moneylab.backtest.constrained_run import (
    C_NONPOSITIVE,
    DUST_AT_END,
    INVALID,
    MDD_LABELS,
    MODEL_VALUE_NOT_REALIZABLE,
    NONPOSITIVE_REASON,
    ROUND_TRIPS_NOT_PAIRED_DUST,
    ConstrainedResult,
    OpexOverlay,
    _run,
    drawdown_record,
    opex_overlay,
)
from moneylab.backtest.costs import PRECISION, CostModel, impact_bps_for_capital
from moneylab.backtest.data import BarSeries, DataIntegrityError, LookAheadError
from moneylab.backtest.econ_screen import LOCKED_SPEC, PASS, bar_quality, pull_stage, quality_summary
from moneylab.backtest.ledger import DailyRow, Ledger
from moneylab.backtest.order_rules import (
    DOC_PUBLIC,
    UNCONFIRMED,
    InputError,
    OrderRules,
    RuleValue,
    plan_buy,
    plan_sell,
    require_complete,
    rule_labels,
)
from moneylab.backtest.portfolio import EvaluationBoundary, RunConfig, evaluation_boundary, simulate
from moneylab.domain.bars import BarProvenance, utc_iso

STUDY_ID = "EXPLORE-1M-01"
RECORD_SCHEMA = "moneylab.explore_1m.prepare/1"
RESULT_SCHEMA = "moneylab.explore_1m.result/1"
BARS_SCHEMA = "moneylab.backtest.bars/1"
OUT_ROOT_NAME = "explore_1m_01"
INTERVALS = ("day", "hour")
RUN_SCRIPT_SUPPLIED = "RUN_SCRIPT_SUPPLIED"
BARS_HASH_ORIGIN = "COMPUTED_DURING_PREPARE"
IMPACT_MODEL = "ASSUMED_CAPITAL_SCALED_1BP"

FIXED_LABELS = ("EXPLORATORY", "NOT_CONFIRMATORY", "COSTS_ASSUMED", "FEE_UNCONFIRMED", "NOT_LIVE_READY",
                "MARKET_CAPACITY_NOT_VERIFIED")
SYNTHETIC_PATH_LABELS = ("SYNTHETIC", "NOT_EVIDENCE")  # synthetic path only, never on a real result

ENGINE_A = "portfolio.simulate"
ENGINE_B = "constrained_run._run"
K0 = Decimal(1000000)
MIN_ORDER_SOURCE = "https://docs.upbit.com/kr/docs/krw-market-info updatedAt 2026-05-04"
# WO 3.3 names no source string for qty_step or price_tick. These are implementation choices, not WO-specified
# sources, and are not part of the grid hash (ERRATA-001 3.2). price_tick uses the official reference document
# chosen by the implementation (RuleValue requires an https URL with updatedAt for DOC_PUBLIC); the value is not
# used in the calculation and does not claim the actual tick rule over the whole historical period (PRICE_TICK_NOTE).
QTY_STEP_SOURCE = "no source string given (UNCONFIRMED model assumption)"
PRICE_TICK_SOURCE = "https://docs.upbit.com/kr/docs/krw-market-info updatedAt 2026-05-04"
GRID_SCHEMA = "moneylab.explore_1m.grid/1"
# SHA-256 of the canonical JSON of ERRATA-001 appendix A, fixed from the AUX-G output (ERRATA-001 3.1, 3.3).
EXPECTED_GRID_SHA256 = "f04d1f30ed32397e7e5d0230da678db95d92033f72324a325424a63727ee4874"
MIN_ORDER_BASIS = "fee-excluded exchanged amount (UNCONFIRMED model assumption); no fee-included check"
PRICE_TICK_NOTE = "reference value only; not used in the calculation; not claimed as the historical tick rule"
MDD_REF = Decimal("0.20")
ANNUAL_REF = Decimal(1)
TOL_CASH_FLOW = Decimal("1e-30")
TOL_ANNUAL = Decimal("1e-40")
_BP = Decimal(10000)
_SECONDS_PER_DAY = 86400
_HEX = frozenset("0123456789abcdef")

INVALID_FINAL = "nonpositive_final_equity"
INVALID_DURATION = "nonpositive_duration"
INVALID_EQUITY = "nonpositive_equity"
REACHED = "REACHED_OR_EXCEEDED"
NOT_REACHED = "NOT_REACHED"
NOT_EVALUABLE = "NOT_EVALUABLE"

CHECK_SUMMARY_KEYS = ("pull_id", "pull_json_sha256", "interval", "provenance", "market", "requested_start",
                      "requested_end", "status", "verify_ok", "reached_earliest", "first_start",
                      "duplicates_conflicting", "duplicates_identical", "invalid", "excluded_out_of_range",
                      "at_or_after_requested_end")
CONSERVATION_CHECKS = ("1 Ledger.verify", "2 per-trade cash/quantity recompute (exact)",
                       "3 stored continuity (exact)", "4 row equity recompute (exact)",
                       "5 whole cash flow (tolerance 1e-30 relative)", "6 C recompute (exact)",
                       "7 annualised vs independent Decimal (tolerance 1e-40 relative)")


class PermitError(ValueError):
    """A permit cannot be issued, does not admit the input, or is not the permit this step needs."""


class ExploreComputationError(RuntimeError):
    """A calculation error (missing row 0, a conservation check): STOP, no result."""


# --- canonical JSON (WO 5.8) ---------------------------------------------------------------------------


def _jsonable(x: Any) -> Any:
    if x is None or isinstance(x, (bool, str, int)):
        return x
    if isinstance(x, Decimal):
        if not x.is_finite():
            raise ValueError(f"non-finite Decimal {x!r}")
        return format(x, "f")
    if isinstance(x, datetime):
        return utc_iso(x)
    if isinstance(x, dict):
        out: dict[str, Any] = {}
        for k, v in x.items():
            if not isinstance(k, str):
                raise TypeError(f"JSON keys must be strings, got {type(k).__name__}")
            out[k] = _jsonable(v)
        return out
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    raise TypeError(f"not serialisable here: {type(x).__name__}")


def canonical_json(obj: Any) -> bytes:
    """Decimal as format(x, "f"), times as utc_iso, no float / NaN / Infinity, sorted keys, separators
    (",", ":"), ASCII, UTF-8, no trailing newline. Hashes are taken over exactly these bytes."""
    return json.dumps(_jsonable(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("utf-8")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _strict_json(data: bytes, error: type[Exception]) -> Any:
    """Parse JSON refusing duplicate keys, NaN / Infinity and floats (records carry none)."""

    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for k, v in items:
            if k in out:
                raise error(f"duplicate JSON key {k!r}")
            out[k] = v
        return out

    def no_constant(name: str) -> Any:
        raise error(f"non-finite JSON number {name}")

    def no_float(text: str) -> Any:
        raise error(f"JSON float {text} is not allowed in a record")

    try:
        return json.loads(data.decode("utf-8"), object_pairs_hook=pairs, parse_constant=no_constant,
                          parse_float=no_float)
    except (UnicodeDecodeError, ValueError) as exc:
        if isinstance(exc, error):
            raise
        raise error(f"not strict JSON: {exc}") from exc


def _is_hex64(x: object) -> bool:
    return isinstance(x, str) and len(x) == 64 and set(x) <= _HEX


def _context() -> Context:
    """A fresh 50-digit context: results do not depend on the caller's Decimal context."""
    return Context(prec=PRECISION)


def _parse_utc(text: object) -> datetime | None:
    if not isinstance(text, str):
        return None
    try:
        return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
    except ValueError:
        return None


# --- fixed grid (WO 3) ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class Cell:
    name: str
    engine: str  # ENGINE_A or ENGINE_B
    costs: CostModel
    rules: OrderRules | None  # None for A
    comparable_to_A0: bool = False  # WO 3.6 spelling


@dataclass(frozen=True)
class Overlay:
    name: str
    cell: str  # a B cell
    opex_krw_per_month: Decimal


@dataclass(frozen=True)
class Grid:
    rule: str
    scenario: str
    fill_substitution: str
    initial_cash: Decimal
    cells: tuple[Cell, ...]
    overlays: tuple[Overlay, ...]
    first_day: datetime | None = None  # None: F = LOCKED_SPEC.first_signal_day(d0) (the fixed grid)
    last_day: datetime | None = None  # None: E = LOCKED_SPEC.last_signal_day (the fixed grid)
    impact_model: str = IMPACT_MODEL


IOTA_BPS = impact_bps_for_capital(K0)[0]  # capital-scaled model assumption, not a market capacity check

# name, engine, fee bp (both sides), fee basis, kappa bp, qty_step (None: A without order rules)
_CELL_TABLE: tuple[tuple[str, str, int, str, int, str | None], ...] = (
    ("A0", ENGINE_A, 25, "inclusive", 5, None),
    ("B0", ENGINE_B, 25, "inclusive", 5, "0.00000001"),
    ("B1", ENGINE_B, 5, "inclusive", 5, "0.00000001"),
    ("B2", ENGINE_B, 25, "on_top", 5, "0.00000001"),
    ("B3", ENGINE_B, 25, "inclusive", 10, "0.00000001"),
    ("B4", ENGINE_B, 25, "inclusive", 20, "0.00000001"),
    ("B5", ENGINE_B, 25, "inclusive", 5, "0.0001"),
)
_OVERLAY_TABLE: tuple[tuple[str, str, str], ...] = (
    ("C0", "B0", "5000"), ("C1", "B1", "5000"), ("C2", "B2", "5000"), ("C3", "B3", "5000"),
    ("C4", "B4", "5000"), ("C5", "B5", "5000"), ("C0_M0", "B0", "0"), ("C0_M10000", "B0", "10000"),
)


def _fixed_rules(step: str) -> OrderRules:
    return OrderRules(RuleValue(Decimal(5000), DOC_PUBLIC, MIN_ORDER_SOURCE),
                      RuleValue(Decimal(step), UNCONFIRMED, QTY_STEP_SOURCE),
                      RuleValue(Decimal(1000), DOC_PUBLIC, PRICE_TICK_SOURCE))


def _fixed_costs(fee: int, kappa: int, basis: str) -> CostModel:
    return CostModel.scenario(fee, kappa, IOTA_BPS, basis)


def _build_grid() -> Grid:
    cells = tuple(Cell(name, engine, _fixed_costs(fee, kappa, basis),
                       None if step is None else _fixed_rules(step), comparable_to_A0=(name == "B0"))
                  for name, engine, fee, basis, kappa, step in _CELL_TABLE)
    overlays = tuple(Overlay(name, cell, Decimal(m)) for name, cell, m in _OVERLAY_TABLE)
    return Grid("M20", "E0", "prereg_6_3", K0, cells, overlays)


GRID = _build_grid()


def _costs_dict(c: CostModel) -> dict[str, Any]:
    return {"buy_fee_bps": c.buy_fee_bps, "sell_fee_bps": c.sell_fee_bps, "slippage_bps": c.slippage_bps,
            "impact_bps": c.impact_bps, "fee_basis": c.fee_basis, "fee_status": c.fee_status, "label": c.label}


def _rules_dict(r: OrderRules | None) -> dict[str, Any] | None:
    if r is None:
        return None
    out: dict[str, Any] = {}
    for name, rv in (("min_order_krw", r.min_order_krw), ("qty_step", r.qty_step), ("price_tick", r.price_tick)):
        out[name] = None if rv is None else {"value": rv.value, "status": rv.status, "source": rv.source}
    return out


def _shared_rules(g: Grid) -> dict[str, Any] | None:
    """ERRATA-001 appendix A `order_rules`: the rule values every rule-bearing cell shares (else InputError)."""
    shared: dict[str, Any] | None = None
    for c in g.cells:
        r = c.rules
        if r is None:
            continue
        mo, qs, pt = r.min_order_krw, r.qty_step, r.price_tick
        here = {"min_order_krw": None if mo is None else {"value": mo.value, "status": mo.status, "source": mo.source},
                "qty_step": None if qs is None else {"status": qs.status},
                "price_tick": None if pt is None else {"value": pt.value, "status": pt.status}}
        if shared is None:
            shared = here
        elif here != shared:
            raise InputError(f"grid cell {c.name}: order rules differ from the other cells")
    return shared


def _grid_dict(g: Grid) -> dict[str, Any]:
    """The grid in the ERRATA-001 appendix A structure; every value except `schema` is read from `g`."""
    cells = []
    for c in g.cells:
        costs = c.costs
        if costs.buy_fee_bps != costs.sell_fee_bps:
            raise InputError(f"grid cell {c.name}: buy and sell fees differ")
        qs = None if c.rules is None or c.rules.qty_step is None else c.rules.qty_step.value
        cells.append({"name": c.name, "engine": c.engine, "fee_bps": costs.buy_fee_bps, "fee_basis": costs.fee_basis,
                      "slippage_bps": costs.slippage_bps, "impact_bps": costs.impact_bps, "qty_step": qs,
                      "comparable_to_A0": c.comparable_to_A0})
    return {"schema": GRID_SCHEMA, "rule": g.rule, "scenario": g.scenario, "fill_substitution": g.fill_substitution,
            "initial_cash": g.initial_cash, "impact_model": g.impact_model, "order_rules": _shared_rules(g),
            "cells": cells,
            "overlays": [{"name": o.name, "cell": o.cell, "opex_krw_per_month": o.opex_krw_per_month}
                         for o in g.overlays]}


def _grid_sha(g: Grid) -> str:
    return _sha256(canonical_json(_grid_dict(g)))


def grid_sha256() -> str:
    """SHA-256 of the canonical JSON of the module constant GRID (read at call time)."""
    return _grid_sha(GRID)


def _check_fixed(grid: Any) -> None:
    """The grid equals WO 3.3 / 3.4 cell by cell (rule values, costs, iota, substitution, overlays)."""
    if type(grid) is not Grid:
        raise InputError("the fixed grid must be a Grid")
    iota = impact_bps_for_capital(Decimal(1000000))[0]
    head = (grid.rule, grid.scenario, grid.fill_substitution, grid.initial_cash, grid.first_day, grid.last_day,
            grid.impact_model)
    if head != ("M20", "E0", "prereg_6_3", Decimal(1000000), None, None, IMPACT_MODEL):
        raise InputError("fixed grid settings differ from WO 3.1 / 3.2")
    if len(grid.cells) != len(_CELL_TABLE):
        raise InputError("fixed grid cell count differs from WO 3.4")
    for cell, (name, engine, fee, basis, kappa, step) in zip(grid.cells, _CELL_TABLE):
        expected_costs = CostModel(Decimal(fee), Decimal(fee), Decimal(kappa), impact_bps=iota, fee_basis=basis)
        if type(cell) is not Cell or (cell.name, cell.engine) != (name, engine):
            raise InputError(f"fixed grid cell {name} differs from WO 3.4")
        if type(cell.costs) is not CostModel or cell.costs != expected_costs:
            raise InputError(f"fixed grid cell {name}: costs differ from WO 3.4")
        if cell.comparable_to_A0 != (name == "B0"):
            raise InputError(f"fixed grid cell {name}: comparable_to_A0 differs from WO 3.6")
        if step is None:
            if cell.rules is not None:
                raise InputError(f"fixed grid cell {name}: A has no order rules")
            continue
        expected_rules = OrderRules(RuleValue(Decimal(5000), DOC_PUBLIC, MIN_ORDER_SOURCE),
                                    RuleValue(Decimal(step), UNCONFIRMED, QTY_STEP_SOURCE),
                                    RuleValue(Decimal(1000), DOC_PUBLIC, PRICE_TICK_SOURCE))
        if type(cell.rules) is not OrderRules or cell.rules != expected_rules:
            raise InputError(f"fixed grid cell {name}: order rules differ from WO 3.3")
    overlays = tuple((o.name, o.cell, o.opex_krw_per_month) if type(o) is Overlay else None for o in grid.overlays)
    if overlays != tuple((n, c, Decimal(m)) for n, c, m in _OVERLAY_TABLE):
        raise InputError("fixed grid overlays differ from WO 3.5")


# --- permits (WO 4.1-4.4) ------------------------------------------------------------------------------


def _approved_pulls(approved: object) -> dict[str, tuple[str, str]]:
    if not isinstance(approved, dict) or set(approved) != set(INTERVALS):
        raise PermitError("approved pulls must map exactly 'day' and 'hour' to (pull_id, pull.json SHA-256)")
    out: dict[str, tuple[str, str]] = {}
    for iv in INTERVALS:
        value = approved[iv]
        if not isinstance(value, tuple) or len(value) != 2:
            raise PermitError(f"approved {iv} pull must be a (pull_id, pull.json SHA-256) tuple")
        pull_id, sha = value
        if not isinstance(pull_id, str) or not pull_id or not _is_hex64(sha):
            raise PermitError(f"approved {iv} pull id or SHA-256 is malformed")
        out[iv] = (pull_id, sha)
    return out


def _requested_range() -> tuple[str, str]:
    return utc_iso(LOCKED_SPEC.requested_start), utc_iso(LOCKED_SPEC.requested_end)


def _check_checks(checks: object) -> dict[str, dict[str, Any]]:
    if not isinstance(checks, dict) or set(checks) != set(INTERVALS):
        raise PermitError("checks must be a dict with exactly the keys 'day' and 'hour'")
    for iv in INTERVALS:
        if not isinstance(checks[iv], dict):
            raise PermitError(f"checks[{iv!r}] must be a dict")
    return checks


def _pull_stage(checks: dict[str, dict[str, Any]]) -> dict[str, Any]:
    try:
        return pull_stage(checks)
    except (KeyError, TypeError, AttributeError) as exc:
        raise PermitError(f"pull_stage could not read the checks: {exc!r}") from exc


def _manifest_matches(manifest: object, pull_ids: dict[str, str], bars: dict[str, str], market: str) -> bool:
    if not isinstance(manifest, dict) or manifest.get("provenance") != "real":
        return False
    iv = manifest.get("interval")
    if not isinstance(iv, str) or iv not in INTERVALS:
        return False
    source = manifest.get("source_pull")
    if not isinstance(source, dict) or source.get("pull_id") != pull_ids.get(iv):
        return False
    return manifest.get("market") == market and bars.get(iv) is not None and manifest.get("bars_sha256") == bars[iv]


@dataclass(frozen=True)
class ExportPermit:
    """State 1: the approved pulls may be exported into <approved out root>/<stage>/bars."""

    pulls: tuple[tuple[str, str, str], ...]  # (interval, pull_id, pull.json SHA-256), approved values
    out_root: Any  # approved output root, resolved when issued
    commit: str
    market: str
    requested_start: str
    requested_end: str

    def pull_ids(self) -> dict[str, str]:
        return {iv: pull_id for iv, pull_id, _ in self.pulls}

    def allows_pull(self, doc: Any, pull_json_sha256: Any, out_root: Any) -> bool:
        if not isinstance(doc, dict) or doc.get("provenance") != "real":
            return False
        expected = {iv: (pull_id, sha) for iv, pull_id, sha in self.pulls}.get(str(doc.get("interval")))
        if expected is None or expected != (doc.get("pull_id"), pull_json_sha256):
            return False
        if (doc.get("market"), doc.get("requested_start"), doc.get("requested_end")) != \
                (self.market, self.requested_start, self.requested_end):
            return False
        try:
            return bool(out_root.name == "bars" and out_root.resolve().parent.parent == self.out_root)
        except (AttributeError, TypeError, OSError):
            return False

    def admits_bars_dir(self, manifest: Any) -> bool:  # noqa: ARG002
        return False  # state 1 never loads bars

    def admits(self, daily: Any, hourly: Any) -> bool:  # noqa: ARG002
        return False  # state 1 never simulates


def issue_export_permit(approved_pulls: Any, out_root: Any, commit: Any, checks: Any, code_state: Any) -> ExportPermit:
    """State 1 after conditions 1-5 of WO 4.1; PermitError names the first mismatch."""
    pulls = _approved_pulls(approved_pulls)
    if not isinstance(commit, str) or not commit:
        raise PermitError("approved commit must be a non-empty string")
    c = _check_checks(checks)  # 1
    if not isinstance(code_state, dict):  # 2
        raise PermitError("code_state must be a dict (RUN_SCRIPT_SUPPLIED)")
    problems = code_state_problems(code_state)
    if problems:
        raise PermitError(f"code state is not pinned: {problems}")
    if code_state.get("commit") != commit:
        raise PermitError("code state commit differs from the approved commit")
    start, end = _requested_range()
    for iv in INTERVALS:  # 3
        pull_id, sha = pulls[iv]
        ci = c[iv]
        if ci.get("pull_json_sha256") != sha:
            raise PermitError(f"{iv} pull.json SHA-256 differs from the approved value")
        if ci.get("pull_id") != pull_id:
            raise PermitError(f"{iv} pull_id differs from the approved value")
        if ci.get("interval") != iv:
            raise PermitError(f"the {iv} pull is a {ci.get('interval')!r} pull")
        if ci.get("provenance") != "real":
            raise PermitError(f"{iv} pull provenance is {ci.get('provenance')!r}, not 'real'")
        if ci.get("market") != LOCKED_SPEC.market:
            raise PermitError(f"{iv} pull market is {ci.get('market')!r}, not {LOCKED_SPEC.market}")
        if (ci.get("requested_start"), ci.get("requested_end")) != (start, end):
            raise PermitError(f"{iv} pull requested range differs from LOCKED_SPEC")
    if _pull_stage(c).get("passed") is not True:  # 4
        raise PermitError("pull_stage(checks) did not pass")
    try:  # 5
        name = out_root.name
        resolved = out_root.resolve()
    except (AttributeError, TypeError, OSError) as exc:
        raise PermitError("out_root must be a path") from exc
    if name != OUT_ROOT_NAME:
        raise PermitError(f"output root must be named {OUT_ROOT_NAME}, not {name!r}")
    return ExportPermit(tuple((iv, pulls[iv][0], pulls[iv][1]) for iv in INTERVALS), resolved, commit,
                        LOCKED_SPEC.market, start, end)


@dataclass(frozen=True)
class LoadPermit:
    """State 2: the exported bar directories whose manifests were registered may be loaded."""

    export: ExportPermit
    bars: tuple[tuple[str, str], ...]  # (interval, bars_sha256) computed by the export during prepare
    bar_counts: tuple[tuple[str, int], ...]

    def allows_pull(self, doc: Any, pull_json_sha256: Any, out_root: Any) -> bool:  # noqa: ARG002
        return False

    def admits_bars_dir(self, manifest: Any) -> bool:
        return _manifest_matches(manifest, self.export.pull_ids(), dict(self.bars), self.export.market)

    def admits(self, daily: Any, hourly: Any) -> bool:  # noqa: ARG002
        return False  # state 2 never simulates


def register_exports(export_permit: Any, manifests: Any) -> LoadPermit:
    """State 1 -> 2 after conditions 1-3 of WO 4.2. The registered bars hashes are values computed by the
    export during prepare, not independent expectations."""
    if type(export_permit) is not ExportPermit:  # 1
        raise PermitError("register_exports needs an ExportPermit")
    if not isinstance(manifests, dict) or set(manifests) != set(INTERVALS):  # 2
        raise PermitError("manifests must be a dict with exactly the keys 'day' and 'hour'")
    pull_ids = export_permit.pull_ids()
    bars: list[tuple[str, str]] = []
    counts: list[tuple[str, int]] = []
    for iv in INTERVALS:  # 3
        m = manifests[iv]
        if not isinstance(m, dict):
            raise PermitError(f"{iv} manifest must be a dict")
        if m.get("schema") != BARS_SCHEMA:
            raise PermitError(f"{iv} manifest schema is not {BARS_SCHEMA}")
        if m.get("provenance") != "real":
            raise PermitError(f"{iv} manifest provenance is not 'real'")
        if m.get("interval") != iv:
            raise PermitError(f"{iv} manifest interval is {m.get('interval')!r}")
        if m.get("market") != LOCKED_SPEC.market:
            raise PermitError(f"{iv} manifest market is not {LOCKED_SPEC.market}")
        source = m.get("source_pull")
        if not isinstance(source, dict) or source.get("pull_id") != pull_ids[iv]:
            raise PermitError(f"{iv} manifest source pull is not the approved pull")
        if m.get("bars_file") != f"bars_{iv}.jsonl":
            raise PermitError(f"{iv} manifest bars_file is not bars_{iv}.jsonl")
        n = m.get("bars")
        if type(n) is not int or n <= 0:
            raise PermitError(f"{iv} manifest bars must be a positive integer")
        if not _is_hex64(m.get("bars_sha256")):
            raise PermitError(f"{iv} manifest bars_sha256 must be 64 lowercase hex characters")
        bars.append((iv, m["bars_sha256"]))
        counts.append((iv, n))
    return LoadPermit(export_permit, tuple(bars), tuple(counts))


def _series_checks(daily: Any, hourly: Any, kind: str) -> tuple[BarProvenance, BarProvenance]:
    """Structure before any quality or engine function: BarSeries, BarProvenance of `kind`, intervals and
    markets read through the typed `bars` property, verify()."""
    provs: list[BarProvenance] = []
    for name, s, iv in (("daily", daily, "day"), ("hourly", hourly, "hour")):
        if not isinstance(s, BarSeries):
            raise InputError(f"{name} must be a BarSeries")
        prov = getattr(s, "provenance", None)  # untyped slot set by BarSeries.build
        if not isinstance(prov, BarProvenance):
            raise InputError(f"{name} provenance is not a BarProvenance")
        if prov.kind != kind:
            raise InputError(f"{name} provenance kind must be {kind!r}, got {prov.kind!r}")
        if s.bars[0].interval != iv:
            raise InputError(f"{name} series must be of interval {iv!r}, got {s.bars[0].interval!r}")
        provs.append(prov)
    if daily.bars[0].market != hourly.bars[0].market:
        raise InputError("daily and hourly series are of different markets")
    if kind == "real" and daily.bars[0].market != LOCKED_SPEC.market:
        raise InputError(f"real series must be {LOCKED_SPEC.market}")
    try:
        daily.verify()
        hourly.verify()
    except DataIntegrityError as exc:
        raise InputError(f"series verify failed: {exc}") from exc
    return provs[0], provs[1]


def prepare_record(load_permit: Any, checks: Any, stage: Any, exports: Any, daily: Any, hourly: Any,
                   code_state: Any) -> bytes:
    """Canonical prepare record (WO 4.3); the same input gives the same bytes."""
    if type(load_permit) is not LoadPermit:
        raise PermitError("prepare_record needs a LoadPermit")
    dprov, hprov = _series_checks(daily, hourly, "real")
    registered = dict(load_permit.bars)
    if dprov.bars_sha256 != registered["day"] or hprov.bars_sha256 != registered["hour"]:
        raise PermitError("series bars_sha256 differs from the registered export hash")
    counts = dict(load_permit.bar_counts)
    if len(daily.bars) != counts["day"] or len(hourly.bars) != counts["hour"]:
        raise PermitError("series bar counts differ from the registered manifests")
    export = load_permit.export
    pulls = {iv: (pull_id, sha) for iv, pull_id, sha in export.pulls}
    c = _check_checks(checks)
    for iv in INTERVALS:
        if (c[iv].get("pull_id"), c[iv].get("pull_json_sha256")) != pulls[iv]:
            raise PermitError(f"{iv} checks are not of the approved pull")
    if not isinstance(stage, dict) or stage != _pull_stage(c):
        raise PermitError("stage differs from pull_stage(checks)")
    if not isinstance(exports, dict) or set(exports) != set(INTERVALS):
        raise PermitError("exports must be a dict with exactly the keys 'day' and 'hour'")
    for iv in INTERVALS:
        e = exports[iv]
        if not isinstance(e, dict) or not isinstance(e.get("dir_name"), str) or not e["dir_name"]:
            raise PermitError(f"{iv} export needs a non-empty dir_name")
        if not _is_hex64(e.get("bars_file_sha256")):
            raise PermitError(f"{iv} export bars_file_sha256 must be 64 lowercase hex characters")
    if not isinstance(code_state, dict):
        raise PermitError("code_state must be a dict (RUN_SCRIPT_SUPPLIED)")
    g = grid_sha256()
    if g != EXPECTED_GRID_SHA256:
        raise PermitError("GRID does not hash to EXPECTED_GRID_SHA256")
    quality = bar_quality(daily, hourly, LOCKED_SPEC)
    summary = quality_summary(stage, quality)
    d0 = daily.first_start
    start, end = _requested_range()
    record = {
        "schema": RECORD_SCHEMA, "kind": "prepare", "study_id": STUDY_ID, "labels": list(FIXED_LABELS),
        "grid_sha256": g, "market": LOCKED_SPEC.market, "requested_start": start, "requested_end": end,
        "pulls": {iv: {"pull_id": pulls[iv][0], "pull_json_sha256": pulls[iv][1]} for iv in INTERVALS},
        "checks_summary": {iv: {k: c[iv].get(k) for k in CHECK_SUMMARY_KEYS} for iv in INTERVALS},
        "pull_stage": stage,
        "exports": {iv: {"dir_name": {"value": exports[iv]["dir_name"], "source": RUN_SCRIPT_SUPPLIED},
                         "bars_file": f"bars_{iv}.jsonl", "bars": counts[iv], "bars_sha256": registered[iv],
                         "bars_file_sha256": {"value": exports[iv]["bars_file_sha256"],
                                              "source": RUN_SCRIPT_SUPPLIED}}
                    for iv in INTERVALS},
        "bars_sha256": {"day": registered["day"], "hour": registered["hour"]},
        "bars_hash_origin": BARS_HASH_ORIGIN,
        "bar_quality": quality, "quality_summary": summary,
        "d0": utc_iso(d0), "first_signal_day": utc_iso(LOCKED_SPEC.first_signal_day(d0)),
        "last_signal_day": utc_iso(LOCKED_SPEC.last_signal_day),
        "code_state": {"value": code_state, "source": RUN_SCRIPT_SUPPLIED,
                       "problems": code_state_problems(code_state)},
        "note": "consistency record only; permits are not authentication and not a security boundary",
    }
    try:
        return canonical_json(record)
    except (TypeError, ValueError) as exc:
        raise InputError(f"prepare record is not serialisable: {exc}") from exc


@dataclass(frozen=True)
class ComputePermit:
    """State 3: the bound record, bars and grid may be computed (run_explore, portfolio.simulate)."""

    record_sha256: str
    pulls: tuple[tuple[str, str, str], ...]
    bars: tuple[tuple[str, str], ...]
    grid_sha256: str
    commit: str
    market: str
    d0: str
    first_signal_day: str
    last_signal_day: str

    def allows_pull(self, doc: Any, pull_json_sha256: Any, out_root: Any) -> bool:  # noqa: ARG002
        return False

    def admits_bars_dir(self, manifest: Any) -> bool:
        return _manifest_matches(manifest, {iv: pid for iv, pid, _ in self.pulls}, dict(self.bars), self.market)

    def admits(self, daily: Any, hourly: Any) -> bool:
        bound = dict(self.bars)
        for s, iv in ((daily, "day"), (hourly, "hour")):
            if not isinstance(s, BarSeries):
                return False
            prov = getattr(s, "provenance", None)
            if not isinstance(prov, BarProvenance) or prov.kind != "real":
                return False
            if s.bars[0].interval != iv or s.bars[0].market != self.market:
                return False
            if prov.bars_sha256 != bound.get(iv):
                return False
        return True


def issue_compute_permit(approved_record_sha256: Any, approved_pulls: Any, approved_bars: Any,
                         approved_grid_sha256: Any, commit: Any, record: Any, code_state: Any) -> ComputePermit:
    """State 3 after conditions 1-5 of WO 4.4; PermitError names the first mismatch."""
    pulls = _approved_pulls(approved_pulls)
    if not _is_hex64(approved_record_sha256) or not _is_hex64(approved_grid_sha256):
        raise PermitError("approved record and grid SHA-256 must be 64 lowercase hex characters")
    if not isinstance(approved_bars, dict) or set(approved_bars) != set(INTERVALS) or \
            not all(_is_hex64(approved_bars[iv]) for iv in INTERVALS):
        raise PermitError("approved bars must map 'day' and 'hour' to bars_sha256 values")
    if not isinstance(record, bytes) or _sha256(record) != approved_record_sha256:  # 1
        raise PermitError("prepare record bytes do not hash to the approved SHA-256")
    rec = _strict_json(record, PermitError)  # 2
    if not isinstance(rec, dict):
        raise PermitError("prepare record is not a JSON object")
    if rec.get("schema") != RECORD_SCHEMA or rec.get("study_id") != STUDY_ID:
        raise PermitError("prepare record is not an EXPLORE-1M-01 prepare record")
    if rec.get("grid_sha256") != EXPECTED_GRID_SHA256 or rec.get("grid_sha256") != approved_grid_sha256:
        raise PermitError("prepare record grid hash differs from EXPECTED_GRID_SHA256 or the approved value")
    expected_pulls = {iv: {"pull_id": pulls[iv][0], "pull_json_sha256": pulls[iv][1]} for iv in INTERVALS}
    if rec.get("pulls") != expected_pulls:
        raise PermitError("prepare record pulls differ from the approved pulls")
    if rec.get("bars_sha256") != {iv: approved_bars[iv] for iv in INTERVALS}:
        raise PermitError("prepare record bars hashes differ from the approved values")
    qs, bq, ps = rec.get("quality_summary"), rec.get("bar_quality"), rec.get("pull_stage")  # 3
    if not isinstance(qs, dict) or qs.get("required_all_pass") is not True:
        raise PermitError("quality_summary.required_all_pass is not true")
    period = bq.get("evaluation_period") if isinstance(bq, dict) else None
    if not isinstance(period, dict) or period.get("status") != PASS:
        raise PermitError("evaluation_period.status is not PASS")
    if not isinstance(ps, dict) or ps.get("passed") is not True:
        raise PermitError("pull_stage.passed is not true")
    g = grid_sha256()  # 4
    if g != EXPECTED_GRID_SHA256 or g != approved_grid_sha256:
        raise PermitError("grid_sha256() differs from EXPECTED_GRID_SHA256 or the approved value")
    if not isinstance(code_state, dict):  # 5
        raise PermitError("code_state must be a dict (RUN_SCRIPT_SUPPLIED)")
    problems = code_state_problems(code_state)
    if problems:
        raise PermitError(f"code state is not pinned: {problems}")
    if not isinstance(commit, str) or not commit or code_state.get("commit") != commit:
        raise PermitError("code state commit differs from the approved commit")
    d0 = _parse_utc(rec.get("d0"))
    if d0 is None or rec.get("first_signal_day") != utc_iso(LOCKED_SPEC.first_signal_day(d0)) or \
            rec.get("last_signal_day") != utc_iso(LOCKED_SPEC.last_signal_day):
        raise PermitError("prepare record d0 / F / E are inconsistent with LOCKED_SPEC")
    return ComputePermit(approved_record_sha256, tuple((iv, pulls[iv][0], pulls[iv][1]) for iv in INTERVALS),
                         tuple((iv, approved_bars[iv]) for iv in INTERVALS), g, commit, LOCKED_SPEC.market,
                         rec["d0"], rec["first_signal_day"], rec["last_signal_day"])


# --- entry point and evaluation (WO 4.5, 4.6) ----------------------------------------------------------


@dataclass(frozen=True, eq=False)
class _Admitted:
    """Built by run_explore after pre-checks 1-9 only; binds the series objects, bars hashes and grid hash."""

    daily: Any
    hourly: Any
    bars: tuple[tuple[str, str], ...]
    grid_sha256: str
    permit: ComputePermit


@dataclass(frozen=True)
class _Plan:
    cell: Cell
    config: RunConfig
    boundary: EvaluationBoundary


def _plan(grid: Any, first_day: datetime, last_day: datetime, hourly: BarSeries) -> list[_Plan]:
    """Configs of every cell (pure validation: constructors and evaluation_boundary, no A or B run)."""
    if type(grid) is not Grid:
        raise InputError("cells must be a Grid")
    names = [c.name if type(c) is Cell else None for c in grid.cells] + \
        [o.name if type(o) is Overlay else None for o in grid.overlays]
    if not grid.cells or None in names or len(set(names)) != len(names):
        raise InputError("grid cells and overlays must be Cell / Overlay objects with unique names")
    plans: list[_Plan] = []
    for cell in grid.cells:
        if type(cell.costs) is not CostModel:
            raise InputError(f"cell {cell.name}: costs must be a CostModel")
        if cell.engine == ENGINE_A:
            if cell.rules is not None:
                raise InputError(f"cell {cell.name}: A runs without order rules")
        elif cell.engine == ENGINE_B:
            if type(cell.rules) is not OrderRules:
                raise InputError(f"cell {cell.name}: B needs OrderRules")
            try:
                require_complete(cell.rules)
            except ValueError as exc:
                raise InputError(f"cell {cell.name}: {exc}") from exc
        else:
            raise InputError(f"cell {cell.name}: unknown engine {cell.engine!r}")
        try:
            config = RunConfig(grid.rule, first_day, last_day, grid.initial_cash, cell.costs,
                               scenario=grid.scenario, fill_substitution=grid.fill_substitution)
            bound = evaluation_boundary(config)
        except (ValueError, LookAheadError) as exc:
            raise InputError(f"cell {cell.name}: {exc}") from exc
        if type(config) is not RunConfig:
            raise InputError(f"cell {cell.name}: config must be a RunConfig")
        if bound.first_day != first_day or bound.last_day != last_day:
            raise InputError(f"cell {cell.name}: evaluation boundary differs from F / E")
        if hourly.last_end < bound.valuation_end:
            raise InputError(f"hourly bars end at {utc_iso(hourly.last_end)}, before the valuation end "
                             f"{utc_iso(bound.valuation_end)}")
        plans.append(_Plan(cell, config, bound))
    b_cells = {c.name for c in grid.cells if c.engine == ENGINE_B}
    for o in grid.overlays:
        m = o.opex_krw_per_month
        if o.cell not in b_cells:
            raise InputError(f"overlay {o.name}: {o.cell!r} is not a B cell")
        if isinstance(m, bool) or not isinstance(m, Decimal) or not m.is_finite() or m < 0:
            raise InputError(f"overlay {o.name}: opex must be a finite Decimal >= 0")
    return plans


def run_explore(daily: Any, hourly: Any, permit: Any, prepare_record_bytes: Any) -> bytes:
    """The fixed GRID on real bars after pre-checks 1-9 (WO 4.5); returns canonical result bytes."""
    if type(permit) is not ComputePermit:  # 1 (a type match alone admits nothing)
        raise PermitError("run_explore needs a ComputePermit (an ExportPermit or LoadPermit is not one)")
    if not isinstance(prepare_record_bytes, bytes) or _sha256(prepare_record_bytes) != permit.record_sha256:  # 2
        raise PermitError("prepare record bytes do not hash to the bound record SHA-256")
    rec = _strict_json(prepare_record_bytes, PermitError)  # 3
    if not isinstance(rec, dict):
        raise PermitError("prepare record is not a JSON object")
    bound_bars = dict(permit.bars)
    expected = {"study_id": STUDY_ID, "grid_sha256": permit.grid_sha256, "bars_sha256": bound_bars,
                "d0": permit.d0, "first_signal_day": permit.first_signal_day,
                "last_signal_day": permit.last_signal_day}
    for key, value in expected.items():
        if rec.get(key) != value:
            raise PermitError(f"prepare record {key} differs from the permit")
    dprov, hprov = _series_checks(daily, hourly, "real")  # 4
    if dprov.bars_sha256 != bound_bars.get("day") or hprov.bars_sha256 != bound_bars.get("hour"):
        raise PermitError("series bars_sha256 differs from the permit")
    if permit.admits(daily, hourly) is not True:  # 5
        raise PermitError("the permit does not admit these series")
    d0 = daily.first_start  # 6
    first, last = LOCKED_SPEC.first_signal_day(d0), LOCKED_SPEC.last_signal_day
    if (utc_iso(d0), utc_iso(first), utc_iso(last)) != (rec.get("d0"), rec.get("first_signal_day"),
                                                         rec.get("last_signal_day")):
        raise PermitError("d0 / F / E of the series differ from the prepare record")
    quality = bar_quality(daily, hourly, LOCKED_SPEC)  # 7
    if json.loads(canonical_json(quality)) != rec.get("bar_quality"):
        raise PermitError("recomputed bar quality differs from the prepare record")
    g = grid_sha256()  # 8
    if g != EXPECTED_GRID_SHA256 or g != permit.grid_sha256:
        raise PermitError("grid_sha256() differs from EXPECTED_GRID_SHA256 or the permit")
    grid = GRID  # 9
    _check_fixed(grid)
    _plan(grid, first, last, hourly)
    admitted = _Admitted(daily, hourly, (("day", dprov.bars_sha256), ("hour", hprov.bars_sha256)), g, permit)
    return canonical_json(_evaluate(daily, hourly, grid, admitted))  # 10


def _evaluate(daily: Any, hourly: Any, cells: Any, admitted: Any = None) -> dict[str, Any]:
    """Synthetic path (admitted None): kind 'synthetic' only, explicit test settings allowed. Real path: the
    run_explore `_Admitted` binding these series and the fixed GRID only."""
    record_sha: str | None
    if admitted is None:
        dprov, hprov = _series_checks(daily, hourly, "synthetic")
        if type(cells) is not Grid:
            raise InputError("cells must be a Grid")
        d0 = daily.first_start
        first = cells.first_day if cells.first_day is not None else LOCKED_SPEC.first_signal_day(d0)
        last = cells.last_day if cells.last_day is not None else LOCKED_SPEC.last_signal_day
        real_permit: ComputePermit | None = None
        path, record_sha = "synthetic", None
    else:
        if type(admitted) is not _Admitted:
            raise PermitError("the real path needs the run_explore admission")
        dprov, hprov = _series_checks(daily, hourly, "real")
        if admitted.daily is not daily or admitted.hourly is not hourly:
            raise PermitError("admission was made for other series objects")
        if (("day", dprov.bars_sha256), ("hour", hprov.bars_sha256)) != admitted.bars:
            raise PermitError("series bars hashes differ from the admission")
        if type(cells) is not Grid or cells != GRID:
            raise PermitError("the real path runs the fixed GRID only")
        g = grid_sha256()
        if admitted.grid_sha256 != g or g != EXPECTED_GRID_SHA256:
            raise PermitError("grid hash differs from the admission")
        if type(admitted.permit) is not ComputePermit or admitted.permit.admits(daily, hourly) is not True:
            raise PermitError("the admission's permit does not admit these series")
        _check_fixed(cells)
        d0 = daily.first_start
        first, last = LOCKED_SPEC.first_signal_day(d0), LOCKED_SPEC.last_signal_day
        real_permit = admitted.permit
        path, record_sha = "real", admitted.permit.record_sha256
    plans = _plan(cells, first, last, hourly)
    with localcontext(_context()):
        result = _compute(daily, hourly, cells, plans, real_permit)
    labels = list(FIXED_LABELS) + (list(SYNTHETIC_PATH_LABELS) if path == "synthetic" else [])
    for cell_report in result["cells"].values():
        for label in cell_report["labels"]:
            if label not in labels:
                labels.append(label)
    result.update(schema=RESULT_SCHEMA, study_id=STUDY_ID, path=path, labels=labels, grid_sha256=_grid_sha(cells),
                  record_sha256=record_sha, bars_sha256={"day": dprov.bars_sha256, "hour": hprov.bars_sha256},
                  d0=d0, first_signal_day=first, last_signal_day=last)
    return result


# --- computation, reports and conservation checks (WO 5) -----------------------------------------------


@dataclass(frozen=True, eq=False)
class _CellRun:
    plan: _Plan
    ledger: Ledger
    constrained: ConstrainedResult | None  # B only


def _invalid(reason: str) -> dict[str, str]:
    return {"status": INVALID, "reason": reason}


def _all_cash_buy(cell: Cell) -> bool:
    """A and unconstrained B buy with CostModel.buy(all cash); constrained B plans the leg (plan_buy)."""
    return cell.engine == ENGINE_A or (cell.rules is not None and cell.rules.unconstrained)


def _compute(daily: BarSeries, hourly: BarSeries, grid: Grid, plans: list[_Plan],
             real_permit: ComputePermit | None) -> dict[str, Any]:
    k0 = grid.initial_cash
    runs: dict[str, _CellRun] = {}
    for p in plans:
        if p.cell.engine == ENGINE_A:
            res = simulate(daily, hourly, p.config, real_permit=real_permit)
            if res.ledger is None:
                raise ExploreComputationError(f"{p.cell.name}: engine returned no ledger")
            runs[p.cell.name] = _CellRun(p, res.ledger, None)
        else:
            if p.cell.rules is None:
                raise ExploreComputationError(f"{p.cell.name}: B without rules")
            b = _run(daily, hourly, p.config, p.cell.rules)
            runs[p.cell.name] = _CellRun(p, b.ledger, b)
    flows: dict[str, list[tuple[Decimal, Decimal]]] = {}
    for name, r in runs.items():  # row 0, then checks 1-5 per cell
        rows = r.ledger.daily
        if not rows or rows[0].ref_time != r.plan.boundary.first_ref:
            raise ExploreComputationError(f"{name}: no row 0 at R(F) = {utc_iso(r.plan.boundary.first_ref)}")
        flows[name] = _conserve_ab(name, r.ledger, r.plan.cell.costs, _all_cash_buy(r.plan.cell), k0)
    overlays: list[tuple[Overlay, OpexOverlay]] = []
    for o in grid.overlays:  # check 6
        base = runs[o.cell].constrained
        if base is None:
            raise ExploreComputationError(f"overlay {o.name}: {o.cell} is not a B run")
        ov = opex_overlay(base, o.opex_krw_per_month)
        _c6_overlay(o.name, base.ledger.daily, ov)
        overlays.append((o, ov))
    cells_out = {name: _cell_report(r, k0) for name, r in runs.items()}  # annualised: check 7
    overlays_out = {o.name: _overlay_report(o, ov, k0) for o, ov in overlays}
    return {"initial_cash": k0, "rule": grid.rule, "scenario": grid.scenario,
            "fill_substitution": grid.fill_substitution, "impact_model": grid.impact_model,
            "cells": cells_out, "overlays": overlays_out, "buy_and_hold": _bh_section(runs, k0),
            "comparison_note": "comparable_to_A0 is true for B0 only; B1-B5 differ from A0 by more than the "
                               "order constraints",
            "observation_refs": {"annualised_net_return": ANNUAL_REF, "max_drawdown": MDD_REF,
                                 "note": "observation only: whether the level was reached; not an adoption "
                                         "criterion, not a loss limit"},
            "min_order_basis": MIN_ORDER_BASIS, "price_tick_note": PRICE_TICK_NOTE,
            "excluded": ["recovery_period", "round_trip_adjustment", "exposure_ratio", "mean_daily_returns"],
            "conservation_checks": {"passed": list(CONSERVATION_CHECKS)}}


def _conserve_ab(name: str, ledger: Ledger, costs: CostModel, all_cash_buy: bool,
                 k0: Decimal) -> list[tuple[Decimal, Decimal]]:
    """Checks 1-5 in their fixed order; returns the recomputed (spend, receipt) of every trade."""
    _c1_ledger_verify(name, ledger)
    flows = _c2_trade_recompute(name, ledger.trades, costs, all_cash_buy)
    _c3_continuity(name, ledger.trades, k0)
    _c4_row_equity(name, ledger.daily)
    _c5_cash_flow(name, ledger.daily, flows, k0)
    return flows


def _fail(check: int, name: str, what: str) -> ExploreComputationError:
    return ExploreComputationError(f"conservation check {check} failed for {name}: {what}")


def _c1_ledger_verify(name: str, ledger: Ledger) -> None:
    try:
        ledger.verify()
    except AssertionError as exc:  # ledger.AccountingError
        raise _fail(1, name, str(exc)) from exc


def _c2_trade_recompute(name: str, trades: list[Any], costs: CostModel,
                        all_cash_buy: bool) -> list[tuple[Decimal, Decimal]]:
    """Each leg's exec price, fee, kappa / iota costs, cash_after and qty_after with the same operations."""
    flows: list[tuple[Decimal, Decimal]] = []
    with localcontext(_context()):
        fb, fs = costs.buy_fee_bps / _BP, costs.sell_fee_bps / _BP
        k, i = costs.slippage_bps / _BP, costs.impact_bps / _BP
        for t in trades:
            if t.side == "buy":
                exec_price = t.ref_price / (1 - k - i)
                if all_cash_buy:
                    spend = t.cash_before
                    if costs.fee_basis == "inclusive":
                        fee = spend * fb
                        exchanged = spend - fee
                    else:
                        exchanged = spend / (1 + fb)
                        fee = spend - exchanged
                    quantity = exchanged / exec_price
                else:
                    quantity = t.quantity
                    exchanged = quantity * exec_price
                    if costs.fee_basis == "inclusive":
                        spend = quantity * exec_price / (1 - fb)
                        fee = spend * fb
                    else:
                        spend = quantity * exec_price * (1 + fb)
                        fee = exchanged * fb
                ok = (t.exec_price == exec_price and t.quantity == quantity and t.fee == fee
                      and t.slippage_cost == exchanged * k and t.impact_cost == exchanged * i
                      and t.cash_after == t.cash_before - spend and t.qty_after == t.qty_before + t.quantity)
                flows.append((spend, Decimal(0)))
            elif t.side == "sell":
                exec_price = t.ref_price * (1 - k - i)
                notional = t.quantity * exec_price
                fee = notional * fs
                receipt = notional - fee
                ok = (t.exec_price == exec_price and t.fee == fee
                      and t.slippage_cost == t.quantity * t.ref_price * k
                      and t.impact_cost == t.quantity * t.ref_price * i
                      and t.cash_after == t.cash_before + receipt and t.qty_after == t.qty_before - t.quantity)
                flows.append((Decimal(0), receipt))
            else:
                ok = False
            if not ok:
                raise _fail(2, name, f"leg {t.leg} ({t.side}) does not recompute exactly")
    return flows


def _c3_continuity(name: str, trades: list[Any], k0: Decimal) -> None:
    cash, qty = k0, Decimal(0)
    for t in trades:
        if t.cash_before != cash or t.qty_before != qty:
            raise _fail(3, name, f"leg {t.leg} does not start from the previous leg's holdings")
        cash, qty = t.cash_after, t.qty_after


def _c4_row_equity(name: str, rows: list[DailyRow]) -> None:
    with localcontext(_context()):
        for r in rows:
            if r.equity != r.cash + r.quantity * r.price:
                raise _fail(4, name, f"row {utc_iso(r.ref_time)} equity != cash + quantity * price")


def _within(actual: Decimal, expected: Decimal, tolerance: Decimal) -> bool:
    with localcontext(_context()):
        return abs(actual - expected) <= tolerance * max(Decimal(1), abs(actual), abs(expected))


def _c5_cash_flow(name: str, rows: list[DailyRow], flows: list[tuple[Decimal, Decimal]], k0: Decimal) -> None:
    with localcontext(_context()):
        expected = k0
        for spend, receipt in flows:
            expected = expected - spend + receipt
        actual = rows[-1].cash
        if not _within(actual, expected, TOL_CASH_FLOW):
            raise _fail(5, name, f"final cash {actual} vs K0 - spend + receipts {expected}")


def _c6_overlay(name: str, rows: list[DailyRow], ov: OpexOverlay) -> None:
    """C = equity - M * 12 * D / 365 (D = UTC calendar days from t0) with the same operations."""
    if len(ov.points) != len(rows):
        raise _fail(6, name, "overlay points and B rows differ in number")
    with localcontext(_context()):
        m = ov.opex_krw_per_month
        for p, r in zip(ov.points, rows):
            days = (r.ref_time.date() - ov.t0.date()).days
            k = m * 12 * days / 365
            if (p.ref_time, p.days, p.opex, p.equity_b, p.equity_c) != (r.ref_time, days, k, r.equity, r.equity - k):
                raise _fail(6, name, f"point {utc_iso(r.ref_time)} does not recompute exactly")


def _c7_annualised(name: str, actual: Decimal, ratio: Decimal, seconds: int) -> None:
    """Independent form ratio ** (365 * 86400 / seconds) - 1, within 1e-40 relative (a tolerance)."""
    with localcontext(_context()):
        expected = ratio ** (Decimal(365 * _SECONDS_PER_DAY) / Decimal(seconds)) - 1
        if not _within(actual, expected, TOL_ANNUAL):
            raise _fail(7, name, f"annualised {actual} vs independent {expected}")


def _annualised(name: str, ratio: Decimal, seconds: int) -> Decimal:
    with localcontext(_context()):
        d = Decimal(seconds) / _SECONDS_PER_DAY
        actual = (ratio.ln() * 365 / d).exp() - 1
    _c7_annualised(name, actual, ratio, seconds)
    return actual


def _series_metrics(name: str, k0: Decimal, rows: list[DailyRow]) -> dict[str, Any]:
    """Series [K0, rows' equity]: V_n, cumulative and annualised net return, MDD and its first 20% reach."""
    with localcontext(_context()):
        vn = rows[-1].equity
        seconds = (rows[-1].ref_time - rows[0].ref_time) // timedelta(seconds=1)
        out: dict[str, Any] = {"final_equity": vn, "duration_days": Decimal(seconds) / _SECONDS_PER_DAY,
                               "rows": len(rows), "first_ref": rows[0].ref_time, "last_ref": rows[-1].ref_time}
        annual: Any
        if vn <= 0:
            out["cumulative_net_return"] = _invalid(INVALID_FINAL)
            annual = _invalid(INVALID_FINAL)
        else:
            ratio = vn / k0
            out["cumulative_net_return"] = ratio - 1
            annual = _invalid(INVALID_DURATION) if seconds <= 0 else _annualised(name, ratio, seconds)
        out["annualised_net_return"] = annual
        if any(r.equity <= 0 for r in rows):
            mdd: Any = _invalid(INVALID_EQUITY)
            out["mdd_first_reach_time"] = _invalid(INVALID_EQUITY)
        else:
            rec = drawdown_record(k0, rows, MDD_REF)
            mdd = rec.points[-1].max_drawdown
            out["mdd_first_reach_time"] = rec.first_reach_time
        out.update(max_drawdown=mdd, mdd_ref=MDD_REF, mdd_labels=list(MDD_LABELS))
        out["observed_annual_vs_100pct"] = NOT_EVALUABLE if isinstance(annual, dict) else \
            (REACHED if annual >= ANNUAL_REF else NOT_REACHED)
        out["observed_mdd_vs_20pct"] = NOT_EVALUABLE if isinstance(mdd, dict) else \
            (REACHED if mdd >= MDD_REF else NOT_REACHED)
    return out


def _ledger_sha256(ledger: Ledger) -> str:
    doc = {"trades": [asdict(t) for t in ledger.trades], "unfilled": [asdict(u) for u in ledger.unfilled],
           "cancelled": [asdict(c) for c in ledger.cancelled], "daily": [asdict(d) for d in ledger.daily]}
    return _sha256(canonical_json(doc))


def _cell_report(run: _CellRun, k0: Decimal) -> dict[str, Any]:
    cell, led = run.plan.cell, run.ledger
    rows = led.daily
    out = _series_metrics(cell.name, k0, rows)
    labels: list[str] = []
    counts: dict[str, Any] = {"trades": len(led.trades), "unfilled": len(led.unfilled),
                              "cancelled": len(led.cancelled)}
    dust: dict[str, Any] = {"quantity": Decimal(0), "value": Decimal(0), "events": {}}
    with localcontext(_context()):
        totals = {"fee_total": sum((t.fee for t in led.trades), Decimal(0)),
                  "slippage_kappa_total": sum((t.slippage_cost for t in led.trades), Decimal(0)),
                  "impact_iota_total": sum((t.impact_cost for t in led.trades), Decimal(0))}
        b = run.constrained
        if b is not None:
            labels.extend(rule_labels(cell.rules))
            refused: dict[str, int] = {}
            for ro in b.refused:
                refused[ro.reason] = refused.get(ro.reason, 0) + 1
            counts.update(orders=len(b.orders), refused=refused,
                          refused_virtual=sum(1 for ro in b.refused if ro.virtual))
            events: dict[str, int] = {}
            for e in b.dust_events:
                events[e.kind] = events.get(e.kind, 0) + 1
            dust["events"] = events
            at_end = [e for e in b.dust_events if e.kind == DUST_AT_END]
            if b.dust_events:
                labels.append(ROUND_TRIPS_NOT_PAIRED_DUST)
            if at_end:
                labels.append(MODEL_VALUE_NOT_REALIZABLE)
                dust["quantity"], dust["value"] = at_end[-1].quantity, at_end[-1].value
            totals["buy_residual_cash_total"] = sum((o.residual_cash for o in b.orders if o.side == "buy"),
                                                    Decimal(0))
            totals["sell_remainder_total"] = sum((o.remainder for o in b.orders if o.side == "sell"), Decimal(0))
    out.update(engine=cell.engine, comparable_to_A0=cell.comparable_to_A0, costs=_costs_dict(cell.costs),
               order_rules=_rules_dict(cell.rules), labels=labels, counts=counts, dust=dust,
               final_cash=rows[-1].cash, final_quantity=rows[-1].quantity, cost_totals=totals,
               ledger_sha256=_ledger_sha256(led))
    return out


def _overlay_report(o: Overlay, ov: OpexOverlay, k0: Decimal) -> dict[str, Any]:
    last = ov.points[-1]
    out: dict[str, Any] = {"cell": o.cell, "opex_krw_per_month": ov.opex_krw_per_month, "opex_total": last.opex,
                           "opex_total_display": last.opex_display, "opex_days": last.days, "status": ov.status,
                           "first_nonpositive_time": ov.first_nonpositive_time}
    if ov.status == C_NONPOSITIVE:
        inv = _invalid(NONPOSITIVE_REASON)
        out.update(final_equity_c=inv, cumulative_net_return=inv, annualised_net_return=inv, max_drawdown=inv,
                   mdd_first_reach_time=inv, observed_annual_vs_100pct=NOT_EVALUABLE,
                   observed_mdd_vs_20pct=NOT_EVALUABLE, mdd_labels=list(MDD_LABELS))
        return out
    rows = [DailyRow(p.ref_time, Decimal(1), "opex_overlay", 0, Decimal(0), Decimal(0), p.equity_c, p.equity_c)
            for p in ov.points]
    metrics = _series_metrics(o.name, k0, rows)
    metrics["final_equity_c"] = metrics.pop("final_equity")
    out.update(metrics)
    return out


def _bh_section(runs: dict[str, _CellRun], k0: Decimal) -> dict[str, Any]:
    a, b = runs.get("A0"), runs.get("B0")
    if a is None or b is None or a.plan.cell.costs != b.plan.cell.costs or b.plan.cell.rules is None:
        na = {"status": "NOT_COMPUTED", "reason": "no_A0_B0_pair_with_equal_costs"}
        return {"BH-A": na, "BH-B": na}
    rows = a.ledger.daily
    return _buy_and_hold(rows[0], rows[-1], a.plan.cell.costs, b.plan.cell.rules, k0)


def _buy_and_hold(first: DailyRow, last: DailyRow, costs: CostModel, rules: OrderRules,
                  k0: Decimal) -> dict[str, Any]:
    """BH-A: costs.buy(K0, P0) -> costs.sell(q, Pn). BH-B: plan_buy -> plan_sell (refusal and dust shown).
    P0 / Pn are A0's first and last row prices; not comparable unless both are reference-time closes."""
    if first.price_source != "ref_close" or last.price_source != "ref_close":
        nc = {"status": "NOT_COMPARABLE", "reason": "price_source_not_ref_close",
              "p0_source": first.price_source, "pn_source": last.price_source}
        return {"BH-A": nc, "BH-B": nc}
    with localcontext(_context()):
        p0, pn = first.price, last.price
        common = {"p0": p0, "pn": pn, "p0_time": first.ref_time, "pn_time": last.ref_time}
        buy = costs.buy(k0, p0)
        sell = costs.sell(buy.quantity, pn)
        bha = {"status": "COMPUTED", **common, "quantity": buy.quantity, "final_value": sell.cash_in,
               "cumulative_net_return": sell.cash_in / k0 - 1, "fee_total": buy.fee + sell.fee,
               "slippage_kappa_total": buy.slippage_cost + sell.slippage_cost,
               "impact_iota_total": buy.impact_cost + sell.impact_cost}
        bp = plan_buy(k0, p0, costs, rules)
        bhb: dict[str, Any]
        if bp.leg is None:
            bhb = {"status": "COMPUTED", **common, "buy_refused": bp.refused, "sell_refused": None,
                   "quantity": Decimal(0), "final_cash": k0, "dust_quantity": Decimal(0), "dust_value": Decimal(0),
                   "final_value": k0, "cumulative_net_return": Decimal(0), "fee_total": Decimal(0),
                   "slippage_kappa_total": Decimal(0), "impact_iota_total": Decimal(0), "labels": []}
        else:
            sp = plan_sell(bp.quantity, pn, costs, rules)
            sell_leg = sp.leg
            cash = bp.residual_cash + (sell_leg.cash_in if sell_leg is not None else Decimal(0))
            dust_q = sp.remainder
            dust_v = dust_q * pn
            final = cash + dust_v
            bhb = {"status": "COMPUTED", **common, "buy_refused": None, "sell_refused": sp.refused,
                   "quantity": bp.quantity, "final_cash": cash, "dust_quantity": dust_q, "dust_value": dust_v,
                   "final_value": final, "cumulative_net_return": final / k0 - 1,
                   "fee_total": bp.leg.fee + (sell_leg.fee if sell_leg is not None else Decimal(0)),
                   "slippage_kappa_total": bp.leg.slippage_cost + (sell_leg.slippage_cost if sell_leg else Decimal(0)),
                   "impact_iota_total": bp.leg.impact_cost + (sell_leg.impact_cost if sell_leg else Decimal(0)),
                   "labels": [MODEL_VALUE_NOT_REALIZABLE] if dust_q > 0 else []}
    return {"BH-A": bha, "BH-B": bhb}
