"""F4 exploratory diagnosis of F3 (SYNTHETIC / NOT_EVIDENCE): scenario registry, classification boundaries,
statistics helpers, F4 seed plan against the F3 and prior seeds, common random numbers, threshold arithmetic
equal to F3, worker and order invariance, input SHA checks, output protection, the precheck gate, and an end-to-end
run on small synthetic F3 outputs. Only small synthetic data; the real F3 files are never read here
(opt-in real-data checks: test_v06_f4diag_real.py)."""

import json
import math
import random
import re
from pathlib import Path

import pytest

from moneylab.research.v06 import f3check as K
from moneylab.research.v06 import f4diag as F
from moneylab.research.v06.f2check import cell_keys

SMALL3 = K.F3Config(windows=(300,), blocks=(5.0, 20.0), bootstrap=39, study_reps=50, mvn_draws=300, chunk=4,
                    unc_resamples=8, unc_draws=50, boot_resamples=40, boot_block=10, kappa_grid=(0.9, 0.95),
                    e_deltas=(0.005, 0.015), k3_reps=1, engine_reps=1, vb2_resamples=19, bench_chunk=4,
                    bench_k3_reps=2)
REPS3 = {"bench": 8, "T": 12, "D1": 12, "D2": 12, "V": 12}
SMALL4 = F.F4Config(mvn_draws=200, mvn_block=50, np_studies=60, np_block=20, boot_resamples=40, boot_block=10,
                    a2_levels=(3, 6, 12), sign_patterns=4, b3_repeats=5)
CLASSES = {"support", "refute", "unclear", "not_available", "no_evidence", "descriptive", "not_interpreted",
           "C_sufficient", "A_necessary"}


# --- registry -------------------------------------------------------------------------------------------

def test_registry_has_14_diagnoses_and_3_prechecks():
    assert F.PRECHECKS == ("X-0a", "X-0b", "X-0c")
    assert len(F.DIAGNOSES) == 14
    assert [sum(1 for x in F.DIAGNOSES if x.startswith(f"X-{g}")) for g in "ABC"] == [5, 4, 5]
    for key, v in F.REGISTRY.items():
        need = {"hypothesis", "inputs", "statistic", "method"} | ({"pass"} if key in F.PRECHECKS else
                                                                    {"expected", "support", "refute"})
        assert need <= set(v), key
    for key in F.DIAGNOSES:
        if F.REGISTRY[key]["kind"] == "diagnosis":
            assert {"unclear", "distinguish"} <= set(F.REGISTRY[key]) or key == "X-C2", key
    assert F.registry_sha256() == F.registry_sha256()


def test_config_matches_the_plan_document():
    cfg = F.F4Config()
    assert (cfg.z3, cfg.z_gate, cfg.delta_mat, cfg.delta_sensitivity) == (3.0, 4.0, 0.02, (0.01, 0.03))
    assert cfg.a2_levels == (1250, 2500, 5000, 10000, 20000) and cfg.mvn_draws == 20000
    assert (cfg.sign_patterns, cfg.b3_repeats, cfg.boot_resamples) == (20, 5, 2000)
    doc = F.PLAN_DOC.read_text(encoding="utf-8")
    for (st, nm), h in F.EXPECTED_INPUTS.items():
        assert h[:8] in doc, (st, nm)
    assert F.F3_PRESPEC_SHA256 in doc


# --- classification and statistics ---------------------------------------------------------------------

def test_classify_effect_boundaries():
    c = F.classify_effect
    assert c(0.05, 0.001, 0.02, 3) == "support"
    assert c(0.02, 0.001, 0.02, 3) == "unclear"                 # equal to delta is not material
    assert c(0.003, 0.001, 0.02, 3) == "refute"                 # exactly z3 SE is Monte Carlo level
    assert c(0.0031, 0.001, 0.02, 3) == "unclear"
    assert c(0.05, 0.02, 0.02, 3) == "refute"                   # within 3 SE is Monte Carlo level (doc rule)
    assert c(0.01, 0.001, 0.02, 3) == "unclear"                 # beyond 3 SE but below delta
    assert c(-0.05, 0.001, 0.02, 3) == "refute"                 # one-sided: a negative effect is no support
    assert c(-0.05, 0.001, 0.02, 3, two_sided=True) == "support"
    assert c(-0.002, 0.001, 0.02, 3, two_sided=True) == "refute"
    for d in (0.01, 0.03):
        assert c(0.025, 0.001, d, 3) == ("support" if d == 0.01 else "unclear")
    assert F.combine(["support", "support"]) == "support" and F.combine(["support", "refute"]) == "unclear"


