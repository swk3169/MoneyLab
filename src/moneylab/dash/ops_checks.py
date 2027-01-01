"""DASH-APP PR 2: operations checks shown at the top of each tab of the local page (`moneylab.dash.app`).

Read-only, and no performance value in any form (the same display rules as DASH-01):

- Scheduled tasks: the last run time, last result code and next run time of the study's Windows tasks
  ("MoneyLab LT-FWD-0N ..."), read with `schtasks /query /v /fo csv` (a query; nothing is changed). Only the task
  name, the two times and the result code are shown; the command line and other columns are not.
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


def run_schtasks() -> str | None:
    """`schtasks /query /v /fo csv` (a query only), or None when it cannot run (not Windows, error, timeout)."""
    if os.name != "nt":
        return None
    exe = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "schtasks.exe"
    try:
        res = subprocess.run([str(exe), "/query", "/v", "/fo", "csv"], capture_output=True, timeout=15,
                             check=False, stdin=subprocess.DEVNULL,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        return None
    if res.returncode != 0:
        return None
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
    """A schtasks time such as '2027-01-01 오전 10:10:01' as a KST time (this PC's zone), else None."""
    m = _LOCAL.fullmatch(text)
    if not m:
        return None
    y, mo, d, half, h, mi, s = m.groups()
    hour = int(h) % 12 + (12 if half in ("오후", "PM") else 0)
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


def _j0(summary: dict[str, Any]) -> date | None:
    st = summary.get("start") or {}
    try:
        return date.fromisoformat(st.get("j0", ""))
    except (TypeError, ValueError):
        return None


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


def deviations(summary: dict[str, Any], today: date, reqs: list[dict[str, Any]] | None = None
               ) -> list[tuple[str, str]]:
    """(date, reasons) found by the existing checks from J0 on, newest first; '—' for study-wide problems."""
    j0 = _j0(summary)
    if summary.get("start") is None and not summary.get("start_problem"):
        return []
    out: list[tuple[str, str]] = []
    if summary.get("start_problem"):
        out.append(("—", summary["start_problem"]))
    if summary.get("commit_problems"):
        out.append(("—", f"{len(summary['commit_problems'])} commit marker problem(s) (listed below)"))
    if summary.get("mirror_problems"):
        out.append(("—", f"{len(summary['mirror_problems'])} mirror journal / intent problem(s) (listed below)"))
    days = {d.date: d for d in summary.get("days", [])}
    dated: dict[str, list[str]] = {}
    if j0 is not None:
        d = j0
        end = min(today, j0 + timedelta(days=PERIOD_DAYS))  # record dates are J0 .. J0 + 364
        while d < end:  # a date before today with no record (today's run may not have happened yet)
            if d.isoformat() not in days:
                dated.setdefault(d.isoformat(), []).append("no record for this date")
            d += timedelta(days=1)
    for k, day in days.items():
        if day.why_not and (j0 is None or k >= j0.isoformat()):
            dated.setdefault(k, []).extend(day.why_not)
    for r in reqs or []:
        if j0 is not None and r["date"] < j0.isoformat():
            continue
        bad = []
        if r["total"] > dash.LT2_DAY_BUDGET:
            bad.append(f"requests over the daily budget ({r['total']} of {dash.LT2_DAY_BUDGET})")
        if r["not_ok"]:
            bad.append(f"{r['not_ok']} response(s) not ok")
        if r["unanswered"]:
            bad.append(f"{r['unanswered']} request(s) without a response record")
        if r["malformed"]:
            bad.append(f"{r['malformed']} unexpected request file name(s)")
        if bad:
            dated.setdefault(r["date"], []).extend(bad)
    out += [(k, "; ".join(v)) for k, v in sorted(dated.items(), reverse=True)]
    return out


# --- page section ------------------------------------------------------------------------------------------------

def _age(now: datetime, t: datetime | None) -> str:
    if t is None:
        return dash.UNSHOWN
    s = int((now - t).total_seconds())
    if s < 0:
        return "in the future"
    return f"{s // 3600} h {s % 3600 // 60} min ago"


def checks_html(study_id: str, spec: dash.Spec, summaries: list[dict[str, Any]], data: Path,
                tasks_text: str | None, state_dir: Path | None, now: datetime,
                reqs: list[dict[str, Any]] | None = None) -> list[str]:
    e = dash._e
    today = now.astimezone(UTC).date()
    parts = [f"<h2>{e(study_id)} checks</h2>"]

    tasks = parse_tasks(tasks_text, study_id)
    parts.append("<h3>Scheduled tasks (Windows local time)</h3>")
    if tasks is None:
        parts.append("<p class='muted'>Not read (schtasks did not answer).</p>")
    elif not tasks:
        parts.append(f"<p class='bad'>No task named {e(TASK_PREFIX[study_id])} ...</p>")
    else:
        parts.append("<table><tr><th>task</th><th>last run</th><th>last result</th><th>next run</th></tr>")
        for t in tasks:
            cls = "ok" if t.result_ok else "muted" if t.result == "NOT_RUN_YET" else "bad"
            parts.append(f"<tr><td>{e(t.name)}</td><td>{e(t.last_run)}</td><td class='{cls}'>{e(t.result)}</td>"
                         f"<td>{e(t.next_run)}</td></tr>")
        parts.append("</table>")

    parts.append("<h3>Last record and next report</h3><table><tr><th>mode</th><th>latest record date</th>"
                 "<th>last run (UTC)</th><th>since then</th><th>next report</th></tr>")
    for s in summaries:
        mode = s["mode"]
        if s.get("start") is None:
            parts.append(f"<tr><td>{e(mode)}</td><td colspan='4' class='muted'>not started</td></tr>")
            continue
        lr = last_run(data, spec, mode)
        j0 = _j0(s)
        late = lr is not None and now - lr[1] > RECORD_LATE
        due = j0 is not None and j0 < today and mode == "study"
        if lr is None:
            cells = f"<td>—</td><td>—</td><td class='{'bad' if due else 'muted'}'>no run record</td>"
        else:
            cells = (f"<td>{e(lr[0])}</td><td>{e(lr[1].strftime('%Y-%m-%d %H:%M'))}</td>"
                     f"<td class='{'bad' if late and mode == 'study' else 'ok' if not late else 'muted'}'>"
                     f"{e(_age(now, lr[1]))}</td>")
        if mode == "study":
            nr = next_report(s, today)
            rep = "—" if nr is None else f"{nr[0]} = {nr[1].isoformat()} (in {(nr[1] - today).days} days)"
        else:
            rep = "trial: no reports"
        parts.append(f"<tr><td>{e(mode)}</td>{cells}<td>{e(rep)}</td></tr>")
    parts.append("</table>")

    log = state_dir / STATE_SUBDIR[study_id] / "logs" / "hash_backup.log" if state_dir is not None else None
    b = last_backup(log)
    late = b.when is not None and now - b.when > BACKUP_LATE
    ok = b.status in ("CONFIRMED", "NO_CHANGE") and not late and not b.files_skipped
    outcome = b.status + (", some files skipped (see the log)" if b.files_skipped else "")
    when = b.when.strftime("%Y-%m-%d %H:%M KST") if b.when else "—"
    parts.append("<h3>Hash backup (last run in its log)</h3><table><tr><th>last run</th><th>outcome</th>"
                 f"<th>since then</th></tr><tr><td>{e(when)}</td><td class='{'ok' if ok else 'bad'}'>{e(outcome)}"
                 f"</td><td class='{'bad' if late else 'ok'}'>{e(_age(now, b.when))}</td></tr></table>")

    parts.append("<h3>Deviations (study mode, from J0; the checks above and below)</h3>")
    study = [s for s in summaries if s["mode"] == "study"]
    if not study or study[0].get("start") is None and not study[0].get("start_problem"):
        parts.append("<p class='muted'>The study has not started.</p>")
    else:
        devs = deviations(study[0], today, reqs)
        if not devs:
            parts.append("<p class='ok'>None found.</p>")
        else:
            parts.append("<table><tr><th>date</th><th>what the checks found</th></tr>")
            parts += [f"<tr><td>{e(d)}</td><td class='bad'>{e(r)}</td></tr>" for d, r in devs[:DEVIATIONS_SHOWN]]
            parts.append("</table>")
            if len(devs) > DEVIATIONS_SHOWN:
                parts.append(f"<p class='muted'>{len(devs) - DEVIATIONS_SHOWN} older entries not shown.</p>")
    return parts

