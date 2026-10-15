"""F4: exploratory diagnosis of the F3 FAR rise and of the empty D2 selection. SYNTHETIC / NOT_EVIDENCE.

A separate diagnostic study (docs/research_v06_f4_diag_plan_draft.md). It reads the finished F3 T, D1 and D2
files and never changes them, F3's code, its pre-specification, its seeds or its verdicts: F3 ended by its stop
rule (D2 selected null, no V), H-a0 stays FAIL, F3-H2 and F3-H3 stay untested. F4 makes no new engine
replication; its random numbers are the Gaussian study model, non-parametric study resamples, bootstrap
thresholds and sign patterns, all from the new seed label ("F4", "diag").

Every scenario, statistic and classification boundary is fixed in REGISTRY before the run. Classifications are
"support" / "refute" / "unclear" (plus "descriptive" items); they are exploratory, never statistical verdicts,
and nothing here selects or tunes a criterion. Prechecks X-0a..c gate the interpretation.

Commands (python -m moneylab.research.v06.f4diag ...):
  registry                                   print the scenario registry and its SHA-256
  seedplan --stage1 --dc-root                print the F4 seed plan SHA-256 (reads the seed sources only)
  run --out DIR --f3-root --t-dir --d1-dir --d2-dir --stage1 --dc-root --plan-sha SHA [--workers N]
      [--sensitivity] [--progress FILE]
"""

from __future__ import annotations

import argparse
import json
import math
import platform
import random
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path as FsPath
from statistics import NormalDist
from typing import Any

from moneylab.research.stats import derived_seed
from moneylab.research.v06 import f3check as K
from moneylab.research.v06.b2check import serial_dependence
from moneylab.research.v06.diagnostics import DA_SEED, _map
from moneylab.research.v06.f2check import cell_keys, cholesky_psd, covariance, key_name, wilson

EVIDENCE = ("SYNTHETIC / NOT_EVIDENCE (F4 exploratory diagnosis of F3 on the finished F3 T/D1/D2 files; no engine "
            "replication; F3 PRESPEC, seeds, results and verdicts unchanged; H-a0 stays FAIL; D2 selected null stays)")
SCHEMA = "moneylab.research_v06_f4diag/1"
CANDIDATES = K.CANDIDATES
PLAN_DOC = FsPath(__file__).resolve().parents[4] / "docs" / "research_v06_f4_diag_plan_draft.md"
F3_PRESPEC_SHA256 = "70f135d999f4543e00f2542266e6a08da3a71f6abf1c6651c81ebc37ce5c4a07"
F3_PLAN_SHA256 = "76cd070497c9aa76ce061fa9a6826cc7cbdb3d2cd40e441b7364dcf648d32624"
F4_PLAN_SHA256 = "ae8bc351c0faabebd98397d57cbe1e53ef2687606c6b283c5599a03e36f55abd"  # frozen before P3 (plan document 13); run refuses any other plan
INPUT_FILES = {"T": ("f3_records.json", "reference.json", "effects.json"),
               "D1": ("f3_records.json", "calibration.json"),
               "D2": ("f3_records.json", "f3.json")}
EXPECTED_INPUTS: dict[tuple[str, str], str] | None = {
    ("T", "f3_records.json"): "03ad7188a355bce087bbd6eaa988ebc66f358856a39ee7aa6a3cda21f7fe7a72",
    ("T", "reference.json"): "485fd041e65b53b2846cf2fb2190b1829c11c325447fa443471e2453c67ce538",
    ("T", "effects.json"): "b47aa767f75a42299a73dcab052b50a225c480c446215df437b68f89e68fed6d",
    ("D1", "f3_records.json"): "5b8e5e24790193ececd5c258b022868a59c2dbe790841e6286e4c98fecd5fd73",
    ("D1", "calibration.json"): "783ef804e7d040af486985e473907e3200a769c197a9b41b78bd2e4d06a3818a",
    ("D2", "f3_records.json"): "42dc9ae1d450290dd81bad129a44ae2ccdf450edc5b3fb7aa12b42d920f401c7",
    ("D2", "f3.json"): "8c66fb2786d3ea49a41294668b6fb26c7db2616bbff6c71abb023172b198cf03",
}
_ND = NormalDist()
# chi-square 90 % interval of an SD ratio with 4 degrees of freedom (5 repeats): sqrt(chi2_4(q) / 4)
CHI2_4_SD_RATIO = (math.sqrt(0.710723 / 4), math.sqrt(9.487729 / 4))


@dataclass(frozen=True)
class F4Config:
    mvn_draws: int = 20000
    mvn_block: int = 1000                    # draws per CRN seed block (worker-count invariant)
    np_studies: int = 20000
    np_block: int = 1000
    boot_resamples: int = 2000               # as F3 D1
    boot_block: int = 100
    a2_levels: tuple[int, ...] = (1250, 2500, 5000, 10000, 20000)
    sign_patterns: int = 20
    b3_repeats: int = 5
    z3: float = 3.0                          # Monte Carlo level multiplier (doc 4.1)
    z_gate: float = 4.0                      # prechecks X-0b, X-0c
    delta_mat: float = 0.02                  # provisional practical size (doc 4.1, D-F4-3); exploratory only
    delta_sensitivity: tuple[float, ...] = (0.01, 0.03)
    nominal: float = 0.05
    h4_limit: float = 0.07
    c4_true_far: tuple[float, ...] = (0.040, 0.045, 0.050, 0.055)


F4_CONFIG = F4Config()

