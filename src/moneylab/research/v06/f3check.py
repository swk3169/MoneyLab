"""F3: redesign and independent validation of an H-a0-type engine check criterion. SYNTHETIC / NOT_EVIDENCE.

A new Monte Carlo study, separate from Stage 1, D-c, D-a, F1, B2 and F2 (docs/research_v06_f3_prereg_draft.md):
new seed labels ("F3", stage), new output directories under data/processed/research_v06_f3, nothing existing
is changed and H-a0 stays FAIL whatever F3 finds. The D-a engine (diagnostics._da_series, resample_with_se,
the stored p-value functions) and F2 helpers are imported, never modified.

Stages, each its own seed space and directory; outputs pass forward only as files whose SHA-256 is checked:
  bench  performance only (all computations on its own replications, never evidence)
  T      theory reference (R-B rule), error structure, effect sizes of every planted error, kappa of E(delta)
  D1     covariance and thresholds of the candidate criteria (Bonferroni, max-z, bootstrap max-z, T^2)
  D2     FAR / power of each candidate with the D1 thresholds fixed; selection of one criterion
  V      final FAR and power of the selected criterion (F3-H2, F3-H3); no calibration or selection here
Replications are written in chunks with a ledger (checkpoint / resume); the results are written only when
every chunk exists. T/D1/D2/V refuse to run until the pre-specification is frozen (status "frozen" and the
SHA given with --prespec-sha); bench runs on the draft.

Commands (python -m moneylab.research.v06.f3check ...):
  prespec                                   print the pre-specification and its SHA-256
  run --stage bench|T|D1|D2|V --out DIR --da-root --stage1 --dc-root [--reps N] [--workers]
      [--reference F] [--effects F] [--calibration F] [--selection F] [--prespec-sha SHA]
      [--progress FILE] [--resume] [--stop-after-chunks K] [--stop-after-s S]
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
import time
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path as FsPath
from statistics import NormalDist
from typing import Any

from moneylab.research.stats import derived_seed
from moneylab.research.v06 import f2check as F2
from moneylab.research.v06.b2check import holm, serial_dependence
from moneylab.research.v06.diagnostics import (
    DA_SEED,
    DaConfig,
    _da_series,
    _map,
    batch_length,
    batch_se,
    da_replication,
    resample_with_se,
    upper_p_centred,
)
from moneylab.research.v06.f2check import (
    ALPHAS,
    BUGS,
    H_BAR,
    KINDS,
    Progress,
    _hit,
    _p,
    alpha_eff,
    bug_pvalues,
    cell_keys,
    cholesky_psd,
    covariance,
    key_name,
    naive_means,
    ref_l0_market,
    tail_prob,
    tost,
    wilson,
    z_upper,
)
from moneylab.research.v06.procedures import ANNUALIZATION_DAYS, futility_delta, futility_pvalue, mean, sd

EVIDENCE = ("SYNTHETIC / NOT_EVIDENCE (F3 operating characteristics of redesigned engine check criteria on fresh "
            "L0 replications; H-a0 stays FAIL; Stage 1, D-c, D-a, F1, B2 and F2 unchanged)")
SCHEMA = "moneylab.research_v06_f3/1"
STAGES = ("bench", "T", "D1", "D2", "V")
MAIN_STAGES = ("T", "D1", "D2", "V")
PLANNED_REPS = {"bench": 99, "T": 20000, "D1": 5000, "D2": 5000, "V": 20000}
CANDIDATES = ("bonferroni", "maxz", "bmz", "t2")          # tie order of the selection rule (simplest first)
VBUGS = {
    "VB1": "annualisation days 252 instead of 365 in the futility delta: delta' = delta * sqrt(365/252) (fut cells)",
    "VB2": "resample loop bound: p from the first 999 of the 1999 resamples (negative control)",
    "VB3": "one-sided p converted as two-sided: reject tail decided with min(1, 2p) (reject cells)",
}
F2_PLAN_SHA256 = "0b31eccc33217bda7436fc3418b7275ac4759c6c245ba734fa91e7ba70232143"
_ND = NormalDist()
Z95 = 1.6448536269514722


@dataclass(frozen=True)
class F3Config:
    windows: tuple[int, ...] = (730, 2227)
    blocks: tuple[float, ...] = (5.0, 20.0, 60.0)
    bootstrap: int = 1999
    theta_min: float = 0.3
    study_reps: int = 2000                   # one study = 2000 replications (fixed, as D-a and Stage 1)
    mvn_draws: int = 20000
    margin_05: float = 0.008                 # equivalence / R-B margin, alpha = 0.05 cells
    margin_0125: float = 0.005               # alpha = 0.0125 cells
    chunk: int = 250
    unc_resamples: int = 200                 # R (E-5)
    unc_draws: int = 5000
    boot_resamples: int = 2000               # bootstrap max-z and T^2 thresholds
    boot_block: int = 100                    # resamples per stage seed
    kappa_grid: tuple[float, ...] = tuple(round(0.9 + 0.0025 * i, 4) for i in range(40))
    e_deltas: tuple[float, ...] = (0.005, 0.008, 0.010, 0.015)
    primary_shift: float = 0.015
    k3_reps: int = 5
    engine_reps: int = 5
    cond_max: float = 1e8
    vb1_days: int = 252
    vb2_resamples: int = 999
    segment_limit_s: int = 14400             # watchdog limit per segment (E-6), recorded only
    bench_chunk: int = 33                    # bench only (P3): three chunks of 33 so a resume can be tested
    bench_k3_reps: int = 22                  # bench only (P3): K3 on 22 replications (2 per worker) to time it
    bench_unc_compare: int = 400             # bench only (E-5): R = 400 timed and compared with R = 200

    def margin(self, a: float) -> float:
        return self.margin_05 if a == 0.05 else self.margin_0125

    def chunk_for(self, stage: str) -> int:
        return self.bench_chunk if stage == "bench" else self.chunk

    def k3_for(self, stage: str) -> int:
        return self.bench_k3_reps if stage == "bench" else self.k3_reps


F3_CONFIG = F3Config()

PRESPEC: dict[str, Any] = {
    "version": 1,
    "status": "draft",                     # "frozen" before the first T run (E-4); T/D1/D2/V refuse a draft
    "document": "docs/research_v06_f3_prereg_draft.md",
    "invariants": ["H-a0 FAIL stays", "F3 never revises Stage 1, D-c, D-a, F1, B2 or F2 verdicts",
                   "F2-H5 stays undetermined", "F2 val seeds stay reserved and unused"],
    "cells": "48 = 2 windows x {h1, fut} x 3 blocks x 2 alphas x 2 tails, centred p (as H-a0 and F2)",
    "reference": {"theory": "pi_r = 1 - Phi(z(1 - alpha_eff) s_r / sigma_n), s_r = SD of the B resample means",
                  "adoption_rule_R-B": "per cell H0 |mu| <= m vs H1 |mu| > m, z = (|mean d| - m) / SE (paired), "
                                       "one-sided p, Holm over the cells at 0.05; theory adopted iff no cell rejected; "
                                       "means absence of a significant refutation, not equivalence",
                  "fallback": "per-cell empirical rate of T; var pi_hat (1 - pi_hat) / N_T added to every study SE; "
                              "not engine-independent; fixed before T",
                  "margins": {"0.05": 0.008, "0.0125": 0.005}},
    "hypotheses": {
        "F3-H1": "T: no significant refutation of the theory reference by R-B (TOST per cell reported only)",
        "F3-H2": "V: FAR of the selected criterion under the correct implementation: operating point <= 0.05 and "
                 "one-sided 95 % upper <= 0.07; strict upper <= 0.05 reported apart",
        "F3-H3": "V: every primary effect item (T shift >= 0.015, E(0.015), held-out V errors) has power point >= 0.8 "
                 "and one-sided 95 % lower >= 0.8",
        "F3-H4": "qualification in D2 (report only in V): FAR upper <= 0.07 with the reference shifted by m "
                 "(all cells +m, largest-window h1-reject and fut-opposite cells +m, random signs +-m)",
        "F3-H5": "descriptive comparison of the candidates",
        "F3-H1b": "excluded (E-1)",
    },
    "primary": "F3-H2 and F3-H3 on the one selected criterion (intersection-union, no alpha split)",
    "candidates": {"bonferroni": "max_c |d_c| / SE_c > z(1 - 0.025 / k)",
                   "maxz": "max_c |d_c| / SE_c > c, c the 95 % quantile under N(0, Sigma_D1 / S) (Gaussian, D1)",
                   "bmz": "same statistic, c from 2000 resamples of S centred D1 replications",
                   "t2": "S d' Sigma_hat^-1 d (Schaefer-Strimmer shrinkage to the diagonal, D1), threshold from "
                         "2000 resamples; eligible only if symmetric, positive definite (Cholesky), every variance > 0, "
                         "lambda in [0, 1], condition number <= 1e8"},
    "selection_rule": "D2: keep candidates with the operating FAR target met and every F3-H4 pattern upper <= 0.07 "
                      "(t2 also its numerical checks); choose the largest minimum one-sided lower power over the "
                      "primary D errors; ties in the order bonferroni, maxz, bmz, t2; none -> selected null, no V",
    "far_power_intervals": "upper FAR = max(Wilson upper, 95 % quantile over R resamples of the V replications); "
                           "lower power = min(Wilson lower, 5 % quantile); resamples re-estimate the mean vector only, "
                           "covariance fixed (V); R = 200 x 5000 study draws",
    "errors": {"D_set": BUGS, "V_only": VBUGS,
               "E_delta": "m + kappa (m* - m), delta in {0.005, 0.008, 0.010, 0.015}; kappa from the grid "
                          "0.900..0.9975 step 0.0025 whose T shift is closest to delta (ties -> closer to 1)",
               "effect_size": "max over cells of |mean_r (I_b - I)| paired on the same resamples, measured in T, fixed",
               "classes": "primary if the T shift >= 0.015; VB2 negative control; others secondary",
               "random_numbers": "none beyond the replication's own data and resamples"},
    "power_targets": {"0.005": "descriptive", "0.008": "descriptive", "0.010": "descriptive",
                      ">=0.015": "point >= 0.8 and one-sided 95 % lower >= 0.8"},
    "replications": PLANNED_REPS,
    "stage_flow": "T -> reference.json, effects.json; D1 -> calibration.json; D2 -> selection.json; V needs all, runs once",
    "seed_rule": ("stats.derived_seed unchanged. Per stage in the order bench, T, D1, D2, V, candidate j has rep seed "
                  "derived_seed(20261013, 'F3', stage, 'rep', j); accepted only if none of its 10 replication seeds "
                  "(noise/garch, noise/normal, shift/N, boot/N/block) is a seed of Stage 1, D-c, D-a, B2 T5, the roots, "
                  "any F2 stage (accepted and excluded candidates, Gaussian seeds; F2 plan " + F2_PLAN_SHA256[:16] +
                  "...), an earlier F3 stage or candidate, or repeated inside the candidate. Stage seeds "
                  "derived_seed(20261013, 'F3', stage, 'stage', name, attempt) take the first unused attempt"),
    "prng_independence": "distinct integer seeds do not guarantee independent streams; diagnosed only (serial and "
                         "cross-stage correlation, seed-difference structure)",
    "checkpoint": "chunks of 250 replications written exclusively with a ledger of SHA-256; resume checks the header, "
                  "every chunk SHA, orphans and overlaps and recomputes one finished chunk bit for bit",
    "stop_rules": ["generator, K3 or engine check mismatch", "checkpoint verification failure", "watchdog stop",
                   "D2 selection null -> no V", "no re-tuning after V"],
    "config": {k: getattr(F3_CONFIG, k) for k in F3_CONFIG.__dataclass_fields__},
}


def prespec_sha256() -> str:
    return hashlib.sha256(json.dumps(PRESPEC, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: FsPath) -> str:
    return _sha_bytes(p.read_bytes())


def canonical(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


# --- seeds ----------------------------------------------------------------------------------------------

def rep_seed(stage: str, j: int) -> int:
    return derived_seed(DA_SEED, "F3", stage, "rep", str(j))


def stage_seed(stage: str, name: str, attempt: int) -> int:
    return derived_seed(DA_SEED, "F3", stage, "stage", name, str(attempt))


def consumed_seeds(rs: int, cfg: F3Config) -> list[int]:
    """Every seed an F3 replication passes to random.Random (via _da_series and the bootstraps)."""
    out = [derived_seed(rs, "noise", "garch"), derived_seed(rs, "noise", "normal")]
    out += [derived_seed(rs, "shift", str(n)) for n in cfg.windows]
    out += [derived_seed(rs, "boot", str(n), f"{b:g}") for n in cfg.windows for b in cfg.blocks]
    return out


def mvn_scenarios(stage: str) -> list[str]:
    base = ["correct", "h4.all", "h4.tail", "h4.sign"] + list(BUGS)
    if stage in ("V", "bench"):
        base += list(VBUGS) + [f"E{d:g}" for d in F3_CONFIG.e_deltas]
    return base


def stage_seed_names(stage: str, cfg: F3Config) -> list[str]:
    nb = cfg.boot_resamples // cfg.boot_block
    d1 = ["mvn.cal"] + [f"bmz.b{i}" for i in range(nb)] + [f"t2.b{i}" for i in range(nb)] + \
         [f"t2h{h}.b{i}" for h in (0, 1) for i in range(nb)]
    d2 = ["h4.sign"] + [f"mvn.{s}" for s in mvn_scenarios("D2")]
    v = ["h4.sign", "unc.draws"] + [f"mvn.{s}" for s in mvn_scenarios("V")] + \
        [f"unc.r{r}" for r in range(cfg.unc_resamples)]
    extra = [f"unc.r{r}" for r in range(cfg.unc_resamples, cfg.bench_unc_compare)]
    return {"bench": d1 + v + extra, "T": [], "D1": d1, "D2": d2, "V": v}[stage]


def prior_seed_sets(stage1: FsPath, diag_root: FsPath) -> tuple[dict[str, set[int]], str]:
    """Seeds of the earlier v0.6 studies and of every F2 stage (accepted and excluded candidates, Gaussian seeds)."""
    ext = F2.external_seed_sets(stage1, diag_root)
    plan = F2.seed_plan(F2.F2_CONFIG, ext, F2.PLANNED_REPS)
    f2s: set[int] = set()
    for p in plan["stages"].values():
        for _, rs in p["accepted"]:
            f2s.update(F2.consumed_seeds(rs, F2.F2_CONFIG))
        for e in p["excluded"]:
            f2s.update(F2.consumed_seeds(e["rep_seed"], F2.F2_CONFIG))
        f2s.update(m["seed"] for m in p["mvn"].values())
    return {**ext, "F2": f2s}, plan["sha256"]


def seed_plan(cfg: F3Config, prior: dict[str, set[int]], planned: dict[str, int]) -> dict[str, Any]:
    owner: dict[int, str] = {}
    for name, s in prior.items():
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
            dup = len(set(seeds)) < len(seeds)
            if hits or dup:
                exc.append({"index": j, "rep_seed": rs, "collides_with": hits, "internal_duplicate": dup})
            else:
                acc.append([j, rs])
                for s in seeds:
                    owner[s] = f"F3 {st}"
            j += 1
        ss: dict[str, Any] = {}
        for name in stage_seed_names(st, cfg):
            k = 0
            while stage_seed(st, name, k) in owner:
                k += 1
            ss[name] = {"seed": stage_seed(st, name, k), "attempt": k}
            owner[ss[name]["seed"]] = f"F3 {st} stage"
        plan[st] = {"accepted": acc, "excluded": exc, "candidates": j, "stage_seeds": ss}
    digest = _sha_bytes(canonical(plan))
    return {"stages": plan, "sha256": digest, "external": {k: len(v) for k, v in prior.items()}}


def seed_difference_structure(plan: dict[str, Any], a: str = "T", b: str = "V") -> dict[str, Any]:
    """Distinct values of rep_seed(a, j) - rep_seed(b, j) mod 2^32 over the common candidate indices (the seed map
    is linear in the parent seed; a constant difference would be reported with the cross-stage correlation)."""
    n = min(plan["stages"][a]["candidates"], plan["stages"][b]["candidates"])
    diffs = {(rep_seed(a, j) - rep_seed(b, j)) % 2**32 for j in range(n)}
    return {"pairs": n, "distinct_differences": len(diffs)}


def plan_summary(plan: dict[str, Any], stage: str) -> dict[str, Any]:
    p = plan["stages"][stage]
    by: dict[str, int] = {}
    for e in p["excluded"]:
        for h in e["collides_with"] or ["internal duplicate"]:
            by[h] = by.get(h, 0) + 1
    return {"sha256": plan["sha256"], "external_seed_counts": plan["external"], "stage": stage,
            "accepted": len(p["accepted"]), "candidates": p["candidates"], "excluded": len(p["excluded"]),
            "excluded_by_source": by, "excluded_list": p["excluded"],
            "stage_seed_attempts": {k: v["attempt"] for k, v in p["stage_seeds"].items() if v["attempt"]},
            "accepted_per_stage": {s: len(q["accepted"]) for s, q in plan["stages"].items()}}


# --- one replication ------------------------------------------------------------------------------------

def _tail_hit_vb3(p: float, a: float, tail: str) -> int:
    return _hit(min(1.0, 2 * p), a, tail) if tail == "reject" else _hit(p, a, tail)


def rep_task(args: tuple) -> dict[str, Any]:
    """One replication: 48-cell indicator masks (bit i = cell i of cell_keys) for the engine, every planted error
    (D set; V set and E(kappa) when asked), the per-cell theory reference pi and the independent references."""
    return rep_task_timed(args)[0]


def rep_task_timed(args: tuple) -> tuple[dict[str, Any], float, float]:
    """rep_task plus its wall time and the part spent in K3 (timings never enter the record)."""
    t_start = time.perf_counter()
    t_k3 = 0.0
    stage, j, rs, cfg, vb, kappas, k3, engine = args
    dcfg = DaConfig(rungs=("L0",), windows=cfg.windows, blocks=cfg.blocks, bootstrap=cfg.bootstrap,
                    theta_min=cfg.theta_min)
    cells = _da_series(dcfg, rs)
    zq = {(a, t): z_upper(alpha_eff(a, t, cfg.bootstrap)) for a in ALPHAS for t in ("reject", "opposite")}
    rec: dict[str, Any] = {"candidate": j, "rep_seed": rs, "m": {}, "generator_identical": True}
    base: dict[tuple, dict[str, float]] = {}
    spread: dict[tuple, dict[str, float]] = {}
    bugs: dict[tuple, dict[str, list]] = {}
    vbp: dict[tuple, dict[str, list]] = {}
    kap: dict[tuple, dict[float, list[float]]] = {}
    sig: dict[str, float] = {}
    k3_ok: list[bool] = []
    for n in cfg.windows:
        h, f = cells[n]["L0.h1"], cells[n]["L0.fut"]
        x, fx = h["x"], f["x"]
        batch = batch_length(n)
        m_h, m_f = mean(x), mean(fx)
        se_h, se_f = batch_se(x, batch), batch_se(fx, batch)
        delta = futility_delta(cfg.theta_min, fx)
        sig[str(n)] = math.sqrt(H_BAR / n)
        rec["m"][str(n)] = m_h
        if ref_l0_market(rs, n) != list(x):
            rec["generator_identical"] = False
        for blk in cfg.blocks:
            key = (str(n), f"{blk:g}")
            seed = derived_seed(rs, "boot", str(n), f"{blk:g}")
            means, ses = resample_with_se([x, fx], mean_block=blk, resamples=cfg.bootstrap, seed=seed, batch=batch)
            base[key] = {"h1": upper_p_centred(m_h, means[0], 0.0), "fut": futility_pvalue(m_f, means[1], delta)}
            spread[key] = {"h1": sd(means[0]), "fut": sd(means[1])}
            bugs[key] = bug_pvalues(m_h, m_f, delta, se_h, se_f, means, ses)
            if vb:
                d1 = delta * math.sqrt(ANNUALIZATION_DAYS / cfg.vb1_days)
                kk = cfg.vb2_resamples
                vbp[key] = {"VB1": [None, futility_pvalue(m_f, means[1], d1)],
                            "VB2": [upper_p_centred(m_h, means[0][:kk], 0.0), futility_pvalue(m_f, means[1][:kk], delta)]}
            if kappas:
                nb = len(means[0])
                kap[key] = {kp: [_p(sum(1 for v in means[0] if kp * (v - m_h) >= m_h), nb),
                                 _p(sum(1 for v in means[1] if kp * (v - m_f) + delta <= m_f), nb)] for kp in kappas}
            if k3:
                tk = time.perf_counter()
                nm = naive_means([x, fx], blk, cfg.bootstrap, seed)
                k3_ok += [upper_p_centred(m_h, nm[0], 0.0) == base[key]["h1"],
                          futility_pvalue(m_f, nm[1], delta) == base[key]["fut"]]
                t_k3 += time.perf_counter() - tk
    I = 0
    pi: list[float] = []
    bm = {b: 0 for b in BUGS}
    vm = {b: 0 for b in VBUGS} if vb else {}
    km = {kp: 0 for kp in kappas}
    for i, (n, kind, blk, a, tail) in enumerate(cell_keys(cfg)):
        key, jk = (n, blk), KINDS.index(kind)
        p = base[key][kind]
        I |= _hit(p, a, tail) << i
        pi.append(tail_prob(zq[(a, tail)], spread[key][kind], sig[n]))
        for b in BUGS:
            bp = bugs[key][b][jk]
            bm[b] |= (_hit(bp, a, tail) if bp is not None and b != "B3" else _hit(p, a, tail)) << i
        if vb:
            for b in ("VB1", "VB2"):
                bp = vbp[key][b][jk]
                vm[b] |= (_hit(bp, a, tail) if bp is not None else _hit(p, a, tail)) << i
            vm["VB3"] |= _tail_hit_vb3(p, a, tail) << i
        for kp in kappas:
            km[kp] |= _hit(kap[key][kp][jk], a, tail) << i
    rec.update({"I": I, "pi": pi, "bugs": bm, "vbugs": vm, "kappa": {f"{kp:g}": v for kp, v in km.items()}})
    if k3:
        rec["k3"] = k3_ok
    if engine:
        da = da_replication(dcfg, rs)
        bad = []
        for n in cfg.windows:
            row = da[str(n)]
            for blk in cfg.blocks:
                for jk, kind in enumerate(("L0.h1", "L0.fut")):
                    key = (str(n), f"{blk:g}")
                    pc, _, spr = row[kind]["p"][f"{blk:g}"]          # engine: [centred p, studentized p, spread]
                    if pc != base[key][KINDS[jk]] or spr != spread[key][KINDS[jk]]:
                        bad.append(f"{n} {kind} p b{blk:g}")
        rec["engine_mismatches"] = bad
    return rec, time.perf_counter() - t_start, t_k3


# --- checkpoint -----------------------------------------------------------------------------------------

class CheckpointError(RuntimeError):
    """A checkpoint verification failed; nothing was changed."""


def chunk_ranges(n: int, size: int) -> list[tuple[int, int]]:
    return [(s, min(s + size, n)) for s in range(0, n, size)]


def chunk_name(s: int, e: int) -> str:
    return f"c{s:06d}-{e:06d}.json"


def chunk_bytes(stage: str, s: int, e: int, recs: list[dict[str, Any]]) -> bytes:
    return canonical({"evidence": "SYNTHETIC / NOT_EVIDENCE", "stage": stage, "range": [s, e], "records": recs})


def write_exclusive(path: FsPath, data: bytes) -> None:
    """Write `data` to a new file; refuse if `path` exists (temporary file, fsync, hard link, unlink)."""
    tmp = path.parent / f".tmp-{path.name}-{os.getpid()}-{time.time_ns()}"
    with tmp.open("xb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    try:
        os.link(tmp, path)
    except FileExistsError:
        tmp.unlink()
        raise CheckpointError(f"refusing to overwrite {path.name}") from None
    tmp.unlink()


def append_ledger(path: FsPath, entry: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def read_ledger(path: FsPath) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def verify_checkpoint(out: FsPath, ranges: list[tuple[int, int]]) -> dict[str, dict[str, Any]]:
    """Ledger entries by chunk name after checking ranges, overlaps, orphans and every chunk SHA-256."""
    led = read_ledger(out / "ledger.jsonl")
    allowed = {chunk_name(s, e): (s, e) for s, e in ranges}
    done: dict[str, dict[str, Any]] = {}
    for x in led:
        nm = x["chunk"]
        if nm not in allowed or tuple(x["range"]) != allowed[nm]:
            raise CheckpointError(f"ledger entry outside the plan: {nm}")
        if nm in done:
            raise CheckpointError(f"chunk recorded twice in the ledger: {nm}")
        done[nm] = x
    on_disk = {p.name for p in (out / "chunks").glob("c*.json")}
    orphans = sorted(on_disk - set(done))
    missing = sorted(set(done) - on_disk)
    if orphans:
        raise CheckpointError(f"chunk files not in the ledger (not adopted): {orphans}")
    if missing:
        raise CheckpointError(f"ledger chunks missing on disk: {missing}")
    for nm, x in done.items():
        if sha256_file(out / "chunks" / nm) != x["sha256"]:
            raise CheckpointError(f"chunk SHA-256 differs from the ledger: {nm}")
    return done


def _run_one(task: tuple) -> tuple[int, dict[str, Any], float, float]:
    rec, total, k3 = rep_task_timed(task[2])
    return task[1], rec, total, k3


def worker_resources(prog: Progress | None, pids: Sequence[int], done: int) -> None:
    """One progress line with the resources of every worker process separately (Windows; skipped elsewhere)."""
    if prog is None or not pids:
        return
    rows = []
    for pid in sorted(pids):
        r = F2.process_resources([pid])
        if r is not None:
            rows.append({"pid": pid, "ws_mb": r["ws_mb"], "private_mb": r["private_mb"], "cpu_s": r["cpu_s"]})
    with prog.path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"utc": datetime.now(UTC).isoformat(timespec="seconds"), "evidence": "SYNTHETIC / NOT_EVIDENCE",
                             "stage": prog.stage, "phase": "workers", "done": done, "workers": rows}) + "\n")


def run_chunks(out: FsPath, stage: str, tasks: list[tuple], ranges: list[tuple[int, int]], done: set[str],
               workers: int, prog: Progress | None, stop_chunks: int | None, stop_s: float | None
               ) -> tuple[bool, dict[str, Any]]:
    """Compute the missing chunks; write each one exclusively and append it to the ledger. Returns (True, stats)
    when every chunk exists, (False, stats) when a stop condition ended the segment early (finished chunks kept).
    stats: per-replication compute time, K3 time, chunk write time (timings only, never in the results)."""
    t0 = time.perf_counter()
    todo = [(s, e) for s, e in ranges if chunk_name(s, e) not in done]
    written = 0
    stats: dict[str, Any] = {"rep_s": [], "k3_s": 0.0, "k3_reps": 0, "chunk_write_s": []}

    def stop() -> bool:
        return (stop_chunks is not None and written >= stop_chunks) or \
               (stop_s is not None and time.perf_counter() - t0 >= stop_s)

    def note(i: int, total: float, k3: float) -> None:
        stats["rep_s"].append(total)
        if tasks[i][6]:
            stats["k3_s"] += k3
            stats["k3_reps"] += 1

    def finish(s: int, e: int, recs: list[dict[str, Any]]) -> None:
        nonlocal written
        tw = time.perf_counter()
        data = chunk_bytes(stage, s, e, recs)
        nm = chunk_name(s, e)
        write_exclusive(out / "chunks" / nm, data)
        append_ledger(out / "ledger.jsonl", {"chunk": nm, "range": [s, e], "sha256": _sha_bytes(data),
                                             "candidates_sha256": _sha_bytes(canonical([r["candidate"] for r in recs])),
                                             "utc": datetime.now(UTC).isoformat(), "pid": os.getpid()})
        stats["chunk_write_s"].append(time.perf_counter() - tw)
        written += 1

    if workers <= 1:
        for s, e in todo:
            recs = []
            for i in range(s, e):
                rec, total, k3 = rep_task_timed(tasks[i])
                note(i, total, k3)
                recs.append(rec)
                if prog:
                    prog.step()
            finish(s, e, recs)
            if stop():
                return len(todo) == written, stats
        return True, stats
    owner = {i: (s, e) for s, e in todo for i in range(s, e)}
    buf: dict[tuple[int, int], dict[int, dict[str, Any]]] = {r: {} for r in todo}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(_run_one, (stage, i, tasks[i])) for s, e in todo for i in range(s, e)]
        for f in as_completed(futs):
            i, rec, total, k3 = f.result()
            note(i, total, k3)
            r = owner[i]
            buf[r][i] = rec
            pids = list(getattr(pool, "_processes", None) or ())
            if prog:
                prog.step(pids)
            if len(buf[r]) == r[1] - r[0]:
                finish(r[0], r[1], [buf[r][k] for k in range(r[0], r[1])])
                del buf[r]
                worker_resources(prog, pids, prog.done if prog else 0)
                if stop() and written < len(todo):
                    for g in futs:
                        g.cancel()
                    pool.shutdown(wait=True, cancel_futures=True)
                    return False, stats
    return True, stats


def assemble(out: FsPath, ranges: list[tuple[int, int]], done: dict[str, dict[str, Any]],
             candidates: list[int]) -> list[dict[str, Any]]:
    recs: list[dict[str, Any]] = []
    for s, e in ranges:
        nm = chunk_name(s, e)
        data = (out / "chunks" / nm).read_bytes()
        if _sha_bytes(data) != done[nm]["sha256"]:
            raise CheckpointError(f"chunk SHA-256 changed: {nm}")
        recs += json.loads(data)["records"]
    got = [r["candidate"] for r in recs]
    if got != candidates or len(set(got)) != len(got):
        raise CheckpointError("assembled replications do not match the plan (gap, duplicate or order)")
    return recs


# --- small linear algebra -------------------------------------------------------------------------------

def cholesky_strict(a: Sequence[Sequence[float]]) -> list[list[float]] | None:
    """Lower-triangular L with L L^T = A, or None if a pivot is not positive (A not positive definite)."""
    n = len(a)
    low = [[0.0] * n for _ in range(n)]
    for j in range(n):
        s = a[j][j] - sum(low[j][k] ** 2 for k in range(j))
        if not s > 0 or not math.isfinite(s):
            return None
        low[j][j] = math.sqrt(s)
        for i in range(j + 1, n):
            low[i][j] = (a[i][j] - sum(low[i][k] * low[j][k] for k in range(j))) / low[j][j]
    return low


def forward_sub(low: Sequence[Sequence[float]], b: Sequence[float]) -> list[float]:
    u: list[float] = []
    for i, row in enumerate(low):
        u.append((b[i] - sum(row[k] * u[k] for k in range(i))) / row[i])
    return u


def jacobi_eigenvalues(a: Sequence[Sequence[float]], sweeps: int = 100, tol: float = 1e-15) -> list[float]:
    """Eigenvalues of a symmetric matrix by cyclic Jacobi rotations (sorted ascending)."""
    m = [list(map(float, r)) for r in a]
    n = len(m)
    scale = max(sum(x * x for r in m for x in r), 1e-300)
    for _ in range(sweeps):
        off = sum(m[i][j] ** 2 for i in range(n) for j in range(n) if i != j)
        if off <= tol * tol * scale:
            break
        for p in range(n - 1):
            for q in range(p + 1, n):
                if m[p][q] == 0.0:
                    continue
                theta = (m[q][q] - m[p][p]) / (2 * m[p][q])
                t = (1.0 if theta >= 0 else -1.0) / (abs(theta) + math.sqrt(theta * theta + 1))
                c = 1 / math.sqrt(t * t + 1)
                s = t * c
                for k in range(n):
                    mkp, mkq = m[k][p], m[k][q]
                    m[k][p], m[k][q] = c * mkp - s * mkq, s * mkp + c * mkq
                for k in range(n):
                    mpk, mqk = m[p][k], m[q][k]
                    m[p][k], m[q][k] = c * mpk - s * mqk, s * mpk + c * mqk
    return sorted(m[i][i] for i in range(n))


def shrinkage_covariance(cols: Sequence[Sequence[float]]) -> dict[str, Any]:
    """Schaefer-Strimmer shrinkage of the sample covariance towards its diagonal (doc 5.2.1)."""
    k, n = len(cols), len(cols[0])
    ms = [sum(c) / n for c in cols]
    dev = [[x - m for x in c] for c, m in zip(cols, ms)]
    s = [[0.0] * k for _ in range(k)]
    num = den = 0.0
    for i in range(k):
        for j in range(i, k):
            w = [a * b for a, b in zip(dev[i], dev[j])]
            wbar = sum(w) / n
            sij = sum(w) / (n - 1)
            s[i][j] = s[j][i] = sij
            if i != j:
                var = n / (n - 1) ** 3 * sum((x - wbar) ** 2 for x in w)
                num += 2 * var
                den += 2 * sij * sij
    lam_raw = num / den if den > 0 else 1.0
    lam = min(1.0, max(0.0, lam_raw))
    shr = [[s[i][j] if i == j else (1 - lam) * s[i][j] for j in range(k)] for i in range(k)]
    return {"sample": s, "shrunk": shr, "lambda": lam, "lambda_raw": lam_raw, "clipped": lam != lam_raw}


def matrix_checks(a: Sequence[Sequence[float]], cond_max: float) -> dict[str, Any]:
    """Symmetry, variances, eigenvalues, condition number and Cholesky of a covariance matrix (E-3)."""
    k = len(a)
    asym = max(abs(a[i][j] - a[j][i]) for i in range(k) for j in range(k))
    ev = jacobi_eigenvalues(a)
    lo, hi = ev[0], ev[-1]
    cond = hi / lo if lo > 0 else math.inf
    chol = cholesky_strict(a) is not None
    var_pos = all(a[i][i] > 0 for i in range(k))
    res = {"symmetric": asym == 0.0, "max_asymmetry": asym, "variances_positive": var_pos,
           "eigen_min": lo, "eigen_max": hi, "condition_number": cond if math.isfinite(cond) else None,
           "condition_ok": math.isfinite(cond) and cond <= cond_max, "positive_definite": lo > 0 and chol,
           "cholesky": chol}
    res["passed"] = res["symmetric"] and var_pos and res["positive_definite"] and res["condition_ok"]
    fail = [n for n in ("symmetric", "variances_positive", "positive_definite", "condition_ok") if not res[n]]
    res["failures"] = fail
    return res


# --- cell data ------------------------------------------------------------------------------------------

def bit_cols(masks: Sequence[int], k: int) -> list[list[int]]:
    return [[(m >> i) & 1 for m in masks] for i in range(k)]


def pi_cols(recs: Sequence[dict[str, Any]], k: int) -> list[list[float]]:
    return [[r["pi"][i] for r in recs] for i in range(k)]


def d_cols(I: list[list[int]], recs: Sequence[dict[str, Any]], ref: dict[str, Any] | None) -> list[list[float]]:
    """d = I - pi per cell and replication; pi is the per-replication theory value or the T empirical rate."""
    k = len(I)
    if ref is not None and ref["rule"] == "empirical":
        e = ref["empirical_pi"]
        return [[x - e[i] for x in I[i]] for i in range(k)]
    p = pi_cols(recs, k)
    return [[x - y for x, y in zip(I[i], p[i])] for i in range(k)]


def extra_var(ref: dict[str, Any] | None, k: int) -> list[float]:
    if ref is None or ref["rule"] != "empirical":
        return [0.0] * k
    n = ref["empirical_n"]
    return [q * (1 - q) / n for q in ref["empirical_pi"]]


def _colmean(c: Sequence[float]) -> float:
    return sum(c) / len(c)


def _colsd(c: Sequence[float]) -> float:
    m = _colmean(c)
    return math.sqrt(sum((x - m) ** 2 for x in c) / (len(c) - 1)) if len(c) > 1 else 0.0


def masks_of(recs: Sequence[dict[str, Any]], item: str) -> list[int]:
    if item == "I":
        return [r["I"] for r in recs]
    if item in BUGS:
        return [r["bugs"][item] for r in recs]
    if item in VBUGS:
        return [r["vbugs"][item] for r in recs]
    return [r["kappa"][item] for r in recs]                       # E(kappa): key is the kappa text


# --- T: reference, effects ------------------------------------------------------------------------------

def rb_test(d: Sequence[Sequence[float]], names: Sequence[str], margins: Sequence[float]) -> dict[str, Any]:
    """R-B: per-cell non-equivalence test H0 |mu| <= m (one-sided p), Holm over the cells; theory adopted iff no
    cell is rejected. Absence of a significant refutation only, never equivalence."""
    tests: dict[str, Any] = {}
    for nm, col, m in zip(names, d, margins):
        n = len(col)
        est, se = _colmean(col), _colsd(col) / math.sqrt(n)
        z = (abs(est) - m) / se if se > 0 else (math.inf if abs(est) > m else -math.inf)
        tests[nm] = {"estimate": est, "se": se, "margin": m, "z": z, "p": 1 - _ND.cdf(z) if math.isfinite(z) else
                     (0.0 if z > 0 else 1.0)}
    adj = holm({k: v["p"] for k, v in tests.items()})
    for k in tests:
        tests[k]["p_holm"] = adj[k]
    rej = sorted(k for k in tests if tests[k]["p_holm"] < 0.05)
    return {"tests": tests, "rejected": rej, "adopt_theory": not rej,
            "meaning": "no significant refutation (R-B); this is not a demonstration of equivalence"}


def tost_cells(d: Sequence[Sequence[float]], names: Sequence[str], margins: Sequence[float]) -> dict[str, Any]:
    tests = {nm: tost(col, m) for nm, col, m in zip(names, d, margins)}
    adj = holm({k: v["p_tost"] for k, v in tests.items()})
    for k in tests:
        tests[k]["p_holm"] = adj[k]
    return {"tests": tests, "equivalent": sorted(k for k in tests if tests[k]["p_holm"] < 0.05),
            "role": "descriptive only (low joint power; not used for adoption)"}


def shift_of(item_cols: list[list[int]], base_cols: list[list[int]]) -> tuple[float, int]:
    s = [_colmean(a) - _colmean(b) for a, b in zip(item_cols, base_cols)]
    i = max(range(len(s)), key=lambda c: (abs(s[c]), -c))
    return abs(s[i]), i


def analyse_T(recs: Sequence[dict[str, Any]], cfg: F3Config) -> dict[str, Any]:
    keys = cell_keys(cfg)
    names, k = [key_name(x) for x in keys], len(keys)
    margins = [cfg.margin(x[3]) for x in keys]
    I = bit_cols(masks_of(recs, "I"), k)
    d = d_cols(I, recs, None)
    pis = pi_cols(recs, k)
    cells = {nm: {"rate": _colmean(I[i]), "predicted": _colmean(pis[i]), "d_mean": _colmean(d[i]),
                  "d_se": _colsd(d[i]) / math.sqrt(len(recs)), "wilson95": wilson(sum(I[i]), len(recs))}
             for i, nm in enumerate(names)}
    rb = rb_test(d, names, margins)
    effects: dict[str, Any] = {}
    for b in list(BUGS) + list(VBUGS):
        s, c = shift_of(bit_cols(masks_of(recs, b), k), I)
        cls = "negative_control" if b == "VB2" else ("primary" if s >= cfg.primary_shift else "secondary")
        effects[b] = {"shift_T": s, "cell": names[c], "class": cls, "set": "D" if b in BUGS else "V"}
    grid = {f"{kp:g}": shift_of(bit_cols(masks_of(recs, f"{kp:g}"), k), I)[0] for kp in cfg.kappa_grid}
    e_sel: dict[str, Any] = {}
    for dl in cfg.e_deltas:
        best = min(cfg.kappa_grid, key=lambda kp: (abs(grid[f"{kp:g}"] - dl), -kp))
        e_sel[f"E{dl:g}"] = {"delta": dl, "kappa": best, "shift_T": grid[f"{best:g}"],
                             "class": "primary" if dl >= cfg.primary_shift else "secondary", "set": "V"}
    largest = str(cfg.windows[-1])
    ind = {f"n{n}": serial_dependence([r["m"][str(n)] for r in recs]) for n in cfg.windows} if len(recs) > 12 \
        else "too few replications"
    return {"replications": len(recs), "cells": cells, "F3-H1_R-B": rb, "TOST_descriptive": tost_cells(d, names, margins),
            "largest_window_cells": {nm: cells[nm]["d_mean"] for nm in names if nm.startswith(f"n{largest}.")},
            "effects": effects, "E_grid_shift_T": grid, "E": e_sel, "independence": ind,
            "empirical_pi": [_colmean(c) for c in I]}


# --- criteria and the Gaussian study model --------------------------------------------------------------

def crit_flags(v: Sequence[float], cal: dict[str, Any]) -> dict[str, bool]:
    se = cal["se_study"]
    mz = max(abs(x) / s if s > 0 else 0.0 for x, s in zip(v, se))
    out = {"bonferroni": mz > cal["bonferroni_z"], "maxz": mz > cal["maxz_c"], "bmz": mz > cal["bmz_c"]}
    t2 = cal["t2"]
    if t2["eligible"]:
        u = forward_sub(t2["chol_study"], v)
        out["t2"] = sum(x * x for x in u) > t2["c_T"]
    else:
        out["t2"] = False
    return out


def mvn_eval_task(args: tuple) -> dict[str, Any]:
    """Simulate `draws` study mean vectors ~ N(mean, cov / S); count the alarms of every candidate."""
    name, mean_v, cov, study, draws, seed, cal = args
    low = cholesky_psd([[c / study for c in row] for row in cov])
    k = len(mean_v)
    rng = random.Random(seed)
    flags = {c: 0 for c in CANDIDATES}
    for _ in range(draws):
        z = [rng.gauss(0.0, 1.0) for _ in range(k)]
        v = [mean_v[i] + sum(low[i][j] * z[j] for j in range(i + 1)) for i in range(k)]
        for c, hit in crit_flags(v, cal).items():
            flags[c] += hit
    return {"scenario": name, "draws": draws, "flags": flags}


def far_summary(flags: int, draws: int) -> dict[str, Any]:
    p = flags / draws
    lo, up = wilson(flags, draws, Z95)
    return {"estimate": p, "wilson_upper": up, "wilson_lower": lo,
            "operating_target_met": p <= 0.05 and up <= 0.07, "strict_target_met": up <= 0.05}


def power_summary(flags: int, draws: int) -> dict[str, Any]:
    p = flags / draws
    lo, up = wilson(flags, draws, Z95)
    return {"estimate": p, "wilson_lower": lo, "wilson_upper": up, "target_met": p >= 0.8 and lo >= 0.8}


def _maxz_task(args: tuple) -> list[float]:
    cov, study, extra, se, draws, seed = args
    low = cholesky_psd([[c / study + (extra[i] if i == j else 0.0) for j, c in enumerate(row)] for i, row in enumerate(cov)])
    k = len(se)
    rng = random.Random(seed)
    out = []
    for _ in range(draws):
        z = [rng.gauss(0.0, 1.0) for _ in range(k)]
        v = [sum(low[i][j] * z[j] for j in range(i + 1)) for i in range(k)]
        out.append(max(abs(x) / s if s > 0 else 0.0 for x, s in zip(v, se)))
    return out


def _boot_task(args: tuple) -> list[float]:
    """One block of resamples: S centred replications drawn with replacement; statistic 'maxz' or 't2'."""
    centred, study, count, seed, kind, se, chol = args
    n, k = len(centred[0]), len(centred)
    rng = random.Random(seed)
    out = []
    for _ in range(count):
        acc = [0.0] * k
        for _ in range(study):
            r = rng.randrange(n)
            for c in range(k):
                acc[c] += centred[c][r]
        v = [a / study for a in acc]
        if kind == "maxz":
            out.append(max(abs(x) / s if s > 0 else 0.0 for x, s in zip(v, se)))
        else:
            u = forward_sub(chol, v)
            out.append(sum(x * x for x in u))
    return out


def _q95(v: Sequence[float]) -> float:
    s = sorted(v)
    return s[min(len(s) - 1, math.ceil(0.95 * len(s)) - 1)]


def analyse_D1(recs: Sequence[dict[str, Any]], cfg: F3Config, ref: dict[str, Any], ss: dict[str, Any],
               workers: int) -> dict[str, Any]:
    keys = cell_keys(cfg)
    names, k = [key_name(x) for x in keys], len(keys)
    S, nb = cfg.study_reps, cfg.boot_resamples // cfg.boot_block
    I = bit_cols(masks_of(recs, "I"), k)
    d = d_cols(I, recs, ref)
    extra = extra_var(ref, k)
    cov = covariance(d)
    se = [math.sqrt(max(cov[i][i], 0.0) / S + extra[i]) for i in range(k)]
    cal: dict[str, Any] = {"names": names, "se_study": se, "extra_var": extra, "study_reps": S,
                           "bonferroni_z": _ND.inv_cdf(1 - 0.025 / k)}
    mz = _maxz_task((cov, S, extra, se, cfg.mvn_draws, ss["mvn.cal"]["seed"]))
    cal["maxz_c"] = _q95(mz)
    ms = [_colmean(c) for c in d]
    centred = [[x - m for x in c] for c, m in zip(d, ms)]
    jobs = [(centred, S, cfg.boot_block, ss[f"bmz.b{i}"]["seed"], "maxz", se, None) for i in range(nb)]
    cal["bmz_c"] = _q95([x for blk in _map(_boot_task, jobs, workers) for x in blk])
    sh = shrinkage_covariance(d)
    chk = matrix_checks(sh["shrunk"], cfg.cond_max)
    raw = matrix_checks(sh["sample"], cfg.cond_max)
    t2: dict[str, Any] = {"lambda": sh["lambda"], "lambda_raw": sh["lambda_raw"], "lambda_clipped": sh["clipped"],
                          "checks_shrunk": chk, "checks_sample": raw, "eligible": False}
    if chk["passed"]:
        study_cov = [[sh["shrunk"][i][j] / S + (extra[i] if i == j else 0.0) for j in range(k)] for i in range(k)]
        chol = cholesky_strict(study_cov)
        if chol is None:
            t2["failure"] = "study covariance not positive definite after adding the reference variance"
        else:
            jobs = [(centred, S, cfg.boot_block, ss[f"t2.b{i}"]["seed"], "t2", se, chol) for i in range(nb)]
            t2.update({"eligible": True, "chol_study": chol, "shrunk": sh["shrunk"],
                       "c_T": _q95([x for blk in _map(_boot_task, jobs, workers) for x in blk]),
                       "chi2_48_q95_reference": 65.17 if k == 48 else None})
            half: dict[str, Any] = {}
            for h in (0, 1):
                sub = [[c[r] for r in range(len(c)) if r % 2 == h] for c in d]
                shh = shrinkage_covariance(sub)
                hc = cholesky_strict([[shh["shrunk"][i][j] / S + (extra[i] if i == j else 0.0) for j in range(k)]
                                      for i in range(k)])
                hm = [_colmean(c) for c in sub]
                hcen = [[x - m for x in c] for c, m in zip(sub, hm)]
                if hc is None:
                    half[str(h)] = {"lambda": shh["lambda"], "c_T": None}
                    continue
                jobs = [(hcen, S, cfg.boot_block, ss[f"t2h{h}.b{i}"]["seed"], "t2", se, hc) for i in range(nb)]
                half[str(h)] = {"lambda": shh["lambda"],
                                "c_T": _q95([x for blk in _map(_boot_task, jobs, workers) for x in blk])}
            t2["half_split_report_only"] = half
    else:
        t2["failure"] = f"numerical checks failed: {chk['failures']} (not repaired; T^2 candidate not eligible)"
    cal["t2"] = t2
    ev = jacobi_eigenvalues([[cov[i][j] / math.sqrt(cov[i][i] * cov[j][j]) if cov[i][i] > 0 and cov[j][j] > 0
                              else float(i == j) for j in range(k)] for i in range(k)])
    cal["effective_tests_report_only"] = sum(ev) ** 2 / sum(x * x for x in ev)
    cal["covariance_D1"] = cov
    return cal


def h4_shifts(cfg: F3Config, seed: int) -> dict[str, list[float]]:
    keys = cell_keys(cfg)
    m = [cfg.margin(x[3]) for x in keys]
    largest = str(cfg.windows[-1])
    tail = [m[i] if x[0] == largest and ((x[1] == "h1" and x[4] == "reject") or (x[1] == "fut" and x[4] == "opposite"))
            else 0.0 for i, x in enumerate(keys)]
    rng = random.Random(seed)
    return {"h4.all": m, "h4.tail": tail, "h4.sign": [v if rng.random() < 0.5 else -v for v in m]}


def scenario_inputs(recs: Sequence[dict[str, Any]], cfg: F3Config, ref: dict[str, Any], items: Sequence[str],
                    ss: dict[str, Any]) -> dict[str, tuple[list[float], list[list[float]]]]:
    """Mean vector and per-replication covariance of d for the correct implementation, the H4 patterns and each
    error item (an error item's own indicators against the same reference)."""
    k = len(cell_keys(cfg))
    I = bit_cols(masks_of(recs, "I"), k)
    d = d_cols(I, recs, ref)
    cov = covariance(d)
    mu = [_colmean(c) for c in d]
    out = {"correct": (mu, cov)}
    for nm, sh in h4_shifts(cfg, ss["h4.sign"]["seed"]).items():
        out[nm] = ([a + b for a, b in zip(mu, sh)], cov)
    for it in items:
        bd = d_cols(bit_cols(masks_of(recs, key_mask(it, ref)), k), recs, ref)
        out[it] = ([_colmean(c) for c in bd], covariance(bd))
    return out


def key_mask(item: str, ref: dict[str, Any]) -> str:
    """Record key of an error item; E(delta) maps to its kappa fixed in T."""
    if item.startswith("E"):
        return f"{ref['E'][item]['kappa']:g}"
    return item


def run_scenarios(inputs: dict[str, tuple], cfg: F3Config, ss: dict[str, Any], cal: dict[str, Any],
                  workers: int) -> dict[str, dict[str, int]]:
    jobs = [(nm, mu, cov, cfg.study_reps, cfg.mvn_draws, ss[f"mvn.{nm}"]["seed"], cal) for nm, (mu, cov) in inputs.items()]
    return {r["scenario"]: r["flags"] for r in _map(mvn_eval_task, jobs, workers)}


def analyse_D2(recs: Sequence[dict[str, Any]], cfg: F3Config, ref: dict[str, Any], cal: dict[str, Any],
               ss: dict[str, Any], workers: int) -> dict[str, Any]:
    inputs = scenario_inputs(recs, cfg, ref, list(BUGS), ss)
    flags = run_scenarios(inputs, cfg, ss, cal, workers)
    D = cfg.mvn_draws
    primary = [b for b in BUGS if ref["effects"][b]["class"] == "primary"]
    res: dict[str, Any] = {}
    for c in CANDIDATES:
        far = far_summary(flags["correct"][c], D)
        h4 = {p: far_summary(flags[p][c], D) for p in ("h4.all", "h4.tail", "h4.sign")}
        pw = {b: power_summary(flags[b][c], D) for b in BUGS}
        ok = far["operating_target_met"] and all(x["wilson_upper"] <= 0.07 for x in h4.values()) \
            and (c != "t2" or cal["t2"]["eligible"])
        res[c] = {"far": far, "h4": h4, "power": pw, "eligible": ok,
                  "score": min((pw[b]["wilson_lower"] for b in primary), default=0.0)}
    elig = [c for c in CANDIDATES if res[c]["eligible"]]
    sel = max(elig, key=lambda c: (res[c]["score"], -CANDIDATES.index(c))) if elig else None
    return {"replications": len(recs), "candidates": res, "eligible": elig, "selected": sel,
            "primary_D_errors": primary, "label": "development estimates (selection only, not final results)"}


# --- V: final evaluation with the uncertainty of the mean vector ----------------------------------------

_UNC: dict[str, Any] = {}


def _unc_init(data: dict[str, Any]) -> None:
    _UNC.clear()
    _UNC.update(data)


def _unc_task(args: tuple) -> dict[str, list[float]]:
    """Alarm rates of the selected criterion for each scenario after re-estimating the mean vectors on one
    resample of the replications (covariance and study draws fixed)."""
    r_seed, = args
    D = _UNC
    n, k = D["n"], D["k"]
    rng = random.Random(r_seed)
    w = [0] * n
    for _ in range(n):
        w[rng.randrange(n)] += 1
    if D["empirical"] is not None:
        pim = D["empirical"]
    else:
        pim = [sum(wi * pv for wi, pv in zip(w, col)) / n for col in D["pi"]]
    out: dict[str, list[float]] = {}
    for sc, info in D["scenarios"].items():
        mu = [sum(w[r] for r in info["ones"][c]) / n - pim[c] + info["shift"][c] for c in range(k)]
        hits = 0
        for lz in D["lz"][info["cov"]]:
            v = [a + b for a, b in zip(mu, lz)]
            hits += crit_flags(v, D["cal"])[D["crit"]]
        out[sc] = [hits / len(D["lz"][info["cov"]])]
    return out


def uncertainty(recs: Sequence[dict[str, Any]], cfg: F3Config, ref: dict[str, Any], cal: dict[str, Any],
                crit: str, scen: dict[str, str], inputs: dict[str, tuple], ss: dict[str, Any],
                workers: int, resamples: int | None = None) -> dict[str, list[float]]:
    """R resamples of the V replications; per scenario the alarm rate of `crit` (scen: name -> record item)."""
    k = len(cell_keys(cfg))
    rng = random.Random(ss["unc.draws"]["seed"])
    zs = [[rng.gauss(0.0, 1.0) for _ in range(k)] for _ in range(cfg.unc_draws)]
    lz: dict[str, list[list[float]]] = {}
    shifts = h4_shifts(cfg, ss["h4.sign"]["seed"])
    data_sc: dict[str, Any] = {}
    for sc, item in scen.items():
        _, cov = inputs[sc]
        if sc not in lz:
            low = cholesky_psd([[c / cfg.study_reps for c in row] for row in cov])
            lz[sc] = [[sum(low[i][j] * z[j] for j in range(i + 1)) for i in range(k)] for z in zs]
        masks = masks_of(recs, key_mask(item, ref))
        ones = [[r for r, m in enumerate(masks) if (m >> c) & 1] for c in range(k)]
        data_sc[sc] = {"ones": ones, "cov": sc, "shift": shifts.get(sc, [0.0] * k)}
    data = {"n": len(recs), "k": k, "pi": None if ref["rule"] == "empirical" else pi_cols(recs, k),
            "empirical": ref["empirical_pi"] if ref["rule"] == "empirical" else None,
            "scenarios": data_sc, "lz": lz, "cal": cal, "crit": crit}
    seeds = [(ss[f"unc.r{r}"]["seed"],) for r in range(resamples or cfg.unc_resamples)]
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers, initializer=_unc_init, initargs=(data,)) as pool:
            parts = list(pool.map(_unc_task, seeds))
    else:
        _unc_init(data)
        parts = [_unc_task(s) for s in seeds]
    return {sc: [p[sc][0] for p in parts] for sc in scen}


