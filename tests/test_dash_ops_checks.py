"""DASH-APP PR 2: the operations checks at the top of each tab (offline; synthetic task lists, logs and records).

Checks: the scheduled task list is read by column position and only the name, times and result code are shown;
the hash backup log gives only a time and a status code; the last record, the next report date and the deviation
list come from the existing records and checks; no performance value, log text or command line reaches the page;
reading writes nothing."""
from __future__ import annotations

import json
import os
import subprocess
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from test_dash_app import _tree, make_folders
from test_lt_fwd_dash import SECRET

from moneylab.dash import app, ops_checks as ops
from moneylab.dash import lt_fwd_dash as dash

HEADER = ('"호스트 이름","작업 이름","다음 실행 시간","상태","로그온 모드","마지막 실행 시간","마지막 결과","만든 이",'
          '"실행할 작업"')
SHA = "166cbd43118d789c093f008724fcd83947e3e366"


def _row(name: str, last: str, result: str, nxt: str, cmd: str = r"C:\secret-place\run.cmd") -> str:
    return f'"PC","\\{name}","{nxt}","준비","대화형만","{last}","{result}","PC\\USER","{cmd}"'


TASKS = "\n".join([
    HEADER,
    _row("MoneyLab LT-FWD-01 daily", "2027-01-01 오전 10:10:01", "0", "2027-01-02 오전 10:10:00"),
    _row("MoneyLab LT-FWD-01 daily", "2027-01-01 오전 10:10:01", "0", "2027-01-02 오후 8:00:00"),  # 2nd trigger
    _row("MoneyLab LT-FWD-01 hash backup", "2027-01-01 오전 10:40:01", "1", "2027-01-01 오후 8:00:00"),
    _row("MoneyLab LT-FWD-010 other", "2027-01-01 오전 10:40:01", "0", "N/A"),
    _row("Other task", "2027-01-01 오전 10:40:01", "0", "N/A"),
    HEADER,  # schtasks repeats the header per folder
    _row("MoneyLab LT-FWD-02 weekly", "1999-11-30 오전 12:00:00", "267011", "2027-01-04 오후 12:35:00"),
    _row("MoneyLab LT-FWD-02 daily", "<script>", "x", "1/2/2027 11:20:00 AM"),
])


def test_shared_constants_equal_the_study_code():
    from moneylab.backtest import lt_fwd as lf
    from moneylab.backtest import lt_fwd_eval as ev
    assert ops.INTERIM_DAYS == ev.INTERIM_DAYS and ops.PERIOD_DAYS == lf.PERIOD_DAYS


def test_the_task_list_is_read_by_column_position():
    t1 = ops.parse_tasks(TASKS, "LT-FWD-01")
    assert [t.name for t in t1] == ["MoneyLab LT-FWD-01 daily", "MoneyLab LT-FWD-01 hash backup"]
    daily, backup = t1
    assert (daily.last_run, daily.result, daily.result_ok, daily.next_run) == \
        ("2027-01-01 오전 10:10:01", "OK", True, "2027-01-02 오전 10:10:00")  # the first trigger row
    assert backup.result == "1 (0x1)" and not backup.result_ok
    weekly, daily2 = sorted(ops.parse_tasks(TASKS, "LT-FWD-02"), key=lambda t: t.name, reverse=True)
    assert (weekly.last_run, weekly.result) == ("never", "NOT_RUN_YET")
    assert (daily2.last_run, daily2.result, daily2.next_run) == ("?", "?", "1/2/2027 11:20:00 AM")


@pytest.mark.parametrize("text", [None, "", "a,b\n1,2"])
def test_an_unreadable_task_list_is_not_read(text):
    assert ops.parse_tasks(text, "LT-FWD-01") is None


def _fake_schtasks(there: dict[str, str], full: str | None = None, seen: list | None = None):
    """A stand-in for subprocess.run: /tn <name> answers for the names in there, the rest exit 1 (no such task or
    access denied: schtasks cannot tell them apart); the whole list answers full (None: exit 1). Rows use ASCII
    times: the reader decodes with the PC's OEM code page, which on a non-Korean runner does not read cp949."""
    def fake_run(argv, **kw):
        if seen is not None:
            seen.append((argv, kw))
        if "/tn" in argv:
            row = there.get(argv[-1])
            if row is None:
                return subprocess.CompletedProcess(argv, 1, b"", "ERROR".encode("cp949"))
            return subprocess.CompletedProcess(argv, 0, (HEADER + "\n" + row + "\n").encode("cp949"), b"")
        if full is None:
            return subprocess.CompletedProcess(argv, 1, b"", b"x")
        return subprocess.CompletedProcess(argv, 0, full.encode("cp949"), b"")
    return fake_run


