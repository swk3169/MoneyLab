"""F2 operating characteristics (SYNTHETIC / NOT_EVIDENCE): independent references against the engine,
planted-error p-values by brute force, discrete tail levels, paired SEs, the Gaussian study model,
seed separation, and the pilot -> dev -> val command flow on a tiny configuration."""

import json
import math
import os
import random
import statistics
from pathlib import Path

import pytest

from moneylab.research.v06 import diagnostics as D
from moneylab.research.v06 import f2check as K
from moneylab.research.v06.procedures import futility_pvalue

SMALL = K.F2Config(windows=(300,), blocks=(5.0, 20.0), bootstrap=39, k2_bootstrap=19, study_reps=50,
                   mvn_draws=300, k3_reps=1, engine_reps=1)


def test_generator_reimplementation_is_bit_identical():
    for i in range(3):
        rs = K.rep_seed("pilot", i)
        cells = D._da_series(D.DaConfig(rungs=("L0",), windows=(300, 500)), rs)
        for n in (300, 500):
            assert K.ref_l0_market(rs, n) == list(cells[n]["L0.h1"]["x"])


def test_naive_resampler_reproduces_the_engine():
    rng = random.Random(4)
    x = [rng.gauss(0, 1) for _ in range(60)]
    y = [v + 0.1 for v in x]
    for blk in (1.0, 5.0, 20.0):
        means, _ = D.resample_with_se([x, y], mean_block=blk, resamples=40, seed=9, batch=7)
        nm = K.naive_means([x, y], blk, 40, 9)
        for k in (0, 1):
            assert all(math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-15) for a, b in zip(nm[k], means[k]))


def test_discrete_tail_levels():
    assert K.alpha_eff(0.05, "reject", 1999) == 0.05 and K.alpha_eff(0.05, "opposite", 1999) == 101 / 2000
    assert K.alpha_eff(0.0125, "reject", 1999) == 25 / 2000 and K.alpha_eff(0.0125, "opposite", 1999) == 26 / 2000
    assert K.alpha_eff(0.0125, "reject", 499) == 6 / 500
    assert K.z_upper(0.0) == math.inf and K.tail_prob(math.inf, 1.0, 1.0) == 0.0
    assert math.isclose(K.tail_prob(K.z_upper(0.05), 1.0, 1.0), 0.05, rel_tol=1e-12)


def test_planted_error_pvalues_by_brute_force():
    rng = random.Random(6)
    bh = [rng.gauss(0, 1) for _ in range(99)]
    bf = [rng.gauss(0.2, 1) for _ in range(99)]
    sh = [abs(rng.gauss(1, .1)) for _ in range(99)]
    sf = [abs(rng.gauss(1, .1)) for _ in range(99)]
    m_h, m_f, delta, se_h, se_f = 0.3, 0.1, 0.25, 1.0, 1.1
    b = K.bug_pvalues(m_h, m_f, delta, se_h, se_f, [bh, bf], [sh, sf])
    assert b["B1"] == [len([x for x in bh if x - m_h >= m_h]) / 99, len([x for x in bf if x - m_f + delta <= m_f]) / 99]
    assert b["B2"][0] == (1 + len([x for x in bh if x >= m_h])) / 100 and b["B2"][1] is None
    assert b["B4"][1] == futility_pvalue(m_f, bf, -delta)
    assert b["B5"][1] == (1 + len([x for x in bf if x - m_f + delta >= m_f])) / 100
    assert b["B6"] == [(1 + len([x for x in bh if 0.9 * (x - m_h) >= m_h])) / 100,
                       (1 + len([x for x in bf if 0.9 * (x - m_f) + delta <= m_f])) / 100]
    assert b["B3"][0] == D.upper_p_student(m_h, se_h, bh, [0.9 * s for s in sh], 0.0)


def test_replication_references_and_engine_check():
    rec = K._rep_task(("pilot", 0, K.rep_seed("pilot", 0), SMALL, True, True))
    w = rec["windows"]["300"]
    assert w["generator_identical"] and rec["engine_check"]["mismatches"] == []
    for bw in w["blocks"].values():
        assert all(bw["k3"]["p_equal"]) and bw["k3"]["max_diff_means_over_sd"] < 1e-9
        assert bw["exact_sd"] > 0 and set(bw["bugs"]) == set(K.BUGS)
    assert math.isclose(w["oracle_z"][0], w["m"][0] / w["sigma_n"])


