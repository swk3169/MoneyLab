"""DASH-APP PR 6: every tab of the local page for five synthetic study states, compared with the reference HTML
kept in tests/golden/dash/ (offline; nothing outside tmp_path is read or written, no server, no schtasks).

The states: normal, a missing record date, a hash mismatch, no data, and no scheduled tasks or backup log. Each
state is built in a fresh tmp folder with a fixed "now", a fixed access key and a fixed task list, and the folder
path is replaced by <tmp> before the comparison, so the same input always gives the same HTML. The time zone label
of the task times (the PC's own zone) is fixed to KST.

To update the reference files after an intended change of the page, run (then review the diff of tests/golden):

    MONEYLAB_UPDATE_GOLDEN=1 python -m pytest -q -p no:cacheprovider tests/test_dash_golden.py      (bash)
    $env:MONEYLAB_UPDATE_GOLDEN = "1"; python -m pytest -q -p no:cacheprovider tests/test_dash_golden.py;
    Remove-Item Env:MONEYLAB_UPDATE_GOLDEN                                                           (PowerShell)
"""
from __future__ import annotations

import json
import os
import re
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import pytest
from test_dash_ops_checks import HEADER, SHA, _row
from test_lt_fwd_dash import make_day
from test_lt_fwd_dash_02 import CODE2, SECRET, make_day2

from moneylab.dash import app, overview, page_check, reports_tab
from moneylab.dash import lt_fwd_dash as dash
from moneylab.dash import ops_checks as ops

GOLDEN = Path(__file__).parent / "golden" / "dash"
UPDATE = os.environ.get("MONEYLAB_UPDATE_GOLDEN") == "1"
NOW = datetime(2027, 1, 5, 3, 0, tzinfo=UTC)  # 12:00 KST, after both studies' record runs that day
KEY = "GOLDEN-KEY"
J0 = ("2027-01-02", "2027-01-03", "2027-01-04", "2027-01-05")  # J0 .. today
LT1 = "processed/lt_fwd_01"
LT2 = "processed/lt_fwd_02"
STATES = ("normal", "missing_day", "hash_mismatch", "no_data", "no_tasks_or_backup")

TASKS = "\n".join([
    HEADER,
    _row("MoneyLab LT-FWD-01 snapshot", "2027-01-05 오전 9:58:01", "0", "2027-01-06 오전 9:58:00"),
    _row("MoneyLab LT-FWD-01 daily", "2027-01-05 오전 10:10:01", "0", "2027-01-06 오전 10:10:00"),
    _row("MoneyLab LT-FWD-01 hash backup", "2027-01-05 오전 10:40:01", "0", "2027-01-05 오후 8:00:00"),
    _row("MoneyLab LT-FWD-02 snapshot", "2027-01-05 오전 9:58:01", "0", "2027-01-06 오전 9:58:00"),
    _row("MoneyLab LT-FWD-02 daily", "2027-01-05 오전 11:20:01", "0", "2027-01-06 오전 11:20:00"),
    _row("MoneyLab LT-FWD-02 hash backup", "2027-01-05 오전 12:40:01", "0", "2027-01-05 오후 1:10:00"),
])


def _w(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc), encoding="utf-8")


def _backup_log(state: Path, sub: str, study: str, when: str) -> None:
    p = state / sub / "logs" / "hash_backup.log"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"==== {when}\nmodule C:\\tool\\src\\moneylab\\evidence\\lt_fwd_hash_backup.py\nstudy {study}\n"
                 f"selected 6 files, 2 new, 0 intents without a marker yet; plan: push {SHA}\npush exit 0\n"
                 f"confirmed {SHA}\n", encoding="utf-8")


