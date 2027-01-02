"""DASH-01: the LT-FWD-01 operations page reads the recorder's outputs and shows statuses only (offline).

The synthetic study folders follow the recorder's formats at 44a765e (data-relative paths in hash files, commit
markers that match their name, place and schema and name their hash file's SHA-256 and the (end state, run)
pairs, end states naming their run, runs naming the start record). A test that changes a record does it through
`mutate` before the commit is built, so the change reaches the check it is about."""
from __future__ import annotations

import ast
import hashlib
import json
import os
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from moneylab.backtest import lt_fwd as lf
from moneylab.dash import lt_fwd_dash as dash

CODE = dash.DEFAULT_CODE
SECRET = "98765432.1"  # a price / equity value that must never reach the page
TRIAL = "processed/lt_fwd_01-trial"


def _w(path: Path, data: bytes | str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = data.encode("utf-8") if isinstance(data, str) else data
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def _cell(key: str = "A/E0") -> dict:
    """E0 cells hold the fill record as `e0_fill`, E1 / E2 cells as `fill` (the recorder at 44a765e)."""
    return {"status": {"progress": "ACTIVE", "risk": "NONE"},
            "decision": {"result": "TARGET", "decision_price": float(SECRET), "target": 0.3},
            ("e0_fill" if key.endswith("/E0") else "fill"): {"status": "NO_ORDER_DUE"}, "fills_booked": [],
            "measure": {"equity": float(SECRET), "performance": {"net": 0.123}}}


def make_day(data: Path, d: str, *, mirror: Path | None = None, intervals: tuple[str, ...] = ("day", "hour"),
             mutate: Callable[[dict[str, Any]], Any] | None = None, publish: str | None = None,
             list_run: bool = True, extra: tuple[str, ...] = (), hhmm: str = "0110",
             extra_entries: tuple[tuple[str, str], ...] = (), marker_extra: dict[str, Any] | None = None,
             pull_docs: dict[str, dict[str, Any]] | None = None, root: str = TRIAL) -> dict[str, str]:
    """One record date as the recorder leaves it; `publish` is the marker's UTC time (default the run day 01:10);
    root: the study folder under data."""
    ymd = d.replace("-", "")
    run_utc = f"{d}T{hhmm[:2]}:{hhmm[2:]}:10.000000Z"
    pub = datetime.fromisoformat((publish or f"{d}T{hhmm[:2]}:{hhmm[2:]}:14.000000Z").replace("Z", "+00:00"))
    listed: list[tuple[str, str]] = []
    snap = f"raw/upbit/lt_fwd_01_orderbook/{d}/{ymd}T005902000000Z.json"
    listed.append((snap, _w(data / snap, json.dumps({"valid": True, "parsed": {"ask": float(SECRET)}}))))
    inputs = []
    for i, interval in enumerate(intervals):
        rel = f"raw/upbit/lt_fwd_01_candles/{interval}_KRW-BTC_{ymd}T01100{i}000000Z/pull.json"
        doc = (pull_docs or {}).get(interval, {"status": "complete", "interval": interval, "market": "KRW-BTC"})
        sha = _w(data / rel, json.dumps(doc))
        listed.append((rel, sha))
        inputs.append({"dir": rel.split("/")[3], "interval": interval, "candles": 3, "pull_json_sha256": sha})
    for rel in extra:
        listed.append((rel, _w(data / rel, "extra")))
    listed += extra_entries
    run: dict[str, Any] = {
        "study": "LT-FWD-01", "record_date": f"{d}T00:00:00Z", "run_utc": run_utc, "code_commit": CODE,
        "recovered": False, "inputs": inputs, "start_record_sha256": dash._sha256(data / root / "start.json"),
        "orderbook_snapshot": {"file": snap, "status": "VALID", "best_ask": float(SECRET)},
        "g1": {"A": {"recorded": True, "problems": []}, "B": {"recorded": True, "problems": []}},
        "cells": {c: _cell(c) for c in dash.CELLS}}
    if mutate:
        mutate(run)
    stamp = f"{ymd}T{hhmm}10000000Z"
    run_rel = f"{root}/records/{d}/run_{stamp}.json"
    end_rel = f"{root}/records/{d}/end_state_{stamp}.json"
    run_sha = _w(data / run_rel, json.dumps(run))
    end_sha = _w(data / end_rel, json.dumps({"study": "LT-FWD-01", "run_file": run_rel, "run_sha256": run_sha,
                                             "record_date": run["record_date"], "run_utc": run["run_utc"]}))
    if list_run:
        listed += [(run_rel, run_sha), (end_rel, end_sha)]
    pday = pub.strftime("%Y-%m-%d")
    man_rel = f"{root}/hashes/{pday}/daily_hashes_{stamp}.json"
    man_sha = _w(data / man_rel, json.dumps({"files": [{"path": p, "sha256": s} for p, s in listed]}))
    mk_rel = f"{root}/hashes/{pday}/published_{pub.strftime('%Y%m%dT%H%M%S%f')}Z.json"
    _w(data / mk_rel, json.dumps({"schema": dash.SCHEMA, "study": "LT-FWD-01", "manifest": man_rel,
                                  "manifest_sha256": man_sha, "runs": [[end_rel, run_rel]],
                                  "published_utc": pub.strftime("%Y-%m-%dT%H:%M:%S.%fZ"), **(marker_extra or {})}))
    if mirror is not None:
        for rel in (man_rel, mk_rel):
            _w(mirror / rel.split("/", 1)[1], (data / rel).read_bytes())
    return {"run": run_rel, "end": end_rel, "manifest": man_rel, "marker": mk_rel, "snap": snap}


@pytest.fixture
def data(tmp_path: Path) -> Path:
    d = tmp_path / "data"
    _w(d / TRIAL / "start.json", json.dumps({"label": "DRY_RUN", "r_day": "2026-12-22T00:00:00Z",
                                             "j0": "2026-12-23T00:00:00Z", "code_commit": "92e5f92",
                                             "created_utc": "2026-12-22T10:00:00Z"}))
    return d


def _days(data: Path, mirror: Path | None = None) -> list[dash.Day]:
    return dash.collect(data, "trial", mirror, CODE)["days"]


def _one_day(data: Path, mirror: Path | None = None) -> dash.Day:
    (day,) = _days(data, mirror)
    return day


def test_three_clean_days_on_the_cited_commit_make_three_readiness_days(data, tmp_path):
    mirror = tmp_path / "mirror"
    make_day(data, "2026-12-24", mutate=lambda r: r.update(code_commit="92e5f92"))  # old code: not counted
    for d in ("2026-12-25", "2026-12-26", "2026-12-27"):
        make_day(data, d, mirror=mirror)
    days = _days(data, mirror)
    assert [d.counts for d in days] == [False, True, True, True], [d.why_not for d in days]
    assert dash.readiness_streak(days) == 3
    assert all(d.mirror == "ok" and not d.mismatches and d.listed == 5 for d in days[1:])
    assert days[0].mirror == "missing copy" and days[0].why_not == ["not made by the cited commit"]


def test_the_streak_needs_consecutive_calendar_dates(data):
    for d in ("2026-12-24", "2026-12-26", "2026-12-27"):  # review 1 M1: 12-25 absent
        make_day(data, d)
    assert dash.readiness_streak(_days(data)) == 2


def test_a_failed_day_restarts_the_count(data):
    make_day(data, "2026-12-25")
    make_day(data, "2026-12-26", mutate=lambda r: r["orderbook_snapshot"].update(status="INVALID"))
    make_day(data, "2026-12-27")
    days = _days(data)
    assert dash.readiness_streak(days) == 1 and "no valid 00:59 snapshot" in days[1].why_not[0]


@pytest.mark.parametrize("intervals", [("day", "day"), ("hour",), ()])
def test_both_a_day_and_an_hour_pull_of_the_date_are_needed(data, intervals):
    make_day(data, "2026-12-25", intervals=intervals)  # review 1 M3
    day = _one_day(data)
    assert not day.counts and any("pull of the date" in w for w in day.why_not), day.why_not


def test_a_failed_extra_pull_does_not_spoil_a_day_whose_run_used_complete_pulls(data):
    make_day(data, "2026-12-25")
    _w(data / "raw/upbit/lt_fwd_01_candles/day_KRW-BTC_20261225T010000000000Z/pull.json", '{"status": "failed"}')
    day = _one_day(data)
    assert day.counts, day.why_not
    assert "day:failed" in day.pulls


def test_a_later_pull_does_not_rescue_a_run_without_one(data):
    make_day(data, "2026-12-25", intervals=("day",))
    _w(data / "raw/upbit/lt_fwd_01_candles/hour_KRW-BTC_20261225T020000000000Z/pull.json",
       '{"status": "complete", "interval": "hour", "market": "KRW-BTC"}')
    assert not _one_day(data).counts


@pytest.mark.parametrize("change", [
    lambda r: r.update(cells={}),
    lambda r: r.update(cells={"A/E0": _cell(), "B/E0": _cell()}),
    lambda r: r["cells"].pop("VT/E2"),
    lambda r: r["cells"].update({c: {} for c in dash.CELLS}),  # review 2 MAJOR 3: keys without records
    lambda r: r["cells"].update({c: None for c in dash.CELLS}),
    lambda r: r["cells"]["B3/E1"].update(decision={}),
    lambda r: r["cells"]["A/E0"].update(e0_fill={"status": "PRICE_98765432"}),
    lambda r: r["cells"]["VT/E1"].pop("fill"),
    lambda r: r["cells"]["A/E0"].update(fill=r["cells"]["A/E0"].pop("e0_fill")),  # E0 needs `e0_fill`
])
def test_every_cell_needs_its_decision_and_fill_records(data, change):
    make_day(data, "2026-12-25", mutate=change)  # review 1 M4
    day = _one_day(data)
    assert not day.counts and any(w.startswith("cells missing") for w in day.why_not), day.why_not


def test_g1_must_be_recorded_for_both_candidates(data):
    make_day(data, "2026-12-25", mutate=lambda r: r["g1"]["B"].update(recorded=False))
    assert _one_day(data).why_not == ["G1 not recorded for both candidates"]


def test_a_recovered_run_does_not_count(data):
    make_day(data, "2026-12-25", mutate=lambda r: r.update(recovered=True))
    assert _one_day(data).why_not == ["recovered"]


def test_a_run_published_after_its_record_date_does_not_count(data):
    # review 2 MAJOR 1: the hash file made before midnight, the marker after it (the recorder gives no G1 credit)
    make_day(data, "2026-12-25", publish="2026-12-26T00:00:01.000000Z")
    day = next(d for d in _days(data) if d.date == "2026-12-25")
    assert "published after the record date" in day.why_not and not day.counts
    assert any("committed 2026-12-26" in r for r in day.runs)


def test_a_run_made_under_another_start_record_is_not_committed(data):
    make_day(data, "2026-12-25", mutate=lambda r: r.update(start_record_sha256="0" * 64))
    s = dash.collect(data, "trial", None, CODE)
    assert s["days"][0].why_not[0] == "no committed daily run"
    assert any("another start record" in p for p in s["commit_problems"])


@pytest.mark.parametrize("key", ["schema", "study", "published_utc"])
def test_a_marker_that_does_not_match_its_schema_is_a_commit_problem(data, key):
    paths = make_day(data, "2026-12-25")
    mk = data / paths["marker"]
    doc = json.loads(mk.read_text(encoding="utf-8"))
    doc[key] = {"schema": "other/1", "study": "OTHER", "published_utc": "2026-12-27T01:10:14.000000Z"}[key]
    _w(mk, json.dumps(doc))
    s = dash.collect(data, "trial", None, CODE)
    assert any("name, place or schema" in p for p in s["commit_problems"])
    assert s["days"][0].why_not[0] == "no committed daily run"  # an invalid marker commits nothing


def test_a_second_committed_daily_run_disqualifies_the_date(data):
    make_day(data, "2026-12-25")
    make_day(data, "2026-12-25", hhmm="0310")  # a whole second commit of the same date
    s = dash.collect(data, "trial", None, CODE)
    assert not s["commit_problems"], s["commit_problems"]
    assert s["days"][0].why_not == ["more than one committed daily run"]


def test_a_run_its_marker_s_hash_file_does_not_list_is_not_committed(data):
    make_day(data, "2026-12-25", list_run=False)  # review 1 M2
    s = dash.collect(data, "trial", None, CODE)
    assert s["days"][0].why_not[0] == "no committed daily run" and s["commit_problems"]


def test_a_marker_naming_a_missing_hash_file_commits_nothing(data):
    paths = make_day(data, "2026-12-25")
    (data / paths["manifest"]).unlink()
    s = dash.collect(data, "trial", None, CODE)
    day = s["days"][0]
    assert not day.counts and "no committed daily run" in day.why_not and "no hash file" in day.why_not
    assert any("missing or differs" in p for p in s["commit_problems"])


def test_an_end_state_of_another_run_is_a_commit_problem(data):
    paths = make_day(data, "2026-12-25")
    end = data / paths["end"]
    doc = json.loads(end.read_text(encoding="utf-8"))
    doc["record_date"] = "2026-12-24T00:00:00Z"
    _w(end, json.dumps(doc))
    man = json.loads((data / paths["manifest"]).read_text(encoding="utf-8"))
    for item in man["files"]:
        item["sha256"] = dash._sha256(data / item["path"])
    sha = _w(data / paths["manifest"], json.dumps(man))
    mk = json.loads((data / paths["marker"]).read_text(encoding="utf-8"))
    _w(data / paths["marker"], json.dumps({**mk, "manifest_sha256": sha}))
    s = dash.collect(data, "trial", None, CODE)
    assert not s["days"][0].counts and any("same run" in p for p in s["commit_problems"])


def test_a_changed_file_of_a_commit_published_on_another_date_stops_the_run_s_date(data):
    # review 2 MAJOR 2: the commit's own hash file is verified, wherever it lies
    other = "raw/upbit/lt_fwd_01_candles/x/extra.json"
    make_day(data, "2026-12-25", publish="2026-12-26T00:00:01.000000Z", extra=(other,))
    make_day(data, "2026-12-26")
    _w(data / other, "changed")
    days = {d.date: d for d in _days(data)}
    assert "its commit has problems" in days["2026-12-25"].why_not


def test_changed_and_missing_files_are_problems(data):
    paths = make_day(data, "2026-12-25")
    _w(data / paths["snap"], '{"valid": true, "x": 1}')
    (data / paths["end"]).unlink()
    day = _one_day(data)
    assert any("bytes differ" in m for m in day.mismatches) and any("missing" in m for m in day.mismatches)
    assert not day.counts


def test_a_hash_file_no_marker_names_is_a_problem(data):
    paths = make_day(data, "2026-12-25")
    man = data / paths["manifest"]
    man.write_bytes(man.read_bytes() + b" ")
    day = _one_day(data)
    assert any("no valid commit marker" in m for m in day.mismatches) and not day.counts


def test_a_differing_mirror_copy_alone_shows_and_stops_the_count(data, tmp_path):
    mirror = tmp_path / "m"
    paths = make_day(data, "2026-12-25", mirror=mirror)
    copy = mirror / paths["manifest"].split("/", 1)[1]
    copy.write_bytes(copy.read_bytes() + b" ")  # only the mirror changes
    day = _one_day(data, mirror)
    assert day.mirror == "differs" and not day.mismatches and day.why_not == ["mirror: differs"]


def test_hash_files_only_the_mirror_holds_show_and_stop_the_count(data, tmp_path):
    # review 2 MAJOR 5: a lost or rolled-back local publication
    mirror = tmp_path / "m"
    make_day(data, "2026-12-25", mirror=mirror)
    _w(mirror / "lt_fwd_01-trial/hashes/2026-12-25/published_20261225T050000000000Z.json", "{}")
    _w(mirror / "lt_fwd_01-trial/hashes/2026-12-26/daily_hashes_20261226T011010000000Z.json", "{}")
    days = {d.date: d for d in _days(data, mirror)}
    assert days["2026-12-25"].mirror == "only in mirror" and not days["2026-12-25"].counts
    assert days["2026-12-26"].mirror == "only in mirror" and not days["2026-12-26"].counts


def test_a_recovery_published_on_a_later_date_shows_as_committed_but_does_not_count(data):
    make_day(data, "2026-12-25", mutate=lambda r: r.update(recovered=True), publish="2026-12-26T01:10:14.000000Z")
    day = next(d for d in _days(data) if d.date == "2026-12-25")
    assert any("committed 2026-12-26" in r for r in day.runs) and not day.counts


def test_the_candidate_table_uses_the_committed_daily_run(data):
    paths = make_day(data, "2026-12-25")
    later = json.loads((data / paths["run"]).read_text(encoding="utf-8"))
    later["cells"]["A/E0"]["decision"]["result"] = "EXIT_PLAN"
    _w(data / f"{TRIAL}/records/2026-12-25/run_20261225T230000000000Z.json", json.dumps(later))
    day = _one_day(data)
    assert day.candidates["A"]["decision"] == "TARGET" and day.counts


def test_the_page_shows_statuses_and_never_performance_values(data, tmp_path):
    make_day(data, "2026-12-25", mirror=tmp_path / "m")
    s = [dash.collect(data, m, tmp_path / "m", CODE) for m in ("trial", "study")]
    page = dash.render(s, now=datetime(2026, 12, 25, 2, tzinfo=UTC), code_commit=CODE)
    assert "1 of 3" in page and "TARGET" in page and "ACTIVE" in page and "No start record" in page
    for value in (SECRET, "98765432", "0.123", "0.3", "equity", "decision_price", "best_ask"):
        assert value not in page


@pytest.mark.parametrize("value", [float(SECRET), SECRET, {"equity": float(SECRET)}, "PRICE_98765432",
                                   "RETURN_0123", "target"])
def test_status_fields_show_only_the_recorder_codes(data, value):
    # review 2 MAJOR 4: field allowlists, not a pattern; the change goes through the commit
    def change(r: dict[str, Any]) -> None:
        r["cells"]["A/E0"]["decision"]["result"] = value
        r["cells"]["A/E0"]["status"]["risk"] = value
        r["cells"]["B/E0"]["e0_fill"]["status"] = value
        r["code_commit"] = value if isinstance(value, str) else CODE
    make_day(data, "2026-12-25", mutate=change)
    _w(data / TRIAL / "reports" / f"interim_{SECRET}.json", "{}")
    _w(data / TRIAL / "reports" / "interim_090_20270328T011000Z.json", "{}")
    s = dash.collect(data, "trial", None, CODE)
    assert s["days"][0].candidates["A"]["decision"] == "?" and s["days"][0].candidates["B"]["fill"] == "?"
    page = dash.render([s], now=datetime.now(UTC), code_commit=CODE)
    for bad in ("98765432", "0123", "equity", ">target", "PRICE", "RETURN"):
        assert bad not in page, bad
    assert "interim_090_20270328T011000Z.json" in page and "(unexpected file name)" in page


def test_the_allowlists_are_the_recorder_codes():
    assert dash.PROGRESS == {lf.ACTIVE, lf.STOPPED_RISK, lf.NOT_EVALUABLE, lf.TERMINAL}
    assert {lf.RISK_NONE, lf.RISK_STOP_PENDING, lf.LIQUIDATED, lf.UNLIQUIDATED, lf.EXIT_BAR_MISSING} == dash.RISK
    assert dash.RESULT == {lf.TARGET, lf.NOT_DECISION_DAY, lf.INPUT_MISSING, lf.EXIT_PLAN}
    assert dash.FILL == {lf.FILLED, lf.SEARCHING, lf.NO_ORDER_DUE, lf.FILL_REFUSED, lf.VIRTUAL_EXIT,
                         lf.SUBSTITUTED, lf.SEARCH_ENDED}
    assert dash.STUDY_ID == lf.STUDY_ID and dash.CANDIDATES == tuple(lf.CANDIDATES)


def test_start_record_values_are_shown_only_in_their_form(data):
    _w(data / TRIAL / "start.json", json.dumps({"label": SECRET, "r_day": SECRET, "j0": "x<b>",
                                                "code_commit": "PRICE"}))
    s = dash.collect(data, "trial", None, CODE)
    assert s["start"] == {"label": "?", "r_day": "?", "j0": "?", "code_commit": "?"}


def test_text_from_the_files_is_escaped():
    day = dash.Day("2026-12-25", why_not=["<script>x</script>"], mismatches=["<b>&"])
    s = {"mode": "trial", "study_dir": "<i>", "start": {"label": "DRY_RUN", "r_day": "?", "j0": "?",
                                                        "code_commit": "?"},
         "days": [day], "reports": [], "journal": None, "intents": None, "commit_problems": ["<img>"]}
    page = dash.render([s], now=datetime.now(UTC), code_commit=CODE)
    for raw in ("<script>", "<b>&", "<img>"):
        assert raw not in page
    assert "&lt;script&gt;" in page and "&lt;b&gt;&amp;" in page and "&lt;img&gt;" in page


def test_no_start_record_is_shown_not_an_error(tmp_path):
    s = dash.collect(tmp_path / "none", "study", None, CODE)
    assert s["start"] is None and s["days"] == []


def _root(monkeypatch, path: Path) -> None:
    monkeypatch.setattr(dash, "OUT_ROOT", os.path.realpath(path).replace("\\", "/").lower().rstrip("/") + "/")


def test_main_writes_only_the_page(data, tmp_path, monkeypatch):
    make_day(data, "2026-12-25")
    before = sorted((p, p.stat().st_mtime_ns) for p in data.rglob("*"))
    out = tmp_path / "page" / "index.html"
    _root(monkeypatch, tmp_path / "page")
    for _ in range(2):
        assert dash.main(["--data-dir", str(data), "--mirror", str(tmp_path / "nomirror"), "--out", str(out)]) == 0
    assert "LT-FWD-01" in out.read_text(encoding="utf-8")
    assert sorted(p.name for p in out.parent.iterdir()) == ["index.html"]
    assert sorted((p, p.stat().st_mtime_ns) for p in data.rglob("*")) == before
    assert not (tmp_path / "nomirror").exists()


def test_main_refuses_a_page_outside_the_root_or_in_the_data_folder_or_the_mirror(data, tmp_path, monkeypatch):
    _root(monkeypatch, tmp_path / "pages")
    assert dash.main(["--data-dir", str(data), "--out", str(tmp_path / "x.html")]) == 1
    assert not (tmp_path / "x.html").exists()
    _root(monkeypatch, tmp_path)
    assert dash.main(["--data-dir", str(data), "--out", str(data / "index.html")]) == 1
    mirror = tmp_path / "mirror"
    copy = mirror / "lt_fwd_01-trial" / "hashes" / "2026-12-25" / "published_x.json"
    _w(copy, "{}")  # review 2 MINOR 1
    assert dash.main(["--data-dir", str(data), "--mirror", str(mirror), "--out", str(copy)]) == 1
    assert copy.read_text(encoding="utf-8") == "{}" and not (data / "index.html").exists()


def test_a_failed_write_leaves_no_temporary_file(tmp_path, monkeypatch):
    out = tmp_path / "index.html"

    def busy(a: object, b: object) -> None:
        raise OSError("busy")
    monkeypatch.setattr(dash.os, "replace", busy)
    with pytest.raises(OSError):
        dash.write_page(out, "x")
    assert list(tmp_path.iterdir()) == []


def test_a_hard_link_at_the_page_path_is_replaced_not_written_through(data, tmp_path, monkeypatch):
    paths = make_day(data, "2026-12-25")  # review 1 B1
    target = data / paths["run"]
    before = target.read_bytes()
    out = tmp_path / "page" / "index.html"
    out.parent.mkdir()
    os.link(target, out)
    _root(monkeypatch, tmp_path / "page")
    assert dash.main(["--data-dir", str(data), "--out", str(out)]) == 0
    assert target.read_bytes() == before and "LT-FWD-01" in out.read_text(encoding="utf-8")


def test_a_symbolic_link_at_the_page_path_is_refused(data, tmp_path, monkeypatch):
    paths = make_day(data, "2026-12-25")
    target = data / paths["run"]
    before = target.read_bytes()
    out = tmp_path / "page" / "index.html"
    out.parent.mkdir()
    try:
        os.symlink(target, out)
    except OSError:
        pytest.skip("symbolic links need a privilege on this machine")
    _root(monkeypatch, tmp_path / "page")
    assert dash.main(["--data-dir", str(data), "--out", str(out)]) == 1
    assert target.read_bytes() == before


def test_the_module_imports_no_moneylab_code_and_writes_only_through_write_page():
    src = Path(dash.__file__).read_text(encoding="utf-8")
    tree = ast.parse(src)
    mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | {
        a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    allowed = {"argparse", "hashlib", "html", "json", "os", "re", "sys", "__future__", "collections.abc",
               "dataclasses", "datetime", "pathlib", "typing"}
    assert mods <= allowed, mods - allowed
    for fn in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)):
        for n in ast.walk(fn):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "open":
                mode = n.args[1].value if len(n.args) > 1 and isinstance(n.args[1], ast.Constant) else "r"
                assert mode in ("r", "rb") or (fn.name == "write_page" and mode == "x"), (fn.name, mode)
            if isinstance(n, ast.Attribute) and n.attr in ("unlink", "rename", "rmdir", "write_bytes", "write_text",
                                                           "chmod", "touch", "rmtree", "link", "symlink"):
                raise AssertionError(f"{fn.name}: {n.attr}")
            if isinstance(n, ast.Attribute) and n.attr in ("replace", "remove") and isinstance(n.value, ast.Name) \
                    and n.value.id == "os":
                assert fn.name == "write_page", fn.name
    assert "shutil" not in src


