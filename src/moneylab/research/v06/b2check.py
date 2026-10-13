"""B2: which time-series structure couples m and sd* in the D-a L4 rung. SYNTHETIC / NOT_EVIDENCE.

Post-hoc study on the existing D-a replications: the hypotheses were formed after F1 (l4check) looked at
the same paths, so the "confirmatory" family below is confirmatory only within B2 and is not an
independent replication. Nothing here changes a D-a, D-c or Stage 1 result or verdict (H-a0 stays FAIL).

Steps (python -m moneylab.research.v06.b2check run ...):
  T1  regenerate every D-a replication's L0-L5 series with diagnostics._da_series and the D-a seeds
      (same seeds, same RNG consumption) and check m, se, exp, trades against the stored records
  T2  counterfactual series on the same paths, no new random numbers: L4 positions delayed by k days
      (k in LAGS) and L4 built on the replication's iid normal path ("L4normal")
  T3  exact stationary-bootstrap variance of every series (no resampling, truncated where the weights
      fall below TOL; the full O(n^2) sum is compared on a few replications)
  T4  the D-a bootstrap (same function, same seeds) on the first replications at block 20: stored
      L2/L3/L4 p-values must be reproduced bit for bit; the variants get real bootstrap p-values to
      check the normal-approximation surrogate used in T5
  T5  path-level bootstrap over replications (all statistics of a replication move together) for the
      pre-specified family PRESPEC; one new seed, checked against the D-a, D-c and Stage 1 seed sets

The output goes to a new directory only; existing directories are refused.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import operator
import platform
import random
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path as FsPath
from statistics import NormalDist
from typing import Any

from moneylab.research.stats import derived_seed
from moneylab.research.v06.diagnostics import (
    DA_LOOKBACK,
    DA_SEED,
    DB_SEED,
    DC_SEED,
    GARCH_T,
    NORMAL,
    WARMUP,
    DaConfig,
    _da_series,
    _map,
    batch_length,
    batch_se,
    da_seed_roles,
    resample_with_se,
    stage1_seed_sets,
    upper_p_centred,
    upper_p_student,
)
from moneylab.research.v06.procedures import STRATEGIES, mean, runs, sd, signals
from moneylab.research.v06.synthetic import Path, add_drift, draw_noise, segment_market_positions
from moneylab.storage.atomic import atomic_write_json, atomic_write_text, sha256_file

EVIDENCE = ("SYNTHETIC / NOT_EVIDENCE (B2 post-hoc check of the D-a L4 coupling on the existing replications; "
            "H-a0 stays FAIL; Stage 1, D-c and D-a results and verdicts unchanged)")
SCHEMA = "moneylab.research_v06_b2/1"
LAGS = (1, 5, 20, 60)
RUNG_SERIES = ("L0", "L1", "L2", "L3", "L4", "L5")
VARIANTS = tuple(f"L4lag{k}" for k in LAGS) + ("L4normal",)
SERIES = RUNG_SERIES[1:] + VARIANTS                 # analysed series (L0 is only used to check the normal path)
T4_SERIES = ("L2", "L3", "L4") + VARIANTS            # L2-L4: stored p-values to reproduce
STORED_P = ("L2", "L3", "L4")
ACF_LAGS = (1, 2, 3, 5, 10, 20)
TOL = 1e-10                                          # weights (1 - k/n) q^k below TOL are dropped
PRIMARY_BLOCK = 20.0
ALPHAS = (0.05, 0.0125)
BATCHES = 20
B2_LABEL = ("B2", "path-boot")
_ND = NormalDist()

# Fixed before any B2 code was run (its SHA-256 goes into the manifest). Do not edit after a run.
PRESPEC: dict[str, Any] = {
    "version": 1,
    "status": "post-hoc: formed after F1 on the same D-a replications; confirmatory only within B2",
    "family": [
        {"id": "H-b1", "factor": "signal-return alignment",
         "statistic": "A_sur(L4) - A_sur(L4lag60)", "predicted_sign": "+"},
        {"id": "H-b2", "factor": "position construction from the same path (same exposure, misaligned) vs exogenous",
         "statistic": "corr(m, sd20)(L3) - corr(m, sd20)(L2)", "predicted_sign": "+"},
        {"id": "H-b3", "factor": "number of trades vs return",
         "statistic": "pcorr(m, trades | exp, rv)(L4) - pcorr(m, trades | exp, rv)(L3)", "predicted_sign": "-"},
        {"id": "H-b4", "factor": "which part of the bootstrap variance carries the coupling",
         "statistic": "corr(m, c0)(L4) - corr(m, AC20)(L4)", "predicted_sign": "+"},
        {"id": "H-b5", "factor": "within-path dependence",
         "statistic": "mean AC20 / (c0 + AC20) (L4) - same (L3)", "predicted_sign": "none (two-sided, same sign in both windows)"},
        {"id": "H-b6", "factor": "volatility clustering",
         "statistic": "corr(m, sd20)(L4normal)", "predicted_sign": "+"},
    ],
    "definitions": {
        "sd20": "exact stationary-bootstrap SD of the resample mean, mean block 20",
        "c0, AC20": "n var* = c0 + AC20, c0 = circular variance, AC20 = 2 sum_k (1 - k/n) q^k c(k), q = 1 - 1/20",
        "A_sur": "mean over replications of [m/sd20 < -z] - [m/sd20 > z], z = Phi^-1(0.95) (one-sided 0.05 tails)",
        "pcorr": "Pearson correlation of the OLS residuals of m and of trades on [1, exp, rv]",
        "rv": "mean squared GARCH market log return of the window",
        "windows": "every D-a window (730, 2227): 6 statistics x 2 windows = 12 tests",
    },
    "test": "two-sided; z = estimate / SE, SE = SD of the path-bootstrap replicates; p = 2 (1 - Phi(|z|))",
    "fwer": {"method": "Holm", "alpha": 0.05, "family_size": 12},
    "effect_and_ci": "estimate on all replications; 95 % path-bootstrap percentile interval, 0-based order "
                     "statistics floor(0.025 B) and ceil(0.975 B) - 1 of B = 2000; batch-means SE over 20 "
                     "contiguous replication batches reported as a sensitivity check",
    "path_bootstrap": "replications drawn with replacement; a drawn replication brings all its windows, series "
                      "and statistics (keeps within-path and across-window dependence)",
    "supported_rule": "Holm-adjusted p < 0.05 in both windows and sign as predicted (H-b5: same sign in both); "
                      "otherwise undetermined. Never read non-significance as no effect",
    "evidence_levels": {"confirmed": "deterministic identity or bit-identical recomputation",
                        "supported": "supported_rule met; alternative explanations may remain",
                        "undetermined": "everything else"},
    "causal_scope": "only the counterfactual contrasts on identical paths (lags, normal noise) are read as "
                    "effects inside this simulator; correlations are associations",
    "exploratory": "everything outside the family (other blocks, alphas, lags, autocorrelations, T4 checks, "
                   "terciles); batch-means SEs; counted, never a verdict",
}


def prespec_sha256() -> str:
    return hashlib.sha256(json.dumps(PRESPEC, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


# --- exact stationary-bootstrap variance (truncated) ----------------------------------------------------

def k_tol(mean_block: float, tol: float = TOL) -> int:
    q = 1.0 - 1.0 / max(mean_block, 1.0)
    return 0 if q <= 0 else math.ceil(math.log(tol) / math.log(q))


def circular_autocov(x: Sequence[float], kmax: int) -> list[float]:
    """c(0..kmax) around the sample mean, circular; same products and summation order as
    l0check.circular_autocov."""
    n = len(x)
    mu = sum(x) / n
    d = [v - mu for v in x]
    dd = d + d
    return [sum(map(operator.mul, d, dd[k:k + n])) / n for k in range(min(kmax, n - 1) + 1)]


def sb_parts(c: Sequence[float], n: int, mean_block: float, tol: float = TOL) -> tuple[float, float, float]:
    """(c0, AC, bound): n var*(m*) = c0 + AC with AC = 2 sum_{k<=K} (1 - k/n) q^k c(k), K where q^k < tol;
    bound = 2 c0 q^(K+1) / (1 - q) >= |dropped terms| (|c(k)| <= c0)."""
    q = 1.0 - 1.0 / max(mean_block, 1.0)
    kk = min(n - 1, len(c) - 1, k_tol(mean_block, tol))
    ac = 2 * sum((1 - k / n) * q ** k * c[k] for k in range(1, kk + 1))
    bound = 0.0 if kk >= n - 1 or q <= 0 else 2 * c[0] * q ** (kk + 1) / (1 - q)
    return c[0], ac, bound


def acf_squares(x: Sequence[float], lags: Sequence[int]) -> list[float]:
    y = [v * v for v in x]
    c = circular_autocov(y, max(lags))
    return [c[k] / c[0] if c[0] > 0 else 0.0 for k in lags]


# --- T1/T2/T3/T4: one replication -----------------------------------------------------------------------

def lagged(sig: Sequence[int | None], k: int) -> list[int | None]:
    return list(sig) if k == 0 else [None] * k + list(sig[:len(sig) - k])


def _series_stats(x: Sequence[float], pos: Sequence[int], n: int, blocks: Sequence[float]) -> dict[str, Any]:
    kmax = max(k_tol(b) for b in blocks)
    c = circular_autocov(x, max(kmax, max(ACF_LAGS)))
    out: dict[str, Any] = {"m": mean(x), "se": batch_se(x, batch_length(n)), "exp": sum(pos) / n,
                           "trades": len(runs(pos)[1]), "c0": c[0], "ac": {}, "bound": {},
                           "acf": [c[k] / c[0] if c[0] > 0 else 0.0 for k in ACF_LAGS],
                           "acf_sq": acf_squares(x, ACF_LAGS)}
    for b in blocks:
        _, ac, bound = sb_parts(c, n, b)
        out["ac"][f"{b:g}"] = ac
        out["bound"][f"{b:g}"] = bound
    return out


def rep_series(cfg: DaConfig, rep_seed: int) -> tuple[dict[int, dict[str, Any]], dict[str, Any]]:
    """{n: {series: (x, pos)}} plus reconstruction checks, rv per window. Rung series come from
    _da_series itself; the variants reuse the same paths and signals (no new random numbers)."""
    cells = _da_series(cfg, rep_seed)
    days = WARMUP + max(cfg.windows) + 3
    path_g = Path(*add_drift(GARCH_T, draw_noise(GARCH_T, days, derived_seed(rep_seed, "noise", "garch"))))
    path_n = Path(*add_drift(NORMAL, draw_noise(NORMAL, days, derived_seed(rep_seed, "noise", "normal"))))
    sig_g = signals(path_g.log_close, "momentum", DA_LOOKBACK)
    sig_n = signals(path_n.log_close, "momentum", DA_LOOKBACK)
    out: dict[int, dict[str, Any]] = {}
    checks: dict[str, Any] = {}
    for n in cfg.windows:
        c = cells[n]
        mkt_g, pos4 = segment_market_positions(path_g, sig_g, "E0", WARMUP, WARMUP + n)
        mkt_n0 = segment_market_positions(path_n, sig_g, "E0", WARMUP, WARMUP + n)[0]
        checks[f"{n}.L4_rebuilt"] = [p * a for p, a in zip(pos4, mkt_g)] == c["L4.h1"]["x"]
        checks[f"{n}.L0_path_rebuilt"] = [1 * a for a in mkt_n0] == c["L0.h1"]["x"]
        s: dict[str, Any] = {}
        for r in RUNG_SERIES:
            x = c[f"{r}.h1"]["x"]
            pos = (pos4 if r in ("L4", "L5") else [1] * n if r in ("L0", "L1")
                   else None)
            s[r] = (x, pos, c[f"{r}.h1"]["exp"], c[f"{r}.h1"]["trades"])
        for k in LAGS:
            mk, pk = segment_market_positions(path_g, lagged(sig_g, k), "E0", WARMUP, WARMUP + n)
            s[f"L4lag{k}"] = ([p * a for p, a in zip(pk, mk)], pk, sum(pk) / n, len(runs(pk)[1]))
        mn, pn = segment_market_positions(path_n, sig_n, "E0", WARMUP, WARMUP + n)
        s["L4normal"] = ([p * a for p, a in zip(pn, mn)], pn, sum(pn) / n, len(runs(pn)[1]))
        out[n] = {"series": s, "rv": mean([a * a for a in mkt_g]), "rv_normal": mean([a * a for a in mn])}
    return out, checks


def _rep_task(args: tuple) -> dict[str, Any]:
    i, rep_seed, windows, blocks, bootstrap, t4, full = args
    cfg = DaConfig(rungs=RUNG_SERIES, windows=tuple(windows), blocks=tuple(blocks), bootstrap=bootstrap)
    built, checks = rep_series(cfg, rep_seed)
    rec: dict[str, Any] = {"rep": i, "checks": checks, "windows": {}}
    for n, w in built.items():
        x0, _, exp0, trades0 = w["series"]["L0"]
        row: dict[str, Any] = {"rv": w["rv"], "rv_normal": w["rv_normal"], "series": {},
                               "L0": {"m": mean(x0), "se": batch_se(x0, batch_length(n)), "exp": exp0, "trades": trades0}}
        for name in SERIES:
            x, pos, exp, trades = w["series"][name]
            st = _series_stats(x, pos if pos is not None else [0] * n, n, blocks)
            st["exp"], st["trades"] = exp, trades          # rung values exactly as _da_series stored them
            row["series"][name] = st
        if full:
            from moneylab.research.v06.l0check import sb_variance   # independent O(n^2) reference
            row["full_check"] = {name: {f"{b:g}": sb_variance(w["series"][name][0], b) for b in blocks}
                                 for name in SERIES}
        if t4:
            batch = batch_length(n)
            xs = [w["series"][name][0] for name in T4_SERIES]
            means, ses = resample_with_se(xs, mean_block=PRIMARY_BLOCK, resamples=bootstrap,
                                          seed=derived_seed(rep_seed, "boot", str(n), f"{PRIMARY_BLOCK:g}"), batch=batch)
            t: dict[str, Any] = {}
            for j, name in enumerate(T4_SERIES):
                m, se = row["series"][name]["m"], row["series"][name]["se"]
                t[name] = [upper_p_centred(m, means[j], 0.0), upper_p_student(m, se, means[j], ses[j], 0.0), sd(means[j])]
            row["t4"] = t
        rec["windows"][str(n)] = row
    return rec


# --- verification against the stored D-a records -------------------------------------------------------

def verify_records(recs: Sequence[dict[str, Any]], basic: Sequence[dict[str, Any]], ext: Sequence[dict[str, Any]],
                   blocks: Sequence[float]) -> dict[str, Any]:
    """T1: m, se, exp, trades of L0-L5 must equal the stored records; T4: stored [p centred,
    p studentized, sd*] of L2-L4 at block 20 must be reproduced; reconstruction checks must hold.
    Exact equality throughout."""
    problems: list[str] = []
    checked = {"t1": 0, "t4": 0, "rebuilt": 0}
    key = f"{PRIMARY_BLOCK:g}"
    for r in recs:
        i = r["rep"]
        for name, ok in r["checks"].items():
            checked["rebuilt"] += 1
            if not ok:
                problems.append(f"rep {i}: {name} failed")
        for n, row in r["windows"].items():
            for rung in RUNG_SERIES:
                stored = (basic[i] if rung in ("L0", "L1", "L2", "L3") else ext[i])[n][f"{rung}.h1"]
                mine = row["L0"] if rung == "L0" else row["series"][rung]
                for f in ("m", "se", "exp", "trades"):
                    checked["t1"] += 1
                    if mine[f] != stored[f]:
                        problems.append(f"rep {i} n {n} {rung}.{f}: {mine[f]!r} != {stored[f]!r}")
            if "t4" in row:
                for rung in STORED_P:
                    stored = (basic[i] if rung != "L4" else ext[i])[n][f"{rung}.h1"]["p"][key]
                    checked["t4"] += 1
                    if row["t4"][rung] != stored:
                        problems.append(f"rep {i} n {n} {rung} p[{key}]: {row['t4'][rung]!r} != {stored!r}")
    return {"ok": not problems, "checked": checked, "problems": problems[:20], "problem_count": len(problems)}


def verify_truncation(recs: Sequence[dict[str, Any]], blocks: Sequence[float]) -> dict[str, Any]:
    worst, worst_bound, k = 0.0, 0.0, 0
    for r in recs:
        for n, row in r["windows"].items():
            for name, fc in row.get("full_check", {}).items():
                st = row["series"][name]
                for b in blocks:
                    full = fc[f"{b:g}"] * int(n)
                    trunc = st["c0"] + st["ac"][f"{b:g}"]
                    if full > 0:
                        worst = max(worst, abs(trunc - full) / full)
                        worst_bound = max(worst_bound, st["bound"][f"{b:g}"] / full)
                    k += 1
    return {"compared": k, "max_rel_diff": worst, "max_rel_bound": worst_bound}


# --- statistics on replication arrays ------------------------------------------------------------------

def arrays(recs: Sequence[dict[str, Any]], n: str) -> dict[str, list[float]]:
    """Per-replication vectors used by the family and the exploratory tables (one window)."""
    a: dict[str, list[float]] = {"rv": [r["windows"][n]["rv"] for r in recs]}
    nn = int(n)
    for name in SERIES:
        sts = [r["windows"][n]["series"][name] for r in recs]
        a[f"{name}.m"] = [s["m"] for s in sts]
        a[f"{name}.exp"] = [s["exp"] for s in sts]
        a[f"{name}.trades"] = [float(s["trades"]) for s in sts]
        a[f"{name}.c0"] = [s["c0"] for s in sts]
        for b, _ in sts[0]["ac"].items():
            a[f"{name}.ac{b}"] = [s["ac"][b] for s in sts]
            a[f"{name}.sd{b}"] = [math.sqrt(max(s["c0"] + s["ac"][b], 0.0) / nn) for s in sts]
    return a


def _sub(v: Sequence[float], idx: Sequence[int] | None) -> list[float]:
    return list(v) if idx is None else [v[i] for i in idx]


def corr(x: Sequence[float], y: Sequence[float]) -> float:
    n = len(x)
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sxx, syy = sum((a - mx) ** 2 for a in x), sum((b - my) ** 2 for b in y)
    return sxy / math.sqrt(sxx * syy) if sxx > 0 and syy > 0 else 0.0


def _solve(a: list[list[float]], y: list[float]) -> list[float]:
    n = len(y)
    m = [row[:] + [v] for row, v in zip(a, y)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        if m[c][c] == 0:
            raise ValueError("singular design")
        for r in range(n):
            if r != c:
                f = m[r][c] / m[c][c]
                m[r] = [u - f * v for u, v in zip(m[r], m[c])]
    return [m[r][n] / m[r][r] for r in range(n)]


def residuals(y: Sequence[float], covs: Sequence[Sequence[float]]) -> list[float]:
    cols = [[1.0] * len(y), *covs]
    xtx = [[sum(a * b for a, b in zip(ci, cj)) for cj in cols] for ci in cols]
    xty = [sum(a * b for a, b in zip(ci, y)) for ci in cols]
    beta = _solve(xtx, xty)
    return [v - sum(b * c[t] for b, c in zip(beta, cols)) for t, v in enumerate(y)]


def pcorr(x: Sequence[float], y: Sequence[float], covs: Sequence[Sequence[float]]) -> float:
    return corr(residuals(x, covs), residuals(y, covs))


def a_sur(m: Sequence[float], s: Sequence[float], alpha: float) -> float:
    """mean of [z < -za] - [z > za], z = m/s (s = 0 counts as z = 0)."""
    za = _ND.inv_cdf(1 - alpha)
    tot = 0
    for a, b in zip(m, s):
        z = a / b if b > 0 else 0.0
        tot += (z < -za) - (z > za)
    return tot / len(m)


def ac_share(ac: Sequence[float], c0: Sequence[float]) -> float:
    v = [a / (c + a) for a, c in zip(ac, c0) if c + a > 0]
    return sum(v) / len(v)


def family_stats(a: dict[str, list[float]], idx: Sequence[int] | None = None) -> dict[str, float]:
    """The six PRESPEC statistics for one window on replications idx (None = all)."""
    g = {k: _sub(v, idx) for k, v in a.items()}
    return {
        "H-b1": a_sur(g["L4.m"], g["L4.sd20"], 0.05) - a_sur(g["L4lag60.m"], g["L4lag60.sd20"], 0.05),
        "H-b2": corr(g["L3.m"], g["L3.sd20"]) - corr(g["L2.m"], g["L2.sd20"]),
        "H-b3": (pcorr(g["L4.m"], g["L4.trades"], [g["L4.exp"], g["rv"]])
                 - pcorr(g["L3.m"], g["L3.trades"], [g["L3.exp"], g["rv"]])),
        "H-b4": corr(g["L4.m"], g["L4.c0"]) - corr(g["L4.m"], g["L4.ac20"]),
        "H-b5": ac_share(g["L4.ac20"], g["L4.c0"]) - ac_share(g["L3.ac20"], g["L3.c0"]),
        "H-b6": corr(g["L4normal.m"], g["L4normal.sd20"]),
    }


def holm(pvals: dict[str, float]) -> dict[str, float]:
    """Holm step-down adjusted p-values (monotone, capped at 1)."""
    order = sorted(pvals, key=lambda k: (pvals[k], k))
    m, out, run = len(order), {}, 0.0
    for j, k in enumerate(order):
        run = max(run, min(1.0, (m - j) * pvals[k]))
        out[k] = run
    return out


def percentile_ci(reps: Sequence[float]) -> list[float]:
    s, b = sorted(reps), len(reps)
    return [s[math.floor(0.025 * b)], s[math.ceil(0.975 * b) - 1]]


def wald_p(est: float, se: float) -> float:
    if se <= 0:
        return 0.0 if est != 0 else 1.0
    return 2 * (1 - _ND.cdf(abs(est) / se))


def batch_se_of(a: dict[str, list[float]], stat: Callable[[dict[str, list[float]], Sequence[int]], float],
                reps: int, batches: int = BATCHES) -> float | None:
    size = reps // batches
    if size < 2:
        return None
    vals = [stat(a, range(g * size, (g + 1) * size)) for g in range(batches)]
    mu = sum(vals) / batches
    return math.sqrt(sum((v - mu) ** 2 for v in vals) / (batches - 1) / batches)


def boot_indices(seed: int, reps: int, b: int) -> list[list[int]]:
    """All path-bootstrap index sets from one stream (independent of the number of workers)."""
    rng = random.Random(seed)
    return [[rng.randrange(reps) for _ in range(reps)] for _ in range(b)]


def _boot_task(args: tuple) -> list[dict[str, dict[str, float]]]:
    arr, chunk = args
    return [{n: family_stats(a, idx) for n, a in arr.items()} for idx in chunk]


FAMILY_KEYS = ("rv", "L2.m", "L2.sd20", "L3.m", "L3.sd20", "L3.trades", "L3.exp", "L3.c0", "L3.ac20",
               "L4.m", "L4.sd20", "L4.trades", "L4.exp", "L4.c0", "L4.ac20", "L4lag60.m", "L4lag60.sd20",
               "L4normal.m", "L4normal.sd20")


def confirmatory(arr: dict[str, dict[str, list[float]]], seed: int, b: int, workers: int) -> dict[str, Any]:
    arr = {n: {k: a[k] for k in FAMILY_KEYS} for n, a in arr.items()}
    reps = len(next(iter(arr.values()))["rv"])
    est = {n: family_stats(a) for n, a in arr.items()}
    idx = boot_indices(seed, reps, b)
    size = max(1, math.ceil(b / max(1, workers * 4)))
    chunks = [idx[j:j + size] for j in range(0, b, size)]
    boots = [x for part in _map(_boot_task, [(arr, c) for c in chunks], workers) for x in part]
    rows: dict[str, dict[str, Any]] = {}
    for n in arr:
        for h, v in est[n].items():
            reps_h = [bt[n][h] for bt in boots]
            mu = sum(reps_h) / b
            se = math.sqrt(sum((x - mu) ** 2 for x in reps_h) / (b - 1))
            bse = batch_se_of(arr[n], lambda a, ix, h=h: family_stats(a, ix)[h], reps)
            rows[f"{h}.n{n}"] = {"estimate": v, "se_path_boot": se, "ci95_percentile": percentile_ci(reps_h),
                                 "z": v / se if se > 0 else None, "p_two_sided": wald_p(v, se),
                                 "se_batch_means": bse}
    adj = holm({k: r["p_two_sided"] for k, r in rows.items()})
    for k, r in rows.items():
        r["p_holm"] = adj[k]
    verdicts: dict[str, Any] = {}
    for h in PRESPEC["family"]:
        ks = [k for k in rows if k.startswith(h["id"] + ".")]
        signs = {math.copysign(1, rows[k]["estimate"]) for k in ks}
        sig = all(rows[k]["p_holm"] < PRESPEC["fwer"]["alpha"] for k in ks)
        want = h["predicted_sign"]
        sign_ok = (len(signs) == 1 and (want.startswith("none") or signs == {1.0 if want == "+" else -1.0}))
        verdicts[h["id"]] = {"level": "supported" if sig and sign_ok else "undetermined",
                             "all_windows_holm_significant": sig, "sign_as_predicted": sign_ok}
    return {"tests": rows, "verdicts": verdicts, "bootstrap_replicates": b}


# --- exploratory ---------------------------------------------------------------------------------------

def _with_bse(a: dict[str, list[float]], fn: Callable[[dict[str, list[float]], Sequence[int] | None], float],
              reps: int) -> dict[str, float | None]:
    est = fn(a, None)
    se = batch_se_of(a, lambda aa, ix: fn(aa, ix), reps)
    return {"estimate": est, "se_batch_means": se, "z": est / se if se else None}


def exploratory(arr: dict[str, dict[str, list[float]]], recs: Sequence[dict[str, Any]],
                blocks: Sequence[float]) -> dict[str, Any]:
    reps = len(recs)
    out: dict[str, Any] = {}
    for n, a in arr.items():
        w: dict[str, Any] = {"coupling": {}, "a_sur": {}, "ac_share": {}, "acf_mean": {}, "lag_gradient": {}}
        for name in SERIES:
            for b in blocks:
                bk = f"{b:g}"
                w["coupling"][f"{name}.b{bk}"] = _with_bse(
                    a, lambda aa, ix, name=name, bk=bk: corr(_sub(aa[f"{name}.m"], ix), _sub(aa[f"{name}.sd{bk}"], ix)), reps)
                w["ac_share"][f"{name}.b{bk}"] = _with_bse(
                    a, lambda aa, ix, name=name, bk=bk: ac_share(_sub(aa[f"{name}.ac{bk}"], ix), _sub(aa[f"{name}.c0"], ix)), reps)
                for al in ALPHAS:
                    w["a_sur"][f"{name}.b{bk}.{al:g}"] = _with_bse(
                        a, lambda aa, ix, name=name, bk=bk, al=al: a_sur(_sub(aa[f"{name}.m"], ix), _sub(aa[f"{name}.sd{bk}"], ix), al), reps)
            acf = [r["windows"][n]["series"][name]["acf"] for r in recs]
            acf2 = [r["windows"][n]["series"][name]["acf_sq"] for r in recs]
            w["acf_mean"][name] = {"lags": list(ACF_LAGS), "x": [sum(v[j] for v in acf) / reps for j in range(len(ACF_LAGS))],
                                   "x_squared": [sum(v[j] for v in acf2) / reps for j in range(len(ACF_LAGS))]}
        for k in (0, *LAGS):
            name = "L4" if k == 0 else f"L4lag{k}"
            w["lag_gradient"][str(k)] = {"coupling_b20": w["coupling"][f"{name}.b20"]["estimate"],
                                         "a_sur_b20_0.05": w["a_sur"][f"{name}.b20.0.05"]["estimate"],
                                         "exposure_mean": sum(a[f"{name}.exp"]) / reps,
                                         "trades_mean": sum(a[f"{name}.trades"]) / reps}
        w["partial_corr_m_trades"] = {name: _with_bse(
            a, lambda aa, ix, name=name: pcorr(_sub(aa[f"{name}.m"], ix), _sub(aa[f"{name}.trades"], ix),
                                               [_sub(aa[f"{name}.exp"], ix), _sub(aa["rv"], ix)]), reps)
            for name in ("L3", "L4") + tuple(f"L4lag{k}" for k in LAGS)}
        out[n] = w
    return out


def t4_check(recs: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Real bootstrap (block 20) vs the normal-approximation surrogate, per replication."""
    out: dict[str, Any] = {}
    sub = [r for r in recs if "t4" in next(iter(r["windows"].values()))]
    if not sub:
        return {"replications": 0}
    for n in sub[0]["windows"]:
        w: dict[str, Any] = {}
        for name in T4_SERIES:
            for al in ALPHAS:
                za = _ND.inv_cdf(1 - al)
                agree, real_a, sur_a = 0, 0, 0
                for r in sub:
                    row = r["windows"][n]
                    p = row["t4"][name][0]
                    st = row["series"][name]
                    s = math.sqrt(max(st["c0"] + st["ac"]["20"], 0.0) / int(n))
                    z = st["m"] / s if s > 0 else 0.0
                    real = (p >= 1 - al) - (p <= al)
                    sur = (z < -za) - (z > za)
                    agree += real == sur
                    real_a += real
                    sur_a += sur
                k = len(sub)
                w[f"{name}.{al:g}"] = {"classification_agreement": agree / k, "a_real": real_a / k, "a_surrogate": sur_a / k}
            sds = [(r["windows"][n]["t4"][name][2], math.sqrt(max(r["windows"][n]["series"][name]["c0"]
                    + r["windows"][n]["series"][name]["ac"]["20"], 0.0) / int(n))) for r in sub]
            ratios = [a / b for a, b in sds if b > 0]
            w[f"{name}.sd_star_over_exact"] = {"mean": sum(ratios) / len(ratios),
                                               "min": min(ratios), "max": max(ratios)} if ratios else None
        out[n] = w
    return {"replications": len(sub), "windows": out}


