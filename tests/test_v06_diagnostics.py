"""v0.6 follow-up diagnostics (D-a, D-b, D-c): building blocks, reproduction of the Stage 1 harness,
determinism and output format. Small sizes only; nothing here is a statistical result."""

import hashlib
import itertools
import json
import math
import os
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from moneylab.research.stats import _blocks, derived_seed
from moneylab.research.v06 import diagnostics as D
from moneylab.research.v06 import montecarlo as MC
from moneylab.research.v06 import procedures as P
from moneylab.research.v06.synthetic import DGP, make_path, true_metrics

STAGE1_ENV = "MONEYLAB_V06_STAGE1"
LAYOUT = MC.Layout(warmup=122, confirmatory=400, holdout=150, excluded=5, forward=150, interim=75)


def _series(n: int, seed: int) -> list[float]:
    rng = random.Random(seed)
    return [rng.gauss(0.0005, 0.02) for _ in range(n)]


# --- studentized bootstrap ------------------------------------------------------------------------------

def test_resampled_means_are_bit_identical_to_bootstrap_means():
    xs = [_series(300, 1), _series(300, 2), [0.0] * 150 + _series(150, 3)]
    means, _ = D.resample_with_se(xs, mean_block=20, resamples=50, seed=9, batch=D.batch_length(300))
    assert means == P.bootstrap_means(xs, mean_block=20, resamples=50, seed=9)
    single, _ = D.resample_with_se([xs[1]], mean_block=20, resamples=50, seed=9, batch=17)
    assert single[0] == means[1]          # bootstrap indices do not depend on the other series


def test_resampled_se_equals_batch_se_of_the_materialized_resample():
    x = _series(257, 4)
    n, batch, blk, seed = len(x), D.batch_length(257), 7.0, 11
    _, ses = D.resample_with_se([x], mean_block=blk, resamples=5, seed=seed, batch=batch)
    rng = random.Random(seed)
    for b in range(5):
        seq = [x[(s + j) % n] for s, ln in _blocks(n, blk, rng) for j in range(ln)]
        assert len(seq) == n
        assert ses[0][b] == pytest.approx(D.batch_se(seq, batch), rel=1e-9, abs=1e-15)


def test_batch_se_matches_the_iid_formula_for_unit_batches():
    x = _series(400, 5)
    assert D.batch_se(x, 1) == pytest.approx(P.sd(x) / math.sqrt(len(x)), rel=1e-12)
    assert D.batch_length(2227) == 47 and D.batch_length(730) == 27 and D.batch_length(3) == 2


def test_studentized_pvalues_and_centred_shift():
    means, ses = [0.0, 0.1, 0.2, -0.1], [1.0, 1.0, 1.0, 1.0]
    assert D.upper_p_student(0.1, 1.0, means, ses) == (1 + 1) / 5     # t = 0.1; t* = -0.1, 0, 0.1, -0.2
    assert D.lower_p_student(0.1, 1.0, means, ses, 0.2) == (1 + 2) / 5  # t = -0.1; t* <= -0.1: 2
    boot = [x * 0.01 for x in range(-50, 50)]
    assert D.upper_p_centred(0.1, boot) == P.h1_pvalue(0.1, boot)
    # a centre c is the H1 test of the series shifted by -c
    shifted = [b - 0.03 for b in boot]
    assert D.upper_p_centred(0.1, boot, 0.03) == P.h1_pvalue(0.07, shifted)
    assert D._t(0.0, 0.0) == 0.0 and D._t(1.0, 0.0) == math.inf and D._t(-1.0, 0.0) == -math.inf


def test_studentized_maxt_with_one_scenario_is_the_univariate_futility_test():
    x = _series(300, 6)
    means, ses = D.resample_with_se([x], mean_block=10, resamples=99, seed=3, batch=17)
    m, se, d = P.mean(x), D.batch_se(x, 17), 0.0002
    assert D.maxt_student_p([m], [se], means, ses, [d]) == D.lower_p_student(m, se, means[0], ses[0], d)
    assert D.maxt_student_p([m], [0.0], means, ses, [d]) == 1.0


# --- positions ----------------------------------------------------------------------------------------------

def test_circular_shift_keeps_exposure_and_rotates():
    pos = [1, 1, 0, 0, 0, 1, 0, 1]
    assert D.circular_shift(pos, 3) == pos[-3:] + pos[:-3]
    assert sum(D.circular_shift(pos, 5)) == sum(pos)
    assert D.shift_bounds(365, 120) == (122, 243)
    with pytest.raises(ValueError):
        D.shift_bounds(200, 120)


def test_markov_positions_are_binary_seeded_and_track_the_means():
    a = D.markov_positions(20000, 30.0, 20.0, random.Random(1))
    assert a == D.markov_positions(20000, 30.0, 20.0, random.Random(1)) and set(a) <= {0, 1}
    ms, mg = D.spell_moments(a)
    assert abs(ms - 30) < 3 and abs(mg - 20) < 2
    assert abs(sum(a) / len(a) - 0.6) < 0.03
    assert D.spell_moments([0, 0, 0]) is None


