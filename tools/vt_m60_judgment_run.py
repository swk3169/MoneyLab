"""VT-M60-01 judgment run (preregistration docs/research_vt_m60_preregistration.md, "절차와 중단 조건" 6):
the one run on the validation window 2024-04-01 .. 2026-10-02 (UTC). Run approval and result viewing are separate.

Usage (from the repository root, committed clean code):
  python -I -B tools/vt_m60_judgment_run.py <pull_root> <out_root>

  pull_root  directory holding the four approved pulls (data/raw/upbit/candles_v06)
  out_root   new directory (must not exist, and no sibling may hold an earlier judgment result)

Order (no return is computed before step 6):
  1 the one-run marker is absent (STATE_DIR, below)
  2 preregistration hash, code state (commit, clean tree)
  3 candles-verify and pull.json SHA-256 of the two development pulls (APPROVED_PULLS, daily lookback) and the two
    step-5 pulls (JUDGMENT_PULLS); bar export (stored pages replayed, no network); load
  4 ECON-SCREEN-V06-03 Q1..Q7 on the step-5 pulls (Q5, volume and reached_earliest report only) and the boundary
    checks (quality window and both series start at 2024-04-01 00:00 UTC; development daily bars end there)
  5 daily series = development daily bars + step-5 daily bars, hourly series = step-5 hourly bars;
    backtest.vt_m60.judgment_preflight (the input checks the engine itself rejects on)
  6 claim the run (exclusive marker), then backtest.vt_m60.run_judgment
  7 result.json, quality.json, manifest.json, SHA256SUMS.txt (read-only), RUN_FINISHED.json

One-run guard (PR #74 reviews 1 and 2, BLOCKER-01, MAJOR-02): STATE_DIR = C:/MoneyLab-state/vt_m60_judgment, a
fixed directory outside every worktree and independent of pull_root and out_root. RUN_STARTED.json is published
there only after steps 1..5 have passed, and run_judgment follows directly. It is never removed by this script,
also not after a failure. The marker is written and synced to a temporary file and then published with an exclusive hard link, so a failed
write, sync or link leaves the run unused (review 3 MAJOR-02).
Recovery: a RUN_STARTED.json without RUN_FINISHED.json means the one run was used and its completion is
unconfirmed (interrupted, failed, or failed after some output files were written). Any output files stay as they
are and unopened until the separate viewing decision. The script never retries; any further step is a user
decision (preregistration: a retry needs a new preregistration).
Scope: the guarantee holds for this script run as documented on this Windows PC. A caller passing another
marker_root, a direct engine call, a non-Windows path reading, or removing the marker by hand is outside it.

Output discipline: this script prints no result (no return, drawdown, f* or verdict). It prints the steps, file
names, SHA-256 values and the run time only. Viewing the result is a separate user approval.
"""

from __future__ import annotations

import hashlib
import json
import os
import stat
import subprocess
import sys
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))  # this checkout's code, not an installed copy from another worktree

import moneylab  # noqa: E402
from moneylab.backtest import vt_m60 as vt  # noqa: E402
from moneylab.backtest.bars_io import load_bars  # noqa: E402
from moneylab.backtest.code_state import classify_worktree, code_state_problems, parse_porcelain_z  # noqa: E402
from moneylab.backtest.data import BarSeries, provenance_for  # noqa: E402
from moneylab.backtest.econ_screen import LOCKED_SPEC, PASS, bar_quality, pull_stage  # noqa: E402
from moneylab.domain.bars import utc_iso  # noqa: E402
from moneylab.providers.upbit.bar_export import econ_screen_pull_checks, export_bars  # noqa: E402
from moneylab.storage.atomic import atomic_write_bytes, sha256_file  # noqa: E402

assert Path(moneylab.__file__).resolve().is_relative_to(REPO / "src"), moneylab.__file__

