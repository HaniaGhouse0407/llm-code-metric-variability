"""Methodology overview, styled after SE research-paper pipeline figures (pastel phase panels with dashed edges,
icons for datasets / LLM / generated code / tests / metrics / statistics). Vector PDF."""
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Ellipse, Circle, Polygon

plt.rcParams.update({"font.family": "DejaVu Sans"})
INK, MUTE, LINE = "#2b2b2b", "#5f5d58", "#4a4a4a"
BLUE, BLUE_D, YEL, YEL_D, CORAL, GREEN, RED, SLATE = "#5b8fd9", "#2f5fa8", "#f6cd4c", "#c99a12", "#ef8a7c", "#3fa36b", "#d9534f", "#cfd8e6"
fig, ax = plt.subplots(figsize=(13, 5.7)); ax.set_xlim(0, 266); ax.set_ylim(-17, 98); ax.set_aspect("equal"); ax.axis("off")

PANELS = []
def panel(x, w, fc, ec, label):
    PANELS.append(ax.add_patch(FancyBboxPatch((x, 12), w, 80, boxstyle="round,pad=0,rounding_size=6", fc=fc, ec=ec, lw=0.8, ls=(0, (4, 3)), zorder=0)))
    ax.text(x + w / 2, 5, label, ha="center", va="center", fontsize=10.5, color=INK)
FIT = []  # (text, container patch) pairs checked after drawing
def txt(x, y, s, fs=7.6, c=INK, b=False, ha="center", va="center", within=None):
    t = ax.text(x, y, s, ha=ha, va=va, fontsize=fs, color=c, fontweight="bold" if b else "normal", zorder=20, linespacing=1.3)
    if within is not None:
        FIT.append((t, within))
    return t
def arrow(x1, y1, x2, y2, dashed=False):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), zorder=4, arrowprops=dict(arrowstyle="-|>", color=LINE, lw=0.8,
                linestyle=(0, (3, 2)) if dashed else "-", shrinkA=0, shrinkB=0, mutation_scale=9))
def brace(x1, x2, y, s):
    xs = [x1, x1 + 1, (x1 + x2) / 2 - 1, (x1 + x2) / 2, (x1 + x2) / 2 + 1, x2 - 1, x2]
    ax.plot(xs, [y - 1.5, y, y, y + 1.2, y, y, y - 1.5], color=LINE, lw=0.7, zorder=4); txt((x1 + x2) / 2, y + 4.2, s, 7.4)

# ---------------- icons ----------------
def database(cx, cy, r=6.2, h=4.0):
    for k, c in enumerate([YEL, "#f3e2a8", BLUE]):
        y = cy - 6 + k * (h + 0.6)
        ax.add_patch(Rectangle((cx - r, y), 2 * r, h, fc=c, ec=LINE, lw=0.6, zorder=6 + 2 * k))
        ax.add_patch(Ellipse((cx, y), 2 * r, 2.6, fc=c, ec=LINE, lw=0.6, zorder=6 + 2 * k))
        ax.add_patch(Ellipse((cx, y + h), 2 * r, 2.6, fc=c if k < 2 else "#9dbbe8", ec=LINE, lw=0.6, zorder=7 + 2 * k))
def prompt_doc(cx, cy, w=9, h=11.5):
    x, y = cx - w / 2, cy - h / 2
    ax.add_patch(Polygon([(x, y), (x + w, y), (x + w, y + h - 3), (x + w - 3, y + h), (x, y + h)], fc="white", ec=LINE, lw=0.7, zorder=6))
    ax.add_patch(Polygon([(x + w - 3, y + h), (x + w - 3, y + h - 3), (x + w, y + h - 3)], fc="#e8e6e1", ec=LINE, lw=0.6, zorder=7))
    for i, L in enumerate([5.5, 4.5, 6, 3.5]):
        ax.plot([x + 1.5, x + 1.5 + L], [y + h - 4.5 - 2 * i] * 2, color="#9a978f", lw=1.0, zorder=8)
