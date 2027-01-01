"""DASH-APP PR 4: the summary line, the problem table, the record-date strip and the page check (offline).

State screens checked one by one: normal, a missing date, a hash mismatch and no data. Status is a symbol and a
word (not a color alone); times are KST; the study tabs show no performance value; the page check flags a
performance word and a slow build."""
from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest
from test_dash_app import make_folders

from moneylab.dash import app, overview, page_check, reports_tab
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
    strip = "".join(overview.strip_html(_checks(), [_summary(_days())], NOW.date()))
    assert strip.count("day ok") == 4 and "J0 ✓" in strip and ">J0+90<" in strip


def test_a_missing_date_screen():
    days = [d for d in _days() if d.date != "2027-01-03"]
    c = _checks(devs=ops.deviations(_summary(days), NOW.date()))
    fs = overview.findings(c, NOW)
    assert overview.summary_status(fs) == "bad"
    table = "".join(overview.problems_html(fs))
    assert "<span class='bad'>✗ 문제</span>" in table and "이탈 2027-01-03" in table and "이 날짜 기록 없음" in table
    strip = "".join(overview.strip_html(_checks(devs=ops.deviations(_summary(days), NOW.date())), [_summary(days)], NOW.date()))
    assert "title='2027-01-03: 이 날짜 기록 없음'>·</span>" in strip


def test_a_hash_mismatch_screen():
    days = _days("2027-01-04")
    c = _checks(devs=ops.deviations(_summary(days), NOW.date()))
    fs = overview.findings(c, NOW)
    assert [f.item for f in fs] == ["이탈 2027-01-04"] and fs[0].value == "해시 불일치"
    strip = "".join(overview.strip_html(_checks(devs=ops.deviations(_summary(days), NOW.date())), [_summary(days)], NOW.date()))
    assert "title='2027-01-04: 해시 불일치'>✗</span>" in strip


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
    assert fs[-2].value == f"결과 NOT_RUN_YET, 한 번도 실행 안 됨, 다음 실행 2027-01-06 오전 10:10:00 ({ops.local_zone_label(NOW)})"


def test_every_status_is_a_symbol_and_a_word():
    for st, (sym, word) in ops.STATUS.items():
        assert ops.badge(st) == f"<span class='{st}'>{sym} {word}</span>" and sym and word


def test_the_strip_marks_j0_and_j0_90_and_leaves_the_future_blank():
    strip = "".join(overview.strip_html(_checks(), [_summary(_days())], NOW.date()))
    assert strip.count("class='day") == 91 and strip.count(" mark'") == 2
    assert strip.count("day none") == 91 - 4 and "title='2027-04-02: 아직'>J0+90</span>" in strip
    assert "study가 아직 시작되지 않았습니다" in "".join(overview.strip_html(_checks(started=False), [_summary([], start=False)], NOW.date()))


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


def test_a_known_backup_failure_stays_a_problem():
    late = NOW - timedelta(hours=20)
    assert ops.status_of_backup(_checks(backup=ops.Backup(late, "UNKNOWN"))) == "bad"  # unknown outcome, late
    assert ops.status_of_backup(_checks(backup=ops.Backup(None, "PUSH_FAILED"))) == "bad"  # failed, time unread
    assert ops.status_of_backup(_checks(backup=ops.Backup(None, "CONFIRMED"))) == "warn"
    assert ops.status_of_backup(_checks(backup=ops.Backup(late, "CONFIRMED", True))) == "bad"
    fs = overview.findings(_checks(backup=ops.Backup(late, "UNKNOWN")), NOW)
    assert overview.summary_status(fs) == "bad"


def test_an_unreadable_next_run_is_not_ok():
    t = ops.Task("MoneyLab LT-FWD-02 daily", "2027-01-05 오전 10:10:01", "OK", True, dash.UNSHOWN)
    assert ops.status_of_task(t) == "warn"
    assert overview.findings(_checks(tasks=[t]), NOW)[0].value.endswith(f"다음 실행 읽을 수 없음 ({ops.local_zone_label(NOW)})")
    assert overview.summary_status(overview.findings(_checks(tasks=[t]), NOW)) == "caution"


