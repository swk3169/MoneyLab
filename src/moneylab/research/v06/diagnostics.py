"""Follow-up diagnostics D-a, D-b, D-c for the v0.6 Monte Carlo Stage 1 (SYNTHETIC, NOT_EVIDENCE).

Stage 1 failed V2, V3, V6 (track A+B) and V7. These studies look for causes. They do not re-judge
Stage 1, and they are not the final validation of any revised test: that has to be a separate
Stage 2 with its own data and pre-set criteria.

  D-a  tail asymmetry of the centred stationary bootstrap (H1 upper tail, futility lower tail).
       A ladder of DGPs where each step adds one factor; the null is exact by construction in
       L0-L5 (no truth estimation). Existing centred p-values and studentized p-values come from
       the same resamples. L6 re-runs Stage 1 paths (same seeds) and must reproduce Stage 1's p1.
  D-b  bias of the B1 matched random exposure test. Many lookbacks x window lengths on paths with
       no timing ability (true long-run excess is exactly 0), with three position sources: the
       real signal, the same signal circularly shifted (same exposure, timing broken) and the same
       rule run on an independent path (exposure independent of the window's returns).
  D-c  standard error of the scenario truth. Independent truth paths at the Stage 1 calibrated
       edge, a dependence-aware within-path SE, and a check that Stage 1's truth is reproduced.

Studentized bootstrap (D-a): the standard error of a mean is the non-overlapping batch-means
estimator with batch length floor(sqrt(n)), computed the same way on the original series and on
every resampled series (resample = the concatenated stationary-bootstrap blocks, in order). The
statistic is t = (m - c) / se and the resampled pivot t* = (m* - m) / se*.

Run: python -m moneylab.research.v06.diagnostics {da,db,dc} --help
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import random
import subprocess
import sys
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path as FsPath
from typing import Any

from moneylab import __version__
from moneylab.research.stats import _blocks, _Prefix, derived_seed
from moneylab.research.v06.montecarlo import Costs, Layout
from moneylab.research.v06.procedures import (
    ANNUALIZATION_DAYS,
    STRATEGIES,
    _mc_p,
    annual_sharpe,
    b1_means,
    futility_delta,
    futility_pvalue,
    h1_pvalue,
    maxt_futility_pvalue,
    mean,
    randomization_pvalues,
    runs,
    sd,
    segment_returns,
    signals,
)
from moneylab.research.v06.synthetic import (
    DGP,
    SCENARIOS,
    Path,
    add_drift,
    draw_noise,
    make_path,
    min_warmup,
    segment_market_positions,
    strategy_signals,
    true_metrics,
)

EVIDENCE = "SYNTHETIC / NOT_EVIDENCE (diagnostic of the v0.6 Monte Carlo; does not change Stage 1 verdicts)"
PILOT_NOTE = "PILOT: checks run stability, reproducibility and output format only; not statistical evidence"
SCHEMA = "moneylab.research_v06_diag/1"

# Separate root seeds per diagnostic (Stage 1 used 20261012; it is only read, for reproduction).
STAGE1_SEED = 20261012
DA_SEED = 20261013
DB_SEED = 20261014
DC_SEED = 20261015

WARMUP = Layout().warmup
GARCH_T = DGP()
NORMAL = DGP(garch_alpha=0.0, garch_beta=0.0, t_df=None)
NAN = float("nan")


# --- studentized stationary bootstrap ----------------------------------------------------------------

def batch_length(n: int) -> int:
    return max(2, math.isqrt(n))


def _se_from_batch_sums(sums: Sequence[float], batch: int) -> float:
    nb = len(sums)
    if nb < 2:
        return NAN
    means = [s / batch for s in sums]
    g = sum(means) / nb
    return math.sqrt(sum((x - g) ** 2 for x in means) / (nb - 1) / nb)


def batch_se(x: Sequence[float], batch: int) -> float:
    """Batch-means standard error of the mean: non-overlapping batches of `batch` rows, the
    remainder (< batch rows at the end) left out."""
    nb = len(x) // batch
    return _se_from_batch_sums([sum(x[j * batch:(j + 1) * batch]) for j in range(nb)], batch)


def resample_with_se(series: Sequence[Sequence[float]], *, mean_block: float, resamples: int, seed: int,
                     batch: int) -> tuple[list[list[float]], list[list[float]]]:
    """Resampled means AND batch-means SEs of every series, with one shared set of stationary
    bootstrap blocks per resample. The means are bit-identical to procedures.bootstrap_means with
    the same seed (same block draws, same summation order). Returns (means, ses), each
    [series][resample]."""
    n = len(series[0])
    if n == 0 or any(len(s) != n for s in series):
        raise ValueError("series must be non-empty and of equal length")
    pre = _Prefix(*series)
    rng = random.Random(seed)
    k = len(series)
    nb = n // batch
    used = nb * batch
    means = [[0.0] * resamples for _ in range(k)]
    ses = [[0.0] * resamples for _ in range(k)]
    for b in range(resamples):
        blocks = _blocks(n, mean_block, rng)
        sums = [0.0] * k
        for start, length in blocks:
            for i in range(k):
                sums[i] += pre.block(i, start, length)
        segs = []                      # (batch index, start, length) pieces of the resampled sequence
        pos = 0
        for start, length in blocks:
            while length > 0 and pos < used:
                j = pos // batch
                take = min(length, (j + 1) * batch - pos)
                segs.append((j, start, take))
                start = (start + take) % n
                length -= take
                pos += take
            if pos >= used:
                break
        for i in range(k):
            bs = [0.0] * nb
            for j, s, ln in segs:
                bs[j] += pre.block(i, s, ln)
            means[i][b] = sums[i] / n
            ses[i][b] = _se_from_batch_sums(bs, batch)
    return means, ses


def _t(diff: float, se: float) -> float:
    if se > 0:
        return diff / se
    return 0.0 if diff == 0 else math.copysign(math.inf, diff)


def upper_p_centred(m: float, means: Sequence[float], centre: float = 0.0) -> float:
    """H0 mu <= centre, centred bootstrap (centre 0 is procedures.h1_pvalue)."""
    if centre == 0.0:
        return h1_pvalue(m, means)
    return _mc_p(sum(1 for x in means if x - m >= m - centre), len(means))


def upper_p_student(m: float, se: float, means: Sequence[float], ses: Sequence[float],
                    centre: float = 0.0) -> float:
    """H0 mu <= centre: t = (m - centre) / se against t* = (m* - m) / se*."""
    t = _t(m - centre, se)
    return _mc_p(sum(1 for x, s in zip(means, ses) if _t(x - m, s) >= t), len(means))


def lower_p_student(m: float, se: float, means: Sequence[float], ses: Sequence[float], delta: float) -> float:
    """H0 mu >= delta (futility): t = (m - delta) / se against t* = (m* - m) / se*."""
    t = _t(m - delta, se)
    return _mc_p(sum(1 for x, s in zip(means, ses) if _t(x - m, s) <= t), len(means))


def maxt_student_p(ms: Sequence[float], ses0: Sequence[float], means: Sequence[Sequence[float]],
                   ses: Sequence[Sequence[float]], deltas: Sequence[float]) -> float:
    """Studentized counterpart of procedures.maxt_futility_pvalue: statistic min_j (m_j - delta_j) /
    se_j (batch-means se), resampled min_j (m*_j - m_j) / se*_j. Scenarios with se_j = 0 skipped."""
    paths = [(m, s0, mb, sb, d) for m, s0, mb, sb, d in zip(ms, ses0, means, ses, deltas) if s0 > 0]
    if not paths:
        return 1.0
    observed = min((m - d) / s0 for m, s0, _, _, d in paths)
    resamples = len(paths[0][2])
    count = sum(1 for b in range(resamples) if min(_t(mb[b] - m, sb[b]) for m, _, mb, sb, _ in paths) <= observed)
    return _mc_p(count, resamples)


# --- position constructions --------------------------------------------------------------------------

def circular_shift(positions: Sequence[int], k: int) -> list[int]:
    """positions rotated by k days inside the window: out[t] = positions[(t - k) mod n]."""
    n = len(positions)
    return [positions[(t - k) % n] for t in range(n)]


def shift_bounds(n: int, lookback: int) -> tuple[int, int]:
    """Shift range [lookback + 2, n - lookback - 2]: the shifted position of day t never depends on
    the window return of day t (an E0 position reads market days t - lookback - 1 .. t - 1), and the
    shift is never a near-copy of the original timing."""
    lo, hi = lookback + 2, n - lookback - 2
    if hi < lo:
        raise ValueError(f"window {n} too short for lookback {lookback}")
    return lo, hi


def markov_positions(n: int, mean_spell: float, mean_gap: float, rng: random.Random) -> list[int]:
    """Exogenous long/flat positions: two-state Markov chain with geometric spells and gaps of the
    given means, started from its stationary distribution."""
    p_exit, p_enter = 1.0 / max(mean_spell, 1.0), 1.0 / max(mean_gap, 1.0)
    state = 1 if rng.random() < mean_spell / (mean_spell + mean_gap) else 0
    out = []
    for _ in range(n):
        out.append(state)
        if state == 1:
            if rng.random() < p_exit:
                state = 0
        elif rng.random() < p_enter:
            state = 1
    return out


def spell_moments(positions: Sequence[int]) -> tuple[float, float] | None:
    """(mean holding spell, mean cash gap) of a position series; None without any spell."""
    lead, spells, gaps, trail = runs(positions)
    if not spells:
        return None
    gap = mean(gaps) if gaps else float(max(1, lead + trail))
    return mean(spells), gap


def futility_boundary_drift(exposure: float, theta: float, annual_vol: float) -> float:
    """Daily market drift mu that puts an exogenous long/flat series at annual Sharpe theta exactly
    (population, given its exposure p): p mu / sqrt(p s^2 + p (1 - p) mu^2) = theta / sqrt(365)."""
    if exposure <= 0:
        raise ValueError("no exposure")
    c = theta / math.sqrt(ANNUALIZATION_DAYS)
    sigma = annual_vol / math.sqrt(ANNUALIZATION_DAYS)
    return c * sigma / math.sqrt(exposure - c * c * (1.0 - exposure))


# --- small statistics helpers ---------------------------------------------------------------------------

def rate(hits: Sequence[bool]) -> dict[str, float | int | None]:
    n = len(hits)
    if n == 0:
        return {"estimate": None, "se": None, "n": 0}
    p = sum(1 for h in hits if h) / n
    return {"estimate": p, "se": math.sqrt(p * (1 - p) / n), "n": n}


def mean_se(values: Sequence[float | None]) -> dict[str, float | int | None]:
    v = [x for x in values if x is not None and x == x]
    if len(v) < 2:
        return {"estimate": None, "se": None, "n": len(v)}
    return {"estimate": mean(v), "se": sd(v) / math.sqrt(len(v)), "n": len(v)}


def paired_difference(a: Sequence[float | None], b: Sequence[float | None]) -> dict[str, float | int | None]:
    """Mean of a - b over replications where both exist; SE from the paired differences (keeps the
    common-random-number correlation)."""
    return mean_se([x - y for x, y in zip(a, b) if x is not None and y is not None and x == x and y == y])


def _solve(a: list[list[float]], y: list[float]) -> list[float]:
    """Gaussian elimination with partial pivoting (tiny systems)."""
    n = len(y)
    m = [row[:] + [v] for row, v in zip(a, y)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        if abs(m[p][c]) < 1e-300:
            raise ValueError("singular system")
        m[c], m[p] = m[p], m[c]
        for r in range(n):
            if r != c:
                f = m[r][c] / m[c][c]
                m[r] = [u - f * v for u, v in zip(m[r], m[c])]
    return [m[i][n] / m[i][i] for i in range(n)]


def ols(xs: Sequence[Sequence[float]], y: Sequence[float]) -> list[float]:
    """Least-squares coefficients with an intercept first: y ~ 1 + x_1 + ... ."""
    rows = [[1.0, *x] for x in xs]
    k = len(rows[0])
    xtx = [[sum(r[i] * r[j] for r in rows) for j in range(k)] for i in range(k)]
    xty = [sum(r[i] * v for r, v in zip(rows, y)) for i in range(k)]
    return _solve(xtx, xty)


def batched_coefficients(n_reps: int, batches: int,
                         fit: Callable[[range], list[float]]) -> dict[str, list[float] | int]:
    """Coefficients fitted on all replications, with SEs from `batches` disjoint replication batches
    (batch means across replications: valid although cells share paths)."""
    full = fit(range(n_reps))
    size = n_reps // batches
    per = [fit(range(g * size, (g + 1) * size)) for g in range(batches)]
    se = [sd([c[i] for c in per]) / math.sqrt(batches) for i in range(len(full))]
    return {"estimate": full, "se": se, "batches": batches}


# --- D-a: bootstrap tail asymmetry ------------------------------------------------------------------------

DA_BASIC = ("L0", "L1", "L2", "L3")
DA_EXTENDED = ("L4", "L5")
DA_RUNGS = {
    "L0": "iid normal, always long, no cost (reference)",
    "L1": "L0 -> GARCH(1,1)-t4 noise (changes: noise)",
    "L2": "L1 -> exogenous Markov long/flat, spell/gap means matched to M60 (changes: positions)",
    "L3": "L2 -> M60 signal circularly shifted in the window (changes: spell structure from the signal rule)",
    "L4": "L3 -> unshifted M60 signal, predictable positions (changes: signal-return alignment)",
    "L5": "L4 -> Stage 1 E0 costs, null centre at the realized cost (changes: cost days)",
}
DA_FUTILITY = ("L0", "L1", "L2", "L3")   # exogenous positions: the futility boundary is exact
DA_LOOKBACK = 60


@dataclass(frozen=True)
class DaConfig:
    rungs: tuple[str, ...] = DA_BASIC
    windows: tuple[int, ...] = (730, 2227)
    blocks: tuple[float, ...] = (5.0, 20.0, 60.0)
    bootstrap: int = 1999
    theta_min: float = 0.3
    costs: Costs = field(default_factory=Costs)


def _da_series(cfg: DaConfig, rep_seed: int) -> dict[int, dict[str, dict[str, Any]]]:
    """Per window: {cell: {"x": series, "kind": "h1"|"fut", "centre": c, "exp": p, "trades": k}}.
    Cells of one replication share the GARCH noise path (common random numbers across rungs)."""
    days = WARMUP + max(cfg.windows) + 3
    path_g = Path(*add_drift(GARCH_T, draw_noise(GARCH_T, days, derived_seed(rep_seed, "noise", "garch"))))
    path_n = (Path(*add_drift(NORMAL, draw_noise(NORMAL, days, derived_seed(rep_seed, "noise", "normal"))))
              if "L0" in cfg.rungs else None)
    sig = signals(path_g.log_close, "momentum", DA_LOOKBACK)
    lc = cfg.costs.log_costs()["E0"]
    nmax = max(cfg.windows)
    markov: list[int] = []
    if "L2" in cfg.rungs:
        # one chain over the longest window, shorter windows take its prefix (nested, like the paths)
        _, pos_max = segment_market_positions(path_g, sig, "E0", WARMUP, WARMUP + nmax)
        mom = spell_moments(pos_max)
        markov = (markov_positions(nmax, mom[0], mom[1], random.Random(derived_seed(rep_seed, "markov")))
                  if mom else [0] * nmax)
    out: dict[int, dict[str, dict[str, Any]]] = {}
    for n in cfg.windows:
        market_g, pos_sig = segment_market_positions(path_g, sig, "E0", WARMUP, WARMUP + n)
        market_n = segment_market_positions(path_n, sig, "E0", WARMUP, WARMUP + n)[0] if path_n else []
        lo, hi = shift_bounds(n, DA_LOOKBACK)
        k = random.Random(derived_seed(rep_seed, "shift", str(n))).randint(lo, hi)
        pos = {"L0": [1] * n, "L1": [1] * n, "L2": markov[:n], "L3": circular_shift(pos_sig, k),
               "L4": pos_sig, "L5": pos_sig}
        cells: dict[str, dict[str, Any]] = {}
        for rung in cfg.rungs:
            mkt, p = (market_n if rung == "L0" else market_g), pos[rung]
            exp, trades = sum(p) / n, len(runs(p)[1])
            gross = [a * b for a, b in zip(p, mkt)]
            if rung == "L5":
                net = segment_returns(mkt, p, lc)
                cells["L5.h1"] = {"x": net, "kind": "h1", "centre": mean(net) - mean(gross), "exp": exp,
                                  "trades": trades}
            else:
                cells[f"{rung}.h1"] = {"x": gross, "kind": "h1", "centre": 0.0, "exp": exp, "trades": trades}
            if rung in DA_FUTILITY and exp > 0:
                mu = futility_boundary_drift(exp, cfg.theta_min, (NORMAL if rung == "L0" else GARCH_T).annual_vol)
                fx = [a * (b + mu) for a, b in zip(p, mkt)]
                cells[f"{rung}.fut"] = {"x": fx, "kind": "fut", "centre": None, "exp": exp, "trades": trades,
                                        "mu": mu}
        out[n] = cells
    return out


def da_replication(cfg: DaConfig, rep_seed: int) -> dict[str, Any]:
    rec: dict[str, Any] = {}
    for n, cells in _da_series(cfg, rep_seed).items():
        names = list(cells)
        xs = [cells[c]["x"] for c in names]
        batch = batch_length(n)
        row: dict[str, Any] = {}
        for c in names:
            x = cells[c]["x"]
            row[c] = {"m": mean(x), "se": batch_se(x, batch), "exp": cells[c]["exp"],
                      "trades": cells[c]["trades"], "p": {}}
            if cells[c]["kind"] == "fut":
                row[c]["delta"] = futility_delta(cfg.theta_min, x)
        for blk in cfg.blocks:
            means, ses = resample_with_se(xs, mean_block=blk, resamples=cfg.bootstrap,
                                          seed=derived_seed(rep_seed, "boot", str(n), f"{blk:g}"), batch=batch)
            for i, c in enumerate(names):
                r = row[c]
                if cells[c]["kind"] == "h1":
                    centre = cells[c]["centre"]
                    pc = upper_p_centred(r["m"], means[i], centre)
                    ps = upper_p_student(r["m"], r["se"], means[i], ses[i], centre)
                else:
                    pc = futility_pvalue(r["m"], means[i], r["delta"])
                    ps = lower_p_student(r["m"], r["se"], means[i], ses[i], r["delta"])
                r["p"][f"{blk:g}"] = [pc, ps, sd(means[i])]
        rec[str(n)] = row
    return rec


def _da_task(args: tuple[DaConfig, int]) -> dict[str, Any]:
    return da_replication(*args)


def da_anchor_replication(dgp: DGP, costs: Costs, layout: Layout, rep_seed: int, blocks: Sequence[float],
                          bootstrap: int, theta_min: float, strategy: str = "M60") -> dict[str, Any]:
    """L6: a Stage 1 confirmatory window rebuilt from the Stage 1 replication seed. With block 20 and
    the Stage 1 bootstrap size, p1 (centred) must equal the Stage 1 record."""
    path = make_path(dgp, layout.total_days, rep_seed)
    sig = strategy_signals(path)[strategy]
    lc = costs.log_costs()
    c0, c1 = layout.bounds()["confirmatory"]
    xs = []
    for scn in SCENARIOS:
        market, pos = segment_market_positions(path, sig, scn, c0, c1)
        xs.append(segment_returns(market, pos, lc[scn]))
    n = len(xs[0])
    batch = batch_length(n)
    ms = [mean(x) for x in xs]
    se0 = [batch_se(x, batch) for x in xs]
    deltas = [futility_delta(theta_min, x) for x in xs]
    rec: dict[str, Any] = {"m": ms, "se": se0, "p": {}}
    for blk in blocks:
        means, ses = resample_with_se(xs, mean_block=blk, resamples=bootstrap,
                                      seed=derived_seed(rep_seed, "conf", "boot"), batch=batch)
        rec["p"][f"{blk:g}"] = {
            "p1": [h1_pvalue(ms[0], means[0]), upper_p_student(ms[0], se0[0], means[0], ses[0])],
            "p_maxt": [maxt_futility_pvalue(ms, means, deltas), maxt_student_p(ms, se0, means, ses, deltas)],
            "p_fut_e0": [futility_pvalue(ms[0], means[0], deltas[0]),
                         lower_p_student(ms[0], se0[0], means[0], ses[0], deltas[0])],
        }
    return rec


def _da_anchor_task(args: tuple) -> dict[str, Any]:
    return da_anchor_replication(*args)


def _tails(ps: Sequence[float]) -> dict[str, Any]:
    """Both tails at 0.0125 and 0.05: 'reject' = p <= alpha (the tail the test uses), 'opposite' =
    p >= 1 - alpha. For an exact test at its null boundary each is alpha."""
    out = {}
    for a in (0.0125, 0.05):
        rej = [float(p <= a) for p in ps]
        opp = [float(p >= 1 - a) for p in ps]
        out[f"{a:g}"] = {"reject": rate([x > 0 for x in rej]), "opposite": rate([x > 0 for x in opp]),
                         "opposite_minus_reject": paired_difference(opp, rej)}
    return out


def _hits(records: Sequence[dict[str, Any]], n: str, cell: str, blk: str, method: int,
          alpha: float) -> list[float | None]:
    return [float(r[n][cell]["p"][blk][method] <= alpha) if cell in r[n] else None for r in records]


def summarize_da(records: Sequence[dict[str, Any]], cfg: DaConfig) -> dict[str, Any]:
    """Per window x cell x block x method: both tails. Paired differences (same paths and the same
    bootstrap indices) between adjacent rungs, between methods, and between each block and 20."""
    out: dict[str, Any] = {}
    methods = ("centred", "studentized")
    blocks = [f"{b:g}" for b in cfg.blocks]
    for n in (str(w) for w in cfg.windows):
        cells = sorted({c for r in records for c in r[n]})
        win: dict[str, Any] = {}
        for c in cells:
            win[c] = {f"b{blk}.{meth}": _tails([r[n][c]["p"][blk][mi] for r in records if c in r[n]])
                      for blk in blocks for mi, meth in enumerate(methods)}
        diffs: dict[str, Any] = {}
        for kind in ("h1", "fut"):
            order = [c for c in (f"{r}.{kind}" for r in DA_RUNGS) if c in cells]
            for a_cell, b_cell in zip(order, order[1:]):
                for blk in blocks:
                    for mi, meth in enumerate(methods):
                        for a in (0.0125, 0.05):
                            diffs[f"{b_cell}-{a_cell}.b{blk}.{meth}.{a:g}"] = paired_difference(
                                _hits(records, n, b_cell, blk, mi, a), _hits(records, n, a_cell, blk, mi, a))
        for c in cells:
            for a in (0.0125, 0.05):
                for blk in blocks:
                    diffs[f"{c}.studentized-centred.b{blk}.{a:g}"] = paired_difference(
                        _hits(records, n, c, blk, 1, a), _hits(records, n, c, blk, 0, a))
                    if blk != "20" and "20" in blocks:
                        for mi, meth in enumerate(methods):
                            diffs[f"{c}.b{blk}-b20.{meth}.{a:g}"] = paired_difference(
                                _hits(records, n, c, blk, mi, a), _hits(records, n, c, "20", mi, a))
        out[n] = {"cells": win, "paired": diffs}
    return out


# --- D-b: B1 bias -------------------------------------------------------------------------------------------

DB_RULES: dict[str, tuple[str, int]] = {
    "M15": ("momentum", 15), "M20": ("momentum", 20), "M30": ("momentum", 30), "M60": ("momentum", 60),
    "M120": ("momentum", 120), "R5": ("reversal", 5), "R15": ("reversal", 15), "R30": ("reversal", 30),
    "R60": ("reversal", 60), "R120": ("reversal", 120),
}
DB_WINDOWS = (365, 730, 914, 1460, 2227, 2920)
DB_DGPS = {"flat_garch": GARCH_T, "flat_normal": NORMAL, "drift_garch": replace(GARCH_T, drift_annual=0.35)}
DB_SOURCES = ("signal", "shift", "indep")
STAGE1_RULES = ("M20", "M60", "M120", "R5")
STAGE1_WINDOWS = (730, 914, 2227)


@dataclass(frozen=True)
class DbConfig:
    dgp: str = "flat_garch"
    rules: tuple[str, ...] = tuple(DB_RULES)
    windows: tuple[int, ...] = DB_WINDOWS
    draws: int = 999
    k_check: tuple[str, int, int] | None = None    # (rule, window, draws): signal source re-run with more draws
    costs: Costs = field(default_factory=Costs)


def db_replication(cfg: DbConfig, rep_seed: int) -> dict[str, Any]:
    """rec[rule][window][source] = [p2, p2low, z, exposure, spells]; z = (m - mean B1) / sd B1."""
    if max(n for _, n in (DB_RULES[r] for r in cfg.rules)) + 2 > WARMUP:
        raise ValueError("lookback longer than the warmup")
    dgp = DB_DGPS[cfg.dgp]
    days = WARMUP + max(cfg.windows) + 3
    path = make_path(dgp, days, derived_seed(rep_seed, "path"))
    other = make_path(dgp, days, derived_seed(rep_seed, "indep-path"))
    lc = cfg.costs.log_costs()["E0"]
    rec: dict[str, Any] = {}
    for rule in cfg.rules:
        kind, look = DB_RULES[rule]
        sig, sig_o = signals(path.log_close, kind, look), signals(other.log_close, kind, look)
        rec[rule] = {}
        for n in cfg.windows:
            market, pos = segment_market_positions(path, sig, "E0", WARMUP, WARMUP + n)
            _, pos_o = segment_market_positions(other, sig_o, "E0", WARMUP, WARMUP + n)
            lo, hi = shift_bounds(n, look)
            k = random.Random(derived_seed(rep_seed, "shift", rule, str(n))).randint(lo, hi)
            sources = {"signal": pos, "shift": circular_shift(pos, k), "indep": pos_o}
            row = {}
            for src, p in sources.items():
                m = mean(segment_returns(market, p, lc))
                draws = b1_means(market, p, lc, cfg.draws, derived_seed(rep_seed, "b1", rule, str(n), src))
                p2, p2low = randomization_pvalues(m, draws)
                s = sd(draws)
                row[src] = [p2, p2low, (m - mean(draws)) / s if s > 0 else None, sum(p) / n, len(runs(p)[1])]
            rec[rule][str(n)] = row
    if cfg.k_check:
        rule, n, k2 = cfg.k_check
        kind, look = DB_RULES[rule]
        market, pos = segment_market_positions(path, signals(path.log_close, kind, look), "E0", WARMUP, WARMUP + n)
        m = mean(segment_returns(market, pos, lc))
        draws = b1_means(market, pos, lc, k2, derived_seed(rep_seed, "b1-kcheck", rule, str(n)))
        rec["k_check"] = list(randomization_pvalues(m, draws))
    return rec


def _db_task(args: tuple[DbConfig, int]) -> dict[str, Any]:
    return db_replication(*args)


def summarize_db(records: Sequence[dict[str, Any]], cfg: DbConfig, batches: int = 20) -> dict[str, Any]:
    """Absolute rates per cell (binomial SE), paired comparisons on common paths (paired SE), and
    the lookback / window separation by regression with replication-batch SEs."""
    reps = len(records)
    cells: dict[str, Any] = {}
    for rule in cfg.rules:
        for n in (str(w) for w in cfg.windows):
            for src in DB_SOURCES:
                v = [r[rule][n][src] for r in records]
                cells[f"{rule}.{n}.{src}"] = {
                    "better_than_random": {f"{a:g}": rate([x[0] <= a for x in v]) for a in (0.025, 0.05)},
                    "worse_than_random": {f"{a:g}": rate([x[1] <= a for x in v]) for a in (0.025, 0.05)},
                    "z": mean_se([x[2] for x in v]),
                    "exposure": mean_se([x[3] for x in v]),
                }
    paired: dict[str, Any] = {}

    def ind(rule: str, n: str, src: str, tail: int, a: float = 0.05) -> list[float]:
        return [float(r[rule][n][src][tail] <= a) for r in records]

    def zs(rule: str, n: str, src: str) -> list[float | None]:
        return [r[rule][n][src][2] for r in records]

    for n in (str(w) for w in cfg.windows):
        for src in DB_SOURCES:
            for a_rule, b_rule in (("M60", "M20"), ("M120", "M60"), ("M120", "M20"), ("R5", "M20")):
                if a_rule in cfg.rules and b_rule in cfg.rules:
                    key = f"{a_rule}-{b_rule}.{n}.{src}"
                    paired[key] = {"worse_0.05": paired_difference(ind(a_rule, n, src, 1), ind(b_rule, n, src, 1)),
                                   "better_0.05": paired_difference(ind(a_rule, n, src, 0), ind(b_rule, n, src, 0)),
                                   "z": paired_difference(zs(a_rule, n, src), zs(b_rule, n, src))}
        for rule in cfg.rules:
            for src in ("shift", "indep"):
                paired[f"{rule}.{n}.signal-{src}"] = {
                    "worse_0.05": paired_difference(ind(rule, n, "signal", 1), ind(rule, n, src, 1)),
                    "better_0.05": paired_difference(ind(rule, n, "signal", 0), ind(rule, n, src, 0)),
                    "z": paired_difference(zs(rule, n, "signal"), zs(rule, n, src))}

    def fitter(kind: str, src: str, form: str) -> Callable[[range], list[float]]:
        rules = [r for r in cfg.rules if DB_RULES[r][0] == kind]

        def fit(idx: range) -> list[float]:
            xs, ys = [], []
            for rule in rules:
                look = DB_RULES[rule][1]
                for w in cfg.windows:
                    v = [records[i][rule][str(w)][src][2] for i in idx]
                    v = [x for x in v if x is not None]
                    if not v:
                        continue
                    xs.append([math.sqrt(look / w)] if form == "sqrt_ratio" else [math.log(look), math.log(w)])
                    ys.append(mean(v))
            return ols(xs, ys)
        return fit

    regressions: dict[str, Any] = {}
    if reps >= batches * 2:
        for kind in ("momentum", "reversal"):
            if sum(1 for r in cfg.rules if DB_RULES[r][0] == kind) < 2 or len(cfg.windows) < 2:
                continue
            for src in DB_SOURCES:
                for form in ("sqrt_ratio", "log_lookback_log_window"):
                    regressions[f"{kind}.{src}.{form}"] = batched_coefficients(reps, batches, fitter(kind, src, form))
    diagonal = {}
    for kind, letter in (("momentum", "M"), ("reversal", "R")):
        pts = [(f"{letter}{lk}", str(w)) for lk, w in ((15, 365), (30, 730), (60, 1460), (120, 2920))
               if f"{letter}{lk}" in cfg.rules and w in cfg.windows]
        diagonal[kind] = {f"{r}.{w}": cells[f"{r}.{w}.signal"]["z"] for r, w in pts}
    k_check = None
    if cfg.k_check:
        rule, n, k2 = cfg.k_check
        k_check = {"cell": f"{rule}.{n}.signal", "draws": k2,
                   "worse_0.05": paired_difference([float(r["k_check"][1] <= 0.05) for r in records],
                                                   ind(rule, str(n), "signal", 1)),
                   "better_0.05": paired_difference([float(r["k_check"][0] <= 0.05) for r in records],
                                                    ind(rule, str(n), "signal", 0))}
    return {"cells": cells, "paired": paired, "regressions": regressions, "equal_ratio_diagonal": diagonal,
            "k_check": k_check}


# --- D-c: truth standard error --------------------------------------------------------------------------------

def sharpe_se_batch(r: Sequence[float], batch: int) -> float:
    """Dependence-aware SE of the annual Sharpe ratio: batch-means SE of the influence function
    psi_t = z_t - (SR_d / 2) (z_t^2 - 1), z_t = (r_t - mean) / sd (delta method), times sqrt(365)."""
    s = sd(r)
    if not s > 0:
        return NAN
    mu = mean(r)
    srd = mu / s
    psi = [(x - mu) / s - srd / 2 * (((x - mu) / s) ** 2 - 1) for x in r]
    return batch_se(psi, batch) * math.sqrt(ANNUALIZATION_DAYS)


DC_BATCHES = (365, 1825)


def dc_path_metrics(dgp: DGP, days: int, seed: int, costs: Costs, b1_draws: int, b1_seed: int) -> dict[str, Any]:
    """Truth metrics of one long path (same accounting as synthetic.true_metrics), plus the
    within-path dependence-aware SE of each Sharpe."""
    path = make_path(dgp, days, seed)
    lc = costs.log_costs()
    sigs = strategy_signals(path)
    g0, g1 = min_warmup() + 1, path.days - 1
    out: dict[str, Any] = {}
    for i, (name, sig) in enumerate(sigs.items()):
        row: dict[str, Any] = {}
        srs = []
        for scn in SCENARIOS:
            market, pos = segment_market_positions(path, sig, scn, g0, g1)
            r = segment_returns(market, pos, lc[scn])
            row[f"sr_{scn}"] = annual_sharpe(r)
            srs.append(row[f"sr_{scn}"])
            if scn == "E0":
                row["se_E0"] = {str(b): sharpe_se_batch(r, b) for b in DC_BATCHES}
                draws = b1_means(market, pos, lc[scn], b1_draws, b1_seed + i)
                row["excess_E0"] = mean(r) - mean(draws)
                row["exposure"] = sum(pos) / len(pos)
        row["sr_min"] = min(srs)
        out[name] = row
    return out


def _dc_task(args: tuple) -> dict[str, Any]:
    return dc_path_metrics(*args)


def lag1_autocorrelation(x: Sequence[float]) -> float:
    m = mean(x)
    d = [v - m for v in x]
    den = sum(v * v for v in d)
    return sum(a * b for a, b in zip(d, d[1:])) / den if den > 0 else NAN


def summarize_dc(paths: Sequence[dict[str, Any]], truth_years: int, stage1_truth: dict[str, Any] | None) -> dict[str, Any]:
    """Between-path SD = SE of a single-path truth (Stage 1 used one path); within-path SE for
    comparison; Stage 1 truth vs the pooled mean; lag-1 autocorrelation over path index."""
    m = len(paths)
    out: dict[str, Any] = {}
    for name in STRATEGIES:
        row: dict[str, Any] = {}
        for key in ("sr_E0", "sr_E1", "sr_E2", "sr_min", "excess_E0"):
            v = [p[name][key] for p in paths]
            between = sd(v)
            row[key] = {"pooled_mean": mean(v), "between_path_sd": between,
                        "se_of_pooled_mean": between / math.sqrt(m),
                        "sd_log_se": 1 / math.sqrt(2 * (m - 1)) if m > 1 else None,
                        "lag1_autocorr": lag1_autocorrelation(v), "lag1_null_se": 1 / math.sqrt(m)}
            if stage1_truth and key in stage1_truth.get(name, {}):
                s1 = stage1_truth[name][key]
                row[key]["stage1"] = s1
                row[key]["stage1_z"] = (s1 - mean(v)) / (between * math.sqrt(1 + 1 / m)) if between > 0 else None
        row["sr_E0"]["nominal_se"] = 1 / math.sqrt(truth_years)
        row["sr_E0"]["ratio_to_nominal"] = row["sr_E0"]["between_path_sd"] * math.sqrt(truth_years)
        for b in DC_BATCHES:
            row["sr_E0"][f"within_path_se_{b}"] = mean([p[name]["se_E0"][str(b)] for p in paths])
        out[name] = row
    return out


def seed_overlap(seeds_a: Sequence[int], seeds_b: Sequence[int]) -> dict[str, int]:
    a, b = list(seeds_a), list(seeds_b)
    return {"a": len(a), "a_distinct": len(set(a)), "b": len(b), "b_distinct": len(set(b)),
            "shared": len(set(a) & set(b))}


# --- Stage 1 inputs (read only) ---------------------------------------------------------------------------------

STAGE1_SR_MIN_SOURCE = "Stage 1 truth sr_min if recorded, else min(sr_E0, sr_E1, sr_E2) of the Stage 1 truth"


def stage1_truth_with_min(truth: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Copy of the Stage 1 per-strategy truth with sr_min added when it is missing (Stage 1 records
    only sr_E0/E1/E2; the boundary target is their minimum). The input is not modified."""
    out = {}
    for name, row in truth.items():
        row = dict(row)
        if "sr_min" not in row and all(f"sr_{s}" in row for s in SCENARIOS):
            row["sr_min"] = min(row[f"sr_{s}"] for s in SCENARIOS)
        out[name] = row
    return out