# --- review 3 ---------------------------------------------------------------------------------------------------

def test_an_existing_file_at_the_temporary_name_is_never_touched(tmp_path):
    out = tmp_path / "index.html"
    tmp = tmp_path / f".index.html.{os.getpid()}.tmp"
    tmp.write_text("sentinel", encoding="utf-8")  # review 3 MAJOR 1
    with pytest.raises(FileExistsError):
        dash.write_page(out, "x")
    assert tmp.read_text(encoding="utf-8") == "sentinel" and not out.exists()


@pytest.mark.parametrize("extra", [{"quality_only": True}, {"quality_only": False}])
def test_a_marker_with_runs_and_a_quality_only_key_commits_nothing(data, extra):
    make_day(data, "2026-12-25", marker_extra=extra)  # review 3 MAJOR 2
    s = dash.collect(data, "trial", None, CODE)
    assert s["days"][0].why_not[0] == "no committed daily run" and not s["days"][0].counts
    assert any("name, place or schema" in p for p in s["commit_problems"])


def test_a_marker_without_runs_needs_quality_only(data):
    paths = make_day(data, "2026-12-25")
    mk = data / paths["marker"]
    doc = json.loads(mk.read_text(encoding="utf-8"))
    _w(mk, json.dumps({**doc, "runs": []}))
    s = dash.collect(data, "trial", None, CODE)
    assert any("name, place or schema" in p for p in s["commit_problems"]) and not s["days"][0].counts