def _q(v: Sequence[float], q: float) -> float:
    s = sorted(v)
    return s[min(len(s) - 1, max(0, math.ceil(q * len(s)) - 1))]


def analyse_V(recs: Sequence[dict[str, Any]], cfg: F3Config, ref: dict[str, Any], cal: dict[str, Any],
              sel: dict[str, Any], ss: dict[str, Any], workers: int, crit: str | None = None) -> dict[str, Any]:
    crit = crit or sel["selected"]
    eff = ref["effects"] | ref["E"]
    items = list(BUGS) + list(VBUGS) + list(ref["E"])
    inputs = scenario_inputs(recs, cfg, ref, items, ss)
    flags = run_scenarios(inputs, cfg, ss, cal, workers)
    D = cfg.mvn_draws
    primary = [it for it in items if eff[it]["class"] == "primary"]
    scen = {"correct": "I"} | {it: it for it in primary}
    unc = uncertainty(recs, cfg, ref, cal, crit, scen, inputs, ss, workers)
    far = far_summary(flags["correct"][crit], D)
    far["resample_q95"] = _q(unc["correct"], 0.95)
    far["upper"] = max(far["wilson_upper"], far["resample_q95"])
    h2 = {"far": far, "operating_met": far["estimate"] <= 0.05 and far["upper"] <= 0.07,
          "strict_met": far["upper"] <= 0.05, "note": "operating met does not show FAR <= 0.05"}
    h3_items = {}
    for it in primary:
        pw = power_summary(flags[it][crit], D)
        pw["resample_q05"] = _q(unc[it], 0.05)
        pw["lower"] = min(pw["wilson_lower"], pw["resample_q05"])
        pw["met"] = pw["estimate"] >= 0.8 and pw["lower"] >= 0.8
        h3_items[it] = pw
    h3 = {"items": h3_items, "met": bool(h3_items) and all(x["met"] for x in h3_items.values()),
          "note": "an empty primary set does not meet F3-H3"}
    secondary = {it: power_summary(flags[it][crit], D) for it in items if eff[it]["class"] == "secondary"}
    neg = {it: power_summary(flags[it][crit], D) for it in items if eff[it]["class"] == "negative_control"}
    h4 = {p: far_summary(flags[p][crit], D) for p in ("h4.all", "h4.tail", "h4.sign")}
    h5 = {c: {"far": far_summary(flags["correct"][c], D),
              "power": {it: power_summary(flags[it][c], D) for it in items}} for c in CANDIDATES}
    k = len(cell_keys(cfg))
    shifts = {it: shift_of(bit_cols(masks_of(recs, key_mask(it, ref)), k), bit_cols(masks_of(recs, "I"), k))[0]
              for it in items}
    return {"replications": len(recs), "criterion": crit, "F3-H2": h2, "F3-H3": h3,
            "primary_result": h2["operating_met"] and h3["met"], "secondary_descriptive": secondary,
            "negative_control": neg, "F3-H4_report_only": h4, "F3-H5_descriptive": h5,
            "shift_V_report_only": shifts, "uncertainty_resamples": cfg.unc_resamples}


