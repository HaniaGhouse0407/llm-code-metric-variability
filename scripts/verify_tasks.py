"""Builds the LiveCodeBench task snapshot (if missing) from the pinned dataset files and checks that all three frozen
task snapshots are identical to the ones used in the study (SHA-256 of the canonical JSON)."""
import hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; P = ROOT / "pipeline"
sys.path.insert(0, str(P))
src = (P / "gen.py").read_text()
g = {"__file__": str(P / "gen.py"), "__name__": "gen_tasks"}
exec(compile(src.split("def main():")[0], "gen.py", "exec"), g)   # task loading only; no GPU libraries imported
EXPECTED = {"humanevalplus": "37355542407499eb556f4844fde3317252bf67c7c9ead1f57d25dd0e6f9f73e5",
            "mbppplus": "7fc1cc434da14bf7fff873e47c5b3b98de217abb062adbe4732a1baa2dfb04e6",
            "lcb": "1106ecf1ca61bdbc93974507c95d1d06f50e194c80b8e267f5d6b2389e0b4441"}
ok = True
for b, exp in EXPECTED.items():
    snap = P / f"data/tasks_{b}.json"
    tasks = g["load_tasks"](b)                     # uses the snapshot if present, otherwise rebuilds it
    if not snap.exists():
        snap.write_text(json.dumps(tasks))
    got = hashlib.sha256(json.dumps(json.loads(snap.read_text()), sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    print(f"{b:14s} {len(tasks):4d} tasks  {'OK' if got == exp else 'MISMATCH'}")
    ok &= got == exp
sys.exit(0 if ok else 1)
