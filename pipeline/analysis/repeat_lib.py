"""Shared analysis library for the metric-repeatability study .

Input: one row per generated artifact with columns
  model, benchmark, config, task_id, rep, valid (bool), correct (bool), code (str),
  sloc, cc, hv, mi            (Radon 6.0.1; primary)
  lz_nloc, lz_ccn             (Lizard; triangulation)

Terminology (VIM): a *condition* = model x benchmark x config. Under repeatability conditions
(same model, prompt, decoding config) each artifact is one draw of the metric's distribution
for a task. We study how well one draw represents that distribution.
"""
from __future__ import annotations

import ast
import math
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

METRICS = {  # name -> (column, scale type)
    "SLOC": ("sloc", "ratio"),
    "CC": ("cc", "absolute"),       # count of decision paths; ratio-like, true zero
    "HalsteadVolume": ("hv", "ratio"),
    "MI": ("mi", "interval"),       # composite, no true zero -> no ratio statistics
}
RATIO_OK = {"ratio", "absolute"}
# Candidate practical-equivalence margins (fixed before analysis; descriptive, see the paper).
MARGINS = {"SLOC": ("abs", 1.0), "CC": ("abs", 1.0), "HalsteadVolume": ("rel", 0.10), "MI": ("abs", 5.0)}


# ----------------------------------------------------------------------------- metrics
def radon_metrics(code: str) -> dict:
    from radon.raw import analyze
    from radon.visitors import ComplexityVisitor
    from radon.metrics import h_visit, mi_visit
    try:
        ast.parse(code)
        return dict(sloc=analyze(code).sloc, cc=float(ComplexityVisitor.from_code(code).total_complexity),
                    hv=float(h_visit(code).total.volume), mi=float(mi_visit(code, multi=True)), metric_error=None)
    except Exception as e:  # noqa: BLE001
        return dict(sloc=np.nan, cc=np.nan, hv=np.nan, mi=np.nan, metric_error=f"{type(e).__name__}: {e}")


def lizard_metrics(code: str) -> dict:
    import lizard
    try:
        fi = lizard.analyze_file.analyze_source_code("artifact.py", code)
        return dict(lz_nloc=float(fi.nloc), lz_ccn=float(sum(f.cyclomatic_complexity for f in fi.function_list)))
    except Exception:  # noqa: BLE001
        return dict(lz_nloc=np.nan, lz_ccn=np.nan)


def has_docstring(code: str) -> bool:
    try:
        t = ast.parse(code)
    except Exception:  # noqa: BLE001
        return False
    return any(ast.get_docstring(n) for n in ast.walk(t)
               if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)))


def structural_key(code: str) -> str:
    """AST dump without docstrings/comments/formatting: identical keys = cosmetically different code only."""
    try:
        t = ast.parse(code)
    except Exception:  # noqa: BLE001
        return "UNPARSABLE:" + code
    for n in ast.walk(t):
        body = getattr(n, "body", None)
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)) and body \
                and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
                and isinstance(body[0].value.value, str):
            n.body = body[1:] or [ast.Pass()]
    return ast.dump(t, annotate_fields=False)


# ----------------------------------------------------------------------------- helpers
def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (math.nan, math.nan)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def boot_ci(x, fn=np.mean, B=10000, seed=5392026):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if x.size == 0:
        return (math.nan, math.nan)
    rng = np.random.default_rng(seed)
    b = fn(x[rng.integers(0, x.size, (B, x.size))], axis=1)
    return tuple(np.quantile(b, [0.025, 0.975]))


def bh(p):
    p = np.asarray(p, float); n = np.sum(np.isfinite(p)); out = np.full_like(p, np.nan)
    idx = np.where(np.isfinite(p))[0]; order = idx[np.argsort(p[idx])]
    q = p[order] * n / np.arange(1, n + 1); q = np.minimum.accumulate(q[::-1])[::-1]
    out[order] = np.minimum(q, 1); return out


# ----------------------------------------------------------------------------- cell level
def subset(df: pd.DataFrame, population: str) -> pd.DataFrame:
    return df[df.correct] if population == "correct" else df[df.valid]


