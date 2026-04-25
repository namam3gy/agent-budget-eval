#!/usr/bin/env bash
# Phase 2 second-stage driver:
#   1. image-blind ablation (n=100, max_steps=15) — paired vs Phase 0e baseline.
#   2. analyses: Pareto, cohort split, image-blind paired-diff, consolidation.
#   3. stop vllm (frees the shared GPU per the user's host policy).
#
# Run after `scripts/run_phase2_all.sh` finishes (or `tail -f /tmp/phase2_all.log`
# shows "Phase 2 sweep complete").
set -euo pipefail
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

LOG_DIR="${LOG_DIR:-/tmp/phase2_logs}"
mkdir -p "$LOG_DIR"
N_TASKS="${N_TASKS:-100}"

echo "== Phase 2 finalize =="

echo ">>> image-blind ablation"
uv run python scripts/run_image_blind_ablation.py --n-tasks "$N_TASKS" \
  2>&1 | tee "$LOG_DIR/image_blind.log" | tail -3

echo ""
echo ">>> analyses"
uv run python scripts/analyze_phase2.py 2>&1 | tail -25
echo ""
uv run python scripts/analyze_phase2_cohorts.py 2>&1 | tail -25
echo ""
uv run python scripts/analyze_image_blind.py 2>&1 | tail -25
echo ""
uv run python scripts/phase2_consolidate.py 2>&1 | tee runs/phase2_consolidated.md

echo ""
echo ">>> stop vllm"
./scripts/stop_vllm.sh

echo ""
echo "== Phase 2 finalize complete =="
