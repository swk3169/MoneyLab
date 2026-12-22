"""LT-FWD-01 recorder commands (registered by cli.build_parser). Upbit public market data only.

    lt-fwd-init      --mode trial|study|fixture --r-day YYYY-MM-DD   start.json (create-new, once per mode)
    lt-fwd-snapshot  [--source live|fixture] [--dry-run]             00:59 UTC best bid / ask
    lt-fwd-collect   [--source live|fixture] [--lookback] [--max-pages N] [--dry-run]
    lt-fwd-record    --mode trial|study|fixture [--dry-run]          records, end state, daily hashes

--dry-run prints what the step would request or write and does neither. A live step sends only GET requests to
the public endpoints /v1/orderbook and /v1/candles/*; there is no key, order or account call anywhere here.
"""

from __future__ import annotations

import argparse
import subprocess
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from moneylab.backtest import lt_fwd as lf
from moneylab.core.http import HttpClient
from moneylab.domain.bars import utc_iso
from moneylab.providers.upbit import lt_fwd_recorder as rec
from moneylab.providers.upbit.candles import UpbitCandleClient
from moneylab.providers.upbit.endpoints import REST_BASE_URL

KST = timedelta(hours=9)
REPO_ROOT = Path(__file__).resolve().parents[2]


def _roots(args: argparse.Namespace, settings: Any, mode: str) -> rec.Roots:
    return rec.Roots(args.raw_root or settings.raw_dir, args.processed_root or settings.processed_dir, mode)


def _git_state(root: Path = REPO_ROOT) -> tuple[str, bool]:
    """(HEAD commit or "unknown", clean). Clean: no tracked change anywhere and no untracked file under src/
    or in pyproject.toml (code the commit would not contain)."""
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, timeout=10)
        tracked = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=root,
                                 capture_output=True, timeout=10)
        untracked = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all", "--", "src",
                                    "pyproject.toml"], cwd=root, capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return "unknown", False
    commit = head.stdout.decode("ascii", "replace").strip() if head.returncode == 0 else "unknown"
    ok = all(p.returncode == 0 for p in (head, tracked, untracked))
    return commit, ok and not tracked.stdout.strip() and not untracked.stdout.strip()


def _both(t: datetime) -> str:
    return f"{utc_iso(t)} (KST {(t + KST).strftime('%Y-%m-%d %H:%M')})"


def _print(lines: list[str]) -> None:
    for line in lines:
        print(line)


def cmd_init(args: argparse.Namespace, settings: Any) -> int:
    roots = _roots(args, settings, args.mode)
    r_day = datetime.strptime(args.r_day, "%Y-%m-%d").replace(tzinfo=UTC)
    commit, clean = _git_state()
    if args.mode != "fixture" and (not clean or commit == "unknown"):
        print(f"refused: {args.mode} start record needs committed code (commit {commit}, clean={clean})")
        return 1
    path = rec.create_start(roots, r_day, now=datetime.now(UTC), code_commit=commit)
    print(f"{lf.STUDY_ID} {args.mode} start record: {path} (R {args.r_day}, first record date "
          f"{utc_iso(lf.Calendar(r_day).j0)})")
    return 0


def cmd_snapshot(args: argparse.Namespace, settings: Any) -> int:
    fixture = args.source == "fixture"
    roots = _roots(args, settings, "fixture" if fixture else "study")
    plan = [f"{lf.STUDY_ID} snapshot ({'SYNTHETIC fixture' if fixture else 'LIVE public REST'})",
            f"  request: GET {REST_BASE_URL}{rec.ORDERBOOK_PATH}?markets={lf.MARKET} (no key, no order, no account)",
            "  attempts: 00:59:02, 00:59:20, 00:59:40 UTC (local clock) until one has a server time in 00:59",
            f"  writes: {roots.orderbook}/<UTC date>/<stamp>.body and .json (create-new)"]
    if args.dry_run:
        _print(plan + ["  dry run: no request, no file"])
        return 0
    _print(plan)
    if fixture:
        clock = [datetime.now(UTC).replace(hour=0, minute=59, second=0, microsecond=0)]

        def utcnow() -> datetime:
            return clock[0]

        def sleep(s: float) -> None:
            clock[0] += timedelta(seconds=s)
        client = HttpClient(REST_BASE_URL, session=rec.FixtureBookSession(utcnow))
        out = rec.snapshot_window(client, roots, utcnow=utcnow, sleep=sleep)
    else:
        client = HttpClient(REST_BASE_URL, timeout=settings.http_timeout, retries=0, user_agent=settings.user_agent)
        out = rec.snapshot_window(client, roots, utcnow=lambda: datetime.now(UTC), sleep=time.sleep)
    for m in out:
        print(f"  {m['received_utc']} status {m['status_code']} valid {m['valid']} "
              f"{m['parsed'] or m['parse_error']}")
    return 0 if out and out[-1]["valid"] else 1


