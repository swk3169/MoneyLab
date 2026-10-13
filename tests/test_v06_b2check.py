"""B2 post-hoc coupling check (SYNTHETIC / NOT_EVIDENCE): exact variance against the O(n^2) reference,
reproduction of D-a records with the D-a seeds, the pre-specified statistics against brute force,
Holm and the path bootstrap, seed separation, and the command on a small fake D-a run."""

import hashlib
import json
import math
import os
import random
import statistics
from pathlib import Path

import pytest

from moneylab.research.stats import derived_seed
from moneylab.research.v06 import b2check as K
from moneylab.research.v06 import diagnostics as D
from moneylab.research.v06 import l0check as C

WINDOWS = (300,)
BLOCKS = (5.0, 20.0, 60.0)
BOOT = 19


def _da_records(reps):
    basic_cfg = D.DaConfig(rungs=D.DA_BASIC, windows=WINDOWS, blocks=BLOCKS, bootstrap=BOOT)
    ext_cfg = D.DaConfig(rungs=D.DA_EXTENDED, windows=WINDOWS, blocks=BLOCKS, bootstrap=BOOT)
    seeds = [derived_seed(D.DA_SEED, "D-a", "rep", str(i)) for i in range(reps)]
    return [D.da_replication(basic_cfg, s) for s in seeds], [D.da_replication(ext_cfg, s) for s in seeds]


def _task(i, t4=True, full=False):
    return (i, derived_seed(D.DA_SEED, "D-a", "rep", str(i)), list(WINDOWS), list(BLOCKS), BOOT, t4, full)


