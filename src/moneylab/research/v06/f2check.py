"""F2: operating characteristics of the H-a0 criterion on fresh L0 replications. SYNTHETIC / NOT_EVIDENCE.

A new Monte Carlo experiment, separate from Stage 1, D-c, D-a, F1 and B2: new seed labels ("F2", stage),
new output directories, nothing existing is changed and H-a0 stays FAIL whatever F2 finds.

Stages (each its own seed space and directory): pilot (performance only), dev (method development:
calibrates the candidate criteria and fixes a selection file), val (final validation, needs the dev
selection file). Every replication rebuilds the D-a L0 rung (iid normal, always long) with the D-a engine
(diagnostics._da_series, resample_with_se, the stored p-value functions; imported, never modified) and adds:
  K1  an oracle test with the true SD and an independent re-implementation of the L0 path generator
  K2  the iid bootstrap (mean block 1) whose variance ratio (n-1)/n is known in closed form
  K3  an independent naive stationary bootstrap (first replications) that must reproduce the engine
  E4  deliberately wrong p-values computed from the same resamples (no extra random numbers)
  theory  the exact stationary-bootstrap variance and the predicted tail probability per replication
Analysis: cell Type I errors, the family-wise error of each criterion and the H-a0 outside count (three
separate quantities), equivalence to theory with replication-paired SEs, and the power of each criterion
against the planted errors, from a Gaussian approximation of a 2000-replication study.

Commands (python -m moneylab.research.v06.f2check ...):
  prespec                                        print the pre-specification and its SHA-256
  run --stage pilot|dev|val --reps N --out DIR --da-root --stage1 --dc-root [--workers] [--selection FILE]
      [--progress FILE]   progress log (JSON lines) outside DIR; it never enters the results
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import operator
import os
import platform
import random
import subprocess
import sys
import time
from collections import deque
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path as FsPath
from statistics import NormalDist
from typing import Any

from moneylab.research.stats import derived_seed
from moneylab.research.v06.b2check import (
    circular_autocov,
    holm,
    k_tol,
    sb_parts,
    serial_dependence,
    t5_seed,
)
from moneylab.research.v06.diagnostics import (
    DA_SEED,
    DB_SEED,
    DC_SEED,
    NORMAL,
    WARMUP,
    DaConfig,
    _da_series,
    _map,
    batch_length,
    batch_se,
    da_replication,
    da_seed_roles,
    resample_with_se,
    stage1_seed_sets,
    upper_p_centred,
    upper_p_student,
    lower_p_student,
)
from moneylab.research.v06.procedures import STRATEGIES, futility_delta, futility_pvalue, mean, sd
from moneylab.storage.atomic import atomic_write_json, atomic_write_text, sha256_file

EVIDENCE = ("SYNTHETIC / NOT_EVIDENCE (F2 operating characteristics of the H-a0 criterion on fresh L0 "
            "replications; H-a0 stays FAIL; Stage 1, D-c, D-a, F1 and B2 unchanged)")
SCHEMA = "moneylab.research_v06_f2/1"
STAGES = ("pilot", "dev", "val")
PLANNED_REPS = {"pilot": 50, "dev": 5000, "val": 20000}   # valid replications per stage (approved)
ALPHAS = (0.05, 0.0125)
KINDS = ("h1", "fut")
TAILS = ("reject", "opposite")
H_BAR = NORMAL.annual_vol ** 2 / 365.0                     # daily variance of the L0 E0 return
SHARES = (1 / 24, 1 / 24, 22 / 24)
_ND = NormalDist()


@dataclass(frozen=True)
class F2Config:
    windows: tuple[int, ...] = (730, 2227)
    blocks: tuple[float, ...] = (5.0, 20.0, 60.0)
    bootstrap: int = 1999
    k2_bootstrap: int = 499
    theta_min: float = 0.3
    study_reps: int = 2000                                 # replications of one D-a style study
    mvn_draws: int = 20000
    margin: float = 0.005
    k3_reps: int = 5
    engine_reps: int = 5


F2_CONFIG = F2Config()

BUGS = {
    "B1": "Monte Carlo p without the +1: count / B (centred, h1 and fut)",
    "B2": "centring omitted: h1 p = (1 + #{m* >= m}) / (B + 1)",
    "B3": "studentized resample SEs scaled by 0.9 (studentized cells only; the 48 H-a0 cells are centred)",
    "B4": "futility boundary sign: futility_pvalue(m, m*, -delta)",
    "B5": "futility tail reversed: (1 + #{m* - m + delta >= m}) / (B + 1)",
    "B6": "bootstrap spread scaled by 0.9: m + 0.9 (m* - m) (centred, h1 and fut)",
}
CENTRED_BUGS = ("B1", "B2", "B4", "B5", "B6")
CRITERIA = {
    "C0": "H-a0 as registered: any of the 48 cells outside alpha +- 2 SE (SE = sqrt(alpha(1-alpha)/S))",
    "C1": "Bonferroni band: any |rate - alpha| / SE > z(1 - 0.025/48)",
    "C2": "count rule: number of cells outside +-2 SE >= k*, k* calibrated on dev scenario A",
    "C3": "theory-referenced: max |mean(I - pi)| / SE_d > c_d, c_d calibrated on dev under mean 0",
    "C4": "nominal-referenced max-z: max |rate - alpha| / SE > c_A, c_A calibrated on dev scenario A",
}

# Fixed before any F2 run; its SHA-256 goes into every manifest. Do not edit after a run.
PRESPEC: dict[str, Any] = {
    "version": 1,
    "status": ("F2 tests hypotheses suggested by D-a L0, l0check and the read-only recount; those analyses "
               "used other replications and are not re-used as evidence here"),
    "observations_from_existing_data": [
        "exact bootstrap variance predicts the block-60 / N=730 excess (variance bias)",
        "h1 and fut means correlate 1.0; blocks and methods overlap strongly (dependence among the 48 checks)",
        "the N=2227 opposite-tail excess looked like path noise",
        "with independence the H-a0 rule would raise a false alarm with probability 1 - 0.9545^48 = 0.89",
    ],
    "metrics_kept_apart": {
        "cell_type_I_error": "per cell: share of replications whose p falls in that tail (one test)",
        "family_FWER": "per criterion: probability that a 2000-replication study flags at least one cell",
        "H_a0_outside_count": "per study: number of the 48 cells outside alpha +- 2 SE (C0 flags when >= 1)",
    },
    "cells": "48 = 2 windows x {h1, fut} x 3 blocks x 2 alphas x 2 tails, centred p, as in H-a0",
    "tail_levels": "reject p <= alpha, opposite p >= 1 - alpha; with B = 1999 the opposite tail holds "
                   "alpha + 1/2000 by construction (discrete p); predictions use the exact discrete level",
    "hypotheses": {
        "F2-H1": "C0 family FWER under exactly nominal cell rates with the observed dependence exceeds 0.05 "
                 "(one-sided; supported if the one-sided 95 % lower bound > 0.05)",
        "F2-H2": "centred SB cell Type I error differs from alpha (48 two-sided tests, Holm FWER 0.05)",
        "F2-H3": "cell rate equals the theory prediction within +-margin (48 TOST on the replication-paired "
                 "difference I - pi, Holm FWER 0.05)",
        "F2-H4": "known answers: K1 oracle cells equal alpha within +-margin (16 TOST, Holm); generator "
                 "re-implementation bit-identical; K2 cells equal the closed-form prediction (16 TOST, Holm); "
                 "K3 naive bootstrap reproduces the engine (deterministic)",
        "F2-H5": "the dev-selected criterion meets the FAR targets under a correct implementation and detects "
                 "practical errors (val only)",
    },
    "theory_prediction": "pi = 1 - Phi(z(1 - alpha_eff) sd* / sigma_n); sigma_n^2 = h_bar / n; for iid normal "
                         "data m is independent of sd*; fut uses delta ~ mu (delta noise SD ~ 0.011 sigma_n)",
    "paired_se": "SE of mean(I - pi) = SD over replications of (I_r - pi_r) / sqrt(R): covariance between the "
                 "indicator and the prediction from the same path is kept",
    "far_targets": {"operating": "point <= 0.05 and one-sided 95 % upper bound <= 0.07",
                    "strict": "one-sided 95 % upper bound <= 0.05",
                    "note": "meeting the operating target does not show FAR <= 0.05"},
    "power_target": "one-sided 95 % lower bound >= 0.8 for every practical error (any centred cell moved by >= 0.01)",
    "study_model": "Gaussian approximation of the 48-cell rate vector of a 2000-replication study: mean and "
                   "covariance from the stage pool, 20000 draws per scenario (own seed per scenario)",
    "selection_rule": "dev only: among C1-C4 keep those meeting the operating FAR target under the correct "
                      "implementation (scenario B); choose the largest minimum power over practical errors; "
                      "ties -> lowest index; none -> report, val evaluates C0-C4 without a selection claim",
    "replications": "valid replications pilot 50, dev 5000, val 20000 (approved); excluded seed candidates do not count",
    "sample_size_rule": "val keeps 20000 replications; per alpha the val equivalence margin is "
                        "max(0.005, (z_holm + z_0.9) sd_d / sqrt(20000)) with sd_d the largest dev SD of I - pi "
                        "for that alpha (z_holm = z(1 - 0.05/48), power 0.8 at zero difference); fixed in the dev "
                        "selection file before val; pilot and dev use 0.005; the replications 0.005 would need are reported",
    "seed_rule": ("stats.derived_seed and the engine derivations unchanged. Per stage in the order pilot, dev, val, "
                  "candidate j = 0, 1, ... has rep seed derived_seed(20261013, 'F2', stage, 'rep', j); it is accepted "
                  "only if none of the 13 seeds it passes to random.Random (noise/garch, noise/normal, shift/N, "
                  "boot/N/block, F2-K2/N) is an enumerable seed of Stage 1, D-c (all dc_* manifests), D-a (all da_* "
                  "manifests), B2 (T5) or the root seeds, a seed of an earlier F2 stage or candidate, or repeated "
                  "inside the candidate; rejected candidates are listed with what they hit; Gaussian-model seeds "
                  "take the first attempt k that is unused"),
    "prng_independence": ("every consumer is random.Random (MT19937) seeded with a 32-bit integer; distinct integers "
                          "give distinct generator states, which is all the seed rule guarantees; statistical "
                          "independence of the streams is not proven by it and is checked only empirically "
                          "(serial dependence over replications); seeds of v0.4/v0.5 studies are not enumerated"),
    "bootstrap_checks": ("B = 1999, Monte Carlo p = (1 + count) / 2000; reject p <= alpha, opposite p >= 1 - alpha "
                         "(same float comparisons as D-a); exact discrete tail levels reported; the engine p-values "
                         "are compared bit for bit with diagnostics.da_replication on every pilot replication and "
                         "the first 5 dev / val replications; the H-a0 rule itself is not changed"),
    "stop_rules": ["seed plan not converging", "K3 or generator mismatch", "engine check mismatch",
                   "watchdog stop", "val without a dev selection file"],
    "bugs": BUGS,
    "criteria": CRITERIA,
    "config": {k: getattr(F2_CONFIG, k) for k in F2_CONFIG.__dataclass_fields__},
}


def prespec_sha256() -> str:
    return hashlib.sha256(json.dumps(PRESPEC, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


# --- seeds ----------------------------------------------------------------------------------------------
# The seed function (stats.derived_seed, mod 2^32) and the engine's own derivations are not changed. F2 walks
# candidate indices 0, 1, 2, ... per stage in the fixed order pilot -> dev -> val and accepts a candidate
# only if none of the seeds it would pass to random.Random was used before (existing studies, earlier F2
# stages, earlier F2 candidates, or twice inside the candidate). Rejected candidates are recorded and not
# counted; the plan depends on seed values only, never on results or on the number of workers.

def rep_seed(stage: str, i: int) -> int:
    return derived_seed(DA_SEED, "F2", stage, "rep", str(i))


def k2_seed(rs: int, n: int) -> int:
    return derived_seed(rs, "F2-K2", str(n))


def mvn_seed(stage: str, scenario: str, attempt: int) -> int:
    return derived_seed(DA_SEED, "F2", stage, "mvn", scenario, str(attempt))


def consumed_seeds(rs: int, cfg: F2Config) -> list[int]:
    """Every seed an F2 replication passes to random.Random (via _da_series and the bootstraps)."""
    out = [derived_seed(rs, "noise", "garch"), derived_seed(rs, "noise", "normal")]
    out += [derived_seed(rs, "shift", str(n)) for n in cfg.windows]
    out += [derived_seed(rs, "boot", str(n), f"{b:g}") for n in cfg.windows for b in cfg.blocks]
    out += [k2_seed(rs, n) for n in cfg.windows]
    return out


def _dc_manifest_seeds(man_p: FsPath, diag_root: FsPath) -> set[int]:
    man = json.loads(man_p.read_text(encoding="utf-8"))
    seed, paths = man.get("seed"), man.get("paths")
    if seed is None or paths is None:
        return set()
    names = man.get("scenarios") if man_p.parent.parent == diag_root else [man_p.parent.name]
    out: set[int] = set()
    for name in names if isinstance(names, list) else []:
        for j in range(int(paths)):
            s = derived_seed(int(seed), name, "truth-path", str(j))
            b1 = derived_seed(s, "b1")
            out |= {s} | {b1 + i for i in range(len(STRATEGIES))}
    return out


def _da_manifest_seeds(man_p: FsPath) -> set[int]:
    st = json.loads(man_p.read_text(encoding="utf-8")).get("settings", {})
    if not {"seed", "reps", "windows", "blocks"} <= set(st):
        return set()
    return {s for s, _ in da_seed_roles(int(st["seed"]), int(st["reps"]), st["windows"], st["blocks"])}


def external_seed_sets(stage1: FsPath, diag_root: FsPath) -> dict[str, set[int]]:
    """Every seed of the earlier v0.6 studies that can be enumerated from their manifests."""
    dc: set[int] = set()
    for p in sorted(diag_root.glob("dc_*/manifest.json")) + sorted(diag_root.glob("dc_*/*/manifest.json")):
        dc |= _dc_manifest_seeds(p, diag_root)
    da: set[int] = set()
    for p in sorted(diag_root.glob("da_*/**/manifest.json")):
        da |= _da_manifest_seeds(p)
    return {"Stage 1": stage1_seed_sets(stage1)["all"], "D-c": dc, "D-a": da, "B2": {t5_seed(DA_SEED)},
            "roots": {DA_SEED, DB_SEED, DC_SEED}}


def seed_plan(cfg: F2Config, ext: dict[str, set[int]], planned: dict[str, int]) -> dict[str, Any]:
    owner: dict[int, str] = {}
    for name, s in ext.items():
        for x in s:
            owner.setdefault(x, name)
    plan: dict[str, Any] = {}
    for st in STAGES:
        acc: list[list[int]] = []
        exc: list[dict[str, Any]] = []
        j = 0
        while len(acc) < planned[st]:
            if j > 10 * planned[st] + 100:
                raise RuntimeError(f"seed plan for {st} did not converge")
            rs = rep_seed(st, j)
            seeds = consumed_seeds(rs, cfg)
            hits = sorted({owner[s] for s in seeds if s in owner})
            if hits or len(set(seeds)) < len(seeds):
                exc.append({"index": j, "rep_seed": rs, "collides_with": hits,
                            "internal_duplicate": len(set(seeds)) < len(seeds)})
            else:
                acc.append([j, rs])
                for s in seeds:
                    owner[s] = f"F2 {st}"
            j += 1
        mvn: dict[str, Any] = {}
        for sc in mvn_scenario_names():
            k = 0
            while mvn_seed(st, sc, k) in owner:
                k += 1
            mvn[sc] = {"seed": mvn_seed(st, sc, k), "attempt": k}
            owner[mvn[sc]["seed"]] = f"F2 {st} mvn"
        plan[st] = {"accepted": acc, "excluded": exc, "candidates": j, "mvn": mvn}
    digest = hashlib.sha256(json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"stages": plan, "sha256": digest, "external": {k: len(v) for k, v in ext.items()}}


def plan_summary(plan: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {"sha256": plan["sha256"], "external_seed_counts": plan["external"]}
    for st, p in plan["stages"].items():
        by: dict[str, int] = {}
        for e in p["excluded"]:
            for h in e["collides_with"] or ["internal duplicate"]:
                by[h] = by.get(h, 0) + 1
        out[st] = {"accepted": len(p["accepted"]), "candidates": p["candidates"], "excluded": len(p["excluded"]),
                   "excluded_by_source": by, "excluded_list": p["excluded"],
                   "mvn_attempts": {k: v["attempt"] for k, v in p["mvn"].items() if v["attempt"]}}
    return out


# --- independent references (K1 generator, K3 resampler) ------------------------------------------------

def ref_l0_market(rs: int, n: int) -> list[float]:
    """L0 E0 market returns rebuilt without the research engine: iid normal parts with variance shares
    1/24, 1/24, 22/24 drawn day by day in the same order, day e's return = b[e] + c[e] + a[e + 1]."""
    rng = random.Random(derived_seed(rs, "noise", "normal"))
    days = WARMUP + n + 1
    a, b, c = [], [], []
    for _ in range(days):
        parts = [math.sqrt(H_BAR * s) * rng.gauss(0.0, 1.0) for s in SHARES]
        a.append(parts[0] + 0.0)
        b.append(parts[1] + 0.0)
        c.append(parts[2] + 0.0 + 0.0)
    return [b[e] + c[e] + a[e + 1] for e in range(WARMUP - 1, WARMUP - 1 + n)]


