"""HWIN-Bench v1.1 benchmark runner.

Same features, model settings and station-grouped folds as v1.0. It differs in three
ways: it uses the corrected samples from prepare_grqa.py; linear regression is fitted
on scaled features; and each fold runs once (v1.0 repeated identical folds five times).

Each finished fold is saved, so an interrupted run carries on where it stopped.

Usage:
    python benchmark/run_benchmark.py --samples data/benchmark_v1_1 --out output/v1_1
"""
import argparse
import json
import platform
import time
from pathlib import Path

import numpy as np
import scipy
import sklearn
from scipy import stats
from sklearn.ensemble import ExtraTreesRegressor, GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import ElasticNet, Lasso, LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, median_absolute_error, r2_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

CONFIG = Path(__file__).with_name("config_v1_1.json")
FEATURES = ["latitude", "longitude", "year", "month", "day_of_year", "sin_doy", "cos_doy"]
MODELS = {
    # Scaling does not change ordinary least squares, but without it scikit-learn's solver
    # discards the small-range seasonal columns of this float32 matrix (see V1_1_CORRECTIONS.md).
    "linear_regression": lambda j: make_pipeline(StandardScaler(), LinearRegression()),
    "ridge": lambda j: Ridge(alpha=1.0),
    "lasso": lambda j: Lasso(alpha=0.1, max_iter=5000),
    "elasticnet": lambda j: ElasticNet(alpha=0.1, l1_ratio=0.5, max_iter=5000),
    "random_forest": lambda j: RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=j),
    "extra_trees": lambda j: ExtraTreesRegressor(n_estimators=200, random_state=42, n_jobs=j),
    "gradient_boosting": lambda j: GradientBoostingRegressor(
        n_estimators=200, learning_rate=0.1, max_depth=3, random_state=42),
}


def features(day, lat, lon):
    date = day.astype("datetime64[D]")
    year = date.astype("datetime64[Y]")
    month = (date.astype("datetime64[M]") - year.astype("datetime64[M]")).astype(int) + 1
    doy = (date - year.astype("datetime64[D]")).astype(int) + 1
    return np.stack([lat, lon, year.astype(int) + 1970, month, doy,
                     np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25)],
                    axis=1).astype(np.float32)


def groups_for(z, group_by):
    """Fold groups: station ID, or location (stations at the same point share a group)."""
    if group_by == "station":
        # Name-based groups, so folds do not depend on the sample file's internal codes.
        return z["station_id"][z["station"]].astype(str)
    xy = np.round(np.stack([z["lat"], z["lon"]], 1).astype(np.float64), 4)
    return np.unique(xy, axis=0, return_inverse=True)[1].ravel()


def score(y, p):
    nz = y != 0
    return {"mae": float(mean_absolute_error(y, p)),
            "rmse": float(np.sqrt(mean_squared_error(y, p))),
            "r2": float(r2_score(y, p)),
            "mape": float(np.mean(np.abs((y[nz] - p[nz]) / y[nz])) * 100) if nz.any() else None,
            "medae": float(median_absolute_error(y, p))}


def summarise(folds):
    out = {}
    for m in ("mae", "rmse", "r2", "mape", "medae"):
        v = np.array([f[m] for f in folds], float)
        half = float(stats.sem(v) * stats.t.ppf(0.975, len(v) - 1))
        out[m] = {"mean": float(v.mean()), "std": float(v.std(ddof=1)), "median": float(np.median(v)),
                  "min": float(v.min()), "max": float(v.max()),
                  "ci_95": [float(v.mean() - half), float(v.mean() + half)],
                  "n_folds": len(v), "fold_values": v.tolist()}
    return out


def run_variable(path, models, n_folds, group_by, jobs, out_file, meta):
    z = np.load(path)
    X, y = features(z["day"], z["lat"], z["lon"]), z["value"].astype(np.float32)
    groups = groups_for(z, group_by)
    splits = list(GroupKFold(n_splits=n_folds).split(X, y, groups))
    for tr, te in splits:
        assert not set(groups[tr]) & set(groups[te]), "a group appears in both train and test"
    res = json.loads(out_file.read_text()) if out_file.exists() else {**meta, "models": {}}
    for name in models:
        entry = res["models"].setdefault(name, {"folds": []})
        for i in range(len(entry["folds"]), n_folds):
            tr, te = splits[i]
            t = time.time()
            p = MODELS[name](jobs).fit(X[tr], y[tr]).predict(X[te])
            entry["folds"].append({**score(y[te], p), "n_train": len(tr), "n_test": len(te),
                                   "seconds": round(time.time() - t, 2)})
            out_file.write_text(json.dumps(res, indent=1) + "\n")
        entry["metrics"] = summarise(entry["folds"])
        out_file.write_text(json.dumps(res, indent=1) + "\n")
        r = entry["metrics"]
        print(f"{path.stem} {name:18s} R2 {r['r2']['mean']:.4f}  RMSE {r['rmse']['mean']:.4f}", flush=True)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--samples", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--variables", help="comma-separated variable IDs (default: all)")
    ap.add_argument("--models", help="comma-separated model names (default: all seven)")
    ap.add_argument("--group-by", choices=["station", "location"], default="station")
    ap.add_argument("--jobs", type=int, default=-1)
    args = ap.parse_args(argv)
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    args.out.mkdir(parents=True, exist_ok=True)
    models = args.models.split(",") if args.models else list(MODELS)
    wanted = args.variables.split(",") if args.variables else list(cfg["variables"])
    for var in wanted:
        spec = cfg["variables"][var]
        meta = {"benchmark_version": cfg["benchmark_version"], "variable": var, "name": spec["name"],
                "unit": spec["unit"], "features": FEATURES, "group_by": args.group_by,
                "environment": {"python": platform.python_version(), "numpy": np.__version__,
                                "scikit_learn": sklearn.__version__, "scipy": scipy.__version__}}
        run_variable(args.samples / f"{var}.npz", models, cfg["n_folds"], args.group_by,
                     args.jobs, args.out / f"{var}.json", meta)


if __name__ == "__main__":
    main()