_COMMON = {"inputs": "F3 files read only, SHA-256 checked before and after", "random": "F4 seeds, CRN across MVN scenarios"}
REGISTRY: dict[str, dict[str, str]] = {
    "X-0a": {"kind": "precheck", "hypothesis": "none (reproduction)",
             "inputs": "D2 records, reference, effects, calibration, D2 f3.json, F3 D2 stage seeds",
             "statistic": "alarm counts of correct, h4.all, h4.tail, h4.sign x 4 criteria",
             "method": "f3check.scenario_inputs + mvn_eval_task with the F3 seeds",
             "pass": "all 16 counts equal to D2 f3.json"},
    "X-0b": {"kind": "precheck", "hypothesis": "none (Monte Carlo agreement)",
             "inputs": "same as X-0a, F4 CRN draws", "statistic": "FAR difference F4 - F3",
             "method": "CRN MVN", "pass": "|diff| <= z_gate * sqrt(p(1-p)(1/D4 + 1/D3)) for all 16"},
    "X-0c": {"kind": "precheck", "hypothesis": "none (calibration self-consistency)",
             "inputs": "calibration (Sigma_D1)", "statistic": "max-z FAR, mean 0, Sigma_D1",
             "method": "CRN MVN", "pass": "|F - 0.05| <= z_gate * SE"},
    "X-A1": {"kind": "diagnosis", "hypothesis": "A (mean plug-in effect) and the residual",
             "inputs": "D2 records, calibration", "statistic": "F_0 = FAR(mean 0, Sigma_D2); E_A = F_M0 - F_0 (paired)",
             "method": "CRN MVN", "expected": "max-z/bmz F_0 near 0.05, E_A about 0.11-0.12",
             "support": "max-z and bmz: E_A > delta_mat and E_A > z3 SE",
             "refute": "max-z and bmz: E_A <= z3 SE", "unclear": "otherwise or split",
             "residual": "negligible |F_0-0.05| <= z3 SE; material F_0 > 0.05+delta_mat; else unclear; "
                         "bonferroni: present only if F_0 > 0.05 + z3 SE",
             "distinguish": "A total vs residual; not A-1 vs A-2"},
    "X-A2": {"kind": "diagnosis", "hypothesis": "A-2 (dose-response in N)",
             "inputs": "T records (disjoint consecutive subsets), Sigma_D2, calibration",
             "statistic": "mean FAR per level N; strict decrease; Delta_N = F(Nmin) - F(Nmax)",
             "method": "CRN MVN per subset; M2 = mean 0, (1+S/N) Sigma_D2 reported only",
             "expected": "decreasing (max-z about 0.7, 0.4, 0.19, 0.11, 0.08)",
             "support": "per criterion (max-z, bonferroni): strict decrease and Delta_N > delta_mat + z3 SE",
             "refute": "Delta_N <= z3 SE", "unclear": "otherwise; overall needs both criteria to agree",
             "distinguish": "specific to A-2 (only A-2 scales with 1/N)"},
    "X-A3": {"kind": "diagnosis", "hypothesis": "A-3 (shares its source with B-2)",
             "inputs": "D1 records (even/odd halves), Sigma_D2", "statistic": "F_0 with each half's thresholds; "
             "sigma_A3 = |F_0^0 - F_0^1| / 2", "method": "half calibration as analyse_D1 with F4 seeds; CRN MVN",
             "expected": "small for max-z/bmz, possibly large for T^2",
             "support": "sigma_A3 >= delta_mat", "refute": "|diff| <= z3 SE", "unclear": "otherwise (1 d.f.)",
             "distinguish": "not separable from B-2"},
    "X-A4": {"kind": "diagnosis", "hypothesis": "A-1 (+B-4) global bias",
             "inputs": "T records, calibration (shrunk Sigma_D1, c_T)", "statistic": "Q = N_T mu_T' Sigma^-1 mu_T",
             "method": "Cholesky of the study covariance; null 95 % = c_T (CLT), chi2_48 reference",
             "expected": "Q <= c_T", "support": "Q > c_T and Q > chi2 reference",
             "refute": "none (no evidence is not equivalence)", "unclear": "c_T < Q <= chi2 reference",
             "distinguish": "A-1 and B-4 not separable"},
    "X-A5": {"kind": "diagnosis", "hypothesis": "A-1 effect on FAR",
             "inputs": "T records (full mean), Sigma_D2", "statistic": "R_A1 = (F(mu_T) - F_0) - (M2(N_T) - F_0)",
             "method": "CRN MVN (paired between mu_T and M2)", "expected": "R_A1 near 0",
             "support": "max-z: X-A4 support and R_A1 > delta_mat",
             "refute": "max-z: X-A4 no support and |R_A1| <= z3 SE", "unclear": "otherwise",
             "distinguish": "low-medium; upper bound only when A-1 is small"},
    "X-B1": {"kind": "diagnosis", "hypothesis": "B-1 (Gaussian study model)",
             "inputs": "D2 records", "statistic": "Delta_a = F_np,centred - F_0; Delta_b = F_np,raw - F_M0",
             "method": "non-parametric studies of S resampled D2 replications (same indices for a and b)",
             "expected": "small", "support": "max-z or bmz: |Delta| > delta_mat and > z3 SE (a or b)",
             "refute": "all criteria |Delta_a|, |Delta_b| <= z3 SE", "unclear": "otherwise",
             "distinguish": "not separable from pool discreteness (N/S = 2.5)"},
    "X-B2": {"kind": "diagnosis", "hypothesis": "B-2 (shares its source with A-3)",
             "inputs": "D1 and D2 records, calibration", "statistic": "E_Sigma = F_0(Sigma_D2) - F_0(Sigma_D1) "
             "(paired); kurtosis-standardised se ratios, correlation Frobenius, eigenvalues (descriptive)",
             "method": "CRN MVN", "expected": "|E_Sigma| small",
             "support": "|E_Sigma| > delta_mat and > z3 SE", "refute": "|E_Sigma| <= z3 SE", "unclear": "otherwise",
             "distinguish": "not separable from A-3"},
    "X-B3": {"kind": "diagnosis", "hypothesis": "B-3 (quantile Monte Carlo error)",
             "inputs": "D1 centred pool, Sigma_D2", "statistic": "SD of F_0 over repeated bmz / T^2 thresholds "
             "divided by sqrt(0.95*0.05/(B+1))", "method": "5 threshold repeats with F4 seeds; CRN MVN",
             "expected": "ratio near 1", "support": "ratio > 1.54", "refute": "0.42 <= ratio <= 1.54",
             "unclear": "ratio < 0.42", "distinguish": "high"},
    "X-B4": {"kind": "descriptive", "hypothesis": "B-4 / A-1 cell pattern",
             "inputs": "T records", "statistic": "mean z and negative share by window x kind x alpha x tail",
             "method": "arithmetic only; no test (cell correlation)", "expected": "no pattern",
             "support": "none", "refute": "none", "unclear": "none", "distinguish": "A-1 vs B-4 not separable"},
    "X-C1": {"kind": "diagnosis", "hypothesis": "C-1 and the A-2 x C-1 interaction",
             "inputs": "Sigma_D2, calibration, F3 H4 shifts", "statistic": "H(0,p) per criterion and pattern; "
             "2x2 factorial (noise x shift) interaction, additive and probit", "method": "CRN MVN",
             "expected": "every criterion has a pattern far above 0.07",
             "support": "per criterion: some pattern one-sided Wilson lower > 0.07",
             "refute": "per criterion: every pattern upper <= 0.07 (the F3 H4 rule)", "unclear": "otherwise",
             "distinguish": "high; noise removed (A-3 remains)"},
    "X-C2": {"kind": "diagnosis", "hypothesis": "C-1 single-cell argument",
             "inputs": "calibration se_study and thresholds, F3 margins",
             "statistic": "max_c P_c = Phi(m/se - z) + Phi(-m/se - z); Bonferroni sum bound",
             "method": "normal approximation, no simulation", "expected": "bonferroni ~0.094, max-z/bmz ~0.15",
             "support": "max_c P_c > 0.07", "refute": "max_c P_c <= 0.07 (single-cell argument fails only)",
             "unclear": "none", "distinguish": "structural"},
    "X-C3": {"kind": "descriptive", "hypothesis": "C-3 representativeness of the F3 sign pattern",
             "inputs": "Sigma_D2, calibration, F4 sign patterns", "statistic": "noise-free h4.sign FAR over "
             "patterns (min, median, max) and the F3 pattern's rank", "method": "CRN MVN",
             "expected": "all far above 0.07", "support": "none (rank only)", "refute": "none",
             "unclear": "none", "flag": "a pattern with upper <= 0.07 is recorded"},
    "X-C4": {"kind": "descriptive", "hypothesis": "C-2 headroom of the operating target",
             "inputs": "none", "statistic": "P(point <= 0.05 and Wilson upper <= 0.07) at true FAR f",
             "method": "exact binomial", "expected": "about 0.5 at f = 0.05",
             "support": "none", "refute": "none", "unclear": "none"},
    "X-C5": {"kind": "diagnosis", "hypothesis": "C-4 and Q2 overall",
             "inputs": "X-0b (W0), X-A1 and X-C1 (W1)", "statistic": "condition table per criterion and world",
             "method": "aggregation only", "expected": "W1: every criterion fails on H4",
             "support": "C_sufficient: no W1-eligible criterion and every W1 failure includes H4",
             "refute": "A_necessary for criteria eligible in W1", "unclear": "an X-C1 or X-A1 input unclear",
             "distinguish": "separates Q1 (FAR) from Q2 (qualification)"},
}
DIAGNOSES = tuple(k for k in REGISTRY if not k.startswith("X-0"))
PRECHECKS = ("X-0a", "X-0b", "X-0c")


def registry_sha256() -> str:
    return K._sha_bytes(K.canonical({"registry": REGISTRY, "config": F4_CONFIG.__dict__}))


# --- seeds ----------------------------------------------------------------------------------------------

def f4_seed(name: str, attempt: int) -> int:
    return derived_seed(DA_SEED, "F4", "diag", "stage", name, str(attempt))


def f4_seed_names(cfg: F4Config) -> list[str]:
    nb = cfg.boot_resamples // cfg.boot_block
    names = [f"crn.z.b{i}" for i in range(len(K.chunk_ranges(cfg.mvn_draws, cfg.mvn_block)))]
    names += [f"np.b{i}" for i in range(len(K.chunk_ranges(cfg.np_studies, cfg.np_block)))]
    names += [f"c3.sign.p{i}" for i in range(cfg.sign_patterns)]
    for h in (0, 1):
        names += [f"a3.h{h}.mvn.cal"] + [f"a3.h{h}.bmz.b{i}" for i in range(nb)] + [f"a3.h{h}.t2.b{i}" for i in range(nb)]
    for r in range(cfg.b3_repeats):
        names += [f"b3.r{r}.bmz.b{i}" for i in range(nb)] + [f"b3.r{r}.t2.b{i}" for i in range(nb)]
    return names


