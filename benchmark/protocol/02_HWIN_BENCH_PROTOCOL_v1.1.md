# HWIN-Bench protocol v1.1

This replaces protocol v1.0. The settings that matter are in `benchmark/config_v1_1.json`, which the scripts read directly.

1. **Source.** The 11 parameter files in `GRQA_data_v1.4.zip` (doi:10.5281/zenodo.15335450), unmodified.
2. **Checks.** A file is refused if its parameter name or unit differs from the configuration.
3. **Cleaning.** In file order: keep the first row for each observation ID, then rows with a value, date
   and coordinates, then rows whose value lies within the variable's limits (inclusive).
4. **Sampling.** If more than 200,000 rows remain, draw 200,000 without replacement using
   `numpy.random.RandomState(42).choice`.
5. **Target.** The GRQA value in its own unit. No transformation.
6. **Features.** Latitude, longitude, year, month, day of year, sin(2πd/365.25) and cos(2πd/365.25), as 32-bit floats.
7. **Folds.** scikit-learn `GroupKFold(n_splits=5)` on station ID, without shuffling. Each fold runs once.
8. **Models.** Settings not listed are scikit-learn 1.7.2 defaults.

   | Model | Settings |
   |---|---|
   | Linear regression | On features scaled to mean 0 and variance 1 |
   | Ridge | alpha 1.0 |
   | Lasso | alpha 0.1, up to 5,000 iterations |
   | Elastic net | alpha 0.1, l1_ratio 0.5, up to 5,000 iterations |
   | Random forest, extra trees | 200 trees, unlimited depth, random_state 42 |
   | Gradient boosting | 200 trees, learning rate 0.1, depth 3, random_state 42 |

9. **Measures.** MAE, RMSE, R², MAPE and median absolute error on each test fold, then the mean over folds.
   MAPE is unreliable for variables with values near zero.
10. **Intervals.** Mean ± t(0.975, 4) × standard error of the five folds. The folds share training data, so
    treat the intervals as approximate.
11. **Best model.** The highest mean R². Small gaps are not evidence that one model is better.

**Changes from v1.0:** data source, cleaning, total phosphorus in place of phosphate, scaling for linear
regression, and one run for each fold instead of five identical ones.
