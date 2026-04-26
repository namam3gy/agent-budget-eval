# Companion Notes — `02_paper_summary.pptx`

> 이 문서는 두 번째 PPT (`02_paper_summary.pptx`, 논문 구조 21장) 를 슬라이드 옆에 띄워 두고 같이 읽도록 만든 해설입니다.
>
> **읽는 방법**: 슬라이드 N을 띄우고 § Slide N 섹션을 같이 읽으세요. 각 섹션은
> ① 핵심 메시지 (1줄), ② 배경 — 처음 보는 사람을 위한 도메인 풀이, ③ 슬라이드 위 그림·표 해설, ④ 더 알고 싶다면 (어디로 가야 하는지) 의 4 부분으로 구성됩니다.
>
> **이 문서의 가정**: 독자가 머신러닝의 일반 개념 (모델·학습·평가) 은 알지만, "VLM 에이전트", "WebShop", "cost-of-pass", "BM25" 같은 본 paper의 specialized vocabulary 는 처음 들어봤다고 가정합니다.

---

## 사전 용어 5개만 짚고 가기

| 용어 | 한 줄 설명 |
|---|---|
| **VLM (Vision-Language Model)** | 이미지 + 텍스트를 같이 처리하는 거대 언어 모델. GPT-4V, Claude Sonnet, Qwen2.5-VL 등이 예. 본 paper는 Qwen2.5-VL-7B (Alibaba 오픈웨이트) 를 씀. |
| **에이전트 (agent)** | LLM/VLM 을 둘러싸 "관찰 → 행동 → 관찰 → 행동" 루프를 돌리는 시스템. 한 task 를 해결할 때 모델을 한 번이 아니라 *여러 번* 호출함. |
| **WebShop** | Princeton 이 만든 시뮬레이션 쇼핑 환경 (Yao et al., NeurIPS 2022). ~1.18M 상품, ~12k 사용자 목표. 에이전트가 검색 → 상품 클릭 → 옵션 선택 → 구매 의 step 을 거치며 보상을 받음. 본 paper의 primary testbed. |
| **BM25** | 1990년대 정보 검색 알고리즘. 검색 쿼리와 문서 사이의 term-overlap 으로 점수를 매김. WebShop 의 검색 엔진이 BM25 기반. |
| **cost-of-pass** | 본 paper의 핵심 metric. = (총 토큰 비용) / (성공한 task 수). 정확도 + 비용을 한 숫자로. 작을수록 좋음. (Wang et al., 2508.02694 정의) |

---

## § Slide 1 — Title slide

### 핵심 메시지
*Iteration is noise* — 단 한 번의 LLM 호출 + 결정론적 stopping policy 가 모든 형태의 추가 LLM iteration 을 Pareto-dominate 한다.

### 배경
"Pareto-dominate" 는 경제학·다중목표 최적화 용어입니다. (cost, accuracy) 두 축에서, 어떤 점 A 가 다른 점 B 보다 cost 가 같거나 작고 accuracy 가 같거나 크면 A 가 B 를 dominate 한다고 합니다. 본 paper의 주장은: "추가 iteration 을 하는 모든 점이 한 번만 호출하는 점에 의해 dominate 된다" — 즉 추가 호출이 정확도도 못 올리면서 비용만 올린다.

### 슬라이드 위의 4개 핵심 숫자
- **1,000×** — Phase 0e 의 수준 없는 vanilla 에이전트 대비 cost-of-pass(loose) 가 1000 분의 1 로 줄어든다 (㉔). loose threshold 는 reward > 0 — 즉 "조금이라도 맞춤".
- **1,821×** — strict threshold (reward = 1.0, 모든 attribute 정확 매치) 에서 1821 배 절감 (㉘ + 결정론적 option-aware fallback 결합).
- **100%** — GAIA 리더보드 32 agents 의 Pareto frontier 6 점이 *모두* leaner framework. iteration-heavy 쪽에서 frontier 점 0개. 즉 외부 데이터에서도 같은 패턴.
- **12** — 본 프로젝트가 산출한 finding 수 (㉓–㉞). 직전 프로젝트의 18 (⑤–㉒) 에 이어서 번호 부여.

### 더 알고 싶다면
- `references/project_ko.md` — 본 paper 의 frozen 된 plan
- `references/roadmap_ko.md` — 시간 순 진행 기록
- `docs/research_summary_ko.md` — 입문자용 종합 가이드 (이 문서와 비슷한 용도)

---

## § Slide 2 — Introduction

### 핵심 메시지
세 가지 contribution (C1: cost-of-pass evaluation, C2: sufficiency oracle, C3: cross-benchmark replication) 으로 "VLM 에이전트의 wasteful iteration 문제"를 측정·정량화한다.

### 배경
**왜 이 문제가 중요한가?** Operator (OpenAI), Claude Computer Use (Anthropic), OS-Atlas, Magentic-One 같은 상용 에이전트는 한 task 에 수십 번 모델을 호출합니다. 호출 비용 (= 토큰 비용 = 달러) 이 종종 task 자체의 가치보다 큽니다. 그런데 *얼마나* 낭비되고 있는지를 정량화한 사람이 적었습니다. 기존 평가는 보통 "한 budget 에서의 정확도" 만 보고, 비용 변화에 따른 정확도 변화 (= Pareto curve) 는 안 보았습니다.

### 슬라이드 위 contribution 카드
- **C1 (cost-of-pass)**: Wang et al. 의 metric 을 multi-step + multi-modal 로 확장. 단일 operating point 에서 budget sweep 으로 곡선 전체를 보고하기.
- **C2 (sufficiency oracle)**: Replayable env (WebShop) 에서 "에이전트가 답을 일찍 알고 있었나?" 를 측정. 각 step 에서 trajectory 를 fork 해서 결정론적 commit 정책을 실행.
- **C3 (cross-benchmark replication)**: WebShop (controlled) 에서 발견한 패턴이 GAIA (in-the-wild) 에서도 나타나는지를 확인. Single-environment 의 우연이 아님을 보임.

### Figure 1 (a, b) — Headline figures
두 그림이 슬라이드 하단에 side-by-side 로 있습니다:
- **(a) WebShop budget sweep**: 본 paper 가 직접 실행한 controlled 실험. cost-of-pass (Y축, 로그) vs success rate (X축). 가장 왼쪽-위 점 (B=1) 이 가장 효율적.
- **(b) GAIA HAL leaderboard**: 본 paper 가 외부 데이터에서 분석. cost (Y, 로그, 달러) vs accuracy (X, %). 32 개 점 중 6 개가 frontier — 모두 leaner framework.

두 그림이 같은 모양: "왼쪽-위 모서리에 leaner 점이 위치, iteration-heavy 점은 우하단으로 밀림." 이게 "iteration is noise" 의 시각적 핵심입니다.

### 더 알고 싶다면
- `docs/figures/phase2_pareto.png` 와 `docs/figures/hal_leaderboard_pareto.png` 의 원본 큰 버전 보기
- `docs/insights/insights_ko.md` 의 ㉔ 와 ㉝ 항목

---

## § Slide 3 — Related Work

### 핵심 메시지
선행연구는 (1) cost-aware test-time scaling, (2) Web/GUI agent benchmarks, (3) VLM calibration·sufficiency 의 세 갈래. 본 paper 는 셋의 교집합에 위치하면서 BATS 의 multimodal 카운터파트로 자리매김한다.