def test_the_strip_shows_request_problems_as_the_problem_table_does():
    days = _days()
    reqs = [{"date": "2027-01-03", "total": 41, "not_ok": 0, "unanswered": 0, "malformed": 0}]
    c = _checks(devs=ops.deviations(_summary(days), NOW.date(), reqs))
    assert [f.item for f in overview.findings(c, NOW)] == ["이탈 2027-01-03"]
    strip = "".join(overview.strip_html(c, [_summary(days)], NOW.date()))
    assert "title='2027-01-03: 하루 요청 한도 초과 (41 / 40)'>✗</span>" in strip and strip.count("✓</span>") == 3


def test_before_the_study_the_trials_integrity_problems_count(tmp_path):
    trial = {"mode": "trial", "start": None, "start_problem": None, "commit_problems": ["x"], "mirror_problems": [],
             "days": [dash.Day("2026-12-30", why_not=["hash problems", "its commit has problems"]),
                      dash.Day("2026-12-31", why_not=["no valid 00:59 snapshot of the date in its commit"])]}
    study = {"mode": "study", "start": None, "start_problem": None, "days": []}
    c = ops.collect_checks("LT-FWD-02", dash.LT2, [trial, study], tmp_path, None, None, NOW)
    devs = c.devs
    assert not c.study_started and not c.start_unreadable
    assert devs == [("trial —", "커밋 표시 문제 1건 (상세 기록 참고)"), ("trial 2026-12-30", "hash problems")]
    fs = overview.findings(_checks(started=False, devs=devs), NOW)
    assert overview.summary_status(fs) == "bad" and fs[-1].value == "해시 불일치"


def test_an_unreadable_start_record_is_not_shown_as_not_started():
    c = ops.Checks("LT-FWD-02", NOW.date(), [], [], ops.Backup(None, "NOT_SET"), False, True, [("—", "lost")], True)
    strip = "".join(overview.strip_html(c, [_summary([], start=False)], NOW.date()))
    assert "시작 기록을 읽을 수 없어 J0를 모릅니다" in strip and "아직 시작되지 않았습니다" not in strip


def test_a_request_problem_on_a_date_without_a_record_shows_in_the_strip():
    days = _days()[:3]  # 01-02 .. 01-04; today 01-05 has no run yet
    reqs = [{"date": "2027-01-05", "total": 41, "not_ok": 0, "unanswered": 0, "malformed": 0}]
    c = _checks(devs=ops.deviations(_summary(days), NOW.date(), reqs))
    strip = "".join(overview.strip_html(c, [_summary(days)], NOW.date()))
    assert "title='2027-01-05: 하루 요청 한도 초과 (41 / 40)'>✗</span>" in strip


def _collect(tmp_path, study):
    return ops.collect_checks("LT-FWD-02", dash.LT2, [study], tmp_path, None, None, NOW)


def test_a_start_record_whose_j0_does_not_read_is_a_problem(tmp_path):
    study = {"mode": "study", "start": {"label": "STUDY", "r_day": "2027-01-01", "j0": "?", "code_commit": "x"},
             "start_problem": None, "days": [], "commit_problems": [], "mirror_problems": []}
    c = _collect(tmp_path, study)
    assert c.study_started and c.start_unreadable and c.devs[0][1].startswith("시작 기록의 J0를 읽을 수 없음")
    fs = overview.findings(c, NOW)
    assert overview.summary_status(fs) == "bad"
    strip = "".join(overview.strip_html(c, [study], NOW.date()))
    assert "J0를 모릅니다" in strip
    sec = "".join(ops.checks_html(c, NOW))
    assert "시작 기록 또는 J0를 읽을 수 없음" in sec and "시작 전" not in sec


def test_a_lost_start_record_is_not_shown_as_not_started(tmp_path):
    study = {"mode": "study", "start": None, "days": [], "commit_problems": [], "mirror_problems": [],
             "start_problem": "the start record is missing or unreadable, but study evidence exists"}
    c = _collect(tmp_path, study)
    assert c.start_unreadable and c.devs == [("—", study["start_problem"])]
    sec = "".join(ops.checks_html(c, NOW))
    assert "시작 기록 또는 J0를 읽을 수 없음" in sec and "study 기록은 있지만 시작 기록이 없거나 읽을 수 없음" in sec
    assert "시작 전" not in sec
    assert overview.findings(c, NOW)[0].value == "study 기록은 있지만 시작 기록이 없거나 읽을 수 없음"


