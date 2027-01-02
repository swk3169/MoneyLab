"""DASH-APP PR 3: the report tab of the local page (`moneylab.dash.app`).

It shows the study-mode report files the recorders wrote (`processed/<study>/reports/interim_<t>_*.json` and
`final_*.json`) as they are: nothing is computed here. User decisions (plan option 1): performance values stay
hidden until each study's J0 + 90 interim report, so a study shows values only from its own report files, and
a report only from the time its recorder may write it (interim t: J0 + t d 01:05 UTC; final: J0 + 365 d 01:05
UTC; a file dated earlier is listed but not shown). J0 comes only from a start record the recorder would accept
(the study, mode "study", label STUDY, the frozen preregistration, J0 = R + 1 day). Trial-mode reports are listed
by name only.

A report is shown only when it reads as the recorder's report: the study's schema, mode "study", and the kind
and point its file name says. Each shows its file SHA-256, the code commit and input cutoff it names, and:
- a summary table of selected metrics per cell, then every field of every cell as written;
- every other field as written (operational review G1 - G4, grades, P1 - P4, promotion order, ...);
all in bounded nested lists (a budget for each other field, the conclusions first, and separate ones for the
table and the cell fields); the input pull list and the decision list are
counted, not listed. Numbers are shown as the JSON gives them (not rounded).
"""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from moneylab.dash import lt_fwd_dash as dash
from moneylab.dash import ops_checks as ops

CELL_COLUMNS = (("n_returns", "returns"), ("annualized_net_log_return", "annualized net log return"),
                ("total_simple_return", "total simple return"), ("daily_mdd", "daily MDD"), ("calmar", "Calmar"),
                ("mean_weight", "mean weight"), ("max_weight", "max weight"), ("trades", "trades"))
COUNTED = ("inputs", "decisions")  # long lists: their length only
SKIPPED = ("cells", "schema", "study", "mode", "kind", "t", "code_commit", "input_cutoff_utc", "label", "start_label")
# Output budgets per report, in entries (table rows, list items). Separate budgets, so the cells of a real final
# report (up to 126 cells of about 40 entries each) cannot crowd out its conclusions, which come first.
MAX_FIELD = 400  # each field other than the cells, separately (so no field can crowd out another)
MAX_FIELDS = 60  # fields other than the cells per report
# the conclusions first (the recorders write keys sorted, which would put long lists such as
# daily_vs_final_ledger and g3 before grades), then the rest in the report's order
FIRST = ("grades", "promotion_order", "g4", "g2", "risk_confirmation_at_final", "operational_review", "declaration")
MAX_CELL_ROWS = 300  # rows of the summary table
MAX_CELL_ENTRIES = 8000  # every field of every cell
MAX_REPORTS = 10  # report files per study (the recorders write at most four: three interim, one final)
MAX_TRIAL_NAMES = 20
MAX_DEPTH = 5
MAX_TEXT = 160
# the start record the recorders accept (load_start): the study, mode "study" and the frozen preregistration
PREREG_SHA256 = {"LT-FWD-01": "7d444efe1c1cc4e9768e5174f5678d124d884c453de7e4bc915b221fc1a500e4",  # lt_fwd
                 "LT-FWD-02": "ce54e90ad89efdba2fd1c9a27382a67bb14299c89deb4130f33cf0400ea5eedb"}  # lt_fwd_ddc
RECORD_NOT_BEFORE = timedelta(hours=1, minutes=5)  # both recorders: reports run after that day's record run
FINAL_AFTER = timedelta(days=ops.PERIOD_DAYS, hours=1, minutes=5)  # both recorders: J0 + 365 d 01:05 UTC


def _num(v: Any) -> str:
    if isinstance(v, bool) or v is None:
        return "—" if v is None else str(v).lower()
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return repr(v)  # the value as the report's JSON writes it (shortest round-trip form)
    return dash.UNSHOWN


