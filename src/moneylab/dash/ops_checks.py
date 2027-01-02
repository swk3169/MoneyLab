"""DASH-APP PR 2: operations checks shown at the top of each tab of the local page (`moneylab.dash.app`).

Read-only, and no performance value in any form (the same display rules as DASH-01):

- Scheduled tasks: the last run time, last result code and next run time of the study's Windows tasks
  ("MoneyLab LT-FWD-0N ..."), read with `schtasks /query /v /fo csv /tn <name>` for each name in TASK_NAMES (a
  query; nothing is changed). Listing every task of the PC took 5 to 15 s and could pass the time limit (PR 7), one
  name takes about 0.1 s. A name that does not answer shows as not checked; only when none answers is the whole
  list read (its TASK_NAMES rows only), so a study with no task still shows as such. Only the task name, the two times and the result code are shown; the command line and
  other columns are not.
- Time since the last record: the newest daily run record (its run_utc) of each started mode.
- Hash backup: the time and outcome of the last run in the backup log
  (`<state dir>/lt_fwd_0N/logs/hash_backup.log`, see docs/lt_fwd_hash_backup.md). Only the time and a status code
  are shown, never log text.
- Reports: the next interim report date (J0 + 90 / 180 / 270) and the end of the period (J0 + 365), in days.
- Deviations: what the existing checks find against the study rules, per date, in study mode: a date with no
  record, a run not made by the cited commit, hash or mirror problems, and (LT-FWD-02) request days over the
  budget or with responses that were not ok. Nothing new is judged here; the reasons are the DASH-01 reasons.

The checks import no recorder, engine or evaluation code (constants they share are kept equal by tests).
"""
from __future__ import annotations

import csv
import io
import os
import re
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from moneylab.dash import lt_fwd_dash as dash

INTERIM_DAYS = (90, 180, 270)  # backtest.lt_fwd_eval.INTERIM_DAYS (a test keeps them equal)
PERIOD_DAYS = 365  # backtest.lt_fwd.PERIOD_DAYS (a test keeps them equal)
KST = timezone(timedelta(hours=9), "KST")
TASK_PREFIX = {"LT-FWD-01": "MoneyLab LT-FWD-01", "LT-FWD-02": "MoneyLab LT-FWD-02"}
# the tasks each study registers (docs/lt_fwd_hash_backup.md, docs/lt_fwd_02_study_start_prep.md); run_schtasks
# reads these by name, so a task outside this list is not shown
TASK_NAMES = {"LT-FWD-01": tuple(f"MoneyLab LT-FWD-01 {n}" for n in ("snapshot", "daily", "hash backup")),
              "LT-FWD-02": tuple(f"MoneyLab LT-FWD-02 {n}" for n in ("snapshot", "daily", "daily retry", "weekly",
                                                                    "hash backup"))}
SCHTASKS_TIMEOUT = 15  # seconds for one schtasks query
SCHTASKS_BUDGET = 20  # seconds for all of them (run_schtasks)
STATE_SUBDIR = {"LT-FWD-01": "lt_fwd_01", "LT-FWD-02": "lt_fwd_02"}
RECORD_LATE = timedelta(hours=26)  # one daily run a day
BACKUP_LATE = timedelta(hours=14)  # two backup runs a day (LT-FWD-01 10:40 / 20:00, LT-FWD-02 00:40 / 13:10 KST)
LOG_TAIL = 64 * 1024  # only the end of the backup log is read
DEVIATIONS_SHOWN = 30
ALL_DATES = 100_000  # lt_fwd_dash.lt2_requests(last=...) for every request date
LOCK_SKIP = "another backup run holds the lock; skipped"  # lt_fwd_hash_backup.main (Busy)
TaskReader = Callable[[], str | None]  # run_schtasks, or a stand-in in tests

# schtasks result codes (Windows SCHED_S_* / SCHED_E_*): the common ones get a name, the rest show as numbers
_RESULTS = {0: "OK", 0x41300: "READY", 0x41301: "RUNNING", 0x41302: "DISABLED", 0x41303: "NOT_RUN_YET",
            0x41306: "TERMINATED"}
