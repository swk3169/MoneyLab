"""DASH-APP PR 4: the summary line, the problem table, the record-date strip and the page check (offline).

State screens checked one by one: normal, a missing date, a hash mismatch and no data. Status is a symbol and a
word (not a color alone); times are KST; the study tabs show no performance value; the page check flags a
performance word and a slow build."""
from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from test_dash_app import make_folders

from moneylab.dash import app, overview, page_check
from moneylab.dash import lt_fwd_dash as dash
from moneylab.dash import ops_checks as ops

NOW = datetime(2027, 1, 5, 3, 0, tzinfo=UTC)  # 12:00 KST
J0 = date(2027, 1, 2)


def _task(name: str, result: str = "OK", last: str = "2027-01-05 오전 10:10:01") -> ops.Task:
    return ops.Task(f"MoneyLab LT-FWD-02 {name}", last, result, result == "OK", "2027-01-06 오전 10:10:00")


def _summary(days: list[dash.Day], start: bool = True) -> dict[str, Any]:
    return {"mode": "study", "start": {"j0": J0.isoformat(), "label": "STUDY", "r_day": "2027-01-01",
                                       "code_commit": "x"} if start else None,
            "days": days, "commit_problems": [], "mirror_problems": [], "start_problem": None}


def _checks(*, tasks: list[ops.Task] | None | str = "default", last: datetime | None = NOW - timedelta(hours=1),
            backup: ops.Backup | None = None, devs: list[tuple[str, str]] | None = None,
            started: bool = True) -> ops.Checks:
    rec = ops.RecordRow("study", started, ("2027-01-05", last) if last else None,
                        last is not None and NOW - last > ops.RECORD_LATE, started, ("interim J0 + 90", date(2027, 4, 2)))
    b = backup or ops.Backup(NOW - timedelta(hours=2), "CONFIRMED")
    return ops.Checks("LT-FWD-02", NOW.date(), [_task("daily")] if tasks == "default" else tasks,  # type: ignore[arg-type]
                      [rec], b,
                      b.when is not None and NOW - b.when > ops.BACKUP_LATE, started, devs or [])


def _days(*bad: str) -> list[dash.Day]:
    out = []
    for i in range(4):
        d = (J0 + timedelta(days=i)).isoformat()
        out.append(dash.Day(d, why_not=["hash problems"] if d in bad else []))
    return out


def test_normal_screen():
    c = _checks()
    fs = overview.findings(c, NOW)
    assert fs == [] and overview.summary_status(fs) == "ok"
    line = "".join(overview.summary_html(c, fs))
    assert "<span class='ok'>✓ 정상</span>" in line and "발견된 문제 없음" in line
    assert "표시할 문제가 없습니다" in "".join(overview.problems_html(fs))
    strip = "".join(overview.strip_html([_summary(_days())], NOW.date()))
    assert strip.count("day ok") == 4 and "J0 ✓" in strip and ">J0+90<" in strip


def test_a_missing_date_screen():
    days = [d for d in _days() if d.date != "2027-01-03"]
    c = _checks(devs=ops.deviations(_summary(days), NOW.date()))
    fs = overview.findings(c, NOW)
    assert overview.summary_status(fs) == "bad"
    table = "".join(overview.problems_html(fs))
    assert "<span class='bad'>✗ 문제</span>" in table and "이탈 2027-01-03" in table and "이 날짜 기록 없음" in table
    strip = "".join(overview.strip_html([_summary(days)], NOW.date()))
    assert "title='2027-01-03: 기록 없음'>·</span>" in strip


def test_a_hash_mismatch_screen():
    days = _days("2027-01-04")
    c = _checks(devs=ops.deviations(_summary(days), NOW.date()))
    fs = overview.findings(c, NOW)
    assert [f.item for f in fs] == ["이탈 2027-01-04"] and fs[0].value == "hash problems"
    strip = "".join(overview.strip_html([_summary(days)], NOW.date()))
    assert "title='2027-01-04: hash problems'>✗</span>" in strip


def test_a_no_data_screen():
    c = _checks(tasks=None, last=None, backup=ops.Backup(None, "NO_LOG"))
    fs = overview.findings(c, NOW)
    assert [(f.status, f.item) for f in fs] == [("bad", "study(본 연구) 기록"), ("warn", "예약 작업"),
                                                ("warn", "해시 백업")]
    assert overview.summary_status(fs) == "bad"
    c = _checks(tasks=None, backup=ops.Backup(None, "NOT_SET"))  # nothing wrong found, but not checked
    fs = overview.findings(c, NOW)
    assert overview.summary_status(fs) == "caution" and {f.status for f in fs} == {"warn"}
    assert "확인 못 함 2건" in "".join(overview.summary_html(c, fs))


