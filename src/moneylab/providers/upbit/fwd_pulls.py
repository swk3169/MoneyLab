"""ECON-FWD-M20 provider side (Work Order docs/tasks/ECON-FWD-M20-IMPL, D3, D6, D7, D9): what a stored candle pull
says about a collection attempt, the file snapshot that fixes it, the integrity recheck, the scan for unrecorded
pulls, and the prepare / run / integrity steps that read pulls and export bars.

Read-only on every pull and offline: the pulls are files written earlier by `candles-pull`; nothing here sends a
request. Study logic (states, quality, permit, computation, labels) is in backtest/econ_fwd.py; git and the
command line are in cli.py. Hashes come from storage.atomic.sha256_file and econ_fwd.sha256_bytes.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from moneylab.backtest import econ_fwd as ef
from moneylab.backtest import econ_screen
from moneylab.backtest.bars_io import load_bars
from moneylab.backtest.data import DataIntegrityError
from moneylab.backtest.settings import settings_hashes
from moneylab.providers.upbit.bar_export import BarExportError, econ_screen_pull_checks, export_bars
from moneylab.providers.upbit.candle_store import PULL_FILE, verify_candle_pull
from moneylab.storage.atomic import sha256_file

PULL_CHECK_KEYS = ("verify_ok", "verify_problems", "status", "pull_id", "pull_json_sha256", "provenance", "market",
                   "interval", "requested_start", "requested_end", "reached_earliest", "first_start", "last_start",
                   "duplicates_conflicting", "invalid", "duplicates_identical", "excluded_out_of_range", "warnings",
                   "at_or_after_requested_end")
INTEGRITY_BEFORE_RUN = "integrity_before_run"


class FwdPullError(ef.EconFwdError):
    """A pull or a prepare / run directory cannot be used."""


# --- snapshot and pull record -----------------------------------------------------------------------------

def snapshot(pull_dir: Path) -> dict[str, str]:
    """{relative POSIX path: SHA-256} of every file under the pull directory."""
    pull_dir = Path(pull_dir)
    return {p.relative_to(pull_dir).as_posix(): sha256_file(p) for p in sorted(pull_dir.rglob("*")) if p.is_file()}


def snapshot_sha256(snap: dict[str, str]) -> str:
    return ef.sha256_bytes(econ_screen.json_bytes(snap))


def pull_checks(pull_dir: Path, dates: ef.StudyDates) -> dict[str, Any]:
    """econ_screen_pull_checks at requested_end = L+3, without the machine-dependent path keys."""
    c = econ_screen_pull_checks(Path(pull_dir), dates.g_end)
    return {k: c.get(k) for k in PULL_CHECK_KEYS} | ({"read_error": c["read_error"]} if "read_error" in c else {})


def _read_json(path: Path) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None


def _int_or_none(v: Any) -> int | None:
    return v if isinstance(v, int) and not isinstance(v, bool) else None


def _str_or_none(v: Any) -> str | None:
    return v if isinstance(v, str) else None


def _time_or_none(v: Any) -> str | None:
    """D15 time string, or None when the value is absent or cannot be interpreted (state UNVERIFIED)."""
    t = ef.parse_utc(v)
    return ef.iso_us(t) if t is not None else None


def pull_record(pull_dir: Path, dates: ef.StudyDates) -> dict[str, Any]:
    """The `pull` object of a result record: the pull's own statements and what the files show."""
    pull_dir = Path(pull_dir)
    if not (pull_dir / PULL_FILE).is_file():
        raise FwdPullError(f"{pull_dir} has no {PULL_FILE}")
    loaded = _read_json(pull_dir / PULL_FILE)
    doc: dict[str, Any] = loaded if isinstance(loaded, dict) else {}
    raw_settings = doc.get("settings")
    settings: dict[str, Any] = raw_settings if isinstance(raw_settings, dict) else {}
    pages = doc.get("pages") if isinstance(doc.get("pages"), list) else None
    pages_dir = pull_dir / "pages"
    names = [p.name for p in pages_dir.iterdir()] if pages_dir.is_dir() else []
    metas = sorted(n for n in names if n.endswith(".meta.json"))
    bodies = sorted(n for n in names if n.endswith(".json") and not n.endswith(".meta.json"))
    meta0 = _read_json(pages_dir / "0000.meta.json") if "0000.meta.json" in metas else None
    received0 = server0 = ref0 = None
    if isinstance(meta0, dict):
        received0 = ef.parse_utc(meta0.get("received_utc"))
        server0 = ef.parse_utc(meta0.get("server_date"))
        if received0 is not None:
            ref0 = min(received0, server0) if server0 is not None else received0
    rep = verify_candle_pull(pull_dir)
    snap = snapshot(pull_dir)
    status = _str_or_none(doc.get("status"))
    met = (ref0 >= dates.required_utc) if (status == "complete" and ref0 is not None) else None
    return {
        "dir": str(pull_dir.resolve()), "dir_name": pull_dir.name,
        "pull_id": doc["pull_id"] if isinstance(doc.get("pull_id"), str) else "",
        "pull_json_sha256": sha256_file(pull_dir / PULL_FILE),
        "created_utc": _time_or_none(doc.get("created_utc")), "status": status,
        "market": _str_or_none(doc.get("market")), "interval": _str_or_none(doc.get("interval")),
        "requested_start": _time_or_none(doc.get("requested_start")),
        "requested_end": _time_or_none(doc.get("requested_end")),
        "settings_max_pages": _int_or_none(settings.get("max_pages")),
        "settings_page_count": _int_or_none(settings.get("page_count")),
        "pages_received": len(pages) if pages is not None else None,
        "page_files": len(bodies), "page_meta_files": len(metas),
        "snapshot": snap, "snapshot_sha256": snapshot_sha256(snap),
        "verify": {"ok": rep.ok, "problems": list(rep.problems)},
        "pull_checks": pull_checks(pull_dir, dates),
        "confirmation": {"page0_received_utc": ef.iso_us(received0) if received0 else None,
                         "page0_server_date": ef.iso_us(server0) if server0 else None,
                         "page0_reference_utc": ef.iso_us(ref0) if ref0 else None,
                         "required_utc": ef.iso_us(dates.required_utc), "met": met},
    }


