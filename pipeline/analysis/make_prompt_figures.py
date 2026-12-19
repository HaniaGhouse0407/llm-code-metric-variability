"""Prompt-study figures in the same style as the existing Phase 3 figures (serif, bars, light/dark = T 0.2/1.0)."""
from pathlib import Path
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Patch
RP = Path("pipeline/results/prompt"); F = Path("paper_outputs/figures")
plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#52514e", "axes.labelcolor": "#0b0b0b", "xtick.color": "#52514e", "ytick.color": "#52514e",
                     "axes.grid": True, "grid.color": "#e6e5e1", "grid.linewidth": 0.6, "axes.axisbelow": True, "legend.frameon": False})
BEN = {"humanevalplus": "HumanEval+", "mbppplus": "MBPP+", "lcb": "LiveCodeBench"}
MET = ["SLOC", "CC", "HalsteadVolume", "MI"]; ML = ["SLOC", "CC", "HV", "MI"]
BLUE = "#2a78d6"

# (a) wording share of within-task variance over the four equivalent prompts (median over models)
d = pd.read_csv(RP / "D_decomp_paraphrase_valid.csv"); d["ws"] = d.var_prompt / (d.var_prompt + d.var_sampling)
fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.4), sharey=True)
for ax, b in zip(axs, BEN):
    x = np.arange(4); w = .36
    for j, (T, a) in enumerate([("T0.2", .45), ("T1.0", 1.0)]):
        v = [d[(d.benchmark == b) & (d.temp == T) & (d.metric == m)].ws.median() for m in MET]
        ax.bar(x + (j - .5) * w, v, w * .92, color=BLUE, alpha=a, edgecolor="white", linewidth=1)
        for xi, vi in zip(x + (j - .5) * w, v):
            ax.text(xi, vi + .012, f"{vi*100:.0f}", ha="center", fontsize=6.5, color="#52514e")
    ax.set_title(BEN[b], fontsize=9); ax.set_xticks(x); ax.set_xticklabels(ML, fontsize=7.5); ax.set_ylim(0, .6); ax.grid(axis="x", visible=False)
axs[0].set_ylabel("Share of within-task variance\ndue to prompt wording")
fig.legend(handles=[Patch(color=BLUE, alpha=.45, label="T = 0.2 (lighter bars)"), Patch(color=BLUE, label="T = 1.0 (darker bars)")],
           loc="upper center", ncol=2, fontsize=8, bbox_to_anchor=(.5, 1.06))
fig.tight_layout(); fig.savefig(F / "fig_prompt_wording.pdf", bbox_inches="tight"); plt.close(fig)

# (b) intent prompts: median (over models and temperatures) change of the mean metric vs P0, as a diverging heatmap
from matplotlib.colors import LinearSegmentedColormap
ic = pd.read_csv(RP / "intent_rel_change_of_mean.csv")
div = LinearSegmentedColormap.from_list("d", ["#c4501f", "#f3b597", "#f2f1ee", "#9ec5f4", "#1c5cab"])
fig, axs = plt.subplots(1, 2, figsize=(6.4, 2.3), sharey=True)
for ax, (v, title) in zip(axs, [("I1", "I1: concise"), ("I2", "I2: maintainable")]):
    M = np.array([[ic[(ic.benchmark == b) & (ic.variant == v) & (ic.metric == m)].rel_change_of_mean.median() for b in BEN] for m in MET])
    im = ax.imshow(M, cmap=div, vmin=-.3, vmax=.3, aspect="auto")
    for i in range(4):
        for j in range(3):
            ax.text(j, i, ("0%" if abs(M[i, j]) < .005 else f"{M[i, j]*100:+.0f}%"), ha="center", va="center", fontsize=8, color="white" if abs(M[i, j]) > .2 else "#0b0b0b")
    ax.set_xticks(range(3)); ax.set_xticklabels(list(BEN.values()), fontsize=7.5); ax.set_title(title, fontsize=9)
    ax.set_yticks(range(4)); ax.set_yticklabels(ML, fontsize=8)
    ax.set_xticks(np.arange(-.5, 3, 1), minor=True); ax.set_yticks(np.arange(-.5, 4, 1), minor=True)
    ax.grid(False); ax.grid(which="minor", color="white", linewidth=2); ax.tick_params(which="both", length=0)
    for sp in ax.spines.values(): sp.set_visible(False)
cb = fig.colorbar(im, ax=axs, fraction=.03, pad=.02); cb.outline.set_visible(False)
cb.ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0)); cb.set_label("change vs. P0", fontsize=8)
fig.savefig(F / "fig_prompt_intent.pdf", bbox_inches="tight"); plt.close(fig)
print("prompt figs ok")
