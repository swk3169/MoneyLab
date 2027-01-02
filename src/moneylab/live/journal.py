"""Journal, market lock, reservations and the strategy ledger (design 4.2, 4.6; checklist 2, 3, 8, 12, 13).

Layout: `<root>/<market>/LOCK` (create-new, single-run lock) and `<root>/<market>/records/NNNNNN.json`
(the type is inside; a name per sequence number means two writers cannot both create record N).

Operating rule (owner): the journal root is part of the approval and never changes for a journal id. A first
initialisation registers the id in `<root>/INITIALISED/`; a run pointed at a different root cannot see that
registration, so changing the root is a procedure violation the code cannot detect.
Every record is a create-new file (`storage.atomic.atomic_create_new_bytes`); nothing is rewritten.
One sequence per market gives the records a total order, which the ledger (strategy balance,
reservations, state version, halts, run records) is derived from. Each record carries its decision
key, so the per-key view of design 4.2 is a filter over this sequence.

The state version counts only records that change balance or exposure: RESERVED,
RELEASED_NOT_SUBMITTED, TERMINAL and RELEASED (checklist 12). A run checks its own reservation as the
expected version: the state with its own RESERVED record left out must be the version it sized from.

Anything unreadable, out of sequence or inconsistent is `JournalError`; the runner then refuses to
start (design 4.6: never guess and continue).
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from moneylab.backtest.order_rules import InputError
from moneylab.live.intent import (
    BUY,
    EXACT,
    SELL,
    Decision,
    StrategyState,
    decision_key,
    require_money,
    require_qty,
)
from moneylab.live.kill import OpenFill
from moneylab.live.limits import DayUsage
from moneylab.storage.atomic import CreateNewError, atomic_create_new_bytes

JOURNAL_INIT = "JOURNAL_INIT"
RUN_STARTED = "RUN_STARTED"
RUN_CLEAN_EXIT = "RUN_CLEAN_EXIT"
RESERVED = "RESERVED"
RELEASED_NOT_SUBMITTED = "RELEASED_NOT_SUBMITTED"
INTENT = "INTENT"
SUBMITTED = "SUBMITTED"
SUBMIT_UNKNOWN = "SUBMIT_UNKNOWN"
CANCEL_REQUESTED = "CANCEL_REQUESTED"
TERMINAL = "TERMINAL"
RELEASED = "RELEASED"
HALT = "HALT"
HALT_RELEASED = "HALT_RELEASED"
DAY_START = "DAY_START"
PEAK = "PEAK"
ERRORS = "ERRORS"
FILL_UPDATE = "FILL_UPDATE"
TYPES = (JOURNAL_INIT, RUN_STARTED, RUN_CLEAN_EXIT, RESERVED, RELEASED_NOT_SUBMITTED, INTENT, SUBMITTED,
         SUBMIT_UNKNOWN, CANCEL_REQUESTED, TERMINAL, RELEASED, HALT, HALT_RELEASED, DAY_START, PEAK, ERRORS, FILL_UPDATE)
VERSIONED = (RESERVED, RELEASED_NOT_SUBMITTED, TERMINAL, RELEASED)

_NAME_RE = re.compile(r"^(\d{6})\.json$")
_MARKET_RE = re.compile(r"^[A-Z0-9]+-[A-Z0-9]+$")


class JournalError(Exception):
    """The journal cannot be read, is inconsistent, or a record could not be written."""


class LockHeld(Exception):
    """Another run (or a crashed one) holds the market lock. A human checks and removes it."""


def _dec(payload: dict[str, Any], name: str) -> Decimal:
    v = payload.get(name)
    if not isinstance(v, str):
        raise JournalError(f"record field {name} must be a decimal string")
    try:
        return Decimal(v)
    except InvalidOperation as exc:
        raise JournalError(f"record field {name} is not a decimal") from exc


def _str(payload: dict[str, Any], name: str) -> str:
    v = payload.get(name)
    if not isinstance(v, str) or not v:
        raise JournalError(f"record field {name} must be a non-empty string")
    return v


@dataclass(frozen=True)
class Record:
    seq: int
    type: str
    payload: dict[str, Any]


@dataclass
class KeyStatus:
    """Everything the journal knows about one decision key."""

    key: str
    side: str
    day: str  # UTC day of the reservation
    worst_notional: Decimal
    worst_cost: Decimal  # buy: Q x L x (1 + f); sell: 0 (sells reserve only the order count)
    reserve_seq: int
    version_after_reserve: int = 0  # ledger version right after this reservation (checklist 12)
    released_not_submitted: bool = False
    intent: dict[str, Any] | None = None
    order_id: str | None = None
    unknown: bool = False  # a submission without a confirmed order id
    cancel_requested: bool = False
    progress: dict[str, Any] | None = None  # last FILL_UPDATE (cumulative)
    cancel_unconfirmed: bool = False
    terminal: dict[str, Any] | None = None
    terminal_day: str | None = None  # UTC day of the terminal confirmation
    released: bool = False

    @property
    def open(self) -> bool:
        """Intent recorded and not confirmed terminal: open exposure (design 4.4)."""
        return self.intent is not None and self.terminal is None

    @property
    def busy(self) -> bool:
        """The reservation is still held: no new order in this market."""
        return not (self.released or self.released_not_submitted)


@dataclass
class Ledger:
    journal_id: str | None = None
    market: str | None = None
    candidate: str | None = None
    start_cash: Decimal = Decimal(0)
    cash: Decimal = Decimal(0)
    btc: Decimal = Decimal(0)
    version: int = 0
    keys: dict[str, KeyStatus] = field(default_factory=dict)
    runs: dict[str, bool] = field(default_factory=dict)  # run id -> clean exit (or released by a reset)
    halts: list[list[str]] = field(default_factory=list)  # unreleased halt reasons
    day_start: dict[str, Decimal] = field(default_factory=dict)
    peak: Decimal | None = None
    errors: int = 0
    last_seq: int = 0
    last_run: str | None = None  # the most recent RUN_STARTED

    @property
    def unclean_runs(self) -> list[str]:
        return [r for r, clean in self.runs.items() if not clean]

    def busy_keys(self) -> list[str]:
        return [k for k, s in self.keys.items() if s.busy]

    def open_keys(self) -> list[str]:
        return [k for k, s in self.keys.items() if s.open]

    def state(self, exclude_key: str | None = None) -> StrategyState:
        """The strategy balance; `exclude_key` leaves out that key's own (not yet intended) reservation."""
        reserved = Decimal(0)
        version = self.version
        for k, s in self.keys.items():
            if k == exclude_key:
                if s.intent is not None or not s.busy:
                    raise JournalError("exclude_key must be an outstanding reservation without an intent")
                version -= 1
                continue
            if s.busy and s.terminal is None and s.side == BUY:
                reserved = EXACT.add(reserved, s.worst_cost)
        return StrategyState(self.cash, self.btc, reserved, version)

    def usage(self, day: str, exclude_key: str | None = None) -> DayUsage:
        """Today's buy amount (confirmed fills + unreleased worst notional) and order count."""
        confirmed = reserved = Decimal(0)
        orders = 0
        for k, s in self.keys.items():
            # an order counts on every UTC day from its reservation to its terminal confirmation (or today,
            # while open): a fill after midnight is never attributed only to the previous day
            if k == exclude_key or s.released_not_submitted or day < s.day:
                continue
            if s.terminal_day is not None and day > s.terminal_day:
                continue
            orders += 1
            if s.side != BUY:
                continue
            if s.terminal is not None:
                confirmed = EXACT.add(confirmed, Decimal(s.terminal["quote"]))
            else:
                reserved = EXACT.add(reserved, s.worst_notional)
        return DayUsage(confirmed, reserved, orders)