def build(state: str, tmp: Path) -> app.Source:
    """The folders of one state: both studies in study mode from J0 2027-01-02 through today, with mirrors."""
    data, mirror, mirror2, st = tmp / "data", tmp / "mirror", tmp / "mirror-02", tmp / "state"
    mirror.mkdir(parents=True)
    mirror2.mkdir(parents=True)
    tasks: Callable[[], str] | None = lambda: TASKS  # noqa: E731
    if state != "no_data":
        _w(data / LT1 / "start.json", {"label": "STUDY", "r_day": "2027-01-01T00:00:00Z",
                                       "j0": "2027-01-02T00:00:00Z", "code_commit": dash.DEFAULT_CODE,
                                       "created_utc": "2027-01-01T10:00:00Z"})
        _w(data / LT2 / "start.json", {"label": "STUDY", "r_day": "2027-01-01T00:00:00Z",
                                       "j0": "2027-01-02T00:00:00Z", "code_commit": CODE2, "mode": "study",
                                       "study": "LT-FWD-02"})
        for d in J0:
            if state == "missing_day" and d == "2027-01-03":
                continue
            made = make_day(data, d, mirror=mirror, root=LT1)
            made2 = make_day2(data, d, root=LT2)
            for rel in (made2["manifest"], made2["marker"]):  # the LT-FWD-02 hash mirror (study mode needs it)
                dst = mirror2 / rel.split("/", 1)[1]
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes((data / rel).read_bytes())
            if state == "hash_mismatch" and d == "2027-01-04":
                (data / made["snap"]).write_text(json.dumps({"valid": True, "changed": 1}), encoding="utf-8")
                (data / made2["run"]).write_text(json.dumps({"changed": 1}), encoding="utf-8")
            req = data / "raw/upbit/lt_fwd_02_requests" / d
            ymd = d.replace("-", "")
            for name in (f"req_{ymd}T005913000000Z_snapshot.json", f"req_{ymd}T022003000000Z_daily.json"):
                _w(req / name, {"url": "x"})
                _w(req / name.replace("req_", "res_"), {"status_code": 200, "parsed": {"best_ask": SECRET}})
    if state == "no_tasks_or_backup":
        tasks = lambda: HEADER  # noqa: E731 (schtasks answers, but no MoneyLab task is registered)
    else:
        _backup_log(st, "lt_fwd_01", "LT-FWD-01", "2027-01-05 10:40:02.10")
        _backup_log(st, "lt_fwd_02", "LT-FWD-02", "2027-01-05  0:40:02.27")
    return app.Source(data, mirror, dash.DEFAULT_CODE, mirror2, state=st, tasks=tasks)


def render(state: str, tmp: Path) -> dict[str, str]:
    src = build(state, tmp)
    out = {}
    for tab, _name in app.TABS:
        html = app.page(tab, src, KEY, now=NOW)
        for t in sorted({v for p in (str(tmp), tmp.as_posix(), str(tmp).replace("\\", "\\\\"))
                         for v in (p, dash._e(p))}, key=len, reverse=True):  # also as the page escapes it
            html = html.replace(t, "<tmp>")
        # a path under the tmp folder reads the same on Windows and Linux
        out[tab] = re.sub(r"<tmp>[^<'\"\s]*", lambda m: m.group(0).replace("\\", "/"), html)
    return out


@pytest.fixture(autouse=True)
def _kst(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ops, "local_zone_label", lambda now=None: "이 PC의 시간, KST")


@pytest.mark.parametrize("state", STATES)
def test_each_tab_matches_its_reference_html(state: str, tmp_path: Path) -> None:
    pages = render(state, tmp_path)
    for tab, html in pages.items():
        ref = GOLDEN / f"{state}_{tab}.html"
        if UPDATE:
            ref.parent.mkdir(parents=True, exist_ok=True)
            ref.write_bytes(html.encode("utf-8"))
            continue
        assert ref.is_file(), f"no reference {ref.name}: run the update command in this file's header"
        want = ref.read_bytes().decode("utf-8").replace("\r\n", "\n")  # a CRLF checkout of the reference
        assert html == want, f"{ref.name} differs from the built page: review the change, then update the reference"
    if UPDATE:  # never a silent pass: the update run says it wrote the references instead of comparing
        pytest.skip(f"MONEYLAB_UPDATE_GOLDEN=1: wrote the references of {state}; review the diff of tests/golden")