def naive_blocks(n: int, mean_block: float, rng: random.Random) -> list[tuple[int, int]]:
    out, total = [], 0
    while total < n:
        start = rng.randrange(n)
        length = 1
        while rng.random() >= 1.0 / max(mean_block, 1.0):
            length += 1
        length = min(length, n - total)
        out.append((start, length))
        total += length
    return out


def naive_means(series: Sequence[Sequence[float]], mean_block: float, resamples: int, seed: int) -> list[list[float]]:
    """Resample means by explicit index lists (no prefix sums)."""
    n = len(series[0])
    rng = random.Random(seed)
    out: list[list[float]] = [[] for _ in series]
    for _ in range(resamples):
        idx: list[int] = []
        for start, length in naive_blocks(n, mean_block, rng):
            idx += [(start + j) % n for j in range(length)]
        for k, x in enumerate(series):
            out[k].append(math.fsum(x[i] for i in idx) / n)
    return out


# --- p-values (stored ones come from the engine; the planted errors are written out here) --------------

def _p(count: int, b: int) -> float:
    return (1 + count) / (b + 1)


def bug_pvalues(m_h: float, m_f: float, delta: float, se_h: float, se_f: float, means: Sequence[Sequence[float]],
                ses: Sequence[Sequence[float]]) -> dict[str, list[float]]:
    bh, bf = means
    nb = len(bh)
    ch = sum(1 for x in bh if x - m_h >= m_h)
    cf = sum(1 for x in bf if x - m_f + delta <= m_f)
    return {
        "B1": [ch / nb, cf / nb],
        "B2": [_p(sum(1 for x in bh if x >= m_h), nb), None],
        "B3": [upper_p_student(m_h, se_h, bh, [0.9 * s for s in ses[0]], 0.0),
               lower_p_student(m_f, se_f, bf, [0.9 * s for s in ses[1]], delta)],
        "B4": [None, futility_pvalue(m_f, bf, -delta)],
        "B5": [None, _p(sum(1 for x in bf if x - m_f + delta >= m_f), nb)],
        "B6": [_p(sum(1 for x in bh if 0.9 * (x - m_h) >= m_h), nb),
               _p(sum(1 for x in bf if 0.9 * (x - m_f) + delta <= m_f), nb)],
    }