def test_the_task_names_are_the_studies_registered_tasks():
    assert ops.TASK_NAMES == {
        "LT-FWD-01": ("MoneyLab LT-FWD-01 snapshot", "MoneyLab LT-FWD-01 daily", "MoneyLab LT-FWD-01 hash backup"),
        "LT-FWD-02": ("MoneyLab LT-FWD-02 snapshot", "MoneyLab LT-FWD-02 daily", "MoneyLab LT-FWD-02 daily retry",
                      "MoneyLab LT-FWD-02 weekly", "MoneyLab LT-FWD-02 hash backup")}


def test_schtasks_is_a_fixed_query_per_task_name_and_an_unanswered_name_is_not_checked(monkeypatch):
    if os.name != "nt":
        assert ops.run_schtasks() is None  # not Windows: not read
        return
    seen: list = []
    there = {"\\MoneyLab LT-FWD-01 daily": _row("MoneyLab LT-FWD-01 daily", "2027-01-01 10:10:01", "0",
                                                "2027-01-02 10:10:00"),
             "\\MoneyLab LT-FWD-02 weekly": _row("MoneyLab LT-FWD-02 weekly", "1999-11-30 00:00:00", "267011",
                                                 "2027-01-04 12:35:00")}
    monkeypatch.setattr(ops.subprocess, "run", _fake_schtasks(there, seen=seen))
    text = ops.run_schtasks()
    names = [n for ns in ops.TASK_NAMES.values() for n in ns]
    assert [a[1:] for a, _kw in seen] == [["/query", "/v", "/fo", "csv", "/tn", "\\" + n] for n in names]
    for argv, kw in seen:
        assert argv[0].lower().endswith("schtasks.exe") and "shell" not in kw
        assert 0 < kw["timeout"] <= ops.SCHTASKS_TIMEOUT and kw["stdin"] is subprocess.DEVNULL
    lt1 = {t.name: t for t in ops.parse_tasks(text, "LT-FWD-01")}
    assert set(lt1) == set(ops.TASK_NAMES["LT-FWD-01"])  # every registered name is shown
    assert ops.status_of_task(lt1["MoneyLab LT-FWD-01 daily"]) == "ok"
    # a name schtasks did not answer for (not there, or access denied) is not checked, never left out
    for name in ("MoneyLab LT-FWD-01 snapshot", "MoneyLab LT-FWD-01 hash backup"):
        assert ops.status_of_task(lt1[name]) == "warn" and lt1[name].result == dash.UNSHOWN
    lt2 = {t.name: t for t in ops.parse_tasks(text, "LT-FWD-02")}
    assert set(lt2) == set(ops.TASK_NAMES["LT-FWD-02"]) and lt2["MoneyLab LT-FWD-02 weekly"].result == "NOT_RUN_YET"
    assert [ops.status_of_task(lt2[n]) for n in ops.TASK_NAMES["LT-FWD-02"]].count("warn") == 4


def test_when_no_task_name_answers_the_whole_list_is_read_for_the_registered_names_only(monkeypatch):
    if os.name != "nt":
        return
    full = "\n".join([HEADER, _row("MoneyLab LT-FWD-01 obsolete", "2027-01-01 10:10:01", "0", "N/A"),
                      _row("Other task", "2027-01-01 10:10:01", "0", "N/A"), ""])
    monkeypatch.setattr(ops.subprocess, "run", _fake_schtasks({}, full))
    text = ops.run_schtasks()
    assert ops.parse_tasks(text, "LT-FWD-01") == [] and ops.parse_tasks(text, "LT-FWD-02") == []  # no task
    full += _row("MoneyLab LT-FWD-02 daily", "2027-01-01 11:20:01", "0", "N/A") + "\n"
    monkeypatch.setattr(ops.subprocess, "run", _fake_schtasks({}, full))
    assert [t.name for t in ops.parse_tasks(ops.run_schtasks(), "LT-FWD-02")] == ["MoneyLab LT-FWD-02 daily"]
    monkeypatch.setattr(ops.subprocess, "run", _fake_schtasks({}, None))
    assert ops.run_schtasks() is None  # the whole list fails too: not read


