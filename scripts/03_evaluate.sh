#!/usr/bin/env bash
# Correctness tests and metrics for every generated program. WARNING: this EXECUTES model-generated code;
# run it in a sandbox (container or VM without network access or personal files).
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv-eval/bin/python
for SRC in runs runs_budget_ext runs_prompt; do
  for M in qwen25-7b qwen3-30b deepseek-v2-lite phi4; do
    [ -d pipeline/$SRC/$M ] || continue          # the budget re-runs exist only for models with truncated outputs
    for STEP in metrics evalplus lcb table; do
      # As in the study, EvalPlus is not run on the budget re-runs (it needs complete problem sets; these runs only hold
      # the truncated outputs). Budget sensitivity is evaluated on LiveCodeBench.
      [ "$SRC" = runs_budget_ext ] && [ "$STEP" = evalplus ] && continue
      $PY pipeline/evaluate.py $STEP --model $M --source $SRC --parallel ${PARALLEL:-14}
    done
  done
done
echo "[evaluation done]"