def alpha_eff(alpha: float, tail: str, b: int) -> float:
    """Exact level of the discrete Monte Carlo p in one tail when every count is equally likely."""
    hits = sum(1 for c in range(b + 1) if ((1 + c) / (b + 1) <= alpha if tail == "reject"
                                           else (1 + c) / (b + 1) >= 1 - alpha))
    return hits / (b + 1)


def z_upper(level: float) -> float:
    """Phi^-1(1 - level); +inf for a tail that holds no p-value."""
    return math.inf if level <= 0 else _ND.inv_cdf(1 - level)


def tail_prob(z: float, s: float, sigma: float) -> float:
    """Predicted tail probability 1 - Phi(z s / sigma) of a normal-approximation test with spread s."""
    return 0.0 if math.isinf(z) else 1 - _ND.cdf(z * s / sigma)


# --- one replication ------------------------------------------------------------------------------------

def _rep_task(args: tuple) -> dict[str, Any]:
    stage, i, rs, cfg, k3, engine = args
    dcfg = DaConfig(rungs=("L0",), windows=cfg.windows, blocks=cfg.blocks, bootstrap=cfg.bootstrap,
                    theta_min=cfg.theta_min)
    cells = _da_series(dcfg, rs)
    rec: dict[str, Any] = {"candidate": i, "rep_seed": rs, "windows": {}}
    for n in cfg.windows:
        h, f = cells[n]["L0.h1"], cells[n]["L0.fut"]
        x, fx, mu = h["x"], f["x"], f["mu"]
        batch = batch_length(n)
        m_h, m_f = mean(x), mean(fx)
        se_h, se_f = batch_se(x, batch), batch_se(fx, batch)
        delta = futility_delta(cfg.theta_min, fx)
        sig_n = math.sqrt(H_BAR / n)
        c = circular_autocov(x, max(k_tol(b) for b in cfg.blocks))
        w: dict[str, Any] = {"m": [m_h, m_f], "se": [se_h, se_f], "mu": mu, "delta": delta, "sigma_n": sig_n,
                             "oracle_z": [m_h / sig_n, (m_f - mu) / sig_n],
                             "generator_identical": ref_l0_market(rs, n) == list(x), "blocks": {}}
        for blk in cfg.blocks:
            seed = derived_seed(rs, "boot", str(n), f"{blk:g}")
            means, ses = resample_with_se([x, fx], mean_block=blk, resamples=cfg.bootstrap, seed=seed, batch=batch)
            c0, ac, _ = sb_parts(c, n, blk)
            bw: dict[str, Any] = {
                "h1": [upper_p_centred(m_h, means[0], 0.0), upper_p_student(m_h, se_h, means[0], ses[0], 0.0), sd(means[0])],
                "fut": [futility_pvalue(m_f, means[1], delta), lower_p_student(m_f, se_f, means[1], ses[1], delta), sd(means[1])],
                "exact_sd": math.sqrt(max(c0 + ac, 0.0) / n),
                "bugs": bug_pvalues(m_h, m_f, delta, se_h, se_f, means, ses)}
            if k3:
                nm = naive_means([x, fx], blk, cfg.bootstrap, seed)
                ph = upper_p_centred(m_h, nm[0], 0.0)
                pf = futility_pvalue(m_f, nm[1], delta)
                rel = max(max(abs(a - b) for a, b in zip(nm[k], means[k])) / max(sd(means[k]), 1e-300) for k in (0, 1))
                bw["k3"] = {"p_equal": [ph == bw["h1"][0], pf == bw["fut"][0]], "max_diff_means_over_sd": rel}
            w["blocks"][f"{blk:g}"] = bw
        m2, _ = resample_with_se([x, fx], mean_block=1.0, resamples=cfg.k2_bootstrap, seed=k2_seed(rs, n), batch=batch)
        w["k2"] = {"h1": [upper_p_centred(m_h, m2[0], 0.0), sd(m2[0])], "fut": [futility_pvalue(m_f, m2[1], delta), sd(m2[1])]}
        rec["windows"][str(n)] = w
    if engine:
        da = da_replication(dcfg, rs)
        bad = []
        for n in cfg.windows:
            w, row = rec["windows"][str(n)], da[str(n)]
            for j, kind in enumerate(("L0.h1", "L0.fut")):
                if row[kind]["m"] != w["m"][j] or row[kind]["se"] != w["se"][j]:
                    bad.append(f"{n} {kind} m/se")
                for blk in cfg.blocks:
                    if row[kind]["p"][f"{blk:g}"] != w["blocks"][f"{blk:g}"][KINDS[j]]:
                        bad.append(f"{n} {kind} p b{blk:g}")
            if row["L0.fut"]["delta"] != w["delta"]:
                bad.append(f"{n} delta")
        rec["engine_check"] = {"compared": True, "mismatches": bad}
    return rec


