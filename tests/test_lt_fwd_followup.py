"""LT-FWD-01 follow-up: snapshot fixes, weekly quality, risk confirmation runs, hash mirror, status, refill."""

import json
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import requests
from test_lt_fwd_recorder import R_DAY, BookSession, candle_client, day_run, roots

from moneylab.backtest import lt_fwd as lf
from moneylab.backtest import lt_fwd_eval as ev
from moneylab.core.http import HttpClient
from moneylab.providers.upbit import lt_fwd_recorder as rec
from moneylab.providers.upbit.endpoints import REST_BASE_URL
from moneylab.storage.atomic import sha256_file

DAY = timedelta(days=1)
CAL = lf.Calendar(R_DAY)
MONDAY = CAL.j0 + (7 - CAL.j0.weekday()) % 7 * DAY  # the first Monday after J0 (J0 is a Thursday)


# --- snapshot (R1, R2) -------------------------------------------------------------------------------------------

class FlakySession(BookSession):
    """The first request fails in transport (no HTTP status); later ones answer."""

    def __init__(self, server_ms):
        super().__init__(server_ms)
        self.calls = 0

    def request(self, method, url, params=None, **kw):  # type: ignore[override]
        self.calls += 1
        if self.calls == 1:
            raise requests.ConnectionError("reset by peer")
        return super().request(method, url, params=params, **kw)


def _server_ms(t):
    return int(t.timestamp() * 1000)


def test_transport_error_is_recorded_and_the_next_slot_is_tried(tmp_path):
    ro = roots(tmp_path)
    clock = [datetime(2026, 6, 10, 0, 59, 0, tzinfo=UTC)]

    def sleep(s):
        clock[0] += timedelta(seconds=s)
    session = FlakySession(_server_ms(datetime(2026, 6, 10, 0, 59, 21, tzinfo=UTC)))
    out = rec.snapshot_window(HttpClient(REST_BASE_URL, session=session), ro, utcnow=lambda: clock[0], sleep=sleep)
    assert [o["status_code"] for o in out] == [None, 200] and out[-1]["valid"]
    assert "reset by peer" in out[0]["transport_error"] and out[0]["body_sha256"] is None
    metas = sorted((ro.orderbook / "2026-06-10").glob("*.json"))
    assert len(metas) == 2 and len(list((ro.orderbook / "2026-06-10").glob("*.body"))) == 1
    assert rec.snapshot_record(ro, datetime(2026, 6, 10, tzinfo=UTC))["status"] == "VALID"


def test_slot_is_chosen_again_after_a_late_wakeup(tmp_path):
    # the sleep before the 00:59:02 slot oversleeps to 00:59:45: only the :40 slot is taken, once
    clock = [datetime(2026, 6, 10, 0, 58, 50, tzinfo=UTC)]

    def sleep(s):
        clock[0] += timedelta(seconds=55)
    out = rec.snapshot_window(HttpClient(REST_BASE_URL, session=BookSession(0)), roots(tmp_path),
                              utcnow=lambda: clock[0], sleep=sleep)
    assert len(out) == 1

    def stop_after_minute(s):
        clock[0] += timedelta(seconds=75)
    clock[0] = datetime(2026, 6, 10, 0, 58, 50, tzinfo=UTC)
    out = rec.snapshot_window(HttpClient(REST_BASE_URL, session=BookSession(0)), roots(tmp_path / "b"),
                              utcnow=lambda: clock[0], sleep=stop_after_minute)
    assert out == []  # woke after 00:59: nothing is requested


# --- refill plan --------------------------------------------------------------------------------------------------

def test_refill_plan_is_whole_days_and_capped_at_today():
    now = datetime(2026, 7, 1, 1, 10, tzinfo=UTC)
    lo, hi = datetime(2026, 6, 20, tzinfo=UTC), datetime(2026, 7, 5, tzinfo=UTC)
    plan = rec.collect_plan(now, lookback=False, refill=(lo, hi))
    assert [(p["interval"], p["start"], p["end"]) for p in plan] == [
        ("day", lo, datetime(2026, 7, 1, tzinfo=UTC)), ("hour", lo, datetime(2026, 7, 1, tzinfo=UTC))]
    with pytest.raises(rec.RecorderError):
        rec.collect_plan(now, lookback=False, refill=(lo + timedelta(hours=1), hi))
    with pytest.raises(rec.RecorderError):
        rec.collect_plan(now, lookback=False, refill=(hi, lo))


def test_refill_collects_only_the_range_and_respects_the_page_cap(tmp_path):
    ro = roots(tmp_path)
    now = datetime(2026, 7, 1, 1, 10, tzinfo=UTC)
    lo, hi = datetime(2026, 6, 20, tzinfo=UTC), datetime(2026, 6, 25, tzinfo=UTC)
    with pytest.raises(rec.RecorderError, match="too small"):
        rec.collect(candle_client(now), ro, now=now, lookback=False, max_pages=1, utcnow=lambda: now,
                    refill=(lo, hi))
    out = rec.collect(candle_client(now), ro, now=now, lookback=False, max_pages=5, utcnow=lambda: now,
                      refill=(lo, hi))
    assert [(r["interval"], r["candles"]) for r in out] == [("day", 5), ("hour", 120)]
    head = json.loads((ro.candles / out[0]["dir"] / "pull.json").read_text(encoding="utf-8"))
    assert head["origin"].endswith("refill")


# --- weekly quality, hash mirror and status (R4, R5, R6) ---------------------------------------------------------

@pytest.fixture(scope="module")
def study(tmp_path_factory):
    """A fixture study recorded J0 .. the Tuesday after the first Monday, with a hash mirror."""
    base = tmp_path_factory.mktemp("study")
    ro = roots(base)
    mirror = base / "mirror"
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    day = CAL.j0
    written = {}
    while day <= MONDAY + DAY:
        t_collect = day + timedelta(hours=1, minutes=6)
        rec.collect(candle_client(t_collect), ro, now=t_collect, lookback=day == CAL.j0, max_pages=60,
                    utcnow=lambda: t_collect)
        t = day + timedelta(hours=1, minutes=10)
        written[day] = rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t,
                                  hash_mirror=mirror)
        day += DAY
    return ro, mirror, written


def test_weekly_check_is_written_once_by_the_first_record_after_monday_0200(study):
    ro, _, written = study
    label = MONDAY.strftime("%Y-%m-%d")
    assert not any("quality" in str(p) for p in written[MONDAY])  # Monday 01:10 is before 02:00
    files = rec.quality_files(ro, label, "weekly")
    assert len(files) == 1 and files[0] in written[MONDAY + DAY]
    q = json.loads(files[0].read_text(encoding="utf-8"))
    assert q["window"] == [lf.utc_iso(CAL.j0 - 201 * DAY), lf.utc_iso(MONDAY)]
    assert q["inputs"] and all(len(i["pull_json_sha256"]) == 64 for i in q["inputs"])
    # the synthetic day and hour lines do not aggregate to each other (see the recorder tests): Q7 fails
    assert q["Q7"]["status"] == ev.FAIL and q["status"] == ev.INVALID and not q["refillable"]
    hashes = json.loads([p for p in written[MONDAY + DAY] if p.parent.parent.name == "hashes"][0]
                        .read_text(encoding="utf-8"))
    assert any(f["path"].endswith(files[0].name) and f["sha256"] == sha256_file(files[0]) for f in hashes["files"])


def test_recheck_needs_a_weekly_check_and_happens_once(study, tmp_path):
    ro, _, _ = study
    now = MONDAY + DAY + timedelta(hours=3)
    with pytest.raises(rec.RecorderError, match="no weekly check"):
        rec.write_quality(ro, "recheck", now=now + 7 * DAY, cal=CAL, monday=MONDAY + 7 * DAY)
    with pytest.raises(rec.RecorderError, match="runs after"):
        rec.write_quality(ro, "weekly", now=MONDAY + timedelta(hours=1), cal=CAL, monday=MONDAY)
    other = rec.Roots(tmp_path / "raw", tmp_path / "processed", "fixture")  # a copy-free check of "once"
    rec.create_start(other, R_DAY, now=R_DAY, code_commit="0" * 40)
    rec.write_quality(other, "weekly", now=now, cal=CAL, monday=MONDAY)
    rec.write_quality(other, "recheck", now=now + timedelta(seconds=1), cal=CAL, monday=MONDAY)
    with pytest.raises(rec.RecorderError, match="already rechecked"):
        rec.write_quality(other, "recheck", now=now + timedelta(seconds=2), cal=CAL, monday=MONDAY)
    with pytest.raises(rec.RecorderError, match="one per Monday"):  # review 2 MAJOR-03
        rec.write_quality(other, "weekly", now=now + timedelta(seconds=3), cal=CAL, monday=MONDAY)
    third = rec.Roots(tmp_path / "raw3", tmp_path / "p3", "fixture")
    rec.create_start(third, R_DAY, now=R_DAY, code_commit="0" * 40)
    passed = third.study / "quality" / MONDAY.strftime("%Y-%m-%d") / "weekly_20260616T030000000000Z.json"
    passed.parent.mkdir(parents=True)
    passed.write_bytes(rec._json_bytes({"kind": "weekly", "status": ev.PASS}))
    with pytest.raises(rec.RecorderError, match="only an INVALID check"):
        rec.write_quality(third, "recheck", now=now, cal=CAL, monday=MONDAY)


def test_final_and_readiness_checks_wait_for_their_windows(study):
    ro, _, _ = study
    with pytest.raises(rec.RecorderError, match="final check runs after"):
        rec.write_quality(ro, "final", now=MONDAY, cal=CAL)
    with pytest.raises(rec.RecorderError, match="readiness window ends"):
        rec.write_quality(ro, "readiness", now=R_DAY + timedelta(hours=1), r_day=R_DAY)


def test_readiness_check_uses_r_minus_200_days(study, tmp_path):
    ro, _, _ = study
    other = rec.Roots(ro.raw, tmp_path / "processed", "fixture")  # same pulls, fresh study folder
    path, q = rec.write_quality(other, "readiness", now=MONDAY + DAY + timedelta(hours=3), r_day=CAL.j0)
    assert q["window"] == [lf.utc_iso(CAL.j0 - 200 * DAY), lf.utc_iso(CAL.j0)] and path.is_file()
    assert q["expected"] == {"day": 200, "hour": 4800}


def test_hash_mirror_copies_and_detects_changes(study):
    ro, mirror, _ = study
    assert rec.mirror_problems(ro, mirror) == []
    copies = sorted(p for p in (mirror / ro.study.name / "hashes").rglob("*.json"))
    assert len(list(rec.intent_dir(ro, mirror).glob("intent_*.json"))) == len(
        list((ro.study / "hashes").rglob("published_*.json")))  # one publication intent per commit marker
    assert len(copies) == len(list((ro.study / "hashes").rglob("*.json")))  # hash files and markers
    victim = copies[0]
    original = victim.read_bytes()
    victim.write_bytes(original + b" ")
    try:
        assert any("differs" in p for p in rec.mirror_problems(ro, mirror))
    finally:
        victim.write_bytes(original)
    extra = mirror / ro.study.name / "hashes" / "2099-01-01" / "published_20990101T011000000000Z.json"
    extra.parent.mkdir(parents=True)
    extra.write_bytes(b"{}")
    try:  # review 4 MINOR-04: a rolled-back hashes/ (a file only the mirror has)
        assert any("only in the mirror" in p for p in rec.mirror_problems(ro, mirror))
    finally:
        extra.unlink()
        extra.parent.rmdir()


