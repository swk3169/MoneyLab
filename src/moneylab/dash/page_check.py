"""DASH-APP PR 4: a read-only check of the local page on the real folders.

Builds every tab the way the server does (no server, no key, nothing written) and reports, per tab, the build
time and, for the study tabs, the summary status; it fails when a study tab shows a performance word, when a
table or the date strip has more rows than its limit (PR 6: row_limits(), read from the constants the page uses),
or when a tab takes longer than --max-seconds to build.

    python -B -m moneylab.dash.page_check [the server's source options, e.g. --data-dir, --state-dir, --no-tasks]
"""
from __future__ import annotations

import argparse
import re
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from html.parser import HTMLParser

from moneylab.dash import app
from moneylab.dash import lt_fwd_dash as dash
from moneylab.dash import ops_checks as ops
from moneylab.dash import overview, reports_tab

# words that would mean a performance value reached a study tab (the Reports tab is the only place for them)
PERFORMANCE_WORDS = ("equity", "weight", "return", "drawdown", "mdd", "calmar", "price", "수익률", "비중", "자산",
                     "낙폭")


def row_limits() -> dict[str, int]:
    """The most rows each named table (data-rows) may have below its header, and the most cells of the date strip:
    read at call time from the constants the page is built with, so there is one place for each limit."""
    return {
        "problems": overview.PROBLEM_ROWS,
        "deviations": ops.DEVIATIONS_SHOWN,
        "requests": dash.LT2_REQUEST_DAYS,
        "report_cells": reports_tab.MAX_CELL_ROWS,  # its "(더 있음, 표시 안 함)" row (class more) is not counted
        "strip": overview.STRIP_CELLS,
    }


_SUMMARY = re.compile(r"<p class='summary'><b>([^<]+)</b> <span class='(\w+)'>")


def check_tab(tab: str, html: str) -> list[str]:
    """Problems with one built tab: performance words on a study tab."""
    if tab == "reports":
        return []
    body = html.split("</head>", 1)[-1].lower()
    return [f"{tab}: the page shows '{w}'" for w in PERFORMANCE_WORDS if w in body]


@dataclass
class _Marked:
    name: str  # its data-rows value
    tag: str
    rows: int = 0
    depth: int = 1  # open elements of its own tag, itself included


class _Rows(HTMLParser):
    """Rows of every element named with data-rows: its own rows below the header row (a table's first row; not
    the rows of a table inside it, nor the report cell table's "more" row that says rows were left out), or the day cells of the strip."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.found: list[_Marked] = []
        self._open: list[_Marked] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        for m in self._open:
            if tag == m.tag:
                m.depth += 1
            classes = (a.get("class") or "").split()
            more = m.name == "report_cells" and "more" in classes  # only that table has a "more" row
            if (m.tag == "table" and tag == "tr" and m.depth == 1 and not more) or \
                    (m.tag == "div" and tag == "span" and "day" in classes):
                m.rows += 1
        name = a.get("data-rows")
        if name is not None:
            m = _Marked(name, tag)
            self.found.append(m)
            self._open.append(m)

    def handle_endtag(self, tag: str) -> None:
        for m in list(self._open):
            if tag == m.tag:
                m.depth -= 1
                if m.depth == 0:
                    self._open.remove(m)


def table_rows(html: str) -> list[tuple[str, int]]:
    """(name, rows) of every element marked with data-rows, in page order."""
    p = _Rows()
    p.feed(html)
    p.close()
    return [(m.name, m.rows - 1 if m.tag == "table" else m.rows) for m in p.found]


def check_rows(tab: str, html: str) -> list[str]:
    """Problems: a named table or strip with more rows than its limit, or with a name that has no limit."""
    out: list[str] = []
    limits = row_limits()
    for name, rows in table_rows(html):
        limit = limits.get(name)
        if limit is None:
            out.append(f"{tab}: the table '{name}' has no row limit")
        elif rows > limit:
            out.append(f"{tab}: the table '{name}' has {rows} rows (limit {limit})")
    return out


def summary_of(html: str) -> str | None:
    m = _SUMMARY.search(html)
    return f"{m.group(1)} {ops.STATUS[m.group(2)][1]}" if m and m.group(2) in ops.STATUS else None


def run(src: app.Source, max_seconds: float, now: datetime | None = None) -> tuple[list[str], list[str]]:
    """(lines to print, problems)."""
    lines, problems = [], []
    for tab, name in app.TABS:
        t0 = time.perf_counter()
        html = app.page(tab, src, "page-check", now=now or datetime.now(UTC))
        took = time.perf_counter() - t0
        summ = summary_of(html)
        lines.append(f"{name}: {took:.2f} s" + (f", {summ}" if summ else ""))
        problems += check_tab(tab, html) + check_rows(tab, html)
        if took > max_seconds:
            problems.append(f"{tab}: built in {took:.2f} s (more than {max_seconds} s)")
    return lines, problems


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m moneylab.dash.page_check", description=__doc__.splitlines()[0])
    app.add_source_args(p)  # the server's options and defaults, so the check builds what the server serves
    p.add_argument("--max-seconds", type=float, default=10.0)
    args = p.parse_args(argv)
    lines, problems = run(app.source_of(args), args.max_seconds)
    print("\n".join(lines))
    for pr in problems:
        print(f"PROBLEM {pr}")
    print("page check: " + ("ok" if not problems else f"{len(problems)} problem(s)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
