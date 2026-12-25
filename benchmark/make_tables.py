"""Write every v1.1 results table from the result files, so no figure is typed by hand.

Creates benchmark/results/v1_1/summary.csv and RESULTS.md, and refreshes the blocks
between <!-- BEGIN x --> and <!-- END x --> in README.md and docs/V1_1_CORRECTIONS.md.
With --check it only reports whether the files are up to date.
"""
import csv
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "benchmark/results/v1_1"
OLD = ROOT / "benchmark/results/grqa_recomputation"
OLD_ID = {"HWIN-VAR-050": "HWIN-VAR-010"}  # v1.0 filed total phosphorus under phosphate
LABEL = {"linear_regression": "Linear regression", "ridge": "Ridge", "lasso": "Lasso",
         "elasticnet": "Elastic net", "random_forest": "Random forest",
         "extra_trees": "Extra trees", "gradient_boosting": "Gradient boosting"}


def load():
    cfg = json.loads((ROOT / "benchmark/config_v1_1.json").read_text(encoding="utf-8"))
    new = {v: json.loads((RES / f"{v}.json").read_text(encoding="utf-8")) for v in cfg["variables"]}
    old = {v: json.loads((OLD / f"{OLD_ID.get(v, v)}_results.json").read_text(encoding="utf-8")) for v in new}
    return cfg, new, old, json.loads((RES / "data_report.json").read_text(encoding="utf-8"))


def best(models):
    return max(models, key=lambda m: models[m]["metrics"]["r2"]["mean"])


def num(x):
    return f"{x:,.0f}" if abs(x) >= 1000 else f"{x:.1f}" if abs(x) >= 100 else f"{x:.2f}" if abs(x) >= 1 else f"{x:.3f}"