RESULT_FILE = "result.json"
STATE_DIR = Path("C:/MoneyLab-state/vt_m60_judgment")  # study-wide; shared by every worktree on this PC
MARKER_STARTED = "RUN_STARTED.json"
MARKER_FINISHED = "RUN_FINISHED.json"
MARKER_NOTE = ("never removed; RUN_STARTED without RUN_FINISHED = the one run was used and its completion is "
               "unconfirmed; leave any output files unopened until the separate viewing decision")


class StopRun(RuntimeError):
    """A check failed; the message is printed as STOP."""


class RunClaimedError(StopRun):
    """The judgment run was already started (marker present)."""


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args], check=True, capture_output=True, text=True).stdout


def lf_sha256(data: bytes) -> str:
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def json_bytes(doc: Any) -> bytes:
    return (json.dumps(doc, sort_keys=True, indent=1, ensure_ascii=False, default=str) + "\n").encode("utf-8")


def make_read_only(path: Path) -> None:
    os.chmod(path, stat.S_IREAD)


# --- one-run marker ------------------------------------------------------------------------------------------

def check_unclaimed(marker_root: Path) -> None:
    if (Path(marker_root) / MARKER_STARTED).exists():
        raise RunClaimedError(f"the judgment run was already started: {Path(marker_root) / MARKER_STARTED}")


def _remove_temp(tmp: Path) -> str | None:
    """Best-effort removal of the temporary marker; returns the error text instead of raising."""
    try:
        os.remove(tmp)
    except FileNotFoundError:
        return None
    except OSError as exc:
        return f"{type(exc).__name__}: {exc}"
    return None


def claim_run(marker_root: Path, info: dict[str, Any]) -> tuple[Path, str | None]:
    """Publish RUN_STARTED.json atomically and exclusively (PR #74 review 3 MAJOR-02): the full marker is written
    and synced to a unique temporary file first, then hard-linked to RUN_STARTED.json. os.link fails if the name
    exists (RunClaimedError) and creates nothing on any other failure, so a write, flush, sync or link error
    leaves the run unclaimed (the OSError propagates). A successful link is the irreversible claim point: after it
    nothing raises or prints; a failure to remove the temporary name is returned as text, reported by the caller
    after the engine (reviews 4 and 5 MAJOR-02). Returns (marker path, cleanup problem or None). marker_root must
    already exist. The published marker is never removed."""
    marker_root = Path(marker_root)
    path = marker_root / MARKER_STARTED
    tmp = marker_root / f".{MARKER_STARTED}.{os.getpid()}.{uuid.uuid4().hex}.tmp"
    try:
        with open(tmp, "xb") as fh:
            fh.write(json_bytes(info))
            fh.flush()
            os.fsync(fh.fileno())
        os.link(tmp, path)
    except FileExistsError:
        _remove_temp(tmp)
        raise RunClaimedError(f"the judgment run was already started: {path}") from None
    except BaseException:
        _remove_temp(tmp)
        raise
    # claimed: from here on nothing may raise or print before the engine starts
    problem = _remove_temp(tmp)
    return path, (f"temporary marker {tmp.name} not removed ({problem}); the claim is valid" if problem else None)


def _note(message: str) -> None:
    """Print that can never raise (used only after the engine has returned)."""
    try:
        print(message, flush=True)
    except Exception:  # noqa: BLE001 - a broken stdout must not affect the run or its outputs
        pass


# --- checks without computing a return -----------------------------------------------------------------------

def judgment_quality(checks: dict[str, dict[str, Any]], daily: Any, hourly: Any) -> dict[str, Any]:
    """Q1..Q7 on the step-5 pulls; reached_earliest is report only (user decision 2026-12-20, step 5)."""
    stage = pull_stage(checks)
    spec = replace(LOCKED_SPEC, requested_end=vt.JUDGMENT_END, warmup_days=-2)  # G starts at the first pulled day
    bars = bar_quality(daily, hourly, spec)
    conditions = stage["collection"].get("conditions") or {}
    collection_required = {k: v for k, v in conditions.items() if k != "reached_earliest"}
    statuses = [*stage["Q1"].values(), *(stage["Q6"][iv]["status"] for iv in ("day", "hour")),
                *(bars[k]["status"] for k in ("Q2", "Q3", "Q4", "Q7"))]
    ok = all(s == PASS for s in statuses) and bool(collection_required) and all(collection_required.values())
    return {"pull_stage": stage, "bars": bars, "collection_required": collection_required,
            "reached_earliest_report_only": conditions.get("reached_earliest"), "required_all_pass": ok,
            "spec": {**spec.to_dict(), "sha256": spec.sha256()}}


