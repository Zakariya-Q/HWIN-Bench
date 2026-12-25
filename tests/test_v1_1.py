"""Tests for the three faults fixed in v1.1, on a small made-up GRQA folder."""
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmark"))
import prepare_grqa  # noqa: E402
import run_benchmark  # noqa: E402

CFG = json.loads((ROOT / "benchmark/config_v1_1.json").read_text(encoding="utf-8"))


def make_file(folder, code, name, unit, values, repeat=False):
    rng = np.random.default_rng(0)
    rows = []
    for i, v in enumerate(values):
        site = f"S{i % 40}"
        rows.append(dict(obs_id=hashlib.sha256(f"{code}{i}".encode()).hexdigest(),
                         lat_wgs84=10 + i % 40, lon_wgs84=20 + i % 40,
                         obs_date=str(np.datetime64("2001-01-01") + int(rng.integers(0, 5000))),
                         site_id=site, param_name=name, obs_value=v, unit=unit,
                         source="WQP", obs_iqr_outlier="no"))
    rows = rows * 2 if repeat else rows
    pd.DataFrame(rows).to_csv(folder / f"{code}_GRQA.csv", sep=";", index=False)


def prepare(tmp_path, var="HWIN-VAR-003", **kw):
    prepare_grqa.main(["--grqa-dir", str(tmp_path), "--out", str(tmp_path / "s"), "--variables", var])
    return np.load(tmp_path / "s" / f"{var}.npz"), json.loads((tmp_path / "s/data_report.json").read_text())[var]


def test_repeated_records_are_removed(tmp_path):
    make_file(tmp_path, "DO", "Dissolved Oxygen", "mg/l", [8.0] * 500, repeat=True)
    z, rep = prepare(tmp_path)
    assert rep["rows_read"] == 1000 and rep["repeated_ids_removed"] == 500
    assert len(z["value"]) == len(np.unique(z["obs_id"])) == 500


def test_impossible_values_are_removed_and_limits_are_inclusive(tmp_path):
    make_file(tmp_path, "DO", "Dissolved Oxygen", "mg/l", [8.0] * 98 + [20.0, 44_400_000.0])
    z, rep = prepare(tmp_path)
    assert rep["outside_limits_removed"] == 1 and z["value"].max() == 20.0
    assert rep["largest_value_in_grqa"] == 44_400_000.0


def test_wrong_unit_or_parameter_is_refused(tmp_path):
    make_file(tmp_path, "DO", "Dissolved Oxygen", "mol/m3", [0.3] * 10)
    with pytest.raises(ValueError, match="unit"):
        prepare(tmp_path)
    make_file(tmp_path, "DO", "Total Phosphorus", "mg/l", [0.3] * 10)
    with pytest.raises(ValueError, match="parameter"):
        prepare(tmp_path)


def test_total_phosphorus_is_not_called_phosphate():
    assert "HWIN-VAR-010" not in CFG["variables"]
    assert CFG["variables"]["HWIN-VAR-050"]["grqa_code"] == "TP"
    with open(ROOT / "ontology/variable_synonym_dictionary.csv", encoding="utf-8") as f:
        ids = {r["Canonical_ID"] for r in csv.DictReader(f) if r["Synonym"] in ("TP", "00665", "Phosphorus")}
    assert ids == {"HWIN-VAR-050"}


def test_every_synonym_has_one_meaning_and_exists():
    onto = pd.read_csv(ROOT / "ontology/canonical_variable_ontology.csv", index_col=False)
    syn = pd.read_csv(ROOT / "ontology/variable_synonym_dictionary.csv", dtype=str)
    assert set(CFG["variables"]) <= set(onto["Canonical_ID"])
    grqa = syn[syn["Source_Dataset"] == "GRQA_v1.4"]
    assert (grqa.groupby("Synonym")["Canonical_ID"].nunique() == 1).all()


def test_features_match_v1_0(tmp_path):
    days = pd.date_range("1899-12-30", "2024-03-02", freq="97D")
    X = run_benchmark.features(days.values.astype("datetime64[D]").astype(int).astype(np.int32),
                               np.zeros(len(days), np.float32), np.zeros(len(days), np.float32))
    assert (X[:, 2] == days.year).all() and (X[:, 3] == days.month).all() and (X[:, 4] == days.dayofyear).all()


def test_run_and_resume(tmp_path):
    rng = np.random.default_rng(1)
    make_file(tmp_path, "DO", "Dissolved Oxygen", "mg/l", rng.uniform(2, 14, 800))
    prepare(tmp_path)
    args = ["--samples", str(tmp_path / "s"), "--out", str(tmp_path / "r"), "--variables", "HWIN-VAR-003",
            "--models", "ridge,gradient_boosting"]
    run_benchmark.main(args)
    f = tmp_path / "r/HWIN-VAR-003.json"
    full = json.loads(f.read_text())
    cut = json.loads(f.read_text())
    cut["models"]["gradient_boosting"]["folds"] = cut["models"]["gradient_boosting"]["folds"][:2]
    f.write_text(json.dumps(cut))
    run_benchmark.main(args)
    again = json.loads(f.read_text())
    a, b = (x["models"]["gradient_boosting"]["metrics"]["rmse"] for x in (full, again))
    assert a["fold_values"] == b["fold_values"] and a["n_folds"] == 5


def test_location_groups_join_stations_at_one_point():
    z = {"station_id": np.array(["A", "B", "C"]), "station": np.array([0, 1, 2]),
         "lat": np.array([1, 1, 2], np.float32), "lon": np.array([5, 5, 5], np.float32)}
    g = run_benchmark.groups_for(z, "location")
    assert g[0] == g[1] != g[2]


def test_linear_regression_uses_the_seasonal_features():
    """Unscaled float32 least squares dropped sin/cos in v1.0, far below ridge."""
    rng = np.random.default_rng(3)
    n = 5000
    day = rng.integers(0, 15000, n).astype(np.int32)
    X = run_benchmark.features(day, rng.uniform(-60, 70, n).astype(np.float32),
                               rng.uniform(-180, 180, n).astype(np.float32))
    y = (15 - 8 * X[:, 6] + rng.normal(0, 1, n)).astype(np.float32)
    r2 = {m: run_benchmark.score(y, run_benchmark.MODELS[m](1).fit(X, y).predict(X))["r2"]
          for m in ("linear_regression", "ridge")}
    assert r2["linear_regression"] > 0.9
    assert abs(r2["linear_regression"] - r2["ridge"]) < 1e-3