def stage1_files(stage1_dir: FsPath) -> dict[str, FsPath]:
    """Result JSON per scenario name under baseline/ and boundary/ (manifest-only units skipped)."""
    out: dict[str, FsPath] = {}
    for stage in ("baseline", "boundary"):
        for f in sorted((stage1_dir / stage).glob("*/*.json")):
            if f.name == "manifest.json":
                continue
            if f.stem in out:
                raise ValueError(f"duplicate Stage 1 result for {f.stem}")
            out[f.stem] = f
    return out


def stage1_unit(stage1_dir: FsPath, name: str) -> tuple[dict[str, Any], dict[str, Any]]:
    f = stage1_files(stage1_dir)[name]
    return (json.loads(f.read_text(encoding="utf-8")),
            json.loads((f.parent / "manifest.json").read_text(encoding="utf-8")))


# --- output ----------------------------------------------------------------------------------------------------

PROTECTED_DIR_NAME = "research_v06_sim"   # every Monte Carlo result root (Stage 1 lives below it)


def _norm(p: FsPath | str) -> str:
    """Absolute, symlink- and '..'-resolved, case-normalized path (Windows paths are case-insensitive)."""
    return os.path.normcase(str(FsPath(p).expanduser().resolve(strict=False)))


def _inside(child: str, parent: str) -> bool:
    try:
        return os.path.commonpath([child, parent]) == parent
    except ValueError:                     # different drives
        return False