def test_futility_boundary_drift_gives_the_target_sharpe():
    for p in (1.0, 0.5, 0.2):
        mu = D.futility_boundary_drift(p, 0.3, 0.7)
        s2 = 0.49 / 365
        sharpe = p * mu / math.sqrt(p * s2 + p * (1 - p) * mu * mu) * math.sqrt(365)
        assert sharpe == pytest.approx(0.3, rel=1e-12)
    with pytest.raises(ValueError):
        D.futility_boundary_drift(0.0, 0.3, 0.7)


def test_exact_null_drift_is_zero_on_the_h1_ladder():
    cfg = D.DaConfig(rungs=D.DA_BASIC + D.DA_EXTENDED, windows=(300, 500), blocks=(20.0,), bootstrap=9)
    cells = D._da_series(cfg, 77)
    for n, row in cells.items():
        assert set(row) == {"L0.h1", "L1.h1", "L2.h1", "L3.h1", "L4.h1", "L5.h1",
                            "L0.fut", "L1.fut", "L2.fut", "L3.fut"}
        assert all(len(c["x"]) == n for c in row.values())
        assert row["L3.h1"]["exp"] == row["L4.h1"]["exp"]          # same exposure, different timing
        assert row["L5.h1"]["centre"] < 0                          # realized cost per day
        assert row["L0.h1"]["exp"] == row["L1.h1"]["exp"] == 1.0
    # nested windows: the shorter window is a prefix of the longer one (same path)
    assert cells[300]["L1.h1"]["x"] == cells[500]["L1.h1"]["x"][:300]
    assert cells[300]["L4.h1"]["x"] == cells[500]["L4.h1"]["x"][:300]


# --- D-a --------------------------------------------------------------------------------------------------------

def test_da_replication_is_deterministic_and_shares_resamples_across_sets():
    basic = D.DaConfig(rungs=D.DA_BASIC, windows=(300,), blocks=(5.0, 20.0), bootstrap=19)
    ext = replace_cfg(basic, rungs=D.DA_EXTENDED)
    a, b = D.da_replication(basic, 5), D.da_replication(basic, 5)
    assert a == b and a != D.da_replication(basic, 6)
    e = D.da_replication(ext, 5)
    both = D.da_replication(replace_cfg(basic, rungs=D.DA_BASIC + D.DA_EXTENDED), 5)
    for c in ("L1.h1", "L3.fut"):
        assert a["300"][c] == both["300"][c]
    assert e["300"]["L5.h1"] == both["300"]["L5.h1"]
    p = a["300"]["L2.h1"]["p"]["20"]
    assert set(a["300"]["L2.h1"]["p"]) == {"5", "20"} and len(p) == 3 and all(0 < v <= 1 for v in p[:2])


def replace_cfg(cfg, **kw):
    from dataclasses import replace

    return replace(cfg, **kw)


def test_da_summary_shapes():
    cfg = D.DaConfig(rungs=D.DA_BASIC, windows=(300,), blocks=(5.0, 20.0), bootstrap=19)
    recs = [D.da_replication(cfg, s) for s in range(4)]
    s = D.summarize_da(recs, cfg)["300"]
    t = s["cells"]["L1.h1"]["b20.centred"]["0.05"]
    assert t["reject"]["n"] == 4 and set(t) == {"reject", "opposite", "opposite_minus_reject"}
    assert "L1.h1-L0.h1.b20.centred.0.05" in s["paired"]
    assert "L3.fut-L2.fut.b5.studentized.0.0125" in s["paired"]
    assert "L2.h1.b5-b20.studentized.0.05" in s["paired"]


def test_anchor_reproduces_the_harness_p1_and_maxt():
    """L6 rebuilds a Monte Carlo replication from its seed: p1 (centred, block 20) and the R1-A
    futility branch must equal what montecarlo.run_replication recorded."""
    proc = MC.Procedure(bootstrap=19, draws=9)
    dgp = DGP(edge_kind="momentum", edge_lookback=60, edge_annual=0.1)
    for seed in (3, 4, 5):
        rec = MC.run_replication(dgp, MC.Costs(), proc, LAYOUT, False, seed)["strategies"]["M60"]
        a = D.da_anchor_replication(dgp, MC.Costs(), LAYOUT, seed, (20.0, 60.0), 19, proc.theta_min)
        assert a["p"]["20"]["p1"][0] == rec["p1"]
        if rec["rej_path"] == "futility":
            assert min(1.0, 2.0 * a["p"]["20"]["p_maxt"][0]) == rec["p_rej"]
        assert set(a["p"]) == {"20", "60"}


