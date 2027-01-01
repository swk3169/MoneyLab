"""DASH-APP PR 3: the report tab (offline; synthetic report files in the recorders' layout).

Checks: study-mode reports are shown as written once their date has come (interim J0 + t, final J0 + 365) and
only when they read as the study's recorder reports; anything else is listed by name only; trial reports are
names only; the study tabs still show no performance value; values are escaped and bounded; reading writes
nothing; the tab needs the key like the others."""
from __future__ import annotations

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from test_dash_app import _req, _tree, make_folders

from moneylab.dash import app, reports_tab
from moneylab.dash import lt_fwd_dash as dash

J0 = "2027-01-02"
SHA40 = "b87234a4f16aea13cc75cdf8f13f461259c599f6"
PULL = "raw/upbit/lt_fwd_02_candles/day_KRW-BTC_20270402T022003000000Z/pull.json"


def _w(p: Path, doc: Any) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(doc if isinstance(doc, str) else json.dumps(doc), encoding="utf-8")


def _start(data: Path, spec: dash.Spec = dash.LT2, j0_day: str = J0, **kw: Any) -> None:
    """A start record as the recorder writes it (_create_start), R = J0 - 1 day."""
    r = (date.fromisoformat(j0_day) - timedelta(days=1)).isoformat()
    doc = {"schema": spec.schema, "study": spec.study_id, "prereg_sha256": reports_tab.PREREG_SHA256[spec.study_id],
           "mode": "study", "label": "STUDY", "r_day": f"{r}T00:00:00Z", "j0": f"{j0_day}T00:00:00Z",
           "created_utc": f"{r}T03:34:51Z", "code_commit": SHA40}
    doc.update(kw)
    _w(data / "processed" / spec.study_dirs["study"] / "start.json", doc)


def _interim(spec: dash.Spec = dash.LT2, t: int = 90, **kw: Any) -> dict[str, Any]:
    doc = {"schema": spec.schema, "study": spec.study_id, "mode": "study", "kind": "interim", "t": t,
           "start_label": "STUDY", "input_cutoff_utc": "2027-04-02T02:20:05Z", "inputs": [{"dir": PULL}],
           "code_commit": SHA40, "decisions": ["E7 x", "E8 y"],
           "cells": {"DDC-20": {"n_returns": 89, "annualized_net_log_return": 0.123456789, "total_simple_return": 0.031,
                                "daily_mdd": 0.0712, "calmar": 1.73, "mean_weight": 0.41, "max_weight": 0.9,
                                "trades": 12, "monthly_log_returns": {"2027-01": 0.01}},
                     "B5-DDC-20": {"unavailable": "a measurement has no value"}},
           "label": "INTERIM_REPORT_ONLY (no pass is declared; values and rules do not change)",
           "operational_review": {"g1": {"DDC-20": {"missing_dates": [], "longest_consecutive": 0,
                                                    "progress": "ACTIVE", "risk": "NONE"}},
                                  "g4": {"status": "PASS", "note": "<script>alert(1)</script>"}}}
    doc.update(kw)
    return doc


def _report(data: Path, name: str, doc: Any, spec: dash.Spec = dash.LT2, mode: str = "study") -> None:
    _w(data / "processed" / spec.study_dirs[mode] / "reports" / name, doc)


NAME90 = "interim_090_20270402T030000123456Z.json"
AFTER = datetime(2027, 4, 2, 5, tzinfo=UTC)  # J0 + 90 d 05:00 UTC
BEFORE = datetime(2027, 4, 1, 23, tzinfo=UTC)


def _html(data: Path, now: datetime) -> str:
    return "\n".join(reports_tab.reports_html(data, now))


def _lt2(body: str) -> str:
    return body.split("<h2>LT-FWD-02</h2>", 1)[1]


def test_no_start_and_no_report(tmp_path):
    data = tmp_path / "data"
    body = _html(data, AFTER)
    assert body.count("has not started") == 2
    _start(data)
    lt2 = _lt2(_html(data, AFTER))
    assert "No report yet" in lt2 and "J0 + 90 = 2027-04-02" in lt2 and "J0 + 270 = 2027-09-29" in lt2
    assert "final after J0 + 365 = 2028-01-02" in lt2


