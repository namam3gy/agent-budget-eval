# Phase 2 — 예산 조건화 + Pareto: 설계 노트

> 2026-04-25 작성, Phase 2 sweep이 도는 도중에 (B=8 budget_prompt가 거의 끝나갈
> 무렵) 정리. Phase 1 finding ㉓ 가 cost-of-pass 의 *이론적 하한*을 loose
> 성공당 ≈9k 토큰으로 잡아두었고, 이 단계는 prompt-only budget conditioning이
> 그 하한에 얼마나 가까이 갈 수 있는지를 잰다.

## 측정하려는 것

step budget `B ∈ {1, 2, 4, 8, 16, 32}` 를 고정한 채

  cost-of-pass(B) = 총 토큰 수 / 성공 횟수

가 두 조건에서 어떻게 달라지는지:

  (a) 에이전트가 예산을 *모르는* 경우 (`hard_truncation`) — vanilla 에이전트
      에 `max_steps=B` 만 걸어주는 baseline.
  (b) 에이전트가 예산을 *아는* 경우 (`budget_prompt`) — 시스템 프롬프트에
      "고정된 N-step 예산" 을 명시하고, 매 턴 사용자 메시지 앞에
      `[Remaining steps: K of N]` 을 붙인다.

두 조건 모두 예산이 소진된 시점에 에이전트가 아직 Buy Now를 누르지 않았으면
결정론적 강제 커밋(`commit_on_exhaust=True`) 으로 마무리한다. 강제 커밋은
LLM 토큰을 쓰지 않으므로 (`oracle.forced_commit_action` 재사용) **prompt
변경의 효과만** 분리해서 잴 수 있다. 동시에 낮은 B 셀이 구조적으로 0-성공
이 되는 것을 막는다 (B=1 에서는 search → click ASIN → click Buy Now ≥ 3-action
이라 에이전트 단독으로는 절대 도달이 불가능 — 강제 커밋이 없으면 곡선의 왼쪽
끝이 의미를 잃는다).

## 이번 단계에서 검증하는 heritage 예측

| # | 예측 | Phase 2 의 검증 지점 |
|---|---|---|
| ⑪ | "예산은 쉬운 task를 망치고 어려운 task를 살린다" | cohort × 예산 sweep. zi-known 코호트는 낮은 B에서 mean reward 가 떨어져야 하고, zi-unknown 코호트는 낮은 B에서 mean reward 가 올라가야 한다. |
| ⑮ | "b=3 에서 anti-calibration flip" | 예산이 어떤 임계를 넘어갈 때 mean reward / success rate / fallback rate 에 regime change 가 보이는지. |
| ㉒ | "vanilla abstention 은 이미지에 무관하다" | WebShop 에는 abstain action 이 없으므로, 운영 가능한 검증은 paired 비교: 같은 session 에서 `image_url` 블록을 제거했을 때 action sequence 와 final reward 가 바뀌는가? Phase 2d. |

## 조건 및 run matrix

| 조건 | 에이전트 | 프롬프트 변경 | 강제 커밋 fallback |
|---|---|---|---|
| `hard_truncation` | `VanillaAgent(max_steps=B)` | 없음 | 있음 |
| `budget_prompt`   | `BudgetConditionedAgent(max_steps=B)` | 시스템 프롬프트에 `STEP BUDGET` 추가 + 매 턴 `[Remaining steps: K of N]` 헤더 | 있음 |

Run matrix: 6 예산 × 2 조건 × 100 session (Phase 0e 와 동일한 `0..99`
세션). 실행 순서는 advisor 권고대로 "중간 먼저": `B = 8, 16, 4, 2, 32, 1`.
중간에 뭔가 죽어도 흥미로운 데이터 점은 디스크에 남는다.

㉒ 검증용 image_blind run 은 `max_steps=15` + no fallback 으로 Phase 0e
와 1:1 매칭해서 별도 실행한다.

## 토큰 비용 정의

