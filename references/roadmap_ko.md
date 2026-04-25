# ROADMAP — 비용 인식 기반 VLM 에이전트의 순차적 의사결정

> 살아 있는 진행 추적 문서. **paper-scope 계획은 [`project_ko.md`](./project_ko.md)** (변경 금지에 가까운 reference), 이 문서는 그 계획 대비 현재 어디까지 왔는지 + 다음 단위 작업 + 인사이트 발굴 액션을 정리한다. 의미 있는 변화가 있을 때마다 업데이트.

마지막 업데이트: 2026-04-25 (Phase 2 + 3 완전히 닫힘; ㉘–㉛ landed; 누적 결론: WebShop 에서 agent loop 는 잘못된 추상화)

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
| WebShop env 설치 | ✅ | Phase 0 |
| Vanilla baseline | ✅ | Phase 0e |
| Sufficiency-point oracle | ✅ | Phase 1 (㉓) |
| Budget-conditional policy | ✅ | Phase 2 (㉔, ㉕) |
| WebShop Pareto 곡선 | ✅ | Phase 2 (㉔) |
| Image-blind ablation | ✅ | Phase 2d (㉖) |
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

**아키텍처 노트 (2026-04-25)**: WebShop의 2022년대 핀 (`torch==1.11.0`, `transformers==4.19.2`, `spacy==3.3.0` + Cython subdeps의 cp38 wheel drop)은 우리 Qwen2.5-VL 스택 (`torch>=2.6`, `transformers>=4.46`)과 같은 venv에 공존 불가. 따라서: WebShop은 자체 uv-managed Python 3.9.x venv (`/mnt/ddn/prod-runs/thyun.park/src/WebShop/.venv/`)에서 portable Adoptium Temurin JDK 11 (no sudo, no conda)와 함께 동작. 우리 프로젝트 venv는 thin HTTP bridge로 통신. 아래 Q5 참조.

- [x] **0a. WebShop env 설치** — 2026-04-25 완료:
  - [x] 0a-i. `princeton-nlp/WebShop`을 `/mnt/ddn/prod-runs/thyun.park/src/WebShop/`에 clone.
  - [x] 0a-ii. Adoptium Temurin JDK 11 (portable tarball)을 `WebShop/jdk-11/`에 + `WebShop/` 내부에 `uv venv --python 3.9.25 .venv`.
  - [x] 0a-iii. `agent_budget_eval/scripts/webshop_requirements.txt` 설치 (PyPI placeholder `env`/`train` 제거; `Werkzeug<3`, `pydantic>=1.10,<1.11`, `setuptools<81`, `pip`, `faiss-cpu==1.7.4` 추가; `spacy 3.3.0 → 3.4.4` 업그레이드 — Py3.9 typing 호환).
  - [x] 0a-iv. upstream `setup.sh` 본문 수동 실행 (conda skip): small dataset 다운로드 (`items_shuffle_1000.json`, `items_ins_v2_1000.json`, `items_human_ins.json`), spaCy `en_core_web_sm` (`_lg`가 아님 — `goal.py`에서 `_sm`만 `spacy.load`), pyserini로 BM25 index 4종 (`indexes/`, `indexes_100/`, `indexes_1k/`, `indexes_100k/`).
  - [x] 0a-v. FastAPI bridge `scripts/webshop_server.py` (WebShop venv에서 실행) — `/info`, `/reset`, `/step`, `/close`. Image endpoint은 0c로 미룸 (`WebAgentSiteEnv` Selenium 또는 product `image_url` 추출 필요).
  - [x] 0a-vi. `requests` 기반 client `src/agent_budget_eval/env_client.py` — smoke로 `/reset`이 goal observation 반환, `/step('search[shoes]')`이 1k subset에서 39-result page 반환 확인.