def boundary_problems(quality_bars: dict[str, Any], dev_daily: Any, jdg_daily: Any, jdg_hourly: Any) -> list[str]:
    """The quality window and both step-5 series start exactly at 2024-04-01 00:00 UTC and the development daily
    bars end there (PR #74 review 1 MINOR-02). Empty list = all hold."""
    boundary = utc_iso(vt.DEV_END)
    out = []
    if quality_bars.get("d0") != boundary:
        out.append(f"quality d0 {quality_bars.get('d0')} != {boundary}")
    if quality_bars.get("g_start") != boundary:
        out.append(f"quality g_start {quality_bars.get('g_start')} != {boundary}")
    if max(b.start_utc for b in dev_daily.bars) != vt.DEV_END - vt.DAY:
        out.append("development daily bars do not end with the 2024-03-31 bar")
    if jdg_daily.first_start != vt.DEV_END:
        out.append(f"step-5 daily bars start {utc_iso(jdg_daily.first_start)}")
    if jdg_hourly.first_start != vt.DEV_END:
        out.append(f"step-5 hourly bars start {utc_iso(jdg_hourly.first_start)}")
    return out


@dataclass
class Prepared:
    daily: Any  # BarSeries (untyped slots)
    hourly: Any
    permit: Any
    quality: dict[str, Any]
    manifest: dict[str, Any] = field(default_factory=dict)


