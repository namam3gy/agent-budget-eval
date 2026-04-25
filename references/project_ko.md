# 비용 인식 기반 VLM 에이전트의 순차적 의사결정

**핵심 결론.** 현대 agentic VLM 시스템 — Operator, Claude Computer Use, UI-TARS, OS-Atlas, 일반적인 GUI 에이전트 — 는 task 하나당 underlying VLM을 수십 번씩 호출하고, 그 토큰 예산이 종종 task 자체의 비용을 압도한다. 점점 늘어나는 evidence (BATS, Efficient Agents, BudgetMLAgent)는 그 소비의 상당 부분이 **낭비**임을 보인다 — 에이전트가 step *k*에서 commit할 정보를 이미 가졌음에도 step *3k*까지 iterate한다. 이 프로젝트가 노리는 깨끗한 연구 기회는 **task 성공률을 잃지 않으면서 그 낭비를 측정하고 줄이는** 일을, 통제 가능한 web/GUI testbed에서 하는 것이다. 주된 testbed는 `WebShop` (Yao et al., NeurIPS 2022) — live, replayable한 쇼핑 환경, 연속 reward, multi-modal observation, task당 ≤10 step. 보조적인 anchor는 GAIA via Princeton HAL leaderboard로, 이미 다양한 baseline 에이전트의 token-cost-vs-accuracy 점이 공개되어 있다.

이 프로젝트는 `vlm_budget_eval/`의 자연스러운 후속이다. 그쪽에서는 18개 발견(⑤–㉒)으로 **single-image MCQ 같은 단순 task에서도** 모델이 "이미 안다"를 인지하지 못하고, budget이 생기는 순간 abstention 방향이 뒤집히고, 답을 결정할 때 image content를 무시한다는 점을 정량화했다. agent-loop pivot은 그 진단 발견을 toy MCQ에서 끌어내어, 이 연구 라인을 처음에 동기 부여했던 user-facing inference economics에 실제로 부합하는 setting으로 옮긴다.

---

## Part 1 — 문헌 리뷰

### Thread A: Web/GUI 에이전트 벤치마크

이 분야의 성숙한 벤치마크는 사실성과 실험 통제의 trade-off를 따라 갈린다. **WebShop** (Yao et al., NeurIPS 2022, 2207.01206)은 가장 깨끗한 통제 환경이다 — 12k goal × 1.18M product의 합성 쇼핑 사이트, Python lib에 모두 로컬 호스팅, attribute matching 기반 연속 reward (0–1). **WebArena** (Zhou et al., ICLR 2024, 2307.13854)와 그 multimodal 확장 **VisualWebArena** (Koh et al., ACL 2024, 2401.13649)는 Docker 내에서 동작하는 실제 multi-site 환경 — Reddit, GitLab, OSS shopping. **OSWorld** (Xie et al., NeurIPS 2024, 2404.07972)와 **OSWorld-Human** (2506.16042)은 VM 기반 데스크톱 OS 자동화로 한 발 더 나아간다. **Mind2Web** (Deng et al., NeurIPS 2023, 2306.06070)은 137 사이트에 걸친 2350 web task의 정적 데이터셋으로 action sequence annotation을 가진다 — offline 분석엔 이상적이지만 live env는 없음. **GAIA** (Mialon et al., 2311.12983)는 466-task assistant 벤치마크이며 Princeton HAL leaderboard를 통해 token-cost accounting을 first-class로 가진다.

이 프로젝트의 요구에 가장 맞는 starter는 WebShop이다: 인프라 최소(Python 설치, Docker 불필요), 연속 reward, multi-modal page, ~10-step trajectory가 100-task 실행 시 수십 분 안에 끝난다. WebArena/OSWorld는 paper-relevant이지만 운영적으로 무겁다 — metric과 method가 안정된 후 다룬다.

### Thread B: 비용 인식 기반 test-time scaling과 tool-use 효율성