def _text(v: Any) -> str:
    if isinstance(v, (bool, int, float)) or v is None:
        return _num(v)
    s = str(v)
    return s if len(s) <= MAX_TEXT else s[:MAX_TEXT] + "…"


MORE = "<li class='muted'>(더 있음, 표시 안 함)</li>"


def _tree(v: Any, budget: list[int], depth: int = 0) -> str:
    """A bounded nested list of a report field: scalars as they are (escaped), dicts and lists nested. Every list
    item takes one entry of the report's shared budget, so the output stays bounded whatever the shape."""
    e = dash._e
    if isinstance(v, dict) or isinstance(v, list):
        items = list(v.items()) if isinstance(v, dict) else [(f"[{i}]", x) for i, x in enumerate(v)]
        if not items:
            return "{}" if isinstance(v, dict) else "[]"
        if depth >= MAX_DEPTH:
            return f"<span class='muted'>({len(items)} entries)</span>"
        rows = []
        for k, x in items:
            if budget[0] <= 0:
                rows.append(MORE)
                break
            budget[0] -= 1
            rows.append(f"<li><b>{e(_text(k))}</b>: {_tree(x, budget, depth + 1)}</li>")
        return "<ul>" + "".join(rows) + "</ul>"
    return e(_text(v))


def _kind(name: str) -> tuple[str, int | None] | None:
    if not dash._REPORT.fullmatch(name):
        return None
    if name.startswith("final_"):
        return "final", None
    t = int(name[len("interim_"):len("interim_") + 3])
    return ("interim", t) if t in ops.INTERIM_DAYS else None


def _why_not(doc: dict[str, Any] | None, spec: dash.Spec, kind: tuple[str, int | None]) -> str | None:
    if doc is None:
        return "읽을 수 없음"
    if doc.get("schema") != spec.schema or doc.get("study") != spec.study_id:
        return "이 study 기록기의 형식이 아님"
    if doc.get("mode") != "study" or doc.get("start_label") != "STUDY":
        return "study 모드 리포트가 아님(모드와 시작 라벨)"
    if doc.get("kind") != kind[0] or (kind[0] == "interim" and doc.get("t") != kind[1]):
        return "종류나 시점이 파일 이름과 다름"
    return None


def _cells_html(cells: Any) -> list[str]:
    """A summary table of selected metrics per cell, then every field of every cell as written (own budgets)."""
    e = dash._e
    if not isinstance(cells, dict) or not cells:
        return []
    budget = [MAX_CELL_ROWS]
    parts = ["<p class='muted'>셀별 주요 지표 요약(표 아래에 모든 셀의 모든 항목이 있습니다):</p>",
             "<table data-rows='report_cells'><tr><th>cell</th>" + "".join(f"<th>{e(h)}</th>" for _k, h in CELL_COLUMNS) + "</tr>"]
    for name, m in cells.items():
        if budget[0] <= 0:
            parts.append(f"<tr class='more'><td colspan='{len(CELL_COLUMNS) + 1}' class='muted'>(더 있음, 표시 안 함)"
                         "</td></tr>")
            break
        budget[0] -= 1
        if not isinstance(m, dict):
            parts.append(f"<tr><td>{e(_text(name))}</td><td colspan='{len(CELL_COLUMNS)}' class='muted'>"
                         "(지표 항목이 아님)</td></tr>")
            continue
        if "unavailable" in m:
            parts.append(f"<tr><td>{e(_text(name))}</td><td colspan='{len(CELL_COLUMNS)}' class='muted'>"
                         f"없음(unavailable): {e(_text(m['unavailable']))}</td></tr>")
            continue
        parts.append(f"<tr><td>{e(_text(name))}</td>" + "".join(f"<td>{e(_num(m.get(k)))}</td>"
                                                               for k, _h in CELL_COLUMNS) + "</tr>")
    parts.append("</table>")
    parts.append("<details><summary>모든 셀의 모든 항목(리포트 원문 값)</summary>" + _tree(cells, [MAX_CELL_ENTRIES], 1)
                 + "</details>")
    return parts


