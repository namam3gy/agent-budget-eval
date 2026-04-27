# ROADMAP — 비용 인식 기반 VLM 에이전트의 순차적 의사결정

> 살아 있는 진행 추적 문서. **paper-scope 계획은 [`project_ko.md`](./project_ko.md)** (변경 금지에 가까운 reference), 이 문서는 그 계획 대비 현재 어디까지 왔는지 + 다음 단위 작업 + 인사이트 발굴 액션을 정리한다. 의미 있는 변화가 있을 때마다 업데이트.

마지막 업데이트: 2026-04-26 (B-as-env-step rework, Phase G docs rebuild)

---

## 0. 한 줄 요약

B-as-env-step rework (2026-04-26) 로 이전 `B = LLM-call 수 + 강제 커밋 fallback` 프레임워크가 `B = env step 수, fallback 없음` 으로 교체. WebShop + HAL GAIA 위에서 새 프레임워크의 6개 finding ①–⑥ landed. Headline: HybridOptionAware (1 LLM 호출 + 결정론적 옵션 매칭) 가 vanilla LLM-driven agent 를 cost-of-pass(loose) 상 ~1,460× Pareto-dominate.

---

## 1. 현재 상태

| 항목 | 상태 | 비고 |
|---|---|---|
| Repo 골격 | ✅ | `uv init` 완료; 폴더 layout이 `vlm_budget_eval/` 컨벤션과 일치 |
| `references/project.md` (paper plan) | ✅ | Part 3 새 프레임워크 결과로 채움, Part 4 title commit |
| `references/project_ko.md` | ✅ | Korean twin (Rule 7) |
| `references/roadmap.md` (이 문서) | ✅ | living tracker |
| `references/roadmap_ko.md` | ✅ | Korean twin |
| `CLAUDE.md` | ✅ | 프로젝트-specific 규칙 + `vlm_budget_eval/` heritage |
| Memory 규칙 | ✅ | `vlm_budget_eval/` 에서 carry-over |
| **Phase A** — 무효화 산출물 cleanup (runs / figures / insights / designs) | ✅ 2026-04-26 | `docs/insights/insights{,_ko}.md` reset notice, 이전 12 findings ㉓–㉞ 제거 |
| **Phase B** — code refactor (env, agents, oracle 제거, scripts) | ✅ 2026-04-26 | `WebShopEnv` invalid-action no-op + no-fallback; 6 agents (vanilla, budget_prompt, image_blind, rule_based, hybrid, hybrid_option_aware); `OptionAwareCommitter` 가 primitive utility 로 재구성 |
| **Phase C** — 새 baseline + vanilla budget sweep | ✅ 2026-04-26 | 3 condition × 6 budget × n=100 (sweep_phase_c); finding ② 작성 |
| **Phase D** — 4-architecture comparison @ B=15 | ✅ 2026-04-26 | rule_based / hybrid / hybrid_option_aware / vanilla × n=100 (arch_comparison); finding ① 작성 |
| **Phase E** — ablation (image-blind, mechanism, cohort) | ✅ 2026-04-26 | findings ③ ④ ⑤ (paired image_blind, step-1 action breakdown, cohort split) |
| **Phase F** — HAL leaderboard sanity (preserved) | ✅ 2026-04-26 | 보존된 `runs/hal_leaderboard/` (framework-independent) 위 finding ⑥ |
| **Phase G** — docs rebuild (insights ①–⑥, roadmap, project, paper outline, README) | 🟡 진행 중 | G1 EN insights twin 완료; G3 project Part 3+4 완료; G4 paper_outline (KO+EN) 완료; G2 roadmap (이 문서) 진행 중 |
| **Phase H** — final verify + handoff (cross-reference grep, branch cleanup) | ⏳ 대기 | `feat/env-step-budget` main merge 전 마지막 sanity pass |
| GAIA cross-domain (Phase 4 Scope A — controlled budget sweep on GAIA) | ❌ | Optional future work; paper 에는 Phase F1 observational 분석으로 충분 |

---

## 2. `vlm_budget_eval/` heritage — 테스트할 예측

> **2026-04-26 리셋**: 새 B-as-env-step 프레임워크 하에서 verification 보류. 이전 프레임워크에서 이 예측들을 다룬 12 findings ㉓–㉞ 는 무효화됨. 아래 네 예측은 여전히 우리가 테스트하고 싶은 heritage 이지만, fallback 없이 + B = env step 으로 재실행 예정.

이전 프로젝트의 18 findings ⑤–㉒는 agent loop에서 같은 wasteful behavior를 *예측*만 하고 *테스트*는 하지 못했다. 가장 직접 transferable한 예측:

