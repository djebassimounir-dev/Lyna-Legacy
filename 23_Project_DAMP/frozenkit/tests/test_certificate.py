import numpy as np, pandas as pd
import frozenkit as fk


def test_wilson_and_kmin():
    lo, hi = fk.wilson(5, 10)
    assert 0.2 < lo < 0.5 < hi < 0.8
    assert abs(fk.kmin([0, 1, 2], [0.0, 0.5, 1.0]) - 1.6) < 1e-9
    import math
    assert math.isnan(fk.kmin([0, 1], [0.0, 0.2]))


def _toy():
    rng = np.random.default_rng(0)
    return pd.DataFrame({"unit": np.repeat(np.arange(50), 4), "x": rng.normal(size=200), "y": rng.normal(size=200)})


def test_certificate_power_increases_and_is_resumable(tmp_path):
    data = _toy()
    inject = lambda d, k, r: d.assign(y=d["y"] + k * d["x"])                 # known slope k
    detect = lambda d: bool(np.corrcoef(d["x"], d["y"])[0, 1] * np.sqrt(len(d)) > 1.645)
    kw = dict(resample=lambda d, r: fk.cluster_bootstrap(d, "unit", r), inject=inject, detect=detect,
              kappas=[0, 0.5], reps=12, seed=1, progress=None)
    csv = str(tmp_path / "runs.csv")
    s = fk.run_certificate(data, out_csv=csv, **kw)
    assert s.loc[s.kappa == 0.5, "power"].iloc[0] > s.loc[s.kappa == 0, "power"].iloc[0]
    n_rows = len(pd.read_csv(csv))
    s2 = fk.run_certificate(data, out_csv=csv, **kw)                          # rerun: nothing recomputed
    assert len(pd.read_csv(csv)) == n_rows == 24
    assert s2.equals(s)


def test_decision_rule():
    s = pd.DataFrame({"kappa": [0, 1], "reps": [10, 10], "power": [0.0, 1.0], "ci_low": [0, 0.7], "ci_high": [0.3, 1]})
    s.attrs["kappa_min"] = 0.8
    assert fk.decision(s, plausible_kappa=1.0).startswith("TESTABLE")
    assert fk.decision(s, plausible_kappa=0.5).startswith("NOT TESTABLE")
    s.attrs["kappa_min"] = float("nan")
    assert fk.decision(s, plausible_kappa=1.0).startswith("NOT TESTABLE")
