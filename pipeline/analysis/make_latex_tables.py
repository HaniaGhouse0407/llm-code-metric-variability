"""LaTeX tables for the paper, generated from result CSVs (no hand-typed numbers)."""
import re
from pathlib import Path
import pandas as pd, numpy as np
R = Path("pipeline/results/main"); T = Path("paper_outputs/tables")
MOD = {"qwen25-7b": "Qwen2.5-Coder-7B", "qwen3-30b": "Qwen3-Coder-30B", "deepseek-v2-lite": "DeepSeek-Coder-V2-Lite", "phi4": "Phi-4"}
BEN = {"humanevalplus": "HumanEval+", "mbppplus": "MBPP+", "lcb": "LiveCodeBench"}
MET = ["SLOC", "CC", "HalsteadVolume", "MI"]; METL = {"SLOC": "SLOC", "CC": "CC", "HalsteadVolume": "HV", "MI": "MI"}
order = list(MOD); bord = list(BEN)
pc = lambda v: "--" if pd.isna(v) else f"{100*v:.1f}"
def save(name, s): (T / f"{name}.tex").write_text(re.sub(r"(?<![-\w$])-(?=\d)", "$-$", s)); print("wrote", name)  # typographic minus

# T: data quality
q = pd.read_csv(R / "data_quality.csv"); q = q[q.config.isin(["T0.2", "T1.0"])]
rows = []
for m in order:
    for b in bord:
        a = q[(q.model == m) & (q.benchmark == b)].set_index("config")
        rows.append(f"{MOD[m]} & {BEN[b]} & {int(a.artifacts.sum()):,} & {pc(a.loc['T0.2','valid'])} / {pc(a.loc['T1.0','valid'])} & {pc(a.loc['T0.2','correct'])} / {pc(a.loc['T1.0','correct'])} & {pc(a.loc['T0.2','truncated'])} / {pc(a.loc['T1.0','truncated'])} \\\\")
    rows.append("\\addlinespace")
save("tab_data_quality", "\\begin{tabular}{llrccc}\n\\toprule\nModel & Benchmark & Programs & Valid (\\%) & Correct (\\%) & Truncated (\\%) \\\\\n & & (core) & $T$=0.2 / 1.0 & $T$=0.2 / 1.0 & $T$=0.2 / 1.0 \\\\\n\\midrule\n" + "\n".join(rows[:-1]) + "\n\\bottomrule\n\\end{tabular}\n")

# T: filter counts (correct population)
f = pd.read_csv(R / "extra_filter_counts.csv"); f = f[f.config.isin(["T0.2", "T1.0"]) & (f.population == "correct")]
rows = []
for b in bord:
    for m in order:
        a = f[(f.model == m) & (f.benchmark == b)].set_index("config")
        rows.append(f"{BEN[b]} & {MOD[m]} & {int(a.loc['T0.2','tasks_total'])} & {int(a.loc['T0.2','tasks_eligible'])} / {int(a.loc['T1.0','tasks_eligible'])} & {int(a.loc['T0.2','generations_eligible']):,} / {int(a.loc['T1.0','generations_eligible']):,} \\\\")
    rows.append("\\addlinespace")
save("tab_filter", "\\begin{tabular}{llrcc}\n\\toprule\nBenchmark & Model & Tasks & Eligible tasks & Programs in eligible cells \\\\\n & & & $T$=0.2 / 1.0 & $T$=0.2 / 1.0 \\\\\n\\midrule\n" + "\n".join(rows[:-1]) + "\n\\bottomrule\n\\end{tabular}\n")

# T: RQ1 per metric: share varying and P(pair differs), valid population, mean over models per benchmark x temp
p = pd.read_csv(R / "extra_pairwise.csv"); p = p[(p.population == "valid") & p.config.isin(["T0.2", "T1.0"])]
c = pd.read_csv(R / "cells_valid.csv"); c = c[c.config.isin(["T0.2", "T1.0"])]
nz = c[c.nonzero].groupby(["benchmark", "config", "metric"]).iqr.median()
rows = []
for b in bord:
    for cfg in ["T0.2", "T1.0"]:
        cells = []
        for mt in MET:
            s = p[(p.benchmark == b) & (p.config == cfg) & (p.metric == mt)]
            cells.append(f"{pc(s.share_varying_at_all.mean())} & {pc(s.mean_p_pair_differs.mean())} & {nz.get((b, cfg, mt), np.nan):.1f}")
        rows.append(f"{BEN[b] if cfg=='T0.2' else ''} & {cfg[1:]} & " + " & ".join(cells) + " \\\\")
    rows.append("\\addlinespace")