def test_status_report_lists_alerts_without_performance(study):
    ro, mirror, _ = study
    now = MONDAY + DAY + timedelta(hours=3)
    rep = rec.status_report(ro, now=now, hash_mirror=mirror)
    kinds = {a["kind"] for a in rep["alerts"]}
    assert "QUALITY_INVALID" in kinds and "SNAPSHOT_MISSING" in kinds and "RECORD_MISSING" not in kinds
    assert rep["candidates"]["A"]["progress"] == lf.ACTIVE and "equity" not in json.dumps(rep)
    late = rec.status_report(ro, now=now + 2 * DAY, hash_mirror=mirror)
    assert {a["kind"] for a in late["alerts"]} >= {"RECORD_MISSING"}


# --- risk confirmation runs (R3) ----------------------------------------------------------------------------------

def test_confirmed_stop_writes_a_confirmation_run_and_stops_the_candidate(tmp_path, monkeypatch):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    day_run(ro, CAL.j0, lookback=True)
    q = {"kind": "weekly", "label": "x", "status": ev.PASS, "input_cutoff_utc": "2026-06-12T01:09:00+00:00",
         "inputs": []}
    qpath = ro.study / "quality" / "x" / "weekly_0.json"
    qpath.parent.mkdir(parents=True)
    qpath.write_bytes(rec._json_bytes(q))

    def fake_check(roots_, cur):
        return (qpath, q) if cur.progress == lf.ACTIVE else None  # both candidates in one run

    def fake_apply(c, cur, q_, inputs, cal, record_date, rebuild=None):
        st = lf.state_from_doc(lf.state_to_doc(cur))
        st.progress, st.risk, st.risk_check = lf.STOPPED_RISK, lf.RISK_NONE, None
        return st, rec.CONFIRMED, {"measure_time": "2026-06-11T01:00:00Z", "confirmation": {"exceeded": True}}
    monkeypatch.setattr(rec, "confirmation_check", fake_check)
    monkeypatch.setattr(rec, "apply_confirmation", fake_apply)
    monkeypatch.setattr(rec, "check_inputs", lambda roots_, q_: rec.Inputs(None, None, [], [], []))
    t = CAL.j0 + DAY + timedelta(hours=1, minutes=10)
    written = rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t)
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in written if p.name.startswith("run_")]
    assert [r["kind"] for r in runs[:2]] == ["risk_confirmation"] * 2  # A and B: distinct files
    assert len({p.name for p in written}) == len(written)
    assert runs[0]["outcome"] == rec.CONFIRMED
    assert runs[0]["check_file"]["sha256"] == sha256_file(qpath)
    assert runs[0]["cells"]["A/E0"]["status"]["change"]["reason"] == rec.CONFIRMED
    assert not any(k.startswith(("A/", "B/")) for k in runs[2]["cells"])  # stop rule 1: their records stop
    cps = rec.cell_checkpoints(ro)
    assert cps["A/E0"][2]["progress"] == lf.STOPPED_RISK  # the confirmation end state is A's checkpoint
    run_file = [p for p in written if p.name.startswith("run_")][0]
    assert rec.replay_run(ro, run_file, code_commit="0" * 40) == []
    assert rec.confirmation_check(ro, lf.state_from_doc(cps["A/E0"][2])) is None  # settled: never decided again


def test_cli_status_quality_and_report_commands(study, tmp_path, capsys):
    from moneylab.cli import main
    ro, mirror, _ = study
    args = ["--mode", "fixture", "--raw-root", str(ro.raw), "--processed-root", str(ro.processed)]
    assert main(["lt-fwd-status", *args, "--hash-mirror", str(mirror), "--json"]) == 2  # alerts: exit 2
    doc = json.loads(capsys.readouterr().out)
    assert doc["alerts"] and doc["hash_mirror_problems"] == []
    fresh = ["--mode", "fixture", "--raw-root", str(ro.raw), "--processed-root", str(tmp_path / "p")]
    rec.create_start(rec.Roots(ro.raw, tmp_path / "p", "fixture"), R_DAY, now=R_DAY, code_commit="0" * 40)
    assert main(["lt-fwd-quality", *fresh, "--kind", "readiness", "--r-day", CAL.j0.strftime("%Y-%m-%d")]) == 2
    assert "Q7: FAIL" in capsys.readouterr().out  # the synthetic lines do not aggregate
    assert main(["lt-fwd-report", "--mode", "trial", "--raw-root", str(ro.raw), "--processed-root",
                 str(tmp_path / "p"), "--interim", "90"]) == 1  # no trial start record: refused


def test_interim_report_waits_for_mt_and_is_written_once(study, tmp_path, monkeypatch):
    ro, _, _ = study
    with pytest.raises(rec.RecorderError, match="recorded through"):  # J0 + 5 only: that day's run is missing
        rec.write_interim_report(ro, 90, now=CAL.j0 + 90 * DAY + timedelta(hours=2), code_commit="0" * 40,
                                 clean=False)
    other = rec.Roots(ro.raw, tmp_path / "p", "fixture")
    rec.create_start(other, R_DAY, now=R_DAY, code_commit="0" * 40)
    fake = lf.CellState.initial("A", "E0")
    monkeypatch.setattr(rec, "_require_records_through", lambda *a: {c: ("x", fake) for c in lf.CANDIDATES})
    with pytest.raises(rec.RecorderError, match="runs after"):
        rec.write_interim_report(other, 90, now=CAL.j0 + 90 * DAY + timedelta(hours=1), code_commit="0" * 40,
                                 clean=False)
    now = CAL.j0 + 90 * DAY + timedelta(hours=2)
    path, doc = rec.write_interim_report(other, 90, now=now, code_commit="0" * 40, clean=False)
    assert doc["t"] == 90 and set(doc["cells"]) >= {"A", "B", "B5-A", "B5-B"} and path.is_file()
    assert doc["label"].startswith("INTERIM_REPORT_ONLY")
    ops = doc["operational_review"]  # t = 90: G1 - G4 from the committed daily ledger
    assert set(ops) >= {"g1", "g2", "g3_provisional", "g4"} and ops["g2"]["days"] == 91
    assert ops["g4"]["status"] == "NO_COMMITTED_RUN"
    with pytest.raises(rec.RecorderError, match="exists"):
        rec.write_interim_report(other, 90, now=now + DAY, code_commit="0" * 40, clean=False)
    trial = rec.Roots(ro.raw, tmp_path / "t", "trial")
    with pytest.raises(rec.RecorderError, match="no performance"):
        rec.write_interim_report(trial, 90, now=now, code_commit="0" * 40, clean=True)


def test_final_report_needs_the_final_check_and_a_recheck_after_missing_candles(study, tmp_path):
    mir = tmp_path / "mirror"  # the hash mirror with the final-check boundary
    ro, _, _ = study
    other = rec.Roots(ro.raw, tmp_path / "p", "fixture")
    rec.create_start(other, R_DAY, now=R_DAY, code_commit="0" * 40)
    now = CAL.j0 + 366 * DAY
    kw = {"now": now, "code_commit": "0" * 40, "clean": False}
    with pytest.raises(rec.RecorderError, match="declaration"):
        rec.write_final_report(other, declaration={"peeked_before_j0": False}, **kw, hash_mirror=mir)
    with pytest.raises(rec.RecorderError, match="interpretation list"):
        rec.write_final_report(other, declaration=DECL | {"ambiguities": [{"section": "x"}]}, **kw, hash_mirror=mir)
    with pytest.raises(rec.RecorderError, match="no final quality check"):
        rec.write_final_report(other, declaration=DECL, **kw, hash_mirror=mir)
    q = other.study / "quality" / "final" / "final_20270612T020000000000Z.json"
    q.parent.mkdir(parents=True)
    q.write_bytes(rec._json_bytes({"kind": "final", "status": ev.INVALID, "refillable": True, "inputs": [],
                                   "input_cutoff_utc": "2027-06-12T02:00:00+00:00"}))
    rec.write_final_boundary(other, mir, datetime(2027, 6, 12, 2, tzinfo=UTC))  # as the final check does
    # no candidate's risk confirmation is the final check: the final data are frozen, no re-collection
    assert rec.final_collection_state(other, CAL) == rec.FINAL_FROZEN
    with pytest.raises(rec.RecorderError, match="allowed only once"):
        rec.write_quality(other, "final_recheck", now=now, cal=CAL, hash_mirror=mir)
    with pytest.raises(rec.RecorderError, match="no committed record"):
        rec.write_final_report(other, declaration=DECL, **kw, hash_mirror=mir)
    assert rec.final_quality(other)[0] == q
    t = datetime(2027, 6, 12, 1, 10, tzinfo=UTC)
    with pytest.raises(rec.RecorderError, match="final check has started"):
        rec.collect(candle_client(t), other, now=t, lookback=False, max_pages=5, utcnow=lambda: t, hash_mirror=mir)


DECL = {"peeked_before_j0": False, "user_stopped_after_quality_alert": False, "ambiguities": []}


def test_final_refill_is_open_only_for_a_pending_final_confirmation(study, tmp_path, monkeypatch):
    mir = tmp_path / "mirror"  # the hash mirror with the final-check boundary
    ro, _, _ = study
    other = rec.Roots(tmp_path / "own", tmp_path / "p", "fixture")  # no refill pulls of other tests
    rec.create_start(other, R_DAY, now=R_DAY, code_commit="0" * 40)
    q = other.study / "quality" / "final" / "final_20270612T020000000000Z.json"
    q.parent.mkdir(parents=True)
    q.write_bytes(rec._json_bytes({"kind": "final", "status": ev.INVALID, "refillable": True, "inputs": [],
                                   "input_cutoff_utc": "2027-06-12T02:00:00+00:00"}))
    rec.write_final_boundary(other, mir, datetime(2027, 6, 12, 2, tzinfo=UTC))  # as the final check does
    pending = lf.state_to_doc(lf.CellState.initial("A", "E0")) | {"risk": lf.RISK_STOP_PENDING,
                                                                    "risk_check": "final"}
    monkeypatch.setattr(rec, "cell_checkpoints", lambda roots_, *a: {"A/E0": (None, "x", pending)})
    assert rec.final_collection_state(other, CAL) == rec.FINAL_REFILL_OPEN
    t = datetime(2027, 6, 12, 1, 10, tzinfo=UTC)
    with pytest.raises(rec.RecorderError, match="final check has started"):  # only a --refill
        rec.collect(candle_client(t), other, now=t, lookback=False, max_pages=5, utcnow=lambda: t, hash_mirror=mir)
    with pytest.raises(rec.RecorderError, match="re-collect once"):
        rec.write_final_report(other, now=t, code_commit="0" * 40, clean=False, declaration=DECL, hash_mirror=mir)
    with pytest.raises(rec.RecorderError, match="after the one final re-collection"):  # no recheck before it
        rec.write_quality(other, "final_recheck", now=t, cal=CAL, hash_mirror=mir)
    rng = (datetime(2027, 6, 1, tzinfo=UTC), datetime(2027, 6, 3, tzinfo=UTC))
    rec.collect(candle_client(t), other, now=t, lookback=False, max_pages=5, utcnow=lambda: t, refill=rng, hash_mirror=mir)
    assert rec.final_collection_state(other, CAL) == rec.FINAL_REFILL_DONE
    with pytest.raises(rec.RecorderError, match="re-collect once"):  # review 3 MAJOR-01: recheck first
        rec.write_final_report(other, now=t, code_commit="0" * 40, clean=False, declaration=DECL, hash_mirror=mir)
    assert not (other.study / "reports").exists()
    t2 = t + timedelta(minutes=10)
    with pytest.raises(rec.RecorderError, match="final check has started"):  # the refill is used
        rec.collect(candle_client(t2), other, now=t2, lookback=False, max_pages=5, utcnow=lambda: t2, refill=rng, hash_mirror=mir)
    rec.write_quality(other, "final_recheck", now=t2, cal=CAL, hash_mirror=mir)
    assert rec.final_collection_state(other, CAL) == rec.FINAL_FROZEN  # once only


