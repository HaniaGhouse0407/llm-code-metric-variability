"""Counts the generated programs in pipeline/runs*/ (one JSON line per generation), checks that every request key is
unique, and lists the GPU type / tensor-parallel setting recorded in each run. Run after get_data.sh or 02_generate.sh."""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path

P = Path(__file__).resolve().parents[1] / "pipeline"
n, hw, dup = Counter(), defaultdict(Counter), 0
for f in sorted(P.glob("runs*/*/*/*.jsonl")):
    keys = set()
    for line in open(f):
        r = json.loads(line); keys.add(r["key"])
        group = f.parts[-4] + ("/P0" if f.stem.startswith("P0__") else "/P1-P3,I1,I2" if f.parts[-4] == "runs_prompt" else "")
        n[group] += 1; hw[(group, f.parts[-3])][(r.get("gpu"), r.get("tp"))] += 1
    dup += sum(1 for _ in open(f)) - len(keys)
for g in sorted(n):
    print(f"{g:28s} {n[g]:>9,}")
main, prompt, p0 = n["runs"], n["runs_prompt/P1-P3,I1,I2"], n["runs_prompt/P0"]
print(f"\nmain {main:,} | prompt {prompt:,} | P0 re-generation {p0:,} | total {main + prompt + p0:,} | duplicate keys {dup}")
print("\nGPU (tensor-parallel size) recorded per run folder and model:")
for (g, m), c in sorted(hw.items()):
    print(f"  {g:28s} {m:18s} " + "; ".join(f"{gpu} (tp={tp}): {k:,}" for (gpu, tp), k in c.items()))
ok = (main, prompt, p0, dup) == (170_960, 707_200, 70_720, 0)
print("\nCOUNTS", "OK" if ok else "MISMATCH")
sys.exit(0 if ok else 1)
