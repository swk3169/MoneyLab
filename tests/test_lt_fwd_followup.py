"""LT-FWD-01 follow-up: snapshot fixes, weekly quality, risk confirmation runs, hash mirror, status, refill."""

import json
from datetime import UTC, datetime, timedelta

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
    copies = sorted(p for p in mirror.rglob("*.json"))
    assert len(copies) == len(list((ro.study / "hashes").rglob("*.json")))  # hash files and markers
    victim = copies[0]
    original = victim.read_bytes()
    victim.write_bytes(original + b" ")
    try:
        assert any("differs" in p for p in rec.mirror_problems(ro, mirror))
    finally:
        victim.write_bytes(original)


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
        return (qpath, q) if cur.strategy == "A" and cur.progress == lf.ACTIVE else None

    def fake_apply(c, cur, q_, inputs, cal, record_date):
        st = lf.state_from_doc(lf.state_to_doc(cur))
        st.progress = lf.STOPPED_RISK
        return st, rec.CONFIRMED, {"measure_time": "2026-06-11T01:00:00Z", "confirmation": {"exceeded": True}}
    monkeypatch.setattr(rec, "confirmation_check", fake_check)
    monkeypatch.setattr(rec, "apply_confirmation", fake_apply)
    real_load = rec.load_inputs

    def fake_load(roots_, *, before, only=None):  # the check's own inputs are not used by fake_apply
        return rec.Inputs(None, None, [], [], []) if only is not None else real_load(roots_, before=before)
    monkeypatch.setattr(rec, "load_inputs", fake_load)
    t = CAL.j0 + DAY + timedelta(hours=1, minutes=10)
    written = rec.record(ro, now=t, code_commit="0" * 40, clean=False, utcnow=lambda: t)
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in written if p.name.startswith("run_")]
    assert runs[0]["kind"] == "risk_confirmation" and runs[0]["outcome"] == rec.CONFIRMED
    assert runs[0]["check_file"]["sha256"] == sha256_file(qpath)
    assert runs[0]["cells"]["A/E0"]["status"]["change"]["reason"] == rec.CONFIRMED
    assert not any(k.startswith("A/") for k in runs[1]["cells"])  # stop rule 1: A's records stop
    cps = rec.cell_checkpoints(ro)
    assert cps["A/E0"][2]["progress"] == lf.STOPPED_RISK  # the confirmation end state is A's checkpoint
    run_file = [p for p in written if p.name.startswith("run_")][0]
    assert rec.replay_run(ro, run_file, code_commit="0" * 40) == []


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


def test_interim_report_waits_for_mt_and_is_written_once(study, tmp_path):
    ro, _, _ = study
    other = rec.Roots(ro.raw, tmp_path / "p", "fixture")
    rec.create_start(other, R_DAY, now=R_DAY, code_commit="0" * 40)
    with pytest.raises(rec.RecorderError, match="runs after"):
        rec.write_interim_report(other, 90, now=CAL.j0 + 90 * DAY + timedelta(hours=1), code_commit="0" * 40,
                                 clean=False)
    now = CAL.j0 + 90 * DAY + timedelta(hours=2)
    path, doc = rec.write_interim_report(other, 90, now=now, code_commit="0" * 40, clean=False)
    assert doc["t"] == 90 and set(doc["cells"]) >= {"A", "B", "B5-A", "B5-B"} and path.is_file()
    assert doc["label"].startswith("INTERIM_REPORT_ONLY")
    with pytest.raises(rec.RecorderError, match="exists"):
        rec.write_interim_report(other, 90, now=now + DAY, code_commit="0" * 40, clean=False)
    trial = rec.Roots(ro.raw, tmp_path / "t", "trial")
    with pytest.raises(rec.RecorderError, match="no performance"):
        rec.write_interim_report(trial, 90, now=now, code_commit="0" * 40, clean=True)


def test_final_report_needs_the_final_check_and_a_recheck_after_missing_candles(study, tmp_path):
    ro, _, _ = study
    other = rec.Roots(ro.raw, tmp_path / "p", "fixture")
    rec.create_start(other, R_DAY, now=R_DAY, code_commit="0" * 40)
    now = CAL.j0 + 366 * DAY
    with pytest.raises(rec.RecorderError, match="no final quality check"):
        rec.write_final_report(other, now=now, code_commit="0" * 40, clean=False)
    q = other.study / "quality" / "final" / "final_20270612T020000000000Z.json"
    q.parent.mkdir(parents=True)
    q.write_bytes(rec._json_bytes({"kind": "final", "status": ev.INVALID, "refillable": True, "inputs": [],
                                   "input_cutoff_utc": "2027-06-12T02:00:00+00:00"}))
    with pytest.raises(rec.RecorderError, match="re-collect once"):
        rec.write_final_report(other, now=now, code_commit="0" * 40, clean=False)
    assert rec.final_quality(other)[0] == q