def cell_table(df: pd.DataFrame, population="correct", min_n=5) -> pd.DataFrame:
    """One row per (model, benchmark, config, task, metric): dispersion statistics."""
    d = subset(df, population); rows = []
    for key, g in d.groupby(["model", "benchmark", "config", "task_id"], sort=True):
        if len(g) < min_n:
            continue
        for m, (col, scale) in METRICS.items():
            x = g[col].dropna().to_numpy(float)
            if len(x) < min_n:
                continue
            med = float(np.median(x)); mad = float(np.median(np.abs(x - med)))
            q1, q3 = np.quantile(x, [.25, .75])
            rows.append(dict(zip(["model", "benchmark", "config", "task_id"], key), metric=m, n=len(x),
                             median=med, mean=float(x.mean()), sd=float(x.std(ddof=1)), mad=mad, iqr=float(q3 - q1),
                             range=float(x.max() - x.min()),
                             nmad=(mad / med if (scale in RATIO_OK and med > 0) else math.nan),
                             nonzero=bool(x.max() > x.min())))
    return pd.DataFrame(rows)


def two_part_summary(cells: pd.DataFrame) -> pd.DataFrame:
    """Part 1: share of cells whose metric varies at all (Wilson CI).
    Part 2: magnitude among varying cells (median MAD/IQR/range, bootstrap CI of median IQR)."""
    out = []
    for key, g in cells.groupby(["model", "benchmark", "config", "metric"], sort=True):
        k, n = int(g.nonzero.sum()), len(g); lo, hi = wilson(k, n); nz = g[g.nonzero]
        ci = boot_ci(nz.iqr, np.median) if len(nz) else (math.nan, math.nan)
        out.append(dict(zip(["model", "benchmark", "config", "metric"], key), cells=n, varying=k,
                        p_varying=k / n if n else math.nan, p_varying_lo=lo, p_varying_hi=hi,
                        median_mad_all=float(g.mad.median()), mean_iqr_all=float(g.iqr.mean()),
                        median_iqr_varying=float(nz.iqr.median()) if len(nz) else math.nan,
                        median_iqr_varying_lo=ci[0], median_iqr_varying_hi=ci[1],
                        median_range_varying=float(nz.range.median()) if len(nz) else math.nan,
                        median_nmad_varying=float(nz.nmad.median()) if len(nz) else math.nan))
    return pd.DataFrame(out)


def compare_configs(cells: pd.DataFrame, a: str, b: str, by=("model", "benchmark")) -> pd.DataFrame:
    """Paired comparison of config b vs a on the COMMON task set (tasks eligible under both).
    McNemar (exact) on 'varies at all'; Wilcoxon (Pratt zero handling) on IQR difference;
    rank-biserial effect size; bootstrap CI of mean IQR difference. BH within the returned table."""
    out = []
    for key, g in cells.groupby(list(by) + ["metric"], sort=True):
        pa = g[g.config == a].set_index("task_id"); pb = g[g.config == b].set_index("task_id")
        common = pa.index.intersection(pb.index)
        if len(common) < 5:
            continue
        A, Bc = pa.loc[common], pb.loc[common]
        n01 = int(((~A.nonzero) & Bc.nonzero).sum()); n10 = int((A.nonzero & ~Bc.nonzero).sum())
        p_mc = stats.binomtest(n01, n01 + n10, 0.5).pvalue if n01 + n10 else 1.0
        diff = (Bc.iqr - A.iqr).to_numpy(float)
        if np.any(diff != 0):
            w = stats.wilcoxon(diff, zero_method="pratt"); p_w = float(w.pvalue)
            nz = diff[diff != 0]; r = stats.rankdata(np.abs(nz))
            rb = (r[nz > 0].sum() - r[nz < 0].sum()) / r.sum()
        else:
            p_w, rb = 1.0, 0.0
        lo, hi = boot_ci(diff)
        out.append(dict(zip(list(by) + ["metric"], key), config_a=a, config_b=b, common_tasks=len(common),
                        p_varying_a=float(A.nonzero.mean()), p_varying_b=float(Bc.nonzero.mean()),
                        only_b_varies=n01, only_a_varies=n10, mcnemar_p=p_mc,
                        mean_iqr_a=float(A.iqr.mean()), mean_iqr_b=float(Bc.iqr.mean()),
                        mean_iqr_diff=float(diff.mean()), mean_iqr_diff_lo=lo, mean_iqr_diff_hi=hi,
                        wilcoxon_pratt_p=p_w, rank_biserial=rb))
    t = pd.DataFrame(out)
    if len(t):
        t["mcnemar_p_bh"] = bh(t.mcnemar_p); t["wilcoxon_p_bh"] = bh(t.wilcoxon_pratt_p)
    return t