hdr = " & ".join([f"\\multicolumn{{3}}{{c}}{{{METL[m]}}}" for m in MET])
cm = " ".join([f"\\cmidrule(lr){{{3+3*i}-{5+3*i}}}" for i in range(4)])
sub = " & ".join(["Var. & Pair & IQR"] * 4)
save("tab_rq1", "\\begin{tabular}{ll" + "rrr" * 4 + "}\n\\toprule\n & & " + hdr + " \\\\\n" + cm + "\nBenchmark & $T$ & " + sub + " \\\\\n\\midrule\n" + "\n".join(rows[:-1]) + "\n\\bottomrule\n\\end{tabular}\n")

# T: RQ2 rank-biserial + mean IQR difference with CI, valid
r2 = pd.read_csv(R / "rq2_core_valid.csv")
rows = []
for b in bord:
    for m in order:
        cells = []
        for mt in MET:
            s = r2[(r2.benchmark == b) & (r2.model == m) & (r2.metric == mt)].iloc[0]
            star = "$^{*}$" if s.wilcoxon_p_bh < 0.05 else ""
            cells.append(f"{s.rank_biserial:.2f}{star} & {s.mean_iqr_diff:.2f} [{s.mean_iqr_diff_lo:.2f}, {s.mean_iqr_diff_hi:.2f}]")
        rows.append(f"{BEN[b] if m==order[0] else ''} & {MOD[m]} & {int(s.common_tasks)} & " + " & ".join(cells) + " \\\\")
    rows.append("\\addlinespace")
hdr = " & ".join([f"\\multicolumn{{2}}{{c}}{{{METL[m]}}}" for m in MET]); cm = " ".join([f"\\cmidrule(lr){{{4+2*i}-{5+2*i}}}" for i in range(4)])
save("tab_rq2", "\\begin{tabular}{lll" + "rl" * 4 + "}\n\\toprule\n & & & " + hdr + " \\\\\n" + cm + "\nBenchmark & Model & $n$ & " + " & ".join(["$r_{rb}$ & $\\Delta$IQR [95\\% CI]"] * 4) + " \\\\\n\\midrule\n" + "\n".join(rows[:-1]) + "\n\\bottomrule\n\\end{tabular}\n")

# T: RQ3 deviation: within margin (inclusive / LOO), p95 abs dev; valid
d = pd.read_csv(R / "rq3_dev_valid.csv"); d = d[d.config.isin(["T0.2", "T1.0"])]
l = pd.read_csv(R / "extra_loo_vs_inclusive.csv"); l = l[(l.population == "valid") & l.config.isin(["T0.2", "T1.0"])]
rows = []
for b in bord:
    for cfg in ["T0.2", "T1.0"]:
        cells = []
        for mt in MET:
            s = d[(d.benchmark == b) & (d.config == cfg) & (d.metric == mt)]; s2 = l[(l.benchmark == b) & (l.config == cfg) & (l.metric == mt)]
            cells.append(f"{pc(s.p_within_margin.mean())} & {pc(s2.within_margin_loo.mean())} & {s.p95_absdev.mean():.1f}")
        rows.append(f"{BEN[b] if cfg=='T0.2' else ''} & {cfg[1:]} & " + " & ".join(cells) + " \\\\")
    rows.append("\\addlinespace")
hdr = " & ".join([f"\\multicolumn{{3}}{{c}}{{{METL[m]}}}" for m in MET]); cm = " ".join([f"\\cmidrule(lr){{{3+3*i}-{5+3*i}}}" for i in range(4)])
save("tab_rq3_dev", "\\begin{tabular}{ll" + "rrr" * 4 + "}\n\\toprule\n & & " + hdr + " \\\\\n" + cm + "\nBenchmark & $T$ & " + " & ".join(["In & LOO & P95"] * 4) + " \\\\\n\\midrule\n" + "\n".join(rows[:-1]) + "\n\\bottomrule\n\\end{tabular}\n")

# T: RQ3 replication disagreement median [min, max] over models x metrics
fl = pd.read_csv(R / "rq3_flips.csv"); ft = fl[fl["compare"] == "T1.0 vs T0.2"]
rows = []
for b in bord:
    cells = []
    for col in ["task_disagree", "agg_disagree"]:
        for k in [1, 3, 5, 10]:
            s = ft[(ft.benchmark == b) & (ft.k == k)][col]
            cells.append(f"{100*s.median():.0f} [{100*s.min():.0f}, {100*s.max():.0f}]")
    rows.append(f"{BEN[b]} & " + " & ".join(cells) + " \\\\")
