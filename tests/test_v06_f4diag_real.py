"""F4 opt-in checks against the real F3 results and seed sources (read only; SYNTHETIC / NOT_EVIDENCE), and an
opt-in timing of the heavy blocks on synthetic data. Kept apart from test_v06_f4diag.py so that its small-config
module fixture can never leak into these checks. Skipped unless the environment variables are set."""

import json
import math
import os
import random
from pathlib import Path

import pytest

from moneylab.research.v06 import f3check as K
from moneylab.research.v06 import f4diag as F
from moneylab.research.v06.f2check import cell_keys


def _tree_sha(root):
    return {str(p.relative_to(root)): K.sha256_file(p) for p in sorted(root.rglob("*")) if p.is_file()}


REAL_DIRS = {"T": ("T_8aafafb_20261014T150439Z", "T"), "D1": ("D1_8aafafb_20261015T021014Z", "D1"),
             "D2": ("D2_8aafafb_20261015T041943Z", "D2")}


@pytest.mark.skipif(not os.environ.get("MONEYLAB_V06_F3_ROOT"), reason="needs the real F3 result root (read only)")
def test_real_f3_inputs_match_the_expected_shas_and_the_frozen_prespec():
    root = Path(os.environ["MONEYLAB_V06_F3_ROOT"])
    dirs = {st: root / a / b for st, (a, b) in REAL_DIRS.items()}
    before = {st: _tree_sha(d) for st, d in dirs.items()}
    shas = F.input_shas(dirs)
    assert shas == {f"{st}/{nm}": h for (st, nm), h in F.EXPECTED_INPUTS.items()}
    data = F.load(dirs, shas)                                    # SHA chain and F3 PRESPEC SHA of every file
    assert K.prespec_sha256() == F.F3_PRESPEC_SHA256 and data["ref"]["rule"] == "theory"
    assert (len(data["T"]), len(data["D1"]), len(data["D2"])) == (20000, 5000, 5000)
    assert data["cal"]["study_reps"] == 2000 and data["d2res"]["selected"] is None
    names = [F.key_name(x) for x in cell_keys(K.F3Config())]
    assert data["cal"]["names"] == names and len(names) == 48
    assert {st: _tree_sha(d) for st, d in dirs.items()} == before


@pytest.mark.skipif(not os.environ.get("MONEYLAB_V06_STAGE1"), reason="needs the Stage 1 directory (read only)")
def test_real_f4_seed_plan_is_the_frozen_one_and_collides_with_nothing():
    stage1 = Path(os.environ["MONEYLAB_V06_STAGE1"])
    f3plan, prior = F.load_f3_plan(stage1, stage1.parent.parent / "research_v06_diag")
    owner = F.f3_owner(prior, f3plan)
    plan = F.f4_seed_plan(F.F4Config(), owner)
    assert plan["sha256"] == F.F4_PLAN_SHA256
    assert plan["collisions_with_excluded"] == 0 and plan["internal_duplicates"] == 0 and plan["seeds"] == 342
    assert {"Stage 1", "D-c", "D-a", "B2", "F2", "F3", "roots"} <= set(plan["excluded_by_source"])
    reserved_v = {s for _, rs in f3plan["stages"]["V"]["accepted"] for s in K.consumed_seeds(rs, K.F3_CONFIG)}
    assert len(reserved_v) == 10 * 20000 and reserved_v <= set(owner)
    seeds = {v["seed"] for v in plan["stage_seeds"].values()}
    for name, s in prior.items():
        assert not seeds & s, name


@pytest.mark.skipif(not os.environ.get("MONEYLAB_F4_BENCH"), reason="opt-in timing on synthetic data")
def test_bench_block_costs_on_synthetic_48_cells(capsys):
    """Timing of one unit of each heavy block at the real sizes (k = 48, S = 2000) on synthetic inputs."""
    import time
    k, S = 48, 2000
    rng = random.Random(1)
    cov = [[(0.04 if i == j else 0.01) for j in range(k)] for i in range(k)]
    low = F.cholesky_psd([[c / S for c in row] for row in cov])
    chol = K.cholesky_strict([[c / S for c in row] for row in cov])
    cal = {"se_study": [math.sqrt(0.04 / S)] * k, "bonferroni_z": 3.28, "maxz_c": 3.01, "bmz_c": 2.99,
           "t2": {"eligible": True, "chol_study": chol, "c_T": 54.6}}
    scen = [{"name": f"s{i}", "mean": [rng.uniform(-0.003, 0.003) for _ in range(k)], "cov": "D2" if i else "D1",
             "scale": 1.0, "cal": "c"} for i in range(72)]
    t = time.perf_counter()
    F._mvn_block((0, 1, 50, k, {"D2": low, "D1": low}, scen, {"c": cal}))
    mvn_draw = (time.perf_counter() - t) / 50
    rows = [[rng.random() - 0.5 for _ in range(k)] for _ in range(5000)]
    t = time.perf_counter()
    F._np_block((0, 2, 5, S, rows, [0.0] * k, cal))
    np_study = (time.perf_counter() - t) / 5
    cols = [[r[c] for r in rows] for c in range(k)]
    t = time.perf_counter()
    K._boot_task((cols, S, 5, 3, "t2", cal["se_study"], chol))
    boot_study = (time.perf_counter() - t) / 5
    t = time.perf_counter()
    K._maxz_task((cov, S, [0.0] * k, cal["se_study"], 200, 4))
    maxz_draw = (time.perf_counter() - t) / 200
    with capsys.disabled():
        print(json.dumps({"mvn_draw_72_scenarios_s": mvn_draw, "np_study_s": np_study, "boot_study_s": boot_study,
                          "maxz_draw_s": maxz_draw}))
