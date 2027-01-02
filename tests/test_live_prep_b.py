"""LIVE-PREP-01 PR B: mock execution (docs/live_execution_upbit_design.md 4.2-4.9, 7, 7.1).

Everything runs on `MockUpbitAdapter` and a temporary journal. No network, no key, no real order.
Checklist numbers (design 7.1) are in the test docstrings.
"""

from __future__ import annotations

import ast
import json
import os
import socket
from decimal import Decimal as D
from pathlib import Path

import pytest

from live_b_helpers import FEE, PRICE, T0, Env, decision, limits, run_config
from moneylab.backtest.order_rules import InputError
from moneylab.live import intent as it
from moneylab.live import orders as od
from moneylab.live.adapter import (
    DUPLICATE_REJECT,
    HIDE,
    REJECT,
    TIMEOUT_ACCEPTED,
    TIMEOUT_LATE,
    TIMEOUT_LOST,
    ExchangeOrder,
    Balances,
)
from moneylab.live.journal import (
    HALT,
    HALT_RELEASED,
    RELEASED,
    RELEASED_NOT_SUBMITTED,
    RESERVED,
    RUN_CLEAN_EXIT,
    RUN_STARTED,
    Journal,
    JournalError,
    derive,
)
from moneylab.live.reconcile import JOURNAL_ONLY, reconcile
from moneylab.live.runner import LiveRunner, RunStopped, StartRefused

Q = D("0.0014")  # the 50% buy from 300,000 KRW at 100,000,000 (limit 100,100,000)
LIMIT = D("100100000")
SRC = Path(__file__).resolve().parents[1] / "src" / "moneylab" / "live"


def types(env: Env) -> list[str]:
    return [r.type for r in env.journal().read()]


def key_of(d: it.Decision) -> str:
    return it.decision_key(d)


@pytest.fixture
def env(tmp_path: Path) -> Env:
    e = Env(tmp_path)
    e.runner.start()
    return e


def fill_on_query(env: Env, key: str, *steps: tuple[D, D] | None) -> None:
    """One mock action per get_order call: a fill (qty, price) or nothing (None)."""
    actions = []
    for s in steps:
        if s is None:
            actions.append(lambda m: None)
        else:
            q, p = s
            actions.append(lambda m, q=q, p=p: m.fill(key, q, p))
    env.adapter.on_query = actions


# --- normal path -------------------------------------------------------------------------------


def test_full_fill_buy_updates_the_strategy_balance_once(env: Env) -> None:
    """Checklist 6, 12: no recomputation on an uncontested submission; the fill enters the balance once."""
    d = decision()
    fill_on_query(env, key_of(d), (Q, PRICE))
    out = env.runner.submit(d)
    assert out.status == "terminal" and out.order is not None and out.order.status == od.FILLED
    led = env.journal().ledger()
    assert led.cash == D(300000) - Q * PRICE - Q * PRICE * FEE and led.btc == Q
    assert types(env).count(RESERVED) == 1 and RELEASED in types(env)
    assert led.busy_keys() == [] and led.open_keys() == []
    assert env.runner.close() is True
    assert types(env)[-1] == RUN_CLEAN_EXIT and not env.journal().lock_path.exists()


def test_partial_fills_accumulate_and_ttl_cancel_keeps_late_fills(env: Env) -> None:
    """Design 4.4: partial fills accumulate; at the TTL the rest is cancelled; a late fill during
    CANCEL_PENDING is counted; the order is open exposure until terminal confirmation."""
    d = decision()
    k = key_of(d)
    env.adapter.hold_cancels = True
    steps = [(D("0.0004"), PRICE)] + [None] * 59 + [(D("0.0003"), PRICE)]
    fill_on_query(env, k, *steps)
    env.adapter.on_query.append(lambda m: m.release_cancels())
    env.adapter.on_query = [lambda m, a=a: (env.keep_mark_fresh(), a(m)) for a in env.adapter.on_query]
    out = env.runner.submit(d)
    assert out.status == "terminal" and out.order is not None
    assert out.order.status == od.CANCELLED and out.order.filled == D("0.0007")
    assert env.journal().ledger().btc == D("0.0007")
    assert ("cancel", env.adapter.order_id_for(k)) in env.adapter.calls
    assert "CANCEL_REQUESTED" in types(env)


def test_apply_update_rejects_impossible_histories() -> None:
    intent = _any_intent()
    o = od.submitted(od.OrderState(intent), "x")
    snap = ExchangeOrder("x", intent.key, intent.side, intent.quantity, intent.limit_price, "open",
                         D("0.0005"), D("0.0005") * PRICE, D(25), PRICE, PRICE)
    o = od.apply_update(o, snap)
    assert o.status == od.PARTIAL
    with pytest.raises(od.StateError):  # cumulative fill goes down
        od.apply_update(o, ExchangeOrder("x", intent.key, intent.side, intent.quantity, intent.limit_price, "open",
                                         D("0.0004"), D("0.0004") * PRICE, D(20), PRICE, PRICE))
    with pytest.raises(od.StateError):  # beyond the order quantity
        od.apply_update(o, ExchangeOrder("x", intent.key, intent.side, intent.quantity, intent.limit_price, "open",
                                         D("0.0015"), D("0.0015") * PRICE, D(75), PRICE, PRICE))


def _any_intent() -> it.OrderIntent:
    res = it.size_intent(decision(), it.StrategyState(D(300000), D(0), D(0), 0), run_config().sizing, T0)
    assert res.intent is not None
    return res.intent


def test_explicit_rejection_is_terminal_and_releases(env: Env) -> None:
    env.adapter.place_script = [REJECT]
    out = env.runner.submit(decision())
    assert out.status == "rejected" and not env.runner.kill.latched
    led = env.journal().ledger()
    assert led.busy_keys() == [] and led.cash == D(300000)


# --- duplicate prevention, lock, reservations ----------------------------------------------------


def test_second_run_of_the_same_decision_is_refused_even_after_balances_change(env: Env) -> None:
    """Checklist 2."""
    d = decision()
    fill_on_query(env, key_of(d), (Q, PRICE))
    assert env.runner.submit(d).status == "terminal"
    v = env.journal().ledger().version
    again = decision(version=v)  # same logical decision, new balance state
    assert key_of(again) == key_of(d)
    out = env.runner.submit(again)
    assert out.status == "refused" and out.reasons == ("duplicate_decision",)
    assert [c for c in env.adapter.calls if c[0] == "place_limit"] == [("place_limit", key_of(d))]


def test_a_held_lock_blocks_a_second_run(env: Env) -> None:
    other = env.new_runner()
    with pytest.raises(StartRefused, match="lock held"):
        other.start()


def test_refusals_before_the_intent_release_the_reservation(tmp_path: Path) -> None:
    """Checklist 3: a final-check refusal writes RELEASED_NOT_SUBMITTED; no order is placed."""
    env = Env(tmp_path, lim=limits(max_order_krw=D(100000)))
    env.runner.start()
    out = env.runner.submit(decision())
    assert out.status == "released_not_submitted" and "max_order_krw" in out.reasons
    assert types(env)[-1] == RELEASED_NOT_SUBMITTED and env.journal().ledger().busy_keys() == []
    assert not [c for c in env.adapter.calls if c[0] == "place_limit"]


def test_kill_at_submit_releases_and_latches(tmp_path: Path) -> None:
    """Checklist 3, 5: the submit-time evaluation refuses, releases and latches."""
    flag = tmp_path / "KILL"
    e = Env(tmp_path, kill_flag=flag)
    e.runner.start()
    flag.write_text("stop", encoding="utf-8")
    out = e.runner.submit(decision())
    assert out.status == "released_not_submitted" and any("manual_kill_flag" in r for r in out.reasons)
    assert e.runner.kill.latched and HALT in types(e)
    assert not [c for c in e.adapter.calls if c[0] == "place_limit"]