def test_paired_se_keeps_the_covariance():
    rng = random.Random(8)
    pi = [rng.uniform(0.01, 0.2) for _ in range(500)]
    I = [int(rng.random() < p) for p in pi]
    d = [i - p for i, p in zip(I, pi)]
    t = K.tost(d, 0.05)
    assert math.isclose(t["se"], statistics.stdev(d) / math.sqrt(500), rel_tol=1e-12)
    naive = math.sqrt(statistics.variance(I) / 500 + statistics.variance(pi) / 500)
    assert t["se"] != naive
    assert K.tost([0.0] * 10, 0.01)["p_tost"] == 0.0 and K.tost([0.5] * 10, 0.01)["p_tost"] == 1.0
    z = K.two_sided_vs([1] * 10 + [0] * 190, 0.05)
    assert math.isclose(z["estimate"], 0.0, abs_tol=1e-15) and math.isclose(z["p_two_sided"], 1.0)


def test_cholesky_of_semidefinite_matrices():
    a = [[4.0, 2.0, 2.0], [2.0, 2.0, 2.0], [2.0, 2.0, 2.0]]        # columns 2 and 3 identical
    low = K.cholesky_psd(a)
    back = [[sum(low[i][k] * low[j][k] for k in range(3)) for j in range(3)] for i in range(3)]
    assert all(math.isclose(back[i][j], a[i][j], abs_tol=1e-12) for i in range(3) for j in range(3))
    cols = [[random.Random(s).gauss(0, 1) for _ in range(50)] for s in range(4)]
    c = K.covariance(cols)
    assert math.isclose(c[0][0], statistics.variance(cols[0]), rel_tol=1e-12)


def test_study_model_matches_the_independent_case():
    k, a, s = 4, 0.05, 2000
    cov = [[a * (1 - a) if i == j else 0.0 for j in range(k)] for i in range(k)]
    res = K.mvn_task(("A.rate", "rate", [a] * k, cov, s, 20000, 11, [a] * k, [0.0] * k, None))
    want = 1 - (1 - 2 * (1 - statistics.NormalDist().cdf(2))) ** k
    got = res["flags"]["C0"] / 20000
    assert abs(got - want) < 4 * math.sqrt(want * (1 - want) / 20000)
    again = K.mvn_task(("A.rate", "rate", [a] * k, cov, s, 20000, 11, [a] * k, [0.0] * k, None))
    assert again == res
    f = K.far_summary(50, 1000)                                   # 0.05: operating target met, strict not
    assert f["operating_target_met"] and not f["strict_target_met"] and f["one_sided95_upper"] > 0.05 > f["one_sided95_lower"]
    assert not K.far_summary(60, 1000)["operating_target_met"]


def _plan_seeds(plan):
    return {st: [s for _, rs in p["accepted"] for s in K.consumed_seeds(rs, SMALL)] + [m["seed"] for m in p["mvn"].values()]
            for st, p in plan["stages"].items()}


def test_seed_plan_skips_collisions_deterministically():
    planned = {"pilot": 5, "dev": 6, "val": 7}
    first_dev = K.consumed_seeds(K.rep_seed("dev", 0), SMALL)
    ext = {"Stage 1": {first_dev[3]}, "roots": {1}}
    plan = K.seed_plan(SMALL, ext, planned)
    assert plan == K.seed_plan(SMALL, ext, planned)                                # same input, same plan
    st = plan["stages"]
    assert [len(st[s]["accepted"]) for s in K.STAGES] == [5, 6, 7]
    assert st["dev"]["excluded"][0] == {"index": 0, "rep_seed": K.rep_seed("dev", 0), "collides_with": ["Stage 1"],
                                        "internal_duplicate": False}
    assert st["dev"]["accepted"][0][0] == 1 and st["dev"]["candidates"] == 7
    seeds = _plan_seeds(plan)
    allf2 = [s for v in seeds.values() for s in v]
    assert len(allf2) == len(set(allf2)) and not set(allf2) & {first_dev[3], 1}  # disjoint everywhere
    summary = K.plan_summary(plan)
    assert summary["dev"]["excluded_by_source"] == {"Stage 1": 1} and summary["sha256"] == plan["sha256"]


