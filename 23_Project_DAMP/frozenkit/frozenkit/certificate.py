"""Detectability certificate: how often does your FROZEN test detect a KNOWN signal injected into your REAL data?"""
import math, os, time
import numpy as np
import pandas as pd


def wilson(k, n, z=1.96):
    """Wilson 95% interval for a proportion k/n."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, c - h), min(1.0, c + h))


def kmin(kappas, power, level=0.8):
    """Smallest effect size with power >= level (linear interpolation); nan if never reached."""
    for i, (k, p) in enumerate(zip(kappas, power)):
        if p >= level:
            if i == 0:
                return float(k)
            k0, p0 = kappas[i - 1], power[i - 1]
            return float(k0 + (level - p0) * (k - k0) / max(p - p0, 1e-12))
    return float("nan")


def cluster_bootstrap(df, cluster_col, rng):
    """Resample whole clusters (e.g. firms) with replacement; relabel them so duplicates stay distinct."""
    groups = {g: d for g, d in df.groupby(cluster_col)}
    ids = np.array(list(groups))
    draw = rng.choice(ids, size=len(ids), replace=True)
    return pd.concat([groups[g].assign(**{cluster_col: i}) for i, g in enumerate(draw)], ignore_index=True)


def run_certificate(data, resample, inject, detect, kappas, reps, seed=0, out_csv=None, progress=print):
    """Estimate the power curve of a frozen test.

    data     : your real dataset (any object).
    resample : (data, rng) -> data_r      e.g. lambda d, r: cluster_bootstrap(d, "firm", r)
    inject   : (data_r, kappa, rng) -> data_k   adds a KNOWN signal of size kappa (kappa = 0 must add nothing)
    detect   : (data_k) -> bool or (bool, dict)  the FROZEN test's decision rule: True if it declares an effect
    kappas   : effect sizes, include 0 (false-positive rate)
    reps     : replications per effect size
    out_csv  : if given, results are appended after every run and the run is RESUMABLE
    """
    done = set()
    rows = []
    if out_csv and os.path.exists(out_csv):
        old = pd.read_csv(out_csv)
        rows = old.to_dict("records")
        done = {(round(float(r["kappa"]), 6), int(r["rep"])) for r in rows}
    t_start = time.time()
    for rep in range(reps):
        todo = [k for k in kappas if (round(float(k), 6), rep) not in done]
        if not todo:
            continue
        rng = np.random.default_rng([seed, rep])
        data_r = resample(data, rng)
        for kappa in todo:
            out = detect(inject(data_r, kappa, np.random.default_rng([seed, rep, int(round(kappa * 1000))])))
            extra = {}
            if isinstance(out, tuple):
                out, extra = out
            rows.append({"kappa": float(kappa), "rep": rep, "detect": int(bool(out)), **extra})
            if out_csv:
                pd.DataFrame(rows).to_csv(out_csv, index=False)
            if progress:
                progress(f"rep {rep + 1}/{reps} kappa={kappa}: detect={int(bool(out))} ({(time.time() - t_start) / 60:.1f} min)")
    return summarize(pd.DataFrame(rows))


def summarize(runs, level=0.8):
    """Power with Wilson intervals per effect size, plus the minimum detectable effect."""
    out = []
    for k, d in runs.groupby("kappa"):
        n = len(d)
        s = int(d["detect"].sum())
        lo, hi = wilson(s, n)
        out.append({"kappa": k, "reps": n, "power": s / n, "ci_low": lo, "ci_high": hi})
    T = pd.DataFrame(out).sort_values("kappa").reset_index(drop=True)
    T.attrs["kappa_min"] = kmin(T["kappa"].tolist(), T["power"].tolist(), level)
    return T


def decision(summary, plausible_kappa, level=0.8):
    """Pre-set rule: run the confirmatory test only if the minimum detectable effect is not larger than a plausible one."""
    km = summary.attrs.get("kappa_min", float("nan"))
    if not (km == km):  # nan
        return "NOT TESTABLE: power never reaches %.0f%% at the effect sizes tried" % (100 * level)
    if km <= plausible_kappa:
        return "TESTABLE: minimum detectable effect %.2f <= plausible %.2f" % (km, plausible_kappa)
    return "NOT TESTABLE: minimum detectable effect %.2f > plausible %.2f" % (km, plausible_kappa)
