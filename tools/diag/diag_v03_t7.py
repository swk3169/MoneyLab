"""ECON-SCREEN-V06-03 T7 platform diagnostic (input for a Windows/Linux comparison).

SYNTHETIC / NOT_EVIDENCE: synthetic bars from econ_screen.synthetic_bars only; no market data; not a research
result. Usage: python -B -P diag_v03_t7.py <new result file>. The result file is created new ("x" mode) and is
never overwritten. Stdout carries digests, counts and status only; float.hex values go to the result file.

Layers:
  L0  generator float path (gauss draw, exp factor, price, int(price)) replayed in synthetic_bars' draw order
  L1  synthetic bars as built by the code under test
  L2d discrete results per combination (named fields: times, values, reasons, sides, kinds, flags, positions)
  L2n numeric results per combination (named fields: prices, quantities, cash, costs, equity, signal detail)
  L3m metrics per combination (each top-level key of the run_matrix row), L3f screen_flags per rule
  L4  the T7 bytes exactly as the test builds and serializes them
"""
from __future__ import annotations

import decimal
import hashlib
import json
import math
import platform
import random
import sys
import time
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

T_START = time.perf_counter()
EXPECTED_T7 = "2ad46540d49e5709e4fc9a0a0b9e2ca780184e6e9c2f0dcb730059e88b82f60c"
OUT = Path(sys.argv[1])
if OUT.exists():
    raise SystemExit(f"result file already exists: {OUT}")

import moneylab  # noqa: E402
from moneylab.backtest import econ_screen as es  # noqa: E402
from moneylab.backtest import settings as settings_mod  # noqa: E402
from moneylab.backtest.portfolio import RunConfig, simulate  # noqa: E402
from moneylab.backtest.settings import DEFAULT_SETTINGS_FILE, cost_model, load_cost_settings  # noqa: E402


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canon(x):
    """Explicit typed form for the diagnostic digests only (never for the T7 bytes). Unknown types raise."""
    if x is None or isinstance(x, (bool, str)):
        return x
    if isinstance(x, int):
        return x
    if isinstance(x, float):
        if not math.isfinite(x):
            raise ValueError("non-finite float")
        return {"$float": x.hex()}
    if isinstance(x, Decimal):
        if not x.is_finite():
            raise ValueError("non-finite Decimal")
        return {"$decimal": str(x)}
    if isinstance(x, datetime):
        if x.utcoffset() != timedelta(0):
            raise ValueError("datetime is not UTC-aware")
        return {"$utc": x.isoformat()}
    if isinstance(x, (list, tuple)):
        return [canon(v) for v in x]
    if isinstance(x, dict):
        if not all(isinstance(k, str) and not k.startswith("$") for k in x):
            raise TypeError("dict keys must be strings that do not start with $")
        return {k: canon(v) for k, v in x.items()}
    raise TypeError(f"unhandled type {type(x).__name__}")


def digest(x) -> str:
    return sha(json.dumps(canon(x), sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                          allow_nan=False).encode("utf-8"))


def float_paths(x, path: str = "$") -> Iterator[tuple[str, str]]:
    """(JSON path, float.hex) for every float in a JSON-like value, keys in sorted order."""
    if x is None or isinstance(x, bool):
        return
    if isinstance(x, float):
        yield path, x.hex()
    elif isinstance(x, dict):
        for k in sorted(x):
            yield from float_paths(x[k], f"{path}.{k}")
    elif isinstance(x, (list, tuple)):
        for i, v in enumerate(x):
            yield from float_paths(v, f"{path}[{i}]")


def file_sha(p: str) -> str | None:
    try:
        return sha(Path(p).read_bytes())
    except OSError:
        return None


ctx = decimal.getcontext()
env = {
    "python_version": sys.version,
    "implementation": sys.implementation.name,
    "platform": platform.platform(),
    "machine": platform.machine(),
    "libc_ver": list(platform.libc_ver()),
    "float_repr_style": sys.float_repr_style,
    "float_info": list(sys.float_info),
    "executable_sha256": file_sha(sys.executable),
    "base_executable_sha256": file_sha(getattr(sys, "_base_executable", sys.executable)),
    "flags": {"dont_write_bytecode": sys.flags.dont_write_bytecode, "safe_path": sys.flags.safe_path,
              "utf8_mode": sys.flags.utf8_mode, "isolated": sys.flags.isolated},
    "decimal_context": {"prec": ctx.prec, "rounding": ctx.rounding, "Emin": ctx.Emin, "Emax": ctx.Emax,
                        "capitals": ctx.capitals, "clamp": ctx.clamp,
                        "traps": sorted(t.__name__ for t, on in ctx.traps.items() if on),
                        "flags_at_start": sorted(t.__name__ for t, on in ctx.flags.items() if on)},
    "import_paths": {"moneylab": moneylab.__file__, "econ_screen": es.__file__,
                     "settings": settings_mod.__file__},
    "settings_file": settings_mod.settings_hashes(DEFAULT_SETTINGS_FILE),
}

