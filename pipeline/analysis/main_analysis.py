"""Main analysis (RQ1-RQ3 as worded in the proposal, strengthened statistics).
Reads pipeline/results/artifacts_<model>.csv for every model whose evaluation is complete, writes pipeline/results/main/.
Usage: python pipeline/analysis/main_analysis.py [model ...]   (default: all models with an artifacts table)
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import repeat_lib as L

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "pipeline/results/main"; OUT.mkdir(parents=True, exist_ok=True)
models = sys.argv[1:] or sorted(p.stem.replace("artifacts_", "") for p in (ROOT / "pipeline/results").glob("artifacts_*.csv"))
df = pd.concat([pd.read_csv(ROOT / f"pipeline/results/artifacts_{m}.csv") for m in models], ignore_index=True)
df["valid"] = df.valid.astype(bool); df["correct"] = df.correct.astype(bool)
print("models:", models, "| artifacts:", len(df))
CORE = df[df.config.isin(["T0.2", "T1.0"])]

res = {}
# Data quality / completeness (reported in the paper)
res["data_quality"] = (df.groupby(["model", "benchmark", "config"])
                       .agg(artifacts=("key", "size"), valid=("valid", "mean"), correct=("correct", "mean"),
                            truncated=("finish_reason", lambda s: (s == "length").mean()),
                            extraction_failed=("extraction", lambda s: s.isin(["none", "fence_unparsable"]).mean()))
                       .reset_index())
for pop in ["correct", "valid"]:
    cells = L.cell_table(df, pop); cells.to_csv(OUT / f"cells_{pop}.csv", index=False)
    # RQ1 - repeatability under the same decoding configuration
    res[f"rq1_{pop}"] = L.two_part_summary(cells)
    res[f"varcomp_{pop}"] = L.variance_components(df, pop)
    # RQ2 - effect of temperature (core: T1.0 vs T0.2 on all benchmarks; ext: dose-response on HumanEval+)
    res[f"rq2_core_{pop}"] = L.compare_configs(cells, "T0.2", "T1.0")
    ext = [L.compare_configs(cells, "T0.2", b) for b in ["T0.0", "T0.6", "U1.0"]]
    res[f"rq2_ext_{pop}"] = pd.concat([e for e in ext if len(e)], ignore_index=True) if any(len(e) for e in ext) else pd.DataFrame()
    # RQ3 - single-generation deviation from the repeated-generation estimate
    res[f"rq3_dev_{pop}"] = L.single_draw_deviation(df, pop)

# RQ3 (decision level): replication disagreement of single- vs k-generation conclusions
flips = []
for m in models:
    for b in sorted(CORE.benchmark.unique()):
        f = L.flip_rates(CORE, "config", "T0.2", "T1.0", ks=(1, 2, 3, 5, 10), population="valid", B=2000,
                         fixed={"model": m, "benchmark": b})
        if len(f):
            flips.append(f)
if len(models) > 1:  # model-vs-model conclusions ("model B writes more complex code than A")
    for b in sorted(CORE.benchmark.unique()):
        for cfg in ["T0.2", "T1.0"]:
            for i, a in enumerate(models):
                for bm in models[i + 1:]:
                    f = L.flip_rates(CORE, "model", a, bm, ks=(1, 2, 3, 5, 10), population="valid", B=2000,
                                     fixed={"benchmark": b, "config": cfg})
                    if len(f):
                        flips.append(f)
res["rq3_flips_heldout_SUPERSEDED"] = pd.concat(flips, ignore_index=True) if flips else pd.DataFrame()
# PRIMARY decision-level analysis: two independent bootstrap studies (fixes held-out negative dependence)
boot = []
for m in models:
    for b in sorted(CORE.benchmark.unique()):
        f = L.flip_rates_boot(CORE, "config", "T0.2", "T1.0", ks=(1, 2, 3, 5, 10), population="valid", B=2000,
                              fixed={"model": m, "benchmark": b})
        if len(f):
            boot.append(f.assign(config="T0.2 vs T1.0"))
if len(models) > 1:
    for b in sorted(CORE.benchmark.unique()):
        for cfg in ["T0.2", "T1.0"]:
            for i, a in enumerate(models):
                for bm in models[i + 1:]:
                    f = L.flip_rates_boot(CORE, "model", a, bm, ks=(1, 2, 3, 5, 10), population="valid", B=2000,
                                          fixed={"benchmark": b, "config": cfg})
                    if len(f):
                        boot.append(f)
res["rq3_flips"] = pd.concat(boot, ignore_index=True) if boot else pd.DataFrame()
if len(res["rq3_flips_heldout_SUPERSEDED"]):
    res["rq3_flips_heldout_SUPERSEDED"]["config"] = res["rq3_flips_heldout_SUPERSEDED"]["config"].fillna("T0.2 vs T1.0")
if False:  # temperature-comparison rows compare two configs -> label them explicitly
    res["rq3_flips"]["config"] = res["rq3_flips"]["config"].fillna("T0.2 vs T1.0")
res["tool_agreement"] = L.tool_agreement(df)

for k, v in res.items():
    v.to_csv(OUT / f"{k}.csv", index=False)
with open(OUT / "SUMMARY.txt", "w") as fh:
    for k, v in res.items():
        fh.write(f"\n===== {k} =====\n{v.round(3).to_string(index=False)}\n")
print("written", OUT)