def test_an_interim_report_is_shown_as_written_from_its_date_on(tmp_path):
    data = tmp_path / "data"
    _start(data)
    _report(data, NAME90, _interim())
    lt2 = _lt2(_html(data, AFTER))
    assert f"interim report J0 + 90: {NAME90}" in lt2
    assert "<td>DDC-20</td><td>89</td><td>0.123456789</td><td>0.031</td><td>0.0712</td><td>1.73</td><td>0.41</td>" in lt2
    assert "unavailable: a measurement has no value" in lt2
    assert "INTERIM_REPORT_ONLY" in lt2 and "<b>progress</b>: ACTIVE" in lt2 and "<b>status</b>: PASS" in lt2
    assert "<b>inputs</b>: 1 entries" in lt2 and PULL not in lt2 and "<b>decisions</b>: 2 entries" in lt2
    assert "<script>" not in lt2 and "&lt;script&gt;" in lt2
    assert dash._sha256(data / "processed/lt_fwd_02/reports" / NAME90) in lt2 and SHA40 in lt2
    # before J0 + 90 the same file is listed but not shown
    early = _lt2(_html(data, BEFORE))
    assert "dated before J0 + 90: not shown" in early and "0.123456789" not in early and "DDC-20" not in early


@pytest.mark.parametrize("change,why", [
    ({"schema": "moneylab.lt_fwd_01.recorder/1"}, "not this study&#x27;s recorder schema"),
    ({"study": "LT-FWD-01"}, "not this study&#x27;s recorder schema"),
    ({"mode": "trial"}, "not a study-mode report (mode and start label)"),
    ({"start_label": "DRY_RUN"}, "not a study-mode report (mode and start label)"),
    ({"start_label": None}, "not a study-mode report (mode and start label)"),
    ({"t": 180}, "its kind or point differs from its file name"),
    ({"kind": "final"}, "its kind or point differs from its file name")])
def test_a_report_that_does_not_read_as_the_recorders_is_not_shown(tmp_path, change, why):
    data = tmp_path / "data"
    _start(data)
    _report(data, NAME90, _interim(**change))
    lt2 = _lt2(_html(data, AFTER))
    assert f"Not shown: {why}" in lt2 and "0.123456789" not in lt2


def test_unreadable_and_unexpected_files_are_listed_only(tmp_path):
    data = tmp_path / "data"
    _start(data)
    _report(data, NAME90, "{not json")
    _report(data, "interim_045_20270402T030000Z.json", _interim(t=45))
    _report(data, "notes.txt", "0.123456789")
    lt2 = _lt2(_html(data, AFTER))
    assert "Not shown: unreadable" in lt2 and lt2.count("(unexpected file name)") == 2 and "0.123456789" not in lt2


def test_without_a_start_record_no_report_is_shown(tmp_path):
    data = tmp_path / "data"
    _report(data, NAME90, _interim())
    lt2 = _lt2(_html(data, AFTER))
    assert "no readable start record (J0 unknown)" in lt2 and "0.123456789" not in lt2


def test_the_final_report_is_shown_only_after_the_period(tmp_path):
    data = tmp_path / "data"
    _start(data, dash.LT1, "2026-12-28")
    doc = {"schema": dash.LT1.schema, "study": "LT-FWD-01", "mode": "study", "kind": "final", "code_commit": SHA40,
           "start_label": "STUDY",
           "input_cutoff_utc": "2027-12-29T02:00:00Z", "grades": {"A": {"P1": "MET", "grade": "G-A"}},
           "promotion_order": ["A", "B"], "cells": {"A/E0": {"n_returns": 364, "daily_mdd": 0.2}}}
    _report(data, "final_20271229T030000Z.json", doc, dash.LT1)
    lt1 = _html(data, datetime(2027, 12, 29, 5, tzinfo=UTC)).split("<h2>LT-FWD-02</h2>")[0]
    assert "final report: final_20271229T030000Z.json" in lt1 and "<b>P1</b>: MET" in lt1 and "<td>0.2</td>" in lt1
    early = _html(data, datetime(2027, 12, 27, 5, tzinfo=UTC)).split("<h2>LT-FWD-02</h2>")[0]
    assert "dated before J0 + 365: not shown" in early and "MET" not in early


def test_trial_reports_are_names_only(tmp_path):
    data = tmp_path / "data"
    _start(data)
    _report(data, NAME90, _interim(mode="trial"), mode="trial")
    lt2 = _lt2(_html(data, AFTER))
    assert f"Trial report files (not shown): {NAME90}" in lt2 and "0.123456789" not in lt2 and "No report yet" in lt2


def test_a_large_report_is_bounded(tmp_path):
    data = tmp_path / "data"
    _start(data)
    big = {f"k{i}": {"v": [i] * 5, "s": "x" * 1000} for i in range(500)}
    _report(data, NAME90, _interim(operational_review=big))
    lt2 = _lt2(_html(data, AFTER))
    assert "(more not shown)" in lt2 and "x" * 1000 not in lt2 and len(lt2) < 200_000


