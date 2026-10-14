"""F3 engine-check criterion study (SYNTHETIC / NOT_EVIDENCE): replication masks and planted errors, seed plan,
shrinkage covariance and its numerical checks, the R-B rule, the stage flow T -> D1 -> D2 -> V with the
pre-specification gate, reproducibility across workers, and the checkpoint tests CK1-CK11 of the draft (9.2)."""

import json
import math
import os
import random
import shutil
from pathlib import Path

import pytest

from moneylab.research.v06 import f3check as K
from moneylab.research.v06.f2check import cell_keys

SMALL = K.F3Config(windows=(300,), blocks=(5.0, 20.0), bootstrap=39, study_reps=50, mvn_draws=300, chunk=4,
                   unc_resamples=8, unc_draws=50, boot_resamples=40, boot_block=10, kappa_grid=(0.9, 0.95),
                   e_deltas=(0.005, 0.015), k3_reps=1, engine_reps=1, vb2_resamples=19, bench_chunk=4,
                   bench_k3_reps=2)
REPS = {"bench": 8, "T": 12, "D1": 12, "D2": 12, "V": 12}
RESULT_FILES = ("f3.json", "f3_records.json")


@pytest.fixture
def small(monkeypatch):
    monkeypatch.setattr(K, "F3_CONFIG", SMALL)
    monkeypatch.setattr(K, "PLANNED_REPS", REPS)
    monkeypatch.setattr(K, "prior_seed_sets", lambda *a: ({"fake": {1}}, K.F2_PLAN_SHA256))
    return SMALL


@pytest.fixture
def frozen(monkeypatch, small):
    monkeypatch.setattr(K, "PRESPEC", K.PRESPEC | {"status": "frozen"})
    return K.prespec_sha256()


def _roots(tmp_path):
    for d in ("da", "s1", "diag/dc"):
        (tmp_path / d).mkdir(parents=True, exist_ok=True)
    return ["--da-root", str(tmp_path / "da"), "--stage1", str(tmp_path / "s1"), "--dc-root", str(tmp_path / "diag" / "dc")]


def _run(tmp_path, stage, out, *extra, workers=1, sha=None):
    a = ["run", "--stage", stage, "--out", str(out), "--workers", str(workers)] + _roots(tmp_path) + list(extra)
    if sha:
        a += ["--prespec-sha", sha]
    return K.main(a)


def _bytes(out, names=RESULT_FILES):
    return {n: (out / n).read_bytes() for n in names}


def _rec(stage="T", j=0, vb=True, kappas=(0.9,), k3=True, engine=True):
    return K.rep_task((stage, j, K.rep_seed(stage, j), SMALL, vb, kappas, k3, engine))


# --- one replication ------------------------------------------------------------------------------------

def test_replication_masks_and_independent_references():
    r = _rec()
    keys = cell_keys(SMALL)
    assert len(keys) == 16 and len(r["pi"]) == 16 and all(0 <= p <= 1 for p in r["pi"])
    assert r["generator_identical"] and r["k3"] and all(r["k3"]) and r["engine_mismatches"] == []
    assert r["kappa"]["0.9"] == r["bugs"]["B6"]                        # E(0.9) is B6 by definition
    for i, (_, kind, _, _, tail) in enumerate(keys):
        bit = lambda m: (m >> i) & 1                                     # noqa: E731
        if kind == "h1":
            assert bit(r["vbugs"]["VB1"]) == bit(r["I"])                 # VB1 touches fut cells only
        if tail == "opposite":
            assert bit(r["vbugs"]["VB3"]) == bit(r["I"])                 # VB3 touches reject cells only
        else:
            assert bit(r["vbugs"]["VB3"]) <= bit(r["I"])                 # min(1, 2p) can only remove rejections
    assert r == _rec()                                                   # same seed, same replication


def test_vb2_with_every_resample_equals_the_engine(monkeypatch):
    full = K.F3Config(**{**SMALL.__dict__, "vb2_resamples": SMALL.bootstrap})
    r = K.rep_task(("T", 3, K.rep_seed("T", 3), full, True, (), False, False))
    assert r["vbugs"]["VB2"] == r["I"] and r["kappa"] == {}