def bench_unc_compare(recs: Sequence[dict[str, Any]], cfg: F3Config, ref: dict[str, Any], cal: dict[str, Any],
                      crit: str, ss: dict[str, Any], workers: int, timing: dict[str, float]) -> dict[str, Any]:
    """Bench only (E-5): the resample bounds with R = 200 and R = 400 (the first 200 seeds are shared), timed."""
    eff = ref["effects"] | ref["E"]
    items = list(BUGS) + list(VBUGS) + list(ref["E"])
    primary = [it for it in items if eff[it]["class"] == "primary"]
    inputs = scenario_inputs(recs, cfg, ref, items, ss)
    scen = {"correct": "I"} | {it: it for it in primary}
    out: dict[str, Any] = {}
    for r in (cfg.unc_resamples, cfg.bench_unc_compare):
        tb = time.perf_counter()
        u = uncertainty(recs, cfg, ref, cal, crit, scen, inputs, ss, workers, resamples=r)
        timing[f"bench_unc_R{r}_s"] = time.perf_counter() - tb
        out[f"R{r}"] = {"far_q95": _q(u["correct"], 0.95), "power_q05": {it: _q(u[it], 0.05) for it in primary}}
    return out | {"criterion": crit, "note": "bench replications; timing and agreement of the two R only"}