# ----------------------------------------------------------------------------- RQ3
def single_draw_deviation(df: pd.DataFrame, population="correct", min_n=5) -> pd.DataFrame:
    """For every artifact: deviation of its metric from its cell median, and whether it lies inside
    the practical-equivalence margin. Summarised per condition x metric."""
    d = subset(df, population); rows = []
    for key, g in d.groupby(["model", "benchmark", "config", "task_id"], sort=True):
        if len(g) < min_n:
            continue
        for m, (col, _) in METRICS.items():
            x = g[col].dropna().to_numpy(float); med = np.median(x); dev = np.abs(x - med)
            kind, mval = MARGINS[m]; tol = mval if kind == "abs" else mval * abs(med)
            for v in dev:
                rows.append(dict(zip(["model", "benchmark", "config", "task_id"], key), metric=m, absdev=v,
                                 reldev=(v / med if med > 0 and METRICS[m][1] in RATIO_OK else math.nan),
                                 within_margin=bool(v <= tol)))
    r = pd.DataFrame(rows); out = []
    for key, g in r.groupby(["model", "benchmark", "config", "metric"], sort=True):
        k, n = int(g.within_margin.sum()), len(g); lo, hi = wilson(k, n)
        out.append(dict(zip(["model", "benchmark", "config", "metric"], key), draws=n,
                        p_within_margin=k / n, p_within_lo=lo, p_within_hi=hi,
                        p95_absdev=float(np.quantile(g.absdev, .95)), max_absdev=float(g.absdev.max()),
                        p95_reldev=float(np.nanquantile(g.reldev, .95)) if g.reldev.notna().any() else math.nan))
    return pd.DataFrame(out)


def variance_components(df: pd.DataFrame, population="correct", min_n=5) -> pd.DataFrame:
    """One-way random-effects decomposition per condition x metric (method of moments, unbalanced):
    sigma2_task (between tasks) vs sigma2_gen (between generations of the same task).
    ICC(1) is reported only as a descriptor: because tasks differ greatly in size it is near 1 and is
    NOT evidence that single draws are adequate for comparing conditions (see flip analysis)."""
    d = subset(df, population); out = []
    for key, g in d.groupby(["model", "benchmark", "config"], sort=True):
        g = g.groupby("task_id").filter(lambda x: len(x) >= min_n)
        for m, (col, _) in METRICS.items():
            gg = g[["task_id", col]].dropna(); groups = [x[col].to_numpy(float) for _, x in gg.groupby("task_id")]
            a = len(groups); N = sum(len(x) for x in groups)
            if a < 3:
                continue
            grand = np.concatenate(groups).mean()
            ssb = sum(len(x) * (x.mean() - grand) ** 2 for x in groups); ssw = sum(((x - x.mean()) ** 2).sum() for x in groups)
            msb, msw = ssb / (a - 1), ssw / (N - a); n0 = (N - sum(len(x) ** 2 for x in groups) / N) / (a - 1)
            s2t = max((msb - msw) / n0, 0.0)
            out.append(dict(zip(["model", "benchmark", "config"], key), metric=m, tasks=a, draws=N,
                            sigma2_task=s2t, sigma2_gen=msw, sd_gen=math.sqrt(msw),
                            icc1=s2t / (s2t + msw) if s2t + msw > 0 else math.nan))
    return pd.DataFrame(out)


def flip_rates(df: pd.DataFrame, cond_col: str, a, b, ks=(1, 2, 3, 5), population="correct",
               B=2000, seed=5392026, fixed=None) -> pd.DataFrame:
    """Probability that a k-draw conclusion about 'metric(b) vs metric(a)' disagrees in sign with an
    INDEPENDENT reference built from the remaining (held-out) draws of the same tasks, at two levels:
      task level      - per task, sign of mean_k(b) - mean_k(a) vs sign of held-out difference
                        (only resamples where the held-out difference is non-zero count);
      aggregate level - sign of the benchmark mean over common tasks vs held-out benchmark mean.
    Requires k <= n/2 so the reference has at least as many draws as the sample."""
    d = subset(df, population)
    if fixed:
        for c, v in fixed.items():
            d = d[d[c] == v]
    rng = np.random.default_rng(seed); out = []
    for m, (col, _) in METRICS.items():
        pools = {}
        for t, g in d.groupby("task_id"):
            xa = g[g[cond_col] == a][col].dropna().to_numpy(float); xb = g[g[cond_col] == b][col].dropna().to_numpy(float)
            if min(len(xa), len(xb)) >= 2 * max(ks):
                pools[t] = (xa, xb)
        if len(pools) < 5:
            continue
        tasks = list(pools)

        def split(x, k):  # B random splits: mean of k sampled draws, mean of held-out rest
            perm = np.argsort(rng.random((B, len(x))), axis=1); xs = x[perm]
            return xs[:, :k].mean(1), xs[:, k:].mean(1)
        for k in ks:
            SA, RA, SB, RB = [], [], [], []
            for t in tasks:
                sa, ra = split(pools[t][0], k); sb, rb = split(pools[t][1], k)
                SA.append(sa); RA.append(ra); SB.append(sb); RB.append(rb)
            SA, RA, SB, RB = (np.stack(v, 1) for v in (SA, RA, SB, RB))  # B x tasks
            ref = np.sign(RB - RA); smp = np.sign(SB - SA); inf = ref != 0
            task_flip = np.where(inf, smp != ref, np.nan); task_rate = np.nanmean(task_flip)
            agg_ref = np.sign(RB.mean(1) - RA.mean(1)); agg_smp = np.sign(SB.mean(1) - SA.mean(1)); ok = agg_ref != 0
            out.append(dict(metric=m, compare=f"{b} vs {a}", k=k, tasks=len(tasks),
                            informative_share=float(inf.mean()), task_flip_rate=float(task_rate),
                            aggregate_flip_rate=float((agg_smp[ok] != agg_ref[ok]).mean()) if ok.any() else np.nan,
                            aggregate_ref_sign_majority=int(np.sign(np.sum(agg_ref))), **(fixed or {})))
    return pd.DataFrame(out)