def f3_owner(prior: dict[str, set[int]], f3plan: dict[str, Any]) -> dict[int, str]:
    """Every seed of the prior studies, F2 (reserved val included) and every F3 stage (reserved V included):
    replication seeds, the seeds they pass on, excluded candidates and stage seeds."""
    owner: dict[int, str] = {}
    for name, s in prior.items():
        for x in s:
            owner.setdefault(x, name)
    cfg3 = K.F3_CONFIG
    for st, p in f3plan["stages"].items():
        for _, rs in p["accepted"]:
            for x in [rs, *K.consumed_seeds(rs, cfg3)]:
                owner.setdefault(x, f"F3 {st}")
        for e in p["excluded"]:
            for x in [e["rep_seed"], *K.consumed_seeds(e["rep_seed"], cfg3)]:
                owner.setdefault(x, f"F3 {st} excluded")
        for v in p["stage_seeds"].values():
            owner.setdefault(v["seed"], f"F3 {st} stage")
    return owner


def f4_seed_plan(cfg: F4Config, owner: dict[int, str]) -> dict[str, Any]:
    taken = dict(owner)
    ss: dict[str, Any] = {}
    for name in f4_seed_names(cfg):
        k = 0
        while f4_seed(name, k) in taken:
            k += 1
        ss[name] = {"seed": f4_seed(name, k), "attempt": k}
        taken[ss[name]["seed"]] = "F4 diag"
    by: dict[str, int] = {}
    for src in owner.values():
        g = src.split(" ")[0] if src.startswith("F3") else src
        by[g] = by.get(g, 0) + 1
    seeds = [v["seed"] for v in ss.values()]
    return {"stage_seeds": ss, "sha256": K._sha_bytes(K.canonical(ss)), "excluded_seed_count": len(owner),
            "excluded_by_source": dict(sorted(by.items())), "seeds": len(seeds),
            "collisions_with_excluded": sum(1 for s in seeds if s in owner),
            "internal_duplicates": len(seeds) - len(set(seeds)),
            "attempts_above_0": {k: v["attempt"] for k, v in ss.items() if v["attempt"]}}


def load_f3_plan(stage1: FsPath, diag_root: FsPath) -> tuple[dict[str, Any], dict[str, set[int]]]:
    prior, f2_sha = K.prior_seed_sets(stage1, diag_root)
    if f2_sha != K.F2_PLAN_SHA256:
        raise SystemExit(f"the F2 seed plan differs from the reserved one ({f2_sha[:16]}...)")
    plan = K.seed_plan(K.F3_CONFIG, prior, K.PLANNED_REPS)
    if plan["sha256"] != F3_PLAN_SHA256:
        raise SystemExit(f"the F3 seed plan differs from the frozen one ({plan['sha256'][:16]}...)")
    return plan, prior


# --- statistics -----------------------------------------------------------------------------------------

def far_ci(count: int, n: int) -> dict[str, Any]:
    p = count / n
    lo, up = wilson(count, n, K.Z95)
    return {"count": count, "n": n, "estimate": p, "se": math.sqrt(p * (1 - p) / n), "wilson_lower": lo,
            "wilson_upper": up}


def paired_diff(x: int, y: int, n: int) -> dict[str, float]:
    """Mean of the paired indicator difference x - y over n draws and its SE (discordant pairs)."""
    n10, n01 = (x & ~y).bit_count(), (y & ~x).bit_count()
    d = (n10 - n01) / n
    var = max((n10 + n01) / n - d * d, 0.0)
    return {"diff": d, "se": math.sqrt(var / n), "n10": n10, "n01": n01}


def independent_diff(p1: float, n1: int, p2: float, n2: int) -> dict[str, float]:
    return {"diff": p1 - p2, "se": math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)}


def classify_effect(est: float, se: float, delta: float, z3: float, two_sided: bool = False) -> str:
    """support: practically material and beyond Monte Carlo level; refute: within Monte Carlo level; else unclear."""
    e = abs(est) if two_sided else est
    if e > delta and e > z3 * se:
        return "support"
    if e <= z3 * se:
        return "refute"
    return "unclear"


def combine(labels: Sequence[str]) -> str:
    """All agree -> that label; any disagreement -> unclear."""
    s = set(labels)
    return labels[0] if len(s) == 1 else "unclear"


def kurtosis(c: Sequence[float]) -> float:
    n = len(c)
    m = sum(c) / n
    m2 = sum((x - m) ** 2 for x in c) / n
    m4 = sum((x - m) ** 4 for x in c) / n
    return m4 / (m2 * m2) if m2 > 0 else math.nan


def se_ratio_sd(k1: float, k2: float, n1: int, n2: int) -> float:
    """Delta-method SD of sd_2 / sd_1 for independent samples with (non-excess) kurtosis k1, k2."""
    return math.sqrt((k1 - 1) / (4 * n1) + (k2 - 1) / (4 * n2))


def binom_pass_probability(f: float, n: int, point: float, upper_limit: float) -> float:
    """P(X / n <= point and one-sided Wilson upper(X) <= upper_limit), X ~ Bin(n, f), exact."""
    tot = 0.0
    lf, lq = math.log(f), math.log1p(-f)
    for x in range(int(math.floor(point * n + 1e-9)) + 1):
        if wilson(x, n, K.Z95)[1] > upper_limit:
            break
        tot += math.exp(math.lgamma(n + 1) - math.lgamma(x + 1) - math.lgamma(n - x + 1) + x * lf + (n - x) * lq)
    return tot


def probit(count: int, n: int) -> float:
    return _ND.inv_cdf(min(max((count + 0.5) / (n + 1), 1e-12), 1 - 1e-12))


def order_stat_sd(b: int, q: float = 0.95) -> float:
    return math.sqrt(q * (1 - q) / (b + 1))


# --- simulation blocks (top level: picklable; results depend on the seeds only) -------------------------

def _mvn_block(args: tuple) -> tuple[int, dict[str, dict[str, int]], list[float]]:
    """One CRN block: the same standard normal draws for every scenario. Bit t of bits[name][crit] = alarm at
    draw t of the block."""
    b, seed, n, k, lows, scen, cals = args
    rng = random.Random(seed)
    bits = {s["name"]: {c: 0 for c in CANDIDATES} for s in scen}
    z0: list[float] = []
    for t in range(n):
        z = [rng.gauss(0.0, 1.0) for _ in range(k)]
        z0.append(z[0])
        lz = {key: [sum(low[i][j] * z[j] for j in range(i + 1)) for i in range(k)] for key, low in lows.items()}
        for s in scen:
            base, sc, mu = lz[s["cov"]], s["scale"], s["mean"]
            v = [mu[i] + sc * base[i] for i in range(k)]
            for c, hit in K.crit_flags(v, cals[s["cal"]]).items():
                if hit:
                    bits[s["name"]][c] |= 1 << t
    return b, bits, z0


def _np_block(args: tuple) -> tuple[int, dict[str, int], dict[str, int]]:
    """Non-parametric studies: S replications drawn with replacement; raw and centred means share the indices."""
    b, seed, n_st, S, rows, dbar, cal = args
    rng = random.Random(seed)
    n, k = len(rows), len(dbar)
    raw = {c: 0 for c in CANDIDATES}
    cen = {c: 0 for c in CANDIDATES}
    for t in range(n_st):
        acc = [0.0] * k
        for _ in range(S):
            row = rows[rng.randrange(n)]
            for c in range(k):
                acc[c] += row[c]
        v = [a / S for a in acc]
        for c, hit in K.crit_flags(v, cal).items():
            if hit:
                raw[c] |= 1 << t
        for c, hit in K.crit_flags([x - m for x, m in zip(v, dbar)], cal).items():
            if hit:
                cen[c] |= 1 << t
    return b, raw, cen


def assemble_bits(parts: Sequence[tuple], block: int) -> tuple[dict[str, dict[str, int]], list[float]]:
    """Merge block results by block index (independent of the order they arrive in)."""
    tot: dict[str, dict[str, int]] = {}
    z0: list[float] = []
    for b, bits, zz in sorted(parts, key=lambda x: x[0]):
        for nm, cb in bits.items():
            d = tot.setdefault(nm, {c: 0 for c in CANDIDATES})
            for c, v in cb.items():
                d[c] |= v << (b * block)
        z0 += zz
    return tot, z0


