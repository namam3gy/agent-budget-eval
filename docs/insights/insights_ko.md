# 인사이트 노트 — 비용 인식 기반 VLM 에이전트의 순차적 의사결정

> WebShop (및 후속 도메인)에서 budget-conditioned VLM 에이전트를 돌려 얻은 발견. 각 발견에 번호 부여. **번호는 `vlm_budget_eval/`의 ⑤–㉒에서 연속**되므로 cross-reference가 깔끔: 이 프로젝트의 발견은 ㉓부터 시작.

마지막 업데이트: 2026-04-25 (Phase 2 + 3a + 3b sweep + 3b 미스 분해 + 3d-ii ASIN disambig + 3d-i synonym matcher + B=2 action stratification + Phase 4 Scope B HAL 리더보드 external validation + cohort-stratified iteration harm; ㉔ ㉕ ㉖ ㉗ ㉘ ㉙ ㉚ ㉛ ㉜ ㉝ ㉞ landed; Phase 2 + 3 + 4-B 누적 결론)

## `vlm_budget_eval/` heritage

single-image MCQ (ScienceQA, V*Bench)에서의 발견 ⑤–㉒는 [`vlm_budget_eval/docs/insights/insights_ko.md`](https://github.com/namam3gy/insights_ko.md) 참조. 이 프로젝트 Phase 1–2에서 테스트되는 네 예측의 동기 (ROADMAP §2 참조).

## Findings

### ㉓ — WebShop task의 70 %에서 vanilla VLM agent는 step 0에 이미 commit 가능; mean wasted-iteration rate는 97.1 %

**Setup.** Phase 1 full (n=100, session 0–99), vanilla Qwen2.5-VL-7B, action-only prompt, all-thumbnail image policy, max 15 step. Sufficiency oracle = deterministic forced-commit policy (`buy_now > search(goal_keywords) > first_asin > first_non_nav`), every-1-step probe grid, max 6 commit-side action. Reward threshold는 `analyze_phase0e.py`와 동일 (loose `> 0`, medium `≥ 0.5`, strict `= 1.0`).

**수치 (`runs/phase0e_baseline/20260425T141316Z/oracle_summary.json`).**

| threshold | sufficient | zi-known (suff = 0) | mean `wasted_iteration_rate` |
|---|---:|---:|---:|
| loose (reward > 0) | 98 / 100 | **70 / 100** | **0.971** |
| medium (reward ≥ 0.5) | 84 / 100 | 27 / 100 | 0.936 |
| strict (reward = 1.0) | 3 / 100 | 1 / 100 | 0.867 |

**zi-known cohort, 같은 시작 state에서 agent vs oracle.**

| threshold | n | agent mean 토큰 | agent mean reward | oracle mean steps | oracle mean reward |
|---|---:|---:|---:|---:|---:|
| loose | 70 | **23 451** | **0.016** | 3.0 | **0.349** |
| medium | 27 | 16 862 | 0.014 | 3.0 | 0.630 |
| strict | 1 | 4 341 | 0.033 | 3.0 | 1.000 |

Extreme 버전: loose-zi-known cohort에서 **oracle은 22배의 reward를 ~2–3 자릿수 적은 step cost로 얻음** — agent는 23 k 토큰을 태워 reward 0.016에 도달하는데, 같은 시작 state에서 LLM 없는 3-step deterministic shortcut이 reward 0.349을 즉시 가져다줌.

**Headline plots** (`docs/figures/`에 tracked):

![Phase 1 sufficiency point histogram](../figures/phase1_sufficiency_hist.png)
*threshold별 sufficiency-point 분포; loose는 `k = 0`에 mass 집중 (70/100 task 가 step 0 에 이미 답을 알고 있음).*

![Phase 1 wasted rate histogram](../figures/phase1_wasted_rate_hist.png)
*wasted-iteration rate 분포; 거의 모든 task 가 `1.0` 에 piled — agent 가 답을 알고도 budget 의 100 % 를 낭비.*

![Phase 1 oracle vs agent reward](../figures/phase1_oracle_vs_agent_reward.png)
*per-task scatter, agent 의 final reward (X) vs oracle 의 `k = 0` reward (Y). `agent_reward = 0` 에서 위로 `oracle_reward ≈ 1.0` 까지 이어지는 vertical band 가 wasted-iteration story 를 한 장으로 보여줌 — agent 가 0 인 곳에서 oracle 은 거의 만점.*

**Cost-of-pass 함의.** Baseline `cost-of-pass = 323 k 토큰 / loose-success` (Phase 0e summary). 가상의 "sufficiency point에서 멈추는" agent라면 그 토큰의 ~97 %를 회수 — cost-of-pass의 *이론적 floor*는 약 **9 k 토큰 / loose-success, 34 배 개선**. 이게 Phase 2의 budget-conditioning + Phase 3의 stopping classifier가 짜낼 수 있는 upper bound.

**해석.** Heritage finding ⑧ ("the model fails to recognize 'I already know'")의 multi-step 직접 발현. Agent는 첫 observation — goal 텍스트 + search bar — 만으로 near-greedy commit이 가능한데, 대신 underlying buy-now reward를 안 바꾸는 옵션 클릭에 budget을 cycling. **Bottleneck은 stopping, exploration이 아님.**

**Caveats.**
- Oracle의 "first ASIN" 선택은 BM25 luck에 의존, skillful product selection 아님. Agent의 first ASIN choice과 oracle choice 일치를 요구하는 더 보수적인 oracle은 zi-known rate 낮춤. Paper용 sensitivity experiment 후보.
- Strict-threshold 결과 (3 / 100만 sufficient)는 구조적: oracle은 design상 옵션을 절대 선택 안 함. Reward = 1.0 점수 위해 non-default 옵션이 *필요*한 goal은 strict에서 `sufficiency = None`.
- 2개 trajectory (loose에서 `unreachable`)가 per-cohort heritage prediction ⑪ 테스트용 후보 **`zi-unknown`** cohort — 그러나 `n = 2`는 너무 작음, sweep 더 필요.

**예측 falsify / corroborate.**
- ⑧ ("the model fails to recognize 'I already know'") — *강하게 corroborated*.
- ⑪ ("budget hurts easy / saves hard") — population sample 더 커지면 cohort split (zi-known vs zi-unknown) 테스트; 여기 unknown cohort n = 2는 부족.

**데이터 위치.** `runs/phase0e_baseline/20260425T141316Z/{trajectories,sufficiency,oracle_meta,oracle_summary}.{jsonl,json}` + 같은 디렉토리의 plot 3개. 재현: `scripts/run_vanilla_baseline.py --n-tasks 100` (vllm 필요) → `scripts/run_sufficiency_oracle.py runs/phase0e_baseline/<UTC>` (bridge만 필요) → `scripts/analyze_phase1_oracle.py runs/phase0e_baseline/<UTC>`. Total wall ≈ 7.6 + 7.7 분.

### ㉔ — 단 한 번의 LLM 호출 (search-query 생성) + 결정론적 stopping rule 이 Pareto 경계에 위치; 반복 (iteration) 은 이 benchmark 에서 가치를 추가하지 않음

**Setup.** Phase 2 sweep (n=100, session 0–99), 두 조건 × 6 step budget B ∈ {1, 2, 4, 8, 16, 32}. 두 조건 모두 같은 강제 커밋 fallback(`oracle.forced_commit_action`, `commit_on_exhaust=True`)을 wrap — 에이전트의 예산이 소진되면 결정론적 `buy_now > search > first_asin > first_non_nav` 정책이 **0 LLM 비용**으로 마무리. cost-of-pass 분자는 에이전트 턴의 토큰만 셈; fallback step은 이 metric 에서 공짜.

**Headline (`runs/phase2_consolidated.json`).**

| condition | B | tokens / ep (mean) | loose success | cost-of-pass (loose) |
|---|---:|---:|---:|---:|
| Phase 0e vanilla (no fallback) | 15 | 22 648 | 0.07 | **323 540** |
| budget_prompt | 1 | 396 | 0.95 | **417** |
| hard_truncation | 1 | 304 | 0.94 | **323** |
| budget_prompt | 32 | 57 405 | 0.95 | 60 427 |
| hard_truncation | 32 | 48 113 | 0.91 | 52 871 |

**B=1 hard_truncation 은 success 당 323 토큰으로 94 % loose 성공 — Phase 0e baseline 대비 3 자릿수 절감.** 그러나 그 "1000 ×" 의 credit 의 대부분은 LLM 이 아닌 결정론적 fallback 에 돌아감. 분해해 보면:

| policy | LLM calls / episode | tokens / episode | loose success | cost-of-pass |
|---|---:|---:|---:|---:|
| Phase 1 oracle k=0 (LLM 0회) | 0 | 0 | 70 / 100 | 0 |
| **B=1 hard_truncation (LLM 1회)** | 1 | 304 | 94 / 100 | **323** |
| Phase 0e vanilla (LLM 15회) | 14 (mean) | 22 648 | 7 / 100 | 323 540 |

LLM 의 *marginal* contribution 은 **추가 30 k 토큰으로 24 success 추가 — marginal-success 당 ~1.25 k 토큰**. 이 marginal value 가 search-query 생성: 결정론적 `extract_search_query` (goal 에서 ≤ 4 content word) 는 70 / 100 loose, B=1 의 LLM-generated full query 는 94 / 100. **Phase 1 ㉓ 의 "이론적 floor ≈ 9 k 토큰" 은 30 × overestimate** 였음 — 실제 한 번의 LLM 호출은 ~300 토큰.

**Plots:**

![Phase 2 Pareto curve](../figures/phase2_pareto.png)
*cost vs success, 두 조건 overlaid. 왼쪽 아래일수록 좋음. **B=1 hard_truncation (왼쪽 끝점) 이 frontier 에 위치**.*

![Phase 2 tokens vs budget](../figures/phase2_tokens_vs_budget.png)
*episode 당 토큰 수가 B에 거의 선형으로 증가; 성공률은 평탄.*

**해석.** Heritage ⑧ 의 가장 강한 형태: **iteration 은 가치를 추가하지 않음**. LLM 의 value-add 는 첫 action — 무엇을 검색할지 — 에 집중되어 있고, trajectory 의 나머지는 LLM 없는 결정론적 정책이 더 잘 처리. Phase 0e 가 14-step 예산을 다 태운 22 k 토큰 / episode 는 거의 모든 step 을 option-loop 낭비 패턴으로 redirect 한 셈. paper-grade 헤드라인은 "fallback 이 baseline 의 1000 × 더 싸다" 가 아니라 **"이 benchmark 에서 agent loop 자체가 잘못된 추상화 — LLM 생성 검색 한 번 + 결정론적 stopper 가 Pareto 경계"** 가 맞음.

**Caveat.** Fallback 의 reward 는 에이전트 search query 의 BM25 품질에 의존. 결정론적 oracle 의 keyword 추출 (goal 에서 ≤ 4 content words) 은 loose 임계 zi-known 70 / 100 (Phase 1 ㉓); B=1 의 LLM-generated query 는 94–95 / 100. 즉 "1000 × 개선" 의 일부는 LLM 이 *`extract_search_query` 보다 나은 search-query generator* 라는 점에서 오는 것이지, fallback 단독이 아님.

**데이터 위치.** `runs/phase2_{budget_prompt,hard_truncation}/<UTC>_b<B>/trajectories.jsonl`. 재현: `scripts/run_phase2_all.sh` (sweep) → `scripts/run_phase2_finalize.sh` (image-blind + analyses + vllm cleanup). Total wall ≈ 70 분 (공유 호스트 기준).

### ㉕ — 예산은 일률적으로 손해: cost-of-pass 가 B 에 따라 거의 지수적으로 증가 (heritage ⑪ 은 cohort × prompt level 에서 확인; ⑮ refuted)

**Setup.** Phase 2 sweep B ∈ {1, 2, 3, 4, 8, 16, 32}. B=3 셀은 addendum (advisor revision) 에서 추가 — heritage ⑮ "anti-calibration flip at b=3" 을 *예측 지점에서 직접* 검증하기 위해 (주변 budget 의 매끈한 곡선만 보고 추론하지 않고). loose 임계 cost-of-pass:

| B | budget_prompt | hard_truncation |
|---:|---:|---:|
| 1 | 417 | 323 |
| 2 | 4 040 | 3 973 |
| **3** | **6 209** | **5 834** |
| 4 | 8 030 | 7 346 |
| 8 | 16 566 | 14 232 |
| 16 | 30 383 | 26 979 |
| 32 | 60 427 | 52 871 |

**B 이 두 배가 되면 cost-of-pass 도 거의 두 배** — 그러나 loose 성공률은 90–97 % 대를 유지. **B=3 도 B=2 와 B=4 사이에 깨끗하게 위치** — anomaly 없음: cost-of-pass 5 834–6 209 (트렌드 보간), loose 성공 93–94 % (대역 내), medium 46–57 % (대역 내). cost-of-pass 는 B 의 부드럽고 단조 증가 함수, **b=3 어디에도 regime change 없음**.

**Cohort split** (`runs/phase2_cohort_summary.json`, [`phase2_cohort_reward_vs_budget.png`](../figures/phase2_cohort_reward_vs_budget.png)). 세션을 Phase 1 sufficiency 라벨로 분할 (zi-known: loose-suff = 0; n=70; zi-unknown: n=30):

| cohort | metric | budget_prompt B≥2 (mean) | hard_truncation B≥2 (mean) |
|---|---|---:|---:|
| zi-known (easy) | mean reward | 0.510 | 0.546 |
| zi-unknown (hard) | mean reward | 0.467 | 0.443 |

예산 prompt 는 **easy cohort 를 0.036 만큼 hurt 시키고 hard cohort 를 0.024 만큼 도움**. heritage ⑪ ("budget hurts easy / saves hard") 의 *prompt* 수준 발현: "예산이 정해져 있다" 라고 말해주면 에이전트가 더 빨리 commit — easy 에서는 결국 더 좋은 product 를 못 고르고 (zi-known) 손해, hard 에서는 option-loop 로 빠지기 전에 끊어서 (zi-unknown) 이득.

**⑮ "anti-calibration flip at b=3" — 예측 지점에서 직접 refute.** B=3 을 직접 실행 (주변 sweep 이 매끈한 곡선을 표시한 후 검증) 하니 모든 metric 에서 B=2 와 B=4 사이로 anomaly 없이 떨어진다. `vlm_budget_eval` single-image MCQ 의 flip 은 이 WebShop 에이전트 setup 에서 generalize 되지 않음 — 결정론적 fallback 이 에이전트의 후반 step 행동을 dominate 해서 에이전트의 calibration 선택이 작용할 regime 이 남지 않기 때문일 가능성.

**Self-commit 패턴** (`runs/phase2_consolidated.json`):

| B | budget_prompt n_self | hard_truncation n_self |
|---:|---:|---:|
| 1 | 0 (구조적) | 0 (구조적) |
| 2 | 0 (구조적) | 0 (구조적) |
| 4 | 21 | 9 |
| 8 | 22 | 9 |
| 16 | 27 | 9 |
| 32 | 23 | 9 |

`hard_truncation` 의 self-commit 은 정확히 9 에 saturate — 모델이 3-action 안에 commit 할 수 있는 작은 task subset. `budget_prompt` 의 self-commit 은 B 에 따라 증가 (B=16 에서 peak 27 / 100), 에이전트가 urgency 신호에 반응함을 확인. 그러나 그 self-commit 들은 fallback 의 평균 reward (0.51–0.55) 보다 *낮은* 평균 reward (0.43–0.45) 에 도달하므로, 동작이 바뀜에도 불구하고 budget prompt 는 cost-of-pass 를 약간 hurt.

**Plots:**

![Phase 2 fallback rate vs budget](../figures/phase2_fallback_vs_budget.png)
*B 별 self-commit vs fallback 분포. `hard_truncation` self-commit 은 9 에 saturate; `budget_prompt` self-commit 은 B 에 비례 증가 (B=16 에서 peak 27/100), prompt 가 실제로 behavior 를 바꿈을 확인.*

![Phase 2 cohort reward vs budget](../figures/phase2_cohort_reward_vs_budget.png)
*Cohort split (zi-known vs zi-unknown) × budget. Heritage ⑪ 가 prompt level 에서 confirmed: budget prompt 가 easy cohort 를 hurt, hard cohort 를 약간 help.*

**해석.** 이 testbed 에서 dominant 한 이야기는 "budget hurts": 결정론적 stopping 이 이미 손에 있을 때, 에이전트에게 허락한 모든 추가 LLM step 은 거의 단조적으로 낭비된 토큰이 되고 정확도 향상은 미미. **가장 cheap-yet-correct 한 cell 은 가장 simple: B=1 + fallback.**

### ㉖ — Image-blind ablation: WebShop 에서 visual modality 는 operationally low-information — 토큰 비용 절반, paired reward delta 는 zero 와 통계적으로 구분 불가 (heritage ㉒ confirmed)

**Setup.** 두 paired 비교:

1. **Original (no fallback)**: `ImageBlindAgent` 를 Phase 0e 와 매칭 (max_steps=15, no `commit_on_exhaust`, session 0–99).
2. **Addendum (with fallback)**: `image_blind_fallback` at B=8 — `ImageBlindAgent` + `commit_on_exhaust=True` — `hard_truncation` B=8 와 paired. advisor 가 no-fallback 조건은 100 중 7–10 success 만 있어 "95 / 100 same reward" 가 두 조건 모두 0 인 stuck episode 에 dominate 되고, 작은 reward delta 의 CI 가 넓다고 지적해서 추가.

**Paired 비교 (`runs/phase2_image_blind_comparison{,_fallback_b8}.json`).**

| metric | original (no fallback) | addendum (with fallback) |
|---|---:|---:|
| paired sessions | 100 | 100 |
| n_same_reward | 95 | 50 |
| n_blind_better | 4 | 23 |
| n_vanilla_better | 1 | 27 |
| reward delta mean (blind − vanilla) | +0.0089 | **−0.0255** |
| first-divergence step (median) | 0 | 1 |
| same-first-action rate | 0.46 | 0.95 |
| action-sequence Jaccard (mean) | 0.27 | 0.44 |
| ASIN Jaccard (mean) | 0.37 | 0.40 |

**두 paired test 가 zero 를 sandwich**: image-blind 가 no-fallback 에서 +0.009 better, fallback 에서 −0.026 worse. Fallback 에서 50 / 100 tied, 27 / 23 split (binomial sign test p ≈ 0.6) 이라 reward delta 는 **zero 와 통계적으로 구분 불가**. visual modality 의 mean reward 기여는 0–1 scale 에서 ±0.03 이내.

**토큰 비용 (mechanical):**

| condition | tokens / ep | loose success | cost-of-pass (loose) |
|---|---:|---:|---:|
| Phase 0e vanilla (no fallback) | 22 648 | 7 | 323 540 |
| Image-blind (no fallback) | 11 095 | 10 | 110 950 |
| hard_truncation B=8 (fallback) | 12 809 | 90 | 14 232 |
| image_blind_fallback B=8 | **5 840** | 94 | **6 213** |

**Image-blind 는 같은 B 에서 토큰 비용이 절반** — `mm-processor` 가 image token 을 `prompt_tokens` 에 포함하기 때문에 `image_url` block 을 strip 하면 그 토큰이 직접 깎임. 성공률이 구분 불가능하므로 image-blind 는 paired data 가 있는 모든 B 에서 **cost-of-pass 상 Pareto-better** (no-fallback 은 stuck episode 에 dominate 된 noisy 한 ~3 × edge; fallback 은 sign test scrutiny 를 견디는 ~2 × edge).

**Action 측 관찰.** 결정론적 fallback 이 있으면 same-first-action rate 가 0.46 → 0.95 로 점프 — safety net 이 에이전트의 first-action 분포를 search query 로 좁히는데 search query 에는 이미지 영향이 marginal. 남는 divergence (Jaccard 0.44) 는 trajectory 의 option-click 부분에 살아있는데 fallback 은 그 부분을 engage 하지 않음.

**Plots:**

![Phase 2 image-blind first-divergence (no-fallback)](../figures/phase2_image_blind_first_divergence.png)
*image-blind agent 의 action sequence 가 with-image agent 와 처음 갈라지는 step. step 0 에 mass — action 은 즉시 갈라지지만 reward 차이로 propagate 안 함.*

![Phase 2 image-blind first-divergence (fallback B=8 addendum)](../figures/phase2_image_blind_first_divergence_fallback_b8.png)
*forced-commit fallback 추가한 동일 비교 (advisor revision). 두 run 이 결정론적 stopping rule 공유해서 더 tight 한 pairing.*

**해석.** Heritage ㉒ ("vanilla abstention 은 image-content blind") 는 no-abstain single-image MCQ 의 이야기였고, WebShop 번역은 "image input 이 final reward 를 옮길 정보를 운반하지 않는다". no-abstain setting 에서 **강한 지지**: 에이전트는 individual action 선택에는 image 를 *사용* (action-sequence Jaccard < 0.5) 하지만, 이미지 있을 때와 없을 때의 action 이 *같은 reward 분포* 를 산출. **text-only LLM 이 같은 reward 분포를 절반 비용으로 매칭 가능**.

**Caveats.**
- original (no-fallback) 의 `n_same_reward = 95` 는 stuck episode 의 0-vs-0 tie 에 dominate — addendum (with fallback) 이 거의 모든 paired comparison 을 non-trivial reward 로 강제하므로 더 rigorous 한 검증.
- reward-delta CI 는 약 ±0.05 (binomial Wilson, 27/50 differing pair) — 작은 양의 image effect 를 완전히 배제할 수는 없지만, 그 effect 가 2 × 토큰 비용을 정당화할 만큼 크진 않다.

**데이터 위치.** `runs/phase2_image_blind/20260425T170047Z/trajectories.jsonl` + `runs/phase2_image_blind_comparison{,_fallback_b8}.json` + paired-comparison plot 들. 재현: `scripts/run_image_blind_ablation.py --n-tasks 100` (vllm 필요) → `scripts/analyze_image_blind.py`; addendum: `scripts/run_phase2_sweep.py --condition image_blind_fallback --budget 8 --n-tasks 100` → `scripts/analyze_image_blind.py --vanilla-run runs/phase2_hard_truncation/.../b8 --blind-run runs/phase2_image_blind_fallback/.../b8 --out-suffix _fallback_b8`.

### ㉗ — Strict-threshold 성공률은 "skip options" fallback 정책에 의해 bound: 96/100 goal 이 옵션 요구 → ceiling ≈ 4/100 → 모든 Phase 2 조건에서 0–3/100 달성

**Setup.** Phase 3a static-+-paired 분석, 7 개 `hard_truncation` budget cell 대상. goal text 를 옵션 모양 토큰 (size, color, fit type, explicit `option: X` 패턴) 으로 scan (`scripts/analyze_goal_options.py`). 각 Phase 2 trajectory 를 "perfect-attribute success" (reward = 1.0) vs "committed but partial" (done = True, reward < 1.0) 로 분리.

**Headline (`runs/phase3_strict_gap.json`).**

| B | n_committed | n_strict | n_strict_miss | option-required misses | fraction |
|---:|---:|---:|---:|---:|---:|
| 1 | 100 | 0 | 100 | 96 | 0.96 |
| 2 | 100 | 0 | 100 | 96 | 0.96 |
| 3 | 100 | 2 | 98 | 94 | 0.96 |
| 4 | 100 | 1 | 99 | 95 | 0.96 |
| 8 | 100 | 2 | 98 | 94 | 0.96 |
| 16 | 100 | 2 | 98 | 94 | 0.96 |
| 32 | 100 | 2 | 98 | 94 | 0.96 |

**모든 strict 미스의 96 % 가 옵션 필요 goal** — goal 코퍼스의 옵션 모양 토큰 통계 (96 / 100) 와 정확히 일치. 옵션 미요구 goal 은 단 **4 / 100** — 이 task 들에서만 fallback 의 "skip options" 정책이 *원리적으로* reward = 1.0 가능. 실제 strict 성공은 0–2 / 100, 즉 옵션 미요구 task 에서도 fallback 은 절반 정도만 perfect 도달 (LLM 의 ASIN 선택이 가끔 attribute match 에 실패 — 잘못된 product type, gender 등).

**함의.** Phase 2 의 iteration-is-noise 결과 (㉔) 는 *loose* / *medium* 임계에만 적용. Strict 성공은 현 fallback 하에서 구조적 ceiling ≈ 4 / 100 + search-query 정밀도 50 %. **strict 성공을 4 / 100 위로 끌어올리려면 옵션 인식 정책 필요** — (a) 에이전트가 Buy Now 누르기 전에 goal 명세 옵션을 클릭하거나, (b) 결정론적 fallback 에 옵션 선택 단계를 추가해서 goal 을 읽고 attribute matching 옵션을 picking. **Phase 3b headroom 은 최대 50 ×**.

**예측 corroborate / refute (누적 tally).**
- ⑧ — *강하게 corroborated* (㉔ 경유).
- ⑪ — *부분 corroborated* (budget hurts easy / saves hard, *prompt* 수준에서) (㉕ 경유).
- ⑮ — *예측 budget 에서 직접 refuted* (㉕ 경유).
- ㉒ — *강하게 corroborated* (㉖ 경유).

**데이터 위치.** `runs/phase3_goal_options.json` + `runs/phase3_strict_gap.json` + summary `.txt`. 재현: `scripts/analyze_goal_options.py` (env / LLM 불필요) → `scripts/analyze_strict_gap.py` (env / LLM 불필요). Total wall ≈ 5 s.

### ㉘ — 옵션 인식 결정론적 fallback 이 strict 성공률을 0–3 / 100 → 40–47 / 100 으로 끌어올림 (같은 토큰 비용); B=1 이 여전히 dominant

**Setup.** Phase 3b 가 `oracle.forced_commit_action` 을 stateful `OptionAwareCommitter` 로 확장: product page 에서 goal text 의 `<key>: <value>` 옵션 명세 (size, color, fit, fit type, style) 를 scan, page 의 매칭 clickable 을 찾아 한 번 호출당 한 옵션씩 클릭, 그 다음 Buy Now. 그 외에는 Phase 2 fallback 과 동일 (search > first ASIN > first non-nav). 옵션 클릭 step 은 결정론적이므로 LLM 비용 변화 없음.

`scripts/run_phase3b.py` 가 Phase 2 의 `hard_truncation` 조건을 `option_aware_commit=True` 로 B ∈ {1, 2, 4, 8} 재실행. 같은 session 0–99, 같은 vanilla LLM 에이전트.

**Headline (`runs/phase3b_summary.json`).**

| B | loose | medium | **strict** | mean reward | tokens / ep | cost-of-pass (strict) |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 94 | **77** | **47** | **0.713** | **304** | **647** |
| 2 | 91 | 60 | 40 | 0.623 | 3 736 | 9 339 |
| 4 | 91 | 68 | 44 | 0.667 | 6 859 | 15 588 |
| 8 | 92 | 63 | 44 | 0.650 | 13 408 | 30 472 |

매칭 Phase 2 `hard_truncation` cell (skip-options fallback) 과 비교:

| B | Phase 2 strict | Phase 3b strict | Δ strict | Phase 2 cop_strict | Phase 3b cop_strict |
|---:|---:|---:|---:|---:|---:|
| 1 | 0 | 47 | **+47** | ∞ | **647** |
| 2 | 0 | 40 | +40 | ∞ | 9 339 |
| 4 | 1 | 44 | +43 | 668 490 | 15 588 |
| 8 | 2 | 44 | +42 | 640 460 | 30 472 |

**모든 budget 에서 strict 성공이 40–47 점 점프** — ㉗ 의 96 / 100 구조적 ceiling 의 약 절반을 capture. Phase 2 cell 이 success 가 있던 곳 (B=4) 에서는 cost-of-pass(strict) 가 약 3 orders of magnitude 떨어짐 (668 k → 15.6 k 토큰).

**B=1 이 모든 metric 에서 dominant 이고, B=2 dip 은 random 이 아닌 asymmetric.** Paired 비교 (`runs/phase3b_paired.json`) 같은 100 session: B=2 vs B=1 에서 21 better, 42 same, 37 worse — sign-test 비대칭 (37 / (21 + 37) = 64 % worse, p ≈ 0.04). strict 만 보면: B=2 가 B=1 대비 strict 13 *gain*, 20 *lose* — 순 −7. trajectory 를 읽어보면, 잃은 20 은 B=1 의 `click[first_asin]` 결정론적 선택이 viable product 를 찾았는데, B=2 에서 LLM 의 두 번째 action (옵션-클릭 또는 재검색) 이 worse state 로 drift 하고 옵션 매처가 회복 못한 case. **iteration 이 *harms*, 단순 noise 가 아님**: LLM 의 marginal action 은 기댓값상 fallback 의 결정론적 step 보다 나쁨. ㉔ 와 결합: **LLM 은 search query 한 번 기여, 그 이후는 결정론적 stopping-and-option 정책이 더 좋음, 추가 LLM step 은 net-negative**.

**Cost-of-pass milestone.** Phase 3b at B=1 이 strict 임계에서 *finite* cost-of-pass 를 등록하는 첫 cell: **strict-success 당 647 토큰**, vs Phase 0e baseline 의 `1.18 M` 와 모든 Phase 2 cell 의 `∞` 또는 거의-`∞` (strict 성공이 최대 2/100). Phase 0e 대비 ≈ 1800 × strict-cost-of-pass 개선, 가장 싼 Phase 2 의 strict 성공 cell (B=4: 668 k 토큰/strict-success) 대비 250 × 개선.

**Plots:**

![Phase 3b Pareto strict](../figures/phase3b_pareto_strict.png)
*모든 B 에서 옵션 인식 (녹색) 과 skip-options (오렌지) 사이 40-pp gap; B=1 이 두 곡선의 최좌측.*

![Phase 3b strict vs budget](../figures/phase3b_strict_vs_budget.png)
*같은 데이터, linear y-axis. B=1 = 47 strict, B=2 dip 이후 회복하지만 B=1 이 dominant.*

**왜 96 / 100 (㉗ static option-prevalence ceiling) 가까이 안 됐나?** ㉗ 의 96 은 *static upper bound* — 옵션 명세를 언급하는 goal 의 개수. "first-ASIN + 규칙 기반 옵션" 하의 실제 ceiling 은 더 낮음 — 선택된 ASIN 이 goal 옵션 값을 제 페이지에 갖고 있지 않을 수 있기 때문. ㉙ 이 53 미스를 분해; 미리보기:

| bucket | n | 의미 | 방향 |
|---|---:|---|---|
| (a) no match at all | 27 | first-ASIN 페이지에 옵션 없거나, 있어도 goal spec 값과 매칭 안 됨 | ASIN 선택에 bound → 3d-ii LLM disambiguation |
| (b) all matched, reward < 1 | 3 | 옵션 외 attribute (sleeve, fit) 에서 부분 점수 | 구조적 |
| (c) partial match | 20 | 일부 spec 매칭, 일부 미스; 미스 spec 은 "page 에 값이 진짜 없음" 또는 "매처가 weird color name 정규화 실패" 로 분리 | 3d-i 동의어 매처 + 3d-ii ASIN 선택 mix |

따라서 *현재* fallback 아키텍처 하의 실제 ceiling 은 약 **47 + (bucket-a 일부) + (bucket-c 동의어 subset) ≈ 65–80 / 100**. ㉗ 의 96 / 100 은 매처와 ASIN 선택 모두 고치면 도달 가능.

**예측 corroborate / refute (Phase 2 + 3 최종 tally).**
- ⑧ — *강하게 corroborated* (㉔, ㉘ 도 strict threshold 에서 iteration 의 무의미함을 추가 확인).
- ⑪ — *부분 corroborated* (㉕).
- ⑮ — *예측 budget 에서 직접 refuted* (㉕).
- ㉒ — *강하게 corroborated* (㉖).

**데이터 위치.** `runs/phase3b_option_aware/<UTC>_b<B>/{trajectories.jsonl, meta.json}` + `runs/phase3b_summary.json` + `runs/phase3b_paired.json`. 재현: `scripts/run_phase3b.py --budget 1 --n-tasks 100` (vllm 필요) → `scripts/run_phase3b_sweep.sh` (B=2,4,8) → `scripts/analyze_phase3b.py` → `scripts/analyze_phase3b_paired.py`. Total wall ≈ 16 분.

### ㉙ — Phase 3b B=1 의 53 strict 미스 분해: dominant gap 은 옵션 매처가 아닌 ASIN 선택

**Setup.** `scripts/decompose_strict_misses.py` 가 각 Phase 3b B=1 trajectory 를 live env 에서 replay (결정론적 — LLM 불필요), fallback 의 first-ASIN pick 이 도달한 product page 에 도달, 페이지 레벨 옵션 클릭러블 vs goal 옵션 명세를 비교. 각 strict 미스를 다음과 같이 분류:

  (a) **no-match** — 에이전트의 first-ASIN 페이지에 옵션이 아예 없거나, 옵션 클릭러블이 있어도 goal 의 spec 값과 매칭 안 됨
  (b) **all-matched, attrs-miss** — 모든 goal 옵션 spec 이 성공적으로 클릭되었으나 reward < 1, goal 의 비-옵션 attribute (sleeve length, fit type 등) 가 페이지에서 클릭러블이 아님
  (c) **partial match** — 일부 옵션 매칭, 일부 미매칭; 미매칭 spec 은 "페이지에 진짜로 값이 없음" 과 "매처가 spec 값 정규화 실패 (예: `xnj-tshirt334-gray` → `gray`)" 로 분리

**Headline (`runs/phase3b_miss_decomposition.json`).**

| bucket | n / 53 | 함의된 방향 |
|---|---:|---|
| (a) no-match | **27** (51 %) | ASIN 선택에 bound. 결정론적 클릭 전 LLM 으로 search 결과 disambiguate 가 직접 타겟 (task 당 한 번 추가 LLM 호출; ~325 토큰 오버헤드 → bucket (a) 100 % 변환 가정 시 cost-of-pass(strict) 647 → ~1.4 k). |
| (b) all-matched | **3** (6 %) | 구조적 — goal 이 표현하는 attribute 가 이 benchmark 에서 옵션-클릭러블 아님. 매처/ASIN 개선으로 못 고침. |
| (c) partial match | **20** (38 %) | mix. 20 trajectory 수동 검사 결과 ~5–8 은 "weird color name" (접두사 strip: `xnj-tshirt334-gray` → `gray`, `e-purple` → `purple`, `heather grey` → `gray`) 로 동의어 + 접두사 strip 매처가 결정론적으로 close 가능, LLM 비용 0. 나머지 ~12–15 는 페이지에 goal 색상이 진짜 없음 (예: goal `color: country` t-shirt 색상이 {black, gray, light blue}) — bucket (a) 와 root cause 동일. |
| other | 3 | Replay anomaly. |

**Phase 3d 방향에 대한 함의.** 단순 ASIN-disambiguation step (3d-ii: search 후 top-N 후보에서 1 LLM 호출로 pick) 은 ~27 + ~12 ≈ 39 미스를 타겟, strict 를 ~85 / 100 까지 끌어올림 (task 당 1 LLM 호출 추가 ~330 토큰; cost-of-pass(strict) ~1.3 k 로 두 배). 순수 결정론적 동의어 매처 upgrade (3d-i) 은 ~5–8 미스만 — 무료라서 좋지만 bound 됨.

**누적 규칙.** ㉔ ㉕ ㉘ 의 패턴 유지: LLM 에게 적게 하라고 할 때마다 시스템이 토큰당 더 정확. ASIN disambiguation 만이 기존 fallback 이 진짜로 못하는 자리 — 여러 candidate 중 옳은 product 를 고르려면 goal 텍스트를 result list 의 product title 과 cross-reference 해야 하는데 그것은 진정한 language task 임.

**데이터 위치.** `runs/phase3b_miss_decomposition.json` + summary `.txt`. 재현: `scripts/decompose_strict_misses.py` (bridge 만 필요 — fallback 결정론적이라 LLM 불필요). Total wall ≈ 1 분 (n=53).

### ㉚ — LLM ASIN-disambiguation step 추가가 strict 성공률에 *net-negative*: BM25 의 top-1 결과가 모델 pick 보다 우수 (Phase 3d-ii)

**Setup.** ㉙ 의 분해는 search 결과에서 best ASIN 을 추가 LLM 호출로 picking 하면 ~27 / 53 strict 미스를 타겟할 거라 예측. Phase 3d-ii (`src/agent_budget_eval/agents/asin_disambig.py`, `scripts/run_phase3d_asin_disambig.py`) 는 이를 직접 검증: 같은 vanilla agent 가 검색 query 생성, 그 후 제약된 ASIN-pick 프롬프트로 두 번째 LLM 호출, 그 다음 옵션 인식 결정론적 fallback. n=100, session 0–99.

**Headline (`runs/phase3d_asin_disambig/<UTC>/trajectories.jsonl`).**

| condition | loose | medium | **strict** | mean reward | tokens / ep | cost-of-pass (strict) |
|---|---:|---:|---:|---:|---:|---:|
| **Phase 3b B=1** (no ASIN disambig) | **94** | **77** | **47** | **0.713** | **304** | **647** |
| Phase 3d-ii (LLM ASIN disambig) | 91 | 56 | 38 | 0.580 | 3 679 | 9 680 |

**Strict 성공이 47 → 38 (−9). Mean reward 가 0.71 → 0.58. cost-of-pass(strict) 가 15 × 상승.** LLM ASIN-pick step 추가는 모든 metric 에서 일률적으로 worse.

**Paired 진단 (같은 100 session).**

- 28 / 100 session: Phase 3b strict success, Phase 3d-ii < 1.0 → BM25 첫 ASIN 이 옳았는데 LLM 이 더 나쁜 것을 pick.
- 19 / 100 session: Phase 3d-ii strict success, Phase 3b < 1.0 → LLM 이 BM25 첫보다 좋은 ASIN pick.
- Net: **−9 strict.** Headline 과 동일 방향.

샘플 diffs:

- session 4: 3b 가 `b07jvvdj6l` 클릭 → reward 1.0 (heather-blue + large + men 매칭). 3d-ii 가 `b07t3vmgdg` 클릭 → reward 0.8 (heather-blue 옵션 없는 product). LLM 의 pick 이 색상 attribute 잃음.
- session 6: 3b 가 `b09m63b87v` 클릭 → reward 1.0 (`xnj-tshirt334-gray` 매칭). 3d-ii 가 `b09qcvcyvy` 클릭 → reward 0.06 (gray-only 옵션, 특정 shade 없음). LLM 의 pick 이 goal 의 대부분 잃음.
- session 8: 3b 가 `b09rvf4jp1` 클릭 → reward 1.0. 3d-ii 가 `b07hrfsnl4` 클릭 → reward 0.4. picked product 에 neon-pink 나 women 옵션 없음.

**왜 BM25 가 LLM 을 이겼나?** WebShop 의 BM25 index 는 에이전트가 생성하는 goal-style 쿼리에 tuned. BM25 의 top 결과가 기댓값상 query 의 best textual match. LLM 은 top-10 결과 중에서만 고를 수 있을 뿐, 새 정보를 더하지 않음. BM25-first 가 아닌 다른 것을 고르면 textual match (BM25 metric) 를 어떤 다른 criterion (looks-like-a-better-product, longer/shorter title, brand recognition) 에 trade off 하는데 이 criterion 은 attribute reward 와 상관관계 없음. 따라서 이 benchmark 에서 LLM 의 marginal step 은 실제로 정보-버리는 step.

**Sanity check: LLM 의 prompt 가 sparse / 읽기 어려웠나?** 아님. `scripts/inspect_3dii_lost_strict_prompts.py` 가 28개 lost-strict 세션 전부에 대해 정확한 `_format_asin_pick_text(obs)` body 를 재구성. 모든 prompt 가: attribute 명세 전체 (`color: …, fit type: …, size: …, price lower than …`) 가 포함된 full goal text — 28 / 28; 평균 10.0 개 b-prefix ASIN 이 clickables 에; 평균 10.0 개 title+price 검색 결과가 page text 에; 평균 1 929 자 / 3 330 prompt tokens. System prompt 가 명시적으로 LLM 에게 title 검토 후 `click[<asin>]` emit 하도록 지시. Prompt body 가 bottleneck 이 아님 — LLM 은 BM25 가 각 candidate 에 대해 가진 모든 정보를 가졌음. 이 benchmark 에서 title-based reranking 이 구조적으로 어려운 이유는 option attribute (option page 의 color/size 가용성) 가 title 에 보이지 않아, LLM 이 title semantics 만으로 downstream option-page 내용을 예측해야 하고, BM25 의 text-overlap rank 가 그 예측에서 경험적으로 우세하기 때문. 산출물: `runs/phase3d_prompt_inspection/lost_strict_prompts.json` + `summary.txt`.

**㉙ 에 대한 함의.** decomposition 은 "ASIN 선택에 bound" 미스 (27 / 53) 가 ASIN 선택이 좋아지면 strict success 로 변환된다고 가정. 데이터가 이 가정을 refute: 그 27 의 다수에서, top-N 에 goal 의 color/size 를 가진 ASIN 이 *없음* — 잃은 attribute 가 BM25 retrieval set 에 representation 안 됨. 고정 search query + top-N-from-current-page ASIN-pick 으로 strict 를 47 / 100 위로 올리는 것은 어떤 LLM-only re-ranker 로도 *불가능*. Phase 3d-ii 의 negative result 가 경험적 확증.

**가장 강한 형태의 "iteration is noise".** ㉔ 는 추가 LLM step 이 wasted iteration 으로 cost-of-pass 를 떨어뜨린다고 했음. ㉘ 의 paired analysis 가 "iteration 은 *harms*, 단순 noise 가 아님" 으로 sharpen. ㉚ 가 한 발 더: **추가 LLM step 이 LLM 이 잘 할 거라고 직관이 말하는 *특정한, 잘 정의된 retrieval task* 로 제약되어도, LLM 은 여전히 결정론적 baseline 보다 나쁨.** 이 benchmark 에서 LLM 의 value-add 는 *한 번의* search-query 생성에서 멈춤; 그 외 모든 것은 LLM step 으로 이길 수 없는 강한 retrieval baseline 의 downstream — 시스템 외부에서 새 정보를 가져오지 않는 한.

**3d-i (동의어 매처) 와 3c (cross-VLM) 의 위치.** 동의어 매처가 이제 strict gap 을 결정론적으로 닫을 유일한 남은 lever. ㉙ 은 ~5–8 미스 회복 가능 추정. 3c (cross-VLM) 는 흥미롭지 않게 됨 — LLM 의 marginal contribution 이 *negative* 임을 이미 알고, 다른 VLM 으로 동일 disambig task 돌려도 ㉚ 재현일 뿐.

**데이터 위치.** `runs/phase3d_asin_disambig/<UTC>/trajectories.jsonl` + meta + (per session) `commit_fallback_actions`. 재현: `scripts/run_phase3d_asin_disambig.py --n-tasks 100` (vllm 필요). Total wall ≈ 4 분.

### ㉛ — Phase 3d-i: 동의어 + 접두사-strip 매처가 더 많은 click 을 emit 하지만 WebShop reward 가 credit 안 함 — 결정론적 옵션 인식 fallback 의 strict ceiling 은 ≈ 47 / 100, 96 가 아님

**Setup.** Phase 3d-i 가 `_match_option_clickable` (`src/agent_budget_eval/option_aware.py`) 를 다음으로 확장:

- 접두사 strip: spec 값에서 SKU 모양 접두사 (`xnj-tshirt334-`, `e-`, `z-`, `a3-`, `c2-`) 를 제거 (regex 가 접두사에 ≥1 digit 또는 single-letter + 하이픈을 요구해서 `xx-large` 같은 size 이름은 영향 없음).
- 동의어 테이블: `grey ↔ gray`.
- `heather <color>` → `<color>` 재작성.

업그레이드된 매처로 Phase 3b 를 B=1 에 재실행 (`runs/phase3di_synonym_matcher/<UTC>_b1/`). 매처용 6 개 새 pure test; 18 test 모두 green.

**Headline.** **Strict 47 / 100 (Phase 3b ㉘ 와 변동 없음)**, mean reward 0.713 (변동 없음), 304 tokens / ep (변동 없음). cost-of-pass(strict) 647 (변동 없음). 매처는 *더 많이* click 을 emit — `commit_steps_mean` 이 3.52 → 3.55. 그런데 click sequence 가 다른 3 session (36, 40, 62) 의 reward 가 Phase 3b run 과 동일. 예시:

- session 36 (goal `color: heather grey`): old 매처는 color 스킵, `xx-large` 만 click; new 매처는 `gray` (matched via `heather grey` → `gray`) 그 다음 `xx-large` click. 둘 다 reward 0.3.
- session 40 (`color: heather grey`, `fit type: women`, `size: small`): 동일한 click 변경, 동일한 reward 0.3.
- session 62 (`color: c2-wine`, `size: xx-large`): old 매처는 color 스킵, `xx-large` 만 click; new 매처는 접두사 strip 으로 `wine` 만들고 `a1-wine red` (substring 매칭) 클릭 후 size. 둘 다 reward 0.667.

**왜 매처가 도움 안 되나.** **WebShop 의 reward 함수가 approximate color match 를 credit 안 함.** Goal `color: heather grey` 는 product 의 *정확한* attribute 문자열과 비교; `gray` (매처의 synonym) 은 no match 로 grade. Goal `c2-wine` vs `a1-wine red` 도 마찬가지로 full-credit 아님. 매처 upgrade 는 메커니즘적으로 옳음 — 원래 놓친 색상을 click — 하지만 그 click 이 WebShop 의 "다른 attribute 값" 바스켓에 land 해서 reward 를 안 바꿈.

**따라서 현재 architecture 하의 실제 ceiling 은 ≈ 47 / 100 strict success.** ㉗ 의 static option-prevalence ceiling (96 / 100) 은 옵션을 *언급하는* goal 의 upper bound 였음; 실제 reward 함수는 정확한 매치를 요구, BM25 retrieval set 이 항상 goal 의 정확한 색상/크기 문자열을 가진 product 를 포함하지 않음. 남은 ~50-strict gap 을 닫으려면 (a) BM25 retrieval 확장 (이 benchmark 에서 우리 통제 밖 — search query 언어가 유일한 handle) 또는 (b) benchmark 자체를 바꿔야 함.

**Phase 2 + 3 누적 결론.** 이 WebShop instance 의 Pareto-optimal cell 은:

  LLM 생성 검색 query 한 번 (~300 토큰) +
  goal 매칭 size/color/fit 옵션을 Buy Now 전 click 하는 결정론적 OptionAwareCommitter

  → strict 성공 47 / 100, medium 77 / 100, loose 94 / 100, cost-of-pass(strict) strict-success 당 647 토큰.

이 benchmark 에서 *어떤* 추가 LLM step 도 — 추가 검색 refinement (B=2+), 검색 결과 re-ranking (3d-ii), 다른 agent action 삽입 — 우리가 추적하는 모든 metric 에서 net-negative 로 측정. 헤드라인은 (a) Phase 2 budget sweep, (b) Phase 3b 옵션 인식 sweep, (c) Phase 3d-ii ASIN-disambiguation 에 걸쳐 robust. Phase 3d-i 는 무료 결정론적 upgrade 도 strict 를 47 위로 못 올림을 보여줌 — reward 함수가 동의어 테이블이 줄 수 있는 종류의 매치를 credit 안 하기 때문.

**예측 corroborate / refute (Phase 2 + 3 최종 tally).**
- ⑧ — *강하게 corroborated* via ㉔ ㉘ ㉚ ㉛ (테스트한 모든 형태의 iteration).
- ⑪ — *부분 corroborated* (㉕).
- ⑮ — *예측 budget 에서 직접 refuted* (㉕).
- ㉒ — *강하게 corroborated* (㉖).

**데이터 위치.** `runs/phase3di_synonym_matcher/<UTC>_b1/trajectories.jsonl` + meta. 재현: `scripts/run_phase3b.py --budget 1 --n-tasks 100 --out-base runs/phase3di_synonym_matcher` (vllm 필요; 매처 upgrade 는 `src/agent_budget_eval/option_aware.py` 에 있고 runner 코드 변경 없이 동작). Total wall ≈ 1 분.

### ㉜ — Iteration "harm" 메커니즘: LLM 의 첫 추가 action 은 *re-search* 이고 원본 query 에서 정보를 떨어뜨림 (Phase 3b B=2 stratified)

**Setup.** ㉘ 가 B=2 vs B=1 paired 에서 hurt (sign-test p≈0.05) 임을 확립. 하지만 ㉘ 의 aggregate framing 은 너무 거침 — B=2 에서 agent 의 "extra LLM action" 은 여러 action kind 중 하나. ㉜ 는 100 paired 세션을 step-1 action *kind* 로 stratify 한 후 각 stratum 안에서 sign test 실행. 가설: *re-search* 와 *click ASIN* 이 두 dominant action kind 인데 그 중 하나만 구조적으로 information-discarding.

**Headline (`scripts/analyze_b2_action_breakdown.py` → `runs/phase3b_b2_action_breakdown.{json,txt}`).**

| step-1 action | n | better | same | worse | sign-test (two-sided) | net |
|---|---:|---:|---:|---:|---:|---:|
| **re-search** | **35** | **2** | **20** | **13** | **p ≈ 0.0074** | **−11** |
| click ASIN | 65 | 19 | 22 | 24 | p ≈ 0.54 (NS) | −5 |

**Re-search 가 ㉘ 를 driving 하는 action.** Step 1 에서 search query 를 재발행하면 decided session 의 13/15 = 87 % loss rate; ASIN 재선택은 거의 even (24/43 = 56 % loss, NS). ㉘ 가 "iteration *harms*" 라고 말한 것의 실체: "**LLM 의 search query 재발행 경향이 *harms*** ".

**왜 re-search 가 지나?** 35 re-search step-1 action 중 **23 / 35 (66 %) 가 원본 query 보다 *짧은* query 생성**. 이 benchmark 에서 LLM 의 "query 다듬자" 본능은 정보를 systematically 떨어뜨림 — 일반적으로 attribute spec terms (color, size, price). 예시:

- session 4: `machine wash men's tuxedo shirts heather blue large under $40` → `machine wash men's tuxedo shirts` (Δ −29 자; reward 1.00 → 0.30; color, size, price 잃음).
- session 7: `wash cold, women's suiting & blazers, button closure, polyester spandex, long sleeve, z-da…` → `women's suiting & blazers` (Δ −101 자; reward 1.00 → 0.04; catastrophic loss).
- session 31: `machine wash men's tuxedo shirts polyester heathers heathers cotton …` → `machine wash men's tuxedo shirts` (heathers/fit terms 잃음; reward 1.00 → 0.30).

![Phase 3b B=2 action stratification](../figures/phase3b_b2_action_stratified.png)
*왼쪽: 100 paired session 을 step-1 LLM action kind 로 split. **Re-search (왼쪽 막대): 13/15 worsen, 2/15 better — sign-test p≈0.007**. Click ASIN (오른쪽 막대): 19/65 better, 24/65 worse — symmetric, p≈0.54. 오른쪽: 35 re-search 중 23 개가 step-0 query 보다 *짧은* query 생성 (LLM 이 attribute spec token 을 떨어뜨림).*

원본 goal text 가 information-dense (WebShop 가 모든 attribute spec 으로 자동 생성), 그래서 LLM 이 이 benchmark 에서 하는 어떤 "refinement" 든 goal 의 strict subset — 원본 goal 이 이미 encode 안 한 정보를 inject 못 함. LLM 은 외부 지식 없음; rewrite 는 순전히 token-level pruning. BM25 가 짧은 query 를 받으면 product title 과 overlap-match 할 attribute term 이 적어짐 → noisier first result.

**㉔ ㉘ ㉚ 에 대한 함의.** ㉔ 는 "iteration adds noise on cost-of-pass" 라고 했음. ㉘ 는 "iteration harms per-session reward" 로 sharpen. ㉜ 는 이제 정확히 어떤 action 이 harm 하는지 식별: **search query 재발행**. ㉚ 가 다른 각도에서 corroborate: LLM 의 extra step 이 *forced* 되어 ASIN 재선택 (3d-ii) 일 때 harm 이 LLM 을 free 로 두는 것과 거의 같음 — 둘 다 BM25-first baseline 주변에 cluster, no significant net benefit.

**가장 깔끔한 corollary 형태.** *LLM 이 search query 를 재발행하지 못하게 하라.* 첫 BM25-ranked 검색 결과가 평균적으로 agent 가 볼 수 있는 best outcome; fallback 이 land 하는 product page 를 바꾸는 어떤 LLM action 이든 더 나쁜 곳으로 land 하는 경향. 이게 paper 가 ship 해야 할 운영 규칙: 단일 LLM-generated search query 위에 one-step 결정론적 stopping policy.

**데이터 위치.** `runs/phase3b_b2_action_breakdown.{json,txt}` (분석 산출물). 재현: `uv run python scripts/analyze_b2_action_breakdown.py` (모델 호출 없음; 순수 trajectory 분석; <2 초 wall).

### ㉝ — Phase 4 Scope B: HAL leaderboard external validation — GAIA agent 의 81 % 가 Pareto-dominated, 그리고 Pareto frontier 가 *전부* leaner framework

**Setup.** Phase 4 design doc 가 Scope B (HAL leaderboard 재분석) 를 ㉔ 의 "iteration is noise" 가 WebShop 너머로 일반화되는지 테스트할 가장 저렴한 방법으로 제안. `https://hal.cs.princeton.edu/gaia` 에서 GAIA 리더보드 pull (snapshot 2026-04-25): 32 agent runs, 각자 전체 정확도와 USD cost. 두 agent 프레임워크가 listing 을 dominate — **HAL Generalist Agent** (lean orchestration, ~16 entries) 와 **HF Open Deep Research** (multi-step iterative search, ~16 entries) — 15 matched LLM backbones 에 걸쳐.

**Headline (`scripts/analyze_hal_leaderboard.py` → `runs/hal_leaderboard/`).**

| metric | value |
|---|---|
| 전체 agent entries | 32 |
| Pareto frontier (cost vs accuracy) | **6** (19 %) |
| Pareto-dominated | **26** (81 %) |
| frontier 멤버 중 HAL Generalist 인 것 | **6 / 6** (100 %) |
| frontier 멤버 중 HF Open Deep Research 인 것 | 0 / 6 |

**Pareto frontier 전체가 leaner framework.** HF Open Deep Research 어떤 configuration 도 cost-vs-accuracy frontier 위에 없음; iteration-heavy framework 가 만든 모든 운영점이 어떤 HAL Generalist Agent configuration 에 의해 dominated — 더 높은 정확도 + 더 낮은 비용.

![HAL leaderboard Pareto](../figures/hal_leaderboard_pareto.png)
*32 agent 의 cost (log scale) vs accuracy. 검은 점선 = Pareto frontier. 6 frontier 점 모두 파란색 (HAL Generalist Agent), 주황색 (HF Open Deep Research) 에서는 0 점. 가장 비싼 점 ($2828, $1686, $1473) 이 가장 정확하지 *않다*는 것 — 더 많이 쓰는 게 더 잘 한다는 보장 없음.*

**Same-model paired comparison (15 LLMs run under both frameworks).**

| outcome | count |
|---|---:|
| HAL framework 더 정확 | 10 / 15 |
| HAL framework 더 저렴 | 13 / 15 |
| HAL framework cost-of-pass 우수 (USD per accuracy fraction) | **14 / 15** |

유일한 예외는 `o3 Medium (Apr 2025)` — HAL Generalist 가 명백히 configuration anomaly (cost $2 828 vs HF 의 $136). 그 outlier 제외하면 leaner framework 가 모든 matched 모델에서 cost-of-pass dominate — **2.4× ~ 7.0×** (median ~3.3×).

![HAL same-model paired](../figures/hal_leaderboard_paired_models.png)
*같은 LLM backbone 을 두 framework 에서 돌린 15 쌍. 왼쪽: 정확도 비교. 오른쪽: cost-of-pass 비교 (log scale). leaner framework (파란색) 이 14/15 에서 cost-of-pass 우위.*

**가장 비싼 agent 가 *가장 정확하지 않음*.** Top-10 most expensive Pareto-dominated runs 에 `Claude Opus 4 (HF Deep Research)` $1 686 / 57.58 % (vs `Claude Sonnet 4.5 (HAL)` $178 / 74.55 %), `Claude Opus 4.1 High (HF)` $1 474 / 25.45 % (즉 9th-most-expensive run 이 cheapest frontier 점의 *절반 이하* 정확도) 포함. iteration 더 많은 framework 의 경우 같은 모델에 order of magnitude 더 써도 *더 나쁜* 정확도 가능.

**㉔ 의 external validation status.**

- WebShop (이 프로젝트): same agent, budget sweep — iteration is noise on cost-of-pass, paired-significant per session (㉔ ㉘ ㉜).
- GAIA (HAL leaderboard): different agents, single operating point each — iteration-heavy framework 이 framework level 에서 **wholesale Pareto-dominated**, 완전히 다른 구조의 벤치마크 (multi-tool research, not retrieval-shopping) 에서.

**중요한 caveats.**

1. **Observational, not causal.** HAL data 는 in-the-wild snapshots, single agent 의 controlled budget sweep 아님. 두 framework 는 iteration count 외에도 많은 면에서 다름 — system prompt, tool 선택, orchestration logic. 우리는 dominance pattern 을 iteration count 에만 *순수* attribute 할 수 없음, paired control 없이.
2. **Effect-size 논거.** 그래도 14/15 paired wins, median 3.3× cost-of-pass advantage, 그리고 6/6 frontier exclusivity 는 large-magnitude effect. 순수 framework-prompt 설명은 모든 비용 감소가 동시에 정확도 증가 와 왜 매칭되는지 설명해야 함 — 이게 정확히 iteration-heavy framework 가 over-iterating 하는 경우 기대되는 것.
3. **GAIA-specific.** GAIA task 는 knowledge-retrieval / multi-tool, multi-modal web shopping 아님. ㉔ 가 *벤치마크 구조 사이에서* (retrieval shopping → multi-tool research) replicate 한다는 사실이 우리가 가진 가장 강한 portability signal.

**Phase 4-A (full sweep) 의 위치.**

Scope A 의 advisor-flagged risk 는 Qwen2.5-VL-7B 가 GAIA 에서 너무 weak 라 floor effect 가 발생할 수 있다는 것. Scope B 의 결과가 Scope A 를 *덜* 필요하게 만듦: external Pareto validation 이 이미 framework level 에서 GAIA 에 달성됨. Scope A 는 paired causal test (same agent, different B) 를 추가하지만, 논문의 external-validation 단락은 Scope B 만으로도 충분함.

**운영 규칙, 재서술.** "*하나의 LLM call 로 retrieval setup + 결정론적 stopping policy*" — **㉔ 의 WebShop 결과 + ㉝ 의 GAIA 리더보드 결과 모두 이를 endorse, 완전히 다른 벤치마크 구조에서.** 이 프로젝트가 produced 한 가장 깔끔한 cross-domain signal.

**데이터 위치.** `runs/hal_leaderboard/{leaderboard,pareto}.json` + `summary.txt`; figures: `docs/figures/hal_leaderboard_{pareto,paired_models}.png`. 재현: `uv run python scripts/analyze_hal_leaderboard.py` (모델 호출 없음, ~3 초 wall, 모든 데이터 in-script).

### ㉞ — Iteration 의 harm 이 zi-unknown session 에서 *quantitatively* 더 나쁨, 단 worse-rate 자체는 cohort 간 비슷 (heritage ⑪ 의 iteration level 부분 refutation)

**Setup.** ㉘ 는 paired 기반 iteration harm 확립 (B=1 vs B=2, sign-test p≈0.05); ㉜ 는 re-search 가 harming action 임을 식별. ㉞ 는 묻는다: *harm 이 goal 난이도에 균등 분포되나?* Heritage ⑪ 는 "예산이 easy 를 hurt / hard 를 saves" 예측 — iteration framing 으로 번역하면, ⑪ 는 iteration 이 zi-known 을 hurt (forced commit 이 easy goal 의 useful exploration 을 cut off) 하고 zi-unknown 을 helps (extra LLM step 가 hard goal recover 기회 제공) 라고 예측해야 함.

**Method.** 100 paired Phase 3b B=1 vs B=2 세션을 Phase 1 의 `loose_any_match` cohort (n=70 zi-known + n=30 zi-unknown) 로 stratify. cohort 별 sign test + mean reward delta 계산. B=2/4/8 모두.

**Headline (`scripts/analyze_iteration_harm_by_cohort.py` → `runs/phase3b_iteration_harm_by_cohort.{json,txt}`).**

| B | cohort | n | better | same | worse | mean Δ reward | sign test (two-sided) |
|---:|---|---:|---:|---:|---:|---:|---:|
| 2 | zi-known    | 70 | 13 | 35 | 22 | **−0.0713** | p ≈ 0.18 (NS) |
| 2 | zi-unknown  | 30 |  8 |  7 | 15 | **−0.1329** | p ≈ 0.21 (NS) |
| 4 | zi-known    | 70 | 13 | 42 | 15 | −0.0090 | p ≈ 0.85 (NS) |
| 4 | zi-unknown  | 30 |  7 |  8 | 15 | −0.1328 | p ≈ 0.13 |
| 8 | zi-known    | 70 | 14 | 34 | 22 | −0.0467 | p ≈ 0.24 (NS) |
| 8 | zi-unknown  | 30 |  8 |  7 | 15 | −0.1006 | p ≈ 0.21 (NS) |

**Worse-rate 는 cohort 간 거의 동일**: zi-known 22/(13+22) = 63 % worsen, zi-unknown 15/(8+15) = 65 % worsen. 즉 iteration 의 *harm direction* 은 uniform — easy goal 만 selectively hurt 안 함.

**그러나 magnitude 는 zi-unknown 에서 ~2× 더 나쁨.** Iteration 이 zi-known session 을 hurt 할 때 mean reward drop 은 ~0.07 (small). Zi-unknown 을 hurt 할 때는 ~0.13 (거의 2× size). B=2, B=4, B=8 모두에서 holds.

**Heritage ⑪ at iteration level: refuted.** ⑪ 의 예측은 iteration 이 hard goal 을 *help* — 방향이 틀림: iteration 이 hard goal 도 *hurt*, 단 n=30 라 per-cohort 유의성 안 나옴. Cohort split 이 알려주는 건 *harm magnitude 가 어디 집중되나*, harm 자체의 존재 여부 아님. ㉜ 의 mechanism 과 결합: LLM 의 extra step 이 hard goal 의 re-search 일 때, *이미* 검색 어려운 goal 에서 query-information 떨어뜨리는 게 BM25 가 retrieve 가능했던 goal 에서 떨어뜨리는 것보다 더 큰 reward drop 만듦.

**통계 caveat.** 각 cohort sign test 는 NS (가장 큰 cell 도 p ≈ 0.18). Aggregate ㉘ 결과 (p ≈ 0.05) 가 유의; 여기 cohort-stratified 분석은 *descriptive sharpening*, 독립 유의성 주장 아님. 핵심: `iteration 의 harm magnitude 는 goal 난이도에 scale`, `harm probability 는 거의 cohort-invariant`.

**데이터 위치.** `runs/phase3b_iteration_harm_by_cohort.{json,txt}`. 재현: `uv run python scripts/analyze_iteration_harm_by_cohort.py` (모델 호출 없음; <2 초 wall).
