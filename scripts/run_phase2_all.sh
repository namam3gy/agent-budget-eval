#!/usr/bin/env bash
# Phase 2: run the full budget sweep × condition matrix.
#
# Order is "middle first" per advisor: B=8 and B=16 are where regime changes
# (heritage ⑮) are most likely; if anything dies we already have the
# interesting points.
#
# Resilient: vllm is shared with other scripts on this host, so we check
# its health before each iteration and auto-restart with a lower
# gpu-memory-utilization if needed.
#
# Both servers must be running before invoking:
#   scripts/start_webshop_server.sh &   # bridge :8765
#   scripts/start_vllm.sh &             # vllm  :8001
set -euo pipefail
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

LOG_DIR="${LOG_DIR:-/tmp/phase2_logs}"
mkdir -p "$LOG_DIR"

N_TASKS="${N_TASKS:-100}"
BUDGETS=(8 16 4 2 32 1)
CONDITIONS=(budget_prompt hard_truncation)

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

echo "== Phase 2 sweep =="
echo "n_tasks=$N_TASKS"
echo "budgets=${BUDGETS[*]}"
echo "conditions=${CONDITIONS[*]}"
echo "log_dir=$LOG_DIR"
echo ""

for B in "${BUDGETS[@]}"; do
  for COND in "${CONDITIONS[@]}"; do
    ensure_vllm
    LOG="$LOG_DIR/${COND}_b${B}.log"
    echo ">>> $COND, B=$B  (log: $LOG)"
    uv run python scripts/run_phase2_sweep.py \
      --condition "$COND" \
      --budget "$B" \
      --n-tasks "$N_TASKS" 2>&1 | tee "$LOG" | tail -3
    echo ""
  done
done

echo "== Phase 2 sweep complete =="