### 배경
**Cost-aware test-time scaling** 은 "한 모델로 task 풀 때, 어떤 모델 / 어떤 step 을 *얼마나* 호출할지를 자동으로 결정" 하는 분야입니다. 대표:
- **FrugalGPT** (Chen et al., 2023): 쉬운 task 는 작은 모델, 어려운 task 만 큰 모델로 라우팅. "$0.001 task 에 $0.10 모델 안 돌리기."
- **BATS / Budget Tracker** (2511.17006, 2025-11): 텍스트 LLM agent 에 explicit budget 부여. 본 paper 가 가장 의식하는 framing competitor.
- **Wang et al., 2508.02694 (Efficient Agents)**: cost-of-pass 라는 metric 자체를 정의한 paper. 본 paper 는 그 metric 을 차용.

**Web/GUI agent benchmarks**: WebShop (Princeton, 2022) — 우리 primary, WebArena (CMU, 2024), OSWorld (HKU, 2024), GAIA (Meta, 2024). 본 paper 는 WebShop primary + GAIA cross-domain.

**VLM calibration·sufficiency**: "VLM 이 자기가 모를 때를 인식하나?", "이미지 정보를 정확히 사용하나?" 같은 질문. 직전 프로젝트 `vlm_budget_eval/` 가 이 분야에 18 개 finding (⑤–㉒) 을 제공.

### OURS 카드 (각 칼럼 하단의 cream-tinted 박스)
**왜 본 paper 가 차별적인가:**
- vs BATS: BATS 는 텍스트 LLM agent, 우리는 multimodal + multi-step web env. BATS 가 모델링하지 않는 image + multi-step environment cost 를 측정.
- vs WebShop paper: Yao et al. 은 "SOTA agent 가 얼마나 잘하나" 를 보고. 우리는 "SOTA agent 가 얼마나 *낭비* 하나" 를 보고.
- vs vlm_budget_eval: heritage 의 single-image MCQ 결과를 multi-step agent loop 로 확장. 4 개 예측을 직접 테스트 (3 confirm, 1 refute).

### 더 알고 싶다면
- `references/project_ko.md` Part 1 (Literature Review) — 각 인용의 자세한 위치 분석

---

## § Slide 4 — Heritage from `vlm_budget_eval`

### 핵심 메시지
직전 프로젝트의 18개 발견 중 4개가 본 paper 의 핵심 testable prediction. 검증 결과: 3 confirm, 1 refute.

### 배경
**`vlm_budget_eval/` 은 무엇인가?** 본 작업의 "심플" 버전. ScienceQA (과학 시험 객관식) + V*Bench 의 number-question subset 위에서 Qwen2.5-VL-7B 가 single-image MCQ (single image + question + 4-5 choice) 를 풀 때, budget conditioning 과 abstention 동작을 측정한 프로젝트. 결론: 7B VLM 은 budget 하에 systematically over-iterate, under-abstain, visual modality 무시.

### 표 해설 — 4개 heritage prediction
**⑧ "model fails to recognize 'I already know'"**: single-image MCQ 에서 7B VLM 이 정답을 알고 있어도 stop 못 함. multi-step 으로 확장하면 — agent 가 step 0 에 이미 답을 알면서도 옵션 클릭 루프에 빠진다 (㉓). 본 paper 의 거의 모든 phase 가 이 prediction 의 corroboration.

**⑪ "budget hurts easy / saves hard"**: budget 을 prompt 로 넣으면 쉬운 문제는 못 풀고 (서두름), 어려운 문제는 도움받음 (timeout 안 됨). 본 paper 는 두 level 에서 split 검증 — prompt level 에서는 confirm (㉕), iteration level 에서는 *direction-refute* (㉞: hard 가 더 해롭다).

**⑮ "anti-calibration flip at b=3"**: heritage 에서 b=3 일 때 모델 calibration 이 갑자기 invert 되는 anomaly 가 있었음. 본 paper 의 Phase 2 sweep 에서 B=3 cell 을 직접 실행 — anomaly 없음. 명확한 refute (㉕).

**㉒ "vanilla abstention is image-blind"**: heritage 에서 모델의 "모름" 결정이 이미지 내용과 무관. 본 paper 의 image-blind ablation (이미지 제거) 에서 reward 변화 ≈ 0 (㉖). Strong confirm.

### 왜 이 슬라이드가 중요한가
"우리 자신의 예측을 falsify (⑮)" — paper 의 intellectual-honesty signal. 모든 prediction 이 confirm 되는 paper 는 reviewer 들이 cherry-picked 라고 의심하지만, "1/4 refute" 가 들어가면 검증 과정의 진정성이 보입니다.

### 더 알고 싶다면
- `vlm_budget_eval/docs/insights/insights_ko.md` — heritage 18 finding 의 원본
- `references/project_ko.md` Part 1.5 — heritage cross-project mapping

---

## § Slide 5 — Problem Definition

### 핵심 메시지
"Wasteful iteration" 의 비공식 직관 ("답을 알고도 헤매다") 을 정량 metric 으로 환원하는 4단계 접근.

### 배경
**왜 정의가 중요한가?** "에이전트가 너무 많이 iterate 한다" 는 비공식 관찰. paper 화하려면 이걸 "(1) 측정 가능, (2) 재현 가능, (3) 비교 가능" 한 metric 으로 만들어야 합니다. 슬라이드의 빨간색 (왼쪽) box 가 비공식 정의, 녹색 (오른쪽) box 가 우리의 4단계 정량화.

### 비공식 정의 (빨간색 box)
"에이전트가 task 답을 step k* < n 에 이미 알고 있었음에도, 추가로 (n − k*) step 만큼 호출을 더 한 것."

이걸 "(n − k*)" 만큼 추가 토큰을 썼다고 정량화하려면 두 가지가 필요:
- **k* 측정 도구** — 어떻게 "이미 알고 있었다" 를 정량화? → C2 sufficiency oracle.
- **비용 + 정확도 결합 metric** — 정확도를 비용 단위로 정규화? → C1 cost-of-pass.

### 4단계 접근 (녹색 box)
1. **Budget sweep**: B 를 1, 2, 3, 4, 8, 16, 32 로 sweep. 각 cell 의 (cost, accuracy) 좌표를 모아 Pareto curve.
2. **cost-of-pass**: 정확도와 토큰 비용을 한 숫자로. 분모가 작으면 (어려운 task) 폭발하므로 threshold 별로 측정.
3. **Sufficiency oracle**: trajectory fork + forced-commit 으로 k* 추정.
4. **Threshold sweep + paired sign-test**: loose / medium / strict 임계 + 같은 N 세션 paired 비교 → significance 확보.

### 더 알고 싶다면
- `docs/experiments/phase1_sufficiency_oracle_design_ko.md` — sufficiency oracle 설계 상세
- 본 PPT 의 § Slide 9 (formal definitions) 와 같이 보세요.

---

## § Slide 6 — Method: Testbed (WebShop)

### 핵심 메시지
WebShop 환경 + Qwen2.5-VL-7B + two-Python-env HTTP bridge. WebShop 이 primary testbed 인 이유는 "controllable + multi-modal + 연속 reward + replayable + 빠름" 을 모두 만족.

