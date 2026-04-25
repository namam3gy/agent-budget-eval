# Phase 5 — 논문 개요 (draft)

> 2026-04-25 작성. Phase 2 + 3 + 4-B 닫힌 후. Heritage 18 findings
> (`vlm_budget_eval/` ⑤–㉒) + 이 프로젝트의 12 agent-loop findings
> (㉓–㉞) 를 9–10 페이지 단일 paper 로 organize.
> Target venue (per `references/project.md`): EMNLP 2026 (June deadline).
> 이 문서는 *outline*, prose 아님. 제목/venue 변경 시 `references/
> project.md` Part 4 도 같이 업데이트.

## 한 줄 주장

> *"WebShop 과 GAIA 리더보드에서 LLM 의 value-add 는 well-set-up retrieval
> call 한 번 이후 멈춘다: 측정한 모든 형태의 추가 iteration 이 결정론적
> stopping policy 에 의해 Pareto-dominated."*

## Working title (제출 전 하나 선택)

1. **"Iteration is noise: Pareto-optimal stopping for VLM agents"** — 강력한 headline.
2. **"Cost-of-pass for VLM agents: a Pareto evaluation on WebShop and GAIA"** — methodological, 더 broad.
3. **"One LLM call is all you need: deterministic policies dominate iterative VLM agents"** — provocative, *Attention Is All You Need* 와 연결.

(1) 권장 — 데이터가 가장 강하게 support 하는 주장.

## Section 구조

### Section 1 — Introduction (~1 페이지)

**문제 제시.** Agent framework (Operator, Claude Computer Use, OS-Atlas,
Magentic-One) 가 정보 충분해도 iterate 하면서 토큰을 무지막지하게
소비. HAL GAIA 리더보드 가 100 ×+ cost variation 보임 (㉝); WebShop
trajectory 가 BM25-first 만으로 inferable 한 task 에서 ≥97 % wasted
iteration 보임 (㉓). Task 성공률 잃지 않고 wastage 측정 + 줄이는 방법은?

**기여.** Controllable web/GUI testbed (WebShop, n=100 paired) 에서
controlled budget sweep 으로 cost-of-pass 측정, 동일 비교를 public GAIA
리더보드에 against 실행, **하나의 LLM-generated search query + 결정론적
option-aware stopping policy** 가 Pareto frontier 에 위치함을 보임. 우리가
테스트한 모든 형태의 추가 iteration — extra search refinement (㉔ ㉘),
LLM ASIN re-ranking (㉚), deterministic synonym matcher (㉛), iteration-
heavy agent framework (㉝) — 이 *strictly Pareto-dominated*. 가장 깔끔한
mechanism: LLM 의 첫 re-search 가 원본 goal-derived query 에서 정보를
떨어뜨림 (㉜).

**Page 1 headline plot.** `phase2_pareto.png` 옆에 `hal_leaderboard_
pareto.png` — 두 벤치마크에서 동일 모양, 하나는 controlled, 하나는
in-the-wild. Cross-benchmark replication 이 가장 강한 portability signal.

### Section 2 — Related work (~1 페이지)

3 개 subsection.

**2.1 Cost-aware VLM agents.** FrugalGPT, RouteLLM, Hybrid LLM, AutoMix
— model cascading. BudgetMLAgent — hard-cap tool calls. **Efficient
Agents / cost-of-pass (Wang et al., 2508.02694)** — *adopt 하는* metric
vocabulary. **BATS / Budget Tracker (2511.17006, Nov 2025)** — chief
framing competitor; BATS 가 모델링 안 하는 image + multi-step
environment cost 의 multimodal counterpart 로 우리 자리매김.

**2.2 Web/GUI agent benchmarks.** WebShop, WebArena + VisualWebArena,
OSWorld, Mind2Web, GAIA. Primary WebShop + GAIA cross-domain 정당화.

**2.3 VLM 의 calibration / abstention / sufficiency.** `vlm_budget_eval/`
의 18 findings (⑤–㉒) 를 sufficiency-and-iteration framing 의 *origin*
으로 cite. 특히 ⑧ ("model fails to recognize 'I already know'") 와
㉒ ("vanilla abstention is image-blind") 가 이 paper 의 agent loop 가
테스트하는 예측.