def test_bench_settings_leave_the_main_stages_alone():
    cfg = K.F3Config()
    assert (cfg.chunk_for("bench"), cfg.k3_for("bench")) == (33, 22)
    for st in K.MAIN_STAGES:
        assert (cfg.chunk_for(st), cfg.k3_for(st)) == (250, 5)
    assert K.stage_flags("bench", 21, cfg, {})[2] and not K.stage_flags("bench", 22, cfg, {})[2]
    assert K.stage_flags("T", 4, cfg, {})[2] and not K.stage_flags("T", 5, cfg, {})[2]
    names = K.stage_seed_names("bench", cfg)
    assert "unc.r199" in names and "unc.r200" not in names and "unc.r200" not in K.stage_seed_names("V", cfg)


def test_d_stages_do_not_compute_held_out_errors():
    r = K.rep_task(("D2", 0, K.rep_seed("D2", 0), SMALL, *K.stage_flags("D2", 0, SMALL, {})))
    assert r["vbugs"] == {} and r["kappa"] == {}


# --- seeds ----------------------------------------------------------------------------------------------

def test_seed_plan_excludes_prior_seeds_and_separates_stages():
    hit = K.consumed_seeds(K.rep_seed("T", 0), SMALL)[3]
    plan = K.seed_plan(SMALL, {"F2": {hit}}, REPS)
    t = plan["stages"]["T"]
    assert t["excluded"][0]["index"] == 0 and t["excluded"][0]["collides_with"] == ["F2"]
    assert [j for j, _ in t["accepted"]][:2] == [1, 2] and len(t["accepted"]) == REPS["T"]
    seen = {hit}
    for st, p in plan["stages"].items():
        for _, rs in p["accepted"]:
            s = set(K.consumed_seeds(rs, SMALL))
            assert not s & seen
            seen |= s
        for v in p["stage_seeds"].values():
            assert v["seed"] not in seen
            seen.add(v["seed"])
    assert plan["sha256"] == K.seed_plan(SMALL, {"F2": {hit}}, REPS)["sha256"]
    assert set(plan["stages"]["V"]["stage_seeds"]) >= {"unc.draws", "unc.r0", "mvn.VB3", "mvn.E0.015"}
    assert K.seed_difference_structure(plan)["pairs"] >= 12


@pytest.mark.skipif(not os.environ.get("MONEYLAB_V06_STAGE1"), reason="needs the Stage 1 directory")
def test_f3_seed_plan_reserves_every_f2_seed():
    stage1 = Path(os.environ["MONEYLAB_V06_STAGE1"])
    diag = stage1.parent.parent / "research_v06_diag"
    prior, f2_sha = K.prior_seed_sets(stage1, diag)
    assert f2_sha == K.F2_PLAN_SHA256
    plan = K.seed_plan(K.F3_CONFIG, prior, K.PLANNED_REPS)
    used = set().union(*prior.values())
    for p in plan["stages"].values():
        for _, rs in p["accepted"]:
            assert not set(K.consumed_seeds(rs, K.F3_CONFIG)) & used


# Seed plan before O2 (bench had the stage seeds unc.r200..unc.r399 of the R = 400 comparison, appended after
# the V names) and after it, as recorded in the P3 bench run A and the O1/O2 runs. The main stages must not move.
PLAN_SHA_BEFORE_O2 = "e999802f102984dc63be8b76dd2c1692f3fd5323d04ee185abc1cd418cbf26e6"
PLAN_SHA_AFTER_O2 = "76cd070497c9aa76ce061fa9a6826cc7cbdb3d2cd40e441b7364dcf648d32624"
STAGE_PLAN_SHA = {"T": "9fc0c5cc6115a95c97c12093d825f38ff2261a508ace08c0589faa40ac3b9a12",
                  "D1": "45f649d6a5294605453da99db5bd16478851915cbe662188b278c0806710e05e",
                  "D2": "a85ca66a8a57b0e8d3122b75f12e0dcd7266bd1eb1c7ebfba5ff78c5c80e0bc0",
                  "V": "499be5584fbb7a4a91c24581ffe63c0ea17eaec39f9deac4b75a16571354885b"}