# --- independence across replications ------------------------------------------------------------------

def _chi2_sf(x: float, df: int) -> float:
    """Wilson-Hilferty approximation of the chi-square upper tail."""
    if x <= 0:
        return 1.0
    z = ((x / df) ** (1 / 3) - (1 - 2 / (9 * df))) / math.sqrt(2 / (9 * df))
    return 1 - _ND.cdf(z)


def serial_dependence(v: Sequence[float], lags: int = 10) -> dict[str, Any]:
    """Autocorrelation over the replication index (replications should be independent)."""
    n = len(v)
    lags = max(1, min(lags, n - 2))
    mu = sum(v) / n
    d = [x - mu for x in v]
    c0 = sum(x * x for x in d) / n
    rho = [sum(d[t] * d[t + k] for t in range(n - k)) / n / c0 if c0 > 0 else 0.0 for k in range(1, lags + 1)]
    q = n * (n + 2) * sum(r * r / (n - k) for k, r in enumerate(rho, 1))
    s = 1 + 2 * sum(rho)
    return {"rho": rho, "ljung_box_q": q, "p_approx": _chi2_sf(q, lags), "bound_2_over_sqrt_n": 2 / math.sqrt(n),
            "n_eff": n / s if s > 0 else None}


def independence(arr: dict[str, dict[str, list[float]]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for n, a in arr.items():
        za = _ND.inv_cdf(0.95)
        z4 = [m / s if s > 0 else 0.0 for m, s in zip(a["L4.m"], a["L4.sd20"])]
        out[n] = {"L4.m": serial_dependence(a["L4.m"]), "L4.sd20": serial_dependence(a["L4.sd20"]),
                  "L4.opposite_indicator": serial_dependence([float(z < -za) for z in z4])}
    ns = list(arr)
    if len(ns) == 2:
        out["across_windows_corr_L4.m"] = corr(arr[ns[0]]["L4.m"], arr[ns[1]]["L4.m"])
    out["note"] = ("replications use distinct derived seeds (checked) and no shared random numbers; windows of one "
                   "replication are nested prefixes of one path and are kept together by the path bootstrap")
    return out


# --- seeds ----------------------------------------------------------------------------------------------

def dc_seed_set(dc_root: FsPath) -> set[int]:
    """Seeds of the D-c truth paths (derived_seed(seed, name, 'truth-path', j)) and their b1 seeds."""
    out: set[int] = set()
    for man_p in sorted(dc_root.glob("*/manifest.json")):
        man = json.loads(man_p.read_text(encoding="utf-8"))
        name, seed, paths = man_p.parent.name, man.get("seed"), man.get("paths")
        if seed is None or paths is None:
            continue
        for j in range(int(paths)):
            s = derived_seed(int(seed), name, "truth-path", str(j))
            b1 = derived_seed(s, "b1")
            out |= {s} | {b1 + i for i in range(len(STRATEGIES))}
    return out


def external_seed_sets(da_seed: int, da_reps: int, windows: Sequence[int], blocks: Sequence[float],
                       stage1: FsPath, dc_root: FsPath) -> dict[str, set[int]]:
    return {"D-a": {s for s, _ in da_seed_roles(da_seed, da_reps, windows, blocks)},
            "Stage 1": stage1_seed_sets(stage1)["all"], "D-c": dc_seed_set(dc_root),
            "roots": {DA_SEED, DB_SEED, DC_SEED}}


def t5_seed(da_seed: int) -> int:
    return derived_seed(da_seed, *B2_LABEL)


def check_t5_seed(seed: int, sets: dict[str, set[int]]) -> dict[str, Any]:
    hits = [k for k, v in sets.items() if seed in v]
    return {"seed": seed, "label": list(B2_LABEL), "compared": {k: len(v) for k, v in sets.items()},
            "collides_with": hits, "separate": not hits}


# --- command --------------------------------------------------------------------------------------------

def _git(args: Sequence[str]) -> str:
    here = FsPath(__file__).resolve().parent
    return subprocess.run(["git", *args], cwd=here, capture_output=True, text=True, check=True).stdout.strip()


def _inside(child: FsPath, parent: FsPath) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def run(args: argparse.Namespace) -> int:
    t0 = time.perf_counter()
    out: FsPath = args.out
    for protected in (args.da_root, args.stage1, args.dc_root):
        if _inside(out, protected):
            raise SystemExit(f"refusing to write inside {protected}")
    if out.exists():
        raise SystemExit(f"refusing to use an existing directory: {out}")
    basic_p, ext_p = args.da_root / "basic" / "da_basic.json", args.da_root / "extended" / "da_extended.json"
    man = json.loads(ext_p.with_name("manifest.json").read_text(encoding="utf-8"))["settings"]
    windows, blocks, bootstrap, da_seed = man["windows"], man["blocks"], man["bootstrap"], man["seed"]
    if args.reps > man["reps"]:
        raise SystemExit(f"--reps {args.reps} exceeds the stored replications ({man['reps']})")
    seeds = external_seed_sets(da_seed, man["reps"], windows, blocks, args.stage1, args.dc_root)
    seed_check = check_t5_seed(t5_seed(da_seed), seeds)
    if not seed_check["separate"]:
        print(json.dumps({"error": "T5 seed collides with an existing seed", **seed_check}), file=sys.stderr)
        return 3
    timing: dict[str, float] = {"seed_check_s": time.perf_counter() - t0}
    tasks = [(i, derived_seed(da_seed, "D-a", "rep", str(i)), windows, blocks, bootstrap,
              i < args.t4_reps, i < args.full_reps) for i in range(args.reps)]
    t1 = time.perf_counter()
    recs = _map(_rep_task, tasks, args.workers)
    timing["t1_t4_s"] = time.perf_counter() - t1
    basic = json.loads(basic_p.read_text(encoding="utf-8"))["records"]
    ext = json.loads(ext_p.read_text(encoding="utf-8"))["records"]
    ver = verify_records(recs, basic, ext, blocks)
    trunc = verify_truncation(recs, blocks)
    if not ver["ok"]:
        print(json.dumps({"error": "recomputation differs from the stored D-a records; nothing written",
                          **ver}), file=sys.stderr)
        return 2
    arr = {str(n): arrays(recs, str(n)) for n in windows}
    t5 = time.perf_counter()
    conf = confirmatory(arr, seed_check["seed"], args.boot, args.workers)
    timing["t5_s"] = time.perf_counter() - t5
    expl = exploratory(arr, recs, blocks)
    res = {"evidence": EVIDENCE, "pilot": args.pilot, "prespec_sha256": prespec_sha256(), "prespec": PRESPEC,
           "verification": {"records": ver, "truncation": trunc}, "seed_check": seed_check,
           "independence": independence(arr), "confirmatory": conf, "t4_surrogate_check": t4_check(recs),
           "exploratory": exploratory_count(expl) | {"tables": expl}}
    timing["total_s"] = time.perf_counter() - t0
    out.mkdir(parents=True)
    atomic_write_json(out / "b2_records.json", {"evidence": EVIDENCE, "records": recs})
    atomic_write_json(out / "b2.json", res)
    manifest = {"schema": SCHEMA, "evidence": EVIDENCE, "pilot": args.pilot,
                "git": {"commit": _git(["rev-parse", "HEAD"]), "uncommitted_changes": bool(_git(["status", "--porcelain"]))},
                "python": platform.python_version(), "started_utc": datetime.now(UTC).isoformat(),
                "settings": {k: (str(v) if isinstance(v, FsPath) else v) for k, v in sorted(vars(args).items())
                             if k != "func"},
                "da_settings": man, "prespec_sha256": prespec_sha256(), "t5_seed": seed_check,
                "inputs": {"basic": sha256_file(basic_p), "extended": sha256_file(ext_p)}, "timing": timing}
    atomic_write_json(out / "manifest.json", manifest)
    sums = "".join(f"{sha256_file(out / f)}  {f}\n" for f in ("b2.json", "b2_records.json", "manifest.json"))
    atomic_write_text(out / "SHA256SUMS.txt", sums)
    print(json.dumps({"out": str(out), "verification_ok": ver["ok"], "timing": timing,
                      "verdicts": conf["verdicts"]}, indent=1))
    return 0


def exploratory_count(expl: dict[str, Any]) -> dict[str, Any]:
    def count(o: Any) -> int:
        if isinstance(o, dict):
            return int("estimate" in o) + sum(count(v) for v in o.values())
        return 0
    return {"exploratory_estimates": count(expl),
            "note": "exploratory; batch-means SEs; no verdict and no multiplicity control"}


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m moneylab.research.v06.b2check", description=EVIDENCE)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prespec", help="print the pre-specification and its SHA-256")
    r = sub.add_parser("run")
    r.add_argument("--da-root", type=FsPath, required=True)
    r.add_argument("--stage1", type=FsPath, required=True)
    r.add_argument("--dc-root", type=FsPath, required=True)
    r.add_argument("--out", type=FsPath, required=True)
    r.add_argument("--reps", type=int, default=2000)
    r.add_argument("--workers", type=int, default=1)
    r.add_argument("--t4-reps", type=int, default=200)
    r.add_argument("--full-reps", type=int, default=5)
    r.add_argument("--boot", type=int, default=2000)
    r.add_argument("--pilot", action="store_true")
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "prespec":
        print(json.dumps({"sha256": prespec_sha256(), "prespec": PRESPEC}, indent=1))
        return 0
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
