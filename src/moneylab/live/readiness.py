"""live_readiness: which NOT_LIVE_READY reasons remain (design 3; checklist 10).

The five fixed reasons of `backtest.order_rules` plus three live-only ones. `order_rules.readiness`
is unchanged (backtest labels stay NOT_LIVE_READY). In this scope the result is always
NOT_LIVE_READY: `live_adapter_not_implemented` cannot be removed here, and the four component
reasons stay until the PR that implements each component adds it to `IMPLEMENTED_COMPONENTS`.
"""

from __future__ import annotations

from dataclasses import dataclass

from moneylab.backtest.order_rules import (
    DOC_PUBLIC,
    FIXED_NOT_READY_REASONS,
    NOT_LIVE_READY,
    RULE_FIELDS,
    OrderRules,
)
from moneylab.live.intent import FEE_SOURCE_OWNER, FeeConfirmation, fee_problems
from moneylab.live.limits import Approval, RunScope, approval_mismatches

__all__ = ["FEE_SOURCE_OWNER", "FeeConfirmation", "LiveReadiness", "live_readiness", "rule_problems"]

LIVE_READY = "LIVE_READY"
ACCOUNT_FEE = "account_fee_unconfirmed"
RULES_UNCONFIRMED = "rules_unconfirmed"
ADAPTER = "live_adapter_not_implemented"
OWNER_APPROVAL = "owner_approval_missing"
LIVE_ONLY_REASONS = (RULES_UNCONFIRMED, ADAPTER, OWNER_APPROVAL)
COMPONENT_REASONS = tuple(r for r in FIXED_NOT_READY_REASONS if r != ACCOUNT_FEE)

# Filled in by the PRs that implement and test each component (design 3, 7). PR B adds the four it
# implements against the mock adapter; `live_adapter_not_implemented` still keeps the result NOT_LIVE_READY.
IMPLEMENTED_COMPONENTS: frozenset[str] = frozenset({
    "partial_fill_not_implemented",  # orders.apply_update + runner watch (test_live_prep_b)
    "order_state_reconciliation_not_implemented",  # reconcile.reconcile
    "duplicate_order_prevention_not_implemented",  # decision key, market lock, reservation, INTENT before place
    "failure_recovery_not_implemented",  # runner start/_recover, run records
})


@dataclass(frozen=True)
class LiveReadiness:
    status: str
    reasons: list[str]
    details: dict[str, list[str]]


def rule_problems(rules: object) -> list[str]:
    """Each rule is checked directly: present, positive value, DOC_PUBLIC."""
    if not isinstance(rules, OrderRules):
        return ["rules_not_OrderRules"]
    out = []
    for name in RULE_FIELDS:
        rv = getattr(rules, name)
        if rv is None:
            out.append(f"{name}:missing")
            continue
        if rv.status != DOC_PUBLIC:
            out.append(f"{name}:{rv.status}")
        if rv.value is None or rv.value <= 0:
            out.append(f"{name}:not_positive")
    return out


def live_readiness(rules: object, fee: FeeConfirmation | None, approval: Approval | None,
                   run: RunScope) -> LiveReadiness:
    details: dict[str, list[str]] = {}
    reasons = []
    fee_p = fee_problems(fee)
    if fee_p:
        reasons.append(ACCOUNT_FEE)
        details[ACCOUNT_FEE] = fee_p
    for r in COMPONENT_REASONS:
        if r not in IMPLEMENTED_COMPONENTS:
            reasons.append(r)
    rule_p = rule_problems(rules)
    if rule_p:
        reasons.append(RULES_UNCONFIRMED)
        details[RULES_UNCONFIRMED] = rule_p
    reasons.append(ADAPTER)
    appr_p = approval_mismatches(approval, run)
    if appr_p:
        reasons.append(OWNER_APPROVAL)
        details[OWNER_APPROVAL] = appr_p
    return LiveReadiness(NOT_LIVE_READY if reasons else LIVE_READY, reasons, details)
