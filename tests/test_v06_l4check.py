"""F1 read-only L4 check (SYNTHETIC / NOT_EVIDENCE): statistics against brute force, pairing guard,
agreement with a report built independently, and the command on fake result files."""

import json
import math
import random
import statistics

import pytest

from moneylab.research.v06 import l4check as K

WINDOWS = ("730", "2227")


def _row(rng, exp, trades, shift=0.0):
    p = {}
    for blk in K.BLOCKS:
        pc = min(1.0, max(0.0005, round(rng.random() * 2000) / 2000))
        ps = min(1.0, max(0.0005, round(rng.random() * 2000) / 2000))
        p[blk] = [pc, ps, abs(rng.gauss(1, 0.1))]
    return {"m": rng.gauss(shift, 1), "se": abs(rng.gauss(1, 0.1)), "exp": exp, "trades": trades, "p": p}


def _files(tmp_path, reps=40, seed=1, break_exposure=False):
    rng = random.Random(seed)
    basic, ext = [], []
    for i in range(reps):
        b, e = {}, {}
        for n in WINDOWS:
            exp, trades = rng.randint(1, 99) / 100, rng.randint(1, 30)
            b[n] = {"L3.h1": _row(rng, exp, trades + 1)}
            e[n] = {"L4.h1": _row(rng, exp, trades), "L5.h1": _row(rng, exp, trades)}
        basic.append(b)
        ext.append(e)
    if break_exposure:
        basic[3]["730"]["L3.h1"]["exp"] += 0.01
    settings = {"seed": 7, "reps": reps, "windows": [730, 2227], "blocks": [5.0, 20.0, 60.0], "bootstrap": 1999,
                "theta_min": 0.3}
    root = tmp_path / "root"
    for name, recs in (("basic", basic), ("extended", ext)):
        (root / name).mkdir(parents=True)
        (root / name / f"da_{name}.json").write_text(json.dumps({"records": recs}), encoding="utf-8")
        (root / name / "manifest.json").write_text(json.dumps({"settings": settings, "git": {"commit": "abc"}}),
                                                   encoding="utf-8")
    report = _report(basic, ext)
    (root / "da_report_extended_X.json").write_text(json.dumps(report), encoding="utf-8")
    anchor = {"scenario": "fake", "anchor": {"checked": reps, "identical": reps},
              "records": [{"m": [rng.gauss(0, 1)] * 3, "se": [abs(rng.gauss(1, .1))] * 3,
                           "p": {blk: {"p1": [rng.random(), rng.random()]} for blk in K.BLOCKS}} for _ in range(reps)]}
    (root / "anchor_fake").mkdir()
    (root / "anchor_fake" / "da_anchor_fake.json").write_text(json.dumps(anchor), encoding="utf-8")
    return root, basic, ext, report


def _rows(basic, ext, n, rung):
    return [b[n]["L3.h1"] for b in basic] if rung == "L3" else [e[n][f"{rung}.h1"] for e in ext]