# Same inputs as tests/test_econ_screen.py::test_v03_t7_economic_results_equal_the_pre_change_golden
spec = replace(es.LOCKED_SPEC, requested_start=datetime(2018, 12, 1, tzinfo=UTC),
               requested_end=datetime(2021, 1, 1, tzinfo=UTC), rules=("M20", "R5"), fees_bps=(0, 25),
               capitals_krw=(Decimal(1_000_000), Decimal(10_000_000)), b1_draws=5, min_eval_days=365,
               min_round_trips=2)
START = datetime(2019, 1, 1, tzinfo=UTC)

# ---- L0: generator float path, replayed in synthetic_bars' draw order (gauss, then randint x3 per hour)
rng = random.Random("7|E2E")
price = 50_000_000.0
l0_rows: list[str] = []
t = START
while t < spec.requested_end:
    for _ in range(24):
        g = rng.gauss(0.0, 0.01)
        e = math.exp(g)
        price = max(1_000.0, price * e)
        l0_rows.append(f"{g.hex()} {e.hex()} {price.hex()} {int(price)}")
        rng.randint(0, 50_000)
        rng.randint(0, 50_000)
        rng.randint(1, 10_000_000)
    t += timedelta(days=1)

# ---- L1: synthetic bars from the code under test
daily, hourly = es.synthetic_bars(START, spec.requested_end, seed=7, label="E2E", kind="fixture")


def bar_row(b) -> list:
    return [b.market, b.interval, b.start_utc, b.open, b.high, b.low, b.close, b.value_krw, b.volume, b.last_tick_ms]


l0_matches_hourly_close = [int(r.split()[3]) for r in l0_rows] == [int(b.close) for b in hourly.bars]
hour_by_month: dict[str, list] = {}
for b in hourly.bars:
    hour_by_month.setdefault(b.start_utc.strftime("%Y-%m"), []).append(bar_row(b))
L1 = {"day_sha256": digest([bar_row(b) for b in daily.bars]), "n_day": len(daily.bars),
      "hour_sha256": digest([bar_row(b) for b in hourly.bars]), "n_hour": len(hourly.bars),
      "hour_by_month_sha256": {m: digest(rows) for m, rows in sorted(hour_by_month.items())}}

# ---- L4 first (fresh process state, as GOLDEN_COMMAND ran): the T7 bytes exactly as the test builds them
combos = es.run_matrix(daily, hourly, spec, DEFAULT_SETTINGS_FILE)
flags = es.screen_flags(combos, spec, True)
excluded = ("null_last_tick_bar_use",)
doc = {"combos": [{k: v for k, v in c.items() if k not in excluded} for c in combos], "flags": flags}
data = json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
t7 = sha(data)
doc_floats = list(float_paths(doc))

# ---- L3: metrics per combination (top-level keys of each T7 row) and screen_flags per rule


def combo_key(rule: str, scenario: str, fee: int, capital: str) -> str:
    return f"{rule}/{scenario}/{fee}/{capital}"


L3m = {}
for c, row in zip(combos, doc["combos"]):
    L3m[combo_key(c["rule"], c["scenario"], c["fee_bps"], c["capital_krw"])] = {
        "sha256": digest(row), "keys": {k: digest(v) for k, v in sorted(row.items())},
        "n_floats": sum(1 for _ in float_paths(row))}
L3f = {"sha256": digest(flags), "rules": {r: digest(v) for r, v in sorted(flags.items())}}

