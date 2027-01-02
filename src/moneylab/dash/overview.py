"""DASH-APP PR 4: the top of each study tab on the local page: a one-line summary, the problem table and the
record-date strip (Korean, KST).

Everything comes from the checks the page already makes (`ops_checks.collect_checks` and the DASH-01 day checks);
nothing new is judged and no performance value is read or shown.

- Summary: 문제 (✗) when any check finds a problem; 주의 (⚠) when none does but something needs a look or could
  not be checked (?); 정상 (✓) otherwise. Status is always a symbol and a word; the color only repeats it.
- Problem table: the findings, worst first (문제, then 주의, then 확인 못 함), at most PROBLEM_ROWS rows, each with
  the measured value (a date, an age, a result code).
- Record-date strip: one cell per UTC record date of the study from J0 through the later of today and J0 + 90:
  ✓ checks ok, ✗ problems, · no record (a past date), blank = not yet; J0 and J0 + 90 are marked.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

from moneylab.dash import lt_fwd_dash as dash
from moneylab.dash import ops_checks as ops

PROBLEM_ROWS = 7
STRIP_MAX = 400  # dates in the strip at most (the period is 365)
STRIP_CELLS = min(STRIP_MAX, ops.PERIOD_DAYS)  # the cells the strip can show (page_check.row_limits)
_RANK = {"bad": 0, "caution": 1, "warn": 2}


@dataclass
class Finding:
    status: str  # bad / caution / warn (ops.STATUS)
    item: str
    value: str


def _read(text: str) -> str:
    return "읽을 수 없음" if text == dash.UNSHOWN else ops._ko_time(text)


def findings(c: ops.Checks, now: datetime) -> list[Finding]:
    """What the checks found, worst first (a stable order within a status)."""
    out: list[Finding] = []
    if c.tasks is None:
        out.append(Finding("warn", "예약 작업", "schtasks 응답 없음"))
    elif not c.tasks:
        out.append(Finding("bad", "예약 작업", f"{ops.TASK_PREFIX[c.study_id]} 작업 없음"))
    else:
        for t in c.tasks:
            st = ops.status_of_task(t)
            if st != "ok":
                last = "한 번도 실행 안 됨" if t.last_run == "never" else f"마지막 실행 {_read(t.last_run)}"
                out.append(Finding(st, f"예약 작업 {t.name}",
                                   f"결과 {t.result}, {last}, 다음 실행 {_read(t.next_run)} "
                                   f"({ops.local_zone_label(now)})"))
    for r in c.records:
        if not r.started or not r.due:
            continue
        if r.last is None:
            out.append(Finding("bad", f"{ops.MODE_KO[r.mode]} 기록", "실행 기록 없음"))
        elif r.late:
            out.append(Finding("bad", f"{ops.MODE_KO[r.mode]} 기록", f"마지막 실행 {ops._age(now, r.last[1])} "
                                                                    f"({ops.kst(r.last[1])})"))
    st = ops.status_of_backup(c)
    if st != "ok":
        b = c.backup
        value = f"{b.status}" + (", 일부 파일 건너뜀" if b.files_skipped else "") + \
            (f", {ops._age(now, b.when)}" if b.when else "")
        out.append(Finding(st, "해시 백업", value))
    for d, reasons in c.devs:
        out.append(Finding("bad", f"이탈 {d}", ops.ko_reasons(reasons)))
    return sorted(out, key=lambda f: _RANK[f.status])


def summary_status(fs: list[Finding]) -> str:
    if any(f.status == "bad" for f in fs):
        return "bad"
    return "caution" if fs else "ok"


def summary_html(c: ops.Checks, fs: list[Finding]) -> list[str]:
    e = dash._e
    st = summary_status(fs)
    counts = {k: sum(1 for f in fs if f.status == k) for k in _RANK}
    detail = ", ".join(f"{ops.STATUS[k][1]} {n}건" for k, n in counts.items() if n) or "발견된 문제 없음"
    if not c.study_started:
        detail += " (study 시작 전: 예약 작업, 해시 백업, trial 해시·미러·커밋 표시, 요청 점검)"
    else:
        detail += (" (예약 작업, 해시 백업, study 점검: 시작 기록·커밋·미러와 J0 이후 날짜; trial 기록은 아래 상세 기록)"
                   if not c.start_unreadable else
                   " (예약 작업, 해시 백업, study 점검: J0를 몰라 날짜 범위 없이 관찰된 문제만; trial 기록은 아래 상세 기록)")
    return [f"<p class='summary'><b>{e(c.study_id)}</b> {ops.badge(st)} — {e(detail)}</p>"]


def problems_html(fs: list[Finding]) -> list[str]:
    e = dash._e
    parts = [f"<h2>문제표 (나쁜 순서, 최대 {PROBLEM_ROWS}줄)</h2>"]
    if not fs:
        return parts + [f"<p>{ops.badge('ok', '표시할 문제가 없습니다.')}</p>"]
    parts.append("<table data-rows='problems'><tr><th>상태</th><th>항목</th><th>측정값</th></tr>")
    parts += [f"<tr><td>{ops.badge(f.status)}</td><td>{e(f.item)}</td><td>{e(f.value)}</td></tr>"
              for f in fs[:PROBLEM_ROWS]]
    parts.append("</table>")
    if len(fs) > PROBLEM_ROWS:
        parts.append(f"<p class='muted'>{len(fs) - PROBLEM_ROWS}건 더 있습니다(아래 점검 항목 참고).</p>")
    return parts


def strip_html(c: ops.Checks, summaries: list[dict[str, Any]], today: date) -> list[str]:
    """The study's record dates from J0 (study mode only). A date is ✗ exactly when the deviation list (the
    problem table) has it, with the same reasons."""
    e = dash._e
    study = [s for s in summaries if s["mode"] == "study"]
    parts = ["<h2>기록일 흐름 (UTC 날짜, study 모드)</h2>"]
    j0 = ops._j0(study[0]) if study else None
    if j0 is None or c.start_unreadable:
        if c.start_unreadable:
            return parts + [f"<p>{ops.badge('bad', '시작 기록을 읽을 수 없어 J0를 모릅니다(study 기록은 있음).')}</p>"]
        return parts + ["<p class='muted'>study가 아직 시작되지 않았습니다.</p>"]
    days = {d.date: d for d in study[0].get("days", [])}
    devs = dict(c.devs) if c.study_started else {}
    last = min(max(today, j0 + timedelta(days=90)), j0 + timedelta(days=STRIP_CELLS - 1))
    cells = []
    d = j0
    while d <= last:
        k = d.isoformat()
        day = days.get(k)
        if k in devs:
            st, title = "bad", ops.ko_reasons(devs[k])
            sym = "·" if day is None and devs[k] == "이 날짜 기록 없음" else "✗"
        elif day is not None:
            st, sym, title = "ok", "✓", "점검 정상"
        elif d < today:
            st, sym, title = "bad", "·", "기록 없음"
        else:
            st, sym, title = "none", "", "아직"
        mark = "J0" if d == j0 else "J0+90" if d == j0 + timedelta(days=90) else ""
        cls = f"day {st}" + (" mark" if mark else "")
        cells.append(f"<span class='{cls}' title='{e(k)}: {e(title)}'>{e((mark + ' ' + sym).strip())}</span>")
        d += timedelta(days=1)
    parts.append("<div class='strip' data-rows='strip'>" + "".join(cells) + "</div>")
    parts.append("<p class='muted'>✓ 점검 정상 · ✗ 문제 · · 기록 없음 · 빈칸 아직 · J0와 J0+90은 표시(칸에 마우스를 올리면 "
                 "날짜와 사유).</p>")
    return parts