def _stage1_dir() -> Path:
    """Stage 1 result directory from MONEYLAB_V06_STAGE1 (read only). Unset: skipped with that reason
    (CI has no Stage 1 data). Set but wrong: a clear failure, never a silent skip."""
    value = os.environ.get(STAGE1_ENV)
    if not value:
        pytest.skip(f"{STAGE1_ENV} is not set: Stage 1 reproduction test not run")
    path = Path(value)
    if not (path / "baseline" / "garch_t_M60_+0p0" / "garch_t_M60_+0p0.json").is_file():
        pytest.fail(f"{STAGE1_ENV}={value} is not a Stage 1 result directory "
                    "(baseline/garch_t_M60_+0p0/garch_t_M60_+0p0.json missing)")
    return path


def test_anchor_reproduces_stage1_records():
    data, man = D.stage1_unit(_stage1_dir(), "garch_t_M60_+0p0")
    dgp = DGP(**data["scenario"]["dgp"])
    for i in (0, 1):
        seed = derived_seed(man["seed"], "garch_t_M60_+0p0", "rep", str(i))
        a = D.da_anchor_replication(dgp, MC.Costs(), MC.Layout(), seed, (20.0,), man["procedure"]["bootstrap"],
                                    man["procedure"]["theta_min"])
        assert a["p"]["20"]["p1"][0] == data["records"][i]["strategies"]["M60"]["p1"]


# --- D-b --------------------------------------------------------------------------------------------------------

def _b1_exact(market, positions, cost):
    """Every B1 placement with its probability: uniform lead split x uniform spell order x uniform
    gap order (permutations with multiplicity, as random.shuffle draws them)."""
    lead, spells, gaps, trail = P.runs(positions)
    n = len(market)
    out = []
    perms_s = list(itertools.permutations(spells))
    perms_g = list(itertools.permutations(gaps))
    for l0 in range(lead + trail + 1):
        for sp in perms_s:
            for gp in perms_g:
                pos = [0] * l0
                for i, s in enumerate(sp):
                    pos += [1] * s
                    if i < len(gp):
                        pos += [0] * gp[i]
                pos += [0] * (n - len(pos))
                out.append(P.mean(P.segment_returns(market, pos, cost)))
    return out


def test_b1_draws_match_the_exact_placement_distribution():
    """H-b0: b1_means samples the B1 placement distribution (exact enumeration on a tiny window)."""
    pos = [0, 0, 1, 1, 1, 0, 1, 0, 0, 1, 1, 0, 0]
    rng = random.Random(2)
    market = [rng.gauss(0, 0.02) for _ in pos]
    cost = -0.003
    exact = _b1_exact(market, pos, cost)
    m = P.mean(P.segment_returns(market, pos, cost))
    p_exact = sum(1 for x in exact if x >= m) / len(exact)
    draws = P.b1_means(market, pos, cost, 20000, seed=5)
    p_mc = sum(1 for x in draws if x >= m) / len(draws)
    assert abs(p_mc - p_exact) < 4 * math.sqrt(p_exact * (1 - p_exact) / 20000) + 1e-9
    assert set(round(x, 12) for x in draws) <= set(round(x, 12) for x in exact)


def test_db_replication_sources_and_determinism():
    cfg = D.DbConfig(rules=("M20", "R5", "M120"), windows=(365, 500), draws=29, k_check=("M120", 500, 59))
    a = D.db_replication(cfg, 1)
    assert a == D.db_replication(cfg, 1) and a != D.db_replication(cfg, 2)
    for rule in cfg.rules:
        for n in ("365", "500"):
            row = a[rule][n]
            assert set(row) == set(D.DB_SOURCES)
            assert row["signal"][3] == row["shift"][3]        # circular shift keeps the exposure
            assert all(0 < v <= 1 for v in row["signal"][:2])
    assert len(a["k_check"]) == 2
    with pytest.raises(ValueError):
        D.db_replication(D.DbConfig(rules=("M120",), windows=(200,), draws=9), 1)   # no valid shift


def test_db_summary_rates_pairs_and_regressions():
    cfg = D.DbConfig(rules=("M15", "M30", "M60", "M20", "R5", "R15", "R30"), windows=(365, 730), draws=19)
    recs = [D.db_replication(cfg, s) for s in range(40)]
    s = D.summarize_db(recs, cfg, batches=4)
    cell = s["cells"]["M60.365.signal"]
    assert cell["worse_than_random"]["0.05"]["n"] == 40 and cell["z"]["n"] <= 40
    assert "M60-M20.365.shift" in s["paired"] and "R5.730.signal-indep" in s["paired"]
    reg = s["regressions"]["momentum.signal.sqrt_ratio"]
    assert len(reg["estimate"]) == 2 and len(reg["se"]) == 2 and reg["batches"] == 4
    assert len(s["regressions"]["reversal.indep.log_lookback_log_window"]["estimate"]) == 3
    assert set(s["equal_ratio_diagonal"]["momentum"]) == {"M15.365", "M30.730"}


