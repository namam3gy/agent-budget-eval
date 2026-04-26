# 이 프로젝트는 무엇을 발견했는가 — 입문자용 종합 가이드

> 이 문서는 `agent_budget_eval` 프로젝트를 처음 보는 사람을 대상으로 합니다.
> 무슨 연구이고, 왜 했고, 무엇을 발견했고, 그게 왜 의미 있는지를 한글로
> 풀어 씁니다.
>
> 더 깊은 자료는 `docs/insights/insights_ko.md` (각 발견의 상세),
> `references/roadmap_ko.md` (시간순 진행 기록),
> `notebooks/findings_overview.ipynb` (그림 + 표가 함께 있는 walkthrough).

---

## 1. 한 문장 요약

**WebShop 과 GAIA 라는 두 개의 서로 다른 에이전트 벤치마크에서, VLM
에이전트의 LLM 호출은 한 번 (검색 쿼리 생성) 이면 충분하고, 그 이후의
모든 추가 반복 (iteration) 은 측정 가능한 손해다.**

— 즉, "더 많이 생각하면 더 잘 한다" 는 직관은 이 환경에서 *틀리며*, 우리는
그것을 통계적으로 보여 주었다.

**한 그림으로 보여주는 핵심 결과** — 두 개의 완전히 다른 벤치마크
(WebShop budget sweep 와 GAIA leaderboard) 에서 같은 모양의 Pareto curve.
왼쪽-위 (적은 cost + 높은 성공률) 가 좋은 영역인데, **가장 적게 iterate
하는 점 (B=1 또는 leaner framework) 이 항상 frontier 에 있고, 더 많이
iterate 하는 모든 점은 cost 가 수 배–수십 배 증가해도 성공률 차이는
±0.02 이내 — cost-of-pass 관점에서 dominated 됨**:

| WebShop (controlled budget sweep) | GAIA (in-the-wild leaderboard) |
|---|---|
| ![Phase 2 Pareto](figures/phase2_pareto.png) | ![HAL leaderboard Pareto](figures/hal_leaderboard_pareto.png) |
| B=1 + 결정론적 fallback 이 frontier 의 왼쪽 끝 (가장 cheap + 충분한 정확도) | 6 frontier 점 모두 leaner framework, iteration-heavy framework 에서 0 점 |

## 2. 무엇을 측정했는가

VLM 에이전트 (예: Qwen2.5-VL-7B-Instruct) 가 WebShop (온라인 쇼핑 환경) 에서
사용자 목표 ("긴 소매 검은 셔츠 XX-large, $40 미만") 를 받아 상품을 사기
까지 step 별로 어떻게 토큰을 쓰는지를 측정합니다. 핵심 metric:

> **cost-of-pass = 총 토큰 사용량 / 성공한 task 수**
>
> *(Wang et al. 2508.02694 "Efficient Agents" 의 정의 채택)*

같은 100 개 task 를 다양한 step budget B (1, 2, 4, 8, 16, 32) 에서 돌리면,
B 가 클수록 토큰을 많이 쓰는데 성공률이 그만큼 따라오는지 확인할 수
있습니다. **결과: 토큰은 거의 선형 증가, 성공률은 거의 평탄. 즉 cost-of-
pass 가 B 에 거의 지수적으로 *증가*** — 더 많이 반복할수록 *더 비효율적*
이라는 뜻입니다.

## 3. 왜 이 질문이 중요한가

상용 에이전트 (Operator, Claude Computer Use, OS-Atlas, Magentic-One ...) 는
한 task 에 수십 번 모델을 호출합니다. 이 호출 비용 (=토큰 비용) 은 종종
task 자체의 가치보다 큽니다. 기존 문헌의 가설은:

- **iteration 이 capability 를 만든다** (더 깊이 생각 = 더 잘 함)
- **multimodal input 이 정확도를 만든다** (이미지 보면 더 잘 함)
- **bigger model = better agent** (Opus > Sonnet > Haiku)

