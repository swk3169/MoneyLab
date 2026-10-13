"""Independent checks of the D-a L0 rung after the H-a0 failure. SYNTHETIC / NOT_EVIDENCE.

Read-only: reads finished D-a result files, recomputes a few replications in memory and prints JSON.
Writes nothing and changes no verdict (H-a0 stays FAIL). Kept apart from diagnostics.py on purpose.

Commands (python -m moneylab.research.v06.l0check ...):
  decompose  --basic DA_BASIC_JSON          every replication: rate excess split into path noise,
                                            bootstrap variance bias, bootstrap SE variability, shape
  recompute  --basic DA_BASIC_JSON --reps   regenerate L0 for some replications, re-run the bootstrap,
                                            compare with the stored record, original vs resample SEs
  compare    --a DA_BASIC_JSON --b DA_BASIC_JSON [--first K]   records of two runs, replication by replication

Theory used: the stationary bootstrap (Politis & Romano 1994) resamples the series circularly with
geometric blocks of mean L; the first n values of the infinite block sequence are kept, which is
what stats._blocks does by truncating the last block. Two resampled values k apart come from the
same block with probability q^k (q = 1 - 1/L) and are then x_i and x_(i+k mod n); otherwise they are
independent uniform draws. Hence, exactly,
    n var*(m*) = c(0) + 2 sum_{k=1}^{n-1} (1 - k/n) q^k c(k),
with c(k) the CIRCULAR sample autocovariances around the sample mean (Politis & Romano write the same
sum with weights (1 - k/n) q^k + (k/n) q^(n-k) on the ordinary, non-circular autocovariances). For iid
data with variance s2, E c(0) = s2 (n-1)/n and E c(k) = -s2/n (k >= 1), so
    E var*(m*) / (s2/n) = (n-1)/n - (2/n) sum_{k=1}^{n-1} (1 - k/n) q^k  ~  1 - (2L - 1)/n.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Iterator, Sequence
from pathlib import Path as FsPath
from statistics import NormalDist
from typing import Any

from moneylab.research.stats import derived_seed
from moneylab.research.v06.diagnostics import (
    DA_SEED,
    NORMAL,
    DaConfig,
    _da_series,
    _map,
    batch_length,
    batch_se,
    resample_with_se,
    upper_p_centred,
    upper_p_student,
)

EVIDENCE = "SYNTHETIC / NOT_EVIDENCE (D-a L0 check; H-a0 stays FAIL; Stage 1 verdicts unchanged)"
ALPHAS = (0.05, 0.0125)
L0_SIGMA2 = NORMAL.annual_vol ** 2 / 365.0      # daily variance of the L0 (iid normal) E0 return


# --- stationary bootstrap theory ----------------------------------------------------------------------

def sb_weights(n: int, mean_block: float) -> list[float]:
    """Weights w(0..n-1) of the circular autocovariances in n var*(m*) (w(0) = 1)."""
    q = 1.0 - 1.0 / max(mean_block, 1.0)
    return [1.0] + [(1 - k / n) * q ** k for k in range(1, n)]


def circular_autocov(x: Sequence[float]) -> list[float]:
    n = len(x)
    m = sum(x) / n
    d = [v - m for v in x]
    return [sum(d[t] * d[(t + k) % n] for t in range(n)) / n for k in range(n)]


def sb_variance(x: Sequence[float], mean_block: float) -> float:
    """Exact bootstrap variance of the resample mean (expectation over resamples, no Monte Carlo)."""
    n = len(x)
    c, b = circular_autocov(x), sb_weights(n, mean_block)
    return (c[0] + 2 * sum(b[k] * c[k] for k in range(1, n))) / n


def sb_iid_ratio(n: int, mean_block: float) -> float:
    """E var*(m*) / (s2 / n) for iid data: the expected variance shortfall of the bootstrap."""
    return (n - 1) / n - 2 / n * sum(sb_weights(n, mean_block)[1:])


# --- stored records -------------------------------------------------------------------------------------

def load_records(path: FsPath) -> list[dict[str, Any]]:
    return json.loads(path.read_text(encoding="utf-8"))["records"]


def l0_rows(records: Sequence[dict[str, Any]]) -> Iterator[tuple[int, str, dict[str, Any]]]:
    for i, rec in enumerate(records):
        for n, row in rec.items():
            yield i, n, row["L0.h1"]


def _rate(hits: Sequence[bool]) -> dict[str, float]:
    n = len(hits)
    p = sum(hits) / n
    return {"estimate": p, "se": math.sqrt(p * (1 - p) / n)}


def _paired(a: Sequence[bool], b: Sequence[bool]) -> dict[str, float]:
    """Rate difference b - a on the same replications, with its paired SE."""
    d = [int(y) - int(x) for x, y in zip(a, b)]
    n = len(d)
    m = sum(d) / n
    v = sum((x - m) ** 2 for x in d) / (n - 1) if n > 1 else math.nan
    return {"estimate": m, "se": math.sqrt(v / n)}


def decompose(records: Sequence[dict[str, Any]], sigma2: float = L0_SIGMA2) -> dict[str, Any]:
    """Per window, block and alpha, both tails of the L0 H1 test, on the same replications:
      oracle      m / true SE against the normal quantile (path noise only)
      bias        m / (true SE x sqrt(E ratio)) (adds the expected bootstrap variance shortfall)
      sd_star     m / sd* (adds the replication-to-replication variability of the bootstrap SE)
      centred     the stored percentile p-value (adds the bootstrap distribution shape and B)
      studentized the stored studentized p-value
    and the steps between them as paired differences."""
    by: dict[str, dict[str, list]] = {}
    for _, n, row in l0_rows(records):
        for blk, (pc, ps, sdb) in row["p"].items():
            by.setdefault(f"{n}|{blk}", {"m": [], "sd": [], "pc": [], "ps": [], "se": []})
            g = by[f"{n}|{blk}"]
            g["m"].append(row["m"])
            g["sd"].append(sdb)
            g["pc"].append(pc)
            g["ps"].append(ps)
            g["se"].append(row["se"])
    out: dict[str, Any] = {}
    for key, g in sorted(by.items()):
        n_s, blk_s = key.split("|")
        n, blk = int(n_s), float(blk_s)
        se_true = math.sqrt(sigma2 / n)
        ratio = sb_iid_ratio(n, blk)
        reps = len(g["m"])
        sd_ratio = [s / se_true for s in g["sd"]]
        cell: dict[str, Any] = {
            "replications": reps,
            "expected_var_ratio_iid": ratio,
            "observed_mean_sd_star_sq_ratio": sum(r * r for r in sd_ratio) / reps,
            "observed_mean_sd_star_ratio": sum(sd_ratio) / reps,
            "observed_cv_sd_star": _cv(sd_ratio),
            "mean_m_over_true_se": sum(g["m"]) / reps / se_true,
            "mean_m_sq_over_true_var": sum(m * m for m in g["m"]) / reps / (sigma2 / n),
            "mean_batch_se_sq_over_true_var": sum(s * s for s in g["se"]) / reps / (sigma2 / n),
            "tails": {},
        }
        for a in ALPHAS:
            z = NormalDist().inv_cdf(1 - a)
            for tail, sign in (("reject", 1), ("opposite", -1)):
                oracle = [sign * m / se_true >= z for m in g["m"]]
                bias = [sign * m / (se_true * math.sqrt(ratio)) >= z for m in g["m"]]
                sdst = [sdb > 0 and sign * m / sdb >= z for m, sdb in zip(g["m"], g["sd"])]
                cen = [(p <= a) if sign > 0 else (p >= 1 - a) for p in g["pc"]]
                stu = [(p <= a) if sign > 0 else (p >= 1 - a) for p in g["ps"]]
                cell["tails"][f"{a}.{tail}"] = {
                    "rates": {"oracle": _rate(oracle), "bias": _rate(bias), "sd_star": _rate(sdst),
                              "centred": _rate(cen), "studentized": _rate(stu)},
                    "steps": {"path_noise (oracle - alpha)": {"estimate": sum(oracle) / reps - a,
                                                              "se": math.sqrt(a * (1 - a) / reps)},
                              "variance_bias (bias - oracle)": _paired(oracle, bias),
                              "se_variability (sd_star - bias)": _paired(bias, sdst),
                              "shape_and_B (centred - sd_star)": _paired(sdst, cen),
                              "studentized - centred": _paired(cen, stu)},
                }
        out[key] = cell
    return {"evidence": EVIDENCE, "sigma2": sigma2, "cells": out}


def _cv(x: Sequence[float]) -> float:
    m = sum(x) / len(x)
    return math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1)) / m


# --- recomputation of selected replications ------------------------------------------------------------

def _recompute_task(args: tuple[int, dict[str, Any], tuple[int, ...], tuple[float, ...], int, int]) -> dict[str, Any]:
    i, stored, windows, blocks, bootstrap, seed = args
    rep_seed = derived_seed(seed, "D-a", "rep", str(i))
    cfg = DaConfig(rungs=("L0",), windows=windows, blocks=blocks, bootstrap=bootstrap)
    out: dict[str, Any] = {"rep": i}
    for n, cells in _da_series(cfg, rep_seed).items():
        x = cells["L0.h1"]["x"]
        batch = batch_length(n)
        m, se = sum(x) / n, batch_se(x, batch)
        s = stored[str(n)]["L0.h1"]
        row: dict[str, Any] = {"m_equal": m == s["m"], "se_equal": se == s["se"], "m": m, "se_batch": se,
                               "se_iid": math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1) / n),
                               "acov_sum_k1": sum(circular_autocov(x)[1:]), "blocks": {}}
        for blk in blocks:
            means, ses = resample_with_se([x], mean_block=blk, resamples=bootstrap,
                                          seed=derived_seed(rep_seed, "boot", str(n), f"{blk:g}"), batch=batch)
            mb, sb = means[0], ses[0]
            pc, ps = upper_p_centred(m, mb), upper_p_student(m, se, mb, sb)
            mm = sum(mb) / len(mb)
            var_mc = sum((v - mm) ** 2 for v in mb) / (len(mb) - 1)
            tstar = sorted((v - m) / e for v, e in zip(mb, sb) if e > 0)
            k = len(tstar)
            row["blocks"][f"{blk:g}"] = {
                "p_equal": [pc, ps] == s["p"][f"{blk:g}"][:2], "p": [pc, ps],
                "var_star_mc": var_mc, "var_star_exact": sb_variance(x, blk),
                "mean_se_star_sq": sum(e * e for e in sb) / len(sb),
                "t_star_q05": tstar[int(0.05 * k)], "t_star_q95": tstar[int(0.95 * k) - 1],
                "t_star_sd": math.sqrt(sum(t * t for t in tstar) / k - (sum(tstar) / k) ** 2),
            }
        out[str(n)] = row
    return out


def recompute(records: Sequence[dict[str, Any]], reps: Sequence[int], *, windows: Sequence[int] = (730, 2227),
              blocks: Sequence[float] = (5.0, 20.0, 60.0), bootstrap: int = 1999, seed: int = DA_SEED,
              workers: int = 1) -> dict[str, Any]:
    tasks = [(i, records[i], tuple(windows), tuple(blocks), bootstrap, seed) for i in reps]
    rows = _map(_recompute_task, tasks, workers)
    summary: dict[str, Any] = {}
    for n in windows:
        rs = [r[str(n)] for r in rows]
        k = len(rs)
        cell: dict[str, Any] = {
            "replications": k,
            "all_m_se_equal": all(r["m_equal"] and r["se_equal"] for r in rs),
            "mean_se_batch_sq_over_iid_sq": sum((r["se_batch"] / r["se_iid"]) ** 2 for r in rs) / k,
            "mean_se_iid_sq_over_true": sum(r["se_iid"] ** 2 for r in rs) / k / (L0_SIGMA2 / n),
            "mean_acov_sum_k1_over_s2": sum(r["acov_sum_k1"] for r in rs) / k / L0_SIGMA2,
            "blocks": {},
        }
        for blk in blocks:
            bs = [r["blocks"][f"{blk:g}"] for r in rs]
            cell["blocks"][f"{blk:g}"] = {
                "all_p_equal": all(b["p_equal"] for b in bs),
                "expected_var_ratio_iid": sb_iid_ratio(n, blk),
                "mean_var_exact_over_true": sum(b["var_star_exact"] for b in bs) / k / (L0_SIGMA2 / n),
                "mean_var_mc_over_exact": sum(b["var_star_mc"] / b["var_star_exact"] for b in bs) / k,
                "mean_se_star_sq_over_var_star_mc": sum(b["mean_se_star_sq"] / b["var_star_mc"] for b in bs) / k,
                "mean_se_batch_sq_over_var_star_mc": sum(r["se_batch"] ** 2 / b["var_star_mc"]
                                                         for r, b in zip(rs, bs)) / k,
                "mean_t_star_q05": sum(b["t_star_q05"] for b in bs) / k,
                "mean_t_star_q95": sum(b["t_star_q95"] for b in bs) / k,
                "mean_t_star_sd": sum(b["t_star_sd"] for b in bs) / k,
            }
        summary[str(n)] = cell
    return {"evidence": EVIDENCE, "reps": list(reps), "summary": summary, "rows": rows}


def original_t_quantiles(records: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Sampling distribution of the original studentized statistic m / se_batch over the stored
    replications (exactly t with n // batch - 1 df for iid normal data)."""
    out = {}
    by: dict[str, list[float]] = {}
    for _, n, row in l0_rows(records):
        by.setdefault(n, []).append(row["m"] / row["se"])
    for n, t in by.items():
        t = sorted(t)
        k = len(t)
        out[n] = {"df": int(n) // batch_length(int(n)) - 1, "q05": t[int(0.05 * k)], "q95": t[int(0.95 * k) - 1],
                  "sd": math.sqrt(sum(v * v for v in t) / k - (sum(t) / k) ** 2)}
    return out