def test_interrupted_final_refill_uses_the_exception(study, tmp_path, monkeypatch):
    ro, _, _ = study
    other = rec.Roots(tmp_path / "own", tmp_path / "p", "fixture")  # no refill pulls of other tests
    rec.create_start(other, R_DAY, now=R_DAY, code_commit="0" * 40)
    base = other.study / "quality" / "final"
    base.mkdir(parents=True)
    (base / "final_20270612T020000000000Z.json").write_bytes(rec._json_bytes(
        {"kind": "final", "status": ev.INVALID, "refillable": True, "inputs": [],
         "input_cutoff_utc": "2027-06-12T02:00:00+00:00"}))
    (base / "final_refill_reserved_20270612T030000000000Z.json").write_bytes(b"{}")  # stopped after reserving
    pending = lf.state_to_doc(lf.CellState.initial("A", "E0")) | {"risk": lf.RISK_STOP_PENDING,
                                                                    "risk_check": "final"}
    monkeypatch.setattr(rec, "cell_checkpoints", lambda roots_, *a: {"A/E0": (None, "x", pending)})
    assert rec.final_collection_state(other, CAL) == rec.FINAL_FROZEN
    assert rec.latest_quality(other, "final", "final")[1]["kind"] == "final"  # exact kind match


def test_final_check_refuses_refills_after_the_final_time_and_needs_coverage(tmp_path):
    mir = tmp_path / "mirror"  # the hash mirror with the final-check boundary
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    t = CAL.j0 + 365 * DAY + timedelta(hours=1, minutes=10)
    rec.collect(candle_client(t), ro, now=t, lookback=False, max_pages=5, utcnow=lambda: t,
                refill=(CAL.j0 + 300 * DAY, CAL.j0 + 302 * DAY), hash_mirror=mir)
    # a refill after the final-collection time is not the quality-only collection and no done record lists it
    with pytest.raises(rec.RecorderError, match="reconciles the evidence"):
        rec.write_quality(ro, "final", now=t + timedelta(minutes=5), cal=CAL, hash_mirror=mir)
    clean = roots(tmp_path / "b")
    rec.create_start(clean, R_DAY, now=R_DAY, code_commit="0" * 40)
    with pytest.raises(rec.RecorderError, match="quality-only collection"):
        rec.write_quality(clean, "final", now=t + timedelta(minutes=5), cal=CAL, hash_mirror=mir / "b")
    t2 = t + timedelta(minutes=10)
    rec.collect(candle_client(t2), clean, now=t2, lookback=False, max_pages=5, utcnow=lambda: t2, hash_mirror=mir / "b")
    _, q = rec.write_quality(clean, "final", now=t2 + timedelta(minutes=5), cal=CAL, hash_mirror=mir / "b")
    assert q["kind"] == "final"


def test_final_check_needs_the_quality_only_collection(study):
    ro, _, _ = study
    with pytest.raises(rec.RecorderError, match="quality-only collection"):
        rec.write_quality(ro, "final", now=CAL.j0 + 366 * DAY, cal=CAL)


def test_quality_records_need_committed_code_outside_fixture(tmp_path):
    study_roots = rec.Roots(tmp_path / "raw", tmp_path / "processed", "study")
    with pytest.raises(rec.RecorderError, match="study commands need the hash mirror"):  # D22
        rec.write_quality(study_roots, "readiness", now=R_DAY + 2 * DAY, r_day=R_DAY, code_commit="0" * 40,
                          clean=True)
    mir = tmp_path / "mirror"
    with pytest.raises(rec.RecorderError, match="committed code"):
        rec.write_quality(study_roots, "readiness", now=R_DAY + 2 * DAY, r_day=R_DAY, code_commit="0" * 40,
                          clean=False, hash_mirror=mir)
    with pytest.raises(rec.RecorderError, match="committed code"):
        rec.write_quality(study_roots, "readiness", now=R_DAY + 2 * DAY, r_day=R_DAY, clean=True, hash_mirror=mir)


def test_check_inputs_refuses_a_changed_pull(study, tmp_path):
    ro, _, _ = study
    q = json.loads(rec.quality_files(ro, MONDAY.strftime("%Y-%m-%d"), "weekly")[0].read_text(encoding="utf-8"))
    assert {i["dir"] for i in rec.check_inputs(ro, q).pulls} == {i["dir"] for i in q["inputs"]}
    forged = q | {"inputs": [dict(q["inputs"][0], pull_json_sha256="0" * 64)] + q["inputs"][1:]}
    with pytest.raises(rec.RecorderError, match="integrity"):
        rec.check_inputs(ro, forged)
    with pytest.raises(rec.RecorderError, match="integrity"):  # any outcome, not only PASS (review 2 MAJOR-05)
        rec.check_hashes(ro, forged | {"status": ev.INVALID})
    rec.check_hashes(ro, q)


def test_terminal_candidate_still_resolves_its_weekly_confirmation(study):
    ro, _, _ = study
    st = lf.CellState.initial("A", "E0")
    st.progress, st.risk, st.risk_check = lf.TERMINAL, lf.RISK_STOP_PENDING, lf.utc_iso(MONDAY)
    path, q = rec.confirmation_check(ro, st)
    assert q["kind"] == "weekly" and q["label"] == MONDAY.strftime("%Y-%m-%d")
    st.progress = lf.STOPPED_RISK
    assert rec.confirmation_check(ro, st) is None


def test_hold_keeps_the_stop_pending_and_blocks_the_final_report(tmp_path, monkeypatch):
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    day_run(ro, CAL.j0, lookback=True)
    lst = tmp_path / "interp.json"
    lst.write_text(json.dumps([{"id": 1, "reading": "a"}, {"id": 2, "reading": "b"}]), encoding="utf-8")
    h = rec.write_hold(ro, "A", reason="ambiguous fill rule", interpretations=lst, now=CAL.j0 + DAY,
                       code_commit="0" * 40, clean=False)
    assert json.loads(h.read_text(encoding="utf-8"))["interpretations"]["list"][1]["id"] == 2
    applied = []
    monkeypatch.setattr(rec, "confirmation_check", lambda roots_, cur: ("x", {"status": ev.NOT_EVALUATED}))
    monkeypatch.setattr(rec, "check_hashes", lambda *a: None)
    monkeypatch.setattr(rec, "apply_confirmation", lambda c, *a, **k: applied.append(c))  # None: wait
    t = CAL.j0 + DAY + timedelta(hours=1, minutes=10)
    rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t)
    assert applied == ["B"]  # A is held: its confirmation is never applied, its records continue
    assert rec.cell_checkpoints(ro)["A/E0"][1] == lf.utc_iso(CAL.j0 + DAY)
    # review 5 MINOR-03: interpretation files written after the day's run are published by lt-fwd-record
    interp = ro.study / "holds" / "interp_A_1" / lf.utc_iso(CAL.j0 + DAY)[:10] / "record.json"
    interp.parent.mkdir(parents=True)
    interp.write_bytes(rec._json_bytes({"id": 1}))
    t2 = t + timedelta(hours=2)
    written = rec.record(ro, now=t2, code_commit="0" * 40, clean=False, utcnow=lambda: t2)
    marker = json.loads([w for w in written if w.name.startswith("published_")][0].read_text(encoding="utf-8"))
    assert marker["quality_only"] is True and rec._rel(interp, ro) in rec._listed(ro)
    with pytest.raises(rec.RecorderError, match="nothing to record"):  # nothing new: no empty publication
        rec.record(ro, now=t2 + timedelta(minutes=1), code_commit="0" * 40, clean=False,
                   utcnow=lambda: t2 + timedelta(minutes=1))
    with pytest.raises(rec.RecorderError, match="hold exists"):
        rec.write_final_report(ro, now=CAL.j0 + 366 * DAY, code_commit="0" * 40, clean=False, declaration=DECL)
    assert any(a["kind"] == "HOLD" for a in rec.status_report(ro, now=CAL.j0 + DAY + timedelta(hours=3))["alerts"])


def test_daily_and_final_ledgers_differ_only_by_the_first_decision_check(study):
    ro, _, _ = study
    daily = rec.daily_ledger_records(ro, "A/E0")
    assert sorted(daily)[0] == lf.utc_iso(CAL.j0) and len(daily) == (MONDAY + DAY - CAL.j0).days + 1
    inputs = rec.load_inputs(ro, before=MONDAY + DAY + timedelta(hours=1, minutes=9))
    _, _, final = lf.run_path("A", "E0", inputs.daily, inputs.hourly, CAL, until=MONDAY)
    diffs = rec.ledger_differences(daily, final)
    # D12: the daily D_0 decision was INPUT_MISSING (the synthetic lines fail Q7); the final ledger decides
    assert diffs and diffs[0]["record_date"] == lf.utc_iso(CAL.j0) and "decision" in diffs[0]["fields"]
    timed = rec.ledger_differences(rec.daily_ledger_records(ro, "A/E0", with_time=True), final,
                                   rec.bucket_arrivals(ro, MONDAY + DAY + timedelta(hours=1, minutes=9)))
    assert timed[0]["record_date"] == lf.utc_iso(CAL.j0)
    assert timed[0]["possible_late_buckets"] == []  # nothing arrived late: the cause is D12
    assert all(d.get("may_follow_from") in (None, lf.utc_iso(CAL.j0)) for d in timed[1:])
    cut = rec.day_cutoff(ro, CAL.j0)
    assert cut is not None and set(rec.daily_ledger_records(ro, "A/E0", published_by=cut)) == {lf.utc_iso(CAL.j0)}
    assert rec.states_at(ro, CAL.j0 + 3 * DAY, cut)["A"].last_day == CAL.d0