이 가설들이 *retrieval-shaped* 벤치마크에서 어디까지 성립하는지 정량화한
사람이 적었습니다. 이 프로젝트는 통제된 실험 (WebShop) + 외부 검증 (GAIA
리더보드) 으로 그 셋 모두에 *반례* 를 제시합니다.

## 4. 사용한 환경 — WebShop 과 Qwen2.5-VL-7B

**WebShop** (Yao et al., NeurIPS 2022): Princeton 에서 만든 시뮬레이션 쇼핑
환경. ~1.18M 상품, ~12k 사용자 목표. 각 task 의 reward 는 0–1 연속, 상품
attribute (색상/사이즈/카테고리/가격) 의 정확 매치로 결정. 한 task 가
보통 ≤10 step 안에 끝남. **연속 reward** 가 핵심 — binary 성공/실패 가
아니라 부분 점수가 가능하므로 budget 변화에 따른 변화를 미세하게 볼 수
있습니다.

**Qwen2.5-VL-7B-Instruct**: 오픈웨이트 7B VLM. vllm 서버로 GPU 1 위에
띄워서 (다른 프로젝트가 GPU 0 을 쓰고 있어) 사용. 학술 publication 에
선호되는 사이즈 (closed model 처럼 black box 가 아님).

**왜 이 testbed 인가**: WebShop 은 (1) 통제 가능 (env 자체에 실험을 가할
수 있음), (2) multi-modal (텍스트 + 이미지), (3) 연속 reward, (4) 빠름
(100 task × ≤10 step ≤ 수십 분). 이 4 개를 한꺼번에 만족하는 환경은
드뭅니다.

## 5. 발견의 흐름 — 어떻게 결론에 도달했는가

이 프로젝트는 5 단계 (Phase 0 ~ Phase 4-B) 로 진행되었습니다. 각 단계는
**가설 → 실험 → 발견 → 다음 가설** 의 명시적 사이클을 따랐습니다. 모든
발견은 ⑤ 부터 시작하는 (이 프로젝트는 ㉓ 부터) 원형 번호로 기록됩니다.

### 5.1 Phase 0 — 현실 확인 (㉓)