### 배경
**Two-Python-env HTTP bridge** 는 무엇이고 왜 필요한가? WebShop 은 2022 년 코드라 Python 3.9 + 옛날 의존성 (transformers 4.19, torch 1.11, pydantic 1.10 등) 에 묶여있습니다. 본 프로젝트의 main code 는 Python 3.11. 둘을 한 venv 에 못 넣어서 분리했습니다:
- **Python 3.9 venv**: WebShop 자체. 자기 의존성으로 FastAPI 서버 (port 8765) 띄움.
- **Python 3.11 venv**: 본 프로젝트의 driver / analysis. HTTP 로 WebShop 서버에 reset/step 보냄.
- **vllm**: 또 다른 venv. Qwen2.5-VL-7B 를 GPU 1 에 띄움 (port 8001). OpenAI-compatible chat completion API.

이 architecture 는 "복잡해 보이지만 reproducibility 측면에서 깨끗" — 각 컴포넌트가 격리되어 있어 한 venv 의 변경이 다른 venv 에 영향 안 줌.

### Why WebShop is the right primary testbed (5개 카드)
- **Multi-modal**: 매 step 에 텍스트 product description 과 product 이미지를 같이 관찰. 이미지 ablation 가능 (Phase 2 ㉖).
- **Continuous reward**: 0–1 attribute matching 점수. binary success/fail 이 아니라 부분 점수가 가능해서 budget 변화에 따른 미세 변화 측정 가능. 다른 web env (예: WebArena) 는 binary 인 경우가 많음.
- **Replayable**: 각 step 에서 trajectory fork 가 가능. sufficiency oracle 의 전제조건. WebArena 나 OSWorld 에서는 어려움.
- **Controllable**: Goal text, BM25 search 인덱스, option page 모두 source code 접근 가능. 우리가 forced_commit 정책을 안에 넣을 수 있음.
- **Fast**: 100 task × ≤ 10 step × vllm ≈ 7 분. 광범위 sweep (12 cells × budget 7개 = 84 셀) 이 1 일 안에 가능.

### 더 알고 싶다면
- `references/project_ko.md` Part 3 — testbed 결정 근거
- `scripts/setup_webshop.sh` — 환경 setup 스크립트 (재현용)

---

## § Slide 7 — Method: Conditions

### 핵심 메시지
6개 condition × budget 7개 = 42 cells 를 sweep. 각 condition 이 어떤 heritage prediction 을 테스트하는지 명시.

### 배경
**왜 6개 condition?** 각각이 본 paper 의 한 가설을 검증:
- **baseline**: ground truth (얼마나 vanilla 가 못하는가)
- **hard_truncation vs budget_prompt**: budget 을 어떻게 부여하느냐 (단순 자르기 vs prompt 에 명시) 에 따라 다른지
- **image_blind**: 이미지가 정말 도움되는지 (heritage ㉒ 검증)
- **option_aware**: 결정론적 option 처리가 strict success 에 도움되는지 (Phase 3a ㉗ 의 정적 분석에서 96/100 옵션 명시 발견)
- **asin_disambig**: 추가 LLM 호출 (한 번만, constrained-to-retrieval) 이 도움되는지 — 가장 LLM-친화적인 형태의 추가 iteration
- **synonym matcher**: 결정론적 정책을 더 똑똑하게 만들면 도움되는지

### 결과 칼럼 (오른쪽 끝)
- **baseline**: 8% loose — 거의 안됨
- **hard_truncation B=1**: ★ frontier ★ — 단 한 번 LLM + 결정론적 fallback
- **budget_prompt**: ⑮ refute (B=3 anomaly 없음)
- **image_blind**: Δreward ≈ 0 (㉒ confirm)
- **option_aware**: strict 0→47 (㉘) — 본 paper 의 strict best
- **asin_disambig**: strict 47→38 (㉚) — net-negative
- **synonym matcher**: 100/100 동일 (㉛) — null result

### 공통점 (하단 amber 박스)
모든 non-baseline condition 이 forced-commit fallback 을 wrap. 이게 없으면 low-B cell (예: B=1) 이 구조적으로 0-success 가 됨 (LLM 이 한 번 호출하고 끝나면 buy_now 까지 못 감). Fallback 이 "B step 안에 LLM 이 buy_now 안 하면 결정론적 정책이 종료" 의 안전망.

### 더 알고 싶다면
- 다음 슬라이드 (§ Slide 8) 가 fallback 의 자세한 pseudocode

---

## § Slide 8 — Method: Forced-commit fallback

### 핵심 메시지
본 paper 의 가장 중요한 methodological 결정. Naive (Phase 2) → Option-aware (Phase 3b) 두 변종.

### 배경
**왜 fallback 이 필요한가?** 슬라이드 7 의 "공통점" 박스를 자세히. 만약 B=1 이고 LLM 이 첫 호출에서 search 만 하고 끝나면, 에이전트는 결과 페이지에 도달하지만 buy_now 를 못 누르고 episode 가 끝남 → reward 0. 이렇게 되면 모든 low-B cell 이 0-success 가 되어 cost-of-pass 가 ∞. Pareto curve 가 의미 없어짐. 그래서 "B step 안에 못 끝나면 결정론적 stopping rule 발동" 을 넣어줘야 합니다.

**왜 결정론적인가?** Stochastic 또는 LLM-based fallback 을 쓰면 "B=1 이 좋은 게 LLM 덕분인가, fallback 덕분인가" 가 헷갈림. 결정론적 fallback 은 0 LLM 호출 → cost-of-pass 의 분자에 0 기여 → "B=1 의 cost 는 LLM 의 단 한 번 호출 (~300 토큰) 만" 으로 깨끗.

### Variant 1 — Naive (왼쪽, gray)
4-line pseudocode:
```
if obs has buy_now-clickable:    buy_now()
elif obs is search results:       click first ASIN
elif obs is home/search bar:      search(goal_keywords)
else:                              click first non-nav
```

특성:
- 0 LLM 호출
- 옵션 선택 안 함 (strict success ≤ 4/100 — 옵션 매칭 없이 "정확 매치" 도달은 거의 불가)
- Phase 2 의 모든 condition 이 wrap
- B=1 의 cost-of-pass(loose) = 323 토큰/success — 1000× 절감

### Variant 2 — Option-aware (오른쪽, green)
6-line pseudocode:
```
specs = extract_options(goal_text)        # color, size, fit
if obs has buy_now:                       buy_now()
elif obs is product page with options:
    for spec in specs:                     match_and_click(spec)
    buy_now()
...                                        # rest same as naive
```

`extract_options` 는 goal text 에서 색·사이즈·핏 명시 키워드를 정규식으로 뽑음. `match_and_click` 은 product page 의 clickable option 중 spec 와 매칭되는 것을 클릭.

효과:
- Phase 2 의 strict 0–3 → Phase 3b strict 47 (B=1, 같은 토큰 비용)
- ㉗: 96/100 goal 이 옵션 명시 → 옵션 처리가 dominant lever
- 본 paper 의 가장 효과적 방법론 변경

### 더 알고 싶다면
- `src/agent_budget_eval/option_aware.py` — `OptionAwareCommitter` 의 실제 코드
- `docs/experiments/phase1_sufficiency_oracle_design_ko.md` — fallback 설계 근거

---

## § Slide 9 — Formal Definitions

### 핵심 메시지
4 개 metric 의 mathematical formalism: cost-of-pass, sufficiency-point, wasted-iteration-rate, paired sign-test.

