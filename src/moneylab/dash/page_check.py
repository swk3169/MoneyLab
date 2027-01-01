"""DASH-APP PR 4: a read-only check of the local page on the real folders.

Builds every tab the way the server does (no server, no key, nothing written) and reports, per tab, the build
time and, for the study tabs, the summary status; it fails when a study tab shows a performance word or takes
longer than --max-seconds to build.

    python -B -m moneylab.dash.page_check [the server's source options, e.g. --data-dir, --state-dir, --no-tasks]
"""
from __future__ import annotations

import argparse
import re
import sys
import time
from collections.abc import Sequence
from datetime import UTC, datetime

from moneylab.dash import app
from moneylab.dash import ops_checks as ops

# words that would mean a performance value reached a study tab (the Reports tab is the only place for them)
PERFORMANCE_WORDS = ("equity", "weight", "return", "drawdown", "mdd", "calmar", "price", "수익률", "비중", "자산",
                     "낙폭")
_SUMMARY = re.compile(r"<p class='summary'><b>([^<]+)</b> <span class='(\w+)'>")


def check_tab(tab: str, html: str) -> list[str]:
    """Problems with one built tab: performance words on a study tab."""
    if tab == "reports":
        return []
    body = html.split("</head>", 1)[-1].lower()
    return [f"{tab}: the page shows '{w}'" for w in PERFORMANCE_WORDS if w in body]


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
        problems += check_tab(tab, html)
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
