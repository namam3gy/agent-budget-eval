# 인사이트 노트 — 비용 인식 기반 VLM 에이전트의 순차적 의사결정

> WebShop (및 후속 도메인)에서 budget-conditioned VLM 에이전트를 돌려 얻은 발견. 각 발견에 번호 부여. **번호는 `vlm_budget_eval/`의 ⑤–㉒에서 연속**되므로 cross-reference가 깔끔: 이 프로젝트의 발견은 ㉓부터 시작.

마지막 업데이트: 2026-04-25 (Phase 2 sweep 완료; ㉔ ㉕ ㉖ landed, n=100 each)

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
- [`phase1_sufficiency_hist.png`](../figures/phase1_sufficiency_hist.png) — threshold별 sufficiency-point 분포; loose는 `k = 0`에 mass 집중.
- [`phase1_wasted_rate_hist.png`](../figures/phase1_wasted_rate_hist.png) — wasted-iteration rate 분포; 거의 다 `1.0`에 piled.
- [`phase1_oracle_vs_agent_reward.png`](../figures/phase1_oracle_vs_agent_reward.png) — per-task scatter, agent의 final reward vs oracle의 `k = 0` reward. `agent_reward = 0`에서 위로 `oracle_reward ≈ 1.0`까지 이어지는 vertical band가 wasted-iteration story 한 장.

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

### ㉔ — 결정론적 강제 커밋 fallback이 cost-of-pass 를 ~1000× 떨어뜨림 (B=1 에서 323 540 → 323 토큰 / loose-success)

**Setup.** Phase 2 sweep (n=100, session 0–99), 두 조건 × 6 step budget B ∈ {1, 2, 4, 8, 16, 32}. 두 조건 모두 같은 강제 커밋 fallback(`oracle.forced_commit_action`, `commit_on_exhaust=True`)을 wrap — 에이전트의 예산이 소진되면 결정론적 `buy_now > search > first_asin > first_non_nav` 정책이 **0 LLM 비용**으로 마무리. cost-of-pass 분자는 에이전트 턴의 토큰만 셈; fallback step은 이 metric 에서 공짜.

**Headline (`runs/phase2_consolidated.json`).**

| condition | B | tokens / ep (mean) | loose success | cost-of-pass (loose) |
|---|---:|---:|---:|---:|
| Phase 0e vanilla (no fallback) | 15 | 22 648 | 0.07 | **323 540** |
| budget_prompt | 1 | 396 | 0.95 | **417** |
| hard_truncation | 1 | 304 | 0.94 | **323** |
| budget_prompt | 32 | 57 405 | 0.95 | 60 427 |
| hard_truncation | 32 | 48 113 | 0.91 | 52 871 |

**B=1 hard_truncation 은 success 당 323 토큰으로 94 % loose 성공을 산다 — Phase 0e baseline 대비 3 자릿수 절감.** Phase 1 ㉓ 분석에서 sufficiency point 의 토큰 카운트로 추정한 "이론적 floor ≈ 9k" 보다 **30 × 더 싸게** 나오는 이유는 B=1 에서 에이전트가 단 한 번의 search query (~300 토큰) 만 기여하고 나머지를 결정론적 정책이 공짜로 끝내기 때문.

**Plots:**
- [`phase2_pareto.png`](../figures/phase2_pareto.png) — cost vs success, 두 조건 overlaid. 왼쪽 아래일수록 좋음.
- [`phase2_tokens_vs_budget.png`](../figures/phase2_tokens_vs_budget.png) — episode 당 토큰 수가 B에 거의 선형으로 증가.

**해석.** Heritage ⑧ 의 가장 강한 형태: LLM 이 압도적으로 bottleneck. *search query 한 번 생성* + LLM 없는 stopping rule 만으로 프로젝트 compute 비용의 99 % 이상을 회수한다. 이 testbed 의 향후 에이전트 설계는 LLM 의 가치 — search query 생성 — 에 집중하고 stopping 은 분리된 cheap classifier 로 다뤄야 한다.

