# Phase 4 — GAIA cross-domain validation: 설계 노트

> 2026-04-25 작성. Phase 2 + Phase 3 완전히 닫힘 (㉓–㉛) 이후. Phase 1–3
> 가 일관된 WebShop 스토리 생성: LLM 의 value-add 는 한 번의 search-query
> 생성에서 멈추고, 추가 iteration 의 모든 형태는 cost-of-pass 와 per-session
> reward 양쪽에서 net-negative. Phase 4 의 질문: **이게 WebShop 너머로
> 일반화되는가?**

## 측정 대상

WebShop 의 "iteration is noise" 발견 (㉔ ㉘ ㉚) 이 *그 벤치마크의* 특정
구조 (BM25 retrieval + exact-match attribute reward) 의 속성인가, 아니면
cost-aware agent loop 일반의 속성인가.

원하는 깨끗한 falsifier: **GAIA 에서, forced-commit / abstain fallback 이
연결되었을 때 marginal LLM step 도 cost-of-pass 에서 net-negative 인가?**
그렇다면 ㉔ 가 일반화되고 WebShop 결과는 깨끗한 positive contribution.
아니면 ㉔ 는 WebShop 한정이고 paper 는 "iteration is noise on
retrieval-style benchmarks" 로 scope down 해야 함.

## 왜 GAIA, WebArena / OSWorld 가 아닌가

- **GAIA via HAL** 는 per-agent cost-of-pass 곡선을 즉시 publish (`hal-
  harness`); 다른 벤치마크는 cost accounting layer 를 새로 instrument 해야 함.
- GAIA 의 task 이질성 (web search + code + file I/O) 이 적합한 stress
  test: WebShop 은 한 가지 task type, GAIA 는 여러 가지.
- GAIA Level 1 (~150 tasks, 단순 multi-tool) 가 적합한 slice — Level
  2/3 는 budget-sweep signal 을 confound 하는 복잡한 agentic 행동 요구.
- ㉔ 의 heritage ⑧ 보강은 retrieval-shaped task 에서 *가장 강함*. GAIA 의
  web-search-heavy Level 1 subset 이 정확히 그 surface.

## 세 가지 feasibility scope

### Scope A — GAIA Level 1 에서 full Pareto sweep, n=50

WebShop 방법론의 GAIA end-to-end 복제.

- Agent: `smolagents` (HuggingFace, 가벼움, `vllm` backend 통해 `Qwen2.5-
  VL-7B` 지원 — WebShop 에서 쓴 동일 모델). budget-prompt hook 가 부족하면
  OWL 또는 Magentic-One.
- Budget sweep: B ∈ {1, 2, 4, 8, 16, 32}, paired hard_truncation +
  budget_prompt, + image-blind ablation at B=8 (⑮ ㉒ portability check).
- Forced-commit fallback: GAIA 의 free-form answer 에서 "commit" = "지금
  까지 모인 것으로 답함"; no-LLM fallback 을 deterministic
  "best-effort answer from accumulated tool outputs" 또는 "abstain with
  `unknown`" 으로 설계 (후자가 ㉒ frame 에 더 가까움).
- Acceptance: cost-of-pass 곡선 생성; **양자택일** ㉔ replicates
  (low B + fallback dominated curve) **또는** ㉔ refuted (high B 가 GAIA
  에서 cost-of-pass 로 low B 이김).

**예상 wall time**: 환경 셋업, agent adaption, 6 × 100 = 600 GAIA
episode 포함 6–10 시간 (Level 1 task 평균 8–15 tool call, 우리 모델
사이즈로 ~5–10 분/episode).

**Risks**:
- `smolagents` 가 per-turn budget header 를 expose 안 할 수 있음. fallback
  agent 는 `hal-harness` 의 OWL 이지만 무거움.
- 우리 모델 (Qwen2.5-VL-7B) 이 leaderboard 의 GPT-4 baseline 대비
  weaker 라 GAIA Level 1 이 low B 에서 saturate 될 수 있음. 그러면
  Pareto 곡선이 degenerate — n=50 거의 다 fail 하는 곳이 됨.

### Scope B — HAL leaderboard 데이터 재분석

HAL 공개 leaderboard JSON 을 pull, GAIA 에서 per-agent (cost, accuracy)
점 추출 후: **추가 LLM iteration 이 no-iteration baseline 을 dominate
하는 Pareto 곡선이 있는가?**

- Agent: 없음 (분석만).
- Data: `https://hal.cs.princeton.edu/leaderboard/gaia.json` 또는 HAL
  CSV export.
- Acceptance: 단일 plot — y = accuracy, x = cost-of-pass, agent 당 한 점
  — 이 WebShop 패턴을 confirm 또는 refute.
  *주의: 이건 "wild 의 기존 agent 들이 이 패턴 보이나?" 이고 우리가
  WebShop 에서 한 paired causal test 가 아님.*

**예상 wall time**: 2–3 시간 (data 찾기 + pull + plot).

**Risks**: HAL 가 raw cost 숫자를 publish 안 할 수 있음; per-agent
accuracy 만. 그러면 이 scope 는 dead.

**작동시 이점**: paper 의 깔끔한 external-validation 단락 (Section 6).

### Scope C — synthetic "iteration is noise" 벤치마크