텍스트 LLM 커뮤니티는 budget-aware test-time scaling을 first-class 연구 영역으로 만들었다. **L1 / LCPO** (Aggarwal & Welleck, CMU 2025, 2503.04697), **TALE** (Han et al., ACL Findings 2025, 2412.18547), **Elastic Reasoning** (Xu et al., Salesforce 2025, 2505.05315), **AdaCoT** (Lou et al., 2505.11896)는 RL로 prompt에 명시된 길이를 honor하거나 복잡한 query에서만 CoT를 trigger하도록 학습한다. **Chain of Draft** (Xu et al., Zoom, 2502.18600)는 reasoning step을 압축한다. **s1 / budget forcing** (Muennighoff et al., EMNLP 2025, 2501.19393)은 가장 저렴한 baseline — prompt에 budget을 prepend하고 overflow 시 truncate. Sui et al. **"Stop Overthinking" survey** (TMLR 2025, 2503.16419)와 Feng et al.의 multimodal-aware survey (2503.21614)는 multimodal gap을 명시적으로 확인한다.

에이전트 측에서, **FrugalGPT** (Chen, Zaharia, Zou, TMLR 2024, 2305.05176), **RouteLLM** (Ong et al., ICLR 2025, 2406.18665), **Hybrid LLM** (Ding et al., ICLR 2024, 2404.14618), **AutoMix** (Madaan et al., NeurIPS 2024, 2310.12963)는 cheap/expensive 모델을 cascade한다. **BudgetMLAgent** (Gandhi et al., 2411.07464)는 tool-call count를 hard cap한다. **Efficient Agents / cost-of-pass** (Wang et al., 2508.02694)는 GAIA에서 OWL 성능의 96.7%를 유지하면서 cost-of-pass를 28.4% 낮춘다 — 이 프로젝트가 채택해야 할 *바로 그* metric vocabulary. **BATS / Budget Tracker** (2511.17006, 2025년 11월)는 LLM web-search agent를 위한 unified token+tool-call cost metric을 도입했다 — 가장 중요한 framing competitor; 이 프로젝트는 BATS가 모델링하지 않는 image + multi-step environment cost 구조를 가진 multimodal counterpart로 자신을 positioning해야 한다.

### Thread C: VLM 에이전트 학습 (배포 측면)

상용 VLM 에이전트 — **Operator** (Anthropic), **Claude Computer Use**, **CogAgent** (Hong et al., CVPR 2024 Highlight, 2312.08914), UI-guided visual-token pruning을 갖춘 **ShowUI** (Lin et al., CVPR 2025, 2411.17465), **UGround** (Gou et al., ICLR 2025 Oral, 2410.05243), **OS-Atlas** (Wu et al., ICLR 2025, 2410.23218), **Aguvis** (Xu et al., ICML 2025, 2412.04454), **UI-TARS** (2501.12326), **UI-TARS-2** (2509.02544) — 는 각자 production scale에서 토큰을 소비한다. 이들 중 어느 paper도 다양한 budget 조건 하에서 자신의 에이전트의 cost-vs-accuracy Pareto frontier를 보고하지 않는다; 단일 operating point만 보고한다.

이 프로젝트의 contribution은 그 gap을 채울 수 있다 — 어떤 production 시스템에서도 wasteful iteration을 표면화시키는 *evaluation protocol*을 제공함으로써.

### Thread D: 에이전트의 calibration, stopping rule, information sufficiency

관련 LLM/VLM calibration 문헌은 잘 정리되어 있다: **R-Tuning** (Zhang et al., NAACL 2024 Outstanding, 2311.09677), Effective Reliability Φ metric을 갖춘 **Reliable VQA** (Whitehead et al., ECCV 2022), **MM-UPD** (Miyai et al., ECCV 2024, 2403.20331), **AbstentionBench** (Kirichenko et al., 2506.09038, reasoning fine-tuning이 abstention을 *악화*시킨다는 발견). information-seeking dialogue: **CLAM** (Kuhn et al., 2212.07769), **Self-Ask** (Press et al., EMNLP Findings 2023, 2210.03350), **MediQ** (Li et al., NeurIPS 2024, 2406.00922).

`vlm_budget_eval/`의 18개 발견(⑤–㉒)은 이런 calibration 개념을 single-image MCQ에서 operationalize한다. 이를 multi-step agent loop로 가져가는 것이 자연스러운 확장이다.

### Thread E: 직계 heritage — `vlm_budget_eval/`