def cross_stage(recs: Sequence[dict[str, Any]], ref: dict[str, Any], cfg: F3Config) -> dict[str, Any]:
    """Correlation of this stage's mean with T's mean for the same candidate index (diagnostic only)."""
    tm = ref.get("m_by_candidate", {})
    n0 = str(cfg.windows[0])
    pairs = [(r["m"][n0], tm[str(r["candidate"])]) for r in recs if str(r["candidate"]) in tm]
    if len(pairs) < 3:
        return {"pairs": len(pairs)}
    a, b = [p[0] for p in pairs], [p[1] for p in pairs]
    ma, mb = _colmean(a), _colmean(b)
    num = sum((x - ma) * (y - mb) for x, y in pairs)
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    return {"pairs": len(pairs), "rho": num / den if den > 0 else 0.0, "bound_2_over_sqrt_n": 2 / math.sqrt(len(pairs))}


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


INPUTS = {"T": (), "D1": ("reference", "effects"), "D2": ("reference", "effects", "calibration"),
          "V": ("reference", "effects", "calibration", "selection"), "bench": ()}


def load_inputs(args: argparse.Namespace) -> tuple[dict[str, Any], dict[str, str]]:
    """Stage input files: every one must carry this PRESPEC SHA and the right producing stage; the chain of
    SHAs (calibration -> reference, selection -> calibration and reference) must hold."""
    files: dict[str, Any] = {}
    shas: dict[str, str] = {}
    want = {"reference": "T", "effects": "T", "calibration": "D1", "selection": "D2"}
    for nm in INPUTS[args.stage]:
        p = getattr(args, nm)
        if p is None:
            raise SystemExit(f"stage {args.stage} needs --{nm}")
        obj = json.loads(p.read_text(encoding="utf-8"))
        if obj.get("prespec_sha256") != prespec_sha256() or obj.get("stage") != want[nm] or obj.get("kind") != nm:
            raise SystemExit(f"--{nm} is not a {want[nm]} {nm} file of this pre-specification")
        files[nm], shas[nm] = obj, sha256_file(p)
    if "effects" in files and files["effects"].get("reference_sha256") != shas["reference"]:
        raise SystemExit("effects file does not belong to the reference file")
    if "calibration" in files and files["calibration"].get("reference_sha256") != shas["reference"]:
        raise SystemExit("calibration file does not belong to the reference file")
    if "selection" in files and (files["selection"].get("calibration_sha256") != shas["calibration"]
                                 or files["selection"].get("reference_sha256") != shas["reference"]):
        raise SystemExit("selection file does not belong to the calibration / reference files")
    return files, shas