### 배경
**왜 formalism 이 필요한가?** 비공식 정의 ("토큰 / 성공") 만으로는 reviewer 가 "어떻게 정확히 measured 했나?" 를 검증 못함. 본 슬라이드는 paper 에 들어갈 정확한 수식.

### Cost-of-pass (왼쪽 위)
$$\text{cost-of-pass}(\theta) = \frac{\sum_T \text{tokens}(T)}{|\{T : \text{reward}(T) \geq \theta\}|}$$

- T 는 trajectory (한 task 의 실행 기록)
- 분자: 모든 trajectory 의 토큰 비용 합
- 분모: reward 가 threshold θ 이상인 trajectory 수

θ 는 사용자 정의:
- **loose** (>0): "조금이라도 맞춤" — 가장 관대
- **medium** (≥0.5): "절반 이상" — 중간
- **strict** (=1.0): "완벽 매치" — 가장 엄격

본 paper 는 세 threshold 모두 측정해서 결과의 robustness 확인.

### Sufficiency-point (왼쪽 아래) — 본 paper 의 새 metric
$$k^*(T, \theta) = \min \{ k \in [0, n] : \text{reward}(\text{forced\_commit}(T[:k])) \geq \theta \}$$

- T[:k] 는 trajectory 의 처음 k step
- forced_commit 은 결정론적 commit 정책 (slide 8 의 naive fallback 과 같음)
- k* 는 "이 step k 까지 본 후 결정론적으로 commit 했을 때 threshold 를 넘는 가장 작은 k"

k* = 0 이면 "에이전트가 step 0 (첫 observation 만 보고) 에 답을 알고 있었음" → **zi-known cohort**. 그 외는 zi-unknown.

WebShop 같은 replayable env 에서만 정의 가능. GAIA 처럼 외부 API/web 호출이 들어가는 env 에서는 불가능.

### Wasted-iteration rate (오른쪽 위)
$$\text{wasted\_iter}(T, \theta) = \frac{\max(0, n - k^*(T, \theta))}{n}$$

- 0 = perfect (필요한 step 만 사용)
- 1 = 모든 budget 낭비 (max-out)
- Phase 1 ㉓ 에서 평균 0.971 (zi-known cohort, loose threshold)

### Paired sign-test (오른쪽 아래)
같은 100 개 세션 (같은 goal text · 같은 seed) 을 두 condition 에서 실행 → per-session reward delta 의 부호 검정. "B=1 이 B=2 보다 통계적으로 유의미하게 좋은가?" 를 binomial sign-test 로 검증. 본 paper 의 ㉘ p≈0.04, ㉜ p≈0.007 등의 p-value 가 여기서 나옴.

### 더 알고 싶다면
- `src/agent_budget_eval/oracle.py` — sufficiency oracle 구현
- `scripts/analyze_phase3b_paired.py` — paired sign-test 구현

---

## § Slide 10 — Experiment 1: Sufficiency analysis (㉓)

### 핵심 메시지
Phase 1 결과: 70/100 task 에서 vanilla agent 는 step 0 에 이미 답을 알고 있음. 평균 wasted-iteration rate 97.1%. Heritage ⑧ 의 강력 corroborate.

### 배경
**Sufficiency oracle 이 어떻게 작동하나?** 슬라이드 9 의 정의를 다시 보면, 각 step k 에서 trajectory 를 fork 해서 결정론적 forced_commit 을 실행. "이 step 까지 본 후 결정론적으로 commit 하면 reward 가 얼마인가" 를 모든 k 에 대해 측정해서 가장 작은 valid k 를 k* 로 추출.

WebShop 의 replayability 가 핵심 enabling: env 가 fork-able 하므로 같은 시작 state 에서 여러 trajectory 를 만들 수 있음.

### Figure 2 — Per-task scatter
X 축: 실제 agent 의 final reward (0–1)
Y 축: oracle 이 step 0 (즉 search 직후) 에서 forced_commit 했을 때의 reward

핵심 시각화: **agent_reward = 0 인 점들 (X 축 위) 에서 위로 올라가는 vertical band 가 oracle ≈ 1.0 까지 닿는다**. 즉:
- Agent 는 reward 0 으로 끝나지만
- Oracle 이 같은 시작 state 에서 즉시 commit 했으면 reward ≈ 1
- → Agent 는 답을 *알 수 있었는데* 옵션 클릭 루프에 빠져 0 으로 끝남

### Loose threshold 표
- **70 / 100 task 에서 oracle 이 step 0 에 답 알고 있음** (즉 zi-known cohort 의 크기)
- Agent: 평균 reward 0.016 (거의 0), 평균 step 14.0 (max-out), 평균 토큰 23,451
- Oracle: 평균 reward 0.349 (22 배 더 좋음), 평균 step 3.0, 평균 토큰 0
- Wasted-iteration rate 0.971: 즉 답을 안 후의 budget 을 97% 낭비

### Insight (오른쪽 amber 박스)
"Bottleneck 은 stopping 이지 exploration 이 아님." 즉 에이전트는 "탐색 부족" 으로 실패하는 게 아니라 "이미 충분한 정보로 멈출 줄 모름" 으로 실패. 이게 본 paper 의 핵심 framing.

### 더 알고 싶다면
- `docs/insights/insights_ko.md` § ㉓ — 자세한 prose
- `notebooks/findings_overview.ipynb` cell 3-5

---

## § Slide 11 — Experiment 2: Pareto sweep (㉔ ㉕)

### 핵심 메시지
Phase 2 의 두 finding 을 한 슬라이드에 — **㉔**: B=1 hard_truncation 이 Pareto frontier (cost-of-pass 323 토큰 / loose-success). **㉕**: ⑮ 가 예측한 b=3 anomaly 가 실제로 없음 → refute.

### 배경
**왜 두 finding 을 같이 두나?** 둘 다 같은 sweep 데이터에서 나옴. ㉔ 는 "어느 cell 이 Pareto frontier 인가", ㉕ 는 "특정 cell (B=3) 이 anomaly 인가" 의 다른 질문이지만 같은 underlying experiment.

**Hard_truncation vs budget_prompt 차이?** 
- hard_truncation: max_steps=B 로 자르고 fallback. Prompt 변화 없음. 즉 LLM 은 자기가 budget 인 줄 모름.
- budget_prompt: + system prompt 에 "[Budget: B steps]", 매 turn 에 "[Remaining: K of N]" 추가. LLM 이 budget 알고 행동.

### Figure 3 — Pareto curve
X 축: success rate (0–1, loose threshold)
Y 축: cost-of-pass(loose), 로그 스케일 (수십–수만)

가장 왼쪽-위 점 = B=1 hard_truncation (가장 cheap + 거의 가장 정확). 모든 다른 점이 우상단으로 이동 (cost 증가, success 거의 평탄).

### Cost-of-pass 표 (오른쪽 위)
주의해서 볼 점:
- **B=1 (green): 323 토큰/loose-success** — frontier
- **B=3 (cherry): 5,834 토큰** — B=2 (3,973) 와 B=4 (7,346) 사이 깨끗하게 위치. **anomaly 없음 → ⑮ refute**.
- B=32 까지 가면 52,871 토큰. B 두 배 → cost-of-pass 두 배 (거의).