`vlm_budget_eval/`는 INSIGHTS ⑤–㉒에서 단순 ScienceQA + V*Bench MCQ setup에서 frontier VLM이 다음을 한다고 기록했다:
- 답을 이미 알고 있든 진짜 모르든 거의 같은 양의 정보를 요청한다 (⑧, ⑫).
- 두 코호트의 budget-accuracy 곡선이 b=1에서 정확히 교차한다 (⑪).
- b=3을 기점으로 abstention 방향이 anti-calibrated로 뒤집힌다 (⑮).
- image-required task에서도 abstain 결정 시 image content를 무시한다 (⑯, ㉒).

이 발견들은 multi-step agent loop에서도 같은 wasteful behavior를 예측 — 하지만 실제로 테스트하지는 않았다. 현 프로젝트의 임무는 그 예측을 실제 agent task에서 구체적이고 측정 가능한 형태로 만드는 것.

---

## Part 2 — 갭 분석

### 진정한 novelty

우선순위 순서로 세 contribution:

**1. VLM web/GUI 에이전트를 위한 cost–performance Pareto 평가 프로토콜.** 기존 work는 단일 operating point (단일 cost setting에서의 success rate)을 보고한다. 이 프로젝트는 Pareto frontier를 보고한다. 헤드라인 scalar는 `cost-of-pass = total_tokens / n_successful_tasks` (Wang et al., 2508.02694), budget sweep 전반에 걸쳐 측정. 진단용 scalar는 `wasted_iteration_rate` (sufficiency 이후 step 수 / 총 step 수)와 `budget_compliance_rate` (실제 cost ≤ 부여된 budget인 trajectory %).

**2. 에이전트 trajectory를 위한 "sufficiency point" 추정기.** wastefulness 측정의 자연스러운 어려움은 trajectory 안에서 에이전트가 commit할 충분한 정보를 가진 시점을 식별하는 것. 이 프로젝트는 oracle 기반 추정기를 제안: 각 step에서 trajectory를 fork, 에이전트에 강제 commit, 결과 답이 성공이었을지 확인. forced commit이 성공하는 가장 이른 step = sufficiency point. wastefulness = 총 step 수 − sufficiency step. WebShop에서는 env가 replayable이므로 구현 가능.

**3. WebShop에서 task 성공을 잃지 않으면서 cost-of-pass를 개선하는 budget-conditional policy.** 학습 측 contribution: 명시적 budget conditioning + sufficiency-aware stopping으로 학습된 에이전트가 모든 budget level에서 vanilla 에이전트의 cost-of-pass를 능가. 고려할 방법: budget-prompt forcing (저렴), DPO over (high-cost-correct, low-cost-correct) pair (중간), GRPO with explicit cost penalty (비싸지만 가장 이길 가능성 높음).

### 가장 심각한 scoop risk

- **BATS** (2511.17006)는 가장 큰 framing competitor. tool-augmented LLM 에이전트를 위한 budget-aware test-time scaling을 web search에서 다룸. 차별화: visual observation token은 cost 구조가 다르고 (screenshot은 해상도에 따라 수백~수천 token), multi-step image stream은 BATS가 모델링하지 않는 partial-observability 차원을 도입. WebShop에서의 Pareto framing은 점령되지 않음.
- **Efficient Agents / cost-of-pass** (2508.02694)는 이 프로젝트가 채택해야 할 metric을 도입. "WebShop에서 Pareto sweep을 통한 *VLM* 에이전트의 cost-of-pass"로 positioning, 명확하게 인용.
- **BudgetMLAgent**는 train time에 tool call cap, test time이 아님; 직접 overlap 없음.
- 상용 VLM 에이전트 paper (UI-TARS-2, OS-Atlas)는 downstream target이지 competitor 아님.

---

## Part 3 — 구체 실험 계획 (대략; ROADMAP 진행에 따라 정제)

### 기본 setup

- **Env**: WebShop (princeton-nlp/WebShop). goal/product index 사전 빌드. task당 평균 ~10 step. 빠른 iteration용 100-task 평가 subset; 최종은 12k 전체로 확장.
- **Model**: Qwen2.5-VL-7B-Instruct (open, `vlm_budget_eval/`와 일치). 선택적 secondary: scaling용 Qwen2.5-VL-32B, cross-VLM check용 LLaVA-OneVision-7B.
- **하드웨어**: 1× H200으로 7B inference 충분; RL이 들어가면 4× H200에서 학습.