def run_mvn(scen: list[dict[str, Any]], lows: dict[str, list[list[float]]], cals: dict[str, dict[str, Any]],
            cfg: F4Config, ss: dict[str, Any], k: int, workers: int, order: Sequence[int] | None = None
            ) -> tuple[dict[str, dict[str, int]], list[float]]:
    ranges = K.chunk_ranges(cfg.mvn_draws, cfg.mvn_block)
    jobs = [(b, ss[f"crn.z.b{b}"]["seed"], e - s, k, lows, scen, cals) for b, (s, e) in enumerate(ranges)]
    if order is not None:
        jobs = [jobs[i] for i in order]
    return assemble_bits(_map(_mvn_block, jobs, workers), cfg.mvn_block)


def run_np(rows: list[list[float]], dbar: list[float], S: int, cal: dict[str, Any], cfg: F4Config,
           ss: dict[str, Any], workers: int) -> tuple[dict[str, int], dict[str, int]]:
    ranges = K.chunk_ranges(cfg.np_studies, cfg.np_block)
    jobs = [(b, ss[f"np.b{b}"]["seed"], e - s, S, rows, dbar, cal) for b, (s, e) in enumerate(ranges)]
    raw = {c: 0 for c in CANDIDATES}
    cen = {c: 0 for c in CANDIDATES}
    for b, r, c_ in sorted(_map(_np_block, jobs, workers), key=lambda x: x[0]):
        for c in CANDIDATES:
            raw[c] |= r[c] << (b * cfg.np_block)
            cen[c] |= c_[c] << (b * cfg.np_block)
    return raw, cen


# --- thresholds (same arithmetic as f3check.analyse_D1, F4 seeds) ---------------------------------------

def slim_cal(cal: dict[str, Any]) -> dict[str, Any]:
    t2 = cal["t2"]
    return {"se_study": cal["se_study"], "bonferroni_z": cal["bonferroni_z"], "maxz_c": cal["maxz_c"],
            "bmz_c": cal["bmz_c"], "t2": {"eligible": t2["eligible"], "chol_study": t2.get("chol_study"),
                                          "c_T": t2.get("c_T")}}


def calibrate(d: list[list[float]], S: int, extra: list[float], seeds: dict[str, Any], draws: int, block: int,
              cond_max: float, workers: int) -> dict[str, Any]:
    """Thresholds of every candidate from the columns d (doc 5.2.1 of F3), seeds {'mvn': s, 'bmz': [..], 't2': [..]}."""
    k = len(d)
    cov = covariance(d)
    se = [math.sqrt(max(cov[i][i], 0.0) / S + extra[i]) for i in range(k)]
    cal: dict[str, Any] = {"se_study": se, "bonferroni_z": _ND.inv_cdf(1 - 0.025 / k), "study_reps": S}
    cal["maxz_c"] = K._q95(K._maxz_task((cov, S, extra, se, draws, seeds["mvn"])))
    ms = [sum(c) / len(c) for c in d]
    centred = [[x - m for x in c] for c, m in zip(d, ms)]
    jobs = [(centred, S, block, s, "maxz", se, None) for s in seeds["bmz"]]
    cal["bmz_c"] = K._q95([x for blk in _map(K._boot_task, jobs, workers) for x in blk])
    sh = K.shrinkage_covariance(d)
    chk = K.matrix_checks(sh["shrunk"], cond_max)
    t2: dict[str, Any] = {"eligible": False, "lambda": sh["lambda"], "checks_passed": chk["passed"]}
    if chk["passed"]:
        chol = K.cholesky_strict([[sh["shrunk"][i][j] / S + (extra[i] if i == j else 0.0) for j in range(k)]
                                  for i in range(k)])
        if chol is not None:
            jobs = [(centred, S, block, s, "t2", se, chol) for s in seeds["t2"]]
            t2.update({"eligible": True, "chol_study": chol,
                       "c_T": K._q95([x for blk in _map(K._boot_task, jobs, workers) for x in blk])})
    cal["t2"] = t2
    return cal


def boot_thresholds(centred: list[list[float]], cal: dict[str, Any], seeds_bmz: list[int], seeds_t2: list[int],
                    block: int, workers: int) -> dict[str, Any]:
    """bmz c and c_T again from the D1 pool with new seeds; se and Cholesky of the D1 calibration kept."""
    S, se = cal["study_reps"], cal["se_study"]
    out = slim_cal(cal)
    out["bmz_c"] = K._q95([x for blk in _map(K._boot_task, [(centred, S, block, s, "maxz", se, None)
                                                            for s in seeds_bmz], workers) for x in blk])
    if cal["t2"]["eligible"]:
        chol = cal["t2"]["chol_study"]
        ct = K._q95([x for blk in _map(K._boot_task, [(centred, S, block, s, "t2", se, chol) for s in seeds_t2],
                                       workers) for x in blk])
        out["t2"] = out["t2"] | {"c_T": ct}
    return out


# --- inputs ---------------------------------------------------------------------------------------------