### 두 Findings (오른쪽 아래 ink box)
- **㉔ (green)**: B=1 + 결정론적 fallback 이 frontier. LLM 의 marginal contribution = search query 생성 한 번 (~300 토큰). 그 이후 모든 step 은 가치 못 더함.
- **㉕ (cherry)**: B=3 cell 직접 실행. ⑮ 의 "anti-calibration flip at b=3" 이 multi-step agent loop 에서는 generalize 안 됨. 이유 (가설): 결정론적 fallback 이 에이전트의 후반 step 행동을 dominate 해서 에이전트의 calibration 선택이 작용할 regime 이 없음.

### 더 알고 싶다면
- `docs/insights/insights_ko.md` § ㉔ + § ㉕ — 자세한 prose 와 cohort split
- `runs/phase2_consolidated.json` — 모든 cell 의 raw 결과

---

## § Slide 12 — Experiment 3: Image-blind ablation (㉖)

### 핵심 메시지
이미지를 prompt 에서 제거 → reward 변화 ≈ 0, 토큰 비용 절반. Heritage ㉒ "vanilla abstention is image-blind" 강력 confirm.

### 배경
**왜 ablation 이 image-blind 라고 불리나?** 'Ablation' 은 "한 요소를 제거해서 그 요소의 기여를 측정" 의 표준 용어. 'Image-blind' 는 "이미지를 안 보는" 의 직역. 즉 prompt 에서 `image_url` block 을 모두 제거해 LLM 이 텍스트만 받는 condition.

**왜 토큰 비용이 절반인가?** vllm 의 mm-processor 가 이미지를 prompt token 으로 변환. 한 product 이미지가 ~1000 토큰 정도. 매 step 에 여러 이미지를 보내니 절반 정도가 image tokens. 그래서 image_url block 제거 → 토큰 직접 절반.

### Stat cards (4개)
- **−0.026** (green): paired reward delta. blind − vanilla = −0.026, 즉 image-blind 가 약간 *낮은* reward. 그러나 NS (not significant).
- **p≈0.6**: paired sign-test. 50/100 tied, 23 blind better, 27 vanilla better. Binomial sign-test 의 p-value ≈ 0.6 → null hypothesis "image 가 도움 안 됨" 못 reject.
- **1/2** (amber): 토큰 비용. 매 step 에 image 토큰 ~절반.
- **0.95**: same-first-action rate. 첫 action 은 95% 같음 (둘 다 search). Fallback 이 first action 분포를 좁힘.

### Figure 4 — First-divergence step
첫 step (step 0) 에 mass 가 몰림. 즉 image-blind agent 와 with-image agent 는 step 0 부터 *즉시* 다른 action 을 고름. 그러나 reward 분포는 동일. → "이미지가 individual action 에는 영향, final reward 에는 정보 없음."

### Interpretation (오른쪽 green box)
- Agent 는 "이미지를 보고" 다른 action 을 선택 (Jaccard 0.44, 즉 action sequence 의 절반 정도가 다름)
- 그러나 final reward 분포는 동일 → 이미지가 reward 차이로 propagate 안 함
- → image-blind 가 cost-of-pass 에서 strict Pareto-better
- Heritage ㉒ confirm

### 함의
**Cost-aware design 함의**: VLM agent 에서 이미지 처리는 토큰 비용 절반을 차지하면서 reward 에 영향이 거의 없을 수 있음. 환경 별로 측정해서 image-blind 가 더 좋은지 확인하는 것이 cost-aware. 단 본 paper 의 결과는 WebShop-specific — product image 가 visually homogeneous (white background, similar lighting) 이라 정보가 적었을 가능성.

### 더 알고 싶다면
- `docs/insights/insights_ko.md` § ㉖
- `runs/phase2_image_blind_comparison_fallback_b8.json` — paired comparison data

---

## § Slide 13 — Experiment 4: Option-aware fallback (㉗ ㉘)

### 핵심 메시지
**㉗** static 분석: 96/100 goal 이 옵션 명시 → 옵션 처리가 dominant lever. **㉘** option-aware fallback: strict 0–3 → 47/100 (B=1), 같은 토큰 비용. 본 paper 의 strict best.

### 배경
**Strict success 가 왜 어려운가?** Reward = 1.0 은 모든 attribute 정확 매치 (색·사이즈·핏 모두 정확). Naive fallback 은 옵션 클릭을 안 함 — first ASIN → buy_now. 그래서 "옵션 명시된" goal 의 reward 가 ≤ 0.5 로 capped.

**Static 분석 (㉗)**: 100 개 goal text 를 정규식으로 분석. 96 개에 색·사이즈·fit 명시. 즉 옵션 매칭 안 하면 96/100 task 의 strict 가 구조적으로 불가능. Naive fallback 의 strict ceiling ≈ 4/100, 실제 0–3.

### Figure 5 — Strict Pareto
- Orange (Phase 2 naive): 거의 모든 점이 ∞ (strict success 0 → cost-of-pass 정의 안됨). B=8 정도에서 겨우 finite.
- Green (Phase 3b option-aware): 모든 B 에서 finite. **B=1 이 가장 왼쪽-위** (가장 cheap + 가장 strict).

### Strict success 표
- B=1: 47/100 ★ (strict best)
- B=2: 40/100 (B=1 보다 *낮음* — 이게 "iteration is harmful" 의 직접 증거)
- B=4: 44/100
- B=8: 45/100

### 큰 숫자 callout (오른쪽 중간 green box)
**Cost-of-pass(strict) at B=1: 647 토큰/strict-success.**
- 분자: B=1 의 평균 토큰 ~304 × 100 = 30,400. 분모: 47.
- 30,400 / 47 ≈ 647.
- Phase 0e baseline 의 strict cost-of-pass 가 1,181,000 (1 strict success / 100 task * 23k 토큰/episode * 51 — practical 한 vanilla strict 는 거의 0). 즉 1,821× 절감.

이게 본 paper 의 cumulative best 결과.

### 관찰 (하단)
B=1 dominance 는 strict 에서도 — 즉 옵션 처리만 결정론적으로 추가하면 추가 LLM iteration 은 net-negative. ㉘ 의 paired sign-test: B=1 vs B=2 에서 37 worse vs 21 better, p≈0.04. ㉜ 에서 더 자세한 p≈0.007.

### 더 알고 싶다면
- `src/agent_budget_eval/option_aware.py` — OptionAwareCommitter 코드
- `docs/insights/insights_ko.md` § ㉗ § ㉘

---

## § Slide 14 — Experiment 5: Iteration mechanism (㉜)

### 핵심 메시지
"Iteration is noise" 를 "**re-search 가 query 정보를 떨어뜨림**" 이라는 mechanism 까지 환원. p≈0.007.

### 배경
**왜 mechanism 이 중요한가?** Section 5.4 (㉘) 가 "iteration 은 net-negative" 를 보였지만, 그게 *왜* 인지가 불명확. ㉜ 가 그 왜를 답함. 답: B=2 의 step 1 에서 LLM 이 두 가지 중 하나를 함 — re-search (검색 다시) or click-ASIN (제품 클릭). 이걸 stratify 하면 re-search 만 net-negative.

### Figure 6 (full-width, 좌+우 panel)
**왼쪽 panel**: B=2 step-1 LLM action 을 두 종류로 split.
- **Re-search (n=35)**: 13/15 sessions 에서 reward delta < 0 (즉 B=1 보다 나쁨). p≈0.007 (binomial sign-test).
- **Click-ASIN (n=65)**: 19 better vs 24 worse. NS.