### Section 3 — Motivation: single-image MCQ 의 18 findings (~1 페이지)

`vlm_budget_eval/` 의 18 findings 를 단일 tight section 으로 압축.
**Headline framing**: 7B VLM 이 single-image MCQ 에서 budget conditioning
하에 systematically over-iterate, under-abstain, visual modality 무시.
agent setting 에 대한 4 가지 예측:

| heritage | 한 줄 예측 | 본 paper 에서 테스트 |
|---|---|---|
| ⑧ | "model fails to recognize I already know" | ㉓ ㉔ ㉘ ㉚ ㉛ ㉜ ㉝ ㉞ |
| ⑪ | "budget hurts easy / saves hard" | ㉕ at prompt level; ㉞ at iteration level |
| ⑮ | "anti-calibration flip at b=3" | ㉕ refuted at predicted budget |
| ㉒ | "vanilla abstention is image-blind" | ㉖ confirmed |

각각 한 단락 + 단일 summary table; figures 없음 (`vlm_budget_eval/` 에
존재).

### Section 4 — Method (~1.5 페이지)

**4.1 Testbed.** WebShop env wrapper (`src/agent_budget_eval/env.py`),
HTTP bridge with two-Python-env split (3.9 for WebShop, 3.11 for this
project). Goal text → BM25 search → option-laden product page → buy.
Continuous reward (0–1) over attribute matching. ≤10 steps per task.

**4.2 Cost-of-pass formalization.** Wang et al. 의 정의 채택: total
tokens / accuracy fraction. 우리는 다음으로 enrich:
- *threshold sweep* (loose ≥ 0, medium ≥ 0.5, strict = 1.0)
- *paired-comparison framing* on the same N sessions, sign-test
  for significance.

**4.3 Forced-commit fallback.** 핵심 methodological move: 모든 condition
이 결정론적 "agent 가 Buy Now click 하기 전에 budget exhaust 되면 no-LLM
stopping rule 실행" fallback 을 wrap. 이게 없으면 low-B cell 이 구조적으로
0-success 이고 Pareto curve 가 의미 없음. 두 variant:
- *naive* fallback: click first ASIN → Buy Now.
- *option-aware* fallback (`OptionAwareCommitter`): goal text 에서
  color/size/fit spec 추출, product page 에서 goal-matching option click
  후 Buy Now.

**4.4 테스트한 conditions.**
- *baseline* (Phase 0e): vanilla agent, max_steps=15, no fallback.
- *budget_prompt* + *hard_truncation* (Phase 2): prompt level 의 budget
  conditioning vs no prompt change, 둘 다 naive fallback.
- *image_blind*: image_url block 제거; heritage ㉒ 테스트.
- *option_aware* (Phase 3b): naive → option-aware fallback.
- *asin_disambig* (Phase 3d-ii): + ASIN re-ranking 위한 1 LLM call.
- *synonym matcher* (Phase 3d-i): 결정론적 option-matcher upgrade.

### Section 5 — WebShop 결과 (~2 페이지)

Headline-first.

**5.1 Cost-of-pass curve.** `phase2_pareto.png` 가 page-one figure.
B=1 + naive fallback 가 cost-of-pass 323 tokens / loose-success 도달
— **Phase 0e baseline 대비 1000× 아래** (㉔). budget_prompt 와
hard_truncation 양쪽 condition 의 모든 B≥2 를 B=1 이 dominate. ㉕ 가
heritage ⑮ 를 예측 budget 에서 refute; budget_prompt 가 모든 B 에서
hard_truncation 보다 cost-of-pass 에서 일관되게 더 나쁨.

**5.2 Image modality 가 operationally low-information.** Paired
image-blind ablation: paired reward delta = 0 (sign test p≈0.6, 27/23
split among differing pairs); 토큰 비용 절반 (㉖). Heritage ㉒ strongly
corroborated.

**5.3 Strict 성공률은 옵션 선택 요구.** Static 분석: 96/100 goal 이 ≥1
non-price option 요구 (㉗). Naive fallback strict ceiling ≈4/100,
실제 0–3. Option-aware fallback 가 strict 0–3 → 47/100 으로 lift,
같은 토큰 비용에 (㉘). 53 strict 미스 분해: 27 ASIN 선택 bound, 3
구조적, 20 partial-match (㉙).