def stage_flags(stage: str, i: int, cfg: F3Config, files: dict[str, Any]) -> tuple:
    vb = stage in ("T", "V", "bench")
    if stage in ("T", "bench"):
        kappas = cfg.kappa_grid
    elif stage == "V":
        kappas = tuple(sorted({e["kappa"] for e in files["effects"]["E"].values()}))
    else:
        kappas = ()
    return vb, kappas, i < cfg.k3_for(stage), i < cfg.engine_reps


def header_for(args: argparse.Namespace, cfg: F3Config, plan_sha: str, shas: dict[str, str], n: int) -> dict[str, Any]:
    return {"schema": SCHEMA, "evidence": EVIDENCE, "stage": args.stage, "reps": n, "chunk": cfg.chunk_for(args.stage),
            "prespec_sha256": prespec_sha256(), "prespec_status": PRESPEC["status"], "seed_plan_sha256": plan_sha,
            "inputs_sha256": shas, "config": PRESPEC["config"],
            "git": {"commit": _git(["rev-parse", "HEAD"]), "uncommitted_changes": bool(_git(["status", "--porcelain"]))}}


def run(args: argparse.Namespace) -> int:
    t0 = time.perf_counter()
    cfg = F3_CONFIG
    out: FsPath = args.out
    diag_root = args.dc_root.parent
    for protected in (args.da_root, args.stage1, args.dc_root, diag_root):
        if _inside(out, protected):
            raise SystemExit(f"refusing to write inside {protected}")
    n = args.reps if args.reps is not None else PLANNED_REPS[args.stage]
    if n > PLANNED_REPS[args.stage] or n < 1:
        raise SystemExit(f"--reps must be 1..{PLANNED_REPS[args.stage]} for {args.stage}")
    if args.stage in MAIN_STAGES:
        if PRESPEC["status"] != "frozen":
            raise SystemExit("the pre-specification is a draft: only the bench stage may run (E-4)")
        if args.prespec_sha != prespec_sha256():
            raise SystemExit("--prespec-sha does not match the frozen pre-specification")
    prog_p: FsPath | None = args.progress
    if prog_p is not None:
        for parent in (out, args.da_root, args.stage1, args.dc_root, diag_root):
            if _inside(prog_p, parent):
                raise SystemExit(f"refusing to write the progress log inside {parent}")
        if prog_p.exists() or not prog_p.parent.is_dir():
            raise SystemExit(f"the progress log must be a new file in an existing directory: {prog_p}")
    files, shas = load_inputs(args)
    if args.stage == "V" and files["selection"].get("selected") is None:
        print(json.dumps({"error": "D2 selected no criterion: V is not run (stop rule)"}), file=sys.stderr)
        return 4
    prior, f2_sha = prior_seed_sets(args.stage1, diag_root)
    if f2_sha != F2_PLAN_SHA256:
        raise SystemExit(f"the F2 seed plan differs from the reserved one ({f2_sha[:16]}...): F2 seeds cannot be excluded")
    plan = seed_plan(cfg, prior, PLANNED_REPS)
    mine = plan["stages"][args.stage]
    ss = mine["stage_seeds"]
    timing: dict[str, float] = {"seed_plan_s": time.perf_counter() - t0}
    header = json.loads(json.dumps(header_for(args, cfg, plan["sha256"], shas, n)))   # as stored (tuples -> lists)
    ranges = chunk_ranges(n, cfg.chunk_for(args.stage))
    if args.resume:
        if not (out / "run_header.json").exists():
            raise SystemExit(f"nothing to resume in {out}")
        old = json.loads((out / "run_header.json").read_text(encoding="utf-8"))
        diff = sorted(x for x in set(old) | set(header) if x != "created_utc" and old.get(x) != header.get(x))
        if diff:
            raise CheckpointError(f"run header differs on resume: {diff}")
        if (out / "manifest.json").exists():
            raise SystemExit("this run is complete; nothing to resume")
    else:
        if out.exists():
            raise SystemExit(f"refusing to use an existing directory: {out}")
        out.mkdir(parents=True)
        (out / "chunks").mkdir()
        write_exclusive(out / "run_header.json", json.dumps(header | {"created_utc": datetime.now(UTC).isoformat()},
                                                            sort_keys=True, indent=1).encode())
    accepted = mine["accepted"][:n]
    tasks = [(args.stage, j, rs, cfg, *stage_flags(args.stage, i, cfg, files)) for i, (j, rs) in enumerate(accepted)]
    tv = time.perf_counter()
    done = verify_checkpoint(out, ranges)
    timing["checkpoint_verify_s"] = time.perf_counter() - tv
    spot = None
    if done:
        ts = time.perf_counter()
        names = sorted(done)
        pick = names[derived_seed(len(read_ledger(out / "ledger.jsonl")), "F3", "spot") % len(names)]
        s, e = done[pick]["range"]
        again = chunk_bytes(args.stage, s, e, _map(rep_task, [tasks[i] for i in range(s, e)], args.workers))
        if again != (out / "chunks" / pick).read_bytes():
            raise CheckpointError(f"spot recomputation of {pick} differs from the stored chunk")
        spot = pick
        timing["resume_spot_recompute_s"] = time.perf_counter() - ts
    prog = Progress(prog_p, args.stage, n, args.workers) if prog_p is not None else None
    if prog:
        prog.done = sum(done[x]["range"][1] - done[x]["range"][0] for x in done)
        prog.phase("replications_start")
    t1 = time.perf_counter()
    complete, st = run_chunks(out, args.stage, tasks, ranges, set(done), args.workers, prog, args.stop_after_chunks,
                              args.stop_after_s)
    timing["replications_s"] = time.perf_counter() - t1
    reps_s = st["rep_s"]
    timing["segment"] = {"replications": len(reps_s), "rep_compute_mean_s": sum(reps_s) / len(reps_s) if reps_s else None,
                         "rep_compute_max_s": max(reps_s, default=None), "k3_reps": st["k3_reps"],
                         "k3_total_s": st["k3_s"], "k3_mean_s": st["k3_s"] / st["k3_reps"] if st["k3_reps"] else None,
                         "chunks_written": len(st["chunk_write_s"]),
                         "chunk_write_mean_s": sum(st["chunk_write_s"]) / len(st["chunk_write_s"]) if st["chunk_write_s"] else None,
                         "chunk_write_max_s": max(st["chunk_write_s"], default=None)}
    seg_p = out / f"segment_{len(list(out.glob('segment_*.json'))):02d}.json"
    write_exclusive(seg_p, json.dumps({"evidence": "SYNTHETIC / NOT_EVIDENCE", "complete": complete, "workers": args.workers,
                                       "spot_check": spot, "timing": timing}, sort_keys=True, indent=1).encode())
    if not complete:
        if prog:
            prog.phase("segment_stopped")
        print(json.dumps({"out": str(out), "stage": args.stage, "complete": False, "spot_check": spot,
                          "chunks_done": len(read_ledger(out / "ledger.jsonl")), "chunks": len(ranges)}, indent=1))
        return 3
    done = verify_checkpoint(out, ranges)
    recs = assemble(out, ranges, done, [j for j, _ in accepted])
    gen_bad = sum(1 for r in recs if not r["generator_identical"])
    k3_bad = sum(1 for r in recs if "k3" in r and not all(r["k3"]))
    eng_bad = sum(len(r["engine_mismatches"]) for r in recs if "engine_mismatches" in r)
    if gen_bad or k3_bad or eng_bad:
        print(json.dumps({"error": "independent reference or engine check differs; no results written",
                          "generator": gen_bad, "k3": k3_bad, "engine": eng_bad}), file=sys.stderr)
        return 2
    if prog:
        prog.phase("analysis_start")
    t2 = time.perf_counter()
    res, stage_files = analyse_stage(args.stage, recs, cfg, files, shas, ss, args.workers, timing)
    timing["analysis_s"] = time.perf_counter() - t2
    if prog:
        prog.phase("analysis_done")
    written = write_results(out, args, recs, res, stage_files, plan, f2_sha, timing, t0, spot)
    if prog:
        prog.phase("written")
    print(json.dumps({"out": str(out), "stage": args.stage, "complete": True, "files": written, "timing": timing},
                     indent=1))
    return 0


