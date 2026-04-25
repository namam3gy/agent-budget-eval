#!/usr/bin/env bash
# Phase 2 recovery driver: re-run the sweep cells that died when the shared
# vllm was killed by another script. Resilient version of run_phase2_all.sh:
#   - checks vllm health before each iteration
#   - if dead, restarts it (lower GPU util to coexist with neighbours)
#   - waits for it to come up before running the next sweep cell.
#
# After this driver exits, run scripts/run_phase2_finalize.sh.
set -euo pipefail
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

LOG_DIR="${LOG_DIR:-/tmp/phase2_logs}"
mkdir -p "$LOG_DIR"
N_TASKS="${N_TASKS:-100}"

# (condition, B) pairs to re-run. Edit before invocation if more cells need
# repair. Order: low-cost runs first to fail fast if vllm is wedged.
PAIRS=(
  "hard_truncation 2"
  "budget_prompt 1"
  "hard_truncation 1"
  "budget_prompt 32"
  "hard_truncation 32"
)

# vllm health check + auto-restart helper.
# Note: VLLM_GPU_UTIL=0.4 is the post-incident setting that fits alongside
# evo_agents' Qwen2.5-32B on GPU 1 (which uses ~0.55 → ~85 GB).
ensure_vllm() {
  for _ in $(seq 1 30); do
    if curl -s -m 3 http://127.0.0.1:8001/v1/models 2>/dev/null | grep -q "Qwen2.5-VL"; then
      return 0
    fi
    sleep 2
  done
  echo "vllm appears down — restarting (VLLM_GPU_UTIL=0.4)"
  ./scripts/stop_vllm.sh || true
  VLLM_GPU_UTIL=0.4 nohup ./scripts/start_vllm.sh > /tmp/vllm.log 2>&1 &
  for _ in $(seq 1 60); do
    if curl -s -m 3 http://127.0.0.1:8001/v1/models 2>/dev/null | grep -q "Qwen2.5-VL"; then
      return 0
    fi
    sleep 5
  done
  echo "vllm did not come back up in 5 minutes" >&2
  return 1
}

echo "== Phase 2 recovery =="
echo "n_tasks=$N_TASKS"
echo "pairs=${PAIRS[*]}"
echo "log_dir=$LOG_DIR"
echo ""

for PAIR in "${PAIRS[@]}"; do
  COND=$(echo "$PAIR" | awk '{print $1}')
  B=$(echo "$PAIR" | awk '{print $2}')
  ensure_vllm
  LOG="$LOG_DIR/${COND}_b${B}.log"
  echo ">>> $COND, B=$B  (log: $LOG)"
  uv run python scripts/run_phase2_sweep.py \
    --condition "$COND" \
    --budget "$B" \
    --n-tasks "$N_TASKS" 2>&1 | tee "$LOG" | tail -3
  echo ""
done

echo "== Phase 2 recovery complete =="