def test_before_the_study_the_deviation_table_lists_the_trial_problems():
    c = _checks(started=False, devs=[("trial 2026-12-30", "hash problems")])
    sec = "".join(ops.checks_html(c, NOW))
    assert "study 시작 전: trial의" in sec and "해시 불일치" in sec


def test_reasons_are_korean_in_the_new_parts():
    assert ops.ko_reasons("hash problems; mirror: missing copy (required in study mode); odd") == \
        "해시 불일치; 미러: 사본 없음 (study 모드 필수); odd"
    assert "09:59 KST" in ops.ko_reason("no valid 00:59 snapshot of the date in its commit")


def test_the_page_check_reads_what_the_server_reads(monkeypatch):
    monkeypatch.delenv("MONEYLAB_STATE_DIR", raising=False)
    import argparse
    p = argparse.ArgumentParser()
    app.add_source_args(p)
    args = p.parse_args(["--no-tasks", "--code-commit", "a" * 40])
    src = app.source_of(args)
    assert src.state is not None and str(src.state).replace("\\", "/").endswith("MoneyLab-state")
    assert src.code_commit == "a" * 40 and src.tasks is None


@pytest.mark.parametrize("label,want", [("interim J0 + 90", "중간 보고 J0 + 90"),
                                        ("end of period J0 + 365", "기간 끝 J0 + 365")])
def test_report_labels_are_korean(label, want):
    assert ops._report_ko(label) == want


@pytest.mark.parametrize("j0,bad", [("2027-01-02T00:00:00Z", False), ("2027-01-02T99:99:99Z", True),
                                    ("2027-01-02T05:00:00Z", True), ("2027-01-02", True),
                                    ("2027-01-02T00:00:00.123456Z", True), ("2027-01-02T00:00:00.000000Z", False)])
def test_the_j0_is_read_as_written_in_the_start_record(tmp_path, j0, bad):
    import json
    data = tmp_path / "data"
    st = data / "processed/lt_fwd_02/start.json"
    st.parent.mkdir(parents=True)
    st.write_text(json.dumps({"label": "STUDY", "r_day": "2027-01-01T00:00:00Z", "j0": j0,
                              "code_commit": "b87234a4f16aea13cc75cdf8f13f461259c599f6"}), encoding="utf-8")
    src = app.Source(data, None, dash.DEFAULT_CODE, None)
    body = app.page("lt2", src, "KEY", now=NOW)
    summary = body.split("<p class='summary'>", 1)[1].split("</p>", 1)[0]
    assert ("J0를 모릅니다" in body) is bad and ("시작 기록의 J0를 읽을 수 없음" in body) is bad
    assert "<span class='bad'>✗ 문제</span>" in summary  # bad J0, or dates 01-02 .. 01-04 without a record
    top = body.split("<details>", 1)[0]
    # no date or obligation is inferred from an unknown J0; a valid J0 gives the missing dates and the report date
    assert ("이 날짜 기록 없음" in top) is not bad and ("J0 + 90 = 2027-04-02" in top) is not bad


def _on_zone(hours: int) -> datetime:
    from datetime import timezone

    class OnZone(datetime):
        def astimezone(self, tz=None):  # type: ignore[override]
            return datetime.astimezone(self, tz or timezone(timedelta(hours=hours)))

    return OnZone(2027, 1, 5, tzinfo=UTC)


def test_the_task_times_say_when_the_pc_is_not_on_kst():
    assert ops.local_zone_label(_on_zone(9)) == "이 PC의 시간, KST"
    assert ops.local_zone_label(_on_zone(-5)) == "이 PC의 시간 UTC-5, KST 아님"
    assert "예약 작업 (이 PC의 시간 UTC-5, KST 아님)" in "".join(ops.checks_html(_checks(), _on_zone(-5)))
    fs = overview.findings(_checks(tasks=[_task("weekly", "NOT_RUN_YET", "never")]), _on_zone(-5))
    assert fs[0].value.endswith("(이 PC의 시간 UTC-5, KST 아님)")