def derive(records: Iterable[Record]) -> Ledger:
    """Replay the records into a ledger; any inconsistency is a JournalError."""
    led = Ledger()
    try:
        for r in records:
            _apply(led, r)
    except (InputError, KeyError, TypeError, InvalidOperation) as exc:
        raise JournalError(f"inconsistent journal: {type(exc).__name__}: {exc}") from exc
    return led


def _utc_day(p: dict[str, Any]) -> str:
    at = datetime.fromisoformat(_str(p, "at"))
    if at.tzinfo is None:
        raise JournalError("record time must be timezone-aware")
    return at.astimezone(UTC).date().isoformat()


def _apply(led: Ledger, r: Record) -> None:
    p = r.payload
    t = r.type
    if r.seq == 1:
        if t != JOURNAL_INIT:
            raise JournalError("the first record must be JOURNAL_INIT")
    elif t == JOURNAL_INIT:
        raise JournalError("JOURNAL_INIT must be the first record")
    led.last_seq = r.seq
    if t == JOURNAL_INIT:
        led.journal_id, led.market, led.candidate = _str(p, "journal_id"), _str(p, "market"), _str(p, "candidate")
        led.start_cash = led.cash = require_money(_dec(p, "start_cash"), "start_cash")
        return
    if t == RUN_STARTED:
        run = _str(p, "run_id")
        if run in led.runs:
            raise JournalError(f"run id {run} started twice")
        led.runs[run] = False
        led.last_run = run
        return
    if t == RUN_CLEAN_EXIT:
        run = _str(p, "run_id")
        if run != led.last_run or led.runs.get(run) is not False:
            raise JournalError(f"clean exit for run {run}: only the latest started run can exit cleanly")
        if led.busy_keys():
            raise JournalError("clean exit with an outstanding reservation or open order")
        led.runs[run] = True
        return
    if t == HALT:
        reasons = p.get("reasons")
        if not isinstance(reasons, list) or not all(isinstance(x, str) for x in reasons):
            raise JournalError("HALT reasons must be a list of strings")
        led.halts.append(reasons)
        return
    if t == HALT_RELEASED:
        run = _str(p, "run_id")
        if run != led.last_run or led.runs.get(run) is not False:
            raise JournalError("HALT_RELEASED must come from the latest started run (the lock holder)")
        if led.busy_keys():
            raise JournalError("HALT_RELEASED with an outstanding reservation or open order")
        led.halts.clear()
        for other in list(led.runs):
            if other != run:  # a reset releases earlier unclean runs, never its own (design 4.6)
                led.runs[other] = True
        return
    if t == DAY_START:
        day = _str(p, "day")
        if day != _utc_day(p) or day in led.day_start:
            raise JournalError("DAY_START must be the record's UTC day, once per day")
        led.day_start[day] = require_money(_dec(p, "equity"), "equity")
        return
    if t == PEAK:
        peak = require_money(_dec(p, "equity"), "equity")
        if led.peak is not None and peak <= led.peak:
            raise JournalError("PEAK must be above the previous peak")
        led.peak = peak
        return
    if t == ERRORS:
        n = p.get("count")
        if isinstance(n, bool) or not isinstance(n, int) or n < 0:
            raise JournalError("ERRORS count must be an int >= 0")
        led.errors = n
        return
    key = _str(p, "key")
    if t == RESERVED:
        if key in led.keys:
            raise JournalError(f"second reservation for decision key {key}")
        side = _str(p, "side")
        if side not in (BUY, SELL):
            raise JournalError("RESERVED side")
        if _str(p, "day") != _utc_day(p):
            raise JournalError("RESERVED day must be the record's UTC day")
        led.keys[key] = KeyStatus(key, side, _str(p, "day"), require_money(_dec(p, "worst_notional"), "n"),
                                  require_money(_dec(p, "worst_cost"), "c"), r.seq)
        led.version += 1
        led.keys[key].version_after_reserve = led.version
        return
    s = led.keys.get(key)
    if s is None:
        raise JournalError(f"{t} for decision key {key} without a reservation")
    if t == RELEASED_NOT_SUBMITTED:
        if s.intent is not None or not s.busy:
            raise JournalError("RELEASED_NOT_SUBMITTED after an intent or a release")
        s.released_not_submitted = True
        led.version += 1
    elif t == INTENT:
        if s.intent is not None or not s.busy:
            raise JournalError("INTENT twice or after a release")
        if _str(p, "side") != s.side:
            raise JournalError("INTENT side differs from the reservation")
        if led.version != s.version_after_reserve:  # nothing changed the state between RESERVED and INTENT
            raise JournalError("INTENT after a state change that followed its reservation")
        _check_intent(led, key, p)
        s.intent = p
    elif t == SUBMITTED:
        if s.intent is None or s.terminal is not None or s.order_id is not None:
            raise JournalError("SUBMITTED without an intent, after terminal, or twice")
        s.order_id, s.unknown = _str(p, "order_id"), False
    elif t == SUBMIT_UNKNOWN:
        if s.intent is None or s.terminal is not None or s.order_id is not None:
            raise JournalError("SUBMIT_UNKNOWN without an intent or after a confirmed submission")
        s.unknown = True
    elif t == CANCEL_REQUESTED:
        if s.intent is None or s.terminal is not None:
            raise JournalError("CANCEL_REQUESTED without an open order")
        s.cancel_requested = True
        if p.get("confirmed") is not True:
            s.cancel_unconfirmed = True  # a cancel without an answer stays UNKNOWN until terminal (design 4.4)
    elif t == FILL_UPDATE:
        if s.intent is None or s.terminal is not None or s.order_id is None:
            raise JournalError("FILL_UPDATE without a confirmed open order")
        _check_progress(s, p)
        s.progress = p
    elif t == TERMINAL:
        if s.intent is None or s.terminal is not None:
            raise JournalError("TERMINAL without an intent or twice")
        status = _str(p, "status")
        oid = p.get("order_id")
        filled = _check_progress(s, p)
        if status == "REJECTED":
            # only an explicit refusal of a request that got no order id and no UNKNOWN (design 4.4)
            if s.order_id is not None or s.unknown or oid or filled != 0:
                raise JournalError("REJECTED terminal for a submitted or UNKNOWN order")
        elif status in ("FILLED", "CANCELLED"):
            if s.order_id is None or oid != s.order_id:
                raise JournalError("terminal confirmation needs the confirmed exchange order id")
            if status == "FILLED" and filled != Decimal(s.intent["quantity"]):
                raise JournalError("FILLED terminal with a partial quantity")
        else:
            raise JournalError(f"terminal status must be FILLED, CANCELLED or REJECTED, got {status!r}")
        quote = require_money(_dec(p, "quote"), "quote")
        fee = require_money(_dec(p, "fee"), "fee")
        if s.side == BUY:
            led.cash, led.btc = EXACT.subtract(led.cash, EXACT.add(quote, fee)), EXACT.add(led.btc, filled)
        else:
            led.cash, led.btc = EXACT.subtract(EXACT.add(led.cash, quote), fee), EXACT.subtract(led.btc, filled)
        if led.cash < 0 or led.btc < 0:
            raise JournalError("TERMINAL makes the strategy balance negative")
        s.terminal = p
        s.terminal_day = _utc_day(p)
        led.version += 1
    elif t == RELEASED:
        if s.terminal is None or s.released:
            raise JournalError("RELEASED before terminal confirmation or twice")
        s.released = True
        led.version += 1
    else:
        raise JournalError(f"unknown record type {t}")


