# agent-budget-eval

Cost-aware sequential decision-making for VLM agents on web/GUI tasks.

> **2026-04-26 reset**: framework changed from `B = LLM-call-count + forced-commit fallback` to `B = env-step-count, no fallback`. All Phase 1/2/3 results from the prior framework are invalidated. New experiment plan: [`docs/experiments/2026_04_26_env_step_rework_plan_ko.md`](./docs/experiments/2026_04_26_env_step_rework_plan_ko.md). Findings ① ② … from the new framework will land in `docs/insights/insights{,_ko}.md` once Phase G completes. The HAL leaderboard analysis at `runs/hal_leaderboard/` is framework-independent and remains valid.

**연구 질문**: 에이전트 프레임워크가 task 하나에 토큰을 무지막지하게 소비. 정보가 충분한데도 iterate하면서 낭비. **task 성공률을 잃지 않으면서 그 낭비를 측정·줄이는 방법은?**

## 한 줄 요약

- **주된 testbed**: [WebShop](https://github.com/princeton-nlp/WebShop) (Yao et al., NeurIPS 2022) — 12k goal × 1.18M product, multi-modal page (텍스트 + 이미지), 연속 reward (0–1).
- **모델**: Qwen2.5-VL-7B-Instruct (open).
- **헤드라인 metric**: `cost-of-pass = total_tokens / n_successful_tasks` (Wang et al., 2508.02694) — budget sweep 전반의 Pareto curve.
- **B의 의미**: env step 수 (LLM 호출 1번 = env step 1번; rule-based agent 도 env step 사용량 동일하게 셈).
- **Fallback 폐지**: budget 안에 buy_now 못하면 task 실패 (reward 0).
- **이전 프로젝트**: [`vlm_budget_eval/`](https://github.com/namam3gy/vlm-budget-eval) 의 single-image MCQ 18개 발견 (⑤–㉒) 이 motivation; 4 개 testable prediction (⑧ ⑪ ⑮ ㉒) 을 새 framework 안에서 재검증 예정.

자세한 paper plan: [`references/project_ko.md`](./references/project_ko.md) / [`project.md`](./references/project.md). (Part 3 는 Phase G 에서 새 framework 결과로 채워짐.)
진행 추적: [`references/roadmap_ko.md`](./references/roadmap_ko.md) / [`roadmap.md`](./references/roadmap.md).
발견: [`docs/insights/insights_ko.md`](./docs/insights/insights_ko.md) / [`insights.md`](./docs/insights/insights.md).
실행 plan (Phase A–H): [`docs/experiments/2026_04_26_env_step_rework_plan_ko.md`](./docs/experiments/2026_04_26_env_step_rework_plan_ko.md).

## Quick start

WebShop 은 자체 Python 3.9 venv (sibling `/src/WebShop/`) 에서 동작; 우리 프로젝트는 HTTP bridge 로 통신. vllm Qwen2.5-VL-7B 는 GPU 1, port 8001 (port 8000 은 evo_agents 사용 중).

```bash
# 0. 프로젝트 venv (이 repo)
uv sync

# 1. WebShop 설치 (1회, idempotent)
scripts/setup_webshop.sh small

# 2. 두 개의 long-running 서버
scripts/start_webshop_server.sh &      # bridge :8765
VLLM_GPU_UTIL=0.35 scripts/start_vllm.sh &  # vllm :8001 (GPU 1)

# 3. 테스트 (env-step-budget 새 framework)
uv run pytest                          # 80+ tests

# 4. Smoke (vanilla agent, 2 tasks)
CUDA_VISIBLE_DEVICES=1 uv run python scripts/run_vanilla_smoke.py \
    --n-tasks 2 --env-step-budget 8

# 5. Vanilla budget sweep (Phase C — 3 conditions × 6 budgets × 100 tasks, ~60 min)
bash scripts/run_budget_sweep.sh

# 6. Architecture comparison (Phase D — 4 architectures × 100 tasks at B=15, ~15 min)
bash scripts/run_architecture_comparison.sh

# 7. Analyses (Phase C+E+F, no GPU/bridge needed)
uv run python scripts/analyze_budget_sweep.py \
    --runs-dir runs/sweep_phase_c \
    --out-figures docs/figures \
    --out-summary runs/sweep_phase_c/summary.json
uv run python scripts/analyze_paired_comparisons.py \
    --runs-dir runs/sweep_phase_c \
    --out-figures docs/figures \
    --out-summary runs/sweep_phase_c/paired_summary.json
uv run python scripts/analyze_image_blind_cost.py --runs-dir runs/sweep_phase_c
uv run python scripts/analyze_step_action_breakdown.py --runs-dir runs/sweep_phase_c
uv run python scripts/analyze_cohort_split.py --runs-dir runs/sweep_phase_c
uv run python scripts/analyze_architecture_comparison.py --runs-dir runs/arch_comparison
uv run python scripts/sanity_hal_leaderboard.py     # framework-independent

# 8. Or chain everything (after sweep finishes):
bash scripts/post_sweep_automation.sh
```

GPU: 모델 실행 명령은 `CUDA_VISIBLE_DEVICES=1` (GPU 0 은 다른 프로젝트 점유).

## Repo structure

```
src/agent_budget_eval/        # core engine
  ├─ env.py                   # WebShopEnv (invalid action → no-op)
  ├─ env_client.py            # HTTP client to WebShop bridge
  ├─ option_aware.py          # OptionAwareCommitter (primitive utility)
  └─ agents/
     ├─ vanilla.py             # LLM-driven, every env step is one LLM call
     ├─ budget_conditioned.py  # vanilla + "[Remaining steps: K of N]" hint
     ├─ image_blind.py         # vanilla but strips image_url blocks
     ├─ rule_based.py          # 0 LLM calls (Phase D)
     ├─ hybrid.py              # 1 LLM call for query, rule for navigation
     └─ hybrid_option_aware.py # hybrid + deterministic option matching
scripts/                      # drivers + analyses
notebooks/                    # demo / walkthrough (rebuilt in Phase G)
docs/figures/                 # tracked headline figures
docs/insights/                # findings (EN + KO twins)
docs/experiments/             # per-experiment design docs + active rework plan
references/project{,_ko}.md   # paper-scope plan
references/roadmap{,_ko}.md   # living progress tracker
configs/                      # YAML run configs
tests/                        # 80+ tests
CLAUDE.md                     # project rules for Claude Code
```

`runs/`, `data/`, `preproc/`, `output/`, `checkpoints/` 은 git-ignored (대형 산출물).

## Citation / references

- WebShop: Yao et al., "WebShop: Towards Scalable Real-World Web Interaction with Grounded Language Agents", NeurIPS 2022, [arXiv:2207.01206](https://arxiv.org/abs/2207.01206).
- Cost-of-pass: Wang et al., "Efficient Agents", [arXiv:2508.02694](https://arxiv.org/abs/2508.02694).
- BATS / Budget Tracker: [arXiv:2511.17006](https://arxiv.org/abs/2511.17006).
- Model: [`Qwen/Qwen2.5-VL-7B-Instruct`](https://huggingface.co/Qwen/Qwen2.5-VL-7B-Instruct).
- 본 프로젝트는 [`namam3gy/vlm-budget-eval`](https://github.com/namam3gy/vlm-budget-eval) 의 후속.