def tool_agreement(df: pd.DataFrame, population="valid") -> pd.DataFrame:
    d = subset(df, population); rows = []
    for (rad, lz, name) in [("cc", "lz_ccn", "CC: Radon vs Lizard"), ("sloc", "lz_nloc", "Size: Radon SLOC vs Lizard NLOC")]:
        x = d[[rad, lz]].dropna()
        rho = stats.spearmanr(x[rad], x[lz]).statistic
        rows.append(dict(pair=name, artifacts=len(x), spearman_rho=float(rho), exact_equal=float((x[rad] == x[lz]).mean())))
    return pd.DataFrame(rows)


def flip_rates_boot(df: pd.DataFrame, cond_col: str, a, b, ks=(1, 2, 3, 5, 10), population="valid",
                    B=2000, seed=5392026, fixed=None) -> pd.DataFrame:
    """Replication disagreement between TWO INDEPENDENT simulated studies, each drawing k generations per task
    WITH REPLACEMENT from the observed generations (bootstrap; the empirical distribution of the 20 generations
    stands in for the model's output distribution). Replaces the held-out split, whose two halves are negatively
    dependent (they share a fixed pool) and inflate disagreement when the true difference is near zero.
      decisive_share    - share of (study, task) conclusions that are directional (difference != 0)
      task_disagree     - P(two studies reach opposite directions | both directional), per task
      task_any_disagree - P(the two studies' sign conclusions differ, counting 'no difference' as a conclusion)
      agg_disagree      - same for the benchmark mean over common tasks
    Under a true null, P(opposite | both directional) is about 0.5; it cannot be pushed above 0.5 by design."""
    d = subset(df, population)
    if fixed:
        for c, v in fixed.items():
            d = d[d[c] == v]
    rng = np.random.default_rng(seed); out = []
    for m, (col, _) in METRICS.items():
        pools = {}
        for t, g in d.groupby("task_id"):
            xa = g[g[cond_col] == a][col].dropna().to_numpy(float); xb = g[g[cond_col] == b][col].dropna().to_numpy(float)
            if min(len(xa), len(xb)) >= 5:
                pools[t] = (xa, xb)
        if len(pools) < 5:
            continue
        tasks = list(pools)

        def study(k):  # one simulated study: per-task mean difference (B x tasks)
            cols = []
            for t in tasks:
                xa, xb = pools[t]
                ma = xa[rng.integers(0, len(xa), (B, k))].mean(1); mb = xb[rng.integers(0, len(xb), (B, k))].mean(1)
                cols.append(mb - ma)
            return np.stack(cols, 1)
        for k in ks:
            d1, d2 = study(k), study(k)                      # two independent studies
            s1, s2 = np.sign(d1), np.sign(d2)
            both = (s1 != 0) & (s2 != 0)
            task_dis = float(((s1 != s2) & both).sum() / both.sum()) if both.any() else np.nan
            out_any = float((s1 != s2).mean())
            # benchmark-level conclusion of each study: sign of the mean per-task difference
            g1, g2 = np.sign(d1.mean(1)), np.sign(d2.mean(1)); okb = (g1 != 0) & (g2 != 0)
            out.append(dict(metric=m, compare=f"{b} vs {a}", k=k, tasks=len(tasks), decisive_share=float(((s1 != 0).mean() + (s2 != 0).mean()) / 2),
                            task_disagree=task_dis, task_any_disagree=out_any,
                            agg_disagree=float((g1[okb] != g2[okb]).mean()) if okb.any() else np.nan, **(fixed or {})))
    return pd.DataFrame(out)