def test_a_hash_file_named_only_by_an_invalid_marker_is_a_problem_of_its_date(data):
    make_day(data, "2026-12-25")
    make_day(data, "2026-12-25", hhmm="0310", marker_extra={"quality_only": True})
    s = dash.collect(data, "trial", None, CODE)
    day = s["days"][0]
    assert any("no valid commit marker" in m for m in day.mismatches) and not day.counts


def test_one_pull_cannot_stand_for_both_intervals(data):
    def twice(r: dict[str, Any]) -> None:  # review 3 MAJOR 3: the day pull listed again as the hour input
        day_in = next(i for i in r["inputs"] if i["interval"] == "day")
        r["inputs"] = [day_in, {**day_in, "interval": "hour"}]
    make_day(data, "2026-12-25", mutate=twice)
    assert "no complete hour pull of the date among its inputs" in _one_day(data).why_not


def test_a_pull_whose_stored_interval_disagrees_does_not_count(data):
    # review 4/5 MINOR 1: a same-date hour folder whose pull.json says "day"; the input, the hash file and the
    # bytes agree, so only the stored-interval comparison can reject it
    make_day(data, "2026-12-25", pull_docs={"hour": {"status": "complete", "interval": "day", "market": "KRW-BTC"}})
    assert _one_day(data).why_not == ["no complete hour pull of the date among its inputs"]