# --- per-cell vectors -----------------------------------------------------------------------------------

def cell_keys(cfg: F2Config) -> list[tuple[str, str, str, float, str]]:
    return [(str(n), kind, f"{blk:g}", a, tail) for n in cfg.windows for kind in KINDS for blk in cfg.blocks
            for a in ALPHAS for tail in TAILS]


def key_name(k: tuple) -> str:
    return f"n{k[0]}.{k[1]}.b{k[2]}.{k[3]:g}.{k[4]}"


def _hit(p: float | None, a: float, tail: str) -> int:
    if p is None:
        return 0
    return int(p <= a) if tail == "reject" else int(p >= 1 - a)


def vectors(recs: Sequence[dict[str, Any]], cfg: F2Config) -> dict[str, Any]:
    """Indicators I, predictions pi, I - pi per cell; the same for each planted error; oracle and K2."""
    keys = cell_keys(cfg)
    zq = {(a, t): z_upper(alpha_eff(a, t, cfg.bootstrap)) for a in ALPHAS for t in TAILS}
    zq2 = {(a, t): z_upper(alpha_eff(a, t, cfg.k2_bootstrap)) for a in ALPHAS for t in TAILS}
    out: dict[str, Any] = {"I": {}, "pi": {}, "bug_I": {b: {} for b in BUGS}, "oracle": {}, "oracle_alpha": {},
                           "k2_I": {}, "k2_pi": {}}
    for k in keys:
        n, kind, blk, a, tail = k
        j = KINDS.index(kind)
        I, pi = [], []
        bugs: dict[str, list[int]] = {b: [] for b in BUGS}
        for r in recs:
            w = r["windows"][n]
            bw = w["blocks"][blk]
            I.append(_hit(bw[kind][0], a, tail))
            pi.append(tail_prob(zq[(a, tail)], bw[kind][2], w["sigma_n"]))
            for b in BUGS:
                bp = bw["bugs"][b][j]
                bugs[b].append(_hit(bp, a, tail) if bp is not None and b != "B3" else _hit(bw[kind][0], a, tail))
        name = key_name(k)
        out["I"][name], out["pi"][name] = I, pi
        for b in BUGS:
            out["bug_I"][b][name] = bugs[b]
    for n in cfg.windows:
        for j, kind in enumerate(KINDS):
            for a in ALPHAS:
                for tail in TAILS:
                    name = f"n{n}.{kind}.{a:g}.{tail}"
                    z = [r["windows"][str(n)]["oracle_z"][j] for r in recs]
                    za = _ND.inv_cdf(1 - a)
                    out["oracle_alpha"][name] = a
                    if kind == "h1":
                        out["oracle"][name] = [int(v > za) if tail == "reject" else int(v < -za) for v in z]
                    else:
                        out["oracle"][name] = [int(v < -za) if tail == "reject" else int(v > za) for v in z]
                    k2 = [r["windows"][str(n)]["k2"][kind] for r in recs]
                    out["k2_I"][name] = [_hit(p, a, tail) for p, _ in k2]
                    out["k2_pi"][name] = [tail_prob(zq2[(a, tail)], s, r["windows"][str(n)]["sigma_n"])
                                          for (_, s), r in zip(k2, recs)]
    return out


