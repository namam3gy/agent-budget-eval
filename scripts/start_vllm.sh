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
GPU_UTIL="${VLLM_GPU_UTIL:-0.5}"
# 32 K covers a search-results page (~10 product images, ~2–4 K tokens each)
# plus the text observation. Raise if you ever batch concurrent requests
# or pass more images per turn.
MAX_MODEL_LEN="${VLLM_MAX_MODEL_LEN:-32768}"

MAX_PIXELS="${VLLM_MAX_PIXELS:-200704}"   # 256*28*28 — caps image tokens

# --mm-processor-cache-gb 0 disables the multimodal preprocessor cache,
# which has a known assertion bug in vllm 0.19.1 under high-volume image
# traffic (`AssertionError: Expected a cached item for mm_hash=...`).
# We don't benefit from caching anyway since each step's images are unique
# (different products in WebShop search results).
exec env CUDA_VISIBLE_DEVICES=1 \
  "$PROJECT_ROOT/.venv/bin/python" -m vllm.entrypoints.openai.api_server \
    --model "$MODEL" \
    --port "$PORT" \
    --host "$HOST" \
    --gpu-memory-utilization "$GPU_UTIL" \
    --max-model-len "$MAX_MODEL_LEN" \
    --mm-processor-cache-gb 0 \
    --mm-processor-kwargs "{\"max_pixels\": $MAX_PIXELS}" \
    "$@"