@pytest.mark.skipif(not os.environ.get("MONEYLAB_V06_STAGE1"), reason="needs the Stage 1 directory")
def test_o2_bench_seed_removal_leaves_the_main_stage_plans_unchanged(monkeypatch):
    stage1 = Path(os.environ["MONEYLAB_V06_STAGE1"])
    prior, _ = K.prior_seed_sets(stage1, stage1.parent.parent / "research_v06_diag")
    after = K.seed_plan(K.F3_CONFIG, prior, K.PLANNED_REPS)
    names = K.stage_seed_names
    monkeypatch.setattr(K, "stage_seed_names", lambda st, cfg: names(st, cfg) + (
        [f"unc.r{r}" for r in range(cfg.unc_resamples, 400)] if st == "bench" else []))
    before = K.seed_plan(K.F3_CONFIG, prior, K.PLANNED_REPS)
    assert (before["sha256"], after["sha256"]) == (PLAN_SHA_BEFORE_O2, PLAN_SHA_AFTER_O2)   # faithful rebuild
    assert before["stages"]["bench"]["accepted"] == after["stages"]["bench"]["accepted"]
    for st in K.MAIN_STAGES:
        assert before["stages"][st] == after["stages"][st]          # accepted, excluded, candidates, stage seeds
        assert all(v["attempt"] == 0 for v in after["stages"][st]["stage_seeds"].values())
    assert {st: K._sha_bytes(K.canonical(after["stages"][st])) for st in K.MAIN_STAGES} == STAGE_PLAN_SHA


# --- linear algebra and the T^2 checks (E-3) --------------------------------------------------------------

def _cols(rng, n, k, rho=0.5):
    out = [[0.0] * n for _ in range(k)]
    for r in range(n):
        z0 = rng.gauss(0, 1)
        for c in range(k):
            out[c][r] = rho * z0 + rng.gauss(0, 1)
    return out


def test_shrinkage_matches_the_formula_written_out():
    rng = random.Random(7)
    cols = _cols(rng, 60, 4)
    sh = K.shrinkage_covariance(cols)
    n, k = 60, 4
    ms = [sum(c) / n for c in cols]
    num = den = 0.0
    for i in range(k):
        for j in range(k):
            if i == j:
                continue
            w = [(cols[i][r] - ms[i]) * (cols[j][r] - ms[j]) for r in range(n)]
            wb = sum(w) / n
            num += n / (n - 1) ** 3 * sum((x - wb) ** 2 for x in w)
            den += (sum(w) / (n - 1)) ** 2
    assert math.isclose(sh["lambda_raw"], num / den, rel_tol=1e-12) and 0 <= sh["lambda"] <= 1
    for i in range(k):
        assert sh["shrunk"][i][i] == sh["sample"][i][i]
        for j in range(k):
            assert sh["shrunk"][i][j] == sh["shrunk"][j][i]
            if i != j:
                assert math.isclose(sh["shrunk"][i][j], (1 - sh["lambda"]) * sh["sample"][i][j], rel_tol=1e-12)


def test_matrix_checks_detect_every_failure():
    good = [[2.0, 1.0], [1.0, 2.0]]
    c = K.matrix_checks(good, 1e8)
    assert c["passed"] and math.isclose(c["eigen_min"], 1.0) and math.isclose(c["eigen_max"], 3.0)
    assert math.isclose(c["condition_number"], 3.0)
    assert K.matrix_checks([[1.0, 1.0], [1.0, 1.0]], 1e8)["failures"] != []          # singular
    assert "symmetric" in K.matrix_checks([[2.0, 1.0], [0.5, 2.0]], 1e8)["failures"]
    assert "variances_positive" in K.matrix_checks([[0.0, 0.0], [0.0, 1.0]], 1e8)["failures"]
    assert "condition_ok" in K.matrix_checks([[1.0, 0.0], [0.0, 1e-10]], 1e8)["failures"]


