"""VT-M60-01 development-sample implementation (backtest.vt_m60): synthetic bars only, offline."""

import math
import statistics
from datetime import UTC, datetime, timedelta
from decimal import Decimal, localcontext

import pytest

from moneylab.backtest import vt_m60 as vt
from moneylab.backtest.costs import PRECISION, CostModel
from moneylab.backtest.data import BarSeries, DataIntegrityError, LookAheadError, provenance_for
from moneylab.backtest.econ_screen import synthetic_bars
from moneylab.backtest.execution import prereg_costs
from moneylab.domain.bars import Bar

DAY, HOUR = timedelta(days=1), timedelta(hours=1)
START = datetime(2023, 1, 1, tzinfo=UTC)
ZERO = CostModel(Decimal(0), Decimal(0), Decimal(0))


def series(closes, start=START, kind="synthetic", skip_days=()):
    """Daily closes -> flat daily bars and 24 flat hourly bars per day (each hour at the day's close)."""
    days, hours = [], []
    for i, c in enumerate(closes):
        if i in skip_days:
            continue
        t = start + i * DAY
        p = Decimal(c)
        days.append(Bar("KRW-BTC", "day", t, p, p, p, p, p, Decimal(1)))
        hours.extend(Bar("KRW-BTC", "hour", t + h * HOUR, p, p, p, p, p, Decimal(1)) for h in range(24))
    return (BarSeries.build(days, provenance_for(days, kind, "test")),
            BarSeries.build(hours, provenance_for(hours, kind, "test")))


def geometric(n, start=50_000_000, daily=0.01, wiggle=0.0):
    out, p = [], float(start)
    for i in range(n):
        p *= math.exp(daily + (wiggle if i % 2 else -wiggle))
        out.append(int(p))
    return out


def run(daily, hourly, targets_mode="fixed", *, weight=Decimal(1), vol=vt.TARGET_VOL_JUDGED, first_offset=60,
        days=40, costs=ZERO, cash=Decimal(10_000_000), scenario="E0"):
    first = daily.first_start + first_offset * DAY
    last = first + (days - 1) * DAY
    tg = vt.compute_targets(daily, first, last, targets_mode, vol, weight)
    return vt.simulate_vt(daily, hourly, vt.VtConfig(first, last, cash, costs, scenario), tg), tg


# --- volatility and target weight -------------------------------------------------------------------------

def test_realized_vol_matches_sample_sd_times_sqrt365():
    closes = [Decimal(c) for c in (100, 103, 101, 106, 104, 110, 108)]
    r = [math.log(float(b / a)) for a, b in zip(closes, closes[1:])]
    expected = statistics.stdev(r) * math.sqrt(365)
    assert float(vt.realized_vol(closes)) == pytest.approx(expected, rel=1e-12)


def test_target_weight_is_signal_times_capped_vol_ratio():
    closes = geometric(120, daily=0.002, wiggle=0.03)  # rising trend, high volatility
    daily, _ = series(closes)
    day = START + 100 * DAY
    tg = vt.compute_targets(daily, day, day, "vt", vt.TARGET_VOL_JUDGED)[0]
    window = [Decimal(c) for c in closes[70:101]]
    sigma = vt.realized_vol(window)
    assert tg.signal == 1 and tg.sigma == sigma
    with localcontext() as ctx:
        ctx.prec = PRECISION
        assert tg.weight == min(Decimal(1), Decimal("0.20") / sigma)
    assert Decimal(0) < tg.weight < 1
    low_vol = vt.compute_targets(series(geometric(120, daily=0.001))[0], day, day, "vt", vt.TARGET_VOL_JUDGED)[0]
    assert low_vol.weight == 1  # capped at 1x, no leverage


def test_signal_zero_gives_weight_zero_and_m60_mode_gives_one():
    falling = series(geometric(120, daily=-0.01))[0]
    rising = series(geometric(120, daily=0.01))[0]
    day = START + 100 * DAY
    assert vt.compute_targets(falling, day, day, "vt", vt.TARGET_VOL_JUDGED)[0].weight == 0
    assert vt.compute_targets(rising, day, day, "m60")[0].weight == 1


def test_missing_bar_gives_no_decision():
    daily, _ = series(geometric(120), skip_days={95})
    day = START + 100 * DAY  # the 61-close window contains the gap
    tg = vt.compute_targets(daily, day, day, "vt", vt.TARGET_VOL_JUDGED)[0]
    assert tg.weight is None and tg.reason == "gap_in_window"


def test_targets_do_not_see_later_bars():
    base = geometric(140, daily=0.003, wiggle=0.02)
    changed = base[:111] + [c * 3 for c in base[111:]]  # every close after day 110 differs
    a = vt.compute_targets(series(base)[0], START + 70 * DAY, START + 110 * DAY, "vt", vt.TARGET_VOL_JUDGED)
    b = vt.compute_targets(series(changed)[0], START + 70 * DAY, START + 110 * DAY, "vt", vt.TARGET_VOL_JUDGED)
    assert a == b


# --- rebalancing rule (decision D3) -------------------------------------------------------------------------

