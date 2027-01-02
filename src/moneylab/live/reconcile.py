"""Journal vs exchange reconciliation (design 4.5; checklist 7).

Compared: the journal's open strategy orders and the exchange's open orders, the journal's strategy
balance and the exchange balance (the exchange must hold at least the strategy balance; with a
dedicated account it must be equal; tolerance one quantity step and 1 KRW), and the journal's
terminal fees and the exchange's trade records.

Every difference is a halt reason; nothing is corrected automatically. Orders that exist only on the
exchange are split: a client id that is not a decision key is an external order (reported, blocks new
strategy orders, never cancelled); a decision-key id the journal does not know is a broken journal or
another run's trace (a halt reason, also never cancelled automatically).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from moneylab.live.adapter import Balances, ExchangeOrder, Trade, is_decision_key
from moneylab.live.intent import BUY, EXACT
from moneylab.live.journal import Ledger

KRW_TOLERANCE = Decimal(1)

EXCHANGE_ONLY_EXTERNAL = "external_order"
EXCHANGE_ONLY_STRATEGY = "unknown_strategy_order"
JOURNAL_ONLY = "journal_only_open_order"
OPEN_AFTER_TERMINAL = "open_after_terminal"
BALANCE = "balance_mismatch"
FEE = "fee_mismatch"
DUPLICATE = "duplicate_strategy_order"
MISMATCH = "mismatched_strategy_order"


@dataclass(frozen=True)
class Reconciliation:
    reasons: tuple[str, ...]
    external_orders: tuple[str, ...]  # exchange order ids, reported and left alone

    @property
    def ok(self) -> bool:
        return not self.reasons


def reconcile(ledger: Ledger, open_orders: Sequence[ExchangeOrder], balances: Balances,
              trades: Mapping[str, Sequence[Trade]], qty_step: Decimal, dedicated_account: bool,
              cash_delta: Decimal = Decimal(0), btc_delta: Decimal = Decimal(0),
              closed_keys: frozenset[str] = frozenset()) -> Reconciliation:
    """`trades` maps the order id of every terminal strategy order (released ones included) to its trades.

    While an order is open (monitoring), `cash_delta`/`btc_delta` are its cumulative fills so far and
    `closed_keys` the journal-open keys the exchange already reported terminal; the strategy balance is the
    confirmed balance plus those deltas."""
    reasons: list[str] = []
    external: list[str] = []
    seen: set[str] = set()
    for o in open_orders:
        s = ledger.keys.get(o.client_key) if o.client_key is not None else None
        if s is None:
            if is_decision_key(o.client_key):
                reasons.append(f"{EXCHANGE_ONLY_STRATEGY}: {o.order_id}")
            else:
                external.append(o.order_id)
                reasons.append(f"{EXCHANGE_ONLY_EXTERNAL}: {o.order_id}")
            continue
        if s.key in seen:
            reasons.append(f"{DUPLICATE}: {s.key}: {o.order_id}")
        seen.add(s.key)
        it_ = s.intent
        if it_ is not None and (o.side != it_["side"] or o.quantity != Decimal(it_["quantity"])
                                or o.limit_price != Decimal(it_["limit_price"])
                                or (s.order_id is not None and o.order_id != s.order_id)):
            reasons.append(f"{MISMATCH}: {s.key}: {o.order_id}")
        if not s.open:
            reasons.append(f"{OPEN_AFTER_TERMINAL}: {s.key}")
    for k in ledger.open_keys():
        if k not in seen and k not in closed_keys:
            reasons.append(f"{JOURNAL_ONLY}: {k}")
    dk = EXACT.subtract(balances.krw, EXACT.add(ledger.cash, cash_delta))
    db = EXACT.subtract(balances.btc, EXACT.add(ledger.btc, btc_delta))
    if dedicated_account:
        if EXACT.abs(dk) > KRW_TOLERANCE or EXACT.abs(db) > qty_step:  # exact: no ambient rounding
            reasons.append(f"{BALANCE}: exchange {balances.krw} KRW {balances.btc} BTC vs strategy "
                           f"{ledger.cash} KRW {ledger.btc} BTC")
    elif EXACT.add(dk, KRW_TOLERANCE) < 0 or EXACT.add(db, qty_step) < 0:  # exact: no unary rounding
        reasons.append(f"{BALANCE}: exchange holds less than the strategy balance")
    for k, s in ledger.keys.items():
        if s.terminal is None:  # released orders too: fees are rechecked at every reconciliation
            continue
        oid = s.order_id
        if oid is None:
            if Decimal(s.terminal["filled"]) != 0:
                reasons.append(f"{FEE}: {k} has fills but no order id")
            continue
        if oid not in trades:
            reasons.append(f"{FEE}: {k} trade records not read")
            continue
        total_fee = total_qty = total_quote = Decimal(0)
        foreign = False
        assert s.intent is not None
        limit = Decimal(s.intent["limit_price"])
        prices = [t.price for t in trades[oid]]
        if prices:  # every execution within the limit, and the recorded extremes are the trades' extremes
            hi, lo = max(prices), min(prices)
            worst, best = (hi, lo) if s.side == BUY else (lo, hi)
            beyond = hi > limit if s.side == BUY else lo < limit
            t_w, t_b = s.terminal.get("worst_price"), s.terminal.get("best_price")
            if beyond or t_w is None or t_b is None or Decimal(t_w) != worst or Decimal(t_b) != best:
                reasons.append(f"{FEE}: {k} trade prices outside the limit or not the recorded extremes")
        for t in trades[oid]:
            foreign = foreign or t.order_id != oid
            total_fee = EXACT.add(total_fee, t.fee)
            total_qty = EXACT.add(total_qty, t.quantity)
            total_quote = EXACT.add(total_quote, EXACT.multiply(t.quantity, t.price))
        if (foreign or total_fee != Decimal(s.terminal["fee"]) or total_qty != Decimal(s.terminal["filled"])
                or total_quote != Decimal(s.terminal["quote"])):
            reasons.append(f"{FEE}: {k} journal fee {s.terminal['fee']} vs trades {total_fee}")
    return Reconciliation(tuple(reasons), tuple(external))