def _check_progress(s: KeyStatus, p: dict[str, Any]) -> Decimal:
    """Cumulative fill values: in range and never below the last recorded progress (design 4.4)."""
    assert s.intent is not None
    filled = require_qty(_dec(p, "filled"), "filled")
    quote = require_money(_dec(p, "quote"), "quote")
    fee = require_money(_dec(p, "fee"), "fee")
    if (filled < 0 or quote < 0 or fee < 0 or filled > Decimal(s.intent["quantity"]) or (filled == 0) != (quote == 0)
            or (filled == 0 and fee != 0)):
        raise JournalError("fill values out of range")
    if filled > 0:  # execution-price evidence is required for any fill, consistent with the quote (design 4.4)
        prices = []
        for name in ("worst_price", "best_price"):
            v = p.get(name)
            if not isinstance(v, str):
                raise JournalError(f"{name} missing for a fill")
            prices.append(require_money(Decimal(v), name))
        OpenFill(s.side, filled, quote, fee, Decimal(s.intent["limit_price"]), prices[0], prices[1])
    if s.progress is not None:
        if (filled < Decimal(s.progress["filled"]) or quote < Decimal(s.progress["quote"])
                or fee < Decimal(s.progress["fee"])):
            raise JournalError("cumulative fill went down")
        if filled == Decimal(s.progress["filled"]) and (
                quote != Decimal(s.progress["quote"]) or fee != Decimal(s.progress["fee"])
                or p.get("worst_price") != s.progress.get("worst_price")
                or p.get("best_price") != s.progress.get("best_price")):
            raise JournalError("fill values changed without more filled quantity")
        if Decimal(s.progress["filled"]) > 0 and filled > 0:
            if extremes_regress(s.side, Decimal(s.progress["worst_price"]), Decimal(s.progress["best_price"]),
                                Decimal(p["worst_price"]), Decimal(p["best_price"])):
                raise JournalError("cumulative execution-price extremes went back")
    return filled


