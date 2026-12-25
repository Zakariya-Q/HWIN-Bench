# What changed in HWIN-Bench v1.1

v1.0 results should not be used. This page lists each fault, its effect and the fix.

## The faults

### 1. Every US Water Quality Portal record was counted twice

The v1.0 data file held 25,850,907 rows for the 11 variables, of which 8,288,002 were exact repeats.
All of them came from the Water Quality Portal block of GRQA, which had been added twice. Rebuilding
the doubled file reproduces the published v1.0 errors for dissolved oxygen (RMSE 13.151, ridge) and
suspended solids (RMSE 3814.820, linear regression) exactly.

Copies always share a station, so they did not leak between station-grouped folds. They did give US
stations double weight, and they would leak badly in any random split of that file.

**Fix:** v1.1 reads the original GRQA files, and drops any observation ID it has already seen.

### 2. Impossible values were kept

GRQA includes values such as 44,400,000 mg/L of dissolved oxygen. A few of these decided the v1.0 error scores.

**Fix:** v1.1 applies fixed limits. The upper limits were already declared in the v1.0 validator, but
never applied, so they were not chosen to improve the v1.1 scores.

### 3. Total phosphorus was labelled as phosphate

GRQA's `TP` file is total phosphorus. v1.0 filed it under `HWIN-VAR-010`, Phosphate Phosphorus.

**Fix:** a new variable, `HWIN-VAR-050` Total Phosphorus, replaces it in the benchmark. The synonym
table now sends `TP` and the total phosphorus codes there. Phosphate is not benchmarked in v1.1.

### 4. Linear regression ignored the seasons

The features were stored as 32-bit numbers without scaling. scikit-learn's least-squares solver then
treated the sine and cosine of the date as negligible and dropped them. On the corrected temperature
data, this alone cut R² from 0.467 to 0.118.

**Fix:** linear regression now runs on scaled features, which gives the true least-squares answer.

### 5. The total ammonia file was cut short

v1.0 had 615,870 of GRQA's 717,776 total ammonia records.

**Fix:** v1.1 uses the complete file.

### 6. The documentation was wrong in places

- It gave units such as mol/m³ and kelvin, but the scores were computed in GRQA's own units (mg/L and °C).
- It said that duplicates and impossible values had been removed. They had not.
- The ammonium rule converted mg/L as N using 18 g/mol. It should use 14 g/mol. No published score used it.

## Data in v1.0 and v1.1

"Outside limits" counts unique rows that v1.1 removed.

<!-- BEGIN data -->
| Variable | Rows in v1.0 | Unique rows | Outside limits | Rows used | Limits | Largest value in GRQA |
|---|---|---|---|---|---|---|
| Water Temperature | 5,508,690 | 3,297,130 | 10,578 | 3,286,552 | -2 to 40 deg C | 9.95e+07 |
| pH | 4,702,926 | 3,165,287 | 82 | 3,165,205 | 0 to 14 pH unit | 7,700 |
| Dissolved Oxygen | 2,758,590 | 1,704,160 | 1,241 | 1,702,919 | 0 to 20 mg/L | 4.44e+07 |
| Nitrate Nitrogen | 2,343,593 | 1,562,883 | 66 | 1,562,817 | 0 to 100 mg/L as N | 10,400 |
| Ammonium Nitrogen | 999,283 | 999,283 | 182 | 999,101 | 0 to 50 mg/L as N | 89,253 |
| DO Percent Saturation | 1,690,075 | 1,089,766 | 255 | 1,089,511 | 0 to 300 % | 4.23e+59 |
| Total Suspended Solids | 1,308,520 | 974,974 | 1,906 | 973,068 | 0 to 5000 mg/L | 1.00e+09 |
| Total Nitrogen | 1,755,110 | 1,184,423 | 185 | 1,184,238 | 0 to 100 mg/L as N | 19,000 |
| Total Ammonia Nitrogen | 615,870 | 717,776 | 231 | 717,545 | 0 to 50 mg/L as N | 24,000 |
| Nitrite Nitrogen | 1,310,136 | 985,250 | 495 | 984,755 | 0 to 10 mg/L as N | 2,000 |
| Total Phosphorus | 2,858,114 | 1,983,879 | 3,564 | 1,980,315 | 0 to 10 mg/L as P | 5,232 |
| **Total** | **25,850,907** | **17,664,811** | | | | |
<!-- END data -->

## Scores in v1.0 and v1.1

The two columns use different data, so the change in score is not a change in model quality.

<!-- BEGIN comparison -->
| Variable | v1.0 best model | v1.0 R² | v1.0 RMSE | v1.1 best model | v1.1 R² | v1.1 RMSE |
|---|---|---|---|---|---|---|
| Water Temperature | Extra trees | 0.605 | 6.71 | Random forest | 0.867 | 2.95 |
| pH | Gradient boosting | 0.028 | 2.54 | Extra trees | 0.553 | 0.502 |
| Dissolved Oxygen | Ridge | 0.157 | 13.15 | Random forest | 0.594 | 1.75 |
| Nitrate Nitrogen | Random forest | 0.329 | 2.18 | Extra trees | 0.351 | 1.98 |
| Ammonium Nitrogen | Ridge | 0.001 | 2.09 | Ridge | 0.002 | 1.35 |
| DO Percent Saturation | Linear regression | 0.001 | 378.6 | Random forest | 0.381 | 18.23 |
| Total Suspended Solids | Linear regression | 0.000 | 3,815 | Random forest | 0.171 | 236.9 |
| Total Nitrogen | Gradient boosting | 0.022 | 8.62 | Extra trees | 0.387 | 3.72 |
| Total Ammonia Nitrogen | Lasso | 0.004 | 2.98 | Gradient boosting | 0.084 | 1.31 |
| Nitrite Nitrogen | Random forest | 0.170 | 0.707 | Extra trees | 0.401 | 0.175 |
| Total Phosphorus | Linear regression | 0.003 | 4.63 | Extra trees | 0.188 | 0.595 |
<!-- END comparison -->

