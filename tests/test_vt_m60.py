"""VT-M60-01 development-sample implementation (backtest.vt_m60): synthetic bars only, offline."""

import json
import math
import os
import sys
import statistics
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal, localcontext

import pytest

from moneylab.backtest import vt_m60 as vt
from moneylab.backtest.costs import PRECISION, CostModel
from moneylab.backtest.data import BarSeries, DataIntegrityError, LookAheadError, provenance_for
from moneylab.backtest.econ_screen import INVALID, LOCKED_SPEC, bar_quality, synthetic_bars
from moneylab.backtest.execution import prereg_costs
from moneylab.domain.bars import Bar, utc_iso

DAY, HOUR = timedelta(days=1), timedelta(hours=1)
START = datetime(2023, 1, 1, tzinfo=UTC)
ZERO = CostModel(Decimal(0), Decimal(0), Decimal(0))


def series(closes, start=START, kind="synthetic", skip_days=(), skip_hours=(), hour_close=None, hour_low=None):
    """Daily closes -> flat daily bars and 24 flat hourly bars per day (each hour at the day's close).
    skip_hours: hourly starts to leave out; hour_close / hour_low: {hourly start: price} overrides."""
    hour_close, hour_low = hour_close or {}, hour_low or {}
    days, hours = [], []
    for i, c in enumerate(closes):
        if i in skip_days:
            continue
        t = start + i * DAY
        p = Decimal(c)
        days.append(Bar("KRW-BTC", "day", t, p, p, p, p, p, Decimal(1)))
        for h in range(24):
            s = t + h * HOUR
            if s in skip_hours:
                continue
            cl = Decimal(hour_close.get(s, p))
            lo = min(p, cl, Decimal(hour_low.get(s, p)))
            hours.append(Bar("KRW-BTC", "hour", s, p, max(p, cl), lo, cl, p, Decimal(1)))
    return (BarSeries.build(days, provenance_for(days, kind, "test")),
            BarSeries.build(hours, provenance_for(hours, kind, "test")))


def manual(daily, hourly, weights, *, first_offset=60, costs=ZERO, cash=Decimal(10_000_000), scenario="E0"):
    """Run with explicit daily target weights (None = no change that day)."""
    first = daily.first_start + first_offset * DAY
    tg = [vt.Target(first + i * DAY, None, None, None if w is None else Decimal(w), None if w is not None else "test")
          for i, w in enumerate(weights)]
    cfg = vt.VtConfig(first, first + (len(weights) - 1) * DAY, cash, costs, scenario)
    return vt.simulate_vt(daily, hourly, cfg, tg), first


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
    # B5 is linked to the VT-M60 run of the same cell by its exact mean weight (MINOR-03, MINOR-04)
    first, last = vt.sample_days(daily)
    costs, _ = prereg_costs(25, "E0", vt.CAPITAL_JUDGED)
    vt_run = vt.simulate_vt(daily, hourly, vt.VtConfig(first, last, vt.CAPITAL_JUDGED, costs, "E0"),
                            vt.compute_targets(daily, first, last, "vt", vt.TARGET_VOL_JUDGED))
    assert judged[0]["b5_fixed_weight"]["weight"] == str(vt.mean_weight(vt_run))
    assert judged[0]["vt_m60"]["mean_weight"]["value"] == float(vt.mean_weight(vt_run))
    assert all("classification" in f["break_even_fee"] for f in out["break_even_fee"])
    assert isinstance(out["terminal_unliquidated"], list) and out["interpretation_notes"]


# --- review 1 regressions (PR #73: BLOCKER-01, MAJOR-01..06, MINOR-01..04) -------------------------------------

