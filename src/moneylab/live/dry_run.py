"""Pre-order dry-run (design 4.9).

    python -m moneylab.live.dry_run --decision <json> --account <json> --config <toml> [--now ISO] [--simulate]

Prints the intent that would be made, the final limit check, the submit-time kill evaluation and the
remaining `live_readiness` reasons. It writes no file and uses no network. `--simulate` runs the same
input once through `MockUpbitAdapter` (full fill at the limit price) with a journal in a temporary folder
that is removed afterwards. There is no path to a real adapter or a `live` command.

Account JSON: {"cash": "300000", "btc": "0", "state_version": 0, optional "mark_price", "mark_time",
"server_time", "day_start_equity", "peak_equity"}. Missing mark or server time are reported as kill reasons.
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
    lim_c = c["limits"]
    lim = lm.Limits(_d(lim_c["max_order_krw"], "max_order_krw"), _d(lim_c["max_daily_krw"], "max_daily_krw"),
                    _d(lim_c["max_position_weight"], "max_position_weight"),
                    _d(lim_c["max_capital_krw"], "max_capital_krw"), lim_c["max_orders_per_day"],
                    _d(lim_c["daily_loss_stop"], "daily_loss_stop"), _d(lim_c["mdd_stop"], "mdd_stop"))
    run_c = c["run"]
    scope = lm.RunScope(run_c["candidate"], run_c["market"], _d(run_c["start_cash_krw"], "start_cash_krw"), lim,
                        run_c["journal_id"])
    approval = None
    if "approval" in c:
        a = c["approval"]
        approval = lm.Approval(a["approved_on"], a["candidate"], a["market"], _d(a["start_cash_krw"], "start_cash_krw"),
                               lim, a["journal_id"])
    fee = None
    if "fee" in c:
        f = c["fee"]
        fee = it.FeeConfirmation(_d(f["rate"], "fee rate"), f["confirmed_at"], f["source"])
    sizing = it.SizingConfig(rules, fee.rate if fee is not None else Decimal(0),  # type: ignore[arg-type]
                             _d(c["sizing"]["slippage"], "slippage"))
    kill = KillConfig(lim.daily_loss_stop, lim.mdd_stop)
    return RunConfig(scope, approval, sizing, fee, kill), approval, rules


class _SimClock:
    def __init__(self, t: datetime) -> None:
        self.t = t

    def now(self) -> datetime:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += timedelta(seconds=seconds)


def dry_run(decision: it.Decision, account: dict[str, Any], cfg: RunConfig, rules: OrderRules, now: datetime,
            simulate: bool = False) -> dict[str, Any]:
    state = it.StrategyState(_d(account["cash"], "cash"), _d(account["btc"], "btc"), Decimal(0),
                             account.get("state_version", 0))
    res = it.size_intent(decision, state, cfg.sizing, now)
    out: dict[str, Any] = {"now": now.isoformat(), "intent": None, "no_intent_reason": res.reason}
    if res.intent is not None:
        i = res.intent
        out["intent"] = {"key": i.key, "side": i.side, "quantity": str(i.quantity), "limit_price": str(i.limit_price),
                         "worst_notional": str(i.worst_notional), "worst_fee": str(i.worst_fee)}
        out["limit_check"] = lm.check(i, state, lm.DayUsage(Decimal(0), Decimal(0), 0), cfg.scope.limits,
                                      cfg.sizing, cfg.fee)
    mark = _d(account["mark_price"], "mark_price") if "mark_price" in account else None
    equity = state.cash + state.btc * (mark or decision.ref_price)
    inputs = KillInputs(SUBMIT, now, state, (), mark,
                        _t(account["mark_time"], "mark_time") if "mark_time" in account else None,
                        _d(account.get("day_start_equity", str(equity)), "day_start_equity"),
                        _d(account.get("peak_equity", str(equity)), "peak_equity"), 0, True, False, False,
                        _t(account["server_time"], "server_time") if "server_time" in account else None,
                        decision.price_time)
    out["kill_reasons"] = evaluate(cfg.kill, inputs)
    ready = live_readiness(rules, cfg.fee, cfg.approval, cfg.scope)
    out["live_readiness"] = asdict(ready)
    if simulate:
        out["simulation"] = _simulate(decision, state, cfg, now)
    return out


def _simulate(decision: it.Decision, state: it.StrategyState, cfg: RunConfig, now: datetime) -> dict[str, Any]:
    """One pass on the mock with a fresh journal in a temporary folder: the strategy starts from the
    approved start cash and no BTC (a new journal), and the order fills fully at its limit price."""
    clock = _SimClock(now)
    with tempfile.TemporaryDirectory(prefix="moneylab-dryrun-") as tmp:
        adapter = MockUpbitAdapter(cfg.scope.start_cash_krw, Decimal(0), cfg.sizing.fee_rate, clock.now)
        adapter.mark = (decision.ref_price, now)
        sim_cfg = RunConfig(cfg.scope, cfg.approval, cfg.sizing, cfg.fee, cfg.kill, initialize=True)
        runner = LiveRunner(Journal(Path(tmp), cfg.scope.market), adapter, sim_cfg, clock, "dry-run")
        try:
            runner.start()
        except Exception as exc:  # noqa: BLE001 - reported, not raised
            return {"started": False, "error": str(exc)}
        key = it.decision_key(decision)
        adapter.on_query = [lambda m: m.fill_rest(key)]
        sim_decision = it.Decision(decision.study, decision.candidate, decision.market, decision.record_date,
                                   decision.kind, decision.target_weight, decision.ref_price, decision.price_time, 0)
        outcome = runner.submit(sim_decision)
        led = runner.journal.ledger()
        result = {"started": True, "status": outcome.status, "reasons": list(outcome.reasons),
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