def read_sums(d: FsPath) -> dict[str, str]:
    out = {}
    for line in (d / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, name = line.split("  ", 1)
            out[name] = digest
    return out


def input_shas(dirs: dict[str, FsPath]) -> dict[str, str]:
    """SHA-256 of every input file, checked against its stage's SHA256SUMS.txt and the expected values."""
    shas: dict[str, str] = {}
    for st, names in INPUT_FILES.items():
        sums = read_sums(dirs[st])
        for nm in names:
            h = K.sha256_file(dirs[st] / nm)
            if sums.get(nm) != h:
                raise SystemExit(f"{st}/{nm} differs from its SHA256SUMS.txt")
            if EXPECTED_INPUTS is not None and EXPECTED_INPUTS.get((st, nm)) != h:
                raise SystemExit(f"{st}/{nm} is not the expected F3 file")
            shas[f"{st}/{nm}"] = h
    return shas


def load(dirs: dict[str, FsPath], shas: dict[str, str]) -> dict[str, Any]:
    j = {f"{st}/{nm}": json.loads((dirs[st] / nm).read_text(encoding="utf-8")) for st, ns in INPUT_FILES.items()
         for nm in ns}
    ref, cal, d2 = j["T/reference.json"], j["D1/calibration.json"], j["D2/f3.json"]
    if cal.get("reference_sha256") != shas["T/reference.json"]:
        raise SystemExit("calibration does not belong to the reference")
    if d2.get("inputs_sha256", {}).get("calibration") != shas["D1/calibration.json"] or \
            d2["inputs_sha256"].get("reference") != shas["T/reference.json"]:
        raise SystemExit("D2 results do not belong to the calibration / reference")
    for nm in ("T/reference.json", "D1/calibration.json", "D2/f3.json"):
        if j[nm].get("prespec_sha256") != K.prespec_sha256():
            raise SystemExit(f"{nm} is not a file of the F3 pre-specification")
    return {"ref": ref | {"effects": j["T/effects.json"]["effects"], "E": j["T/effects.json"]["E"]}, "cal": cal,
            "d2res": d2["D2"], "T": j["T/f3_records.json"]["records"], "D1": j["D1/f3_records.json"]["records"],
            "D2": j["D2/f3_records.json"]["records"]}


# --- analysis -------------------------------------------------------------------------------------------

def _rows(cols: list[list[float]]) -> list[list[float]]:
    return [list(r) for r in zip(*cols)]


def _mean(c: Sequence[float]) -> float:
    return sum(c) / len(c)


def precheck_x0a(data: dict[str, Any], f3ss: dict[str, Any], workers: int) -> dict[str, Any]:
    cfg3 = K.F3_CONFIG
    inputs = K.scenario_inputs(data["D2"], cfg3, data["ref"], [], f3ss)
    jobs = [(nm, mu, cov, data["cal"]["study_reps"], cfg3.mvn_draws, f3ss[f"mvn.{nm}"]["seed"], data["cal"])
            for nm, (mu, cov) in inputs.items()]
    flags = {r["scenario"]: r["flags"] for r in _map(K.mvn_eval_task, jobs, workers)}
    rows, ok = {}, True
    for c in CANDIDATES:
        for sc in ("correct", "h4.all", "h4.tail", "h4.sign"):
            x = data["d2res"]["candidates"][c]["far"] if sc == "correct" else data["d2res"]["candidates"][c]["h4"][sc]
            want = round(x["estimate"] * cfg3.mvn_draws)
            rows[f"{c}.{sc}"] = {"f4": flags[sc][c], "f3": want, "equal": flags[sc][c] == want}
            ok &= flags[sc][c] == want
    return {"passed": ok, "counts": rows, "inputs": inputs}


def analyse(data: dict[str, Any], f3ss: dict[str, Any], ss: dict[str, Any], cfg: F4Config, workers: int,
            sensitivity: bool, timing: dict[str, float]) -> dict[str, Any]:
    cfg3 = K.F3_CONFIG
    cal, ref = data["cal"], data["ref"]
    keys = cell_keys(cfg3)
    names, k = [key_name(x) for x in keys], len(keys)
    if cal["names"] != names:
        raise SystemExit("calibration cells differ from the F3 cell keys")
    S, D = cal["study_reps"], cfg.mvn_draws
    t = time.perf_counter()
    x0a = precheck_x0a(data, f3ss, workers)
    timing["x0a_s"] = time.perf_counter() - t
    inputs = x0a.pop("inputs")
    mu_d2, cov_d2 = inputs["correct"]
    shifts = K.h4_shifts(cfg3, f3ss["h4.sign"]["seed"])
    extra = K.extra_var(ref, k)

    def dcols(recs: Sequence[dict[str, Any]]) -> list[list[float]]:
        return K.d_cols(K.bit_cols(K.masks_of(recs, "I"), k), recs, ref)

    dT, d1, d2 = dcols(data["T"]), dcols(data["D1"]), dcols(data["D2"])
    nT = len(dT[0])
    if cfg.a2_levels[-1] != nT or any(nT % n for n in cfg.a2_levels):
        raise SystemExit(f"a2 levels {cfg.a2_levels} do not partition the {nT} T replications")
    nb = cfg.boot_resamples // cfg.boot_block
    t = time.perf_counter()
    halves = {}
    for h in (0, 1):
        sub = [[c[r] for r in range(len(c)) if r % 2 == h] for c in d1]
        sd = {"mvn": ss[f"a3.h{h}.mvn.cal"]["seed"], "bmz": [ss[f"a3.h{h}.bmz.b{i}"]["seed"] for i in range(nb)],
              "t2": [ss[f"a3.h{h}.t2.b{i}"]["seed"] for i in range(nb)]}
        halves[h] = calibrate(sub, S, extra, sd, cfg.mvn_draws, cfg.boot_block, cfg3.cond_max, workers)
    m1 = [_mean(c) for c in d1]
    cen1 = [[x - m for x in c] for c, m in zip(d1, m1)]
    b3 = [boot_thresholds(cen1, cal, [ss[f"b3.r{r}.bmz.b{i}"]["seed"] for i in range(nb)],
                          [ss[f"b3.r{r}.t2.b{i}"]["seed"] for i in range(nb)], cfg.boot_block, workers)
          for r in range(cfg.b3_repeats)]
    timing["thresholds_s"] = time.perf_counter() - t
    cals = {"D1": slim_cal(cal)} | {f"A3.h{h}": slim_cal(halves[h]) for h in (0, 1)} | \
        {f"B3.r{r}": b3[r] for r in range(cfg.b3_repeats)}
    zero = [0.0] * k
    scen: list[dict[str, Any]] = []

    def add(name: str, mean: list[float], cov: str = "D2", scale: float = 1.0, cal_key: str = "D1") -> None:
        scen.append({"name": name, "mean": mean, "cov": cov, "scale": scale, "cal": cal_key})

    add("W0.correct", mu_d2)
    for p in ("h4.all", "h4.tail", "h4.sign"):
        add(f"W0.{p}", inputs[p][0])
        add(f"W1.{p}", shifts[p])
    add("W1.zero", zero)
    add("X0c.zero_D1", zero, cov="D1")
    for n in cfg.a2_levels:
        for s in range(nT // n):
            add(f"A2.N{n}.s{s}", [_mean(c[s * n:(s + 1) * n]) for c in dT])
        add(f"A2.M2.N{n}", zero, scale=math.sqrt(1 + S / n))
    for h in (0, 1):
        add(f"A3.h{h}", zero, cal_key=f"A3.h{h}")
    for r in range(cfg.b3_repeats):
        add(f"B3.r{r}", zero, cal_key=f"B3.r{r}")
    for i in range(cfg.sign_patterns):
        add(f"C3.p{i}", K.h4_shifts(cfg3, ss[f"c3.sign.p{i}"]["seed"])["h4.sign"])
    lows = {"D2": cholesky_psd([[c / S for c in row] for row in cov_d2]),
            "D1": cholesky_psd([[c / S for c in row] for row in cal["covariance_D1"]])}
    t = time.perf_counter()
    bits, z0 = run_mvn(scen, lows, cals, cfg, ss, k, workers)
    timing["mvn_s"] = time.perf_counter() - t
    t = time.perf_counter()
    rows2 = _rows(d2)
    np_raw, np_cen = run_np(rows2, list(mu_d2), S, slim_cal(cal), cfg, ss, workers)
    timing["nonparametric_s"] = time.perf_counter() - t
    t2_ok = bool(cal["t2"]["eligible"])
    crits = [c for c in CANDIDATES if c != "t2" or t2_ok]

    def F(name: str, c: str) -> dict[str, Any]:
        return far_ci(bits[name][c].bit_count(), D)

    stats: dict[str, Any] = {"scenarios": {s["name"]: {c: F(s["name"], c) for c in CANDIDATES} for s in scen},
                             "np": {"raw": {c: far_ci(np_raw[c].bit_count(), cfg.np_studies) for c in CANDIDATES},
                                    "centred": {c: far_ci(np_cen[c].bit_count(), cfg.np_studies) for c in CANDIDATES}},
                             "t2_eligible_D1": t2_ok}
    # X-0b, X-0c
    d3 = cfg3.mvn_draws
    x0b, ok_b = {}, True
    for c in CANDIDATES:
        for sc in ("correct", "h4.all", "h4.tail", "h4.sign"):
            f4 = F(f"W0.{sc}", c)["estimate"]
            f3 = x0a["counts"][f"{c}.{sc}"]["f3"] / d3
            pool = (f4 * D + f3 * d3) / (D + d3)
            tol = cfg.z_gate * math.sqrt(pool * (1 - pool) * (1 / D + 1 / d3))
            x0b[f"{c}.{sc}"] = {"f4": f4, "f3": f3, "tolerance": tol, "ok": abs(f4 - f3) <= tol}
            ok_b &= abs(f4 - f3) <= tol
    fc = F("X0c.zero_D1", "maxz")
    x0c = {"far": fc, "passed": abs(fc["estimate"] - cfg.nominal) <= cfg.z_gate * math.sqrt(
        cfg.nominal * (1 - cfg.nominal) / D)}
    pre = {"X-0a": x0a, "X-0b": {"passed": ok_b, "rows": x0b}, "X-0c": x0c}
    gate = x0a["passed"] and ok_b and x0c["passed"]
    raw = {"stats": stats, "bits": bits, "np_raw": np_raw, "np_cen": np_cen, "S": S, "D": D, "nT": nT,
           "crits": crits, "t2_ok": t2_ok, "halves": halves, "b3": b3, "names": names, "keys": keys,
           "cal": cal, "dT": dT, "d1": d1, "d2": d2, "mu_d2": mu_d2, "cov_d2": cov_d2, "z0": z0}
    res = {"prechecks": pre, "gate_passed": gate}
    res["descriptive"] = descriptives(raw, data, cfg)
    res["classification"] = classify(raw, res["descriptive"], cfg, cfg.delta_mat, gate)
    if sensitivity:
        res["sensitivity"] = {"note": "exploratory reclassification only; the primary classification uses "
                                      f"delta_mat {cfg.delta_mat}; no simulation is repeated",
                              **{f"{d:g}": classify(raw, res["descriptive"], cfg, d, gate)
                                 for d in cfg.delta_sensitivity}}
    res["stats"] = stats
    return res


def descriptives(raw: dict[str, Any], data: dict[str, Any], cfg: F4Config) -> dict[str, Any]:
    """Quantities that do not depend on delta_mat (independence, X-A4, X-B2 matrices, X-B4, X-C2, X-C4)."""
    cal, keys, names, S = raw["cal"], raw["keys"], raw["names"], raw["S"]
    k = len(names)
    out: dict[str, Any] = {}
    w = [str(n) for n in K.F3_CONFIG.windows]
    out["independence"] = {
        st: {**{f"m{n}": serial_dependence([r["m"][n] for r in data[st]]) for n in w},
             "alarm_cells": serial_dependence([float(int(r["I"]).bit_count()) for r in data[st]])}
        for st in ("T", "D1", "D2")} | {
        "crn_draws_z0": serial_dependence(raw["z0"]),
        "note": "replications (records) and MVN draws should be serially independent; CRN correlates scenarios, "
                "not draws; report only"}
    muT = [_mean(c) for c in raw["dT"]]
    if raw["t2_ok"]:
        u = K.forward_sub(cal["t2"]["chol_study"], muT)
        q = raw["nT"] / S * sum(x * x for x in u)
        out["X-A4"] = {"Q": q, "c_T": cal["t2"]["c_T"], "chi2_ref": cal["t2"].get("chi2_48_q95_reference"),
                       "rule": data["ref"]["rule"]}
    else:
        out["X-A4"] = {"Q": None, "note": "T^2 not eligible in D1"}
    cov1, cov2 = cal["covariance_D1"], raw["cov_d2"]
    n1, n2 = len(raw["d1"][0]), len(raw["d2"][0])
    zc = []
    for i in range(k):
        r = math.sqrt(cov2[i][i] / cov1[i][i]) if cov1[i][i] > 0 else math.nan
        sdr = se_ratio_sd(kurtosis(raw["d1"][i]), kurtosis(raw["d2"][i]), n1, n2)
        zc.append({"cell": names[i], "ratio": r, "sd": sdr, "z": (r - 1) / sdr if sdr > 0 else math.nan})

    def corr(c: list[list[float]]) -> list[list[float]]:
        return [[c[i][j] / math.sqrt(c[i][i] * c[j][j]) if c[i][i] > 0 and c[j][j] > 0 else float(i == j)
                 for j in range(k)] for i in range(k)]

    r1, r2 = corr(cov1), corr(cov2)
    fro = math.sqrt(sum((r1[i][j] - r2[i][j]) ** 2 for i in range(k) for j in range(k)))
    ev1, ev2 = K.jacobi_eigenvalues(r1), K.jacobi_eigenvalues(r2)
    out["X-B2_matrices"] = {"se_ratio": zc, "cells_abs_z_gt_3": sum(1 for x in zc if abs(x["z"]) > 3),
                            "corr_frobenius_relative": fro / math.sqrt(sum(x * x for row in r1 for x in row)),
                            "eigen_corr_D1": [ev1[0], ev1[-1]], "eigen_corr_D2": [ev2[0], ev2[-1]]}
    groups: dict[str, list[float]] = {}
    for i, (n, kind, _, a, tail) in enumerate(keys):
        col = raw["dT"][i]
        m, s = _mean(col), K._colsd(col) / math.sqrt(len(col))
        groups.setdefault(f"n{n}.{kind}.{a:g}.{tail}", []).append(m / s if s > 0 else 0.0)
    out["X-B4"] = {g: {"mean_z": _mean(v), "negative_share": sum(1 for x in v if x < 0) / len(v), "cells": len(v)}
                   for g, v in groups.items()} | {"note": "descriptive; no test (cell correlation)"}
    c2 = {}
    for crit, key in (("bonferroni", "bonferroni_z"), ("maxz", "maxz_c"), ("bmz", "bmz_c")):
        z = cal[key]
        ps = [_ND.cdf(m / s - z) + _ND.cdf(-m / s - z) if s > 0 else 0.0
              for m, s in zip([K.F3_CONFIG.margin(x[3]) for x in keys], cal["se_study"])]
        i = max(range(k), key=lambda j: ps[j])
        c2[crit] = {"max_cell_probability": ps[i], "cell": names[i], "bonferroni_sum_bound": min(1.0, sum(ps))}
    out["X-C2"] = c2
    out["X-C4"] = {f"{f:g}": binom_pass_probability(f, cfg.mvn_draws, cfg.nominal, cfg.h4_limit)
                   for f in cfg.c4_true_far}
    return out


def classify(raw: dict[str, Any], desc: dict[str, Any], cfg: F4Config, dm: float, gate: bool) -> dict[str, Any]:
    """Every registered diagnosis with the boundaries of doc 3-4 at practical size dm."""
    bits, D, S, z3 = raw["bits"], raw["D"], raw["S"], cfg.z3
    crits = raw["crits"]
    st = raw["stats"]["scenarios"]

    def p(name: str, c: str) -> float:
        return st[name][c]["estimate"]

    out: dict[str, Any] = {"delta_mat": dm, "label": "exploratory classification; not a statistical verdict"}
    # X-A1
    na = {"class": "not_available", "note": "T^2 not eligible in D1"}
    a1: dict[str, Any] = {}
    for c in CANDIDATES:
        if c not in crits:
            a1[c] = na | {"residual": "not_available"}
            continue
        e = paired_diff(bits["W0.correct"][c], bits["W1.zero"][c], D)
        f0 = st["W1.zero"][c]
        if c == "bonferroni":
            resid = "material" if f0["estimate"] > cfg.nominal + dm else \
                ("present" if f0["estimate"] > cfg.nominal + z3 * f0["se"] else "none")
        elif abs(f0["estimate"] - cfg.nominal) <= z3 * f0["se"]:
            resid = "negligible"
        else:
            resid = "material" if f0["estimate"] > cfg.nominal + dm else "unclear"
        a1[c] = {"E_A": e, "F_0": f0["estimate"], "class": classify_effect(e["diff"], e["se"], dm, z3),
                 "residual": resid}
    out["X-A1"] = {"per_criterion": a1, "overall": combine([a1["maxz"]["class"], a1["bmz"]["class"]])}
    # X-A2
    a2: dict[str, Any] = {}
    lv = cfg.a2_levels
    for c in CANDIDATES:
        if c not in crits:
            a2[c] = na
            continue
        means, sb = [], {}
        for n in lv:
            fs = [p(f"A2.N{n}.s{s}", c) for s in range(raw["nT"] // n)]
            means.append(_mean(fs))
            sb[n] = (sum((x - _mean(fs)) ** 2 for x in fs) / (len(fs) - 1)) if len(fs) > 1 else 0.0
        ns = raw["nT"] // lv[0]
        cnt = [0] * D
        for s in range(ns):
            b = bits[f"A2.N{lv[0]}.s{s}"][c]
            while b:
                low = b & -b
                cnt[low.bit_length() - 1] += 1
                b ^= low
        last = bits[f"A2.N{lv[-1]}.s0"][c]
        e = [cnt[d] / ns - ((last >> d) & 1) for d in range(D)]
        me = _mean(e)
        var_mc = sum((x - me) ** 2 for x in e) / (D - 1) / D
        se = math.sqrt(var_mc + sb[lv[0]] / ns)
        dec = all(means[i] > means[i + 1] for i in range(len(means) - 1))
        dn = means[0] - means[-1]
        cls = "support" if dec and dn > dm + z3 * se else ("refute" if dn <= z3 * se else "unclear")
        a2[c] = {"levels": list(lv), "mean_far": means, "between_subset_var": {str(n): v for n, v in sb.items()},
                 "strictly_decreasing": dec, "Delta_N": dn, "se": se, "class": cls,
                 "M2": [p(f"A2.M2.N{n}", c) for n in lv]}
    out["X-A2"] = {"per_criterion": a2, "overall": combine([a2["maxz"]["class"], a2["bonferroni"]["class"]]),
                   "note": "M2 reported only; the largest level has one subset (MC SE only)"}
    # X-A3
    a3: dict[str, Any] = {}
    for c in CANDIDATES:
        if c not in crits or (c == "t2" and not (raw["halves"][0]["t2"]["eligible"] and
                                                raw["halves"][1]["t2"]["eligible"])):
            a3[c] = {"class": "not_available", "note": "T^2 not eligible in a half"}
            continue
        e = paired_diff(bits["A3.h0"][c], bits["A3.h1"][c], D)
        sig = abs(e["diff"]) / 2
        cls = "support" if sig >= dm else ("refute" if abs(e["diff"]) <= z3 * e["se"] else "unclear")
        a3[c] = {"F_0_h0": p("A3.h0", c), "F_0_h1": p("A3.h1", c), "diff": e, "sigma_A3": sig, "class": cls}
    out["X-A3"] = {"per_criterion": a3, "thresholds": {
        f"h{h}": {"maxz_c": raw["halves"][h]["maxz_c"], "bmz_c": raw["halves"][h]["bmz_c"],
                  "c_T": raw["halves"][h]["t2"].get("c_T"), "t2_eligible": raw["halves"][h]["t2"]["eligible"]}
        for h in (0, 1)}, "note": "descriptive thresholds; never used for selection"}
    # X-A4
    q = desc["X-A4"]
    if q.get("Q") is None:
        a4 = "not_available"
    elif q["Q"] > q["c_T"] and (q["chi2_ref"] is None or q["Q"] > q["chi2_ref"]):
        a4 = "support"
    elif q["Q"] > q["c_T"]:
        a4 = "unclear"
    else:
        a4 = "no_evidence"
    out["X-A4"] = {"class": a4, "Q": q.get("Q"), "c_T": q.get("c_T"), "chi2_ref": q.get("chi2_ref")}
    # X-A5
    big = f"A2.N{lv[-1]}.s0"
    a5: dict[str, Any] = {}
    for c in crits:
        r = paired_diff(bits[big][c], bits[f"A2.M2.N{lv[-1]}"][c], D)
        a5[c] = {"E_T": p(big, c) - p("W1.zero", c), "E_M2": p(f"A2.M2.N{lv[-1]}", c) - p("W1.zero", c),
                 "R_A1": r}
    rm = a5["maxz"]["R_A1"]
    if a4 == "support" and rm["diff"] > dm:
        a5c = "support"
    elif a4 in ("no_evidence", "not_available") and abs(rm["diff"]) <= z3 * rm["se"]:
        a5c = "refute"
    else:
        a5c = "unclear"
    out["X-A5"] = {"per_criterion": a5, "class": a5c}
    # X-B1
    b1: dict[str, Any] = {}
    npn = cfg.np_studies
    for c in crits:
        da = independent_diff(raw["stats"]["np"]["centred"][c]["estimate"], npn, p("W1.zero", c), D)
        db = independent_diff(raw["stats"]["np"]["raw"][c]["estimate"], npn, p("W0.correct", c), D)
        b1[c] = {"Delta_a": da, "Delta_b": db,
                 "class_a": classify_effect(da["diff"], da["se"], dm, z3, True),
                 "class_b": classify_effect(db["diff"], db["se"], dm, z3, True)}
    if any(b1[c][x] == "support" for c in ("maxz", "bmz") for x in ("class_a", "class_b")):
        b1c = "support"
    elif all(b1[c][x] == "refute" for c in crits for x in ("class_a", "class_b")):
        b1c = "refute"
    else:
        b1c = "unclear"
    out["X-B1"] = {"per_criterion": b1, "class": b1c}
    # X-B2
    b2 = {}
    for c in CANDIDATES:
        e = paired_diff(bits["W1.zero"][c], bits["X0c.zero_D1"][c], D)
        b2[c] = {"E_Sigma": e, "class": classify_effect(e["diff"], e["se"], dm, z3, True) if c in crits
                 else "not_available"}
    out["X-B2"] = {"per_criterion": b2, "matrices": "see descriptive.X-B2_matrices"}
    # X-B3
    theory = order_stat_sd(cfg.boot_resamples)
    b3: dict[str, Any] = {}
    for c in ("bmz", "t2"):
        if c not in crits:
            b3[c] = {"class": "not_available"}
            continue
        fs = [p(f"B3.r{r}", c) for r in range(cfg.b3_repeats)]
        m = _mean(fs)
        sd = math.sqrt(sum((x - m) ** 2 for x in fs) / (len(fs) - 1))
        ratio = sd / theory
        lo, hi = CHI2_4_SD_RATIO
        b3[c] = {"far": fs, "sd": sd, "theory_sd": theory, "ratio": ratio,
                 "thresholds": [x["bmz_c"] if c == "bmz" else x["t2"]["c_T"] for x in raw["b3"]],
                 "class": "support" if ratio > hi else ("refute" if ratio >= lo else "unclear")}
    out["X-B3"] = {"per_criterion": b3, "chi2_4_interval": list(CHI2_4_SD_RATIO)}
    out["X-B4"] = {"class": "descriptive"}
    # X-C1
    c1: dict[str, Any] = {}
    for c in CANDIDATES:
        if c not in crits:
            c1[c] = {"class": "not_available"}
            continue
        pats = {}
        for pt in ("h4.all", "h4.tail", "h4.sign"):
            f = st[f"W1.{pt}"][c]
            cnt = {nm: bits[nm][c].bit_count() for nm in ("W1.zero", f"W1.{pt}", "W0.correct", f"W0.{pt}")}
            add_int = (cnt[f"W0.{pt}"] - cnt["W0.correct"] - cnt[f"W1.{pt}"] + cnt["W1.zero"]) / D
            pr = (probit(cnt[f"W0.{pt}"], D) - probit(cnt["W0.correct"], D)) - \
                (probit(cnt[f"W1.{pt}"], D) - probit(cnt["W1.zero"], D))
            pats[pt] = {"H_noise_free": f, "shift_effect": (cnt[f"W1.{pt}"] - cnt["W1.zero"]) / D,
                        "noise_effect": (cnt["W0.correct"] - cnt["W1.zero"]) / D,
                        "interaction_additive": add_int, "interaction_probit": pr,
                        "scale_dependent": (add_int > 0) != (pr > 0) and add_int != 0 and pr != 0}
        if any(x["H_noise_free"]["wilson_lower"] > cfg.h4_limit for x in pats.values()):
            cls = "support"
        elif all(x["H_noise_free"]["wilson_upper"] <= cfg.h4_limit for x in pats.values()):
            cls = "refute"
        else:
            cls = "unclear"
        c1[c] = {"patterns": pats, "class": cls}
    out["X-C1"] = {"per_criterion": c1,
                   "C1_sufficient_all_criteria": all(c1[c]["class"] == "support" for c in crits)}
    # X-C2
    out["X-C2"] = {c: {"class": "support" if v["max_cell_probability"] > cfg.h4_limit else "refute",
                       "note": "refute means only that the single-cell argument does not hold"}
                   for c, v in desc["X-C2"].items()}
    # X-C3
    c3: dict[str, Any] = {}
    for c in crits:
        fs = sorted(p(f"C3.p{i}", c) for i in range(cfg.sign_patterns))
        f3p = p("W1.h4.sign", c)
        c3[c] = {"min": fs[0], "median": fs[len(fs) // 2], "max": fs[-1],
                 "f3_pattern": f3p, "f3_rank_of": [1 + sum(1 for x in fs if x < f3p), len(fs) + 1],
                 "patterns_with_upper_le_limit": sum(1 for i in range(cfg.sign_patterns)
                                                     if st[f"C3.p{i}"][c]["wilson_upper"] <= cfg.h4_limit)}
    out["X-C3"] = {"per_criterion": c3, "class": "descriptive"}
    out["X-C4"] = {"class": "descriptive"}
    # X-C5
    table: dict[str, Any] = {}
    for c in CANDIDATES:
        row = {}
        for wld, fn, pre in (("W0", "W0.correct", "W0"), ("W1", "W1.zero", "W1")):
            f = st[fn][c]
            cond = {"far_point": f["estimate"] <= cfg.nominal, "far_upper": f["wilson_upper"] <= cfg.h4_limit}
            for pt in ("h4.all", "h4.tail", "h4.sign"):
                cond[pt] = st[f"{pre}.{pt}"][c]["wilson_upper"] <= cfg.h4_limit
            elig = all(cond.values()) and c in crits
            row[wld] = {"conditions": cond, "eligible": elig, "failing": sorted(x for x, v in cond.items() if not v)}
        table[c] = row
    w1_elig = [c for c in crits if table[c]["W1"]["eligible"]]
    inputs_unclear = any(c1[c]["class"] == "unclear" for c in crits) or \
        any(a1[c]["residual"] == "unclear" for c in crits)
    if inputs_unclear:
        c5 = "unclear"
    elif not w1_elig and all(any(x.startswith("h4") for x in table[c]["W1"]["failing"]) for c in crits):
        c5 = "C_sufficient"
    elif w1_elig:
        c5 = "A_necessary"
    else:
        c5 = "unclear"
    q1q2 = [c for c in crits if table[c]["W1"]["failing"] and
            all(x.startswith("far") for x in table[c]["W1"]["failing"])]
    out["X-C5"] = {"table": table, "class": c5, "A_necessary_for": w1_elig, "Q1_equals_Q2_for": q1q2}
    # interpretation matrix (doc 3.6)
    out["matrix"] = matrix(out, gate)
    if not gate:
        for key in DIAGNOSES:
            out[key] = {"class": "not_interpreted", "reason": "precheck failed", "values": out[key]}
    return out


def matrix(c: dict[str, Any], gate: bool) -> dict[str, Any]:
    if not gate:
        return {"row": "not_interpreted", "meaning": "a precheck failed; nothing is interpreted"}
    a1, a2, c5 = c["X-A1"]["overall"], c["X-A2"]["overall"], c["X-C5"]["class"]
    resid = [x for x in ("maxz", "bmz") if c["X-A1"]["per_criterion"][x]["residual"] == "material"]
    note = {"residual_material": resid} if resid else {}
    if "unclear" in (a1, a2, c5):
        return {"row": "undetermined", "meaning": "an input is unclear or criteria disagree: report undetermined"} | note
    if a1 == "support" and a2 == "support" and c5 == "C_sufficient":
        return {"row": "1", "meaning": "Q1: A-2 main cause; Q2: C-1 sufficient (possibly overdetermined)"} | note
    if a1 == "support" and a2 == "support" and c5 == "A_necessary":
        return {"row": "2", "meaning": "Q1 and Q2 by A-2; C-1 refuted for the W1-eligible criteria"} | note
    if a1 == "support" and a2 == "refute":
        return {"row": "3", "meaning": "plug-in effect not scaling with N: A-1/B-4 side (see X-A4, X-A5)"} | note
    if a1 == "refute":
        return {"row": "4", "meaning": "mean plug-in not a cause: decompose the residual (X-B1, X-B2, X-A3)"} | note
    return {"row": "undetermined", "meaning": "combination not in the registered matrix"} | note


# --- command --------------------------------------------------------------------------------------------

def _progress(path: FsPath | None, phase: str, **kw: Any) -> None:
    if path is None:
        return
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"utc": datetime.now(UTC).isoformat(timespec="seconds"), "evidence": "SYNTHETIC / NOT_EVIDENCE",
                             "phase": phase, **kw}) + "\n")


def run(args: argparse.Namespace) -> int:
    t0 = time.perf_counter()
    cfg = F4_CONFIG
    out: FsPath = args.out
    dirs = {"T": args.t_dir, "D1": args.d1_dir, "D2": args.d2_dir}
    diag_root = args.dc_root.parent
    protected = [args.f3_root, args.stage1, args.dc_root, diag_root, *dirs.values()]
    for d in dirs.values():
        if not K._inside(d, args.f3_root):
            raise SystemExit(f"{d} is not inside --f3-root")
    for pr in protected:
        if K._inside(out, pr):
            raise SystemExit(f"refusing to write inside {pr}")
    if out.exists():
        raise SystemExit(f"refusing to use an existing directory: {out}")
    if args.progress is not None:
        for pr in [out, *protected]:
            if K._inside(args.progress, pr):
                raise SystemExit(f"refusing to write the progress log inside {pr}")
        if args.progress.exists() or not args.progress.parent.is_dir():
            raise SystemExit(f"the progress log must be a new file in an existing directory: {args.progress}")
    if K.prespec_sha256() != F3_PRESPEC_SHA256 or K.PRESPEC["status"] != "frozen":
        raise SystemExit("the F3 pre-specification is not the frozen one")
    doc_sha = K.sha256_file(PLAN_DOC)
    if args.plan_sha != doc_sha:
        raise SystemExit("--plan-sha does not match the F4 plan document")
    _progress(args.progress, "start")
    before = input_shas(dirs)
    timing: dict[str, float] = {}
    f3plan, prior = load_f3_plan(args.stage1, diag_root)
    plan = f4_seed_plan(cfg, f3_owner(prior, f3plan))
    if plan["sha256"] != F4_PLAN_SHA256 or plan["collisions_with_excluded"] or plan["internal_duplicates"]:
        raise SystemExit(f"the F4 seed plan differs from the frozen one ({plan['sha256'][:16]}...)")
    timing["seed_plan_s"] = time.perf_counter() - t0
    _progress(args.progress, "seed_plan", sha256=plan["sha256"])
    data = load(dirs, before)
    _progress(args.progress, "loaded")
    res = analyse(data, f3plan["stages"]["D2"]["stage_seeds"], plan["stage_seeds"], cfg, args.workers,
                  args.sensitivity, timing)
    _progress(args.progress, "analysed")
    after = input_shas(dirs)
    if after != before:
        print(json.dumps({"error": "an input file changed during the run; nothing written"}), file=sys.stderr)
        return 7
    out.mkdir(parents=True)
    git = {"commit": K._git(["rev-parse", "HEAD"]), "uncommitted_changes": bool(K._git(["status", "--porcelain"]))}

    def put(name: str, obj: Any) -> None:
        K.write_exclusive(out / name, json.dumps(obj, sort_keys=True, indent=1, default=str).encode())

    put("f4diag.json", {"evidence": EVIDENCE, "schema": SCHEMA, "registry_sha256": registry_sha256(),
                        "plan_doc_sha256": doc_sha, "inputs_sha256": before, "gate_passed": res["gate_passed"],
                        "prechecks": res["prechecks"], "descriptive": res["descriptive"], "stats": res["stats"],
                        "sensitivity": res.get("sensitivity")})
    put("classification_table.json", {"evidence": EVIDENCE, "registry_sha256": registry_sha256(),
                                      "gate_passed": res["gate_passed"], "classification": res["classification"]})
    timing["total_s"] = time.perf_counter() - t0
    put("manifest.json", {"schema": SCHEMA, "evidence": EVIDENCE, "git": git, "python": platform.python_version(),
                          "finished_utc": datetime.now(UTC).isoformat(), "f3_prespec_sha256": K.prespec_sha256(),
                          "f3_seed_plan_sha256": f3plan["sha256"], "f4_seed_plan": {k: v for k, v in plan.items()
                                                                                  if k != "stage_seeds"},
                          "registry_sha256": registry_sha256(), "plan_doc_sha256": doc_sha,
                          "inputs_sha256_before": before, "inputs_sha256_after": after,
                          "config": cfg.__dict__, "workers": args.workers, "sensitivity": args.sensitivity,
                          "settings": {k: (str(v) if isinstance(v, FsPath) else v) for k, v in sorted(vars(args).items())},
                          "timing": timing})
    files = ["f4diag.json", "classification_table.json", "manifest.json"]
    K.write_exclusive(out / "SHA256SUMS.txt", "".join(f"{K.sha256_file(out / f)}  {f}\n" for f in files).encode())
    _progress(args.progress, "written")
    print(json.dumps({"out": str(out), "gate_passed": res["gate_passed"],
                      "matrix": res["classification"]["matrix"], "timing": timing}, indent=1))
    return 0 if res["gate_passed"] else 6


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m moneylab.research.v06.f4diag", description=EVIDENCE)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("registry")
    s = sub.add_parser("seedplan")
    s.add_argument("--stage1", type=FsPath, required=True)
    s.add_argument("--dc-root", type=FsPath, required=True)
    r = sub.add_parser("run")
    r.add_argument("--out", type=FsPath, required=True)
    for nm in ("f3-root", "t-dir", "d1-dir", "d2-dir", "stage1", "dc-root"):
        r.add_argument(f"--{nm}", type=FsPath, required=True)
    r.add_argument("--plan-sha", required=True)
    r.add_argument("--workers", type=int, default=1)
    r.add_argument("--sensitivity", action="store_true")
    r.add_argument("--progress", type=FsPath, default=None)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "registry":
        print(json.dumps({"sha256": registry_sha256(), "registry": REGISTRY, "config": F4_CONFIG.__dict__}, indent=1))
        return 0
    if args.cmd == "seedplan":
        f3plan, prior = load_f3_plan(args.stage1, args.dc_root.parent)
        plan = f4_seed_plan(F4_CONFIG, f3_owner(prior, f3plan))
        print(json.dumps({"evidence": "SYNTHETIC / NOT_EVIDENCE", "f4_seed_plan_sha256": plan["sha256"],
                          "frozen_f4_seed_plan_sha256": F4_PLAN_SHA256,
                          "matches_frozen": plan["sha256"] == F4_PLAN_SHA256,
                          "f3_seed_plan_sha256": f3plan["sha256"]} |
                         {k: v for k, v in plan.items() if k not in ("stage_seeds", "sha256")}, indent=1))
        return 0
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