### Phase 0 — Setup과 첫 baseline
- WebShop 설치, 5-task smoke-test, 프로젝트 venv 안에서 env 동작 확인.
- WebShop env를 우리 action/observation 인터페이스로 wrap, budget-tracking layer 호환되도록.
- 100 task에서 vanilla 에이전트(Qwen2.5-VL-7B + 단순 ReAct prompt) 1회 실행. 기록: task당 step count, step당 token count (input+output), 최종 reward.

### Phase 1 — Wastefulness 정의 및 측정
- **Sufficiency-point oracle** 구현: 각 step *k*에서 trajectory fork, 에이전트에 강제 commit (현재 정보로 search + buy), 최종 reward 기록. reward ≥ threshold인 가장 이른 *k* = sufficiency point.
- baseline의 `wasted_iteration_rate` 분포 계산. 첫 헤드라인: "WebShop의 vanilla VLM 에이전트는 successful task당 X step 낭비".
- baseline `cost-of-pass` 계산.

### Phase 2 — Budget-conditional policy
- 매 step 시스템 프롬프트에 budget number 추가 (`Remaining steps: N` 또는 `Remaining tokens: T`). 관대한 값(=full)부터 빡빡한 값까지 budget sweep.
- budget vs cost-of-pass와 reward 그리기. Pareto curve가 헤드라인 figure.
- 두 cheap baseline과 비교: (a) 고정 step count에서 hard truncation, (b) 무작위 early-stop probability.

### Phase 3 — Policy 개선
- Phase 2가 보여주는 것에 따른 두 path:
  - bottleneck이 **stopping** (모델이 sufficiency를 지나도 계속 가고 싶어함)이면, (state, "강제 commit이 성공했을지?") pair에서 stop classifier 학습.
  - bottleneck이 **redundant exploration** (모델이 본 product page 재방문)이면, information-novelty estimator 학습 후 정책에 condition.
- 둘 다 full RL/GRPO 고려 전에 SFT 또는 DPO로 구현 가능.

### Phase 4 — 도메인 간 검증
- Pareto evaluation을 GAIA (HAL leaderboard alignment)와 {VisualWebArena, OSWorld} 중 하나에서 재실행.
- WebShop 발견이 일반화되는지 확인 또는 반증.

### Phase 5 — Paper draft
- Section 3 motivation: `vlm_budget_eval/` 18 발견을 preliminary diagnostic으로 인용.
- Section 4 method: budget-conditional policy + sufficiency-point oracle.
- Section 5 evaluation: WebShop Pareto + GAIA cross-domain check.

---

## Part 4 — Paper framing

세 candidate title:
1. **"Cost-of-pass for VLM agents: a Pareto evaluation on WebShop"** — methodological, EMNLP-style.
2. **"Knowing when to stop: budget-conditional policies for multimodal web agents"** — narrative, ⑮ anti-calibration과 연결.
3. **"Frugal eyes on the web: Pareto-optimal stopping for VLM agents"** — 기억에 남고, FrugalGPT lineage와 align.

주된 venue: **EMNLP 2026** (6월 deadline). Calibration/abstention/efficiency paper가 자연스럽게 fit. 백업: policy-learning component가 method-heavy contribution으로 성숙하면 NeurIPS 2026.

수락의 가장 큰 단일 predictor는 reviewer가 page 1에서 어떤 competitor paper도 만들 수 없는 Pareto curve를 보는지 — 현 VLM agent paper는 단일 operating point 보고; 우리는 곡선 보고.

## 결론

`vlm_budget_eval/`에서 `agent_budget_eval/`로의 pivot은 empirical methodology(budget conditioning, sufficiency-aware stopping, image-blindness diagnostics)는 유지하고 실험 surface를 inference cost가 실제로 발생하는 multi-step agent loop로 옮긴다. WebShop은 운영적 단순성과 연속 reward로 starter로 적합; GAIA via HAL은 cross-domain anchor로 적합. 이전 프로젝트의 18 발견은 헤드라인이 아니라 Section 3 motivation이 되고, 헤드라인은 현 VLM agent token consumption의 얼마가 wasteful한지 정량화하는 Pareto frontier curve가 된다.
