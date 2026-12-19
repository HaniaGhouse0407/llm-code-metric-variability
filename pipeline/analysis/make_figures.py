"""Paper figures (vector PDF), validated categorical palette (blue, orange, aqua, yellow) + markers for CVD/print."""
from pathlib import Path
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = Path("pipeline/results/main"); F = Path("paper_outputs/figures")
plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#52514e", "axes.labelcolor": "#0b0b0b", "xtick.color": "#52514e", "ytick.color": "#52514e",
                     "axes.grid": True, "grid.color": "#e6e5e1", "grid.linewidth": 0.6, "axes.axisbelow": True, "legend.frameon": False})
MOD = {"qwen25-7b": "Qwen2.5-Coder-7B", "qwen3-30b": "Qwen3-Coder-30B", "deepseek-v2-lite": "DeepSeek-Coder-V2-Lite", "phi4": "Phi-4"}
COL = {"qwen25-7b": "#2a78d6", "qwen3-30b": "#eb6834", "deepseek-v2-lite": "#1baf7a", "phi4": "#eda100"}
MK = {"qwen25-7b": "o", "qwen3-30b": "s", "deepseek-v2-lite": "^", "phi4": "D"}
BEN = {"humanevalplus": "HumanEval+", "mbppplus": "MBPP+", "lcb": "LiveCodeBench"}
order = list(MOD)

# Fig RQ1: P(two random generations differ), mean over 4 metrics, valid code
p = pd.read_csv(R / "extra_pairwise.csv"); p = p[(p.population == "valid") & p.config.isin(["T0.2", "T1.0"])]
g = p.groupby(["benchmark", "model", "config"]).mean_p_pair_differs.mean().unstack("config")
fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.5), sharey=True)
for ax, b in zip(axs, BEN):
    x = np.arange(4); w = 0.36
    for j, (cfg, a) in enumerate([("T0.2", 0.45), ("T1.0", 1.0)]):
        v = [g.loc[(b, m), cfg] for m in order]
        ax.bar(x + (j - .5) * w, v, w * 0.92, color=[COL[m] for m in order], alpha=a, edgecolor="white", linewidth=1)
        for xi, vi in zip(x + (j - .5) * w, v):
            ax.text(xi, vi + .015, f"{vi*100:.0f}", ha="center", fontsize=6.5, color="#52514e")
    ax.set_title(BEN[b], fontsize=9); ax.set_xticks(x); ax.set_xticklabels(["Qwen2.5\n7B", "Qwen3\n30B", "DeepSeek\nV2-Lite", "Phi-4"], fontsize=7)
    ax.set_ylim(0, 1); ax.grid(axis="x", visible=False)
axs[0].set_ylabel("P(two generations differ)")
from matplotlib.patches import Patch
fig.legend(handles=[Patch(color="#777", alpha=.45, label="T = 0.2 (lighter bars)"), Patch(color="#777", label="T = 1.0 (darker bars)")], loc="upper center", ncol=2, fontsize=8, bbox_to_anchor=(.5, 1.06))
fig.tight_layout(); fig.savefig(F / "fig_rq1_pairwise.pdf", bbox_inches="tight"); plt.close(fig)

# Fig RQ2: dose-response on HumanEval+ (share of tasks varying, mean over metrics); left: 20 generations, right: first 5 (incl. greedy)
r1 = pd.read_csv(R / "rq1_valid.csv"); five = pd.read_csv(R / "rq2_dose_first5_valid.csv").set_index(["model", "config"]).p_varying_first5
XS = {"T0.0": 0, "T0.2": .2, "T0.6": .6, "T1.0": 1.0}
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.6), sharey=True)
for ax, title, cfgs in [(axs[0], "(a) all 20 generations per task", ["T0.2", "T0.6", "T1.0"]),
                        (axs[1], "(b) first 5 generations per task", ["T0.0", "T0.2", "T0.6", "T1.0"])]:
    for m in order:
        sub = r1[(r1.model == m) & (r1.benchmark == "humanevalplus")]
        if len(cfgs) == 3:
            ys = [sub[sub.config == c].p_varying.mean() for c in cfgs]; u = sub[sub.config == "U1.0"].p_varying.mean()
        else:
            ys = [five[(m, c)] for c in cfgs]; u = five[(m, "U1.0")]
        ax.plot([XS[c] for c in cfgs], ys, marker=MK[m], color=COL[m], lw=2, ms=5, label=MOD[m])
        ax.plot([1.28], [u], marker=MK[m], color=COL[m], ms=6, mfc="white", mew=1.6, ls="")
    ax.axvline(1.14, color="#c3c2b7", lw=.8, ls=":")
    ticks = [XS[c] for c in cfgs] + [1.28]
    lab = {0: "0.0\n(greedy)", .2: "0.2", .6: "0.6", 1.0: "1.0", 1.28: "1.0\nunrestricted"}
    ax.set_xticks(ticks); ax.set_xticklabels([lab[t] for t in ticks], fontsize=7); ax.set_xlim(-.07, 1.4)
    ax.set_title(title, fontsize=9); ax.set_xlabel("Temperature"); ax.set_ylim(0, 1.02)