def prepare(pull_root: Path, out_root: Path, marker_root: Path) -> Prepared:
    """Steps 2..5: every check, no return computed. Raises StopRun on any failed check."""
    prereg_file = lf_sha256((REPO / vt.PREREG_PATH).read_bytes())
    prereg_blob = hashlib.sha256(subprocess.run(["git", "-C", str(REPO), "show", f"HEAD:{vt.PREREG_PATH}"],
                                                check=True, capture_output=True).stdout).hexdigest()
    if prereg_file != vt.PREREG_SHA256 or prereg_blob != vt.PREREG_SHA256:
        raise StopRun(f"preregistration hash mismatch: file {prereg_file}, HEAD blob {prereg_blob}")
    commit = git("rev-parse", "HEAD").strip()
    state = classify_worktree(commit, parse_porcelain_z(git("status", "--porcelain=v1", "-z", "--untracked-files=all")))
    problems = code_state_problems(state)
    if problems:
        raise StopRun(f"code is not committed and clean: {problems}")
    print(f"prereg ok, code {commit}", flush=True)

    dev_checks = {iv: econ_screen_pull_checks(pull_root / name, vt.DEV_END) for iv, name, _ in vt.APPROVED_PULLS}
    jdg_checks = {iv: econ_screen_pull_checks(pull_root / name, vt.JUDGMENT_END) for iv, name, _ in vt.JUDGMENT_PULLS}
    dev_bars_root, jdg_bars_root = out_root / "bars-dev", out_root / "bars-judgment"
    try:
        dev_permit = vt.issue_permit(dev_checks, dev_bars_root)
        jdg_permit = vt.issue_judgment_permit(jdg_checks, jdg_bars_root)
    except vt.VtError as exc:
        raise StopRun(str(exc)) from None
    print("four pulls verified, pull.json SHA-256 = approved values", flush=True)

    stage = pull_stage(jdg_checks)
    if any(stage["Q1"][iv] != PASS or stage["Q6"][iv]["status"] != PASS for iv in ("day", "hour")):
        raise StopRun(f"step-5 pull checks failed: Q1 {stage['Q1']}, Q6 {stage['Q6']}")
    dev_exp = {iv: export_bars(pull_root / name, dev_bars_root, real_permit=dev_permit)
               for iv, name, _ in vt.APPROVED_PULLS}
    jdg_exp = {iv: export_bars(pull_root / name, jdg_bars_root, real_permit=jdg_permit)
               for iv, name, _ in vt.JUDGMENT_PULLS}
    dev_permit = dev_permit.with_bars(dev_exp["day"].bars_sha256, dev_exp["hour"].bars_sha256)
    jdg_permit = jdg_permit.with_bars(jdg_exp["day"].bars_sha256, jdg_exp["hour"].bars_sha256)
    dev_daily = load_bars(dev_exp["day"].dir, real_permit=dev_permit)
    jdg_daily = load_bars(jdg_exp["day"].dir, real_permit=jdg_permit)
    jdg_hourly = load_bars(jdg_exp["hour"].dir, real_permit=jdg_permit)
    vt.require_dev_sample(dev_daily)
    for s in (jdg_daily, jdg_hourly):
        vt.require_sample_end(s, vt.JUDGMENT_END)

    quality = judgment_quality(jdg_checks, jdg_daily, jdg_hourly)
    bad_boundary = boundary_problems(quality["bars"], dev_daily, jdg_daily, jdg_hourly)
    if bad_boundary:
        quality["required_all_pass"] = False
        quality["boundary_problems"] = bad_boundary
    if not quality["required_all_pass"]:
        atomic_write_bytes(out_root / "quality.json", json_bytes(quality))
        raise StopRun("required quality or boundary checks not all PASS (see quality.json); no return computed")
    print("required quality checks PASS (Q1, Q2, Q3, Q4, Q6, Q7; Q5 and volume report only); boundaries ok",
          flush=True)

    day_bars = [*dev_daily.bars, *jdg_daily.bars]
    daily: Any = BarSeries.build(day_bars, provenance_for(
        day_bars, "real", f"VT-M60 judgment daily: {vt.APPROVED_PULLS[0][1]} + {vt.JUDGMENT_PULLS[0][1]}"))
    hourly: Any = jdg_hourly  # BarSeries (untyped slots)
    run_permit = vt.VtPermit(
        (*dev_permit.pulls, *jdg_permit.pulls), str(out_root),
        (("day", daily.provenance.bars_sha256), ("hour", hourly.provenance.bars_sha256)),
        requested_range=vt.JUDGMENT_RANGE)
    manifest = {"schema": vt.SCHEMA_JUDGMENT, "study_id": vt.STUDY_ID, "code_state": state,
                "prereg": {"path": vt.PREREG_PATH, "file_lf_sha256": prereg_file, "head_blob_sha256": prereg_blob},
                "pull_checks": {"development": dev_checks, "judgment": jdg_checks},
                "exports": {f"{grp}_{iv}": {"dir": str(e.dir), "bars": e.bars, "bars_sha256": e.bars_sha256}
                            for grp, exps in (("development", dev_exp), ("judgment", jdg_exp))
                            for iv, e in exps.items()},
                "run_inputs": {"daily_bars_sha256": daily.provenance.bars_sha256,
                               "hourly_bars_sha256": hourly.provenance.bars_sha256},
                "marker_root": str(marker_root), "python": sys.version}
    print(f"inputs: {len(daily)} daily bars ({utc_iso(daily.first_start)} .. {utc_iso(daily.last_end)}), "
          f"{len(hourly)} hourly bars ({utc_iso(hourly.first_start)} .. {utc_iso(hourly.last_end)})", flush=True)
    return Prepared(daily, hourly, run_permit, quality, manifest)


# --- the one run ---------------------------------------------------------------------------------------------