def test_t2_by_cholesky_equals_the_explicit_inverse():
    a = [[4.0, 1.0, 0.5], [1.0, 3.0, 0.2], [0.5, 0.2, 2.0]]
    v = [0.3, -0.7, 1.1]
    low = K.cholesky_strict(a)
    u = K.forward_sub(low, v)
    det = (a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1]) - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
           + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]))
    cof = [[(a[(j + 1) % 3][(i + 1) % 3] * a[(j + 2) % 3][(i + 2) % 3] - a[(j + 1) % 3][(i + 2) % 3] * a[(j + 2) % 3][(i + 1) % 3])
            for j in range(3)] for i in range(3)]
    inv = [[cof[i][j] / det for j in range(3)] for i in range(3)]
    direct = sum(v[i] * inv[i][j] * v[j] for i in range(3) for j in range(3))
    assert math.isclose(sum(x * x for x in u), direct, rel_tol=1e-12)
    assert K.cholesky_strict([[1.0, 2.0], [2.0, 1.0]]) is None


# --- R-B rule ------------------------------------------------------------------------------------------

def test_rb_rule_adopts_without_refutation_and_rejects_a_clear_excess():
    rng = random.Random(3)
    calm = [[rng.gauss(0.0, 0.2) for _ in range(4000)] for _ in range(3)]
    rb = K.rb_test(calm, ["a", "b", "c"], [0.008] * 3)
    assert rb["adopt_theory"] and "not a demonstration of equivalence" in rb["meaning"]
    off = calm[:2] + [[x + 0.05 for x in calm[2]]]
    rb2 = K.rb_test(off, ["a", "b", "c"], [0.008] * 3)
    assert not rb2["adopt_theory"] and rb2["rejected"] == ["c"]


def _old_unc_task(seed):
    """The resample alarm rates exactly as before O1: every candidate evaluated, the selected one read."""
    D = K._UNC
    n, k = D["n"], D["k"]
    rng = random.Random(seed)
    w = [0] * n
    for _ in range(n):
        w[rng.randrange(n)] += 1
    pim = [sum(wi * pv for wi, pv in zip(w, col)) / n for col in D["pi"]]
    out = {}
    for sc, info in D["scenarios"].items():
        mu = [sum(w[r] for r in info["ones"][c]) / n - pim[c] + info["shift"][c] for c in range(k)]
        hits = sum(K.crit_flags([a + b for a, b in zip(mu, lz)], D["cal"])[D["crit"]] for lz in D["lz"][info["cov"]])
        out[sc] = [hits / len(D["lz"][info["cov"]])]
    return out


def test_o1_single_criterion_resampling_is_bit_identical():
    rng = random.Random(11)
    n, k = 60, 6
    a = [[rng.gauss(0, 1) for _ in range(k)] for _ in range(k)]
    cov = [[sum(a[i][m] * a[j][m] for m in range(k)) / k + (0.5 if i == j else 0.0) for j in range(k)] for i in range(k)]
    chol = K.cholesky_strict([[c / 40 for c in row] for row in cov])
    se = [math.sqrt(cov[i][i] / 40) for i in range(k)]
    masks = [rng.getrandbits(k) for _ in range(n)]
    pi = [[rng.random() * 0.6 for _ in range(n)] for _ in range(k)]
    lz = [[rng.gauss(0, 0.15) for _ in range(k)] for _ in range(300)]
    cal = {"se_study": se, "bonferroni_z": 2.6, "maxz_c": 2.4, "bmz_c": 2.5,
           "t2": {"eligible": True, "chol_study": chol, "c_T": 12.0}}
    scen = {"correct": {"ones": [[r for r, m in enumerate(masks) if (m >> c) & 1] for c in range(k)], "cov": "x",
                        "shift": [0.0] * k},
            "shifted": {"ones": [[r for r, m in enumerate(masks) if (m >> c) & 1] for c in range(k)], "cov": "x",
                        "shift": [0.05] * k}}
    rates = set()
    for crit in K.CANDIDATES:
        K._unc_init({"n": n, "k": k, "pi": pi, "empirical": None, "scenarios": scen, "lz": {"x": lz}, "cal": cal,
                     "crit": crit})
        for seed in range(5):
            new = K._unc_task((seed,))
            assert new == _old_unc_task(seed)
            rates |= {v[0] for v in new.values()}
    assert len(rates) > 4                                             # the comparison is not degenerate
    for v in lz[:50]:
        for crit in K.CANDIDATES:
            assert K.crit_hit(v, cal, crit) == K.crit_flags(v, cal)[crit]


