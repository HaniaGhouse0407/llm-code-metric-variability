"""Motivating example (Fig. 1): two 'code cards' side by side (editor-style header, line numbers,
syntax colouring, pass badge, metric chips). Exact code from the run files; only the task docstring is elided,
long lines wrapped with a continuation arrow. Vector PDF -> paper_outputs/figures/fig_example.pdf (+ png preview)."""
import json, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle
from pygments.lexers import PythonLexer
from pygments.token import Keyword, String, Comment, Number, Name

OUT = sys.argv[1] if len(sys.argv) > 1 else "paper_outputs/figures/fig_example.pdf"
COL = {"kw": "#1d5fb4", "str": "#b5530f", "com": "#7a7873", "num": "#7a3fc0", "def": "#0f0f0f", "plain": "#262624"}
INK, MUTE, LINE, CARD, HEAD = "#1f1f1e", "#8a8984", "#d9d7d1", "#fcfcfb", "#f1f0ec"
MONO, SANS = "DejaVu Sans Mono", "DejaVu Sans"


def kind(t):
    if t in Keyword: return "kw"
    if t in String: return "str"
    if t in Comment: return "com"
    if t in Number: return "num"
    if t in Name.Function: return "def"
    return "plain"


code = {}
for l in open("pipeline/runs/qwen25-7b/humanevalplus/T0.2.jsonl"):
    r = json.loads(l)
    if r["key"] in ("HumanEval/110|0", "HumanEval/110|3"):
        c = r["code"]; i = c.index('"""'); j = c.index('"""', i + 3) + 3
        code[r["key"]] = (c[:i] + '"""...task docstring omitted..."""' + c[j:]).rstrip("\n")


def wrap(src, maxc):
    """-> list of (line_no or None, indent, text, is_comment)"""
    out, n = [], 0
    for line in src.split("\n"):
        n += 1; line = line.rstrip(); ind = len(line) - len(line.lstrip()); body = line.lstrip()
        com = body.startswith("#"); first = True
        if not body:
            out.append((n, 0, "", False)); continue
        while body:
            room = maxc - ind - (0 if first else 2)
            if len(body) <= room:
                out.append((n if first else None, ind if first else ind + 2, body, com)); break
            k = body.rfind(" ", 0, room); k = room if k <= 0 else k
            out.append((n if first else None, ind if first else ind + 2, body[:k], com)); body = body[k:].lstrip(); first = False
    return out


MAXC = 56                      # characters per code line in each card
FS = 6.6                       # code font size (pt)
CW, LH = FS * 0.602, FS * 1.45 # monospace advance width, line height (pt)
A, B = wrap(code["HumanEval/110|3"], MAXC), wrap(code["HumanEval/110|0"], MAXC)
nmax = max(len(A), len(B))
GUT = 4                        # gutter (line numbers) in characters
card_w = (GUT + MAXC + 3) * CW # pt
gap = 14
head_h, chip_h, pad = 17, 22, 7
code_h = nmax * LH + 2 * pad
card_h = head_h + code_h + chip_h
W, H = 2 * card_w + gap, card_h + 4
fig = plt.figure(figsize=(W / 72, H / 72)); ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off")
ax.set_xlim(0, W); ax.set_ylim(0, H)
FIT = []


def text(x, y, s, **kw):
    t = ax.text(x, y, s, **kw); FIT.append(t); return t


