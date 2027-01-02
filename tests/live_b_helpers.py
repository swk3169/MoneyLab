"""Shared builders for the PR B (mock execution) tests. Synthetic values only."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
from pathlib import Path

from moneylab.backtest.order_rules import SYNTHETIC_TEST, OrderRules, RuleValue
from moneylab.live import intent as it
from moneylab.live import limits as lm
from moneylab.live.adapter import MockUpbitAdapter
from moneylab.live.journal import Journal
from moneylab.live.kill import KillConfig
from moneylab.live.runner import LiveRunner, RunConfig

T0 = datetime(2027, 1, 5, 3, 0, tzinfo=UTC)
PRICE = D("100000000")
FEE = D("0.0005")
JOURNAL_ID = "journal-test-1"


class FakeClock:
    def __init__(self, t: datetime = T0) -> None:
        self.t = t
        self.slept = 0.0

    def now(self) -> datetime:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.slept += seconds
        self.t += timedelta(seconds=seconds)


def rules() -> OrderRules:
    return OrderRules(RuleValue(D(5000), SYNTHETIC_TEST, "test"), RuleValue(D("0.0001"), SYNTHETIC_TEST, "test"),
                      RuleValue(D(1000), SYNTHETIC_TEST, "test"))


def limits(**kw: object) -> lm.Limits:
    base: dict[str, object] = dict(max_order_krw=D(200000), max_daily_krw=D(300000), max_position_weight=D("0.6"),
                                   max_capital_krw=D(300000), max_orders_per_day=4, daily_loss_stop=D("-0.05"),
                                   mdd_stop=D("0.2"))
    base.update(kw)
    return lm.Limits(**base)  # type: ignore[arg-type]


def fee_conf() -> it.FeeConfirmation:
    return it.FeeConfirmation(FEE, "2027-01-01", it.FEE_SOURCE_OWNER)


def run_config(tmp: Path | None = None, *, initialize: bool = False, dedicated: bool = False,
               journal_id: str = JOURNAL_ID, lim: lm.Limits | None = None, kill_flag: Path | None = None,
               **kw: object) -> RunConfig:
    lim = lim or limits()
    scope = lm.RunScope("B", "KRW-BTC", D(300000), lim, journal_id)
    approval = lm.Approval("2027-01-01", "B", "KRW-BTC", D(300000), lim, journal_id)
    kill = KillConfig(lim.daily_loss_stop, lim.mdd_stop, kill_flag_path=kill_flag)
    return RunConfig(scope, approval, it.SizingConfig(rules(), FEE, D("0.001")), fee_conf(), kill,
                     initialize=initialize, dedicated_account=dedicated, **kw)  # type: ignore[arg-type]


def decision(kind: str = it.BUY, w: str = "0.5", version: int = 0, record_date: str = "2027-01-05",
             price: D = PRICE, price_time: datetime = T0) -> it.Decision:
    return it.Decision("LT-FWD-01", "B", "KRW-BTC", record_date, kind, D(w), price, price_time, version)


def mock(clock: FakeClock, krw: D = D(300000), btc: D = D(0)) -> MockUpbitAdapter:
    m = MockUpbitAdapter(krw, btc, FEE, clock.now)
    m.mark = (PRICE, clock.now())
    return m


class Env:
    """A journal folder, a fake clock, a mock exchange and a runner (started on request)."""

    def __init__(self, tmp: Path, **cfg_kw: object) -> None:
        self.tmp = tmp
        self.clock = FakeClock()
        self.adapter = mock(self.clock)
        self.cfg_kw = {"dedicated": True, **cfg_kw}  # a first initialisation needs a dedicated account
        self.runner = self.new_runner(initialize=True)

    def journal(self) -> Journal:
        return Journal(self.tmp / "journal", "KRW-BTC")

    def new_runner(self, initialize: bool = False, run_id: str | None = None, **over: object) -> LiveRunner:
        kw = {**self.cfg_kw, **over}
        return LiveRunner(self.journal(), self.adapter, run_config(self.tmp, initialize=initialize, **kw),  # type: ignore[arg-type]
                          self.clock, run_id)

    def keep_mark_fresh(self) -> None:
        """Refresh the mock mark at every query (a live mark feed)."""
        assert self.adapter.mark is not None
        self.adapter.mark = (self.adapter.mark[0], self.clock.now())