def recheck(fixed_doc: dict[str, Any], dates: ef.StudyDates) -> list[str]:
    """D6: the fixed pull's files, pull.json, verification and pull checks still equal the fixed record."""
    problems = []
    pull_dir = Path(str(fixed_doc.get("pull_dir")))
    if not pull_dir.is_dir():
        return [f"{pull_dir} is missing"]
    snap = snapshot(pull_dir)
    if snap != fixed_doc.get("snapshot") or snapshot_sha256(snap) != fixed_doc.get("snapshot_sha256"):
        problems.append("file snapshot differs")
    if not (pull_dir / PULL_FILE).is_file() or sha256_file(pull_dir / PULL_FILE) != fixed_doc.get("pull_json_sha256"):
        problems.append("pull.json SHA-256 differs")
    if not verify_candle_pull(pull_dir).ok:
        problems.append("candles verification fails")
    recorded = fixed_doc.get("pull_checks")
    if json.loads(econ_screen.json_bytes(pull_checks(pull_dir, dates))) != recorded:
        problems.append("pull checks differ")
    return problems


def recheck_failed(result_doc: dict[str, Any]) -> list[str]:
    """A failed attempt's pull directory is rechecked by its snapshot only."""
    pull = result_doc.get("pull") or {}
    pull_dir = Path(str(pull.get("dir")))
    if not pull_dir.is_dir():
        return [f"{pull_dir} is missing"]
    return [] if snapshot(pull_dir) == pull.get("snapshot") else ["file snapshot differs"]