def _j0(start: dict[str, Any] | None, spec: dash.Spec) -> tuple[datetime | None, str | None]:
    """J0 from a start record the recorder would accept for the study (load_start): the study, mode "study", the
    frozen preregistration, the recorder's schema and label, R at 00:00 UTC and J0 = R + 1 day."""
    if start is None:
        return None, "읽을 수 있는 시작 기록이 없음(J0 모름)"
    if start.get("study") != spec.study_id or start.get("mode") != "study" or start.get("label") != "STUDY" \
            or start.get("schema") != spec.schema or start.get("prereg_sha256") != PREREG_SHA256[spec.study_id]:
        return None, "시작 기록이 이 study의 사전등록 고정본에 대한 study 모드 기록이 아님"
    r, j0 = dash._parse_utc(start.get("r_day")), dash._parse_utc(start.get("j0"))
    if r is not None and r.date() >= ops.J0_LAST:  # no day after it to be J0 in the calendar range
        return None, "시작 기록의 J0가 날짜 범위를 벗어남(기간을 계산할 수 없음)"
    if r is None or j0 is None or r != r.replace(hour=0, minute=0, second=0, microsecond=0) \
            or j0 != r + timedelta(days=1):
        return None, "시작 기록의 R과 J0가 기록기 달력과 다름(J0 = R + 1일, 09:00 KST)"
    if j0.date() > ops.J0_LAST:
        return None, "시작 기록의 J0가 날짜 범위를 벗어남(기간을 계산할 수 없음)"
    return j0, None


def study_reports(data: Path, spec: dash.Spec, now: datetime) -> dict[str, Any]:
    """The study's start (J0) and its report files: each listed, shown when it reads as the recorder's report and
    the time the recorder may write it has come (interim t: J0 + t d 01:05 UTC; final: J0 + 365 d 01:05 UTC);
    the trial's report file names."""
    study = data / "processed" / spec.study_dirs["study"]
    start = dash._doc(study / "start.json")
    j0, start_why = _j0(start, spec)
    out: dict[str, Any] = {"j0": j0.date() if j0 else None, "start_why": start_why if start else None,
                           "reports": [], "trial": []}
    files = sorted(dash._files(study / "reports", "*"), key=lambda f: (_kind(f.name) is None, f.name))
    out["omitted"] = max(0, len(files) - MAX_REPORTS)  # report names first; only these are read
    for p in files[:MAX_REPORTS]:
        kind = _kind(p.name)
        item: dict[str, Any] = {"name": p.name if kind else "(unexpected file name)", "shown": False, "why": None}
        if kind is None:
            item["why"] = "리포트 파일 이름이 아님"
        elif j0 is None:
            item["why"] = start_why
        elif kind[0] == "interim" and now < j0 + timedelta(days=kind[1] or 0) + RECORD_NOT_BEFORE:
            item["why"] = f"J0 + {kind[1]} 전 날짜라 표시하지 않음"
        elif kind[0] == "final" and now < j0 + FINAL_AFTER:
            item["why"] = f"J0 + {ops.PERIOD_DAYS} 전 날짜라 표시하지 않음"
        else:
            doc = dash._doc(p)
            item["why"] = _why_not(doc, spec, kind)
            if item["why"] is None and doc is not None:
                item.update(shown=True, doc=doc, kind=kind, sha256=dash._sha256(p))
        out["reports"].append(item)
    trial = data / "processed" / spec.study_dirs["trial"] / "reports"
    out["trial"] = [p.name if dash._REPORT.fullmatch(p.name) else "(unexpected file name)"
                    for p in dash._files(trial, "*")]
    return out