**Caveat.** Fallback 의 reward 는 에이전트 search query 의 BM25 품질에 의존. 결정론적 oracle 의 keyword 추출 (goal 에서 ≤ 4 content words) 은 loose 임계 zi-known 70 / 100 (Phase 1 ㉓); B=1 의 LLM-generated query 는 94–95 / 100. 즉 "1000 × 개선" 의 일부는 LLM 이 *`extract_search_query` 보다 나은 search-query generator* 라는 점에서 오는 것이지, fallback 단독이 아님.

**데이터 위치.** `runs/phase2_{budget_prompt,hard_truncation}/<UTC>_b<B>/trajectories.jsonl`. 재현: `scripts/run_phase2_all.sh` (sweep) → `scripts/run_phase2_finalize.sh` (image-blind + analyses + vllm cleanup). Total wall ≈ 70 분 (공유 호스트 기준).

### ㉕ — 예산은 일률적으로 손해: cost-of-pass 가 B 에 따라 거의 지수적으로 증가 (heritage ⑪ 은 cohort × prompt level 에서 확인; ⑮ refuted)

**Setup.** 같은 Phase 2 sweep. loose 임계 cost-of-pass:

| B | budget_prompt | hard_truncation |
|---:|---:|---:|
| 1 | 417 | 323 |
| 2 | 4 040 | 3 973 |
| 4 | 8 030 | 7 346 |
| 8 | 16 566 | 14 232 |
| 16 | 30 383 | 26 979 |
| 32 | 60 427 | 52 871 |

**B 이 두 배가 되면 cost-of-pass 도 거의 두 배** — 그러나 loose 성공률은 90–97 % 대를 유지. regime change 가 전혀 없음 — cost-of-pass 는 B 의 부드럽고 단조 증가 함수.

**Cohort split** (`runs/phase2_cohort_summary.json`, [`phase2_cohort_reward_vs_budget.png`](../figures/phase2_cohort_reward_vs_budget.png)). 세션을 Phase 1 sufficiency 라벨로 분할 (zi-known: loose-suff = 0; n=70; zi-unknown: n=30):

| cohort | metric | budget_prompt B≥2 (mean) | hard_truncation B≥2 (mean) |
|---|---|---:|---:|
| zi-known (easy) | mean reward | 0.510 | 0.546 |
| zi-unknown (hard) | mean reward | 0.467 | 0.443 |

예산 prompt 는 **easy cohort 를 0.036 만큼 hurt 시키고 hard cohort 를 0.024 만큼 도움**. heritage ⑪ ("budget hurts easy / saves hard") 의 *prompt* 수준 발현: "예산이 정해져 있다" 라고 말해주면 에이전트가 더 빨리 commit — easy 에서는 결국 더 좋은 product 를 못 고르고 (zi-known) 손해, hard 에서는 option-loop 로 빠지기 전에 끊어서 (zi-unknown) 이득.

**⑮ "anti-calibration flip at b=3" — refuted.** cost-of-pass 곡선, 성공률 곡선, cohort 별 reward 곡선 어디에도 regime change 가 보이지 않음. B ∈ {1, 2, 4, 8, 16, 32} 전체에서 cost-of-pass 가 부드럽게 scale. `vlm_budget_eval` single-image MCQ 의 flip 은 이 WebShop 에이전트 setup 에서 generalize 되지 않음 — 결정론적 fallback 이 에이전트의 후반 step 행동을 dominate 하기 때문일 가능성.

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
- [`phase2_pareto.png`](../figures/phase2_pareto.png) — 두 조건 모두 B 가 커지면 일률적으로 오른쪽으로 이동.
- [`phase2_cohort_reward_vs_budget.png`](../figures/phase2_cohort_reward_vs_budget.png) — ⑪ confirmation.

**해석.** 이 testbed 에서 dominant 한 이야기는 "budget hurts": 결정론적 stopping 이 이미 손에 있을 때, 에이전트에게 허락한 모든 추가 LLM step 은 거의 단조적으로 낭비된 토큰이 되고 정확도 향상은 미미. **가장 cheap-yet-correct 한 cell 은 가장 simple: B=1 + fallback.**

