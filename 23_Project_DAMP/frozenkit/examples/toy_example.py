"""Toy example: does a frozen cluster-robust regression test detect an effect of x on y in a panel? Run it, then adapt it to YOUR model.

Replace three things with your own: (1) the data, (2) `inject` (how a KNOWN effect is added), (3) `frozen_test` (your frozen decision rule).
"""
import numpy as np, pandas as pd
import frozenkit as fk


def make_panel(n_units=200, n_periods=20, seed=1):
    rng = np.random.default_rng(seed)
    rows = []
    for u in range(n_units):
        a = rng.normal()
        x = rng.normal(size=n_periods)
        y = a + rng.normal(size=n_periods)          # NO true effect of x on y in the real data
        rows.append(pd.DataFrame({"unit": u, "t": np.arange(n_periods), "x": x, "y": y}))
    return pd.concat(rows, ignore_index=True)


def inject(df, kappa, rng):
    """Add a known signal: kappa standard deviations of y times the standardised x. kappa = 0 adds nothing."""
    out = df.copy()
    z = (out["x"] - out["x"].mean()) / out["x"].std()
    out["y"] = out["y"] + kappa * out["y"].std() * z
    return out


def frozen_test(df):
    """FROZEN decision rule: unit-clustered OLS slope of y on x (with unit effects removed); one-sided 5% test."""
    d = df.copy()
    for c in ("x", "y"):
        d[c] = d[c] - d.groupby("unit")[c].transform("mean")
    b = (d["x"] * d["y"]).sum() / (d["x"] ** 2).sum()
    e = d["y"] - b * d["x"]
    score = (d["x"] * e).groupby(d["unit"]).sum()
    se = np.sqrt((score ** 2).sum()) / (d["x"] ** 2).sum()
    return bool(b / se > 1.645)


if __name__ == "__main__":
    data = make_panel()
    summary = fk.run_certificate(
        data,
        resample=lambda d, r: fk.cluster_bootstrap(d, "unit", r),
        inject=inject,
        detect=frozen_test,
        kappas=[0, 0.02, 0.05, 0.1, 0.15],
        reps=40,
        out_csv="toy_certificate_runs.csv",
        progress=None,
    )
    print(summary.to_string(index=False))
    print("minimum detectable effect:", round(summary.attrs["kappa_min"], 3))
    print(fk.decision(summary, plausible_kappa=0.1))