def test_order_size_comes_from_the_decision_price_not_the_fill_price():
    """BLOCKER-01 / MAJOR-01: the order (buy KRW, sell quantity) and the current weight use C_D; the fill price,
    moved +50 % / -20 % in the scheduled fill bar, only changes the executed quantity."""
    closes = geometric(160, daily=0.015)
    fill_bars = [START + (61 + i) * DAY for i in range(60)]  # hour [00:00, 01:00) of D+1 for D = F..F+59
    base = series(closes)
    firsts = []
    for factor in ("1.5", "0.8"):
        moved = series(closes, hour_close={t: Decimal(closes[(t - START) // DAY]) * Decimal(factor)
                                           for t in fill_bars})
        res, _ = run(*moved, weight=Decimal("0.5"), days=50)
        orders = [r for r in res.days if (r.order_krw is not None or r.order_qty is not None)
                  and r.outcome != "virtual_exit"]
        trades = [t for t in res.ledger.trades if not t.virtual]
        assert len(orders) == len(trades) >= 3 and any(t.side == "sell" for t in trades)
        with localcontext() as ctx:
            ctx.prec = PRECISION
            for r, t in zip(orders, trades):
                c = Decimal(closes[(r.day - START) // DAY])
                assert t.day == r.day and Decimal(r.decision_price) == c  # C_D, not the 01:00 close
                eq = t.cash_before + t.qty_before * c
                assert Decimal(r.weight_before) == t.qty_before * c / eq
                if t.side == "buy":
                    assert Decimal(r.order_krw) == min(t.cash_before, Decimal("0.5") * eq - t.qty_before * c)
                    assert t.cash_before - t.cash_after <= Decimal(r.order_krw)
                else:
                    want = (t.qty_before * c - Decimal("0.5") * eq) / c
                    assert t.quantity == Decimal(r.order_qty) and Decimal(0) <= want - t.quantity < vt.QTY_STEP
                assert t.ref_price != c  # executed at the moved fill price
        firsts.append(res)
    base_res, _ = run(*base, weight=Decimal("0.5"), days=50)
    assert firsts[0].days[0].order_krw == firsts[1].days[0].order_krw == base_res.days[0].order_krw
    assert firsts[0].ledger.trades[0].quantity != firsts[1].ledger.trades[0].quantity


def test_every_scenario_is_measured_at_the_e0_clock():
    """MAJOR-02: E0, E1 and E2 are valued at 01:00 UTC; E1 / E2 fills fall between two measurement times."""
    daily, hourly = series(geometric(130, daily=0.004, wiggle=0.03))
    runs = {s: run(daily, hourly, "vt", days=40, scenario=s)[0] for s in ("E0", "E1", "E2")}
    times = {s: [d.ref_time for d in r.ledger.daily] for s, r in runs.items()}
    assert times["E0"] == times["E1"] == times["E2"]
    assert all(t.hour == 1 and t.minute == 0 for t in times["E0"])
    fills = {s: {t.fill_time.hour for t in r.ledger.trades if not t.virtual} for s, r in runs.items()}
    assert fills == {"E0": {1}, "E1": {2}, "E2": {0}}
    assert all(t.fill_time == times["E0"][-1] for r in runs.values() for t in r.ledger.trades if t.virtual)
    years = {s: vt.describe(r)["yearly"] for s, r in runs.items()}
    assert [y["n_returns"] for y in years["E1"]["years"]] == [y["n_returns"] for y in years["E0"]["years"]]


def test_refused_virtual_exit_is_flagged_not_silent():
    """MAJOR-03: a position that falls below the minimum order cannot be sold at the end: UNLIQUIDATED."""
    closes = [50_000_000] * 61 + [int(50_000_000 * (1 - 0.02 * i)) for i in range(1, 40)]
    daily, hourly = series(closes)
    res, _ = manual(daily, hourly, ["0.3"] + [None] * 30, cash=Decimal(20_000))
    assert res.ledger.trades[0].side == "buy" and len(res.ledger.trades) == 1
    assert res.days[-1].outcome == "virtual_exit_refused:below_min_order"
    assert not res.terminal_ok and res.terminal["status"] == vt.TERMINAL_UNLIQUIDATED
    assert res.ledger.daily[-1].quantity > 0
    assert vt.describe(res)["terminal"]["status"] == vt.TERMINAL_UNLIQUIDATED
    ok, _ = run(*series(geometric(120)))
    assert ok.terminal_ok and vt.describe(ok)["terminal"] == {"status": vt.TERMINAL_LIQUIDATED}


def test_break_even_fee_root_is_verified_and_jumps_are_classified():
    """MAJOR-04: sign change, continuity and monotonicity are checked; a jump or a second crossing is reported."""
    lin = vt.break_even_fee_curve(lambda f: 1.0 - float(f) / 300)
    assert lin["classification"] == "root" and lin["verified_root"] and lin["reason"] is None
    assert abs(lin["residual_net_at_value"]) <= vt.FSTAR_RESIDUAL_TOL
    assert lin["value_bps"] == pytest.approx(300, abs=1e-3) and lin["net_at_bracket"][0] > 0 >= lin["net_at_bracket"][1]
    step = vt.break_even_fee_curve(lambda f: 0.5 - float(f) / 10_000 if f < Decimal("909.09") else -0.01)
    assert step["classification"] == "jump" and not step["verified_root"]
    assert step["value_bps"] == pytest.approx(909.09, abs=1e-3) and step["jump"] > vt.FSTAR_JUMP_TOL
    wave = vt.break_even_fee_curve(lambda f: 1.0 - float(f) / 300 if f < 600 else (float(f) - 1000) / 300)
    assert wave["classification"] == "non_monotone" and wave["upward_crossings"] == 1 and not wave["verified_root"]
    assert wave["value_bps"] == pytest.approx(300, abs=1e-3) and len(wave["grid"]) == 41
    assert vt.break_even_fee_curve(lambda f: -0.1)["classification"] == "net_nonpositive_at_zero_fee"
    assert vt.break_even_fee_curve(lambda f: 1.0)["classification"] == "above_2000_bp"


def test_intraday_mdd_follows_substituted_fills():
    """MAJOR-05: holdings between measurement times follow the ledger fills."""
    closes = [50_000_000] * 100
    first = START + 60 * DAY
    # buy: the scheduled fill bar of F+1 is missing -> substituted at 02:00; a 30 % low at 12:00 is held
    daily, hourly = series(closes, skip_hours={first + DAY}, hour_low={first + DAY + 12 * HOUR: 35_000_000})
    res, _ = manual(daily, hourly, ["1", None, None, None])
    buy = res.ledger.trades[0]
    assert buy.fill_kind == "substituted" and buy.fill_time == first + DAY + 2 * HOUR
    assert vt.intraday_mdd(res, hourly) == pytest.approx(0.3, abs=1e-6)
    # sell: substituted at 02:00 of F+3; the 30 % low at 12:00 comes after the sale and is not held
    daily, hourly = series(closes, skip_hours={first + 3 * DAY}, hour_low={first + 3 * DAY + 12 * HOUR: 35_000_000})
    res, _ = manual(daily, hourly, ["1", None, "0", None, None])
    sell = [t for t in res.ledger.trades if t.side == "sell" and not t.virtual][0]
    assert sell.fill_kind == "substituted" and sell.qty_after == 0
    assert vt.intraday_mdd(res, hourly) < 1e-6


def test_quality_q4_covers_the_vt_m60_warmup():
    """MAJOR-06: Q4 uses the locked thresholds with a 60-day warmup, so outages on days 70-110 count."""
    start = vt.DEV_END - 200 * DAY
    outages = {start + d * DAY + h * HOUR for d in (75, 85, 95) for h in range(2, 10)}
    daily, hourly = series([50_000_000] * 200, start=start, skip_hours=outages)
    spec = vt.quality_spec()
    assert spec.warmup_days == 60 and replace(spec, warmup_days=120) == LOCKED_SPEC
    q_vt, q_locked = bar_quality(daily, hourly, spec), bar_quality(daily, hourly, LOCKED_SPEC)
    assert len(q_vt["Q4"]["events"]) == 3 and q_vt["Q4"]["status"] == INVALID
    assert q_locked["Q4"]["events"] == []
    assert q_vt["first_signal_day"] == utc_iso(vt.sample_days(daily)[0])


def test_missing_fill_without_substitute_fills_at_the_next_reference_close():
    """MINOR-01: no substitute before the next decision -> pending, filled at the next scheduled fill bar."""
    closes = [50_000_000] * 100
    first = START + 60 * DAY
    gap = {first + DAY + h * HOUR for h in range(24)}  # no hourly bar on F+1
    daily, hourly = series(closes, skip_hours=gap)
    res, _ = manual(daily, hourly, ["1", None, None])
    buy = res.ledger.trades[0]
    assert buy.day == first and buy.fill_kind == "next_reference_primary"
    assert buy.fill_time == first + 2 * DAY + HOUR
    assert [d.outcome for d in res.days[:2]] == ["fill_pending", "filled_carried"]
    assert len(res.ledger.unfilled) == 1 and not res.ledger.cancelled
    withdrawn, _ = manual(daily, hourly, ["1", "0", None])  # the next decision no longer wants the buy
    assert not withdrawn.ledger.trades and len(withdrawn.ledger.cancelled) == 1


def test_sell_legs_charge_fee_kappa_and_iota_on_the_proceeds():
    """MINOR-04: partial and terminal sales, costs recomputed independently."""
    daily, hourly = series(geometric(160, daily=0.015))
    costs, _ = prereg_costs(25, "E0", Decimal(10_000_000))
    res, _ = run(daily, hourly, weight=Decimal("0.5"), days=90, costs=costs)
    sells = [t for t in res.ledger.trades if t.side == "sell"]
    assert any(not t.virtual and t.qty_after > 0 for t in sells) and sells[-1].virtual
    with localcontext() as ctx:
        ctx.prec = PRECISION
        f, k, i = Decimal("0.0025"), costs.slippage_bps / 10_000, costs.impact_bps / 10_000
        for t in sells:
            gross = t.quantity * t.ref_price
            tol = gross * Decimal("1e-30")
            assert abs((t.cash_after - t.cash_before) - gross * (1 - k - i) * (1 - f)) <= tol
            assert abs(t.slippage_cost - gross * k) <= tol and abs(t.impact_cost - gross * i) <= tol
            assert abs(t.fee - gross * (1 - k - i) * f) <= tol


def test_weight_distribution_is_reported():
    """MINOR-02: quantiles and histogram of the daily weights."""
    daily, hourly = series(geometric(160, daily=0.002, wiggle=0.04))
    res, _ = run(daily, hourly, "vt", days=90)
    wd = vt.describe(res)["weight_distribution"]
    weights = sorted(float(w) for w in vt.daily_weights(res))
    assert wd["n_days"] == len(weights) == sum(wd["histogram"].values())
    assert wd["quantiles"]["p00"] == weights[0] and wd["quantiles"]["p100"] == weights[-1]


# --- review 2 regressions (PR #73: MAJOR-07..09, MINOR-05..06; MAJOR-01/03/04 remaining points) ---------------

def test_buy_minimum_is_checked_once_at_the_decision_price():
    """MAJOR-07 (MAJOR-01 remaining): a 5,000 KRW buy accepted at C_D = 50.0M fills at 51.0M with its KRW
    notional kept; the floored quantity is worth 4,999.53 KRW at the fill, and is not refused again."""
    closes = [50_000_000] * 100
    first = START + 60 * DAY
    daily, hourly = series(closes, hour_close={first + DAY: 51_000_000})  # the E0 fill bar of F
    rules = vt.order_rules()
    assert rules.min_order_krw is not None and rules.min_order_krw.value == vt.MIN_ORDER_KRW
    assert vt.plan_buy(Decimal(5000), Decimal(50_000_000), ZERO, rules).leg is not None  # accepted at C_D
    assert vt.plan_buy(Decimal(5000), Decimal(51_000_000), ZERO, rules).leg is None  # the old second check
    res, _ = manual(daily, hourly, ["1", None, None], cash=Decimal(5000))
    assert res.days[0].order_krw == "5000" and res.days[0].outcome == "filled"
    buy = res.ledger.trades[0]
    assert buy.side == "buy" and buy.ref_price == Decimal(51_000_000)
    assert buy.quantity == Decimal("0.00009803")
    assert buy.cash_before - buy.cash_after == Decimal("0.00009803") * Decimal(51_000_000)  # 4,999.53 KRW
    assert not res.ledger.unfilled
    # the minimum still applies at the decision: 4,999 KRW is refused there
    small, _ = manual(daily, hourly, ["1", None, None], cash=Decimal(4999))
    assert small.days[0].outcome == "refused:below_min_order" and not small.ledger.trades


def test_break_even_fee_terminal_status_reaches_the_curve():
    """MAJOR-08 (MAJOR-03 remaining): f* re-runs carry their terminal record; an UNLIQUIDATED re-run is listed
    with its fee, status and BTC value, never silently treated as liquidated."""
    closes = [50_000_000] * 61 + [int(50_000_000 * (1 - 0.02 * i)) for i in range(1, 40)]
    daily, hourly = series(closes)
    first = daily.first_start + 60 * DAY
    tg = [vt.Target(first + i * DAY, None, None, Decimal("0.3") if i == 0 else None, None if i == 0 else "test")
          for i in range(31)]
    base, _ = prereg_costs(25, "E0", Decimal(1_000_000))

    def rerun(c):
        return vt.simulate_vt(daily, hourly, vt.VtConfig(first, first + 30 * DAY, Decimal(20_000), c), tg)

    assert not rerun(base).terminal_ok
    f = vt.break_even_fee_vt(rerun, base)
    assert f["value"] is None and not f["verified_root"]  # falling prices: net <= 0 at zero fee
    assert f["unliquidated_fees_bps"][0] == 0.0  # (at high fees the entry buy itself is refused: cash, liquidated)
    assert f["unliquidated_fees_bps"] == [g["fee_bps"] for g in f["grid"] if not g["liquidated"]]
    r0 = f["unliquidated_reruns"][0]
    assert r0["status"] == vt.TERMINAL_UNLIQUIDATED and r0["reason"] == "below_min_order" and r0["value_krw"]


def _unliq(net):
    return vt.FeeEval(net, {"status": vt.TERMINAL_UNLIQUIDATED, "reason": "below_min_order", "quantity": "0.00005",
                            "value_krw": "2500"})


def test_break_even_fee_requires_liquidation_only_where_it_determines_the_crossing():
    """Review 3 user decision 3 (narrow rule): UNLIQUIDATED re-runs far from the crossing are recorded and do not
    void f*; one at a bracketing grid point, in the bisection or at the residual makes f* unavailable."""
    def line(fee):
        return 1.0 - float(fee) / 275

    far = vt.break_even_fee_curve(lambda fee: _unliq(line(fee)) if fee >= 1100 else line(fee))
    assert far["classification"] == "root" and far["verified_root"]
    assert far["value_bps"] == pytest.approx(275, abs=1e-3)
    assert len(far["unliquidated_reruns"]) == 19 and far["unliquidated_fees_bps"][0] == 1100.0
    assert not any(r["determines_crossing"] for r in far["unliquidated_reruns"])
    assert far["unliquidated_reruns"][0]["value_krw"] == "2500" and far["liquidation_rule"] == vt.FSTAR_LIQUIDATION_RULE
    bracket = vt.break_even_fee_curve(lambda fee: _unliq(line(fee)) if fee == 300 else line(fee))
    assert bracket["value"] is None and bracket["classification"] == "unavailable_unliquidated_rerun"
    assert bracket["failed_stage"] == "bracket" and bracket["bracket_bps"] == [250.0, 300.0]
    assert bracket["classification_reason"] == "unliquidated_rerun_determines_crossing"
    assert [r["determines_crossing"] for r in bracket["unliquidated_reruns"]] == [True]
    mid = vt.break_even_fee_curve(lambda fee: _unliq(line(fee)) if Decimal(250) < fee < Decimal(300) else line(fee))
    assert mid["value"] is None and mid["failed_stage"] == "bisection"
    assert mid["unliquidated_reruns"][-1]["stage"] == "bisection" and mid["unliquidated_reruns"][-1]["determines_crossing"]
    calls = []

    def residual_only(fee):
        calls.append(fee)
        return _unliq(line(fee)) if len(calls) == 41 + vt.FSTAR_ITERATIONS + 1 else line(fee)

    res = vt.break_even_fee_curve(residual_only)
    assert res["value"] is None and res["failed_stage"] == "residual"


def test_small_jump_without_a_zero_is_not_a_verified_root():
    """MAJOR-09 (MAJOR-04 remaining) and MINOR-05: a step of 8e-5 (below FSTAR_JUMP_TOL) has no zero; the
    residual at the returned fee rejects it, and the reason survives next to the numeric value."""
    f = vt.break_even_fee_curve(lambda fee: 0.00004 if fee < Decimal(325) else -0.00004)
    assert f["jump"] < vt.FSTAR_JUMP_TOL and f["downward_crossings"] == 1 and f["monotone_on_grid"]
    assert abs(f["residual_net_at_value"]) > vt.FSTAR_RESIDUAL_TOL
    assert f["classification"] == "jump" and not f["verified_root"]
    assert f["value_bps"] == pytest.approx(325, abs=1e-3)
    assert f["reason"] is None and f["classification_reason"] == "residual_or_bracket_jump_above_tolerance"
    assert f["grid_caveat"] == vt.FSTAR_GRID_CAVEAT
    wave = vt.break_even_fee_curve(lambda fee: 1.0 - float(fee) / 300 if fee < 600 else (float(fee) - 1000) / 300)
    assert wave["classification_reason"] == "non_monotone_grid_first_crossing_reported"


def test_missing_final_e0_bar_fails_closed():
    """MINOR-06: no final E0 fill bar -> EXIT_BAR_MISSING, no exit at an earlier close."""
    closes = [50_000_000] * 100
    first = START + 60 * DAY
    exit_bar = first + 4 * DAY  # weights F..F+2, final step F+3, its E0 fill bar starts at F+4 00:00
    daily, hourly = series(closes, skip_hours={exit_bar})
    res, _ = manual(daily, hourly, ["1", None, None])
    assert res.days[-1].outcome == "virtual_exit_refused:exit_bar_missing"
    assert res.terminal["status"] == vt.TERMINAL_EXIT_BAR_MISSING and not res.terminal_ok
    assert not any(t.virtual for t in res.ledger.trades) and res.ledger.daily[-1].quantity > 0
    assert res.terminal["mark_bar_end"] == utc_iso(exit_bar)
    ok, _ = manual(*series(closes), ["1", None, None])
    assert ok.terminal_ok and ok.ledger.trades[-1].virtual


# --- review 3 regressions (PR #73: MAJOR-10, MAJOR-11) --------------------------------------------------------

def _exit_case(decision_close, fill_close):
    """0.0001 BTC bought at 50.0M (5,000 KRW, zero costs); the final decision close and the final E0 fill close
    are set separately. Weights F..F+2, final step F+3 (C_D = close of day 63), fill bar F+4 00:00."""
    first = START + 60 * DAY
    closes = [50_000_000] * 63 + [decision_close] + [50_000_000] * 36
    daily, hourly = series(closes, hour_close={first + 4 * DAY: fill_close})
    res, _ = manual(daily, hourly, ["1", None, None], cash=Decimal(5000))
    assert res.ledger.trades[0].quantity == Decimal("0.0001")
    return res


def test_virtual_exit_minimum_is_checked_once_at_the_decision_price():
    """MAJOR-10: 0.0001 BTC is 5,100 KRW at C_D 51.0M and 4,900 KRW at the 49.0M fill: accepted at the decision
    and executed at the fill; the reverse (4,900 at C_D, 5,100 at the fill) is refused at the decision."""
    rules = vt.order_rules()
    q = Decimal("0.0001")
    ok = _exit_case(51_000_000, 49_000_000)
    assert vt.plan_sell(q, Decimal(49_000_000), ZERO, rules).leg is None  # the old fill-price check refused it
    sale = ok.ledger.trades[-1]
    assert sale.virtual and sale.quantity == q and sale.ref_price == Decimal(49_000_000)
    assert ok.terminal_ok and ok.days[-1].outcome == "virtual_exit" and ok.ledger.daily[-1].quantity == 0
    refused = _exit_case(49_000_000, 51_000_000)
    assert vt.plan_sell(q, Decimal(51_000_000), ZERO, rules).leg is not None  # the old check accepted it
    assert not any(t.virtual for t in refused.ledger.trades)
    assert refused.terminal["status"] == vt.TERMINAL_UNLIQUIDATED and refused.terminal["reason"] == "below_min_order"
    assert refused.days[-1].outcome == "virtual_exit_refused:below_min_order"


def test_missing_final_e0_bar_is_never_liquidated_even_in_cash():
    """MAJOR-11: with no BTC held, a missing final E0 bar still ends EXIT_BAR_MISSING."""
    first = START + 60 * DAY
    daily, hourly = series([50_000_000] * 100, skip_hours={first + 4 * DAY})
    res, _ = manual(daily, hourly, ["0", None, None])
    assert not res.ledger.trades and res.ledger.daily[-1].quantity == 0
    assert res.terminal["status"] == vt.TERMINAL_EXIT_BAR_MISSING and not res.terminal_ok
    assert res.terminal["reason"] == "exit_bar_missing" and res.terminal["quantity"] == "0"
    assert res.days[-1].outcome == "no_trade:exit_bar_missing"


def test_hourly_bars_ending_early_return_the_fail_closed_status():
    """MAJOR-11: hourly bars ending before the valuation end give EXIT_BAR_MISSING with a reason, not an error."""
    first = START + 60 * DAY
    cut = {first + 4 * DAY + h * HOUR for h in range(24 * 36)}
    daily, hourly = series([50_000_000] * 100, skip_hours=cut)
    assert hourly.last_end == first + 4 * DAY
    for weights in (["1", None, None], ["0", None, None]):
        res, _ = manual(daily, hourly, weights)
        assert res.terminal["status"] == vt.TERMINAL_EXIT_BAR_MISSING and not res.terminal_ok
        assert res.terminal["reason"] == "hourly_ends_before_valuation_end"
        assert res.terminal["hourly_last_end"] == utc_iso(first + 4 * DAY)
        assert not any(t.virtual for t in res.ledger.trades)


# --- review 4 regressions (PR #73: MAJOR-12, MAJOR-13, MINOR-08) ----------------------------------------------

def _bar_missing(net):
    return vt.FeeEval(net, {"status": vt.TERMINAL_EXIT_BAR_MISSING, "reason": "exit_bar_missing", "quantity": "1",
                            "value_krw": "50000000"})


def test_break_even_fee_is_unavailable_when_the_final_bar_is_missing():
    """MAJOR-12: EXIT_BAR_MISSING in any re-run makes f* unavailable before the grid is read: no above_2000_bp or
    net_nonpositive_at_zero_fee label rests on marked values."""
    for net in (0.5, -0.1):  # positive everywhere (would be above_2000_bp) and nonpositive at zero fee
        f = vt.break_even_fee_curve(lambda fee, n=net: _bar_missing(n))
        assert f["value"] is None and f["classification"] == "unavailable_exit_bar_missing"
        assert f["classification_reason"] == "exit_bar_missing_in_rerun" and f["failed_stage"] == "grid"
        assert len(f["exit_bar_missing_fees_bps"]) == 41 and len(f["unliquidated_reruns"]) == 41
    calls = []

    def bisection_only(fee):
        calls.append(fee)
        n = 1.0 - float(fee) / 275
        return _bar_missing(n) if len(calls) == 42 else n

    b = vt.break_even_fee_curve(bisection_only)
    assert b["classification"] == "unavailable_exit_bar_missing" and b["failed_stage"] == "bisection"
    # the real path: a run whose final E0 bar is missing
    first = START + 60 * DAY
    daily, hourly = series([50_000_000] * 100, skip_hours={first + 4 * DAY})
    tg = [vt.Target(first + i * DAY, None, None, Decimal(w), None) for i, w in enumerate(("1", "1", "1"))]

    def rerun(c):
        return vt.simulate_vt(daily, hourly, vt.VtConfig(first, first + 2 * DAY, Decimal(10_000_000), c), tg)

    real = vt.break_even_fee_vt(rerun, prereg_costs(25, "E0", Decimal(10_000_000))[0])
    assert real["value"] is None and real["classification"] == "unavailable_exit_bar_missing"


def test_cash_means_btc_value_below_the_minimum_at_the_decision_price():
    """MAJOR-13 (user decision: keep the rule): BTC worth less than 5,000 KRW at C_D counts as cash, so the
    entry from cash skips the band; BTC worth 5,000 KRW or more never counts as cash and the 10 %p band applies.
    0.0001 BTC bought at 50.0M; next C_D 49.0M (4,900 KRW, cash) or 50.0M (5,000 KRW, held); target 10.1 %."""
    first = START + 60 * DAY
    out = {}
    for c_next in (49_000_000, 50_000_000):
        closes = [50_000_000] * 61 + [c_next] + [50_000_000] * 38
        daily, hourly = series(closes, hour_close={first + DAY: 50_000_000})
        res, _ = manual(daily, hourly, ["0.05", "0.101", None], cash=Decimal(100_000))
        assert res.ledger.trades[0].quantity == Decimal("0.0001")
        out[c_next] = res.days[1]
    cash_day, held_day = out[49_000_000], out[50_000_000]
    assert abs(Decimal(cash_day.weight_before) - Decimal(4900) / Decimal(99_900)) < Decimal("1e-20")  # 4.9 %, 4,900 KRW
    assert cash_day.side == "buy" and cash_day.outcome == "filled"  # 5.2 %p < 10 %p, entered from cash
    assert Decimal(held_day.weight_before) == Decimal("0.05")  # BTC 5,000 KRW: not cash
    assert held_day.side is None and held_day.outcome == "no_trade"  # 5.1 %p < 10 %p: band applies
    assert vt.rebalance_side(Decimal("0.101"), Decimal("0.05"), False) is None
    assert vt.rebalance_side(Decimal("0.101"), Decimal("0.049"), True) == "buy"


def test_exit_plan_is_recorded_before_the_fill_bar_is_looked_up():
    """MINOR-08: with the final E0 bar missing, the decision-price exit plan is still recorded."""
    first = START + 60 * DAY
    daily, hourly = series([50_000_000] * 100, skip_hours={first + 4 * DAY})
    res, _ = manual(daily, hourly, ["1", None, None])
    held = res.ledger.daily[-1].quantity
    last = res.days[-1]
    assert last.side == "sell" and last.order_qty == str(held)
    assert res.terminal["status"] == vt.TERMINAL_EXIT_BAR_MISSING
    assert res.terminal["exit_plan"] == {"decision_price": "50000000", "quantity": str(held)}
    dust = _exit_case(49_000_000, 51_000_000)  # refused at the decision: the plan records the refusal
    assert dust.terminal["exit_plan"]["refused"] == "below_min_order"


# --- review 5 regressions (PR #73: MINOR-09, NOTE on the saved rule text) -------------------------------------

def test_missing_bar_f_star_computes_no_crossing_diagnostics():
    """MINOR-09: a missing-bar curve that crosses zero returns before crossings, monotonicity or a bracket are
    read from the invalid marked nets; the raw grid and the failure records stay, none determines a crossing."""
    f = vt.break_even_fee_curve(lambda fee: _bar_missing(1.0 - float(fee) / 275))
    assert f["value"] is None and f["classification"] == "unavailable_exit_bar_missing"
    assert f["downward_crossings"] is None and f["upward_crossings"] is None and f["monotone_on_grid"] is None
    assert "bracket_bps" not in f and f["crossing_diagnostics"].startswith("not computed")
    assert len(f["grid"]) == 41 and len(f["unliquidated_reruns"]) == 41
    assert not any(r["determines_crossing"] for r in f["unliquidated_reruns"])
    assert "EXIT_BAR_MISSING" in f["liquidation_rule"] and f["liquidation_rule"] == vt.FSTAR_LIQUIDATION_RULE


# --- judgment run (preregistration step 6) -----------------------------------------------------------------------

def _judgment_checks():
    out = {}
    for iv, name, sha in vt.JUDGMENT_PULLS:
        out[iv] = {"pull_dir_name": name, "pull_id": f"jid-{iv}", "verify_ok": True, "pull_json_sha256": sha,
                   "interval": iv, "provenance": "real", "market": "KRW-BTC",
                   "requested_start": vt.JUDGMENT_RANGE[0], "requested_end": vt.JUDGMENT_RANGE[1],
                   "at_or_after_requested_end": 0, "excluded_out_of_range": 85}
    return out


def test_judgment_window_constants_follow_the_preregistration():
    assert vt.JUDGMENT_FIRST_DAY + vt.DAY == vt.DEV_END  # decided 2024-04-01 00:02 (confirm delay), first fill in the window
    assert vt.JUDGMENT_LAST_DAY + 3 * vt.DAY == vt.JUDGMENT_END == datetime(2026, 10, 3, tzinfo=UTC)
    # the virtual exit (E0 time of LAST + 2 days) lies inside the window
    assert vt.MEASURE.ref_time(vt.JUDGMENT_LAST_DAY + vt.DAY) <= vt.JUDGMENT_END


def test_sample_end_bounds_every_series():
    daily, hourly = series([100] * 10, start=vt.DEV_END - 5 * DAY)  # crosses DEV_END
    with pytest.raises(LookAheadError):
        vt.require_sample_end(daily, vt.DEV_END)
    vt.require_sample_end(daily, vt.JUDGMENT_END)
    late, _ = series([100] * 3, start=vt.JUDGMENT_END - DAY)  # reaches into the excluded window
    with pytest.raises(LookAheadError):
        vt.require_sample_end(late, vt.JUDGMENT_END)
    with pytest.raises(vt.VtError):
        vt.require_sample_end(daily, datetime(2025, 1, 1, tzinfo=UTC))
    with pytest.raises(vt.VtError):
        vt.VtConfig(START, START, Decimal(1), ZERO, sample_end=datetime(2025, 1, 1, tzinfo=UTC))


def test_simulate_refuses_bars_after_dev_end_unless_the_judgment_end_is_set():
    closes = geometric(90, daily=0.002)
    start = vt.DEV_END - 70 * DAY
    daily, hourly = series(closes, start=start)
    first = start + 60 * DAY
    last = first + 15 * DAY
    tg = vt.compute_targets(daily, first, last, "fixed", None, Decimal(1))
    with pytest.raises(LookAheadError):
        vt.simulate_vt(daily, hourly, vt.VtConfig(first, last, Decimal(10_000_000), ZERO), tg)
    run_ok = vt.simulate_vt(daily, hourly, vt.VtConfig(first, last, Decimal(10_000_000), ZERO,
                                                       sample_end=vt.JUDGMENT_END), tg)
    assert run_ok.terminal_ok


def test_issue_judgment_permit_matches_the_step5_pulls(tmp_path):
    permit = vt.issue_judgment_permit(_judgment_checks(), tmp_path / "bars")
    doc = {"provenance": "real", "interval": "day", "pull_id": "jid-day", "market": "KRW-BTC",
           "requested_start": vt.JUDGMENT_RANGE[0], "requested_end": vt.JUDGMENT_RANGE[1]}
    assert permit.allows_pull(doc, vt.JUDGMENT_PULLS[0][2], tmp_path / "bars")
    assert not permit.allows_pull(doc | {"requested_end": vt.PULL_RANGE[1]}, vt.JUDGMENT_PULLS[0][2],
                                  tmp_path / "bars")
    for key, bad in (("pull_json_sha256", "0" * 64), ("verify_ok", False), ("requested_end", "2026-12-03T00:00:00Z"),
                     ("pull_dir_name", "day_other"), ("at_or_after_requested_end", 1),
                     ("at_or_after_requested_end", None), ("provenance", "fixture")):
        checks = _judgment_checks()
        checks["day"][key] = bad
        with pytest.raises(vt.VtError):
            vt.issue_judgment_permit(checks, tmp_path / "bars")


def _verdict_inputs(ann=(0.1, 0.08, 0.06), b5=0.05, mdd=0.15, fclass="root", fbps=120.0, held=0.6, reb=40,
                    vt_status="LIQUIDATED", b5_status="LIQUIDATED"):
    cells = []
    for s, a in zip(vt.SCENARIOS_USED, ann):
        for vol in vt.TARGET_VOLS:
            cells.append({
                "sigma_target": str(vol), "scenario": s, "fee_bps": 25, "capital_krw": str(vt.CAPITAL_JUDGED),
                "vt_m60": {"terminal": {"status": vt_status if s == "E1" else "LIQUIDATED"},
                           "annualized_net_log_return": {"value": a}, "daily_mdd": {"value": mdd},
                           "held_day_fraction": {"value": held}, "rebalances": reb},
                "b5_fixed_weight": {"weight": "0.4", "terminal": {"status": b5_status},
                                    "annualized_net_log_return": {"value": b5}},
            })
        cells.append({"sigma_target": str(vt.TARGET_VOL_JUDGED), "scenario": s, "fee_bps": 5,
                      "capital_krw": str(vt.CAPITAL_JUDGED)})
    fstar = [{"sigma_target": str(vt.TARGET_VOL_JUDGED), "scenario": s, "capital_krw": c,
              "break_even_fee": {"classification": fclass, "value_bps": fbps}}
             for s in vt.SCENARIOS_USED for c in (str(vt.CAPITAL_JUDGED), str(vt.CAPITAL_SENSITIVITY))]
    return cells, fstar


@pytest.mark.parametrize("kwargs, verdict", [
    ({}, "PAPER_CANDIDATE"),
    ({"mdd": 0.20}, "PAPER_CANDIDATE"),
    ({"mdd": 0.25}, "RISK_REVIEW"),
    ({"mdd": 0.30}, "RISK_REVIEW"),
    ({"mdd": 0.31}, "NOT_MET"),
    ({"mdd": 0.25, "b5": 0.2}, "NOT_MET"),
    ({"ann": (0.1, 0.08, -0.01)}, "NOT_MET"),
    ({"ann": (0.1, 0.0, 0.05)}, "NOT_MET"),
    ({"b5": 0.1}, "NOT_MET"),
    ({"fbps": 49.9}, "NOT_MET"),
    ({"fbps": 50.0}, "PAPER_CANDIDATE"),
    ({"fclass": "non_monotone", "fbps": 294.4}, "PAPER_CANDIDATE"),
    ({"fclass": "jump", "fbps": 60.0}, "PAPER_CANDIDATE"),
    ({"fclass": "above_2000_bp", "fbps": None}, "PAPER_CANDIDATE"),
    ({"fclass": "net_nonpositive_at_zero_fee", "fbps": None}, "NOT_MET"),
    ({"fclass": "unavailable_unliquidated_rerun", "fbps": None}, "NOT_EVALUABLE"),
    ({"fclass": "unavailable_exit_bar_missing", "fbps": None}, "NOT_EVALUABLE"),
    ({"held": 0.09}, "NOT_EVALUABLE"),
    ({"held": 0.10}, "PAPER_CANDIDATE"),
    ({"reb": 9}, "NOT_EVALUABLE"),
    ({"reb": 10}, "PAPER_CANDIDATE"),
    ({"vt_status": "UNLIQUIDATED"}, "NOT_EVALUABLE"),
    ({"b5_status": "EXIT_BAR_MISSING"}, "NOT_EVALUABLE"),
])
def test_judgment_verdict_follows_p1_to_p4(kwargs, verdict):
    out = vt.judgment_verdict(*_verdict_inputs(**kwargs))
    assert out["verdict"] == verdict
    assert out["judged"] == {"sigma_target": "0.20", "fee_bps": 25, "capital_krw": "10000000", "scenario": "E0",
                             "stress": ["E1", "E2"]}
    if verdict == "NOT_EVALUABLE":
        assert out["not_evaluable_reasons"]
    else:
        assert out["not_evaluable_reasons"] == []


def test_judgment_verdict_uses_only_the_judged_cells():
    cells, fstar = _verdict_inputs()
    # a failing sigma* 40 % cell does not change the verdict
    for c in cells:
        if c.get("sigma_target") == "0.40":
            c["vt_m60"]["annualized_net_log_return"]["value"] = -1.0
    assert vt.judgment_verdict(cells, fstar)["verdict"] == "PAPER_CANDIDATE"
    with pytest.raises(vt.VtError):
        vt.judgment_verdict([c for c in cells if c.get("scenario") != "E2"], fstar)


def test_run_judgment_smoke_on_synthetic_bars(monkeypatch):
    first = datetime(2026, 8, 15, tzinfo=UTC)
    monkeypatch.setattr(vt, "JUDGMENT_FIRST_DAY", first)  # a short window keeps the test fast
    daily, hourly = synthetic_bars(datetime(2026, 5, 1, tzinfo=UTC), vt.JUDGMENT_END, seed=11, label="vt-m60-j")
    out = vt.run_judgment(daily, hourly)
    assert out["schema"] == vt.SCHEMA_JUDGMENT and out["labels"][0] == "SYNTHETIC / NOT_EVIDENCE"
    assert out["sample"]["first_signal_day"] == "2026-08-15T00:00:00Z"
    assert out["sample"]["last_signal_day"] == "2026-09-30T00:00:00Z"
    assert out["sample"]["g_end"] == "2026-10-03T00:00:00Z"
    assert len(out["cells"]) == 36 and len(out["break_even_fee"]) == 12
    assert out["verdict"]["verdict"] in ("PAPER_CANDIDATE", "RISK_REVIEW", "NOT_MET", "NOT_EVALUABLE")
    assert out["verdict"] == vt.judgment_verdict(out["cells"], out["break_even_fee"])
    judged = [c for c in out["cells"] if c["judged_cell"]][0]
    assert judged["vt_m60"]["last_ref"] == "2026-10-02T01:00:00Z"  # virtual exit at M(E + 1)


def test_run_judgment_refuses_the_excluded_window():
    daily, hourly = synthetic_bars(datetime(2026, 5, 1, tzinfo=UTC), vt.JUDGMENT_END + 2 * DAY, seed=3,
                                   label="vt-m60-x")
    with pytest.raises(LookAheadError):
        vt.run_judgment(daily, hourly)


# --- PR #74 review 1 ---------------------------------------------------------------------------------------------

def _fstar_cells(curve_result):
    cells, fstar = _verdict_inputs()
    for f in fstar:
        f["break_even_fee"] = curve_result
    return cells, fstar


@pytest.mark.parametrize("zero_bps, p4", [(50, True), (49.999, False), (50.001, True), (100, True)])
def test_break_even_fee_at_the_50_bp_boundary_reaches_p4(zero_bps, p4):
    """MAJOR-01: an exact 50 bp crossing (a grid point with net exactly 0) is returned as 50, not the bracket
    midpoint 49.9999985; crossings just below or above 50 bp stay on their side."""
    curve = vt.break_even_fee_curve(lambda f: 1.0 - float(f) / zero_bps)
    assert curve["value_bps"] == pytest.approx(zero_bps, abs=1e-5)
    if zero_bps in (50, 100):
        assert curve["value_bps"] == zero_bps and curve["classification"] == "root"
    out = vt.judgment_verdict(*_fstar_cells(curve))
    assert out["conditions"]["P4"]["pass"] is p4
    assert out["verdict"] == ("PAPER_CANDIDATE" if p4 else "NOT_MET")


def _runner():
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "tools" / "vt_m60_judgment_run.py"
    spec = importlib.util.spec_from_file_location("vt_m60_judgment_run_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # dataclasses resolve annotations through sys.modules
    spec.loader.exec_module(mod)
    return mod


def _prepared(r, end=None, start=datetime(2026, 5, 1, tzinfo=UTC)):
    daily, hourly = synthetic_bars(start, end or vt.JUDGMENT_END, seed=5, label="vt-m60-runner")
    return r.Prepared(daily, hourly, None, {"required_all_pass": True}, {"code_state": {"commit": "c0ffee"}})


SENTINEL = "SENTINEL_RESULT_7c1e"


def _short_window(monkeypatch):
    monkeypatch.setattr(vt, "JUDGMENT_FIRST_DAY", datetime(2026, 8, 15, tzinfo=UTC))


def test_runner_uses_one_study_wide_marker_directory():
    """review 2 BLOCKER-01: the marker directory is a fixed constant, independent of pull_root and out_root."""
    import inspect
    r = _runner()
    assert str(r.STATE_DIR).replace("\\", "/") == "C:/MoneyLab-state/vt_m60_judgment"
    assert inspect.signature(r.main).parameters["marker_root"].default is None  # None = STATE_DIR at call time
    assert "pull_root" not in inspect.signature(r.claim_run).parameters
    assert "pull_root" not in inspect.signature(r.execute).parameters


def test_runner_claims_after_preflight_and_runs_the_engine_once(tmp_path, monkeypatch, capsys):
    _short_window(monkeypatch)
    r = _runner()
    markers, calls = tmp_path / "state", []

    def engine(daily, hourly, *, permit):
        assert (markers / r.MARKER_STARTED).exists()  # claimed before the computation
        calls.append(1)
        return {"verdict": {"verdict": SENTINEL}, "value": SENTINEL}

    sums = r.execute(_prepared(r), tmp_path / "data-root-A" / "run-1", markers, engine)
    assert calls == [1] and set(sums) == {"SHA256SUMS.txt", "manifest.json", "quality.json", "result.json"}
    assert (markers / r.MARKER_FINISHED).exists()
    for name in sums:
        assert not os.access(tmp_path / "data-root-A" / "run-1" / name, os.W_OK)
    out = capsys.readouterr()
    assert SENTINEL not in out.out and SENTINEL not in out.err  # output discipline
    # a second attempt from another data root and output parent is refused before the engine
    with pytest.raises(r.RunClaimedError):
        r.execute(_prepared(r), tmp_path / "data-root-B" / "run-2", markers, engine)
    assert calls == [1]


@pytest.mark.parametrize("case", ["excluded_window", "real_without_permit"])
def test_runner_preflight_failure_does_not_consume_the_run(tmp_path, monkeypatch, case):
    """review 2 MAJOR-02: the engine's own input checks run before the claim."""
    _short_window(monkeypatch)
    r = _runner()
    markers, calls = tmp_path / "state", []
    if case == "excluded_window":
        prep = _prepared(r, end=vt.JUDGMENT_END + DAY)
    else:
        d, h = synthetic_bars(datetime(2026, 5, 1, tzinfo=UTC), vt.JUDGMENT_END, seed=5, label="x", kind="real")
        prep = r.Prepared(d, h, None, {}, {})
    with pytest.raises(r.StopRun, match="preflight"):
        r.execute(prep, tmp_path / "out", markers, lambda *a, **k: calls.append(1))
    assert calls == [] and not (markers / r.MARKER_STARTED).exists()
    r.execute(_prepared(r), tmp_path / "out2", markers, lambda *a, **k: {"ok": True})  # the run is still available


def _drop_hours(hourly, keep):
    hours = [b for b in hourly.bars if keep(b)]
    return BarSeries.build(hours, provenance_for(hours, "synthetic", "t"))


def test_missing_final_e0_bar_ends_not_evaluable_with_or_without_later_hours(monkeypatch):
    """review 3 MAJOR-03: no pre-run STOP for a missing final E0 bar; the engine's EXIT_BAR_MISSING ->
    NOT_EVALUABLE applies whether or not hourly bars follow the gap."""
    _short_window(monkeypatch)
    daily, hourly = synthetic_bars(datetime(2026, 5, 1, tzinfo=UTC), vt.JUDGMENT_END, seed=5, label="vt-m60-runner")
    final_bar = vt.MEASURE.ref_time(vt.JUDGMENT_LAST_DAY + DAY) - timedelta(hours=1)
    gap_only = _drop_hours(hourly, lambda b: b.start_utc != final_bar)
    truncated = _drop_hours(hourly, lambda b: b.start_utc < final_bar)
    for h in (gap_only, truncated):
        vt.judgment_preflight(daily, h)  # no STOP
        out = vt.run_judgment(daily, h)
        e0 = [c for c in out["cells"] if c["judged_cell"]][0]
        assert e0["vt_m60"]["terminal"]["status"] == vt.TERMINAL_EXIT_BAR_MISSING
        assert out["verdict"]["verdict"] == "NOT_EVALUABLE"


def test_claim_write_failures_leave_the_run_unused(tmp_path, monkeypatch):
    """review 3 MAJOR-02: a failed write, sync or link publishes nothing."""
    r = _runner()
    markers = tmp_path / "state"
    markers.mkdir()

    def boom(*a, **k):
        raise OSError(28, "No space left on device")

    for name in ("fsync", "link"):
        with monkeypatch.context() as m:
            m.setattr(r.os, name, boom)
            with pytest.raises(OSError):
                r.claim_run(markers, {"attempt": name})
        assert not (markers / r.MARKER_STARTED).exists()
        assert list(markers.iterdir()) == []  # no temporary file left
    r.claim_run(markers, {"attempt": "ok"})
    assert (markers / r.MARKER_STARTED).exists()


def test_execute_reports_a_failed_claim_without_consuming_the_run(tmp_path, monkeypatch):
    _short_window(monkeypatch)
    r = _runner()
    markers, calls = tmp_path / "state", []

    def boom(*a, **k):
        raise OSError(28, "No space left on device")

    with monkeypatch.context() as m:
        m.setattr(r.os, "link", boom)
        with pytest.raises(r.StopRun, match="not used"):
            r.execute(_prepared(r), tmp_path / "out", markers, lambda *a, **k: calls.append(1))
    assert calls == [] and not (markers / r.MARKER_STARTED).exists()


def test_main_twice_with_two_pull_roots_runs_once(tmp_path, monkeypatch, capsys):
    """review 3 MINOR-05: main() with two distinct pull roots and unrelated output parents shares STATE_DIR."""
    _short_window(monkeypatch)
    r = _runner()
    monkeypatch.setattr(r, "STATE_DIR", tmp_path / "state")
    prepared, engine_calls = [], []

    def fake_prepare(pull_root, out_root, marker_root):
        prepared.append(pull_root)
        assert marker_root == tmp_path / "state"
        return _prepared(r)

    def fake_engine(daily, hourly, *, permit):
        engine_calls.append(1)
        return {"value": SENTINEL}

    monkeypatch.setattr(r, "prepare", fake_prepare)
    monkeypatch.setattr(vt, "run_judgment", fake_engine)
    assert r.main([str(tmp_path / "A" / "data" / "raw" / "upbit" / "candles_v06"), str(tmp_path / "X" / "run")]) == 0
    assert r.main([str(tmp_path / "B" / "data" / "raw" / "upbit" / "candles_v06"), str(tmp_path / "Y" / "run")]) == 2
    assert len(prepared) == 1 and engine_calls == [1]
    out = capsys.readouterr().out
    assert "already started" in out and SENTINEL not in out


def test_an_engine_failure_keeps_the_claim(tmp_path, monkeypatch):
    _short_window(monkeypatch)
    r = _runner()
    markers = tmp_path / "state"

    def broken(*a, **k):
        raise KeyboardInterrupt  # interrupted mid-run

    with pytest.raises(KeyboardInterrupt):
        r.execute(_prepared(r), tmp_path / "out", markers, broken)
    assert (markers / r.MARKER_STARTED).exists() and not (markers / r.MARKER_FINISHED).exists()
    with pytest.raises(r.RunClaimedError):
        r.execute(_prepared(r), tmp_path / "out-retry", markers, lambda *a, **k: {"ok": True})


def test_main_stops_before_any_check_when_the_run_was_claimed(tmp_path, capsys):
    r = _runner()
    markers = tmp_path / "state"
    markers.mkdir()
    (markers / r.MARKER_STARTED).write_text("{}", encoding="utf-8")
    assert r.main([str(tmp_path / "pulls"), str(tmp_path / "out")], marker_root=markers) == 2
    assert "already started" in capsys.readouterr().out and not (tmp_path / "out").exists()


def test_concurrent_claims_admit_exactly_one_run(tmp_path):
    import threading
    r = _runner()
    markers = tmp_path / "m"
    markers.mkdir()
    wins, losses = [], []
    barrier = threading.Barrier(8)

    def attempt(i):
        barrier.wait()
        try:
            r.claim_run(markers, {"attempt": i})
            wins.append(i)
        except r.RunClaimedError:
            losses.append(i)

    threads = [threading.Thread(target=attempt, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(wins) == 1 and len(losses) == 7


def _boundary_series(dev_last_day=None, jdg_day_start=None, jdg_hour_start=None):
    d = vt.DEV_END
    dev, _ = series([100] * 3, start=(dev_last_day or d - DAY) - 2 * DAY)
    jd, _ = series([100] * 3, start=jdg_day_start or d)
    _, jh = series([100] * 3, start=jdg_hour_start or d)
    return dev, jd, jh


@pytest.mark.parametrize("bars, series_kw, n", [
    ({"d0": "2024-04-01T00:00:00Z", "g_start": "2024-04-01T00:00:00Z"}, {}, 0),
    ({"d0": "2024-04-02T00:00:00Z", "g_start": "2024-04-01T00:00:00Z"}, {}, 1),
    ({"d0": "2024-04-01T00:00:00Z", "g_start": "2024-04-03T00:00:00Z"}, {}, 1),
    ({"d0": "2024-04-01T00:00:00Z", "g_start": "2024-04-01T00:00:00Z"},
     {"dev_last_day": datetime(2024, 3, 30, tzinfo=UTC)}, 1),
    ({"d0": "2024-04-01T00:00:00Z", "g_start": "2024-04-01T00:00:00Z"},
     {"jdg_day_start": datetime(2024, 4, 2, tzinfo=UTC)}, 1),
    ({"d0": "2024-04-01T00:00:00Z", "g_start": "2024-04-01T00:00:00Z"},
     {"jdg_hour_start": datetime(2024, 4, 2, tzinfo=UTC)}, 1),
])
def test_boundary_problems_flag_each_window_start_mismatch(bars, series_kw, n):
    """review 1 MINOR-02 / review 2 test gap 3: each boundary condition on its own."""
    r = _runner()
    assert len(r.boundary_problems(bars, *_boundary_series(**series_kw))) == n


@pytest.mark.parametrize("name, curve, cls, value", [
    ("zero_at_zero_fee", lambda f: -float(f) / 100, "net_nonpositive_at_zero_fee", None),
    ("jump_onto_zero", lambda f: 1.0 if f < 100 else 0.0, "jump", 100.0),
    ("non_monotone_exact_zero", lambda f: 1 - float(f) / 100 if f <= 100 else (float(f) - 100) / 200,
     "non_monotone", 100.0),
])
def test_exact_zero_crossings_keep_their_classification(name, curve, cls, value):
    """review 3 MINOR-06: an exact zero is not automatically a verified root."""
    out = vt.break_even_fee_curve(curve)
    assert out["classification"] == cls
    assert out["value_bps"] == value
    assert out["verified_root"] is False


def test_exact_zero_at_an_unliquidated_bracket_point_is_unavailable():
    out = vt.break_even_fee_curve(lambda f: _unliq(0.0) if f == 100 else 1 - float(f) / 100)
    assert out["classification"] == "unavailable_unliquidated_rerun" and out["value_bps"] is None



def _failing_temp_remove(r, monkeypatch):
    """Fail every removal of the temporary marker, through os.remove and os.unlink (Path.unlink) alike."""
    real = {name: getattr(r.os, name) for name in ("remove", "unlink")}

    def make(name):
        def fail(path, *a, **k):
            if ".RUN_STARTED.json." in str(path):
                raise PermissionError(13, "held by another process")
            return real[name](path, *a, **k)
        return fail

    for name in real:
        monkeypatch.setattr(r.os, name, make(name))


def test_temp_cleanup_failure_after_publication_still_runs_once(tmp_path, monkeypatch, capsys):
    """reviews 4/5 MAJOR-02: a successful link is the claim point; a failed temp removal must not stop the run."""
    _short_window(monkeypatch)
    r = _runner()
    markers, calls = tmp_path / "state", []
    _failing_temp_remove(r, monkeypatch)
    r.execute(_prepared(r), tmp_path / "out", markers, lambda *a, **k: calls.append(1) or {"ok": True})
    assert calls == [1]
    assert json.loads((markers / r.MARKER_STARTED).read_text(encoding="utf-8"))["status"] == "STARTED"
    assert "warning: temporary marker" in capsys.readouterr().out
    with pytest.raises(r.RunClaimedError):
        r.execute(_prepared(r), tmp_path / "out2", markers, lambda *a, **k: calls.append(1))
    assert calls == [1]


def test_broken_stdout_after_publication_still_runs_once(tmp_path, monkeypatch):
    """review 5 MAJOR-02: nothing printed between the claim and the engine; a broken stdout cannot stop the run."""
    _short_window(monkeypatch)
    r = _runner()
    markers, calls = tmp_path / "state", []
    _failing_temp_remove(r, monkeypatch)

    def broken_print(*a, **k):
        raise BrokenPipeError(32, "broken pipe")

    monkeypatch.setattr(r, "print", broken_print, raising=False)
    sums = r.execute(_prepared(r), tmp_path / "out", markers, lambda *a, **k: calls.append(1) or {"ok": True})
    assert calls == [1] and "result.json" in sums and (markers / r.MARKER_FINISHED).exists()
    with pytest.raises(r.RunClaimedError):
        r.execute(_prepared(r), tmp_path / "out2", markers, lambda *a, **k: calls.append(1))
    assert calls == [1]


def test_stored_marker_note_says_completion_is_unconfirmed(tmp_path, monkeypatch):
    """review 4 NOTE-02 (separate from the cleanup tests)."""
    _short_window(monkeypatch)
    r = _runner()
    markers = tmp_path / "state"
    r.execute(_prepared(r), tmp_path / "out", markers, lambda *a, **k: {"ok": True})
    note = json.loads((markers / r.MARKER_STARTED).read_text(encoding="utf-8"))["note"]
    assert "completion is unconfirmed" in note and "unopened" in note and "without a result" not in note


def test_losing_claim_with_cleanup_failure_is_still_refused(tmp_path, monkeypatch):
    r = _runner()
    markers = tmp_path / "state"
    markers.mkdir()
    r.claim_run(markers, {"attempt": 1})
    _failing_temp_remove(r, monkeypatch)
    with pytest.raises(r.RunClaimedError):
        r.claim_run(markers, {"attempt": 2})
