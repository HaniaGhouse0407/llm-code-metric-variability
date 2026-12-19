"""Prompt length in tokens (Qwen2.5-Coder tokenizer, full chat prompt with system message), run with the generation environment."""
import json, sys
from pathlib import Path
import pandas as pd
from transformers import AutoTokenizer
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
from gen import MODELS, SYSTEM
tok = AutoTokenizer.from_pretrained(str(ROOT / MODELS["qwen25-7b"][0]))
rows = []
for b in ["humanevalplus", "mbppplus", "lcb"]:
    for t in json.load(open(ROOT / f"pipeline/data/tasks_{b}.json")):
        p = tok.apply_chat_template([{"role": "system", "content": SYSTEM}, {"role": "user", "content": t["prompt"]}],
                                    tokenize=False, add_generation_prompt=True)
        rows.append(dict(benchmark=b, task_id=t["task_id"], prompt_tokens=len(tok(p, add_special_tokens=False)["input_ids"])))
out = ROOT / "pipeline/results/descriptives"; out.mkdir(exist_ok=True)
pd.DataFrame(rows).to_csv(out / "prompt_tokens.csv", index=False); print("tokens", len(rows))