def execute(prep: Prepared, out_root: Path, marker_root: Path,
            engine: Callable[..., dict[str, Any]] | None = None) -> dict[str, str]:
    """Steps 5 (engine preflight), 6 and 7. Returns {file name: SHA-256}. Prints no result."""
    t0 = time.monotonic()
    try:
        vt.judgment_preflight(prep.daily, prep.hourly, prep.permit)
    except (ValueError, vt.VtError) as exc:  # VtError, DataIntegrityError, LookAheadError
        raise StopRun(f"engine preflight failed: {exc}") from None
    marker_root = Path(marker_root)
    marker_root.mkdir(parents=True, exist_ok=True)
    out_root.mkdir(parents=True, exist_ok=True)
    check_unclaimed(marker_root)
    info: dict[str, Any] = {"study_id": vt.STUDY_ID, "status": "STARTED", "out_root": str(out_root),
            "code_commit": (prep.manifest.get("code_state") or {}).get("commit"),
            "prereg": prep.manifest.get("prereg"), "pulls": [list(p) for p in getattr(prep.permit, "pulls", ())],
            "run_inputs": {"daily_bars_sha256": prep.daily.provenance.bars_sha256,
                           "hourly_bars_sha256": prep.hourly.provenance.bars_sha256},
            "note": MARKER_NOTE}
    try:
        started, cleanup_problem = claim_run(marker_root, info)
    except OSError as exc:  # raised only before publication: the run is still available
        raise StopRun(f"claiming the run failed before publication ({exc}); the run was not used") from None
    result = (engine or vt.run_judgment)(prep.daily, prep.hourly, permit=prep.permit)
    if cleanup_problem:
        _note(f"warning: {cleanup_problem}")
    _note(f"run claimed and computed: {started}")
    manifest = {**prep.manifest, "seconds_run": round(time.monotonic() - t0, 1)}
    files = {"manifest.json": json_bytes(manifest), "quality.json": json_bytes(prep.quality),
             RESULT_FILE: json_bytes(result)}
    for name, body in files.items():
        atomic_write_bytes(out_root / name, body)
    sums = {n: sha256_file(out_root / n) for n in sorted(files)}
    atomic_write_bytes(out_root / "SHA256SUMS.txt", "".join(f"{h}  {n}\n" for n, h in sums.items()).encode("utf-8"))
    sums["SHA256SUMS.txt"] = sha256_file(out_root / "SHA256SUMS.txt")
    for name in sums:
        make_read_only(out_root / name)
    make_read_only(started)
    finished = marker_root / MARKER_FINISHED
    if finished.exists():
        raise StopRun(f"{finished} already exists")
    atomic_write_bytes(finished, json_bytes({"study_id": vt.STUDY_ID, "status": "FINISHED",
                                             "out_root": str(out_root), "sha256": sums}))
    make_read_only(finished)
    return sums


def main(argv: list[str], marker_root: Path | None = None) -> int:
    """marker_root None = STATE_DIR (looked up at call time); never derived from pull_root or out_root."""
    if len(argv) != 2:
        print(__doc__)
        return 2
    marker_root = STATE_DIR if marker_root is None else marker_root
    pull_root, out_root = Path(argv[0]).resolve(), Path(argv[1]).resolve()
    t0 = time.monotonic()
    try:
        check_unclaimed(marker_root)
        if out_root.exists():
            raise StopRun(f"{out_root} already exists")
        if out_root.parent.exists():
            earlier = sorted(str(p) for p in out_root.parent.glob(f"*/{RESULT_FILE}"))
            if earlier:
                raise StopRun(f"a judgment result already exists: {earlier} (the judgment runs once)")
        prep = prepare(pull_root, out_root, marker_root)
        sums = execute(prep, out_root, marker_root)
    except StopRun as exc:
        print(f"STOP: {exc}", flush=True)
        return 2
    for name, h in sums.items():
        print(f"{h}  {name}", flush=True)
    print(f"done in {round(time.monotonic() - t0, 1)} s: {out_root} "
          "(result not printed; viewing needs separate approval)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