# ---- L2: one more simulate per combination, same loop, order and arguments as run_matrix
settings, _ = load_cost_settings(DEFAULT_SETTINGS_FILE)
first, last = spec.first_signal_day(daily.first_start), spec.last_signal_day
L2d, L2n = {}, {}
order = []
for rule in spec.rules:
    for scenario in spec.scenarios:
        for fee in spec.fees_bps:
            for capital in spec.capitals_krw:
                key = combo_key(rule, scenario, fee, str(capital))
                order.append(key)
                costs, verified = cost_model(settings, fee, scenario, capital, fee_basis="inclusive")
                cfg = RunConfig(rule, first, last, capital, costs, scenario=scenario,
                                fill_substitution="prereg_6_3", capacity_verified=verified)
                res = simulate(daily, hourly, cfg)
                led = res.ledger
                discrete = {
                    "signals": [[s.rule, s.day, s.decided_at, s.value, s.reason] for s in res.signals],
                    "trades": [[tr.leg, tr.side, tr.day, tr.signal_time, tr.order_time, tr.fill_time,
                                tr.fill_bar_start, tr.virtual, tr.scenario, tr.fill_kind, tr.fee_basis]
                               for tr in led.trades],
                    "unfilled": [[u.day, u.order_time, u.side, u.reason] for u in led.unfilled],
                    "cancelled": [[u.day, u.order_time, u.side, u.reason] for u in led.cancelled],
                    "daily": [[d.ref_time, d.price_source, d.position] for d in led.daily],
                }
                numeric = {
                    "initial_cash": led.initial_cash,
                    "signal_detail": [s.detail for s in res.signals],
                    "trades": [[tr.ref_price, tr.exec_price, tr.quantity, tr.fee, tr.slippage_cost, tr.impact_cost,
                                tr.cash_before, tr.cash_after, tr.qty_before, tr.qty_after] for tr in led.trades],
                    "daily": [[d.price, d.cash, d.quantity, d.equity_before_trade, d.equity] for d in led.daily],
                }
                L2d[key] = {"sha256": digest(discrete), "parts": {k: digest(v) for k, v in discrete.items()},
                            "counts": {k: len(v) for k, v in discrete.items()}}
                L2n[key] = {"sha256": digest(numeric),
                            "parts": {k: digest(v) for k, v in numeric.items() if k != "initial_cash"}}
same_order = order == list(L3m)

elapsed = time.perf_counter() - T_START
result = {
    "label": "SYNTHETIC / NOT_EVIDENCE",
    "source_head_expected": "bf8f793072b1f6fc666810e45ef26a03f00eb782",
    "env": env,
    "L0": {"sha256": sha("\n".join(l0_rows).encode("utf-8")), "count": len(l0_rows),
           "matches_hourly_close": l0_matches_hourly_close, "rows": l0_rows},
    "L1": L1,
    "L2_discrete": L2d,
    "L2_numeric": L2n,
    "L2_order_equals_L3_order": same_order,
    "L3_metrics": L3m,
    "L3_flags": L3f,
    "L4": {"t7_sha256": t7, "expected": EXPECTED_T7, "match": t7 == EXPECTED_T7, "n_combos": len(combos),
           "bytes": len(data), "n_floats": len(doc_floats)},
    "float_hex_paths": doc_floats,
    "elapsed_s": round(elapsed, 3),
}
with OUT.open("x", encoding="utf-8", newline="\n") as f:
    json.dump(result, f, sort_keys=True, indent=1, ensure_ascii=False, allow_nan=False)
    f.write("\n")

print("STATUS SYNTHETIC / NOT_EVIDENCE")
print("IMPORT econ_screen", es.__file__)
print("L0", result["L0"]["sha256"], "count", len(l0_rows), "matches_hourly_close", l0_matches_hourly_close)
print("L1_day", L1["day_sha256"], "n", L1["n_day"])
print("L1_hour", L1["hour_sha256"], "n", L1["n_hour"])
print("L2_discrete", digest({k: v["sha256"] for k, v in L2d.items()}), "combos", len(L2d))
print("L2_numeric", digest({k: v["sha256"] for k, v in L2n.items()}), "combos", len(L2n))
print("L2_order_equals_L3_order", same_order)
print("L3_metrics", digest({k: v["sha256"] for k, v in L3m.items()}), "combos", len(L3m))
print("L3_flags", L3f["sha256"], "rules", len(L3f["rules"]))
print("L4_T7", t7, "MATCH" if t7 == EXPECTED_T7 else "MISMATCH", "combos", len(combos), "bytes", len(data),
      "floats", len(doc_floats))
print("ELAPSED_S", f"{elapsed:.1f}")
print("RESULT_FILE_SHA256", sha(OUT.read_bytes()))