def test_paired_and_independent_differences():
    rng = random.Random(5)
    n = 500
    xs = [rng.random() < 0.3 for _ in range(n)]
    ys = [rng.random() < 0.2 if not x else rng.random() < 0.8 for x in xs]
    bx = sum(1 << i for i, v in enumerate(xs) if v)
    by = sum(1 << i for i, v in enumerate(ys) if v)
    e = [int(a) - int(b) for a, b in zip(xs, ys)]
    m = sum(e) / n
    var = sum(x * x for x in e) / n - m * m
    r = F.paired_diff(bx, by, n)
    assert r["diff"] == pytest.approx(m) and r["se"] == pytest.approx(math.sqrt(var / n))
    i = F.independent_diff(0.1, 100, 0.2, 400)
    assert i["se"] == pytest.approx(math.sqrt(0.09 / 100 + 0.16 / 400))
    f = F.far_ci(10, 200)
    assert f["estimate"] == 0.05 and f["wilson_lower"] < 0.05 < f["wilson_upper"]


def test_kurtosis_se_ratio_and_order_statistics():
    p = 13 / 1000
    col = [1.0] * 13 + [0.0] * 987
    assert F.kurtosis(col) == pytest.approx((1 - 3 * p * (1 - p)) / (p * (1 - p)))
    k = F.kurtosis(col)
    assert F.se_ratio_sd(k, k, 5000, 5000) == pytest.approx(math.sqrt(2 * (k - 1) / 20000))
    assert F.se_ratio_sd(k, k, 5000, 5000) > 0.08            # a fixed +-5 % band would flag sampling noise
    assert F.order_stat_sd(2000) == pytest.approx(0.004872, abs=1e-6)
    lo, hi = F.CHI2_4_SD_RATIO
    assert lo == pytest.approx(0.4215, abs=1e-4) and hi == pytest.approx(1.5401, abs=1e-4)


def test_binomial_pass_probability_is_exact():
    n, f = 60, 0.05
    brute = sum(math.comb(n, x) * f ** x * (1 - f) ** (n - x) for x in range(n + 1)
                if x / n <= 0.05 and F.wilson(x, n, K.Z95)[1] <= 0.3)
    assert F.binom_pass_probability(f, n, 0.05, 0.3) == pytest.approx(brute)
    p50 = F.binom_pass_probability(0.05, 20000, 0.05, 0.07)
    assert 0.45 < p50 < 0.56
    assert F.binom_pass_probability(0.045, 20000, 0.05, 0.07) > 0.99
    assert F.binom_pass_probability(0.055, 20000, 0.05, 0.07) < 0.01


# --- seeds ----------------------------------------------------------------------------------------------

def _small_plan():
    prior = {"fake": {1}}
    return K.seed_plan(SMALL3, prior, REPS3), prior


def test_f4_seed_plan_avoids_every_f3_and_prior_seed(monkeypatch):
    monkeypatch.setattr(K, "F3_CONFIG", SMALL3)
    f3plan, prior = _small_plan()
    owner = F.f3_owner(prior, f3plan)
    for st in K.STAGES:                                          # reserved V included
        p = f3plan["stages"][st]
        for _, rs in p["accepted"]:
            assert set(K.consumed_seeds(rs, SMALL3)) <= set(owner)
        assert {v["seed"] for v in p["stage_seeds"].values()} <= set(owner)
    plan = F.f4_seed_plan(SMALL4, owner)
    seeds = [v["seed"] for v in plan["stage_seeds"].values()]
    assert len(seeds) == len(set(seeds)) == len(F.f4_seed_names(SMALL4))
    assert not set(seeds) & set(owner)
    assert plan["sha256"] == F.f4_seed_plan(SMALL4, owner)["sha256"]
    first = F.f4_seed_names(SMALL4)[0]
    forced = F.f4_seed_plan(SMALL4, owner | {F.f4_seed(first, 0): "test"})
    assert forced["stage_seeds"][first]["attempt"] == 1 and forced["sha256"] != plan["sha256"]
    full = F.f4_seed_names(F.F4Config())
    assert len(full) == 20 + 20 + 20 + 2 * 41 + 5 * 40 and len(set(full)) == len(full)


