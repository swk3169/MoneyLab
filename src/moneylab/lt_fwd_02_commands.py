"""LT-FWD-02 recorder commands (registered by cli.build_parser). Upbit public market data only.

    lt-fwd2-init      --mode trial|study|fixture --r-day YYYY-MM-DD   start.json (create-new, once per mode)
    lt-fwd2-snapshot  [--source live|fixture] [--dry-run]             00:59:10 / :30 / :50 UTC best bid / ask
    lt-fwd2-daily     --mode M [--source live|fixture] [--dry-run]    02:20 (retry 14:20) collect + record
    lt-fwd2-collect   [--source live|fixture] (--readiness R | --refill-start D --refill-end D) [--dry-run]
    lt-fwd2-record    --mode M [--dry-run] [--hash-mirror DIR]        records only (offline)
    lt-fwd2-plan      [--source live|fixture] [--json]                the day's request plan and budget (offline)
    lt-fwd2-quality   --mode M --kind readiness|weekly|recheck|final|final_recheck [--monday | --r-day]
    lt-fwd2-status    --mode M [--hash-mirror DIR] [--json]           alerts; exit 2 when there is one
    lt-fwd2-report    --mode M (--interim 90|180|270 | --final)       reports (offline, create-new)
    lt-fwd2-hold      --mode M --candidate DDC --reason TEXT --interpretations FILE   user hold (D18)
    lt-fwd2-refill-clear --mode M [--deferral NAME [--pull DIR]... --note TEXT [--failed-pull DIR]... [--partial]]   manual (Y7)

--dry-run prints what the step would request or write and does neither. A live step sends only GET requests to
the public endpoints /v1/orderbook and /v1/candles/*, each through the LT-FWD-02 admission device and day budget
(prereg 9.1); there is no key, order or account call anywhere here. Every live run needs the user's approval
(CLAUDE.md); these commands do not schedule anything.
"""

from __future__ import annotations

import argparse
import json
import os
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from moneylab.backtest import lt_fwd as lf
from moneylab.backtest import lt_fwd_ddc as ddc
from moneylab.backtest import lt_fwd_eval as ev
from moneylab.core.http import HttpClient
from moneylab.domain.bars import utc_iso
from moneylab.lt_fwd_commands import _git_state
from moneylab.providers.upbit import lt_fwd_02_recorder as rec
from moneylab.providers.upbit.candles import UpbitCandleClient
from moneylab.providers.upbit.endpoints import REST_BASE_URL

KST = timedelta(hours=9)
HASH_MIRROR_ENV = "MONEYLAB_LT_FWD2_HASH_MIRROR"  # a folder of its own, not LT-FWD-01's mirror (9.2)


def _roots(args: argparse.Namespace, settings: Any, mode: str) -> rec.Roots:
    """The data folders. In trial and study mode every command (collection, start record, quality checks,
    records, holds, reports, status) uses only the configured folders: the request journal, the candle lock, the
    deferrals and the study start record are found by path, so another --raw-root or --processed-root would be a
    second budget, lock or study state for the same IP (Y15, review 9 MAJOR 1, review 10 MAJOR 1). Fixture
    runs and dry runs may point anywhere."""
    if mode in ("trial", "study") and not getattr(args, "dry_run", False) and (args.raw_root or args.processed_root):
        raise rec.RecorderError(f"{mode} mode uses the configured data folders: --raw-root / --processed-root are "
                                "for fixture runs and --dry-run only")
    return rec.Roots(args.raw_root or settings.raw_dir, args.processed_root or settings.processed_dir, mode)


def _both(t: datetime) -> str:
    return f"{utc_iso(t)} (KST {(t + KST).strftime('%Y-%m-%d %H:%M')})"


def _print(lines: list[str]) -> None:
    for line in lines:
        print(line)


def _day(s: str | None) -> datetime | None:
    return None if s is None else datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=UTC)


def _mirror(args: argparse.Namespace) -> Path | None:
    v = getattr(args, "hash_mirror", None) or os.environ.get(HASH_MIRROR_ENV)
    return Path(v) if v else None