@pytest.mark.parametrize("target,current,in_cash,expected", [
    ("0.5", "0.41", False, None),     # 9 %p: no trade
    ("0.5", "0.40", False, "buy"),    # exactly 10 %p: trade
    ("0.3", "0.40", False, "sell"),
    ("0", "0.95", False, "sell"),     # signal 0: sell everything
    ("0", "0", True, None),
    ("0.05", "0", True, "buy"),       # entry from cash regardless of the band
])
def test_rebalance_side(target, current, in_cash, expected):
    assert vt.rebalance_side(Decimal(target), Decimal(current), in_cash) == expected


def test_signal_zero_sells_the_whole_position():
    closes = geometric(100, daily=0.01) + geometric(60, start=geometric(100, daily=0.01)[-1], daily=-0.02)
    daily, hourly = series(closes)
    res, tg = run(daily, hourly, "m60", first_offset=80, days=70)
    sells = [t for t in res.ledger.trades if t.side == "sell" and not t.virtual]
    assert sells and sells[0].qty_after == 0
    assert any(t.weight == 0 for t in tg)


# --- orders and costs --------------------------------------------------------------------------------------

def test_orders_below_min_order_are_refused():
    daily, hourly = series(geometric(120))
    res, _ = run(daily, hourly, weight=Decimal("0.04"), cash=Decimal(100_000))  # 4,000 KRW < 5,000
    assert not res.ledger.trades
    assert all(d.outcome == "refused:below_min_order" for d in res.days[:-1])


def test_each_leg_pays_fee_kappa_and_iota_once():
    daily, hourly = series(geometric(120))
    costs, _ = prereg_costs(25, "E0", Decimal(10_000_000))
    res, _ = run(daily, hourly, costs=costs)
    buy = res.ledger.trades[0]
    assert buy.side == "buy"
    spend = buy.cash_before - buy.cash_after  # quantity floored to QTY_STEP: a little cash stays
    assert Decimal(0) <= buy.cash_after < Decimal(100)
    assert buy.fee == pytest.approx(spend * Decimal("0.0025"), rel=Decimal("1e-20"))
    before = buy.cash_before + buy.qty_before * buy.ref_price
    after = buy.cash_after + buy.qty_after * buy.ref_price
    assert after == pytest.approx(before - buy.fee - buy.slippage_cost - buy.impact_cost, rel=Decimal("1e-25"))
    k = (costs.slippage_bps + costs.impact_bps) / Decimal(10000)
    assert after / before == pytest.approx((1 - Decimal("0.0025")) * (1 - k), rel=Decimal("1e-6"))


def test_hold_has_virtual_entry_and_exit_and_tracks_price_at_zero_cost():
    closes = geometric(120)
    daily, hourly = series(closes)
    res, _ = run(daily, hourly)
    trades = res.ledger.trades
    assert [t.side for t in trades] == ["buy", "sell"] and trades[-1].virtual and trades[-1].qty_after == 0
    ratio = float(trades[-1].ref_price / trades[0].ref_price)
    assert float(res.ledger.daily[-1].equity) / 10_000_000 == pytest.approx(ratio, rel=1e-6)


def test_fixed_weight_benchmark_stays_within_the_band():
    daily, hourly = series(geometric(160, daily=0.015))
    res, _ = run(daily, hourly, weight=Decimal("0.5"), days=90)
    desc = vt.describe(res)
    weights = [float(d.quantity * d.price / d.equity) for d in res.ledger.daily[:-1]]
    assert all(abs(w - 0.5) < 0.1 + 0.06 for w in weights)  # band plus one day of drift
    assert desc["rebalances"] >= 2
    assert desc["mean_weight"]["value"] == pytest.approx(sum(weights + [0.0]) / (len(weights) + 1))


def test_metrics_are_consistent_with_the_equity_path():
    daily, hourly = series(geometric(160, daily=0.002, wiggle=0.04))
    res, _ = run(daily, hourly, "vt", days=90, costs=prereg_costs(25, "E0", Decimal(10_000_000))[0])
    d = vt.describe(res, hourly)
    times, levels = vt.equity_path(res)
    assert d["n_returns"] == len(levels) - 1 == 91
    assert d["annualized_net_log_return"]["value"] == pytest.approx(365 / 91 * math.log(levels[-1] / levels[0]))
    assert d["intraday_mdd_reference"]["value"] >= d["daily_mdd"]["value"] - 1e-12
    assert sum(r["n_returns"] for r in d["yearly"]["years"]) == 91


def test_break_even_fee_zeroes_the_net_return():
    daily, hourly = series(geometric(160, daily=0.004, wiggle=0.03))
    first = daily.first_start + 60 * DAY
    last = first + 80 * DAY
    tg = vt.compute_targets(daily, first, last, "vt", vt.TARGET_VOL_REPORTED)
    base, _ = prereg_costs(25, "E0", Decimal(10_000_000))

    def rerun(c):
        return vt.simulate_vt(daily, hourly, vt.VtConfig(first, last, Decimal(10_000_000), c), tg)

    f = vt.break_even_fee_vt(rerun, base)
    assert f["value"] is not None and f["value_bps"] > 0
    assert abs(vt.net_log_return(rerun(vt.costs_with_fee(base, Decimal(repr(f["value_bps"])))))) < 1e-6
    falling = series(geometric(160, daily=-0.004))

    def rerun_falling(c):
        return vt.simulate_vt(*falling, vt.VtConfig(first, last, Decimal(10_000_000), c),
                              vt.compute_targets(falling[0], first, last, "fixed", None, Decimal(1)))

    assert vt.break_even_fee_vt(rerun_falling, base)["reason"] == "net_nonpositive_at_zero_fee"