def output_conflict(out: FsPath | str, stage1: FsPath | str | None) -> str | None:
    """Why `out` may not be written, or None. Refused: the Stage 1 directory itself or anything
    below it, and anything inside a 'research_v06_sim' result tree (paths normalized first, so
    relative parts, '..', symlinks and letter case do not get around the check)."""
    target = _norm(out)
    if stage1 is not None:
        root = _norm(stage1)
        if _inside(target, root):
            return f"output {out} is the Stage 1 directory or below it ({stage1})"
    parts = [os.path.normcase(x) for x in FsPath(target).parts]
    if os.path.normcase(PROTECTED_DIR_NAME) in parts:
        return f"output {out} is inside a {PROTECTED_DIR_NAME} result tree (Monte Carlo results are read only)"
    return None


def git_state() -> dict[str, Any]:
    here = FsPath(__file__).resolve().parent
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=here, capture_output=True, text=True,
                              timeout=20).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--", "."], cwd=here.parents[3],
                               capture_output=True, text=True, timeout=20).stdout.strip()
        return {"commit": head or "unknown", "uncommitted_changes": bool(dirty)}
    except (OSError, subprocess.SubprocessError):
        return {"commit": "unknown", "uncommitted_changes": None}


def _write_json(path: FsPath, payload: Any) -> None:
    from moneylab.storage.atomic import atomic_write_json

    atomic_write_json(path, payload)