axs[0].set_ylabel("Share of tasks whose\nmetric varies")
h, l = axs[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper center", ncol=4, fontsize=7.5, bbox_to_anchor=(.5, 1.07))
fig.tight_layout(); fig.savefig(F / "fig_rq2_dose.pdf", bbox_inches="tight"); plt.close(fig)

# Fig RQ3: estimated replication disagreement vs k (T1.0 vs T0.2), median over models x metrics, IQR band
f = pd.read_csv(R / "rq3_flips.csv"); f = f[f["compare"] == "T1.0 vs T0.2"]
fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.6), sharey=True)
BC = {"humanevalplus": "#2a78d6", "mbppplus": "#eb6834", "lcb": "#1baf7a"}; BM = {"humanevalplus": "o", "mbppplus": "s", "lcb": "^"}
for ax, col, t in [(axs[0], "task_disagree", "Per-task conclusion"), (axs[1], "agg_disagree", "Benchmark-mean conclusion")]:
    for b in BEN:
        s = f[f.benchmark == b].groupby("k")[col]; k = s.median().index
        ax.fill_between(k, s.quantile(.25), s.quantile(.75), color=BC[b], alpha=.08, lw=0)
        ax.plot(k, s.median(), marker=BM[b], color=BC[b], lw=2, ms=5, label=BEN[b])
    ax.axhline(.5, color="#52514e", lw=.8, ls="--"); ax.text(10, .52, "chance (50%)", ha="right", fontsize=7, color="#52514e")
    ax.set_title(t, fontsize=9); ax.set_xlabel("Generations per task (k)"); ax.set_xticks([1, 2, 3, 5, 10]); ax.set_ylim(0, .6)
axs[0].set_ylabel("Est. P(opposite conclusions)")
h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, loc="upper center", ncol=3, fontsize=7.5, bbox_to_anchor=(.5, 1.06))
fig.tight_layout(); fig.savefig(F / "fig_rq3_replication.pdf", bbox_inches="tight"); plt.close(fig)

# Fig reproducibility
rp = pd.read_csv(R / "repro_summary.csv")
fig, ax = plt.subplots(figsize=(4.6, 2.4)); x = np.arange(4); w = .36
for j, (cfg, a) in enumerate([("T0.2", .45), ("T1.0", 1)]):
    v = [rp[(rp.model == m) & (rp.config == cfg)].identical_metrics.iloc[0] for m in order]
    ax.bar(x + (j - .5) * w, v, w * .92, color=[COL[m] for m in order], alpha=a, edgecolor="white")
    for xi, vi in zip(x + (j - .5) * w, v):
        ax.text(xi, vi + .015, f"{vi*100:.0f}", ha="center", fontsize=7, color="#52514e")
ax.set_xticks(x); ax.set_xticklabels(["Qwen2.5-Coder\n7B", "Qwen3-Coder\n30B", "DeepSeek-Coder\nV2-Lite", "Phi-4"], fontsize=7); ax.set_ylim(0, 1.05); ax.grid(axis="x", visible=False)
ax.set_ylabel("Share with identical\nmetric values"); ax.legend(handles=[Patch(color="#777", alpha=.45, label="T = 0.2 (lighter bars)"), Patch(color="#777", label="T = 1.0 (darker bars)")], fontsize=7, loc="lower center", bbox_to_anchor=(.5, 1.0), ncol=2)
fig.tight_layout(); fig.savefig(F / "fig_repro.pdf", bbox_inches="tight"); plt.close(fig)
print("figures:", sorted(p.name for p in F.glob("*.pdf")))