def test_interrupted_batch_with_a_confirmation_restarts_cleanly(tmp_path, monkeypatch):
    # review 3 MAJOR-02: a cancellation and a date in one batch, stopped before the commit marker
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    day_run(ro, CAL.j0, lookback=True)
    q = {"kind": "weekly", "label": "x", "status": ev.NOT_EVALUATED, "input_cutoff_utc": "2026-06-12T01:09:00+00:00",
         "inputs": []}
    qpath = ro.study / "quality" / "x" / "weekly_20260612T010900000000Z.json"
    qpath.parent.mkdir(parents=True)
    qpath.write_bytes(rec._json_bytes(q))
    monkeypatch.setattr(rec, "confirmation_check", lambda roots_, cur: (qpath, q) if cur.strategy == "A" else None)

    def fake_apply(c, cur, q_, inputs, cal, record_date, rebuild=None):
        st = lf.state_from_doc(lf.state_to_doc(cur))
        st.risk_check = "final"
        return st, rec.DEFERRED_CHECK, {"measure_time": "2026-06-11T01:00:00Z"}
    monkeypatch.setattr(rec, "apply_confirmation", fake_apply)
    real_commit = rec.commit_run

    def crash(*a, **k):
        raise RuntimeError("power cut before the commit marker")
    monkeypatch.setattr(rec, "commit_run", crash)
    t = CAL.j0 + DAY + timedelta(hours=1, minutes=10)
    with pytest.raises(RuntimeError):
        rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t)
    (ro.study / "record.lock").unlink(missing_ok=True)
    assert list((ro.study / "records").rglob("end_state_*_confirm-A.json"))  # the unpublished batch survives
    monkeypatch.setattr(rec, "commit_run", real_commit)
    t2 = t + timedelta(minutes=5)
    written = rec.record(ro, now=t2, code_commit="0" * 40, clean=False, utcnow=lambda: t2)
    assert any(p.name.endswith("_confirm-A.json") for p in written)  # no integrity stop; applied again
    # review 4 MAJOR-02: a restore that loses the confirmation's check record stops checkpoint loading
    moved = qpath.with_name("lost.bak")
    qpath.rename(moved)
    with pytest.raises(rec.RecorderError, match="check record"):
        rec.cell_checkpoints(ro)
    moved.rename(qpath)
    assert rec.cell_checkpoints(ro)


def test_monday_quality_only_run_keeps_the_study_loadable(tmp_path):
    # review 4 MAJOR-01: Monday 01:10 record, a second run after 02:00 writes only the weekly check, Tuesday record
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    day = CAL.j0
    while day <= MONDAY:
        t_collect = day + timedelta(hours=1, minutes=6)
        rec.collect(candle_client(t_collect), ro, now=t_collect, lookback=day == CAL.j0, max_pages=60,
                    utcnow=lambda: t_collect)
        t = day + timedelta(hours=1, minutes=10)
        rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t)
        day += DAY
    t = MONDAY + timedelta(hours=2, minutes=10)
    written = rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t)
    marker = json.loads([w for w in written if w.name.startswith("published_")][0].read_text(encoding="utf-8"))
    assert marker["runs"] == [] and marker["quality_only"] is True
    assert rec.cell_checkpoints(ro)["A/E0"][1] == lf.utc_iso(MONDAY)
    t_collect = MONDAY + DAY + timedelta(hours=1, minutes=6)
    rec.collect(candle_client(t_collect), ro, now=t_collect, lookback=False, max_pages=60, utcnow=lambda: t_collect)
    t = MONDAY + DAY + timedelta(hours=1, minutes=10)
    rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t)
    assert rec.cell_checkpoints(ro)["A/E0"][1] == lf.utc_iso(MONDAY + DAY)
    last = sorted((ro.study / "records" / (MONDAY + DAY).strftime("%Y-%m-%d")).glob("run_*.json"))[-1]
    assert rec.replay_run(ro, last, code_commit="0" * 40) == []


def test_final_check_stops_on_lost_committed_evidence(study, tmp_path):
    # review 5 MAJOR-01/02: a partial restore that loses a listed snapshot or pull file
    ro, _, _ = study
    assert rec.history_problems(ro) == []
    pull = sorted(d for d in ro.candles.iterdir() if rec._rel(d / "pull.json", ro) in rec._listed(ro))[0]
    small = roots(tmp_path / "small")
    rec.create_start(small, R_DAY, now=R_DAY, code_commit="0" * 40)
    snap = small.orderbook / CAL.j0.strftime("%Y-%m-%d") / "snapshot_meta.json"
    snap.parent.mkdir(parents=True)
    snap.write_bytes(rec._json_bytes({"valid": False}))
    day_run(small, CAL.j0, lookback=True)
    assert rec._rel(snap, small) in rec._listed(small)
    for r, victim in ((small, snap), (ro, pull / "pull.json")):
        moved = tmp_path / "moved.bak"
        victim.rename(moved)
        try:
            assert rec._rel(victim, r) in rec.history_problems(r)
            with pytest.raises(rec.RecorderError, match="committed evidence is missing"):
                rec.write_quality(r, "final", now=CAL.j0 + 366 * DAY, cal=CAL)
        finally:
            moved.rename(victim)
    assert rec.history_problems(ro) == []


def test_final_recheck_keeps_the_initial_final_inputs_and_one_reservation(study, tmp_path, monkeypatch):
    mir = tmp_path / "mirror"  # the hash mirror with the final-check boundary
    # review 6 MAJOR-01 and MINOR-02
    other = rec.Roots(tmp_path / "own", tmp_path / "p", "fixture")  # no refill pulls of other tests
    rec.create_start(other, R_DAY, now=R_DAY, code_commit="0" * 40)
    t0 = CAL.j0 + 300 * DAY + timedelta(hours=1, minutes=6)
    rec.collect(candle_client(t0), other, now=t0, lookback=False, max_pages=5, utcnow=lambda: t0, hash_mirror=mir)
    pull = sorted(d for d in other.candles.iterdir() if (d / "pull.json").is_file())[0]
    first = {"dir": pull.name, "pull_json_sha256": rec.sha256_file(pull / "pull.json")}
    q = other.study / "quality" / "final" / "final_20270612T020000000000Z.json"
    q.parent.mkdir(parents=True)
    q.write_bytes(rec._json_bytes({"kind": "final", "status": ev.INVALID, "refillable": True, "inputs": [first],
                                   "input_cutoff_utc": "2027-06-12T02:00:00+00:00"}))
    rec.write_final_boundary(other, mir, datetime(2027, 6, 12, 2, tzinfo=UTC))  # as the final check does
    pending = lf.state_to_doc(lf.CellState.initial("A", "E0")) | {"risk": lf.RISK_STOP_PENDING,
                                                                    "risk_check": "final"}
    monkeypatch.setattr(rec, "cell_checkpoints", lambda roots_, *a: {"A/E0": (None, "x", pending)})
    t = datetime(2027, 6, 13, 1, 10, tzinfo=UTC)  # a pull time no other test of the shared study uses
    rng = (datetime(2027, 6, 1, tzinfo=UTC), datetime(2027, 6, 3, tzinfo=UTC))
    with monkeypatch.context() as m:  # two overlapping invocations that both saw the exception open
        m.setattr(rec, "final_collection_state", lambda *a: rec.FINAL_REFILL_OPEN)
        rec.collect(candle_client(t), other, now=t, lookback=False, max_pages=5, utcnow=lambda: t, refill=rng, hash_mirror=mir)
        with pytest.raises(rec.RecorderError, match="already reserved"):
            rec.collect(candle_client(t), other, now=t, lookback=False, max_pages=5, utcnow=lambda: t, refill=rng, hash_mirror=mir)
    assert rec.final_collection_state(other, CAL) == rec.FINAL_REFILL_DONE
    t2 = t + timedelta(minutes=10)
    moved = tmp_path / "moved"
    pull.rename(moved)
    try:
        with pytest.raises(rec.RecorderError, match="initial final check"):
            rec.write_quality(other, "final_recheck", now=t2, cal=CAL, hash_mirror=mir)
    finally:
        moved.rename(pull)
    _, rq = rec.write_quality(other, "final_recheck", now=t2, cal=CAL, hash_mirror=mir)
    assert first["dir"] in {x["dir"] for x in rq["inputs"]}


def test_missed_dates_are_recovered_before_a_confirmation(tmp_path, monkeypatch):
    # review 7 MAJOR-01: two missed recording days, then a run that also confirms: the missed dates are recorded
    # (G1 missing) while the stop is pending, and the confirmation is made on that recovered state
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    day_run(ro, CAL.j0, lookback=True)
    day_run(ro, CAL.j0 + DAY)
    for d in (CAL.j0 + 2 * DAY, CAL.j0 + 3 * DAY):  # collection runs, recording does not
        tc = d + timedelta(hours=1, minutes=6)
        rec.collect(candle_client(tc), ro, now=tc, lookback=False, max_pages=60, utcnow=lambda: tc)
    q = {"kind": "weekly", "label": "x", "status": ev.NOT_EVALUATED, "inputs": [],
         "input_cutoff_utc": "2026-06-14T01:09:00+00:00"}
    seen = []
    monkeypatch.setattr(rec, "confirmation_check", lambda roots_, cur: ("x", q) if cur.strategy == "A" else None)

    def fake_apply(c, cur, q_, inputs, cal, record_date, rebuild=None):
        seen.append((record_date, list(cur.g1_missing)))
        return None  # wait (NOT_EVALUATED defers)
    monkeypatch.setattr(rec, "apply_confirmation", fake_apply)
    day_run(ro, CAL.j0 + 4 * DAY)
    (record_date, missing), = seen
    assert record_date == CAL.j0 + 3 * DAY  # yesterday: recovered before the confirmation
    assert {(CAL.j0 + 2 * DAY).strftime("%Y-%m-%d"), (CAL.j0 + 3 * DAY).strftime("%Y-%m-%d")} <= set(missing)
    assert rec.cell_checkpoints(ro)["A/E0"][1] == lf.utc_iso(CAL.j0 + 4 * DAY)


def test_run_path_at_a_run_time_equals_the_daily_path(study):
    # run_path(now=) steps as a record run at that time does (open fill searches stay open, D9)
    ro, _, _ = study
    t = MONDAY + timedelta(hours=1, minutes=10)
    inputs = rec.load_inputs(ro, before=t)
    day = CAL.day_of_record_date(MONDAY)
    rebuilt, _, _ = lf.run_path("B2", "E0", inputs.daily, inputs.hourly, CAL, until=day, now=t)
    _, rdate, cell = [v for k, v in rec.cell_checkpoints(ro).items() if k == "B2/E0"][0]
    runs = sorted((ro.study / "records" / MONDAY.strftime("%Y-%m-%d")).glob("end_state_*.json"))
    recorded = json.loads(runs[0].read_text(encoding="utf-8"))["cells"]["B2/E0"]
    drop = {"g1_missing", "g1_consecutive", "g1_longest"}
    got = {k: v for k, v in lf.state_to_doc(rebuilt).items() if k not in drop}
    assert got == {k: v for k, v in recorded.items() if k not in drop}
    assert rdate >= lf.utc_iso(MONDAY) and cell


def test_final_steps_wait_for_the_study_lock(tmp_path):
    # review 7 MINOR-03: a running refill (or record) holds the lock; the final check and report do not start
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    with rec.StudyLock(ro):
        with pytest.raises(rec.RecorderError, match="another record run"):
            rec.write_final_report(ro, now=CAL.j0 + 366 * DAY, code_commit="0" * 40, clean=False, declaration=DECL)
        with pytest.raises(rec.RecorderError, match="another record run"):
            rec.write_quality(ro, "final", now=CAL.j0 + 366 * DAY, cal=CAL)



