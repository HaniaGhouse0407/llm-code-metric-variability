"""Additional analyses requested in team review (2026-11-09). Reads pipeline/results/artifacts_<model>.csv (+ budget-ext files),
writes pipeline/results/main/extra_*.csv and EXTRAS_SUMMARY.txt.
 a) filter counts: tasks/generations included per population (cells need >=5 generations)
 b) single-generation deviation: inclusive median vs leave-one-out median (generation excluded from its own reference)
 c) pairwise view: P(two random distinct generations of a task give different values) and mean |difference| over pairs
 d) truncation sensitivity: Qwen3 on LiveCodeBench, 4,096-token budget vs truncated outputs replaced by longer-budget re-runs
 e) docstring / Maintainability Index effect on all models (within task, correct programs)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).parent))
import repeat_lib as L

ROOT = Path(__file__).resolve().parents[2]; RES = ROOT / "pipeline/results"; OUT = RES / "main"
MODELS = ["qwen25-7b", "qwen3-30b", "deepseek-v2-lite", "phi4"]
COLS = {m: c for m, (c, _) in L.METRICS.items()}
df = pd.concat([pd.read_csv(RES / f"artifacts_{m}.csv", low_memory=False) for m in MODELS], ignore_index=True)
df["valid"] = df.valid.astype(bool); df["correct"] = df.correct.astype(bool)
KEYS = ["model", "benchmark", "config", "task_id"]
res = {}

# a) filter counts ---------------------------------------------------------------------------------------------
rows = []
for (m, b, c), g in df.groupby(["model", "benchmark", "config"]):
    for pop in ["valid", "correct"]:
        n = g[g[pop]].groupby("task_id").size(); el = n[n >= 5]
        rows.append(dict(model=m, benchmark=b, config=c, population=pop, tasks_total=g.task_id.nunique(),
                         generations_total=len(g), generations_in_population=int(n.sum()),
                         tasks_eligible=len(el), generations_eligible=int(el.sum()),
                         share_tasks_eligible=len(el) / g.task_id.nunique()))
res["extra_filter_counts"] = pd.DataFrame(rows)

# b) + c) per cell -----------------------------------------------------------------------------------------------
dev, pair = [], []
for pop in ["valid", "correct"]:
    d = df[df[pop]]
    for key, g in d.groupby(KEYS):
        if len(g) < 5:
            continue
        for m, col in COLS.items():
            x = g[col].dropna().to_numpy(float); n = len(x)
            if n < 5:
                continue
            med = np.median(x); kind, mv = L.MARGINS[m]
            loo = np.array([np.median(np.delete(x, i)) for i in range(n)])
            tol_in = mv if kind == "abs" else mv * abs(med)
            tol_lo = np.full(n, mv) if kind == "abs" else mv * np.abs(loo)
            dev.append(dict(zip(KEYS, key), population=pop, metric=m, n=n,
                            within_incl=float(np.mean(np.abs(x - med) <= tol_in)),
                            within_loo=float(np.mean(np.abs(x - loo) <= tol_lo)),
                            mean_absdev_incl=float(np.mean(np.abs(x - med))), mean_absdev_loo=float(np.mean(np.abs(x - loo)))))
            _, cnt = np.unique(x, return_counts=True)
            p_diff = 1 - (cnt * (cnt - 1)).sum() / (n * (n - 1))
            diffs = np.abs(x[:, None] - x[None, :])[np.triu_indices(n, 1)]
            pair.append(dict(zip(KEYS, key), population=pop, metric=m, n=n, p_pair_differs=float(p_diff),
                             mean_abs_pair_diff=float(diffs.mean()), varies_at_all=bool(x.max() > x.min())))
dev, pair = pd.DataFrame(dev), pd.DataFrame(pair)
res["extra_loo_vs_inclusive"] = (dev.groupby(["population", "model", "benchmark", "config", "metric"])
                                 .agg(cells=("n", "size"), within_margin_incl=("within_incl", "mean"), within_margin_loo=("within_loo", "mean"),
                                      mean_absdev_incl=("mean_absdev_incl", "mean"), mean_absdev_loo=("mean_absdev_loo", "mean")).reset_index())
res["extra_pairwise"] = (pair.groupby(["population", "model", "benchmark", "config", "metric"])
                         .agg(cells=("n", "size"), share_varying_at_all=("varies_at_all", "mean"),
                              mean_p_pair_differs=("p_pair_differs", "mean"), median_p_pair_differs=("p_pair_differs", "median"),
                              mean_abs_pair_diff=("mean_abs_pair_diff", "mean")).reset_index())

# d) truncation sensitivity (Qwen3, LiveCodeBench) ----------------------------------------------------------------
q = df[(df.model == "qwen3-30b") & (df.benchmark == "lcb")].copy()
me = pd.read_csv(RES / "metrics_budget_ext_qwen3-30b.csv"); co = pd.read_csv(RES / "correct_lcb_budget_ext_qwen3-30b.csv")
ext = me[me.benchmark == "lcb"].merge(co[["key", "config", "correct"]], on=["key", "config"], how="left")
q2 = q.set_index(["key", "config"]); e2 = ext.set_index(["key", "config"]); idx = q2.index.intersection(e2.index)
for c in ["sloc", "cc", "hv", "mi", "metric_error", "correct"]:
    q2.loc[idx, c] = e2.loc[idx, c]
q2.loc[idx, "valid"] = e2.loc[idx, "metric_error"].isna().to_numpy()
q2.loc[idx, "finish_reason"] = "replaced_longer_budget"
q2 = q2.reset_index(); q2["valid"] = q2.valid.astype(bool); q2["correct"] = q2.correct.fillna(False).astype(bool)
sens = []
for label, d in [("budget_4096 (primary)", q), ("longer_budget_for_truncated", q2)]:
    for pop in ["valid", "correct"]:
        cells = L.cell_table(d, pop)
        r1 = L.two_part_summary(cells); r2 = L.compare_configs(cells, "T0.2", "T1.0")
        f = L.flip_rates_boot(d, "config", "T0.2", "T1.0", ks=(1, 5, 10), population=pop, B=1000, fixed={"model": "qwen3-30b"})
        for _, r in r1.iterrows():
            sens.append(dict(version=label, population=pop, part="rq1", config=r.config, metric=r.metric, value=r.p_varying, cells=r.cells))
        for _, r in r2.iterrows():
            sens.append(dict(version=label, population=pop, part="rq2_rank_biserial", config="T0.2 vs T1.0", metric=r.metric, value=r.rank_biserial, cells=r.common_tasks))
        for _, r in f.iterrows():
            sens.append(dict(version=label, population=pop, part=f"rq3_task_disagree_k{r.k}", config="T0.2 vs T1.0", metric=r.metric, value=r.task_disagree, cells=r.tasks))
    for c, g in d.groupby("config"):
        sens.append(dict(version=label, population="all", part="valid_rate", config=c, metric="-", value=g.valid.mean(), cells=len(g)))
        sens.append(dict(version=label, population="all", part="pass_rate", config=c, metric="-", value=g.correct.mean(), cells=len(g)))
res["extra_truncation_sensitivity"] = pd.DataFrame(sens).pivot_table(index=["population", "part", "config", "metric"], columns="version", values="value").reset_index()
res["extra_truncation_replaced_count"] = pd.DataFrame([dict(outputs_replaced_by_longer_budget=len(idx))])

# e) docstring / MI ---------------------------------------------------------------------------------------------
ds = []
c = df[df.correct]
for (m, b), g in c.groupby(["model", "benchmark"]):
    w = g.groupby(["config", "task_id", "docstring"]).mi.mean().unstack("docstring")
    w = w.dropna() if (True in w.columns and False in w.columns) else w.iloc[0:0].reindex(columns=[False, True])  # model may never write docstrings
    per = g.groupby(["config", "task_id"])
    mixed = per.docstring.agg(lambda s: 0 < s.mean() < 1); mi_var = per.mi.agg(lambda s: s.max() > s.min()); one_struct = per.structure_sha.nunique() == 1
    ds.append(dict(model=m, benchmark=b, docstring_share=float(g.docstring.mean()), cells=len(mixed),
                   cells_docstring_mixed=float(mixed.mean()), cells_with_both_forms=len(w),
                   mi_without=float(w[False].mean()) if len(w) else np.nan, mi_with=float(w[True].mean()) if len(w) else np.nan,
                   mi_diff=float((w[True] - w[False]).mean()) if len(w) else np.nan,
                   wilcoxon_p=float(stats.wilcoxon(w[True] - w[False]).pvalue) if len(w) >= 5 else np.nan,
                   mi_varying_cells=int(mi_var.sum()), mi_varying_but_structure_identical=int((mi_var & one_struct).sum())))
res["extra_docstring_mi"] = pd.DataFrame(ds)

for k, v in res.items():
    v.to_csv(OUT / f"{k}.csv", index=False)
with open(OUT / "EXTRAS_SUMMARY.txt", "w") as fh:
    for k, v in res.items():
        fh.write(f"\n===== {k} =====\n{v.round(3).to_string(index=False)}\n")
print("[EXTRAS DONE]")
