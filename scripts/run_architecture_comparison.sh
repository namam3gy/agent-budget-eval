#!/usr/bin/env bash
# Phase D4 — 4-architecture comparison at fixed env_step_budget.
#
# Architectures span the LLM-call axis at the same B:
#   rule_based            — 0 LLM calls
#   hybrid                — 1 LLM call (search query) + rule navigation
#   hybrid_option_aware   — 1 LLM call + option-aware committer
#   vanilla               — full LLM-driven (1 call per env step)
#
# vllm lifecycle is owned by the resmgr daemon — no health check / restart
# logic in this script. RuleBasedAgent does NOT call vllm at all.
# Verify the daemon is up before invocation:  resmgr daemon status
#
# Skip-if-exists: if `runs/arch_comparison/<ARCH>/b<B>/<UTC>/trajectories.jsonl`
# already exists for any UTC stamp, the cell is skipped.
#
# Usage:
#   bash scripts/run_architecture_comparison.sh
set -eo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

ROOT_DIR="runs/arch_comparison"
LOG_FILE="$ROOT_DIR/log.txt"
mkdir -p "$ROOT_DIR"

ARCHITECTURES=(rule_based hybrid hybrid_option_aware vanilla)
B="${B:-15}"
N_TASKS="${N_TASKS:-100}"

cell_has_trajectories() {
  local out="$1"
  if [ ! -d "$out" ]; then return 1; fi
  if find "$out" -name 'trajectories.jsonl' -size +0c 2>/dev/null | grep -q .; then
    return 0
  fi
  return 1
}

echo "=== Phase D4 architecture comparison starting at $(date +%Y-%m-%dT%H:%M:%S) ===" | tee -a "$LOG_FILE"
echo "architectures: ${ARCHITECTURES[*]}" | tee -a "$LOG_FILE"
echo "B:             $B" | tee -a "$LOG_FILE"
echo "n_tasks:       $N_TASKS" | tee -a "$LOG_FILE"
echo "out_root:      $ROOT_DIR" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"

for ARCH in "${ARCHITECTURES[@]}"; do
  OUT="$ROOT_DIR/${ARCH}/b${B}"
  if cell_has_trajectories "$OUT"; then
    echo "[$(date +%H:%M:%S)] skip ${ARCH} (already has trajectories under $OUT)" | tee -a "$LOG_FILE"
    continue
  fi
  echo "[$(date +%H:%M:%S)] === ${ARCH} starting ===" | tee -a "$LOG_FILE"
  uv run python scripts/run_architecture_comparison.py \
    --architecture "$ARCH" \
    --env-step-budget "$B" \
    --n-tasks "$N_TASKS" \
    --out-dir "$OUT" 2>&1 | tee -a "$LOG_FILE"
  echo "" | tee -a "$LOG_FILE"
done

echo "=== arch comparison done at $(date +%Y-%m-%dT%H:%M:%S) ===" | tee -a "$LOG_FILE"