즉 re-search 가 "iteration 의 harm" 의 source. Click-ASIN 은 even.

**오른쪽 panel**: re-search query 길이 분포. 66% 의 re-search 가 원본 goal-derived query 보다 *짧음*. 즉 LLM 이 attribute spec 을 *떨어뜨림*.

### 구체 예시 (하단 두 박스)
**Green box (B=1 원본)**:
> "x-large lightweight long-sleeve color block hoodies men under 60"

모든 attribute (size · weight · sleeve · style · category · gender · price) 보존. BM25 가 right product 도달.

**Cherry box (B=2 LLM re-search)**:
> "long sleeve hoodies for men"

- size 누락
- lightweight 누락
- color block 누락
- price 누락

LLM 이 "더 자연스러운 query" 로 만들려고 했지만 결과적으로 정보 손실. BM25 가 noise 결과 반환.

### Mechanism summary
1. WebShop goal text 는 auto-generated, attribute spec 모두 포함
2. LLM 이 rewrite 하면 strict subset (외부 지식 없음)
3. 짧은 query 가 BM25 에서 더 noisy 한 결과
4. → reward 손실

이게 ㉞ (cohort-stratified harm) 의 mechanism 도 — hard goal 일수록 정보 손실이 더 큰 비용.

### 더 알고 싶다면
- `runs/phase3b_b2_action_breakdown.json` — raw action breakdown
- `docs/insights/insights_ko.md` § ㉜

---

## § Slide 15 — Experiment 6: Negative results (㉚ ㉛)

### 핵심 메시지
더 영리한 LLM 호출 (㉚) 과 더 영리한 결정론적 매처 (㉛) 모두 cost-of-pass 못 개선. 본 paper 가 시도한 모든 "fix attempt" 가 net-negative — frontier B=1+option-aware 변경 못 함.

### 배경
**왜 negative result 도 paper 화하나?** "내가 못 뚫은 것 = 다른 사람도 같은 이유로 못 뚫을 가능성." Reviewer 가 "이거 시도해 봤어요?" 질문할 prediction 을 미리 cover. 또한 ㉛ (synonym matcher null) 은 strict ceiling 이 ㉗ 의 정적 96/100 이 아니라 47/100 임을 확정 — 그 자체로 의미 있는 발견.

### Card 1 — ㉚ LLM ASIN re-ranking (왼쪽 cherry)
**Setup**: Phase 3b option-aware + 1 LLM call. BM25 가 반환한 ASIN 후보 (예: 5개) 중 LLM 이 best 고름. "constrained-to-retrieval" — LLM 의 외부 지식 안 쓰고 후보 안에서만 고름. 이론적으로 가장 LLM-친화적인 형태의 추가 호출.

**Result**:
- Strict: 47 → 38 (−9)
- Mean reward: 0.71 → 0.58
- Cost-of-pass(strict): ≈ 15× 악화

**Verdict**: 가장 LLM-친화적 형태조차 net-negative. **BM25 첫 결과가 LLM 선택보다 평균적으로 좋음**. Mechanism: BM25 의 text-overlap signal 이 downstream attribute-availability 의 right proxy. LLM 은 product title 만 받아서 "이 product 의 option page 에 'heather-blue' 있나?" 같은 critical predictor 를 못 계산.

### Card 2 — ㉛ Synonym matcher (오른쪽 gray)
**Setup**: OptionAwareCommitter 에 synonym table 추가. "heather grey ↔ gray", "men's ↔ men", prefix-strip 등으로 더 많은 옵션 click.

**Result**:
- n_extra_clicks: +19 (즉 19 추가 옵션 click 발생)
- Strict: 47 → 47 (no change)
- 100/100 sessions 의 reward 완전히 동일

**Verdict**: WebShop reward function 이 *exact-match* 만 credit. "heather grey" 클릭이 "gray" 매치로 인정 안 됨. 결정론적 strict ceiling 은 47, ㉗ 의 정적 96 아님. 즉 "옵션 매칭 가능 = 96/100" 과 "옵션 매칭 *credited* = 47/100" 사이의 50pp gap 은 reward function 의 strictness 로 설명.

이게 본 paper 의 honest limitation: WebShop reward 가 exact-match 라 우리 ceiling 이 47. 다른 reward function (semantic match) 에서는 매처 upgrade 가 도움될 수 있음.

### 더 알고 싶다면
- `docs/insights/insights_ko.md` § ㉚ § ㉛
- `runs/phase3d_asin_disambig/` — ASIN re-rank raw logs
- `runs/phase3di_synonym_matcher/` — matcher upgrade raw logs

---

## § Slide 16 — Experiment 7: Cohort-stratified harm (㉞)

### 핵심 메시지
㉘ 의 paired comparison (B=1 vs B=2/4/8) 을 zi-known/unknown cohort 별로 stratify. **Worse-rate 는 cohort-invariant (~63%) 이지만 magnitude 는 zi-unknown 에서 2× 큼 → hard goal 에서 iteration 이 *더* 해롭다**. Heritage ⑪ direction-refute.

### 배경
**Cohort 가 무엇인가?** Phase 1 sufficiency oracle 에서 70/100 task 가 zi-known (oracle 이 step 0 에 답 알고 있음), 30 이 zi-unknown (어려운 goal). 본 슬라이드는 ㉘ 의 sign-test 를 두 cohort 에서 따로 봄.

**왜 이 분석이 중요한가?** Heritage ⑪ ("budget hurts easy / saves hard") 가 single-image MCQ 에서 발견됨. 직관: easy 문제는 빨리 풀리니 budget 이 방해, hard 문제는 시간 더 주면 좋아짐. **이 prediction 을 multi-step agent 에서 직접 테스트** 한 결과: hard 에서 더 나쁨.

### Setup (상단 panel)
㉘ 의 paired (B=1 vs B=2/4/8) 을 cohort 별로 split. zi-known n=70, zi-unknown n=30. 각 페어에 worse-rate 와 mean Δreward 측정.

### 결과 표 (4 행)
| comparison | cohort | n | worse-rate | mean Δreward |
|---|---|---|---|---|
| B=1 vs B=2 | zi-known (easy) | 70 | 63% | −0.07 |
| B=1 vs B=2 | zi-unknown (hard) | 30 | 63% | **−0.13 (×2)** |
| B=1 vs B=4 | zi-known | 70 | 61% | −0.06 |
| B=1 vs B=4 | zi-unknown | 30 | 67% | **−0.12 (≈2×)** |

**핵심 패턴**:
- worse-rate 가 cohort 사이 거의 같음 (~63%) — 즉 *얼마나 자주* iteration 이 해로운지는 cohort 무관
- 그러나 *얼마나 큰* harm 인지 (mean Δ) 는 zi-unknown 에서 2 배

### Verdict (하단 dark box)
**Heritage ⑪ direction-refute.** ⑪ 는 "saves hard" 예측. 우리는 "iteration *더* 해롭다 hard 에서" 발견. 즉 prediction 의 부호가 반대.

**Mechanism (㉜ 와 일관)**: re-search 가 정보를 떨어뜨릴 때, 검색이 이미 어려웠던 goal (hard) 에서 정보 손실의 비용이 더 큼. Easy goal 은 BM25 robustness 로 정보 일부 잃어도 복구 가능; hard goal 은 한 번 잃으면 회복 불가.