**5.4 Iteration 이 *uniformly* harmful, just noisy 가 아님.** Paired
B=1 vs B=2/4/8 sign tests (㉘). B=2 step-1 action 을 kind 로 stratify
(㉜): re-search 가 87 % decided pairings 잃음 (p≈0.007); ASIN 재선택은
even (NS). 66 % re-search 가 원본 query 에서 정보 떨어뜨림 — Table X
에 예시.

**5.5 LLM ASIN re-ranking 도 net-negative.** Phase 3d-ii (㉚):
constrained-to-retrieval LLM call 이 strict 47 → 38 (−9), mean reward
0.71 → 0.58, cost-of-pass(strict) 가 15× 증가. 가장 LLM-friendly 한
형태의 iteration 도 결정론적 baseline 에 dominated.

**5.6 결정론적 매처 upgrade 효과 0.** Phase 3d-i (㉛): synonym +
prefix-strip matcher 가 더 많이 click 하지만 WebShop 의 exact-match
reward 함수가 credit 안 함. 현재 reward 함수 하 strict ceiling 은 ㉗
의 static 96/100 이 아닌 ≈47/100.

**5.7 Cohort split.** ㉞: worse-rate cohort-invariant (~63 % both ways),
하지만 zi-unknown session 에서 harm *magnitude* 2 배. Heritage ⑪
"iteration saves hard" 가 direction-refuted.

### Section 6 — Cross-domain validation: GAIA 리더보드 (~0.7 페이지)

**6.1 Setup.** Public HAL GAIA 리더보드 pull (32 agent runs at 2026-04-
25). 두 dominant framework (HAL Generalist Agent vs HF Open Deep
Research) across 15 matched LLM backbones.

**6.2 Result (㉝).** 26/32 (81 %) Pareto-dominated. 6-point Pareto
frontier 전체가 leaner framework; HF Open Deep Research 에서 0
frontier point. Same-model paired (15 LLMs): leaner 가 cost-of-pass
에서 14/15 win, median 3.3× advantage. Figure: `hal_leaderboard_
pareto.png` + `hal_leaderboard_paired_models.png`.

**6.3 Caveat.** Observational, not causal. Different agents, not same
agent at varying B. 하지만 magnitude (4–7 × cost-of-pass, 100 %
frontier exclusivity) 가 충분히 커서 순수 non-iteration framework 차이
로는 완전 설명 어려움. 동일 Pareto 패턴의 cross-benchmark replication
(controlled WebShop + in-the-wild GAIA) 이 가장 강한 portability signal.

### Section 7 — Discussion (~1 페이지)

**7.1 왜 iteration 이 이 벤치마크에서 fail 하는가?** 두 부분 답:
- *Information theory.* 원본 WebShop goal text 가 auto-generated 이고
  모든 attribute spec 포함. 어떤 LLM rewrite 든 strict subset (㉜):
  LLM 은 inject 할 외부 지식 없음.
- *Retrieval-LLM mismatch.* BM25 의 text-overlap 이 downstream
  attribute-availability 예측의 right proxy (㉚): title 만 받은 LLM 이
  이걸 못 이김 — 필요한 predictor (product X 의 option page 에 heather-
  blue 있나?) 가 title 에서 computable 안 함. 그래서 LLM 이 high-
  precision text-overlap signal 을 high-noise title-semantics signal 로
  trade.

**7.2 운영 규칙.** *LLM 이 retrieval call 을 재발행 못하게 하라.* 하나의
LLM-generated search query 가 이 벤치마크에서 LLM 이 가치 더하는 유일한
곳; downstream 모든 것 — option 선택, attribute 매칭, stopping — 은
결정론적 정책이 더 잘 다룸.

**7.3 VLM agent design 함의.** "more iteration = more capability" 의
reflexive 선택은 retrieval-shaped 벤치마크에서 틀림. Cost-aware agent
design 은 LLM 의 역할을 specific high-leverage 결정 (search query,
abstention) 으로 *bound* 하고 low-leverage (re-search, option click,
re-ranking) 로 expand 안 해야 함. FrugalGPT 의 "$0.001 task 에 $0.10
모델 안 돌리기" 원칙의 multimodal 일반화, model-size level 이 아닌
*step-type* level 에 적용.