- [x] **0b. Smoke test** — 2026-04-25 완료. `scripts/run_scripted_smoke.py`이 buy_now > search > first-non-nav-clickable policy를 bridge 통해 실행. 5/5 episode가 `done` 도달, mean steps=3.0, mean reward=0.264, trajectory는 `runs/phase0b_smoke/<UTC>/trajectories.jsonl`. bridge가 두 action type (search[query], click[token])을 round-trip하고 non-zero reward를 emit하는 것 확인. 편의 wrapper: `scripts/start_webshop_server.sh`.
- [x] **0c. Env wrapper** — 2026-04-25 완료. `src/agent_budget_eval/env.py` (`WebShopEnv` + `Observation` + `StepInfo`)이 bridge client + items 카탈로그를 wrap. 이미지 URL은 두 경로로 surface: (i) observation text에서 모든 ASIN을 파싱 후 `items_shuffle_1000.json`에서 lookup (multi-result 검색 페이지 커버); (ii) ASIN이 안 나오면 (product page는 제품명만 echo) 가장 최근의 `click[bxxx]` ASIN으로 fallback — env wrapper가 `_focused_asin` 추적. `tests/test_env.py`은 pure helper + bridge-required integration test 2개 커버, 6개 모두 pass. Q6은 옵션 (a) (catalog `image_url`, no Selenium)로 결정.
- [x] **0d. Vanilla agent** — 2026-04-25 완료. **Action-only** prompt (ReAct CoT 없음), `src/agent_budget_eval/agents/vanilla.py`. Backend: vllm 0.19.1 OpenAI-compatible server on GPU 1 port **8001** (8000은 `evo_agents`의 Qwen2.5-32B 사용 중), `scripts/start_vllm.sh`로 시작. `Observation.image_urls` 전부를 image_url 블록으로 전달 (검색 결과 N개 thumbnail, 상품 페이지 1개). Token count는 `response.usage.{prompt_tokens,completion_tokens}` (이미지 토큰 포함). pure test 12개 + 2-task end-to-end smoke (`scripts/run_vanilla_smoke.py`) ~ episode당 12k prompt / 130 completion 토큰. 모델은 올바른 상품을 고른 후 옵션-click 루프에 빠짐 — heritage finding ⑧의 직접 발현 — Phase 1 baseline 데이터로 보존하고 "고치지" 않음.
- [x] **0e. Baseline run** — 2026-04-25 완료. `scripts/run_vanilla_baseline.py`이 100 task를 vllm + WebShop infra에서 7.4분에 실행. `scripts/analyze_phase0e.py`로 집계. **헤드라인 (`runs/phase0e_baseline/20260425T132434Z/summary.json`)**: done rate **8%**, reward threshold **{>0, ≥0.5, =1.0}**에서 success rate **8% / 4% / 2%**, **cost-of-pass = 295k / 591k / 1181k 토큰/success** (Wang et al. 2508.02694). Mean reward 0.046, mean 14.04 steps/episode (대부분 max 15에서 멈춤), mean 23 k prompt + 184 completion 토큰/episode, parse-failure rate **0%**. 92% 실패 모드는 Phase 0d smoke의 option-click 루프가 이어진 것 — Phase 1 sufficiency oracle (설계: `docs/experiments/phase1_sufficiency_oracle_design.md`)이 그 14 step 중 몇 개가 wasted였는지 정량화 예정.

**Exit criterion**: ≥100 task에 대해 step별 (input_text, output_text, input_tokens, output_tokens, action, reward) JSONL이 디스크에 저장됨. ✅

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

- [x] **2a. Budget-prompt 에이전트** — `src/agent_budget_eval/agents/budget_conditioned.py` (action-only, `STEP BUDGET` 시스템 프롬프트 + 매 턴 `[Remaining steps: K of N]` 사용자 헤더). N ∈ {1, 2, 4, 8, 16, 32} sweep.
- [x] **2b. Hard-truncation baseline** — 같은 `VanillaAgent`에 `max_steps=B`. 두 조건 모두 같은 강제 커밋 fallback (`commit_on_exhaust=True`)을 wrap — 낮은 B 셀이 구조적으로 0-성공이 되지 않게.
- [x] **2c. Pareto plot** — `docs/figures/phase2_pareto.png`, `phase2_tokens_vs_budget.png` 등. cost-of-pass 가 B 에 따라 거의 지수적으로 증가; B=1 이 ~300–400 토큰 / loose-success로 Pareto-optimal.
- [x] **2d. ⑮와 ㉒ 예측 테스트** — ⑮ refuted (cost-of-pass에 regime change 없음); ㉒ 강하게 corroborated (image-blind ablation: 95/100 same reward, mean delta +0.009, half the tokens).

**Exit criterion**: Pareto 곡선 figure. INSIGHTS entry ㉔ ㉕ ㉖. ✅ 2026-04-25 모두 landing.