def test_the_study_tabs_still_show_no_report_values_and_the_tab_needs_the_key(tmp_path):
    data, mirror, mirror2 = make_folders(tmp_path)
    _start(data, j0_day="2026-01-02")  # J0 + 90 has passed by the served (real) clock
    _report(data, NAME90, _interim())
    src = app.Source(data, mirror, dash.DEFAULT_CODE, mirror2)
    for tab in ("lt1", "lt2"):
        body = app.page(tab, src, "KEY", now=AFTER).split("</head>", 1)[1]
        assert "0.123456789" not in body and "0.123456789" not in body and "INTERIM_REPORT_ONLY" not in body
    rep = app.page("reports", src, "KEY", now=AFTER)
    assert "0.123456789" in rep and "href='/reports?key=KEY'" in rep
    server, key = app.make_server(src)
    import threading
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        port = server.server_address[1]
        before = _tree(data, mirror, mirror2)
        assert _req(port, "/reports")[0] == 403 and _req(port, "/reports?key=x")[0] == 403
        status, _h, body = _req(port, f"/reports?key={key}")
        assert status == 200 and "0.123456789" in body
        assert _tree(data, mirror, mirror2) == before
    finally:
        server.shutdown()
        server.server_close()
        t.join(5)



# --- review 1 ----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("change", [
    {"mode": "trial"}, {"label": "DRY_RUN"}, {"study": "LT-FWD-01"}, {"schema": "moneylab.lt_fwd_01.recorder/1"},
    {"prereg_sha256": "0" * 64}, {"prereg_sha256": None}, {"j0": "2026-10-01T00:00:00Z"},
    {"r_day": "2026-12-31T00:00:00Z"}, {"r_day": "2027-01-01T01:00:00Z", "j0": "2027-01-02T01:00:00Z"},
    {"r_day": "x"}])
def test_only_the_recorders_study_start_record_unlocks_reports(tmp_path, change):
    """Review 1 MAJOR 1: a copied trial record, another study's record or an inconsistent J0 unlocks nothing."""
    data = tmp_path / "data"
    _start(data, **change)
    _report(data, NAME90, _interim())
    lt2 = _lt2(_html(data, AFTER))
    assert "no report is shown" in lt2 and "0.123456789" not in lt2 and "Not shown:" in lt2


def test_reports_are_shown_from_the_time_the_recorder_may_write_them(tmp_path):
    """Review 1 NOTE: interim t after J0 + t d 01:05 UTC; final after J0 + 365 d 01:05 UTC (FINAL_AFTER)."""
    data = tmp_path / "data"
    _start(data)
    _report(data, NAME90, _interim())
    assert "0.123456789" not in _lt2(_html(data, datetime(2027, 4, 2, 1, 4, 59, tzinfo=UTC)))
    assert "0.123456789" in _lt2(_html(data, datetime(2027, 4, 2, 1, 5, tzinfo=UTC)))
    final = {"schema": dash.LT2.schema, "study": "LT-FWD-02", "mode": "study", "kind": "final", "grades": {"x": "G"},
             "start_label": "STUDY"}
    _report(data, "final_20280102T020000Z.json", final)
    assert "<b>x</b>: G" not in _lt2(_html(data, datetime(2028, 1, 2, 1, 4, 59, tzinfo=UTC)))
    assert "<b>x</b>: G" in _lt2(_html(data, datetime(2028, 1, 2, 1, 5, tzinfo=UTC)))


@pytest.mark.parametrize("change", [
    {"operational_review": {f"k{i}": {} for i in range(20_000)}},
    {"cells": {f"c{i}": {"n_returns": i} for i in range(20_000)}},
    {f"top{i}": [] for i in range(20_000)}])
def test_the_output_is_bounded_whatever_the_shape(tmp_path, change):
    """Review 1 MAJOR 2: empty containers, many cells and many top-level fields share one budget."""
    data = tmp_path / "data"
    _start(data)
    _report(data, NAME90, _interim(**change))
    lt2 = _lt2(_html(data, AFTER))
    assert ("(more not shown)" in lt2 or "more fields not shown" in lt2) and len(lt2) < 3_000_000


def test_every_cell_field_is_shown_as_written(tmp_path):
    """Review 1 MINOR: the table is a selected summary; every field of every cell follows it, values unrounded."""
    data = tmp_path / "data"
    _start(data)
    _report(data, NAME90, _interim())
    lt2 = _lt2(_html(data, AFTER))
    assert "Selected metrics per cell" in lt2 and "Every field of every cell" in lt2
    assert "<b>monthly_log_returns</b>: <ul><li><b>2027-01</b>: 0.01</li></ul>" in lt2