def cmd_collect(args: argparse.Namespace, settings: Any) -> int:
    fixture = args.source == "fixture"
    roots = _roots(args, settings, "fixture" if fixture else "study")
    now = datetime.now(UTC)
    plan = [f"{lf.STUDY_ID} collect ({'SYNTHETIC fixture' if fixture else 'LIVE public REST'})"]
    for p in rec.collect_plan(now, lookback=args.lookback):
        plan.append(f"  {p['interval']}: [{_both(p['start'])}, {_both(p['end'])}) confirmed buckets only, "
                    f"up to {rec.pages_needed(p)} pages")
    plan += [f"  max pages per pull: {args.max_pages} (refused before any request if a pull may need more)",
             "  blocked windows checked before every request (00:00-00:05 UTC, first 3 minutes of an hour)",
             f"  writes: {roots.candles}/<interval>_KRW-BTC_<stamp>/"]
    if args.dry_run:
        _print(plan + ["  dry run: no request, no file"])
        return 0
    _print(plan)
    client: UpbitCandleClient = rec.fixture_candle_client(now) if fixture else rec.guarded_candle_client(
        settings.http_timeout, settings.user_agent)
    for r in rec.collect(client, roots, now=now, lookback=args.lookback, max_pages=args.max_pages,
                         utcnow=lambda: datetime.now(UTC)):
        print(f"  {r['interval']}: {r['candles']} candles in {r['dir']}")
    return 0


def cmd_record(args: argparse.Namespace, settings: Any) -> int:
    roots = _roots(args, settings, args.mode)
    now = datetime.now(UTC)
    commit, clean = _git_state()
    start, cal = rec.load_start(roots)
    cps = rec.cell_checkpoints(roots)  # each cell restarts after its own checkpoint (D13)
    cells = [f"{s}/{e}" for s in lf.STRATEGIES for e in lf.SCENARIOS_DAILY]
    first = cal.j0 if len(cps) < len(cells) else min(
        datetime.fromisoformat(cps[k][1].replace("Z", "+00:00")) for k in cells) + lf.DAY
    plan = [f"{lf.STUDY_ID} record ({start['label']}, mode {args.mode}, R {start['r_day']})",
            f"  record dates: {first.strftime('%Y-%m-%d')} .. {now.strftime('%Y-%m-%d')} (earlier ones RECOVERED)",
            f"  inputs: every verified pull under {roots.candles}", f"  code: {commit} clean={clean}",
            f"  writes: {roots.study}/records/<date>/ and hashes/{now.strftime('%Y-%m-%d')}/ (create-new)"]
    if args.dry_run:
        _print(plan + ["  dry run: no file"])
        return 0
    _print(plan)
    for p in rec.record(roots, now=now, code_commit=commit, clean=clean):
        print(f"  wrote {p}")
    return 0


def register(sub: Any) -> None:
    def roots_args(p: argparse.ArgumentParser) -> None:
        p.add_argument("--raw-root", type=Path, default=None, help="default: data/raw")
        p.add_argument("--processed-root", type=Path, default=None, help="default: data/processed")

    p = sub.add_parser("lt-fwd-init", help="LT-FWD-01: start record (mode and R), create-new")
    p.add_argument("--mode", choices=rec.MODES, required=True)
    p.add_argument("--r-day", required=True,
                   help="R as YYYY-MM-DD; the first record date is R + 1 (trial: the day before the first "
                        "trial day)")
    roots_args(p)
    p.set_defaults(func=cmd_init)
    p = sub.add_parser("lt-fwd-snapshot", help="LT-FWD-01: 00:59 UTC KRW-BTC best bid/ask (public REST)")
    p.add_argument("--source", choices=["live", "fixture"], default="live")
    p.add_argument("--dry-run", action="store_true")
    roots_args(p)
    p.set_defaults(func=cmd_snapshot)
    p = sub.add_parser("lt-fwd-collect", help="LT-FWD-01: confirmed daily and hourly candles (public REST)")
    p.add_argument("--source", choices=["live", "fixture"], default="live")
    p.add_argument("--lookback", action="store_true", help=f"{rec.LOOKBACK_DAYS} days / {rec.LOOKBACK_HOURS} hours")
    p.add_argument("--max-pages", type=int, default=5, help="cap per pull (daily: 2; --lookback: 26 for hours)")
    p.add_argument("--dry-run", action="store_true")
    roots_args(p)
    p.set_defaults(func=cmd_collect)
    p = sub.add_parser("lt-fwd-record", help="LT-FWD-01: daily records, end state and hash file (offline)")
    p.add_argument("--mode", choices=rec.MODES, required=True)
    p.add_argument("--dry-run", action="store_true")
    roots_args(p)
    p.set_defaults(func=cmd_record)
