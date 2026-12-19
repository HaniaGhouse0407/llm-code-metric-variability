#!/usr/bin/env bash
# Downloads the four models (pinned Hugging Face revisions) and the LiveCodeBench problems (pinned dataset revision),
# rebuilds the frozen LiveCodeBench task snapshot and verifies all three task snapshots.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv-gen/bin/python
$PY - <<'PY'
from huggingface_hub import snapshot_download, hf_hub_download
models = {
    "Qwen2.5-Coder-7B-Instruct":        ("Qwen/Qwen2.5-Coder-7B-Instruct",              "c03e6d358207e414f1eca0bb1891e29f1db0e242"),
    "Qwen3-Coder-30B-A3B-Instruct":     ("Qwen/Qwen3-Coder-30B-A3B-Instruct",           "b2cff646eb4bb1d68355c01b18ae02e7cf42d120"),
    "DeepSeek-Coder-V2-Lite-Instruct":  ("deepseek-ai/DeepSeek-Coder-V2-Lite-Instruct", "e434a23f91ba5b4923cf6c9d9a238eb4a08e3a11"),
    "phi-4":                            ("microsoft/phi-4",                             "2db69c1c3e91a05d2c64a3185acfbaf36f744e25"),
}
for d, (repo, rev) in models.items():
    print("model", repo, rev); snapshot_download(repo, revision=rev, local_dir=f"pipeline/models/{d}")
for f in ["test5.jsonl", "test6.jsonl"]:
    hf_hub_download("livecodebench/code_generation_lite", f, repo_type="dataset",
                    revision="0fe84c3912ea0c4d4a78037083943e8f0c4dd505", local_dir="pipeline/data/livecodebench")
PY
.venv-eval/bin/python scripts/verify_tasks.py
echo "[download done]"