def test_far_and_power_targets_are_the_registered_ones():
    f = K.far_summary(980, 20000)                                     # 0.049, upper ~0.0515
    assert f["operating_target_met"] and not f["strict_target_met"]
    assert K.far_summary(900, 20000)["strict_target_met"]             # 0.045, upper ~0.0474
    assert not K.far_summary(1100, 20000)["operating_target_met"]     # 0.055
    p = K.power_summary(16400, 20000)                                 # 0.82, lower ~0.815
    assert p["target_met"] and not K.power_summary(16000, 20000)["target_met"]


# --- stage flow, gate and reproducibility -------------------------------------------------------------

@pytest.mark.parametrize("stage", K.MAIN_STAGES)
def test_main_stages_refuse_a_draft(tmp_path, small, monkeypatch, stage):
    # independent of the module's own status, so it holds before and after the freeze
    monkeypatch.setattr(K, "PRESPEC", K.PRESPEC | {"status": "draft"})
    for sha in (None, K.prespec_sha256()):                              # even with the matching SHA
        with pytest.raises(SystemExit, match="draft"):
            _run(tmp_path, stage, tmp_path / "t", sha=sha)
    assert not (tmp_path / "t").exists()


@pytest.mark.parametrize("stage", K.MAIN_STAGES)
def test_wrong_or_missing_prespec_sha_refused(tmp_path, frozen, stage):
    for sha in (None, "0" * 64, frozen[:-1] + ("0" if frozen[-1] != "0" else "1")):
        with pytest.raises(SystemExit, match="prespec-sha"):
            _run(tmp_path, stage, tmp_path / "t", sha=sha)
    assert not (tmp_path / "t").exists()


def test_frozen_with_the_right_sha_runs(tmp_path, frozen, capsys):
    assert _run(tmp_path, "T", tmp_path / "t", sha=frozen) == 0
    man = json.loads((tmp_path / "t" / "manifest.json").read_text(encoding="utf-8"))
    hdr = json.loads((tmp_path / "t" / "run_header.json").read_text(encoding="utf-8"))
    assert man["prespec_sha256"] == hdr["prespec_sha256"] == frozen and man["prespec_status"] == "frozen"
    for nm in ("reference.json", "effects.json"):
        assert json.loads((tmp_path / "t" / nm).read_text(encoding="utf-8"))["prespec_sha256"] == frozen


def test_bench_runs_in_either_status(tmp_path, small, monkeypatch, capsys):
    for st in ("draft", "frozen"):
        monkeypatch.setattr(K, "PRESPEC", K.PRESPEC | {"status": st})
        assert _run(tmp_path, "bench", tmp_path / st) == 0
    assert _bytes(tmp_path / "draft", ("f3_records.json",)) == _bytes(tmp_path / "frozen", ("f3_records.json",))