# --- small statistics -----------------------------------------------------------------------------------

def _mean(v: Sequence[float]) -> float:
    return sum(v) / len(v)


def _sd(v: Sequence[float]) -> float:
    m = _mean(v)
    return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1)) if len(v) > 1 else 0.0


def wilson(k: float, n: int, z: float = 1.959963984540054) -> list[float]:
    if n == 0:
        return [0.0, 1.0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, c - h), min(1.0, c + h)]


def rate_summary(I: Sequence[int]) -> dict[str, Any]:
    r = len(I)
    p = sum(I) / r
    return {"rate": p, "mc_se": math.sqrt(p * (1 - p) / r), "wilson95": wilson(sum(I), r), "n": r}


def tost(d: Sequence[float], margin: float) -> dict[str, Any]:
    """Equivalence of mean(d) to 0 within +-margin; SE from the per-replication values of d."""
    r = len(d)
    m, se = _mean(d), _sd(d) / math.sqrt(r)
    if se == 0:
        p = 0.0 if abs(m) < margin else 1.0
    else:
        p = max(1 - _ND.cdf((m + margin) / se), _ND.cdf((m - margin) / se))
    return {"estimate": m, "se": se, "ci90": [m - 1.6448536269514722 * se, m + 1.6448536269514722 * se], "p_tost": p}


def two_sided_vs(I: Sequence[int], a: float) -> dict[str, Any]:
    r = len(I)
    p = sum(I) / r
    se0 = math.sqrt(a * (1 - a) / r)
    z = (p - a) / se0
    return {"estimate": p - a, "se_null": se0, "z": z, "p_two_sided": 2 * (1 - _ND.cdf(abs(z)))}


# --- Gaussian study model -------------------------------------------------------------------------------

def covariance(cols: Sequence[Sequence[float]]) -> list[list[float]]:
    r = len(cols[0])
    ms = [_mean(c) for c in cols]
    dev = [[x - m for x in c] for c, m in zip(cols, ms)]
    k = len(cols)
    return [[sum(map(operator.mul, dev[i], dev[j])) / (r - 1) for j in range(k)] for i in range(k)]


def cholesky_psd(a: Sequence[Sequence[float]], eps: float = 1e-14) -> list[list[float]]:
    """Lower-triangular L with L L^T = A for a positive semi-definite A (zero columns where a pivot vanishes)."""
    n = len(a)
    low = [[0.0] * n for _ in range(n)]
    scale = max(max(abs(a[i][i]) for i in range(n)), 1e-300)
    for j in range(n):
        s = a[j][j] - sum(low[j][k] ** 2 for k in range(j))
        if s <= eps * scale:
            continue
        low[j][j] = math.sqrt(s)
        for i in range(j + 1, n):
            low[i][j] = (a[i][j] - sum(low[i][k] * low[j][k] for k in range(j))) / low[j][j]
    return low


def mvn_task(args: tuple) -> dict[str, Any]:
    """Simulate `draws` studies: rate (or d) vector ~ N(mean, cov / S); evaluate every criterion."""
    name, kind, mean_v, cov, study, draws, seed, alphas, se_d, cal = args
    low = cholesky_psd([[c / study for c in row] for row in cov])
    k = len(mean_v)
    rng = random.Random(seed)
    se_nom = [math.sqrt(a * (1 - a) / study) for a in alphas]
    zb = _ND.inv_cdf(1 - 0.025 / k)
    if kind == "rate":
        flags = {"C0": 0, "C1": 0} | ({"C2": 0, "C4": 0} if cal else {})
    else:
        flags = {"C3": 0} if cal else {}
    counts: list[int] = []
    maxz: list[float] = []
    for _ in range(draws):
        z = [rng.gauss(0.0, 1.0) for _ in range(k)]
        v = [mean_v[i] + sum(low[i][j] * z[j] for j in range(i + 1)) for i in range(k)]
        if kind == "rate":
            zs = [abs(v[i] - alphas[i]) / se_nom[i] for i in range(k)]
            out2 = sum(1 for x in zs if x > 2)
            counts.append(out2)
            mz = max(zs)
            maxz.append(mz)
            flags["C0"] += out2 >= 1
            flags["C1"] += mz > zb
            if cal:
                flags["C2"] += out2 >= cal["k_star"]
                flags["C4"] += mz > cal["c_A"]
        else:
            zs = [abs(v[i]) / (se_d[i] / math.sqrt(study)) if se_d[i] > 0 else 0.0 for i in range(k)]
            mz = max(zs)
            maxz.append(mz)
            if cal:
                flags["C3"] += mz > cal["c_d"]
    res: dict[str, Any] = {"scenario": name, "kind": kind, "draws": draws, "flags": flags}
    srt = sorted(maxz)
    res["maxz_q95"] = srt[min(draws - 1, math.ceil(0.95 * draws) - 1)]
    if kind == "rate":
        res["outside_count"] = {"mean": _mean(counts), "p_zero": sum(1 for c in counts if c == 0) / draws,
                                "quantiles": {q: sorted(counts)[min(draws - 1, int(q * draws))] for q in (0.5, 0.9, 0.99)},
                                "tail": {str(t): sum(1 for c in counts if c >= t) / draws for t in range(1, 49)}}
    return res


def mvn_scenario_names() -> list[str]:
    return ["A.rate", "A.d", "B.rate", "B.d"] + [f"{b}.{k}" for b in BUGS for k in ("rate", "d")]


def far_summary(flags: int, draws: int) -> dict[str, Any]:
    p = flags / draws
    up = wilson(flags, draws, 1.6448536269514722)[1]
    lo = wilson(flags, draws, 1.6448536269514722)[0]
    return {"estimate": p, "mc_se": math.sqrt(p * (1 - p) / draws), "one_sided95_upper": up, "one_sided95_lower": lo,
            "operating_target_met": p <= 0.05 and up <= 0.07, "strict_target_met": up <= 0.05}


# --- analysis -------------------------------------------------------------------------------------------