def test_problem_messages_carry_no_text_from_the_data(data, tmp_path):
    # review 3 MAJOR 4: a listed path or a mirror-only name is never shown
    mirror = tmp_path / "m"
    bad = f"raw/upbit/lt_fwd_01_candles/PRICE_98765432/{SECRET}.json"
    make_day(data, "2026-12-25", mirror=mirror, extra_entries=((bad, "0" * 64),))
    _w(mirror / f"lt_fwd_01-trial/hashes/2026-12-25/published_RETURN_0123_{SECRET}.json", "{}")
    s = dash.collect(data, "trial", mirror, CODE)
    assert s["commit_problems"] and s["days"][0].mismatches
    page = dash.render([s], now=datetime.now(UTC), code_commit=CODE)
    for value in ("98765432", "PRICE", "RETURN", "0123"):
        assert value not in page, value
    assert "candle file #" in page and "hash file #" in page


def test_a_repeated_entry_cannot_hide_a_wrong_hash(data):
    paths = make_day(data, "2026-12-25")  # review 3 MINOR 1
    man = data / paths["manifest"]
    doc = json.loads(man.read_text(encoding="utf-8"))
    first = doc["files"][0]
    doc["files"].insert(0, {"path": first["path"], "sha256": "0" * 64})
    sha = _w(man, json.dumps(doc))
    mk = json.loads((data / paths["marker"]).read_text(encoding="utf-8"))
    _w(data / paths["marker"], json.dumps({**mk, "manifest_sha256": sha}))
    s = dash.collect(data, "trial", None, CODE)
    assert any("listed twice" in p for p in s["commit_problems"]) and not s["days"][0].counts