_NEVER = "1999-11-30"  # schtasks' last run time for a task that has not run
_TIME_TEXT = re.compile(r"[0-9/:.\- ]{6,24}(AM|PM|오전|오후)?[0-9/:.\- ]{0,12}")
_LOCAL = re.compile(r"(\d{4})-(\d{2})-(\d{2}) (오전|오후|AM|PM) (\d{1,2}):(\d{2}):(\d{2})")
# the English (US) form schtasks writes, e.g. "1/4/2027 12:35:00 PM" (month first), and the 24-hour ISO form
_LOCAL_US = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4}) (\d{1,2}):(\d{2}):(\d{2}) (AM|PM)")
_LOCAL_24 = re.compile(r"(\d{4})-(\d{2})-(\d{2}) (\d{1,2}):(\d{2}):(\d{2})")
_LOG_HEAD = re.compile(r"==== (\d{4})-(\d{2})-(\d{2}) +(\d{1,2}):(\d{2}):(\d{2})")
_SHA1 = re.compile(r"[0-9a-f]{40}")


# --- scheduled tasks ---------------------------------------------------------------------------------------------

@dataclass
class Task:
    name: str
    last_run: str  # as Windows shows it (local time), "never", or "?"
    result: str  # a name from _RESULTS, or the number
    result_ok: bool
    next_run: str


_FAILED, _TIMED_OUT = "\0failed", "\0timed out"  # not schtasks output (it never holds a NUL)


def run_schtasks() -> str | None:
    """The studies' tasks as `schtasks /query /v /fo csv` output (queries only): one query per name in TASK_NAMES,
    joined (parse_tasks skips the repeated header). schtasks exits non-zero alike for a task that is not there and
    for one it cannot read, so such a name gets a row whose times and result cannot be read: the page shows it as
    not checked, never leaves it out. When no name answers, the whole list is read, keeping only the TASK_NAMES
    rows (so a study with none of its tasks shows "no task"). None when schtasks cannot run (not Windows, a query
    that cannot start, a timeout, or SCHTASKS_BUDGET seconds used up): no partial list."""
    if os.name != "nt":
        return None
    names = [n for ns in TASK_NAMES.values() for n in ns]
    deadline = time.monotonic() + SCHTASKS_BUDGET
    out, unread = [], []
    for name in names:
        text = _schtasks(deadline, "/query", "/v", "/fo", "csv", "/tn", "\\" + name)
        if text is None or text == _TIMED_OUT:
            return None
        if text == _FAILED:
            unread.append(name)
        else:
            out.append(text)
    if out:
        return "".join(out) + "".join(_unread_row(n) for n in unread)
    text = _schtasks(deadline, "/query", "/v", "/fo", "csv")
    return None if text in (None, _FAILED, _TIMED_OUT) else _only(text, set(names))


def _unread_row(name: str) -> str:
    """A CSV row for a task schtasks did not answer for: name only; its times and result read as unreadable."""
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerow(["", "\\" + name, "?", "", "", "?", "?", "", ""])
    return buf.getvalue()


def _only(text: str, names: set[str]) -> str:
    """The whole list with only the header rows and the rows of the given task names."""
    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        return text
    header = rows[0]
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerows(
        r for r in rows if r[:7] == header[:7] or (len(r) > 1 and r[1].lstrip("\\") in names))
    return buf.getvalue()