def _client_factory(roots: rec.Roots, settings: Any, fixture: bool, now: datetime
                    ) -> Any:
    """kind, deadline -> an admitted candle client (live, or the synthetic session in fixture mode)."""
    def make(kind: str, deadline: datetime | None) -> UpbitCandleClient:
        if fixture:
            return rec.admitted_candle_client(roots, kind, timeout=settings.http_timeout,
                                              user_agent=settings.user_agent, utcnow=lambda: datetime.now(UTC),
                                              deadline=deadline, sleep=lambda s: None,
                                              inner=rec.fixture_candle_session(now))
        return rec.admitted_candle_client(roots, kind, timeout=settings.http_timeout, user_agent=settings.user_agent,
                                          utcnow=lambda: datetime.now(UTC), deadline=deadline)
    return make


def cmd_init(args: argparse.Namespace, settings: Any) -> int:
    roots = _roots(args, settings, args.mode)
    with rec.Lt2Lock(roots):  # the one lock first; the clock and the state after it (Y16)
        return _cmd_init(args, roots)


def _cmd_init(args: argparse.Namespace, roots: rec.Roots) -> int:
    r_day = datetime.strptime(args.r_day, "%Y-%m-%d").replace(tzinfo=UTC)
    commit, clean = _git_state()
    if args.mode != "fixture" and (not clean or commit == "unknown"):
        print(f"refused: {args.mode} start record needs committed code (commit {commit}, clean={clean})")
        return 1
    path = rec.create_start(roots, r_day, now=datetime.now(UTC), code_commit=commit, hash_mirror=_mirror(args))
    print(f"{ddc.STUDY_ID} {args.mode} start record: {path} (R {args.r_day}, first record date "
          f"{utc_iso(lf.Calendar(r_day).j0)})")
    return 0


def cmd_snapshot(args: argparse.Namespace, settings: Any) -> int:
    fixture = args.source == "fixture"
    roots = _roots(args, settings, "fixture" if fixture else "study")
    plan = [f"{ddc.STUDY_ID} snapshot ({'SYNTHETIC fixture' if fixture else 'LIVE public REST'})",
            f"  request: GET {REST_BASE_URL}{rec.ORDERBOOK_PATH}?markets={lf.MARKET} (no key, no order, no account)",
            "  attempts: 00:59:10, 00:59:30, 00:59:50 UTC (local clock), one request per slot, until one has a "
            "server time in 00:59; HTTP 429 or Remaining-Req sec=0 fails the slot",
            f"  budget: each request is recorded under {roots.requests}/<UTC date>/ first ({rec.DAY_BUDGET} a day)",
            f"  writes: {roots.orderbook}/<UTC date>/<stamp>.body and .json (create-new)"]
    if args.dry_run:
        _print(plan + ["  dry run: no request, no file"])
        return 0
    _print(plan)
    with rec.Lt2Lock(roots):  # Y16
        return _snapshot_run(roots, settings, fixture)


def _snapshot_run(roots: rec.Roots, settings: Any, fixture: bool) -> int:
    if fixture:
        clock = [datetime.now(UTC).replace(hour=0, minute=59, second=0, microsecond=0)]

        def utcnow() -> datetime:
            return clock[0]

        def sleep(s: float) -> None:
            clock[0] += timedelta(seconds=s)
        client = HttpClient(REST_BASE_URL, session=rec.FixtureBookSession(utcnow))
        out = rec.snapshot_window(client, roots, utcnow=utcnow, sleep=sleep)
    else:
        client = HttpClient(REST_BASE_URL, timeout=settings.http_timeout, retries=0, user_agent=settings.user_agent,
                            session=rec.NoRedirectSession())  # no retry adapter, no redirect: one request per slot
        out = rec.snapshot_window(client, roots, utcnow=lambda: datetime.now(UTC), sleep=time.sleep)
    for m in out:
        print(f"  {m['received_utc']} status {m['status_code']} valid {m['valid']} "
              f"{m['rate_limited'] or m['parsed'] or m['parse_error']}")
    if not out and rec.has_valid_snapshot(roots, datetime.now(UTC) if not fixture else clock[0]):
        print("  the date already has a valid snapshot: nothing sent")
        return 0
    return 0 if out and out[-1]["valid"] else 1