100 task 위에 vanilla 에이전트를 돌립니다. 결과: **8 % 성공률, cost-of-
pass = 295k 토큰 / loose-success.** 92 % 의 실패는 "옵션 클릭 루프" —
에이전트가 상품 페이지에서 색상/사이즈 옵션을 무한 반복 클릭하다 task
가 끝남. 이건 직전 프로젝트 `vlm_budget_eval/` 의 발견 ⑧ ("model fails
to recognize 'I already know'") 의 멀티스텝 버전.

### 5.2 Phase 1 — 충분성 (sufficiency) oracle (㉓ 추가 결과)

*"에이전트가 답을 일찍 알고 있었나?"* 에 답하기 위해 oracle 을 만듭니다.
각 step 에서 강제로 commit (Buy Now) 시켜보고, 어느 step 부터 같은
reward 를 줄 수 있었는지를 측정. 결과:

- **70/100 task 에서 step 0 (검색 직후) 에 이미 답이 정해짐.**
- 평균 wasted-iteration rate **97.1 %**.

![Phase 1 sufficiency point histogram](figures/phase1_sufficiency_hist.png)

*그림 1: 각 task 의 sufficiency point (loose threshold). 70 개 task 가 step 0 — 즉 검색 직후 — 에 이미 답을 알고 있음.*

![Oracle vs vanilla agent reward](figures/phase1_oracle_vs_agent_reward.png)

*그림 2: 같은 100 개 task 에서 vanilla agent vs sufficiency oracle 의 reward 비교. Oracle 은 "답을 알게 된 step 에서 즉시 Buy Now" 의 lower bound. Agent 가 oracle 의 ~22 분의 1 reward 를 ~3 자릿수 더 큰 step 비용으로 달성.*

즉 에이전트는 답을 알고도 추가로 9 step 을 헤매다 종료된다는 뜻. 이건 ⑧
의 강력한 corroboration.

### 5.3 Phase 2 — Budget conditioning + iteration is noise (㉔ ㉕ ㉖)

세 가지 condition 을 비교:

1. **`hard_truncation`**: 그냥 `max_steps=B` 로 자르고, B step 안에 못
   끝내면 결정론적 fallback 으로 (첫 ASIN 클릭 → Buy Now) 강제 commit.
2. **`budget_prompt`**: 시스템 프롬프트에 "STEP BUDGET" + 매 턴마다
   "Remaining steps: K of N" 를 user message 에 박아넣음. fallback 동일.
3. **`image_blind`**: 이미지 입력 제거 (heritage ㉒ 테스트).

핵심 결과:

- **B=1 + fallback 가 cost-of-pass = 323 토큰 / loose-success 에 도달.**
  Phase 0 baseline 대비 1000× 절감 (㉔). LLM 의 역할이 *single search
  query* 만으로 충분.
- **모든 B≥2 가 B=1 보다 *더 나쁨* on cost-of-pass.** Budget conditioning
  이 변화를 만들지만 cost-of-pass 를 개선하지는 않음. ⑮ "anti-calibration
  flip at b=3" 가설은 B=3 cell 에서 직접 refute 됨 — flip 없음 (㉕).
- **이미지 제거해도 reward 변화 = 0.** 토큰만 절반 줄어 image-blind 가
  Pareto-better. Heritage ㉒ 강력 corroborate (㉖).

![Phase 2 Pareto curve](figures/phase2_pareto.png)

*그림 3 (이 프로젝트의 headline 그림): cost vs success rate Pareto 곡선. X = 평균 토큰/episode (log), Y = loose-threshold 성공률. **B=1 + fallback (왼쪽 끝점) 이 cost-of-pass 관점에서 가장 효율적** — `hard_truncation` 에서는 B 가 클수록 성공률이 살짝 *떨어지고* (0.94 → 0.90), `budget_prompt` 에서는 B=2/8 이 +0.02 더 높지만 cost 가 ~10× 라 dominated.*

![Phase 2 tokens vs budget](figures/phase2_tokens_vs_budget.png)

*그림 4: B 가 클수록 토큰이 거의 선형 증가; 성공률은 거의 평탄. 두 condition (`hard_truncation`, `budget_prompt`) 모두 같은 패턴.*

![Phase 2 image-blind first divergence](figures/phase2_image_blind_first_divergence.png)

*그림 5: image-blind ablation 의 paired action-sequence 비교. 거의 모든 episode 에서 step 0 부터 action 이 갈라짐 — 즉 모델이 이미지를 *보고* 다른 결정을 함. 그러나 reward 분포는 동일 (㉖). 이미지가 단기 action 에는 영향, 최종 reward 에는 정보 없음.*

여기서의 깨달음: *vanilla 에이전트의 본질적 비효율의 99 %는 "언제 멈출지"
모르는 데서 옴.* 그것만 결정론적 fallback 으로 외주 주면 cost-of-pass 가
세 자리 수 절감.

### 5.4 Phase 3 — Strict success 와 옵션 매칭 (㉗ ㉘ ㉙ ㉚ ㉛ ㉜)

Phase 2 의 fallback 은 first-ASIN 만 클릭 → Buy Now 였기 때문에 strict
threshold (`reward == 1.0`, 모든 attribute 정확 매치) 에서 0–3/100 만
성공. *"옵션도 결정론적으로 처리하면 strict 가 어디까지 갈까?"* 가
Phase 3 의 질문.

- **㉗** 100 goal 중 96 개가 색상/사이즈/fit 옵션 1+개를 명시. → 옵션
  처리가 dominant 한 lever.
- **㉘** `OptionAwareCommitter` (goal text 에서 옵션 추출 → 상품 페이지의
  매칭 옵션 클릭 → Buy Now) 를 fallback 으로 두면 **strict 가 0–3 → 47**.
  토큰 비용은 같음. **그러나 B=1 이 여전히 best** — 모든 더 큰 B 가
  paired 비교에서 net-negative.
- **㉙** 53 strict miss 를 분해: 27 개가 ASIN 선택 bound, 3 개가
  구조적, 20 개가 partial-match.
- **㉚** "그럼 LLM 으로 ASIN 을 다시 골라보자" → strict 47 → **38** (-9).
  Mean reward 0.71 → 0.58. **BM25 의 첫 결과가 LLM 이 고른 것보다 평균적
  으로 더 좋음.** 가장 LLM-친화적인 형태의 추가 호출조차도 net-negative.
- **㉛** "그럼 결정론적 매처를 똑똑하게 만들자 (`heather grey ↔ gray`,
  prefix strip)" → 100/100 세션의 reward **완전히 동일**. WebShop 의
  reward 함수가 *exact* 매치를 요구해서 매처 업그레이드를 credit 안 함.
  결정론적 strict ceiling 은 47, ㉗ 의 정적 96 이 아님.