**7.4 Limitations.**
- WebShop 단일 벤치마크; ㉝ 가 framework level 에서 GAIA 로 extend 했지만
  GAIA 에 controlled budget sweep 없음.
- Single VLM (Qwen2.5-VL-7B-Instruct). ㉚ 의 framing 이 부분적으로 벤치마크-
  driven (BM25 가 WebShop 의 goal-style query 에 tuned 되어 강함); 다른
  retrieval substrate 가 결과를 shift 시킬 수 있음.
- 모든 finding 이 temperature=0.0. Sampling-based agent 가 stochastic
  exploration 으로 일부 lost iteration 회복 가능할 수 있음.

**7.5 Future work.** Phase 4 Scope A (controlled GAIA Level 1 budget
sweep) 가 자연스러운 next study; Scope B 가 이미 paper-section 의
cross-benchmark validation 제공해서 defer.

### Acknowledgments + References

표준. `vlm_budget_eval/` 의 18 findings 를 published 예비 보고서로 cite
(그 프로젝트의 CITATION 에서 auto-cite).

## Headline figures + tables (paper text 용 번호)

| # | what | source |
|---|---|---|
| Figure 1 | `phase2_pareto.png` (page one, HAL pareto 와 side-by-side) | docs/figures |
| Figure 2 | `hal_leaderboard_pareto.png` | docs/figures |
| Figure 3 | `phase2_image_blind_first_divergence.png` | docs/figures |
| Figure 4 | `phase3b_pareto_strict.png` | docs/figures |
| Figure 5 | `hal_leaderboard_paired_models.png` | docs/figures |
| Table 1 | `phase2_consolidated.md` (모든 condition × B) | runs |
| Table 2 | ㉘ paired sign-test summary | runs/phase3b_paired.json |
| Table 3 | ㉜ B=2 step-1 action stratification | runs/phase3b_b2_action_breakdown.txt |
| Table 4 | ㉝ HAL same-model paired | runs/hal_leaderboard/summary.txt |

## Prose 작성 전 open questions

1. **Title commitment.** 셋 중 하나 선택. (1) 권장.
2. **Section 3 length.** 18 findings 를 단일 페이지로 압축은 *tight*;
   1.5 페이지로 split 또는 일부 appendix 로 옮길 수 있음.
3. **Heritage ⑮ refutation framing.** ㉕ 가 ⑮ 를 *예측한* budget 에서
   refute; "우리 자신의 예측을 falsify" 의 intellectual-honesty signal
   로 lead 할지 footnote 로 묻을지.
4. **㉛ 의 null result.** 결정론적-매처 null result 가 paper 에 *positive*
   인가 *negative* 뉴스인가? Positive: 결정론적 측을 진심으로 extend
   하려고 시도했음 보임; negative: "우린 아무것도 개선 못 했다" 로 읽힘.
5. **Phase 4 Scope A urgency.** Reviewer 가 GAIA 의 controlled budget
   sweep 요구할 수 있음. Pre-submission (~8 시간 wall) 에 돌릴지
   revision 까지 hold 할지 결정.

## 다음 할 일

순서대로:

1. `references/project.md` 리뷰로 title/venue 선택이 holds 하는지 확인.
   (1)–(3) 변경 시 Part 4 업데이트.
2. Section 3 압축 target 결정 (1 vs 1.5 페이지). 필요시 detailed prose 를
   appendix 로.
3. LaTeX prose draft 시작. Section 1 (Introduction) 먼저 — skim-reader 에
   대해 highest-leverage.
4. Page-one Figure 1 layout (side-by-side WebShop + GAIA Pareto curves)
   에 advisor 재실행 — visually 가 cross-benchmark replication 전달하나?
5. Phase 4 Scope A pre/post-submission 결정.

## 이 outline 이 *commit 안 하는* 것

- Author list, exact venue, exact figure 렌더링 style. LaTeX phase 에서
  나중에 결정.
- Prose tone. Outline 은 descriptive; prose 가 tone 선택 (academic vs
  popular).
- Table formatting. LaTeX `tabular` vs `booktabs` vs full-page float
  은 writing-time 결정.
- Specific paragraph-level reorder. Section 구조 firm; 한 section 안에서
  paragraph ordering 은 writing 중 shift 가능.
