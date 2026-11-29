# frozenkit

Two small, model-agnostic tools for testing a model honestly:

1. **Freeze**: fingerprint (SHA-256) your script, data and configuration *before* looking at any result; refuse to run if anything changed; run the test once.
2. **Certificate**: before running the test, inject a *known* signal of increasing size into your *real* data and measure how often your frozen test detects it. If the test cannot see an effect of plausible size, do not run it: a null result would tell you nothing.

Both come from a study that applied them to a structural model of cost-shock transmission to firm margins (see *Origin* below). The tools are generic: nothing here depends on that model.

## Why

A negative result is informative only if the test could have found something. Power analysis is standard, but it is usually done on idealised simulated data. The certificate keeps the structure of the real data (its missing-data mask, its noise, its clustering) and adds a signal of known shape, so it measures the power of *your* frozen test on *your* data.

## Install

```bash
pip install .            # from this folder; needs numpy and pandas
```

## Quick start

```python
import frozenkit as fk

# 1) Certificate: how often does my frozen test detect a known effect of size kappa?
summary = fk.run_certificate(
    data,                                                    # your real dataset
    resample=lambda d, rng: fk.cluster_bootstrap(d, "firm", rng),
    inject=my_inject,        # (data, kappa, rng) -> data with a KNOWN signal; kappa = 0 must add nothing
    detect=my_frozen_test,   # (data) -> True if the FROZEN decision rule declares an effect
    kappas=[0, 0.25, 0.5, 1, 2], reps=20,
    out_csv="certificate_runs.csv",                          # resumable: rerun the same command to continue
)
print(summary)                                               # power and Wilson 95% interval per kappa
print(fk.decision(summary, plausible_kappa=0.5))             # TESTABLE / NOT TESTABLE (rule fixed beforehand)

# 2) Freeze, then run once
fk.freeze(["analysis.py", "data.csv"], config={"alpha": 0.05}, out="protocol_frozen.json")
# ... deposit protocol_frozen.json and the files in a public archive now ...
fk.run_once("protocol_frozen.json", "results/", lambda: run_my_analysis())   # refuses a changed file or a second run
```

Command line:

```bash
python -m frozenkit freeze analysis.py data.csv --config config.json --out protocol_frozen.json
python -m frozenkit verify protocol_frozen.json
```

A runnable example is in `examples/toy_example.py`.

## Rules we recommend

1. Write the decision rule (statistic, threshold, multiplicity correction) and the plausible effect size **before** the certificate.
2. Run the certificate **before** the test. If the minimum detectable effect is larger than a plausible one, publish "not testable on this data" and do not run the test.
3. Freeze, deposit publicly, **then** run. Anything run before the deposit is not a pre-registration; say so.
4. Report every analysis with its status: frozen, post hoc, exploratory.
5. Include the simplest baseline (for example current level or mean reversion) and a *smoothing control*: a forecast with no model information that shrinks an overfitting base. An encompassing test also rewards lower-variance forecasts, so shrinkage can look like complementary information.

## Pitfalls we met (and the certificate exposed)

- **Injecting through an unbounded multiplier** concentrates the signal on a few extreme units; power then looks zero for the wrong reason. Bound the multiplier.
- **Omitting the current level** from a cross-sectional model makes even the true mechanism look harmful, because units recently hit rebound.
- **Averaging a scale-free statistic equally over quiet and active periods** dilutes the signal, while squared-error statistics can be dominated by outliers: certify several statistics, fix one before the freeze.

## Limits

- The certificate's powers are **upper bounds** when the injected model is correctly specified with known parameters.
- With few replications the power estimates are rough (use the Wilson intervals).
- The freeze guard is an honour system unless the record is deposited publicly with a date; it proves the order of events only to the extent that others can check it.
- This is not a substitute for a formal pre-registration or for a literature review.

## Origin and citation

Developed from: M. Djebassi, *A Frozen-Protocol Test of the DAMP Model of Delayed Cost-Shock Transmission to Firm Margins, with a Detectability Certificate*, Zenodo https://doi.org/10.5281/zenodo.24517423 (SSRN abstract ID 7753979). If you use frozenkit, please cite that work and this repository.

## License

MIT. Author: Mounir Djebassi, ORCID 0009-0009-6871-7693.