def _check_intent(led: Ledger, key: str, p: dict[str, Any]) -> None:
    """An INTENT is the decision it names: key = decision key, same candidate and market as the journal."""
    d = p.get("decision")
    if not isinstance(d, dict):
        raise JournalError("INTENT without its decision")
    try:
        dec = Decision(d["study"], d["candidate"], d["market"], d["record_date"], d["kind"],
                       Decimal(d["target_weight"]), Decimal(d["ref_price"]), datetime.fromisoformat(d["price_time"]),
                       d["state_version"])
        k = decision_key(dec)
    except (KeyError, TypeError, ValueError, ArithmeticError, InputError) as exc:
        raise JournalError(f"INTENT decision unreadable: {exc}") from exc
    if k != key or dec.candidate != led.candidate or dec.market != led.market:
        raise JournalError("INTENT decision does not match its key, candidate or market")


def extremes_regress(side: str, worst0: Decimal, best0: Decimal, worst1: Decimal, best1: Decimal) -> bool:
    """Cumulative extremes only widen: a buy's worst (highest) never falls and its best (lowest) never rises."""
    if side == BUY:
        return worst1 < worst0 or best1 > best0
    return worst1 > worst0 or best1 < best0


class Journal:
    def __init__(self, root: Path, market: str) -> None:
        if not isinstance(market, str) or not _MARKET_RE.match(market):
            raise InputError(f"market must look like KRW-BTC, got {market!r}")
        self.market = market
        self.dir = Path(root) / market
        self.records_dir = self.dir / "records"
        self.lock_path = self.dir / "LOCK"
        self._records: list[Record] | None = None
        self._owner: str | None = None

    # ---- lock ----------------------------------------------------------------------------------
    def acquire_lock(self, run_id: str) -> None:
        try:
            self.records_dir.mkdir(parents=True, exist_ok=True)
            atomic_create_new_bytes(self.lock_path, json.dumps({"run_id": run_id}).encode("utf-8"))
            self._records = None  # anything read before the lock may be stale
            self._owner = run_id
        except CreateNewError as exc:
            if isinstance(exc.cause, FileExistsError):
                raise LockHeld(f"lock held: {self.lock_path}") from exc
            raise JournalError(f"cannot create the lock: {exc}") from exc
        except OSError as exc:
            raise JournalError(f"cannot create the journal folder: {exc}") from exc

    def release_lock(self, run_id: str) -> None:
        """Remove the lock only if this run holds it (a crashed run's lock is left for a human)."""
        try:
            held = json.loads(self.lock_path.read_text(encoding="utf-8")).get("run_id")
        except (OSError, ValueError):
            return
        if held == run_id:
            os.unlink(self.lock_path)

    # ---- records -------------------------------------------------------------------------------
    def read(self) -> list[Record]:
        """All records, validated for name, sequence and type (cached after the first read)."""
        if self._records is not None:
            return list(self._records)
        if not self.records_dir.is_dir():
            self._records = []
            return []
        out = []
        try:
            names = sorted(os.listdir(self.records_dir))
        except OSError as exc:
            raise JournalError(f"cannot list the journal: {exc}") from exc
        for name in names:
            if name.startswith("."):
                continue  # a create-new temp file (never a record)
            m = _NAME_RE.match(name)
            if not m:
                raise JournalError(f"unexpected file in the journal: {name}")
            seq = int(m.group(1))
            if seq != len(out) + 1:
                raise JournalError(f"journal sequence gap at {name}")
            try:
                payload = json.loads((self.records_dir / name).read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise JournalError(f"cannot read {name}: {exc}") from exc
            if not isinstance(payload, dict) or payload.get("seq") != seq or payload.get("type") not in TYPES:
                raise JournalError(f"record {name} does not match its name or has an unknown type")
            out.append(Record(seq, payload["type"], payload))
        self._records = out
        return list(out)

    def ledger(self) -> Ledger:
        return derive(self.read())

    def lock_owner(self) -> str | None:
        try:
            held = json.loads(self.lock_path.read_text(encoding="utf-8")).get("run_id")
        except (OSError, ValueError):
            return None
        return held if isinstance(held, str) else None

    def register_init(self, journal_id: str) -> None:
        """A create-new marker per journal id in the journal root: one journal id is initialised once."""
        if not re.match(r"^[A-Za-z0-9._-]{1,64}$", journal_id) or journal_id.startswith("."):
            raise InputError("journal_id must be 1-64 of [A-Za-z0-9._-]")
        d = self.dir.parent / "INITIALISED"
        try:
            d.mkdir(parents=True, exist_ok=True)
            atomic_create_new_bytes(d / f"{journal_id}.json", json.dumps({"market": self.market}).encode("utf-8"))
        except CreateNewError as exc:
            if isinstance(exc.cause, FileExistsError):
                raise JournalError(f"journal id {journal_id} was already initialised") from exc
            raise JournalError(f"cannot register the journal id: {exc}") from exc
        except OSError as exc:
            raise JournalError(f"cannot register the journal id: {exc}") from exc

    def append(self, type_: str, at: datetime, **fields: Any) -> Record:
        if type_ not in TYPES:
            raise InputError(f"unknown record type {type_}")
        if self._owner is None or self.lock_owner() != self._owner:
            raise JournalError("this journal handle does not hold the market lock")
        records = self.read()
        seq = len(records) + 1
        payload: dict[str, Any] = {"seq": seq, "type": type_, "at": at.isoformat()}
        for k, v in fields.items():
            payload[k] = str(v) if isinstance(v, Decimal) else v
        rec = Record(seq, type_, payload)
        derive([*records, rec])  # refuse to write a record the ledger would reject
        data = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
        try:
            self._write(self.records_dir / f"{seq:06d}.json", data)  # the sequence alone is the name
        except (CreateNewError, OSError) as exc:
            self._records = None  # re-read next time: the file may or may not exist
            raise JournalError(f"cannot write record {seq} {type_}: {exc}") from exc
        assert self._records is not None
        self._records.append(rec)
        return rec

    def _write(self, path: Path, data: bytes) -> None:
        atomic_create_new_bytes(path, data)
