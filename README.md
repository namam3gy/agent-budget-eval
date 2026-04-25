# agent-budget-eval

Cost-aware sequential decision-making for VLM agents on web/GUI tasks.

**연구 질문**: 에이전트 프레임워크가 task 하나에 토큰을 무지막지하게 소비하는데, 정보가 충분한데도 iterate하면서 낭비한다. **task 성공률을 잃지 않으면서 그 낭비를 측정하고 줄이는 방법은?**

## 한 줄 요약

- **주된 testbed**: [WebShop](https://github.com/princeton-nlp/WebShop) (Yao et al., NeurIPS 2022) — 12k goal × 1.18M product, multi-modal page (텍스트 + 이미지), 연속 reward (0–1).
- **모델**: Qwen2.5-VL-7B-Instruct (open).
- **헤드라인 metric**: `cost-of-pass = total_tokens / n_successful_tasks` (Wang et al., 2508.02694) — budget sweep 전반의 Pareto curve.
- **전제 진단**: [`vlm_budget_eval/`](https://github.com/namam3gy/vlm-budget-eval) 에서 single-image MCQ로 18개 발견 (⑤–㉒)을 정량화. agent loop는 그 motivation의 자연스러운 후속.

자세한 paper plan: [`references/project_ko.md`](./references/project_ko.md) / [`project.md`](./references/project.md).
진행 추적: [`references/roadmap_ko.md`](./references/roadmap_ko.md) / [`roadmap.md`](./references/roadmap.md).
발견: [`docs/insights/insights_ko.md`](./docs/insights/insights_ko.md) / [`insights.md`](./docs/insights/insights.md).
**처음 보는 분께 (한글)**: [`docs/research_summary_ko.md`](./docs/research_summary_ko.md) — 무슨 연구이고 왜 했고 무엇을 발견했는지.
종합 노트북 (모든 ㉓–㉞ 한눈에): [`notebooks/findings_overview.ipynb`](./notebooks/findings_overview.ipynb).
재현 노트북 (Phase 2 + 3 상세): [`notebooks/phase2_3_demo.ipynb`](./notebooks/phase2_3_demo.ipynb).

## Headline findings (㉓–㉞)

Phase 0–3 complete on WebShop (n=100 paired, Qwen2.5-VL-7B-Instruct); Phase 4 Scope B (HAL leaderboard re-analysis) lands ㉝; cohort-stratified iteration harm lands ㉞.

- **㉓** Vanilla agent loops past sufficiency on 70 / 100 zi-known tasks; oracle gets ~22 × the reward at 3 orders of magnitude lower step cost.
- **㉔** Forced-commit fallback at B=1 hits cost-of-pass = **323 tokens / loose-success — 1000 × below the Phase 0e baseline (323 540)**. Iteration is uniformly worse.
- **㉕** Heritage ⑮ "anti-calibration flip at B=3" *refuted* on this testbed (interpolates trend cleanly).
- **㉖** Image-blind ablation: paired reward delta = 0; token cost halved → image-blind is **Pareto-better on cost-of-pass at every B**. Heritage ㉒ strongly corroborated.
- **㉗** 96 / 100 goals require ≥1 non-price option spec → option selection is the dominant lever, not search refinement.
- **㉘** Option-aware deterministic fallback lifts strict success **0–3 → 40–47 / 100** at the same token cost. Paired sign-test on B=1 vs B=2: 21 better / 42 same / 37 worse, two-sided p ≈ 0.05 → **iteration *harms*, not just adds noise**.
- **㉚** LLM ASIN re-ranking (1 extra LLM call) drops strict 47 → 38, mean reward 0.71 → 0.58, cost-of-pass(strict) rises 15 ×. Even constrained-to-retrieval LLM iteration is net-negative; BM25's first result dominates the LLM's pick.
- **㉛** Synonym + prefix-strip matcher (`grey↔gray`, drop `xnj-tshirt334-` prefixes): identical reward on every one of 100 sessions. WebShop's reward function requires *exact* spec-string matches → deterministic strict ceiling is ≈ 47, not the static 96.
- **㉜** ㉘'s "iteration harms" mechanism identified: stratifying B=2 step-1 actions, **re-search** loses 13/15 = 87 % of decided pairings (sign-test p≈0.007), while ASIN re-selection is even (NS). 66 % of re-searches produce a *shorter* query than the original — the LLM systematically drops attribute spec terms.
- **㉝** Phase 4 Scope B (HAL GAIA leaderboard, n=32 agents): **26/32 (81 %) Pareto-dominated** on cost vs accuracy; the **entire 6-point Pareto frontier is the leaner framework** (HAL Generalist Agent), 0 points from the iteration-heavy framework (HF Open Deep Research). Same-model paired (15 LLMs run under both): leaner framework wins cost-of-pass on **14/15** with median 3.3× advantage. ㉔'s "iteration is noise" replicates *across benchmark structure* (retrieval-shopping → multi-tool research).
- **㉞** Cohort-stratified ㉘: worse-rate is roughly cohort-invariant (~63 % both ways), but **harm magnitude doubles on hard goals**. Mean reward drop on zi-known is −0.07; on zi-unknown is −0.13. Heritage ⑪'s "iteration saves hard" prediction is *refuted in direction* — iteration hurts hard goals more, not less.

**Punchline**: on both WebShop (controlled budget sweep, ㉔ ㉘ ㉜) and GAIA (in-the-wild leaderboard, ㉝), the LLM's value-add stops at **one well-set-up retrieval call**; iteration-heavy frameworks are wholesale Pareto-dominated. Heritage ⑧ ("the model fails to recognize 'I already know'") is corroborated in its strongest form across every form of iteration tested. **Operational rule**: don't let the LLM reissue the search/retrieval call after the first.

## Quick start

WebShop은 자체 Python 3.9 venv (sibling `/src/WebShop/`)에서 동작; 우리 프로젝트는 HTTP bridge로 통신. vllm Qwen2.5-VL-7B는 GPU 1, port 8001 (port 8000은 evo_agents 사용 중).

```bash
# 0. 프로젝트 venv (이 repo)
uv sync --extra model --extra vllm --extra agent --extra dev

# 1. WebShop 설치 (1회, idempotent)
scripts/setup_webshop.sh small

# 2. 두 개의 long-running 서버 (각각 별 터미널 또는 background)
scripts/start_webshop_server.sh &      # bridge   :8765
scripts/start_vllm.sh           &      # vllm     :8001

# 3. 테스트
uv run python -m pytest                # 18+ tests pass

# 4. Phase 0b — scripted-policy smoke (~10s)
uv run python scripts/run_scripted_smoke.py --n-tasks 5

# 5. Phase 0d — vanilla VLM agent smoke (~10s)
uv run python scripts/run_vanilla_smoke.py --n-tasks 2

# 6. Phase 0e — 100-task vanilla baseline (~5-10min) + 분석
uv run python scripts/run_vanilla_baseline.py --n-tasks 100
uv run python scripts/analyze_phase0e.py            # cost-of-pass + plots

# 7. Phase 1 — sufficiency oracle (㉓; ~7 min on GPU 1)
uv run python scripts/run_sufficiency_oracle.py --n-tasks 100
uv run python scripts/analyze_phase1_oracle.py     # zi-known, wasted-iter rate

# 8. Phase 2 — budget-prompt + hard-truncation sweep + image-blind (㉔㉕㉖; vllm-resilient)
scripts/run_phase2_all.sh                          # full sweep, ~40 min
uv run python scripts/analyze_phase2.py            # consolidate + Pareto plots

# 9. Phase 3a — option-prevalence diagnostic (㉗; <1 min, no model)
uv run python scripts/analyze_goal_options.py
uv run python scripts/analyze_strict_gap.py

# 10. Phase 3b — option-aware fallback sweep (㉘; ~6 min)
scripts/run_phase3b_sweep.sh
uv run python scripts/analyze_phase3b.py
uv run python scripts/analyze_phase3b_paired.py    # paired sign-test

# 11. Phase 3d-ii — LLM ASIN disambig (㉚; ~3 min)
uv run python scripts/run_phase3d_asin_disambig.py --n-tasks 100
uv run python scripts/inspect_3dii_lost_strict_prompts.py  # ㉚ prompt audit

# 12. Phase 3d-i — synonym + prefix-strip matcher (㉛; ~1 min)
uv run python scripts/run_phase3b.py --budget 1 --n-tasks 100  # uses upgraded matcher

# 13. Pre-executed walkthrough notebook
uv run python notebooks/build_phase2_3_demo.py
uv run jupyter nbconvert --to notebook --execute notebooks/phase2_3_demo.ipynb --output phase2_3_demo.ipynb
```

GPU: 모델 실행 명령은 `CUDA_VISIBLE_DEVICES=1` 사용 (GPU 0은 evo_agents의 vllm + 다른 프로젝트 점유).

## Repo structure

```
src/agent_budget_eval/        # core engine (env wrapper + policy interface)
scripts/                      # executable drivers
notebooks/                    # demo / exploration notebooks
docs/figures/                 # tracked headline figures
docs/insights/                # insights.md (EN) + insights_ko.md (KO)
docs/experiments/             # per-experiment write-ups
references/project{,_ko}.md   # paper-scope plan (frozen reference)
references/roadmap{,_ko}.md   # living progress tracker
configs/                      # YAML run configs
tests/                        # tests
CLAUDE.md                     # project rules for Claude Code
```

대형 산출물 (`data/`, `preproc/`, `output/`, `checkpoints/`, `runs/`)은 `.gitignore` 처리.

## Citation / references

- WebShop: Yao et al., "WebShop: Towards Scalable Real-World Web Interaction with Grounded Language Agents", NeurIPS 2022, [arXiv:2207.01206](https://arxiv.org/abs/2207.01206).
- Cost-of-pass: Wang et al., "Efficient Agents", [arXiv:2508.02694](https://arxiv.org/abs/2508.02694).
- BATS / Budget Tracker: [arXiv:2511.17006](https://arxiv.org/abs/2511.17006).
- Model: [`Qwen/Qwen2.5-VL-7B-Instruct`](https://huggingface.co/Qwen/Qwen2.5-VL-7B-Instruct).
- 본 프로젝트는 [`namam3gy/vlm-budget-eval`](https://github.com/namam3gy/vlm-budget-eval)의 후속.
