"""Additional paper figures: (B) RQ2 effect-size heatmap, (C) ECDF of per-task dispersion by temperature."""
from pathlib import Path
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
R = Path("pipeline/results/main"); F = Path("paper_outputs/figures")
plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.edgecolor": "#52514e", "xtick.color": "#52514e", "ytick.color": "#52514e"})
MOD = {"qwen25-7b": "Qwen2.5-Coder-7B", "qwen3-30b": "Qwen3-Coder-30B", "deepseek-v2-lite": "DeepSeek-Coder-V2-Lite", "phi4": "Phi-4"}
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
            ax.text(j, i, f"{M[i,j]:.2f}", ha="center", va="center", fontsize=7.5, color="white" if M[i, j] > .55 else "#0b0b0b")
    ax.set_xticks(range(4)); ax.set_xticklabels(ML); ax.set_title(BEN[b], fontsize=9)
    ax.set_yticks(range(4)); ax.set_yticklabels(list(MOD.values()), fontsize=7.5)
    for s in ax.spines.values(): s.set_visible(False)
    ax.set_xticks(np.arange(-.5, 4, 1), minor=True); ax.set_yticks(np.arange(-.5, 4, 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=2); ax.tick_params(which="minor", length=0)
    ax.tick_params(length=0)
cb = fig.colorbar(im, ax=axs, fraction=0.025, pad=0.02); cb.set_label("rank-biserial $r_{rb}$", fontsize=8); cb.outline.set_visible(False)
fig.savefig(F / "fig_rq2_heatmap.pdf", bbox_inches="tight"); plt.close(fig)

print("heatmap ok")