def test_a_malformed_entry_is_a_problem(data):
    paths = make_day(data, "2026-12-25")
    man = data / paths["manifest"]
    doc = json.loads(man.read_text(encoding="utf-8"))
    doc["files"].append({"path": 7})
    sha = _w(man, json.dumps(doc))
    mk = json.loads((data / paths["marker"]).read_text(encoding="utf-8"))
    _w(data / paths["marker"], json.dumps({**mk, "manifest_sha256": sha}))
    s = dash.collect(data, "trial", None, CODE)
    assert any("malformed entry" in p for p in s["commit_problems"]) and not s["days"][0].counts


def test_a_folder_named_like_an_impossible_date_is_skipped(data, tmp_path):
    make_day(data, "2026-12-25")  # review 3 MINOR 2
    (data / TRIAL / "records" / "2026-02-30").mkdir(parents=True)
    (tmp_path / "m" / "lt_fwd_01-trial" / "hashes" / "2026-13-01").mkdir(parents=True)
    days = _days(data, tmp_path / "m")
    assert [d.date for d in days] == ["2026-12-25"] and dash.readiness_streak(days) == 1


# review 5 MINOR 2: a lost or damaged start record does not hide the integrity checks

@pytest.mark.parametrize("damage", ["delete", "garbage"])
def test_a_lost_start_record_with_evidence_still_runs_the_checks(data, damage):
    paths = make_day(data, "2026-12-25")
    start = data / TRIAL / "start.json"
    if damage == "delete":
        start.unlink()
    else:
        start.write_bytes(b"{not json")
    (data / paths["snap"]).write_bytes(b"changed")  # integrity evidence that must still show
    s = dash.collect(data, "trial", None, CODE)
    assert s["start"] is None and s["start_problem"]
    (day,) = s["days"]
    assert any("bytes differ" in m for m in day.mismatches) and not day.counts and "no start record" in day.why_not
    page = dash.render([s], now=datetime.now(UTC), code_commit=CODE)
    assert "start record is missing or unreadable" in page and "No start record in" not in page
    assert "snapshot file #" in page