### 더 알고 싶다면
- `runs/phase3b_iteration_harm_by_cohort.json`
- `docs/insights/insights_ko.md` § ㉞

---

## § Slide 17 — Experiment 8: Cross-domain validation (㉝)

### 핵심 메시지
HAL GAIA 리더보드 32 agents 에서 같은 Pareto 패턴 replicate. 26/32 (81%) Pareto-dominated. 6 frontier 점 모두 leaner framework. WebShop 결과의 portability signal.

### 배경
**HAL GAIA 리더보드** 는 무엇인가? Princeton 의 Holistic Agent Leaderboard. GAIA (Mialon et al., 2024) 는 multi-tool 연구 보조 task — "이 url 의 PDF 를 download 해서 표 X 의 평균 추출하고 ... " 같은 다단계 task. HAL 은 여러 agent framework + 여러 LLM backbone 의 GAIA 점수를 비교.

**왜 이게 cross-domain validation 인가?** WebShop 은 retrieval-shopping (단일 domain), GAIA 는 multi-tool research (여러 도구). 만약 WebShop 의 "iteration is noise" 가 WebShop 의 특수한 BM25 properties 때문이면 GAIA 에서는 다를 것. 같은 패턴이 GAIA 에서도 나오면 → cross-benchmark replication.

### Stat cards (4개)
- **26/32 (accent)**: Pareto-dominated agents (81%). 즉 32 agents 중 26 개가 다른 agent 에 의해 dominate (cost 더 크면서 accuracy 같거나 작음).
- **6/6 (green)**: Frontier 점이 *모두* leaner framework (HAL Generalist Agent). Iteration-heavy framework (HF Open Deep Research) 에서 frontier 점 0개.
- **14/15 (amber)**: Same-model paired. 같은 LLM backbone (Claude Sonnet, GPT-4o, Gemini, etc.) 을 두 framework 에서 모두 실행한 15 쌍 중 14 쌍에서 leaner 가 cost-of-pass 우위. 한 예외 (o3 Medium under HAL) 는 configuration anomaly 로 보임.
- **3.3× (ink)**: Median cost-of-pass advantage. 같은 모델 paired 에서 leaner 가 평균 3.3 배 더 효율적.

### Figure 7 — GAIA Pareto
X 축: accuracy (0–100%)
Y 축: cost (USD, log scale)

검은 점선 = Pareto frontier. 모든 6 frontier 점이 파란색 (HAL Generalist), iteration-heavy 인 주황색 (HF Open Deep Research) 에서 0 점.

가장 비싼 점이 가장 정확하지 않다는 것도 시각적으로 명확.

### Figure 8 — Same-model paired
좌측: 정확도 비교. 우측: cost-of-pass (log scale).
15 LLM backbone × 2 framework. 파란색 (leaner) 이 우측 panel 에서 14/15 에서 더 낮음 (cost-of-pass 좋음).

### Caveat
관찰적 (observational), 인과적 (causal) 아님. "두 framework 가 다른 agent 다" 의 confounder 있음. 같은 agent 의 budget sweep 은 Phase 4A 에서 실행 가능 (~8h GPU) — 본 paper 는 Phase 4B (관찰적) 만으로 충분하다고 판단했지만 reviewer 가 요구 시 추가 가능.

### 더 알고 싶다면
- `runs/hal_leaderboard/` — GAIA 리더보드 분석 데이터
- `docs/insights/insights_ko.md` § ㉝
- HAL leaderboard URL: principleton 의 HAL.

---

## § Slide 18 — Discussion: Why iteration fails

### 핵심 메시지
Iteration failure 의 두 갈래 mechanism: (1) information-theoretic (auto-generated goal text 의 spec-completeness), (2) retrieval-LLM mismatch (BM25 의 right proxy + LLM 의 wrong proxy).

### 배경
**왜 mechanism 분석이 paper 에 필요한가?** "iteration 이 net-negative" 를 통계적으로 보였지만 (㉘ p≈0.04, ㉜ p≈0.007), reviewer 는 "왜?" 를 묻는다. 이 슬라이드는 두 답을 제공.

### 8.1 Information-theoretic (왼쪽)
**Premise**: WebShop 의 goal text 는 auto-generated. Template 으로 부터 attribute spec (color, size, fit, price, gender) 을 모두 채워서 만든 자연어. "I'm looking for x-large lightweight long-sleeve color block hoodies for men, and price lower than 60.00 dollars." 이 문장은 모든 spec 을 *포함*.

**Implication**: 어떤 LLM rewrite 도 원본 spec 의 strict subset. LLM 은 inject 할 외부 지식 (예: "color block 은 multi-color 와 같다" 같은 매핑) 이 없음 → information-theoretic 으로 LLM rewrite 는 손해이거나 same.

**Empirical 증거**: ㉜ 에서 66% re-search 가 원본보다 짧음. ㉞ 에서 hard goal 일수록 magnitude 큼 — 정보가 이미 부족한 상태에서 추가 손실의 marginal harm 이 더 큼.

### 8.2 Retrieval-LLM mismatch (오른쪽)
**Premise**: WebShop 의 BM25 가 query 를 받으면 product title 의 text-overlap 으로 ASIN 후보 산출. BM25 의 text-overlap 신호가 downstream "이 product 의 option page 에 right attribute 있나?" 의 right proxy.

**Implication**: LLM 이 ASIN 후보들 사이에서 re-rank 하려면 product title 만 받음 (cost 절감). 그런데 필요한 predictor (product X 의 option page 에 "heather-blue" 있나?) 는 title 에서 *computable* 안 함. LLM 은 "title semantics" 라는 wrong proxy 를 사용.

**Empirical 증거**: ㉚ 에서 LLM ASIN re-rank 가 strict 47 → 38, mean reward 0.71 → 0.58. BM25 의 단순 text-overlap 이 LLM 의 title-semantics 를 이김. "high-precision text-overlap signal 을 high-noise title-semantics signal 로 trade" 이게 mismatch 의 본질.

### 함의 (paper Section 7 의 prose)
- Cost-aware agent design = LLM 호출 *수* 를 줄이는 게 아니라 LLM 의 *역할* 을 high-leverage step 에 bound. Search query 생성 = high-leverage. ASIN re-rank, attribute matching, stopping = low-leverage (결정론적 정책이 더 잘 함).
- FrugalGPT 의 multimodal 일반화. Model size 가 아닌 step type level 에 적용.
- 단 이 함의는 **retrieval-shaped 벤치마크 specific**. Coding, math, dialogue 에서는 LLM 의 self-correction 이 도움될 수 있음.

### 더 알고 싶다면
- `docs/experiments/phase5_paper_outline_ko.md` Section 7 — 이 두 mechanism 의 paper-level prose 초안

---

## § Slide 19 — Conclusion

### 핵심 메시지
**한 줄 운영 규칙**: "LLM 이 retrieval call 을 재발행하지 못하게 하라." 그 함의는 VLM agent design 의 cost-aware shift.

### 큰 callout box
이 한 문장이 본 paper 가 ship 하는 contribution. 직관:
- 한 번의 LLM-generated search query 가 retrieval-shaped 벤치마크에서 LLM 이 가치 더하는 유일한 step.
- 이후 모든 step (옵션 선택, attribute 매칭, stopping) 은 결정론적 정책이 더 잘 다룸.
- 따라서 agent design 의 핵심은 LLM 의 *역할* 을 첫 retrieval 에 bound 하는 것 — *호출 수* 를 늘리는 게 아니라.