def scan_raw_root(raw_root: Path | None) -> list[dict[str, Any]]:
    """Headers of the pull directories directly under raw_root (unreadable pull.json files are skipped)."""
    out: list[dict[str, Any]] = []
    if raw_root is None or not Path(raw_root).is_dir():
        return out
    for d in sorted(Path(raw_root).iterdir()):
        doc = _read_json(d / PULL_FILE) if d.is_dir() else None
        if isinstance(doc, dict):
            out.append({"dir": str(d.resolve()), "dir_name": d.name, "market": doc.get("market"),
                        "interval": doc.get("interval"), "requested_start": doc.get("requested_start"),
                        "requested_end": doc.get("requested_end")})
    return out


def mismatch_dirs(raw_root: Path | None, records: dict[str, ef.IntervalRecords],
                  dates: ef.StudyDates) -> dict[str, list[str]]:
    return ef.unrecorded_dirs(scan_raw_root(raw_root), records, dates)


# --- integrity --------------------------------------------------------------------------------------------

def integrity(records: dict[str, ef.IntervalRecords], dates: ef.StudyDates, *,
              require_fixed: bool = True) -> dict[str, Any]:
    """Recheck every fixed pull (full) and every failed attempt with a pull directory (snapshot only).
    D15 form {ok, failures: [str]}; a failure names the interval and the attempt, never a value."""
    failures: list[str] = []
    for iv in ef.INTERVALS:
        rec = records[iv]
        if rec.fixed is None:
            if require_fixed:
                failures.append(f"{iv}: no fixed pull")
        else:
            failures += [f"{iv} fixed: {p}" for p in recheck(rec.fixed.doc, dates)]
        for n, r in sorted(rec.results.items()):
            if r.doc.get("state") == ef.FAILED and r.doc.get("pull") is not None:
                failures += [f"{iv} attempt {n} (failed): {p}" for p in recheck_failed(r.doc)]
    return {"ok": not failures, "failures": failures}


# --- prepare ----------------------------------------------------------------------------------------------

def _load_context(root: Path, start_record: Path, mode: str) -> tuple[dict[str, Any], str, ef.StudyDates]:
    root = Path(root)
    if Path(start_record).resolve() != (root / ef.START_FILE).resolve():
        raise ef.StartRecordError(f"--start-record must be {root / ef.START_FILE}")
    return ef.load_start(Path(start_record), mode)


def collection_view(root: Path, start_record: Path, mode: str, raw_root: Path | None, now: datetime
                    ) -> tuple[dict[str, Any], str, ef.StudyDates, dict[str, ef.IntervalRecords], dict[str, Any]]:
    start_doc, start_sha, dates = _load_context(root, start_record, mode)
    records = ef.load_records(root)
    status = ef.collection_status(records, dates, now, mismatch_dirs(raw_root, records, dates))
    return start_doc, start_sha, dates, records, status


def _fixed_pulls(records: dict[str, ef.IntervalRecords], dates: ef.StudyDates) -> dict[str, dict[str, Any]]:
    out = {}
    for iv in ef.INTERVALS:
        fixed = records[iv].fixed
        if fixed is None:
            raise FwdPullError(f"no fixed {iv} pull")
        out[iv] = pull_checks(Path(fixed.doc["pull_dir"]), dates)
    return out


