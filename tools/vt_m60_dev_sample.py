"""VT-M60-01 development-sample run script (preregistration docs/research_vt_m60_preregistration.md,
"개발 표본 구현 확인 계획" 5 and 6). Implementation check only: no verdict.

Usage (from the repository root, committed clean code):
  python -I -B tools/vt_m60_dev_sample.py <pull_root> <out_root>

  pull_root  directory holding the two approved pulls (data/raw/upbit/candles_v06)
  out_root   new directory for this run (must not exist); bars/ and the result files are written there

Steps: preregistration hash -> code state (commit, clean tree) -> candles-verify and pull.json SHA-256 of the two
approved pulls (and nothing else) -> permit -> bar export (stored pages replayed, no network) -> load -> assert
that every bar ends at or before 2024-04-01 00:00 UTC -> quality Q2/Q3/Q4/Q7 (ECON-SCREEN LOCKED_SPEC
thresholds, 60-day VT-M60 warmup: vt_m60.quality_spec) -> backtest.vt_m60.run_dev_sample -> result files and
SHA256SUMS.txt. Any failed check stops the run before the next step; nothing is deleted or repaired.
Interpretation notes (decision price C_D, E0 measurement clock, pending fill at the next reference close):
docs/research_vt_m60_impl_notes.md.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))  # this checkout's code, not an installed copy from another worktree

import moneylab  # noqa: E402
from moneylab.backtest import vt_m60 as vt  # noqa: E402
from moneylab.backtest.bars_io import load_bars  # noqa: E402
from moneylab.backtest.code_state import classify_worktree, code_state_problems, parse_porcelain_z  # noqa: E402
from moneylab.backtest.econ_screen import PASS, bar_quality, pull_stage  # noqa: E402
from moneylab.domain.bars import utc_iso  # noqa: E402
from moneylab.providers.upbit.bar_export import econ_screen_pull_checks, export_bars  # noqa: E402
from moneylab.storage.atomic import atomic_write_bytes, sha256_file  # noqa: E402

assert Path(moneylab.__file__).resolve().is_relative_to(REPO / "src"), moneylab.__file__


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args], check=True, capture_output=True, text=True).stdout


def lf_sha256(data: bytes) -> str:
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def json_bytes(doc: Any) -> bytes:
    return (json.dumps(doc, sort_keys=True, indent=1, ensure_ascii=False, default=str) + "\n").encode("utf-8")


def stop(msg: str) -> None:
    print(f"STOP: {msg}", flush=True)
    raise SystemExit(2)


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

    checks: dict[str, dict[str, Any]] = {}
    pull_dirs: dict[str, Path] = {}
    for interval, dir_name, _sha in vt.APPROVED_PULLS:  # only the two approved pulls are opened
        pull_dirs[interval] = pull_root / dir_name
        checks[interval] = econ_screen_pull_checks(pull_dirs[interval], vt.DEV_END)
    stage = pull_stage(checks)
    if any(stage["Q1"][iv] != PASS or stage["Q6"][iv]["status"] != PASS for iv in ("day", "hour")):
        stop(f"pull checks failed: Q1 {stage['Q1']}, Q6 {stage['Q6']}")
    bars_root = out_root / "bars"
    try:
        permit = vt.issue_permit(checks, bars_root)
    except vt.VtError as exc:
        stop(str(exc))
    print("pulls verified, pull.json SHA-256 = approved values", flush=True)

    exports = {iv: export_bars(pull_dirs[iv], bars_root, real_permit=permit) for iv in ("day", "hour")}
    permit = permit.with_bars(exports["day"].bars_sha256, exports["hour"].bars_sha256)
    daily = load_bars(exports["day"].dir, real_permit=permit)
    hourly = load_bars(exports["hour"].dir, real_permit=permit)
    loaded: list[Any] = [daily, hourly]  # BarSeries (untyped slots)
    for s in loaded:
        assert max(b.end_utc for b in s.bars) <= vt.DEV_END, f"{s.interval} bars end after {vt.DEV_END}"
        assert max(b.start_utc for b in s.bars) < vt.DEV_END, f"{s.interval} bars start at or after {vt.DEV_END}"
        vt.require_dev_sample(s)
    print(f"loaded {len(daily)} daily / {len(hourly)} hourly bars, last end {daily.last_end} / {hourly.last_end}",
          flush=True)

    spec = vt.quality_spec()
    quality = bar_quality(daily, hourly, spec)
    quality["spec"] = {**spec.to_dict(), "sha256": spec.sha256(), "note": "LOCKED_SPEC thresholds, warmup 60 days"}
    assert quality["first_signal_day"] == utc_iso(vt.sample_days(daily)[0]), "quality window != VT-M60 window"
    if any(v != PASS for v in quality["required"].values()):
        atomic_write_bytes(out_root / "quality.json", json_bytes({"pull_stage": stage, "bars": quality}))
        stop(f"required quality checks failed: {quality['required']}")
    print(f"quality {quality['required']}", flush=True)

    result = vt.run_dev_sample(daily, hourly, permit=permit, progress=lambda m: print(m, flush=True))
    manifest = {"schema": vt.SCHEMA, "study_id": vt.STUDY_ID, "code_state": state,
                "prereg": {"path": vt.PREREG_PATH, "file_lf_sha256": prereg_file, "head_blob_sha256": prereg_blob},
                "pull_checks": checks, "exports": {iv: {"dir": str(e.dir), "bars": e.bars, "bars_sha256": e.bars_sha256}
                                                   for iv, e in exports.items()},
                "python": sys.version, "seconds": round(time.monotonic() - t0, 1)}
    files = {"manifest.json": json_bytes(manifest), "quality.json": json_bytes({"pull_stage": stage, "bars": quality}),
             "result.json": json_bytes(result)}
    for name, body in files.items():
        atomic_write_bytes(out_root / name, body)
    sums = "".join(f"{sha256_file(out_root / n)}  {n}\n" for n in sorted(files))
    atomic_write_bytes(out_root / "SHA256SUMS.txt", sums.encode("utf-8"))
    print(sums, end="")
    print(f"terminal runs not LIQUIDATED: {len(result['terminal_unliquidated'])}", flush=True)
    print(f"done in {manifest['seconds']} s: {out_root}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
