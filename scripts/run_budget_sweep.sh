#!/usr/bin/env bash
# Phase C3 — full budget sweep over (condition × B) grid.
#
# Grid: 3 conditions × 6 budgets × 100 tasks = 18 cells.
#   conditions: vanilla, budget_prompt, image_blind
#   budgets:    3, 4, 6, 8, 10, 15
#
# Resilience:
#   - Each cell is preceded by `ensure_vllm` which curls the OpenAI-compat
#     `/v1/models` endpoint up to 3× with 5s sleeps. If still down, restarts
#     vllm via `scripts/start_vllm.sh` (with VLLM_GPU_UTIL=0.35 to coexist
#     with evo_agents on GPU 1) and waits up to 5 minutes for it to recover.
#   - Skip-if-exists: if `runs/sweep_phase_c/<COND>/b<B>/<UTC>/trajectories.jsonl`
#     already exists for any UTC stamp, the cell is skipped. Lets you safely
#     re-run after partial completion.
#
# Prereqs (must be running before invocation):
#   scripts/start_webshop_server.sh &   # bridge :8765
#   scripts/start_vllm.sh &             # vllm  :8001
#
# Usage:
#   bash scripts/run_budget_sweep.sh
#
# All cell stdout/stderr are tee'd to `runs/sweep_phase_c/sweep_log.txt`.
set -eo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

ROOT_DIR="runs/sweep_phase_c"
LOG_FILE="$ROOT_DIR/sweep_log.txt"
mkdir -p "$ROOT_DIR"

CONDITIONS=(vanilla budget_prompt image_blind)
BUDGETS=(3 4 6 8 10 15)
N_TASKS="${N_TASKS:-100}"

ensure_vllm() {
  for _ in 1 2 3; do
    if curl -sf -m 3 http://127.0.0.1:8001/v1/models 2>/dev/null | grep -q "Qwen2.5-VL"; then
      return 0
    fi
    sleep 5
  done
  echo "[$(date +%H:%M:%S)] vllm appears down — restarting (VLLM_GPU_UTIL=0.35)"
  ./scripts/stop_vllm.sh || true
  VLLM_GPU_UTIL=0.35 nohup ./scripts/start_vllm.sh > /tmp/vllm.log 2>&1 &
  for _ in $(seq 1 60); do
    if curl -sf -m 3 http://127.0.0.1:8001/v1/models 2>/dev/null | grep -q "Qwen2.5-VL"; then
      echo "[$(date +%H:%M:%S)] vllm back up"
      return 0
    fi
    sleep 5
  done
  echo "[$(date +%H:%M:%S)] vllm did not come back up in 5 minutes" >&2
  return 1
}

cell_has_trajectories() {
  local out="$1"
  if [ ! -d "$out" ]; then return 1; fi
  if find "$out" -name 'trajectories.jsonl' -size +0c 2>/dev/null | grep -q .; then
    return 0
  fi
  return 1
}

echo "=== Phase C3 sweep starting at $(date +%Y-%m-%dT%H:%M:%S) ===" | tee -a "$LOG_FILE"
echo "conditions: ${CONDITIONS[*]}" | tee -a "$LOG_FILE"
echo "budgets:    ${BUDGETS[*]}" | tee -a "$LOG_FILE"
echo "n_tasks:    $N_TASKS" | tee -a "$LOG_FILE"
echo "out_root:   $ROOT_DIR" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

for B in "${BUDGETS[@]}"; do
  for COND in "${CONDITIONS[@]}"; do
    OUT="$ROOT_DIR/${COND}/b${B}"
    if cell_has_trajectories "$OUT"; then
      echo "[$(date +%H:%M:%S)] skip ${COND} b=${B} (already has trajectories under $OUT)" | tee -a "$LOG_FILE"
      continue
    fi
    if ! ensure_vllm; then
      echo "[$(date +%H:%M:%S)] aborting sweep — vllm unrecoverable" | tee -a "$LOG_FILE"
      exit 2
    fi
    echo "[$(date +%H:%M:%S)] === ${COND} B=${B} starting ===" | tee -a "$LOG_FILE"
    CUDA_VISIBLE_DEVICES=1 uv run python scripts/run_budget_sweep.py \
      --condition "$COND" \
      --env-step-budget "$B" \
      --n-tasks "$N_TASKS" \
      --out-dir "$OUT" 2>&1 | tee -a "$LOG_FILE"
    echo "" | tee -a "$LOG_FILE"
  done
done

echo "=== sweep complete at $(date +%Y-%m-%dT%H:%M:%S) ===" | tee -a "$LOG_FILE"