def _collect_lines(roots: rec.Roots, plans: list[dict[str, Any]], kind: str, max_pages: int) -> list[str]:
    out = []
    for p in plans:
        out.append(f"  {p['interval']}: [{_both(p['start'])}, {_both(p['end'])}) confirmed buckets only, "
                   f"up to {rec.pages_needed(p)} pages")
    out += [f"  budget kind {kind}: {sum(rec.pages_needed(p) for p in plans)} requests at most, checked against "
            f"the {rec.DAY_BUDGET}-request UTC day before any request (else deferred and recorded)",
            f"  max pages per pull: {max_pages} (refused before any request if a pull may need more)",
            f"  admission: one candle run at a time, window {rec.CANDLE_WINDOW}, >= {rec.CANDLE_MIN_GAP} s apart, "
            "no retry; HTTP 429 or sec=0 ends the run",
            "  blocked windows checked before every request (00:00-00:05 UTC, first 3 minutes of an hour)",
            f"  writes: {roots.candles}/<interval>_KRW-BTC_<stamp>/ and {roots.requests}/<UTC date>/"]
    return out


def _fixture_source(args: argparse.Namespace) -> bool | None:
    """True for the synthetic source; None (refused) for --mode fixture with a live source: fixture mode is
    offline and its folders are outside the real budget and lock (review 4 BLOCKER 1)."""
    if args.mode == "fixture" and args.source != "fixture":
        print("refused: --mode fixture runs only with --source fixture (offline); nothing requested")
        return None
    return args.source == "fixture"


def cmd_collect(args: argparse.Namespace, settings: Any) -> int:
    fixture = _fixture_source(args)
    if fixture is None:
        return 1
    if args.dry_run:
        return _cmd_collect(args, settings)
    with rec.Lt2Lock(_roots(args, settings, "fixture" if fixture else args.mode)):  # Y16: plan reads under it too
        return _cmd_collect(args, settings)  # (review 15 MINOR 2)


def _cmd_collect(args: argparse.Namespace, settings: Any) -> int:
    fixture = _fixture_source(args)
    if fixture is None:
        return 1
    roots = _roots(args, settings, "fixture" if fixture else args.mode)
    now = datetime.now(UTC)
    if (args.refill_start is None) != (args.refill_end is None) or (args.refill_start and args.readiness) \
            or (args.refill_start is None and args.readiness is None):
        print("refused: give --readiness R, or --refill-start and --refill-end together (the daily collection is "
              "lt-fwd2-daily)")
        return 1
    refill = None if args.refill_start is None else (_day(args.refill_start), _day(args.refill_end))
    readiness = _day(args.readiness)
    plans = rec.collect_plan(now, readiness=readiness, refill=refill)  # type: ignore[arg-type]
    kind = rec.request_kind(roots, readiness=readiness, refill=refill)  # type: ignore[arg-type]
    head = f"{ddc.STUDY_ID} {'refill' if refill else 'readiness collection'} "
    plan = [head + f"({'SYNTHETIC fixture' if fixture else 'LIVE public REST'})"]
    plan += _collect_lines(roots, plans, kind, args.max_pages)
    if args.dry_run:
        _print(plan + ["  dry run: no request, no file"])
        return 0
    _print(plan)
    with rec.Lt2Lock(roots):  # Y16: the clock, the priority and the state only after the one lock
        now = datetime.now(UTC)
        kind = rec.request_kind(roots, readiness=readiness, refill=refill)  # type: ignore[arg-type]
        client = _client_factory(roots, settings, fixture, now)(kind, now + rec.RUN_LIMIT)
        for r in rec.collect(client, roots, now=now, max_pages=args.max_pages, utcnow=lambda: datetime.now(UTC),
                             readiness=readiness, refill=refill, hash_mirror=_mirror(args)):  # type: ignore[arg-type]
            print(f"  {r['interval']}: {r['candles']} candles in {r['dir']}")
    return 0


