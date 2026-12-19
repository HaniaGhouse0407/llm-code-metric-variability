#!/usr/bin/env bash
# Generates every program of the study (resumable: re-running skips requests that already exist).
# Needs one GPU with >= 24 GB (Qwen2.5-Coder-7B), >= 48 GB (DeepSeek-Coder-V2-Lite, Phi-4) and 80 GB or 2 x 48 GB
# (Qwen3-Coder-30B-A3B, use TP=2 on two GPUs).
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv-gen/bin/python
export VLLM_NO_USAGE_STATS=1
for M in qwen25-7b qwen3-30b deepseek-v2-lite phi4; do
  TP=1; [ "$M" = qwen3-30b ] && TP=${QWEN3_TP:-1}
  $PY pipeline/gen.py --model $M --plan smoke   --tp $TP   # 3 tasks per benchmark + within-run determinism check
  $PY pipeline/gen.py --model $M --plan core    --tp $TP   # 884 tasks x {T0.2, T1.0} x 20       -> pipeline/runs/
  $PY pipeline/gen.py --model $M --plan ext     --tp $TP   # HumanEval+: greedy x5, T0.6 x20, unrestricted x20
  $PY pipeline/gen.py --model $M --plan repro   --tp $TP   # cross-run reproducibility re-run      -> pipeline/runs_repro/
  $PY pipeline/gen.py --model $M --plan retrunc --tp $TP   # truncated outputs with a larger budget -> pipeline/runs_budget_ext/
  $PY pipeline/gen.py --model $M --plan prompt_smoke --tp $TP --variants P1,P2,P3,I1,I2   # 3 tasks, prompt-variant check
  $PY pipeline/gen.py --model $M --plan prompt  --tp $TP --variants P1,P2,P3,I1,I2   # prompt study -> pipeline/runs_prompt/
done
# Hardware-matched re-generation of the original prompt P0 for the prompt study (Qwen3: two GPUs, tensor parallel)
$PY pipeline/gen.py --model qwen25-7b --plan prompt --variants P0
$PY pipeline/gen.py --model qwen3-30b --plan prompt --variants P0 --tp 2
echo "[generation done]"
