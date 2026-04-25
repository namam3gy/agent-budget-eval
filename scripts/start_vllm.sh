#!/usr/bin/env bash
# Start a long-running vllm OpenAI-compatible server on GPU 1 with
# Qwen2.5-VL-7B-Instruct. Foreground; pass `&` from the caller for background.
#
# Args after `--` are forwarded to vllm (see vllm serve --help).
#
# Memory: GPU 1 currently has ~62 GB free of 143 GB total (an external
# process holds the rest). vllm's --gpu-memory-utilization is a fraction of
# *total* GPU memory, so 0.4 ≈ 57 GB — comfortably inside the free budget.
# Bump if GPU 1 frees up later.
set -euo pipefail
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODEL="${VLLM_MODEL:-Qwen/Qwen2.5-VL-7B-Instruct}"
PORT="${VLLM_PORT:-8001}"     # 8000 is taken by evo_agents' Qwen2.5-32B server
HOST="${VLLM_HOST:-127.0.0.1}"
GPU_UTIL="${VLLM_GPU_UTIL:-0.4}"
MAX_MODEL_LEN="${VLLM_MAX_MODEL_LEN:-8192}"

exec env CUDA_VISIBLE_DEVICES=1 \
  "$PROJECT_ROOT/.venv/bin/python" -m vllm.entrypoints.openai.api_server \
    --model "$MODEL" \
    --port "$PORT" \
    --host "$HOST" \
    --gpu-memory-utilization "$GPU_UTIL" \
    --max-model-len "$MAX_MODEL_LEN" \
    "$@"
