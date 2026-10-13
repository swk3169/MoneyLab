"""Independent re-implementations behind the D-a L0 check (SYNTHETIC / NOT_EVIDENCE)."""

import json
import math
import random
import statistics

from moneylab.research.stats import _blocks, derived_seed
from moneylab.research.v06 import diagnostics as D
from moneylab.research.v06 import l0check as C
from moneylab.research.v06 import procedures as P


def _naive_blocks(n, mean_block, rng):
    """Stationary bootstrap as specified: uniform start, geometric length (P(stop) = 1/L after each
    value), circular, the sequence cut at n values."""
    out, total = [], 0
    while total < n:
        start = rng.randrange(n)
        length = 1
        while rng.random() >= 1.0 / mean_block:
            length += 1
        length = min(length, n - total)
        out.append((start, length))
        total += length
    return out


def _naive_resample(x, n, mean_block, rng):
    idx = []
    for start, length in _naive_blocks(n, mean_block, rng):
        idx += [(start + j) % n for j in range(length)]
    return [x[i] for i in idx]


def _naive_batch_se(x, batch):
    nb = len(x) // batch
    means = [statistics.fmean(x[j * batch:(j + 1) * batch]) for j in range(nb)]
    return statistics.stdev(means) / math.sqrt(nb)


def test_resampling_matches_an_explicit_index_construction():
    rng = random.Random(1)
    for n, blk, batch in ((37, 5.0, 6), (101, 20.0, 10), (64, 60.0, 8)):
        x = [rng.gauss(0, 1) for _ in range(n)]
        means, ses = D.resample_with_se([x], mean_block=blk, resamples=200, seed=7, batch=batch)
        nrng = random.Random(7)
        for b in range(200):
            y = _naive_resample(x, n, blk, nrng)
            assert len(y) == n
            assert math.isclose(means[0][b], statistics.fmean(y), rel_tol=1e-12, abs_tol=1e-14)
            assert math.isclose(ses[0][b], _naive_batch_se(y, batch), rel_tol=1e-9)
        assert math.isclose(D.batch_se(x, batch), _naive_batch_se(x, batch), rel_tol=1e-12)


def test_block_lengths_are_geometric_with_the_stated_mean():
    rng = random.Random(3)
    for blk in (5.0, 20.0, 60.0):
        lengths = []
        while len(lengths) < 40_000:
            lengths += [ln for _, ln in _blocks(400_000, blk, rng)][:-1]     # last block is truncated
        m = statistics.fmean(lengths)
        assert abs(m - blk) < 4 * math.sqrt(blk * (blk - 1)) / math.sqrt(len(lengths))
        ones = sum(1 for ln in lengths if ln == 1) / len(lengths)
        assert abs(ones - 1 / blk) < 4 * math.sqrt(ones * (1 - ones) / len(lengths)) + 1e-3


def test_p_values_match_brute_force_counts():
    rng = random.Random(5)
    for _ in range(200):
        boot = [rng.gauss(0, 1) for _ in range(99)]
        ses = [abs(rng.gauss(1, 0.2)) + 0.01 for _ in range(99)]
        m, se, delta = rng.gauss(0, 1), abs(rng.gauss(1, 0.2)) + 0.01, rng.gauss(0.2, 0.1)
        assert P.h1_pvalue(m, boot) == (1 + len([b for b in boot if b - m >= m])) / 100
        assert P.futility_pvalue(m, boot, delta) == (1 + len([b for b in boot if b - m + delta <= m])) / 100
        t = m / se
        assert D.upper_p_student(m, se, boot, ses) == (1 + len([1 for b, s in zip(boot, ses) if (b - m) / s >= t])) / 100
        td = (m - delta) / se
        assert D.lower_p_student(m, se, boot, ses, delta) == (1 + len([1 for b, s in zip(boot, ses) if (b - m) / s <= td])) / 100
    # B = 1999: reject at alpha exactly when at most alpha * 2000 - 1 resamples are as extreme
    assert P._mc_p(99, 1999) <= 0.05 < P._mc_p(100, 1999)
    assert P._mc_p(24, 1999) <= 0.0125 < P._mc_p(25, 1999)