def prepare(root: Path, start_record: Path, *, mode: str, raw_root: Path | None, now: datetime,
            code_state: dict[str, Any], prereg_hashes: tuple[str, str | None]) -> dict[str, Any]:
    """Collection READY -> integrity -> permit -> bar export -> Q1-Q7; collection COLLECTION_STOP -> a stop
    document without export or quality; any other collection status -> refused before any file is written.
    Writes <root>/prepare-<stamp>/ with quality.json and manifest.json (D15).
    Returns {"status", "reasons", "dir", "sums_sha256", "manifest_sha256"}."""
    root = Path(root)
    ef.check_root_name(mode, root)
    start_doc, start_sha, dates, records, status = collection_view(root, start_record, mode, raw_root, now)
    if status["overall"] not in (ef.READY, ef.COLLECTION_STOP):
        raise FwdPullError(f"collection status is {status['overall']}, not READY or COLLECTION_STOP; no prepare")
    if prereg_hashes[0] != ef.PREREGISTRATION_SHA256 or prereg_hashes[1] != ef.PREREGISTRATION_SHA256:
        raise FwdPullError("the preregistration (working file or HEAD blob) does not hash to the fixed SHA-256")
    label = ef.evidence_label(mode)
    collection_stop = status["overall"] == ef.COLLECTION_STOP
    integ = integrity(records, dates, require_fixed=not collection_stop)
    tmp = econ_screen.begin_output(root, "prepare", now)
    fixed = {iv: rec.fixed for iv, rec in records.items() if rec.fixed is not None}
    fixed_info = {iv: {"fixed_sha256": f.sha256, "pull_json_sha256": f.doc["pull_json_sha256"],
                       "snapshot_sha256": f.doc["snapshot_sha256"]} for iv, f in fixed.items()}
    quality: dict[str, Any] | None = None
    permit_doc: dict[str, Any] | None = None
    bars_info: dict[str, Any] = {}
    pulls_out: dict[str, Any] | None = None
    reasons: list[str]
    if collection_stop:
        result_status, reasons = ef.COLLECTION_STOP, ["collection_stop"]
    elif not integ["ok"] or set(fixed) != set(ef.INTERVALS):
        result_status, reasons = ef.DATA_QUALITY_STOP, [INTEGRITY_BEFORE_RUN]
    else:
        pulls = _fixed_pulls(records, dates)
        pulls_out = {iv: _pull_summary(pulls[iv]) for iv in ef.INTERVALS}
        permit = ef.issue_permit(mode, start_doc=start_doc, start_sha256=start_sha, dates=dates,
                                 overall=status["overall"], records=records, pulls=pulls, out_root=root,
                                 code_state=code_state, prereg_file_sha256=prereg_hashes[0],
                                 prereg_blob_sha256=prereg_hashes[1])
        bars_root = tmp / ("bars" if mode == "real" else "bars" + ef.FIXTURE_SUFFIX)
        use = permit if mode == "real" else None
        exports = {iv: export_bars(Path(fixed[iv].doc["pull_dir"]), bars_root, real_permit=use)
                   for iv in ef.INTERVALS}
        permit = permit.with_bars(exports["day"].bars_sha256, exports["hour"].bars_sha256)
        use = permit if mode == "real" else None
        series = {iv: load_bars(exports[iv].dir, real_permit=use) for iv in ef.INTERVALS}
        quality = ef.quality_report(series["day"], series["hour"], dates, pulls)
        result_status = ef.QUALITY_PASS if ef.quality_passed(quality) else ef.DATA_QUALITY_STOP
        reasons = ef.quality_failures(quality)
        permit_doc = permit.to_dict()
        bars_info = {iv: {"dir": exports[iv].dir.relative_to(tmp).as_posix(), "bars": exports[iv].bars,
                          "bars_sha256": exports[iv].bars_sha256} for iv in ef.INTERVALS}
    pub = ef.public_status(status)
    body = {"schema": ef.SCHEMA, "kind": "prepare_quality", "study_id": ef.STUDY_ID, "mode": mode, "evidence": label,
            "collection": {"overall": pub["overall"], "per_interval": pub["per_interval"]},
            "integrity": integ, "pulls": pulls_out, "quality": quality, "study_status": result_status,
            "reasons": reasons}
    quality_bytes = econ_screen.json_bytes(body)
    manifest = {"schema": ef.SCHEMA, "kind": "prepare", "study_id": ef.STUDY_ID, "mode": mode, "evidence": label,
                "created_utc": ef.iso_us(now), "start_sha256": start_sha, "start": start_doc,
                "prereg": {"path": ef.PREREGISTRATION_PATH, "sha256": ef.PREREGISTRATION_SHA256,
                           "file_sha256": prereg_hashes[0], "blob_sha256": prereg_hashes[1]},
                "constants_sha256": ef.constants_sha256(), "fixed": fixed_info or None, "bars": bars_info,
                "permit": permit_doc, "code_state": code_state, "python": sys.version.split()[0],
                "quality_sha256": ef.sha256_bytes(quality_bytes)}
    manifest_bytes = econ_screen.json_bytes(manifest)
    final, sums = econ_screen.finish_output(tmp, "prepare", {"quality.json": quality_bytes,
                                                             "manifest.json": manifest_bytes})
    return {"status": result_status, "reasons": reasons, "dir": final, "sums_sha256": sums,
            "manifest_sha256": ef.sha256_bytes(manifest_bytes)}


