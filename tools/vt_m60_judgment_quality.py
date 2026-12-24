"""VT-M60-01 judgment-period data check (preregistration docs/research_vt_m60_preregistration.md, "진행 순서" 5):
data collection and quality check of the validation window 2024-04-01 .. 2026-10-02 (UTC) only.

Usage (from the repository root, committed clean code):
  python -I -B tools/vt_m60_judgment_quality.py <pull_root> <out_root>

  pull_root  directory holding the two judgment-window pulls (data/raw/upbit/candles_v06)
  out_root   new directory (must not exist); bars/, quality.json, manifest.json and SHA256SUMS.txt go there

What it does: preregistration hash -> code state (commit, clean tree) -> candles-verify and pull.json SHA-256 of the
two judgment-window pulls named below (and nothing else) -> no stored candle at or after 2026-10-03 00:00 UTC ->
bar export (stored pages replayed, no network) -> load -> ECON-SCREEN-V06-03 Q1..Q7 with the LOCKED_SPEC
thresholds (price checks required; volume aggregation and Q5 report only). Of the pull-collection conditions,
reached_earliest (pull reaches the start of the exchange history) is report only for this windowed pull.

What it never does: compute a return, run a strategy or benchmark, or print a price. The only outputs are check
statuses, counts and timestamps. A failed required check is reported as STOP; nothing is deleted or repaired.

Window note: Q2/Q3/Q7 cover [2024-04-01, 2026-10-03). Q4 counts every missing run in that window (warmup set so
that G starts at the first pulled day), because in the judgment run the signal lookback comes from the earlier
approved pulls and the whole window is evaluated. The screen's own five-year evaluation-period condition
(LOCKED_SPEC min_eval_days) belongs to ECON-SCREEN and is reported but not used here; VT-M60 has its own
NOT_EVALUABLE rules, applied in the judgment run.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))  # this checkout's code, not an installed copy from another worktree

import moneylab  # noqa: E402
from moneylab.backtest import vt_m60 as vt  # noqa: E402
from moneylab.backtest.bars_io import load_bars  # noqa: E402
from moneylab.backtest.code_state import classify_worktree, code_state_problems, parse_porcelain_z  # noqa: E402
from moneylab.backtest.econ_screen import LOCKED_SPEC, PASS, bar_quality, pull_stage  # noqa: E402
from moneylab.domain.bars import utc_iso  # noqa: E402
from moneylab.providers.upbit.bar_export import econ_screen_pull_checks, export_bars  # noqa: E402
from moneylab.storage.atomic import atomic_write_bytes, sha256_file  # noqa: E402

assert Path(moneylab.__file__).resolve().is_relative_to(REPO / "src"), moneylab.__file__

JUDGMENT_START = datetime(2024, 4, 1, tzinfo=UTC)
JUDGMENT_END = datetime(2026, 10, 3, tzinfo=UTC)  # exclusive; the excluded window starts here
JUDGMENT_RANGE = ("2024-04-01T00:00:00Z", "2026-10-03T00:00:00Z")
# The two live pulls of 2026-12-20 approved by the user for step 5 (pull.json SHA-256 as saved).
JUDGMENT_PULLS: tuple[tuple[str, str, str], ...] = (
    ("day", "day_KRW-BTC_20261220T064540785397Z", "707b08ae0ee9d7d8ebaebcbcccd5a102bf6f34d805e37daf7dc29c3cb4be693d"),
    ("hour", "hour_KRW-BTC_20261220T064552120947Z", "10fc0e9454a72459e2146894e33c0f3ac30b89f08c2859f91f003a849044b1b7"),
)
REQUIRED = ("Q1", "Q2", "Q3", "Q4", "Q6", "Q7")


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args], check=True, capture_output=True, text=True).stdout


def lf_sha256(data: bytes) -> str:
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def json_bytes(doc: Any) -> bytes:
    return (json.dumps(doc, sort_keys=True, indent=1, ensure_ascii=False, default=str) + "\n").encode("utf-8")


def stop(msg: str) -> None:
    print(f"STOP: {msg}", flush=True)
    raise SystemExit(2)


def judgment_permit(checks: dict[str, dict[str, Any]], out_root: Path) -> vt.VtPermit:
    """VtPermit for the two judgment-window pulls (consistency check, not a security boundary)."""
    pulls = []
    for interval, dir_name, sha in JUDGMENT_PULLS:
        c = checks[interval]
        if c.get("pull_dir_name") != dir_name or c.get("pull_json_sha256") != sha:
            stop(f"{interval} pull is not the approved {dir_name} / pull.json SHA-256")
        if c.get("verify_ok") is not True:
            stop(f"{interval} pull does not pass candles-verify: {c.get('verify_problems')}")
        if (c.get("interval"), c.get("provenance"), c.get("market")) != (interval, "real", vt.MARKET):
            stop(f"{interval} pull is not a real {vt.MARKET} {interval} pull")
        if (c.get("requested_start"), c.get("requested_end")) != JUDGMENT_RANGE:
            stop(f"{interval} pull range differs from {JUDGMENT_RANGE}")
        if c.get("at_or_after_requested_end") != 0:
            stop(f"{interval} pull stores candles at or after {JUDGMENT_RANGE[1]} (excluded window)")
        pulls.append((interval, str(c.get("pull_id")), sha))
    return vt.VtPermit(tuple(pulls), str(out_root.resolve()), requested_range=JUDGMENT_RANGE)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    pull_root, out_root = Path(argv[0]).resolve(), Path(argv[1]).resolve()
    if out_root.exists():
        stop(f"{out_root} already exists")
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

    checks = {iv: econ_screen_pull_checks(pull_root / name, JUDGMENT_END) for iv, name, _sha in JUDGMENT_PULLS}
    stage = pull_stage(checks)
    bars_root = out_root / "bars"
    permit = judgment_permit(checks, bars_root)
    print("pulls verified, pull.json SHA-256 = approved values, nothing at or after 2026-10-03", flush=True)

    quality: dict[str, Any] | None = None
    exports: dict[str, Any] = {}
    if all(stage["Q1"][iv] == PASS and stage["Q6"][iv]["status"] == PASS for iv in ("day", "hour")):
        for iv, dir_name, _sha in JUDGMENT_PULLS:
            exports[iv] = export_bars(pull_root / dir_name, bars_root, real_permit=permit)
        permit = permit.with_bars(exports["day"].bars_sha256, exports["hour"].bars_sha256)
        daily = load_bars(exports["day"].dir, real_permit=permit)
        hourly = load_bars(exports["hour"].dir, real_permit=permit)
        loaded: list[Any] = [daily, hourly]  # BarSeries (untyped slots)
        for s in loaded:
            assert s.first_start >= JUDGMENT_START, f"{s.interval} bars start before {JUDGMENT_START}"
            assert max(b.end_utc for b in s.bars) <= JUDGMENT_END, f"{s.interval} bars end after {JUDGMENT_END}"
        spec = replace(LOCKED_SPEC, requested_end=JUDGMENT_END, warmup_days=-2)  # G starts at the first pulled day
        quality = bar_quality(daily, hourly, spec)
        assert quality["g_start"] == utc_iso(JUDGMENT_START), quality["g_start"]
        quality["spec"] = {**spec.to_dict(), "sha256": spec.sha256(),
                           "note": "LOCKED_SPEC thresholds; window = judgment pulls; Q4 over the whole window"}
        quality["evaluation_period"]["used"] = False
        quality["evaluation_period"]["note"] = "ECON-SCREEN five-year condition, not a VT-M60 rule; report only"
        print(f"loaded {len(daily)} daily / {len(hourly)} hourly bars: daily {utc_iso(daily.first_start)} .. "
              f"{utc_iso(daily.last_end)}, hourly {utc_iso(hourly.first_start)} .. {utc_iso(hourly.last_end)}",
              flush=True)

    summary = {"Q1": stage["Q1"], "Q6": {iv: stage["Q6"][iv]["status"] for iv in ("day", "hour")},
               "collection": stage["collection"].get("status")}
    if quality is not None:
        summary.update({k: quality[k]["status"] for k in ("Q2", "Q3", "Q4", "Q7")})
    statuses = [*stage["Q1"].values(), *summary["Q6"].values()]
    statuses += [summary.get(k, "NOT_EVALUATED") for k in ("Q2", "Q3", "Q4", "Q7")]
    # reached_earliest asks whether a pull goes back to the start of the exchange history. A judgment-window
    # pull starts at 2024-04-01 by design and can never meet it, so it is reported only (user decision,
    # 2026-12-20, made after the first run showed Q1..Q7 PASS and before any return was computed). The other
    # collection conditions stay required.
    conditions = stage["collection"].get("conditions") or {}
    collection_required = {k: v for k, v in conditions.items() if k != "reached_earliest"}
    summary["collection_required"] = collection_required
    summary["reached_earliest_report_only"] = conditions.get("reached_earliest")
    collection_ok = bool(collection_required) and all(collection_required.values())
    required_all_pass = all(s == PASS for s in statuses) and collection_ok

    manifest = {"schema": vt.SCHEMA, "study_id": vt.STUDY_ID, "step": "judgment-window data quality (step 5)",
                "code_state": state,
                "prereg": {"path": vt.PREREG_PATH, "file_lf_sha256": prereg_file, "head_blob_sha256": prereg_blob},
                "judgment_range": list(JUDGMENT_RANGE), "pull_checks": checks,
                "exports": {iv: {"dir": str(e.dir), "bars": e.bars, "bars_sha256": e.bars_sha256}
                            for iv, e in exports.items()},
                "no_returns_computed": True, "python": sys.version, "seconds": round(time.monotonic() - t0, 1)}
    files = {"manifest.json": json_bytes(manifest),
             "quality.json": json_bytes({"pull_stage": stage, "bars": quality, "summary": summary,
                                         "required": list(REQUIRED), "required_all_pass": required_all_pass})}
    for name, body in files.items():
        atomic_write_bytes(out_root / name, body)
    sums = "".join(f"{sha256_file(out_root / n)}  {n}\n" for n in sorted(files))
    atomic_write_bytes(out_root / "SHA256SUMS.txt", sums.encode("utf-8"))
    print(f"summary {summary}", flush=True)
    print(sums, end="")
    if not required_all_pass:
        stop(f"required quality checks not all PASS: {summary}")
    print(f"required checks all PASS; done in {manifest['seconds']} s: {out_root}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
