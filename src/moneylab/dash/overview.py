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
_RANK = {"bad": 0, "caution": 1, "warn": 2}


@dataclass
class Finding:
    status: str  # bad / caution / warn (ops.STATUS)
    item: str
    value: str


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
                last = "한 번도 실행 안 됨" if t.last_run == "never" else f"마지막 실행 {t.last_run}"
                out.append(Finding(st, f"예약 작업 {t.name}", f"결과 {t.result}, {last}"))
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
        out.append(Finding("bad", f"이탈 {d}", ko_reasons(reasons)))
    return sorted(out, key=lambda f: _RANK[f.status])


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
    "no valid 00:59 snapshot of the date in its commit": "커밋에 그날 00:59 유효 스냅샷 없음",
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
        detail += " (study 시작 전: 예약 작업, 해시 백업, trial 해시·미러·커밋 표시 점검)"
    return [f"<p class='summary'><b>{e(c.study_id)}</b> {ops.badge(st)} — {e(detail)}</p>"]


def problems_html(fs: list[Finding]) -> list[str]:
    e = dash._e
    parts = ["<h2>문제표 (나쁜 순서, 최대 7줄)</h2>"]
    if not fs:
        return parts + [f"<p>{ops.badge('ok', '표시할 문제가 없습니다.')}</p>"]
    parts.append("<table><tr><th>상태</th><th>항목</th><th>측정값</th></tr>")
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
    if j0 is None:
        if c.start_unreadable:
            return parts + [f"<p>{ops.badge('bad', 'study 기록은 있지만 시작 기록을 읽을 수 없어 J0를 모릅니다.')}</p>"]
        return parts + ["<p class='muted'>study가 아직 시작되지 않았습니다.</p>"]
    days = {d.date: d for d in study[0].get("days", [])}
    devs = dict(c.devs) if c.study_started else {}
    last = min(max(today, j0 + timedelta(days=90)), j0 + timedelta(days=min(STRIP_MAX, ops.PERIOD_DAYS) - 1))
    cells = []
    d = j0
    while d <= last:
        k = d.isoformat()
        day = days.get(k)
        if day is not None:
            st, sym = ("bad", "✗") if k in devs else ("ok", "✓")
            title = ko_reasons(devs[k]) if k in devs else "점검 정상"
        elif d < today:
            st, sym, title = "bad", "·", "기록 없음"
        else:
            st, sym, title = "none", "", "아직"
        mark = "J0" if d == j0 else "J0+90" if d == j0 + timedelta(days=90) else ""
        cls = f"day {st}" + (" mark" if mark else "")
        cells.append(f"<span class='{cls}' title='{e(k)}: {e(title)}'>{e((mark + ' ' + sym).strip())}</span>")
        d += timedelta(days=1)
    parts.append("<div class='strip'>" + "".join(cells) + "</div>")
    parts.append("<p class='muted'>✓ 점검 정상 · ✗ 문제 · · 기록 없음 · 빈칸 아직 · J0와 J0+90은 표시(칸에 마우스를 올리면 "
                 "날짜와 사유).</p>")
    return parts
