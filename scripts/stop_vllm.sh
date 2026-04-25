#!/usr/bin/env bash
# Stop the project's vllm OpenAI-compatible server.
#
# The user's policy on this shared host: if vllm has no active requests,
# unload it so other GPU users can claim the memory. Run this after every
# vllm-using experiment block.
set -euo pipefail
PORT="${VLLM_PORT:-8001}"

if pids=$(pgrep -f "vllm.entrypoints.openai.api_server.*--port[= ]$PORT" 2>/dev/null); then
  echo "stopping vllm pids: $pids"
  kill $pids 2>/dev/null || true
  sleep 2
  remaining=$(pgrep -f "vllm.entrypoints.openai.api_server.*--port[= ]$PORT" 2>/dev/null || true)
  if [ -n "$remaining" ]; then
    echo "force-killing remaining: $remaining"
    kill -9 $remaining 2>/dev/null || true
  fi
  echo "vllm stopped"
else
  echo "no vllm process found on port $PORT"
fi