- **⑧ "모델은 '이미 안다'를 인지 못 한다"** → 첫 observation에서 goal이 추론 가능한 task (예: 반환된 product title이 goal과 정확히 일치)에서 에이전트가 commit하지 않고 계속 iterate할 것이라 예측. **새 framework 의 mechanism diagnostic (rework plan Phase E)에서 falsifiable**.
- **⑪ "budget이 쉬운 task를 망치고 어려운 task를 살림"** → easy-goal task에 budget 추가 시 reward 감소 (revisit 후 더 나쁜 product에 commit), hard-goal task에 budget 추가 시 reward 증가 예측. **새 framework 의 cohort-stratified 분석 (rework plan Phase E)에서 falsifiable**.
- **⑮ "b=3에서 anti-calibration flip"** → 어떤 중간 budget에서 신중한 행동을 멈추고 낭비를 시작하는 regime 변화 예측. **새 framework 의 budget sweep (rework plan Phase C)에서 falsifiable**.
- **㉒ "vanilla abstention은 image-content blind"** → product image를 가리는 것이 에이전트의 "commit하기 싫음" 비율을 올리지 않을 것이라 예측. **새 framework 의 image-blind ablation (rework plan Phase E)에서 falsifiable**.

네 예측 모두 새 framework 의 Phase C–E 실험의 첫 결과만으로도 directional 답을 줄 수 있을 정도로 구체적.

---

## 3. Phase 로드맵

새 프레임워크의 상세 phase 계획: `docs/experiments/2026_04_26_env_step_rework_plan_ko.md` (Phase A–H). 위 Section 1 이 status 추적. Phase C–F 가 *실험* phase, G–H 가 *문서화 + handoff*.

| Phase | 주제 | 산출 (link) |
|---|---|---|
| A | 무효화 산출물 cleanup (runs / figures / insights ㉓–㉞ / designs) | `docs/insights/insights{,_ko}.md` reset notice |
| B | Code refactor (`WebShopEnv` no-fallback, 6 agents, oracle 제거) | `src/agent_budget_eval/`, `tests/` |
| C | Vanilla budget sweep (vanilla / budget_prompt / image_blind × 6 budgets × n=100) | `runs/sweep_phase_c/` + finding ② |
| D | 4-architecture comparison @ B=15 × n=100 | `runs/arch_comparison/` + finding ① |
| E | Ablation (image-blind paired, step-1 action breakdown, cohort split) | findings ③ ④ ⑤ |
| F | HAL GAIA leaderboard sanity (preserved, framework-independent) | `runs/hal_leaderboard/` + finding ⑥ |
| G | Docs rebuild (insights ①–⑥, roadmap, project Part 3+4, paper outline, README) | 이 섹션 + `docs/insights/`, `references/`, `docs/experiments/paper_outline{,_ko}.md`, `README.md` |
| H | Final verify + handoff (cross-reference grep, branch cleanup) | main merge |

---

## 4. 인사이트 발굴 backlog

Phase G 의 6 finding ①–⑥ 가 paper 의 main result 를 이미 cover. 아래 backlog 는 각 finding 의 master record 를 가리켜 follow-up 작업의 시작점.

| # | 행동 | 산출 | Phase |
|---|---|---|---|
| ① | HybridOptionAware Pareto-dominance @ B=15 | [insights.md ①](../docs/insights/insights.md), [insights_ko.md ①](../docs/insights/insights_ko.md) | D |
| ② | Vanilla 가 모든 budget 에서 broken; budget_prompt 가 ~22 % cap | [insights.md ②](../docs/insights/insights.md), [insights_ko.md ②](../docs/insights/insights_ko.md) | C |
| ③ | Image-blind: paired Δ ≈ 0, 64 % token saving | [insights.md ③](../docs/insights/insights.md), [insights_ko.md ③](../docs/insights/insights_ko.md) | E |
| ④ | Vanilla step-1 action: 30 % search / 70 % click_asin / 0 % buy_now | [insights.md ④](../docs/insights/insights.md), [insights_ko.md ④](../docs/insights/insights_ko.md) | E |
| ⑤ | Cohort split (easy 16 / hard 84): budget 으로 gap 안 좁아짐 | [insights.md ⑤](../docs/insights/insights.md), [insights_ko.md ⑤](../docs/insights/insights_ko.md) | E |
| ⑥ | HAL GAIA: 26/32 Pareto-dominated, 6/6 frontier 가 leaner framework | [insights.md ⑥](../docs/insights/insights.md), [insights_ko.md ⑥](../docs/insights/insights_ko.md) | F |

---

## 5. 직전 결정 / open questions

