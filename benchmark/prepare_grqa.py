"""Build the HWIN-Bench v1.1 benchmark samples from the official GRQA v1.4 files.

For each of the 11 variables this script
  1. reads the original GRQA file and checks its parameter name and unit,
  2. drops any repeated observation ID (this is what went wrong in v1.0),
  3. drops values outside the limits in config_v1_1.json,
  4. draws at most 200,000 rows with a fixed seed.

Every count is written to data_report.json.

Usage:
    python benchmark/prepare_grqa.py --grqa-dir GRQA_data --out data/benchmark_v1_1
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

CONFIG = Path(__file__).with_name("config_v1_1.json")
COLUMNS = ["obs_id", "lat_wgs84", "lon_wgs84", "obs_date", "site_id",
           "param_name", "obs_value", "unit", "source", "obs_iqr_outlier"]
NUMERIC = {"lat_wgs84", "lon_wgs84", "obs_value"}
BAD_DAY = np.iinfo(np.int32).min


def read_grqa(path, spec, chunksize=300_000):
    """Read one GRQA parameter file compactly, keeping the original row order."""
    sites, sources, parts = {}, {}, []
    dtype = {c: str for c in COLUMNS if c not in NUMERIC}
    for c in pd.read_csv(path, sep=";", usecols=COLUMNS, dtype=dtype, chunksize=chunksize):
        names = set(c["param_name"].dropna().unique())
        if not names <= set(spec["param_names"]):
            raise ValueError(f"{path.name}: unexpected parameter {names - set(spec['param_names'])}")
        units = set(c["unit"].unique())
        if units != {spec["source_unit"]}:
            raise ValueError(f"{path.name}: expected unit {spec['source_unit']!r}, found {units}")
        site_code, site_names = pd.factorize(c["site_id"].fillna("NA"))
        src_code, src_names = pd.factorize(c["source"])
        site_map = np.array([sites.setdefault(s, len(sites)) for s in site_names], np.int32)
        src_map = np.array([sources.setdefault(s, len(sources)) for s in src_names], np.int8)
        date = pd.to_datetime(c["obs_date"], errors="coerce")
        day = np.where(date.isna(), BAD_DAY,
                       date.values.astype("datetime64[D]").astype(np.int64)).astype(np.int32)
        # obs_id is a SHA-256 hex digest; its first 64 bits identify a row.
        parts.append((np.array([int(x[:16], 16) for x in c["obs_id"]], np.uint64),
                      site_map[site_code], src_map[src_code], day,
                      c["lat_wgs84"].to_numpy(np.float32), c["lon_wgs84"].to_numpy(np.float32),
                      c["obs_value"].to_numpy(np.float64),
                      (c["obs_iqr_outlier"] == "yes").to_numpy()))
    keys = ("obs_id", "station", "source", "day", "lat", "lon", "value", "iqr_outlier")
    d = {k: np.concatenate([p[i] for p in parts]) for i, k in enumerate(keys)}
    return d, np.array(list(sites)), np.array(list(sources))


def clean(d, lo, hi):
    """Return the row positions to keep, in original order, and what was removed."""
    n = len(d["value"])
    first = np.zeros(n, bool)
    first[np.unique(d["obs_id"], return_index=True)[1]] = True
    v = d["value"]
    valid = np.isfinite(v) & (d["day"] != BAD_DAY) & np.isfinite(d["lat"]) & np.isfinite(d["lon"])
    with np.errstate(invalid="ignore"):
        inside = (v >= lo) & (v <= hi)
    keep = first & valid & inside
    counts = {"rows_read": n,
              "repeated_ids_removed": int((~first).sum()),
              "missing_removed": int((first & ~valid).sum()),
              "outside_limits_removed": int((first & valid & ~inside).sum()),
              "rows_eligible": int(keep.sum())}
    return np.flatnonzero(keep), counts


def draw(positions, max_samples, seed):
    """Fixed-seed sample without replacement (same call pandas .sample() makes)."""
    if len(positions) <= max_samples:
        return positions
    return positions[np.random.RandomState(seed).choice(len(positions), max_samples, replace=False)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--grqa-dir", required=True, type=Path, help="folder with TEMP_GRQA.csv, DO_GRQA.csv, ...")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--config", type=Path, default=CONFIG)
    ap.add_argument("--variables", help="comma-separated variable IDs (default: all)")
    ap.add_argument("--no-limits", action="store_true", help="sensitivity check: keep every finite value")
    args = ap.parse_args(argv)
    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    args.out.mkdir(parents=True, exist_ok=True)
    report_path = args.out / "data_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else {}
    wanted = args.variables.split(",") if args.variables else list(cfg["variables"])
    for var in wanted:
        spec = cfg["variables"][var]
        d, sites, sources = read_grqa(args.grqa_dir / f"{spec['grqa_code']}_GRQA.csv", spec)
        lo, hi = (-np.inf, np.inf) if args.no_limits else (spec["min"], spec["max"])
        pos, counts = clean(d, lo, hi)
        s = draw(pos, cfg["max_samples"], cfg["sample_seed"])
        used, station = np.unique(d["station"][s], return_inverse=True)
        np.savez_compressed(
            args.out / f"{var}.npz", station=station.astype(np.int32), station_id=sites[used],
            source=d["source"][s], source_name=sources, day=d["day"][s], lat=d["lat"][s],
            lon=d["lon"][s], value=d["value"][s], iqr_outlier=d["iqr_outlier"][s], obs_id=d["obs_id"][s])
        v = d["value"]
        report[var] = {"grqa_code": spec["grqa_code"], "name": spec["name"], "unit": spec["unit"],
                       "limits": None if args.no_limits else [lo, hi], **counts,
                       "largest_value_in_grqa": float(v.max()),
                       "stations_eligible": int(len(np.unique(d["station"][pos]))),
                       "rows_sampled": int(len(s)), "stations_sampled": int(len(used)),
                       "sample_mean": float(v[s].mean()), "sample_std": float(v[s].std())}
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(var, json.dumps(report[var]), flush=True)


if __name__ == "__main__":
    main()
