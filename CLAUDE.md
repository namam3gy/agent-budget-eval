# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

The parent workspace `CLAUDE.md` at `/mnt/ddn/prod-runs/thyun.park/src/CLAUDE.md` covers workspace-level conventions (uv, per-project venvs, git-ignored artifact dirs). This file is specific to `agent_budget_eval/`.

## What this project does

**Cost-aware sequential decision-making for VLM agents on web/GUI tasks.** The research question is: *agent frameworks (Operator, Claude Computer Use, OS-Atlas) consume large numbers of tokens by iterating even when the available information is already sufficient — how do we measure that wastage and reduce it without sacrificing task success?*

Primary testbed is **WebShop** (Yao et al., NeurIPS 2022, github.com/princeton-nlp/WebShop): a Python-based shopping environment with ~12k goals × ~1.18M products, multi-modal pages (text product descriptions + product images), continuous reward (0–1 based on attribute matching), and ~10 steps per task. WebShop gives us:

1. A live env where we can intervene (run our policy with different budget caps).
2. Multi-modal observations every step (text + image).
3. A continuous performance metric (reward), so cost-vs-accuracy Pareto curves are not binary-choppy.
4. Fast iteration (≤10 steps × ≤200 tasks fits in tens of minutes).

Secondary testbed (paper baseline alignment): **GAIA + HAL leaderboard** for cross-domain comparison and `cost-of-pass` metric.

## Heritage from `vlm_budget_eval/`

This project pivots the "budget-conditional sequential information seeking" framing from the simpler ScienceQA / V*Bench setup in `vlm_budget_eval/` (Phase 0–2.1, 18 INSIGHT findings ⑤–㉒) to a real multi-step agent loop. The 18 single-image-MCQ findings become Section 3 motivation in the paper; the agent-loop work is Section 4–5 (method + evaluation).

The most directly transferable findings are:
- ⑧ "the model fails to recognize 'I already know'" — predicts wasted iteration on tasks where the goal was inferable early.
- ⑮ "anti-calibration flip at b=3" — predicts that budget-conditioned policies behave qualitatively differently across budget regimes.
- ㉒ "vanilla abstention is image-content blind" — predicts that image-quality interventions in agent loops won't help abstention without training.

## Layout (target)

```
src/agent_budget_eval/         # core engine (env wrapper + policy interface)
scripts/                       # executable drivers (preprocessing, runners, analysis)
notebooks/                     # demo / exploration notebooks
docs/figures/                  # tracked headline figures
docs/insights/                 # insights.md (EN) + insights_ko.md (KO)
docs/experiments/              # per-experiment write-ups
references/project.md / project_ko.md   # paper-scope plan (frozen reference)
references/roadmap.md / roadmap_ko.md   # living progress tracker
configs/                       # YAML run configs
tests/                         # unit/integration tests
```

## Methodology framework (2026-04-26 reset)

The project was rebooted on 2026-04-26 to a cleaner methodology after an earlier framework was identified as misleading:

- **B (budget) = number of env steps**, NOT number of LLM calls. One LLM call per env step in normal agents; rule-based or hybrid agents reuse the same env-step counter.
- **No fallback**: if the agent doesn't reach `buy_now` within B env steps, the task fails (reward 0). There is no automatic deterministic stopping.
- **Invalid action → no-op**: if the model emits an action that isn't valid in the current state (e.g., clicking a non-existent ASIN), the env returns the unchanged observation with `info.invalid=True`, but the env-step counter still ticks. Models pay for their mistakes.
- **Infeasible cells excluded**: B = 1, 2 are excluded from sweeps (no agent can possibly reach buy_now in fewer than 3 env steps).

The full reset plan + new phase structure: [`docs/experiments/2026_04_26_env_step_rework_plan_ko.md`](./docs/experiments/2026_04_26_env_step_rework_plan_ko.md). All findings ㉓–㉞ from the prior framework were invalidated; new framework's findings will be numbered ① ② … starting in Phase G.

## Running

```bash
uv sync

# Long-running servers (background)
scripts/start_webshop_server.sh &      # bridge :8765
# vllm is owned by the resmgr daemon — verify with: resmgr daemon status
# (default_vllm_client() blocks until the daemon-managed server is ready)

# Smoke test
uv run python scripts/run_vanilla_smoke.py \
    --n-tasks 2 --env-step-budget 8

# Phase C — vanilla budget sweep (~60 min)
bash scripts/run_budget_sweep.sh

# Phase D — 4-architecture comparison (~15 min)
bash scripts/run_architecture_comparison.sh

# All Phase C+E+F analyses (~5 min, no GPU)
bash scripts/post_sweep_automation.sh
```

## Conventions

- All work uses `uv`. Run Python through `uv run python ...` from inside this project.
- Python ≥ 3.11. Pin in `.python-version`.
- **Bilingual docs** (Rule 7): every markdown in `references/` and `docs/insights/` has both an English base (`foo.md`) and a Korean twin (`foo_ko.md`). When updating one, update the other so they stay in sync.
- **Terminal output language** (Rule 9): all *work* (code, comments, identifiers) is English; *terminal messages to the user* are Korean.
- **GPU selection**: prepend `CUDA_VISIBLE_DEVICES=1` to model-running commands. GPU 0 on this host is heavily contended.
- **Output artifacts** (`data/`, `preproc/`, `output/`, `checkpoints/`, `runs/`) are gitignored. Reproduce via the documented pipeline.
- **Reference docs as source of truth**: `references/project.md` (frozen paper plan) and `references/roadmap.md` (living progress) are the two canonical planning docs. Read both before proposing new experiments. Update the roadmap after every meaningful unit of work.

## Memory rules carried over from `vlm_budget_eval/`

The agent-memory directory at `/root/ddn/prod-runs/thyun.park/.claude/projects/-mnt-ddn-prod-runs-thyun-park-src-agent-budget-eval/memory/` mirrors the rules established in the prior project: canonical planning docs, language preference, GPU selection, folder structure, Context7 use, post-milestone notebook reproduction.