def test_flow_T_D1_D2_V_and_workers_reproducibility(tmp_path, frozen, capsys):
    assert _run(tmp_path, "T", tmp_path / "t1", sha=frozen) == 0
    assert _run(tmp_path, "T", tmp_path / "t2", workers=2, sha=frozen) == 0
    names = RESULT_FILES + ("reference.json", "effects.json")
    assert _bytes(tmp_path / "t1", names) == _bytes(tmp_path / "t2", names)       # workers 1 == workers 2
    ref, eff = tmp_path / "t1" / "reference.json", tmp_path / "t1" / "effects.json"
    r = json.loads(ref.read_text(encoding="utf-8"))
    assert r["rule"] in ("theory", "empirical") and "not a demonstration" in r["rule_meaning"]
    e = json.loads(eff.read_text(encoding="utf-8"))
    assert e["effects"]["VB2"]["class"] == "negative_control" and set(e["E"]) == {"E0.005", "E0.015"}
    assert e["E"]["E0.015"]["class"] == "primary" and e["E"]["E0.005"]["class"] == "secondary"
    with pytest.raises(SystemExit, match="needs --reference"):
        _run(tmp_path, "D1", tmp_path / "d1x", sha=frozen)
    io = ["--reference", str(ref), "--effects", str(eff)]
    assert _run(tmp_path, "D1", tmp_path / "d1", *io, sha=frozen) == 0
    assert _run(tmp_path, "D1", tmp_path / "d1w", *io, workers=2, sha=frozen) == 0
    assert _bytes(tmp_path / "d1", names[:2] + ("calibration.json",)) == \
        _bytes(tmp_path / "d1w", names[:2] + ("calibration.json",))
    cal = tmp_path / "d1" / "calibration.json"
    c = json.loads(cal.read_text(encoding="utf-8"))
    assert c["t2"]["checks_shrunk"]["symmetric"] is True and 0 <= c["t2"]["lambda"] <= 1
    assert set(c["t2"]["checks_shrunk"]) >= {"positive_definite", "condition_ok", "cholesky", "variances_positive"}
    assert _run(tmp_path, "D2", tmp_path / "d2", *io, "--calibration", str(cal), sha=frozen) == 0
    sel_p = tmp_path / "d2" / "selection.json"
    sel = json.loads(sel_p.read_text(encoding="utf-8"))
    d2 = json.loads((tmp_path / "d2" / "f3.json").read_text(encoding="utf-8"))["D2"]
    assert sel["selected"] is None or sel["selected"] in sel["eligible"]
    for cnd, x in d2["candidates"].items():                            # eligibility follows the registered rule
        want = x["far"]["operating_target_met"] and all(h["wilson_upper"] <= 0.07 for h in x["h4"].values()) \
            and (cnd != "t2" or c["t2"]["eligible"])
        assert x["eligible"] == want
    vio = io + ["--calibration", str(cal), "--selection", str(sel_p)]
    if sel["selected"] is None:
        assert _run(tmp_path, "V", tmp_path / "v0", *vio, sha=frozen) == 4      # stop rule: no V
        forced = sel | {"selected": "maxz"}
        sel_p = tmp_path / "forced_selection.json"                           # exercise the V code path only
        sel_p.write_text(json.dumps(forced), encoding="utf-8")
        vio = io + ["--calibration", str(cal), "--selection", str(sel_p)]
    assert _run(tmp_path, "V", tmp_path / "v", *vio, sha=frozen) == 0
    v = json.loads((tmp_path / "v" / "f3.json").read_text(encoding="utf-8"))["V"]
    assert v["primary_result"] == (v["F3-H2"]["operating_met"] and v["F3-H3"]["met"])
    assert v["F3-H2"]["far"]["upper"] >= v["F3-H2"]["far"]["wilson_upper"]
    for it in v["F3-H3"]["items"].values():
        assert it["lower"] <= it["wilson_lower"] and it["met"] == (it["estimate"] >= 0.8 and it["lower"] >= 0.8)
    assert "VB2" in v["negative_control"]
    man = json.loads((tmp_path / "v" / "manifest.json").read_text(encoding="utf-8"))
    assert man["prespec_sha256"] == frozen and man["seed_check"]["stage"] == "V"
    for line in (tmp_path / "v" / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ")
        assert K.sha256_file(tmp_path / "v" / name) == digest
    bad = tmp_path / "bad_cal.json"                                       # broken input chain
    bad.write_text(json.dumps(c | {"reference_sha256": "0" * 64}), encoding="utf-8")
    with pytest.raises(SystemExit, match="does not belong"):
        _run(tmp_path, "D2", tmp_path / "d2b", *io, "--calibration", str(bad), sha=frozen)
    with pytest.raises(SystemExit, match="not a"):
        _run(tmp_path, "D2", tmp_path / "d2c", "--reference", str(eff), "--effects", str(eff),
             "--calibration", str(cal), sha=frozen)
    capsys.readouterr()


def test_bench_runs_every_stage_on_its_own_replications(tmp_path, small, capsys):
    log = tmp_path / "bench.progress.jsonl"
    assert _run(tmp_path, "bench", tmp_path / "b", "--progress", str(log)) == 0
    res = json.loads((tmp_path / "b" / "f3.json").read_text(encoding="utf-8"))
    man = json.loads((tmp_path / "b" / "manifest.json").read_text(encoding="utf-8"))
    assert {"bench_D1_s", "bench_D2_s", "bench_V_s"} <= set(man["timing"]) and not any("unc_R" in k for k in man["timing"])
    assert "never evidence" in res["bench_note"] and "unc_compare" not in res and "far_resample_q95" in res["V_on_bench"]
    assert man["checkpoint"]["chunk_size"] == 4 and (tmp_path / "b" / "segment_00.json").exists()
    assert not (tmp_path / "b" / "reference.json").exists()
    phases = [json.loads(x)["phase"] for x in log.read_text(encoding="utf-8").splitlines()]
    assert phases[0] == "replications_start" and phases[-1] == "written"
    capsys.readouterr()


# --- checkpoint tests CK1-CK11 ------------------------------------------------------------------------

def _bench(tmp_path, out, *extra, workers=1):
    return _run(tmp_path, "bench", out, *extra, workers=workers)


@pytest.fixture
def straight(tmp_path, small, capsys):
    assert _bench(tmp_path, tmp_path / "straight") == 0
    capsys.readouterr()
    return _bytes(tmp_path / "straight")


def test_ck1_stop_after_one_chunk_and_resume_gives_the_same_bytes(tmp_path, straight, capsys):
    out = tmp_path / "ck1"
    assert _bench(tmp_path, out, "--stop-after-chunks", "1") == 3
    assert len(K.read_ledger(out / "ledger.jsonl")) == 1 and not (out / "f3.json").exists()
    assert _bench(tmp_path, out, "--resume") == 0
    assert _bytes(out) == straight
    capsys.readouterr()


def test_ck2_stop_after_every_chunk(tmp_path, straight, capsys):
    out = tmp_path / "ck2"
    assert _bench(tmp_path, out, "--stop-after-chunks", "1") == 3
    assert _bench(tmp_path, out, "--resume", "--stop-after-chunks", "1") == 0      # 2 chunks: the last one ends it
    assert _bytes(out) == straight
    capsys.readouterr()


def test_ck3_spot_recomputation_checks_a_finished_chunk(tmp_path, small, capsys):
    out = tmp_path / "ck3"
    assert _bench(tmp_path, out, "--stop-after-chunks", "1") == 3
    capsys.readouterr()
    led = K.read_ledger(out / "ledger.jsonl")
    p = out / "chunks" / led[0]["chunk"]
    obj = json.loads(p.read_bytes())
    obj["records"][0]["pi"][0] += 1e-9                                  # consistent ledger, wrong content
    data = K.canonical(obj)
    p.write_bytes(data)
    (out / "ledger.jsonl").write_text(json.dumps(led[0] | {"sha256": K._sha_bytes(data)}, sort_keys=True) + "\n",
                                      encoding="utf-8")
    assert _bench(tmp_path, out, "--resume") == 5
    assert "spot recomputation" in capsys.readouterr().err and p.read_bytes() == data


def test_ck4_resume_with_another_worker_count(tmp_path, straight, capsys):
    out = tmp_path / "ck4"
    assert _bench(tmp_path, out, "--stop-after-chunks", "1") == 3
    assert _bench(tmp_path, out, "--resume", workers=2) == 0
    assert _bytes(out) == straight
    capsys.readouterr()


def test_ck5_tampered_chunk_is_refused_and_left_alone(tmp_path, small, capsys):
    out = tmp_path / "ck5"
    assert _bench(tmp_path, out, "--stop-after-chunks", "1") == 3
    p = next((out / "chunks").glob("c*.json"))
    data = bytearray(p.read_bytes())
    data[10] ^= 1
    p.write_bytes(bytes(data))
    assert _bench(tmp_path, out, "--resume") == 5
    assert "differs from the ledger" in capsys.readouterr().err and p.read_bytes() == bytes(data)


def test_ck6_header_mismatch_is_refused(tmp_path, small, monkeypatch, capsys):
    out = tmp_path / "ck6"
    assert _bench(tmp_path, out, "--stop-after-chunks", "1") == 3
    assert _bench(tmp_path, out, "--resume", "--reps", "4") == 5                 # different reps
    monkeypatch.setattr(K, "PRESPEC", K.PRESPEC | {"version": 99})
    assert _bench(tmp_path, out, "--resume") == 5                                # different pre-specification
    assert "run header differs" in capsys.readouterr().err


def test_ck7_a_chunk_is_never_written_twice(tmp_path):
    p = tmp_path / "c.json"
    K.write_exclusive(p, b"one")
    with pytest.raises(K.CheckpointError):
        K.write_exclusive(p, b"two")
    assert p.read_bytes() == b"one" and [x.name for x in tmp_path.iterdir()] == ["c.json"]
    (tmp_path / "chunks").mkdir()
    shutil.copy(p, tmp_path / "chunks" / K.chunk_name(0, 4))
    e = {"chunk": K.chunk_name(0, 4), "range": [0, 4], "sha256": K.sha256_file(p)}
    for _ in range(2):
        K.append_ledger(tmp_path / "ledger.jsonl", e)
    with pytest.raises(K.CheckpointError, match="twice"):
        K.verify_checkpoint(tmp_path, K.chunk_ranges(8, 4))


def test_ck8_orphan_chunk_is_not_adopted(tmp_path, small, capsys):
    out = tmp_path / "ck8"
    assert _bench(tmp_path, out, "--stop-after-chunks", "1") == 3
    done = next((out / "chunks").glob("c*.json"))
    other = [K.chunk_name(s, e) for s, e in K.chunk_ranges(REPS["bench"], SMALL.chunk) if K.chunk_name(s, e) != done.name]
    shutil.copy(done, out / "chunks" / other[0])
    assert _bench(tmp_path, out, "--resume") == 5
    assert "not adopted" in capsys.readouterr().err and (out / "chunks" / other[0]).exists()


def test_ck9_assembly_refuses_gaps_and_duplicates(tmp_path):
    (tmp_path / "chunks").mkdir()
    ranges = K.chunk_ranges(4, 2)
    done = {}
    for (s, e), cands in zip(ranges, ([0, 1], [1, 3])):                  # candidate 1 twice, 2 missing
        data = K.chunk_bytes("T", s, e, [{"candidate": c} for c in cands])
        (tmp_path / "chunks" / K.chunk_name(s, e)).write_bytes(data)
        done[K.chunk_name(s, e)] = {"sha256": K._sha_bytes(data)}
    with pytest.raises(K.CheckpointError, match="do not match the plan"):
        K.assemble(tmp_path, ranges, done, [0, 1, 2, 3])
    (tmp_path / "chunks" / K.chunk_name(2, 4)).write_bytes(b"{}")
    with pytest.raises(K.CheckpointError, match="changed"):
        K.assemble(tmp_path, ranges, done, [0, 1, 2, 3])


def test_ck10_protected_paths_and_finished_runs(tmp_path, small, capsys):
    roots = _roots(tmp_path)
    marker = tmp_path / "diag" / "keep.txt"
    marker.write_text("keep", encoding="utf-8")
    for bad in (tmp_path / "da" / "x", tmp_path / "s1" / "x", tmp_path / "diag" / "f3"):
        with pytest.raises(SystemExit, match="refusing to write inside"):
            K.main(["run", "--stage", "bench", "--out", str(bad)] + roots)
    assert marker.read_text(encoding="utf-8") == "keep" and not (tmp_path / "diag" / "f3").exists()
    out = tmp_path / "ck10"
    assert _bench(tmp_path, out) == 0
    before = {p.name: p.read_bytes() for p in out.iterdir() if p.is_file()}
    with pytest.raises(SystemExit, match="existing directory"):
        _bench(tmp_path, out)
    with pytest.raises(SystemExit, match="complete"):
        _bench(tmp_path, out, "--resume")
    assert {p.name: p.read_bytes() for p in out.iterdir() if p.is_file()} == before
    capsys.readouterr()


def test_ck11_interrupted_runs_consume_the_planned_seeds_once(tmp_path, small, capsys):
    a, b = tmp_path / "a", tmp_path / "b"
    assert _bench(tmp_path, a, "--stop-after-chunks", "1") == 3 and _bench(tmp_path, a, "--resume") == 0
    assert _bench(tmp_path, b) == 0
    plan = K.seed_plan(SMALL, {"fake": {1}}, REPS)["stages"]["bench"]["accepted"][:REPS["bench"]]
    for out in (a, b):
        recs = json.loads((out / "f3_records.json").read_text(encoding="utf-8"))["records"]
        assert [[r["candidate"], r["rep_seed"]] for r in recs] == plan
        assert len({r["rep_seed"] for r in recs}) == len(recs)
    capsys.readouterr()