@pytest.mark.skipif(not os.environ.get("MONEYLAB_V06_STAGE1"), reason="needs the Stage 1 directory")
def test_f2_seed_plan_against_every_existing_seed():
    stage1 = Path(os.environ["MONEYLAB_V06_STAGE1"])
    diag = stage1.parent.parent / "research_v06_diag"
    if not (diag / "dc_main_43bd706").exists():
        pytest.skip("D-c directory not found")
    ext = K.external_seed_sets(stage1, diag)
    assert len(ext["D-a"]) >= 24000 and len(ext["D-c"]) > 0
    plan = K.seed_plan(K.F2_CONFIG, ext, K.PLANNED_REPS)
    used = set().union(*ext.values())
    seen: set[int] = set()
    for st, p in plan["stages"].items():
        assert len(p["accepted"]) == K.PLANNED_REPS[st]
        for _, rs in p["accepted"]:
            s = K.consumed_seeds(rs, K.F2_CONFIG)
            assert not set(s) & used and not set(s) & seen and len(set(s)) == len(s)
            seen |= set(s)
        for m in p["mvn"].values():
            assert m["seed"] not in used and m["seed"] not in seen
            seen.add(m["seed"])
    assert plan["sha256"] == K.seed_plan(K.F2_CONFIG, ext, K.PLANNED_REPS)["sha256"]


def _args(tmp_path, stage, out, reps=14, selection=None):
    for d in ("da", "s1", "dc"):
        (tmp_path / d).mkdir(exist_ok=True)
    a = ["run", "--stage", stage, "--reps", str(reps), "--out", str(out), "--da-root", str(tmp_path / "da"),
         "--stage1", str(tmp_path / "s1"), "--dc-root", str(tmp_path / "dc")]
    return a + (["--selection", str(selection)] if selection else [])


def test_pilot_dev_val_flow(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(K, "F2_CONFIG", SMALL)
    monkeypatch.setattr(K, "PLANNED_REPS", {"pilot": 14, "dev": 14, "val": 14})
    monkeypatch.setattr(K, "external_seed_sets", lambda *a: {"fake": {1}})
    assert K.main(_args(tmp_path, "pilot", tmp_path / "p")) == 0
    res = json.loads((tmp_path / "p" / "f2.json").read_text(encoding="utf-8"))
    an = res["analysis"]
    assert "SYNTHETIC" in res["evidence"] and res["prespec_sha256"] == K.prespec_sha256()
    assert len(an["cell_type_I_error"]) == 16 and an["F2-H4"]["K1_generator"]["identical"] == 14
    assert an["F2-H4"]["K3_naive"]["p_equal"] == 2 and an["F2-H4"]["engine_check"]["mismatches"] == 0
    assert set(an["study_model"]["criteria"]) == set(K.CRITERIA) and "selection" in an
    assert not (tmp_path / "p" / "selection.json").exists()
    assert K.main(_args(tmp_path, "dev", tmp_path / "d")) == 0
    sel = tmp_path / "d" / "selection.json"
    assert json.loads(sel.read_text(encoding="utf-8"))["stage"] == "dev"
    assert K.main(_args(tmp_path, "val", tmp_path / "v", selection=sel)) == 0
    v = json.loads((tmp_path / "v" / "f2.json").read_text(encoding="utf-8"))["analysis"]
    assert "F2-H5" in v and v["study_model"]["calibration_source"] == "dev selection file"
    man = json.loads((tmp_path / "v" / "manifest.json").read_text(encoding="utf-8"))
    assert man["selection_sha256"] and man["stage"] == "val"
    for line in (tmp_path / "v" / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ")
        assert K.sha256_file(tmp_path / "v" / name) == digest
    capsys.readouterr()
    assert K.main(_args(tmp_path, "val", tmp_path / "v2")) == 4                     # no selection
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"stage": "pilot", "prespec_sha256": K.prespec_sha256()}), encoding="utf-8")
    assert K.main(_args(tmp_path, "val", tmp_path / "v3", selection=bad)) == 4
    with pytest.raises(SystemExit):
        K.main(_args(tmp_path, "pilot", tmp_path / "p"))                          # existing directory
    with pytest.raises(SystemExit):
        K.main(_args(tmp_path, "pilot", tmp_path / "da" / "x"))                    # protected input
    with pytest.raises(SystemExit):
        K.main(_args(tmp_path, "pilot", tmp_path / "p4", reps=99))                 # above the plan