@pytest.mark.parametrize("fail", ["timeout", "oserror"])
def test_a_query_that_times_out_or_cannot_start_gives_no_partial_list(monkeypatch, fail):
    if os.name != "nt":
        return
    calls = []

    def fake_run(argv, **kw):
        calls.append(argv)
        if len(calls) == 2:
            if fail == "timeout":
                raise subprocess.TimeoutExpired(argv, kw["timeout"])
            raise OSError("cannot start")
        return subprocess.CompletedProcess(argv, 0, (HEADER + "\n").encode("cp949"), b"")

    monkeypatch.setattr(ops.subprocess, "run", fake_run)
    assert ops.run_schtasks() is None and len(calls) == 2


def test_all_queries_share_one_time_budget(monkeypatch):
    if os.name != "nt":
        return
    clock = [1000.0]
    timeouts = []

    def fake_run(argv, **kw):
        timeouts.append(kw["timeout"])
        clock[0] += 7  # each query takes 7 s
        return subprocess.CompletedProcess(argv, 0, (HEADER + "\n").encode("cp949"), b"")

    monkeypatch.setattr(ops.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(ops.subprocess, "run", fake_run)
    assert ops.run_schtasks() is None  # the budget runs out before the eight names are read
    assert timeouts == [ops.SCHTASKS_TIMEOUT, ops.SCHTASKS_BUDGET - 7, ops.SCHTASKS_BUDGET - 14]


@pytest.mark.parametrize("text,want", [("2027-01-01 오전 10:10:01", (10, 10)), ("2027-01-01 오후 1:10:01", (13, 10)),
                                       ("2027-01-01 오전 12:40:00", (0, 40)), ("2027-01-01 오후 12:35:00", (12, 35)),
                                       ("2027-01-01 PM 8:00:00", (20, 0))])
def test_schtasks_times_are_read_as_local_time(text, want):
    t = ops.local_time(text)
    assert (t.hour, t.minute) == want and t.utcoffset().total_seconds() == 9 * 3600
    assert ops.local_time("never") is None


def _log(tmp_path: Path, *blocks: str) -> Path:
    p = tmp_path / "state/lt_fwd_02/logs/hash_backup.log"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(blocks), encoding="utf-8")
    return p


RUN = "==== 2027-01-01 13:10:01.52\nmodule C:\\tool\\src\\moneylab\\evidence\\lt_fwd_hash_backup.py\nstudy LT-FWD-02\n"


@pytest.mark.parametrize("body,status", [
    (f"selected 6 files, 2 new, 0 intents without a marker yet; plan: push {SHA}\npush exit 0\nconfirmed {SHA}\n",
     "CONFIRMED"),
    (f"already confirmed {SHA}\n", "CONFIRMED"),
    ("selected 4 files, 0 new, 0 intents without a marker yet; plan: none\n", "NO_CHANGE"),
    (f"selected 6 files, 2 new, 0 intents without a marker yet; plan: push {SHA}\n", "NOT_CONFIRMED"),
    (f"selected 6 files, 2 new, 0 intents without a marker yet; plan: push {SHA}\npush exit 128\n", "PUSH_FAILED"),
    ("ls-remote failed\n", "FAILED"),
    ("bad plan\n", "FAILED"),
    ("STOP: the clone is not on branch main\n", "STOP"),
    ("another backup run holds the lock; skipped\n", "SKIPPED"),
    ("something else\n", "UNKNOWN"),
])
def test_the_last_backup_run_gives_a_time_and_a_status(tmp_path, body, status):
    old = "==== 2026-12-31  0:40:01.26\nSTOP: old\n"
    b = ops.last_backup(_log(tmp_path, old, RUN, body))
    assert b.status == status and b.when == datetime(2027, 1, 1, 13, 10, 1, tzinfo=ops.KST)


