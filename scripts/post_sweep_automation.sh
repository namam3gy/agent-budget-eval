#!/bin/bash
# Post-sweep automation: run all analyses + architecture comparison + final figures.
# Assumes runs/sweep_phase_c/ has all 18 cells (vanilla/budget_prompt/image_blind × b{3,4,6,8,10,15}).
# Runs sequentially because everything shares vllm/WebShop bridge.

set -eo pipefail
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

LOG=/tmp/post_sweep.log
echo "=== post-sweep automation start at $(date +%H:%M:%S) ===" | tee "$LOG"

step() {
    local label="$1"
    shift
    echo "" | tee -a "$LOG"
    echo "=== $label  $(date +%H:%M:%S) ===" | tee -a "$LOG"
    "$@" 2>&1 | tee -a "$LOG"
}

# 1. Phase C analyses (no GPU/bridge needed — pure jsonl reads)
step "C4 analyze_budget_sweep" \
    uv run python scripts/analyze_budget_sweep.py \
        --runs-dir runs/sweep_phase_c \
        --out-figures docs/figures \
        --out-summary runs/sweep_phase_c/summary.json

step "C5 analyze_paired_comparisons" \
    uv run python scripts/analyze_paired_comparisons.py \
        --runs-dir runs/sweep_phase_c \
        --out-figures docs/figures \
        --out-summary runs/sweep_phase_c/paired_summary.json

# 2. Phase E ablations (no GPU/bridge — read existing data)
step "E1 image_blind cost" \
    uv run python scripts/analyze_image_blind_cost.py \
        --runs-dir runs/sweep_phase_c \
        --out-figures docs/figures

step "E2 step1 action breakdown" \
    uv run python scripts/analyze_step_action_breakdown.py \
        --runs-dir runs/sweep_phase_c \
        --out-figures docs/figures

step "E3 cohort split" \
    uv run python scripts/analyze_cohort_split.py \
        --runs-dir runs/sweep_phase_c \
        --out-figures docs/figures \
        --out-summary runs/sweep_phase_c/cohort_summary.json

# 3. Phase F1 HAL sanity (no GPU/bridge)
step "F1 HAL sanity" \
    uv run python scripts/sanity_hal_leaderboard.py

# 4. Phase D4 — architecture comparison (needs vllm + bridge)
step "D4 architecture comparison runs" \
    bash scripts/run_architecture_comparison.sh

step "D5 analyze architecture" \
    uv run python scripts/analyze_architecture_comparison.py \
        --runs-dir runs/arch_comparison \
        --out-figures docs/figures \
        --out-summary runs/arch_comparison/summary.json

echo "" | tee -a "$LOG"
echo "=== post-sweep automation done at $(date +%H:%M:%S) ===" | tee -a "$LOG"
echo "" | tee -a "$LOG"
echo "Generated figures:" | tee -a "$LOG"
ls -la docs/figures/*.png | tee -a "$LOG"