def test_a_study_with_no_evidence_and_no_start_record_is_not_started(tmp_path):
    (tmp_path / "data" / TRIAL / "records").mkdir(parents=True)  # an empty folder is no evidence
    s = dash.collect(tmp_path / "data", "trial", tmp_path / "no-mirror", CODE)
    assert s["start"] is None and s["start_problem"] is None and s["days"] == []
    assert "No start record in" in dash.render([s], now=datetime.now(UTC), code_commit=CODE)


@pytest.mark.parametrize("folder", ["quality", "reports"])
def test_a_study_with_only_quality_checks_or_reports_is_not_shown_as_not_started(tmp_path, folder):
    # PR #80 Codex review 6 follow-up: those folders are study evidence too
    _w(tmp_path / "data" / TRIAL / folder / "2026-12-28" / "x.json", "{}")
    s = dash.collect(tmp_path / "data", "trial", None, CODE)
    assert s["start"] is None and s["start_problem"] is not None


def test_a_marker_without_a_manifest_sha_does_not_match_a_missing_hash_file(data):
    # PR #80 Codex review 6 follow-up: None == None must not pass
    paths = make_day(data, "2026-12-25")
    mk = data / paths["marker"]
    doc = json.loads(mk.read_text(encoding="utf-8"))
    del doc["manifest_sha256"]
    mk.write_text(json.dumps(doc), encoding="utf-8")
    (data / paths["manifest"]).unlink()
    s = dash.collect(data, "trial", None, CODE)
    assert any("its hash file is missing or differs" in p for p in s["commit_problems"])
    assert not s["days"][0].counts


