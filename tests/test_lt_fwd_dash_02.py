"""DASH-01, LT-FWD-02 panel: the same read-only checks on the LT-FWD-02 recorder's outputs (offline, synthetic).

The synthetic folders follow lt_fwd_02_recorder at 35477ca: data-relative paths in hash files, commit markers that
match their name, place and schema, end states naming their run, runs naming the start record, and the request
journal (req_/res_ files per UTC date)."""
from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from moneylab.backtest import lt_fwd as lf
from moneylab.backtest import lt_fwd_ddc as ddc
from moneylab.dash import lt_fwd_dash as dash
from moneylab.providers.upbit import lt_fwd_02_recorder as rec

CODE2 = "b" * 40  # the commit the LT-FWD-02 start record names
SECRET = "98765432.1"  # a price / equity value that must never reach the page
TRIAL2 = "processed/lt_fwd_02-trial"


def _w(path: Path, data: bytes | str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = data.encode("utf-8") if isinstance(data, str) else data
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def _cell(key: str) -> dict:
    return {"status": {"progress": "ACTIVE", "risk": "NONE"},
            "decision": {"result": "TARGET", "decision_price": SECRET, "target": "0.3"},
            ("e0_fill" if key.endswith("/E0") else "fill"): {"status": "FILLED"}, "fills_booked": [],
            "measure": {"equity": SECRET}}


def make_day2(data: Path, d: str, *, code: str = CODE2, schema: str = dash.LT2.schema,
              confirmation_code: str | None = None, break_check: bool = False, micro: bool = True, root: str = TRIAL2
              ) -> dict[str, str]:
    """One LT-FWD-02 record date as the recorder leaves it (run 02:20 UTC); root: the study folder under data."""
    ymd = d.replace("-", "")
    run_utc = f"{d}T02:20:04.000000Z"
    pub = datetime.fromisoformat(f"{d}T02:20:05.000000+00:00")
    listed: list[tuple[str, str]] = []
    snap = f"raw/upbit/lt_fwd_02_orderbook/{d}/{ymd}T005913000000Z.json"
    listed.append((snap, _w(data / snap, json.dumps({"valid": True, "parsed": {"best_ask": SECRET}}))))
    inputs = []
    for i, interval in enumerate(("day", "hour")):
        rel = f"raw/upbit/lt_fwd_02_candles/{interval}_KRW-BTC_{ymd}T02200{i}{'000000' if micro else ''}Z/pull.json"
        sha = _w(data / rel, json.dumps({"status": "complete", "interval": interval, "market": "KRW-BTC"}))
        listed.append((rel, sha))
        inputs.append({"dir": rel.split("/")[3], "interval": interval, "candles": 8, "pull_json_sha256": sha})
    run: dict[str, Any] = {
        "study": "LT-FWD-02", "record_date": f"{d}T00:00:00Z", "run_utc": run_utc, "code_commit": code,
        "recovered": False, "inputs": inputs, "start_record_sha256": dash._sha256(data / root / "start.json"),
        "orderbook_snapshot": {"file": snap, "status": "VALID", "best_ask": SECRET},
        "g1": {"DDC": {"recorded": True, "problems": []}}, "cells": {c: _cell(c) for c in dash.LT2.cells}}
    stamp = f"{ymd}T022004000000Z"
    run_rel = f"{root}/records/{d}/run_{stamp}.json"
    end_rel = f"{root}/records/{d}/end_state_{stamp}.json"
    run_sha = _w(data / run_rel, json.dumps(run))
    end_sha = _w(data / end_rel, json.dumps({"study": "LT-FWD-02", "run_file": run_rel, "run_sha256": run_sha,
                                             "record_date": run["record_date"], "run_utc": run["run_utc"]}))
    listed += [(run_rel, run_sha), (end_rel, end_sha)]
    runs = [[end_rel, run_rel]]
    if confirmation_code is not None:  # a committed risk confirmation run beside the daily run
        cstamp = f"{ymd}T022004500000Z"
        qrel = f"{root}/quality/{d}/recheck_{cstamp}.json"  # its check record, with the record's inputs
        qsha = _w(data / qrel, json.dumps({"inputs": inputs}))
        if break_check:
            _w(data / qrel, json.dumps({"inputs": []}) + " ")  # changed after the run named it
        crun = {**run, "kind": "risk_confirmation", "code_commit": confirmation_code,
                "run_utc": f"{d}T02:20:04.500000Z", "check_file": {"file": qrel, "sha256": qsha}}
        crel, cend = f"{root}/records/{d}/run_{cstamp}.json", f"{root}/records/{d}/end_state_{cstamp}.json"
        csha = _w(data / crel, json.dumps(crun))
        cesha = _w(data / cend, json.dumps({"study": "LT-FWD-02", "run_file": crel, "run_sha256": csha,
                                            "record_date": crun["record_date"], "run_utc": crun["run_utc"]}))
        listed += [(crel, csha), (cend, cesha)]
        runs.append([cend, crel])
    man_rel = f"{root}/hashes/{d}/daily_hashes_{stamp}.json"
    man_sha = _w(data / man_rel, json.dumps({"files": [{"path": p, "sha256": s} for p, s in listed]}))
    mk_rel = f"{root}/hashes/{d}/published_{pub.strftime('%Y%m%dT%H%M%S%f')}Z.json"
    _w(data / mk_rel, json.dumps({"schema": schema, "study": "LT-FWD-02", "manifest": man_rel,
                                  "manifest_sha256": man_sha, "runs": runs,
                                  "published_utc": pub.strftime("%Y-%m-%dT%H:%M:%S.%fZ")}))
    return {"run": run_rel, "manifest": man_rel, "marker": mk_rel}


@pytest.fixture
def data(tmp_path: Path) -> Path:
    d = tmp_path / "data"
    _w(d / TRIAL2 / "start.json", json.dumps({"label": "DRY_RUN", "r_day": "2026-12-29T00:00:00Z",
                                              "j0": "2026-12-30T00:00:00Z", "code_commit": CODE2,
                                              "mode": "trial", "study": "LT-FWD-02"}))
    return d


def _collect(data: Path, mode: str = "trial") -> dict[str, Any]:
    return dash.collect(data, mode, None, None, dash.LT2)


def test_the_lt2_spec_matches_the_recorder():
    assert dash.LT2.study_id == ddc.STUDY_ID and dash.LT2.schema == rec.SCHEMA
    assert dash.LT2_DAY_BUDGET == rec.DAY_BUDGET
    assert dash.LT2.candidates == (ddc.CANDIDATE,)
    assert set(dash.LT2.cells) == {f"{s}/{e}" for s in ddc.STRATEGIES for e in lf.SCENARIOS_DAILY}
    ro = {m: rec.Roots(Path("raw"), Path("processed"), m) for m in ("trial", "study")}
    for m, r in ro.items():
        assert r.study.name == dash.LT2.study_dirs[m]
        assert r.orderbook.name == dash.LT2.orderbook and r.candles.name == dash.LT2.candles
        assert r.requests.name == "lt_fwd_02_requests"


def test_a_clean_lt2_day_passes_the_checks_and_shows_ddc_statuses_only(data):
    make_day2(data, "2026-12-30")
    s = _collect(data)
    (day,) = s["days"]
    assert day.why_not == [] and not day.counts  # checks only: no readiness count on this page
    assert day.snapshot == "VALID" and day.hash_files == 1 and day.listed == 5 and not day.mismatches
    assert day.mirror == "no mirror" and s["code_commit"] == CODE2
    assert day.candidates == {"DDC": {"progress": "ACTIVE", "risk": "NONE", "decision": "TARGET", "fill": "FILLED"}}
    assert s["start"]["label"] == "DRY_RUN" and s["start"]["j0"] == "2026-12-30"


def test_an_lt2_run_by_another_commit_than_its_start_record_is_flagged(data):
    make_day2(data, "2026-12-30", code="c" * 40)
    (day,) = _collect(data)["days"]
    assert day.why_not == ["not made by the cited commit"]


def test_a_committed_risk_confirmation_by_another_commit_is_flagged(data):
    make_day2(data, "2026-12-30", confirmation_code="c" * 40)  # review 1 MAJOR
    (day,) = _collect(data)["days"]
    assert day.why_not == ["a committed run not made by the cited commit"], day.why_not
    assert len(day.runs) == 2 and any(r.startswith("risk_confirmation cccccccc") for r in day.runs)
    make_day2(data, "2026-12-31", confirmation_code=CODE2)
    assert _collect(data)["days"][1].why_not == []  # the same commit: fine


def test_a_risk_confirmation_with_a_changed_check_record_commits_nothing(data):
    make_day2(data, "2026-12-30", confirmation_code=CODE2, break_check=True)  # review 2 MINOR 1
    s = _collect(data)
    assert any("missing or changed check record" in p for p in s["commit_problems"])
    assert "hash problems" not in s["days"][0].why_not and s["days"][0].why_not  # the marker has a problem


def test_a_risk_confirmation_whose_input_pull_changed_commits_nothing(data):
    make_day2(data, "2026-12-30", confirmation_code=CODE2)
    pull = data / "raw/upbit/lt_fwd_02_candles/day_KRW-BTC_20261230T022000000000Z/pull.json"
    pull.write_bytes(pull.read_bytes() + b" ")
    assert any("missing or changed check record" in p for p in _collect(data)["commit_problems"])


def test_a_page_is_refused_under_a_linked_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(dash, "OUT_ROOT", dash._norm(tmp_path))
    linked = tmp_path / "linked"
    (linked / "sub").mkdir(parents=True)
    real_isjunction = dash.os.path.isjunction
    monkeypatch.setattr(dash.os.path, "isjunction", lambda p: Path(p) == linked or real_isjunction(p))
    assert not dash._out_ok(linked / "sub" / "index.html", tmp_path / "data", None)  # review 2 MAJOR
    assert dash._out_ok(tmp_path / "plain" / "index.html", tmp_path / "data", None)


def test_the_lt1_page_keeps_checking_only_its_daily_runs_commit():
    assert dash.LT1.check_every_run is False and dash.LT2.check_every_run is True


def test_an_invalid_start_record_commit_matches_no_run(data):
    _w(data / TRIAL2 / "start.json", json.dumps({"label": "DRY_RUN", "r_day": "2026-12-29T00:00:00Z",
                                                 "j0": "2026-12-30T00:00:00Z", "code_commit": "not-a-sha"}))
    make_day2(data, "2026-12-30", code="")  # review 1 MINOR 1: "" must not equal the unknown commit
    s = _collect(data)
    assert s["code_commit"] == "" and "not made by the cited commit" in s["days"][0].why_not


def test_an_lt2_marker_with_the_lt1_schema_commits_nothing(data):
    make_day2(data, "2026-12-30", schema=dash.SCHEMA)
    s = _collect(data)
    assert any("does not match its name, place or schema" in p for p in s["commit_problems"])
    assert s["days"][0].why_not[0] == "no committed daily run"


def test_the_studies_do_not_read_each_others_files(data):
    make_day2(data, "2026-12-30")
    assert dash.collect(data, "trial", None, dash.DEFAULT_CODE)["start"] is None  # LT-FWD-01 sees nothing
    _w(data / "raw/upbit/lt_fwd_01_orderbook/2026-12-30/x.json", json.dumps({"valid": False}))
    (day,) = _collect(data)["days"]
    assert day.snapshot == "VALID"  # the LT-FWD-01 snapshot folder is not LT-FWD-02's


def test_no_lt2_study_start_record_is_shown_as_not_started(data):
    s = _collect(data, "study")
    assert s["start"] is None and s["days"] == []


def _req(data: Path, d: str, stamp: str, kind: str, res: dict[str, Any] | None) -> None:
    base = data / "raw/upbit/lt_fwd_02_requests" / d
    _w(base / f"req_{stamp}_{kind}.json", json.dumps({"kind": kind, "url": "https://api.upbit.com/x"}))
    if res is not None:
        _w(base / f"res_{stamp}_{kind}.json", json.dumps({"kind": kind, **res}))


def test_the_request_journal_is_counted_per_utc_date(data):
    ok = {"status_code": 200, "rate_limited": None, "transport_error": None}
    _req(data, "2026-12-29", "20261229T001559000000Z", "other", ok)
    _req(data, "2026-12-29", "20261229T022109000000Z", "daily", ok)
    _req(data, "2026-12-30", "20261230T005912000000Z", "snapshot", ok)
    _req(data, "2026-12-30", "20261230T022003000000Z", "daily", {**ok, "status_code": 429, "rate_limited": "429"})
    _req(data, "2026-12-30", "20261230T022004000000Z", "daily", None)  # sent, no response record
    _req(data, "2026-12-30", "20261230T030000000000Z", "weird", ok)  # not one of the recorder's kinds
    _w(data / "raw/upbit/lt_fwd_02_requests/2026-12-30/daily_trial_regular.json", "{}")  # a slot claim, not a request
    reqs = dash.lt2_requests(data)
    assert [r["date"] for r in reqs] == ["2026-12-29", "2026-12-30"]
    assert reqs[0] == {"date": "2026-12-29", "kinds": {"other": 1, "daily": 1}, "total": 2, "not_ok": 0,
                       "unanswered": 0, "malformed": 0}
    assert reqs[1]["kinds"] == {"snapshot": 1, "daily": 2, "?": 1} and reqs[1]["total"] == 4
    assert reqs[1]["not_ok"] == 1 and reqs[1]["unanswered"] == 1 and reqs[1]["malformed"] == 0


def test_request_files_in_a_folder_below_the_date_count_as_the_recorder_counts_them(data):
    """PR #93 Codex review 3 MINOR 2: the recorder's budget walks the date folder (lt_fwd_02_recorder._files)."""
    ok = {"status_code": 200, "rate_limited": None, "transport_error": None}
    _req(data, "2026-12-30", "20261230T005912000000Z", "snapshot", ok)
    _req(data, "2026-12-30/nested", "20261230T022003000000Z", "daily", None)  # sent, no response record
    (r,) = dash.lt2_requests(data)
    assert r["kinds"] == {"snapshot": 1, "daily": 1} and r["total"] == 2 and r["unanswered"] == 1
    budget = rec.RequestBudget(rec.Roots(data / "raw", data / "processed", "trial"), utcnow=lambda: datetime.now(UTC))
    assert sum(budget.used(datetime(2026, 12, 30, 12, tzinfo=UTC)).values()) == r["total"]



def test_a_request_is_answered_only_by_the_response_in_its_own_folder(data):
    """DASH-APP review 1: the same request name in two folders with one response is one unanswered request."""
    ok = {"status_code": 200, "rate_limited": None, "transport_error": None}
    _req(data, "2026-12-30", "20261230T022003000000Z", "daily", ok)
    _req(data, "2026-12-30/nested", "20261230T022003000000Z", "daily", None)
    (r,) = dash.lt2_requests(data)
    assert r["total"] == 2 and r["unanswered"] == 1 and r["malformed"] == 0

@pytest.mark.parametrize("name", ["day_KRW-BTC_20261230T022003496871Z", "hour_KRW-BTC_20261230T022003Z",
                                  "day_KRW-BTC_20261230T0220034968Z", "day_KRW-BTC_20261230T022003", "week_KRW-BTC_20261230T022003Z",
                                  "day_KRW-ETH_20261230T022003Z"])
def test_pull_folder_names_are_read_as_the_recorders_read_them(name):
    """PR #93 Codex review 3 MINOR 1: both recorders accept candle_store names with or without microseconds."""
    from moneylab.providers.upbit import lt_fwd_recorder as rec1
    want = rec._PULL_DIR.match(name) is not None
    assert want == (rec1._PULL_DIR.match(name) is not None)
    assert (dash._PULL_DIR.fullmatch(name) is not None) == want


def test_a_pull_named_without_microseconds_is_a_pull_of_the_date(data):
    make_day2(data, "2026-12-30", micro=False)
    (day,) = _collect(data)["days"]
    assert day.why_not == [], day.why_not
    assert sorted(day.pulls) == ["day:complete", "hour:complete"]
    assert not [w for w in day.why_not if "pull" in w], day.why_not


def test_a_malformed_request_name_counts_as_unanswered_and_unexpected(data):
    base = data / "raw/upbit/lt_fwd_02_requests/2026-12-30"
    _w(base / "req_broken.json", "{}")  # review 1 MINOR 2
    _w(base / "res_broken.json", json.dumps({"status_code": 200}))
    (r,) = dash.lt2_requests(data)
    assert r["total"] == 1 and r["kinds"] == {"?": 1} and r["unanswered"] == 1 and r["malformed"] == 2
    page = dash.render([], now=datetime(2026, 12, 30, tzinfo=UTC), code_commit=dash.DEFAULT_CODE, lt2=[],
                       lt2_reqs=[r])
    assert "broken" not in page and "<th>unexpected file names</th>" in page


def test_the_page_shows_the_lt2_panel_with_statuses_only(data):
    make_day2(data, "2026-12-30")
    _req(data, "2026-12-30", "20261230T005912000000Z", "snapshot",
         {"status_code": 200, "rate_limited": None, "transport_error": None})
    lt1 = [dash.collect(data, m, None, dash.DEFAULT_CODE) for m in ("trial", "study")]
    lt2 = [_collect(data, m) for m in ("trial", "study")]
    page = dash.render(lt1, now=datetime(2026, 12, 30, 3, 0, tzinfo=UTC), code_commit=dash.DEFAULT_CODE, lt2=lt2,
                       lt2_reqs=dash.lt2_requests(data))
    assert "LT-FWD-02 operations" in page and "<h2>LT-FWD-02 trial</h2>" in page
    assert "Hash mirror: not set" in page and ">not set</td>" in page
    assert "<th>DDC progress</th>" in page and "<th>checks</th>" in page and "Readiness days" not in page
    assert "1 of 40" in page and "snapshot 1" in page and "The latest 14 UTC dates" in page
    assert SECRET not in page and "equity" not in page and "best_ask" not in page
    without = dash.render(lt1, now=datetime(2026, 12, 30, 3, 0, tzinfo=UTC), code_commit=dash.DEFAULT_CODE)
    assert "LT-FWD-02" not in without  # the LT-FWD-01 page is unchanged without the panel
    assert page.startswith(without.removesuffix("</body></html>"))


def test_main_writes_both_studies_and_refuses_a_page_in_the_lt2_mirror(data, tmp_path, monkeypatch):
    make_day2(data, "2026-12-30")
    monkeypatch.setattr(dash, "OUT_ROOT", dash._norm(tmp_path))
    out = tmp_path / "page" / "index.html"
    assert dash.main(["--data-dir", str(data), "--mirror", str(tmp_path / "none"), "--out", str(out)]) == 0
    page = out.read_text(encoding="utf-8")
    assert "<h2>LT-FWD-02 trial</h2>" in page and SECRET not in page
    lt2_mirror = tmp_path / "lt2mirror"
    lt2_mirror.mkdir()
    assert dash.main(["--data-dir", str(data), "--mirror", str(tmp_path / "none"), "--lt2-mirror", str(lt2_mirror),
                      "--out", str(lt2_mirror / "index.html")]) == 1