### ㉖ — Image-blind ablation: 모든 `image_url` 블록 제거가 reward 분포를 바꾸지 않고 cost-of-pass 를 살짝 *개선* (heritage ㉒ confirmed)

**Setup.** `ImageBlindAgent` 는 user message 에서 `image_url` 블록을 strip 한 vanilla 에이전트. Phase 0e config (n=100, max_steps=15, no fallback, session 0–99) 와 매칭해서 paired 비교.

**Headline (`runs/phase2_image_blind_comparison.json`).**

| metric | value |
|---|---:|
| paired sessions | 100 |
| n_same_reward | 95 / 100 |
| n_blind_better | 4 / 100 |
| n_vanilla_better | 1 / 100 |
| reward delta mean (blind − vanilla) | **+0.0089** |
| first-divergence step (median) | 0 |
| action-sequence Jaccard (mean) | 0.273 |
| ASIN Jaccard (mean) | 0.370 |
| total parse-failed steps | 0 vs 0 |

| condition | tokens / ep | loose success | cost-of-pass (loose) |
|---|---:|---:|---:|
| Phase 0e vanilla (with images) | 22 648 | 7 / 100 | **323 540** |
| Image-blind | 11 095 | 10 / 100 | **110 950** |

**이미지를 제거하면 episode 당 토큰 비용이 절반이 되고 loose 성공이 살짝 늘어남 — 결과적으로 cost-of-pass 가 ≈ 3 × 개선.** 그런데 action sequence 는 *median step 0* 에서 갈라지고 (paired task 의 절반에서 첫 action 부터 다름) ASIN-overlap Jaccard 는 0.37 에 불과. 즉 에이전트는 *직접적 action choice* 에서는 이미지에 conditioning 함 — 그러나 그게 reward outcome 으로는 옮겨가지 않음.

**Plot:** [`phase2_image_blind_first_divergence.png`](../figures/phase2_image_blind_first_divergence.png) — 좌: first-divergence step 분포 (0 에 mass); 우: reward delta (0 에 mass).

**해석.** Heritage ㉒ ("vanilla abstention 은 image-content blind") 는 single-image MCQ 의 no-abstain 조건 이야기였고, WebShop 번역은 "image content 가 final reward 를 옮기지 않지만, 페이지를 읽을 때 어떤 option 텍스트에 latch on 할지를 옮긴다". no-abstain setting 에서 ㉒ 의 가장 강한 형태의 지지: **이 benchmark 에서 vanilla Qwen2.5-VL-7B 에게 visual modality 는 operationally noise**. text-only LLM 도 같은 reward 분포를 절반 비용으로 매칭할 수 있어야 한다는 함의.

**Caveats.**
- episode 당 토큰 절감 (22 k → 11 k) 은 *image token* 의 비용 — `mm-processor` 가 이를 `prompt_tokens` 로 잡기 때문에 image 를 빼면 토큰이 직접적으로 깎임.
- `vanilla` config (fallback 없음) 은 7–10 / 100 done — episode 의 대부분이 option-loop 에서 멈춰 session 별로 동일한 "reward 0" 을 내놓고 "n_same_reward = 95" 통계를 dominate. fallback 을 켠 버전은 작은 reward delta 를 amplify 시킬 수 있음 — Phase 3 에서 흥미로워지면 후속 진행.

**예측 corroborate / refute.**
- ⑧ — *강하게 corroborated* (㉔ 경유).
- ⑪ — *부분 corroborated* (budget hurts easy / saves hard, *prompt* 수준에서) (㉕ 경유).
- ⑮ — 이 testbed 에서 *refuted* (cost-of-pass regime change 없음) (㉕ 경유).
- ㉒ — *강하게 corroborated* (㉖ 경유).

**데이터 위치.** `runs/phase2_image_blind/20260425T170047Z/trajectories.jsonl` + `runs/phase2_image_blind_comparison.json` + paired-comparison plot. 재현: `scripts/run_image_blind_ablation.py --n-tasks 100` (vllm 필요) → `scripts/analyze_image_blind.py`.