def reports_html(data: Path, now: datetime) -> list[str]:
    e = dash._e
    parts = ["<h1>판정 리포트</h1><p class='muted'>기록기가 쓴 study 모드 리포트 파일을 그대로 보여 줍니다. 이 화면은 "
             "아무것도 계산하지 않습니다. 성과 값은 각 study 자신의 리포트에서만, 중간 보고는 그 날짜(J0 + t일 10:05 KST) "
             "이후에만 나옵니다. trial 리포트는 파일 이름만 보입니다. 리포트 안의 값과 항목 이름은 원문(영어) "
             "그대로입니다.</p>"]
    for spec in (dash.LT1, dash.LT2):
        r = study_reports(data, spec, now)
        parts.append(f"<h2>{e(spec.study_id)}</h2>")
        if r["start_why"]:
            parts.append(f"<p>{ops.badge('bad', r['start_why'] + ': 리포트를 표시하지 않습니다.')}</p>")
        elif r["j0"] is None:
            parts.append("<p class='muted'>study가 아직 시작되지 않았습니다(읽을 수 있는 시작 기록 없음).</p>")
        else:
            sched = ", ".join(f"J0 + {t} = {(r['j0'] + timedelta(days=t)).isoformat()}" for t in ops.INTERIM_DAYS)
            end = (r["j0"] + timedelta(days=ops.PERIOD_DAYS)).isoformat()
            parts.append(f"<p class='muted'>중간 보고: {e(sched)}; 최종 보고는 J0 + {ops.PERIOD_DAYS} = {e(end)} 이후(날짜는 UTC, 각 날짜 10:05 KST부터 표시).</p>")
        if not r["reports"]:
            parts.append("<p class='muted'>아직 리포트가 없습니다.</p>")
        for item in r["reports"]:
            if not item["shown"]:
                parts.append(f"<h3>{e(item['name'])}</h3><p>{ops.badge('bad', '표시 안 함: ' + str(item['why']))}</p>")
                continue
            doc, (kind, t) = item["doc"], item["kind"]
            title = f"중간 보고 J0 + {t}" if kind == "interim" else "최종 보고"
            parts.append(f"<h3>{e(title)}: {e(item['name'])}</h3>")
            cutoff = dash._parse_utc(doc.get("input_cutoff_utc"))
            parts.append(f"<p class='muted'>SHA-256 {e(item['sha256'] or dash.UNSHOWN)}; 코드 커밋 "
                         f"{e(dash._fmt(doc.get('code_commit'), dash._HEX, 40))}; 입력 마감 "
                         f"{e(ops.kst(cutoff) if cutoff else '읽을 수 없음(원문: ' + _text(doc.get('input_cutoff_utc')) + ')')}; 시작 라벨 "
                         f"{e(_text(doc.get('start_label')))}</p><p><b>{e(_text(doc.get('label', '')))}</b></p>")
            keys = [k for k in FIRST if k in doc] + [k for k in doc if k not in FIRST and k not in SKIPPED]
            rest = []
            for i, k in enumerate(keys):
                v = doc[k]
                if i >= MAX_FIELDS:
                    rest.append(f"<li class='muted'>(항목 {len(keys) - MAX_FIELDS}개 더 있음, 표시 안 함)</li>")
                    break
                if k in COUNTED and isinstance(v, list):
                    rest.append(f"<li><b>{e(k)}</b>: {len(v)}개</li>")
                else:
                    rest.append(f"<li><b>{e(_text(k))}</b>: {_tree(v, [MAX_FIELD], 1)}</li>")
            if rest:  # the conclusions and reviews first, then the cells
                parts.append("<ul>" + "".join(rest) + "</ul>")
            parts += _cells_html(doc.get("cells"))
        if r["omitted"]:
            omitted = r["omitted"]
            parts.append(f"<p>{ops.badge('bad', f'리포트 폴더의 파일 {omitted}개를 더 읽지 않았습니다(기록기는 최대 4개를 씁니다).')}</p>")
        if r["trial"]:
            more = len(r["trial"]) - MAX_TRIAL_NAMES
            parts.append("<p class='muted'>trial 리포트 파일(내용 표시 안 함): "
                         + ", ".join(e(n) for n in r["trial"][:MAX_TRIAL_NAMES])
                         + (f" 외 {more}개" if more > 0 else "") + "</p>")
    return parts
