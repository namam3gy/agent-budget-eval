# ROADMAP — 비용 인식 기반 VLM 에이전트의 순차적 의사결정

> 살아 있는 진행 추적 문서. **paper-scope 계획은 [`project_ko.md`](./project_ko.md)** (변경 금지에 가까운 reference), 이 문서는 그 계획 대비 현재 어디까지 왔는지 + 다음 단위 작업 + 인사이트 발굴 액션을 정리한다. 의미 있는 변화가 있을 때마다 업데이트.

마지막 업데이트: 2026-04-25 (프로젝트 초기화; Phase 0 미시작)

---

## 0. 한 줄 요약

`vlm_budget_eval/` (single-image MCQ, 18 findings ⑤–㉒)에서 pivot한 직후 프로젝트 초기화. pivot은 inference cost가 실제로 발생하는 WebShop multi-step agent loop로 실험 surface를 옮긴다. 아직 구현된 것은 없음 — Phase 0이 env wrapper와 첫 baseline을 까는 단계.

---

## 1. 현재 상태

| 항목 | 상태 | 비고 |
|---|---|---|
| Repo 골격 | ✅ | `uv init` 완료; 폴더 layout이 `vlm_budget_eval/` 컨벤션과 일치 |
| `references/project.md` (frozen plan) | ✅ | cost-of-pass framing, WebShop primary, GAIA cross-domain |
| `references/project_ko.md` | ✅ | Korean twin (Rule 7) |
| `references/roadmap.md` (이 문서) | ✅ | living tracker |
| `references/roadmap_ko.md` | ✅ | Korean twin |
| `CLAUDE.md` | ✅ | 프로젝트-specific 규칙 + `vlm_budget_eval/` heritage |
| Memory 규칙 | ⚠️ | 이 세션에 셋업 예정 |
| WebShop env 설치 | ❌ | Phase 0 |
| Vanilla baseline | ❌ | Phase 0 |
| Sufficiency-point oracle | ❌ | Phase 1 |
| Budget-conditional policy | ❌ | Phase 2 |
| WebShop Pareto 곡선 | ❌ | Phase 2 |
| GAIA cross-domain | ❌ | Phase 4 |

---

## 2. `vlm_budget_eval/` heritage — 테스트할 예측

이전 프로젝트의 18 findings ⑤–㉒는 agent loop에서 같은 wasteful behavior를 *예측*만 하고 *테스트*는 하지 못했다. 가장 직접 transferable한 예측:

- **⑧ "모델은 '이미 안다'를 인지 못 한다"** → 첫 observation에서 goal이 추론 가능한 task (예: 반환된 product title이 goal과 정확히 일치)에서 에이전트가 commit하지 않고 계속 iterate할 것이라 예측. **Phase 1 sufficiency-point 분석에서 falsifiable**.
- **⑪ "budget이 쉬운 task를 망치고 어려운 task를 살림"** → easy-goal task에 budget 추가 시 reward 감소 (revisit 후 더 나쁜 product에 commit), hard-goal task에 budget 추가 시 reward 증가 예측. **Phase 2 goal difficulty별 Pareto에서 falsifiable**.
- **⑮ "b=3에서 anti-calibration flip"** → 어떤 중간 budget에서 신중한 행동을 멈추고 낭비를 시작하는 regime 변화 예측. **Phase 2 budget sweep에서 falsifiable**.
- **㉒ "vanilla abstention은 image-content blind"** → product image를 가리는 것이 에이전트의 "commit하기 싫음" 비율을 올리지 않을 것이라 예측. **Phase 3 ablation에서 falsifiable**.

네 예측 모두 Phase 1–2의 첫 결과만으로도 directional 답을 줄 수 있을 정도로 구체적.

---

## 3. Phase 로드맵

각 phase는 독립 deliverable. Phase 0–1은 학습 불필요; Phase 3는 학습 필요할 수 있음.

### Phase 0 — Setup + 첫 vanilla baseline (목표: 3일)

목표: WebShop 설치, 우리 action/observation 인터페이스로 wrap, 100 task에서 vanilla Qwen2.5-VL-7B 에이전트 1회 실행. step별 input/output token count과 task별 최종 reward 기록 가능 확인.

- [ ] **0a. WebShop env 설치** — `pip install -e <princeton-nlp/WebShop>`. product index 로딩 확인.
- [ ] **0b. Smoke test** — 모든 action type (search, click, buy)을 사용하는 5-task scripted-policy 실행.
- [ ] **0c. Env wrapper** — `src/agent_budget_eval/env.py` — WebShop의 step API를 wrap, (text observation, image observation, action space, reward, done) 노출.
- [ ] **0d. Vanilla agent** — `src/agent_budget_eval/agents/react.py` — 단순 ReAct-style Qwen2.5-VL-7B 에이전트. step별 in/out token count.
- [ ] **0e. Baseline run** — `scripts/run_baseline_react.py` — 100-task 평가. step별 trace + 최종 reward 기록.

**Exit criterion**: ≥100 task에 대해 step별 (input_text, output_text, input_tokens, output_tokens, action, reward) JSONL이 디스크에 저장됨.

### Phase 1 — Wastefulness 측정 (목표: 4일)

목표: Phase-0 baseline에서 `wasted_iteration_rate`와 `cost-of-pass` 정의 및 측정.

