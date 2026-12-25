# HWIN-Bench v1.1

**An open benchmark for predicting river water quality at stations a model has not seen.**

[![License](https://img.shields.io/badge/License-CC--BY--4.0-green)](LICENSE)

> **v1.0 results are withdrawn. Please use v1.1.** v1.0 counted every US Water Quality Portal
> record twice, included impossible values, and labelled total phosphorus as phosphate. Its scores
> should not be cited or compared with. See [what changed](docs/V1_1_CORRECTIONS.md).

HWIN-Bench uses the [Global River Water Quality Archive (GRQA) v1.4](https://doi.org/10.5281/zenodo.15335450)
to test seven classical models on 11 water-quality variables. Each model gets only location and date,
so the scores are a baseline to beat rather than a practical forecasting system.

## Results

Mean over five folds. Every station is held out in exactly one fold, so models are always scored on
stations they were not trained on.

<!-- BEGIN results -->
| Variable | Best model | R² | 95% CI | RMSE | Unit |
|---|---|---|---|---|---|
| Water Temperature | Random forest | 0.867 | 0.864 to 0.871 | 2.95 | deg C |
| pH | Extra trees | 0.553 | 0.536 to 0.570 | 0.502 | pH unit |
| Dissolved Oxygen | Random forest | 0.594 | 0.582 to 0.606 | 1.75 | mg/L |
| Nitrate Nitrogen | Extra trees | 0.351 | 0.302 to 0.399 | 1.98 | mg/L as N |
| Ammonium Nitrogen | Ridge | 0.002 | -0.002 to 0.006 | 1.35 | mg/L as N |
| DO Percent Saturation | Random forest | 0.381 | 0.364 to 0.398 | 18.23 | % |
| Total Suspended Solids | Random forest | 0.171 | 0.140 to 0.203 | 236.9 | mg/L |
| Total Nitrogen | Extra trees | 0.387 | 0.321 to 0.453 | 3.72 | mg/L as N |
| Total Ammonia Nitrogen | Gradient boosting | 0.084 | -0.014 to 0.183 | 1.31 | mg/L as N |
| Nitrite Nitrogen | Extra trees | 0.401 | 0.363 to 0.438 | 0.175 | mg/L as N |
| Total Phosphorus | Extra trees | 0.188 | 0.120 to 0.256 | 0.595 | mg/L as P |
<!-- END results -->

R² is the share of variation a model explains: 1 is perfect, and near 0 is little better than always
predicting the average. Temperature is easy to predict from place and season. Ammonium and total
ammonia are close to unpredictable from these features alone, and no model does better than a mean R² of 0.1.

The four linear models trail the tree models on every variable except ammonium.

All seven models are in [RESULTS.md](benchmark/results/v1_1/RESULTS.md), and every fold is in
[summary.csv](benchmark/results/v1_1/summary.csv).

## Reproduce it

You need Python 3.11 or later, 8 GB of memory and about 12 GB of disk space.

```bash
git clone https://github.com/Zakariya-Q/HWIN-Bench.git
cd HWIN-Bench
pip install numpy==2.3.2 pandas==2.3.2 scikit-learn==1.7.2 scipy==1.16.2

# 1. Get the original data (1.2 GB)
wget https://zenodo.org/records/15335450/files/GRQA_data_v1.4.zip
unzip GRQA_data_v1.4.zip

# 2. Clean it and draw the samples (a few minutes)
python benchmark/prepare_grqa.py --grqa-dir GRQA_data --out data/benchmark_v1_1

# 3. Run all models (about 2 to 3 hours on two cores)
python benchmark/run_benchmark.py --samples data/benchmark_v1_1 --out output/v1_1
```

An interrupted run carries on from the last finished fold. To try it quickly, add
`--variables HWIN-VAR-003 --models ridge` to step 3.

Run the tests with `pip install pytest && python -m pytest tests`.

## How it works

| Step | Setting |
|---|---|
| Data | GRQA v1.4, original files, each observation ID used once |
| Value limits | Fixed limits for each variable, in [config_v1_1.json](benchmark/config_v1_1.json) |
| Sample | Up to 200,000 rows for each variable, seed 42 |
| Features | Latitude, longitude, year, month, day of year, and its sine and cosine |
| Folds | Five, grouped by station |
| Models | Linear regression, ridge, lasso, elastic net, random forest, extra trees, gradient boosting |
| Measures | MAE, RMSE, R², MAPE and median absolute error, with 95% intervals from the five folds |
| Units | As in GRQA: °C, pH units, mg/L and % |

The full definition is in the [v1.1 protocol](benchmark/protocol/02_HWIN_BENCH_PROTOCOL_v1.1.md).

## Limits to keep in mind

- **Station-grouped folds test new stations, not new regions or future years.** Nearby stations can
  still fall in different folds.
- **Some stations share a location.** Grouping by location instead changes extra trees R² by up to
  0.07, as shown in the [corrections note](docs/V1_1_CORRECTIONS.md#stations-at-the-same-location).
- **Value limits also remove some real extremes,** mainly suspended solids above 5,000 mg/L and total
  phosphorus above 10 mg/L. The suspended solids score holds only below that limit: with a wider one, the
  model tested had [no skill](docs/V1_1_CORRECTIONS.md#how-much-the-cleaning-rule-matters).
- **Some wrong values remain.** For example, US temperatures recorded in Fahrenheit but labelled Celsius
  can only be spotted above 40 degrees.
- **Coverage is uneven.** Europe and North America dominate GRQA.
- **The STORET and San Francisco Bay datasets in this repository are not part of the benchmark,** and
  have not been corrected in v1.1. They still carry v1.0 phosphorus labels and unit conversions.

## What is in the repository

| Path | Contents |
|---|---|
| `benchmark/` | v1.1 scripts, settings and protocol |
| `benchmark/results/v1_1/` | v1.1 results, sensitivity checks and data report |
| `benchmark/results/grqa_recomputation/` | v1.0 results, kept for the record only |
| `ontology/` | Variable definitions, synonyms and unit rules |
| `tests/` | Tests for the faults fixed in v1.1 |
| `docs/` | Corrections note, and the v1.0 documentation |

## Cite

```bibtex
@software{hwin_bench,
  title   = {HWIN-Bench v1.1: Heterogeneous Water Quality Intelligence Benchmark},
  author  = {{HWIN-Bench Consortium}},
  year    = {2026},
  version = {1.1.0},
  url     = {https://github.com/Zakariya-Q/HWIN-Bench}
}
```

Please also cite GRQA: Virro, H., Amatulli, G., Kmoch, A., Shen, L., & Uuemaa, E. (2021).
GRQA: Global River Water Quality Archive. *Earth System Science Data*, 13, 5483–5507.
https://doi.org/10.5194/essd-13-5483-2021

## Licence

Code and documentation are CC-BY-4.0. GRQA is CC-BY-4.0, and the STORET and Water Quality Portal data
are US public domain. See `licenses/`. Questions and bug reports are welcome in GitHub Issues.
