"""How often does Radon's total_complexity omit nested (closure) functions, and by how much?"""
import json, glob, warnings
from pathlib import Path
import pandas as pd
from radon.visitors import ComplexityVisitor
warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[2]; rows = []
def full(blocks):  # complexity of functions/classes including all nested closures and methods
    s = 0
    for b in blocks:
        s += b.complexity + full(getattr(b, "closures", []) or []) + full(getattr(b, "methods", []) or [])
    return s
for f in sorted(glob.glob(str(ROOT / "pipeline/runs/*/*/T[01].[02].jsonl"))):
    for l in open(f):
        r = json.loads(l)
        try:
            v = ComplexityVisitor.from_code(r["code"])
        except Exception:
            continue
        tot = v.total_complexity; nested = full(v.functions + v.classes) - sum(b.complexity for b in v.functions + v.classes)
        rows.append(dict(model=r["model"], benchmark=r["benchmark"], config=r["config"], task_id=r["task_id"], cc=tot, cc_with_nested=tot + nested, has_nested=nested > 0))
d = pd.DataFrame(rows)
s = d.groupby(["benchmark", "model", "config"]).agg(programs=("cc", "size"), share_nested=("has_nested", "mean"),
      mean_added_cc=("cc_with_nested", lambda x: 0)).reset_index()
s["mean_added_cc_when_nested"] = d[d.has_nested].assign(add=lambda x: x.cc_with_nested - x.cc).groupby(["benchmark", "model", "config"])["add"].mean().reindex(pd.MultiIndex.from_frame(s[["benchmark", "model", "config"]])).values
mixed = d.groupby(["benchmark", "model", "config", "task_id"]).has_nested.agg(lambda x: 0 < x.mean() < 1).groupby(["benchmark", "model", "config"]).mean()
s["share_tasks_mixed_nested"] = mixed.reindex(pd.MultiIndex.from_frame(s[["benchmark", "model", "config"]])).values
s = s.drop(columns="mean_added_cc"); s.to_csv(ROOT / "pipeline/results/main/extra_nested_cc.csv", index=False)
print(s.round(3).to_string(index=False))