def llm(cx, cy, s=8.5):
    ax.add_patch(Circle((cx, cy), s, fc="#fde8e4", ec=CORAL, lw=1.0, zorder=6))
    layers = [[-3.6, 0, 3.6], [-4.8, -1.6, 1.6, 4.8], [-2.4, 2.4]]
    xs = [cx - 4.8, cx, cx + 4.8]
    for a in range(2):
        for ya in layers[a]:
            for yb in layers[a + 1]:
                ax.plot([xs[a], xs[a + 1]], [cy + ya, cy + yb], color=CORAL, lw=0.5, alpha=.8, zorder=7)
    for a, L in enumerate(layers):
        for yy in L:
            ax.add_patch(Circle((xs[a], cy + yy), 1.0, fc="white", ec="#c4574a", lw=0.8, zorder=8))
def code_win(x, y, w=13, h=10.5, badge=True, tint="white", z=9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.2", fc=tint, ec=LINE, lw=0.7, zorder=z))
    ax.add_patch(Rectangle((x, y + h - 2.4), w, 2.4, fc=BLUE, ec=LINE, lw=0.7, zorder=z + 1))
    for i in range(3):
        ax.add_patch(Circle((x + 1.3 + i * 1.5, y + h - 1.2), 0.45, fc="white", ec="none", zorder=z + 2))
    for i, L in enumerate([7, 5, 8.5, 4]):
        ax.plot([x + 1.4, x + 1.4 + L * w / 13], [y + h - 4 - 1.6 * i] * 2, color="#8d8a83", lw=0.9, zorder=z + 1)
    if badge:
        ax.add_patch(FancyBboxPatch((x + w - 7, y + 0.8), 6, 3.6, boxstyle="round,pad=0,rounding_size=.8", fc=YEL, ec=LINE, lw=0.7, zorder=z + 2))
        ax.text(x + w - 4, y + 2.6, "</>", ha="center", va="center", fontsize=6.0, fontweight="bold", color=INK, zorder=z + 3)
def checklist(cx, cy):
    x, y = cx - 6, cy - 7.5
    ax.add_patch(FancyBboxPatch((x, y), 12, 15, boxstyle="round,pad=0,rounding_size=1.2", fc="white", ec=LINE, lw=0.7, zorder=6))
    ax.add_patch(FancyBboxPatch((cx - 3, y + 13.6), 6, 2.6, boxstyle="round,pad=0,rounding_size=.8", fc=SLATE, ec=LINE, lw=0.6, zorder=7))
    for i, ok in enumerate([True, True, False]):
        yy = y + 10.5 - 3.8 * i
        if ok:
            ax.plot([x + 1.6, x + 2.6, x + 4.4], [yy, yy - 1.1, yy + 1.2], color=GREEN, lw=1.4, zorder=8)
        else:
            ax.plot([x + 1.7, x + 4], [yy - 1.1, yy + 1.1], color=RED, lw=1.3, zorder=8); ax.plot([x + 1.7, x + 4], [yy + 1.1, yy - 1.1], color=RED, lw=1.3, zorder=8)
        ax.plot([x + 5.6, x + 10.5], [yy, yy], color="#8d8a83", lw=0.9, zorder=8)
def barchart(cx, cy):
    x, y = cx - 7, cy - 6
    ax.add_patch(FancyBboxPatch((x, y), 14, 12, boxstyle="round,pad=0,rounding_size=1.2", fc="white", ec=LINE, lw=0.7, zorder=6))
    for i, (h, c) in enumerate([(4, BLUE), (7.5, YEL), (5.5, BLUE), (9, YEL)]):
        ax.add_patch(Rectangle((x + 1.8 + i * 2.8, y + 1.5), 2, h, fc=c, ec=LINE, lw=0.5, zorder=7))
    ax.plot([x + 1.2, x + 12.8], [y + 1.5, y + 1.5], color=LINE, lw=0.7, zorder=8)
def bell(cx, cy, c=BLUE_D):
    t = np.linspace(-3, 3, 60)
    ax.fill_between(cx + t * 1.6, cy - 3.5, cy - 3.5 + 7 * np.exp(-t ** 2 / 1.4), color=c, alpha=.18, lw=0, zorder=7)
    ax.plot(cx + t * 1.6, cy - 3.5 + 7 * np.exp(-t ** 2 / 1.4), color=c, lw=1.0, zorder=8); ax.plot([cx - 5.2, cx + 5.2], [cy - 3.5, cy - 3.5], color=LINE, lw=.7, zorder=8)

# ---------------- panels ----------------
panel(2, 108, "#f3f8f3", "#a9c8ac", "(1) Repeated code generation")
panel(114, 72, "#fefaee", "#e2cf91", "(2) Correctness and measurement")
panel(190, 74, "#f3f6fc", "#adbfdf", "(3) Statistical analysis")

# (1)
database(16, 52); txt(16, 37, "Benchmarks", 7.8, INK, True); txt(16, 28.5, "HumanEval+ (164)\nMBPP+ (378)\nLiveCodeBench (342)", 6.2, MUTE)
arrow(23, 52, 28.5, 52)
prompt_doc(33.5, 52); txt(33.5, 64.5, "Prompt P0\n(+5 variants)", 6.2, MUTE)
arrow(38, 52, 45, 52)
llm(54, 52); txt(54, 39.5, "4 open LLMs", 7.8, INK, True)
txt(54, 28.5, "Qwen2.5-Coder-7B, Qwen3-Coder-30B,\nDeepSeek-Coder-V2-Lite, Phi-4\nT = 0.2, 1.0 (+ 0.0, 0.6, unrestricted)", 6.0, MUTE)
for yy in [68, 52, 31]:
    arrow(62.8, 52, 76.5, yy + 4.5)
for yy in [68, 52, 31]:
    code_win(78.5, yy, 13, 10.5, badge=False, tint="#f4f3f0", z=8); code_win(77, yy - 1.2, 13, 10.5, z=11)
for k in range(3):
    ax.add_patch(Circle((83.5, 46.3 - 2.6 * k), 0.75, fc="#a3a09a", ec="none", zorder=5))
brace(76.5, 92.5, 82, "20 generations\nper task")

# (2)
arrow(92, 57.5, 122, 57.5)
checklist(129, 57.5); txt(129, 45, "Functional\ncorrectness", 7.0, INK, True); txt(129, 36.5, "EvalPlus /\nLiveCodeBench runner", 6.0, MUTE)
arrow(135.5, 57.5, 143.5, 57.5)
code_win(146, 63, 11, 9, badge=False, tint="#f4f3f0", z=8); code_win(145, 62, 11, 9, z=11)
code_win(146, 50.5, 11, 9, badge=False, tint="#f4f3f0", z=8); code_win(145, 49.5, 11, 9, z=11)
ax.add_patch(Circle((150.5, 46), .7, fc="#a3a09a", ec="none", zorder=5))
brace(144.5, 156.5, 76, "valid / correct\nprograms")
arrow(157, 57.5, 164, 57.5)
barchart(172, 57.5); txt(172, 45.5, "Static metrics", 7.0, INK, True); txt(172, 37, "Radon: SLOC, CC,\nHalstead Volume, MI\n(Lizard cross-check)", 6.0, MUTE)
txt(150, 22, "fixed extraction rule, no manual repair;\ncells with at least 5 generations;\n170,960 main + 707,200 prompt-study programs", 6.1, MUTE)

# (3) RQ cards (wide) + validity strip along the bottom
arrow(179.5, 57.5, 192, 57.5)
for i, (t, d) in enumerate([("RQ1  Repeatability", "MAD, IQR, share of tasks varying,\nP(two generations differ)"),
                            ("RQ2  Temperature effect", "Wilcoxon, McNemar, BH correction,\nrank-biserial effect, bootstrap CI"),
                            ("RQ3  One generation", "deviation from the task median,\nreplication disagreement vs. k"),
                            ("Prompt study", "wording vs. sampling variance,\nconcise / maintainable intent")]):
    y = 74.5 - 16.2 * i
    card = FancyBboxPatch((194, y), 67, 14, boxstyle="round,pad=0,rounding_size=2", fc="white", ec=BLUE_D, lw=0.9, zorder=5)
    ax.add_patch(card)
    if i == 0:
        bell(201, y + 7.5)
    if i == 1:
        for j, c in enumerate([BLUE, YEL_D]):
            ax.add_patch(Rectangle((197.5 + j * 4.2, y + 3.5), 3.2, 3.5 + 5 * j, fc=c, ec=LINE, lw=.5, zorder=7))
    if i == 2:
        for j in range(3):
            ax.add_patch(Circle((198.5 + j * 2.6, y + 6.5 + (j % 2) * 2.4), 1.1, fc=[BLUE, YEL, CORAL][j], ec=LINE, lw=.5, zorder=7))
    if i == 3:
        for j, wdt in enumerate([7, 5, 6.2]):
            ax.add_patch(Rectangle((197.2, y + 3.4 + 2.6 * j), wdt, 1.5, fc=[GREEN, BLUE, YEL][j], ec=LINE, lw=.4, zorder=7))
    txt(209, y + 10.3, t, 7.2, BLUE_D, True, ha="left", within=card)
    txt(209, y + 4.7, d, 6.1, MUTE, ha="left", within=card)
ax.plot([192, 192], [32.1, 81.5], color=LINE, lw=.8, zorder=4)
for y in [81.5, 65.3, 49.1, 32.9]:
    arrow(192, y, 194, y)

# validity strip
strip = FancyBboxPatch((2, -15), 261, 12, boxstyle="round,pad=0,rounding_size=3", fc="#f7f7f5", ec="#b5b2ab", lw=0.8, ls=(0, (4, 3)), zorder=0)
ax.add_patch(strip)
txt(17, -9, "Validity checks", 8.0, INK, True)
chips = ["Cross-run reproducibility\n(same seed, fresh run)", "Output-budget sensitivity\n(Qwen3, LiveCodeBench)", "Solution-only metrics\n(test code removed)",
         "Manual audit\n(36 programs)", "Tool agreement\n(Radon vs. Lizard)", "Two populations\n(valid vs. correct)"]
cx0, cw, gap = 33, 36.5, 1.6
for k, c in enumerate(chips):
    x = cx0 + k * (cw + gap)
    chip = FancyBboxPatch((x, -13.2), cw, 8.4, boxstyle="round,pad=0,rounding_size=2", fc="white", ec="#9a9893", lw=0.7, zorder=5)
    ax.add_patch(chip)
    ax.add_patch(Circle((x + 3.2, -9), 1.3, fc=[BLUE, YEL, GREEN, CORAL, SLATE, YEL_D][k], ec=LINE, lw=.5, zorder=6))
    txt(x + 6, -9, c, 6.0, INK, ha="left", within=chip)
ax.annotate("", xy=(130, -2.8), xytext=(130, 0.8), arrowprops=dict(arrowstyle="-|>", color="#9a9893", lw=0.8, linestyle=(0, (3, 2)), mutation_scale=8))

fig.canvas.draw(); r = fig.canvas.get_renderer(); bad = 0
for t, p in FIT:
    tb, pb = t.get_window_extent(r), p.get_window_extent(r)
    if tb.x0 < pb.x0 + 2 or tb.x1 > pb.x1 - 2 or tb.y0 < pb.y0 + 1 or tb.y1 > pb.y1 - 1:
        bad += 1; print("OVERFLOW:", repr(t.get_text()[:40]))
print("fit check: %d texts checked, %d overflow" % (len(FIT), bad))
# every text must lie fully inside a panel or the validity strip (labels below panels excepted)
conts = [q.get_window_extent(r) for q in PANELS] + [strip.get_window_extent(r)]
out = 0
for t in ax.texts:
    tb = t.get_window_extent(r)
    if t.get_text().startswith("(") or not t.get_text().strip():  # panel captions below panels
        continue
    if not any(tb.x0 >= c.x0 + 3 and tb.x1 <= c.x1 - 3 and tb.y0 >= c.y0 + 2 and tb.y1 <= c.y1 - 2 for c in conts):
        out += 1; print("OUTSIDE PANEL:", repr(t.get_text()[:45]))
# no two texts may overlap
ov = 0
T = [t for t in ax.texts if t.get_text().strip()]
for i in range(len(T)):
    for j in range(i + 1, len(T)):
        if T[i].get_window_extent(r).overlaps(T[j].get_window_extent(r)):
            ov += 1; print("TEXT OVERLAP:", repr(T[i].get_text()[:25]), "<->", repr(T[j].get_text()[:25]))
print("panel check: %d outside, %d overlaps" % (out, ov))
fig.savefig("paper_outputs/figures/fig_method.pdf", bbox_inches="tight", pad_inches=0.02)
print("ok")