def test_ols_recovers_known_coefficients():
    xs = [[x, x * x % 7] for x in range(10)]
    ys = [1.5 + 2 * a - 0.5 * b for a, b in xs]
    assert D.ols(xs, ys) == pytest.approx([1.5, 2.0, -0.5])


# --- D-c --------------------------------------------------------------------------------------------------------

def test_dc_path_metrics_agree_with_true_metrics():
    dgp = DGP(edge_kind="momentum", edge_lookback=60, edge_annual=0.2)
    days, seed = 4000, 13
    a = D.dc_path_metrics(dgp, days, seed, MC.Costs(), 20, 7)
    t = true_metrics(make_path(dgp, days, seed), MC.Costs().log_costs(), b1_draws=20, seed=7)
    for name in P.STRATEGIES:
        for key in ("sr_E0", "sr_E1", "sr_E2", "excess_E0", "exposure"):
            assert a[name][key] == t[name][key]
        assert a[name]["sr_min"] == min(t[name]["sr_E0"], t[name]["sr_E1"], t[name]["sr_E2"])
        assert set(a[name]["se_E0"]) == {"365", "1825"}


def test_sharpe_se_batch_is_near_the_iid_value():
    rng = random.Random(3)
    r = [rng.gauss(0.001, 0.02) for _ in range(40000)]
    iid = math.sqrt((1 + (0.05 ** 2) / 2) / len(r)) * math.sqrt(365)
    assert D.sharpe_se_batch(r, 200) == pytest.approx(iid, rel=0.25)
    assert math.isnan(D.sharpe_se_batch([0.0] * 10, 2))


def test_dc_summary_and_seed_overlap():
    rng = random.Random(1)
    paths = [{n: {"sr_E0": rng.gauss(0.3, 0.06), "sr_E1": 0.2, "sr_E2": 0.2, "sr_min": 0.2, "excess_E0": 0.0,
                  "se_E0": {"365": 0.05, "1825": 0.06}} for n in P.STRATEGIES} for _ in range(30)]
    s = D.summarize_dc(paths, 400, {"M60": {"sr_E0": 0.3}})
    row = s["M60"]["sr_E0"]
    assert row["nominal_se"] == 0.05 and row["ratio_to_nominal"] == pytest.approx(row["between_path_sd"] * 20)
    assert row["stage1"] == 0.3 and "stage1_z" in row and row["within_path_se_365"] == 0.05
    assert abs(row["lag1_autocorr"]) < 4 * row["lag1_null_se"]
    assert D.seed_overlap([1, 2, 3], [3, 4]) == {"a": 3, "a_distinct": 3, "b": 2, "b_distinct": 2, "shared": 1}


# --- runner -----------------------------------------------------------------------------------------------------

def test_runner_writes_manifest_results_and_checksums(tmp_path):
    out = tmp_path / "da"
    rc = D.main(["da", "--reps", "2", "--windows", "300", "--blocks", "20", "--bootstrap", "9",
                 "--out", str(out), "--pilot"])
    assert rc == 0
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert man["evidence"].startswith("SYNTHETIC / NOT_EVIDENCE") and man["pilot"] and man["pilot_note"].startswith("PILOT")
    assert man["reps"] == 2 and man["settings"]["reps"] == 2 and man["settings"]["out"] == str(out)
    assert man["seed"] == D.DA_SEED and "commit" in man["git"] and man["config"]["rungs"] == list(D.DA_BASIC)
    res = json.loads((out / "da_basic.json").read_text(encoding="utf-8"))
    assert len(res["records"]) == 2 and "summary" in res
    sums = (out / "SHA256SUMS.txt").read_text(encoding="utf-8").split("\n")
    assert {line.split()[1] for line in sums if line} == {"manifest.json", "da_basic.json"}
    assert D.main(["da", "--reps", "1", "--out", str(out)]) == 2          # never overwrites


def test_runner_db_uses_its_own_seed_and_names(tmp_path):
    out = tmp_path / "db"
    assert D.main(["db", "--reps", "2", "--rules", "M20", "R5", "--windows", "365", "--draws", "9",
                   "--out", str(out)]) == 0
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert man["seed"] == D.DB_SEED and man["config"]["dgp"] == "flat_garch"
    assert (out / "db_flat_garch.json").is_file()


