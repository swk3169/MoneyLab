"""VT-M60-01 judgment run (preregistration docs/research_vt_m60_preregistration.md, "절차와 중단 조건" 6):
the one run on the validation window 2024-04-01 .. 2026-10-02 (UTC). Run approval and result viewing are separate.

Usage (from the repository root, committed clean code):
  python -I -B tools/vt_m60_judgment_run.py <pull_root> <out_root>

  pull_root  directory holding the four approved pulls (data/raw/upbit/candles_v06)
  out_root   new directory (must not exist, and no sibling may hold an earlier judgment result)

One-run guard (PR #74 review 1 BLOCKER-01): before run_judgment is entered, the marker
<data>/processed/vt_m60_judgment/RUN_STARTED.json is created exclusively (pull_root must be
<data>/raw/upbit/candles_v06, so the marker does not depend on out_root). It is never removed, also not after a
failure: an existing marker stops every later attempt, including concurrent ones and an interrupted run. A
finished run adds RUN_FINISHED.json with the output hashes.

Steps: preregistration hash -> code state (commit, clean tree) -> candles-verify and pull.json SHA-256 of the two
development pulls (APPROVED_PULLS, daily lookback) and the two step-5 pulls (JUDGMENT_PULLS) -> ECON-SCREEN-V06-03
Q1..Q7 on the step-5 pulls (as in tools/vt_m60_judgment_quality.py; a failed required check stops before any
return is computed) -> bar export (stored pages replayed, no network) -> daily series = development daily bars +
step-5 daily bars, hourly series = step-5 hourly bars -> every bar ends by 2026-10-03 00:00 UTC ->
backtest.vt_m60.run_judgment -> result.json, quality.json, manifest.json, SHA256SUMS.txt, made read-only.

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
from dataclasses import replace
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
PULL_ROOT_TAIL = ("data", "raw", "upbit", "candles_v06")
MARKER_DIR = ("processed", "vt_m60_judgment")
MARKER_STARTED = "RUN_STARTED.json"
MARKER_FINISHED = "RUN_FINISHED.json"


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args], check=True, capture_output=True, text=True).stdout


def lf_sha256(data: bytes) -> str:
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def json_bytes(doc: Any) -> bytes:
    return (json.dumps(doc, sort_keys=True, indent=1, ensure_ascii=False, default=str) + "\n").encode("utf-8")


def stop(msg: str) -> None:
    print(f"STOP: {msg}", flush=True)
    raise SystemExit(2)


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


def make_read_only(path: Path) -> None:
    os.chmod(path, stat.S_IREAD)


class RunClaimedError(RuntimeError):
    """The judgment run was already started (marker present)."""


def marker_dir(pull_root: Path) -> Path:
    """<data>/processed/vt_m60_judgment for pull_root = <data>/raw/upbit/candles_v06 (fixed, not from out_root)."""
    pull_root = Path(pull_root).resolve()
    if tuple(p.lower() for p in pull_root.parts[-4:]) != PULL_ROOT_TAIL:
        raise RunClaimedError(f"pull_root must end with {'/'.join(PULL_ROOT_TAIL)}: {pull_root}")
    return pull_root.parents[2].joinpath(*MARKER_DIR)


def claim_run(marker_root: Path, info: dict[str, Any]) -> Path:
    """Create RUN_STARTED.json exclusively (open mode "xb"); raise RunClaimedError if it exists. Never removed."""
    marker_root.mkdir(parents=True, exist_ok=True)
    path = marker_root / MARKER_STARTED
    try:
        with open(path, "xb") as fh:
            fh.write(json_bytes(info))
            fh.flush()
            os.fsync(fh.fileno())
    except FileExistsError:
        raise RunClaimedError(f"the judgment run was already started: {path}") from None
    make_read_only(path)
    return path


def check_unclaimed(marker_root: Path) -> None:
    if (marker_root / MARKER_STARTED).exists():
        raise RunClaimedError(f"the judgment run was already started: {marker_root / MARKER_STARTED}")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    pull_root, out_root = Path(argv[0]).resolve(), Path(argv[1]).resolve()
    try:
        markers = marker_dir(pull_root)
        check_unclaimed(markers)
    except RunClaimedError as exc:
        stop(str(exc))
    if out_root.exists():
        stop(f"{out_root} already exists")
    if out_root.parent.exists():
        earlier = sorted(str(p) for p in out_root.parent.glob(f"*/{RESULT_FILE}"))
        if earlier:
            stop(f"a judgment result already exists: {earlier} (the judgment runs once)")
    t0 = time.monotonic()

    prereg_file = lf_sha256((REPO / vt.PREREG_PATH).read_bytes())
    prereg_blob = hashlib.sha256(subprocess.run(["git", "-C", str(REPO), "show", f"HEAD:{vt.PREREG_PATH}"],
                                                check=True, capture_output=True).stdout).hexdigest()
    if prereg_file != vt.PREREG_SHA256 or prereg_blob != vt.PREREG_SHA256:
        stop(f"preregistration hash mismatch: file {prereg_file}, HEAD blob {prereg_blob}")
    commit = git("rev-parse", "HEAD").strip()
    state = classify_worktree(commit, parse_porcelain_z(git("status", "--porcelain=v1", "-z", "--untracked-files=all")))
    problems = code_state_problems(state)
    if problems:
        stop(f"code is not committed and clean: {problems}")
    print(f"prereg ok, code {commit}", flush=True)

    dev_checks = {iv: econ_screen_pull_checks(pull_root / name, vt.DEV_END) for iv, name, _ in vt.APPROVED_PULLS}
    jdg_checks = {iv: econ_screen_pull_checks(pull_root / name, vt.JUDGMENT_END) for iv, name, _ in vt.JUDGMENT_PULLS}
    dev_bars_root, jdg_bars_root = out_root / "bars-dev", out_root / "bars-judgment"
    try:
        dev_permit = vt.issue_permit(dev_checks, dev_bars_root)
        jdg_permit = vt.issue_judgment_permit(jdg_checks, jdg_bars_root)
    except vt.VtError as exc:
        stop(str(exc))
    print("four pulls verified, pull.json SHA-256 = approved values", flush=True)

    stage = pull_stage(jdg_checks)
    if any(stage["Q1"][iv] != PASS or stage["Q6"][iv]["status"] != PASS for iv in ("day", "hour")):
        stop(f"step-5 pull checks failed: Q1 {stage['Q1']}, Q6 {stage['Q6']}")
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
    # the quality window and both series start exactly at the validation start (review 1 MINOR-02)
    boundary = utc_iso(vt.DEV_END)
    if quality["bars"]["d0"] != boundary or quality["bars"]["g_start"] != boundary:
        quality["required_all_pass"] = False
        quality["window_start_error"] = {"d0": quality["bars"]["d0"], "g_start": quality["bars"]["g_start"]}
    if not quality["required_all_pass"]:
        atomic_write_bytes(out_root / "quality.json", json_bytes(quality))
        stop("required quality checks not all PASS (see quality.json); no return computed")
    print("required quality checks PASS (Q1, Q2, Q3, Q4, Q6, Q7; Q5 and volume report only)", flush=True)

    jdg_first = min(b.start_utc for b in jdg_daily.bars)
    dev_last = max(b.start_utc for b in dev_daily.bars)
    if not (dev_last == vt.DEV_END - vt.DAY and jdg_first == vt.DEV_END and jdg_hourly.first_start == vt.DEV_END):
        stop("development and step-5 bars do not meet exactly at 2024-04-01 00:00 UTC")
    day_bars = [*dev_daily.bars, *jdg_daily.bars]
    daily: Any = BarSeries.build(day_bars, provenance_for(
        day_bars, "real", f"VT-M60 judgment daily: {vt.APPROVED_PULLS[0][1]} + {vt.JUDGMENT_PULLS[0][1]}"))
    hourly: Any = jdg_hourly  # BarSeries (untyped slots)
    for s in (daily, hourly):
        vt.require_sample_end(s, vt.JUDGMENT_END)
    run_permit = vt.VtPermit(
        (*dev_permit.pulls, *jdg_permit.pulls), str(out_root),
        (("day", daily.provenance.bars_sha256), ("hour", hourly.provenance.bars_sha256)),
        requested_range=vt.JUDGMENT_RANGE)
    print(f"inputs: {len(daily)} daily bars ({utc_iso(daily.first_start)} .. {utc_iso(daily.last_end)}), "
          f"{len(hourly)} hourly bars ({utc_iso(hourly.first_start)} .. {utc_iso(hourly.last_end)}); running",
          flush=True)

    try:
        started = claim_run(markers, {
            "study_id": vt.STUDY_ID, "status": "STARTED", "code_commit": commit, "out_root": str(out_root),
            "prereg_sha256": prereg_blob, "pulls": [list(p) for p in run_permit.pulls],
            "run_inputs": {"daily_bars_sha256": daily.provenance.bars_sha256,
                           "hourly_bars_sha256": hourly.provenance.bars_sha256},
            "note": "never removed; an existing marker stops every later judgment run"})
    except RunClaimedError as exc:
        stop(str(exc))
    print(f"run claimed: {started}", flush=True)
    result = vt.run_judgment(daily, hourly, permit=run_permit)
    manifest = {"schema": vt.SCHEMA_JUDGMENT, "study_id": vt.STUDY_ID, "code_state": state,
                "prereg": {"path": vt.PREREG_PATH, "file_lf_sha256": prereg_file, "head_blob_sha256": prereg_blob},
                "pull_checks": {"development": dev_checks, "judgment": jdg_checks},
                "exports": {f"{grp}_{iv}": {"dir": str(e.dir), "bars": e.bars, "bars_sha256": e.bars_sha256}
                            for grp, exps in (("development", dev_exp), ("judgment", jdg_exp))
                            for iv, e in exps.items()},
                "run_inputs": {"daily_bars_sha256": daily.provenance.bars_sha256,
                               "hourly_bars_sha256": hourly.provenance.bars_sha256},
                "python": sys.version, "seconds": round(time.monotonic() - t0, 1)}
    files = {"manifest.json": json_bytes(manifest), "quality.json": json_bytes(quality),
             RESULT_FILE: json_bytes(result)}
    for name, body in files.items():
        atomic_write_bytes(out_root / name, body)
    sums = "".join(f"{sha256_file(out_root / n)}  {n}\n" for n in sorted(files))
    atomic_write_bytes(out_root / "SHA256SUMS.txt", sums.encode("utf-8"))
    for name in (*files, "SHA256SUMS.txt"):
        make_read_only(out_root / name)
    finished = markers / MARKER_FINISHED
    with open(finished, "xb") as fh:
        fh.write(json_bytes({"study_id": vt.STUDY_ID, "status": "FINISHED", "out_root": str(out_root),
                             "sha256": {n: sha256_file(out_root / n) for n in (*sorted(files), "SHA256SUMS.txt")}}))
    make_read_only(finished)
    print(sums, end="")
    print(f"done in {manifest['seconds']} s: {out_root} (result not printed; viewing needs separate approval)",
          flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
