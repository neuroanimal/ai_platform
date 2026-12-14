#!/usr/bin/env bash
# Runs every README scenario and prints its output; the venv python is the first argument.
# Scenarios that need a model in the Hugging Face cache run offline (HF_HUB_OFFLINE=1);
# llm_adapter, structured and agent need a running Ollama with qwen2.5:0.5b / qwen2.5:1.5b.
PY=${1:-python}
cd "$(dirname "$0")/../.." || exit 1
export OMP_NUM_THREADS=2 TF_CPP_MIN_LOG_LEVEL=3 HF_HUB_OFFLINE=1
export PATH="$PATH:$HOME/.TinyTeX/bin/x86_64-linux"
for f in scripts/readme_scenarios/*.py; do
  echo "=== $(basename "$f" .py)"
  timeout 300 "$PY" "$f" 2>/dev/null | tail -8
done