def compare(a: Sequence[dict[str, Any]], b: Sequence[dict[str, Any]], first: int) -> dict[str, Any]:
    k = min(first, len(a), len(b))
    diff = [i for i in range(k) if a[i] != b[i]]
    return {"evidence": EVIDENCE, "compared": k, "identical": k - len(diff), "different": diff}


# --- CLI -------------------------------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m moneylab.research.v06.l0check", description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("decompose")
    d.add_argument("--basic", type=FsPath, required=True)
    r = sub.add_parser("recompute")
    r.add_argument("--basic", type=FsPath, required=True)
    r.add_argument("--reps", type=int, nargs="+", required=True)
    r.add_argument("--workers", type=int, default=1)
    r.add_argument("--rows", action="store_true", help="also print every replication")
    c = sub.add_parser("compare")
    c.add_argument("--a", type=FsPath, required=True)
    c.add_argument("--b", type=FsPath, required=True)
    c.add_argument("--first", type=int, default=20)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "decompose":
        recs = load_records(args.basic)
        res = decompose(recs)
        res["original_t"] = original_t_quantiles(recs)
    elif args.cmd == "recompute":
        res = recompute(load_records(args.basic), args.reps, workers=args.workers)
        if not args.rows:
            res.pop("rows")
    else:
        res = compare(load_records(args.a), load_records(args.b), args.first)
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