def _schtasks(deadline: float, *args: str) -> str | None:
    """One schtasks query within the shared deadline: its output, _FAILED (a non-zero exit), _TIMED_OUT, or None
    when it cannot start."""
    left = min(SCHTASKS_TIMEOUT, deadline - time.monotonic())
    if left <= 0:
        return _TIMED_OUT
    exe = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "schtasks.exe"
    try:
        res = subprocess.run([str(exe), *args], capture_output=True, timeout=left,
                             check=False, stdin=subprocess.DEVNULL,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        return _TIMED_OUT
    except (OSError, subprocess.SubprocessError):
        return None
    if res.returncode != 0:
        return _FAILED
    return res.stdout.decode("oem", errors="replace")  # the console code page schtasks writes in


def _time_text(v: str) -> str:
    v = v.strip()
    if v.startswith(_NEVER):
        return "never"
    return v if _TIME_TEXT.fullmatch(v) else dash.UNSHOWN


def parse_tasks(text: str | None, study_id: str) -> list[Task] | None:
    """The study's tasks from `schtasks /query /v /fo csv` output, by column position (the header is localized):
    1 task name, 2 next run time, 5 last run time, 6 last result. None when the output cannot be read."""
    if text is None:
        return None
    prefix = TASK_PREFIX[study_id]
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or len(rows[0]) < 7:
        return None
    header, out = rows[0], dict[str, Task]()
    for row in rows[1:]:
        if len(row) < 7 or row[:7] == header[:7]:
            continue  # short rows and repeated headers
        name = row[1].lstrip("\\")
        if not (name == prefix or name.startswith(prefix + " ")) or len(name) > 80:
            continue
        if name in out:  # one row per trigger: keep the first row's result, and the earliest readable next run
            nxt, cur = local_time(_time_text(row[2])), local_time(out[name].next_run)
            if nxt is not None and (cur is None or nxt < cur):
                out[name].next_run = _time_text(row[2])
            continue
        try:
            code = int(row[6].strip())
        except ValueError:
            code = None
        result = dash.UNSHOWN if code is None else _RESULTS.get(code, f"{code} (0x{code & 0xFFFFFFFF:X})")
        last = "never" if code == 0x41303 else _time_text(row[5])  # not run yet, whatever date the locale shows
        out[name] = Task(name, last, result, code == 0, _time_text(row[2]))
    return sorted(out.values(), key=lambda t: t.name)


def local_time(text: str) -> datetime | None:
    """A schtasks time as this PC shows it ('2027-01-01 오전 10:10:01', '1/4/2027 12:35:00 PM' or
    '2027-01-01 10:10:01') as a time in KST (only for ordering the times of one PC), else None. Other forms (for
    example day-first dates) are not guessed."""
    if m := _LOCAL.fullmatch(text):
        y, mo, d, half, h, mi, s = m.groups()
        hour = int(h) % 12 + (12 if half in ("오후", "PM") else 0)
    elif m := _LOCAL_US.fullmatch(text):
        mo, d, y, h, mi, s, half = m.groups()
        hour = int(h) % 12 + (12 if half == "PM" else 0)
    elif m := _LOCAL_24.fullmatch(text):
        y, mo, d, h, mi, s = m.groups()
        hour = int(h)
    else:
        return None
    if m.re is not _LOCAL_24 and not 1 <= int(h) <= 12:  # a 12-hour clock has hours 1..12
        return None
    try:
        return datetime(int(y), int(mo), int(d), hour, int(mi), int(s), tzinfo=KST)
    except ValueError:
        return None


# --- hash backup log ---------------------------------------------------------------------------------------------

@dataclass
class Backup:
    when: datetime | None  # the last run's start (the log writes local time, KST)
    status: str  # CONFIRMED / NO_CHANGE / NOT_CONFIRMED / PUSH_FAILED / FAILED / STOP / SKIPPED / UNKNOWN / ...
    files_skipped: bool = False  # the run left some files out (the tool's "; skipped" notes)


def _read_tail(path: Path) -> str | None:
    try:
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            f.seek(max(0, size - LOG_TAIL))
            raw = f.read(LOG_TAIL)
    except OSError:
        return None
    return raw.decode("utf-8", errors="replace")


def last_backup(log: Path | None) -> Backup:
    """The last run in a hash backup log: its start time and outcome (docs/lt_fwd_hash_backup.md section 3: each run
    starts with a '==== <date> <time>' line; the tool prints 'plan: none', 'plan: push <sha>', 'confirmed <sha>',
    'STOP: ...' or a skipped note, and the .cmd adds 'push exit N', 'ls-remote failed' or 'bad plan')."""
    if log is None:
        return Backup(None, "NOT_SET")
    text = _read_tail(log)
    if text is None:
        return Backup(None, "NO_LOG")
    lines = text.splitlines()
    starts = [i for i, ln in enumerate(lines) if ln.startswith("==== ")]
    if not starts:
        return Backup(None, "NO_RUN")
    block = lines[starts[-1]:]
    when = None
    if m := _LOG_HEAD.match(block[0]):
        y, mo, d, h, mi, s = (int(x) for x in m.groups())
        try:
            when = datetime(y, mo, d, h, mi, s, tzinfo=KST)
        except ValueError:
            when = None
    body = [ln.strip() for ln in block]
    if "STOP:" in body[0] or any(ln.startswith("STOP:") for ln in body):
        status = "STOP"
    elif body[0].endswith("another backup run is active; skipped") or LOCK_SKIP in body:
        status = "SKIPPED"  # the whole run (the .cmd's or the tool's lock); file-level "; skipped" notes are not
    elif any(_is_confirm(ln) for ln in body):
        status = "CONFIRMED"  # the remote was checked; the .cmd confirms whatever git's push exit code was
    elif any(ln in ("ls-remote failed", "bad plan") for ln in body):
        status = "FAILED"
    elif any(ln.startswith("push exit ") and ln != "push exit 0" for ln in body):
        status = "PUSH_FAILED"
    elif any(ln.endswith("plan: none") for ln in body):
        status = "NO_CHANGE"
    elif any(re.search(r"plan: push [0-9a-f]{40}$", ln) for ln in body):
        status = "NOT_CONFIRMED"
    else:
        status = "UNKNOWN"
    # the tool notes files it left out ("<path>: ...; skipped") and still plans and pushes the rest
    files_skipped = status not in ("STOP", "SKIPPED") and any(ln.endswith("skipped") and ln != LOCK_SKIP
                                                               for ln in body[1:])
    return Backup(when, status, files_skipped)


def _is_confirm(line: str) -> bool:
    for head in ("confirmed ", "already confirmed "):
        if line.startswith(head) and _SHA1.fullmatch(line[len(head):]):
            return True
    return False


# --- records, reports, deviations ----------------------------------------------------------------------------------

def last_run(data: Path, spec: dash.Spec, mode: str) -> tuple[str, datetime] | None:
    """The newest daily run record of a mode (its record date and run_utc), from the latest record dates down.
    Risk confirmation runs do not count (the DASH-01 kind rule: no kind = daily)."""
    records = data / "processed" / spec.study_dirs[mode] / "records"
    for d in reversed([p for p in dash._dirs(records) if dash._is_date(p.name)]):
        docs = [dash._doc(f) or {} for f in dash._files(d, "run_*.json")]
        times = [t for doc in docs if doc.get("kind", "daily") == "daily" and (t := dash._parse_utc(doc.get("run_utc")))]
        if times:
            return d.name, max(times)
    return None


J0_LAST = date.max - timedelta(days=2 * PERIOD_DAYS)  # a later J0 has no representable period: unreadable


def _j0(summary: dict[str, Any]) -> date | None:
    st = summary.get("start") or {}
    try:
        d = date.fromisoformat(st.get("j0", ""))
    except (TypeError, ValueError):
        return None
    return d if d <= J0_LAST else None


def _j0_as_written_ok(data: Path, spec: dash.Spec, j0: date | None) -> bool:
    """The study start record's j0 as written is a valid UTC timestamp at 00:00 of the date DASH-01 read."""
    doc = dash._doc(data / "processed" / spec.study_dirs["study"] / "start.json")
    t = dash._parse_utc(doc.get("j0")) if isinstance(doc, dict) else None
    return t is not None and j0 is not None and t.date() == j0 \
        and (t.hour, t.minute, t.second, t.microsecond) == (0, 0, 0, 0)


def local_zone_label(now: datetime | None = None) -> str:
    """The scheduled-task times are this PC's local time; say so when it is not KST."""
    off = (now or datetime.now(UTC)).astimezone().utcoffset()
    if off == timedelta(hours=9):
        return "이 PC의 시간, KST"
    hours = (off or timedelta()).total_seconds() / 3600
    return f"이 PC의 시간 UTC{hours:+g}, KST 아님"


def next_report(summary: dict[str, Any], today: date) -> tuple[str, date] | None:
    """The next interim report (J0 + 90 / 180 / 270) or the end of the period (J0 + 365) on or after today."""
    j0 = _j0(summary)
    if j0 is None:
        return None
    for t in INTERIM_DAYS:
        if j0 + timedelta(days=t) >= today:
            return f"interim J0 + {t}", j0 + timedelta(days=t)
    end = j0 + timedelta(days=PERIOD_DAYS)
    return (f"end of period J0 + {PERIOD_DAYS}", end) if end >= today else None


def deviations(summary: dict[str, Any], today: date, reqs: list[dict[str, Any]] | None = None,
               j0_known: bool = True) -> list[tuple[str, str]]:
    """(date, reasons) found by the existing checks from J0 on, newest first; '—' for study-wide problems.
    j0_known False (the start record's J0 does not read as written): only what was observed (the day checks, the
    requests), no missing date inferred from J0."""
    j0 = _j0(summary) if j0_known else None
    if summary.get("start") is None and not summary.get("start_problem"):
        return []
    out: list[tuple[str, str]] = []
    if summary.get("start_problem"):
        out.append(("—", summary["start_problem"]))
    if summary.get("commit_problems"):
        out.append(("—", f"커밋 표시 문제 {len(summary['commit_problems'])}건 (상세 기록 참고)"))
    if summary.get("mirror_problems"):
        out.append(("—", f"미러 기록·공개 의도 문제 {len(summary['mirror_problems'])}건 (상세 기록 참고)"))
    days = {d.date: d for d in summary.get("days", [])}
    dated: dict[str, list[str]] = {}
    if j0 is not None:
        d = j0
        end = min(today, j0 + timedelta(days=PERIOD_DAYS))  # record dates are J0 .. J0 + 364
        while d < end:  # a date before today with no record (today's run may not have happened yet)
            if d.isoformat() not in days:
                dated.setdefault(d.isoformat(), []).append("이 날짜 기록 없음")
            d += timedelta(days=1)
    for k, day in days.items():
        if day.why_not and (j0 is None or k >= j0.isoformat()):
            dated.setdefault(k, []).extend(day.why_not)
    for k, bad in request_problems(reqs, j0.isoformat() if j0 is not None else None):
        dated.setdefault(k, []).extend(bad)
    out += [(k, "; ".join(v)) for k, v in sorted(dated.items(), reverse=True)]
    return out


def request_problems(reqs: list[dict[str, Any]] | None, since: str | None = None) -> list[tuple[str, list[str]]]:
    """The LT-FWD-02 request checks of the DASH-01 request table (the budget is shared by trial and study), per
    request date on or after since."""
    out = []
    for r in reqs or []:
        if since is not None and r["date"] < since:
            continue
        bad = []
        if r["total"] > dash.LT2_DAY_BUDGET:
            bad.append(f"하루 요청 한도 초과 ({r['total']} / {dash.LT2_DAY_BUDGET})")
        if r["not_ok"]:
            bad.append(f"정상 아닌 응답 {r['not_ok']}건")
        if r["unanswered"]:
            bad.append(f"응답 기록 없는 요청 {r['unanswered']}건")
        if r["malformed"]:
            bad.append(f"예상 밖 요청 파일 이름 {r['malformed']}건")
        if bad:
            out.append((r["date"], bad))
    return out


# --- page section ------------------------------------------------------------------------------------------------

def _age(now: datetime, t: datetime | None) -> str:
    if t is None:
        return dash.UNSHOWN
    s = int((now - t).total_seconds())
    if s < 0:
        return "미래 시각"
    return f"{s // 3600}시간 {s % 3600 // 60}분 전"


def kst(t: datetime | None) -> str:
    """A time as shown on the page: KST."""
    if t is None:
        return "—"
    try:
        return t.astimezone(KST).strftime("%Y-%m-%d %H:%M KST")
    except OverflowError:  # a valid UTC time at the end of the calendar has no KST date
        return "읽을 수 없음(달력 범위 밖)"


# --- the checks of one study, computed once for the page section and the overview ---------------------------------

@dataclass
class RecordRow:
    mode: str
    started: bool
    last: tuple[str, datetime] | None
    late: bool  # more than RECORD_LATE since the last daily run
    due: bool  # study mode with J0 passed: a missing or late record is a problem
    report: tuple[str, date] | None  # study mode: the next report


@dataclass
class Checks:
    study_id: str
    today: date
    tasks: list[Task] | None
    records: list[RecordRow]
    backup: Backup
    backup_late: bool
    study_started: bool
    devs: list[tuple[str, str]]
    start_unreadable: bool = False  # the study has begun (evidence or a start record) but its J0 cannot be read


def collect_checks(study_id: str, spec: dash.Spec, summaries: list[dict[str, Any]], data: Path,
                   tasks_text: str | None, state_dir: Path | None, now: datetime,
                   reqs: list[dict[str, Any]] | None = None) -> Checks:
    today = now.astimezone(UTC).date()
    study = [s for s in summaries if s["mode"] == "study"]
    started = bool(study) and (study[0].get("start") is not None or bool(study[0].get("start_problem")))
    # J0 unknown: the start record is lost or unreadable, or it reads but its J0 is not a whole UTC timestamp
    # (DASH-01 keeps only the date part of the timestamp, so read the J0 as written)
    j0_unknown = started and (_j0(study[0]) is None or not _j0_as_written_ok(data, spec, _j0(study[0])))
    rows = []
    for s in summaries:
        mode = s["mode"]
        if s.get("start") is None:
            rows.append(RecordRow(mode, False, None, False, False, None))
            continue
        lr = last_run(data, spec, mode)
        j0 = _j0(s)
        known = not (mode == "study" and j0_unknown)  # no obligation or report date from an unknown J0
        rows.append(RecordRow(mode, True, lr, lr is not None and now - lr[1] > RECORD_LATE,
                              mode == "study" and known and j0 is not None and j0 < today,
                              next_report(s, today) if mode == "study" and known else None))
    log = state_dir / STATE_SUBDIR[study_id] / "logs" / "hash_backup.log" if state_dir is not None else None
    b = last_backup(log)
    if started:
        devs = deviations(study[0], today, reqs, j0_known=not j0_unknown)
        if j0_unknown and not study[0].get("start_problem"):
            devs.insert(0, ("—", "시작 기록의 J0를 읽을 수 없음 (J0 모름: 날짜별 점검 못 함)"))
    else:  # before the study: the trial's integrity problems and the request checks (no readiness criteria)
        devs = [(f"trial {d}", r) for s in summaries if s["mode"] == "trial" for d, r in trial_problems(s)]
        devs += [(f"요청 {d}", "; ".join(bad)) for d, bad in sorted(request_problems(reqs), reverse=True)]
    return Checks(study_id, today, parse_tasks(tasks_text, study_id), rows, b,
                  b.when is not None and now - b.when > BACKUP_LATE, started, devs, j0_unknown)


TRIAL_PROBLEMS = ("hash problems", "no hash file", "mirror: differs", "mirror: only in mirror")


def trial_problems(summary: dict[str, Any]) -> list[tuple[str, str]]:
    """The trial's integrity problems the DASH-01 checks found (start record, commit markers, hashes, mirror); not
    its readiness reasons."""
    out: list[tuple[str, str]] = []
    if summary.get("start_problem"):
        out.append(("—", summary["start_problem"]))
    if summary.get("commit_problems"):
        out.append(("—", f"커밋 표시 문제 {len(summary['commit_problems'])}건 (상세 기록 참고)"))
    if summary.get("mirror_problems"):
        out.append(("—", f"미러 기록·공개 의도 문제 {len(summary['mirror_problems'])}건 (상세 기록 참고)"))
    for day in sorted(summary.get("days", []), key=lambda d: d.date, reverse=True):
        bad = [w for w in day.why_not if w in TRIAL_PROBLEMS]
        if bad:
            out.append((day.date, "; ".join(bad)))
    return out


def backup_ok(c: Checks) -> bool:
    return c.backup.status in ("CONFIRMED", "NO_CHANGE") and not c.backup_late and not c.backup.files_skipped


MODE_KO = {"trial": "trial(시험)", "study": "study(본 연구)"}


def checks_html(c: Checks, now: datetime) -> list[str]:
    """The checks section: scheduled tasks, last record and next report, hash backup, deviations (Korean, KST).
    Status cells carry a symbol and a word, not only a color."""
    e = dash._e
    parts = [f"<h2>{e(c.study_id)} 점검 항목</h2>"]

    parts.append(f"<h3>예약 작업 ({e(local_zone_label(now))})</h3>")
    if c.tasks is None:
        parts.append("<p class='warn'>? 확인 못 함: schtasks가 응답하지 않았습니다.</p>")
    elif not c.tasks:
        parts.append(f"<p class='bad'>✗ 문제: {e(TASK_PREFIX[c.study_id])} 이름의 작업이 없습니다.</p>")
    else:
        parts.append("<table><tr><th>작업</th><th>마지막 실행</th><th>마지막 결과</th><th>다음 실행</th></tr>")
        for t in c.tasks:
            st = status_of_task(t)
            parts.append(f"<tr><td>{e(t.name)}</td><td>{e(_ko_time(t.last_run))}</td>{cell(st, t.result)}"
                         f"<td>{e(_ko_time(t.next_run))}</td></tr>")
        parts.append("</table>")

    parts.append("<h3>마지막 기록과 다음 보고</h3><table><tr><th>모드</th><th>마지막 기록일(UTC 날짜)</th>"
                 "<th>마지막 실행</th><th>경과</th><th>다음 보고</th></tr>")
    for r in c.records:
        if r.mode == "study" and c.start_unreadable:
            parts.append(f"<tr><td>{e(MODE_KO[r.mode])}</td><td colspan='4'>"
                         f"{badge('bad', '시작 기록 또는 J0를 읽을 수 없음(study 기록은 있음)')}</td></tr>")
            continue
        if not r.started:
            parts.append(f"<tr><td>{e(MODE_KO[r.mode])}</td><td colspan='4' class='muted'>시작 전</td></tr>")
            continue
        if r.last is None:
            st = "bad" if r.due else "info"
            cells = f"<td>—</td><td>—</td>{cell(st, '실행 기록 없음')}"
        else:
            st = ("bad" if r.due else "info") if r.late else "ok"
            cells = f"<td>{e(r.last[0])}</td><td>{e(kst(r.last[1]))}</td>{cell(st, _age(now, r.last[1]))}"
        if r.mode == "study":
            rep = "—" if r.report is None else (f"{_report_ko(r.report[0])} = {r.report[1].isoformat()} "
                                                f"({(r.report[1] - c.today).days}일 남음)")
        else:
            rep = "trial은 보고 없음"
        parts.append(f"<tr><td>{e(MODE_KO[r.mode])}</td>{cells}<td>{e(rep)}</td></tr>")
    parts.append("</table>")

    b = c.backup
    st = status_of_backup(c)
    outcome = b.status + (", 일부 파일 건너뜀(로그 확인)" if b.files_skipped else "")
    parts.append("<h3>해시 백업 (로그의 마지막 실행)</h3><table><tr><th>마지막 실행</th><th>결과</th><th>경과</th></tr>"
                 f"<tr><td>{e(kst(b.when))}</td>{cell(st, outcome)}"
                 f"{cell('bad' if c.backup_late else 'ok' if b.when else 'warn', _age(now, b.when))}</tr></table>")

    if c.study_started:
        parts.append("<h3>이탈 목록 (study 모드, J0부터; 아래 상세 기록의 점검 결과)</h3>")
    else:
        parts.append("<h3>이탈 목록 (study 시작 전: trial의 해시·미러·커밋 표시 문제와 요청 점검)</h3>")
    if not c.devs:
        parts.append(f"<p>{badge('ok', '없음')}</p>")
    else:
        parts.append("<table data-rows='deviations'><tr><th>날짜</th><th>점검 결과</th></tr>")
        parts += [f"<tr><td>{e(d)}</td>{cell('bad', ko_reasons(r))}</tr>" for d, r in c.devs[:DEVIATIONS_SHOWN]]
        parts.append("</table>")
        if len(c.devs) > DEVIATIONS_SHOWN:
            parts.append(f"<p class='muted'>오래된 {len(c.devs) - DEVIATIONS_SHOWN}건은 표시하지 않았습니다.</p>")
    return parts


# --- status words and symbols --------------------------------------------------------------------------------------

# one word and symbol per status; the color (CSS class) only repeats it
STATUS = {"ok": ("✓", "정상"), "warn": ("?", "확인 못 함"), "caution": ("⚠", "주의"), "bad": ("✗", "문제"),
          "info": ("·", "참고")}


def badge(st: str, text: str = "") -> str:
    sym, word = STATUS[st]
    tail = f" {dash._e(text)}" if text else ""
    return f"<span class='{st}'>{sym} {word}</span>{tail}"


def cell(st: str, text: str) -> str:
    return f"<td>{badge(st, text)}</td>"


# the DASH-01 reasons as shown in the Korean parts (the folded detail tables keep the English); unknown ones as
# written
REASON_KO = {
    "no committed daily run": "커밋된 일일 실행 없음",
    "more than one committed daily run": "커밋된 일일 실행이 둘 이상",
    "a committed run not made by the cited commit": "인용 커밋이 아닌 코드로 만든 실행이 있음",
    "hash problems": "해시 불일치",
    "no hash file": "해시 파일 없음",
    "mirror journal or publication intent problems": "미러 기록·공개 의도 문제",
    "no start record": "시작 기록 없음",
    "its commit has problems": "커밋에 문제 있음",
    "published after the record date": "기록일 뒤에 공개됨",
    "not made by the cited commit": "인용 커밋으로 만든 실행이 아님",
    "recovered": "복구된 실행",
    "no valid 00:59 snapshot of the date in its commit": "커밋에 그날 09:59 KST 유효 스냅샷 없음",
    "the start record is missing or unreadable, but study evidence exists":
        "study 기록은 있지만 시작 기록이 없거나 읽을 수 없음",
    "no complete day pull of the date among its inputs": "입력에 그날 일봉 완전 수집 없음",
    "no complete hour pull of the date among its inputs": "입력에 그날 시간봉 완전 수집 없음",
    "G1 not recorded for both candidates": "두 후보 모두의 G1 기록 없음",
    "G1 not recorded": "G1 기록 없음",
}
_MIRROR_KO = {"differs": "다름", "only in mirror": "미러에만 있음", "missing copy": "사본 없음", "no mirror": "미러 없음"}


def ko_reason(r: str) -> str:
    if r in REASON_KO:
        return REASON_KO[r]
    if r.startswith("mirror: "):
        rest = r[len("mirror: "):]
        req = rest.endswith(" (required in study mode)")
        rest = rest.removesuffix(" (required in study mode)")
        return f"미러: {_MIRROR_KO.get(rest, rest)}" + (" (study 모드 필수)" if req else "")
    if r.startswith("cells missing or without decision / fill records: "):
        return "결정·체결 기록이 없는 셀: " + r.split(": ", 1)[1]
    return r


def ko_reasons(text: str) -> str:
    return "; ".join(ko_reason(r) for r in text.split("; "))


def status_of_task(t: Task) -> str:
    if t.result_ok:
        return "warn" if dash.UNSHOWN in (t.last_run, t.next_run) else "ok"
    if t.result in ("NOT_RUN_YET", "RUNNING", "READY"):
        return "caution"
    return "warn" if t.result == dash.UNSHOWN else "bad"


SEVERITY = {"ok": 0, "info": 0, "warn": 1, "caution": 2, "bad": 3}


def worst(*sts: str) -> str:
    return max(sts, key=lambda s: SEVERITY[s])


def status_of_backup(c: Checks) -> str:
    """The worst of the outcome and the age: a known failure stays a problem when the time cannot be read, and a
    late run is a problem whatever the outcome."""
    b = c.backup
    if b.status in ("CONFIRMED", "NO_CHANGE"):
        outcome = "caution" if b.files_skipped else "ok"
    elif b.status in ("NOT_SET", "NO_LOG", "NO_RUN", "UNKNOWN"):
        outcome = "warn"
    else:
        outcome = "bad"
    age = "warn" if b.when is None else "bad" if c.backup_late else "ok"
    return worst(outcome, age)


def _ko_time(text: str) -> str:
    return "실행 안 됨" if text == "never" else text


def _report_ko(label: str) -> str:
    if label.startswith("interim "):
        return "중간 보고 " + label[len("interim "):]
    return "기간 끝 " + label.split(" ", 3)[-1] if label.startswith("end of period") else label
