"""LT-FWD-01 recorder commands (registered by cli.build_parser). Upbit public market data only.

    lt-fwd-init      --mode trial|study|fixture --r-day YYYY-MM-DD   start.json (create-new, once per mode)
    lt-fwd-snapshot  [--source live|fixture] [--dry-run]             00:59 UTC best bid / ask
    lt-fwd-collect   [--source live|fixture] [--lookback] [--max-pages N] [--dry-run]
    lt-fwd-record    --mode trial|study|fixture [--dry-run] [--hash-mirror DIR]   records, end state, hashes
    lt-fwd-quality   --mode M --kind readiness|weekly|recheck|final|final_recheck [--monday | --r-day]
    lt-fwd-status    --mode M [--hash-mirror DIR] [--json]           alerts; exit 2 when there is one
    lt-fwd-report    --mode M (--interim 90|180|270 | --final)       reports (offline, create-new)
    lt-fwd-hold      --mode M --candidate A|B --reason TEXT --interpretations FILE   user hold (D18)

--dry-run prints what the step would request or write and does neither. A live step sends only GET requests to
the public endpoints /v1/orderbook and /v1/candles/*; there is no key, order or account call anywhere here.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from moneylab.backtest import lt_fwd as lf
from moneylab.backtest import lt_fwd_eval as ev
from moneylab.core.http import HttpClient
from moneylab.domain.bars import utc_iso
from moneylab.providers.upbit import lt_fwd_recorder as rec
from moneylab.providers.upbit.candles import UpbitCandleClient
from moneylab.providers.upbit.endpoints import REST_BASE_URL

KST = timedelta(hours=9)
HASH_MIRROR_ENV = "MONEYLAB_LT_FWD_HASH_MIRROR"  # R5: a folder on another disk for copies of the hash files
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
    path = rec.create_start(roots, r_day, now=datetime.now(UTC), code_commit=commit, hash_mirror=_mirror(args))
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


def _day(s: str | None) -> datetime | None:
    return None if s is None else datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=UTC)


def _mirror(args: argparse.Namespace) -> Path | None:
    v = args.hash_mirror or os.environ.get(HASH_MIRROR_ENV)
    return Path(v) if v else None


def cmd_collect(args: argparse.Namespace, settings: Any) -> int:
    fixture = args.source == "fixture"
    roots = _roots(args, settings, "fixture" if fixture else "study")
    now = datetime.now(UTC)
    if (args.refill_start is None) != (args.refill_end is None) or (args.refill_start and args.lookback):
        print("refused: --refill-start and --refill-end go together, without --lookback")
        return 1
    refill = None if args.refill_start is None else (_day(args.refill_start), _day(args.refill_end))
    kind = "refill" if refill else "collect"
    plan = [f"{lf.STUDY_ID} {kind} ({'SYNTHETIC fixture' if fixture else 'LIVE public REST'})"]
    for p in rec.collect_plan(now, lookback=args.lookback, refill=refill):  # type: ignore[arg-type]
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
                         utcnow=lambda: datetime.now(UTC), refill=refill,  # type: ignore[arg-type]
                         hash_mirror=_mirror(args)):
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
            f"  writes: {roots.study}/records/<date>/ and hashes/{now.strftime('%Y-%m-%d')}/ (create-new)",
            f"  due weekly quality checks: {roots.study}/quality/<Monday>/ (create-new)",
            f"  hash mirror: {_mirror(args) or 'none (set --hash-mirror or ' + HASH_MIRROR_ENV + ')'}"
            f"{' - REQUIRED in study mode (publication intent before the commit marker, D22)' if args.mode == 'study' else ''}"]
    if args.dry_run:
        _print(plan + ["  dry run: no file"])
        return 0
    _print(plan)
    for p in rec.record(roots, now=now, code_commit=commit, clean=clean, hash_mirror=_mirror(args)):
        print(f"  wrote {p}")
    return 0


def cmd_quality(args: argparse.Namespace, settings: Any) -> int:
    roots = _roots(args, settings, args.mode)
    now = datetime.now(UTC)
    commit, clean = _git_state()
    cal = None if args.kind == "readiness" else rec.load_start(roots)[1]
    path, doc = rec.write_quality(roots, args.kind, now=now, cal=cal, r_day=_day(args.r_day),
                                  monday=_day(args.monday), code_commit=commit, clean=clean,
                                  hash_mirror=_mirror(args))
    print(f"{lf.STUDY_ID} quality {args.kind} {doc['label']} window {doc['window'][0]} .. {doc['window'][1]}: "
          f"{doc['status']} (failed {doc['failed'] or 'none'}, refillable {doc['refillable']})")
    for k in ("Q1", "Q2", "Q3", "Q4", "Q6", "Q7"):
        print(f"  {k}: {doc[k]['status']}")
    print(f"  wrote {path}")
    print("  note: this file is listed by the next lt-fwd-record hash file")
    return 0 if doc["status"] == ev.PASS else 2


def cmd_status(args: argparse.Namespace, settings: Any) -> int:
    roots = _roots(args, settings, args.mode)
    rep_ = rec.status_report(roots, now=datetime.now(UTC), hash_mirror=_mirror(args))
    if args.json:
        print(json.dumps(rep_, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(f"{lf.STUDY_ID} status ({rep_['label']}, mode {rep_['mode']}) at {rep_['now_utc']}, expected record "
              f"date {rep_['expected_record_date']}")
        for c, v in rep_["candidates"].items():
            print(f"  {c}: {v}")
        for q in rep_["weekly_quality"][-3:]:
            print(f"  weekly {q['monday']}: {q['kind']} {q['status']}")
        print(f"  alerts: {len(rep_['alerts'])}")
        for a in rep_["alerts"]:
            print(f"  ALERT {a['kind']}: {json.dumps({k: v for k, v in a.items() if k != 'kind'}, ensure_ascii=False)}")
    return 2 if rep_["alerts"] else 0


def cmd_hold(args: argparse.Namespace, settings: Any) -> int:
    roots = _roots(args, settings, args.mode)
    commit, clean = _git_state()
    path = rec.write_hold(roots, args.candidate, reason=args.reason, interpretations=args.interpretations,
                          now=datetime.now(UTC), code_commit=commit, clean=clean, hash_mirror=_mirror(args))
    print(f"{lf.STUDY_ID} hold for {args.candidate}: {path} (its risk confirmation is not applied while held; the "
          "final report refuses until the user's interpretation procedure)")
    return 0


def cmd_report(args: argparse.Namespace, settings: Any) -> int:
    roots = _roots(args, settings, args.mode)
    now = datetime.now(UTC)
    commit, clean = _git_state()
    if args.final:
        if args.peeked_before_j0 is None or args.user_stopped is None:
            print("refused: the final report needs --peeked-before-j0 yes|no and --user-stopped yes|no (the "
                  "user's declaration)")
            return 1
        ambiguities = json.loads(args.ambiguities.read_text(encoding="utf-8")) if args.ambiguities else []
        declaration = {"peeked_before_j0": args.peeked_before_j0 == "yes",
                       "user_stopped_after_quality_alert": args.user_stopped == "yes", "ambiguities": ambiguities}
        path, doc = rec.write_final_report(roots, now=now, code_commit=commit, clean=clean, declaration=declaration,
                                           hash_mirror=_mirror(args))
        print(f"{lf.STUDY_ID} final report: {path}")
        for c, g in doc["grades"].items():
            print(f"  {c}: {g['grade']}" + (f" ({g['grade_reason']})" if g["grade_reason"] else ""))
        return 0
    path, doc = rec.write_interim_report(roots, args.interim, now=now, code_commit=commit, clean=clean,
                                         hash_mirror=_mirror(args))
    print(f"{lf.STUDY_ID} interim report t={args.interim}: {path} ({doc['label']})")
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
    p.add_argument("--hash-mirror", default=None, help=f"the hash mirror with the evidence journal (default: ${HASH_MIRROR_ENV})")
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
    p.add_argument("--refill-start", default=None, help="YYYY-MM-DD: re-collect [start, end) after a weekly "
                                                         "check found missing candles (stop rule 1, 2)")
    p.add_argument("--refill-end", default=None, help="YYYY-MM-DD (exclusive)")
    p.add_argument("--dry-run", action="store_true")
    roots_args(p)
    p.add_argument("--hash-mirror", default=None, help=f"the hash mirror with the final-check boundary (default: ${HASH_MIRROR_ENV})")
    p.set_defaults(func=cmd_collect)
    p = sub.add_parser("lt-fwd-record", help="LT-FWD-01: daily records, end state and hash file (offline)")
    p.add_argument("--mode", choices=rec.MODES, required=True)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--hash-mirror", default=None, help=f"copies of the hash files (default: ${HASH_MIRROR_ENV})")
    roots_args(p)
    p.set_defaults(func=cmd_record)
    p = sub.add_parser("lt-fwd-quality", help="LT-FWD-01: a quality check record Q1-Q7 (offline, create-new)")
    p.add_argument("--mode", choices=rec.MODES, required=True)
    p.add_argument("--kind", choices=rec.QUALITY_KINDS, required=True)
    p.add_argument("--monday", default=None, help="weekly / recheck: the Monday YYYY-MM-DD")
    p.add_argument("--r-day", default=None, help="readiness: R as YYYY-MM-DD")
    roots_args(p)
    p.add_argument("--hash-mirror", default=None, help=f"the hash mirror with the final-check boundary (default: ${HASH_MIRROR_ENV})")
    p.set_defaults(func=cmd_quality)
    p = sub.add_parser("lt-fwd-status", help="LT-FWD-01: alerts to report now (offline, read-only)")
    p.add_argument("--mode", choices=rec.MODES, required=True)
    p.add_argument("--hash-mirror", default=None, help=f"compare the hash copies (default: ${HASH_MIRROR_ENV})")
    p.add_argument("--json", action="store_true")
    roots_args(p)
    p.set_defaults(func=cmd_status)
    p = sub.add_parser("lt-fwd-hold", help="LT-FWD-01: user hold of a disputed risk confirmation (create-new)")
    p.add_argument("--mode", choices=rec.MODES, required=True)
    p.add_argument("--candidate", choices=lf.CANDIDATES, required=True)
    p.add_argument("--reason", required=True)
    p.add_argument("--interpretations", type=Path, required=True, help="JSON list of the interpretations")
    roots_args(p)
    p.add_argument("--hash-mirror", default=None, help=f"the hash mirror with the evidence journal (default: ${HASH_MIRROR_ENV})")
    p.set_defaults(func=cmd_hold)
    p = sub.add_parser("lt-fwd-report", help="LT-FWD-01: interim or final report (offline, create-new)")
    p.add_argument("--mode", choices=rec.MODES, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--interim", type=int, choices=ev.INTERIM_DAYS)
    g.add_argument("--final", action="store_true")
    p.add_argument("--peeked-before-j0", choices=["yes", "no"], default=None,
                   help="final: was judgment data computed or seen before J0 (NOT_EVALUABLE condition)")
    p.add_argument("--user-stopped", choices=["yes", "no"], default=None,
                   help="final: did the user stop the study after a quality alert (stop rule 2)")
    p.add_argument("--ambiguities", type=Path, default=None,
                   help="final: the interpretation list of 알려진 한계 2 (JSON list); a non-empty list is refused")
    roots_args(p)
    p.add_argument("--hash-mirror", default=None, help=f"the hash mirror with the final-check boundary (default: ${HASH_MIRROR_ENV})")
    p.set_defaults(func=cmd_report)