def analyse_stage(stage: str, recs: list[dict[str, Any]], cfg: F3Config, files: dict[str, Any], shas: dict[str, str],
                  ss: dict[str, Any], workers: int, timing: dict[str, float]) -> tuple[dict[str, Any], dict[str, Any]]:
    out: dict[str, Any] = {"evidence": EVIDENCE, "stage": stage, "prespec_sha256": prespec_sha256(),
                           "inputs_sha256": shas}
    sf: dict[str, Any] = {}
    common = {"evidence": "SYNTHETIC / NOT_EVIDENCE", "prespec_sha256": prespec_sha256()}
    if stage in ("T", "bench"):
        t = analyse_T(recs, cfg)
        out["T"] = t
        ref = common | {"kind": "reference", "stage": "T", "rule": "theory" if t["F3-H1_R-B"]["adopt_theory"] else "empirical",
                        "rule_meaning": t["F3-H1_R-B"]["meaning"], "rejected_cells": t["F3-H1_R-B"]["rejected"],
                        "empirical_pi": t["empirical_pi"], "empirical_n": len(recs),
                        "effects": t["effects"], "E": t["E"],
                        "m_by_candidate": {str(r["candidate"]): r["m"][str(cfg.windows[0])] for r in recs}}
        if stage == "T":
            sf["reference.json"] = ref
            sf["effects.json"] = common | {"kind": "effects", "stage": "T", "effects": t["effects"], "E": t["E"],
                                           "E_grid_shift_T": t["E_grid_shift_T"]}
            return out, sf
        # bench: run every later analysis on the same replications for timing only (never evidence)
        tb = time.perf_counter()
        cal = analyse_D1(recs, cfg, ref, ss, workers)
        timing["bench_D1_s"] = time.perf_counter() - tb
        tb = time.perf_counter()
        d2 = analyse_D2(recs, cfg, ref, cal, ss, workers)
        timing["bench_D2_s"] = time.perf_counter() - tb
        tb = time.perf_counter()
        v = analyse_V(recs, cfg, ref, cal, d2, ss, workers, crit=d2["selected"] or "maxz")
        timing["bench_V_s"] = time.perf_counter() - tb
        out["unc_compare"] = bench_unc_compare(recs, cfg, ref, cal, v["criterion"], ss, workers, timing)
        out["bench_note"] = "all stages on the same bench replications: timing and code path only, never evidence"
        out["D2_on_bench"] = {"selected": d2["selected"], "eligible": d2["eligible"]}
        out["V_on_bench"] = {"criterion": v["criterion"], "primary_result": v["primary_result"]}
        return out, sf
    ref, eff = files["reference"], files["effects"]
    ref = ref | {"effects": eff["effects"], "E": eff["E"]}
    if stage == "D1":
        cal = analyse_D1(recs, cfg, ref, ss, workers)
        out["D1"] = {k: v for k, v in cal.items() if k not in ("covariance_D1",)} | \
            {"t2": {k: v for k, v in cal["t2"].items() if k not in ("chol_study", "shrunk")}}
        out["cross_stage"] = cross_stage(recs, ref, cfg)
        sf["calibration.json"] = common | {"kind": "calibration", "stage": "D1", "reference_sha256": shas["reference"],
                                           "effects_sha256": shas["effects"]} | cal
        return out, sf
    cal = files["calibration"]
    if stage == "D2":
        d2 = analyse_D2(recs, cfg, ref, cal, ss, workers)
        out["D2"] = d2
        out["cross_stage"] = cross_stage(recs, ref, cfg)
        sf["selection.json"] = common | {"kind": "selection", "stage": "D2", "reference_sha256": shas["reference"],
                                         "calibration_sha256": shas["calibration"], "selected": d2["selected"],
                                         "eligible": d2["eligible"], "label": d2["label"]}
        return out, sf
    v = analyse_V(recs, cfg, ref, cal, files["selection"], ss, workers)
    out["V"] = v
    out["cross_stage"] = cross_stage(recs, ref, cfg)
    out["independence"] = {f"n{n}": serial_dependence([r["m"][str(n)] for r in recs]) for n in cfg.windows} \
        if len(recs) > 12 else "too few replications"
    return out, sf


