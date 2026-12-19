"""Additional paper figures: (B) RQ2 effect-size heatmap, (C) ECDF of per-task dispersion by temperature."""
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
R = Path("pipeline/results/main"); F = Path("paper_outputs/figures")
plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.edgecolor": "#52514e", "xtick.color": "#52514e", "ytick.color": "#52514e"})
MOD = {"qwen25-7b": "Qwen2.5-Coder-7B", "qwen3-30b": "Qwen3-Coder-30B", "deepseek-v2-lite": "DeepSeek-V2-Lite", "phi4": "Phi-4"}
BEN = {"humanevalplus": "HumanEval+", "mbppplus": "MBPP+", "lcb": "LiveCodeBench"}
MET = ["SLOC", "CC", "HalsteadVolume", "MI"]; ML = ["SLOC", "CC", "HV", "MI"]
blues = LinearSegmentedColormap.from_list("b", ["#f2f7fd", "#9ec5f4", "#2a78d6", "#104281"])

# (B) heatmap of rank-biserial effect sizes, RQ2
r = pd.read_csv(R / "rq2_core_valid.csv")
fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.4), sharey=True)
for ax, b in zip(axs, BEN):
    M = np.array([[r[(r.benchmark == b) & (r.model == m) & (r.metric == mt)].rank_biserial.iloc[0] for mt in MET] for m in MOD])
    P = np.array([[r[(r.benchmark == b) & (r.model == m) & (r.metric == mt)].wilcoxon_p_bh.iloc[0] for mt in MET] for m in MOD])
    im = ax.imshow(M, cmap=blues, vmin=0, vmax=1, aspect="auto")
    for i in range(4):
        for j in range(4):
            ax.text(j, i, f"{M[i,j]:.2f}" + ("*" if P[i, j] < .05 else ""), ha="center", va="center", fontsize=7.5, color="white" if M[i, j] > .55 else "#0b0b0b")
    ax.set_xticks(range(4)); ax.set_xticklabels(ML); ax.set_title(BEN[b], fontsize=9)
    ax.set_yticks(range(4)); ax.set_yticklabels(list(MOD.values()), fontsize=7.5)
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0)
cb = fig.colorbar(im, ax=axs, fraction=0.025, pad=0.02); cb.set_label("rank-biserial $r_{rb}$", fontsize=8); cb.outline.set_visible(False)
fig.savefig(F / "fig_rq2_heatmap.pdf", bbox_inches="tight"); plt.close(fig)

# (C) ECDF of per-task range (max - min across generations), SLOC and CC, by temperature, pooled over models
c = pd.read_csv(R / "cells_valid.csv"); c = c[c.config.isin(["T0.2", "T1.0"])]
fig, axs = plt.subplots(2, 3, figsize=(7.2, 3.6), sharey=True)
for row, (mt, lab, xmax) in enumerate([("SLOC", "Range of SLOC across generations (lines)", None), ("CC", "Range of CC across generations", None)]):
    for col, b in enumerate(BEN):
        ax = axs[row, col]
        for cfg, color, ls in [("T0.2", "#86b6ef", "-"), ("T1.0", "#104281", "-")]:
            x = np.sort(c[(c.benchmark == b) & (c.config == cfg) & (c.metric == mt)].range.to_numpy())
            ax.step(x, np.arange(1, len(x) + 1) / len(x), where="post", color=color, lw=1.8, ls=ls, label=f"T = {cfg[1:]}")
        hi = np.quantile(c[(c.benchmark == b) & (c.metric == mt)].range, .97)
        ax.set_xlim(-0.3, max(hi, 3)); ax.set_ylim(0, 1.01); ax.grid(color="#e6e5e1", lw=.6)
        for s in ["top", "right"]: ax.spines[s].set_visible(False)
        if row == 0: ax.set_title(BEN[b], fontsize=9)
        if col == 0: ax.set_ylabel(f"{mt}: share of tasks", fontsize=8)
        if row == 1: ax.set_xlabel("range across generations", fontsize=8)
axs[0, 2].legend(fontsize=7, loc="lower right", frameon=False)
fig.tight_layout(); fig.savefig(F / "fig_ecdf.pdf", bbox_inches="tight"); plt.close(fig)
print("ok")