LLM call 수를 직접 변화시켜 iteration 이 도움/해가 되는지 측정 가능한
작은 synthetic 벤치마크 구축. 메커니즘의 깨끗한 isolation, agent-framework
integration 비용 없음.

- Task: 100 multi-step retrieval 문제, 정답이 token-overlap-best match.
  controlled noise 주입 (예: goal-token 공유하지만 attribute 안 맞는
  distractor candidate — 정확히 WebShop ASIN-disambig 셋업, but synthetic).
- Conditions: LLM call 수를 0 / 1 / 2 / 4 / 8 로 변경.
- Acceptance: LLM call 수 감소에 따른 cost-of-pass monotonic 감소.

**예상 wall time**: 벤치마크 설계 + run 포함 4–6 시간.

**Risks**: synthetic 벤치마크 논거는 reviewer 가 dismiss 가능 ("당신
주장 만들려고 벤치마크 구축"). A 또는 B 와 결합해야 유용; standalone
publishable 아님.

## 권장 순서

1. **Scope B 우선** (가장 저렴, ~2–3 시간, 공짜로 깨끗한 답을 줄 수도).
   HAL data 가 충분하면 *이게* paper 의 external-validation section.
2. Scope B 가 inconclusive (raw cost 데이터 없음, 또는 noisy) 면, **Scope A
   with n=50 GAIA Level 1**. 8 시간 wall time 예산. 산출물은 `phase2_
   pareto.png` 와 직접 비교 가능한 Pareto 곡선.
3. **Scope C 는 reviewer feedback 가 나중에 demand 할 때만** — confirmatory
   로 dismiss 되기 너무 쉬움.

## 구체적 deliverables (우선순위 순)

| # | Deliverable | Owner | Wall time |
|---|---|---|---|
| 1 | `scripts/fetch_hal_leaderboard.py` — HAL 공개 data pull, Pareto plot, `runs/hal_leaderboard_pareto.json` + `docs/figures/hal_leaderboard_pareto.png` 작성. | Phase 4-B step 1 | 2 h |
| 2 | `docs/insights/insights{,_ko}.md` ㉜ — HAL data 로부터 finding: iteration pattern 이 wild 에서 replicate 되나? | Phase 4-B step 2 | 30 min |
| 3 | (Scope A 만) `src/agent_budget_eval/env_gaia.py` + `agents/smol_budget.py` + `scripts/run_phase4_sweep.py`. | Phase 4-A | 4 h |
| 4 | (Scope A 만) `docs/figures/phase4_pareto.png` + `docs/insights/insights{,_ko}.md` ㉝ — Pareto 곡선. | Phase 4-A | 2 h |
| 5 | `references/roadmap{,_ko}.md` 업데이트. | Always | 15 min |

## Phase 4 에서 테스트되는 heritage 예측

| Heritage / WebShop ㉓ | Phase 4 falsifier |
|---|---|
| ㉔ "iteration is noise on cost-of-pass" | GAIA 의 Pareto 곡선: lowest-B + fallback 점이 high-B 운영점들을 dominate 하나? `phase2_pareto.png` 와 동일 모양? |
| ㉘ "iteration *harms* per-session" | GAIA sweep 내에서 paired B=1 vs B=2 비교, sign test. |
| ㉒ "vanilla abstention is image-blind" | GAIA Level 1 의 ~30% multimodal task; 한 B 에서의 image-blind ablation 이 WebShop ㉖ test 반복. |

## 성공 / 실패의 모습

**성공 (㉔ 일반화)**: Phase 4 가 `phase2_pareto.png` 와 동일 모양의
`phase4_pareto.png` 생성. Paper Section 6 한 문장: "WebShop 에서 documented
된 iteration-is-noise 패턴이 GAIA Level 1 [Phase 4 figure] 에서도 holds;
따라서 우리는 이게 cost-aware multimodal agent loop 의 속성이라고 주장,
WebShop 한정이 아님."

**부분 성공 (㉔ 약하게 일반화)**: 곡선이 동일 방향이지만 effect size 작음.
Paper Section 6: "qualitatively replicated, smaller magnitude — possibly
due to GAIA's heterogeneous task mix diluting the retrieval-style
retargeting."

**실패 (㉔ 일반화 안 됨)**: GAIA 가 high B 가 cost-of-pass 에서 low B 이김
보임. 가장 informative 한 outcome — WebShop 결과가 "iteration is noise
*on benchmarks where a strong deterministic retrieval baseline exists*"
가 됨, sharper, more defensible 한 claim. Paper Section 6 그에 맞춰 reframe.

## 이 설계가 *commit 안 하는* 것

- 특정 GAIA agent. Agent 선택은 budget hook 에 제약됨; HAL data 손에
  넣은 후에야 `smolagents` 가 충분한지 OWL 필요한지 알 수 있음.
- 50 보다 큰 n size. n=50 이 Pareto plot 이 visually convincing 하기 위한
  최소; 더 큰 n 은 1차 통과 후 revision 용.
- Phase 4-C synthetic 벤치마크 — paper 에 blocking 아님.

## 데이터 위치

  runs/hal_leaderboard/<date>/{leaderboard.json, parsed.json}
  runs/phase4_gaia_sweep/<UTC>_b<B>/{trajectories.jsonl, meta.json}
  runs/phase4_summary.json
  docs/figures/hal_leaderboard_pareto.png
  docs/figures/phase4_pareto.png   (Scope A 가 돌면)