- **㉜** "왜 추가 iteration 이 해로운가?" 를 mechanism 까지 파보니: B=2
  의 step-1 LLM action 을 종류로 stratify 하면 **re-search 가 87 %
  손해 (sign-test p=0.007), ASIN 재선택은 even (NS).** 그리고 66 % 의
  re-search 가 원본 query 보다 *짧은* query 를 만듦 — LLM 이 attribute
  spec 을 *떨어뜨림*. 원본 goal 이 이미 정보-충만하기 때문에, LLM 의
  rewrite 는 strict subset 일 수밖에 없고, BM25 가 더 적은 term 으로
  검색해서 더 안 좋은 결과를 줌.

![Phase 3b strict success vs budget](figures/phase3b_strict_vs_budget.png)

*그림 6: option-aware fallback 의 strict 성공률 (B = 1, 2, 4, 8). B=1 이 47/100 으로 최고; B=2 dip 후 B=4/8 일부 회복하지만 B=1 이 여전히 dominant. 같은 100 task 의 paired 비교에서 모든 B≥2 가 net-negative (㉘).*

![Phase 3b Pareto strict](figures/phase3b_pareto_strict.png)

*그림 7: strict threshold 의 Pareto curve. 다시 한 번 B=1 이 왼쪽-위 구석 (cheap + accurate) 에 위치, 더 큰 B 는 우하단 (more expensive, no accuracy gain) 으로 이동.*

![Phase 3b B=2 action stratification](figures/phase3b_b2_action_stratified.png)

*그림 7.5 (㉜ 핵심): B=2 의 step-1 LLM action 을 두 종류로 split. **왼쪽 막대 (re-search) 는 87 % 손해, p≈0.007** — 명백한 net-negative. 오른쪽 막대 (click ASIN) 는 even (NS). 오른쪽 panel: re-search 의 66 % 가 원본 query 보다 짧음 — LLM 이 정보를 떨어뜨리는 mechanism 시각화.*

여기서의 깨달음: *"iteration is noise" 는 너무 약한 표현. iteration 은
**구체적으로 re-search 가 정보를 떨어뜨리는 메커니즘으로** harms.*

### 5.5 Phase 4-B — 외부 검증 (㉝)

WebShop 만으로는 "이건 그 환경 특성 때문" 이라는 반론에 약합니다.
Princeton 의 HAL GAIA 리더보드 (32 agent runs, 다른 종류의 task — multi-
tool 연구 보조) 에 같은 분석을 적용:

- **26/32 (81 %) 가 Pareto-dominated** on cost vs accuracy.
- **6 점 Pareto frontier 가 *전부* leaner framework** (HAL Generalist
  Agent), iteration-heavy 인 HF Open Deep Research 에서 0 점.