- **Q1**: WebShop primary 또는 VWA primary? → **WebShop**, 2026-04-25 결정 — 운영적으로 가장 저렴, 매 step multi-modal, 연속 reward.
- **Q2**: Open vs API model? → **Open (Qwen2.5-VL-7B)**, 2026-04-25 결정 — 완전한 통제, `vlm_budget_eval/` heritage와 일치.
- **Q3**: Sufficiency oracle 비용 — ~~매 step trajectory fork는 O(n²). 허용 가능한 스코프?~~ → **2026-04-26 rework 로 해결**: 강제 커밋 fallback 제거; sufficiency oracle 더 이상 scope 에 없음.
- **Q4**: Cost unit — token count, step count, 또는 wall-clock? → ~~token count 로 시작~~ → **2026-04-26 rework**: B = env step count (Wang et al. cost-of-pass 는 downstream metric 으로 여전히 보고하지만, budget knob 자체는 step).
- **Q5**: WebShop 설치 경로 — 프로젝트와 venv 공유, 또는 분리? → **분리**, 2026-04-25 결정 — dep 충돌 회피 불가 (WebShop은 `torch==1.11.0` / `transformers==4.19.2` / Python 3.8.13 요구, 우리 스택은 Qwen2.5-VL 위해 `torch>=2.6` / `transformers>=4.46` 필요). WebShop은 자체 uv venv (Python 3.9.x — upstream은 3.8.13이지만 spacy 3.3.0의 transitive Cython deps가 2024년 이후 cp38 x86_64 wheel을 drop)에서 portable Adoptium JDK 11과 함께 실행. 프로젝트 venv는 thin HTTP bridge로 연결.
- **Q6** (open): Image observation 전략 — (a) JSON 카탈로그에서 product `image_url`을 observation 시점에 fetch (lightweight, Amazon link stale 가능), (b) `html` mode + Selenium으로 실제 페이지 렌더 (heavy, Chrome 필요), (c) WebShop의 optional pre-extracted ResNet feature 파일 (raw image 없음, VLM input 깨짐). → Phase 0c 에서 (a) 로 해결 (catalog `image_url`).
- **Q7** (open, 프레임워크 독립): WebShop 에서의 BM25 dominance — 무효화된 ㉚/㉛ 둘 다 BM25 의 first-ranked result 가 attribute matching 에서 어떤 LLM re-ranking 보다 우월함을 가리켰음. 메커니즘 (WebShop reward 함수 = exact attribute match; BM25 retrieval 이 latent bound) 은 budget framework 와 독립. 새 프레임워크의 Phase E (mechanism diagnostic) 에서 재검토 예정.

---

## 6. 다음 단위 작업 (now-doing)

**Phase G** — docs rebuild (G1–G5 가 2026-04-26 저녁까지 완료; G6 optional). **Phase H** — final verification + cross-reference grep + branch cleanup, 그리고 `feat/env-step-budget` 을 main 으로 merge.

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
| 2026-04-26 | **B-as-env-step rework — phase 1/2/3/3b/3d 무효화, branch `feat/env-step-budget` 생성, 새출발.** 사용자가 이전 `B = max LLM 호출 수` + 결정론적 강제 커밋 fallback 방법론을 거부; B 는 이제 `env step count`, fallback 없음. Phase A 실행: 무효화된 `runs/` 산출물 삭제 (보존: `runs/phase0e_baseline/` + `runs/hal_leaderboard/`), 무효화된 figures 삭제 (보존: phase0e 3개 + hal_leaderboard 2개), 12 findings ㉓–㉞ 가 `docs/insights/insights{,_ko}.md` 에서 제거되고 reset notice 추가, phase 1 sufficiency-oracle design + phase 2 budget-conditioning design + phase 5 paper outline 제거 (보존: phase 4 GAIA design + rework 계획), `references/project{,_ko}.md` Part 3 wholesale 교체 + Part 2 contribution #2 삭제 + Part 2 contribution #3 약화 + Part 4 title candidates 제거, `references/roadmap{,_ko}.md` reset. 새 프레임워크의 findings 는 Phase G 에서 ① 부터 시작. |
| 2026-04-26 | **새 프레임워크 하 Phase B–F 실행 (6 finding ①–⑥ landed).** Phase B refactor: `WebShopEnv` invalid-action no-op + no-fallback; 6 agents (vanilla, budget_prompt, image_blind, rule_based, hybrid, hybrid_option_aware); `OptionAwareCommitter` 가 primitive utility 로 재구성. Phase C budget sweep (3 condition × 6 budget × n=100): finding ②. Phase D 4-architecture comparison @ B=15 × n=100: finding ① (headline — vanilla 9 % loose / 24 k tokens vs HybridOptionAware 95 % loose / 178 tokens, paired sign-test p=4.6 × 10⁻¹⁶). Phase E ablation: findings ③ image-blind paired Δ ≈ 0 / 64 % token saving, ④ vanilla step-1 action breakdown 30/70 search/click_asin with 0 % buy_now, ⑤ cohort split direction-refute heritage ⑪. Phase F preserved HAL GAIA 분석: finding ⑥ (26/32 Pareto-dominated, 6/6 frontier leaner framework). |
| 2026-04-26 | **Phase G — docs rebuild.** G1: `docs/insights/insights.md` EN twin 작성 (KO master 의 ①–⑥ + cumulative conclusion 번역). G3: `references/project{,_ko}.md` Part 3 가 Phase C–F 의 구체 prose 로 채워짐; Part 4 working title 이 "Cost-of-pass for VLM agents: a Pareto evaluation of architecture choices on WebShop" 로 commit (백업 후보 2 개 retain). G4: `docs/experiments/paper_outline{,_ko}.md` result-dependent 섹션 채움 (Section 5 가 architecture-first 로 재정렬, Section 7 discussion 작성), EN twin 생성. G2 (이 commit): roadmap Section 1 이 Phase A–H rows 로 재구성, Section 4 backlog 가 ①–⑥ 로 재채움, history entry 추가. G5 (다음): README headline-findings 섹션. G6 optional notebook walkthrough. |