def _report(basic, ext):
    """The report's numbers, counted with plain loops (independent of l4check)."""
    def rt(h):
        p = sum(h) / len(h)
        return {"estimate": p, "se": math.sqrt(p * (1 - p) / len(h))}

    def pd(a, b):                      # b - a
        d = [y - x for x, y in zip(a, b)]
        return {"estimate": statistics.fmean(d), "se": statistics.stdev(d) / math.sqrt(len(d))}

    def hits(rows, blk, i, a):
        return [int(r["p"][blk][i] <= a) for r in rows], [int(r["p"][blk][i] >= 1 - a) for r in rows]

    cells, steps, methods, blocks = {}, [], [], {}
    for n in WINDOWS:
        cells[n] = {}
        for rung in K.RUNGS:
            rows = _rows(basic, ext, n, rung)
            for blk in K.BLOCKS:
                for i, meth in enumerate(K.METHODS):
                    for a in K.ALPHAS:
                        rej, opp = hits(rows, blk, i, a)
                        cells[n][f"{rung}.h1.b{blk}.{meth}.{a:g}"] = {"reject": rt(rej), "opposite": rt(opp),
                                                                      "asymmetry": pd(rej, opp)}
            for blk in K.BLOCKS:
                for a in K.ALPHAS:
                    methods.append({"key": f"{rung}.h1.n{n}.b{blk}.{a:g}",
                                    "difference": pd(hits(rows, blk, 0, a)[0], hits(rows, blk, 1, a)[0])})
            for i, meth in enumerate(K.METHODS):
                for a in K.ALPHAS:
                    base = hits(rows, "20", i, a)[0]
                    blocks[f"{rung}.h1.n{n}.{meth}.{a:g}"] = {f"b{o}-b20": pd(base, hits(rows, o, i, a)[0])
                                                              for o in ("5", "60")}
        for prev, cur in (("L3", "L4"), ("L4", "L5")):
            for a in K.ALPHAS:
                steps.append({"key": f"{cur}.h1-{prev}.h1.n{n}.b20.centred.{a:g}",
                              "difference": pd(hits(_rows(basic, ext, n, prev), "20", 0, a)[0],
                                               hits(_rows(basic, ext, n, cur), "20", 0, a)[0])})
    return {"cells": cells, "steps": {"tests": steps}, "method_effects": {"tests": methods}, "block_effects": blocks}


def test_small_statistics_against_brute_force():
    rng = random.Random(3)
    x = [rng.gauss(0, 1) for _ in range(200)]
    y = [v + rng.gauss(0, 1) for v in x]
    assert math.isclose(K.corr(x, y)["estimate"], statistics.correlation(x, y), rel_tol=1e-12)
    c = K.corr(x, y)
    assert c["ci95"][0] < c["estimate"] < c["ci95"][1]
    d = K.paired(x, y)
    diffs = [b - a for a, b in zip(x, y)]
    assert math.isclose(d["estimate"], statistics.fmean(diffs), rel_tol=1e-12)
    assert math.isclose(d["se"], statistics.stdev(diffs) / math.sqrt(200), rel_tol=1e-12)
    sym = [-3.0, -1.0, 0.0, 1.0, 3.0] * 40
    desc = K.describe(sym)
    assert abs(desc["skew"]["estimate"]) < 1e-12 and desc["median"]["estimate"] == 0.0
    assert desc["share_negative"]["share"] == 0.4
    assert K.batch_se([1.0, 2.0] * 20, K._mean) == 0.0           # every batch has the same mean
    assert K.describe([0.0, 0.0, 0.0, 10.0] * 50)["skew"]["estimate"] > 1


def test_tail_rule_includes_the_boundary():
    rej, opp = K.tails([0.05, 0.0505, 0.95, 0.9495], 0.05)
    assert rej == [1, 0, 0, 0] and opp == [0, 0, 1, 0]


def test_eigenvalues_and_effective_tests():
    assert all(math.isclose(a, b, abs_tol=1e-12) for a, b in zip(K.jacobi_eigenvalues([[2.0, 1.0], [1.0, 2.0]]), [3.0, 1.0]))
    m = [[4.0, 1.0, 0.5], [1.0, 3.0, 0.2], [0.5, 0.2, 1.0]]
    lam = K.jacobi_eigenvalues(m)
    det = (4 * (3 - 0.04) - 1 * (1 - 0.1) + 0.5 * (0.2 - 1.5))
    assert math.isclose(sum(lam), 8.0, rel_tol=1e-12) and math.isclose(math.prod(lam), det, rel_tol=1e-9)
    a = [1, 0] * 50
    assert math.isclose(K.effective_tests({"x": a, "y": a, "z": a})["m_eff"], 1.0, abs_tol=1e-9)
    assert math.isclose(K.effective_tests({"x": [1, 0, 1, 0] * 25, "y": [1, 1, 0, 0] * 25})["m_eff"], 2.0, abs_tol=1e-9)
    assert K.effective_tests({"never": [0] * 10})["m_eff"] is None


