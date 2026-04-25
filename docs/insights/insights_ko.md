# 인사이트 노트 — 비용 인식 기반 VLM 에이전트의 순차적 의사결정

> WebShop (및 후속 도메인)에서 budget-conditioned VLM 에이전트를 돌려 얻은 발견. 각 발견에 번호 부여. **번호는 `vlm_budget_eval/`의 ⑤–㉒에서 연속**되므로 cross-reference가 깔끔: 이 프로젝트의 발견은 ㉓부터 시작.

마지막 업데이트: 2026-04-25 (Phase 1 full oracle 완료, ㉓ firm at n=100)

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
