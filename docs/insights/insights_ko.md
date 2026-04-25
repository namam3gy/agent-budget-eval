# 인사이트 노트 — 비용 인식 기반 VLM 에이전트의 순차적 의사결정

> WebShop (및 후속 도메인)에서 budget-conditioned VLM 에이전트를 돌려 얻은 발견. 각 발견에 번호 부여. **번호는 `vlm_budget_eval/`의 ⑤–㉒에서 연속**되므로 cross-reference가 깔끔: 이 프로젝트의 발견은 ㉓부터 시작.

마지막 업데이트: 2026-04-25 (Phase 1 oracle pilot 완료, ㉓ provisional)

## `vlm_budget_eval/` heritage

single-image MCQ (ScienceQA, V*Bench)에서의 발견 ⑤–㉒는 [`vlm_budget_eval/docs/insights/insights_ko.md`](https://github.com/namam3gy/vlm-budget-eval/blob/main/docs/insights/insights_ko.md) 참조. 이 프로젝트 Phase 1–2에서 테스트되는 네 예측의 동기 (ROADMAP §2 참조).

## Findings

### ㉓ (provisional, n=10) — WebShop task의 80 %에서 vanilla VLM agent는 100 % wasted iteration: **0-step** sufficiency oracle이 이미 non-zero reward 획득

**Setup.** Phase 1 pilot. 10 task (session 0–9), vanilla Qwen2.5-VL-7B, action-only prompt, all-thumbnail image policy, max 15 step. Oracle = deterministic forced-commit policy (`buy_now > search(goal_keywords) > first_asin > first_non_nav`), every-1-step probe grid, max 6 commit-side action.

**수치.**
- **8 / 10** trajectory가 **loose** threshold (reward > 0)에서 `sufficiency_point = 0`. Oracle의 3-step 지름길 (`search[<goal keyword>] → click[first_asin] → click[buy now]`)이 agent의 어떤 액션도 거치지 않고 non-zero reward 획득. Agent는 그 각 task마다 15 step을 돌고 reward 0을 받음 — wasted_iteration_rate = (15 − 0) / 15 = **1.000**.
- **3 / 10**이 **medium** threshold (reward ≥ 0.5)를 sufficiency point 0에서 만족; 그때의 oracle reward: 0.600, 0.600, 0.714.
- **0 / 10**이 **strict** threshold — 옵션 선택을 안 하는 0-step oracle은 perfect attribute match를 절대 못 얻음 (예상된 실패 모드).
- **2 / 10** (task 3, 5)가 loose threshold에서 `sufficiency_point = None`: oracle이 어떤 fork step에서도 non-zero reward를 못 얻음. 이건 진짜 어려운 goal로, 실제 exploration / 옵션 선택이 필요.

**Cost 비율 (한 예).** Task 0: agent 15 step, ≈ 14 k prompt 토큰, reward 0. Oracle 3 step, ≈ 4 k prompt 토큰, reward 0.600. **3.5 배 cheap하고 결과는 훨씬 나음.**

**해석.** Heritage finding ⑧ ("the model fails to recognize 'I already know'")의 multi-step 직접 발현. Agent는 첫 observation — goal 텍스트 + search bar — 만으로 near-greedy commit이 가능한데, 대신 underlying buy-now reward를 안 바꾸는 옵션 클릭에 budget을 cycling.

**Caveats.**
- n = 10. Paper에 이 수치 인용하기 전에 전체 100-task baseline에 oracle 돌리기 (Phase 1-iii).
- 0-step sufficiency 80 %는 이 oracle의 "first ASIN" 휴리스틱에 특화됨 — BM25 luck에 의존, skillful product selection 아님. 더 보수적인 oracle (예: agent의 first ASIN choice과 oracle choice 일치 요구)이면 rate 낮아짐.
- 2개 oracle-failed task (3, 5)가 흥미롭: per-cohort wasted-iteration 분포 (heritage prediction ⑪ 테스트) 보고할 때 별도 분석할 후보 **`zi-unknown`** cohort.

**예측 falsify / corroborate.**
- ⑧ ("the model fails to recognize 'I already know'") — *corroborated*, dramatic하게.
- ⑪ ("budget hurts easy / saves hard") — cohort split (zi-known vs zi-unknown) population sample이 충분히 커지면 테스트.

**데이터 위치.** `runs/phase1_pilot_baseline/20260425T140412Z/{trajectories.jsonl, sufficiency.jsonl}`. 재현: `scripts/run_vanilla_baseline.py --n-tasks 10 --out-dir runs/phase1_pilot_baseline` (vllm 필요) → `scripts/run_sufficiency_oracle.py runs/phase1_pilot_baseline/<UTC>` (bridge만 필요).