**Headline**: 강제 커밋 fallback 만으로 cost-of-pass가 ~1000× 떨어짐 (323 k → 323 토큰 at B=1 hard_truncation); 예산은 B 전체에서 일률적으로 hurt; LLM 의 가치 기여는 search-query 생성, iterative decision-making 이 아님. 전체 표는 ㉔ 참조.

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
- **Q5**: WebShop 설치 경로 — 프로젝트와 venv 공유, 또는 분리? → **분리**, 2026-04-25 결정 — dep 충돌 회피 불가 (WebShop은 `torch==1.11.0` / `transformers==4.19.2` / Python 3.8.13 요구, 우리 스택은 Qwen2.5-VL 위해 `torch>=2.6` / `transformers>=4.46` 필요). WebShop은 자체 uv venv (Python 3.9.x — upstream은 3.8.13이지만 spacy 3.3.0의 transitive Cython deps가 2024년 이후 cp38 x86_64 wheel을 drop)에서 portable Adoptium JDK 11과 함께 실행. 프로젝트 venv는 thin HTTP bridge로 연결.
- **Q6** (open): Image observation 전략 — (a) JSON 카탈로그에서 product `image_url`을 observation 시점에 fetch (lightweight, Amazon link stale 가능), (b) `html` mode + Selenium으로 실제 페이지 렌더 (heavy, Chrome 필요), (c) WebShop의 optional pre-extracted ResNet feature 파일 (raw image 없음, VLM input 깨짐). → 잠정: (a) 우선, link가 너무 죽었으면 (b)로 fallback. Phase 0c에서 결정.

---

## 6. 다음 단위 작업 (now-doing)

→ **Phase 4 / Paper draft (next-up)**: Phase 2 + 3 모두 완료. ㉛ 이 동의어 매처 질문을 닫음 — 무료 결정론적 upgrade 도 strict 를 47 위로 못 올림 — WebShop 의 reward 함수가 정확한 attribute 매치를 요구, approximate 매치는 credit 안 함. B=1 + OptionAwareCommitter cell 이 이 benchmark 의 실현 가능한 Pareto-optimal 점.

- [x] **3a. Strict-threshold 진단** — ㉗.
- [x] **3b. Option-aware policy variant** — ㉘ (B=1 best). ㉙ decomposition. ㉚ ASIN-disambig negative result.
- [x] **3d-i. 동의어 / 접두사-strip 매처** — ㉛. Strict 성공 47 그대로; 매처는 더 많이 click 하지만 WebShop 의 exact-match reward 가 credit 안 함.
- [ ] ~~3c. Cross-VLM check~~ — ㉚ 의 결과로 *deprioritised*.
- [ ] **4a. GAIA token-cost runs** *(stretch)* — GAIA subset 의 minimal agent 로 "iteration is noise" 가 WebShop 외에서 generalize 하는지 검증.
- [ ] **5. Paper draft** — ㉔ ㉕ ㉖ ㉘ ㉚ ㉛ 이 헤드라인. Section 3 = Phase 1 ㉓; Section 4 = Phase 2 budget sweep + cohort split + image-blind; Section 5 = Phase 3 옵션 인식 + ASIN-disambig negative + matcher-doesn't-help; Section 6 = related work + limitations (특히: BM25 retrieval set 이 latent bound; WebShop reward 가 exact-match).

**Phase 2 + 3 누적 결론** (최종, 9 개 cell × 100 session 후): **WebShop 에서 agent loop 는 잘못된 추상화. LLM 생성 검색 query 한 번 + 결정론적 옵션 인식 stopper 가 cost-of-pass(strict) Pareto 경계 (strict-success 당 647 토큰) — 테스트한 모든 추가 LLM step 은 모든 metric 에서 net-negative.**

---

## 7. 변경 이력