def test_f4_seeds_use_their_own_label():
    assert F.f4_seed("crn.z.b0", 0) != K.stage_seed("D2", "crn.z.b0", 0)
    assert F.f4_seed("crn.z.b0", 0) == F.derived_seed(F.DA_SEED, "F4", "diag", "stage", "crn.z.b0", "0")


# --- simulation blocks ----------------------------------------------------------------------------------

def _cov(k, rho=0.3):
    return [[1.0 if i == j else rho for j in range(k)] for i in range(k)]


def _cal(k, S=50):
    return {"se_study": [math.sqrt(1.0 / S)] * k, "bonferroni_z": 3.0, "maxz_c": 2.8, "bmz_c": 2.7,
            "t2": {"eligible": False, "chol_study": None, "c_T": None}}


def _ss(cfg):
    return {n: {"seed": F.f4_seed(n, 0), "attempt": 0} for n in F.f4_seed_names(cfg)}


def test_crn_scenarios_share_draws_and_workers_and_order_do_not_matter():
    k, S = 6, 50
    cfg = F.F4Config(mvn_draws=120, mvn_block=40)
    low = F.cholesky_psd([[c / S for c in row] for row in _cov(k)])
    scen = [{"name": "a", "mean": [0.0] * k, "cov": "X", "scale": 1.0, "cal": "c"},
            {"name": "b", "mean": [0.0] * k, "cov": "X", "scale": 1.0, "cal": "c"},
            {"name": "big", "mean": [0.0] * k, "cov": "X", "scale": 2.0, "cal": "c"}]
    args = (scen, {"X": low}, {"c": _cal(k)}, cfg, _ss(cfg), k)
    b1, z1 = F.run_mvn(*args, workers=1)
    assert b1["a"] == b1["b"]                                    # same draws for every scenario (CRN)
    for c in K.CANDIDATES[:3]:
        assert b1["a"][c] & ~b1["big"][c] == 0                   # a scaled copy of the same draw alarms at least as often
    b2, z2 = F.run_mvn(*args, workers=2)
    b3, z3 = F.run_mvn(*args, workers=1, order=[2, 0, 1])
    assert b1 == b2 == b3 and z1 == z2 == z3 and len(z1) == 120
    dep = F.serial_dependence(z1)
    assert abs(dep["rho"][0]) < 4 / math.sqrt(len(z1))          # draws serially independent (diagnostic)


def test_crn_block_equals_the_f3_gaussian_study_model():
    k, S = 16, 50
    rng = random.Random(3)
    mean = [rng.uniform(-0.01, 0.01) for _ in range(k)]
    cov = _cov(k, 0.2)
    cal = _cal(k, S)
    f3 = K.mvn_eval_task(("x", mean, cov, S, 150, 12345, cal))["flags"]
    low = F.cholesky_psd([[c / S for c in row] for row in cov])
    _, bits, _ = F._mvn_block((0, 12345, 150, k, {"D": low}, [{"name": "x", "mean": mean, "cov": "D", "scale": 1.0,
                                                               "cal": "c"}], {"c": cal}))
    assert {c: bits["x"][c].bit_count() for c in K.CANDIDATES} == f3