def test_exact_bootstrap_variance_matches_the_implementation():
    rng = random.Random(11)
    for n, blk in ((15, 4.0), (24, 10.0)):
        x = [rng.gauss(0, 1) for _ in range(n)]
        means, _ = D.resample_with_se([x], mean_block=blk, resamples=200_000, seed=13, batch=3)
        v = statistics.variance(means[0])
        assert abs(v / C.sb_variance(x, blk) - 1) < 0.02
    x = [rng.gauss(0, 1) for _ in range(40)]
    # Politis & Romano form: ordinary (non-circular) autocovariances, weights (1-k/n) q^k + (k/n) q^(n-k)
    n, q, mx = 40, 1 - 1 / 7.0, statistics.fmean(x)
    d = [v - mx for v in x]
    nc = [sum(d[t] * d[t + k] for t in range(n - k)) / n for k in range(n)]
    pr = nc[0] + 2 * sum(((1 - k / n) * q ** k + (k / n) * q ** (n - k)) * nc[k] for k in range(1, n))
    assert math.isclose(pr / n, C.sb_variance(x, 7.0), rel_tol=1e-10)
    assert abs(sum(C.circular_autocov(x))) < 1e-12                     # centred: circular sums vanish
    assert math.isclose(C.sb_variance(x, 1.0), statistics.pvariance(x) / 40, rel_tol=1e-12)
    assert math.isclose(C.sb_iid_ratio(40, 1.0), 39 / 40, rel_tol=1e-12)


def test_iid_ratio_is_the_average_exact_variance():
    rng = random.Random(17)
    n, blk, k = 30, 6.0, 4000
    acc = 0.0
    for _ in range(k):
        acc += C.sb_variance([rng.gauss(0, 1) for _ in range(n)], blk) * n
    assert abs(acc / k - C.sb_iid_ratio(n, blk)) < 0.02


def _record(m, sd, pc, ps, n="100"):
    return {n: {"L0.h1": {"m": m, "se": sd, "p": {"20": [pc, ps, sd]}}}}


def test_decompose_counts_each_component_on_the_same_replications():
    se_true = math.sqrt(1.0 / 100)
    z = statistics.NormalDist().inv_cdf(0.95)
    recs = [_record(2 * z * se_true, se_true, 0.01, 0.2),      # rejects everywhere except studentized
            _record(0.0, se_true, 0.5, 0.5),
            _record(-2 * z * se_true, se_true, 0.99, 0.99),
            _record(0.9 * z * se_true, 0.5 * se_true, 0.3, 0.3)]    # sd* small: not the oracle, sd_star rejects
    res = C.decompose(recs, sigma2=1.0)["cells"]["100|20"]["tails"]
    r = res["0.05.reject"]["rates"]
    assert r["oracle"]["estimate"] == 0.25 and r["sd_star"]["estimate"] == 0.5 and r["centred"]["estimate"] == 0.25
    assert r["studentized"]["estimate"] == 0.0
    assert res["0.05.opposite"]["rates"]["centred"]["estimate"] == 0.25
    st = res["0.05.reject"]["steps"]
    assert st["shape_and_B (centred - sd_star)"]["estimate"] == -0.25


def test_recompute_reproduces_a_stored_replication_with_l0_alone():
    cfg = D.DaConfig(rungs=("L0", "L1", "L2", "L3"), windows=(300,), blocks=(5.0, 20.0), bootstrap=19)
    recs = [D.da_replication(cfg, derived_seed(D.DA_SEED, "D-a", "rep", str(i))) for i in range(2)]
    res = C.recompute(recs, [0, 1], windows=(300,), blocks=(5.0, 20.0), bootstrap=19)
    s = res["summary"]["300"]
    assert s["all_m_se_equal"] and s["blocks"]["5"]["all_p_equal"] and s["blocks"]["20"]["all_p_equal"]
    assert res["rows"][1]["rep"] == 1


def test_compare_and_cli(tmp_path, capsys):
    cfg = D.DaConfig(rungs=("L0",), windows=(300,), blocks=(20.0,), bootstrap=9)
    recs = [D.da_replication(cfg, derived_seed(D.DA_SEED, "D-a", "rep", str(i))) for i in range(3)]
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text(json.dumps({"records": recs}), encoding="utf-8")
    other = json.loads(json.dumps(recs))
    other[2]["300"]["L0.h1"]["m"] += 1e-9
    b.write_text(json.dumps({"records": other}), encoding="utf-8")
    assert C.main(["compare", "--a", str(a), "--b", str(b), "--first", "5"]) == 0
    res = json.loads(capsys.readouterr().out)
    assert res["compared"] == 3 and res["identical"] == 2 and res["different"] == [2]
    assert C.main(["decompose", "--basic", str(a)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert "SYNTHETIC" in out["evidence"] and set(out["cells"]) == {"300|20"} and out["original_t"]["300"]["df"] == 16
