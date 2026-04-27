# agent-budget-eval

Cost-aware sequential decision-making for VLM agents on web/GUI tasks.

> **2026-04-26 status**: B-as-env-step rework complete on `feat/env-step-budget`. Six new findings ①–⑥ landed in `docs/insights/insights{,_ko}.md`. Headline: HybridOptionAware (1 LLM call + deterministic option matching) Pareto-dominates the vanilla LLM-driven agent by **~1,460×** on cost-of-pass(loose). The HAL leaderboard analysis at `runs/hal_leaderboard/` is framework-independent and is preserved as finding ⑥.

**연구 질문**: 에이전트 프레임워크가 task 하나에 토큰을 무지막지하게 소비. 정보가 충분한데도 iterate하면서 낭비. **task 성공률을 잃지 않으면서 그 낭비를 측정·줄이는 방법은?**

## 한 줄 요약

- **주된 testbed**: [WebShop](https://github.com/princeton-nlp/WebShop) (Yao et al., NeurIPS 2022) — 12k goal × 1.18M product, multi-modal page (텍스트 + 이미지), 연속 reward (0–1).
- **모델**: Qwen2.5-VL-7B-Instruct (open).
- **헤드라인 metric**: `cost-of-pass = total_tokens / n_successful_tasks` (Wang et al., 2508.02694) — budget sweep 전반의 Pareto curve.
- **B의 의미**: env step 수 (LLM 호출 1번 = env step 1번; rule-based agent 도 env step 사용량 동일하게 셈).
- **Fallback 폐지**: budget 안에 buy_now 못하면 task 실패 (reward 0).
- **이전 프로젝트**: [`vlm_budget_eval/`](https://github.com/namam3gy/vlm-budget-eval) 의 single-image MCQ 18개 발견 (⑤–㉒) 이 motivation; 4 개 testable prediction (⑧ ⑪ ⑮ ㉒) 을 새 framework 안에서 재검증 — verdict 는 finding ②/③/⑤ 참조.

## Headline findings (new framework, 2026-04-26)

- **① — Architecture dominates budget.** At B=15 × n=100, HybridOptionAware (1 LLM call + deterministic option matching) reaches loose 95 % / strict 50 % at 178 tokens/episode (cost-of-pass(strict) = 356); vanilla LLM-driven reaches loose 9 % at 24,580 tokens/episode (paired p=4.6 × 10⁻¹⁶ vs rule_based, p=6.0 × 10⁻²⁶ vs hybrid_option_aware).
- **② — Vanilla broken at every B.** Across B ∈ {3, 4, 6, 8, 10, 15} × n=100 the vanilla agent's loose-success stays at 0–9 %; budget_prompt's "Remaining steps" hint plateaus at ~22 %. Heritage ⑮ "anti-calibration flip at B=3" — refute (smooth trend at the predicted point).
- **③ — Image modality contributes ~0 reward.** image_blind vs vanilla paired Δ ≈ 0 at every B; image stripping saves 24–64 % tokens. Heritage ㉒ "vanilla abstention is image-content blind" — strongly corroborated.
- **④ — Vanilla never tries to commit.** Step-1 LLM action distribution: 30 % search / 70 % click_asin / **0 % buy_now** / 0 % click_option. Heritage ⑧ "model fails to recognize 'I already know'" — strongly corroborated.
- **⑤ — Budget does not close the easy/hard gap.** Easy cohort (n=16) earns 1.5–2× higher reward than hard (n=84) in every condition. Heritage ⑪ "saves hard" — direction-refute.
- **⑥ — HAL GAIA leaderboard cross-domain replication.** 26/32 (81 %) Pareto-dominated; 6/6 frontier points are the leaner framework (HAL Generalist); same-model paired (15 LLMs) leaner wins cost-of-pass on 14/15 (median 3.3× advantage).

**Punchline.** On WebShop, agent *architecture* matters more than agent *budget*: HybridOptionAware (1 LLM call + rule + option matching) achieves strict 50 % / loose 95 % at 178 tokens, dominating vanilla full-LLM-driven (loose 9 %, 24,580 tokens) by **~1,460×** on cost-of-pass(loose). The HAL GAIA leaderboard shows the same pattern at framework level.

자세한 paper plan: [`references/project_ko.md`](./references/project_ko.md) / [`project.md`](./references/project.md).
진행 추적: [`references/roadmap_ko.md`](./references/roadmap_ko.md) / [`roadmap.md`](./references/roadmap.md).
발견: [`docs/insights/insights_ko.md`](./docs/insights/insights_ko.md) / [`insights.md`](./docs/insights/insights.md).
Paper outline: [`docs/experiments/paper_outline.md`](./docs/experiments/paper_outline.md) / [`paper_outline_ko.md`](./docs/experiments/paper_outline_ko.md).
Rework execution plan (Phase A–H): [`docs/experiments/2026_04_26_env_step_rework_plan_ko.md`](./docs/experiments/2026_04_26_env_step_rework_plan_ko.md).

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