def test_reservations_count_in_the_daily_usage() -> None:
    """Design 4.2: usage = confirmed fills + unreleased reservations; a released one does not count."""
    from moneylab.live.journal import Record

    recs = [Record(1, "JOURNAL_INIT", {"journal_id": "j", "market": "KRW-BTC", "candidate": "B", "start_cash": "300000"}),
            Record(2, RESERVED, {"key": "a" * 32, "side": "BUY", "day": "2027-01-05", "at": T0.isoformat(), "worst_notional": "140140",
                                 "worst_cost": "140210.07"}),
            Record(3, RESERVED, {"key": "b" * 32, "side": "BUY", "day": "2027-01-05", "at": T0.isoformat(), "worst_notional": "50000",
                                 "worst_cost": "50025"}),
            Record(4, RELEASED_NOT_SUBMITTED, {"key": "b" * 32, "reasons": ["x"]})]
    led = derive(recs)
    u = led.usage("2027-01-05")
    assert u.buy_reserved_krw == D(140140) and u.orders == 1
    assert led.state().reserved_buy == D("140210.07")
    assert led.state(exclude_key="a" * 32).version == led.version - 1


def test_expected_version_mismatch_after_reservation_releases(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """Checklist 12: a state change other than the own reservation refuses the intent; exactly one
    reservation existed and it is released."""
    j = env.runner.journal
    real = j.ledger

    def bumped() -> object:
        led = real()
        if RESERVED in [r.type for r in j.read()]:
            led.cash = led.cash - 1
        return led

    monkeypatch.setattr(j, "ledger", bumped)
    out = env.runner.submit(decision())
    assert out.status == "released_not_submitted" and out.reasons == ("state_changed_after_reservation",)
    assert types(env).count(RESERVED) == 1 and real().busy_keys() == []


def test_competing_decision_made_from_an_older_state_is_stale(env: Env) -> None:
    """Checklist 1, 11: a second decision made before the first one's fill must be re-decided."""
    d1 = decision()
    fill_on_query(env, key_of(d1), (Q, PRICE))
    env.runner.submit(d1)
    d2 = decision(kind=it.SELL, w="0.2", record_date="2027-01-06")  # made at version 0
    out = env.runner.submit(d2)
    assert out.status == "no_intent" and out.reasons == (it.NO_INTENT_STALE,)
    assert types(env).count(RESERVED) == 1


# --- UNKNOWN -----------------------------------------------------------------------------------


def test_lost_submission_stays_unknown_and_blocks_even_after_not_found_and_reset(env: Env) -> None:
    """Checklist 4: "not found" and a human reset do not resolve an unanswered submission."""
    env.adapter.place_script = [TIMEOUT_LOST]
    d = decision()
    out = env.runner.submit(d)
    assert out.status == "blocked" and "unresolved_unknown" in out.reasons
    assert env.runner.kill.latched
    assert env.runner.resolve_open()[0].status == "blocked"
    with pytest.raises(InputError, match="UNKNOWN"):
        env.runner.reset("RESET")
    nxt = env.runner.submit(decision(record_date="2027-01-06"))
    assert nxt.status == "refused"
    assert env.journal().ledger().open_keys() == [key_of(d)]


def test_late_arrival_is_found_later_and_then_confirmed(env: Env) -> None:
    """The reason "not found" is not enough: the request arrives after the first query. An inconclusive lookup
    falls back to the open-order list (R3), which finds it, verifies it and cancels it."""
    env.adapter.place_script = [TIMEOUT_LATE]
    env.adapter.query_script = [HIDE]
    d = decision()
    out = env.runner.submit(d)
    assert out.status == "terminal" and out.order is not None and out.order.status == od.CANCELLED
    assert "SUBMIT_UNKNOWN" in types(env) and "SUBMITTED" in types(env)
    env.runner.reset("RESET")
    assert not env.runner.kill.latched and HALT_RELEASED in types(env)


def test_duplicate_id_refusal_alone_does_not_resolve_unknown(env: Env) -> None:
    """Checklist 4: a duplicate-id refusal is not evidence that no order exists."""
    env.adapter.place_script = [DUPLICATE_REJECT]
    out = env.runner.submit(decision())
    assert out.status == "blocked" and env.journal().ledger().open_keys() == [key_of(decision())]
    assert sum(1 for c in env.adapter.calls if c[0] == "place_limit") == 1  # never resubmitted


def test_timeout_but_accepted_is_found_and_watched(env: Env) -> None:
    env.adapter.place_script = [TIMEOUT_ACCEPTED]
    d = decision()
    fill_on_query(env, key_of(d), (Q, PRICE))
    out = env.runner.submit(d)
    assert out.status == "terminal" and not env.runner.kill.latched


# --- kill during the watch -----------------------------------------------------------------------


def test_manual_flag_during_partial_fill_cancels_at_once_and_counts_late_fills(tmp_path: Path) -> None:
    """Checklist 5, 7: the next watch evaluation trips, cancels the strategy order first, writes the
    halt; an external order is left alone; a fill after the cancel request is still counted."""
    flag = tmp_path / "KILL"
    e = Env(tmp_path, kill_flag=flag)
    e.runner.start()
    d = decision()
    k = key_of(d)
    e.adapter.hold_cancels = True

    def step1(m: object) -> None:
        e.adapter.fill(k, D("0.0004"), PRICE)
        flag.write_text("stop", encoding="utf-8")

    def step2(m: object) -> None:
        e.adapter.fill(k, D("0.0002"), PRICE)  # late fill after the cancel request
        e.adapter.release_cancels()

    e.adapter.on_query = [step1, step2]
    out = e.runner.submit(d)
    assert e.runner.kill.latched and out.order is not None
    assert out.order.status == od.CANCELLED and out.order.filled == D("0.0006")
    calls = [c[0] for c in e.adapter.calls]
    assert "cancel" in calls
    assert HALT in types(e) and e.clock.slept < e.runner.cfg.order_ttl_s
    assert e.journal().ledger().btc == D("0.0006")


def test_external_orders_are_reported_and_never_cancelled(env: Env) -> None:
    ext = env.adapter.add_external_order(None)
    out = env.runner.submit(decision())
    assert out.status == "refused" and any("external_order" in r for r in out.reasons)
    assert env.runner.kill.latched
    assert ("cancel", ext) not in env.adapter.calls
    assert ext in [o.order_id for o in env.adapter.open_orders()]


def test_evaluation_failure_while_watching_trips(env: Env) -> None:
    """Checklist 5: no mark price during the watch counts as a trip."""
    d = decision()

    def drop_mark(m: object) -> None:
        env.adapter.mark = None

    env.adapter.on_query = [drop_mark, lambda m: env.adapter.fill_rest(key_of(d), PRICE)]
    env.runner.submit(d)
    assert env.runner.kill.latched and any("mark_unavailable" in r for r in env.runner.kill.reasons)


def test_provisional_daily_loss_trips_while_a_buy_is_partly_filled(env: Env) -> None:
    """Checklist 6: partial buy, then the mark falls: the provisional equity trips the daily stop.
    After terminal confirmation the fill is in the balance exactly once."""
    assert env.runner.submit(decision(kind=it.NO_ORDER)).status == "no_intent"
    d = decision()
    k = key_of(d)

    def crash(m: object) -> None:  # 0.0010 of 0.0014 filled, then the mark falls 40%
        env.adapter.fill(k, D("0.0010"), PRICE)
        env.adapter.mark = (D("60000000"), env.clock.now())

    env.adapter.on_query = [crash]
    out = env.runner.submit(d)
    assert env.runner.kill.latched and any(r.startswith("daily_loss") for r in env.runner.kill.reasons)
    assert out.order is not None and out.order.terminal and out.order.filled == D("0.0010")
    led = env.journal().ledger()
    assert led.btc == D("0.0010")
    assert led.cash == D(300000) - D("0.0010") * PRICE * (1 + FEE)


def test_stale_mark_while_watching_trips(env: Env) -> None:
    d = decision()

    def age(m: object) -> None:
        env.adapter.mark = (PRICE, env.clock.now() - __import__("datetime").timedelta(seconds=31))

    env.adapter.on_query = [age, lambda m: env.adapter.fill_rest(key_of(d), PRICE)]
    env.runner.submit(d)
    assert any(r.startswith("mark_stale") for r in env.runner.kill.reasons)


# --- reconciliation ----------------------------------------------------------------------------


def test_balance_and_fee_mismatches_trip(tmp_path: Path) -> None:
    e = Env(tmp_path)
    e.runner.start()
    e.adapter.shift_balances(krw=D(-10))
    out = e.runner.submit(decision())
    assert out.status == "refused" and any("balance_mismatch" in r for r in out.reasons) and e.runner.kill.latched

    e2 = Env(tmp_path / "b")
    e2.runner.start()
    e2.adapter.trade_fee_skew = D("0.01")
    d = decision()
    fill_on_query(e2, key_of(d), (Q, PRICE))
    out2 = e2.runner.submit(d)
    assert out2.status == "blocked" and e2.runner.kill.latched
    assert any("fee_mismatch" in r for r in e2.runner.kill.reasons)
    assert e2.journal().ledger().busy_keys() == [key_of(d)]  # reservation kept until a passing reconcile


def test_reconcile_reports_all_four_kinds() -> None:
    """Design 4.5: exchange-only (external and key-format), journal-only open, balance, fee."""
    from moneylab.live.journal import Record
    from moneylab.live.runner import intent_record

    intent = _intent_for_tests()
    k = intent.key
    recs = [Record(1, "JOURNAL_INIT", {"journal_id": "j", "market": "KRW-BTC", "candidate": "B", "start_cash": "300000"}),
            Record(2, RESERVED, {"key": k, "side": "BUY", "day": "2027-01-05", "at": T0.isoformat(), "worst_notional": "1000",
                                 "worst_cost": "1000.5"}),
            Record(3, "INTENT", intent_record(intent))]
    led = derive(recs)
    ext = ExchangeOrder("e1", None, "BUY", D("0.001"), D(1000), "open", D(0), D(0), D(0), None, None)
    stray = ExchangeOrder("e2", "d" * 32, "BUY", D("0.001"), D(1000), "open", D(0), D(0), D(0), None, None)
    r = reconcile(led, [ext, stray], Balances(D(299000), D(0)), {}, D("0.0001"), False)
    text = " ".join(r.reasons)
    assert "external_order: e1" in text and "unknown_strategy_order: e2" in text
    assert JOURNAL_ONLY in text and "balance_mismatch" in text
    assert r.external_orders == ("e1",)
    # dedicated account: more on the exchange is also a mismatch
    r2 = reconcile(derive(recs[:1]), [], Balances(D(300002), D(0)), {}, D("0.0001"), True)
    assert not r2.ok


# --- restart and recovery ----------------------------------------------------------------------


def _crash(env: Env) -> None:
    """The process dies: no clean exit, the lock stays; a human checks and removes the lock."""
    os.unlink(env.journal().lock_path)


def test_unclean_previous_run_starts_latched_and_releases_orphan_reservation(env: Env) -> None:
    """Checklist 3, 8: a reservation without an intent is released on restart; no clean exit -> latched."""
    j = env.runner.journal
    j.append(RESERVED, T0, key="e" * 32, side="BUY", day="2027-01-05", worst_notional=D(1000), worst_cost=D("1000.5"),
             state_version=0)
    _crash(env)
    r2 = env.new_runner()
    r2.start()
    assert r2.kill.latched and any("unclean_previous_run" in x for x in r2.kill.reasons)
    led = env.journal().ledger()
    assert led.busy_keys() == [] and types(env)[-1] in (RELEASED_NOT_SUBMITTED, RUN_STARTED)
    assert RELEASED_NOT_SUBMITTED in types(env)
    r2.reset("RESET")
    assert r2.close()
    r3 = env.new_runner()
    r3.start()
    assert not r3.kill.latched  # the reset released the earlier unclean run


def test_restart_recovers_an_open_order_and_restores_day_start_and_peak(env: Env) -> None:
    """Design 4.6: an INTENT without terminal is confirmed through the exchange before new decisions."""
    d = decision()
    env.adapter.place_script = [TIMEOUT_ACCEPTED]
    env.adapter.query_script = [HIDE]
    env.runner.submit(d)  # blocked: not found on the first query
    day_start = env.journal().ledger().day_start
    assert day_start
    _crash(env)
    r2 = env.new_runner()
    env.keep_mark_fresh()
    r2.start()
    led = env.journal().ledger()
    assert led.open_keys() == [] and led.busy_keys() == []  # found, cancelled, confirmed, released
    assert led.day_start == day_start and led.peak is not None
    assert r2.kill.latched  # unreleased halt from the first run


def test_halt_record_failure_stops_the_run_but_the_cancel_went_out(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """Checklist 7, 8: cancel first; a failed halt record stops the run; restart is blocked while the
    journal is not writable, and starts latched once it is (no clean exit)."""
    d = decision()
    env.adapter.hold_cancels = True
    j = env.runner.journal
    real_write = j._write

    def failing(path: Path, data: bytes) -> None:
        if b'"type": "HALT"' in data or b'"type": "RUN_STARTED"' in data:
            raise OSError("disk full")
        real_write(path, data)

    def step(m: object) -> None:
        env.adapter.fill(key_of(d), D("0.0004"), PRICE)
        env.adapter.mark = None  # evaluation fails -> trip

    env.adapter.on_query = [step]
    monkeypatch.setattr(j, "_write", failing)
    with pytest.raises(RunStopped):
        env.runner.submit(d)
    assert any(c[0] == "cancel" for c in env.adapter.calls)
    assert env.runner.stopped and env.journal().lock_path.exists()
    assert env.runner.close() is False
    _crash(env)
    r2 = env.new_runner()
    monkeypatch.setattr(Journal, "_write", lambda self, p, data: failing(p, data))
    with pytest.raises(StartRefused, match="not writable"):
        r2.start()
    monkeypatch.undo()
    env.adapter.release_cancels()
    env.adapter.mark = (PRICE, env.clock.now())
    r3 = env.new_runner()
    r3.start()
    assert r3.kill.latched and any("unclean_previous_run" in x for x in r3.kill.reasons)


# --- journal continuity and corruption ---------------------------------------------------------


def test_journal_continuity(tmp_path: Path) -> None:
    """Checklist 13: empty journal without an explicit initialisation, a different journal id, or a
    second initialisation all refuse to start."""
    e = Env(tmp_path)
    e.runner.start()
    assert e.runner.close()
    with pytest.raises(StartRefused, match="already exists"):
        e.new_runner(initialize=True).start()
    with pytest.raises(StartRefused, match="journal id"):
        e.new_runner(journal_id="journal-other").start()
    other_path = LiveRunner(Journal(tmp_path / "elsewhere", "KRW-BTC"), e.adapter, run_config(), e.clock)
    with pytest.raises(StartRefused, match="empty"):
        other_path.start()


@pytest.mark.parametrize("damage", ["garbage", "gap", "foreign"])
def test_damaged_journal_refuses_to_start(tmp_path: Path, damage: str) -> None:
    e = Env(tmp_path)
    e.runner.start()
    e.runner.close()
    rd = e.journal().records_dir
    if damage == "garbage":
        (rd / "000002.json").write_bytes(b"{not json")
    elif damage == "gap":
        os.rename(rd / "000003.json", rd / "000009.json")
    else:
        (rd / "notes.txt").write_text("x", encoding="utf-8")
    with pytest.raises(StartRefused, match="unreadable"):
        e.new_runner().start()


def test_journal_refuses_inconsistent_records(tmp_path: Path) -> None:
    j = Journal(tmp_path, "KRW-BTC")
    j.acquire_lock("r")
    j.append("JOURNAL_INIT", T0, journal_id="j", market="KRW-BTC", candidate="B", start_cash=D(1000))
    with pytest.raises(JournalError):
        j.append(RELEASED, T0, key="f" * 32)
    with pytest.raises(InputError):
        Journal(tmp_path, "../x")


# --- dry-run -----------------------------------------------------------------------------------


CONFIG = """
[rules.min_order_krw]
value = "5000"
status = "SYNTHETIC_TEST"
source = "test"
[rules.qty_step]
value = "0.0001"
status = "SYNTHETIC_TEST"
source = "test"
[rules.price_tick]
value = "1000"
status = "SYNTHETIC_TEST"
source = "test"
[limits]
max_order_krw = "200000"
max_daily_krw = "300000"
max_position_weight = "0.6"
max_capital_krw = "300000"
max_orders_per_day = 4
daily_loss_stop = "-0.05"
mdd_stop = "0.2"
[run]
candidate = "B"
market = "KRW-BTC"
start_cash_krw = "300000"
journal_id = "j1"
[approval]
approved_on = "2027-01-01"
candidate = "B"
market = "KRW-BTC"
start_cash_krw = "300000"
journal_id = "j1"
[approval.limits]
max_order_krw = "200000"
max_daily_krw = "300000"
max_position_weight = "0.6"
max_capital_krw = "300000"
max_orders_per_day = 4
daily_loss_stop = "-0.05"
mdd_stop = "0.2"
[fee]
rate = "0.0005"
confirmed_at = "2027-01-01"
source = "owner_account_screen"
[sizing]
slippage = "0.001"
"""


def _dry_inputs(tmp: Path, config: str = CONFIG, **acct_over: object) -> list[str]:
    dec = {"study": "LT-FWD-01", "candidate": "B", "market": "KRW-BTC", "record_date": "2027-01-05", "kind": "BUY",
           "target_weight": "0.5", "ref_price": "100000000", "price_time": T0.isoformat(), "state_version": 0}
    acct: dict[str, object] = {
        "cash": "300000", "btc": "0", "reserved_buy": "0", "state_version": 0,
        "day_usage": {"buy_confirmed_krw": "0", "buy_reserved_krw": "0", "orders": 0},
        "day_start_equity": "300000", "peak_equity": "300000",
        "mark_price": "100000000", "mark_time": T0.isoformat(), "server_time": T0.isoformat()}
    acct.update(acct_over)
    (tmp / "d.json").write_text(json.dumps(dec), encoding="utf-8")
    (tmp / "a.json").write_text(json.dumps(acct), encoding="utf-8")
    (tmp / "c.toml").write_text(config, encoding="utf-8")
    return ["--decision", str(tmp / "d.json"), "--account", str(tmp / "a.json"), "--config", str(tmp / "c.toml"),
            "--now", T0.isoformat()]


@pytest.mark.parametrize("simulate", [False, True])
def test_dry_run_writes_no_file_and_uses_no_network(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                     capsys: pytest.CaptureFixture[str], simulate: bool) -> None:
    from moneylab.live import dry_run

    args = _dry_inputs(tmp_path)
    before = sorted(p.name for p in tmp_path.rglob("*"))
    monkeypatch.chdir(tmp_path)

    def no_net(*a: object, **k: object) -> None:
        raise AssertionError("network used")

    monkeypatch.setattr(socket, "socket", no_net)
    monkeypatch.setattr(socket, "create_connection", no_net)
    assert dry_run.main(args + (["--simulate"] if simulate else [])) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["intent"]["quantity"] == "0.0014" and out["limit_check"] == [] and out["kill_reasons"] == []
    assert out["live_readiness"]["status"] == "NOT_LIVE_READY"
    assert "live_adapter_not_implemented" in out["live_readiness"]["reasons"]
    if simulate:
        assert out["simulation"]["simulated"] is True
        assert out["simulation"]["status"] == "terminal" and out["simulation"]["clean_exit"] is True
    assert sorted(p.name for p in tmp_path.rglob("*")) == before


def test_dry_run_refuses_floats(tmp_path: Path) -> None:
    from moneylab.live import dry_run

    args = _dry_inputs(tmp_path)
    (tmp_path / "a.json").write_text('{"cash": 300000.0, "btc": "0"}', encoding="utf-8")
    with pytest.raises(InputError, match="floats"):
        dry_run.main(args)


# --- scope guards ------------------------------------------------------------------------------


def test_live_package_has_no_network_key_or_real_adapter() -> None:
    """Design 4.8, 5: no network modules, no key reading, no real adapter class."""
    banned = {"socket", "ssl", "http", "urllib", "requests", "httpx", "moneylab.core.http", "jwt", "hmac"}
    for f in SRC.rglob("*.py"):
        tree = ast.parse(f.read_text(encoding="utf-8"))
        mods = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                mods.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                mods.add(node.module)
                mods.add(node.module.split(".")[0])
        assert not (mods & banned), f"{f.name} imports {mods & banned}"
        text = f.read_text(encoding="utf-8")
        assert "environ" not in text and "getenv" not in text, f"{f.name} reads the environment"
        assert "UpbitLiveAdapter" not in text.replace("`UpbitLiveAdapter`", "")


# --- review 1 regressions ----------------------------------------------------------------------


def test_first_initialisation_needs_a_fresh_dedicated_account(tmp_path: Path) -> None:
    """R1 B1 (checklist 13): shared account refused; re-initialising another empty folder after trading fails."""
    e = Env(tmp_path, dedicated=False)
    with pytest.raises(StartRefused, match="dedicated"):
        e.runner.start()
    e2 = Env(tmp_path / "b")
    e2.runner.start()
    d = decision()
    fill_on_query(e2, key_of(d), (Q, PRICE))
    e2.runner.submit(d)
    e2.runner.close()
    again = LiveRunner(Journal(tmp_path / "b" / "other", "KRW-BTC"), e2.adapter,
                       run_config(initialize=True, dedicated=True), e2.clock)
    with pytest.raises(StartRefused, match="approved start"):
        again.start()


def test_lock_drops_a_stale_cache_and_one_sequence_number_has_one_record(tmp_path: Path) -> None:
    """R1 B2: records read before the lock are re-read; two writers cannot both create record N."""
    a, b = Journal(tmp_path, "KRW-BTC"), Journal(tmp_path, "KRW-BTC")
    assert b.read() == []  # b caches an empty journal
    a.acquire_lock("a")
    a.append("JOURNAL_INIT", T0, journal_id="j", market="KRW-BTC", candidate="B", start_cash=D(1000))
    a.release_lock("a")
    b.acquire_lock("b")
    assert [r.type for r in b.read()] == ["JOURNAL_INIT"]
    c = Journal(tmp_path, "KRW-BTC")
    c._records = []  # a stale writer that believes the journal is empty
    with pytest.raises(JournalError):
        c.append("JOURNAL_INIT", T0, journal_id="j", market="KRW-BTC", candidate="B", start_cash=D(1000))


def test_terminal_fill_above_the_limit_trips(env: Env) -> None:
    """R1 B3: a full fill on the first query is evaluated before the terminal confirmation."""
    d = decision()
    env.adapter.on_query = [lambda m: m.fill_rest(key_of(d), LIMIT + 1000)]
    out = env.runner.submit(d)
    assert out.order is not None and out.order.terminal
    assert env.runner.kill.latched and "fill_outside_limit" in env.runner.kill.reasons


def test_cancel_goes_out_when_the_journal_becomes_unreadable(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """R1 B4: SUBMITTED cannot be written and the journal cannot be read: the accepted order is still cancelled."""
    j = env.runner.journal
    real_write = j._write
    broken = {"on": False}

    def write(path: Path, data: bytes) -> None:
        if b'"type": "SUBMITTED"' in data or broken["on"]:
            broken["on"] = True
            raise OSError("storage gone")
        real_write(path, data)

    def read() -> list[object]:
        if broken["on"]:
            raise JournalError("storage gone")
        return Journal.read(j)

    monkeypatch.setattr(j, "_write", write)
    monkeypatch.setattr(j, "read", read)
    with pytest.raises(RunStopped):
        env.runner.submit(decision())
    assert ("cancel", "mock-1") in env.adapter.calls
    assert env.adapter.open_orders() == []


def test_recovery_never_cancels_an_unverified_order_id(env: Env) -> None:
    """R1 B5: a recorded order id that points at another order is checked before any cancel."""
    from moneylab.live.journal import INTENT, SUBMITTED
    from moneylab.live.runner import intent_record

    ext = env.adapter.add_external_order(None)
    j = env.runner.journal
    intent = _any_intent()
    j.append(RESERVED, T0, key=intent.key, side="BUY", day="2027-01-05", worst_notional=intent.worst_notional,
             worst_cost=intent.worst_cost, state_version=0)
    j.append(INTENT, T0, **intent_record(intent))
    j.append(SUBMITTED, T0, key=intent.key, order_id=ext)  # damaged: the id of a manual order
    _crash(env)
    r2 = env.new_runner()
    r2.start()
    assert r2.kill.latched
    assert ("cancel", ext) not in env.adapter.calls
    assert ext in [o.order_id for o in env.adapter.open_orders()]


def test_replay_refuses_a_terminal_that_would_clear_unknown(tmp_path: Path) -> None:
    """R1 B6: TERMINAL needs a terminal status and the confirmed order id; REJECTED never clears UNKNOWN."""
    from moneylab.live.journal import INTENT, SUBMIT_UNKNOWN, TERMINAL
    from moneylab.live.runner import intent_record

    j = Journal(tmp_path, "KRW-BTC")
    j.acquire_lock("r")
    j.append("JOURNAL_INIT", T0, journal_id="j", market="KRW-BTC", candidate="B", start_cash=D(300000))
    intent = _any_intent()
    j.append(RESERVED, T0, key=intent.key, side="BUY", day="2027-01-05", worst_notional=intent.worst_notional,
             worst_cost=intent.worst_cost, state_version=0)
    j.append(INTENT, T0, **intent_record(intent))
    j.append(SUBMIT_UNKNOWN, T0, key=intent.key, why="timeout")
    for status, oid in (("UNKNOWN", ""), ("CANCELLED", ""), ("REJECTED", ""), ("FILLED", "x")):
        with pytest.raises(JournalError):
            j.append(TERMINAL, T0, key=intent.key, order_id=oid, status=status, filled=D(0), quote=D(0), fee=D(0))


def test_reset_needs_the_lock_holder_and_replay_checks_the_run(env: Env) -> None:
    """R1 B7."""
    outsider = env.new_runner()
    with pytest.raises(InputError, match="lock"):
        outsider.reset("RESET")
    with pytest.raises(JournalError):
        env.runner.journal.append(HALT_RELEASED, T0, run_id="someone-else")


def test_unanswered_submission_found_open_is_cancelled_at_once(env: Env) -> None:
    """R1 M8: design 4.4 - found open while resolving UNKNOWN -> cancel, not normal monitoring."""
    env.adapter.place_script = [TIMEOUT_ACCEPTED]
    d = decision()
    out = env.runner.submit(d)
    assert out.order is not None and out.order.status == od.CANCELLED and out.order.filled == 0
    assert ("cancel", env.adapter.order_id_for(key_of(d))) in env.adapter.calls
    assert env.clock.slept <= env.runner.cfg.kill_poll_s


def test_cancel_timeouts_trip_even_when_queries_succeed(tmp_path: Path) -> None:
    """R1 M9: a cancel timeout is UNKNOWN (trips), and it is retried until terminal."""
    e = Env(tmp_path, order_ttl_s=10)
    e.runner.start()
    e.adapter.cancel_script = ["timeout", "timeout"]
    e.adapter.on_query = [lambda m: e.keep_mark_fresh() for _ in range(10)]
    out = e.runner.submit(decision())
    assert e.runner.kill.latched and e.runner.kill.reasons == [f"cancel_unconfirmed: {key_of(decision())}"]
    assert HALT in types(e) and "CANCEL_REQUESTED" in types(e)  # latched at the first failed cancel (R2 M4)
    assert out.order is not None and out.order.status == od.CANCELLED  # retried until confirmed


def test_restart_detects_a_cumulative_fill_that_went_down(tmp_path: Path) -> None:
    """R1 M11: the last cumulative fill is journaled (FILL_UPDATE) and checked after a restart."""
    from dataclasses import replace

    e = Env(tmp_path, max_watch_polls=2)
    e.runner.start()
    d = decision()
    k = key_of(d)
    e.adapter.hold_cancels = True
    e.adapter.on_query = [lambda m: m.fill(k, D("0.0010"), PRICE)]
    e.adapter.query_script = ["ok", "error"]
    e.runner.submit(d)
    assert "FILL_UPDATE" in types(e)
    oid = e.adapter.order_id_for(k)
    o = e.adapter._orders[oid]
    e.adapter._orders[oid] = replace(o, filled=D("0.0005"), quote=D("0.0005") * PRICE, fee=o.fee / 2)
    _crash(e)
    r2 = e.new_runner()
    e.keep_mark_fresh()
    r2.start()
    assert r2.kill.latched and r2._state_error  # the later trip adds to the restored latch
    assert e.journal().ledger().open_keys() == [k]  # not confirmed, not released


def test_released_orders_fees_are_rechecked_at_start(env: Env) -> None:
    """R1 M12."""
    d = decision()
    fill_on_query(env, key_of(d), (Q, PRICE))
    env.runner.submit(d)
    assert env.runner.close()
    env.adapter.trade_fee_skew = D("0.01")
    r2 = env.new_runner()
    r2.start()
    assert r2.kill.latched and any("fee_mismatch" in r for r in r2.kill.reasons)


def test_dedicated_balance_comparison_is_exact_under_low_precision() -> None:
    """R1 M13."""
    from decimal import localcontext

    from moneylab.live.journal import Record

    led = derive([Record(1, "JOURNAL_INIT", {"journal_id": "j", "market": "KRW-BTC", "candidate": "B", "start_cash": "300000"})])
    with localcontext() as ctx:
        ctx.prec = 6
        r = reconcile(led, [], Balances(D("300001.000001"), D(0)), {}, D("0.0001"), True)
    assert not r.ok


def test_dry_run_uses_the_approved_limits_not_the_requested_ones(tmp_path: Path,
                                                                capsys: pytest.CaptureFixture[str]) -> None:
    """R1 M14."""
    from moneylab.live import dry_run

    wider = CONFIG.replace('[limits]\nmax_order_krw = "200000"', '[limits]\nmax_order_krw = "900000"')
    wider = wider.replace('max_capital_krw = "300000"\nmax_orders_per_day = 4\ndaily_loss_stop = "-0.05"\n'
                          'mdd_stop = "0.2"\n[run]', 'max_capital_krw = "300000"\nmax_orders_per_day = 4\n'
                          'daily_loss_stop = "-0.05"\nmdd_stop = "0.2"\n[run]')
    dry_run.main(_dry_inputs(tmp_path, wider))
    out = json.loads(capsys.readouterr().out)
    assert "owner_approval_missing" in out["live_readiness"]["reasons"]
    assert "limit:max_order_krw" in out["live_readiness"]["details"]["owner_approval_missing"]


def test_simulation_refuses_an_account_it_cannot_represent(tmp_path: Path,
                                                           capsys: pytest.CaptureFixture[str]) -> None:
    """R1 M15: no silent substitution of balance, version or market conditions."""
    from moneylab.live import dry_run

    dry_run.main(_dry_inputs(tmp_path, btc="0.001", peak_equity="400000") + ["--simulate"])
    out = json.loads(capsys.readouterr().out)
    assert out["simulation"]["simulated"] is False
    del_mark = _dry_inputs(tmp_path / ".." / tmp_path.name)  # same files, then drop the mark
    acct = json.loads((tmp_path / "a.json").read_text(encoding="utf-8"))
    acct.pop("mark_price")
    acct.pop("mark_time")
    (tmp_path / "a.json").write_text(json.dumps(acct), encoding="utf-8")
    dry_run.main(del_mark + ["--simulate"])
    out = json.loads(capsys.readouterr().out)
    assert "mark_unavailable" in out["kill_reasons"]
    assert out["simulation"]["status"] == "released_not_submitted"


def test_dry_run_uses_the_given_day_usage(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """R1 M16: usage is a required input; an account at its daily limit fails the limit check."""
    from moneylab.live import dry_run

    dry_run.main(_dry_inputs(tmp_path, day_usage={"buy_confirmed_krw": "250000", "buy_reserved_krw": "0",
                                                  "orders": 1}))
    out = json.loads(capsys.readouterr().out)
    assert "max_daily_krw" in out["limit_check"]
    acct = json.loads((tmp_path / "a.json").read_text(encoding="utf-8"))
    acct.pop("day_usage")
    (tmp_path / "a.json").write_text(json.dumps(acct), encoding="utf-8")
    with pytest.raises(KeyError):
        dry_run.main(["--decision", str(tmp_path / "d.json"), "--account",
                                                   str(tmp_path / "a.json"), "--config", str(tmp_path / "c.toml"),
                                                   "--now", T0.isoformat()])


# --- review 2 regressions ----------------------------------------------------------------------


def test_a_journal_id_is_initialised_once_per_root(env: Env) -> None:
    """R2 B1: an UNKNOWN leaves the account at its start; wiping the market folder and initialising the same
    journal id again is refused by the root's registration."""
    import shutil

    env.adapter.place_script = [TIMEOUT_LOST]
    env.runner.submit(decision())
    shutil.rmtree(env.journal().dir)
    again = env.new_runner(initialize=True)
    with pytest.raises(StartRefused, match="already initialised"):
        again.start()


def test_no_submission_after_a_clean_exit_attempt(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """R2 B2."""
    j = env.runner.journal
    real_write = j._write

    def write(path: Path, data: bytes) -> None:
        if b'"type": "RUN_CLEAN_EXIT"' in data:
            real_write(path, data)
            raise OSError("temp cleanup failed after the link")
        real_write(path, data)

    monkeypatch.setattr(j, "_write", write)
    with pytest.raises(JournalError):
        env.runner.close()
    with pytest.raises(InputError):
        env.runner.submit(decision())


def test_a_superseded_run_cannot_reset_or_write(env: Env) -> None:
    """R2 B3: the old process resumes after a human removed its lock and a new run started."""
    old = env.runner
    _crash(env)
    new = env.new_runner()
    new.start()
    assert new.kill.latched
    with pytest.raises(InputError, match="lock"):
        old.reset("RESET")
    with pytest.raises(JournalError, match="lock"):
        old.journal.append(HALT, T0, reasons=["x"])
    new.reset("RESET")
    assert not new.kill.latched


def test_an_external_order_during_monitoring_trips_at_once(env: Env) -> None:
    """R2 B4."""
    d = decision()
    env.adapter.on_query = [lambda m: (m.add_external_order(None), env.keep_mark_fresh())]
    env.runner.submit(d)
    assert env.runner.kill.latched and env.runner.kill.reasons[0] == "reconcile_mismatch"
    assert env.clock.slept < env.runner.cfg.order_ttl_s


def test_a_clock_failure_after_placement_still_cancels(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """R2 B5."""
    real_place = env.adapter.place_limit

    def place(intent: it.OrderIntent) -> str:
        oid = real_place(intent)

        def boom() -> object:
            raise RuntimeError("clock gone")

        monkeypatch.setattr(env.clock, "now", boom)
        return oid

    monkeypatch.setattr(env.adapter, "place_limit", place)
    with pytest.raises(RunStopped):
        env.runner.submit(decision())
    assert ("cancel", "mock-1") in env.adapter.calls
    assert env.adapter.open_orders() == []


def test_contradictory_terminal_evidence_is_never_confirmed(env: Env) -> None:
    """R2 B6: a cancelled order with fills but no execution prices stays open and blocked."""
    from dataclasses import replace

    d = decision()

    def lie(m: object) -> None:
        oid = env.adapter.order_id_for(key_of(d))
        o = env.adapter._orders[oid]
        env.adapter._orders[oid] = replace(o, status="cancelled", filled=D("0.0010"), quote=D(100000), fee=D(50))

    env.adapter.on_query = [lie]
    out = env.runner.submit(d)
    assert out.status == "blocked" and "order_state_error" in out.reasons
    led = env.journal().ledger()
    assert led.open_keys() == [key_of(d)] and led.busy_keys() == [key_of(d)]


def test_usage_follows_a_fill_across_utc_midnight(tmp_path: Path) -> None:
    """R2 M1."""
    from datetime import timedelta

    e = Env(tmp_path)
    e.clock.t = T0.replace(hour=23, minute=59, second=55)
    e.adapter.mark = (PRICE, e.clock.t)
    e.runner.start()
    d = decision(price_time=e.clock.t)
    e.adapter.on_query = [lambda m: e.keep_mark_fresh(),
                          lambda m: (e.keep_mark_fresh(), m.fill(key_of(d), Q, PRICE))]
    assert e.runner.submit(d).status == "terminal"
    assert e.clock.t >= T0.replace(hour=0, minute=0) + timedelta(days=1)
    led = e.journal().ledger()
    assert led.usage("2027-01-06").buy_confirmed_krw == Q * PRICE
    assert led.usage("2027-01-05").buy_confirmed_krw == Q * PRICE


def test_an_unrecorded_fill_stops_the_run_and_stays_in_memory(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """R2 M2."""
    d = decision()
    j = env.runner.journal
    real_write = j._write

    def write(path: Path, data: bytes) -> None:
        if b'"type": "FILL_UPDATE"' in data:
            raise OSError("disk")
        real_write(path, data)

    monkeypatch.setattr(j, "_write", write)
    env.adapter.on_query = [lambda m: m.fill(key_of(d), D("0.0010"), PRICE)]
    with pytest.raises(RunStopped):
        env.runner.submit(d)
    assert env.runner.stopped and env.runner.orders[key_of(d)].filled == D("0.0010")
    with pytest.raises(InputError):
        env.runner.resolve_open()


def test_state_error_keeps_cancelling_while_the_order_is_open(env: Env) -> None:
    """R2 M3."""
    from dataclasses import replace

    d = decision()
    k = key_of(d)
    env.adapter.hold_cancels = True

    def shrink(m: object) -> None:
        oid = env.adapter.order_id_for(k)
        o = env.adapter._orders[oid]
        env.adapter._orders[oid] = replace(o, filled=D("0.0005"), quote=D("0.0005") * PRICE, fee=o.fee / 2)

    env.adapter.on_query = [lambda m: m.fill(k, D("0.0010"), PRICE), shrink, lambda m: None,
                            lambda m: m.release_cancels()]
    out = env.runner.submit(d)
    assert out.status == "blocked" and "order_state_error" in out.reasons
    assert sum(1 for c in env.adapter.calls if c[0] == "cancel") >= 3
    assert env.journal().ledger().busy_keys() == [k]


def test_shared_balance_tolerance_is_exact_under_low_precision() -> None:
    """R2 M5."""
    from decimal import localcontext

    from moneylab.live.journal import Record

    recs = [Record(1, "JOURNAL_INIT", {"journal_id": "j", "market": "KRW-BTC", "candidate": "B", "start_cash": "300000"})]
    led = derive(recs)
    led.btc = D("0.001")
    with localcontext() as ctx:
        ctx.prec = 2
        r = reconcile(led, [], Balances(D(300000), D("0.0008905")), {}, D("0.000109"), False)
    assert not r.ok


def test_replay_refuses_semantic_damage(tmp_path: Path) -> None:
    """R2 M6: a reservation day that is not its record's day, a lower peak."""
    j = Journal(tmp_path, "KRW-BTC")
    j.acquire_lock("r")
    j.append("JOURNAL_INIT", T0, journal_id="j", market="KRW-BTC", candidate="B", start_cash=D(300000))
    with pytest.raises(JournalError):
        j.append(RESERVED, T0, key="a" * 32, side="BUY", day="2027-01-06", worst_notional=D(1), worst_cost=D(1))
    j.append("PEAK", T0, equity=D(300000))
    with pytest.raises(JournalError):
        j.append("PEAK", T0, equity=D(290000))


def test_trade_prices_are_reconciled(tmp_path: Path) -> None:
    """R2 M7."""
    e = Env(tmp_path)
    e.runner.start()
    e.adapter.trade_price_skew = D(1000)
    d = decision()
    fill_on_query(e, key_of(d), (Q, PRICE))
    out = e.runner.submit(d)
    assert out.status == "blocked" and any("fee_mismatch" in r for r in e.runner.kill.reasons)


def test_fill_precision_beyond_the_journal_is_a_state_error(env: Env) -> None:
    """R2 M8: the fill is refused as evidence rather than accepted and then unjournalable."""
    d = decision()
    env.adapter.on_query = [lambda m: m.fill(key_of(d), D("0.000000000001"), D("100000000.0000000000001"))]
    out = env.runner.submit(d)
    assert out.status == "blocked" or env.runner.kill.latched
    assert env.runner._state_error


def test_dry_run_reports_a_decision_outside_the_run_scope(tmp_path: Path,
                                                         capsys: pytest.CaptureFixture[str]) -> None:
    """R2 M9."""
    from moneylab.live import dry_run

    args = _dry_inputs(tmp_path)
    dec = json.loads((tmp_path / "d.json").read_text(encoding="utf-8"))
    dec["candidate"] = "C"
    (tmp_path / "d.json").write_text(json.dumps(dec), encoding="utf-8")
    dry_run.main(args)
    out = json.loads(capsys.readouterr().out)
    assert "decision_outside_run_scope:candidate" in out["limit_check"]


# --- review 3 regressions ----------------------------------------------------------------------


def test_a_superseded_run_never_places_after_its_intent(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """R3 B1: the lock is taken over between INTENT and placement."""
    j = env.runner.journal
    real_append = j.append

    def append(type_: str, at: object, **f: object) -> object:
        rec = real_append(type_, at, **f)  # type: ignore[arg-type]
        if type_ == "INTENT":
            _crash(env)
            env.journal().acquire_lock("intruder")
        return rec

    monkeypatch.setattr(j, "append", append)
    with pytest.raises(RunStopped, match="lock"):
        env.runner.submit(decision())
    assert not any(c[0] == "place_limit" for c in env.adapter.calls)


def test_an_inconclusive_lookup_still_cancels_at_the_ttl(tmp_path: Path) -> None:
    """R3 B2: get_order keeps saying "not found" while the open-order list shows the order."""
    e = Env(tmp_path, order_ttl_s=30)
    e.runner.start()
    e.adapter.query_script = [HIDE] * 50
    e.adapter.on_query = [lambda m: e.keep_mark_fresh() for _ in range(50)]
    at: list[float] = []
    real_cancel = e.adapter.cancel

    def cancel(oid: str) -> None:
        at.append(e.clock.slept)
        real_cancel(oid)

    e.adapter.cancel = cancel  # type: ignore[method-assign]
    out = e.runner.submit(decision())
    # cancelled at the TTL; "not found" afterwards confirms nothing, so terminal waits for a real answer
    assert at and at[0] <= 30 + e.runner.cfg.kill_poll_s
    assert out.order is not None and out.order.status == od.CANCELLED


def test_an_order_whose_identity_conflicts_is_never_cancelled(tmp_path: Path) -> None:
    """R3 B3: same client key, different quantity -> state error, and no cancel of that order."""
    from dataclasses import replace

    e = Env(tmp_path, max_watch_total_polls=5)
    e.runner.start()
    d = decision()

    def swap(m: object) -> None:
        oid = e.adapter.order_id_for(key_of(d))
        e.adapter._orders[oid] = replace(e.adapter._orders[oid], quantity=D("0.0009"))

    e.adapter.on_query = [swap]
    out = e.runner.submit(d)
    assert out.status == "blocked" and e.runner._state_error
    assert not any(c[0] in ("cancel", "cancel_strategy_orders") for c in e.adapter.calls)


def test_replay_checks_execution_prices_against_the_quote(env: Env) -> None:
    """R3 B4: a terminal record whose execution prices cannot produce its quote is refused."""
    from moneylab.live.journal import JournalError, Record

    d = decision()
    fill_on_query(env, key_of(d), (Q, PRICE))
    assert env.runner.submit(d).status == "terminal"
    recs = env.journal().read()
    bad = []
    for r in recs:
        if r.type == "TERMINAL":
            r = Record(r.seq, r.type, {**r.payload, "worst_price": "1", "best_price": "1"})
        bad.append(r)
    with pytest.raises(JournalError):
        derive(bad)


def test_replay_refuses_a_clean_exit_or_release_out_of_place(env: Env) -> None:
    """R3 B5: a clean exit for a superseded run, and a halt release while an UNKNOWN is open."""
    from moneylab.live.journal import JournalError

    old = env.runner.run_id
    env.adapter.place_script = [TIMEOUT_LOST]
    env.runner.submit(decision())
    _crash(env)
    new = env.new_runner()
    new.start()
    with pytest.raises(JournalError):
        new.journal.append(RUN_CLEAN_EXIT, T0, run_id=old)
    with pytest.raises(JournalError):
        new.journal.append(HALT_RELEASED, T0, run_id=new.run_id)


def test_restart_refuses_a_different_candidate(env: Env) -> None:
    """R3 M1."""
    from dataclasses import replace

    env.runner.close()
    cfg = run_config(env.tmp, dedicated=True)
    cfg = replace(cfg, scope=replace(cfg.scope, candidate="C"), approval=replace(cfg.approval, candidate="C"))
    r = LiveRunner(env.journal(), env.adapter, cfg, env.clock)
    with pytest.raises(StartRefused, match="candidate"):
        r.start()


def test_a_failure_between_reservation_and_intent_releases_and_trips(env: Env,
                                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    """R3 M2."""
    import moneylab.live.runner as rn

    def boom(*a: object, **k: object) -> list[str]:
        raise RuntimeError("limit check failed")

    monkeypatch.setattr(rn, "check", boom)
    out = env.runner.submit(decision())
    assert out.status == "released_not_submitted" and RELEASED_NOT_SUBMITTED in types(env)
    assert env.runner.kill.latched and env.journal().ledger().busy_keys() == []


def test_an_inconclusive_lookup_still_sees_fills_in_the_open_list(env: Env) -> None:
    """R3 M3."""
    d = decision()
    env.adapter.hold_cancels = True
    seen: list[D] = []

    def look(m: object) -> None:
        seen.append(env.runner.orders[key_of(d)].filled)

    env.adapter.query_script = ["ok", HIDE, HIDE]
    env.adapter.on_query = [lambda m: m.fill(key_of(d), D("0.0005"), PRICE), look, look,
                            lambda m: m.release_cancels()]
    env.runner.submit(d)
    assert seen[-1] == D("0.0005")


def test_duplicate_orders_under_one_key_fail_reconciliation(env: Env) -> None:
    """R3 M4."""
    d = decision()
    env.adapter.on_query = [lambda m: (m.add_external_order(key_of(d)), env.keep_mark_fresh())]
    env.runner.submit(d)
    rec = env.runner.last_reconciliation
    reasons = list(env.runner.kill.reasons) + (list(rec.reasons) if rec else [])
    assert any("duplicate_strategy_order" in r or "mismatched_strategy_order" in r for r in reasons)


def test_monitoring_balance_is_exact_under_low_precision(env: Env) -> None:
    """R3 M5."""
    from decimal import localcontext

    d = decision()
    env.adapter.hold_cancels = True
    oks: list[bool] = []

    def low(m: object) -> None:
        with localcontext() as ctx:
            ctx.prec = 2
            oks.append(env.runner._reconcile(monitoring=True).ok)

    env.adapter.on_query = [lambda m: m.fill(key_of(d), D("0.0007"), D("123456789")), low,
                            lambda m: m.release_cancels()]
    env.runner.submit(d)
    assert oks == [True]


def test_execution_price_extremes_cannot_go_back() -> None:
    """R3 M6."""
    from moneylab.live.adapter import OPEN, ExchangeOrder

    intent = _intent_for_tests()
    lp = intent.limit_price
    o = od.submitted(od.OrderState(intent), "x")
    q1 = D("0.0005")
    o = od.apply_update(o, ExchangeOrder("x", intent.key, intent.side, intent.quantity, lp, OPEN, q1, q1 * lp,
                                         D(0), lp, lp))
    q2 = D("0.0010")
    low = lp - 1
    with pytest.raises(od.StateError):
        od.apply_update(o, ExchangeOrder("x", intent.key, intent.side, intent.quantity, lp, OPEN, q2, q2 * low,
                                         D(0), low, low))


def _intent_for_tests() -> it.OrderIntent:
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        e = Env(Path(t))
        e.runner.start()
        d = decision()
        e.adapter.place_script = [TIMEOUT_LOST]
        e.runner.submit(d)
        intent = e.runner.orders[key_of(d)].intent
        e.runner.journal.release_lock(e.runner.run_id)
    return intent


def test_an_unanswered_cancel_survives_a_restart(tmp_path: Path) -> None:
    """R3 M7."""
    e = Env(tmp_path, order_ttl_s=10, max_watch_total_polls=3)
    e.runner.start()
    e.adapter.cancel_script = ["timeout"] * 10
    e.adapter.on_query = [lambda m: e.keep_mark_fresh() for _ in range(10)]
    d = decision()
    e.runner.submit(d)
    assert e.journal().ledger().keys[key_of(d)].cancel_unconfirmed


def test_watching_continues_past_the_poll_budget(tmp_path: Path) -> None:
    """R3 M8: the budget trips, but the watch goes on and sees the late fill and the terminal state."""
    e = Env(tmp_path, max_watch_polls=2, max_watch_total_polls=50)
    e.runner.start()
    e.adapter.hold_cancels = True
    d = decision()
    e.adapter.on_query = [lambda m: None] * 4 + [lambda m: (m.fill(key_of(d), D("0.0003"), PRICE),
                                                            m.release_cancels())]
    out = e.runner.submit(d)
    assert e.runner.kill.latched
    assert out.order is not None and out.order.terminal and out.order.filled == D("0.0003")


def test_a_failed_exit_reconciliation_trips(env: Env) -> None:
    """R3 M9."""
    env.adapter.add_external_order(None)
    assert env.runner.close() is False
    assert env.runner.kill.latched and HALT in types(env)


# --- review 4 regressions ----------------------------------------------------------------------


def test_a_reservation_added_during_the_checks_is_caught_before_the_intent(env: Env,
                                                                          monkeypatch: pytest.MonkeyPatch) -> None:
    """R4 B1: the state is validated again immediately before INTENT."""
    import moneylab.live.runner as rn

    real_check = rn.check

    def check(*a: object, **k: object) -> list[str]:
        env.runner.journal.append(RESERVED, T0, key="f" * 32, side="BUY", day="2027-01-05", worst_notional=D(1),
                                  worst_cost=D(1), state_version=0)
        return real_check(*a, **k)  # type: ignore[arg-type]

    monkeypatch.setattr(rn, "check", check)
    out = env.runner.submit(decision())
    assert out.status == "released_not_submitted" and "state_changed_before_intent" in out.reasons
    assert not any(c[0] == "place_limit" for c in env.adapter.calls)


def test_emergency_cancel_uses_the_verified_id_without_a_listing(env: Env, monkeypatch: pytest.MonkeyPatch) -> None:
    """R4 B2: FILL_UPDATE write fails while open_orders() is also down; the cancel by id still goes out."""
    from moneylab.live.adapter import AdapterError

    d = decision()
    j = env.runner.journal
    real_write = j._write

    def write(path: Path, data: bytes) -> None:
        if b'"type": "FILL_UPDATE"' in data:
            raise OSError("disk")
        real_write(path, data)

    def no_list() -> list[object]:
        raise AdapterError("listing down")

    def first(m: object) -> None:
        m.fill(key_of(d), D("0.0005"), PRICE)  # type: ignore[attr-defined]
        monkeypatch.setattr(j, "_write", write)
        monkeypatch.setattr(env.adapter, "open_orders", no_list)

    env.adapter.on_query = [lambda m: None, first]
    with pytest.raises(RunStopped):
        env.runner.submit(d)
    assert ("cancel", "mock-1") in env.adapter.calls


def test_a_later_identity_conflict_voids_the_earlier_verification(tmp_path: Path) -> None:
    """R4 B3: verified at first, then the same id reports another quantity: no cancel of that id."""
    from dataclasses import replace

    e = Env(tmp_path, max_watch_total_polls=6)
    e.runner.start()
    d = decision()

    def swap(m: object) -> None:
        oid = e.adapter.order_id_for(key_of(d))
        e.adapter._orders[oid] = replace(e.adapter._orders[oid], quantity=D("0.0009"))

    e.adapter.on_query = [lambda m: None, swap]
    out = e.runner.submit(d)
    assert out.status == "blocked" and key_of(d) not in e.runner._verified
    assert not any(c[0] == "cancel" for c in e.adapter.calls)


def test_replay_refuses_a_completed_intent_that_no_longer_matches_its_key(env: Env) -> None:
    """R4 B4."""
    from moneylab.live.journal import JournalError, Record

    d = decision()
    fill_on_query(env, key_of(d), (Q, PRICE))
    assert env.runner.submit(d).status == "terminal"
    for change in ({"record_date": "2027-01-04"}, {"candidate": "C"}, None):
        recs = []
        for r in env.journal().read():
            if r.type == "INTENT":
                p = dict(r.payload)
                if change is None:
                    p.pop("decision")
                else:
                    p["decision"] = {**p["decision"], **change}
                r = Record(r.seq, r.type, p)
            recs.append(r)
        with pytest.raises(JournalError):
            derive(recs)


def test_a_trade_beyond_the_limit_fails_reconciliation(env: Env) -> None:
    """R4 B5: two trades at 99.8M and 100.2M have the totals of two trades at 100M, but one is above the limit."""
    from dataclasses import replace

    d = decision()
    fill_on_query(env, key_of(d), (Q, PRICE))
    assert env.runner.submit(d).status == "terminal"
    oid = env.adapter.order_id_for(key_of(d))
    (t,) = env.adapter._trades[oid]
    half, fee = Q / 2, t.fee / 2
    env.adapter._trades[oid] = [replace(t, quantity=half, price=PRICE - 200000, fee=fee),
                                replace(t, quantity=half, price=PRICE + 200000, fee=fee)]
    rec = env.runner._reconcile()
    assert not rec.ok and any("outside the limit" in r for r in rec.reasons)


def test_an_unanswered_emergency_cancel_is_recorded(tmp_path: Path) -> None:
    """R4 M1."""
    e = Env(tmp_path, max_watch_total_polls=4)
    e.runner.start()
    d = decision()
    e.adapter.cancel_script = ["timeout"] * 10

    def trip(m: object) -> None:
        e.adapter.mark = None  # evaluation fails -> kill -> emergency cancel (times out)

    e.adapter.on_query = [lambda m: None, trip]
    e.runner.submit(d)
    st = e.journal().ledger().keys[key_of(d)]
    assert st.cancel_unconfirmed and key_of(d) in e.runner._cancel_unanswered


def test_kill_evaluation_continues_while_a_contradictory_order_is_cancelled(tmp_path: Path) -> None:
    """R4 M2."""
    from dataclasses import replace

    e = Env(tmp_path, max_watch_total_polls=5)
    e.runner.start()
    d = decision()
    phases: list[str] = []
    real_eval = e.runner._evaluate

    def evaluate(phase: str, t: object = None) -> list[str]:
        phases.append(phase)
        return real_eval(phase, t)  # type: ignore[arg-type]

    e.runner._evaluate = evaluate  # type: ignore[method-assign]

    def swap(m: object) -> None:
        oid = e.adapter.order_id_for(key_of(d))
        e.adapter._orders[oid] = replace(e.adapter._orders[oid], quantity=D("0.0009"))

    e.adapter.on_query = [swap]
    e.runner.submit(d)
    assert phases.count("monitor") >= 5


def test_fill_values_cannot_change_without_more_quantity(env: Env) -> None:
    """R4 M3, M4: same filled quantity with another quote or other extremes; a fee without a fill."""
    from moneylab.live.adapter import OPEN, ExchangeOrder

    intent = _intent_for_tests()
    lp = intent.limit_price
    o = od.submitted(od.OrderState(intent), "x")
    q = D("0.0005")
    o = od.apply_update(o, ExchangeOrder("x", intent.key, intent.side, intent.quantity, lp, OPEN, q, q * (lp - 100),
                                         D(0), lp - 100, lp - 100))
    for quote, worst, best in ((q * (lp - 50), lp, lp - 100), (q * (lp - 100), lp - 50, lp - 150)):
        with pytest.raises(od.StateError):
            od.apply_update(o, ExchangeOrder("x", intent.key, intent.side, intent.quantity, lp, OPEN, q, quote,
                                             D(0), worst, best))
    fresh = od.submitted(od.OrderState(intent), "x")
    with pytest.raises(od.StateError):
        od.apply_update(fresh, ExchangeOrder("x", intent.key, intent.side, intent.quantity, lp, OPEN, D(0), D(0),
                                             D(5), None, None))


def test_a_failed_reset_reconciliation_trips(env: Env) -> None:
    """R4 M5."""
    env.adapter.add_external_order(None)
    with pytest.raises(InputError, match="reconciliation"):
        env.runner.reset("RESET")
    assert env.runner.kill.latched and HALT in types(env)


def test_each_endpoint_counts_its_own_consecutive_failures(tmp_path: Path) -> None:
    """R4 M6: order lookups succeed while the server clock keeps failing."""
    e = Env(tmp_path, max_watch_total_polls=4)
    e.runner.start()
    e.adapter.hold_cancels = True

    def fail_clock(m: object) -> None:
        e.adapter.server_time_fails = True  # after the submission went out

    e.adapter.on_query = [fail_clock]
    e.runner.submit(decision())
    assert e.runner._err["order"] == 0 and e.runner._err["server"] >= 3 and e.runner._errors >= 3