| 날짜 | 변경 |
|---|---|
| 2026-04-25 | 초기 작성. 프로젝트 골격 (uv init), CLAUDE.md, project.md/_ko.md, roadmap.md/_ko.md, memory 규칙. Phase 0 미시작. |
| 2026-04-25 | Phase 0a 시작. two-env + HTTP bridge 아키텍처 결정 (Q5). WebShop을 sibling dir에 clone; Adoptium Temurin JDK 11과 함께 Python 3.9.25 uv venv 셋업. Phase 0a를 sub-step i–vi로 확장. Image observation 전략을 open Q6로 추가. |
| 2026-04-25 | Phase 0a 완료. upstream requirements.txt 외 7가지 dep 패치 해결 (Werkzeug<3, pydantic 1.10, setuptools<81, pip, faiss-cpu 1.7.4, spacy 3.4.4, en_core_web_sm vs lg) — `webshop_install_notes.md`에 캡처. Bridge `scripts/webshop_server.py` (FastAPI) + client `src/agent_budget_eval/env_client.py` (requests) round-trip 검증. 다음: Phase 0b. |
| 2026-04-25 | Phase 0a setup을 idempotent reproducer `scripts/setup_webshop.sh`로 굳힘 (재실행은 no-op). Phase 0b 완료: scripted-policy `scripts/run_scripted_smoke.py`, 5/5 episode done, mean reward 0.264. 편의: `scripts/start_webshop_server.sh`. 다음: Phase 0c (env wrapper + image observation). |
| 2026-04-25 | Phase 0c 완료: `src/agent_budget_eval/env.py` (`WebShopEnv`/`Observation`/`StepInfo`), text-ASIN 파싱과 product page용 `_focused_asin` fallback으로 image URL surface. 6/6 test pass (pure 4 + bridge-required 2). Q6 결정 (옵션 a). 다음: Phase 0d (vanilla VLM agent). |
| 2026-04-25 | Phase 0d 완료: vllm 0.19.1 + Qwen2.5-VL-7B-Instruct on GPU 1 port 8001 (8000은 evo_agents 사용). Vanilla action-only agent (`src/agent_budget_eval/agents/vanilla.py`) + `scripts/run_vanilla_smoke.py`. pure test 12개 + 2-task end-to-end smoke 통과; 0/2가 `done` 도달 — 올바른 상품 고른 후 옵션-click 루프 (heritage ⑧, baseline 데이터로 보존). ~12k prompt / 130 completion 토큰 / episode. 다음: Phase 0e (100-task baseline). |
| 2026-04-25 | Phase 0 완료. 0e baseline: live vllm + bridge stack에서 7.4분에 100 task. Done rate 8 %, cost-of-pass 295 k 토큰 (loose) / 591 k (medium) / 1181 k (strict, perfect-match). 실패의 92 %는 option-click 루프. 0e 중 vllm tuning: `--mm-processor-cache-gb 0` (vllm 0.19.1 mm-cache `AssertionError` 우회) + `--mm-processor-kwargs '{"max_pixels": 200704}'`으로 이미지 토큰을 32 K context 안으로. Phase 1 sufficiency-oracle 설계는 `docs/experiments/phase1_sufficiency_oracle_design{,_ko}.md`에 landing. 다음: oracle 구현 + wasted-iteration-rate 분포 생성. |
| 2026-04-25 | Phase 1 완료 (full, n=100). Pilot (n=10)에서 heritage ⑧ dramatic하게 corroborate; full run으로 firm: **70 / 100 zi-known**, loose threshold에서 mean wasted_iteration_rate **0.971**; zi-known cohort에서 oracle은 22배 reward를 ~3 자릿수 낮은 step cost로 획득. Cost-of-pass 이론적 floor ≈ 9 k 토큰 / loose-success (vanilla baseline 대비 34배). Oracle replay 위해 deterministic session으로 0e baseline 재실행; `docs/figures/phase0e_*.png` 갱신. 새 `docs/figures/phase1_*.png` (3개)이 헤드라인 Section 3 plot. Pre-executed notebook 업데이트. Finding ㉓ (`docs/insights/insights{,_ko}.md`)이 firm. 다음: Phase 2 budget conditioning. |
| 2026-04-25 | Phase 2 sweep + image-blind 완료 (12 sweep cell × n=100 + 1 ablation × n=100). 새 스크립트: `run_phase2_sweep.py`, `run_phase2_all.sh` (vllm-resilient), `run_phase2_recovery.sh` (실패한 cell 재실행), `run_phase2_finalize.sh` (image-blind + analyses + cleanup), `analyze_phase2.py`, `analyze_phase2_cohorts.py`, `analyze_image_blind.py`, `phase2_consolidate.py`, `quick_summary.py`. 두 조건 모두 강제 커밋 fallback (`commit_on_exhaust=True`)을 wrap — 낮은 B cell 이 구조적으로 0-성공 되지 않게. sweep 도중 공유 vllm 이 이웃 스크립트의 시작에 의해 죽었고 recovery driver 가 B=2 ht 부터 B=32 ht 까지 VLLM_GPU_UTIL=0.35 로 이어받음. `docs/figures/phase2_*.png` (9 개)이 Section 4–5 헤드라인 plot. Findings ㉔, ㉕, ㉖ in `docs/insights/insights{,_ko}.md`. Heritage tally: ⑧ corroborated, ⑪ partially corroborated (cohort × prompt level), ⑮ refuted on this testbed, ㉒ strongly corroborated. **Headline: B=1 + fallback 이 cost-of-pass = 323 토큰 / loose-success 도달 — Phase 0e baseline 의 1000 ×↓; 예산은 B 전반에서 거의 단조적으로 *hurt* 한다.** 다음: stopping 이 더 이상 bottleneck 이 아니므로 Phase 3 를 strict-threshold attribute matching 으로 retarget. |
| 2026-04-25 | Phase 2 advisor revisions + Phase 3a diagnostic. (1) B=3 sweep cell 이 heritage ⑮ "anti-calibration flip at b=3" 을 예측 지점에서 직접 검증 — 트렌드를 깨끗이 보간, ⑮ refute 가 firm. (2) `image_blind_fallback` at B=8 (`hard_truncation` B=8 와 paired) 이 ㉖ 를 tighten — paired reward delta 가 0 과 통계적으로 구분 불가 (mean -0.026, sign test p≈0.6 on 27/23 split), 토큰 비용 절반 → image-blind 가 cost-of-pass 상 Pareto-better. (3) ㉔ 헤드라인 reframe — "1000× cheaper" 에서 "iteration 은 가치를 추가하지 않음 — LLM 한 번 (search-query) + 결정론적 stopping 이 Pareto 경계"; LLM 의 marginal contribution 은 Phase 1 oracle k=0 floor 위로 ~24 success / ~30k 토큰. (4) Phase 3a static-+-paired analysis (`scripts/analyze_goal_options.py` + `analyze_strict_gap.py`): 96 / 100 goal 이 옵션 요구, skip-options fallback 하의 strict ceiling ~4 / 100, 달성 0-3. Finding ㉗. **Phase 3b headroom 최대 50 ×** for strict success 시 option-aware policy 작동. |
| 2026-04-25 | Phase 3b 완료. `OptionAwareCommitter` (`src/agent_budget_eval/option_aware.py`) 는 stateful 정책으로 goal text 에서 옵션 명세를 추출, product page 에서 size/color/fit 매칭 옵션을 클릭 후 Buy Now. `VanillaAgent.run_episode(option_aware_commit=True)` 로 plumbing. B ∈ {1, 2, 4, 8} sweep, n=100: strict 성공 **47 / 40 / 44 / 44** vs Phase 2 hard_truncation **0 / 0 / 1 / 2** (Δ +40~+47 every cell). **B=1 모든 metric 에서 best** — strict 47, medium 77, mean reward 0.713, 304 토큰/ep, cost-of-pass(strict) 647. ㉔ 의 iteration-is-noise 패턴이 옵션 인식 fallback 위에서도 유지. 새 plot: `docs/figures/phase3b_pareto_strict.png`, `phase3b_strict_vs_budget.png`. Finding ㉘ in `docs/insights/insights{,_ko}.md`. **㉗ 구조적 ceiling 의 절반을 규칙 기반, zero-extra-LLM 정책으로 capture**. 다음: Phase 3c cross-VLM check + Phase 3d disambiguation 으로 남은 ~50 strict miss 추적. |
| 2026-04-25 | Phase 3b paired tightening (㉘) + decomposition (㉙) + Phase 3d-ii (㉚). (1) `analyze_phase3b_paired.py` 가 같은 100 session 에서 B=2 vs B=1 의 21 better / 42 same / 37 worse 보임 (sign-test 비대칭, p ≈ 0.04); strict 13 gain / 20 lose — net −7. **Iteration *harms*, 단순 noise 가 아님**. ㉘ 업데이트. (2) `decompose_strict_misses.py` 가 Phase 3b B=1 의 53 미스 분해: 27 ASIN 선택 bound, 3 구조적, 20 partial match (~5–8 은 동의어 매처가 close 가능). ㉙ landed. (3) `AsinDisambigAgent` + `scripts/run_phase3d_asin_disambig.py`: search + 1 LLM ASIN-pick + 옵션 인식 fallback. ㉙ 의 분해는 strict ~85 까지 lift 예측; **실제로 strict 38 (Phase 3b 의 47 대비 −9)**. LLM 의 ASIN re-ranking 이 BM25 의 첫 결과보다 *나쁨*. ㉚ landed. **가장 강한 "iteration is noise" 결과 — retrieval 로 제약된 LLM 사용도 net-negative.** Phase 3c (cross-VLM) 는 deprioritised, LLM 의 marginal contribution 이 모델 무관하게 negative. 다음: Phase 3d-i (결정론적 동의어 매처) — strict gap 닫을 유일한 남은 lever. |
| 2026-04-25 | Phase 3d-i (㉛) — 동의어 + 접두사-strip 매처. `_match_option_clickable` 을 접두사-strip (`xnj-`, `e-`, `z-`, `a3-`, `c2-` — `\d+-` 또는 single-letter 패턴으로 가드해서 `xx-large` 영향 없음), `grey ↔ gray`, `heather <color>` → `<color>` 재작성으로 확장. 6 new test, 18 total green. **업그레이드된 매처로 B=1 재실행하면 동일한 headline 수치**: strict 47, mean reward 0.713, 304 tokens/ep. 매처는 더 많이 click 함 (`commit_steps_mean` 3.52 → 3.55) 하지만 click 시퀀스가 다른 3 session 에서 reward 변경 없음 — **WebShop 의 reward 함수가 정확한 attribute 매치를 요구** — `gray` 가 `heather grey` 를 credit 안 함. **실제 ceiling 은 ≈ 47 / 100 strict, ㉗ 의 static 96 이 아님**. Phase 2 + 3 완전히 닫힘. Heritage tally 최종: ⑧ corroborated (㉔ ㉘ ㉚ ㉛), ⑪ partially corroborated (㉕), ⑮ 예측 budget 에서 직접 refuted (㉕), ㉒ strongly corroborated (㉖). 다음: Phase 4 stretch (GAIA generalisation) 또는 Phase 5 paper draft. |
| 2026-04-25 | Advisor-driven 검증 + checkpoint. (1) ㉚ framing 감사: `scripts/inspect_3dii_lost_strict_prompts.py` 가 28개 lost-strict 세션 (3b strict-pass → 3d-ii strict-fail) 전부의 ASIN-pick prompt body 를 정확히 재구성. 28 / 28 prompt 모두에 attribute spec 포함된 full goal (`color: …, size: …`), 평균 10.0 ASINs in clickables, 평균 10.0 search results with title+price, ~3 330 prompt tokens. **Prompt 가 bottleneck 아님**; 문제는 구조적 — option attribute 가 title 에 없어 title-based reranking 이 본질적으로 downstream-prediction 문제이고 BM25 가 dominate. ㉚ 작성 그대로 유지; 검증 노트가 `insights{,_ko}.md` 에 추가됨. 산출물: `runs/phase3d_prompt_inspection/`. (2) Pre-executed reproducer 확장: `notebooks/phase2_demo.ipynb` → `notebooks/phase2_3_demo.ipynb` + `build_*.py` 로 rename. ㉗ option-prevalence ceiling, ㉘ paired sign-test (raw trajectory 에서 21/42/37 split + two-sided p≈0.05 재계산), ㉛ 매처 null result (동일한 aggregates, 100 / 100 동일 reward) 셀 추가. 노트북이 이제 Phase 2 + Phase 3 findings 의 single-pass walkthrough. (3) 최종 checkpoint. |
| 2026-04-25 | Phase 4 설계 문서 (`docs/experiments/phase4_gaia_design{,_ko}.md`). Phase 4 코드가 land 하기 전에 advisor 가 missing 으로 flag 한 "designed scope" 를 capture. 세 가지 feasibility scope (A: GAIA Level 1 full sweep n=50; B: HAL leaderboard 재분석; C: synthetic). 권장 순서: B 먼저 (~2–3 시간, 깔끔한 external validation 즉시 가능); B 가 inconclusive 일 때만 A; reviewer 가 demand 할 때만 C. 각 scope 의 acceptance criteria 명시 — ㉔ ㉘ ㉒ 를 falsifies vs corroborates. 코드 없음, env wrapper 없음, agent 없음. Phase 4 는 이제 future session 에서 시작 준비됨. |
| 2026-04-25 | ㉜ B=2 step-1 action stratification + 종합 findings 노트북. (1) `scripts/analyze_b2_action_breakdown.py` 가 100 paired Phase 3b B=1 vs B=2 세션을 LLM step-1 action kind 로 stratify. **Re-search**: 35 세션, 2 better / 13 worse, sign-test p≈0.007. **Click ASIN**: 65 세션, 19 better / 24 worse, p≈0.54 (NS). re-search 의 66 % 가 원본보다 *짧은* query 생성 (catastrophic 예: 세션 7 이 101 자 drop, reward 1.00 → 0.04). ㉘ 의 "iteration harms" 효과가 re-search 에 집중; ASIN 재선택은 even (㉚ null-result 와 일치). Paper 의 운영 규칙: **LLM 이 search query 재발행하지 못하게 하라**. ㉜ 가 `insights{,_ko}.md` 에 landed. (2) `notebooks/findings_overview.ipynb` (+ builder): 27 cell pre-executed walkthrough, ㉓–㉜ 모든 findings 의 key tables + figures + one-line headlines. README 가 이제 top-level 종합 노트북 가리킴. |
| 2026-04-25 | ㉝ Phase 4 Scope B (HAL 리더보드 external validation). `https://hal.cs.princeton.edu/gaia` 에서 GAIA 리더보드 pull (snapshot 2026-04-25, 32 agent runs). `scripts/analyze_hal_leaderboard.py` 가 Pareto frontier + same-model paired 비교 계산. **Headline: 26/32 (81 %) Pareto-dominated; 6-point Pareto frontier 전체가 leaner framework (HAL Generalist Agent), HF Open Deep Research 에서 0 points. Same-model paired (15 LLMs): leaner 가 cost-of-pass 에서 14/15 win (median 3.3× advantage)**. "Iteration is noise" 패턴이 *벤치마크 구조 사이에서* (WebShop retrieval-shopping → GAIA multi-tool research) replicate. ㉔ 의 external validation 이 모델 실행 없이 달성 — public 리더보드 데이터에 순수 분석, ~3 초 wall. 새 plots: `docs/figures/hal_leaderboard_{pareto,paired_models}.png`. ㉝ 가 `insights{,_ko}.md` 에 landed; findings overview 노트북 + README 업데이트. Phase 4 Scope A (full GAIA Level 1 sweep) 가 이제 optional — Scope B 만으로 paper 의 cross-domain validation 단락 충분. Heritage tally: ⑧ 이 이제 *벤치마크 구조 사이에서* strongly corroborated. |
| 2026-04-25 | ㉞ Cohort-stratified ㉘ 분석. `scripts/analyze_iteration_harm_by_cohort.py` 가 Phase 3b paired 비교를 Phase 1 의 zi-known/zi-unknown cohort 로 split. **Worse-rate 가 cohort-invariant** (zi-known 22/35 = 63%, zi-unknown 15/23 = 65%) — iteration 의 *direction* of harm 이 uniform. **그러나 zi-unknown 에서 harm magnitude 가 ~2× 크다** (mean reward drop −0.13 vs zi-known 의 −0.07, B=2/4/8 에서 일관). Heritage ⑪ ("iteration 이 hard goal 을 saves") 는 *direction-refuted*: iteration 이 hard goal 도 hurt, n=30 cohort 의 작은 statistical resolution 때문에 검출만 안 될 뿐. Per-cohort sign test 는 개별적으로 NS (p≈0.18); aggregate ㉘ 결과가 유의 (p≈0.05). ㉞ 가 `insights{,_ko}.md` 에 landed; findings overview 노트북 확장; README 가 ㉓–㉞ 로 업데이트. |
| 2026-04-25 | Phase 5 paper outline draft (`docs/experiments/phase5_paper_outline{,_ko}.md`). Heritage 18 findings + 12 agent-loop findings 를 EMNLP 2026 용 9-10 페이지 Section 1-7 구조로 organize. Working title (권장): "Iteration is noise: Pareto-optimal stopping for VLM agents". Page-one figure: `phase2_pareto.png` 옆에 `hal_leaderboard_pareto.png` (controlled WebShop + in-the-wild GAIA cross-benchmark replication). Prose drafting 전 5 가지 open questions 식별 (title commitment, Section 3 length, ⑮ refutation framing, ㉛ null result framing, Phase 4 Scope A urgency). Prose 없음; outline 만 — 논문 writing 자체는 future session 에 defer. |
