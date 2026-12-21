"""LT-FWD-01 recorder (preregistration docs/research_lowturn_preregistration.md, "기록기와 운영 기준").

Upbit public REST only: GET /v1/orderbook and the candle endpoints. No API key, no order, no account call.
Three steps, each a separate command run on its own schedule:

- snapshot  00:59:00-00:59:59 UTC: KRW-BTC best bid / best ask with the server time and the receive time.
- collect   after 01:05 UTC: confirmed daily and hourly candles, through `pull_to_store` (one pull per interval).
- record    after collect: the decision, fill, measurement and status records of every cell for each record date
            since the last end state (recovering missed dates first), the end state, and the daily hash file.

Every file is created new (`atomic_create_new_bytes`); nothing is overwritten or deleted. A record states its inputs
(every pull directory with the SHA-256 of its pull.json), the end-state file it started from and the code commit,
so the day can be recomputed (G4). Layout (relative to the data roots):

    <raw>/upbit/lt_fwd_01_orderbook[-fixture]/<UTC date>/<UTC stamp>.body       response bytes as received
    <raw>/upbit/lt_fwd_01_orderbook[-fixture]/<UTC date>/<UTC stamp>.json       request, headers, parse, validity
    <raw>/upbit/lt_fwd_01_candles[-fixture]/<interval>_<market>_<UTC stamp>/    candles-pull layout (pull.json, pages)
    <processed>/lt_fwd_01[-fixture]/start.json                                  mode and R (create-new, once)
    <processed>/lt_fwd_01[-fixture]/records/<record date>/run_<stamp>.json      records of that date
    <processed>/lt_fwd_01[-fixture]/records/<record date>/end_state_<stamp>.json
    <processed>/lt_fwd_01[-fixture]/hashes/<UTC date>/daily_hashes_<stamp>.json SHA-256 of every file made that day
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from email.utils import format_datetime
from pathlib import Path
from typing import Any

import requests
from requests.structures import CaseInsensitiveDict

from moneylab.backtest import lt_fwd as lf
from moneylab.backtest.data import BarSeries, provenance_for
from moneylab.backtest.econ_fwd import in_forbidden_window
from moneylab.core.http import HttpClient
from moneylab.domain.bars import Bar, utc_iso
from moneylab.providers.upbit.bar_export import candle_to_bar
from moneylab.providers.upbit.candle_store import (
    PULL_FILE,
    SETTING_KEYS,
    StoredPageClient,
    pull_to_store,
    verify_candle_pull,
)
from moneylab.providers.upbit.candles import UpbitCandleClient, pull_candles
from moneylab.providers.upbit.endpoints import REST_BASE_URL
from moneylab.storage.atomic import CreateNewError, atomic_create_new_bytes, sha256_file

SCHEMA = "moneylab.lt_fwd_01.recorder/1"
MODES = ("trial", "study", "fixture")  # trial = DRY_RUN before R; study = from R; fixture = synthetic, offline
ORDERBOOK_PATH = "/v1/orderbook"
SNAPSHOT_MINUTE = (0, 59)
RECORD_NOT_BEFORE = timedelta(hours=1, minutes=5)
DAILY_RECENT_DAYS = 3
HOURLY_RECENT_HOURS = 48
LOOKBACK_DAYS = 230  # >= 200 daily closes for A and the readiness check [R - 200 d, R)
LOOKBACK_HOURS = 24 * 202  # the readiness check's 4,800 hourly buckets plus margin
STAMP = "%Y%m%dT%H%M%S%fZ"


class RecorderError(ValueError):
    """A step that must not run, or input it cannot use."""


def _now_utc(t: datetime) -> datetime:
    if t.tzinfo is None:
        raise RecorderError("times must be timezone-aware UTC")
    return t.astimezone(UTC)


def _stamp(t: datetime) -> str:
    return t.strftime(STAMP)


def _create(path: Path, data: bytes) -> Path:
    """Create-new (never overwrites); the parent directory is made first. An existing file raises
    FileExistsError."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        return atomic_create_new_bytes(path, data)
    except CreateNewError as exc:
        if isinstance(exc.cause, FileExistsError):
            raise FileExistsError(str(path)) from exc
        raise