def analyse(recs: Sequence[dict[str, Any]], cfg: F2Config, stage: str, workers: int,
            selection: dict[str, Any] | None, margins: dict[str, float], mvn_seeds: dict[str, int]) -> dict[str, Any]:
    v = vectors(recs, cfg)
    names = [key_name(k) for k in cell_keys(cfg)]
    alphas = [k[3] for k in cell_keys(cfg)]
    r = len(recs)
    out: dict[str, Any] = {"replications": r}
    # cell Type I errors and F2-H2
    cells = {}
    h2 = {}
    for nm, a in zip(names, alphas):
        cells[nm] = rate_summary(v["I"][nm]) | {"predicted": _mean(v["pi"][nm])}
        h2[nm] = two_sided_vs(v["I"][nm], a)
    adj = holm({k: x["p_two_sided"] for k, x in h2.items()})
    for k in h2:
        h2[k]["p_holm"] = adj[k]
    out["cell_type_I_error"] = cells
    out["F2-H2"] = {"tests": h2, "rejected": sorted(k for k in h2 if h2[k]["p_holm"] < 0.05)}
    # F2-H3: TOST on the paired difference
    d = {nm: [i - p for i, p in zip(v["I"][nm], v["pi"][nm])] for nm in names}
    h3 = {nm: tost(d[nm], margins[f"{a:g}"]) for nm, a in zip(names, alphas)}
    adj = holm({k: x["p_tost"] for k, x in h3.items()})
    for k in h3:
        h3[k]["p_holm"] = adj[k]
    out["F2-H3"] = {"margins": margins, "tests": h3, "equivalent": sorted(k for k in h3 if h3[k]["p_holm"] < 0.05)}
    # F2-H4: oracle, generator, K2, K3, engine check
    k1 = {nm: tost([x - v["oracle_alpha"][nm] for x in I], margins[f"{v['oracle_alpha'][nm]:g}"]) for nm, I in v["oracle"].items()}
    adj = holm({k: x["p_tost"] for k, x in k1.items()})
    for k in k1:
        k1[k]["p_holm"] = adj[k]
    k2 = {nm: tost([i - p for i, p in zip(v["k2_I"][nm], v["k2_pi"][nm])], margins[f"{v['oracle_alpha'][nm]:g}"]) for nm in v["k2_I"]}
    adj = holm({k: x["p_tost"] for k, x in k2.items()})
    for k in k2:
        k2[k]["p_holm"] = adj[k]
    gen = [w["generator_identical"] for rr in recs for w in rr["windows"].values()]
    k3 = [bw["k3"] for rr in recs for w in rr["windows"].values() for bw in w["blocks"].values() if "k3" in bw]
    eng = [rr["engine_check"] for rr in recs if "engine_check" in rr]
    out["F2-H4"] = {
        "K1_oracle": {"tests": k1, "equivalent": sorted(k for k in k1 if k1[k]["p_holm"] < 0.05)},
        "K1_generator": {"compared": len(gen), "identical": sum(gen)},
        "K2_iid_bootstrap": {"tests": k2, "equivalent": sorted(k for k in k2 if k2[k]["p_holm"] < 0.05)},
        "K3_naive": {"compared_blocks": len(k3), "p_equal": sum(all(x["p_equal"]) for x in k3),
                     "max_diff_means_over_sd": max((x["max_diff_means_over_sd"] for x in k3), default=None)},
        "engine_check": {"replications": len(eng), "mismatches": sum(len(e["mismatches"]) for e in eng)}}
    # Gaussian study model
    cov_I = covariance([v["I"][nm] for nm in names])
    sd_I = [math.sqrt(max(cov_I[i][i], 0.0)) for i in range(len(names))]
    corr = [[cov_I[i][j] / (sd_I[i] * sd_I[j]) if sd_I[i] > 0 and sd_I[j] > 0 else float(i == j)
             for j in range(len(names))] for i in range(len(names))]
    nom_sd = [math.sqrt(a * (1 - a)) for a in alphas]
    cov_A = [[corr[i][j] * nom_sd[i] * nom_sd[j] for j in range(len(names))] for i in range(len(names))]
    cov_d = covariance([d[nm] for nm in names])
    se_d = [math.sqrt(max(cov_d[i][i], 0.0)) for i in range(len(names))]
    mean_I = [_mean(v["I"][nm]) for nm in names]
    mean_d = [_mean(d[nm]) for nm in names]
    S, D = cfg.study_reps, cfg.mvn_draws
    base = [("A.rate", "rate", alphas, cov_A), ("A.d", "d", [0.0] * len(names), cov_d),
            ("B.rate", "rate", mean_I, cov_I), ("B.d", "d", mean_d, cov_d)]
    bug_shift = {}
    for b in BUGS:
        bI = [v["bug_I"][b][nm] for nm in names]
        bd = [[i - p for i, p in zip(col, v["pi"][nm])] for col, nm in zip(bI, names)]
        base += [(f"{b}.rate", "rate", [_mean(c) for c in bI], covariance(bI)),
                 (f"{b}.d", "d", [_mean(c) for c in bd], covariance(bd))]
        bug_shift[b] = max(abs(_mean(c) - m) for c, m in zip(bI, mean_I))
    # calibration: dev and pilot calibrate from scenario A; val uses the dev selection file
    first = _map(mvn_task, [(n_, k_, m_, c_, S, D, mvn_seeds[n_], alphas, se_d, None)
                             for n_, k_, m_, c_ in base if n_ in ("A.rate", "A.d")], workers)
    cal_own = {"c_A": first[0]["maxz_q95"], "c_d": first[1]["maxz_q95"],
               "k_star": next((t for t in range(1, 49) if first[0]["outside_count"]["tail"][str(t)] <= 0.05), 49)}
    cal = selection["calibration"] if selection else cal_own
    sims = _map(mvn_task, [(n_, k_, m_, c_, S, D, mvn_seeds[n_], alphas, se_d, cal) for n_, k_, m_, c_ in base],
                workers)
    by = {s["scenario"]: s for s in sims}
    crit: dict[str, Any] = {}
    for c in CRITERIA:
        kind = "d" if c == "C3" else "rate"
        crit[c] = {"far_ideal_nominal": far_summary(by[f"A.{kind}"]["flags"][c], D),
                   "far_correct_implementation": far_summary(by[f"B.{kind}"]["flags"][c], D),
                   "power": {b: far_summary(by[f"{b}.{kind}"]["flags"][c], D) for b in BUGS}}
    practical = [b for b in BUGS if bug_shift[b] >= 0.01]
    out["study_model"] = {
        "study_reps": S, "draws": D, "calibration_own": cal_own, "calibration_used": cal,
        "calibration_source": "dev selection file" if selection else f"this {stage} pool",
        "bug_max_cell_shift": bug_shift, "practical_bugs": practical,
        "outside_count": {"ideal_nominal": by["A.rate"]["outside_count"], "correct_implementation": by["B.rate"]["outside_count"]},
        "criteria": crit}
    c0 = crit["C0"]["far_ideal_nominal"]
    out["F2-H1"] = {"C0_far_ideal_nominal": c0, "supported_if": "one-sided 95 % lower bound > 0.05",
                    "lower_bound_above_0.05": c0["one_sided95_lower"] > 0.05}
    # val margins from this pool's SD of I - pi (the rule in PRESPEC; used only when this is dev)
    zh, zp = _ND.inv_cdf(1 - 0.05 / 48), _ND.inv_cdf(0.9)
    need, val_margins = {}, {}
    for a in ALPHAS:
        s_max = max(_sd(d[nm]) for nm, al in zip(names, alphas) if al == a)
        val_margins[f"{a:g}"] = max(cfg.margin, (zh + zp) * s_max / math.sqrt(PLANNED_REPS["val"]))
        need[f"{a:g}"] = {"max_sd_d": s_max, "reps_for_margin_0.005": math.ceil(((zh + zp) * s_max / cfg.margin) ** 2),
                          "val_margin_at_reps": val_margins[f"{a:g}"], "val_reps": PLANNED_REPS["val"]}
    out["sample_size"] = {"z_holm": zh, "z_power": zp, "per_alpha": need}
    sel = None
    if stage != "val":
        elig = [c for c in ("C1", "C2", "C3", "C4") if crit[c]["far_correct_implementation"]["operating_target_met"]]
        score = {c: min((crit[c]["power"][b]["estimate"] for b in practical), default=0.0) for c in elig}
        sel = max(elig, key=lambda c: (score[c], -int(c[1]))) if elig else None
        out["selection"] = {"selected": sel, "eligible": elig, "min_power": score, "calibration": cal_own,
                            "margins": val_margins}
    else:
        chosen = selection.get("selected") if selection else None
        res5 = None
        if chosen:
            cr = crit[chosen]
            res5 = {"criterion": chosen, "far": cr["far_correct_implementation"],
                    "power_lower_ok": all(cr["power"][b]["one_sided95_lower"] >= 0.8 for b in practical)}
        out["F2-H5"] = {"selected_on_dev": chosen, "result": res5}
    out["independence"] = {f"n{n}": serial_dependence([rr["windows"][str(n)]["m"][0] for rr in recs])
                           for n in cfg.windows} if r > 12 else "too few replications"
    return out