def test_backup_log_edge_cases(tmp_path):
    assert ops.last_backup(None).status == "NOT_SET"
    assert ops.last_backup(tmp_path / "missing.log").status == "NO_LOG"
    assert ops.last_backup(_log(tmp_path, "nothing yet\n")).status == "NO_RUN"
    b = ops.last_backup(_log(tmp_path, "==== 2027-01-01  0:40:01.49 STOP: run.lock is a folder\n"))
    assert b.status == "STOP" and b.when == datetime(2027, 1, 1, 0, 40, 1, tzinfo=ops.KST)
    b = ops.last_backup(_log(tmp_path, "x" * (3 * ops.LOG_TAIL) + "\n" + RUN + "plan: none\n"))  # only the tail
    assert b.status == "NO_CHANGE"
    assert ops.last_backup(_log(tmp_path, "==== Fri 01/01/2027 13:10\nplan: none\n")).when is None


def _run_file(data: Path, d: str, run_utc: str, name: str = "run_1.json") -> None:
    p = data / "processed/lt_fwd_02/records" / d / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"run_utc": run_utc, "equity": float(SECRET)}), encoding="utf-8")


def test_the_last_run_is_the_newest_run_record(tmp_path):
    data = tmp_path / "data"
    assert ops.last_run(data, dash.LT2, "study") is None
    _run_file(data, "2027-01-02", "2027-01-02T02:20:04.000000Z")
    _run_file(data, "2027-01-03", "2027-01-03T02:20:04.000000Z")
    _run_file(data, "2027-01-03", "2027-01-03T03:00:00Z", "run_2.json")
    _run_file(data, "2027-01-04", "not a time")
    assert ops.last_run(data, dash.LT2, "study") == ("2027-01-03", datetime(2027, 1, 3, 3, tzinfo=UTC))


@pytest.mark.parametrize("today,want", [
    (date(2027, 1, 1), ("interim J0 + 90", date(2027, 4, 2))), (date(2027, 4, 2), ("interim J0 + 90", date(2027, 4, 2))),
    (date(2027, 4, 3), ("interim J0 + 180", date(2027, 7, 1))),
    (date(2027, 10, 1), ("end of period J0 + 365", date(2028, 1, 2))), (date(2028, 1, 3), None)])
def test_the_next_report_date(today, want):
    assert ops.next_report({"start": {"j0": "2027-01-02"}}, today) == want
    assert ops.next_report({"start": None}, today) is None


def _summary(days: list[dash.Day], **kw: Any) -> dict[str, Any]:
    s = {"mode": "study", "start": {"j0": "2027-01-02", "label": "STUDY", "r_day": "2027-01-01", "code_commit": "x"},
         "days": days, "commit_problems": [], "mirror_problems": [], "start_problem": None}
    s.update(kw)
    return s


def test_deviations_come_from_the_existing_checks():
    days = [dash.Day("2027-01-01", why_not=["before J0"]), dash.Day("2027-01-02"),
            dash.Day("2027-01-04", why_not=["hash problems", "mirror: differs"])]
    reqs = [{"date": "2027-01-01", "total": 99, "not_ok": 0, "unanswered": 0, "malformed": 0},
            {"date": "2027-01-04", "total": 41, "not_ok": 1, "unanswered": 2, "malformed": 0},
            {"date": "2027-01-02", "total": 4, "not_ok": 0, "unanswered": 0, "malformed": 0}]
    devs = ops.deviations(_summary(days, commit_problems=["a", "b"]), date(2027, 1, 5), reqs)
    assert devs == [("—", "커밋 표시 문제 2건 (상세 기록 참고)"),
                    ("2027-01-04", "hash problems; mirror: differs; 하루 요청 한도 초과 (41 / 40); "
                                   "정상 아닌 응답 1건; 응답 기록 없는 요청 2건"),
                    ("2027-01-03", "이 날짜 기록 없음")]
    assert ops.deviations(_summary([dash.Day("2027-01-02")]), date(2027, 1, 3)) == []
    assert ops.deviations(_summary([]), date(2027, 1, 2)) == []  # today's run may not have happened yet
    assert ops.deviations(_summary([], start=None), date(2027, 3, 1)) == []  # not started
    assert ops.deviations(_summary([], start=None, start_problem="lost"), date(2027, 3, 1)) == [("—", "lost")]


def _page_checks(body: str) -> str:
    return body.split("점검 항목</h2>", 1)[1].split("<details>", 1)[0]