def test_output_inside_stage1_or_a_result_tree_is_refused(tmp_path, monkeypatch):
    s1 = tmp_path / "custom_stage1"            # Stage 1 given explicitly, any name
    (s1 / "baseline").mkdir(parents=True)
    other = tmp_path / "elsewhere"
    other.mkdir()
    assert D.output_conflict(s1, s1) and D.output_conflict(s1 / "diag" / "x", s1)
    assert D.output_conflict(other / ".." / "custom_stage1" / "new", s1)            # '..' normalized
    assert D.output_conflict(str(s1 / "new").upper(), s1) or os.name != "nt"        # case-insensitive on Windows
    monkeypatch.chdir(s1)
    assert D.output_conflict(Path("rel_out"), s1)                                   # relative path
    assert D.output_conflict(Path("."), Path("../custom_stage1"))                   # relative Stage 1 too
    monkeypatch.chdir(tmp_path)
    assert D.output_conflict(other / "diag", s1) is None
    assert D.output_conflict(tmp_path / "custom_stage1_copy" / "x", s1) is None    # prefix is not containment
    tree = tmp_path / "research_v06_sim" / "v06mc_stage1_x"                        # any Monte Carlo result tree
    assert D.output_conflict(tree / "diag", None)
    assert D.output_conflict(tmp_path / "research_v06_sim", None)
    assert D.output_conflict(tmp_path / "research_v06_sim_old" / "diag", None) is None
    assert D.output_conflict(tmp_path / "research_v06_diag" / "da_1", None) is None


def test_runner_refuses_before_creating_anything(tmp_path):
    s1 = tmp_path / "stage1"
    s1.mkdir()
    out = s1 / "diag"
    assert D.main(["dc", "--stage1", str(s1), "--out", str(out)]) == 2
    assert D.main(["da", "--set", "anchor", "--stage1", str(s1), "--out", str(tmp_path / "x" / ".." / "stage1")]) == 2
    tree = tmp_path / "research_v06_sim" / "run"
    assert D.main(["db", "--reps", "1", "--out", str(tree)]) == 2
    assert sorted(p.name for p in s1.iterdir()) == [] and not tree.exists()