def cmd_daily(args: argparse.Namespace, settings: Any) -> int:
    fixture = _fixture_source(args)
    if fixture is None:
        return 1
    if args.dry_run:
        return _cmd_daily(args, settings)
    with rec.Lt2Lock(_roots(args, settings, "fixture" if fixture else args.mode)):  # Y16: plan reads under it too
        return _cmd_daily(args, settings)  # (review 15 MINOR 2)


def _cmd_daily(args: argparse.Namespace, settings: Any) -> int:
    fixture = _fixture_source(args)
    if fixture is None:
        return 1
    roots = _roots(args, settings, "fixture" if fixture else args.mode)
    now = datetime.now(UTC)
    commit, clean = _git_state()
    start, cal = rec.load_start(roots)
    plans = rec.collect_plan(now)
    plan = [f"{ddc.STUDY_ID} daily run ({start['label']}, mode {roots.mode}, R {start['r_day']}, "
            f"{'SYNTHETIC fixture' if fixture else 'LIVE public REST'})",
            "  slot: 02:20 UTC (limit 03:20); retry 14:20 UTC (limit 15:20) only without that day's hash file"
            + (" - not enforced for the fixture" if fixture else "")]
    plan += _collect_lines(roots, plans, "daily", args.max_pages)
    plan += [f"  then records of every cell ({', '.join(ddc.STRATEGIES)} x E0-E2) from each checkpoint, the hash "
             f"file and the commit marker under {roots.study}", f"  code: {commit} clean={clean}",
             f"  hash mirror: {_mirror(args) or 'none (set --hash-mirror or ' + HASH_MIRROR_ENV + ')'}"
             f"{' - REQUIRED in study mode' if roots.mode == 'study' else ''}"]
    if args.dry_run:
        _print(plan + ["  dry run: no request, no file"])
        return 0
    _print(plan)
    with rec.Lt2Lock(roots):  # Y16
        now = datetime.now(UTC)
        out = rec.daily_run(roots, _client_factory(roots, settings, fixture, now), now=now, code_commit=commit,
                            clean=clean, max_pages=args.max_pages, hash_mirror=_mirror(args),
                            enforce_slot=not fixture)
    print(f"  slot {out['slot']}, limit {out['deadline_utc']}")
    for r in out["collect"] or []:
        print(f"  {r['interval']}: {r['candles']} candles in {r['dir']}")
    if out["collect_error"]:
        print(f"  collection failed: {out['collect_error']}")
    for p in out["written"]:
        print(f"  wrote {p}")
    return 0 if out["written"] and not out["collect_error"] else 1


def cmd_record(args: argparse.Namespace, settings: Any) -> int:
    if args.dry_run:
        return _cmd_record(args, settings)
    with rec.Lt2Lock(_roots(args, settings, args.mode)):  # Y16: the plan's reads under it too (review 15 MINOR 2)
        return _cmd_record(args, settings)


def _cmd_record(args: argparse.Namespace, settings: Any) -> int:
    roots = _roots(args, settings, args.mode)
    now = datetime.now(UTC)
    commit, clean = _git_state()
    start, _ = rec.load_start(roots)
    plan = [f"{ddc.STUDY_ID} record ({start['label']}, mode {args.mode}, R {start['r_day']})",
            f"  inputs: every verified pull under {roots.candles}", f"  code: {commit} clean={clean}",
            f"  writes: {roots.study}/records/<date>/ and hashes/{now.strftime('%Y-%m-%d')}/ (create-new)"]
    if args.dry_run:
        _print(plan + ["  dry run: no file"])
        return 0
    with rec.Lt2Lock(roots):  # Y16
        now = datetime.now(UTC)
        rec.check_standalone_record_time(now)  # after the daily slots only (9.2)
        _print(plan)
        for p in rec.record(roots, now=now, code_commit=commit, clean=clean, hash_mirror=_mirror(args),
                            deadline=now + rec.RUN_LIMIT):  # the run limit holds for recovery too (9.2)
            print(f"  wrote {p}")
    return 0


def cmd_refill_clear(args: argparse.Namespace, settings: Any) -> int:
    with rec.Lt2Lock(_roots(args, settings, args.mode)):  # Y16: the clock and the state only after the lock
        return _cmd_refill_clear(args, settings)