def test_an_intent_without_a_manifest_sha_does_not_match_a_missing_hash_file(data, tmp_path):
    mirror = tmp_path / "m"
    make_day(data, "2026-12-25", mirror=mirror)
    _w(mirror / "lt_fwd_01-trial" / "intents" / "intent_20261225T011012000000Z.json",
       json.dumps({"manifest": f"{TRIAL}/hashes/2026-12-25/manifest_gone.json"}))
    s = dash.collect(data, "trial", mirror, CODE)
    assert any("intent" in p for p in s["mirror_problems"])


def test_two_unreadable_hash_copies_are_not_a_mirror_match(data, tmp_path, monkeypatch):
    # PR #91 Codex review 1 MAJOR: None == None in the mirror check
    mirror = tmp_path / "m"
    make_day(data, "2026-12-25", mirror=mirror)
    monkeypatch.setattr(dash, "_sha256", lambda p: None)  # every hash file and its copy unreadable
    day = dash.Day("2026-12-25")
    dash._mirror_check(data, data / TRIAL, "2026-12-25", day, mirror)
    assert day.mirror == "differs"


def test_a_pull_without_a_listed_digest_does_not_qualify(data, monkeypatch):
    # PR #91 Codex review 1 MINOR: the listed digest must exist before the three-way comparison
    paths = make_day(data, "2026-12-25")
    run = json.loads((data / paths["run"]).read_text(encoding="utf-8"))
    for inp in run["inputs"]:
        inp.pop("pull_json_sha256", None)  # the input omits it too
    commit = next(c for c in dash.commits(data, data / TRIAL, dash._sha256(data / TRIAL / "start.json"))
                  if c.valid)
    commit.files = {k: v for k, v in commit.files.items() if not k.endswith("pull.json")}  # not listed
    monkeypatch.setattr(dash, "_sha256", lambda p: None)  # and hashing the pull fails
    why = dash._ready(data, "2026-12-25", run, commit, CODE)
    assert "no complete day pull of the date among its inputs" in why
    assert "no complete hour pull of the date among its inputs" in why


@pytest.mark.parametrize("key", ["run_utc", "record_date"])
@pytest.mark.parametrize("value", [None, "2026-12-25T99:99:99Z"])
def test_a_run_and_end_state_both_without_their_identity_do_not_pair(data, monkeypatch, key, value):
    # PR #91 Codex reviews 2 and 3 MINOR: a field missing from both documents, or the same impossible time in
    # both, is not a match
    make_day(data, "2026-12-25")
    real = dash._doc

    def strip(path):
        doc = real(path)
        if isinstance(doc, dict) and ("run_file" in doc or "inputs" in doc):  # the end state and the run
            if value is None:
                doc.pop(key, None)
            else:
                doc[key] = value
        return doc
    monkeypatch.setattr(dash, "_doc", strip)
    s = dash.collect(data, "trial", None, CODE)
    assert any("do not belong to the same run" in p for p in s["commit_problems"])
    assert not any(d.counts for d in s["days"])


# review 5 NOTE: journal copies and publication intents are compared, not only counted

def _journal(data: Path, mirror: Path, rel: str) -> Path:
    """The recorder's journal copy of a study file: <mirror>/<study>/journal/<path inside the study>."""
    inside = rel.split("/", 2)[2]
    return Path(mirror / "lt_fwd_01-trial" / "journal" / inside)


def test_matching_journal_copies_and_intents_are_not_problems(data, tmp_path):
    mirror = tmp_path / "m"
    paths = make_day(data, "2026-12-25", mirror=mirror)
    for key in ("run", "end", "manifest"):
        _w(_journal(data, mirror, paths[key]), (data / paths[key]).read_bytes())
    _w(_journal(data, mirror, f"{TRIAL}/start.json"), (data / TRIAL / "start.json").read_bytes())
    _w(mirror / "lt_fwd_01-trial" / "journal" / "records" / ".run_x.json.tmp", "partial")  # killed mid-write
    man = data / paths["manifest"]
    _w(mirror / "lt_fwd_01-trial" / "intents" / "intent_20261225T011012000000Z.json",
       json.dumps({"manifest": paths["manifest"], "manifest_sha256": dash._sha256(man)}))
    s = dash.collect(data, "trial", mirror, CODE)
    # the .tmp is not a published copy (PR #80 Codex review 7 MINOR 2)
    assert s["mirror_problems"] == [] and s["days"][0].counts and s["journal"] == 4 and s["intents"] == 1


@pytest.mark.parametrize("case", ["differs", "missing"])
def test_a_journal_copy_that_differs_or_has_no_study_file_shows_and_stops_the_count(data, tmp_path, case):
    mirror = tmp_path / "m"
    paths = make_day(data, "2026-12-25", mirror=mirror)
    copy = _journal(data, mirror, paths["run"])
    _w(copy, (data / paths["run"]).read_bytes() + (b" " if case == "differs" else b""))
    if case == "missing":
        _w(_journal(data, mirror, f"{TRIAL}/records/2026-12-25/run_20261225T020000000000Z.json"), "{}")
    s = dash.collect(data, "trial", mirror, CODE)
    want = "differs from its mirror journal copy" if case == "differs" else "not in the study folder"
    assert any(want in p for p in s["mirror_problems"]), s["mirror_problems"]
    day = s["days"][0]
    assert day.mirror == "ok" and "mirror journal or publication intent problems" in day.why_not and not day.counts
    page = dash.render([s], now=datetime.now(UTC), code_commit=CODE)
    assert "Mirror journal / intent problems" in page and "record file #" in page


