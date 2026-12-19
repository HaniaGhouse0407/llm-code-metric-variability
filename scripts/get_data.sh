#!/usr/bin/env bash
# Downloads and unpacks the released study data (all generated programs, evaluation outputs and per-program tables)
# from the GitHub release, so the analysis can be reproduced without GPUs. Needs the GitHub CLI (gh) or curl.
set -euo pipefail
cd "$(dirname "$0")/.."
REPO=HaniaGhouse0407/llm-code-metric-variability; TAG=v1.0
mkdir -p release_data && cd release_data
if command -v gh >/dev/null; then gh release download "$TAG" -R "$REPO" --clobber
else
  for f in SHA256SUMS.txt per_program_results.tar.gz evaluation_outputs.tar.gz generations_main_study.tar \
           generations_prompt_study_qwen25-7b.tar generations_prompt_study_qwen3-30b.tar \
           generations_prompt_study_deepseek-v2-lite.tar generations_prompt_study_phi4.tar; do
    curl -L -O "https://github.com/$REPO/releases/download/$TAG/$f"; done
fi
sha256sum -c SHA256SUMS.txt
cd ..
for f in release_data/*.tar release_data/*.tar.gz; do tar -xf "$f"; done
# generated programs are stored as .jsonl.gz; the pipeline reads .jsonl
find pipeline -name "*.jsonl.gz" -exec gunzip -f {} +
echo "[data ready: pipeline/runs*, pipeline/eval*, pipeline/results/*.csv]"