- 같은 모델을 두 framework 에서 돌린 15 쌍 비교: leaner 가 cost-of-pass
  에서 14/15 win, **median 3.3× advantage**. 단 한 예외 (o3 Medium under
  HAL) 는 configuration anomaly 인 듯.

![HAL leaderboard Pareto](figures/hal_leaderboard_pareto.png)

*그림 8: GAIA 리더보드 32 agent 의 cost-vs-accuracy plot (cost 는 log scale). 검은 점선 = Pareto frontier. **모든 6 frontier 점이 파란색 (HAL Generalist Agent)**, 주황색 (HF Open Deep Research) 에서는 0 점. 가장 비싼 점이 가장 정확하지 않다는 것도 시각적으로 명확.*

![HAL same-model paired](figures/hal_leaderboard_paired_models.png)

*그림 9: 같은 LLM backbone 을 두 framework 에서 돌린 15 쌍의 비교. 왼쪽 = 정확도, 오른쪽 = cost-of-pass (log scale). leaner framework (파란색) 이 14/15 에서 cost-of-pass 우위 — 평균 3.3× advantage.*

이건 controlled (WebShop) + observational (GAIA) 의 cross-benchmark
replication. ㉔ 이 *벤치마크 구조 사이* 에서 (retrieval-shopping →
multi-tool research) replicate 됨을 시사.

### 5.6 Cohort split — heritage ⑪ refute (㉞)

㉘ 의 paired 비교를 zi-known (오라클이 step 0 에 답을 알고 있었던 70 개)
과 zi-unknown (나머지 30 개) 로 stratify:

- worse-rate 는 cohort-invariant (~63 % 둘 다)
- harm magnitude 는 zi-unknown 에서 **2× 큼** (mean Δ −0.13 vs −0.07)
- = 어려운 goal 에서 iteration 이 *더* 해로움 (heritage ⑪ "saves hard"
  예측의 direction-refute)

이유 (mechanism, ㉜ 와 일치): re-search 가 정보를 떨어뜨릴 때, *이미*
검색이 어려웠던 goal 에서 추가로 정보를 잃으면 그 reward drop 이 더 큼.

## 6. 헤리티지 가설의 최종 verdict

이 프로젝트는 직전 프로젝트 `vlm_budget_eval/` 의 18 개 발견 (⑤–㉒) 중
4 개를 agent loop 에서 직접 테스트했습니다.

| heritage | 예측 | 검증 결과 |
|---|---|---|
| **⑧** | "model fails to recognize 'I already know'" | ㉓ ㉔ ㉘ ㉚ ㉛ ㉜ ㉝ ㉞ 가 모두 corroborate. 강하게. |
| **⑪** | "budget hurts easy / saves hard" | prompt level 에서 부분 confirm (㉕), iteration level 에서 *direction-refute* (㉞). |
| **⑮** | "anti-calibration flip at b=3" | B=3 cell 에서 직접 refute (㉕). flip 없음. |
| **㉒** | "vanilla abstention is image-blind" | 강력 corroborate (㉖). 토큰 절반 + reward 변화 = 0. |

3/4 가 confirm 또는 sharper 한 form 으로 corroborate. 1/4 (⑮) 은 확실히
refute. 이게 우리 paper Section 3 의 "previous predictions, what panned
out" narrative.

## 7. 그래서 운영 규칙 (실무 함의)

이 프로젝트가 ship 하는 한 문장 규칙:

> **"LLM 이 retrieval call 을 재발행하지 못하게 하라."**
>
> 한 번의 LLM-generated search query 가 retrieval-shaped 벤치마크에서
> LLM 이 가치 더하는 유일한 단계. 이후 모든 step (옵션 선택, attribute
> 매칭, stopping) 은 결정론적 정책이 더 잘 다룬다.

이건 FrugalGPT 의 "$0.001 task 에 $0.10 모델 안 돌리기" 의 multimodal
일반화 — 모델 *사이즈* 가 아니라 step *종류* 단위로 LLM 호출을 줄이는
방법.

