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
from moneylab.live.intent import EXACT
from moneylab.live.journal import Ledger

KRW_TOLERANCE = Decimal(1)

EXCHANGE_ONLY_EXTERNAL = "external_order"
EXCHANGE_ONLY_STRATEGY = "unknown_strategy_order"
JOURNAL_ONLY = "journal_only_open_order"
OPEN_AFTER_TERMINAL = "open_after_terminal"
BALANCE = "balance_mismatch"
FEE = "fee_mismatch"


@dataclass(frozen=True)
class Reconciliation:
    reasons: tuple[str, ...]
    external_orders: tuple[str, ...]  # exchange order ids, reported and left alone

    @property
    def ok(self) -> bool:
        return not self.reasons


def reconcile(ledger: Ledger, open_orders: Sequence[ExchangeOrder], balances: Balances,
              trades: Mapping[str, Sequence[Trade]], qty_step: Decimal, dedicated_account: bool) -> Reconciliation:
    """`trades` maps the order id of every terminal strategy order (released ones included) to its trades."""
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
        seen.add(s.key)
        if not s.open:
            reasons.append(f"{OPEN_AFTER_TERMINAL}: {s.key}")
    for k in ledger.open_keys():
        if k not in seen:
            reasons.append(f"{JOURNAL_ONLY}: {k}")
    dk = EXACT.subtract(balances.krw, ledger.cash)
    db = EXACT.subtract(balances.btc, ledger.btc)
    if dedicated_account:
        if EXACT.abs(dk) > KRW_TOLERANCE or EXACT.abs(db) > qty_step:  # exact: no ambient rounding
            reasons.append(f"{BALANCE}: exchange {balances.krw} KRW {balances.btc} BTC vs strategy "
                           f"{ledger.cash} KRW {ledger.btc} BTC")
    elif dk < -KRW_TOLERANCE or db < -qty_step:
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
        total_fee = Decimal(0)
        total_qty = Decimal(0)
        for t in trades[oid]:
            total_fee = EXACT.add(total_fee, t.fee)
            total_qty = EXACT.add(total_qty, t.quantity)
        if total_fee != Decimal(s.terminal["fee"]) or total_qty != Decimal(s.terminal["filled"]):
            reasons.append(f"{FEE}: {k} journal fee {s.terminal['fee']} vs trades {total_fee}")
    return Reconciliation(tuple(reasons), tuple(external))
