#!/usr/bin/env bash
# Creates the Python environments and fetches the official LiveCodeBench runner (pinned commit).
#   .venv-eval : evaluation, metrics and statistics (CPU only, Python 3.12)
#   .venv-fig  : figures (CPU only, Python 3.13)
#   .venv-gen  : generation (vLLM, NVIDIA GPU with CUDA 12.x drivers, Python 3.12); skipped with NO_GPU=1
set -euo pipefail
cd "$(dirname "$0")/.."
python3.12 -m venv .venv-eval && .venv-eval/bin/pip install -U pip && .venv-eval/bin/pip install -r requirements/evaluation.txt
python3.13 -m venv .venv-fig  && .venv-fig/bin/pip install -U pip  && .venv-fig/bin/pip install -r requirements/figures.txt
if [ "${NO_GPU:-0}" != 1 ]; then
  python3.12 -m venv .venv-gen && .venv-gen/bin/pip install -U pip && .venv-gen/bin/pip install -r requirements/generation.txt
fi
if [ ! -d pipeline/LiveCodeBench ]; then
  git clone https://github.com/LiveCodeBench/LiveCodeBench.git pipeline/LiveCodeBench
  git -C pipeline/LiveCodeBench checkout 28fef95ea8c9f7a547c8329f2cd3d32b92c1fa24
fi
echo "[setup done]"