def test_decomposition_stages_collapse_when_sd_star_is_constant():
    rng = random.Random(5)
    stat = [rng.gauss(0, 1) for _ in range(400)]
    s = statistics.stdev(stat)
    ps = [rng.random() for _ in range(400)]
    res = K.decomposition(stat, [s] * 400, ps, 0.05)["stages"]
    for part in ("reject", "opposite"):
        vals = {res[k][part]["estimate"] for k in ("oracle", "var_bias", "sd_spread", "sd_dependence")}
        assert len(vals) == 1
    za = statistics.NormalDist().inv_cdf(0.95)
    assert res["oracle"]["reject"]["estimate"] == sum(v / s > za for v in stat) / 400
    assert res["centred"]["reject"]["estimate"] == sum(p <= 0.05 for p in ps) / 400
    # dependence: a large sd* exactly where |stat| is large hides rejections that a rotation shows
    ss = [abs(v) * 3 + 0.1 for v in stat]
    st = K.decomposition(stat, ss, ps, 0.05)["stages"]
    assert st["sd_dependence"]["reject"]["estimate"] < st["sd_spread"]["reject"]["estimate"]


def test_pairing_guard(tmp_path):
    root, basic, ext, _ = _files(tmp_path)
    man = json.loads((root / "basic" / "manifest.json").read_text(encoding="utf-8"))
    assert K.check_pairing({"records": basic}, {"records": ext}, man, man)["ok"]
    other = json.loads(json.dumps(man))
    other["settings"]["seed"] = 8
    assert not K.check_pairing({"records": basic}, {"records": ext}, man, other)["ok"]
    root2, basic2, ext2, _ = _files(tmp_path / "b", break_exposure=True)
    res = K.check_pairing({"records": basic2}, {"records": ext2}, man, man)
    assert not res["ok"] and res["problem_count"] == 1 and "rep 3" in res["problems"][0]
    with pytest.raises(K.PairingError):
        K.analyse(root2)


def test_report_match_and_mismatch(tmp_path):
    _, basic, ext, report = _files(tmp_path)
    lad = K.ladder({"records": basic}, {"records": ext})
    res = K.match_report(lad, report)
    assert res["mismatch_count"] == 0 and res["checked"] == 2 * (3 * 3 * 2 * 2 * 3 * 2 + 2 * 2 * 2 + 3 * 3 * 2 * 2 + 3 * 2 * 2 * 2 * 2)
    report["cells"]["730"]["L4.h1.b20.centred.0.05"]["opposite"]["estimate"] += 0.001
    res = K.match_report(lad, report)
    assert res["mismatch_count"] == 1 and "L4.h1.b20.centred.0.05.opposite" in res["mismatches"][0]["what"]


def test_l5_statistic_is_the_l4_gross_mean(tmp_path):
    _, basic, ext, _ = _files(tmp_path)
    lad = K.ladder({"records": basic}, {"records": ext})
    assert K.statistic(lad["730"], "L5") == [e["730"]["L4.h1"]["m"] for e in ext]
    assert K.statistic(lad["730"], "L3") == [b["730"]["L3.h1"]["m"] for b in basic]


def test_command_end_to_end(tmp_path, capsys):
    root, *_ = _files(tmp_path)
    assert K.main(["analyse", "--root", str(root)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert "SYNTHETIC" in out["evidence"] and out["pairing"]["ok"] and out["report_match"]["mismatch_count"] == 0
    assert set(out["ladder"]) == set(WINDOWS) and set(out["ladder"]["730"]["steps"]) == {"L4-L3", "L5-L4"}
    assert out["mechanism"]["730"]["alignment_L4_vs_L3"]["exposure_identical"]
    assert out["anchors"][0]["scenario"] == "fake"
    assert out["multiplicity"]["descriptive_z_values"] == K.count_z({k: v for k, v in out.items() if k != "multiplicity"})
    assert set(out["inputs"]) >= {"basic/da_basic.json", "extended/da_extended.json", "da_report_extended_X.json"}