def test_a_cancel_writes_a_hold_and_stops_recording_the_candidate(tmp_path, monkeypatch):
    # D18 (user's decision 2026-12-23): a confirmation that would cancel the stop is the user's procedure
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    day_run(ro, CAL.j0, lookback=True)
    q = {"kind": "weekly", "label": "x", "status": ev.PASS, "inputs": [],
         "input_cutoff_utc": "2026-06-12T01:09:00+00:00"}
    qpath = ro.study / "quality" / "x" / "weekly_20260612T010900000000Z.json"
    qpath.parent.mkdir(parents=True)
    qpath.write_bytes(rec._json_bytes(q))
    monkeypatch.setattr(rec, "confirmation_check", lambda roots_, cur: (qpath, q) if cur.strategy == "A" else None)
    monkeypatch.setattr(rec, "check_inputs", lambda *a: None)
    monkeypatch.setattr(rec, "apply_confirmation", lambda c, cur, *a: (
        cur, rec.CANCELLED_STOP, {"confirmation": {"exceeded": False}, "user_procedure": "user"}))
    day_run(ro, CAL.j0 + DAY)
    (h,) = rec.holds(ro, "A")
    doc = json.loads(h.read_text(encoding="utf-8"))
    assert doc["kind"] == rec.CANCEL_HOLD and doc["check_file"]["sha256"] == rec.sha256_file(qpath)
    assert rec.recording_stopped(ro, "A") and not rec.recording_stopped(ro, "B")
    cps = rec.cell_checkpoints(ro)
    assert cps["A/E0"][1] == lf.utc_iso(CAL.j0) and cps["B/E0"][1] == lf.utc_iso(CAL.j0 + DAY)
    assert rec._rel(h, ro) in rec._listed(ro)  # published by that run's hash file
    day_run(ro, CAL.j0 + 2 * DAY)  # later runs leave A alone
    assert rec.cell_checkpoints(ro)["A/E0"][1] == lf.utc_iso(CAL.j0) and len(rec.holds(ro, "A")) == 1


def test_final_report_needs_every_committed_run_to_replay(study, monkeypatch):
    # review 9 MAJOR-3: full-period G4 before any grade
    ro, _, _ = study
    assert rec.replay_all(ro, "0" * 40, CAL.j0 + 364 * DAY)["status"] == "MATCH"
    monkeypatch.setattr(rec, "replay_run", lambda *a, **k: ["cells"])
    assert rec.replay_all(ro, "0" * 40, CAL.j0 + 364 * DAY)["mismatches"]



def test_lost_refill_done_record_is_unresolved_and_blocks_grading(study, tmp_path, monkeypatch):
    mir = tmp_path / "mirror"  # the hash mirror with the final-check boundary
    # review 10 MAJOR-01: reserved, refill pulls exist, done record gone (stopped mid-refill or a partial restore)
    ro, _, _ = study
    other = rec.Roots(tmp_path / "own", tmp_path / "p", "fixture")  # no refill pulls of other tests
    rec.create_start(other, R_DAY, now=R_DAY, code_commit="0" * 40)
    q = other.study / "quality" / "final" / "final_20270612T020000000000Z.json"
    q.parent.mkdir(parents=True)
    q.write_bytes(rec._json_bytes({"kind": "final", "status": ev.INVALID, "refillable": True, "inputs": [],
                                   "input_cutoff_utc": "2027-06-12T02:00:00+00:00"}))
    pending = lf.state_to_doc(lf.CellState.initial("A", "E0")) | {"risk": lf.RISK_STOP_PENDING,
                                                                    "risk_check": "final"}
    monkeypatch.setattr(rec, "cell_checkpoints", lambda roots_, *a: {"A/E0": (None, "x", pending)})
    t = datetime(2027, 6, 14, 1, 10, tzinfo=UTC)  # a pull time no other test of the shared study uses
    rng = (datetime(2027, 6, 1, tzinfo=UTC), datetime(2027, 6, 3, tzinfo=UTC))
    rec.collect(candle_client(t), other, now=t, lookback=False, max_pages=5, utcnow=lambda: t, refill=rng, hash_mirror=mir)
    (done,) = rec.quality_files(other, "final", rec.REFILL_DONE)
    kept = tmp_path / "done.bak"
    done.rename(kept)
    with pytest.raises(rec.RecorderError, match="restored on its own"):  # the journal stops it first (D22)
        rec.write_final_report(other, now=t, code_commit="0" * 40, clean=False, declaration=DECL, hash_mirror=mir)
    jdone = _drop_journal(other, mir, done, tmp_path)  # without the journal copy the older guards still hold
    try:
        assert rec.final_collection_state(other, CAL) == rec.FINAL_REFILL_UNRESOLVED
        with pytest.raises(rec.RecorderError, match="reconciles the evidence"):
            rec.write_final_report(other, now=t, code_commit="0" * 40, clean=False, declaration=DECL, hash_mirror=mir)
        with pytest.raises(rec.RecorderError, match="after the one final re-collection"):
            rec.write_quality(other, "final_recheck", now=t + timedelta(minutes=5), cal=CAL, hash_mirror=mir)
        with pytest.raises(rec.RecorderError, match="final check has started"):
            rec.collect(candle_client(t), other, now=t, lookback=False, max_pages=5, utcnow=lambda: t, refill=rng, hash_mirror=mir)
    finally:
        kept.rename(done)
        jdone[1].rename(jdone[0])
    assert rec.final_collection_state(other, CAL) == rec.FINAL_REFILL_DONE
    # review 11 MAJOR-01: the study folder restored to before the reservation, the refill pulls kept
    gone = tmp_path / "gone"
    gone.mkdir()
    for f in [done, *rec.quality_files(other, "final", rec.REFILL_RESERVED),
              other.study / "quality" / "final" / rec.REFILL_SLOT]:
        f.rename(gone / f.name)
        _drop_journal(other, mir, gone / f.name, tmp_path, rel=f)
    assert rec.final_collection_state(other, CAL) == rec.FINAL_REFILL_UNRESOLVED  # no second refill
    with pytest.raises(rec.RecorderError, match="final check has started"):
        rec.collect(candle_client(t), other, now=t, lookback=False, max_pages=5, utcnow=lambda: t, refill=rng, hash_mirror=mir)
    # review 12 MAJOR-01: restored to before the initial final check too: no new final check, no refill
    q.rename(gone / q.name)
    _drop_journal(other, mir, gone / q.name, tmp_path, rel=q)
    assert rec.final_collection_state(other, CAL) == rec.FINAL_REFILL_UNRESOLVED
    with pytest.raises(rec.RecorderError, match="reconciles the evidence"):
        rec.write_quality(other, "final", now=t + timedelta(minutes=5), cal=CAL, hash_mirror=mir)
    with pytest.raises(rec.RecorderError, match="final check has started"):
        rec.collect(candle_client(t), other, now=t, lookback=False, max_pages=5, utcnow=lambda: t, refill=rng, hash_mirror=mir)


def test_final_report_gate_refuses_on_a_g4_mismatch(tmp_path, monkeypatch):
    # review 10 MINOR-01: the replay result gates the final report itself
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    monkeypatch.setattr(rec, "final_quality", lambda roots_: (Path("q.json"), {"kind": "final", "status": ev.PASS}))
    monkeypatch.setattr(rec, "final_collection_state", lambda *a: rec.FINAL_FROZEN)
    monkeypatch.setattr(rec, "_require_records_through", lambda *a: {})
    monkeypatch.setattr(rec, "history_problems", lambda roots_: [])
    monkeypatch.setattr(rec, "replay_all", lambda *a: {"runs": 3, "status": "MISMATCH",
                                                        "mismatches": [{"run_file": "x", "differences": ["cells"]}]})
    graded = []
    monkeypatch.setattr(rec, "check_inputs", lambda *a: graded.append(a))
    monkeypatch.setattr(rec, "boundary_problem", lambda *a: None)
    monkeypatch.setattr(rec, "read_boundary", lambda *a: {"kind": "final_boundary"})
    with pytest.raises(rec.RecorderError, match="G4: committed runs do not replay"):
        rec.write_final_report(ro, now=CAL.j0 + 366 * DAY, code_commit="0" * 40, clean=False, declaration=DECL,
                               hash_mirror=tmp_path / "mirror")
    assert graded == [] and not (ro.study / "reports").exists()


def test_cancel_hold_survives_an_interrupted_run(tmp_path, monkeypatch):
    # review 10 MINOR-02: the hold is written, the run stops before its commit marker, the next run goes on
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    day_run(ro, CAL.j0, lookback=True)
    q = {"kind": "weekly", "label": "x", "status": ev.PASS, "inputs": [],
         "input_cutoff_utc": "2026-06-12T01:09:00+00:00"}
    qpath = ro.study / "quality" / "x" / "weekly_20260612T010900000000Z.json"
    qpath.parent.mkdir(parents=True)
    qpath.write_bytes(rec._json_bytes(q))
    monkeypatch.setattr(rec, "confirmation_check", lambda roots_, cur: (qpath, q) if cur.strategy == "A" else None)
    monkeypatch.setattr(rec, "check_inputs", lambda *a: None)
    monkeypatch.setattr(rec, "apply_confirmation", lambda c, cur, *a: (
        cur, rec.CANCELLED_STOP, {"confirmation": {"exceeded": False}, "user_procedure": "user"}))
    real_commit = rec.commit_run

    def crash(*a, **k):
        raise RuntimeError("power cut before the commit marker")
    monkeypatch.setattr(rec, "commit_run", crash)
    with pytest.raises(RuntimeError):
        day_run(ro, CAL.j0 + DAY)
    (h,) = rec.holds(ro, "A")
    original = h.read_bytes()
    monkeypatch.setattr(rec, "commit_run", real_commit)
    t = CAL.j0 + DAY + timedelta(hours=1, minutes=20)
    rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t)
    assert rec.holds(ro, "A") == [h] and h.read_bytes() == original  # kept as it was, not written again
    assert rec._rel(h, ro) in rec._listed(ro)
    cps = rec.cell_checkpoints(ro)
    assert cps["A/E0"][1] == lf.utc_iso(CAL.j0) and cps["B/E0"][1] == lf.utc_iso(CAL.j0 + DAY)
    assert any(a["kind"] == "HOLD" for a in rec.status_report(ro, now=t + timedelta(hours=1))["alerts"])
    with pytest.raises(rec.RecorderError, match="hold exists"):
        rec.write_final_report(ro, now=CAL.j0 + 366 * DAY, code_commit="0" * 40, clean=False, declaration=DECL)