def test_prereg_hashes_equal_the_study_code():
    from moneylab.backtest import lt_fwd, lt_fwd_ddc
    assert reports_tab.PREREG_SHA256 == {"LT-FWD-01": lt_fwd.PREREG_SHA256, "LT-FWD-02": lt_fwd_ddc.PREREG_SHA256}



# --- review 2 ----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("spec,cells", [(dash.LT1, 90 + 36), (dash.LT2, 72 + 24)])
def test_a_real_sized_final_report_shows_its_conclusions(tmp_path, spec, cells):
    """Review 2 MAJOR: the cells of a real final report do not crowd out grades and promotion order."""
    data = tmp_path / "data"
    _start(data, spec, "2026-12-28")
    metric = {f"m{i}": 0.5 for i in range(25)} | {"monthly_log_returns": {f"2027-{m:02d}": 0.01 for m in range(1, 13)},
                                                  "cell": {"strategy": "s", "scenario": "E0", "fee_bps": 5}}
    doc = {"schema": spec.schema, "study": spec.study_id, "mode": "study", "kind": "final", "start_label": "STUDY",
           "cells": {f"C{i:03d}/E{i % 3}": dict(metric) for i in range(cells)},
           "grades": {"A": {"P1": "MET", "P4": "NOT_MET", "grade": "REJECT"}}, "promotion_order": ["none"],
           "operational_review": {"g2": {"status": "PASS"}}}
    _report(data, "final_20271229T030000Z.json", doc, spec)
    body = _html(data, datetime(2027, 12, 29, 5, tzinfo=UTC))
    part = body.split("<h2>LT-FWD-02</h2>")[0 if spec is dash.LT1 else 1]
    assert "<b>P4</b>: NOT_MET" in part and "<b>promotion_order</b>" in part and "<b>status</b>: PASS" in part
    assert f"C{cells - 1:03d}/E{(cells - 1) % 3}" in part  # the last cell still in the table
    assert part.index("<b>grades</b>") < part.index("Selected metrics per cell")


def test_many_report_files_and_trial_names_are_bounded(tmp_path):
    """Review 2 NOTE: a page-wide bound on report files and trial names."""
    data = tmp_path / "data"
    _start(data)
    for i in range(30):
        _report(data, f"interim_090_20270402T0300{i:02d}Z.json", _interim())
        _report(data, f"interim_090_20270402T0300{i:02d}Z.json", _interim(), mode="trial")
    lt2 = _lt2(_html(data, AFTER))
    assert lt2.count("interim report J0 + 90:") == reports_tab.MAX_REPORTS
    assert "20 more files in the report folder not read" in lt2 and " and 10 more</p>" in lt2



# --- review 3 ----------------------------------------------------------------------------------------------------

def test_long_fields_before_grades_do_not_hide_the_grades(tmp_path):
    """Review 3 MAJOR: each field has its own budget and the conclusions come first (keys are written sorted)."""
    data = tmp_path / "data"
    _start(data, dash.LT1, "2026-12-28")
    missing = [{"record_date": f"d{i}", "fields": {f"f{j}": {"daily": 1, "final": 2} for j in range(5)}}
               for i in range(250)]
    doc = {"schema": dash.LT1.schema, "study": "LT-FWD-01", "mode": "study", "kind": "final", "start_label": "STUDY",
           "daily_vs_final_ledger": {"A": missing}, "g3": {"A": [{"pair": i, "x": [1, 2, 3]} for i in range(2000)]},
           "grades": {"A": {"P1": "MET", "grade": "REJECT"}}, "promotion_order": []}
    _report(data, "final_20271229T030000Z.json", json.dumps(doc, sort_keys=True), dash.LT1)
    lt1 = _html(data, datetime(2027, 12, 29, 5, tzinfo=UTC)).split("<h2>LT-FWD-02</h2>")[0]
    assert "<b>grade</b>: REJECT" in lt1 and "(more not shown)" in lt1
    assert lt1.index("<b>grades</b>") < lt1.index("<b>daily_vs_final_ledger</b>")


def test_unexpected_files_do_not_displace_reports(tmp_path):
    """Review 3 MINOR: report names are read first; only the first ten files are read."""
    data = tmp_path / "data"
    _start(data)
    for i in range(15):
        _report(data, f"aaa_junk_{i:02d}.json", "{}")
    _report(data, NAME90, _interim())
    lt2 = _lt2(_html(data, AFTER))
    assert f"interim report J0 + 90: {NAME90}" in lt2 and "6 more files in the report folder not read" in lt2