def _json_bytes(doc: Any) -> bytes:
    return (json.dumps(doc, sort_keys=True, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


@dataclass(frozen=True)
class Roots:
    raw: Path
    processed: Path
    mode: str

    @property
    def suffix(self) -> str:
        """Raw data: real (trial and study share it) or synthetic."""
        return "-fixture" if self.mode == "fixture" else ""

    @property
    def orderbook(self) -> Path:
        return self.raw / "upbit" / f"lt_fwd_01_orderbook{self.suffix}"

    @property
    def candles(self) -> Path:
        return self.raw / "upbit" / f"lt_fwd_01_candles{self.suffix}"

    @property
    def study(self) -> Path:
        """Records: the DRY_RUN trial and the study never share a directory."""
        return self.processed / ("lt_fwd_01" + {"fixture": "-fixture", "trial": "-trial"}.get(self.mode, ""))


# --- synthetic sources (--source fixture) ---------------------------------------------------------------------

FIXTURE_SPEC = {"day": {"first_start": "2025-01-01T00:00:00Z", "open": "50000000", "step": "20000"},
                "hour": {"first_start": "2025-01-01T00:00:00Z", "open": "50000000", "step": "800"}}


def fixture_candle_client(now: datetime) -> UpbitCandleClient:
    """SYNTHETIC candles up to `now` (a straight line); no network."""
    from moneylab.providers.upbit.candle_fixture import CandleFixture
    rows = {iv: CandleFixture._rows(lf.MARKET, iv, spec, now) for iv, spec in FIXTURE_SPEC.items()}
    fx = CandleFixture(Path("synthetic-lt-fwd-01"), lf.MARKET, now, False, rows)
    return UpbitCandleClient(HttpClient(REST_BASE_URL, session=fx.session()), sleep=lambda s: None,
                             utcnow=lambda: now)


class FixtureBookSession(requests.Session):
    """SYNTHETIC /v1/orderbook answer stamped with the clock's time; no network."""

    def __init__(self, utcnow: Callable[[], datetime]):
        super().__init__()
        self.utcnow = utcnow

    def request(self, method, url, params=None, **kwargs):  # type: ignore[no-untyped-def,override]
        ms = int(_now_utc(self.utcnow()).timestamp() * 1000)
        r = requests.Response()
        r.status_code, r.url = 200, url
        r._content = ('[{"market":"KRW-BTC","timestamp":%d,"orderbook_units":[{"ask_price":50001000.0,'
                      '"bid_price":50000000.0,"ask_size":0.1,"bid_size":0.1}]}]' % ms).encode("utf-8")
        r.headers = CaseInsensitiveDict({"Date": format_datetime(_now_utc(self.utcnow()), usegmt=True)})
        return r


# --- start record ---------------------------------------------------------------------------------------------

def create_start(roots: Roots, r_day: datetime, *, now: datetime, code_commit: str) -> Path:
    """start.json (create-new): the mode and R. trial: R is the first trial date and the records are DRY_RUN."""
    if roots.mode not in MODES:
        raise RecorderError(f"mode must be one of {MODES}")
    cal = lf.Calendar(r_day)
    doc = {"schema": SCHEMA, "study": lf.STUDY_ID, "prereg_sha256": lf.PREREG_SHA256, "mode": roots.mode,
           "label": "DRY_RUN" if roots.mode == "trial" else ("NOT_EVIDENCE" if roots.mode == "fixture" else "STUDY"),
           "r_day": utc_iso(cal.r_day), "j0": utc_iso(cal.j0), "created_utc": utc_iso(_now_utc(now)),
           "code_commit": code_commit}
    return _create(roots.study / "start.json", _json_bytes(doc))


def load_start(roots: Roots) -> tuple[dict[str, Any], lf.Calendar]:
    path = roots.study / "start.json"
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RecorderError(f"cannot read {path}: {exc}") from exc
    if doc.get("study") != lf.STUDY_ID or doc.get("mode") != roots.mode:
        raise RecorderError(f"{path} is not a {lf.STUDY_ID} {roots.mode} start record")
    return doc, lf.Calendar(datetime.fromisoformat(doc["r_day"].replace("Z", "+00:00")))


# --- order-book snapshot --------------------------------------------------------------------------------------

def parse_orderbook(body: bytes) -> dict[str, Any]:
    """Best bid / ask and the server time of a REST /v1/orderbook response. UNVERIFIED: the structure (a list
    of one object with market, timestamp in ms and orderbook_units[0].bid_price / ask_price) follows the
    documentation and the verified WebSocket message, not a stored real REST response; the body is kept as
    received so it can be parsed again once a real response has been checked (CLAUDE.md rule 5)."""
    doc = json.loads(body.decode("utf-8"), parse_float=Decimal, parse_int=Decimal)
    if not isinstance(doc, list) or len(doc) != 1 or not isinstance(doc[0], dict):
        raise RecorderError("orderbook response is not a list of one object")
    o = doc[0]
    units = o.get("orderbook_units")
    if o.get("market") != lf.MARKET or not isinstance(units, list) or not units or not isinstance(units[0], dict):
        raise RecorderError("orderbook response lacks market or orderbook_units")
    bid, ask, ts = units[0].get("bid_price"), units[0].get("ask_price"), o.get("timestamp")
    if not all(isinstance(v, Decimal) and v > 0 for v in (bid, ask, ts)):
        raise RecorderError("orderbook best bid, best ask or timestamp is missing or not positive")
    assert isinstance(ts, Decimal)
    return {"best_bid": str(bid), "best_ask": str(ask), "server_ms": int(ts)}


def snapshot_valid(server_ms: int) -> bool:
    t = datetime.fromtimestamp(server_ms / 1000, UTC)
    return (t.hour, t.minute) == SNAPSHOT_MINUTE


def take_snapshot(client: HttpClient, roots: Roots, *, utcnow: Callable[[], datetime]) -> tuple[Path, dict[str, Any]]:
    """One GET /v1/orderbook?markets=KRW-BTC; the body and its meta are written whatever the outcome."""
    sent = _now_utc(utcnow())
    resp = client.request("GET", ORDERBOOK_PATH, params={"markets": lf.MARKET})
    received = _now_utc(utcnow())
    body = bytes(resp.content or b"")
    meta: dict[str, Any] = {"schema": SCHEMA, "kind": "orderbook_snapshot", "mode": roots.mode,
                            "url": ORDERBOOK_PATH, "params": {"markets": lf.MARKET}, "sent_utc": utc_iso(sent),
                            "received_utc": utc_iso(received), "status_code": resp.status_code,
                            "server_date": resp.headers.get("Date"), "body_sha256": None, "parsed": None,
                            "parse_error": None, "valid": False,
                            "structure": "UNVERIFIED (documentation and WebSocket message; no stored REST capture)"}
    day_dir = roots.orderbook / received.strftime("%Y-%m-%d")
    stamp = _stamp(received)
    body_path = _create(day_dir / f"{stamp}.body", body)
    meta["body_sha256"] = sha256_file(body_path)
    if resp.status_code == 200:
        try:
            meta["parsed"] = parse_orderbook(body)
            meta["valid"] = snapshot_valid(meta["parsed"]["server_ms"])
        except (RecorderError, ValueError, UnicodeDecodeError) as exc:
            meta["parse_error"] = f"{type(exc).__name__}: {exc}"
    meta_path = _create(day_dir / f"{stamp}.json", _json_bytes(meta))
    return meta_path, meta


def snapshot_window(client: HttpClient, roots: Roots, *, utcnow: Callable[[], datetime],
                    sleep: Callable[[float], None], attempts_at: tuple[int, ...] = (2, 20, 40)) -> list[dict[str, Any]]:
    """Attempts at 00:59:02, :20 and :40 UTC (local clock) until one is valid. Refuses outside 00:58-00:59."""
    now = _now_utc(utcnow())
    if (now.hour, now.minute) not in ((0, 58), SNAPSHOT_MINUTE):
        raise RecorderError(f"snapshot runs at 00:58-00:59 UTC, not {utc_iso(now)}")
    base = now.replace(minute=59, second=0, microsecond=0)
    out = []
    for sec in attempts_at:
        wait = (base + timedelta(seconds=sec) - _now_utc(utcnow())).total_seconds()
        if wait > 0:
            sleep(wait)
        if _now_utc(utcnow()) >= base + timedelta(minutes=1):
            break
        out.append(take_snapshot(client, roots, utcnow=utcnow)[1])
        if out[-1]["valid"]:
            break
    return out


# --- candles --------------------------------------------------------------------------------------------------

def collect_plan(now: datetime, *, lookback: bool) -> list[dict[str, Any]]:
    """The two pulls of one collect run: confirmed daily and hourly buckets up to the current bucket."""
    now = _now_utc(now)
    day_end = now.replace(hour=0, minute=0, second=0, microsecond=0)
    hour_end = now.replace(minute=0, second=0, microsecond=0)
    days = LOOKBACK_DAYS if lookback else DAILY_RECENT_DAYS
    hours = LOOKBACK_HOURS if lookback else HOURLY_RECENT_HOURS
    return [{"interval": "day", "start": day_end - days * lf.DAY, "end": day_end},
            {"interval": "hour", "start": hour_end - timedelta(hours=hours), "end": hour_end}]


def check_collect_time(now: datetime) -> None:
    now = _now_utc(now)
    if in_forbidden_window(now):
        raise RecorderError(f"{utc_iso(now)} is in a blocked window (00:00-00:05 UTC or the first 3 minutes of "
                            "an hour)")


def collect(client: UpbitCandleClient, roots: Roots, *, now: datetime, lookback: bool, max_pages: int,
            utcnow: Callable[[], datetime]) -> list[dict[str, Any]]:
    check_collect_time(now)
    provenance = "fixture" if roots.mode == "fixture" else "real"
    out = []
    for p in collect_plan(now, lookback=lookback):
        pull, store = pull_to_store(client, roots.candles, lf.MARKET, p["interval"], p["start"], p["end"],
                                    provenance=provenance, origin=f"{lf.STUDY_ID} collect", max_pages=max_pages,
                                    utcnow=utcnow)
        out.append({"interval": p["interval"], "dir": store.dir.name, "candles": len(pull.candles)})
    return out


def read_pull(pull_dir: Path) -> tuple[dict[str, Any], list[Bar], str]:
    """(pull.json, its closed candles as bars, SHA-256 of pull.json): verify, then replay the stored pages
    with the stored settings, as export_bars does. A pull that does not verify is refused."""
    rep = verify_candle_pull(pull_dir)
    if not rep.ok:
        raise RecorderError(f"{pull_dir.name}: candles-verify failed: {rep.problems}")
    doc = json.loads((pull_dir / PULL_FILE).read_text(encoding="utf-8"))
    metas = [json.loads((pull_dir / "pages" / f"{p['index']:04d}.meta.json").read_text(encoding="utf-8"))
             for p in doc["pages"]]
    replay = pull_candles(StoredPageClient(pull_dir, metas), doc["market"], doc["interval"],  # type: ignore[arg-type]
                          datetime.fromisoformat(doc["requested_start"].replace("Z", "+00:00")),
                          datetime.fromisoformat(doc["requested_end"].replace("Z", "+00:00")),
                          **{k: doc["settings"][k] for k in SETTING_KEYS})
    return doc, [candle_to_bar(c) for c in replay.candles], sha256_file(pull_dir / PULL_FILE)


_PULL_DIR = re.compile(r"^(day|hour)_KRW-BTC_(\d{8}T\d{6})(\d{6})?Z$")  # candle_store names, with microseconds


def _pull_created(name: str) -> datetime:
    m = _PULL_DIR.match(name)
    assert m is not None
    return datetime.strptime(m.group(2) + (m.group(3) or "000000"), "%Y%m%dT%H%M%S%f").replace(tzinfo=UTC)


@dataclass
class Inputs:
    daily: BarSeries
    hourly: BarSeries
    pulls: list[dict[str, Any]]  # name, interval, pull_json_sha256, candles
    conflicts: list[str]  # buckets with different values in two pulls: left out of the inputs (decision D7)


def load_inputs(roots: Roots, *, before: datetime) -> Inputs:
    """Every pull under the study's candle root created before `before`, merged by bucket. Identical
    duplicates collapse; a bucket whose pulls disagree is left out and listed."""
    by: dict[str, dict[datetime, Bar | None]] = {"day": {}, "hour": {}}
    pulls = []
    conflicts = []
    for d in sorted(p for p in roots.candles.iterdir() if p.is_dir()) if roots.candles.exists() else []:
        if not _PULL_DIR.match(d.name) or not (d / PULL_FILE).exists():
            continue
        created = _pull_created(d.name)
        if created >= before:
            continue
        doc, bars, sha = read_pull(d)
        pulls.append({"dir": d.name, "interval": doc["interval"], "pull_json_sha256": sha, "candles": len(bars)})
        for b in bars:
            have = by[doc["interval"]].get(b.start_utc, b)
            if have is None or have != b:
                if have is not None:
                    conflicts.append(f"{doc['interval']} {utc_iso(b.start_utc)}")
                by[doc["interval"]][b.start_utc] = None
            else:
                by[doc["interval"]][b.start_utc] = b
    kind = "synthetic" if roots.mode == "fixture" else "real"
    series = {}
    for iv in ("day", "hour"):
        bars = sorted((b for b in by[iv].values() if b is not None), key=lambda b: b.start_utc)
        if not bars:
            raise RecorderError(f"no {iv} candles under {roots.candles}: run lt-fwd-collect first")
        series[iv] =BarSeries.build(bars, provenance_for(bars, kind, f"{lf.STUDY_ID} pulls"))
    return Inputs(series["day"], series["hour"], pulls, sorted(set(conflicts)))


# --- records --------------------------------------------------------------------------------------------------

def _latest(dir_: Path, prefix: str) -> Path | None:
    files = sorted(dir_.glob(f"{prefix}_*.json")) if dir_.exists() else []
    return files[-1] if files else None


def last_end_state(roots: Roots) -> tuple[Path | None, dict[str, Any] | None]:
    rec = roots.study / "records"
    dates = sorted(p.name for p in rec.iterdir() if p.is_dir()) if rec.exists() else []
    for name in reversed(dates):
        f = _latest(rec / name, "end_state")
        if f is not None:
            return f, json.loads(f.read_text(encoding="utf-8"))
    return None, None


def record(roots: Roots, *, now: datetime, code_commit: str, clean: bool) -> list[Path]:
    """Records of every record date from the one after the last end state through today (UTC). Earlier dates
    are recovered first (RECOVERED with today's date); then the daily hash file of today."""
    now = _now_utc(now)
    if roots.mode != "fixture" and not clean:
        raise RecorderError("records are made only from committed code (a clean worktree)")
    start_doc, cal = load_start(roots)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    if now < today + RECORD_NOT_BEFORE:
        raise RecorderError(f"record runs after 01:05 UTC, not {utc_iso(now)}")
    prev_path, prev = last_end_state(roots)
    if prev is None:
        states = {f"{s}/{e}": lf.CellState.initial(s, e) for s in lf.STRATEGIES for e in lf.SCENARIOS_DAILY}
        next_date = cal.d0 + lf.DAY
        prev_sha = None
    else:
        states = {k: lf.state_from_doc(v) for k, v in prev["cells"].items()}
        next_date = datetime.fromisoformat(prev["record_date"].replace("Z", "+00:00")) + lf.DAY
        assert prev_path is not None
        prev_sha = sha256_file(prev_path)
    last_date = min(today, cal.final + lf.DAY)
    if next_date > last_date:
        raise RecorderError(f"nothing to record: the last end state is for {utc_iso(next_date - lf.DAY)}")
    inputs = load_inputs(roots, before=now)
    written: list[Path] = []
    date = next_date
    while date <= last_date:
        day = cal.day_of_record_date(date)
        cells = {}
        new_states = {}
        for key, st in states.items():
            r = lf.step(st, day, inputs.daily, inputs.hourly, cal, now=now)
            new_states[key] = r.state
            cells[key] = r.records
        stamp = _stamp(now)
        date_dir = roots.study / "records" / date.strftime("%Y-%m-%d")
        recovered = date < today
        run_doc = {"schema": SCHEMA, "study": lf.STUDY_ID, "label": start_doc["label"], "mode": roots.mode,
                   "record_date": utc_iso(date), "signal_day": utc_iso(day), "run_utc": utc_iso(now),
                   "recovered": recovered, "recovery_run_date": utc_iso(today) if recovered else None,
                   "code_commit": code_commit, "start_record_sha256": sha256_file(roots.study / "start.json"),
                   "start_state_file": None if prev_path is None else prev_path.relative_to(roots.study).as_posix(),
                   "start_state_sha256": prev_sha, "inputs": inputs.pulls, "input_conflicts": inputs.conflicts,
                   "decisions": list(lf.DECISIONS), "cells": cells}
        run_path = _create(date_dir / f"run_{stamp}.json", _json_bytes(run_doc))
        end_doc = {"schema": SCHEMA, "study": lf.STUDY_ID, "record_date": utc_iso(date), "run_utc": utc_iso(now),
                   "g1": g1_counts(roots, cal, through=date),
                   "cells": {k: lf.state_to_doc(v) for k, v in new_states.items()}}
        end_path = _create(date_dir / f"end_state_{stamp}.json", _json_bytes(end_doc))
        written += [run_path, end_path]
        states, prev_path, prev_sha = new_states, end_path, sha256_file(end_path)
        date += lf.DAY
    written.append(write_daily_hashes(roots, now=now))
    return written


def g1_counts(roots: Roots, cal: lf.Calendar, *, through: datetime) -> dict[str, Any]:
    """G1 missing record dates in [J0, through): no daily hash file made on that date, or no record of that
    date written on that date (a recovered record does not count). Every cell's four items come from one run
    file, so a date is missing for all candidates together."""
    missing = []
    date = cal.j0
    while date < through:
        ymd, compact = date.strftime("%Y-%m-%d"), date.strftime("%Y%m%d")
        hashes = list((roots.study / "hashes" / ymd).glob("daily_hashes_*.json"))
        runs = [p for p in (roots.study / "records" / ymd).glob("run_*.json")
                if p.name[len("run_"):].startswith(compact)]
        if not hashes or not runs:
            missing.append(ymd)
        date += lf.DAY
    run = 0
    date = through - lf.DAY
    while date >= cal.j0 and date.strftime("%Y-%m-%d") in missing:
        run += 1
        date -= lf.DAY
    return {"missing_total": len(missing), "current_consecutive": run, "missing_dates": missing}


def files_made_on(roots: Roots, date: datetime) -> list[Path]:
    """Files of the study made on UTC `date`, read from the names: snapshot files under that date, pull
    directories stamped that date, record and hash files stamped that date."""
    ymd, compact = date.strftime("%Y-%m-%d"), date.strftime("%Y%m%d")
    out: list[Path] = []
    snap = roots.orderbook / ymd
    if snap.exists():
        out += [p for p in snap.iterdir() if p.is_file()]
    if roots.candles.exists():
        for d in roots.candles.iterdir():
            if d.is_dir() and _PULL_DIR.match(d.name) and d.name.split("_")[-1].startswith(compact):
                out += [p for p in d.rglob("*") if p.is_file()]
    rec = roots.study / "records"
    if rec.exists():
        out += [p for p in rec.rglob("*.json") if p.name.split("_")[-1].startswith(compact)]
    return sorted(out)


def write_daily_hashes(roots: Roots, *, now: datetime) -> Path:
    now = _now_utc(now)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    files = files_made_on(roots, today)
    doc = {"schema": SCHEMA, "study": lf.STUDY_ID, "mode": roots.mode, "date": utc_iso(today),
           "created_utc": utc_iso(now),
           "files": [{"path": _rel(p, roots), "sha256": sha256_file(p)} for p in files]}
    return _create(roots.study / "hashes" / today.strftime("%Y-%m-%d") /
                                   f"daily_hashes_{_stamp(now)}.json", _json_bytes(doc))


def _rel(p: Path, roots: Roots) -> str:
    for name, base in (("raw", roots.raw), ("processed", roots.processed)):
        try:
            return f"{name}/{p.relative_to(base).as_posix()}"
        except ValueError:
            continue
    return p.as_posix()