# --- progress log (separate from the results; reads clocks and process counters only) --------------------

PROGRESS_EVERY_S = 30.0          # at most one progress line per 30 s (phase lines are always written)
RATE_WINDOW_S = 600.0            # recent rate: completions in the last 10 minutes


def process_resources(pids: Sequence[int]) -> dict[str, Any] | None:
    """Working set, private bytes and CPU seconds summed over `pids`, and available physical memory.
    Windows only (kernel32 through ctypes); None elsewhere or if a query fails."""
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class _PMC(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                (f, ctypes.c_size_t) for f in ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                                              "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
                                              "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage",
                                              "PrivateUsage")]

        class _MSX(ctypes.Structure):
            _fields_ = [("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD)] + [
                (f, ctypes.c_ulonglong) for f in ("TotalPhys", "AvailPhys", "TotalPageFile", "AvailPageFile",
                                                 "TotalVirtual", "AvailVirtual", "AvailExtendedVirtual")]

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.restype = wintypes.HANDLE
        k32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        k32.CloseHandle.argtypes = (wintypes.HANDLE,)
        k32.K32GetProcessMemoryInfo.argtypes = (wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD)
        k32.GetProcessTimes.argtypes = (wintypes.HANDLE,) + (ctypes.c_void_p,) * 4
        ws = priv = 0
        cpu = 0.0
        seen = 0
        for pid in pids:
            h = k32.OpenProcess(0x1000, False, pid)            # PROCESS_QUERY_LIMITED_INFORMATION
            if not h:
                continue
            try:
                pmc = _PMC()
                pmc.cb = ctypes.sizeof(pmc)
                t = [ctypes.c_ulonglong() for _ in range(4)]   # creation, exit, kernel, user (100 ns units)
                if k32.K32GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb) and \
                        k32.GetProcessTimes(h, *(ctypes.byref(x) for x in t)):
                    ws, priv, cpu, seen = ws + pmc.WorkingSetSize, priv + pmc.PrivateUsage, \
                        cpu + (t[2].value + t[3].value) / 1e7, seen + 1
            finally:
                k32.CloseHandle(h)
        msx = _MSX()
        msx.dwLength = ctypes.sizeof(msx)
        avail = msx.AvailPhys // 2**20 if k32.GlobalMemoryStatusEx(ctypes.byref(msx)) else None
        return {"processes": seen, "ws_mb": ws // 2**20, "private_mb": priv // 2**20, "cpu_s": round(cpu, 1),
                "available_mb": avail}
    except (OSError, AttributeError, ValueError):
        return None


class Progress:
    """Append-only JSON-lines progress log. Written beside, never inside, the result directory."""

    def __init__(self, path: FsPath, stage: str, total: int, workers: int):
        self.path, self.stage, self.total, self.workers = path, stage, total, workers
        self.t0 = time.perf_counter()
        self.done = 0
        self.recent: deque[float] = deque()
        self.last_write = -math.inf
        self.last_cpu: tuple[float, float] | None = None
        with path.open("x", encoding="utf-8") as fh:            # never appends to an existing log
            fh.write("")

    def _write(self, phase: str, pids: Sequence[int]) -> None:
        now = time.perf_counter()
        el = now - self.t0
        while self.recent and self.recent[0] < now - RATE_WINDOW_S:
            self.recent.popleft()
        span = min(el, RATE_WINDOW_S)
        rate = len(self.recent) / span if span > 0 and self.recent else None
        res = process_resources([os.getpid(), *pids])
        if res is not None:
            if self.last_cpu is not None and now > self.last_cpu[0]:
                res["cpu_pct_of_machine"] = round(100 * (res["cpu_s"] - self.last_cpu[1])
                                                  / ((now - self.last_cpu[0]) * (os.cpu_count() or 1)), 1)
            self.last_cpu = (now, res["cpu_s"])
        line = {"utc": datetime.now(UTC).isoformat(timespec="seconds"), "evidence": "SYNTHETIC / NOT_EVIDENCE",
                "stage": self.stage, "phase": phase, "done": self.done, "total": self.total,
                "elapsed_s": round(el, 1), "rate_recent_per_s": rate and round(rate, 4),
                "rate_overall_per_s": round(self.done / el, 4) if el > 0 else None,
                "eta_replications_s": round((self.total - self.done) / rate, 0) if rate else None,
                "workers": self.workers, "worker_processes": len(pids), "resources": res}
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(line) + "\n")
        self.last_write = now

    def phase(self, name: str, pids: Sequence[int] = ()) -> None:
        self._write(name, pids)

    def step(self, pids: Sequence[int] = ()) -> None:
        self.done += 1
        self.recent.append(time.perf_counter())
        if self.done == self.total or time.perf_counter() - self.last_write >= PROGRESS_EVERY_S:
            self._write("replications", pids)