def _write_requests(data, day: str, n: int) -> None:
    base = data / "raw/upbit/lt_fwd_02_requests" / day
    base.mkdir(parents=True)
    for k in range(n):
        stamp = f"{day.replace('-', '')}T0220{k:02d}000000Z"
        (base / f"req_{stamp}_daily.json").write_text("{}", encoding="utf-8")
        (base / f"res_{stamp}_daily.json").write_text('{"status_code": 200}', encoding="utf-8")


def test_before_the_study_request_problems_count(tmp_path):
    data, mirror, mirror2 = make_folders(tmp_path)
    _write_requests(data, "2026-12-31", 41)
    body = app.page("lt2", app.Source(data, mirror, dash.DEFAULT_CODE, mirror2), "KEY", now=NOW)
    top = body.split("<details>", 1)[0]
    summary = top.split("<p class='summary'>", 1)[1].split("</p>", 1)[0]
    assert "<span class='bad'>✗ 문제</span>" in summary
    assert "요청 2026-12-31" in top and "하루 요청 한도 초과 (41 / 40)" in top
    assert ops.request_problems([{"date": "2027-01-01", "total": 1, "not_ok": 0, "unanswered": 0,
                                  "malformed": 0}]) == []


def test_a_j0_at_the_end_of_the_calendar_is_unreadable_not_a_crash(tmp_path):
    import json
    data = tmp_path / "data"
    st = data / "processed/lt_fwd_02/start.json"
    st.parent.mkdir(parents=True)
    st.write_text(json.dumps({"label": "STUDY", "r_day": "9999-12-30T00:00:00Z", "j0": "9999-12-31T00:00:00Z",
                              "code_commit": "b87234a4f16aea13cc75cdf8f13f461259c599f6"}), encoding="utf-8")
    src = app.Source(data, None, dash.DEFAULT_CODE, None)
    body = app.page("lt2", src, "KEY", now=NOW)
    assert "J0를 모릅니다" in body and "시작 기록의 J0를 읽을 수 없음" in body
    app.page("reports", src, "KEY", now=NOW)  # builds
    start = {"study": "LT-FWD-02", "mode": "study", "label": "STUDY", "schema": dash.LT2.schema,
             "prereg_sha256": reports_tab.PREREG_SHA256["LT-FWD-02"], "r_day": "9999-12-30T00:00:00Z",
             "j0": "9999-12-31T00:00:00Z"}
    assert reports_tab._j0(start, dash.LT2) == (None, "시작 기록의 J0가 날짜 범위를 벗어남(기간을 계산할 수 없음)")


def test_an_r_day_at_the_end_of_the_calendar_is_unreadable(tmp_path):
    """PR #119 round 6 MINOR: R = 9999-12-31 has no next day for J0."""
    start = {"study": "LT-FWD-02", "mode": "study", "label": "STUDY", "schema": dash.LT2.schema,
             "prereg_sha256": reports_tab.PREREG_SHA256["LT-FWD-02"], "r_day": "9999-12-31T00:00:00Z",
             "j0": "9999-12-31T00:00:00Z"}
    assert reports_tab._j0(start, dash.LT2)[0] is None
    import json
    st = tmp_path / "data/processed/lt_fwd_02/start.json"
    st.parent.mkdir(parents=True)
    st.write_text(json.dumps(start), encoding="utf-8")
    src = app.Source(tmp_path / "data", None, dash.DEFAULT_CODE, None)
    for tab in ("lt2", "reports"):
        app.page(tab, src, "KEY", now=NOW)  # builds


def test_the_summary_says_what_it_counts_after_the_study_starts():
    line = "".join(overview.summary_html(_checks(), []))
    assert "study 점검: 시작 기록·커밋·미러와 J0 이후 날짜" in line and "trial 기록은 아래 상세 기록" in line
    assert "J0 이후" not in "".join(overview.summary_html(_checks(started=False), []))
    unknown = ops.Checks("LT-FWD-02", NOW.date(), [], [], ops.Backup(None, "NOT_SET"), False, True, [], True)
    assert "J0를 몰라 날짜 범위 없이 관찰된 문제만" in "".join(overview.summary_html(unknown, []))