@pytest.mark.parametrize("intent", [None, "other-sha", "garbage"])
def test_an_intent_whose_hash_file_is_missing_differs_or_is_unreadable_is_a_problem(data, tmp_path, intent):
    mirror = tmp_path / "m"
    make_day(data, "2026-12-25", mirror=mirror)
    f = mirror / "lt_fwd_01-trial" / "intents" / "intent_20261226T011012000000Z.json"
    if intent == "garbage":
        _w(f, "{not json")
    else:
        man = f"{TRIAL}/hashes/2026-12-26/daily_hashes_20261226T011010000000Z.json"
        if intent == "other-sha":
            _w(data / man, "{}")
        _w(f, json.dumps({"manifest": man, "manifest_sha256": "0" * 64}))
    s = dash.collect(data, "trial", mirror, CODE)
    assert any("publication intent #" in p for p in s["mirror_problems"]), s["mirror_problems"]
    assert not any(d.counts for d in s["days"])


def _page_row(page: str, d: str) -> str:
    start = page.index(f"<tr><td>{d}</td>")
    return page[start:page.index("</tr>", start)]


def test_a_study_row_shows_its_checks_not_a_trial_readiness_verdict(data, tmp_path):
    # PR #80 Codex review 7 MINOR 1: readiness days are a trial notion; a healthy study day showed "no"
    make_day(data, "2026-12-25", mirror=tmp_path / "m")
    s = dash.collect(data, "trial", tmp_path / "m", CODE)
    trial_page = dash.render([s], now=datetime(2026, 12, 25, 2, tzinfo=UTC), code_commit=CODE)
    assert "<th>counts</th>" in trial_page and _page_row(trial_page, "2026-12-25").endswith("<td>yes</td>")
    study = dict(s, mode="study")
    for day in study["days"]:
        day.counts = False  # collect never counts a study day
    page = dash.render([study], now=datetime(2026, 12, 25, 2, tzinfo=UTC), code_commit=CODE)
    row = _page_row(page, "2026-12-25")
    assert "<th>checks</th>" in page and "<th>counts</th>" not in page
    assert row.endswith("<td>ok</td>") and ">no" not in row and "Readiness days" not in page


def test_a_study_row_with_a_problem_names_it(data, tmp_path):
    paths = make_day(data, "2026-12-25")
    (data / paths["snap"]).write_bytes(b"changed")
    s = dict(dash.collect(data, "trial", None, CODE), mode="study")
    page = dash.render([s], now=datetime(2026, 12, 25, 2, tzinfo=UTC), code_commit=CODE)
    assert "<td>problems: " in _page_row(page, "2026-12-25") and "hash problems" in _page_row(page, "2026-12-25")


def test_the_journal_count_leaves_out_unpublished_temporary_files(data, tmp_path):
    # PR #80 Codex review 7 MINOR 2: the checks skipped them but the count did not
    mirror = tmp_path / "m"
    make_day(data, "2026-12-25", mirror=mirror)
    journal = mirror / "lt_fwd_01-trial" / "journal"
    _w(journal / "start.json", (data / TRIAL / "start.json").read_bytes())
    _w(journal / ".run_x.json.1234.tmp", "half")  # an interrupted atomic write
    s = dash.collect(data, "trial", mirror, CODE)
    assert s["journal"] == 1 and not s["mirror_problems"]
    page = dash.render([s], now=datetime(2026, 12, 25, 2, tzinfo=UTC), code_commit=CODE)
    assert "0 publication intents, 1 journal copy</p>" in page


def test_mirror_counts_use_singular_and_plural(data, tmp_path):
    mirror = tmp_path / "m"
    make_day(data, "2026-12-25", mirror=mirror)
    journal = mirror / "lt_fwd_01-trial" / "journal"
    for name in ("start.json", "x/start.json"):
        _w(journal / name, (data / TRIAL / "start.json").read_bytes())
    (mirror / "lt_fwd_01-trial" / "intents").mkdir(parents=True)
    s = dash.collect(data, "trial", mirror, CODE)
    s["intents"] = 1
    page = dash.render([s], now=datetime(2026, 12, 25, 2, tzinfo=UTC), code_commit=CODE)
    assert "1 publication intent, 2 journal copies</p>" in page


@pytest.mark.parametrize("with_copy", [True, False])
def test_a_study_row_without_its_required_mirror_copy_is_not_ok(data, tmp_path, monkeypatch, with_copy):
    # PR #84 Codex review 8 NOTE: the recorder requires the hash mirror in study mode (D22)
    mirror = tmp_path / "m"
    make_day(data, "2026-12-25", mirror=mirror if with_copy else None)
    if not with_copy:
        (mirror / "lt_fwd_01-trial").mkdir(parents=True)
    monkeypatch.setitem(dash.STUDY_DIRS, "study", "lt_fwd_01-trial")  # the synthetic folder, read as a study
    (day,) = dash.collect(data, "study", mirror, CODE)["days"]
    if with_copy:
        assert day.mirror == "ok" and day.why_not == [] and not day.counts
    else:
        assert day.mirror == "missing copy" and day.why_not == ["mirror: missing copy (required in study mode)"]
        trial_day = _one_day(data, mirror)
        assert trial_day.mirror == "missing copy" and trial_day.counts  # trial: the mirror came later; unchanged


def test_a_study_row_with_no_mirror_configured_is_not_ok(data, monkeypatch):
    # PR #84 follow-up: the case where no mirror is given at all (D22 requires one in study mode)
    make_day(data, "2026-12-25")
    monkeypatch.setitem(dash.STUDY_DIRS, "study", "lt_fwd_01-trial")  # the synthetic folder, read as a study
    (day,) = dash.collect(data, "study", None, CODE)["days"]
    assert day.mirror == "no mirror" and day.why_not == ["mirror: no mirror (required in study mode)"]
    assert not day.counts
    trial_day = _one_day(data)  # trial: no mirror is allowed and still counts
    assert trial_day.mirror == "no mirror" and trial_day.counts
