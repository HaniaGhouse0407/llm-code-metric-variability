"""Share of programs with module-level code beyond imports/defs/classes/docstrings (e.g. appended asserts, prints,
example calls, __main__ blocks), and how often its presence differs between generations of the same task."""
import ast, json, glob, collections
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]; rows = []
SAFE = (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
for f in sorted(glob.glob(str(ROOT / "pipeline/runs/*/*/*.jsonl"))):
    for l in open(f):
        r = json.loads(l)
        if r["kind"] == "stdin":
            continue  # stdin scripts are module-level by design
        try:
            t = ast.parse(r["code"])
        except Exception:
            continue
        extra = [n for n in t.body if not isinstance(n, SAFE) and not (isinstance(n, ast.Expr) and isinstance(getattr(n, "value", None), ast.Constant))]
        rows.append(dict(model=r["model"], benchmark=r["benchmark"], config=r["config"], task_id=r["task_id"],
                         has_extra=bool(extra), has_assert=any(isinstance(n, ast.Assert) for n in extra),
                         has_main=any(isinstance(n, ast.If) and "__main__" in ast.unparse(n.test) for n in extra)))
d = pd.DataFrame(rows)
s = d.groupby(["benchmark", "model", "config"]).agg(programs=("has_extra", "size"), share_extra=("has_extra", "mean"),
      share_assert=("has_assert", "mean"), share_main=("has_main", "mean")).reset_index()
mixed = d.groupby(["benchmark", "model", "config", "task_id"]).has_extra.agg(lambda x: 0 < x.mean() < 1).groupby(["benchmark", "model", "config"]).mean().rename("share_tasks_mixed")
s = s.merge(mixed.reset_index(), on=["benchmark", "model", "config"])
s.to_csv(ROOT / "pipeline/results/main/extra_module_level_code.csv", index=False)
print(s[s.config.isin(["T0.2", "T1.0"])].round(3).to_string(index=False))