def test_a_changed_reference_fails_the_comparison(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # the comparison really runs: a reference that differs by one character fails
    gold = tmp_path / "golden"
    gold.mkdir()
    for f in GOLDEN.glob("normal_*.html"):
        (gold / f.name).write_bytes(f.read_bytes())
    monkeypatch.setattr(sys.modules[__name__], "GOLDEN", gold)
    test_each_tab_matches_its_reference_html("normal", tmp_path / "ok")
    ref = gold / "normal_lt1.html"
    ref.write_bytes(ref.read_bytes().replace(b"</body>", b"x</body>"))
    with pytest.raises(AssertionError, match="normal_lt1.html differs"):
        test_each_tab_matches_its_reference_html("normal", tmp_path / "changed")
    ref.unlink()
    with pytest.raises(AssertionError, match="no reference normal_lt1.html"):
        test_each_tab_matches_its_reference_html("normal", tmp_path / "missing")


def test_the_same_input_gives_the_same_html(tmp_path: Path) -> None:
    for state in STATES:
        assert render(state, tmp_path / "a" / state) == render(state, tmp_path / "b" / state)


def test_the_states_show_what_they_are_built_for(tmp_path: Path) -> None:
    summ = {s: {t: page_check.summary_of(h) for t, h in render(s, tmp_path / s).items()} for s in STATES}
    assert summ["normal"] == {"lt1": "LT-FWD-01 정상", "lt2": "LT-FWD-02 정상", "reports": None}
    for s in ("missing_day", "hash_mismatch", "no_tasks_or_backup"):
        assert summ[s]["lt1"] == "LT-FWD-01 문제" and summ[s]["lt2"] == "LT-FWD-02 문제", (s, summ[s])
    pages = render("missing_day", tmp_path / "m2")
    assert "title='2027-01-03: 이 날짜 기록 없음'>·</span>" in pages["lt1"]
    assert "해시 불일치" in render("hash_mismatch", tmp_path / "h2")["lt1"]
    assert "study가 아직 시작되지 않았습니다" in render("no_data", tmp_path / "n2")["lt1"]
    no = render("no_tasks_or_backup", tmp_path / "t2")["lt2"]
    assert "MoneyLab LT-FWD-02 작업 없음" in no


def test_every_reference_page_passes_the_page_check(tmp_path: Path) -> None:
    for state in STATES:
        for tab, html in render(state, tmp_path / state).items():
            assert page_check.check_tab(tab, html) == [], (state, tab)
            assert SECRET not in html, (state, tab)


# --- row limits (page_check.row_limits) ---------------------------------------------------------------------------

def test_every_reference_page_keeps_its_row_limits_and_names_each_capped_table(tmp_path: Path) -> None:
    names = set()
    for state in STATES:
        for tab, html in render(state, tmp_path / state).items():
            assert page_check.check_rows(tab, html) == [], (state, tab)
            names |= {n for n, _rows in page_check.table_rows(html)}
    assert {"problems", "deviations", "requests", "strip"} <= names  # the tables these states fill are found


def _checks_with(devs: int) -> ops.Checks:
    tasks = [ops.Task(f"MoneyLab LT-FWD-02 t{i}", "never", "NOT_RUN_YET", False, "N/A") for i in range(5)]
    return ops.Checks("LT-FWD-02", NOW.date(), tasks, [], ops.Backup(None, "NO_LOG"), False, True,
                      [(f"2027-01-{i % 28 + 1:02d}", "hash problems") for i in range(devs)])


def test_a_long_problem_list_shows_at_most_the_limit_and_passes_the_check() -> None:
    c = _checks_with(40)
    fs = overview.findings(c, NOW)
    html = "".join(overview.problems_html(fs) + ops.checks_html(c, NOW))
    rows = dict(page_check.table_rows(html))
    assert rows["problems"] == overview.PROBLEM_ROWS and rows["deviations"] == ops.DEVIATIONS_SHOWN
    assert page_check.check_rows("lt2", html) == []


def test_the_limit_comes_from_the_page_constant(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(overview, "PROBLEM_ROWS", 3)
    fs = overview.findings(_checks_with(10), NOW)
    html = "".join(overview.problems_html(fs))
    assert "최대 3줄" in html and dict(page_check.table_rows(html))["problems"] == 3
    assert page_check.row_limits()["problems"] == 3 and page_check.check_rows("lt2", html) == []


def test_a_table_over_its_limit_or_without_a_limit_is_a_problem(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = "".join("<tr><td>x</td></tr>" for _ in range(overview.PROBLEM_ROWS + 1))
    over = f"<table data-rows='problems'><tr><th>h</th></tr>{rows}</table>"
    assert page_check.table_rows(over) == [("problems", overview.PROBLEM_ROWS + 1)]
    assert page_check.check_rows("lt1", over) == [
        f"lt1: the table 'problems' has {overview.PROBLEM_ROWS + 1} rows (limit {overview.PROBLEM_ROWS})"]
    assert page_check.check_rows("lt1", "<table data-rows='other'><tr><th>h</th></tr></table>") == [
        "lt1: the table 'other' has no row limit"]
    strip = "<div class='strip' data-rows='strip'>" + "<span class='day ok'>✓</span>" * (overview.STRIP_CELLS + 1) + \
        "<span class='legend'>x</span></div><span class='day ok'>outside</span>"
    assert page_check.table_rows(strip) == [("strip", overview.STRIP_CELLS + 1)]
    assert page_check.check_rows("lt1", strip) == [
        f"lt1: the table 'strip' has {overview.STRIP_CELLS + 1} rows (limit {overview.STRIP_CELLS})"]
    # the page check of the real tabs runs the row check too
    monkeypatch.setattr(app, "page", lambda tab, src, key, now: "<html><head></head><body>" + over + "</body></html>")
    _lines, problems = page_check.run(app.Source(Path("none"), None, "", None), 10.0, NOW)
    assert problems == [f"{t}: the table 'problems' has {overview.PROBLEM_ROWS + 1} rows (limit "
                        f"{overview.PROBLEM_ROWS})" for t, _n in app.TABS]



def test_the_strip_limit_is_what_the_strip_can_show() -> None:
    assert page_check.row_limits()["strip"] == overview.STRIP_CELLS == min(overview.STRIP_MAX, ops.PERIOD_DAYS)


def test_only_the_report_cell_table_leaves_out_its_more_row() -> None:
    rows = "".join("<tr><td>d</td></tr>" for _ in range(dash.LT2_REQUEST_DAYS)) + "<tr class='more'><td>x</td></tr>"
    html = f"<table data-rows='requests'><tr><th>h</th></tr>{rows}</table>"
    assert page_check.table_rows(html) == [("requests", dash.LT2_REQUEST_DAYS + 1)]
    assert page_check.check_rows("lt2", html) != []


def test_a_table_inside_a_named_table_does_not_add_to_its_rows() -> None:
    html = ("<table data-rows='problems'><tr><th>h</th></tr><tr><td><table><tr><td>a</td></tr><tr><td>b</td></tr>"
            "</table></td></tr></table>")
    assert page_check.table_rows(html) == [("problems", 1)]


@pytest.mark.parametrize("cells,shown,more", [(reports_tab.MAX_CELL_ROWS, reports_tab.MAX_CELL_ROWS, False),
                                              (reports_tab.MAX_CELL_ROWS + 1, reports_tab.MAX_CELL_ROWS, True)])
def test_the_report_cell_table_keeps_its_limit_with_or_without_the_more_row(cells: int, shown: int,
                                                                            more: bool) -> None:
    html = "".join(reports_tab._cells_html({f"C{i}/E0": {"n_returns": 1} for i in range(cells)}))
    assert dict(page_check.table_rows(html))["report_cells"] == shown
    assert ("(더 있음, 표시 안 함)" in html) is more and page_check.check_rows("reports", html) == []


def test_one_report_cell_row_too_many_is_a_problem() -> None:
    rows = "".join("<tr><td>c</td></tr>" for _ in range(reports_tab.MAX_CELL_ROWS + 1))
    html = f"<table data-rows='report_cells'><tr><th>cell</th></tr>{rows}</table>"
    assert page_check.check_rows("reports", html) == [
        f"reports: the table 'report_cells' has {reports_tab.MAX_CELL_ROWS + 1} rows (limit {reports_tab.MAX_CELL_ROWS})"]