cost-of-pass 분자 = 에이전트 턴의 `sum(prompt_tokens + completion_tokens)`.
강제 커밋 fallback step 은 **0 LLM 토큰** (env step 만 든다) 이므로 분자에
들어가지 않는다. "언어 모델이 얼마나 비싼가" 라는 본 프로젝트의 framing 과
일치한다 — 결정론적 stopping classifier 는 이 단위에서 공짜다.

fallback 은 *env* step 을 소비하지만 그건 이 metric 의 관심사가 아니다.
가시성을 위해 episode 별 `n_commit_fallback_steps` 는 별도로 기록한다.

## 예산 prompt 가 *동적* 인 이유

vanilla 에이전트는 conversation history 를 넣지 않는다 — 매 턴이 현재
observation 만으로 conditioning 된다. 그래서 episode 시작 시점에 한 번
"총 N step 이 있다" 라고 알려주는 정적 prompt 는 step 5 무렵에는 보이지
않게 된다. 따라서 매 턴 user message 맨 위에 `[Remaining steps: K of N]`
을 붙인다 (감산). 매 결정 시점에 urgency 신호가 살아있게 만드는 가장
얇은 변경이다.

## Pareto 곡선

`docs/figures/phase2_pareto.png` 는 각 조건별로

  (episode 당 평균 토큰 수, threshold θ 에서의 성공률)

곡선을 6 예산 점에 대해 그린다. 좌측 하단이 좋다 (같은 성공률에서 비용이
싸다). Phase 1 의 이론적 하한 ≈9k 토큰 / loose-success 가 LLM 을 완벽한
stopping classifier 로 갈아 끼웠을 때 도달 가능한 leftmost 점이다.

## Cohort split (heritage ⑪)

Phase 1 sufficiency oracle 출력
(`runs/phase0e_baseline/20260425T141316Z/sufficiency.jsonl`) 에서 각
session 을 `zi_known` (loose 임계 sufficiency_point == 0; n=70) 또는
`zi_unknown` (n=30) 으로 라벨링한다. `analyze_phase2_cohorts.py` 가
cohort × 예산 의 평균 reward / 성공률 plot 을 옆 옆으로 그려낸다.

heritage ⑪ 예측: 낮은 B 에서 zi-known mean reward 는 *떨어져야* 한다 (쉬운
goal 의 탐색을 너무 일찍 끊으면 0-step search 의 강제 commit 이 결국
에이전트보다 못한 product 를 고를 수 있다). zi-unknown mean reward 는
*올라가야* 한다 (option-loop 가 예산을 다 쓰기 전에 강제 commit 이 끊는다).

## Image-blind ablation (heritage ㉒)

`scripts/run_image_blind_ablation.py` 는 Phase 0e config 를 그대로 재실행
하되 (vanilla 에이전트, max_steps=15, no fallback) user message 에서
`image_url` 블록만 모두 제거한다. Phase 0e baseline 과 paired:

  - task 별 reward delta 분포 (paired)
  - first-divergence step (action sequence 가 언제 갈리는가?)
  - 클릭한 product (ASIN) Jaccard
  - parse-failure rate (이미지가 없으면 모델이 garbage 를 뱉을 수 있음)

reward 와 action 분포가 변하지 않으면 에이전트가 WebShop 에서 image
modality 를 안 쓰는 것 — 즉 ㉒ ("vanilla abstention 은 이미지에 무관") 의
no-abstain 환경 번역이 맞아떨어지는 셈이다.

## 데이터 위치

  runs/phase2_budget_prompt/<UTC>_b<B>/{trajectories.jsonl, meta.json}
  runs/phase2_hard_truncation/<UTC>_b<B>/{trajectories.jsonl, meta.json}
  runs/phase2_image_blind/<UTC>/{trajectories.jsonl, meta.json}
  runs/phase2_summary.json
  runs/phase2_cohort_summary.json
  runs/phase2_image_blind_comparison.json
  docs/figures/phase2_*.png