def test_colliding_candidate_is_skipped_and_recorded(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(K, "F2_CONFIG", SMALL)
    monkeypatch.setattr(K, "PLANNED_REPS", {"pilot": 3, "dev": 3, "val": 3})
    hit = K.consumed_seeds(K.rep_seed("pilot", 0), SMALL)[5]
    monkeypatch.setattr(K, "external_seed_sets", lambda *a: {"Stage 1": {hit}})
    assert K.main(_args(tmp_path, "pilot", tmp_path / "p", reps=3)) == 0
    man = json.loads((tmp_path / "p" / "manifest.json").read_text(encoding="utf-8"))
    assert man["seed_check"]["pilot"]["excluded"] == 1 and man["seed_check"]["pilot"]["accepted"] == 3
    recs = json.loads((tmp_path / "p" / "f2_records.json").read_text(encoding="utf-8"))["records"]
    assert [r["candidate"] for r in recs] == [1, 2, 3]


def _flow_bytes(out):
    return {f: (out / f).read_bytes() for f in ("f2.json", "f2_records.json")}


def test_progress_log_leaves_the_results_unchanged(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(K, "F2_CONFIG", SMALL)
    monkeypatch.setattr(K, "PLANNED_REPS", {"pilot": 6, "dev": 6, "val": 6})
    monkeypatch.setattr(K, "external_seed_sets", lambda *a: {"fake": {1}})
    assert K.main(_args(tmp_path, "pilot", tmp_path / "plain", reps=6)) == 0
    base = _flow_bytes(tmp_path / "plain")
    for workers in (1, 2):
        log = tmp_path / f"w{workers}.progress.jsonl"
        out = tmp_path / f"w{workers}"
        assert K.main(_args(tmp_path, "pilot", out, reps=6) + ["--workers", str(workers), "--progress", str(log)]) == 0
        assert _flow_bytes(out) == base                                     # same bytes as without the log
        assert sorted(p.name for p in out.iterdir()) == ["SHA256SUMS.txt", "f2.json", "f2_records.json", "manifest.json"]
        lines = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()]
        phases = [x["phase"] for x in lines]
        assert phases[0] == "replications_start" and phases[-3:] == ["analysis_start", "analysis_done", "written"]
        reps = [x for x in lines if x["phase"] == "replications"]
        assert reps[-1]["done"] == reps[-1]["total"] == 6 and reps[-1]["workers"] == workers
        assert all(x["evidence"] == "SYNTHETIC / NOT_EVIDENCE" and x["stage"] == "pilot" for x in lines)
        assert [x["done"] for x in lines] == sorted(x["done"] for x in lines)
        if os.name == "nt":
            assert reps[-1]["resources"]["processes"] >= 1 and reps[-1]["resources"]["available_mb"] > 0
    capsys.readouterr()


def test_map_replications_keeps_task_order(tmp_path):
    tasks = [("pilot", i, K.rep_seed("pilot", i), SMALL, False, False) for i in range(3)]
    want = D._map(K._rep_task, tasks, 1)
    for workers in (1, 2):
        prog = K.Progress(tmp_path / f"m{workers}.jsonl", "pilot", len(tasks), workers)
        assert K.map_replications(tasks, workers, prog) == want
        assert prog.done == 3
    assert K.map_replications(tasks, 1, None) == want


def test_progress_log_location_is_checked(tmp_path, monkeypatch):
    monkeypatch.setattr(K, "F2_CONFIG", SMALL)
    monkeypatch.setattr(K, "PLANNED_REPS", {"pilot": 2, "dev": 2, "val": 2})
    monkeypatch.setattr(K, "external_seed_sets", lambda *a: {"fake": {1}})
    taken = tmp_path / "taken.jsonl"
    taken.write_text("keep\n", encoding="utf-8")
    for bad in (tmp_path / "o" / "p.jsonl", tmp_path / "da" / "p.jsonl", taken, tmp_path / "missing" / "p.jsonl"):
        with pytest.raises(SystemExit):
            K.main(_args(tmp_path, "pilot", tmp_path / "o", reps=2) + ["--progress", str(bad)])
    assert taken.read_text(encoding="utf-8") == "keep\n" and not (tmp_path / "o").exists()