def card(x0, lines, title, metrics, highlight):
    top = H - 2
    ax.add_patch(FancyBboxPatch((x0, top - card_h), card_w, card_h, boxstyle="round,pad=0,rounding_size=6",
                                fc=CARD, ec=LINE, lw=0.9, zorder=1))
    # header bar
    ax.add_patch(FancyBboxPatch((x0, top - head_h), card_w, head_h, boxstyle="round,pad=0,rounding_size=6",
                                fc=HEAD, ec="none", zorder=2))
    ax.add_patch(plt.Rectangle((x0, top - head_h), card_w, head_h / 2, fc=HEAD, ec="none", zorder=2))
    ax.plot([x0, x0 + card_w], [top - head_h, top - head_h], color=LINE, lw=0.8, zorder=3)
    for k, c in enumerate(["#e8776b", "#e9b94f", "#71b66a"]):
        ax.add_patch(Circle((x0 + 9 + 7.5 * k, top - head_h / 2), 2.3, fc=c, ec="none", zorder=4))
    text(x0 + 33, top - head_h / 2, title, fontsize=7.4, fontweight="bold", color=INK, va="center", family=SANS, zorder=5)
    badge_w = 74
    bx = x0 + card_w - badge_w - 6
    ax.add_patch(FancyBboxPatch((bx, top - head_h / 2 - 5.2), badge_w, 10.4, boxstyle="round,pad=0,rounding_size=5",
                                fc="#e3f3e2", ec="#9fcf9b", lw=0.6, zorder=4))
    text(bx + badge_w / 2, top - head_h / 2, "✓ passes all tests", fontsize=5.8, color="#2f7a2b", ha="center", va="center",
         family=SANS, zorder=5)
    # code
    y0 = top - head_h - pad
    xg = x0 + 6; xc = x0 + 6 + GUT * CW
    ax.plot([xc - CW * 0.9, xc - CW * 0.9], [top - head_h - 2, top - head_h - code_h + 2], color="#e7e5df", lw=0.8, zorder=3)
    for li, (no, ind, body, com) in enumerate(lines):
        y = y0 - li * LH
        if no is not None:
            text(xc - CW * 1.6, y, str(no), fontsize=FS - 0.6, family=MONO, color="#b3b1aa", ha="right", va="top", zorder=5)
        col = xc + ind * CW
        if no is None:
            text(col - 2 * CW, y, "↪", fontsize=FS, family=MONO, color="#a8a59e", va="top", zorder=5)
        toks = [(Comment, body)] if com else list(PythonLexer().get_tokens(body))
        for tok, val in toks:
            val = val.replace("\n", "")
            if not val:
                continue
            k = "com" if com else kind(tok)
            if val.strip():
                text(col, y, val, fontsize=FS, family=MONO, va="top", color=COL[k], zorder=5,
                     fontstyle="italic" if k == "com" else "normal", fontweight="bold" if k == "kw" else "normal")
            col += len(val) * CW
    # metric chips
    cy = top - card_h + chip_h / 2
    ax.plot([x0, x0 + card_w], [top - card_h + chip_h, top - card_h + chip_h], color=LINE, lw=0.8, zorder=3)
    cw_chip = (card_w - 12 - 3 * 6) / 4
    for k, (name, val) in enumerate(metrics):
        x = x0 + 6 + k * (cw_chip + 6)
        strong = name in highlight
        ax.add_patch(FancyBboxPatch((x, cy - 6.5), cw_chip, 13, boxstyle="round,pad=0,rounding_size=4",
                                    fc="#e9f1fc" if strong else "white", ec="#9ec5f4" if strong else LINE, lw=0.7, zorder=4))
        text(x + cw_chip / 2, cy, f"{name}  {val}", fontsize=6.4, color="#1c4f91" if strong else INK, ha="center", va="center",
             family=SANS, fontweight="bold" if strong else "normal", zorder=5)


card(0, A, "(a) Generation 3", [("SLOC", "3"), ("CC", "4"), ("HV", "43.0"), ("MI", "47.9")], {"SLOC", "MI"})
card(card_w + gap, B, "(b) Generation 0", [("SLOC", "8"), ("CC", "6"), ("HV", "51.9"), ("MI", "75.1")], {"SLOC", "MI"})

# self-check: every text inside its card, nothing outside the figure
fig.canvas.draw(); r = fig.canvas.get_renderer(); bad = 0
for t in FIT:
    bb = t.get_window_extent(r).transformed(ax.transData.inverted())
    inside = any(bb.x0 >= x0 + 1 and bb.x1 <= x0 + card_w - 1 for x0 in (0, card_w + gap)) and bb.y0 >= 0 and bb.y1 <= H
    if not inside:
        bad += 1; print("OUTSIDE:", repr(t.get_text()[:40]))
print("texts:", len(FIT), "outside cards:", bad, "| lines a/b:", len(A), len(B))
fig.savefig(OUT, pad_inches=0.01); fig.savefig(OUT.replace(".pdf", "_preview.png"), dpi=220, pad_inches=0.01)
