"""Cross-run reproducibility: re-generate the same requests (same model, seed, config, prompt, GPU type)
in a fresh job and compare with the original run: identical raw text / extracted code / metric values."""
import json, sys, os, glob
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).parent)); import repeat_lib as L
ROOT = Path(__file__).resolve().parents[2]; rows = []
for f in sorted(glob.glob(str(ROOT / "pipeline/runs_repro/*/*/*.jsonl"))):
    m, b, c = f.split("/")[-3], f.split("/")[-2], Path(f).stem
    orig = {json.loads(l)["key"]: json.loads(l) for l in open(ROOT / f"pipeline/runs/{m}/{b}/{c}.jsonl")}
    for l in open(f):
        r = json.loads(l); o = orig[r["key"]]
        mr, mo = L.radon_metrics(r["code"]), L.radon_metrics(o["code"])
        same_m = all((mr[k] == mo[k]) or (pd.isna(mr[k]) and pd.isna(mo[k])) for k in ("sloc", "cc", "hv", "mi"))
        rows.append(dict(model=m, benchmark=b, config=c, key=r["key"], same_gpu=r["gpu"] == o["gpu"],
                         identical_text=r["raw_text"] == o["raw_text"], identical_code=r["code_sha256"] == o["code_sha256"],
                         identical_metrics=same_m, shared_prefix=len(os.path.commonprefix([r["raw_text"], o["raw_text"]])) / max(1, len(o["raw_text"])),
                         **{f"d_{k}": (mr[k] - mo[k]) if not (pd.isna(mr[k]) or pd.isna(mo[k])) else None for k in ("sloc", "cc", "hv", "mi")}))
d = pd.DataFrame(rows); out = ROOT / "pipeline/results/main"; out.mkdir(parents=True, exist_ok=True)
d.to_csv(out / "repro_pairs.csv", index=False)
s = d.groupby(["model", "config"]).agg(pairs=("key", "size"), same_gpu=("same_gpu", "mean"), identical_text=("identical_text", "mean"),
                                       identical_code=("identical_code", "mean"), identical_metrics=("identical_metrics", "mean"),
                                       median_shared_prefix=("shared_prefix", "median")).reset_index()
s.to_csv(out / "repro_summary.csv", index=False); print(s.round(3).to_string(index=False))
