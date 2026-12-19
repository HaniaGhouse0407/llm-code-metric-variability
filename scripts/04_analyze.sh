#!/usr/bin/env bash
# All statistics of the paper, from the per-program tables in pipeline/results/*.csv (CPU only).
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv-eval/bin/python
A=pipeline/analysis
$PY $A/main_analysis.py qwen25-7b qwen3-30b deepseek-v2-lite phi4          # RQ1-RQ3, data quality, variance components, tool agreement -> results/main/
$PY $A/repro_compare.py          # cross-run reproducibility
$PY $A/extras.py                 # filter counts, leave-one-out, pairwise view, truncation sensitivity, docstring/MI
$PY $A/solution_only.py          # solution-only (non-solution code removed) sensitivity
$PY $A/nested_cc_check.py        # nested functions omitted by Radon's total complexity
$PY $A/extra_code_check.py       # module-level non-solution code
$PY $A/audit_sample.py           # sample for the manual audit (36 programs)
$PY $A/dose_first5.py            # first-5-generations dose-response used by fig_rq2_dose
$PY $A/prompt_analysis.py        # prompt-variant study -> results/prompt/
# The two descriptive steps need the downloads of 01_download.sh; without them the included outputs are kept.
if [ -x .venv-gen/bin/python ] && [ -d pipeline/models/Qwen2.5-Coder-7B-Instruct ]; then
  .venv-gen/bin/python $A/dataset_tokens.py   # prompt lengths in tokens (Qwen2.5 tokenizer)
else echo "[skip] dataset_tokens.py: needs .venv-gen and the Qwen2.5 model (01_download.sh)"; fi
if [ -d pipeline/data/livecodebench ]; then
  $PY $A/dataset_descriptives.py   # dataset / program descriptive statistics -> results/descriptives/
else echo "[skip] dataset_descriptives.py: needs the LiveCodeBench files (01_download.sh)"; fi
echo "[analysis done]"
