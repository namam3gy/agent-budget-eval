# 인사이트 노트 — 비용 인식 기반 VLM 에이전트의 순차적 의사결정

> **2026-04-26 리셋**: 프레임워크 변경 (B = env step). 발견 ㉓–㉞ 전부 무효화. 새 프레임워크의 발견은 rework 계획 Phase G 부터 ① 로 시작. (vlm_budget_eval heritage ⑤–㉒ 는 인용으로 유지.)

마지막 업데이트: 2026-04-26 (B-as-env-step rework, Phase G1 finding 작성)

## `vlm_budget_eval/` heritage

single-image MCQ (ScienceQA, V*Bench)에서의 발견 ⑤–㉒는 [`vlm_budget_eval/docs/insights/insights_ko.md`](https://github.com/namam3gy/insights_ko.md) 참조. 이 프로젝트의 새 framework 실험에서 테스트되는 네 예측의 동기 (ROADMAP §2 참조).

## Findings

### ① — Architecture choice 가 budget choice 보다 cost-of-pass 를 압도적으로 결정함; HybridOptionAware (1 LLM 호출 + 결정론적 옵션 매칭) 가 모든 architecture 를 dominate

**Setup.** Phase D 4-architecture comparison (n=100, env_step_budget=15, 같은 100 session). 4 가지 agent:

- `RuleBasedAgent`: 0 LLM 호출. goal text → rule 기반 query 추출 → search → first ASIN → buy_now.
- `HybridAgent`: 1 LLM 호출 (search query 만 결정), 그 외 rule.
- `HybridOptionAwareAgent`: HybridAgent + `OptionAwareCommitter` (goal spec 추출 → 매칭 옵션 click → buy_now).
- `VanillaAgent`: full LLM-driven (매 env step 마다 LLM 호출).

**핵심 수치 (`runs/arch_comparison/summary.json`).**

| Architecture | mean_reward | loose | medium | strict | 토큰/episode | cost-of-pass(loose) | cost-of-pass(strict) |
|---|---:|---:|---:|---:|---:|---:|---:|
| rule_based | 0.244 | 70 % | 27 % | 1 % | **0** | 0 | 0 |
| hybrid | 0.566 | 95 % | 73 % | 0 % | 178 | 187 | ∞ |
| **hybrid_option_aware** | **0.762** | **95 %** | **81 %** | **50 %** | 178 | 187 | **356** |
| vanilla | 0.038 | 9 % | 3 % | 0 % | 24,580 | 273,109 | ∞ |

**Paired sign-tests** (같은 100 session × 4 architecture pairs, `runs/arch_comparison/summary.json` paired_comparisons):

| 비교 | n_paired | +/=/− | mean Δreward | p-value |
|---|---:|---:|---:|---:|
| rule_based < hybrid | 100 | 13 / 22 / 65 | −0.32 | 1.8 × 10⁻⁹ |
| hybrid < hybrid_option_aware | 100 | 0 / 20 / 80 | −0.20 | **1.7 × 10⁻²⁴** |
| **hybrid_option_aware > vanilla** | 100 | **95** / 3 / 2 | **+0.72** | **6.0 × 10⁻²⁶** |
| **rule_based > vanilla** | 100 | 68 / 28 / 4 | +0.21 | 4.6 × 10⁻¹⁶ |

**Headline plots:**

![Architecture Pareto (loose threshold)](../figures/architecture_pareto.png)

*그림 1: Architecture comparison @ B=15 의 cost-of-pass(loose) Pareto. X = loose-success rate, Y = mean tokens/episode (log). 4 점 모두 같은 100 session 위에서 측정. **HybridOptionAware (loose 95%, 178 tokens) 와 RuleBased (loose 70%, 0 tokens) 가 Pareto frontier 의 두 끝점 — Vanilla 는 우하단으로 wholesale dominated**.*

![Architecture Pareto (strict threshold)](../figures/architecture_pareto_strict.png)

*그림 2: Strict threshold 의 architecture Pareto. **HybridOptionAware 가 50 % strict success / 356 tokens — strict cost-of-pass frontier 단독**. Hybrid 와 vanilla 는 strict success 가 0 (cost-of-pass = ∞), 결정론적 옵션 매칭 없이는 attribute 정확 매치 불가.*

![Architecture paired deltas](../figures/architecture_paired_deltas.png)

*그림 3: 4 paired comparison 의 mean reward delta (95% CI). 모든 비교가 1 % 수준 유의 (sign-test p ≪ 0.001).*

**해석.**

이 단일 표가 본 프로젝트의 *headline* finding: **vanilla LLM-driven agent (15 LLM 호출, 24k 토큰/episode) 가 rule_based agent (0 LLM 호출, 0 토큰) 보다 못하다**. p = 4.6 × 10⁻¹⁶ 로 통계적으로 압도적. 추가 LLM 호출을 *모든* env step 마다 하는 vanilla architecture 는 BM25 의 retrieval signal 을 활용하는 단순 결정론적 정책에도 못 미침.

성공 architecture 의 패턴: **LLM 의 역할을 high-leverage step 한 군데 (search query 생성) 에 한정** + **모든 downstream navigation 을 rule 로 처리** + **goal spec 매칭을 결정론적으로**. 이 셋을 합한 HybridOptionAware 가 50 % strict 도달. Single LLM call + ~3 env steps 평균 = 178 tokens / episode.

**Caveats.**
- 4 architecture 모두 같은 *budget* (env_step_budget = 15) 에서 실행. RuleBased 와 Hybrid 는 평균 3 step (search → click → buy) 만 사용하고 termination, vanilla 는 평균 15 step 다 사용해 max-out (대부분 buy_now 도달 못 함).
- HybridOptionAware 의 strict 50 % 는 *현재 reward function 의 ceiling* 일 가능성 — WebShop 의 reward 가 *exact* spec 매칭 요구.
- 모든 결과는 temperature=0.0 결정론적 sampling. Stochastic exploration 효과 미검증.

**Falsifies / corroborates.**
- Heritage ⑧ "model fails to recognize 'I already know'" — *압도적 corroborate*. Vanilla agent 가 첫 env step (search) 만으로 commit 가능한 70 % task 에서 끝까지 헤맴. 동일 시작 state 에서 RuleBased 가 70 % 도달.
- Heritage ⑪ "budget hurts easy / saves hard" — agent loop 에서 *direction-refute*. ⑤ 참조.

**데이터 위치.** `runs/arch_comparison/{rule_based,hybrid,hybrid_option_aware,vanilla}/b15/<UTC>/trajectories.jsonl` + `runs/arch_comparison/summary.json` + `docs/figures/architecture_pareto*.png` + `architecture_paired_deltas.png`. 재현: `bash scripts/run_architecture_comparison.sh` → `uv run python scripts/analyze_architecture_comparison.py`. Wall ≈ 18 분 (vllm 필요).

---

### ② — Vanilla LLM-driven agent 는 모든 budget B 에서 cost-of-pass 가 사실상 망가져 있음; budget_prompt 의 "Remaining steps" hint 가 의미 있는 차이를 만들지만 여전히 capped

**Setup.** Phase C budget sweep: `vanilla / budget_prompt / image_blind` × B ∈ {3, 4, 6, 8, 10, 15} × n=100 session. 같은 100 session 위에서 모든 cell 을 paired 로 평가. 모든 condition 은 *fallback 없음* — budget 안에 buy_now 못하면 reward 0.

**핵심 수치 (`runs/sweep_phase_c/summary.json`).**

| Condition | B | mean_r | loose | medium | strict | 토큰/ep | cost-of-pass(loose) |
|---|---:|---:|---:|---:|---:|---:|---:|
| vanilla | 3 | 0.04 | 9 % | 3 % | 0 % | 5,419 | 60,209 |
| vanilla | 4 | 0.00 | 0 % | 0 % | 0 % | 5,399 | ∞ |
| vanilla | 6 | 0.00 | 0 % | 0 % | 0 % | 6,047 | ∞ |
| vanilla | 8 | 0.01 | 4 % | 0 % | 0 % | 12,475 | 311,869 |
| vanilla | 10 | 0.04 | 9 % | 3 % | 0 % | 16,436 | 182,621 |
| vanilla | 15 | 0.04 | 9 % | 3 % | 0 % | 24,580 | 273,109 |
| budget_prompt | 3 | 0.10 | **22 %** | 9 % | 0 % | 5,676 | **25,798** |
| budget_prompt | 4 | 0.11 | 17 % | 16 % | 1 % | 6,436 | 37,861 |
| budget_prompt | 6 | 0.10 | 22 % | 9 % | 0 % | 11,598 | 52,718 |
| budget_prompt | 8 | 0.10 | 20 % | 10 % | 2 % | 15,901 | 79,507 |
| budget_prompt | 10 | 0.11 | 22 % | 11 % | 1 % | 19,447 | 88,393 |
| budget_prompt | 15 | 0.12 | 24 % | 11 % | 2 % | 27,090 | 112,874 |

**Paired sign-tests, vanilla vs budget_prompt** (같은 100 session, 6 budgets):

| B | n_paired | +/=/− | mean Δreward | p-value |
|---:|---:|---:|---:|---:|
| 3 | 100 | 2 / 81 / 17 | −0.058 | 7.3 × 10⁻⁴ |
| 4 | 100 | 0 / 83 / 17 | −0.111 | 1.5 × 10⁻⁵ |
| 6 | 100 | 0 / 78 / 22 | −0.102 | 4.8 × 10⁻⁷ |
| 8 | 100 | 2 / 79 / 19 | −0.094 | 2.2 × 10⁻⁴ |
| 10 | 100 | 1 / 84 / 15 | −0.071 | 5.2 × 10⁻⁴ |
| 15 | 100 | 1 / 82 / 17 | −0.079 | 1.4 × 10⁻⁴ |

**Headline plots.**

![Budget sweep Pareto (loose threshold)](../figures/budget_sweep_pareto.png)

*그림 4: Cost-of-pass(loose) Pareto curve. X = loose-success rate, Y = cost-of-pass (log). 3 condition × 6 budgets. **budget_prompt 가 vanilla 와 image_blind 를 같은 budget 에서 dominate**. 단 모든 condition 의 cost-of-pass 가 archi (그림 1) HybridOptionAware 의 187 보다 두 자릿수 이상 비쌈.*

![Tokens vs Budget](../figures/budget_sweep_tokens_vs_budget.png)

*그림 5: 평균 tokens/episode 가 budget B 에 거의 선형 증가. 모든 condition.*

![Success vs Budget](../figures/budget_sweep_success_vs_budget.png)

*그림 6: success rate (3 thresholds) vs budget. budget_prompt 의 loose-success 가 ~22 % 에서 plateau — budget 늘려도 못 올라감.*

**해석.**

vanilla architecture 는 *broken*. B=4-6 cell 의 0 % loose success 는 새 framework 의 invalid-action no-op + no-fallback 의 직접 결과: agent 가 home page 에서 search 안 하고 다른 action 을 먼저 시도해 step 을 낭비, B step 안에 buy_now 못 도달. budget_prompt 의 "Remaining steps" hint 가 agent 에게 *commit 시급성* 을 알려줘 ~22 % 까지 끌어올리지만 그 이상 못 올림.

이 결과는 *paper Section 5* 에서 architecture comparison (finding ①) 의 *motivation* 으로 사용. "Budget sweep 만 보면 vanilla 가 망가졌고 budget_prompt 가 약간 도움; 그러나 architecture 를 hybrid 로 바꾸면 같은 budget 에서 cost-of-pass 가 두 자리 수 개선" 의 narrative.

**Caveats.**
- 새 env_error handler (`webshop_server.py` fix `fd4f1c1`) 가 7 % WebShop server 에러를 graceful done=True/reward=0 로 변환. 이전 framework 의 fallback 과는 *다름* — 결정론적 commit 정책이 아니라 단순 task 실패. 그래도 일부 task 가 graceful 종료 (즉 done=1 but reward=0) 로 분류되는 게 vanilla 의 0 % 수치에 일부 기여.
- budget_prompt 의 prompt 가 hard-coded "[Remaining steps: K of N]" — prompt 디자인 sensitivity 미검증.

**Falsifies / corroborates.**
- Heritage ⑮ "anti-calibration flip at b=3" — B=3 cell 직접 실행. Anomaly 없음 (vanilla loose 9 % at B=3, budget_prompt 22 % at B=3, 트렌드 매끈). **Refute** (이전 framework 와 동일).
- Heritage ⑧ — vanilla 의 broken 거동이 "I already know" 인식 못 함의 또 다른 발현. (① 가 더 강한 form 으로 corroborate.)

**데이터 위치.** `runs/sweep_phase_c/{vanilla,budget_prompt,image_blind}/b{3,4,6,8,10,15}/<UTC>/trajectories.jsonl` + `summary.json` + `paired_summary.json`. 재현: `bash scripts/run_budget_sweep.sh` → `uv run python scripts/analyze_budget_sweep.py` → `analyze_paired_comparisons.py`. Wall ≈ 90 분.

---

### ③ — Image modality 의 reward 기여는 ~0; image-blind agent 는 토큰 비용 ~64 % 절감하지만 architecture 가 망가져서 절감의 가치 제한적

**Setup.** Phase C sweep 의 `image_blind` cell × C5 paired 비교 + Phase E1 token saving 분석.

**Paired sign-tests, image_blind vs vanilla** (같은 100 session):

| B | n_paired | +/=/− | mean Δreward | p-value |
|---:|---:|---:|---:|---:|
| 3 | 100 | 0 / 94 / 6 | −0.027 | 0.031 |
| 4 | 100 | 0 / 100 / 0 | 0.000 | NaN (no diff) |
| 6 | 100 | 5 / 95 / 0 | +0.023 | 0.063 |
| 8 | 100 | 6 / 92 / 2 | +0.028 | 0.289 |
| 10 | 100 | 1 / 97 / 2 | −0.003 | 1.0 |
| 15 | 100 | 1 / 97 / 2 | −0.003 | 1.0 |

**Token savings (image_blind vs vanilla, paired):**

| B | mean tokens vanilla | mean tokens image_blind | aggregate savings |
|---:|---:|---:|---:|
| 3 | 5,419 | 1,943 | **64 %** |
| 4 | 5,399 | 1,934 | 64 % |
| 6 | 6,047 | 4,620 | 24 % |
| 8 | 12,475 | 6,081 | 51 % |
| 10 | 16,436 | 7,681 | 53 % |
| 15 | 24,580 | 11,694 | 52 % |

**Headline plots.**

![Image-blind paired](../figures/paired_image_blind_vs_vanilla.png)

*그림 7: paired Δreward (image_blind − vanilla) at each B. 모든 B 에서 0 과 통계적으로 구분 불가 (B=3 약한 음의 효과 p=0.031 단 magnitude −0.027 로 작음).*

![Image-blind token savings](../figures/image_blind_token_savings.png)

*그림 8: image_blind 의 토큰 절감 비율 vs B. 24-64 % 절감 — 거의 모든 budget 에서.*

![Image-blind cost comparison](../figures/image_blind_cost_comparison.png)

*그림 9: cost-of-pass(loose) 비교. image_blind 는 토큰을 절감하지만 success rate 도 낮아 (3-8 % 만 loose success) cost-of-pass 가 vanilla 와 비슷하거나 약간 더 비쌈.*

**해석.**

Heritage ㉒ "vanilla abstention is image-content blind" 의 multi-step 발현 — 강력 confirm: 이미지를 prompt 에서 제거해도 reward 분포가 변하지 않음. 이미지가 final reward 에 옮길 정보를 운반하지 않음.

토큰 절감은 mechanical: WebShop 의 image_url block 이 prompt 의 64 % 정도를 차지 (~3,500 tokens) — 이걸 strip 하면 그 토큰이 직접 깎임. 그러나 *success rate 자체가 낮아서* (vanilla 와 image_blind 둘 다 loose 0-10 % 대), cost-of-pass 차이는 marginal. Architecture comparison (finding ①) 처럼 hybrid_option_aware 가 178 tokens / 95 % loose 로 두 자릿수 더 효율.

**Caveats.**
- B=3, 4, 6 cell 에서 paired 비교의 large `n_zero` (94-100 / 100 같은 reward) 는 두 condition 모두 task 실패율이 높아 0-vs-0 tie 가 dominate. B=10, 15 에서 동일 패턴.
- 이미지 정보가 *어떤* task 에서는 도움될 수 있음 — average 의 0 효과 가 모든 task 의 0 효과 의미 안 함. 그러나 paper 의 main claim 은 *aggregate cost-of-pass* 이라 평균만으로 충분.

**Falsifies / corroborates.**
- Heritage ㉒ — *강력 confirm*. paired Δ ≈ 0, token cost halved.

**데이터 위치.** `runs/sweep_phase_c/image_blind/b<B>/<UTC>/` + `image_blind_cost_summary.json`. 재현: sweep 로 image_blind cell + `scripts/analyze_image_blind_cost.py`.

---

### ④ — Step-1 LLM action 분포 stratification — vanilla 는 step 1 에 search vs click_asin 30/70, 어떤 action 도 reward 못 만듦

**Setup.** Phase E2 step-1 action breakdown. Vanilla agent 의 episode 들에서 step 1 (= 두 번째 env step) 의 LLM action 을 종류로 분류:
- `search`: 새 search query
- `click_asin`: ASIN-shaped clickable click
- `click_buy_now`: buy_now click (instant commit)
- `click_option`: option click (color, size, etc.)
- `other`: 기타

**핵심 수치 (`runs/sweep_phase_c/step1_action_summary.json`).**

| B | n_classified | search | click_asin | click_buy_now | click_option | other |
|---:|---:|---:|---:|---:|---:|---:|
| 3 | 100 | 34 | 66 | 0 | 0 | 0 |
| 4 | 73 | 28 | 45 | 0 | 0 | 0 |
| 6 | 59 | 20 | 39 | 0 | 0 | 0 |
| 8 | 97 | 25 | 72 | 0 | 0 | 0 |
| 10 | 100 | 30 | 70 | 0 | 0 | 0 |
| 15 | 100 | 30 | 70 | 0 | 0 | 0 |

**Headline plots.**

![Step-1 action breakdown](../figures/step1_action_breakdown.png)

*그림 10: vanilla 의 step 1 action 분포. 30 % search, 70 % click_asin. **0 % buy_now, 0 % click_option** — agent 가 step 1 에 commit 의도 없음.*

![Step-1 action reward](../figures/step1_action_reward.png)

*그림 11: action 종류별 mean reward. 둘 다 거의 0.*

**해석.**

이전 framework 의 ㉜ ("re-search 가 87 % 손해") mechanism 분석을 새 framework 안에서 재현. 새 framework 에서는 fallback 이 없으므로 paired B=k vs B=k+1 비교가 의미 없고 (다른 agent), 대신 *step 1 의 action 자체* 가 어떻게 분포되는지 봄.

핵심 관찰: **vanilla agent 는 step 1 에 commit (`buy_now`) 시도를 *0 회 도* 안 함.** 모든 episode 가 navigation action (search 다시 또는 ASIN click). 즉 architecture 가 아예 commit 의도를 안 가짐 — heritage ⑧ 의 또 다른 발현.

이 finding 은 finding ① 의 architecture 비교에 직접 연결: vanilla 가 망가진 것은 LLM 호출 *수* 가 아닌 *placement* 의 문제. Hybrid agent 가 LLM 호출을 step 0 (query 결정) 에 한정하고 그 이후 모든 step 을 rule 의 commit 의도로 처리해서 95 % loose 도달.

**Caveats.**
- B=4, 6 의 `n_classified < 100` 은 일부 episode 가 step 1 도달 못 했음을 의미 (graceful done at step 0 due to env error 또는 invalid action). 이게 vanilla 의 0 % loose 일부를 설명.
- 새 framework 에서 fallback 없으므로 ㉜ 의 paired 비교 불가능 — 본 finding 은 *distributional* 분석.

**Falsifies / corroborates.**
- Heritage ⑧ corroborate (③ ① 와 함께 강력).

**데이터 위치.** `runs/sweep_phase_c/step1_action_summary.json`. 재현: `scripts/analyze_step_action_breakdown.py`.

---

### ⑤ — Cohort split (n_specs ≤ 1 = easy, n_specs ≥ 2 = hard): easy cohort 가 모든 condition 에서 ~1.5-2× 높은 reward; heritage ⑪ "iteration saves hard" 는 vanilla 에서는 검증 불가 (둘 다 0%)

**Setup.** Phase E3 cohort split — goal text 의 spec count 로 분할 (easy n_specs ≤ 1, hard ≥ 2). 100 session 중 easy 16, hard 84.

**핵심 수치 (`runs/sweep_phase_c/cohort_summary.json`).**

| Condition | B | cohort | n | mean_reward | loose-success |
|---|---:|---|---:|---:|---:|
| budget_prompt | 3 | easy | 16 | 0.21 | 31 % |
| budget_prompt | 3 | hard | 84 | 0.07 | 21 % |
| budget_prompt | 10 | easy | 16 | 0.19 | 31 % |
| budget_prompt | 10 | hard | 84 | 0.10 | 20 % |
| budget_prompt | 15 | easy | 16 | 0.19 | 31 % |
| budget_prompt | 15 | hard | 84 | 0.10 | 23 % |
| vanilla | 3 | easy | 16 | 0.04 | 13 % |
| vanilla | 3 | hard | 84 | 0.04 | 8 % |
| vanilla | 15 | easy | 16 | 0.04 | 13 % |
| vanilla | 15 | hard | 84 | 0.04 | 8 % |

**Headline plot.**

![Cohort reward vs budget](../figures/cohort_reward_vs_budget.png)

*그림 12: easy vs hard cohort × budget × condition. budget_prompt 의 easy 는 0.19-0.21 reward, hard 는 0.07-0.10. budget 늘려도 hard cohort 의 reward 가 거의 안 오름.*

**해석.**

Heritage ⑪ "budget hurts easy / saves hard" — vanilla 에서는 *둘 다 0 % loose 에 가까워서 비교 의미 없음*. budget_prompt 에서는 easy ~31 %, hard ~20-23 % 로 *budget 늘려도 easy 와 hard 사이 gap 안 좁아짐*. 즉 ⑪ 의 "saves hard" 부분 *direction-refute* (이전 framework 의 ㉞ 와 일치).

대신 본 framework 의 cohort finding 은: **easy goals 가 절대적으로 더 잘 풀림 (가능한 옵션 수 적음 → BM25 첫 결과가 곧 정답)**, 그러나 어떤 budget 도 hard cohort 를 구해 주지 못함. Architecture 변경 (finding ①) 만이 이 gap 을 닫음 — HybridOptionAware 가 strict 50 % 도달 (대부분 hard cohort 에서 옴).

**Caveats.**
- easy cohort n=16 은 작음. 전체적인 effect 는 strong 하지만 binary success rate 의 CI 가 ±0.12 정도.
- spec count 가 cohort label 의 proxy — 다른 difficulty proxy (BM25 score, goal length) 도 가능. 본 분석은 ㉗ 의 정적 분석 (이전 framework) 의 spirit.

**Falsifies / corroborates.**
- Heritage ⑪ — agent loop 의 budget 변화로는 easy/hard gap 안 변함. *direction-refute*.

**데이터 위치.** `runs/sweep_phase_c/cohort_summary.json` (각 cell 의 cohort 별 reward). 재현: `scripts/analyze_cohort_split.py`.

---

### ⑥ — HAL GAIA leaderboard cross-domain validation (preserved): leaner agent framework 가 iteration-heavy framework 를 wholesale Pareto-dominate

> 이 finding 은 *이전 framework 에서 ㉝* 였음. Framework-independent 한 외부 데이터 (HAL Princeton GAIA leaderboard) 분석이라 새 framework 에서도 valid. 새 numbering 으로 reintroduce.

**Setup.** Phase F1 — Public HAL GAIA 리더보드 snapshot (2026-04-25). 32 agent runs across 두 dominant framework × 15 matched LLM backbone.

**핵심 수치 (`runs/hal_leaderboard/`).**

- **26 / 32 (81 %) Pareto-dominated** on cost vs accuracy.
- **6-point Pareto frontier 이 *전부* leaner framework** (HAL Generalist Agent). HF Open Deep Research (iteration-heavy) 에서 0 frontier 점.
- Same-model paired (15 LLMs run under both frameworks): **leaner 가 cost-of-pass 14/15 win, median 3.3× advantage**.
- 단 한 예외: o3 Medium under HAL — configuration anomaly 로 추정.

**Headline plots.**

![HAL leaderboard Pareto](../figures/hal_leaderboard_pareto.png)

*그림 13: 32 GAIA agent 의 cost (USD, log) vs accuracy (%). 검은 점선 = Pareto frontier. **모든 6 frontier 점이 파란색 (HAL Generalist, leaner)**, 주황색 (HF Open Deep Research, iteration-heavy) 에서 0 점.*

![HAL leaderboard paired-models](../figures/hal_leaderboard_paired_models.png)

*그림 14: 같은 LLM backbone 을 두 framework 에서 돌린 15 쌍. 좌: 정확도, 우: cost-of-pass (log). leaner 가 14/15 에서 cost-of-pass 우위.*

**해석.**

본 paper 의 *cross-benchmark replication*: 통제된 WebShop budget sweep 의 architecture 차이 (finding ①) 와 같은 패턴이 *외부 데이터* 의 framework 차이에서도 보임. WebShop 은 retrieval-shopping, GAIA 는 multi-tool 연구 — 두 도메인 모두 "leaner agent (LLM 호출 적음, rule heavy) 가 iteration-heavy 를 dominate" 의 패턴.

**Caveats.**
- 관찰적 (observational), 인과적 (causal) 아님. Different agents, not same agent at varying B. WebShop 의 controlled sweep 이 인과적 backbone.
- HAL 은 GAIA Level 1, 본 paper 의 architecture comparison 은 WebShop. 두 환경 사이 의 직접 transfer 는 future work.

**Falsifies / corroborates.**
- Heritage ⑧ — multi-tool 환경에서도 LLM 의 "I already know" 인식 실패 추론.

**데이터 위치.** `runs/hal_leaderboard/` (preserved from prior framework). 재현: `uv run python scripts/sanity_hal_leaderboard.py`.

---

## 누적 결론 (2026-04-26)

새 framework (B = env step, no fallback) 안에서 6 개 finding 누적:

> **WebShop 위에서 *agent architecture 의 차이* 가 *budget B 의 차이* 보다 cost-of-pass 를 압도적으로 결정한다.**
>
> *Vanilla LLM-driven agent (모든 env step 마다 LLM 호출) 는 같은 budget 에서 **rule-based agent (0 LLM 호출) 보다도 못함** (paired sign-test p = 4.6 × 10⁻¹⁶).*
>
> *최선의 architecture 는 **LLM 의 역할을 search query 생성 한 번에 한정 + 결정론적 rule 로 나머지 navigation + 결정론적 매처로 옵션 click**: HybridOptionAware 가 strict 50 % 성공, cost-of-pass(strict) = 356 tokens.*
>
> *HAL GAIA 리더보드의 32 agent 비교에서도 같은 패턴 — leaner framework 가 iteration-heavy 를 wholesale Pareto-dominate.*

이 결론은 **paper Section 5 (results)** 와 **Section 7 (discussion)** 의 backbone 임. Heritage ⑧ 의 multi-step + multi-architecture 발현이고, ⑪ ⑮ 는 새 framework 에서도 refute.

paper 의 운영 규칙 (preliminary):

> **"LLM 의 역할을 retrieval call 한 번에 bound 하라; 나머지 모든 navigation·matching·stopping 을 결정론적 정책으로."**

이전 framework 의 운영 규칙 ("LLM 이 retrieval call 을 재발행 못하게 하라") 의 *strengthening*: 첫 retrieval call 도 *전체 architecture 를 LLM-driven 으로 만들지 말고* hybrid 로 둬야 한다.