def tables():
    cfg, new, old, rep = load()
    out = {}
    t = ["| Variable | Best model | R² | 95% CI | RMSE | Unit |", "|---|---|---|---|---|---|"]
    c = ["| Variable | v1.0 best model | v1.0 R² | v1.0 RMSE | v1.1 best model | v1.1 R² | v1.1 RMSE |",
         "|---|---|---|---|---|---|---|"]
    d = ["| Variable | Rows in v1.0 | Unique rows | Outside limits | Rows used | Limits | Largest value in GRQA |",
         "|---|---|---|---|---|---|---|"]
    f = ["| Variable | " + " | ".join(LABEL.values()) + " |", "|---|" + "---|" * len(LABEL)]
    rows = [["variable_id", "variable", "unit", "model", "metric", "mean", "ci_low", "ci_high",
             "fold_1", "fold_2", "fold_3", "fold_4", "fold_5"]]
    v1_rows = cfg_rows = 0
    counts = {r["variable"]: int(r["rows"]) for r in csv.DictReader(open(RES / "v1_0_row_counts.csv", encoding="utf-8"))}
    for v, spec in cfg["variables"].items():
        m, o = new[v]["models"], old[v]
        b, ob = best(m), best(o)
        r2, rm = m[b]["metrics"]["r2"], m[b]["metrics"]["rmse"]
        t.append(f"| {spec['name']} | {LABEL[b]} | {r2['mean']:.3f} | {r2['ci_95'][0]:.3f} to {r2['ci_95'][1]:.3f} "
                 f"| {num(rm['mean'])} | {spec['unit']} |")
        c.append(f"| {spec['name']} | {LABEL[ob]} | {o[ob]['metrics']['r2']['mean']:.3f} | {num(o[ob]['metrics']['rmse']['mean'])} "
                 f"| {LABEL[b]} | {r2['mean']:.3f} | {num(rm['mean'])} |")
        q = rep[v]
        unique = q["rows_read"] - q["repeated_ids_removed"]
        big = q["largest_value_in_grqa"]
        d.append(f"| {spec['name']} | {counts[v]:,} | {unique:,} | {q['outside_limits_removed']:,} | {q['rows_eligible']:,} "
                 f"| {q['limits'][0]} to {q['limits'][1]} {spec['unit']} | {f'{big:.2e}' if big >= 1e6 else f'{big:,.0f}'} |")
        v1_rows += counts[v]
        cfg_rows += unique
        f.append(f"| {spec['name']} | " + " | ".join(f"{m[k]['metrics']['r2']['mean']:.3f}" for k in LABEL) + " |")
        for k in LABEL:
            for met, s in m[k]["metrics"].items():
                rows.append([v, spec["name"], spec["unit"], k, met, s["mean"], *s["ci_95"], *s["fold_values"]])
    d.append(f"| **Total** | **{v1_rows:,}** | **{cfg_rows:,}** | | | | |")
    out.update(results="\n".join(t), comparison="\n".join(c), data="\n".join(d), all_models="\n".join(f))
    loc = RES / "sensitivity_location_groups.json"
    s = json.loads(loc.read_text(encoding="utf-8"))
    g = ["| Variable | Extra trees R², station folds | Extra trees R², location folds |", "|---|---|---|"]
    for v, spec in cfg["variables"].items():
        g.append(f"| {spec['name']} | {new[v]['models']['extra_trees']['metrics']['r2']['mean']:.3f} | {s[v]['extra_trees']['r2']:.3f} |")
    out["location"] = "\n".join(g)
    s = json.loads((RES / "sensitivity_cleaning.json").read_text(encoding="utf-8"))
    g = ["| Variable | Cleaning rule | Rows removed | Ridge R² | Extra trees R² | Extra trees RMSE |", "|---|---|---|---|---|---|"]
    for v, spec in cfg["variables"].items():
        mm = new[v]["models"]
        g.append(f"| {spec['name']} | v1.1 limits | {rep[v]['outside_limits_removed']:,} | {mm['ridge']['metrics']['r2']['mean']:.3f} "
                 f"| {mm['extra_trees']['metrics']['r2']['mean']:.3f} | {num(mm['extra_trees']['metrics']['rmse']['mean'])} |")
        for key, lab in (("wide", "Wider limits"), ("grqa_flag", "GRQA outlier flag")):
            e = s.get(f"{v}|{key}")
            if e:
                g.append(f"| | {lab} | {e['removed']:,} | {e['ridge']['r2']:.3f} | {e['extra_trees']['r2']:.3f} | {num(e['extra_trees']['rmse'])} |")
    out["cleaning"] = "\n".join(g)
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerows(rows)
    return out, buf.getvalue()


def main():
    check = "--check" in sys.argv
    blocks, summary = tables()
    files = {RES / "summary.csv": summary,
             RES / "RESULTS.md": "# HWIN-Bench v1.1 results\n\nWritten by `benchmark/make_tables.py`. Do not edit by hand.\n\n"
             "R² and RMSE are means over five station-grouped folds. Intervals use a t-distribution (n=5).\n\n"
             "## Best model for each variable\n\n" + blocks["results"] + "\n\n## R² for all seven models\n\n" + blocks["all_models"] + "\n"}
    for p in (ROOT / "README.md", ROOT / "docs/V1_1_CORRECTIONS.md"):
        s = p.read_text(encoding="utf-8")
        for k, body in blocks.items():
            s = re.sub(rf"(<!-- BEGIN {k} -->\n).*?(<!-- END {k} -->)", lambda m, b=body: m[1] + b + "\n" + m[2], s, flags=re.S)
        files[p] = s
    stale = [p for p, s in files.items() if not p.exists() or p.read_text(encoding="utf-8") != s]
    if check:
        print("stale:" if stale else "all tables up to date", *[p.relative_to(ROOT) for p in stale])
        sys.exit(bool(stale))
    for p in stale:
        p.write_text(files[p], encoding="utf-8", newline="\n")
    print("updated", *[p.relative_to(ROOT) for p in stale])


if __name__ == "__main__":
    main()