def test_exact_variance_matches_the_full_reference_and_its_bound():
    rng = random.Random(1)
    x = [rng.gauss(0, 1) + (0.5 if (t // 7) % 2 else 0.0) for t in range(150)]
    full_c = C.circular_autocov(x)
    assert K.circular_autocov(x, 149) == full_c                         # same products, same order
    for blk in BLOCKS:
        c0, ac, bound = K.sb_parts(K.circular_autocov(x, K.k_tol(blk)), 150, blk)
        assert math.isclose((c0 + ac) / 150, C.sb_variance(x, blk), rel_tol=1e-9)
        assert bound <= 2 * c0 * K.TOL * blk
    c0, ac, bound = K.sb_parts(full_c, 150, 20.0, tol=1e-2)               # coarse truncation: bound must hold
    assert bound > 0 and abs(c0 + ac - C.sb_variance(x, 20.0) * 150) <= bound
    assert K.k_tol(1.0) == 0 and K.sb_parts(full_c, 150, 1.0)[1] == 0.0


def test_lagged_signal_and_acf_of_squares():
    sig = [None, None, 1, 0, 1, 1, 0]
    assert K.lagged(sig, 0) == sig and K.lagged(sig, 2) == [None, None, None, None, 1, 0, 1]
    rng = random.Random(2)
    x = [rng.gauss(0, 1) for _ in range(80)]
    y = [v * v for v in x]
    my = statistics.fmean(y)
    d = [v - my for v in y]
    brute = [sum(d[t] * d[(t + k) % 80] for t in range(80)) / sum(v * v for v in d) for k in (1, 5)]
    assert all(math.isclose(a, b, rel_tol=1e-9) for a, b in zip(K.acf_squares(x, (1, 5)), brute))


def test_replications_are_reproduced_with_the_da_seeds():
    basic, ext = _da_records(2)
    recs = [K._rep_task(_task(0, t4=True, full=True)), K._rep_task(_task(1, t4=False))]
    assert all(recs[0]["checks"].values())
    ver = K.verify_records(recs, basic, ext, BLOCKS)
    assert ver["ok"] and ver["checked"]["t4"] == 3 and ver["checked"]["t1"] == 2 * 6 * 4
    tr = K.verify_truncation(recs, BLOCKS)
    assert tr["compared"] == len(K.SERIES) * 3 and tr["max_rel_diff"] < 1e-9
    # lag 0 would be L4 itself; the lagged series really use the delayed signal
    s = recs[0]["windows"]["300"]["series"]
    assert s["L4lag1"]["m"] != s["L4"]["m"] and s["L4"]["exp"] == ext[0]["300"]["L4.h1"]["exp"]
    bad = json.loads(json.dumps(basic))
    bad[0]["300"]["L3.h1"]["m"] += 1e-12
    bad[0]["300"]["L2.h1"]["p"]["20"][0] = 0.5
    ver = K.verify_records(recs, bad, ext, BLOCKS)
    assert not ver["ok"] and ver["problem_count"] == 2


def _arrays(reps=60, seed=3):
    rng = random.Random(seed)
    a = {"rv": [abs(rng.gauss(1, .2)) for _ in range(reps)]}
    for name in ("L2", "L3", "L4", "L4lag60", "L4normal"):
        m = [rng.gauss(0, 1) for _ in range(reps)]
        a[f"{name}.m"] = m
        a[f"{name}.sd20"] = [abs(v) * 0.3 + abs(rng.gauss(0.5, .1)) for v in m]
        a[f"{name}.trades"] = [float(rng.randint(1, 30)) for _ in range(reps)]
        a[f"{name}.exp"] = [rng.random() for _ in range(reps)]
        a[f"{name}.c0"] = [abs(rng.gauss(1, .1)) for _ in range(reps)]
        a[f"{name}.ac20"] = [rng.gauss(0, .1) for _ in range(reps)]
    return a


def _fwl_pcorr(x, y, z1, z2):
    """Partial correlation by Frisch-Waugh with one regressor at a time (independent of K.residuals)."""
    def resid(v, w):
        slope, icpt = statistics.linear_regression(w, v)
        return [a - icpt - slope * b for a, b in zip(v, w)]
    z2r = resid(z2, z1)
    xr = resid(resid(x, z1), z2r)
    yr = resid(resid(y, z1), z2r)
    return statistics.correlation(xr, yr)


def test_family_statistics_against_brute_force():
    a = _arrays()
    f = K.family_stats(a)
    za = statistics.NormalDist().inv_cdf(0.95)

    def asur(name):
        z = [m / s for m, s in zip(a[f"{name}.m"], a[f"{name}.sd20"])]
        return (sum(v < -za for v in z) - sum(v > za for v in z)) / len(z)

    assert math.isclose(f["H-b1"], asur("L4") - asur("L4lag60"), abs_tol=1e-15)
    assert math.isclose(f["H-b2"], statistics.correlation(a["L3.m"], a["L3.sd20"])
                        - statistics.correlation(a["L2.m"], a["L2.sd20"]), rel_tol=1e-9)
    want3 = (_fwl_pcorr(a["L4.m"], a["L4.trades"], a["L4.exp"], a["rv"])
             - _fwl_pcorr(a["L3.m"], a["L3.trades"], a["L3.exp"], a["rv"]))
    assert math.isclose(f["H-b3"], want3, rel_tol=1e-7)
    assert math.isclose(f["H-b4"], statistics.correlation(a["L4.m"], a["L4.c0"])
                        - statistics.correlation(a["L4.m"], a["L4.ac20"]), rel_tol=1e-9)
    share = lambda n: statistics.fmean(x / (c + x) for x, c in zip(a[f"{n}.ac20"], a[f"{n}.c0"]))   # noqa: E731
    assert math.isclose(f["H-b5"], share("L4") - share("L3"), rel_tol=1e-9)
    assert math.isclose(f["H-b6"], statistics.correlation(a["L4normal.m"], a["L4normal.sd20"]), rel_tol=1e-9)
    assert K.family_stats(a, list(range(60))) == f


def test_holm_percentile_and_wald():
    p = {"a": 0.01, "b": 0.04, "c": 0.03}
    assert K.holm(p) == pytest.approx({"a": 0.03, "c": 0.06, "b": 0.06})
    assert K.holm({"a": 0.5, "b": 0.6}) == {"a": 1.0, "b": 1.0}
    vals = list(range(2000))
    assert K.percentile_ci(vals) == [50, 1949]
    assert math.isclose(K.wald_p(1.959964, 1.0), 0.05, rel_tol=1e-5) and K.wald_p(-2, 1) == K.wald_p(2, 1)
    assert K.wald_p(0.0, 0.0) == 1.0


def test_path_bootstrap_is_deterministic_and_matches_a_direct_loop():
    arr = {"300": _arrays(reps=50, seed=4)}
    a = K.confirmatory(arr, seed=99, b=40, workers=1)
    b = K.confirmatory(arr, seed=99, b=40, workers=1)
    assert a == b
    idx = K.boot_indices(99, 50, 40)
    reps = [K.family_stats(arr["300"], ix)["H-b6"] for ix in idx]
    mu = statistics.fmean(reps)
    assert math.isclose(a["tests"]["H-b6.n300"]["se_path_boot"], statistics.stdev(reps), rel_tol=1e-12)
    assert a["tests"]["H-b6.n300"]["ci95_percentile"] == [sorted(reps)[1], sorted(reps)[38]]
    assert mu == mu
    assert set(a["verdicts"]) == {h["id"] for h in K.PRESPEC["family"]}
    assert all(r["p_holm"] >= r["p_two_sided"] for r in a["tests"].values())


def test_seed_separation_and_dc_seeds(tmp_path):
    seed = K.t5_seed(D.DA_SEED)
    assert K.check_t5_seed(seed, {"x": {1, 2}})["separate"]
    hit = K.check_t5_seed(seed, {"x": {seed}})
    assert not hit["separate"] and hit["collides_with"] == ["x"]
    (tmp_path / "scn").mkdir()
    (tmp_path / "scn" / "manifest.json").write_text(json.dumps({"seed": 5, "paths": 2}), encoding="utf-8")
    s0 = derived_seed(5, "scn", "truth-path", "0")
    got = K.dc_seed_set(tmp_path)
    assert s0 in got and derived_seed(s0, "b1") in got and len(got) == 2 * (1 + len(K.STRATEGIES))


@pytest.mark.skipif(not os.environ.get("MONEYLAB_V06_STAGE1"), reason="needs the Stage 1 directory")
def test_t5_seed_is_separate_from_the_real_seed_sets():
    stage1 = Path(os.environ["MONEYLAB_V06_STAGE1"])
    dc = stage1.parent.parent / "research_v06_diag" / "dc_main_43bd706"
    if not dc.exists():
        pytest.skip("D-c directory not found")
    sets = K.external_seed_sets(D.DA_SEED, 2000, (730, 2227), BLOCKS, stage1, dc)
    res = K.check_t5_seed(K.t5_seed(D.DA_SEED), sets)
    assert res["separate"] and res["compared"]["D-a"] == 24000 - 0 and res["compared"]["D-c"] > 0


def _fake_root(tmp_path, reps):
    basic, ext = _da_records(reps)
    root = tmp_path / "da"
    settings = {"seed": D.DA_SEED, "reps": reps, "windows": list(WINDOWS), "blocks": list(BLOCKS), "bootstrap": BOOT}
    for name, recs in (("basic", basic), ("extended", ext)):
        (root / name).mkdir(parents=True)
        (root / name / f"da_{name}.json").write_text(json.dumps({"records": recs}), encoding="utf-8")
        (root / name / "manifest.json").write_text(json.dumps({"settings": settings}), encoding="utf-8")
    for d in ("stage1", "dc"):
        (tmp_path / d).mkdir()
    return root


def test_command_end_to_end(tmp_path, monkeypatch, capsys):
    root = _fake_root(tmp_path, 24)
    monkeypatch.setattr(K, "external_seed_sets", lambda *a, **k: {"fake": {1}})
    out = tmp_path / "b2out"
    argv = ["run", "--da-root", str(root), "--stage1", str(tmp_path / "stage1"), "--dc-root", str(tmp_path / "dc"),
            "--out", str(out), "--reps", "24", "--t4-reps", "3", "--full-reps", "1", "--boot", "30"]
    assert K.main(argv) == 0
    capsys.readouterr()
    res = json.loads((out / "b2.json").read_text(encoding="utf-8"))
    assert "SYNTHETIC" in res["evidence"] and res["verification"]["records"]["ok"]
    assert res["prespec_sha256"] == K.prespec_sha256() and len(res["confirmatory"]["tests"]) == 6
    assert res["t4_surrogate_check"]["replications"] == 3
    for line in (out / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ")
        assert hashlib.sha256((out / name).read_bytes()).hexdigest() == digest
    with pytest.raises(SystemExit):                                     # never reuses a directory
        K.main(argv)
    inside = list(argv)
    inside[argv.index("--out") + 1] = str(root / "x")
    with pytest.raises(SystemExit, match="inside"):                     # never writes into a protected input
        K.main(inside)
    assert K.main(["prespec"]) == 0
    assert json.loads(capsys.readouterr().out)["sha256"] == K.prespec_sha256()


def test_recomputation_mismatch_writes_nothing(tmp_path, monkeypatch, capsys):
    root = _fake_root(tmp_path, 2)
    p = root / "extended" / "da_extended.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    data["records"][1]["300"]["L4.h1"]["se"] *= 1.0000001
    p.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setattr(K, "external_seed_sets", lambda *a, **k: {"fake": {1}})
    out = tmp_path / "b2bad"
    argv = ["run", "--da-root", str(root), "--stage1", str(tmp_path / "stage1"), "--dc-root", str(tmp_path / "dc"),
            "--out", str(out), "--reps", "2", "--t4-reps", "0", "--full-reps", "0", "--boot", "10"]
    assert K.main(argv) == 2 and not out.exists()
    assert "differs" in capsys.readouterr().err
    monkeypatch.setattr(K, "external_seed_sets", lambda *a, **k: {"fake": {K.t5_seed(D.DA_SEED)}})
    assert K.main(argv) == 3 and not out.exists()