def test_nonparametric_raw_and_centred_share_indices():
    rows = [[float(i % 3 == c) for c in range(4)] for i in range(30)]
    dbar = [sum(r[c] for r in rows) / 30 for c in range(4)]
    cal = _cal(4, 10) | {"se_study": [0.15] * 4}
    a = F._np_block((0, 99, 25, 10, rows, dbar, cal))
    assert a == F._np_block((0, 99, 25, 10, rows, dbar, cal))
    shifted = [[x + 1.0 for x in r] for r in rows]
    b = F._np_block((0, 99, 25, 10, shifted, [x + 1.0 for x in dbar], cal))
    assert a[2] == b[2]                                          # centring removes a constant shift


def _fake_recs(n, k, seed):
    rng = random.Random(seed)
    out = []
    for j in range(n):
        z = rng.gauss(0, 1)
        m = 0
        for i in range(k):
            if rng.random() < 0.15 + 0.1 * (z > 0.5):
                m |= 1 << i
        out.append({"candidate": j, "I": m, "pi": [0.15] * k})
    return out


def test_threshold_arithmetic_equals_f3_analyse_d1():
    k = len(cell_keys(SMALL3))
    recs = _fake_recs(200, k, 11)
    ref = {"rule": "theory"}
    names = K.stage_seed_names("D1", SMALL3)
    ss = {n: {"seed": 1000 + i, "attempt": 0} for i, n in enumerate(names)}
    want = K.analyse_D1(recs, SMALL3, ref, ss, workers=1)
    d = K.d_cols(K.bit_cols(K.masks_of(recs, "I"), k), recs, ref)
    nb = SMALL3.boot_resamples // SMALL3.boot_block
    seeds = {"mvn": ss["mvn.cal"]["seed"], "bmz": [ss[f"bmz.b{i}"]["seed"] for i in range(nb)],
             "t2": [ss[f"t2.b{i}"]["seed"] for i in range(nb)]}
    got = F.calibrate(d, SMALL3.study_reps, [0.0] * k, seeds, SMALL3.mvn_draws, SMALL3.boot_block,
                      SMALL3.cond_max, workers=1)
    assert got["se_study"] == want["se_study"] and got["maxz_c"] == want["maxz_c"] and got["bmz_c"] == want["bmz_c"]
    assert got["bonferroni_z"] == want["bonferroni_z"] and got["t2"]["eligible"] == want["t2"]["eligible"]
    if want["t2"]["eligible"]:
        assert got["t2"]["c_T"] == want["t2"]["c_T"] and got["t2"]["chol_study"] == want["t2"]["chol_study"]
    ms = [sum(c) / len(c) for c in d]
    cen = [[x - m for x in c] for c, m in zip(d, ms)]
    again = F.boot_thresholds(cen, want, seeds["bmz"], seeds["t2"], SMALL3.boot_block, workers=1)
    assert again["bmz_c"] == want["bmz_c"]                      # same seeds -> same bootstrap threshold
    if want["t2"]["eligible"]:
        assert again["t2"]["c_T"] == want["t2"]["c_T"]


# --- end to end on small synthetic F3 outputs ------------------------------------------------------------

def _tree_sha(root):
    return {str(p.relative_to(root)): K.sha256_file(p) for p in sorted(root.rglob("*")) if p.is_file()}