def test_the_tabs_start_with_the_checks_and_show_no_log_text_or_command(tmp_path):
    data, mirror, mirror2 = make_folders(tmp_path)
    state = tmp_path / "state"
    for sub in ("lt_fwd_01", "lt_fwd_02"):
        p = state / sub / "logs/hash_backup.log"
        p.parent.mkdir(parents=True)
        p.write_text(RUN + f"plan: push {SHA}\npush exit 0\nconfirmed {SHA}\n", encoding="utf-8")
    src = app.Source(data, mirror, dash.DEFAULT_CODE, mirror2, state=state, tasks=lambda: TASKS)
    now = datetime(2027, 1, 1, 7, 0, tzinfo=UTC)
    lt1, lt2 = (app.page(t, src, "KEY", now=now) for t in ("lt1", "lt2"))
    for body, sid in ((lt1, "LT-FWD-01"), (lt2, "LT-FWD-02")):
        assert body.index(f"{sid} 점검 항목") < body.index("<details>")
        sec = _page_checks(body)
        assert "CONFIRMED" in sec and "2027-01-01 13:10 KST" in sec
        for leak in (SHA, "secret-place", "lt_fwd_hash_backup.py", "<script>", SECRET, "equity", "return"):
            assert leak not in sec, leak
    assert "MoneyLab LT-FWD-01 daily" in lt1 and "MoneyLab LT-FWD-02" not in _page_checks(lt1)
    assert "NOT_RUN_YET" in lt2 and "MoneyLab LT-FWD-01" not in _page_checks(lt2)
    assert "trial은 보고 없음" in lt1
    src = app.Source(data, mirror, dash.DEFAULT_CODE, mirror2)  # neither read
    sec = _page_checks(app.page("lt1", src, "KEY", now=now))
    assert "확인 못 함: schtasks가 응답하지 않았습니다" in sec and "NOT_SET" in sec


def test_serving_the_checks_writes_nothing(tmp_path):
    data, mirror, mirror2 = make_folders(tmp_path)
    state = tmp_path / "state"
    p = state / "lt_fwd_01/logs/hash_backup.log"
    p.parent.mkdir(parents=True)
    p.write_text(RUN + "plan: none\n", encoding="utf-8")
    src = app.Source(data, mirror, dash.DEFAULT_CODE, mirror2, state=state, tasks=lambda: TASKS)
    before = _tree(data, mirror, mirror2, state)
    for tab in ("lt1", "lt2"):
        app.page(tab, src, "KEY", now=datetime.now(UTC))
    assert _tree(data, mirror, mirror2, state) == before