# --- input guards ------------------------------------------------------------------------------------------

def test_bars_at_or_after_2024_04_01_are_refused():
    late = datetime(2024, 1, 1, tzinfo=UTC)
    daily, hourly = series(geometric(92), start=late)  # last daily bar 2024-04-01
    with pytest.raises(LookAheadError):
        vt.require_dev_sample(daily)
    first, last = late + 60 * DAY, late + 70 * DAY
    tg = vt.compute_targets(daily, first, last, "fixed", None, Decimal(1))
    with pytest.raises(LookAheadError):
        vt.simulate_vt(daily, hourly, vt.VtConfig(first, last, Decimal(1_000_000), ZERO), tg)
    ok_daily, ok_hourly = series(geometric(91), start=late)  # ends exactly at 2024-04-01 00:00
    vt.require_dev_sample(ok_daily)
    vt.require_dev_sample(ok_hourly)


def test_real_bars_need_a_permit_that_admits_them():
    daily, hourly = series(geometric(120), kind="real")
    first, last = daily.first_start + 60 * DAY, daily.first_start + 70 * DAY
    tg = vt.compute_targets(daily, first, last, "fixed", None, Decimal(1))
    cfg = vt.VtConfig(first, last, Decimal(1_000_000), ZERO)
    with pytest.raises(DataIntegrityError):
        vt.simulate_vt(daily, hourly, cfg, tg)
    permit = vt.VtPermit((("day", "d", "x"), ("hour", "h", "y")), "/out")
    with pytest.raises(DataIntegrityError):
        vt.simulate_vt(daily, hourly, cfg, tg, permit=permit)
    ok = permit.with_bars(daily.provenance.bars_sha256, hourly.provenance.bars_sha256)
    assert vt.simulate_vt(daily, hourly, cfg, tg, permit=ok).ledger.trades


def _checks():
    out = {}
    for iv, name, sha in vt.APPROVED_PULLS:
        out[iv] = {"pull_dir_name": name, "pull_id": f"id-{iv}", "verify_ok": True, "pull_json_sha256": sha,
                   "interval": iv, "provenance": "real", "market": "KRW-BTC", "requested_start": vt.PULL_RANGE[0],
                   "requested_end": vt.PULL_RANGE[1], "at_or_after_requested_end": 0, "excluded_out_of_range": 0}
    return out


def test_issue_permit_matches_approved_pulls(tmp_path):
    permit = vt.issue_permit(_checks(), tmp_path / "bars")
    doc = {"provenance": "real", "interval": "day", "pull_id": "id-day", "market": "KRW-BTC",
           "requested_start": vt.PULL_RANGE[0], "requested_end": vt.PULL_RANGE[1]}
    assert permit.allows_pull(doc, vt.APPROVED_PULLS[0][2], tmp_path / "bars")
    assert not permit.allows_pull(doc, "0" * 64, tmp_path / "bars")
    assert not permit.allows_pull(doc | {"requested_end": "2026-10-03T00:00:00Z"}, vt.APPROVED_PULLS[0][2],
                                  tmp_path / "bars")
    assert not permit.allows_pull(doc, vt.APPROVED_PULLS[0][2], tmp_path / "other")
    for key, bad in (("pull_json_sha256", "0" * 64), ("verify_ok", False), ("requested_end", "2026-10-03T00:00:00Z"),
                     ("pull_dir_name", "hour_other"), ("at_or_after_requested_end", 3), ("provenance", "fixture")):
        checks = _checks()
        checks["day"][key] = bad
        with pytest.raises(vt.VtError):
            vt.issue_permit(checks, tmp_path / "bars")


def test_run_dev_sample_smoke_on_synthetic_bars():
    daily, hourly = synthetic_bars(datetime(2023, 12, 1, tzinfo=UTC), vt.DEV_END, seed=7, label="vt-m60")
    out = vt.run_dev_sample(daily, hourly)
    assert out["labels"][0] == "SYNTHETIC / NOT_EVIDENCE"
    assert out["sample"]["last_signal_day"] == "2024-03-29T00:00:00Z"
    assert len(out["cells"]) == 2 * 3 * 2 * 3 and len(out["break_even_fee"]) == 2 * 3 * 2
    judged = [c for c in out["cells"] if c["judged_cell"]]
    assert len(judged) == 1 and judged[0]["fee_bps"] == 25 and judged[0]["scenario"] == "E0"
    assert "verdict" not in str(out["cells"][0]["vt_m60"]).lower().replace("'verdict': 'not computed'", "")