def _pull_summary(checks: dict[str, Any]) -> dict[str, Any]:
    """quality.json `pulls` entry (D15): counts and states only."""
    return {"pull_id": checks.get("pull_id"), "verify_ok": checks.get("verify_ok"), "status": checks.get("status"),
            "duplicates_conflicting": int(checks.get("duplicates_conflicting") or 0),
            "invalid": int(checks.get("invalid") or 0),
            "duplicates_identical": _int_or_none(checks.get("duplicates_identical")),
            "excluded_out_of_range": _int_or_none(checks.get("excluded_out_of_range")),
            "at_or_after_requested_end": _int_or_none(checks.get("at_or_after_requested_end")),
            "warnings_count": len(checks.get("warnings") or [])}


# --- run --------------------------------------------------------------------------------------------------

class RunRefused(ef.EconFwdError):
    """Refused before any computation: no lock, no output."""


class IntegrityBeforeRun(RunRefused):
    """D6: the integrity recheck before the computation failed (DATA_QUALITY_STOP, integrity_before_run)."""


def run(root: Path, prepare_dir: Path, expect_manifest_sha256: str, *, mode: str, now: datetime,
        code_state: dict[str, Any], prereg_hashes: tuple[str, str | None], settings_file: Path,
        on_before_output: Callable[[], None] | None = None) -> dict[str, Any]:
    """D9: refusal checks (read-only) -> lock -> run-<stamp>/ with result.json or stop.json, and manifest.json.
    Raises RunRefused before the lock. Returns {"status", "stop_class", "dir", "files", "sums_sha256"}."""
    root = Path(root)
    try:
        ef.check_root_name(mode, root)
        if not ef.is_hex(expect_manifest_sha256, 64):
            raise RunRefused("--expect-prepare-manifest-sha256 must be 64 lowercase hex characters")
        prep = Path(prepare_dir)
        resolved = prep.resolve()
        if resolved.parent != root.resolve() or not resolved.name.startswith("prepare-") or not resolved.is_dir():
            raise RunRefused(f"--prepare must be a prepare-* directory directly under {root}")
        econ_screen.verify_output(prep)
        man_bytes = (prep / "manifest.json").read_bytes()
        if ef.sha256_bytes(man_bytes) != expect_manifest_sha256:
            raise RunRefused("prepare manifest.json SHA-256 differs from the approved value")
        manifest = json.loads(man_bytes.decode("utf-8"))
        if (manifest.get("schema"), manifest.get("kind"), manifest.get("study_id"), manifest.get("mode")) != (
                ef.SCHEMA, "prepare", ef.STUDY_ID, mode):
            raise RunRefused("the prepare directory is not a prepare of this study and mode")
        quality_bytes = (prep / "quality.json").read_bytes()
        if ef.sha256_bytes(quality_bytes) != manifest.get("quality_sha256"):
            raise RunRefused("quality.json does not match the manifest quality_sha256")
        stored = json.loads(quality_bytes.decode("utf-8"))
        if stored.get("study_status") != ef.QUALITY_PASS:
            raise RunRefused(f"prepare study_status is {stored.get('study_status')}, not {ef.QUALITY_PASS}")
        if manifest.get("constants_sha256") != ef.constants_sha256():
            raise RunRefused("study constants differ from the prepare record")
        if mode == "real" and code_state.get("commit") != (manifest.get("code_state") or {}).get("commit"):
            raise RunRefused("code commit differs from the prepare commit")
        start_doc, start_sha, dates = _load_context(root, root / ef.START_FILE, mode)
        if start_sha != manifest.get("start_sha256") or start_doc != manifest.get("start"):
            raise RunRefused("start record differs from the prepare record")
        records = ef.load_records(root)
        for iv in ef.INTERVALS:
            fixed = records[iv].fixed
            if fixed is None or fixed.sha256 != ((manifest.get("fixed") or {}).get(iv) or {}).get("fixed_sha256"):
                raise RunRefused(f"fixed {iv} record differs from the prepare record")
        integ = integrity(records, dates)
        if not integ["ok"]:
            raise IntegrityBeforeRun(f"{ef.DATA_QUALITY_STOP} ({INTEGRITY_BEFORE_RUN})")
        status = ef.collection_status(records, dates, now)
        pulls = _fixed_pulls(records, dates)
        permit = ef.issue_permit(mode, start_doc=start_doc, start_sha256=start_sha, dates=dates,
                                 overall=status["overall"], records=records, pulls=pulls, out_root=root,
                                 code_state=code_state, prereg_file_sha256=prereg_hashes[0],
                                 prereg_blob_sha256=prereg_hashes[1])
        bars = manifest["bars"]
        permit = permit.with_bars(bars["day"]["bars_sha256"], bars["hour"]["bars_sha256"])
        use = permit if mode == "real" else None
        series = {iv: load_bars(prep / bars[iv]["dir"], real_permit=use) for iv in ef.INTERVALS}
        quality = ef.quality_report(series["day"], series["hour"], dates, pulls)
        if json.loads(econ_screen.json_bytes(quality)) != stored.get("quality") or not ef.quality_passed(quality):
            raise RunRefused("recomputed quality differs from the prepare record or does not pass")
    except RunRefused:
        raise
    except (ef.EconFwdError, econ_screen.EconScreenError, BarExportError, DataIntegrityError, OSError, ValueError,
            KeyError, TypeError) as exc:
        raise RunRefused(f"{type(exc).__name__}: {exc}") from exc
    econ_screen.acquire_run_lock(root)
    tmp = econ_screen.begin_output(root, "run", now)
    stop: dict[str, Any] | None = None
    result: dict[str, Any] | None = None
    try:
        combos = ef.compute_study(series["day"], series["hour"], dates, settings_file, real_permit=use)
        result = ef.result_document(mode, start_doc, start_sha, prep.name, expect_manifest_sha256,
                                    settings_hashes(settings_file), combos)
    except ef.StopCalculation as exc:
        stop = ef.stop_document(mode, ef.STOP_CALCULATION_ERROR, exc.reason, exc.where, exc.combination)
    if on_before_output is not None:
        on_before_output()
    if stop is None:
        after = integrity(ef.load_records(root), dates)
        if not after["ok"]:
            stop = ef.stop_document(mode, ef.STOP_INTEGRITY_AFTER_RUN, "integrity_after_run", "before_output", None)
            result = None
    files: dict[str, bytes] = {}
    if stop is not None:
        files["stop.json"] = econ_screen.json_bytes(stop)
    else:
        files["result.json"] = econ_screen.json_bytes(result)
    name = "stop.json" if stop is not None else "result.json"
    run_manifest = {"schema": ef.SCHEMA, "kind": "run", "study_id": ef.STUDY_ID, "mode": mode,
                    "evidence": ef.evidence_label(mode), "created_utc": ef.iso_us(now), "start_sha256": start_sha,
                    "prepare_manifest_sha256": expect_manifest_sha256, "permit": permit.to_dict(),
                    "code_state": code_state, "python": sys.version.split()[0],
                    "constants_sha256": ef.constants_sha256(),
                    "output": {"file": name, "sha256": ef.sha256_bytes(files[name])}}
    files["manifest.json"] = econ_screen.json_bytes(run_manifest)
    final, sums = econ_screen.finish_output(tmp, "run", files)
    return {"status": stop["stop_class"] if stop else ef.COMPUTED,
            "stop_class": stop["stop_class"] if stop else None, "dir": final,
            "files": {k: sha256_file(final / k) for k in sorted(files)}, "sums_sha256": sums,
            "combinations": len(ef.RULES) * len(ef.SCENARIOS)}