def test_the_problem_table_is_worst_first_and_at_most_seven_rows():
    tasks = [_task("weekly", "NOT_RUN_YET", "never"), _task("daily", "1 (0x1)")]
    devs = [(f"2027-01-0{i}", "x") for i in range(1, 9)]
    c = _checks(tasks=tasks, devs=devs, backup=ops.Backup(None, "NO_LOG"))
    fs = overview.findings(c, NOW)
    assert [f.status for f in fs] == ["bad"] * 9 + ["caution", "warn"]
    table = "".join(overview.problems_html(fs))
    assert table.count("<tr><td>") == overview.PROBLEM_ROWS and "4건 더 있습니다" in table
    assert "결과 NOT_RUN_YET, 한 번도 실행 안 됨" not in table  # ranked below the problems


def test_every_status_is_a_symbol_and_a_word():
    for st, (sym, word) in ops.STATUS.items():
        assert ops.badge(st) == f"<span class='{st}'>{sym} {word}</span>" and sym and word


def test_the_strip_marks_j0_and_j0_90_and_leaves_the_future_blank():
    strip = "".join(overview.strip_html([_summary(_days())], NOW.date()))
    assert strip.count("class='day") == 91 and strip.count(" mark'") == 2
    assert strip.count("day none") == 91 - 4 and "title='2027-04-02: 아직'>J0+90</span>" in strip
    assert "study가 아직 시작되지 않았습니다" in "".join(overview.strip_html([_summary([], start=False)], NOW.date()))


def test_times_are_kst():
    assert ops.kst(datetime(2027, 1, 1, 15, 30, tzinfo=UTC)) == "2027-01-02 00:30 KST"
    sec = "".join(ops.checks_html(_checks(), NOW))
    assert "2027-01-05 11:00 KST" in sec and "UTC)</th>" not in sec.replace("(UTC 날짜)", "")


def test_the_study_tabs_are_korean_and_fold_the_english_details(tmp_path):
    data, mirror, mirror2 = make_folders(tmp_path)
    src = app.Source(data, mirror, dash.DEFAULT_CODE, mirror2)
    for tab, sid in (("lt1", "LT-FWD-01"), ("lt2", "LT-FWD-02")):
        body = app.page(tab, src, "KEY", now=NOW)
        assert "<html lang='ko'>" in body and f"<h1>{sid} 운영</h1>" in body and "문제표" in body
        assert body.index("<p class='summary'>") < body.index("문제표") < body.index("기록일 흐름") \
            < body.index("점검 항목") < body.index("<details><summary>상세 기록")
        assert "2027-01-05 12:00 KST" in body  # the read time


def test_the_page_check_passes_on_a_clean_page_and_flags_problems(tmp_path):
    data, mirror, mirror2 = make_folders(tmp_path)
    src = app.Source(data, mirror, dash.DEFAULT_CODE, mirror2)
    lines, problems = page_check.run(src, max_seconds=60, now=NOW)
    assert problems == [] and len(lines) == len(app.TABS) and lines[0].startswith("LT-FWD-01: ")
    assert "LT-FWD-01 " in lines[0] and lines[0].rsplit(", ", 1)[1] in ("LT-FWD-01 정상", "LT-FWD-01 주의",
                                                                         "LT-FWD-01 문제")
    assert page_check.check_tab("lt1", "<head>weight</head><p>ok</p>") == []
    assert page_check.check_tab("lt1", "<head></head><p>Daily MDD 0.2</p>") == ["lt1: the page shows 'mdd'"]
    assert page_check.check_tab("reports", "<head></head><p>MDD</p>") == []
    _lines, slow = page_check.run(src, max_seconds=0.0, now=NOW)
    assert len(slow) == len(app.TABS) and all("more than 0.0 s" in p for p in slow)


def test_the_page_check_command(tmp_path, capsys):
    data, mirror, mirror2 = make_folders(tmp_path)
    code = page_check.main(["--data-dir", str(data), "--mirror", str(mirror), "--lt2-mirror", str(mirror2),
                            "--no-tasks"])
    out = capsys.readouterr().out
    assert code == 0 and out.strip().endswith("page check: ok")


@pytest.mark.parametrize("label,want", [("interim J0 + 90", "중간 보고 J0 + 90"),
                                        ("end of period J0 + 365", "기간 끝 J0 + 365")])
def test_report_labels_are_korean(label, want):
    assert ops._report_ko(label) == want
