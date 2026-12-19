"""Prompt-variant experiment analysis (2026-11-21).
Variants: P0 (main study prompt; rows from artifacts_<model>.csv, core configs), P1-P3 (equivalent paraphrases),
I1 (concise), I2 (maintainable) from artifacts_prompt_<model>.csv. Config label in data = "<variant>__<T>".
Outputs pipeline/results/prompt/*.csv and PROMPT_SUMMARY.txt.
 A) data quality per variant (valid, correct, truncated, GPU)
 B) RQ1 robustness: share of tasks whose metric varies at all, per variant
 C) RQ2 robustness: T1.0 vs T0.2 variability comparison repeated under every prompt
 D) wording vs sampling: variance decomposition over equivalent prompts {P0..P3} (and over {P0,I1,I2} for contrast);
    per-task Kruskal-Wallis across the 4 equivalent prompts
 E) paired shifts of the task median vs P0 (Wilcoxon-Pratt, rank-biserial, BH) for every variant
 F) intent prompts vs P0: variability (IQR, McNemar) and pass rate
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).parent))
import repeat_lib as L

ROOT = Path(__file__).resolve().parents[2]; RES = ROOT / "pipeline/results"; OUT = RES / "prompt"; OUT.mkdir(exist_ok=True)
MODELS = ["qwen25-7b", "qwen3-30b", "deepseek-v2-lite", "phi4"]
COLS = ["model", "benchmark", "config", "task_id", "rep", "finish_reason", "gpu", "sloc", "cc", "hv", "mi", "valid", "correct"]
MCOL = {m: c for m, (c, _) in L.METRICS.items()}
PARA, INTENT = ["P0", "P1", "P2", "P3"], ["I1", "I2"]
res = {}

# P0: hardware-matched re-run from the prompt study where it exists (same GPU type as P1-P3/I1/I2), else the main study
parts, p0src, p0repro = [], {}, []
for m in MODELS:
    pr = pd.read_csv(RES / f"artifacts_prompt_{m}.csv", usecols=COLS + ["key"], low_memory=False)
    a = pd.read_csv(RES / f"artifacts_{m}.csv", usecols=COLS + ["key"], low_memory=False)
    a = a[a.config.isin(["T0.2", "T1.0"])].copy(); a["config"] = "P0__" + a.config
    if pr.config.str.startswith("P0__").any():
        p0src[m] = "prompt-study re-run (matched GPU)"; parts.append(pr)
        rr = pr[pr.config.str.startswith("P0__")].merge(a, on=["key", "config"], suffixes=("_new", "_main"))
        same = np.ones(len(rr), bool)
        for col in ["sloc", "cc", "hv", "mi"]:
            same &= np.isclose(rr[f"{col}_new"].fillna(-1), rr[f"{col}_main"].fillna(-1))
        p0repro.append(dict(model=m, pairs=len(rr), identical_metrics=float(same.mean()),
                            gpu_main=";".join(sorted(set(rr.gpu_main.astype(str)))), gpu_new=";".join(sorted(set(rr.gpu_new.astype(str))))))
    else:
        p0src[m] = "main study"; parts += [a, pr]
df = pd.concat(parts, ignore_index=True).drop(columns="key")
df["valid"] = df.valid.astype(bool); df["correct"] = df.correct.astype(bool)
df[["variant", "temp"]] = df.config.str.split("__", expand=True)
print("[LOAD]", len(df), df.groupby("variant").size().to_dict(), flush=True)

# A) data quality ------------------------------------------------------------------------------------------------
res["A_quality"] = (df.groupby(["model", "variant", "benchmark", "temp"])
                    .agg(n=("valid", "size"), valid=("valid", "mean"), correct=("correct", "mean"),
                         truncated=("finish_reason", lambda s: (s == "length").mean()),
                         gpus=("gpu", lambda s: "; ".join(sorted(set(map(str, s)))))).reset_index())

# B) per-task dispersion cells, valid and correct populations ------------------------------------------------------
cells = {}
for pop in ["valid", "correct"]:
    c = L.cell_table(df, pop); c[["variant", "temp"]] = c.config.str.split("__", expand=True); cells[pop] = c
    print("[CELLS]", pop, len(c), flush=True)
res["B_share_varying"] = (cells["valid"].groupby(["model", "benchmark", "temp", "variant", "metric"])
                          .agg(cells=("nonzero", "size"), share_varying=("nonzero", "mean"), median_iqr=("iqr", "median"))
                          .reset_index())

# C) temperature effect under every prompt ----------------------------------------------------------------------
rows = []
for v in PARA + INTENT:
    t = L.compare_configs(cells["valid"], f"{v}__T0.2", f"{v}__T1.0"); t["variant"] = v; rows.append(t)
res["C_temperature_by_variant"] = pd.concat(rows, ignore_index=True)

# D) wording vs sampling ---------------------------------------------------------------------------------------------
def decompose(d, variants, label, min_n=5):
    out, kw = [], []
    d = d[d.variant.isin(variants)]
    for (m, b, T), g in d.groupby(["model", "benchmark", "temp"]):
        for met, col in MCOL.items():
            x = g[["task_id", "variant", col]].dropna()
            cnt = x.groupby(["task_id", "variant"]).size().unstack()
            ok = cnt[(cnt.reindex(columns=variants) >= min_n).all(axis=1)].index
            x = x[x.task_id.isin(ok)]
            if len(ok) < 5:
                continue
            cs = x.groupby(["task_id", "variant"])[col].agg(["mean", "var", "size"])
            s2e = cs["var"].mean(); nbar = stats.hmean(cs["size"]); P = len(variants)
            cm = cs["mean"].unstack()
            s2p = max(cm.var(axis=1, ddof=1).mean() - s2e / nbar, 0.0)          # prompt main + task x prompt
            s2t = max(cm.mean(axis=1).var(ddof=1) - s2p / P - s2e / (P * nbar), 0.0)
            tot = s2t + s2p + s2e
            # tasks whose metric distribution differs across the prompts (Kruskal-Wallis; constant tasks = no difference)
            pv = []
            for tid, gt in x.groupby("task_id"):
                grp = [gt.loc[gt.variant == v, col].to_numpy() for v in variants]
                allv = np.concatenate(grp)
                pv.append(1.0 if allv.max() == allv.min() else stats.kruskal(*grp).pvalue)
            pv = np.array(pv)
            out.append(dict(set=label, model=m, benchmark=b, temp=T, metric=met, tasks=len(ok),
                            var_task=s2t / tot if tot else np.nan, var_prompt=s2p / tot if tot else np.nan,
                            var_sampling=s2e / tot if tot else np.nan,
                            prompt_to_sampling=s2p / s2e if s2e else np.nan,
                            share_tasks_kw_p05=float((pv < .05).mean()), share_tasks_kw_bh05=float((L.bh(pv) < .05).mean())))
    return pd.DataFrame(out)


res["D_decomp_paraphrase_valid"] = decompose(df[df.valid], PARA, "paraphrase")
res["D_decomp_intent_valid"] = decompose(df[df.valid], ["P0"] + INTENT, "P0+intent")
res["D_decomp_paraphrase_correct"] = decompose(df[df.correct], PARA, "paraphrase")
# hardware-matched check: P1-P3 were generated on the same GPU type for every model (P0 was not, for qwen25 and qwen3)
res["D_decomp_P123_valid"] = decompose(df[df.valid], ["P1", "P2", "P3"], "P1-P3 only")
print("[DECOMP DONE]", flush=True)

# E) shift of task medians vs P0 --------------------------------------------------------------------------------------
rows = []
c = cells["valid"]
for (m, b, T, met), g in c.groupby(["model", "benchmark", "temp", "metric"]):
    base = g[g.variant == "P0"].set_index("task_id")["median"]
    for v in ["P1", "P2", "P3"] + INTENT:
        alt = g[g.variant == v].set_index("task_id")["median"]; com = base.index.intersection(alt.index)
        if len(com) < 5:
            continue
        diff = (alt.loc[com] - base.loc[com]).to_numpy(float); nz = diff[diff != 0]
        if len(nz):
            p = float(stats.wilcoxon(diff, zero_method="pratt").pvalue); r = stats.rankdata(np.abs(nz))
            rb = (r[nz > 0].sum() - r[nz < 0].sum()) / r.sum()
        else:
            p, rb = 1.0, 0.0
        rel = np.nanmedian(diff / np.where(base.loc[com].to_numpy(float) == 0, np.nan, base.loc[com].to_numpy(float)))
        rows.append(dict(model=m, benchmark=b, temp=T, metric=met, variant=v, tasks=len(com), share_tasks_changed=float((diff != 0).mean()),
                         mean_diff=float(diff.mean()), median_rel_change=float(rel), wilcoxon_p=p, rank_biserial=float(rb)))
e = pd.DataFrame(rows); e["p_bh"] = np.nan
for kind, idx in [("para", e.variant.isin(["P1", "P2", "P3"])), ("intent", e.variant.isin(INTENT))]:
    e.loc[idx, "p_bh"] = L.bh(e.loc[idx, "wilcoxon_p"].to_numpy())
res["E_median_shift_vs_P0"] = e

# F) intent vs P0: variability and pass rate -----------------------------------------------------------------------
rows = []
for v in INTENT:
    for T in ["T0.2", "T1.0"]:
        t = L.compare_configs(cells["valid"], f"P0__{T}", f"{v}__{T}"); t["variant"] = v; t["temp"] = T; rows.append(t)
f = pd.concat(rows, ignore_index=True); f["wilcoxon_p_bh"] = L.bh(f.wilcoxon_pratt_p.to_numpy()); f["mcnemar_p_bh"] = L.bh(f.mcnemar_p.to_numpy())
res["F_intent_variability_vs_P0"] = f
res["F_pass_rate"] = df.groupby(["model", "benchmark", "temp", "variant"]).correct.mean().unstack("variant").reset_index()

for k, v in res.items():
    v.to_csv(OUT / f"{k}.csv", index=False)

# summary ------------------------------------------------------------------------------------------------------------
S = []
S.append("A) valid / correct / truncated by variant (mean over models, benchmarks, temps)\n" +
         res["A_quality"].groupby("variant")[["valid", "correct", "truncated"]].mean().round(3).to_string())
S.append("A2) GPUs per model x variant\n" + res["A_quality"].groupby(["model", "variant"]).gpus.first().to_string())
b = res["B_share_varying"]
S.append("B) share of tasks varying at all (valid; mean over models), metric x benchmark x temp by variant\n" +
         b.groupby(["metric", "benchmark", "temp", "variant"]).share_varying.mean().unstack("variant").round(3).to_string())
ct = res["C_temperature_by_variant"]
S.append("C) T1.0 vs T0.2 under each prompt: rows BH-significant (Wilcoxon on IQR) / total; median rank-biserial\n" +
         ct.groupby("variant").apply(lambda g: f"{int((g.wilcoxon_p_bh < .05).sum())}/{len(g)}  rb median {g.rank_biserial.median():.2f} "
                                     f"min {g.rank_biserial.min():.2f}").to_string())
for k in ["D_decomp_paraphrase_valid", "D_decomp_intent_valid", "D_decomp_paraphrase_correct", "D_decomp_P123_valid"]:
    d = res[k]
    S.append(f"{k}: variance shares (median over model x temp), by metric x benchmark\n" +
             d.groupby(["metric", "benchmark"])[["var_task", "var_prompt", "var_sampling", "prompt_to_sampling",
                                                  "share_tasks_kw_bh05"]].median().round(3).to_string() +
             "\n by temp:\n" + d.groupby(["temp"])[["var_prompt", "var_sampling", "prompt_to_sampling", "share_tasks_kw_bh05"]].median().round(3).to_string())
S.append("E) median shift vs P0: BH-significant / total, median rank-biserial, median share of tasks whose median changed\n" +
         e.groupby("variant").apply(lambda g: f"{int((g.p_bh < .05).sum())}/{len(g)}  rb median {g.rank_biserial.median():.2f}  "
                                    f"changed {g.share_tasks_changed.median():.2f}").to_string())
S.append("E2) intent: median relative change of task median vs P0, by metric x benchmark (median over model x temp)\n" +
         e[e.variant.isin(INTENT)].groupby(["variant", "metric", "benchmark"]).median_rel_change.median().round(3).unstack("benchmark").to_string())
S.append("E3) intent: rank-biserial by metric (median over model x bench x temp) and sign agreement\n" +
         e[e.variant.isin(INTENT)].groupby(["variant", "metric"]).agg(rb_median=("rank_biserial", "median"), rb_min=("rank_biserial", "min"),
                                                                       rb_max=("rank_biserial", "max"), sig=("p_bh", lambda s: f"{(s < .05).sum()}/{len(s)}")).to_string())
hm = e[e.variant.isin(INTENT) & e.model.isin(["deepseek-v2-lite", "phi4"])]
S.append("E4) intent, hardware-matched models only (DeepSeek, Phi-4: P0 and intent on the same GPU type)\n" +
         hm.groupby(["variant", "metric"]).agg(rb_median=("rank_biserial", "median"), rel_change=("median_rel_change", "median"),
                                               sig=("p_bh", lambda s: f"{(s < .05).sum()}/{len(s)}")).round(3).to_string())
S.append("F) intent vs P0 variability: BH-sig / total and median rank-biserial (IQR), share varying P0 -> intent\n" +
         f.groupby(["variant", "metric"]).agg(sig=("wilcoxon_p_bh", lambda s: f"{(s < .05).sum()}/{len(s)}"), rb=("rank_biserial", "median"),
                                             pv_a=("p_varying_a", "mean"), pv_b=("p_varying_b", "mean")).round(3).to_string())
S.append("F2) pass rate by variant (mean over models x temps), per benchmark\n" +
         res["F_pass_rate"].groupby("benchmark")[PARA + INTENT].mean().round(3).to_string())
# intent: relative change of the benchmark-mean metric vs P0 (per-task medians, valid programs)
med = df[df.valid].groupby(["model", "benchmark", "temp", "variant", "task_id"])[["sloc", "cc", "hv", "mi"]].median()
rows = []
for (m, b, T), gm in med.groupby(level=[0, 1, 2]):
    base = gm.xs("P0", level=3)
    for v in INTENT:
        alt = gm.xs(v, level=3); com = base.index.intersection(alt.index)
        for mt, col in zip(["SLOC", "CC", "HalsteadVolume", "MI"], ["sloc", "cc", "hv", "mi"]):
            rows.append(dict(model=m, benchmark=b, temp=T, variant=v, metric=mt, tasks=len(com),
                             rel_change_of_mean=float(alt.loc[com, col].mean() / base.loc[com, col].mean() - 1)))
ic = pd.DataFrame(rows); ic.to_csv(OUT / "intent_rel_change_of_mean.csv", index=False)
S.insert(0, "P0 source per model: " + str(p0src) + "\nP0 re-run vs main-study P0 (same key; identical four metric values):\n" + pd.DataFrame(p0repro).to_string())
S.append("G) intent relative change of mean (median over models x temps)\n" + ic.groupby(["variant", "metric", "benchmark"]).rel_change_of_mean.median().unstack().round(3).to_string())
(OUT / "PROMPT_SUMMARY.txt").write_text("\n\n".join(S) + "\n")
print("[PROMPT ANALYSIS DONE]")