def test_checksum_file_is_lf_utf8_without_bom_and_sha256sum_compatible(tmp_path):
    out = tmp_path / "db"
    assert D.main(["db", "--reps", "1", "--rules", "M20", "--windows", "365", "--draws", "9", "--out", str(out)]) == 0
    raw = (out / "SHA256SUMS.txt").read_bytes()
    assert b"\r" not in raw and not raw.startswith(b"\xef\xbb\xbf") and raw.endswith(b"\n")
    for line in raw.decode("utf-8").splitlines():
        digest, name = line.split("  ", 1)
        assert len(digest) == 64 and hashlib.sha256((out / name).read_bytes()).hexdigest() == digest
    tool = shutil.which("sha256sum")
    if tool:
        r = subprocess.run([tool, "-c", "SHA256SUMS.txt"], cwd=out, capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stdout + r.stderr


def test_stage1_sr_min_is_derived_only_when_missing():
    truth = {"M60": {"sr_E0": 0.35, "sr_E1": 0.33, "sr_E2": 0.299, "excess_E0": 1e-4},
             "R5": {"sr_E0": -0.5, "sr_E1": -0.6, "sr_E2": -0.55, "sr_min": -0.7}}
    out = D.stage1_truth_with_min(truth)
    assert out["M60"]["sr_min"] == 0.299 and out["R5"]["sr_min"] == -0.7
    assert "sr_min" not in truth["M60"]                       # the Stage 1 data is not modified
    assert D.stage1_truth_with_min({"X": {"sr_E0": 1.0}}) == {"X": {"sr_E0": 1.0}}


def _fake_stage1(root: Path) -> None:
    """A tiny Stage 1-shaped result tree written by the real harness (into tmp_path)."""
    cfg = MC.RunConfig(reps=2, truth_years=3, procedure=MC.Procedure(bootstrap=9, draws=9), layout=LAYOUT)
    scn = MC.Scenario("null_flat", DGP())
    unit = root / "baseline" / "null_flat"
    unit.mkdir(parents=True)
    (unit / "null_flat.json").write_text(json.dumps(MC.run_scenario(scn, cfg)), encoding="utf-8")
    (unit / "manifest.json").write_text(json.dumps(MC.manifest(cfg, [scn])), encoding="utf-8")


def test_dc_end_to_end_reproduces_truth_and_records_its_settings(tmp_path):
    s1 = tmp_path / "stage1"
    _fake_stage1(s1)
    out = tmp_path / "dc"
    assert D.main(["dc", "--stage1", str(s1), "--paths", "2", "--b1-draws", "5", "--workers", "1", "--out", str(out)]) == 0
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert "reps" not in man and "reps" not in man["settings"]
    assert man["paths"] == 2 and man["b1_draws"] == 5 and man["seed"] == D.DC_SEED and man["workers"] == 1
    assert man["settings"]["paths"] == 2 and man["settings"]["stage1"] == str(s1)
    res = json.loads((out / "dc_null_flat.json").read_text(encoding="utf-8"))
    assert res["evidence"].startswith("SYNTHETIC / NOT_EVIDENCE") and res["stage1_truth_reproduced"] is True
    assert res["seed_overlap_with_stage1"]["shared"] == 0 and len(res["paths"]) == 2
    assert "stage1" in res["summary"]["M60"]["sr_min"] and res["stage1_sr_min_source"] == D.STAGE1_SR_MIN_SOURCE
    assert D.main(["dc", "--stage1", str(s1), "--paths", "1", "--out", str(tmp_path / "dc1")]) == 2


def test_diagnostic_seeds_are_distinct_from_stage1():
    assert len({D.STAGE1_SEED, D.DA_SEED, D.DB_SEED, D.DC_SEED}) == 4


# --- D-a report, verification, seed check -------------------------------------------------------------------

def test_band_and_two_sided_p():
    lo, hi = D.nominal_band(0.05, 2000)
    assert lo == pytest.approx(0.05 - 2 * math.sqrt(0.05 * 0.95 / 2000)) and hi > 0.05
    assert D.two_sided_p(0.0, 0.0) == 1.0 and D.two_sided_p(0.1, 0.0) == 0.0 and D.two_sided_p(None, 1.0) is None
    assert D.two_sided_p(1.96, 1.0) == pytest.approx(0.05, abs=1e-3)


def _fake_da_records(reps: int, abnormal: dict[str, float], drop: tuple[str, ...] = ()) -> list[dict]:
    """Records of one window '300': every cell has p = (k + 0.5) / reps (exact size at both alphas)
    unless `abnormal` gives it a constant p."""
    cells = [f"{r}.h1" for r in ("L0", "L1", "L2", "L3", "L4", "L5")] + [f"{r}.fut" for r in D.DA_FUTILITY]
    out = []
    for k in range(reps):
        u = (k + 0.5) / reps
        row = {}
        for c in cells:
            if c.split(".")[0] in drop:
                continue
            p = abnormal.get(c, u)
            row[c] = {"p": {b: [p, p, 0.01] for b in ("5", "20", "60")}}
        out.append({"300": row})
    return out


def test_da_report_attributes_the_first_abnormal_rung():
    recs = _fake_da_records(400, {"L2.h1": 0.9, "L3.h1": 0.9, "L4.h1": 0.9, "L5.h1": 0.9})
    rep = D.da_report({"all": recs})
    assert rep["evidence"].startswith("SYNTHETIC / NOT_EVIDENCE")
    assert rep["h_a0"]["stop_and_investigate"] is False and rep["h_a0"]["checks"] == 2 * 2 * 3 * 2
    assert rep["steps"]["family_size"] == (5 + 3) * 1 * 2 and rep["steps"]["complete"]
    h1 = rep["first_occurrence"]["h1.n300.0.05"]
    assert h1["attributed"] == "L2" and h1["status"] == "attributed" and h1["factor"].startswith("position")
    # at 0.0125 the same drop (0.0125 -> 0) is z ~ -2.2 with 400 replications: abnormal but not Holm-significant
    low = rep["first_occurrence"]["h1.n300.0.0125"]
    assert low["first_abnormal"] == "L2" and low["attributed"] is None and low["status"].startswith("abnormal")
    for a in ("0.05", "0.0125"):
        assert rep["first_occurrence"][f"fut.n300.{a}"]["status"] == "no abnormal rung"
    cell = rep["cells"]["300"]["L2.h1.b20.centred.0.05"]
    assert cell["reject"]["estimate"] == 0.0 and cell["reject_outside"] and cell["abnormal"]
    assert rep["cells"]["300"]["L1.h1.b20.centred.0.05"]["abnormal"] is False
    assert all(not t["holm_reject"] for t in rep["method_effects"]["tests"])        # identical methods here
    assert rep["block_effects"]["L2.h1.n300.centred.0.05"]["monotone"] is False
    # a set still missing: its steps count as p = 1 and the result is marked interim
    basic = D.da_report({"basic": _fake_da_records(400, {"L2.h1": 0.9, "L3.h1": 0.9}, drop=("L4", "L5"))})
    assert basic["steps"]["complete"] is False and basic["steps"]["family_size"] == 16
    assert basic["first_occurrence"]["h1.n300.0.05"]["attributed"] == "L2"
    assert basic["first_occurrence"]["h1.n300.0.05"]["interim"] is True
    # an abnormal L0 stops the interpretation
    bad = D.da_report({"all": _fake_da_records(400, {"L0.h1": 0.001})})
    assert bad["h_a0"]["stop_and_investigate"] and bad["first_occurrence"]["h1.n300.0.05"]["l0_abnormal"]


def test_merge_da_records_keeps_replications_paired():
    basic = D.DaConfig(rungs=D.DA_BASIC, windows=(300,), blocks=(20.0,), bootstrap=9)
    ext = replace_cfg(basic, rungs=D.DA_EXTENDED)
    b = [D.da_replication(basic, s) for s in (1, 2)]
    e = [D.da_replication(ext, s) for s in (1, 2)]
    merged = D.merge_da_records(b, e)
    assert set(merged[0]["300"]) == D.DA_SET_CELLS["basic"] | D.DA_SET_CELLS["extended"]
    assert merged[1]["300"]["L4.h1"] == e[1]["300"]["L4.h1"]
    with pytest.raises(ValueError):
        D.merge_da_records(b, e[:1])
    with pytest.raises(ValueError):
        D.merge_da_records(b, b)


def test_da_anchor_table_separates_truth_se_from_mc_se():
    rec = {"p": {"20": {"p1": [0.01, 0.2], "p_fut_e0": [0.5, 0.5], "p_maxt": [0.6, 0.4]}}}
    anchor = {"scenario": "x", "anchor": {"checked": 4, "identical": 4}, "records": [rec] * 4}
    t = D.da_anchor_table(anchor, {"sr": 0.0, "se": 0.01})
    na = t["rows"]["p1.b20.centred.0.05"]["normal_approx"]
    assert na["expected"] == pytest.approx(0.05) and na["difference"] == pytest.approx(0.95)
    assert na["truth_se_rate"] == pytest.approx(NormalDistPdf(1.6448536) * math.sqrt(2227 / 365) * 0.01, rel=1e-4)
    assert t["rows"]["p1.b20.studentized.0.05"]["reject"]["estimate"] == 0.0 and t["bit_identical_all"]
    assert "normal_approx" not in t["rows"]["p_maxt.b20.centred.0.05"]
    assert D.da_anchor_table({**anchor, "anchor": {"checked": 4, "identical": 3}})["bit_identical_all"] is False


def NormalDistPdf(x: float) -> float:
    return math.exp(-x * x / 2) / math.sqrt(2 * math.pi)


def _run_da_set(out: Path, set_name: str, reps: int = 3) -> None:
    assert D.main(["da", "--set", set_name, "--reps", str(reps), "--windows", "300", "--blocks", "20", "60",
                   "--bootstrap", "9", "--workers", "1", "--pilot", "--out", str(out)]) == 0


def test_da_verify_report_cli_round_trip(tmp_path, capsys):
    b, e = tmp_path / "b", tmp_path / "e"
    _run_da_set(b, "basic")
    _run_da_set(e, "extended")
    commit = json.loads((b / "manifest.json").read_text(encoding="utf-8"))["git"]["commit"]
    common = ["--reps", "3", "--workers", "1", "--bootstrap", "9", "--windows", "300", "--blocks", "20", "60",
              "--pilot", "--commit", commit]
    probs = D.da_verify(b, "basic", commit=commit, reps=3, workers=1, seed=D.DA_SEED, bootstrap=9, windows=[300],
                        blocks=[20.0, 60.0], theta_min=0.3, pilot=True)
    assert [x for x in probs if x != "uncommitted changes"] == []     # tests may run in a dirty tree
    wrong = D.da_verify(b, "basic", commit=commit, reps=4, workers=1, seed=D.DA_SEED, bootstrap=9, windows=[300],
                        blocks=[20.0, 60.0], theta_min=0.3, pilot=False)
    assert any("reps" in x for x in wrong) and "pilot flag" in wrong
    assert D.da_verify(e, "basic", commit=commit, reps=3, workers=1, seed=D.DA_SEED, bootstrap=9, windows=[300],
                       blocks=[20.0, 60.0], theta_min=0.3, pilot=True)                 # wrong set is refused
    capsys.readouterr()
    rc = D.main(["da-verify", "--dir", str(e), "--set", "extended", *common])
    assert rc in (0, 1) and capsys.readouterr().out.strip() in ("OK", "uncommitted changes")
    before = sorted(p.name for p in tmp_path.rglob("*"))
    assert D.main(["da-report", "--basic", str(b), "--extended", str(e)]) == 0
    rep = json.loads(capsys.readouterr().out)
    assert rep["sets"] == ["basic", "extended"] and rep["replications"] == 3 and rep["steps"]["complete"]
    assert len(rep["inputs"]) == 2 and sorted(p.name for p in tmp_path.rglob("*")) == before   # nothing written
    # a corrupted result fails the checksum check
    f = e / "da_extended.json"
    f.write_bytes(f.read_bytes() + b" ")
    assert any(x.startswith("checksum") for x in D.da_verify(
        e, "extended", commit=commit, reps=3, workers=1, seed=D.DA_SEED, bootstrap=9, windows=[300],
        blocks=[20.0, 60.0], theta_min=0.3, pilot=True))
    # unpaired runs (different reps) are refused by the report
    e2 = tmp_path / "e2"
    _run_da_set(e2, "extended", reps=2)
    with pytest.raises(ValueError):
        D.main(["da-report", "--basic", str(b), "--extended", str(e2)])


def test_da_seeds_are_the_seeds_the_ladder_uses():
    cfg = D.DaConfig(rungs=("L1",), windows=(300,), blocks=(20.0,), bootstrap=9)
    rep = derived_seed(D.DA_SEED, "D-a", "rep", "0")
    seeds = D.da_seeds(D.DA_SEED, 1, (300,), (20.0,))
    assert len(seeds["all"]) == 1 + 2 + 1 + 1 + 1 and seeds["all"][0] == rep
    from moneylab.research.v06.synthetic import Path as SPath, add_drift, draw_noise, segment_market_positions
    days = D.WARMUP + 300 + 3
    path = SPath(*add_drift(D.GARCH_T, draw_noise(D.GARCH_T, days, seeds["paths"][0])))
    market, _ = segment_market_positions(path, P.signals(path.log_close, "momentum", 60), "E0", D.WARMUP, D.WARMUP + 300)
    assert D._da_series(cfg, rep)[300]["L1.h1"]["x"] == market


def test_da_seedcheck_counts_every_stage1_seed(tmp_path, capsys):
    s1 = tmp_path / "stage1"
    _fake_stage1(s1)
    sets = D.stage1_seed_sets(s1)
    man = json.loads((s1 / "baseline" / "null_flat" / "manifest.json").read_text(encoding="utf-8"))
    r0 = derived_seed(man["seed"], "null_flat", "rep", "0")
    assert r0 in sets["paths"] and derived_seed(r0, "final", "b1", "R5") in sets["all"]
    assert len(sets["all"]) == 1 + 4 + 2 * (2 + 4 + 3 * 5)
    assert D.main(["da-seedcheck", "--stage1", str(s1), "--reps", "5"]) == 0
    res = json.loads(capsys.readouterr().out)
    assert res["shared"] == 0 and res["da_seeds"] == 5 * (4 + 2 + 6) and res["stage1_seeds"] == len(sets["all"])


def test_seed_roles_list_exactly_the_checked_seeds(tmp_path):
    s1 = tmp_path / "stage1"
    _fake_stage1(s1)
    roles = list(D.stage1_seed_roles(s1))
    assert {s for s, _ in roles} == D.stage1_seed_sets(s1)["all"] and len(roles) == 1 + 4 + 2 * (2 + 4 + 3 * 5)
    da = list(D.da_seed_roles(D.DA_SEED, 3, (730, 2227), (5.0, 20.0, 60.0)))
    assert [s for s, _ in da] == D.da_seeds(D.DA_SEED, 3, (730, 2227), (5.0, 20.0, 60.0))["all"]
    assert all(r["consumer"] for _, r in da if r["role"] != "rep")


def test_seed_collisions_report_both_roles_and_the_stream(tmp_path, monkeypatch, capsys):
    s1 = tmp_path / "stage1"
    _fake_stage1(s1)
    assert D.da_seed_collisions(s1, D.DA_SEED, 2, (300,), (20.0,)) == []
    stage1 = dict((r["role"], s) for s, r in D.stage1_seed_roles(s1) if r["rep"] in (None, 1))
    real = D.da_seed_roles

    def planted(seed, reps, windows, blocks):
        yield from real(seed, reps, windows, blocks)
        yield stage1["truth"], {"role": "markov", "rep": 7, "consumer": "markov_positions (L2)"}
        yield stage1["rep"], {"role": "rep", "rep": 8, "consumer": None}

    monkeypatch.setattr(D, "da_seed_roles", planted)
    hits = {h["seed"]: h for h in D.da_seed_collisions(s1, D.DA_SEED, 2, (300,), (20.0,))}
    assert set(hits) == {stage1["truth"], stage1["rep"]}
    t = hits[stage1["truth"]]
    assert t["da"][0]["rep"] == 7 and t["stage1"][0]["role"] == "truth" and t["stage1"][0]["scenario"] == "null_flat"
    assert t["both_consume"] and t["same_stream"]
    rng = random.Random(stage1["truth"])
    assert t["stream_sha256"] == hashlib.sha256(json.dumps([rng.random() for _ in range(1000)]).encode()).hexdigest()
    r = hits[stage1["rep"]]
    assert r["stage1"][0]["rep"] == 1 and not r["both_consume"]
    monkeypatch.setattr(D, "da_seed_roles", real)
    assert D.main(["da-seedcheck", "--stage1", str(s1), "--reps", "2", "--list"]) == 0
    assert json.loads(capsys.readouterr().out)["collisions"] == []


def test_stage1_lookup_skips_manifest_only_units(tmp_path):
    (tmp_path / "baseline" / "a").mkdir(parents=True)
    (tmp_path / "baseline" / "a" / "manifest.json").write_text("{}", encoding="utf-8")
    (tmp_path / "baseline" / "a_retry").mkdir()
    (tmp_path / "baseline" / "a_retry" / "a.json").write_text("{}", encoding="utf-8")
    assert list(D.stage1_files(tmp_path)) == ["a"]
    (tmp_path / "boundary" / "x").mkdir(parents=True)
    (tmp_path / "boundary" / "x" / "a.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError):
        D.stage1_files(tmp_path)