@pytest.fixture(scope="module")
def env(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    base = tmp_path_factory.mktemp("f4")
    try:
        mp.setattr(K, "F3_CONFIG", SMALL3)
        mp.setattr(K, "PLANNED_REPS", REPS3)
        mp.setattr(K, "prior_seed_sets", lambda *a: ({"fake": {1}}, K.F2_PLAN_SHA256))
        for d in ("da", "s1", "diag/dc"):
            (base / d).mkdir(parents=True)
        roots = ["--da-root", str(base / "da"), "--stage1", str(base / "s1"), "--dc-root", str(base / "diag" / "dc")]
        sha = K.prespec_sha256()
        f3 = base / "f3"
        f3.mkdir()

        def run3(stage, out, *extra):
            assert K.main(["run", "--stage", stage, "--out", str(out)] + roots + list(extra) + ["--prespec-sha", sha]) == 0

        run3("T", f3 / "t")
        io = ["--reference", str(f3 / "t" / "reference.json"), "--effects", str(f3 / "t" / "effects.json")]
        run3("D1", f3 / "d1", *io)
        run3("D2", f3 / "d2", *io, "--calibration", str(f3 / "d1" / "calibration.json"))
        mp.setattr(F, "F4_CONFIG", SMALL4)
        mp.setattr(F, "EXPECTED_INPUTS", None)
        small_plan = K.seed_plan(SMALL3, {"fake": {1}}, REPS3)
        mp.setattr(F, "F3_PLAN_SHA256", small_plan["sha256"])
        mp.setattr(F, "F4_PLAN_SHA256", F.f4_seed_plan(SMALL4, F.f3_owner({"fake": {1}}, small_plan))["sha256"])
        yield {"base": base, "f3": f3, "mp": mp}
    finally:
        mp.undo()


def _args(env, out, *extra, workers=1, plan_sha=None):
    b, f3 = env["base"], env["f3"]
    return ["run", "--out", str(out), "--f3-root", str(f3), "--t-dir", str(f3 / "t"), "--d1-dir", str(f3 / "d1"),
            "--d2-dir", str(f3 / "d2"), "--stage1", str(b / "s1"), "--dc-root", str(b / "diag" / "dc"),
            "--plan-sha", plan_sha or K.sha256_file(F.PLAN_DOC), "--workers", str(workers)] + list(extra)


@pytest.fixture(scope="module")
def runs(env):
    before = _tree_sha(env["f3"])
    o = env["base"] / "out"
    rc = {"w1": F.main(_args(env, o / "w1")), "w2": F.main(_args(env, o / "w2", workers=2)),
          "sens": F.main(_args(env, o / "sens", "--sensitivity"))}
    return {"rc": rc, "out": o, "before": before}


def _j(p):
    return json.loads(p.read_text(encoding="utf-8"))


def test_end_to_end_prechecks_classification_and_files(env, runs):
    assert runs["rc"] == {"w1": 0, "w2": 0, "sens": 0}         # prechecks pass on the synthetic F3 outputs
    o = runs["out"] / "w1"
    res, cls = _j(o / "f4diag.json"), _j(o / "classification_table.json")
    assert res["prechecks"]["X-0a"]["passed"]                    # exact reproduction of the F3 D2 alarm counts
    assert len(res["prechecks"]["X-0a"]["counts"]) == 16 and len(res["prechecks"]["X-0b"]["rows"]) == 16
    assert res["gate_passed"] == (runs["rc"]["w1"] == 0)
    c = cls["classification"]
    assert set(F.DIAGNOSES) <= set(c) and c["matrix"]["row"] in {"1", "2", "3", "4", "undetermined", "not_interpreted"}
    labels = []
    for key in F.DIAGNOSES:
        v = c[key]
        for fld in ("class", "overall"):
            if fld in v:
                labels.append(v[fld])
        for x in v.get("per_criterion", {}).values():
            if "class" in x:
                labels.append(x["class"])
    assert labels and set(labels) <= CLASSES
    assert "SYNTHETIC / NOT_EVIDENCE" in res["evidence"] and "SYNTHETIC / NOT_EVIDENCE" in cls["evidence"]
    for line in (o / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ")
        assert K.sha256_file(o / name) == digest
    man = _j(o / "manifest.json")
    assert man["f3_prespec_sha256"] == F.F3_PRESPEC_SHA256 and man["inputs_sha256_before"] == man["inputs_sha256_after"]
    assert len(man["f4_seed_plan"]["sha256"]) == 64 and man["registry_sha256"] == F.registry_sha256()
    d = res["descriptive"]
    assert set(d["independence"]) >= {"T", "D1", "D2", "crn_draws_z0"}
    assert set(d["X-C4"]) == {"0.04", "0.045", "0.05", "0.055"}
    assert set(d["X-C2"]) == {"bonferroni", "maxz", "bmz"}
    a2 = c["X-A2"]["per_criterion"]["maxz"] if "per_criterion" in c["X-A2"] else c["X-A2"]["values"]["per_criterion"]["maxz"]
    assert a2["levels"] == [3, 6, 12] and len(a2["M2"]) == 3


def test_workers_and_sensitivity_do_not_change_the_results(env, runs):
    o = runs["out"]
    for nm in ("f4diag.json", "classification_table.json"):
        assert (o / "w1" / nm).read_bytes() == (o / "w2" / nm).read_bytes()
    s = _j(o / "sens" / "f4diag.json")["sensitivity"]
    assert set(s) == {"note", "0.01", "0.03"} and "exploratory" in s["note"]
    assert s["0.01"]["delta_mat"] == 0.01 and s["0.03"]["delta_mat"] == 0.03
    assert _j(o / "sens" / "classification_table.json") == _j(o / "w1" / "classification_table.json")
    assert _j(o / "w1" / "f4diag.json")["sensitivity"] is None


def test_f3_inputs_are_left_unchanged(env, runs):
    assert _tree_sha(env["f3"]) == runs["before"]


def test_output_and_input_protection(env, runs, tmp_path):
    with pytest.raises(SystemExit, match="inside"):
        F.main(_args(env, env["f3"] / "x"))
    with pytest.raises(SystemExit, match="existing"):
        F.main(_args(env, runs["out"] / "w1"))
    with pytest.raises(SystemExit, match="plan-sha"):
        F.main(_args(env, tmp_path / "a", plan_sha="0" * 64))
    env["mp"].setattr(F, "EXPECTED_INPUTS", {("T", "f3_records.json"): "0" * 64})
    try:
        with pytest.raises(SystemExit, match="expected"):
            F.main(_args(env, tmp_path / "b"))
    finally:
        env["mp"].setattr(F, "EXPECTED_INPUTS", None)
    assert not (tmp_path / "a").exists() and not (tmp_path / "b").exists()


def test_tampered_input_is_refused(env, tmp_path):
    import shutil
    f3 = tmp_path / "f3copy"
    shutil.copytree(env["f3"], f3)
    p = f3 / "d2" / "f3.json"
    p.write_bytes(p.read_bytes() + b" ")
    a = _args(env, tmp_path / "o")
    a[a.index("--f3-root") + 1] = str(f3)
    for k in ("--t-dir", "--d1-dir", "--d2-dir"):
        a[a.index(k) + 1] = str(f3 / Path(a[a.index(k) + 1]).name)
    with pytest.raises(SystemExit, match="SHA256SUMS"):
        F.main(a)
    assert not (tmp_path / "o").exists()


def test_failed_precheck_marks_everything_not_interpreted(env, tmp_path, monkeypatch):
    real = K.mvn_eval_task

    def off_by_one(args):
        r = real(args)
        return r | {"flags": {c: v + 1 for c, v in r["flags"].items()}}

    monkeypatch.setattr(K, "mvn_eval_task", off_by_one)
    assert F.main(_args(env, tmp_path / "g")) == 6
    c = _j(tmp_path / "g" / "classification_table.json")["classification"]
    assert c["matrix"]["row"] == "not_interpreted"
    assert all(c[key]["class"] == "not_interpreted" for key in F.DIAGNOSES)
    assert not _j(tmp_path / "g" / "f4diag.json")["prechecks"]["X-0a"]["passed"]


def test_registry_and_seedplan_commands(env, capsys):
    assert F.main(["registry"]) == 0
    assert json.loads(capsys.readouterr().out)["sha256"] == F.registry_sha256()
    b = env["base"]
    assert F.main(["seedplan", "--stage1", str(b / "s1"), "--dc-root", str(b / "diag" / "dc")]) == 0
    assert len(json.loads(capsys.readouterr().out)["f4_seed_plan_sha256"]) == 64


# --- F3 untouched ---------------------------------------------------------------------------------------

def test_f3_prespec_is_the_frozen_one_and_f4_never_assigns_into_f3():
    assert K.prespec_sha256() == F.F3_PRESPEC_SHA256 and K.PRESPEC["status"] == "frozen"
    src = Path(F.__file__).read_text(encoding="utf-8")
    assert not re.search(r"\bK\.[A-Za-z_][A-Za-z0-9_]*\s*=(?!=)", src)
    assert "setattr(K" not in src and "open(" not in src.replace("path.open(\"a\"", "")
