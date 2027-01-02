"""Mock-execution runner: the submission sequence, open-order watch, recovery and reset (design 4.2-4.7).

    start:  approval scope -> market lock -> read journal (unreadable: refuse) -> continuity
            (JOURNAL_INIT, journal id) -> RUN_STARTED (cannot write: refuse) -> restore latch (unreleased
            halt, unclean previous run) -> recover open intents -> reconcile
    submit: latched? -> duplicate key? -> market busy? -> reconcile -> size inside the lock -> RESERVED ->
            expected-version check -> kill evaluation (submit) -> final limit check -> INTENT -> place
            (the adapter gets the intent rebuilt from the INTENT record) -> watch -> TERMINAL -> reconcile
            -> RELEASED

Every refusal between RESERVED and INTENT writes RELEASED_NOT_SUBMITTED. A submission without an answer is
UNKNOWN: it is resolved only by finding its order and confirming it terminal; "not found", a duplicate-id
refusal or a reset never resolve it. Only the adapter interface is used; in this scope the adapter is
`MockUpbitAdapter`. Nothing here reaches a network.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Protocol

from moneylab.backtest.order_rules import InputError
from moneylab.live import orders as od
from moneylab.live.adapter import AdapterError, AdapterRejected, AdapterTimeout, ExchangeAdapter, ExchangeOrder
from moneylab.live.intent import (
    BUY,
    EXACT,
    Decision,
    FeeConfirmation,
    OrderIntent,
    SizingConfig,
    decision_key,
    require_aware,
    size_intent,
)
from moneylab.live.journal import (
    CANCEL_REQUESTED,
    DAY_START,
    ERRORS,
    FILL_UPDATE,
    HALT,
    HALT_RELEASED,
    INTENT,
    JOURNAL_INIT,
    PEAK,
    RELEASED,
    RELEASED_NOT_SUBMITTED,
    RESERVED,
    RUN_CLEAN_EXIT,
    RUN_STARTED,
    SUBMIT_UNKNOWN,
    SUBMITTED,
    TERMINAL,
    Journal,
    JournalError,
    LockHeld,
)
from moneylab.live.kill import MONITOR, SUBMIT, KillConfig, KillInputs, LiveKill, evaluate, provisional_equity
from moneylab.live.limits import Approval, RunScope, approval_mismatches, check
from moneylab.live.reconcile import Reconciliation, reconcile


class Clock(Protocol):
    def now(self) -> datetime: ...

    def sleep(self, seconds: float) -> None: ...


class StartRefused(Exception):
    """The run does not start (no decisions are accepted)."""


class RunStopped(Exception):
    """A halt record could not be written: the run stops and keeps its lock (design 4.7 step 4)."""


@dataclass(frozen=True)
class RunConfig:
    scope: RunScope
    approval: Approval | None
    sizing: SizingConfig
    fee: FeeConfirmation | None
    kill: KillConfig
    order_ttl_s: int = 600
    kill_poll_s: int = 10
    max_watch_polls: int = 360  # then the run trips but keeps watching while the exchange answers
    max_watch_total_polls: int = 8640  # hard backstop (24 h at 10 s); the order stays open in the journal
    dedicated_account: bool = False
    initialize: bool = False  # first start of a new journal (design checklist 13)

    def __post_init__(self) -> None:
        for name in ("order_ttl_s", "kill_poll_s", "max_watch_polls", "max_watch_total_polls"):
            v = getattr(self, name)
            if isinstance(v, bool) or not isinstance(v, int) or v <= 0:
                raise InputError(f"{name} must be an int > 0")
        if self.kill.daily_loss_stop < self.scope.limits.daily_loss_stop or self.kill.mdd_stop > self.scope.limits.mdd_stop:
            raise InputError("kill stops must be at least as strict as the run limits")


@dataclass(frozen=True)
class SubmitOutcome:
    status: str  # no_intent | refused | released_not_submitted | terminal | rejected | blocked
    key: str | None
    reasons: tuple[str, ...] = ()
    order: od.OrderState | None = None


def intent_record(i: OrderIntent) -> dict[str, Any]:
    d = i.decision
    return dict(key=i.key, side=i.side, quantity=i.quantity, limit_price=i.limit_price,
                worst_notional=i.worst_notional, worst_fee=i.worst_fee, fee_rate=i.fee_rate,
                state_version=i.state_version, created_at=i.created_at.isoformat(),
                decision=dict(study=d.study, candidate=d.candidate, market=d.market, record_date=d.record_date,
                              kind=d.kind, target_weight=str(d.target_weight), ref_price=str(d.ref_price),
                              price_time=d.price_time.isoformat(), state_version=d.state_version))


def intent_from_record(p: dict[str, Any]) -> OrderIntent:
    """The intent exactly as recorded; the adapter only ever gets these values (design 4.2)."""
    d = p["decision"]
    dec = Decision(d["study"], d["candidate"], d["market"], d["record_date"], d["kind"], Decimal(d["target_weight"]),
                   Decimal(d["ref_price"]), datetime.fromisoformat(d["price_time"]), d["state_version"])
    i = OrderIntent(p["key"], dec, p["side"], Decimal(p["quantity"]), Decimal(p["limit_price"]),
                    Decimal(p["worst_notional"]), Decimal(p["worst_fee"]), Decimal(p["fee_rate"]),
                    p["state_version"], datetime.fromisoformat(p["created_at"]))
    if i.key != decision_key(dec):
        raise JournalError("INTENT key does not match its decision")
    return i


class LiveRunner:
    def __init__(self, journal: Journal, adapter: ExchangeAdapter, cfg: RunConfig, clock: Clock,
                 run_id: str | None = None) -> None:
        self.journal = journal
        self.adapter = adapter
        self.cfg = cfg
        self.clock = clock
        self.run_id = run_id or uuid.uuid4().hex
        self.kill = LiveKill(self._cancel_strategy_orders, self._record_halt)
        self.started = False
        self.stopped = False
        self.orders: dict[str, od.OrderState] = {}
        self._errors = 0  # consecutive adapter failures: the worst endpoint's count
        self._err: dict[str, int] = {}
        self._state_error = False
        self._reconcile_ok = True
        self._verified: set[str] = set()  # keys whose exchange order matched the intent in this run
        self._cancel_unconfirmed: set[str] = set()  # the last cancel got no answer: retry it
        self._cancel_unanswered: set[str] = set()  # some cancel got no answer: UNKNOWN until terminal (sticky)
        self.last_reconciliation: Reconciliation | None = None
        self._silent_polls = 0

    # ---- start ---------------------------------------------------------------------------------
    def start(self) -> None:
        mism = approval_mismatches(self.cfg.approval, self.cfg.scope)
        if mism:
            raise StartRefused(f"outside the owner approval: {mism}")
        if self.cfg.scope.market != self.journal.market:
            raise StartRefused("run market and journal market differ")
        try:
            self.journal.acquire_lock(self.run_id)
        except (LockHeld, JournalError) as exc:
            raise StartRefused(str(exc)) from exc
        try:
            self._start_locked()
        except StartRefused:
            if not self.started:
                self.journal.release_lock(self.run_id)
            raise

    def _start_locked(self) -> None:
        now = self.clock.now()
        try:
            records = self.journal.read()
            led = self.journal.ledger()
        except JournalError as exc:
            raise StartRefused(f"journal unreadable: {exc}") from exc
        scope = self.cfg.scope
        if not records:
            if not self.cfg.initialize:
                raise StartRefused("journal is empty and this run is not the first initialisation")
            self._check_fresh_account()
            try:
                self.journal.register_init(scope.journal_id)  # one initialisation per journal id in this root
                self.journal.append(JOURNAL_INIT, now, journal_id=scope.journal_id, market=scope.market,
                                    candidate=scope.candidate, start_cash=scope.start_cash_krw)
            except JournalError as exc:
                raise StartRefused(f"journal not writable: {exc}") from exc
            led = self.journal.ledger()
        else:
            if self.cfg.initialize:
                raise StartRefused("initialisation requested but the journal already exists")
            if (led.journal_id != scope.journal_id or led.market != scope.market
                    or led.candidate != scope.candidate):
                raise StartRefused("journal id, market or candidate differs from the approved journal")
            if led.start_cash != scope.start_cash_krw:
                raise StartRefused("journal start cash differs from the run")
        restore = [f"unreleased_halt: {r}" for r in led.halts]
        restore += [f"unclean_previous_run: {r}" for r in led.unclean_runs]
        self._errors = led.errors
        self._err = {e: led.errors for e in _ENDPOINTS}
        self._check_records(led)
        try:
            self.journal.append(RUN_STARTED, now, run_id=self.run_id)  # doubles as the write check
        except JournalError as exc:
            raise StartRefused(f"journal not writable: {exc}") from exc
        self.started = True
        if restore:
            self.kill.restore_latched(restore)
        self._recover()

    def _check_records(self, led: Any) -> None:
        """Every recorded intent, completed ones too, is the decision it names (design 4.6)."""
        scope = self.cfg.scope
        for k, st in led.keys.items():
            if st.intent is None:
                continue
            try:
                i = intent_from_record(st.intent)
            except Exception as exc:  # noqa: BLE001
                raise StartRefused(f"journal intent {k} unreadable: {exc}") from exc
            if i.key != k or i.decision.candidate != scope.candidate or i.decision.market != scope.market:
                raise StartRefused(f"journal intent {k} does not match its key or the approved scope")

    def _adapter_result(self, endpoint: str, ok: bool) -> None:
        """Each endpoint counts its own consecutive failures; a success resets only that endpoint."""
        self._err[endpoint] = 0 if ok else self._err.get(endpoint, 0) + 1
        self._errors = max(self._err.values(), default=0)

    def _check_fresh_account(self) -> None:
        """First initialisation only on a dedicated account that is exactly the approved start: start cash,
        no BTC, no open order. A re-initialisation in another empty folder after trading therefore fails
        (checklist 13); on a shared account the journal's history cannot be proven new, so it is refused."""
        if not self.cfg.dedicated_account:
            raise StartRefused("first initialisation requires a dedicated account (history cannot be proven new)")
        try:
            bal = self.adapter.balances()
            open_orders = self.adapter.open_orders()
        except AdapterError as exc:
            raise StartRefused(f"cannot verify a fresh account: {exc}") from exc
        if bal.krw != self.cfg.scope.start_cash_krw or bal.btc != 0 or open_orders:
            raise StartRefused("account is not at the approved start (cash, no BTC, no open order)")

    def _recover(self) -> None:
        led = self.journal.ledger()
        for k, s in led.keys.items():
            if s.busy and s.intent is None:
                self._append(RELEASED_NOT_SUBMITTED, key=k, reasons=["restart_without_intent"])
        for k in led.open_keys():
            s = led.keys[k]
            assert s.intent is not None
            o = od.OrderState(intent_from_record(s.intent))
            if s.order_id is not None:
                o = od.submitted(o, s.order_id)
            else:
                o = od.unknown(o)  # INTENT without SUBMITTED: the request may have gone out
            if s.progress is not None:  # the last cumulative fill seen before the restart
                pr = s.progress
                o = replace(o, filled=Decimal(pr["filled"]), quote=Decimal(pr["quote"]), fee=Decimal(pr["fee"]),
                            worst_price=None if pr.get("worst_price") is None else Decimal(pr["worst_price"]),
                            best_price=None if pr.get("best_price") is None else Decimal(pr["best_price"]))
            if s.cancel_unconfirmed:
                self._cancel_unanswered.add(k)  # still UNKNOWN until terminal (design 4.4)
            self.orders[k] = o  # a cancel is sent again, but only after the exchange order is verified
            self._watch(k, cancel_now=True)
        led = self.journal.ledger()
        for k, s in led.keys.items():
            if s.terminal is not None and not s.released:
                self._release_after_terminal(k)
        rec = self._reconcile()
        if not rec.ok:
            self._trip(["reconcile_mismatch", *rec.reasons])

    # ---- submission ----------------------------------------------------------------------------
    def submit(self, decision: Decision) -> SubmitOutcome:
        if not self.started or self.stopped:
            raise InputError("the run is not started or has stopped")
        if not isinstance(decision, Decision):
            raise InputError("decision must be a Decision")
        key = decision_key(decision)
        scope = self.cfg.scope
        if decision.market != scope.market or decision.candidate != scope.candidate:
            return SubmitOutcome("refused", key, ("decision_outside_run_scope",))
        if self.kill.latched:
            return SubmitOutcome("refused", key, ("halted", *self.kill.reasons))
        led = self.journal.ledger()
        if key in led.keys:
            return SubmitOutcome("refused", key, ("duplicate_decision",))
        if led.busy_keys():
            return SubmitOutcome("refused", key, ("market_busy",))
        rec = self._reconcile()
        if not rec.ok:
            self._trip(["reconcile_mismatch", *rec.reasons])
            return SubmitOutcome("refused", key, ("reconcile_mismatch", *rec.reasons))
        now = self.clock.now()
        state = led.state()
        res = size_intent(decision, state, self.cfg.sizing, now)
        if res.intent is None:
            return SubmitOutcome("no_intent", key, (res.reason or "",))
        intent = res.intent
        day = require_aware(now, "now").date().isoformat()
        try:
            self.journal.append(RESERVED, now, key=key, side=intent.side, day=day,
                                worst_notional=intent.worst_notional,
                                worst_cost=intent.worst_cost if intent.side == BUY else Decimal(0),
                                state_version=state.version)
        except JournalError as exc:
            self._trip([f"journal_write_failed: {exc}"])
            return SubmitOutcome("blocked", key, ("journal_write_failed",))
        try:  # between RESERVED and INTENT nothing can be sent: any failure releases and trips
            led = self.journal.ledger()
            own = led.state(exclude_key=key)
            usage = led.usage(day, exclude_key=key)
            if own != state:  # checklist 12: own reservation is the only expected change
                return self._release_not_submitted(key, ["state_changed_after_reservation"])
            reasons = self._evaluate(SUBMIT, decision.price_time)
            if reasons:
                out = self._release_not_submitted(key, reasons)
                self._trip(reasons)
                return out
            violations = check(intent, own, usage, scope.limits, self.cfg.sizing, self.cfg.fee)
            if violations:
                return self._release_not_submitted(key, violations)
            led2 = self.journal.ledger()  # checklist 12: validated again immediately before the intent
            if led2.state(exclude_key=key) != own or led2.usage(day, exclude_key=key) != usage:
                return self._release_not_submitted(key, ["state_changed_before_intent"])
        except RunStopped:
            raise
        except Exception as exc:  # noqa: BLE001
            out = self._release_not_submitted(key, [f"pre_submit_failed: {type(exc).__name__}"])
            self._trip([f"pre_submit_failed: {type(exc).__name__}"])
            return out
        try:
            rec_i = self.journal.append(INTENT, self.clock.now(), **intent_record(intent))
            sent = intent_from_record(rec_i.payload)
        except Exception as exc:  # noqa: BLE001 - journal or clock failure; the INTENT may exist
            out = self._release_not_submitted(key, [f"intent_record_failed: {type(exc).__name__}"])
            self._trip(["intent_record_failed"])
            return out
        if self.journal.lock_owner() != self.run_id:  # a superseded run never places (R3)
            self.stopped = True
            self._retry_cancel_by_key(key)
            raise RunStopped("the market lock is no longer held by this run; nothing was placed")
        order = od.OrderState(sent)
        self.orders[key] = order
        try:
            oid = self.adapter.place_limit(sent)
        except AdapterRejected as exc:
            if not exc.duplicate:
                self.orders[key] = od.rejected(order)
                return self._finalize(key, status_name="rejected")
            return self._submission_unknown(key, f"duplicate_refusal: {exc}")
        except (AdapterTimeout, AdapterError) as exc:
            return self._submission_unknown(key, f"{type(exc).__name__}: {exc}")
        except Exception as exc:  # noqa: BLE001 - anything else: the request may have gone out
            return self._submission_unknown(key, f"{type(exc).__name__}: {exc}")
        self.orders[key] = od.submitted(order, oid)  # memory first: a failed record must not lose the id
        self._append(SUBMITTED, key=key, order_id=oid)
        return self._watch(key)

    def _submission_unknown(self, key: str, why: str) -> SubmitOutcome:
        self.orders[key] = od.unknown(self.orders[key])
        self._append(SUBMIT_UNKNOWN, key=key, why=why)
        return self._watch(key)

    def _release_not_submitted(self, key: str, reasons: list[str]) -> SubmitOutcome:
        try:
            self.journal.append(RELEASED_NOT_SUBMITTED, self.clock.now(), key=key, reasons=list(reasons))
        except Exception as exc:  # noqa: BLE001 - journal or clock failure
            self._trip([f"journal_write_failed: {exc}"])
            return SubmitOutcome("blocked", key, tuple(reasons))
        return SubmitOutcome("released_not_submitted", key, tuple(reasons))

    # ---- watching an open order ----------------------------------------------------------------
    def _query(self, o: od.OrderState) -> ExchangeOrder | None:
        """The order as the exchange reports it; None when it was not found or the query failed."""
        try:
            if o.order_id is not None:
                snap = self.adapter.get_order(order_id=o.order_id)
            else:
                snap = self.adapter.get_order(client_key=o.intent.key)
        except AdapterError:
            self._adapter_result("order", False)
            snap = None
        else:
            self._adapter_result("order", True)
        if snap is None:
            # the order lookup may be inconclusive while the open-order list still shows the order and its fills
            try:
                listed = self.adapter.open_orders()
            except AdapterError:
                self._adapter_result("list", False)
                return None
            self._adapter_result("list", True)
            for x in listed:
                if (o.order_id is not None and x.order_id == o.order_id) or (
                        o.order_id is None and x.client_key == o.intent.key):
                    return x
        return snap

    def _request_cancel(self, key: str) -> None:
        """Cancel by order id, only for an order verified against its intent in this run (design 4.5).
        A cancel without an answer is UNKNOWN at once: recorded, tripped, retried on the next poll."""
        o = self.orders[key]
        if o.terminal or o.order_id is None or key not in self._verified:
            return
        if o.cancel_requested and key not in self._cancel_unconfirmed:
            return
        try:
            self.adapter.cancel(o.order_id)
        except AdapterError:
            self._cancel_unconfirmed.add(key)
            self._cancel_unanswered.add(key)
            self._append(CANCEL_REQUESTED, key=key, confirmed=False)
            self._trip([f"cancel_unconfirmed: {key}"])
            return
        self._cancel_unconfirmed.discard(key)
        if not o.cancel_requested:
            self.orders[key] = od.cancel_pending(o)
        self._append(CANCEL_REQUESTED, key=key, confirmed=True)

    def _cancel_matching(self, keys: set[str]) -> int:
        """Cancel, by order id, every open exchange order whose client key is one of `keys` AND whose side,
        quantity and limit price are that key's intent. An order that carries the key but differs is never
        cancelled (it may be another execution's); reconciliation reports it (design 4.5)."""
        intents: dict[str, OrderIntent] = {k: o.intent for k, o in self.orders.items() if k in keys}
        try:
            for k, s in self.journal.ledger().keys.items():
                if k in keys and k not in intents and s.intent is not None:
                    intents[k] = intent_from_record(s.intent)
        except Exception:  # noqa: BLE001 - the journal may be the failing part
            pass
        n = 0
        done: set[str] = set()
        for k in sorted(keys):  # verified order ids first: no listing needed (design 4.7 cancel first)
            known = self.orders.get(k)
            if known is None or known.terminal or known.order_id is None or k not in self._verified:
                continue
            done.add(known.order_id)
            if self._cancel_one(k, known.order_id):
                n += 1
        for x in self.adapter.open_orders():
            if x.order_id in done:
                continue
            i = intents.get(x.client_key or "")
            if i is None or (x.side, x.quantity, x.limit_price) != (i.side, i.quantity, i.limit_price):
                continue
            known = self.orders.get(i.key)
            if known is not None and known.order_id is not None and x.order_id != known.order_id:
                continue
            if self._cancel_one(i.key, x.order_id):
                n += 1
        return n

    def _cancel_one(self, key: str, order_id: str) -> bool:
        """An emergency or retry cancel; an unanswered one stays UNKNOWN (sticky, recorded when possible)."""
        try:
            self.adapter.cancel(order_id)
            return True
        except Exception:  # noqa: BLE001
            self._cancel_unconfirmed.add(key)
            self._cancel_unanswered.add(key)
            try:
                self.journal.append(CANCEL_REQUESTED, self.clock.now(), key=key, confirmed=False)
            except Exception:  # noqa: BLE001 - the journal may be the failing part; memory keeps it
                pass
            return False

    def _retry_cancel_by_key(self, key: str) -> None:
        try:
            self._cancel_matching({key})
        except Exception:  # noqa: BLE001 - best effort; the market stays blocked and latched
            pass

    def _watch(self, key: str, cancel_now: bool = False) -> SubmitOutcome:
        st = _WatchState(cancel_now)
        polls = 0
        while True:
            polls += 1
            try:
                out = self._watch_step(key, st)
            except RunStopped:
                raise
            except Exception as exc:  # noqa: BLE001 - clock, adapter or bookkeeping failure: trip, keep cancelling
                self._trip([f"watch_failed: {type(exc).__name__}"])
                self._retry_cancel_by_key(key)
                out = None
            if out is not None:
                return out
            # past max_watch_polls the run trips but keeps watching (late fills, loss stops, cancel retries)
            # while the exchange still answers; it gives up only after max_watch_polls polls in a row without
            # any answer, when there is nothing left to observe (design 4.7)
            if polls == self.cfg.max_watch_polls:
                self._trip([f"watch_exhausted: {key}"])
            if self._silent_polls >= self.cfg.max_watch_polls or polls >= self.cfg.max_watch_total_polls:
                # backstop only: the intent stays open in the journal; resolve_open() or the next start
                # resumes watching it, and the market stays latched and busy until it is confirmed terminal
                self._trip([f"watch_stopped_open: {key}"])
                return SubmitOutcome("blocked", key, ("not_confirmed_terminal",), self.orders[key])
            try:
                self.clock.sleep(self.cfg.kill_poll_s)
            except Exception as exc:  # noqa: BLE001
                self._trip([f"watch_failed: sleep: {type(exc).__name__}"])

    def _watch_step(self, key: str, st: _WatchState) -> SubmitOutcome | None:
        before = self.orders[key]
        snap = self._query(before)
        self._silent_polls = 0 if snap is not None else self._silent_polls + 1
        if snap is not None:
            try:
                o = od.apply_update(before, snap)
            except od.StateError as exc:
                # contradictory evidence: never confirmed terminal; keep cancelling and watching (design 4.4)
                self._verified.discard(key)  # contradictory identity evidence voids the earlier match
                if not st.broken:
                    st.broken = True
                    self._state_error = True
                    self._trip([f"order_state_error: {exc}"])
                self._retry_cancel_by_key(key)
                self._monitor_only()
                if snap.terminal:
                    return SubmitOutcome("blocked", key, ("order_state_error",), before)
                return None
            self._verified.add(key)
            self.orders[key] = o  # memory first (a failed record must not lose an observed fill)
            if before.order_id is None:
                self._append(SUBMITTED, key=key, order_id=snap.order_id)
                st.cancel_now = True  # an unanswered submission found open is cancelled (design 4.4)
            if not o.terminal and (o.filled, o.quote, o.fee, o.worst_price, o.best_price) != (
                    before.filled, before.quote, before.fee, before.worst_price, before.best_price):
                self._append(FILL_UPDATE, key=key, **_progress(o))
        elif st.broken:
            self._retry_cancel_by_key(key)
            self._monitor_only()
            return None
        reasons = self._evaluate(MONITOR)  # also on the terminal update (checklist 5, 6)
        if reasons:
            self._trip(reasons)
        o = self.orders[key]
        if o.terminal:
            self._cancel_unconfirmed.discard(key)
            self._cancel_unanswered.discard(key)
            return self._finalize(key)
        deadline = o.intent.created_at + timedelta(seconds=self.cfg.order_ttl_s)
        if st.cancel_now or self.kill.latched or self.clock.now() >= deadline:
            self._request_cancel(key)
        if o.order_id is None and snap is None:
            # UNKNOWN and not found: "not found" resolves nothing (design 4.4)
            self._trip([f"unresolved_unknown: {key}"])
            self._retry_cancel_by_key(key)
            return SubmitOutcome("blocked", key, ("unresolved_unknown",), o)
        return None

    def _monitor_only(self) -> None:
        """Kill evaluation while a contradictory order is being cancelled (design 4.7)."""
        reasons = self._evaluate(MONITOR)
        if reasons:
            self._trip(reasons)

    def resolve_open(self) -> list[SubmitOutcome]:
        """Try again to confirm every open intent (e.g. an UNKNOWN submission) terminal."""
        if self.stopped or not self.started:
            raise InputError("the run is not started or has stopped")
        out = []
        for k in self.journal.ledger().open_keys():
            out.append(self._watch(k, cancel_now=True))
        led = self.journal.ledger()
        for k, s in led.keys.items():
            if s.terminal is not None and not s.released:
                self._release_after_terminal(k)
        return out

    def _finalize(self, key: str, status_name: str = "terminal") -> SubmitOutcome:
        o = self.orders[key]
        self._append(TERMINAL, key=key, order_id=o.order_id or "", status=o.status,
                     filled=o.filled, quote=o.quote, fee=o.fee,
                     worst_price=None if o.worst_price is None else str(o.worst_price),
                     best_price=None if o.best_price is None else str(o.best_price))
        if self._release_after_terminal(key):
            return SubmitOutcome(status_name, key, (), o)
        return SubmitOutcome("blocked", key, ("reconcile_mismatch",), o)

    def _release_after_terminal(self, key: str) -> bool:
        rec = self._reconcile()
        if not rec.ok:
            self._trip(["reconcile_mismatch", *rec.reasons])
            return False
        self._append(RELEASED, key=key)
        return True

    # ---- reconciliation, evaluation, trip ------------------------------------------------------
    def _reconcile(self, monitoring: bool = False) -> Reconciliation:
        """Journal vs exchange. While monitoring, the open orders' cumulative fills are part of the
        expected balance and journal-open orders the exchange already reported terminal are expected
        to be missing from its open list."""
        led = self.journal.ledger()
        cash_d = btc_d = Decimal(0)
        closed: set[str] = set()
        if monitoring:
            for k in led.open_keys():
                o = self.orders.get(k)
                if o is None:
                    continue
                if o.terminal:
                    closed.add(k)
                c = EXACT  # exact: the ambient context must not round the expected balance
                if o.intent.side == BUY:
                    cash_d = c.subtract(c.subtract(cash_d, o.quote), o.fee)
                    btc_d = c.add(btc_d, o.filled)
                else:
                    cash_d = c.subtract(c.add(cash_d, o.quote), o.fee)
                    btc_d = c.subtract(btc_d, o.filled)
        try:
            open_orders = self.adapter.open_orders()
            balances = self.adapter.balances()
            trades = {}
            for s in led.keys.values():  # every confirmed order, released ones too (design 4.5)
                if s.terminal is not None and s.order_id:
                    trades[s.order_id] = self.adapter.trades(s.order_id)
        except AdapterError as exc:
            rec = Reconciliation((f"reconcile_unavailable: {type(exc).__name__}",), ())
        else:
            step = self.cfg.sizing.rules.qty_step.value  # type: ignore[union-attr]
            assert step is not None
            rec = reconcile(led, open_orders, balances, trades, step, self.cfg.dedicated_account,
                            cash_d, btc_d, frozenset(closed))
        self._reconcile_ok = rec.ok
        self.last_reconciliation = rec
        return rec

    def _evaluate(self, phase: str, decision_price_time: datetime | None = None) -> list[str]:
        try:
            return self._evaluate_inner(phase, decision_price_time)
        except Exception as exc:  # noqa: BLE001 - an evaluation that cannot run is a trip
            return [f"evaluation_failed: {type(exc).__name__}"]

    def _evaluate_inner(self, phase: str, decision_price_time: datetime | None) -> list[str]:
        now = self.clock.now()
        if phase == MONITOR:
            self._reconcile(monitoring=True)  # a new external order or balance change trips while open
        led = self.journal.ledger()
        state = led.state()
        fills = [o.open_fill() for k, o in self.orders.items() if k in led.open_keys() and o.filled > 0]
        mark = mark_time = None
        try:
            mark, mark_time = self.adapter.mark_price()
            self._adapter_result("mark", True)
        except AdapterError:
            self._adapter_result("mark", False)
        server = None
        try:
            server = self.adapter.server_time()
            self._adapter_result("server", True)
        except AdapterError:
            self._adapter_result("server", False)
        if self._errors != led.errors:
            self.journal.append(ERRORS, now, count=self._errors)
        equity = None
        if mark is not None and mark_time is not None:
            age = (require_aware(now, "now") - require_aware(mark_time, "mark_time")).total_seconds()
            if 0 - self.cfg.kill.max_clock_skew_s <= age < self.cfg.kill.mark_max_age_s:
                equity = provisional_equity(state, fills, mark)
        day = require_aware(now, "now").date().isoformat()
        day0 = led.day_start.get(day)
        peak = led.peak
        if equity is not None:
            if day0 is None:
                self.journal.append(DAY_START, now, day=day, equity=equity)
                day0 = equity
            if peak is None or equity > peak:
                self.journal.append(PEAK, now, equity=equity)
                peak = equity
        base = day0 if day0 is not None else (peak if peak is not None else Decimal(1))
        unknown = (any(s.unknown or s.cancel_unconfirmed for s in led.keys.values() if s.open)
                   or bool(self._cancel_unanswered))
        inputs = KillInputs(phase, now, state, fills, mark, mark_time, base, peak if peak is not None else base,
                            self._errors, self._reconcile_ok, self._state_error, unknown, server,
                            decision_price_time)
        return evaluate(self.cfg.kill, inputs)

    def _cancel_strategy_orders(self) -> None:
        """Kill step 2. Works without the journal (it may be the failing part): the in-memory open orders
        plus whatever the journal still lists. Nothing is marked as cancel-requested here; the watch loop
        keeps cancelling each verified order by id until it is confirmed terminal."""
        keys = {k for k, o in self.orders.items() if not o.terminal}
        try:
            keys |= set(self.journal.ledger().open_keys())
        except JournalError:
            pass
        self._cancel_matching(keys)

    def _record_halt(self, reasons: list[str]) -> None:
        self.journal.append(HALT, self.clock.now(), reasons=list(reasons))

    def _trip(self, reasons: list[str]) -> None:
        outcome = self.kill.trip(reasons)
        if outcome.stop_required:
            self.stopped = True
            raise RunStopped(f"halt record not written: {outcome.errors}")

    def _append(self, type_: str, **fields: Any) -> None:
        """A record after submission: any failure (journal or clock) stops the run after the kill steps."""
        try:
            self.journal.append(type_, self.clock.now(), **fields)
        except Exception as exc:  # noqa: BLE001
            self.stopped = True
            try:
                self._trip([f"journal_write_failed: {type_}: {type(exc).__name__}"])
            finally:
                pass
            raise RunStopped(f"journal write failed: {type_}") from exc

    # ---- human reset and clean exit ------------------------------------------------------------
    def reset(self, confirm: str) -> None:
        """Human release: all strategy orders confirmed terminal, reconciliation passes, then HALT_RELEASED.
        Only the run that holds the market lock (checked against the lock file) can reset."""
        if confirm != "RESET":
            raise InputError("reset requires confirm='RESET'")
        if self.stopped or not self.started or self.journal.lock_owner() != self.run_id:
            raise InputError("reset needs a started run that holds the market lock")
        led = self.journal.ledger()
        if led.open_keys():
            raise InputError("reset refused: open or UNKNOWN strategy orders are not confirmed terminal")
        rec = self._reconcile()
        if not rec.ok:
            self._trip(["reconcile_mismatch", *rec.reasons])  # every mismatch is a halt (design 4.5)
            raise InputError(f"reset refused: reconciliation has not passed: {rec.reasons}")
        for k, s in led.keys.items():
            if s.terminal is not None and not s.released:
                self.journal.append(RELEASED, self.clock.now(), key=k)
        self.journal.append(HALT_RELEASED, self.clock.now(), run_id=self.run_id)
        self.kill.reset("RESET", orders_terminal=True, reconcile_ok=True)
        self._state_error = False

    def close(self) -> bool:
        """Clean exit: no open or busy strategy order and a passing reconciliation. Returns whether it was written.
        The run can no longer submit from the moment the clean-exit record is attempted, whatever happens."""
        if self.stopped or not self.started:
            return False
        led = self.journal.ledger()
        if led.open_keys() or led.busy_keys():
            return False
        rec = self._reconcile()
        if not rec.ok:
            self._trip(["reconcile_mismatch", *rec.reasons])  # every mismatch is a halt (design 4.5)
            return False
        self.started = False
        self.stopped = True
        self.journal.append(RUN_CLEAN_EXIT, self.clock.now(), run_id=self.run_id)
        self.journal.release_lock(self.run_id)
        return True


_ENDPOINTS = ("order", "list", "mark", "server")


@dataclass
class _WatchState:
    cancel_now: bool
    broken: bool = False


def _progress(o: od.OrderState) -> dict[str, Any]:
    return dict(order_id=o.order_id, filled=o.filled, quote=o.quote, fee=o.fee,
                worst_price=None if o.worst_price is None else str(o.worst_price),
                best_price=None if o.best_price is None else str(o.best_price))