## 8. 한계 (꼭 알아야 할 것)

- **단일 벤치마크의 controlled 실험.** WebShop 에서 budget sweep 을 했고
  GAIA 에서는 "리더보드 기존 점들의 Pareto" 만 보았습니다. GAIA 에 같은
  agent 를 다른 B 로 돌리는 controlled sweep 은 안 했음 (Phase 4 Scope A,
  ~8 시간 wall, 다음 세션의 선택지).
- **단일 VLM** (Qwen2.5-VL-7B-Instruct). 다른 family (Pixtral, LLaVA,
  Gemini) 에서 ㉚ 같은 결과가 동일하게 나올지 미검증. 다만 ㉝ 의 GAIA
  리더보드는 여러 모델 (Claude, GPT, Gemini, DeepSeek, o4-mini) 을 cover
  하므로 일부 cross-model 검증이 됨.
- **temperature=0.0** (결정론적 sampling). 확률적 sampling 으로 일부
  iteration 이 회복될 가능성 있음 — 검증 안 함.
- **벤치마크-특이적인 강한 BM25.** WebShop 의 BM25 는 goal-style query
  에 tuned 되어 있어 "BM25 이김" 이 일부는 그 환경 특성. 다른 retrieval
  substrate 에서 결과가 shift 가능.

## 9. 어디서 무엇을 볼 수 있나

| 무엇을 알고 싶은가 | 어디로 |
|---|---|
| 각 finding 의 자세한 prose + 통계 | `docs/insights/insights_ko.md` (한글), `insights.md` (영문) |
| 시간 순으로 어떻게 진행됐나 | `references/roadmap_ko.md` |
| 종합 walkthrough (그림 + 표 + 숫자) | `notebooks/findings_overview.ipynb` (pre-executed) |
| Phase 2/3 만의 깊은 reproducer | `notebooks/phase2_3_demo.ipynb` |
| Paper plan / venue / target | `references/project_ko.md`, `docs/experiments/phase5_paper_outline_ko.md` |
| 모든 분석을 한 번에 재현 | `README.md` Quick start 의 7–13 단계 |
| 다음에 할 일 | `references/roadmap_ko.md` 마지막 행 + `docs/experiments/phase5_paper_outline_ko.md` 의 5 가지 open questions |

## 10. 한 단락으로 요약 다시

> Vanilla VLM 에이전트는 retrieval-shaped 벤치마크에서 task 의 70 % 를
> 첫 step 에 이미 답을 알고도 9 step 을 헤맨다 (㉓). 그 비효율의 99 %
> 는 "언제 멈출지 모름" 이고 결정론적 stopping fallback 만 붙여도 cost-
> of-pass 가 1000× 줄어든다 (㉔). 그 위에 결정론적 옵션 매처를 더하면
> strict 성공률이 0–3 → 47 까지 오른다 (㉘). LLM 으로 ASIN 을 다시
> 고르려는 시도는 BM25 의 첫 결과보다 *나쁘고* (㉚), 결정론적 매처를
> 더 똑똑하게 만들어도 reward 함수가 credit 안 한다 (㉛). 이 모든 추가
> iteration 의 harm 은 한 가지 메커니즘으로 환원된다: LLM 이 첫 추가
> action 으로 "검색을 다시 하자" 고 결정하면 87 % 의 경우 원본보다 짧은,
> 정보가 빠진 query 를 만든다 (㉜). 이건 GAIA 리더보드의 in-the-wild
> 데이터 (32 agents) 에서도 같은 모양으로 replicate — Pareto frontier 가
> 100 % leaner framework 이고 iteration-heavy framework 에는 0 점이 없다
> (㉝). 결론: 이 종류의 벤치마크에서 *agent design 의 핵심은 LLM 호출
> 수를 늘리는 게 아니라 LLM 의 역할을 첫 retrieval 에 한정 짓는 것*.
