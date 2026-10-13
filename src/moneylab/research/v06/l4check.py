"""F1: read-only look at the D-a L4 tail asymmetry. SYNTHETIC / NOT_EVIDENCE, exploratory.

Reads finished D-a result files (basic = L3, extended = L4/L5, the L6 anchors and the extended
criteria report) and prints JSON. No simulation, no resampling, no random numbers; it writes nothing
and changes no verdict (H-a0 stays FAIL, Stage 1 verdicts unchanged). Nothing here is a confirmatory
test: the z values are descriptive and the report counts how many were computed.

Kept apart from diagnostics.py and l0check.py on purpose: it imports neither, and recomputes every
rate from the stored per-replication values with its own code.

Command (python -m moneylab.research.v06.l4check ...):
  analyse --root DA_MAIN_DIR [--report DA_REPORT_EXTENDED_JSON]

Facts from the D-a construction used below (diagnostics._da_series):
  * L3, L4 and L5 of one replication share the GARCH path; L3 holds the M60 positions circularly
    shifted, so its exposure equals L4's exactly; L5 holds L4's positions.
  * L5 is tested against the centre mean(net) - mean(gross), so its test statistic m - centre is the
    L4 gross mean of the same replication. The decomposition uses that statistic for L5.
  * Stored per replication and window: m, se (batch SE of the original series), exp, trades and, per
    block, [p centred, p studentized, sd*] (sd* = SD of the resample means).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections.abc import Callable, Sequence
from pathlib import Path as FsPath
from statistics import NormalDist
from typing import Any

EVIDENCE = ("SYNTHETIC / NOT_EVIDENCE (D-a F1 L4 check; exploratory, not a confirmatory test; "
            "H-a0 stays FAIL; Stage 1 verdicts unchanged)")
ALPHAS = (0.05, 0.0125)
BLOCKS = ("5", "20", "60")
METHODS = ("centred", "studentized")           # index 0 and 1 of the stored p triple; index 2 = sd*
RUNGS = ("L3", "L4", "L5")
BATCHES = 20                                    # contiguous replication batches for SEs of medians, skews
SETTINGS_KEYS = ("seed", "reps", "windows", "blocks", "bootstrap", "theta_min")
TOL = 1e-9
_ND = NormalDist()
Z975 = _ND.inv_cdf(0.975)


class PairingError(RuntimeError):
    pass


# --- small statistics -----------------------------------------------------------------------------------

def _mean(x: Sequence[float]) -> float:
    return sum(x) / len(x)


def _sd(x: Sequence[float]) -> float:
    m = _mean(x)
    return math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))


def _median(x: Sequence[float]) -> float:
    s = sorted(x)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def _skew(x: Sequence[float]) -> float:
    m, n = _mean(x), len(x)
    v = sum((a - m) ** 2 for a in x) / n
    return sum((a - m) ** 3 for a in x) / n / v ** 1.5


def _exkurt(x: Sequence[float]) -> float:
    m, n = _mean(x), len(x)
    v = sum((a - m) ** 2 for a in x) / n
    return sum((a - m) ** 4 for a in x) / n / v ** 2 - 3


def _with_z(est: float, se: float) -> dict[str, float]:
    z = est / se if se > 0 else (0.0 if est == 0 else math.copysign(math.inf, est))
    return {"estimate": est, "se": se, "ci95": [est - Z975 * se, est + Z975 * se], "z": z}


def batch_se(x: Sequence[float], stat: Callable[[Sequence[float]], float], batches: int = BATCHES) -> float:
    """SE of stat(x) from `batches` contiguous, disjoint batches of replications (replications are
    independent, so batch statistics are too); SE = SD of the batch values / sqrt(batches)."""
    size = len(x) // batches
    vals = [stat(x[g * size:(g + 1) * size]) for g in range(batches)]
    return _sd(vals) / math.sqrt(batches)


def describe(x: Sequence[float]) -> dict[str, Any]:
    """Moments of a per-replication quantity; batch SEs; the median with an order-statistic 95 % CI."""
    s, n = sorted(x), len(x)
    half = Z975 * math.sqrt(n) / 2
    lo, hi = max(0, math.floor(n / 2 - half) - 1), min(n - 1, math.ceil(n / 2 + half) - 1)
    neg = sum(1 for v in x if v < 0) / n
    return {"n": n, "mean": _with_z(_mean(x), _sd(x) / math.sqrt(n)), "sd": _sd(x),
            "median": {"estimate": _median(x), "ci95_order_stat": [s[lo], s[hi]],
                       "batch_se": batch_se(x, _median)},
            "share_negative": _with_z(neg - 0.5, math.sqrt(neg * (1 - neg) / n)) | {"share": neg},
            "skew": _with_z(_skew(x), batch_se(x, _skew)), "excess_kurtosis": _exkurt(x)}


def corr(x: Sequence[float], y: Sequence[float]) -> dict[str, Any]:
    """Pearson correlation over replications with a Fisher-z 95 % CI (replications independent)."""
    n, mx, my = len(x), _mean(x), _mean(y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sxx, syy = sum((a - mx) ** 2 for a in x), sum((b - my) ** 2 for b in y)
    if sxx == 0 or syy == 0:
        return {"estimate": None, "ci95": None, "z": None, "n": n}
    r = max(-1.0, min(1.0, sxy / math.sqrt(sxx * syy)))
    if abs(r) == 1.0:
        return {"estimate": r, "ci95": [r, r], "z": math.copysign(math.inf, r), "n": n}
    f, s = math.atanh(r), 1 / math.sqrt(n - 3)
    return {"estimate": r, "ci95": [math.tanh(f - Z975 * s), math.tanh(f + Z975 * s)], "z": f / s, "n": n}


def paired(a: Sequence[float], b: Sequence[float]) -> dict[str, Any]:
    """Mean of b - a over the same replications, SE from the paired differences, normal 95 % CI."""
    d = [y - x for x, y in zip(a, b)]
    return _with_z(_mean(d), _sd(d) / math.sqrt(len(d))) | {"n": len(d)}


def rate(hits: Sequence[int]) -> dict[str, float]:
    n = len(hits)
    p = sum(hits) / n
    return {"estimate": p, "se": math.sqrt(p * (1 - p) / n), "n": n}


def tails(ps: Sequence[float], alpha: float) -> tuple[list[int], list[int]]:
    """Pre-registered tail rule: reject p <= alpha, opposite p >= 1 - alpha."""
    return [int(p <= alpha) for p in ps], [int(p >= 1 - alpha) for p in ps]


def tail_summary(rej: Sequence[int], opp: Sequence[int]) -> dict[str, Any]:
    return {"reject": rate(rej), "opposite": rate(opp), "asymmetry": paired(rej, opp)}


def tail_steps(a: tuple[Sequence[int], Sequence[int]], b: tuple[Sequence[int], Sequence[int]]) -> dict[str, Any]:
    """Paired changes from a to b of the reject tail, the opposite tail and A = opposite - reject."""
    asym_a = [o - r for r, o in zip(*a)]
    asym_b = [o - r for r, o in zip(*b)]
    return {"reject": paired(a[0], b[0]), "opposite": paired(a[1], b[1]), "asymmetry": paired(asym_a, asym_b)}


def jacobi_eigenvalues(a: list[list[float]], sweeps: int = 100) -> list[float]:
    """Eigenvalues of a symmetric matrix (cyclic Jacobi rotations)."""
    n = len(a)
    m = [row[:] for row in a]
    for _ in range(sweeps):
        off = sum(m[i][j] ** 2 for i in range(n) for j in range(n) if i != j)
        if off < 1e-22:
            break
        for p in range(n - 1):
            for q in range(p + 1, n):
                if abs(m[p][q]) < 1e-300:
                    continue
                theta = (m[q][q] - m[p][p]) / (2 * m[p][q])
                t = math.copysign(1.0, theta) / (abs(theta) + math.sqrt(theta * theta + 1))
                c = 1 / math.sqrt(t * t + 1)
                s = t * c
                for k in range(n):
                    mkp, mkq = m[k][p], m[k][q]
                    m[k][p], m[k][q] = c * mkp - s * mkq, s * mkp + c * mkq
                for k in range(n):
                    mpk, mqk = m[p][k], m[q][k]
                    m[p][k], m[q][k] = c * mpk - s * mqk, s * mpk + c * mqk
    return sorted((m[i][i] for i in range(n)), reverse=True)


def effective_tests(series: dict[str, Sequence[int]]) -> dict[str, Any]:
    """Li & Ji (2005) effective number of tests from the eigenvalues of the indicator correlation matrix
    (descriptive; indicators that never vary are dropped)."""
    keys = [k for k, v in series.items() if 0 < sum(v) < len(v)]
    if not keys:
        return {"tests": len(series), "used": 0, "m_eff": None}
    mat = [[1.0 if i == j else corr(series[a], series[b])["estimate"] for j, b in enumerate(keys)]
           for i, a in enumerate(keys)]
    lam = jacobi_eigenvalues(mat)
    m_eff = sum((1.0 if x >= 1 else 0.0) + (abs(x) - math.floor(abs(x))) for x in lam)
    return {"tests": len(series), "used": len(keys), "m_eff": m_eff, "largest_eigenvalues": lam[:5]}


# --- inputs ---------------------------------------------------------------------------------------------

def load_json(path: FsPath) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: FsPath) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_pairing(basic: dict[str, Any], ext: dict[str, Any], basic_manifest: dict[str, Any],
                  ext_manifest: dict[str, Any]) -> dict[str, Any]:
    """Records carry no replication index, so pairing is by order. Settings and commit must agree and,
    replication by replication, L3/L4/L5 must have the same exposure and L4/L5 the same trades."""
    problems = []
    for k in SETTINGS_KEYS:
        if basic_manifest["settings"].get(k) != ext_manifest["settings"].get(k):
            problems.append(f"setting {k}: {basic_manifest['settings'].get(k)} != {ext_manifest['settings'].get(k)}")
    if basic_manifest["git"]["commit"] != ext_manifest["git"]["commit"]:
        problems.append("commit differs")
    rb, re_ = basic["records"], ext["records"]
    if len(rb) != len(re_) or len(rb) != ext_manifest["settings"].get("reps"):
        problems.append(f"record counts {len(rb)} / {len(re_)} vs reps {ext_manifest['settings'].get('reps')}")
    checked = 0
    for i, (b, e) in enumerate(zip(rb, re_)):
        if set(b) != set(e):
            problems.append(f"rep {i}: windows differ")
            continue
        for n in b:
            l3, l4, l5 = b[n]["L3.h1"], e[n]["L4.h1"], e[n]["L5.h1"]
            if not l3["exp"] == l4["exp"] == l5["exp"]:
                problems.append(f"rep {i} n {n}: exposure {l3['exp']} / {l4['exp']} / {l5['exp']}")
            if l4["trades"] != l5["trades"]:
                problems.append(f"rep {i} n {n}: trades {l4['trades']} / {l5['trades']}")
            checked += 1
    return {"ok": not problems, "checked": checked, "problems": problems[:20], "problem_count": len(problems)}


def ladder(basic: dict[str, Any], ext: dict[str, Any]) -> dict[str, dict[str, list[dict[str, Any]]]]:
    """{window: {rung: per-replication rows}} with rows in replication order."""
    out: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for b, e in zip(basic["records"], ext["records"]):
        for n in b:
            w = out.setdefault(n, {r: [] for r in RUNGS})
            w["L3"].append(b[n]["L3.h1"])
            w["L4"].append(e[n]["L4.h1"])
            w["L5"].append(e[n]["L5.h1"])
    return out


def statistic(rows: dict[str, list[dict[str, Any]]], rung: str) -> list[float]:
    """Per replication m - centre: the centre is 0 except for L5, where m - centre = L4's m."""
    return [r["m"] for r in rows["L4" if rung == "L5" else rung]]