def _cmd_refill_clear(args: argparse.Namespace, settings: Any) -> int:
    roots = _roots(args, settings, args.mode)
    waiting = rec.uncleared_refill_deferrals(roots)
    lines = [f"{ddc.STUDY_ID} refill deferrals not cleared ({roots.requests}):"]
    lines += [f"  {w['file']}: {w['request_kind']} {w['refill']} need {w['need']}" for w in waiting] or ["  none"]
    if args.deferral is None:
        _print(lines)
        return 0
    path = rec.clear_refill_deferral(roots, args.deferral, pulls=args.pull or [], note=args.note or "",
                                     now=datetime.now(UTC), partial=args.partial,
                                     failed_pulls=args.failed_pull or [])
    _print(lines + [f"  wrote {path}"])
    return 0


def cmd_plan(args: argparse.Namespace, settings: Any) -> int:
    roots = _roots(args, settings, "fixture" if args.source == "fixture" else "study")
    doc = rec.day_plan(roots, datetime.now(UTC))
    if args.json:
        print(json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    print(f"{ddc.STUDY_ID} request plan for {doc['date']} UTC: at most {doc['planned_max']} of {doc['budget']} "
          f"(used so far {sum(doc['used_so_far'].values())})")
    for r in doc["slots"]:
        print(f"  {r['utc']}: {r['kind']}, at most {r['max_requests']} requests")
    print(f"  candle admission {doc['candle_admission']}")
    return 0


def cmd_quality(args: argparse.Namespace, settings: Any) -> int:
    roots = _roots(args, settings, args.mode)
    commit, clean = _git_state()
    with rec.Lt2Lock(roots):  # Y16: the input cutoff is read under the one lock (review 13 MAJOR 2)
        now = datetime.now(UTC)
        cal = None if args.kind == "readiness" else rec.load_start(roots)[1]
        path, doc = rec.write_quality(roots, args.kind, now=now, cal=cal, r_day=_day(args.r_day),
                                      monday=_day(args.monday), code_commit=commit, clean=clean,
                                      hash_mirror=_mirror(args))
    print(f"{ddc.STUDY_ID} quality {args.kind} {doc['label']} window {doc['window'][0]} .. {doc['window'][1]}: "
          f"{doc['status']} (failed {doc['failed'] or 'none'}, refillable {doc['refillable']})")
    for k in ("Q1", "Q2", "Q3", "Q4", "Q6", "Q7"):
        print(f"  {k}: {doc[k]['status']}")
    print(f"  wrote {path}")
    print("  note: this file is listed by the next lt-fwd2-daily / lt-fwd2-record hash file")
    return 0 if doc["status"] == ev.PASS else 2


def cmd_status(args: argparse.Namespace, settings: Any) -> int:
    roots = _roots(args, settings, args.mode)
    rep_ = rec.status_report(roots, now=datetime.now(UTC), hash_mirror=_mirror(args))
    if args.json:
        print(json.dumps(rep_, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        # expected_record_date is the alert threshold: the last date that must be recorded by now. A date is due
        # only after its 02:20 UTC run's limit (03:20 UTC), so between a finished run and 03:20 it reads one day
        # behind the newest record; say so instead of calling it the expected date.
        nxt = rep_.get("next_record_due_utc")
        due = (f"; {nxt[:10]} is due after {_both(datetime.strptime(nxt, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=UTC))}"
               if nxt else "")
        print(f"{ddc.STUDY_ID} status ({rep_['label']}, mode {rep_['mode']}) at {rep_['now_utc']}, records due "
              f"through {rep_['expected_record_date']}{due}")
        for c, v in rep_["candidates"].items():
            print(f"  {c}: {v}")
        for q in rep_["weekly_quality"][-3:]:
            print(f"  weekly {q['monday']}: {q['kind']} {q['status']}")
        print(f"  alerts: {len(rep_['alerts'])}")
        for a in rep_["alerts"]:
            print(f"  ALERT {a['kind']}: {json.dumps({k: v for k, v in a.items() if k != 'kind'}, ensure_ascii=False)}")
    return 2 if rep_["alerts"] else 0


def cmd_hold(args: argparse.Namespace, settings: Any) -> int:
    with rec.Lt2Lock(_roots(args, settings, args.mode)):  # Y16: the clock and the state only after the lock
        return _cmd_hold(args, settings)


def _cmd_hold(args: argparse.Namespace, settings: Any) -> int:
    roots = _roots(args, settings, args.mode)
    commit, clean = _git_state()
    path = rec.write_hold(roots, args.candidate, reason=args.reason, interpretations=args.interpretations,
                          now=datetime.now(UTC), code_commit=commit, clean=clean, hash_mirror=_mirror(args))
    print(f"{ddc.STUDY_ID} hold for {args.candidate}: {path} (its risk confirmation is not applied while held; the "
          "final report refuses until the user's interpretation procedure)")
    return 0


def cmd_report(args: argparse.Namespace, settings: Any) -> int:
    with rec.Lt2Lock(_roots(args, settings, args.mode)):  # Y16: the clock and the state only after the lock
        return _cmd_report(args, settings)


def _cmd_report(args: argparse.Namespace, settings: Any) -> int:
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
        print(f"{ddc.STUDY_ID} final report: {path}")
        for c, g in doc["grades"].items():
            print(f"  {c}: {g['grade_label']}" + (f" ({g['grade_reason']})" if g["grade_reason"] else ""))
        return 0
    path, doc = rec.write_interim_report(roots, args.interim, now=now, code_commit=commit, clean=clean,
                                         hash_mirror=_mirror(args))
    print(f"{ddc.STUDY_ID} interim report t={args.interim}: {path} ({doc['label']})")
    return 0


def register(sub: Any) -> None:
    def roots_args(p: argparse.ArgumentParser) -> None:
        p.add_argument("--raw-root", type=Path, default=None, help="default: data/raw")
        p.add_argument("--processed-root", type=Path, default=None, help="default: data/processed")

    def mirror_arg(p: argparse.ArgumentParser) -> None:
        p.add_argument("--hash-mirror", default=None,
                       help=f"the LT-FWD-02 hash mirror with the evidence journal (default: ${HASH_MIRROR_ENV})")

    p = sub.add_parser("lt-fwd2-init", help="LT-FWD-02: start record (mode and R), create-new")
    p.add_argument("--mode", choices=rec.MODES, required=True)
    p.add_argument("--r-day", required=True, help="R as YYYY-MM-DD; the first record date is R + 1")
    roots_args(p)
    mirror_arg(p)
    p.set_defaults(func=cmd_init)
    p = sub.add_parser("lt-fwd2-snapshot", help="LT-FWD-02: 00:59 UTC KRW-BTC best bid/ask (public REST)")
    p.add_argument("--source", choices=["live", "fixture"], default="live")
    p.add_argument("--dry-run", action="store_true")
    roots_args(p)
    p.set_defaults(func=cmd_snapshot)
    p = sub.add_parser("lt-fwd2-daily", help="LT-FWD-02: 02:20 UTC daily collection and records (public REST)")
    p.add_argument("--mode", choices=rec.MODES, required=True)
    p.add_argument("--source", choices=["live", "fixture"], default="live")
    p.add_argument("--max-pages", type=int, default=2, help="cap per pull (the daily plan needs 2)")
    p.add_argument("--dry-run", action="store_true")
    roots_args(p)
    mirror_arg(p)
    p.set_defaults(func=cmd_daily)
    p = sub.add_parser("lt-fwd2-collect", help="LT-FWD-02: readiness collection or a refill (public REST)")
    p.add_argument("--mode", choices=rec.MODES, default="study", help="the study folder whose state sets the "
                                                                         "refill priority (default study)")
    p.add_argument("--source", choices=["live", "fixture"], default="live")
    p.add_argument("--readiness", default=None, help="R as YYYY-MM-DD: collect [R - 32 d, R) for the readiness "
                                                     "check (9.3)")
    p.add_argument("--max-pages", type=int, default=5, help="cap per pull (readiness: 5 for hours)")
    p.add_argument("--refill-start", default=None, help="YYYY-MM-DD: re-collect [start, end) after a check found "
                                                         "missing candles (stop rule 1, 2)")
    p.add_argument("--refill-end", default=None, help="YYYY-MM-DD (exclusive)")
    p.add_argument("--dry-run", action="store_true")
    roots_args(p)
    mirror_arg(p)
    p.set_defaults(func=cmd_collect)
    p = sub.add_parser("lt-fwd2-record", help="LT-FWD-02: daily records, end state and hash file (offline)")
    p.add_argument("--mode", choices=rec.MODES, required=True)
    p.add_argument("--dry-run", action="store_true")
    roots_args(p)
    mirror_arg(p)
    p.set_defaults(func=cmd_record)
    p = sub.add_parser("lt-fwd2-refill-clear", help="LT-FWD-02: list refill deferrals, or clear one after the "
                                                    "operator collected it again (manual, create-new)")
    p.add_argument("--mode", choices=rec.MODES, required=True)
    p.add_argument("--deferral", default=None, help="the deferred_<stamp>_<kind>.json name to clear (omit: list)")
    p.add_argument("--pull", action="append", help="a refill pull directory that answers it (repeatable)")
    p.add_argument("--note", default=None, help="what was collected again, or why nothing is needed")
    p.add_argument("--failed-pull", action="append", help="a refill pull of it that did not complete: listed "
                                                           "as a failed attempt, never as evidence (repeatable)")
    p.add_argument("--partial", action="store_true", help="a range collected in pieces: record this piece's "
                                                          "pulls without clearing (the last piece clears)")
    roots_args(p)
    p.set_defaults(func=cmd_refill_clear)
    p = sub.add_parser("lt-fwd2-plan", help="LT-FWD-02: the day's request plan and budget (offline, read-only)")
    p.add_argument("--source", choices=["live", "fixture"], default="live")
    p.add_argument("--json", action="store_true")
    roots_args(p)
    p.set_defaults(func=cmd_plan)
    p = sub.add_parser("lt-fwd2-quality", help="LT-FWD-02: a quality check record Q1-Q7 (offline, create-new)")
    p.add_argument("--mode", choices=rec.MODES, required=True)
    p.add_argument("--kind", choices=rec.QUALITY_KINDS, required=True)
    p.add_argument("--monday", default=None, help="weekly / recheck: the Monday YYYY-MM-DD")
    p.add_argument("--r-day", default=None, help="readiness: R as YYYY-MM-DD")
    roots_args(p)
    mirror_arg(p)
    p.set_defaults(func=cmd_quality)
    p = sub.add_parser("lt-fwd2-status", help="LT-FWD-02: alerts to report now (offline, read-only)")
    p.add_argument("--mode", choices=rec.MODES, required=True)
    p.add_argument("--json", action="store_true")
    roots_args(p)
    mirror_arg(p)
    p.set_defaults(func=cmd_status)
    p = sub.add_parser("lt-fwd2-hold", help="LT-FWD-02: user hold of a disputed risk confirmation (create-new)")
    p.add_argument("--mode", choices=rec.MODES, required=True)
    p.add_argument("--candidate", choices=rec.CANDIDATES, required=True)
    p.add_argument("--reason", required=True)
    p.add_argument("--interpretations", type=Path, required=True, help="JSON list of the interpretations")
    roots_args(p)
    mirror_arg(p)
    p.set_defaults(func=cmd_hold)
    p = sub.add_parser("lt-fwd2-report", help="LT-FWD-02: interim or final report (offline, create-new)")
    p.add_argument("--mode", choices=rec.MODES, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--interim", type=int, choices=ev.INTERIM_DAYS)
    g.add_argument("--final", action="store_true")
    p.add_argument("--peeked-before-j0", choices=["yes", "no"], default=None,
                   help="final: was judgment data computed or seen before J0 (NOT_EVALUABLE condition)")
    p.add_argument("--user-stopped", choices=["yes", "no"], default=None,
                   help="final: did the user stop the study after a quality alert (stop rule 2)")
    p.add_argument("--ambiguities", type=Path, default=None,
                   help="final: the interpretation list (JSON list); a non-empty list is refused")
    roots_args(p)
    mirror_arg(p)
    p.set_defaults(func=cmd_report)
