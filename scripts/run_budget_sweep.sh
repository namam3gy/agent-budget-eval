#!/usr/bin/env bash
# Phase C3 — full budget sweep over (condition × B) grid.
#
# Grid: 3 conditions × 6 budgets × 100 tasks = 18 cells.
#   conditions: vanilla, budget_prompt, image_blind
#   budgets:    3, 4, 6, 8, 10, 15
#
# vllm lifecycle is owned by the resmgr daemon — no health check / restart
# logic in this script. `default_vllm_client()` blocks until the model is
# serving (cold-launch on first cell, instant on the rest / wake from sleep).
# Verify the daemon is up before invocation:  resmgr daemon status
#
# Skip-if-exists: if `runs/sweep_phase_c/<COND>/b<B>/<UTC>/trajectories.jsonl`
# already exists for any UTC stamp, the cell is skipped. Lets you safely
# re-run after partial completion.
#
# Prereqs (must be running before invocation):
#   scripts/start_webshop_server.sh &   # bridge :8765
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
    echo "[$(date +%H:%M:%S)] === ${COND} B=${B} starting ===" | tee -a "$LOG_FILE"
    uv run python scripts/run_budget_sweep.py \
      --condition "$COND" \
      --env-step-budget "$B" \
      --n-tasks "$N_TASKS" \
      --out-dir "$OUT" 2>&1 | tee -a "$LOG_FILE"
    echo "" | tee -a "$LOG_FILE"
  done
done

echo "=== sweep complete at $(date +%Y-%m-%dT%H:%M:%S) ===" | tee -a "$LOG_FILE"
