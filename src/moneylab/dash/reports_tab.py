"""DASH-APP PR 3: the report tab of the local page (`moneylab.dash.app`).

It shows the study-mode report files the recorders wrote (`processed/<study>/reports/interim_<t>_*.json` and
`final_*.json`) as they are: nothing is computed here. User decisions (plan option 1): performance values stay
hidden until each study's J0 + 90 interim report, so a study shows values only from its own report files, and
an interim report's values only once its date J0 + t has come (the recorder writes it after that day's run; a
file dated earlier is listed but not shown). Trial-mode reports are listed by name only.

A report is shown only when it reads as the recorder's report: the study's schema, mode "study", and the kind
and point its file name says. Each shows its file SHA-256, the code commit and input cutoff it names, and:
- the cell metrics table ("cells", the preregistration's metrics per cell as the report gives them);
- every other field as written (operational review G1 - G4, grades, P1 - P4, promotion order, ...), in a bounded
  nested list; the input pull list and the decision list are counted, not listed.
"""
from __future__ import annotations

import math
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from moneylab.dash import lt_fwd_dash as dash
from moneylab.dash import ops_checks as ops

CELL_COLUMNS = (("n_returns", "returns"), ("annualized_net_log_return", "annualized net log return"),
                ("total_simple_return", "total simple return"), ("daily_mdd", "daily MDD"), ("calmar", "Calmar"),
                ("mean_weight", "mean weight"), ("max_weight", "max weight"), ("trades", "trades"))
COUNTED = ("inputs", "decisions")  # long lists: their length only
SKIPPED = ("cells", "schema", "study", "mode", "kind", "t", "code_commit", "input_cutoff_utc", "label", "start_label")
MAX_LEAVES = 400
MAX_DEPTH = 5
MAX_TEXT = 160


def _num(v: Any) -> str:
    if isinstance(v, bool) or v is None:
        return "—" if v is None else str(v).lower()
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return "nan" if math.isnan(v) else f"{v:.6g}"
    return dash.UNSHOWN


def _text(v: Any) -> str:
    if isinstance(v, (bool, int, float)) or v is None:
        return _num(v)
    s = str(v)
    return s if len(s) <= MAX_TEXT else s[:MAX_TEXT] + "…"


def _tree(v: Any, budget: list[int], depth: int = 0) -> str:
    """A bounded nested list of a report field: scalars as they are (escaped), dicts and lists nested."""
    e = dash._e
    if budget[0] <= 0:
        return "<span class='muted'>(more not shown)</span>"
    if isinstance(v, dict) or isinstance(v, list):
        items = list(v.items()) if isinstance(v, dict) else [(f"[{i}]", x) for i, x in enumerate(v)]
        if not items:
            return "{}" if isinstance(v, dict) else "[]"
        if depth >= MAX_DEPTH:
            budget[0] -= 1
            return f"<span class='muted'>({len(items)} entries)</span>"
        rows = []
        for k, x in items:
            if budget[0] <= 0:
                rows.append("<li class='muted'>(more not shown)</li>")
                break
            rows.append(f"<li><b>{e(_text(k))}</b>: {_tree(x, budget, depth + 1)}</li>")
        return "<ul>" + "".join(rows) + "</ul>"
    budget[0] -= 1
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
        return "unreadable"
    if doc.get("schema") != spec.schema or doc.get("study") != spec.study_id:
        return "not this study's recorder schema"
    if doc.get("mode") != "study":
        return "not a study-mode report"
    if doc.get("kind") != kind[0] or (kind[0] == "interim" and doc.get("t") != kind[1]):
        return "its kind or point differs from its file name"
    return None


def _cells_html(cells: Any) -> list[str]:
    e = dash._e
    if not isinstance(cells, dict) or not cells:
        return []
    parts = ["<table><tr><th>cell</th>" + "".join(f"<th>{e(h)}</th>" for _k, h in CELL_COLUMNS) + "</tr>"]
    for name, m in cells.items():
        if not isinstance(m, dict):
            continue
        if "unavailable" in m:
            parts.append(f"<tr><td>{e(_text(name))}</td><td colspan='{len(CELL_COLUMNS)}' class='muted'>"
                         f"unavailable: {e(_text(m['unavailable']))}</td></tr>")
            continue
        parts.append(f"<tr><td>{e(_text(name))}</td>" + "".join(f"<td>{e(_num(m.get(k)))}</td>"
                                                               for k, _h in CELL_COLUMNS) + "</tr>")
    parts.append("</table>")
    return parts


