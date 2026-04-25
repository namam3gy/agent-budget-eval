#!/usr/bin/env bash
# Phase 2 advisor-revision addendum:
#   1. B=3 sweep (both conditions) — directly tests heritage ⑮ "anti-
#      calibration flip at b=3", which the original B ∈ {1,2,4,8,16,32}
#      sweep did not pin down at the predicted point.
#   2. image_blind_fallback at B=8 — paired with hard_truncation B=8 to
#      give the image-blind heritage ㉒ test tighter CIs (the original
#      no-fallback run had only 7-10 successes / 100).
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

PAIRS=(
  "budget_prompt 3"
  "hard_truncation 3"
  "image_blind_fallback 8"
)

echo "== Phase 2 addendum =="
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

echo "== Phase 2 addendum complete =="