def test_final_boundary_stops_a_study_restored_to_before_the_final_check(tmp_path):
    # review 13 MAJOR-01: no refill and no pending confirmation; the study folder restored on its own
    ro, mir = roots(tmp_path), tmp_path / "mirror"
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    t = CAL.j0 + 365 * DAY + timedelta(hours=1, minutes=10)
    with pytest.raises(rec.RecorderError, match="hash mirror is required"):
        rec.collect(candle_client(t), ro, now=t, lookback=False, max_pages=5, utcnow=lambda: t)
    rec.collect(candle_client(t), ro, now=t, lookback=False, max_pages=5, utcnow=lambda: t, hash_mirror=mir)
    with pytest.raises(rec.RecorderError, match="hash mirror is required"):
        rec.write_quality(ro, "final", now=t + timedelta(minutes=5), cal=CAL)
    path, q = rec.write_quality(ro, "final", now=t + timedelta(minutes=5), cal=CAL, hash_mirror=mir)
    boundary = rec.read_boundary(ro, mir)
    assert boundary is not None and boundary["input_cutoff_utc"] == q["input_cutoff_utc"]
    assert rec.boundary_problem(ro, mir) is None
    gone = tmp_path / "gone"
    gone.mkdir()
    path.rename(gone / path.name)  # the restore: the final check is gone, the raw pulls and the mirror stay
    with pytest.raises(rec.RecorderError, match="restored on its own"):  # the journal stops it first (D22)
        rec.write_quality(ro, "final", now=t + timedelta(minutes=20), cal=CAL, hash_mirror=mir)
    _drop_journal(ro, mir, gone / path.name, tmp_path, rel=path)  # without it, the boundary still holds
    t2 = t + timedelta(minutes=20)
    with pytest.raises(rec.RecorderError, match="final check has started"):
        rec.collect(candle_client(t2), ro, now=t2, lookback=False, max_pages=5, utcnow=lambda: t2, hash_mirror=mir)
    with pytest.raises(rec.RecorderError, match="final check has started"):
        rec.write_quality(ro, "final", now=t2, cal=CAL, hash_mirror=mir)
    with pytest.raises(rec.RecorderError):
        rec.write_final_report(ro, now=t2, code_commit="0" * 40, clean=False, declaration=DECL, hash_mirror=mir)
    assert sorted(f.name for f in (ro.study / "quality" / "final").iterdir()) == []


def test_weekly_recheck_is_refused_after_the_final_check(tmp_path):
    # review 13 MINOR-02 (D17)
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    q = ro.study / "quality" / "final" / "final_20270612T020000000000Z.json"
    q.parent.mkdir(parents=True)
    q.write_bytes(rec._json_bytes({"kind": "final", "status": ev.PASS, "refillable": False, "inputs": [],
                                   "input_cutoff_utc": "2027-06-12T02:00:00+00:00"}))
    with pytest.raises(rec.RecorderError, match="no weekly recheck after it"):
        rec.write_quality(ro, "recheck", now=datetime(2027, 6, 12, 3, tzinfo=UTC), cal=CAL, monday=MONDAY)


def test_ledger_differences_report_every_decision_field_but_not_run_metadata():
    # review 13 MINOR-01: the same target with another signal value is a difference
    day = "2027-01-04T00:00:00Z"
    base = {"record_date": day, "decision": {"result": "HOLD", "new": None, "target": 1.0, "signal": 0.5},
            "e0_fill": {"status": "NONE", "fill": None}, "measure": {"equity": 1.0}}
    other = base | {"decision": base["decision"] | {"signal": 0.6}}
    assert [d["fields"] for d in rec.ledger_differences({day: base}, [other])] == [["decision"]]
    late = base | {"recorded_utc": "2027-01-05T01:10:00Z", "decision": base["decision"] | {"run_utc": "x"}}
    assert rec.ledger_differences({day: base}, [late]) == []


def test_record_refuses_a_study_folder_restored_to_an_earlier_consistent_state(tmp_path):
    # review 14 MAJOR-01: three published days lost by restoring the study folder alone; mirror and raw kept
    ro, mir = roots(tmp_path), tmp_path / "mirror"
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    backup = tmp_path / "backup"
    day = CAL.j0
    for i in range(4):
        tc = day + timedelta(hours=1, minutes=6)
        rec.collect(candle_client(tc), ro, now=tc, lookback=i == 0, max_pages=60, utcnow=lambda: tc)
        t = day + timedelta(hours=1, minutes=10)
        rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t, hash_mirror=mir)
        if i == 0:
            shutil.copytree(ro.study, backup)  # a consistent backup after the first day
        day += DAY
    assert rec.rollback_evidence(ro, mir) == []
    later = tmp_path / "later"
    ro.study.rename(later)
    shutil.copytree(backup, ro.study)  # the restore; the later history stays for the user
    assert rec.history_problems(ro) == []  # a coherent shorter history: no integrity failure by itself
    assert any("only in the mirror" in p for p in rec.rollback_evidence(ro, mir))
    tc = day + timedelta(hours=1, minutes=6)
    rec.collect(candle_client(tc), ro, now=tc, lookback=False, max_pages=60, utcnow=lambda: tc)
    t = day + timedelta(hours=1, minutes=10)
    with pytest.raises(rec.RecorderError, match="restored on its own"):
        rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t, hash_mirror=mir)
    assert not (ro.study / "records" / (CAL.j0 + DAY).strftime("%Y-%m-%d")).exists()  # nothing recovered
    with pytest.raises(rec.RecorderError, match="restored on its own"):
        rec.write_quality(ro, "final", now=CAL.j0 + 365 * DAY + timedelta(hours=1, minutes=15), cal=CAL,
                          hash_mirror=mir)
    assert rec.read_boundary(ro, mir) is None  # refused before the boundary is written


def test_final_report_refuses_a_final_check_that_is_not_the_boundary_one(tmp_path):
    # review 14 MINOR-02: the boundary-specific refusals of the final report
    ro, mir = roots(tmp_path), tmp_path / "mirror"
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    q = ro.study / "quality" / "final" / "final_20270612T020000000000Z.json"
    q.parent.mkdir(parents=True)
    q.write_bytes(rec._json_bytes({"kind": "final", "status": ev.PASS, "refillable": False, "inputs": [],
                                   "input_cutoff_utc": "2027-06-12T02:00:00+00:00"}))
    t = datetime(2027, 6, 12, 3, tzinfo=UTC)
    kw = {"now": t, "code_commit": "0" * 40, "clean": False, "declaration": DECL}
    with pytest.raises(rec.RecorderError, match="hash mirror is required"):
        rec.write_final_report(ro, **kw)
    with pytest.raises(rec.RecorderError, match="boundary is missing from the hash mirror"):
        rec.write_final_report(ro, **kw, hash_mirror=mir)
    rec.write_final_boundary(ro, mir, datetime(2027, 6, 12, 1, 50, tzinfo=UTC))  # another (earlier) final check
    with pytest.raises(rec.RecorderError, match="lacks that final check"):
        rec.write_final_report(ro, **kw, hash_mirror=mir)


def test_status_does_not_advise_a_weekly_recheck_after_the_final_check(study, tmp_path):
    # review 14 MINOR-01
    ro, mirror, _ = study
    other = rec.Roots(ro.raw, tmp_path / "p", "fixture")
    shutil.copytree(ro.study, other.study)
    weekly = sorted((other.study / "quality").glob("*/weekly_*.json"))[0]
    doc = json.loads(weekly.read_text(encoding="utf-8"))
    weekly.write_bytes(rec._json_bytes(doc | {"status": ev.INVALID}))
    now = MONDAY + 2 * DAY + timedelta(hours=3)
    before = [a for a in rec.status_report(other, now=now)["alerts"] if a["kind"] == "QUALITY_INVALID"]
    assert before and "recheck" in before[0]["detail"] and "final check has started" not in before[0]["detail"]
    q = other.study / "quality" / "final" / "final_20270612T020000000000Z.json"
    q.parent.mkdir(parents=True)
    q.write_bytes(rec._json_bytes({"kind": "final", "status": ev.PASS, "refillable": False, "inputs": [],
                                   "input_cutoff_utc": "2027-06-12T02:00:00+00:00"}))
    after = [a for a in rec.status_report(other, now=now)["alerts"] if a["kind"] == "QUALITY_INVALID"]
    assert after and "final check has started" in after[0]["detail"] and "lt-fwd-quality" not in after[0]["detail"]


def test_study_records_need_the_hash_mirror(tmp_path):
    # review 15 MAJOR-01: the study mode publishes only with evidence outside the study folder
    st = rec.Roots(tmp_path / "raw", tmp_path / "processed", "study")
    rec.create_start(st, R_DAY, now=R_DAY, code_commit="0" * 40, hash_mirror=tmp_path / "mirror")
    t = CAL.j0 + timedelta(hours=1, minutes=10)
    with pytest.raises(rec.RecorderError, match="study commands need the hash mirror"):
        rec.record(st, now=t, code_commit="0" * 40, clean=True, utcnow=lambda: t)


def test_publication_interrupted_before_its_mirror_copy_then_restored_is_refused(tmp_path, monkeypatch):
    # review 15 MAJOR-01: local publication done, mirror copy not, then the study folder restored to the day before
    ro, mir = roots(tmp_path), tmp_path / "mirror"
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    backup = tmp_path / "backup"
    day = CAL.j0
    for i in range(3):
        tc = day + timedelta(hours=1, minutes=6)
        rec.collect(candle_client(tc), ro, now=tc, lookback=i == 0, max_pages=60, utcnow=lambda: tc)
        t = day + timedelta(hours=1, minutes=10)
        if i == 1:
            shutil.copytree(ro.study, backup)  # the backup before day 2
            with monkeypatch.context() as m:
                m.setattr(rec, "mirror_hashes", lambda *a: (_ for _ in ()).throw(KeyboardInterrupt()))
                with pytest.raises(KeyboardInterrupt):
                    rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t, hash_mirror=mir)
            assert list((ro.study / "hashes" / day.strftime("%Y-%m-%d")).glob("published_*.json"))  # published
            later = tmp_path / "later"
            ro.study.rename(later)
            shutil.copytree(backup, ro.study)  # the restore; no mirror copy of day 2 exists
            assert not any("only in the mirror" in x for x in rec.mirror_problems(ro, mir))
        else:
            rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t, hash_mirror=mir)
            day += DAY
            continue
        day += DAY
        tc = day + timedelta(hours=1, minutes=6)
        rec.collect(candle_client(tc), ro, now=tc, lookback=False, max_pages=60, utcnow=lambda: tc)
        t = day + timedelta(hours=1, minutes=10)
        assert any("publication intent" in x for x in rec.rollback_evidence(ro, mir))
        with pytest.raises(rec.RecorderError, match="restored on its own"):
            rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t, hash_mirror=mir)
        assert not (ro.study / "records" / (day - DAY).strftime("%Y-%m-%d")).exists()  # day 2 not recovered
        break


def test_run_stopped_before_its_marker_is_not_a_rollback(tmp_path, monkeypatch):
    # an intent whose hash file the study still holds: the run stopped before publishing (D14); the next run goes on
    ro, mir = roots(tmp_path), tmp_path / "mirror"
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    tc = CAL.j0 + timedelta(hours=1, minutes=6)
    rec.collect(candle_client(tc), ro, now=tc, lookback=True, max_pages=60, utcnow=lambda: tc)
    t = CAL.j0 + timedelta(hours=1, minutes=10)
    with monkeypatch.context() as m:
        m.setattr(rec, "commit_run", lambda *a, **k: (_ for _ in ()).throw(KeyboardInterrupt()))
        with pytest.raises(KeyboardInterrupt):
            rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t, hash_mirror=mir)
    assert list(rec.intent_dir(ro, mir).glob("intent_*.json")) and rec.rollback_evidence(ro, mir) == []
    t2 = t + timedelta(minutes=5)
    written = rec.record(ro, now=t2, code_commit="0" * 40, clean=False, utcnow=lambda: t2, hash_mirror=mir)
    assert any(w.name.startswith("published_") for w in written) and rec.rollback_evidence(ro, mir) == []


