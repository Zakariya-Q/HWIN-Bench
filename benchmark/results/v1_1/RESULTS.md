# HWIN-Bench v1.1 results

Written by `benchmark/make_tables.py`. Do not edit by hand.

R² and RMSE are means over five station-grouped folds. Intervals use a t-distribution (n=5).

## Best model for each variable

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

## R² for all seven models

| Variable | Linear regression | Ridge | Lasso | Elastic net | Random forest | Extra trees | Gradient boosting |
|---|---|---|---|---|---|---|---|
| Water Temperature | 0.467 | 0.467 | 0.465 | 0.459 | 0.867 | 0.855 | 0.817 |
| pH | 0.020 | 0.020 | 0.019 | 0.019 | 0.539 | 0.553 | 0.371 |
| Dissolved Oxygen | 0.358 | 0.358 | 0.347 | 0.349 | 0.594 | 0.562 | 0.522 |
| Nitrate Nitrogen | 0.048 | 0.048 | 0.045 | 0.047 | 0.340 | 0.351 | 0.246 |
| Ammonium Nitrogen | 0.002 | 0.002 | 0.002 | 0.002 | -0.339 | -0.036 | -0.009 |
| DO Percent Saturation | 0.045 | 0.045 | 0.044 | 0.044 | 0.381 | 0.354 | 0.272 |
| Total Suspended Solids | 0.025 | 0.025 | 0.025 | 0.025 | 0.171 | 0.163 | 0.126 |
| Total Nitrogen | 0.016 | 0.016 | 0.015 | 0.016 | 0.376 | 0.387 | 0.239 |
| Total Ammonia Nitrogen | 0.009 | 0.009 | 0.008 | 0.008 | 0.064 | 0.063 | 0.084 |
| Nitrite Nitrogen | 0.002 | 0.002 | 0.000 | 0.001 | 0.377 | 0.401 | 0.142 |
| Total Phosphorus | 0.021 | 0.021 | 0.020 | 0.020 | 0.159 | 0.188 | 0.134 |