### Implications (3개 카드)
**Shift the framing**: 기존 직관 "더 많이 iterate = 더 잘 함" 이 retrieval-shaped 벤치마크에서 틀림. Cost-aware design 의 핵심은 LLM 역할의 bound 로 framing 을 옮기는 것.

**Generalize FrugalGPT**: FrugalGPT 의 "$0.001 task 에 $0.10 모델 안 돌리기" 의 multimodal · multi-step 일반화. Model size 가 아닌 step type 단위로 LLM 호출 줄이기.

**Practical takeaway**: WebShop 같은 retrieval-shaped 벤치마크 한정 — B=1 + option-aware fallback. 다른 환경 (coding, multi-tool research) 에서는 cost-of-pass sweep 으로 다시 측정 필요. 본 paper 는 retrieval-shaped 한정의 강한 결론을 내림.

### 더 알고 싶다면
- `docs/experiments/phase5_paper_outline_ko.md` Section 7 — operational rule prose 초안
- `docs/research_summary_ko.md` § 7 — 일반화 한계 논의

---

## § Slide 20 — Novelty · Weakness

### 핵심 메시지
Honest self-review. 5개 강점 + 5개 약점.

### 강점 (왼쪽 green)
1. **Cost-of-pass for VLM agents**: Wang et al. metric 의 multi-step + multi-modal 확장. **단일 operating point 에서 budget sweep 으로 Pareto curve** — 본 paper 의 첫 contribution. 그 이전 cost-aware paper 는 단일 점만 보고.
2. **Sufficiency-point oracle**: Replayable env 에서 "답을 일찍 알고 있었나" 정량화. Heritage ⑧ 의 multi-step 검증 도구. 다른 web env (WebArena, OSWorld) 에 transfer 가능 (replayability 만 있으면).
3. **Cross-benchmark replication**: WebShop (controlled) + GAIA (observational) 에서 같은 Pareto 모양. Single-env 결과의 우연이 아닌 portability signal.
4. **Iteration mechanism analysis (㉜)**: "iteration is noise" 를 "re-search 가 query 정보 떨어뜨림" 으로 환원. Mechanism level 까지 가서 논의 가능.
5. **'우리 자신의 예측을 falsify' 의 intellectual-honesty signal**: Heritage ⑮ (b=3 flip) 을 예측 지점에서 직접 refute (㉕). 자기 비판적 paper 는 reviewer 의 신뢰 받음.

### 약점 (오른쪽 cherry)
1. **Single controlled benchmark (WebShop)**: GAIA 에서는 leaderboard 점들의 Pareto 만; 같은 agent 의 budget sweep 부재. Phase 4A (~8h GPU) 가 reviewer 요구 시 가능.
2. **Single VLM (Qwen2.5-VL-7B)**: Pixtral, LLaVA, Gemini, Claude family 에서 ㉚ 같은 결과의 cross-model 검증 미실행. ㉝ HAL 이 일부 cross-model coverage 제공 (15 LLMs).
3. **WebShop 의 BM25 dominance 가 env-specific 가능성**: Goal text 가 BM25 에 잘 tuned. "BM25 이김" 결과가 다른 retrieval substrate (dense, hybrid) 에서 shift 가능. Section 7 limitations 에 명시.
4. **Temperature=0.0 (결정론적 sampling)**: Stochastic sampling 으로 일부 iteration 회복 가능 — 미검증. 본 paper 는 결정론적 결과만 보고.
5. **HAL leaderboard 는 observational**: Different agents, not same agent at varying B. Causal claim 은 WebShop 에 의존. Section 6.3 caveat.

### Reviewer perspective
**예상 비판**:
- "WebShop 만으로 충분한가?" → ㉝ 의 cross-benchmark replication 으로 답함.
- "Qwen2.5-VL-7B 가 weak baseline 아닌가?" → 7B 가 학술 publication 표준; ㉝ 가 다양한 model 에서 같은 패턴 보임.
- "Stochastic 으로 결과 변할 수 있지 않나?" → temperature=0 결과만 보고함을 명시. Future work.

### 더 알고 싶다면
- `docs/experiments/phase5_paper_outline_ko.md` Section 7.4 — limitations prose 초안

---

## § Slide 21 — Future Work · References

### 핵심 메시지
4개 future work direction + 6개 selected references + acknowledgments.

### Future Work (왼쪽)
**Phase 4A — GAIA controlled sweep**: Qwen2.5-VL-7B 를 GAIA Level 1 50 task 에 budget sweep. ~8h GPU. 현재 우선순위 낮음 (Scope B 이미 cross-validation 제공) 이지만 reviewer 요구 시 추가.

**Multi-VLM extension**: Pixtral, LLaVA, Gemini, Claude family 에서 ㉚ 결과의 cross-model 검증. 각 family 의 retrieval-LLM mismatch 양상이 다른지. 이건 본 paper 의 약점 #2 를 직접 다룸.

**Stochastic sampling**: Temperature > 0 에서 일부 iteration 회복 여부. Sampling-based exploration 의 cost-of-pass impact. 약점 #4 를 다룸.

**Other retrieval substrates**: BM25 외의 retrieval (dense — Sentence Transformers, hybrid — BM25 + dense) 에서 LLM iteration 이 도움되는지. 약점 #3 (env-specificity) 를 다룸.

### Selected references (오른쪽)
- **Yao et al., NeurIPS 2022**: WebShop 의 원본
- **Wang et al., 2025 (2508.02694)**: Efficient Agents — cost-of-pass metric 정의 paper. 본 paper 가 차용.
- **BATS (2025, 2511.17006)**: Budget Tracker. 본 paper 의 framing competitor.
- **Mialon et al., 2024**: GAIA — cross-domain validation 의 데이터.
- **Chen et al., 2305**: FrugalGPT — cost-aware design 의 ancestor.
- **vlm_budget_eval**: 직전 프로젝트, heritage 18 finding.

### Acknowledgments (하단 dark band)
- vllm 인프라 공유 — 다른 프로젝트와 GPU 공유.
- vlm_budget_eval 의 18 개 finding 토대.
- Princeton HAL leaderboard 의 공개 데이터.

### 더 알고 싶다면
- `references/project_ko.md` Part 1 — 모든 인용의 자세한 분석
- 본 PPT (Slide 1) 의 github URL

---

# 부록: 슬라이드 간 cross-reference 빠른 매핑

| 본 PPT 의 위치 | docs/insights/insights_ko.md 의 finding | 그림 파일 |
|---|---|---|
| Slide 10 | ㉓ | phase1_oracle_vs_agent_reward.png |
| Slide 11 | ㉔ ㉕ | phase2_pareto.png |
| Slide 12 | ㉖ | phase2_image_blind_first_divergence.png |
| Slide 13 | ㉗ ㉘ | phase3b_pareto_strict.png |
| Slide 14 | ㉜ | phase3b_b2_action_stratified.png |
| Slide 15 | ㉚ ㉛ | (텍스트 표만) |
| Slide 16 | ㉞ | (텍스트 표만) |
| Slide 17 | ㉝ | hal_leaderboard_pareto.png + hal_leaderboard_paired_models.png |

---

*문서 끝.*