def map_replications(tasks: list, workers: int, progress: Progress | None) -> list:
    """The replication results in task order. Without a progress log this is the original `_map`; with one,
    each task is submitted on its own so completions can be counted. Each task carries its own seeds, so
    the results do not depend on the scheduling (tested against `_map` and the pilot)."""
    if progress is None:
        return _map(_rep_task, tasks, workers)
    out: list[Any] = [None] * len(tasks)
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futs = {pool.submit(_rep_task, t): k for k, t in enumerate(tasks)}
            for f in as_completed(futs):
                out[futs.pop(f)] = f.result()
                progress.step(list(getattr(pool, "_processes", None) or ()))
    else:
        for k, t in enumerate(tasks):
            out[k] = _rep_task(t)
            progress.step()
    return out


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
    cfg = F2_CONFIG
    out: FsPath = args.out
    for protected in (args.da_root, args.stage1, args.dc_root):
        if _inside(out, protected):
            raise SystemExit(f"refusing to write inside {protected}")
    if out.exists():
        raise SystemExit(f"refusing to use an existing directory: {out}")
    if args.reps > PLANNED_REPS[args.stage]:
        raise SystemExit(f"--reps above the planned {PLANNED_REPS[args.stage]} for {args.stage}")
    prog_p: FsPath | None = args.progress
    if prog_p is not None:
        for parent in (out, args.da_root, args.stage1, args.dc_root):
            if _inside(prog_p, parent):
                raise SystemExit(f"refusing to write the progress log inside {parent}")
        if prog_p.exists() or not prog_p.parent.is_dir():
            raise SystemExit(f"the progress log must be a new file in an existing directory: {prog_p}")
    selection = None
    if args.stage == "val":
        if not args.selection:
            print(json.dumps({"error": "val needs the dev selection file"}), file=sys.stderr)
            return 4
        selection = json.loads(args.selection.read_text(encoding="utf-8"))
        if selection.get("stage") != "dev" or selection.get("prespec_sha256") != prespec_sha256():
            print(json.dumps({"error": "selection file is not a dev selection of this pre-specification"}), file=sys.stderr)
            return 4
    plan = seed_plan(cfg, external_seed_sets(args.stage1, args.dc_root.parent), PLANNED_REPS)
    sc = plan_summary(plan)
    mine = plan["stages"][args.stage]
    timing = {"seed_plan_s": time.perf_counter() - t0}
    margins = selection["margins"] if selection else {f"{a:g}": cfg.margin for a in ALPHAS}
    tasks = [(args.stage, i, rs, cfg, i < cfg.k3_reps, args.stage == "pilot" or i < cfg.engine_reps)
             for i, rs in mine["accepted"][:args.reps]]
    prog = Progress(prog_p, args.stage, len(tasks), args.workers) if prog_p is not None else None
    if prog:
        prog.phase("replications_start")
    t1 = time.perf_counter()
    recs = map_replications(tasks, args.workers, prog)
    timing["replications_s"] = time.perf_counter() - t1
    gen_bad = sum(1 for rr in recs for w in rr["windows"].values() if not w["generator_identical"])
    k3_bad = sum(1 for rr in recs for w in rr["windows"].values() for bw in w["blocks"].values()
                 if "k3" in bw and not all(bw["k3"]["p_equal"]))
    eng_bad = sum(len(rr["engine_check"]["mismatches"]) for rr in recs if "engine_check" in rr)
    if gen_bad or k3_bad or eng_bad:
        print(json.dumps({"error": "independent reference or engine check differs; nothing written",
                          "generator": gen_bad, "k3": k3_bad, "engine": eng_bad}), file=sys.stderr)
        if prog:
            prog.phase("checks_failed")
        return 2
    if prog:
        prog.phase("analysis_start")
    t2 = time.perf_counter()
    res = {"evidence": EVIDENCE, "stage": args.stage, "prespec_sha256": prespec_sha256(), "seed_check": sc,
           "analysis": analyse(recs, cfg, args.stage, args.workers, selection, margins,
                               {k: x["seed"] for k, x in mine["mvn"].items()})}
    timing["analysis_s"] = time.perf_counter() - t2
    if prog:
        prog.phase("analysis_done")
    timing["total_s"] = time.perf_counter() - t0
    out.mkdir(parents=True)
    atomic_write_json(out / "f2_records.json", {"evidence": EVIDENCE, "stage": args.stage, "records": recs})
    atomic_write_json(out / "f2.json", res)
    files = ["f2.json", "f2_records.json"]
    if args.stage == "dev":
        atomic_write_json(out / "selection.json", {"stage": "dev", "prespec_sha256": prespec_sha256(),
                                                   **res["analysis"]["selection"],
                                                   "records_sha256": sha256_file(out / "f2_records.json")})
        files.append("selection.json")
    manifest = {"schema": SCHEMA, "evidence": EVIDENCE, "stage": args.stage,
                "git": {"commit": _git(["rev-parse", "HEAD"]), "uncommitted_changes": bool(_git(["status", "--porcelain"]))},
                "python": platform.python_version(), "finished_utc": datetime.now(UTC).isoformat(),
                "settings": {k: (str(v) if isinstance(v, FsPath) else v) for k, v in sorted(vars(args).items())},
                "config": PRESPEC["config"], "prespec_sha256": prespec_sha256(), "seed_check": sc,
                "selection_sha256": sha256_file(args.selection) if args.selection else None, "timing": timing}
    atomic_write_json(out / "manifest.json", manifest)
    files.append("manifest.json")
    atomic_write_text(out / "SHA256SUMS.txt", "".join(f"{sha256_file(out / f)}  {f}\n" for f in files))
    if prog:
        prog.phase("written")
    print(json.dumps({"out": str(out), "stage": args.stage, "timing": timing,
                      "F2-H1": res["analysis"]["F2-H1"]["lower_bound_above_0.05"]}, indent=1))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m moneylab.research.v06.f2check", description=EVIDENCE)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prespec")
    r = sub.add_parser("run")
    r.add_argument("--stage", choices=STAGES, required=True)
    r.add_argument("--reps", type=int, required=True)
    r.add_argument("--out", type=FsPath, required=True)
    r.add_argument("--da-root", type=FsPath, required=True)
    r.add_argument("--stage1", type=FsPath, required=True)
    r.add_argument("--dc-root", type=FsPath, required=True)
    r.add_argument("--workers", type=int, default=1)
    r.add_argument("--selection", type=FsPath, default=None)
    r.add_argument("--progress", type=FsPath, default=None)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "prespec":
        print(json.dumps({"sha256": prespec_sha256(), "prespec": PRESPEC}, indent=1))
        return 0
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