def test_the_checks_import_no_recorder_engine_or_evaluation_code():
    import ast
    tree = ast.parse(Path(ops.__file__).read_text(encoding="utf-8"))
    mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | \
        {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert not [m for m in mods if m and (m.startswith("moneylab.providers") or m.startswith("moneylab.backtest"))]


def test_main_has_state_dir_and_no_tasks_options(capsys):
    with pytest.raises(SystemExit):
        app.main(["--help"])
    out = capsys.readouterr().out
    assert "--state-dir" in out and "--no-tasks" in out


# --- review 1 ----------------------------------------------------------------------------------------------------

SEL = f"selected 6 files, 2 new, 0 intents without a marker yet; plan: push {SHA}\n"


@pytest.mark.parametrize("tail,status", [
    (f"push exit 0\nconfirmed {SHA}\n", "CONFIRMED"), ("push exit 1\n", "PUSH_FAILED"), ("", "NOT_CONFIRMED")])
def test_files_left_out_are_not_a_skipped_run(tmp_path, tail, status):
    """Review 1 MAJOR 1: the tool's per-file '; skipped' notes (exit 3) still plan and push the rest."""
    body = SEL + "lt_fwd_01/hashes/2027-01-01/x.json: unexpected entry; skipped\n" + tail
    b = ops.last_backup(_log(tmp_path, RUN, body))
    assert (b.status, b.files_skipped) == (status, True)
    b = ops.last_backup(_log(tmp_path, RUN, SEL, f"push exit 0\nconfirmed {SHA}\n"))
    assert (b.status, b.files_skipped) == ("CONFIRMED", False)


def test_a_run_with_files_left_out_is_flagged_on_the_page(tmp_path):
    data = tmp_path / "data"
    state = tmp_path / "state"
    p = state / "lt_fwd_02/logs/hash_backup.log"
    p.parent.mkdir(parents=True)
    p.write_text(RUN + SEL + "a/b.json: unexpected entry; skipped\npush exit 0\nconfirmed " + SHA + "\n",
                 encoding="utf-8")
    src = app.Source(data, None, dash.DEFAULT_CODE, None, state=state)
    sec = _page_checks(app.page("lt2", src, "KEY", now=datetime(2027, 1, 1, 5, tzinfo=UTC)))
    assert "<td><span class='caution'>⚠ 주의</span> CONFIRMED, 일부 파일 건너뜀(로그 확인)</td>" in sec \
        and "b.json" not in sec


def test_an_english_never_run_time_reads_never():
    """Review 1 MINOR 1: the result code decides, whatever date format the locale shows."""
    text = "\n".join([HEADER, _row("MoneyLab LT-FWD-02 weekly", "11/30/1999 12:00:00 AM", "267011",
                                   "1/4/2027 12:35:00 PM")])
    (t,) = ops.parse_tasks(text, "LT-FWD-02")
    assert (t.last_run, t.result, t.next_run) == ("never", "NOT_RUN_YET", "1/4/2027 12:35:00 PM")


def test_a_risk_confirmation_does_not_count_as_the_last_daily_run(tmp_path):
    """Review 1 MINOR 2."""
    data = tmp_path / "data"
    _run_file(data, "2027-01-03", "2027-01-03T02:20:04.000000Z")
    p = data / "processed/lt_fwd_02/records/2027-01-03/run_2.json"
    p.write_text(json.dumps({"run_utc": "2027-01-03T09:00:00Z", "kind": "risk_confirmation"}), encoding="utf-8")
    assert ops.last_run(data, dash.LT2, "study") == ("2027-01-03", datetime(2027, 1, 3, 2, 20, 4, tzinfo=UTC))


def test_no_missing_record_after_the_recording_period():
    """Review 1 MAJOR 3: record dates are J0 .. J0 + 364."""
    j0 = date(2027, 1, 2)
    days = [dash.Day((j0 + timedelta(days=i)).isoformat()) for i in range(ops.PERIOD_DAYS)]
    assert ops.deviations(_summary(days), j0 + timedelta(days=ops.PERIOD_DAYS + 30)) == []
    assert ops.deviations(_summary(days[:-1]), j0 + timedelta(days=ops.PERIOD_DAYS + 30)) == \
        [((j0 + timedelta(days=ops.PERIOD_DAYS - 1)).isoformat(), "이 날짜 기록 없음")]


def test_old_request_problems_stay_in_the_deviations(tmp_path):
    """Review 1 MAJOR 2: the deviations read every request date; the request table keeps its 14-date window."""
    data = tmp_path / "data"
    st = data / "processed/lt_fwd_02/start.json"
    st.parent.mkdir(parents=True)
    st.write_text(json.dumps({"label": "STUDY", "r_day": "2027-01-01T00:00:00Z", "j0": "2027-01-02T00:00:00Z",
                              "code_commit": "b87234a4f16aea13cc75cdf8f13f461259c599f6"}), encoding="utf-8")
    base = data / "raw/upbit/lt_fwd_02_requests"
    for i in range(20):
        d = date(2027, 1, 2) + timedelta(days=i)
        (base / d.isoformat()).mkdir(parents=True)
        n = 41 if i == 0 else 1
        for k in range(n):
            stamp = f"{d.strftime('%Y%m%d')}T0220{k:02d}000000Z"
            (base / d.isoformat() / f"req_{stamp}_daily.json").write_text("{}", encoding="utf-8")
            (base / d.isoformat() / f"res_{stamp}_daily.json").write_text('{"status_code": 200}', encoding="utf-8")
    src = app.Source(data, None, dash.DEFAULT_CODE, None)
    body = app.page("lt2", src, "KEY", now=datetime(2027, 1, 22, 5, tzinfo=UTC))
    assert "하루 요청 한도 초과 (41 / 40)" in _page_checks(body)
    table = body.split("LT-FWD-02 requests", 1)[1]
    assert "2027-01-02" not in table and "2027-01-21" in table and "2027-01-08" in table



# --- review 2 ----------------------------------------------------------------------------------------------------

def test_a_confirmed_push_is_confirmed_whatever_the_push_exit_code(tmp_path):
    """Review 2 MAJOR: the .cmd runs ls-remote and confirm after any push exit code."""
    b = ops.last_backup(_log(tmp_path, RUN, SEL, f"push exit 1\nconfirmed {SHA}\n"))
    assert b.status == "CONFIRMED"


def test_the_earliest_next_run_of_several_triggers_is_shown():
    """Review 2 MINOR: the first trigger row keeps the result; the next run is the earliest readable one."""
    text = "\n".join([HEADER,
                      _row("MoneyLab LT-FWD-01 hash backup", "2027-01-01 오전 10:40:01", "0", "2027-01-02 오전 10:40:00"),
                      _row("MoneyLab LT-FWD-01 hash backup", "2027-01-01 오전 10:40:01", "1", "2027-01-01 오후 8:00:00"),
                      _row("MoneyLab LT-FWD-01 hash backup", "x", "2", "N/A")])
    (t,) = ops.parse_tasks(text, "LT-FWD-01")
    assert (t.result, t.next_run) == ("OK", "2027-01-01 오후 8:00:00")


# --- DASH-APP PR 5 ----------------------------------------------------------------------------------------------

def test_the_earliest_next_run_of_a_multi_trigger_task_in_english_and_24_hour_forms():
    """PR #117 MINOR: one row per trigger; the earliest next run is kept in every form schtasks writes."""
    for later, earlier in (("1/2/2027 8:00:00 PM", "1/2/2027 10:10:00 AM"),
                           ("12/31/2027 9:00:00 AM", "1/2/2027 12:30:00 PM"),
                           ("2027-01-02 20:00:00", "2027-01-02 10:10:00")):
        text = "\n".join([HEADER, _row("MoneyLab LT-FWD-01 daily", "2027-01-01 오전 10:10:01", "0", later),
                          _row("MoneyLab LT-FWD-01 daily", "2027-01-01 오전 10:10:01", "0", earlier)])
        (t,) = ops.parse_tasks(text, "LT-FWD-01")
        assert t.next_run == earlier, (later, earlier)
    assert ops.local_time("1/4/2027 12:35:00 PM") == datetime(2027, 1, 4, 12, 35, tzinfo=ops.KST)
    assert ops.local_time("1/4/2027 12:35:00 AM") == datetime(2027, 1, 4, 0, 35, tzinfo=ops.KST)
    assert ops.local_time("04/01/2027 12:35:00") is None  # day-first or month-first: not guessed
    assert ops.local_time("31/12/2027 8:00:00 PM") is None  # day-first with AM/PM: no month 31
    for bad in ("1/4/2027 13:00:00 AM", "1/4/2027 0:10:00 PM", "2027-01-04 오후 13:00:00", "2027-01-04 25:00:00"):
        assert ops.local_time(bad) is None, bad



def test_the_earliest_next_run_is_kept_in_either_row_order():
    """PR #121 review NOTE: the earliest next run wins whether its trigger row comes first or last, and a later or
    unreadable row after it does not replace it; the first row's result is kept."""
    forms = (("2027-01-02 오후 8:00:00", "2027-01-02 오전 10:10:00"),
             ("1/2/2027 8:00:00 PM", "1/2/2027 10:10:00 AM"),
             ("12/31/2027 9:00:00 AM", "1/2/2027 12:30:00 PM"),
             ("2027-01-02 20:00:00", "2027-01-02 10:10:00"))
    for later, earlier in forms:
        for order in ((later, earlier), (earlier, later), (earlier, "N/A", later), ("N/A", later, earlier)):
            rows = [_row("MoneyLab LT-FWD-01 daily", "2027-01-01 오전 10:10:01", str(i), nxt)
                    for i, nxt in enumerate(order)]
            (t,) = ops.parse_tasks("\n".join([HEADER, *rows]), "LT-FWD-01")
            assert t.next_run == earlier, order
            assert t.result == "OK", order  # the first row's result (code 0)

def test_a_time_at_the_end_of_the_calendar_is_unreadable_not_an_error():
    """PR #119 round 6 MINOR: a valid UTC time whose KST date does not exist."""
    assert ops.kst(datetime(9999, 12, 31, 15, 0, tzinfo=UTC)) == "읽을 수 없음(달력 범위 밖)"
    assert ops.kst(datetime(9999, 12, 31, 14, 59, tzinfo=UTC)) == "9999-12-31 23:59 KST"