## How much the cleaning rule matters

The v1.1 limits remove few rows, but the choice still matters. Two alternatives were tested with the same
seed, folds and models:

- **Wider limits:** suspended solids up to 100,000 mg/L and total phosphorus up to 50 mg/L.
- **GRQA outlier flag:** drop every row that GRQA marks as an outlier. This also removes many real high
  values, because nutrient data are strongly skewed.

**The suspended solids score depends on its limit.** Raising it from 5,000 to 100,000 mg/L brings back 1,886
rows, many of them probably real floods, and extra trees falls from a mean R² of 0.163 to -0.112. Treat that
v1.1 score as valid only for values up to 5,000 mg/L. For nutrients, the outlier flag changes the scores a lot
too, because it removes about a tenth of the rows, nearly all of them high.

<!-- BEGIN cleaning -->
| Variable | Cleaning rule | Rows removed | Ridge R² | Extra trees R² | Extra trees RMSE |
|---|---|---|---|---|---|
| Water Temperature | v1.1 limits | 10,578 | 0.467 | 0.855 | 3.08 |
| | GRQA outlier flag | 10,569 | 0.468 | 0.854 | 3.09 |
| pH | v1.1 limits | 82 | 0.020 | 0.553 | 0.502 |
| | GRQA outlier flag | 92,751 | 0.018 | 0.534 | 0.407 |
| Dissolved Oxygen | v1.1 limits | 1,241 | 0.358 | 0.562 | 1.81 |
| | GRQA outlier flag | 31,536 | 0.375 | 0.566 | 1.68 |
| Nitrate Nitrogen | v1.1 limits | 66 | 0.048 | 0.351 | 1.98 |
| | GRQA outlier flag | 165,169 | 0.071 | 0.505 | 0.654 |
| Ammonium Nitrogen | v1.1 limits | 182 | 0.002 | -0.036 | 1.37 |
| | GRQA outlier flag | 129,801 | 0.017 | 0.266 | 0.047 |
| DO Percent Saturation | v1.1 limits | 255 | 0.045 | 0.354 | 18.62 |
| | GRQA outlier flag | 91,397 | 0.030 | 0.284 | 12.21 |
| Total Suspended Solids | v1.1 limits | 1,906 | 0.025 | 0.163 | 238.2 |
| | Wider limits | 20 | 0.007 | -0.112 | 867.4 |
| | GRQA outlier flag | 133,592 | 0.061 | 0.268 | 15.24 |
| Total Nitrogen | v1.1 limits | 185 | 0.016 | 0.387 | 3.72 |
| | GRQA outlier flag | 106,894 | 0.043 | 0.540 | 1.01 |
| Total Ammonia Nitrogen | v1.1 limits | 231 | 0.009 | 0.063 | 1.33 |
| | GRQA outlier flag | 95,464 | 0.044 | 0.153 | 0.060 |
| Nitrite Nitrogen | v1.1 limits | 495 | 0.002 | 0.401 | 0.175 |
| | GRQA outlier flag | 114,601 | 0.048 | 0.337 | 0.013 |
| Total Phosphorus | v1.1 limits | 3,564 | 0.021 | 0.188 | 0.595 |
| | Wider limits | 173 | 0.015 | 0.154 | 0.926 |
| | GRQA outlier flag | 224,439 | 0.011 | 0.394 | 0.079 |
<!-- END cleaning -->

## Stations at the same location

Some stations in GRQA have different IDs but the same coordinates, so one can be in training while its
twin is in the test fold. This table groups them together instead.

<!-- BEGIN location -->
| Variable | Extra trees R², station folds | Extra trees R², location folds |
|---|---|---|
| Water Temperature | 0.855 | 0.855 |
| pH | 0.553 | 0.542 |
| Dissolved Oxygen | 0.562 | 0.553 |
| Nitrate Nitrogen | 0.351 | 0.325 |
| Ammonium Nitrogen | -0.036 | -0.070 |
| DO Percent Saturation | 0.354 | 0.341 |
| Total Suspended Solids | 0.163 | 0.162 |
| Total Nitrogen | 0.387 | 0.391 |
| Total Ammonia Nitrogen | 0.063 | 0.051 |
| Nitrite Nitrogen | 0.401 | 0.334 |
| Total Phosphorus | 0.188 | 0.218 |
<!-- END location -->

## Not fixed yet

- The STORET and San Francisco Bay files were made with the v1.0 labels and unit rules, and have not been rebuilt.
- Several other unit rules look wrong and need review: chlorophyll-a (µg/L to mg/m³), bacterial counts
  (per 100 mL to per m³) and conductance (µS/cm to mS/m). The benchmark does not use them.
- GRQA's `DOP` (dissolved organic phosphorus) is still mapped to phosphate in the synonym table.
- Splits by region and by time are not included.
