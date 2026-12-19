#!/usr/bin/env bash
# Downloads, verifies (SHA-256) and unpacks the released study data from GitHub release v1.0.
# The release is public: no GitHub account or login is needed. Safe to re-run: verified files are not downloaded again.
set -euo pipefail
cd "$(dirname "$0")/.."
BASE=https://github.com/HaniaGhouse0407/llm-code-metric-variability/releases/download/v1.0
FILES="SHA256SUMS.txt generations_main_study.tar generations_prompt_study_qwen25-7b.tar generations_prompt_study_qwen3-30b.tar
       generations_prompt_study_deepseek-v2-lite.tar generations_prompt_study_phi4.tar per_program_results.tar.gz evaluation_outputs.tar.gz"
for tool in curl sha256sum tar gunzip; do
  command -v $tool >/dev/null || { echo "ERROR: '$tool' is required but not installed" >&2; exit 1; }
done
mkdir -p release_data
for f in $FILES; do
  if [ "$f" != SHA256SUMS.txt ] && [ -s "release_data/$f" ] && \
     (cd release_data && grep " $f\$" SHA256SUMS.txt | sha256sum -c --status -); then
    echo "[ok, already downloaded] $f"; continue
  fi
  echo "[download] $f"
  if ! curl -fL --retry 5 --retry-delay 10 --connect-timeout 30 -o "release_data/$f.part" "$BASE/$f"; then
    echo "ERROR: could not download $BASE/$f" >&2
    echo "       Check the internet connection and run the script again (files already verified are kept)." >&2
    exit 1
  fi
  mv "release_data/$f.part" "release_data/$f"
done
if ! (cd release_data && sha256sum -c SHA256SUMS.txt); then
  echo "ERROR: checksum mismatch. Delete the files marked FAILED in release_data/ and run the script again." >&2
  exit 1
fi
for f in release_data/*.tar release_data/*.tar.gz; do echo "[unpack] $f"; tar -xf "$f"; done
find pipeline -name "*.jsonl.gz" -exec gunzip -f {} +   # the pipeline reads .jsonl
echo "[data ready: pipeline/runs*, pipeline/eval*, pipeline/results/*.csv]"