def test_journal_refuses_a_second_recheck_after_the_first_was_lost_in_a_restore(tmp_path):
    # review 16 MAJOR-01: the standalone recheck is journaled before it is written; a restore that loses it stops
    # every study command instead of allowing another recheck
    ro, mir = roots(tmp_path), tmp_path / "mirror"
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    day = CAL.j0
    while day <= MONDAY + DAY:
        tc = day + timedelta(hours=1, minutes=6)
        rec.collect(candle_client(tc), ro, now=tc, lookback=day == CAL.j0, max_pages=60, utcnow=lambda: tc,
                    hash_mirror=mir)
        t = day + timedelta(hours=1, minutes=10)
        rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t, hash_mirror=mir)
        day += DAY
    backup = tmp_path / "backup"
    shutil.copytree(ro.study, backup)
    weekly = rec.latest_quality(ro, MONDAY.strftime("%Y-%m-%d"), "weekly")
    assert weekly is not None
    t = MONDAY + DAY + timedelta(hours=3)
    path, _ = rec.write_quality(ro, "recheck", now=t, cal=CAL, monday=MONDAY, hash_mirror=mir)
    assert (rec.journal_dir(ro, mir) / path.relative_to(ro.study)).read_bytes() == path.read_bytes()
    assert rec.rollback_evidence(ro, mir) == []
    ro.study.rename(tmp_path / "later")
    shutil.copytree(backup, ro.study)  # the restore: the recheck is gone, the journal keeps it
    assert any("(journal)" in x for x in rec.rollback_evidence(ro, mir))
    with pytest.raises(rec.RecorderError, match="restored on its own"):
        rec.write_quality(ro, "recheck", now=t + timedelta(hours=1), cal=CAL, monday=MONDAY, hash_mirror=mir)
    t2 = MONDAY + 2 * DAY + timedelta(hours=1, minutes=10)
    with pytest.raises(rec.RecorderError, match="restored on its own"):
        rec.record(ro, now=t2, code_commit="0" * 40, clean=False, utcnow=lambda: t2, hash_mirror=mir)
    interp = tmp_path / "i.json"
    interp.write_text("[]", encoding="utf-8")
    with pytest.raises(rec.RecorderError, match="restored on its own"):
        rec.write_hold(ro, "A", reason="x", interpretations=interp, now=t2, code_commit="0" * 40, clean=False,
                       hash_mirror=mir)
    with pytest.raises(rec.RecorderError, match="restored on its own"):
        rec.write_interim_report(ro, 1, now=t2, code_commit="0" * 40, clean=False, hash_mirror=mir)
    with pytest.raises(rec.RecorderError, match="restored on its own"):
        rec.collect(candle_client(t2), ro, now=t2, lookback=False, max_pages=60, utcnow=lambda: t2,
                    hash_mirror=mir)


@pytest.mark.parametrize("change", ["missing", "changed"])
def test_publication_intent_refuses_the_final_steps(tmp_path, change):
    # review 16 NOTE-01: final check, final recheck and final report against an intent whose hash file is gone or
    # changed (an intent with its hash file intact is covered by test_run_stopped_before_its_marker_is_not_a_rollback)
    ro, mir = roots(tmp_path), tmp_path / "mirror"
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    tc = CAL.j0 + timedelta(hours=1, minutes=6)
    rec.collect(candle_client(tc), ro, now=tc, lookback=True, max_pages=60, utcnow=lambda: tc)
    t = CAL.j0 + timedelta(hours=1, minutes=10)
    rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t)  # no mirror: no journal
    manifest = sorted((ro.study / "hashes").rglob("daily_hashes_*.json"))[-1]
    rec.write_publication_intent(ro, manifest, [], mir, utcnow=lambda: t)
    if change == "missing":
        manifest.rename(tmp_path / manifest.name)
    else:
        manifest.write_bytes(manifest.read_bytes() + b" ")
    assert any("publication intent" in x for x in rec.rollback_evidence(ro, mir))
    tf = CAL.j0 + 365 * DAY + timedelta(hours=1, minutes=15)
    for call in (lambda: rec.write_quality(ro, "final", now=tf, cal=CAL, hash_mirror=mir),
                 lambda: rec.write_quality(ro, "final_recheck", now=tf, cal=CAL, hash_mirror=mir),
                 lambda: rec.write_final_report(ro, now=tf, code_commit="0" * 40, clean=False, declaration=DECL,
                                                hash_mirror=mir)):
        with pytest.raises(rec.RecorderError, match="restored on its own"):
            call()
    assert rec.read_boundary(ro, mir) is None


def _drop_journal(ro, mir, f, tmp_path, rel=None):
    """Moves the journal copy of study file `rel` (default `f`) aside: a test of the guards under the journal."""
    src = rec.journal_dir(ro, mir) / (rel or f).relative_to(ro.study)
    dst = tmp_path / f"journal-{src.name}"
    if src.is_file():  # a file the test wrote by hand has no journal copy
        src.rename(dst)
    return src, dst


@pytest.mark.parametrize("stage", ["journal", "before_publication", "after_publication", "killed_between"])
def test_journal_keeps_evidence_at_every_failure_stage(tmp_path, monkeypatch, stage):
    # review 17 MAJOR-01 and NOTE-01: a hold (a create-once study file) fails at each stage of the two writes
    ro, mir = roots(tmp_path), tmp_path / "mirror"
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    interp = tmp_path / "i.json"
    interp.write_text("[]", encoding="utf-8")
    t = CAL.j0 + timedelta(hours=3)
    real = rec.atomic_create_new_bytes
    journal = rec.journal_dir(ro, mir)

    def failing(path, data):
        in_journal = Path(path).is_relative_to(journal)
        if stage == "journal" and in_journal:
            raise rec.CreateNewError(OSError("journal disk"), False, None)
        if in_journal:
            return real(path, data)
        if stage == "before_publication":
            raise rec.CreateNewError(OSError("study disk"), False, None)
        if stage == "after_publication":
            real(path, data)
            raise rec.CreateNewError(PermissionError("temp file held"), True, Path(str(path) + ".tmp"))
        raise KeyboardInterrupt  # killed between the journal copy and the study file

    with monkeypatch.context() as m:
        m.setattr(rec, "atomic_create_new_bytes", failing)
        with pytest.raises((rec.CreateNewError, KeyboardInterrupt)):
            rec.write_hold(ro, "A", reason="x", interpretations=interp, now=t, code_commit="0" * 40, clean=False,
                           hash_mirror=mir)
    held = list((ro.study / "holds").glob("hold_A_*.json")) if (ro.study / "holds").is_dir() else []
    copies = list((journal / "holds").glob("hold_A_*.json")) if (journal / "holds").is_dir() else []
    t2 = t + timedelta(minutes=1)
    again = lambda: rec.write_hold(ro, "A", reason="x", interpretations=interp, now=t2,  # noqa: E731
                                   code_commit="0" * 40, clean=False, hash_mirror=mir)
    if stage in ("journal", "before_publication"):  # nothing was made: no evidence, the next command goes on
        assert held == [] and copies == [] and rec.rollback_evidence(ro, mir) == []
        assert again().is_file()
    elif stage == "after_publication":  # the hold exists: its journal copy stays
        assert len(held) == 1 and len(copies) == 1 and rec.rollback_evidence(ro, mir) == []
        held[0].unlink()  # then the study folder is restored to before the hold
        with pytest.raises(rec.RecorderError, match="restored on its own"):
            again()
    else:  # killed between the writes: only the journal has it; refused until the user reconciles
        assert held == [] and len(copies) == 1
        with pytest.raises(rec.RecorderError, match="restored on its own"):
            again()


def test_start_record_is_journaled_and_needs_the_mirror_in_study_mode(tmp_path):
    # review 17 MINOR-01
    st, mir = rec.Roots(tmp_path / "raw", tmp_path / "processed", "study"), tmp_path / "mirror"
    with pytest.raises(rec.RecorderError, match="study commands need the hash mirror"):
        rec.create_start(st, R_DAY, now=R_DAY, code_commit="0" * 40)
    start = rec.create_start(st, R_DAY, now=R_DAY, code_commit="0" * 40, hash_mirror=mir)
    copy = rec.journal_dir(st, mir) / "start.json"
    assert copy.read_bytes() == start.read_bytes()
    start.unlink()  # a restore to before the start record
    with pytest.raises(rec.RecorderError, match="restored on its own"):
        rec.create_start(st, R_DAY + DAY, now=R_DAY + DAY, code_commit="0" * 40, hash_mirror=mir)


def test_unreadable_pull_json_refuses_the_recheck_instead_of_excluding_it(tmp_path, monkeypatch):
    # review 18 MAJOR-01: a transient read error must not consume the one recheck
    other = rec.Roots(tmp_path / "raw", tmp_path / "processed", "fixture")
    rec.create_start(other, R_DAY, now=R_DAY, code_commit="0" * 40)
    now = MONDAY + DAY + timedelta(hours=3)
    _, weekly = rec.write_quality(other, "weekly", now=now, cal=CAL, monday=MONDAY)
    assert weekly["status"] == ev.INVALID
    tc = MONDAY + DAY + timedelta(hours=2, minutes=10)  # the refill (an ordinary collection here)
    (pulled,) = rec.collect(candle_client(tc), other, now=tc, lookback=False, max_pages=60, utcnow=lambda: tc)[:1]
    real = Path.read_text

    def held(self, *a, **k):
        if self.name == "pull.json" and self.parent.name == pulled["dir"]:
            raise PermissionError(13, "held by another process", str(self))
        return real(self, *a, **k)

    with monkeypatch.context() as m:
        m.setattr(Path, "read_text", held)
        with pytest.raises(rec.RecorderError, match="cannot read pull.json"):
            rec.write_quality(other, "recheck", now=now + timedelta(seconds=1), cal=CAL, monday=MONDAY)
    assert rec.latest_quality(other, MONDAY.strftime("%Y-%m-%d"), "recheck") is None  # no recheck consumed
    _, recheck = rec.write_quality(other, "recheck", now=now + timedelta(seconds=2), cal=CAL, monday=MONDAY)
    assert pulled["dir"] in {x["dir"] for x in recheck["inputs"]}  # the refill is in the one recheck


def test_journal_scan_ignores_unpublished_temp_files_and_stops_on_unlistable_folders(tmp_path, monkeypatch):
    # review 18 MINOR-01 and MINOR-02
    ro, mir = roots(tmp_path), tmp_path / "mirror"
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    temp = rec.journal_dir(ro, mir) / "holds" / ".hold_A_20260611T030000000000Z.json.abcd.tmp"
    temp.parent.mkdir(parents=True)
    temp.write_bytes(b"{")  # killed while writing the journal copy, before its link
    assert rec.journal_problems(ro, mir) == []
    real = rec.os.walk

    def walk(top, *a, onerror=None, **k):
        if onerror is not None:
            onerror(PermissionError(13, "cannot list", str(temp.parent)))
        return real(top, *a, **k)

    monkeypatch.setattr(rec.os, "walk", walk)
    with pytest.raises(rec.RecorderError, match="cannot list"):
        rec.journal_problems(ro, mir)


def test_unreadable_pull_json_stops_the_daily_inputs_too(tmp_path, monkeypatch):
    # review 18 MAJOR-01, the same rule for a record run's inputs: no silent exclusion of a completed pull
    other = rec.Roots(tmp_path / "raw", tmp_path / "processed", "fixture")
    tc = CAL.j0 + timedelta(hours=1, minutes=6)
    (pulled,) = rec.collect(candle_client(tc), other, now=tc, lookback=False, max_pages=60, utcnow=lambda: tc)[:1]
    real = Path.read_text

    def held(self, *a, **k):
        if self.name == "pull.json" and self.parent.name == pulled["dir"]:
            raise PermissionError(13, "held by another process", str(self))
        return real(self, *a, **k)

    monkeypatch.setattr(Path, "read_text", held)
    with pytest.raises(rec.RecorderError, match="cannot read pull.json"):
        rec.load_inputs(other, before=tc + timedelta(hours=1))