def p_list(rows: Sequence[dict[str, Any]], blk: str, method: str) -> list[float]:
    return [r["p"][blk][METHODS.index(method)] for r in rows]


def sd_star(rows: Sequence[dict[str, Any]], blk: str) -> list[float]:
    return [r["p"][blk][2] for r in rows]


# --- A: the L3 -> L4 -> L5 ladder -----------------------------------------------------------------------

def analyse_ladder(lad: dict[str, dict[str, list[dict[str, Any]]]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for n, rows in lad.items():
        w: dict[str, Any] = {"rungs": {}, "steps": {}}
        for rung in RUNGS:
            rs = rows[rung]
            m = [r["m"] for r in rs]
            sd_m = _sd(m)
            se = [r["se"] for r in rs]
            entry: dict[str, Any] = {
                "m": describe(m), "test_statistic": describe(statistic(rows, rung)) if rung == "L5" else "= m",
                "se_original": {"mean": _mean(se), "rms_over_sd_m": math.sqrt(_mean([v * v for v in se])) / sd_m},
                "exposure": {"mean": _mean([r["exp"] for r in rs]), "sd": _sd([r["exp"] for r in rs])},
                "trades": {"mean": _mean([r["trades"] for r in rs]), "sd": _sd([r["trades"] for r in rs])},
                "blocks": {}}
            sd_stat = _sd(statistic(rows, rung))
            for blk in BLOCKS:
                ss = sd_star(rs, blk)
                b: dict[str, Any] = {"sd_star_mean": _mean(ss),
                                     "sd_star_rms_over_sd_stat": math.sqrt(_mean([v * v for v in ss])) / sd_stat,
                                     "cells": {}}
                for meth in METHODS:
                    for a in ALPHAS:
                        b["cells"][f"{meth}.{a:g}"] = tail_summary(*tails(p_list(rs, blk, meth), a))
                entry["blocks"][blk] = b
            w["rungs"][rung] = entry
        for prev, cur in (("L3", "L4"), ("L4", "L5")):
            st: dict[str, Any] = {
                "m": paired([r["m"] for r in rows[prev]], [r["m"] for r in rows[cur]]),
                "se_original": paired([r["se"] for r in rows[prev]], [r["se"] for r in rows[cur]]),
                "trades": paired([r["trades"] for r in rows[prev]], [r["trades"] for r in rows[cur]]),
                "corr_m": corr([r["m"] for r in rows[prev]], [r["m"] for r in rows[cur]]),
                "blocks": {}}
            for blk in BLOCKS:
                bs: dict[str, Any] = {"sd_star": paired(sd_star(rows[prev], blk), sd_star(rows[cur], blk))}
                for meth in METHODS:
                    for a in ALPHAS:
                        bs[f"{meth}.{a:g}"] = tail_steps(tails(p_list(rows[prev], blk, meth), a),
                                                         tails(p_list(rows[cur], blk, meth), a))
                st["blocks"][blk] = bs
            w["steps"][f"{cur}-{prev}"] = st
        out[n] = w
    return out


# --- B: mechanism ---------------------------------------------------------------------------------------

def _terciles(key: Sequence[float]) -> list[int]:
    order = sorted(range(len(key)), key=lambda i: (key[i], i))
    g = [0] * len(key)
    for rank, i in enumerate(order):
        g[i] = min(2, rank * 3 // len(key))
    return g


def conditional_tails(groups: Sequence[int], ps: Sequence[float], alpha: float) -> list[dict[str, Any]]:
    rej, opp = tails(ps, alpha)
    out = []
    for g in range(3):
        idx = [i for i, x in enumerate(groups) if x == g]
        out.append({"tercile": g + 1, "reject": rate([rej[i] for i in idx]), "opposite": rate([opp[i] for i in idx])})
    return out


def decomposition(stat: Sequence[float], ss: Sequence[float], ps: Sequence[float], alpha: float) -> dict[str, Any]:
    """Deterministic substitutions on the stored values (no random numbers, no correction applied to any
    test): each stage swaps one ingredient of a normal-approximation test for the stored one.
      oracle        stat / SD over replications of stat (Monte Carlo SD stands in for the true SD)
      var_bias      stat / rms(sd*)          adds the average bootstrap SD shortfall
      sd_spread     stat / sd*[i + n/2]      adds the spread of sd*, pairing broken by a fixed rotation
      sd_dependence stat / sd*[i]            adds the dependence between stat and its own sd*
      centred       stored centred p         adds the shape of the bootstrap distribution (and B)"""
    n = len(stat)
    za = _ND.inv_cdf(1 - alpha)
    s, rms = _sd(stat), math.sqrt(_mean([v * v for v in ss]))
    half = n // 2

    def norm(den: Callable[[int], float]) -> tuple[list[int], list[int]]:
        z = [stat[i] / den(i) for i in range(n)]
        return [int(v > za) for v in z], [int(v < -za) for v in z]

    stages = {"oracle": norm(lambda i: s), "var_bias": norm(lambda i: rms),
              "sd_spread": norm(lambda i: ss[(i + half) % n]), "sd_dependence": norm(lambda i: ss[i]),
              "centred": tails(ps, alpha)}
    names = list(stages)
    return {"stages": {k: tail_summary(*v) for k, v in stages.items()},
            "steps": {f"{b}-{a}": tail_steps(stages[a], stages[b]) for a, b in zip(names, names[1:])}}


def analyse_mechanism(lad: dict[str, dict[str, list[dict[str, Any]]]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for n, rows in lad.items():
        w: dict[str, Any] = {}
        for rung in RUNGS:
            rs = rows[rung]
            stat = statistic(rows, rung)
            se = [r["se"] for r in rs]
            exp = [r["exp"] for r in rs]
            trades = [float(r["trades"]) for r in rs]
            e: dict[str, Any] = {
                "corr": {"stat_se": corr(stat, se), "stat_exposure": corr(stat, exp),
                         "stat_trades": corr(stat, trades), "se_exposure": corr(se, exp),
                         "stat_sd_star": {blk: corr(stat, sd_star(rs, blk)) for blk in BLOCKS}},
                "by_se_tercile_b20_centred": {f"{a:g}": conditional_tails(_terciles(se), p_list(rs, "20", "centred"), a)
                                              for a in ALPHAS},
                "by_exposure_tercile_b20_centred": {f"{a:g}": conditional_tails(_terciles(exp), p_list(rs, "20", "centred"), a)
                                                    for a in ALPHAS},
                "decomposition": {f"b{blk}.{a:g}": decomposition(stat, sd_star(rs, blk), p_list(rs, blk, "centred"), a)
                                  for blk in BLOCKS for a in ALPHAS}}
            w[rung] = e
        w["alignment_L4_vs_L3"] = {
            "note": "same path and the same exposure; only the timing of the positions against the returns differs",
            "exposure_identical": all(a["exp"] == b["exp"] for a, b in zip(rows["L3"], rows["L4"])),
            "m_difference": describe([b["m"] - a["m"] for a, b in zip(rows["L3"], rows["L4"])]),
            "corr_m": corr([r["m"] for r in rows["L3"]], [r["m"] for r in rows["L4"]])}
        out[n] = w
    return out


# --- C: bootstrap and dependence ------------------------------------------------------------------------

def analyse_bootstrap(lad: dict[str, dict[str, list[dict[str, Any]]]]) -> dict[str, Any]:
    out: dict[str, Any] = {"method": {}, "block": {}, "dependence": {}}
    for n, rows in lad.items():
        for rung in RUNGS:
            rs = rows[rung]
            for a in ALPHAS:
                for blk in BLOCKS:
                    out["method"][f"{rung}.n{n}.b{blk}.{a:g}"] = tail_steps(
                        tails(p_list(rs, blk, "centred"), a), tails(p_list(rs, blk, "studentized"), a))
                for meth in METHODS:
                    t = {blk: tails(p_list(rs, blk, meth), a) for blk in BLOCKS}
                    out["block"][f"{rung}.n{n}.{meth}.{a:g}"] = {"b5-b20": tail_steps(t["20"], t["5"]),
                                                                  "b60-b20": tail_steps(t["20"], t["60"])}
    ns = list(lad)
    dep: dict[str, Any] = {}
    if len(ns) == 2:
        a_, b_ = ns
        dep["corr_m_across_windows"] = {r: corr([x["m"] for x in lad[a_][r]], [x["m"] for x in lad[b_][r]]) for r in RUNGS}
        dep["nested_prefix_reference"] = math.sqrt(min(int(a_), int(b_)) / max(int(a_), int(b_)))
    dep["corr_m_across_rungs"] = {n: {"L3-L4": corr([x["m"] for x in lad[n]["L3"]], [x["m"] for x in lad[n]["L4"]]),
                                      "L4-L5": corr([x["m"] for x in lad[n]["L4"]], [x["m"] for x in lad[n]["L5"]])}
                                  for n in ns}
    for a in ALPHAS:
        series: dict[str, list[int]] = {}
        l4: dict[str, list[int]] = {}
        for n in ns:
            for rung in RUNGS:
                for blk in BLOCKS:
                    for meth in METHODS:
                        rej, opp = tails(p_list(lad[n][rung], blk, meth), a)
                        series[f"{rung}.n{n}.b{blk}.{meth}.reject"] = rej
                        series[f"{rung}.n{n}.b{blk}.{meth}.opposite"] = opp
                        if rung == "L4":
                            l4[f"n{n}.b{blk}.{meth}.reject"] = rej
                            l4[f"n{n}.b{blk}.{meth}.opposite"] = opp
        dep[f"effective_tests.{a:g}"] = {"L3-L5_all_cells": effective_tests(series), "L4_cells": effective_tests(l4)}
    out["dependence"] = dep
    return out


# --- L6 anchors (descriptive) ---------------------------------------------------------------------------

def analyse_anchor(anchor: dict[str, Any]) -> dict[str, Any]:
    recs = anchor["records"]
    m = [r["m"][0] for r in recs]          # E0 net mean: the statistic of p1
    se = [r["se"][0] for r in recs]
    out: dict[str, Any] = {"scenario": anchor.get("scenario"), "anchor_check": anchor.get("anchor"),
                           "m_e0": describe(m), "corr_m_se": corr(m, se), "blocks": {}}
    for blk in BLOCKS:
        if blk not in recs[0]["p"]:
            continue
        b: dict[str, Any] = {}
        for i, meth in enumerate(METHODS):
            ps = [r["p"][blk]["p1"][i] for r in recs]
            for a in ALPHAS:
                b[f"{meth}.{a:g}"] = tail_summary(*tails(ps, a))
        b["by_se_tercile_centred"] = {f"{a:g}": conditional_tails(_terciles(se), [r["p"][blk]["p1"][0] for r in recs], a)
                                      for a in ALPHAS}
        out["blocks"][blk] = b
    return out


# --- agreement with the stored criteria report ----------------------------------------------------------

def match_report(lad: dict[str, dict[str, list[dict[str, Any]]]], report: dict[str, Any]) -> dict[str, Any]:
    """Recompute, from the records, every L3-L5 number the report states and compare."""
    checked, mismatches, max_diff = 0, [], 0.0

    def cmp(label: str, mine: float, theirs: float) -> None:
        nonlocal checked, max_diff
        checked += 1
        d = abs(mine - theirs)
        max_diff = max(max_diff, d)
        if d > TOL:
            mismatches.append({"what": label, "mine": mine, "report": theirs})

    for n, rows in lad.items():
        cells = report["cells"][n]
        for rung in RUNGS:
            for blk in BLOCKS:
                for meth in METHODS:
                    for a in ALPHAS:
                        key = f"{rung}.h1.b{blk}.{meth}.{a:g}"
                        mine = tail_summary(*tails(p_list(rows[rung], blk, meth), a))
                        for part in ("reject", "opposite", "asymmetry"):
                            for f in ("estimate", "se"):
                                cmp(f"cells.{n}.{key}.{part}.{f}", mine[part][f], cells[key][part][f])
    steps = {t["key"]: t for t in report["steps"]["tests"]}
    methods = {t["key"]: t for t in report["method_effects"]["tests"]}
    for n, rows in lad.items():
        for prev, cur in (("L3", "L4"), ("L4", "L5")):
            for a in ALPHAS:
                key = f"{cur}.h1-{prev}.h1.n{n}.b20.centred.{a:g}"
                d = paired(tails(p_list(rows[prev], "20", "centred"), a)[0], tails(p_list(rows[cur], "20", "centred"), a)[0])
                cmp(f"steps.{key}.estimate", d["estimate"], steps[key]["difference"]["estimate"])
                cmp(f"steps.{key}.se", d["se"], steps[key]["difference"]["se"])
        for rung in RUNGS:
            for blk in BLOCKS:
                for a in ALPHAS:
                    key = f"{rung}.h1.n{n}.b{blk}.{a:g}"
                    d = paired(tails(p_list(rows[rung], blk, "centred"), a)[0],
                               tails(p_list(rows[rung], blk, "studentized"), a)[0])
                    cmp(f"method_effects.{key}.estimate", d["estimate"], methods[key]["difference"]["estimate"])
                    cmp(f"method_effects.{key}.se", d["se"], methods[key]["difference"]["se"])
            for meth in METHODS:
                for a in ALPHAS:
                    key = f"{rung}.h1.n{n}.{meth}.{a:g}"
                    base = tails(p_list(rows[rung], "20", meth), a)[0]
                    for other in ("5", "60"):
                        d = paired(base, tails(p_list(rows[rung], other, meth), a)[0])
                        be = report["block_effects"][key][f"b{other}-b20"]
                        cmp(f"block_effects.{key}.b{other}-b20.estimate", d["estimate"], be["estimate"])
                        cmp(f"block_effects.{key}.b{other}-b20.se", d["se"], be["se"])
    return {"checked": checked, "mismatches": mismatches[:20], "mismatch_count": len(mismatches), "max_abs_diff": max_diff}


def count_z(obj: Any) -> int:
    """How many descriptive z values the output holds (the size of the implicit comparison family)."""
    if isinstance(obj, dict):
        return int("z" in obj) + sum(count_z(v) for v in obj.values())
    if isinstance(obj, list):
        return sum(count_z(v) for v in obj)
    return 0


# --- command --------------------------------------------------------------------------------------------

def analyse(root: FsPath, report_path: FsPath | None = None) -> dict[str, Any]:
    basic_p, ext_p = root / "basic" / "da_basic.json", root / "extended" / "da_extended.json"
    anchor_ps = sorted(root.glob("anchor_*/da_anchor_*.json"))
    if report_path is None:
        reports = sorted(root.glob("da_report_extended_*.json"))
        if len(reports) != 1:
            raise FileNotFoundError(f"expected one extended report in {root}, found {len(reports)}")
        report_path = reports[0]
    inputs = [basic_p, basic_p.with_name("manifest.json"), ext_p, ext_p.with_name("manifest.json"), report_path,
              *anchor_ps]
    basic, ext = load_json(basic_p), load_json(ext_p)
    pairing = check_pairing(basic, ext, load_json(basic_p.with_name("manifest.json")),
                            load_json(ext_p.with_name("manifest.json")))
    if not pairing["ok"]:
        raise PairingError(json.dumps(pairing))
    lad = ladder(basic, ext)
    res: dict[str, Any] = {
        "evidence": EVIDENCE,
        "inputs": {p.relative_to(root).as_posix(): sha256(p) for p in inputs},
        "pairing": pairing,
        "report_match": match_report(lad, load_json(report_path)),
        "ladder": analyse_ladder(lad),
        "mechanism": analyse_mechanism(lad),
        "bootstrap": analyse_bootstrap(lad),
        "anchors": [analyse_anchor(load_json(p)) for p in anchor_ps],
    }
    k = count_z(res)
    res["multiplicity"] = {"descriptive_z_values": k, "bonferroni_z_two_sided_0.05": _ND.inv_cdf(1 - 0.025 / k),
                           "note": "exploratory; no z here is a confirmatory test or changes a verdict"}
    return res


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m moneylab.research.v06.l4check", description=EVIDENCE)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("analyse")
    a.add_argument("--root", type=FsPath, required=True, help="D-a main directory (basic/, extended/, anchor_*/)")
    a.add_argument("--report", type=FsPath, default=None, help="extended criteria report (default: the one in root)")
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    print(json.dumps(analyse(args.root, args.report), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
