"""Pre-order dry-run (design 4.9).

    python -m moneylab.live.dry_run --decision <json> --account <json> --config <toml> [--now ISO] [--simulate]

Prints the intent that would be made, the final limit check, the submit-time kill evaluation and the
remaining `live_readiness` reasons. It writes no file and uses no network. `--simulate` runs the same
input once through `MockUpbitAdapter` (full fill at the limit price) with a journal in a temporary folder
that is removed afterwards. There is no path to a real adapter or a `live` command.

Account JSON (all required except mark and server time): {"cash", "btc", "reserved_buy", "state_version",
"day_usage": {"buy_confirmed_krw", "buy_reserved_krw", "orders"}, "day_start_equity", "peak_equity",
"mark_price", "mark_time", "server_time"}. Missing mark or server time are reported as kill reasons.
Config: [rules.*], [limits] (the run), [run], [approval] with its own [approval.limits], [fee], [sizing].
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import tomllib
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from moneylab.backtest.order_rules import OrderRules, RuleValue
from moneylab.live import intent as it
from moneylab.live import limits as lm
from moneylab.live.adapter import MockUpbitAdapter
from moneylab.live.journal import Journal
from moneylab.live.kill import SUBMIT, KillConfig, KillInputs, evaluate
from moneylab.live.readiness import live_readiness
from moneylab.live.runner import LiveRunner, RunConfig


def _d(v: Any, name: str) -> Decimal:
    if not isinstance(v, str):
        raise it.InputError(f"{name} must be a decimal string (floats are refused)")
    return Decimal(v)


def _t(v: Any, name: str) -> datetime:
    if not isinstance(v, str):
        raise it.InputError(f"{name} must be an ISO datetime string")
    return it.require_aware(datetime.fromisoformat(v), name)


def load_decision(p: dict[str, Any]) -> it.Decision:
    return it.Decision(p["study"], p["candidate"], p["market"], p["record_date"], p["kind"],
                       _d(p["target_weight"], "target_weight"), _d(p["ref_price"], "ref_price"),
                       _t(p["price_time"], "price_time"), p["state_version"])


def load_config(c: dict[str, Any]) -> tuple[RunConfig, lm.Approval | None, OrderRules]:
    r = c["rules"]
    rules = OrderRules(*(RuleValue(_d(r[n]["value"], n), r[n]["status"], r[n]["source"])
                         for n in ("min_order_krw", "qty_step", "price_tick")))
    lim = _limits(c["limits"])
    run_c = c["run"]
    scope = lm.RunScope(run_c["candidate"], run_c["market"], _d(run_c["start_cash_krw"], "start_cash_krw"), lim,
                        run_c["journal_id"])
    approval = None
    if "approval" in c:
        a = c["approval"]
        # the approved limits are their own table: the run's [limits] are compared against them, never copied
        approval = lm.Approval(a["approved_on"], a["candidate"], a["market"], _d(a["start_cash_krw"], "start_cash_krw"),
                               _limits(a["limits"]), a["journal_id"])
    fee = None
    if "fee" in c:
        f = c["fee"]
        fee = it.FeeConfirmation(_d(f["rate"], "fee rate"), f["confirmed_at"], f["source"])
    sizing = it.SizingConfig(rules, fee.rate if fee is not None else Decimal(0),  # type: ignore[arg-type]
                             _d(c["sizing"]["slippage"], "slippage"))
    kill = KillConfig(lim.daily_loss_stop, lim.mdd_stop)
    return RunConfig(scope, approval, sizing, fee, kill), approval, rules


def _limits(t: dict[str, Any]) -> lm.Limits:
    return lm.Limits(_d(t["max_order_krw"], "max_order_krw"), _d(t["max_daily_krw"], "max_daily_krw"),
                     _d(t["max_position_weight"], "max_position_weight"),
                     _d(t["max_capital_krw"], "max_capital_krw"), t["max_orders_per_day"],
                     _d(t["daily_loss_stop"], "daily_loss_stop"), _d(t["mdd_stop"], "mdd_stop"))


class _SimClock:
    def __init__(self, t: datetime) -> None:
        self.t = t

    def now(self) -> datetime:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += timedelta(seconds=seconds)


def dry_run(decision: it.Decision, account: dict[str, Any], cfg: RunConfig, rules: OrderRules, now: datetime,
            simulate: bool = False) -> dict[str, Any]:
    # every field is required: no usage, reservation or version is assumed
    state = it.StrategyState(_d(account["cash"], "cash"), _d(account["btc"], "btc"),
                             _d(account["reserved_buy"], "reserved_buy"), account["state_version"])
    u = account["day_usage"]
    usage = lm.DayUsage(_d(u["buy_confirmed_krw"], "buy_confirmed_krw"), _d(u["buy_reserved_krw"], "buy_reserved_krw"),
                        u["orders"])
    res = it.size_intent(decision, state, cfg.sizing, now)
    scope = [n for n, a, b in (("candidate", decision.candidate, cfg.scope.candidate),
                               ("market", decision.market, cfg.scope.market)) if a != b]
    out: dict[str, Any] = {"now": now.isoformat(), "intent": None, "no_intent_reason": res.reason,
                           # the runner refuses these before sizing (decision_outside_run_scope)
                           "scope_problems": [f"decision_outside_run_scope:{n}" for n in scope]}
    if res.intent is not None:
        i = res.intent
        out["intent"] = {"key": i.key, "side": i.side, "quantity": str(i.quantity), "limit_price": str(i.limit_price),
                         "worst_notional": str(i.worst_notional), "worst_fee": str(i.worst_fee)}
        out["limit_check"] = out["scope_problems"] + lm.check(i, state, usage, cfg.scope.limits, cfg.sizing,
                                                              cfg.fee)
    mark = _d(account["mark_price"], "mark_price") if "mark_price" in account else None
    inputs = KillInputs(SUBMIT, now, state, (), mark,
                        _t(account["mark_time"], "mark_time") if "mark_time" in account else None,
                        _d(account["day_start_equity"], "day_start_equity"), _d(account["peak_equity"], "peak_equity"),
                        0, True, False, False,
                        _t(account["server_time"], "server_time") if "server_time" in account else None,
                        decision.price_time)
    out["kill_reasons"] = evaluate(cfg.kill, inputs)
    ready = live_readiness(rules, cfg.fee, cfg.approval, cfg.scope)
    out["live_readiness"] = asdict(ready)
    if simulate:
        out["simulation"] = _simulate(decision, state, usage, account, cfg, now)
    return out


def _simulate(decision: it.Decision, state: it.StrategyState, usage: lm.DayUsage, account: dict[str, Any],
              cfg: RunConfig, now: datetime) -> dict[str, Any]:
    """The same inputs, once through the mock, with a new journal in a temporary folder.

    A new journal can only represent the approved start (cash only, version 0, nothing used today), so any
    other account state is reported as not simulated instead of being replaced. The mark and server time are
    the account file's values (missing ones fail the evaluation as in the preview). The order fills fully at
    its limit price at the first query."""
    start = (state.cash == cfg.scope.start_cash_krw and state.btc == 0 and state.reserved_buy == 0
             and state.version == 0 and usage == lm.DayUsage(Decimal(0), Decimal(0), 0)
             and account["day_start_equity"] == account["peak_equity"] == str(state.cash))
    if not start:
        return {"simulated": False,
                "reason": "the account is not at the approved start (cash only, version 0, no usage, day start = peak "
                          "= cash); a new mock journal cannot represent it"}
    clock = _SimClock(now)
    with tempfile.TemporaryDirectory(prefix="moneylab-dryrun-") as tmp:
        adapter = MockUpbitAdapter(state.cash, Decimal(0), cfg.sizing.fee_rate, clock.now)
        if "mark_price" in account and "mark_time" in account:
            adapter.mark = (_d(account["mark_price"], "mark_price"), _t(account["mark_time"], "mark_time"))
        if "server_time" in account:
            adapter.server_clock_offset_s = (_t(account["server_time"], "server_time") - now).total_seconds()
        else:
            adapter.server_time_fails = True
        sim_cfg = RunConfig(cfg.scope, cfg.approval, cfg.sizing, cfg.fee, cfg.kill, initialize=True,
                            dedicated_account=True)
        runner = LiveRunner(Journal(Path(tmp), cfg.scope.market), adapter, sim_cfg, clock, "dry-run")
        try:
            runner.start()
        except Exception as exc:  # noqa: BLE001 - reported, not raised
            return {"simulated": False, "reason": f"start refused: {exc}"}
        key = it.decision_key(decision)
        adapter.on_query = [lambda m: m.fill_rest(key)]
        try:
            outcome = runner.submit(decision)
        except Exception as exc:  # noqa: BLE001
            return {"simulated": True, "status": "stopped", "reasons": [str(exc)]}
        led = runner.journal.ledger()
        result = {"simulated": True, "status": outcome.status, "reasons": list(outcome.reasons),
                  "cash_after": str(led.cash), "btc_after": str(led.btc),
                  "records": [r.type for r in runner.journal.read()], "clean_exit": runner.close()}
    return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="moneylab.live.dry_run", description=__doc__.splitlines()[0])
    ap.add_argument("--decision", required=True, type=Path)
    ap.add_argument("--account", required=True, type=Path)
    ap.add_argument("--config", required=True, type=Path)
    ap.add_argument("--now", help="evaluation time (ISO, timezone-aware); default: current UTC time")
    ap.add_argument("--simulate", action="store_true")
    a = ap.parse_args(argv)
    decision = load_decision(json.loads(a.decision.read_text(encoding="utf-8"), parse_float=_no_float))
    account = json.loads(a.account.read_text(encoding="utf-8"), parse_float=_no_float)
    cfg, _, rules = load_config(tomllib.loads(a.config.read_text(encoding="utf-8"), parse_float=_no_float))
    now = _t(a.now, "now") if a.now else datetime.now(UTC)
    out = dry_run(decision, account, cfg, rules, now, a.simulate)
    json.dump(out, sys.stdout, indent=1, ensure_ascii=False, default=str)
    sys.stdout.write("\n")
    return 0


def _no_float(text: str) -> Decimal:
    raise it.InputError(f"floats are refused; write {text!r} as a string")


if __name__ == "__main__":
    raise SystemExit(main())