@pytest.mark.parametrize("target", ["pull_json_again", "page", "page_meta"])
def test_verifier_read_error_refuses_the_recheck_instead_of_q1(tmp_path, monkeypatch, target):
    # review 19 MAJOR-01: the header read and hash succeed; only the verifier's later read fails
    other = rec.Roots(tmp_path / "raw", tmp_path / "processed", "fixture")
    rec.create_start(other, R_DAY, now=R_DAY, code_commit="0" * 40)
    now = MONDAY + DAY + timedelta(hours=3)
    rec.write_quality(other, "weekly", now=now, cal=CAL, monday=MONDAY)
    tc = MONDAY + DAY + timedelta(hours=2, minutes=10)
    (pulled,) = rec.collect(candle_client(tc), other, now=tc, lookback=False, max_pages=60, utcnow=lambda: tc)[:1]
    from moneylab.providers.upbit import candle_store as cs
    real_read = cs._read_json
    real_hash = cs.sha256_file

    def held_read(path):
        p = Path(path)
        if p.parent.name in (pulled["dir"], "pages") and pulled["dir"] in str(p) and (
                (target == "pull_json_again" and p.name == "pull.json")
                or (target == "page_meta" and p.name.endswith(".meta.json"))):
            raise PermissionError(13, "held by another process", str(p))
        return real_read(path)

    def held_hash(path):
        if target == "page" and pulled["dir"] in str(path) and Path(path).parent.name == "pages":
            raise PermissionError(13, "held by another process", str(path))
        return real_hash(path)

    with monkeypatch.context() as m:
        m.setattr(cs, "_read_json", held_read)
        m.setattr(cs, "sha256_file", held_hash)
        with pytest.raises(rec.RecorderError, match="cannot read the pull's files"):
            rec.write_quality(other, "recheck", now=now + timedelta(seconds=1), cal=CAL, monday=MONDAY)
    assert rec.latest_quality(other, MONDAY.strftime("%Y-%m-%d"), "recheck") is None  # not consumed
    _, recheck = rec.write_quality(other, "recheck", now=now + timedelta(seconds=2), cal=CAL, monday=MONDAY)
    assert pulled["dir"] in {x["dir"] for x in recheck["inputs"]}


def test_verifier_keeps_real_defects_as_failed_verification(tmp_path):
    # a missing page or changed bytes is a defect of the evidence (Q1), not a read error
    from moneylab.providers.upbit import candle_store as cs
    other = rec.Roots(tmp_path / "raw", tmp_path / "processed", "fixture")
    tc = CAL.j0 + timedelta(hours=1, minutes=6)
    (pulled,) = rec.collect(candle_client(tc), other, now=tc, lookback=False, max_pages=60, utcnow=lambda: tc)[:1]
    page = sorted((other.candles / pulled["dir"] / "pages").glob("0000.json"))[0]
    page.write_bytes(page.read_bytes() + b" ")
    rep = cs.verify_candle_pull(other.candles / pulled["dir"])
    assert not rep.ok and rep.io_errors == [] and "io_errors" not in rep.to_dict()
    page.unlink()
    rep = cs.verify_candle_pull(other.candles / pulled["dir"])
    assert not rep.ok and rep.io_errors == []


def _stat_fails_for(monkeypatch, target):
    """os.stat raises a sharing violation for `target` only (the probe must not read it as missing)."""
    real = rec.os.stat

    def stat(path, *a, **k):
        if Path(path) == target:
            raise PermissionError(13, "held by another process", str(path))
        return real(path, *a, **k)

    return monkeypatch.context(), stat


@pytest.mark.parametrize("where", ["candle_root", "pull_dir"])
def test_discovery_access_error_refuses_the_recheck(tmp_path, monkeypatch, where):
    # review 20 MAJOR-01: the collection lookup, before any pull.json read
    other = rec.Roots(tmp_path / "raw", tmp_path / "processed", "fixture")
    rec.create_start(other, R_DAY, now=R_DAY, code_commit="0" * 40)
    now = MONDAY + DAY + timedelta(hours=3)
    rec.write_quality(other, "weekly", now=now, cal=CAL, monday=MONDAY)
    tc = MONDAY + DAY + timedelta(hours=2, minutes=10)
    (pulled,) = rec.collect(candle_client(tc), other, now=tc, lookback=False, max_pages=60, utcnow=lambda: tc)[:1]
    target = other.candles if where == "candle_root" else other.candles / pulled["dir"]
    ctx, stat = _stat_fails_for(monkeypatch, target)
    with ctx as m:
        m.setattr(rec.os, "stat", stat)
        with pytest.raises(rec.RecorderError, match="cannot inspect"):
            rec.write_quality(other, "recheck", now=now + timedelta(seconds=1), cal=CAL, monday=MONDAY)
        with pytest.raises(rec.RecorderError, match="cannot inspect"):
            rec.load_inputs(other, before=now)
        with pytest.raises(rec.RecorderError, match="cannot inspect"):
            rec.refill_pulls_after(other, CAL.j0)
    assert rec.latest_quality(other, MONDAY.strftime("%Y-%m-%d"), "recheck") is None  # not consumed
    _, recheck = rec.write_quality(other, "recheck", now=now + timedelta(seconds=2), cal=CAL, monday=MONDAY)
    assert pulled["dir"] in {x["dir"] for x in recheck["inputs"]}


def test_strict_probe_tells_absence_from_an_access_error(tmp_path, monkeypatch):
    missing = tmp_path / "nope" / "x.json"
    assert rec._probe(missing) is None and not rec._exists(missing) and rec._subdirs(tmp_path / "nope") == []
    held = tmp_path / "held.json"
    held.write_text("{}", encoding="utf-8")
    assert rec._is_file(held) and not rec._is_dir(held)
    ctx, stat = _stat_fails_for(monkeypatch, held)
    with ctx as m:
        m.setattr(rec.os, "stat", stat)
        for probe in (rec._exists, rec._is_file, rec._is_dir):
            with pytest.raises(rec.RecorderError, match="cannot inspect"):
                probe(held)


def test_interim_wording_names_the_recording_commit_cutoff():
    # review 20 MINOR-01: E12 agrees with D20
    e12 = [x for x in ev.DECISIONS if x.startswith("E12")] if hasattr(ev, "DECISIONS") else []
    text = e12[0] if e12 else next(x for v in vars(ev).values() if isinstance(v, (list, tuple))
                                   for x in v if isinstance(x, str) and x.startswith("E12"))
    assert "recording execution" in text and "collected by the report" not in text


def _confirm_a(monkeypatch, ro):
    """A's pending-stop confirmation is due and confirms (STOPPED_RISK); B is left alone."""
    q = {"kind": "weekly", "label": "x", "status": ev.PASS, "input_cutoff_utc": "2026-06-12T01:09:00+00:00",
         "inputs": []}
    qpath = ro.study / "quality" / "x" / "weekly_0.json"
    if not qpath.exists():
        qpath.parent.mkdir(parents=True)
        qpath.write_bytes(rec._json_bytes(q))

    def fake_check(roots_, cur):
        return (qpath, q) if cur.strategy == "A" and cur.progress == lf.ACTIVE else None

    def fake_apply(c, cur, q_, inputs, cal, record_date, rebuild=None):
        st = lf.state_from_doc(lf.state_to_doc(cur))
        st.progress, st.risk, st.risk_check = lf.STOPPED_RISK, lf.RISK_NONE, None
        return st, rec.CONFIRMED, {"measure_time": "2026-06-11T01:00:00Z", "confirmation": {"exceeded": True}}
    monkeypatch.setattr(rec, "confirmation_check", fake_check)
    monkeypatch.setattr(rec, "apply_confirmation", fake_apply)
    monkeypatch.setattr(rec, "check_inputs", lambda roots_, q_: rec.Inputs(None, None, [], [], []))
    monkeypatch.setattr(rec, "check_hashes", lambda roots_, q_: None)


def test_backward_clock_cannot_reorder_a_confirmation(tmp_path, monkeypatch):
    # review 21b MAJOR-01: the day's run commits at 01:20; the clock is set back and a run at 01:15 would
    # commit the confirmation with an earlier time than the state it builds on
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    day_run(ro, CAL.j0, lookback=True)
    day_run(ro, CAL.j0 + DAY, at=timedelta(hours=1, minutes=20))
    _confirm_a(monkeypatch, ro)
    back = CAL.j0 + DAY + timedelta(hours=1, minutes=15)
    with pytest.raises(rec.RecorderError, match="backward clock"):
        rec.record(ro, now=back, code_commit="0" * 40, clean=False, utcnow=lambda: back)
    assert rec.cell_checkpoints(ro)["A/E0"][2]["progress"] == lf.ACTIVE  # nothing was written
    later = CAL.j0 + DAY + timedelta(hours=1, minutes=21)
    rec.record(ro, now=later, code_commit="0" * 40, clean=False, utcnow=lambda: later)
    assert rec.cell_checkpoints(ro)["A/E0"][2]["progress"] == lf.STOPPED_RISK


def test_same_date_order_follows_the_start_states_not_the_clock(tmp_path, monkeypatch):
    # review 21b MAJOR-01, evidence already written with a backward clock (the guard bypassed): the committed
    # confirmation still governs A, also after a missed date is recovered
    ro = roots(tmp_path)
    rec.create_start(ro, R_DAY, now=R_DAY, code_commit="0" * 40)
    day_run(ro, CAL.j0, lookback=True)
    day_run(ro, CAL.j0 + DAY, at=timedelta(hours=1, minutes=20))
    with monkeypatch.context() as m:
        _confirm_a(m, ro)
        m.setattr(rec, "clock_problem", lambda committed, now: None)
        back = CAL.j0 + DAY + timedelta(hours=1, minutes=15)
        written = rec.record(ro, now=back, code_commit="0" * 40, clean=False, utcnow=lambda: back)
    conf = [p for p in written if p.name.startswith("end_state_") and "_confirm-A" in p.name]
    assert conf and json.loads(conf[0].read_text(encoding="utf-8"))["run_utc"] < lf.utc_iso(
        CAL.j0 + DAY + timedelta(hours=1, minutes=20))
    cps = rec.cell_checkpoints(ro)
    assert cps["A/E0"][0] == conf[0] and cps["A/E0"][2]["progress"] == lf.STOPPED_RISK
    assert rec.states_at(ro, CAL.j0 + DAY)["A"].progress == lf.STOPPED_RISK
    tc = CAL.j0 + 2 * DAY + timedelta(hours=1, minutes=6)  # the next recording day is missed
    rec.collect(candle_client(tc), ro, now=tc, lookback=False, max_pages=60, utcnow=lambda: tc)
    written = day_run(ro, CAL.j0 + 3 * DAY)
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in written if p.name.startswith("run_")]
    assert runs and not any(k.startswith("A/") for r in runs for k in r["cells"])  # A's records stopped
    assert rec.cell_checkpoints(ro)["A/E0"][0] == conf[0]