save("tab_rq3_flip", "\\begin{tabular}{l" + "c" * 8 + "}\n\\toprule\n & \\multicolumn{4}{c}{Per-task conclusion} & \\multicolumn{4}{c}{Benchmark-mean conclusion} \\\\\n\\cmidrule(lr){2-5} \\cmidrule(lr){6-9}\nBenchmark & $k$=1 & $k$=3 & $k$=5 & $k$=10 & $k$=1 & $k$=3 & $k$=5 & $k$=10 \\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")

# T: sensitivity summary
so1 = pd.read_csv(R / "extra_solution_only_rq1.csv"); so3 = pd.read_csv(R / "extra_solution_only_rq3.csv")
so2 = pd.read_csv(R / "extra_solution_only_rq2.csv", header=[0, 1]); so2.columns = ["_".join([x for x in c if not x.startswith("Unnamed")]) for c in so2.columns]
ts = pd.read_csv(R / "extra_truncation_sensitivity.csv")
cor2 = pd.read_csv(R / "rq2_core_correct.csv"); cor1 = pd.read_csv(R / "rq1_correct.csv"); cor1 = cor1[cor1.config.isin(["T0.2","T1.0"])]
r1v = pd.read_csv(R / "rq1_valid.csv"); r1v = r1v[r1v.config.isin(["T0.2","T1.0"])]
def rq2s(df, pcol, rcol): return f"{int((df[pcol] < .05).sum())}/{len(df)}", f"{df[rcol].min():.2f}--{df[rcol].max():.2f}"
a1, a2 = rq2s(so2, "wilcoxon_p_bh_as_generated", "rank_biserial_as_generated"); b1, b2 = rq2s(so2, "wilcoxon_p_bh_solution_only", "rank_biserial_solution_only")
c1, c2 = rq2s(cor2, "wilcoxon_p_bh", "rank_biserial"); v1, v2 = rq2s(r2, "wilcoxon_p_bh", "rank_biserial")
tq = ts[ts.population == "valid"]; t2 = tq[tq.part == "rq2_rank_biserial"]
rows = [f"Primary: as generated, all valid programs & all & {pc(r1v.p_varying.mean())} & {v1} & {v2} \\\\",
        f"Correct programs only & all & {pc(cor1.p_varying.mean())} & {c1} & {c2} \\\\",
        f"As generated (function-style tasks) & HE+, MBPP+, LCB fn. & {pc(so1.as_generated.mean())} & {a1} & {a2} \\\\",
        f"Solution-only code (test/example code removed) & HE+, MBPP+, LCB fn. & {pc(so1.solution_only.mean())} & {b1} & {b2} \\\\",
        f"Qwen3, 4{{,}}096-token budget (primary) & LCB & {pc(tq[tq.part=='rq1']['budget_4096 (primary)'].mean())} & -- & {t2['budget_4096 (primary)'].min():.2f}--{t2['budget_4096 (primary)'].max():.2f} \\\\",
        f"Qwen3, truncated outputs re-run with longer budget & LCB & {pc(tq[tq.part=='rq1']['longer_budget_for_truncated'].mean())} & -- & {t2['longer_budget_for_truncated'].min():.2f}--{t2['longer_budget_for_truncated'].max():.2f} \\\\"]
save("tab_sensitivity", "\\begin{tabular}{p{6.2cm}lccc}\n\\toprule\nAnalysis variant & Scope & Tasks varying (\\%) & RQ2 significant & RQ2 $r_{rb}$ range \\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")

# T: reproducibility
rp = pd.read_csv(R / "repro_summary.csv")
rows = [f"{MOD[m]} & " + " & ".join(f"{pc(rp[(rp.model==m)&(rp.config==cfg)][col].iloc[0])}" for cfg in ['T0.2','T1.0'] for col in ['identical_text','identical_code','identical_metrics']) + " \\\\" for m in order]
save("tab_repro", "\\begin{tabular}{lrrrrrr}\n\\toprule\n & \\multicolumn{3}{c}{$T$=0.2} & \\multicolumn{3}{c}{$T$=1.0} \\\\\n\\cmidrule(lr){2-4} \\cmidrule(lr){5-7}\nModel & Text & Code & Metrics & Text & Code & Metrics \\\\\n\\midrule\n" + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n")
