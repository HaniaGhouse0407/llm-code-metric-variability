"""Greedy-comparable dose-response (Fig. 6b): share of HumanEval+ tasks whose metric varies, using only the first five
generations (rep 0-4) of every decoding setting, valid programs, mean over the four metrics.
Writes pipeline/results/main/rq2_dose_first5_valid.csv."""
import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import repeat_lib as L

ROOT = Path(__file__).resolve().parents[2]; RES = ROOT / "pipeline/results"
MODELS = ["qwen25-7b", "qwen3-30b", "deepseek-v2-lite", "phi4"]
cols = ["model", "benchmark", "config", "task_id", "rep", "sloc", "cc", "hv", "mi", "valid", "correct"]
art = pd.concat([pd.read_csv(RES / f"artifacts_{m}.csv", usecols=cols, low_memory=False) for m in MODELS])
art = art[(art.benchmark == "humanevalplus") & (art.rep < 5)].copy()
art["valid"] = art.valid.astype(bool); art["correct"] = art.correct.astype(bool)
five = L.cell_table(art, "valid").groupby(["model", "config"]).nonzero.mean()
five.rename("p_varying_first5").reset_index().to_csv(RES / "main/rq2_dose_first5_valid.csv", index=False)
print("[DOSE FIRST5 DONE]")