def _finish(out: FsPath) -> None:
    """SHA256SUMS.txt in `sha256sum -c` format: '<hex>  <name>' lines, LF only, UTF-8 without BOM
    (bytes are written directly so Windows newline translation cannot add CR)."""
    lines = []
    for f in sorted(out.glob("*.json")):
        lines.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}")
    (out / "SHA256SUMS.txt").write_bytes(("\n".join(lines) + "\n").encode("utf-8"))


def _map(fn: Callable, tasks: list, workers: int) -> list:
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            return list(pool.map(fn, tasks, chunksize=max(1, len(tasks) // (workers * 4))))
    return [fn(t) for t in tasks]


def run_settings(args: argparse.Namespace) -> dict[str, Any]:
    """Every parsed command-line setting of this run (paths as text), exactly as used."""
    return {k: (str(v) if isinstance(v, FsPath) else v) for k, v in sorted(vars(args).items())}


def _base_manifest(args: argparse.Namespace, diagnostic: str, extra: dict[str, Any]) -> dict[str, Any]:
    base: dict[str, Any] = {
        "schema": SCHEMA, "diagnostic": diagnostic, "evidence": EVIDENCE,
        "pilot": bool(args.pilot), "pilot_note": PILOT_NOTE if args.pilot else None,
        "git": git_state(), "moneylab_version": __version__, "python": platform.python_version(),
        "seed": args.seed, "workers": args.workers,
    }
    if hasattr(args, "reps"):                       # D-a and D-b only; D-c has paths instead
        base["reps"] = args.reps
    return {**base, "settings": run_settings(args), "started_utc": datetime.now(UTC).isoformat(), **extra}


def run_da(args: argparse.Namespace, out: FsPath) -> None:
    costs = Costs()
    if args.set == "anchor":
        stage1 = FsPath(args.stage1)
        layout = Layout()
        blocks = tuple(args.blocks)
        _write_json(out / "manifest.json", _base_manifest(args, "D-a L6 anchor", {
            "stage1_dir_name": stage1.name, "scenarios": args.scenarios, "blocks": blocks,
            "bootstrap": args.bootstrap, "theta_min": args.theta_min, "costs": asdict(costs),
            "layout": asdict(layout), "seed_note": "Stage 1 replication seeds (read-only reproduction)"}))
        for name in args.scenarios:
            data, man = stage1_unit(stage1, name)
            if man["procedure"]["bootstrap"] != args.bootstrap and 20.0 in blocks:
                raise ValueError("anchor needs the Stage 1 bootstrap size")
            dgp = DGP(**data["scenario"]["dgp"])
            reps = min(args.reps, len(data["records"]))
            tasks = [(dgp, costs, layout, derived_seed(man["seed"], name, "rep", str(i)), blocks, args.bootstrap,
                      args.theta_min) for i in range(reps)]
            recs = _map(_da_anchor_task, tasks, args.workers)
            match = []
            for i, r in enumerate(recs):
                s1 = data["records"][i]["strategies"]["M60"]
                ok = r["p"]["20"]["p1"][0] == s1["p1"] if "20" in r["p"] else None
                if s1["rej_path"] == "futility" and "20" in r["p"]:
                    ok = ok and min(1.0, 2.0 * r["p"]["20"]["p_maxt"][0]) == s1["p_rej"]
                match.append(ok)
            _write_json(out / f"da_anchor_{name}.json", {
                "scenario": name, "evidence": EVIDENCE, "calibration": data["scenario"]["calibration"],
                "anchor": {"checked": sum(1 for x in match if x is not None),
                           "identical": sum(1 for x in match if x)},
                "records": recs})
        return
    rungs = DA_BASIC if args.set == "basic" else DA_EXTENDED
    cfg = DaConfig(rungs=rungs, windows=tuple(args.windows), blocks=tuple(args.blocks), bootstrap=args.bootstrap,
                   theta_min=args.theta_min, costs=costs)
    _write_json(out / "manifest.json", _base_manifest(args, f"D-a {args.set}", {
        "config": asdict(cfg), "rungs": {r: DA_RUNGS[r] for r in rungs},
        "studentized_se": "batch means, batch length floor(sqrt(n)), same rule on original and resample"}))
    tasks = [(cfg, derived_seed(args.seed, "D-a", "rep", str(i))) for i in range(args.reps)]
    recs = _map(_da_task, tasks, args.workers)
    _write_json(out / f"da_{args.set}.json", {"evidence": EVIDENCE, "summary": summarize_da(recs, cfg),
                                              "records": recs})


def run_db(args: argparse.Namespace, out: FsPath) -> None:
    rules = tuple(args.rules) if args.rules else (STAGE1_RULES if args.dgp == "drift_garch" else tuple(DB_RULES))
    windows = tuple(args.windows) if args.windows else (STAGE1_WINDOWS if args.dgp == "drift_garch" else DB_WINDOWS)
    k_check = (args.k_check_rule, args.k_check_window, args.k_check_draws) if args.k_check_draws else None
    cfg = DbConfig(dgp=args.dgp, rules=rules, windows=windows, draws=args.draws, k_check=k_check)
    _write_json(out / "manifest.json", _base_manifest(args, f"D-b {args.dgp}", {
        "config": asdict(cfg), "dgp": asdict(DB_DGPS[args.dgp]),
        "sources": {"signal": "real signal", "shift": "circular shift in the window, k in [lookback+2, n-lookback-2]",
                    "indep": "same rule on an independent path of the same DGP"}}))
    tasks = [(cfg, derived_seed(args.seed, "D-b", args.dgp, "rep", str(i))) for i in range(args.reps)]
    recs = _map(_db_task, tasks, args.workers)
    _write_json(out / f"db_{args.dgp}.json", {"evidence": EVIDENCE, "summary": summarize_db(recs, cfg),
                                              "records": recs})


def run_dc(args: argparse.Namespace, out: FsPath) -> None:
    stage1 = FsPath(args.stage1)
    costs = Costs()
    names = args.scenarios or sorted(stage1_files(stage1))
    _write_json(out / "manifest.json", _base_manifest(args, "D-c", {
        "stage1_dir_name": stage1.name, "scenarios": names, "paths": args.paths, "b1_draws": args.b1_draws,
        "batches": DC_BATCHES, "costs": asdict(costs)}))
    for name in names:
        data, man = stage1_unit(stage1, name)
        dgp = DGP(**data["scenario"]["dgp"])
        years = man["truth_years"]
        days = years * 365
        seeds = [derived_seed(args.seed, name, "truth-path", str(j)) for j in range(args.paths)]
        tasks = [(dgp, days, s, costs, args.b1_draws, derived_seed(s, "b1")) for s in seeds]
        paths = _map(_dc_task, tasks, args.workers)
        s1_seed = derived_seed(man["seed"], name, "truth")
        s1_truth = stage1_truth_with_min({k: v["truth"] for k, v in data["metrics"]["per_strategy"].items()})
        repro = true_metrics(make_path(dgp, days, s1_seed), costs.log_costs(),
                             seed=derived_seed(man["seed"], name, "truth-b1"))
        identical = all(repro[k][key] == s1_truth[k][key] for k in repro for key in repro[k] if key in s1_truth[k])
        stage1_seeds = [s1_seed] + [derived_seed(man["seed"], name, "rep", str(i)) for i in range(man["reps"])]
        _write_json(out / f"dc_{name}.json", {
            "scenario": name, "evidence": EVIDENCE, "truth_years": years, "dgp": asdict(dgp),
            "calibration": data["scenario"]["calibration"],
            "stage1_truth_reproduced": identical,
            "stage1_sr_min_source": STAGE1_SR_MIN_SOURCE,
            "seed_overlap_with_stage1": seed_overlap(seeds, stage1_seeds),
            "summary": summarize_dc(paths, years, s1_truth), "paths": paths})


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m moneylab.research.v06.diagnostics",
                                description="v0.6 Monte Carlo follow-up diagnostics (SYNTHETIC, NOT_EVIDENCE)")
    sub = p.add_subparsers(dest="cmd", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--workers", type=int, default=1)
    common.add_argument("--out", type=FsPath, required=True, help="new directory (must not exist)")
    common.add_argument("--pilot", action="store_true", help="mark the output as a pilot (format/stability only)")
    da = sub.add_parser("da", parents=[common], help="D-a bootstrap tail asymmetry")
    da.add_argument("--reps", type=int, default=20)
    da.add_argument("--set", choices=["basic", "extended", "anchor"], default="basic")
    da.add_argument("--seed", type=int, default=DA_SEED)
    da.add_argument("--windows", type=int, nargs="+", default=[730, 2227])
    da.add_argument("--blocks", type=float, nargs="+", default=[5.0, 20.0, 60.0])
    da.add_argument("--bootstrap", type=int, default=1999)
    da.add_argument("--theta-min", type=float, default=0.3)
    da.add_argument("--stage1", default=None, help="Stage 1 result directory (anchor set)")
    da.add_argument("--scenarios", nargs="+", default=["garch_t_M60_+0p0", "normal_M60_+0p0", "boundary"])
    db = sub.add_parser("db", parents=[common], help="D-b B1 bias")
    db.add_argument("--reps", type=int, default=20)
    db.add_argument("--dgp", choices=sorted(DB_DGPS), default="flat_garch")
    db.add_argument("--seed", type=int, default=DB_SEED)
    db.add_argument("--rules", nargs="+", choices=sorted(DB_RULES), default=None)
    db.add_argument("--windows", type=int, nargs="+", default=None)
    db.add_argument("--draws", type=int, default=999)
    db.add_argument("--k-check-rule", default="M120")
    db.add_argument("--k-check-window", type=int, default=2227)
    db.add_argument("--k-check-draws", type=int, default=0)
    dc = sub.add_parser("dc", parents=[common], help="D-c truth standard error")
    dc.add_argument("--seed", type=int, default=DC_SEED)
    dc.add_argument("--stage1", required=True, help="Stage 1 result directory (read only)")
    dc.add_argument("--paths", type=int, default=50)
    dc.add_argument("--b1-draws", type=int, default=200)
    dc.add_argument("--scenarios", nargs="+", default=None)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if getattr(args, "reps", 1) < 1 or args.workers < 1 or getattr(args, "paths", 2) < 2:
        print("--reps and --workers must be >= 1, --paths >= 2", file=sys.stderr)
        return 2
    if args.cmd == "da" and args.set == "anchor" and not args.stage1:
        print("--stage1 is required for the anchor set", file=sys.stderr)
        return 2
    out: FsPath = args.out
    conflict = output_conflict(out, getattr(args, "stage1", None))
    if conflict:
        print(f"refused: {conflict}", file=sys.stderr)
        return 2
    try:
        out.mkdir(parents=True, exist_ok=False)
    except OSError as exc:
        print(f"cannot create {out}: {exc}", file=sys.stderr)
        return 2
    {"da": run_da, "db": run_db, "dc": run_dc}[args.cmd](args, out)
    _finish(out)
    print(f"done ({EVIDENCE}) -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
