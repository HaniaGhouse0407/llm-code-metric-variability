"""Sensitivity: metrics on SOLUTION-ONLY code (module-level statements other than imports, defs, classes and
docstrings removed: appended asserts, example calls, __main__ blocks). stdin scripts are excluded (module-level by
design). Re-runs the core RQ1/RQ2/RQ3 summaries and compares with the as-generated (primary) results."""
import ast, json, glob, sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent)); import repeat_lib as L
ROOT = Path(__file__).resolve().parents[2]; RES = ROOT / "pipeline/results"; OUT = RES / "main"
SAFE = (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
rows = []
for f in sorted(glob.glob(str(ROOT / "pipeline/runs/*/*/*.jsonl"))):
    if not any(f"/{c}.jsonl" in f for c in ("T0.2", "T1.0")):
        continue
    for l in open(f):
        r = json.loads(l)
        if r["kind"] == "stdin" or not r["code"].strip():
            continue
        try:
            t = ast.parse(r["code"])
        except Exception:
            continue
        t.body = [n for n in t.body if isinstance(n, SAFE) or (isinstance(n, ast.Expr) and isinstance(getattr(n, "value", None), ast.Constant))]
        sol = ast.unparse(t) if t.body else ""
        rows.append(dict(key=r["key"], model=r["model"], benchmark=r["benchmark"], config=r["config"], **{f"so_{k}": v for k, v in L.radon_metrics(sol).items() if k != "metric_error"}))
so = pd.DataFrame(rows)
base = pd.concat([pd.read_csv(RES / f"artifacts_{m}.csv", low_memory=False) for m in ["qwen25-7b", "qwen3-30b", "deepseek-v2-lite", "phi4"]], ignore_index=True)
base = base[base.config.isin(["T0.2", "T1.0"]) & (base.kind != "stdin")]
base["valid"] = base.valid.astype(bool); base["correct"] = base.correct.astype(bool)
m = base.merge(so, on=["key", "model", "benchmark", "config"], how="inner")
alt = m.copy()
for c in ["sloc", "cc", "hv", "mi"]:
    alt[c] = alt[f"so_{c}"]
alt["valid"] = alt.valid & alt.so_sloc.notna()
res = {}
for label, d in [("as_generated", m), ("solution_only", alt)]:
    cells = L.cell_table(d, "valid")
    r1 = L.two_part_summary(cells).assign(version=label)
    r2 = L.compare_configs(cells, "T0.2", "T1.0").assign(version=label)
    fl = []
    for (mm, b), _ in d.groupby(["model", "benchmark"]):
        fl.append(L.flip_rates_boot(d, "config", "T0.2", "T1.0", ks=(1, 5, 10), population="valid", B=1000, fixed={"model": mm, "benchmark": b}).assign(version=label))
    res.setdefault("rq1", []).append(r1); res.setdefault("rq2", []).append(r2); res.setdefault("rq3", []).append(pd.concat(fl))
out = {}
r1 = pd.concat(res["rq1"]); out["extra_solution_only_rq1"] = r1.pivot_table(index=["benchmark", "model", "config", "metric"], columns="version", values="p_varying").reset_index()
r2 = pd.concat(res["rq2"]); out["extra_solution_only_rq2"] = r2.pivot_table(index=["benchmark", "model", "metric"], columns="version", values=["rank_biserial", "wilcoxon_p_bh"]).reset_index()
r3 = pd.concat(res["rq3"]); out["extra_solution_only_rq3"] = r3.pivot_table(index=["benchmark", "model", "metric", "k"], columns="version", values="task_disagree").reset_index()
out["extra_solution_only_changed"] = (m.assign(changed=(m.sloc != m.so_sloc)).groupby(["benchmark", "model", "config"]).changed.mean().reset_index())
for k, v in out.items():
    v.to_csv(OUT / f"{k}.csv", index=False)
with open(OUT / "SOLUTION_ONLY_SUMMARY.txt", "w") as fh:
    for k, v in out.items():
        fh.write(f"\n===== {k} =====\n{v.round(3).to_string()}\n")
print("[SOLUTION-ONLY DONE]")
