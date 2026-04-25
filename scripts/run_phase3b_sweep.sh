#!/usr/bin/env bash
# Phase 3b: option-aware fallback sweep over the cheap end of the budget
# range. B=1 already showed strict success jump from 3 → 47 / 100 (㉗-㉘);
# this sweep checks whether adding more LLM steps pushes strict above the
# 47 floor.
set -euo pipefail
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

LOG_DIR="${LOG_DIR:-/tmp/phase2_logs}"
mkdir -p "$LOG_DIR"
N_TASKS="${N_TASKS:-100}"

ensure_vllm() {
  for _ in $(seq 1 30); do
    if curl -s -m 3 http://127.0.0.1:8001/v1/models 2>/dev/null | grep -q "Qwen2.5-VL"; then
      return 0
    fi
    sleep 2
  done
  echo "vllm appears down — restarting (VLLM_GPU_UTIL=0.35)"
  ./scripts/stop_vllm.sh || true
  VLLM_GPU_UTIL=0.35 nohup ./scripts/start_vllm.sh > /tmp/vllm.log 2>&1 &
  for _ in $(seq 1 60); do
    if curl -s -m 3 http://127.0.0.1:8001/v1/models 2>/dev/null | grep -q "Qwen2.5-VL"; then
      return 0
    fi
    sleep 5
  done
  echo "vllm did not come back up in 5 minutes" >&2
  return 1
}

# B=1 already done by hand (smoke + 100-task run). Sweep covers the next
# cost-effective points.
BUDGETS=(2 4 8)

for B in "${BUDGETS[@]}"; do
  ensure_vllm
  LOG="$LOG_DIR/phase3b_b${B}.log"
  echo ">>> phase3b option-aware, B=$B  (log: $LOG)"
  uv run python scripts/run_phase3b.py \
    --budget "$B" \
    --n-tasks "$N_TASKS" 2>&1 | tee "$LOG" | tail -3
  echo ""
done

echo "== Phase 3b sweep complete =="
