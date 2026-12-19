"""Draw a fixed audit sample (seed 539) of extracted programs with their raw output and metrics for manual checking."""
import json
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[2]; out = []
rng = 539
for m in ["qwen25-7b", "qwen3-30b", "deepseek-v2-lite", "phi4"]:
    met = pd.read_csv(ROOT / f"pipeline/results/metrics_{m}.csv").dropna(subset=["cc", "lz_ccn"])
    picks = [("MBPP+ Radon CC != Lizard CCN", met[(met.benchmark == "mbppplus") & (met.cc != met.lz_ccn)]),
             ("LCB Lizard CCN == 0", met[(met.benchmark == "lcb") & (met.lz_ccn == 0)]),
             ("HE+ random", met[met.benchmark == "humanevalplus"])]
    for why, pool in picks:
        for _, r in pool.sample(min(3, len(pool)), random_state=rng).iterrows():
            out.append(dict(model=m, why=why, key=r.key, benchmark=r.benchmark, config=r.config,
                            radon=dict(sloc=r.sloc, cc=r.cc, hv=round(r.hv, 1), mi=round(r.mi, 1)), lizard=dict(nloc=r.lz_nloc, ccn=r.lz_ccn)))
idx = {(o["model"], o["benchmark"], o["config"], o["key"]) for o in out}; code = {}
for (m, b, c, k) in idx:
    for l in open(ROOT / f"pipeline/runs/{m}/{b}/{c}.jsonl"):
        r = json.loads(l)
        if r["key"] == k:
            code[(m, b, c, k)] = (r["raw_text"], r["code"], r["extraction"]); break
with open(ROOT / "pipeline/results/main/AUDIT_SAMPLE.md", "w") as fh:
    for i, o in enumerate(out, 1):
        raw, cd, how = code[(o["model"], o["benchmark"], o["config"], o["key"])]
        fh.write(f"\n## A{i:02d} {o['model']} | {o['benchmark']} {o['config']} | {o['key']} | {o['why']}\nextraction={how} radon={o['radon']} lizard={o['lizard']}\n\n```python\n{cd}\n```\n")
print("audit items:", len(out))