def study_reports(data: Path, spec: dash.Spec, today: date) -> dict[str, Any]:
    """The study's start (J0) and its report files: each listed, shown when it reads as the recorder's report and
    its date has come; the trial's report file names."""
    study = data / "processed" / spec.study_dirs["study"]
    start = dash._doc(study / "start.json")
    j0 = None
    if start is not None:
        try:
            j0 = date.fromisoformat(str(start.get("j0", ""))[:10])
        except ValueError:
            j0 = None
    out: dict[str, Any] = {"j0": j0, "reports": [], "trial": []}
    for p in dash._files(study / "reports", "*"):
        kind = _kind(p.name)
        item: dict[str, Any] = {"name": p.name if kind else "(unexpected file name)", "shown": False, "why": None}
        if kind is None:
            item["why"] = "not a report file name"
        elif j0 is None:
            item["why"] = "no readable start record (J0 unknown)"
        elif kind[0] == "interim" and today < j0 + timedelta(days=kind[1] or 0):
            item["why"] = f"dated before J0 + {kind[1]}: not shown"
        elif kind[0] == "final" and today < j0 + timedelta(days=ops.PERIOD_DAYS):
            item["why"] = f"dated before J0 + {ops.PERIOD_DAYS}: not shown"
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
    today = now.date()
    parts = ["<h1>Reports</h1><p class='muted'>The study-mode report files as the recorders wrote them; nothing is "
             "computed on this page. A study shows performance values only from its own reports, an interim report "
             "only from its date J0 + t on. Trial reports are listed by name only.</p>"]
    for spec in (dash.LT1, dash.LT2):
        r = study_reports(data, spec, today)
        parts.append(f"<h2>{e(spec.study_id)}</h2>")
        if r["j0"] is None:
            parts.append("<p class='muted'>The study has not started (no readable start record).</p>")
        else:
            sched = ", ".join(f"J0 + {t} = {(r['j0'] + timedelta(days=t)).isoformat()}" for t in ops.INTERIM_DAYS)
            end = (r["j0"] + timedelta(days=ops.PERIOD_DAYS)).isoformat()
            parts.append(f"<p class='muted'>Interim reports: {e(sched)}; final after J0 + {ops.PERIOD_DAYS} = "
                         f"{e(end)}.</p>")
        if not r["reports"]:
            parts.append("<p class='muted'>No report yet.</p>")
        for item in r["reports"]:
            if not item["shown"]:
                parts.append(f"<h3>{e(item['name'])}</h3><p class='bad'>Not shown: {e(item['why'])}.</p>")
                continue
            doc, (kind, t) = item["doc"], item["kind"]
            title = f"interim report J0 + {t}" if kind == "interim" else "final report"
            parts.append(f"<h3>{e(title)}: {e(item['name'])}</h3>")
            parts.append(f"<p class='muted'>SHA-256 {e(item['sha256'] or dash.UNSHOWN)}; code commit "
                         f"{e(dash._fmt(doc.get('code_commit'), dash._HEX, 40))}; input cutoff "
                         f"{e(_text(doc.get('input_cutoff_utc')))}; start label {e(_text(doc.get('start_label')))}"
                         f"</p><p><b>{e(_text(doc.get('label', '')))}</b></p>")
            parts += _cells_html(doc.get("cells"))
            budget = [MAX_LEAVES]
            rest = []
            for k, v in doc.items():
                if k in SKIPPED:
                    continue
                if k in COUNTED and isinstance(v, list):
                    rest.append(f"<li><b>{e(k)}</b>: {len(v)} entries</li>")
                else:
                    rest.append(f"<li><b>{e(_text(k))}</b>: {_tree(v, budget, 1)}</li>")
            if rest:
                parts.append("<ul>" + "".join(rest) + "</ul>")
        if r["trial"]:
            parts.append("<p class='muted'>Trial report files (not shown): " + ", ".join(e(n) for n in r["trial"])
                         + "</p>")
    return parts