- [ ] **1a. Sufficiency-point oracle** — `scripts/run_sufficiency_oracle.py` — 각 baseline trajectory에서 매 step *k*마다 fork, 에이전트에 강제 commit, 결과 reward 기록. reward ≥ θ인 가장 이른 *k* = sufficiency point.
- [ ] **1b. Wastefulness metric** — `wasted_iteration_rate = (총 step 수 − sufficiency_step) / 총 step 수`. 분포 계산.
- [ ] **1c. Cost-of-pass** — `cost_of_pass = total_tokens / max(1, n_successful_tasks)` 각 budget setting에서. Wang et al. (2508.02694) 정의 채택.
- [ ] **1d. 헤드라인 plot** — `docs/figures/phase1_wastefulness.png` — baseline의 `wasted_iteration_rate` 분포 + cost-of-pass.
- [ ] **1e. 4가지 heritage 예측 테스트** — task를 zero-info-correct cohort (analog of `vlm_budget_eval` zi_correct/zi_wrong)로 분리. ⑧, ⑪ 확인 또는 반증.

**Exit criterion**: baseline wastefulness에 대한 paper-grade Section 3.1 numbers. INSIGHTS 첫 2–3 entry.

### Phase 2 — Budget-conditional policy + Pareto (목표: 4일)

목표: 헤드라인 Pareto 곡선 생성. prompt-only budget conditioning이 cost-of-pass를 움직이는지 확인.

- [ ] **2a. Budget-prompt 에이전트** — `src/agent_budget_eval/agents/budget_react.py` — ReAct와 동일하지만 시스템 프롬프트에 `Remaining budget: N` 포함. N ∈ {1, 2, 4, 8, 16, 32} step sweep.
- [ ] **2b. Hard-truncation baseline** — 비교용; 단순 step count cap.
- [ ] **2c. Pareto plot** — `docs/figures/phase2_pareto.png` — cost vs reward 곡선.
- [ ] **2d. ⑮와 ㉒ 예측 테스트** — budget sweep에서 regime 변화? image degradation ablation이 abstention을 움직이는가?

**Exit criterion**: Pareto 곡선 figure. INSIGHTS entry 4–6.

### Phase 3 — Policy 개선 (목표: 1주)

목표: stopping classifier 또는 novelty-aware policy로 cost-of-pass 개선. Phase 2 bottleneck에 따라 방향 결정.

- [ ] **3a. Bottleneck 진단** — Phase 2가 dominant failure가 stopping (revisit)인지 exploration (skip)인지 보여줘야 함.
- [ ] **3b. 타겟형 policy 변형** — SFT 또는 DPO; 단순한 접근이 실패할 때만 full RL.
- [ ] **3c. Pareto 재실행** — 모든 budget level에서 cost-of-pass 개선 확인.

### Phase 4 — Cross-domain 검증 (목표: 4일)

- [ ] **4a. GAIA token-cost runs** — GAIA subset에서 minimal agent; HAL leaderboard와 비교.
- [ ] **4b. (선택) VisualWebArena** — Docker 셋업, baseline + budget-conditional 실행.

### Phase 5 — Paper draft (목표: 5일)

- [ ] Section 1–6, figures, related work, ablation, limitation.

---

## 4. 인사이트 발굴 backlog

| # | 행동 | 산출 | Phase |
|---|---|---|---|
| I1 | task 난이도별 `wasted_iteration_rate` 분포 | plot | Phase 1 |
| I2 | 같은 product page를 step 간 재방문하는가? | step-similarity 히스토그램 | Phase 1 |
| I3 | 같은 *search*를 두 번 요청하는가? | search-query duplication rate | Phase 1 |
| I4 | 강제 early-commit 시 어디서 reward를 잃는가? | per-attribute breakdown | Phase 1 |
| I5 | ⑧가 일반화되는가? (zi-known cohort가 WebShop에서도 더 낭비?) | cohort × wastefulness plot | Phase 1 |
| I6 | ⑪ b=1 cross-over가 일반화되는가? (저-budget이 easy goal을 망치는가?) | cohort별 budget sweep | Phase 2 |
| I7 | ⑮ flip이 일반화되는가? (어떤 budget에서 regime 변화?) | cohort × budget sweep | Phase 2 |
| I8 | ㉒ image-blindness가 일반화되는가? (product image masking이 abstain rate를 안 움직이는가?) | masked vs unmasked rates | Phase 2 |
| I9 | Cross-VLM check: LLaVA-OneVision-7B에서 같은 패턴? | 비교표 | Phase 4 |

---

## 5. 직전 결정 / open questions

- **Q1**: WebShop primary 또는 VWA primary? → **WebShop**, 2026-04-25 결정 — 운영적으로 가장 저렴, 매 step multi-modal, 연속 reward.
- **Q2**: Open vs API model? → **Open (Qwen2.5-VL-7B)**, 2026-04-25 결정 — 완전한 통제, `vlm_budget_eval/` heritage와 일치.
- **Q3**: Sufficiency oracle 비용 — 매 step trajectory fork는 O(n²). 허용 가능한 스코프? → 잠정 답: 긴 trajectory에서는 every-other-step 또는 every-third-step에서 cap.
- **Q4**: Cost unit — token count, step count, 또는 wall-clock? → token count로 시작 (Wang et al. cost-of-pass와 일치), step count도 함께 보고.

---

## 6. 다음 단위 작업 (now-doing)

→ **Phase 0a**: WebShop env 설치. upstream package (princeton-nlp/WebShop)이 이 호스트의 프로젝트 venv 안에서 깔끔히 설치되는지 확인. 실패 시 GitHub clone에서 수동 setup으로 fallback.

---

## 7. 변경 이력

| 날짜 | 변경 |
|---|---|
| 2026-04-25 | 초기 작성. 프로젝트 골격 (uv init), CLAUDE.md, project.md/_ko.md, roadmap.md/_ko.md, memory 규칙. Phase 0 미시작. |