def write_results(out: FsPath, args: argparse.Namespace, recs: list[dict[str, Any]], res: dict[str, Any],
                  stage_files: dict[str, Any], plan: dict[str, Any], f2_sha: str, timing: dict[str, float],
                  t0: float, spot: str | None) -> list[str]:
    def put(name: str, obj: Any) -> None:
        write_exclusive(out / name, json.dumps(obj, sort_keys=True, indent=1).encode())

    put("f3_records.json", {"evidence": EVIDENCE, "stage": args.stage, "records": recs})
    put("f3.json", res)
    files = ["f3.json", "f3_records.json"]
    for nm, obj in stage_files.items():
        extra = {"reference_sha256": sha256_file(out / "reference.json")} if nm == "effects.json" else {}
        put(nm, obj | {"records_sha256": sha256_file(out / "f3_records.json")} | extra)
        files.append(nm)
    timing["total_s"] = time.perf_counter() - t0
    led = read_ledger(out / "ledger.jsonl")
    manifest = {"schema": SCHEMA, "evidence": EVIDENCE, "stage": args.stage,
                "git": {"commit": _git(["rev-parse", "HEAD"]), "uncommitted_changes": bool(_git(["status", "--porcelain"]))},
                "python": platform.python_version(), "finished_utc": datetime.now(UTC).isoformat(),
                "prespec_sha256": prespec_sha256(), "prespec_status": PRESPEC["status"],
                "seed_check": plan_summary(plan, args.stage) | {"f2_plan_sha256": f2_sha,
                                                                "seed_difference_T_V": seed_difference_structure(plan)},
                "settings": {k: (str(v) if isinstance(v, FsPath) else v) for k, v in sorted(vars(args).items())},
                "checkpoint": {"chunks": len(led), "chunk_size": F3_CONFIG.chunk_for(args.stage), "last_spot_check": spot,
                               "ledger_sha256": sha256_file(out / "ledger.jsonl")},
                "timing": timing}
    put("manifest.json", manifest)
    files.append("manifest.json")
    allf = files + ["run_header.json", "ledger.jsonl"] + [p.name for p in sorted(out.glob("segment_*.json"))] + \
        [f"chunks/{p.name}" for p in sorted((out / "chunks").glob("c*.json"))]
    write_exclusive(out / "SHA256SUMS.txt", "".join(f"{sha256_file(out / f)}  {f}\n" for f in allf).encode())
    return files + ["SHA256SUMS.txt"]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m moneylab.research.v06.f3check", description=EVIDENCE)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prespec")
    r = sub.add_parser("run")
    r.add_argument("--stage", choices=STAGES, required=True)
    r.add_argument("--reps", type=int, default=None)
    r.add_argument("--out", type=FsPath, required=True)
    r.add_argument("--da-root", type=FsPath, required=True)
    r.add_argument("--stage1", type=FsPath, required=True)
    r.add_argument("--dc-root", type=FsPath, required=True)
    r.add_argument("--workers", type=int, default=1)
    for nm in ("reference", "effects", "calibration", "selection", "progress"):
        r.add_argument(f"--{nm}", type=FsPath, default=None)
    r.add_argument("--prespec-sha", default=None)
    r.add_argument("--resume", action="store_true")
    r.add_argument("--stop-after-chunks", type=int, default=None)
    r.add_argument("--stop-after-s", type=float, default=None)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "prespec":
        print(json.dumps({"sha256": prespec_sha256(), "prespec": PRESPEC}, indent=1))
        return 0
    try:
        return run(args)
    except CheckpointError as e:
        print(json.dumps({"error": "checkpoint verification failed; nothing changed", "detail": str(e)}), file=sys.stderr)
        return 5


if __name__ == "__main__":
    sys.exit(main())
