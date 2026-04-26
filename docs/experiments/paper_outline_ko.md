# Paper Outline (B-as-env-step framework)

> 2026-04-26 작성. Phase G4 에서 G1 결과 (insights ①–⑥) 가 들어와 result-dependent placeholder 가 채워짐.
>
> Heritage: vlm_budget_eval 18 finding (⑤–㉒) 은 motivation; 본 paper 의 새 finding 은 ① ② ... 부터 시작.
>
> Target venue: EMNLP 2026 (June deadline) 또는 NeurIPS 2026.

---

## 한 줄 주장 (Phase G 결과 후 확정)

> *"WebShop 위에서 LLM agent 의 architecture 차이가 budget 차이보다 cost-of-pass 를 더 강하게 결정한다 — vanilla LLM-driven agent (24 k 토큰, loose 9 %) 는 같은 budget 에서 rule-based agent (0 토큰, loose 70 %) 보다도 못하고, 1 LLM 호출 + 결정론적 옵션 매칭의 HybridOptionAware 에 cost-of-pass 상 1,460× 차이로 dominated 된다."*

이전 framework 의 "iteration is noise" 의 강한 form: 0 LLM 호출도 vanilla 보다 나음. Architecture 의 effect 가 budget 의 effect 를 두 자릿수 dominate.

## Working title (committed)

**"Cost-of-pass for VLM agents: a Pareto evaluation of architecture choices on WebShop"** — methodological, broad. 백업 후보 (peer review 가 empirical title 을 push 할 경우):

- "When LLM iteration helps and when it doesn't: a Pareto study on WebShop" — empirical, results-driven.
- "Budget vs architecture: which lever moves cost-of-pass for VLM web agents?" — provocative.

---

## Section 구조

### Section 1 — Introduction (~1 페이지)

**문제 제시.** Web/GUI agent framework (Operator, Claude Computer Use, OS-Atlas, Magentic-One) 가 한 task 에 수십–수백 LLM 호출을 함. 호출 비용 (= 토큰 비용) 이 task 가치보다 클 때가 많음. 그 wastage 를 *measure* 하고 *reduce* 하는 방법론이 필요.

**기존 평가의 한계.** 기존 web/GUI agent paper 는 *single operating point* 의 정확도만 보고. Cost ↔ accuracy tradeoff 의 곡선 전체를 보고하는 protocol 이 부재.

**본 paper 의 기여**:
- C1 (cost-of-pass evaluation protocol): Wang et al. 의 metric 을 multi-step + multi-modal 로 확장. Single point 가 아닌 budget sweep 으로 Pareto curve 산출.
- C2 (architecture-aware comparison): vanilla LLM-driven vs hybrid (LLM-augmented rule) vs pure rule baseline 의 cost-of-pass 차이가 budget 차이를 dominate 함을 보임.
- C3 (cross-benchmark replication): WebShop 의 controlled budget sweep + GAIA HAL leaderboard 의 framework-level dominance 패턴이 *같은 모양* 으로 replicate.

**Page-1 headline figures**: `budget_sweep_pareto.png` (controlled, n=100) 옆에 `architecture_pareto.png` (4-arch comparison) — 두 그림이 같은 plane 에서 budget 효과 vs architecture 효과 시각화.

### Section 2 — Related Work (~1 페이지)

3 개 subsection.

**2.1 Cost-aware test-time scaling.** FrugalGPT (Chen et al., 2305) — model cascading. RouteLLM. **Efficient Agents (Wang et al., 2508.02694)** — *adopt* 하는 metric vocabulary. **BATS / Budget Tracker (2511.17006)** — text agent budget conditioning, framing competitor. 본 paper 는 그 multimodal · multi-step counterpart.

**2.2 Web/GUI agent benchmarks.** WebShop (primary, Yao et al. 2022), WebArena, OSWorld, GAIA. WebShop 선택 정당화 — replayable + multi-modal + 연속 reward + 빠름.

**2.3 Heritage from `vlm_budget_eval/`.** 본 paper 의 4 testable prediction (⑧ ⑪ ⑮ ㉒) 의 source. Heritage paper 는 single-image MCQ 위에서 18 finding (⑤–㉒) 을 만들었고, 본 paper 는 그 4 개를 multi-step agent loop 위에서 검증.

### Section 3 — Motivation: heritage 의 4 testable prediction (~1 페이지)

| Heritage | 한 줄 예측 (single-image MCQ) | 본 paper 에서 검증 |
|---|---|---|
| ⑧ | "model fails to recognize ‘I already know’" | Phase E mechanism diagnostic |
| ⑪ | "budget hurts easy / saves hard" | Phase E cohort split |
| ⑮ | "anti-calibration flip at b=3" | Phase C budget sweep cell B=3 직접 |
| ㉒ | "vanilla abstention is image-content blind" | Phase C image-blind ablation |

각 하나 단락 + summary table; figure 없음 (heritage 는 vlm_budget_eval 에 존재).

### Section 4 — Method (~1.5 페이지)

**4.1 Testbed.** WebShop env wrapper (`src/agent_budget_eval/env.py`); two-Python-env split + HTTP bridge; Qwen2.5-VL-7B on vllm GPU 1. Goal text → BM25 search → option-laden product page → buy. Continuous reward (0–1) over attribute matching.

**4.2 Cost-of-pass formalization.** Wang et al. 의 정의 채택:
$$\text{cost-of-pass}(\theta) = \frac{\sum_T \text{tokens}(T)}{|\{T : \text{reward}(T) \geq \theta\}|}$$
Threshold sweep: loose (`>0`), medium (`≥0.5`), strict (`=1.0`).

**4.3 Budget B 의 정의 (key methodological point).** B = env step 수. 매 env action 1회 = budget 1 차감. LLM 호출 여부와 무관 — rule-based agent 도 동일 환산. **Fallback 폐지**: budget 안에 buy_now 못하면 task 실패 (reward 0). **Invalid action no-op**: 모델이 invalid action 요청 시 env state 변하지 않지만 budget 차감.

(이 framework 가 [Phase 5 의 이전 paper outline] 의 "B = LLM 호출 + forced-commit fallback" 보다 cleaner — section 7.4 limitations 에서 fallback 폐지의 implication 논의.)

**4.4 Conditions.**
- *Budget sweep* (Phase C): vanilla / budget_prompt / image_blind × B ∈ {3, 4, 6, 8, 10, 15} × n=100.
- *Architecture comparison* (Phase D): rule_based / hybrid / hybrid_option_aware / vanilla × B=15 × n=100.

**4.5 Statistical methodology.** Paired comparison on same 100 sessions. Sign-test for significance. CI for reward delta.

### Section 5 — WebShop Results (~2 페이지)

Headline-first. Section 은 **architecture-first ordering**: paper 의 가장 강한 결과 (architecture comparison) 가 5.1 로 앞으로, budget sweep 은 그 motivation 으로서 5.2.

**5.1 Architecture comparison at B=15 (Finding ①).** Page-1 headline. 4 architecture 의 paired comparison @ B=15, n=100:

| Architecture | loose | medium | strict | 토큰/ep | cost-of-pass(loose) | cost-of-pass(strict) |
|---|---:|---:|---:|---:|---:|---:|
| rule_based | 70 % | 27 % | 1 % | 0 | 0 | 0 |
| hybrid | 95 % | 73 % | 0 % | 178 | 187 | ∞ |
| **hybrid_option_aware** | 95 % | 81 % | **50 %** | 178 | 187 | **356** |
| vanilla | 9 % | 3 % | 0 % | 24,580 | 273,109 | ∞ |

Paired sign-test rule_based > vanilla: p = 4.6 × 10⁻¹⁶; hybrid_option_aware > vanilla: p = 6.0 × 10⁻²⁶. Headline figure: `architecture_pareto.png` + `architecture_pareto_strict.png`. Vanilla 가 모든 metric 에서 wholesale dominated. Cost-of-pass 차이 = 273,109 / 187 ≈ **1,460×**.

**5.2 Cost-of-pass curve under budget sweep (Finding ②).** 같은 vanilla architecture 위에서 budget B 만 변경 시 cost-of-pass 가 거의 안 움직이는 것을 보임 — finding ① 의 motivation. 3 condition (vanilla / budget_prompt / image_blind) × 6 budget × n=100. Vanilla 의 loose-success 가 모든 B 에서 0–9 %, cost-of-pass(loose) 60 k–273 k 토큰. budget_prompt 의 "Remaining steps" hint 가 ~22 % 에서 plateau. Headline figure: `budget_sweep_pareto.png` + `budget_sweep_success_vs_budget.png`. **Architecture 변경 (5.1) vs budget 변경 (5.2) 의 cost-of-pass shift: 두 decade vs 1 decade 의 일부**.

**5.3 Image modality 의 reward 기여 (Finding ③).** image_blind vs vanilla paired sign-test: 모든 6 budget 에서 paired Δreward ≈ 0 (B=3 weak negative p=0.031 magnitude −0.027). 토큰 절감 24–64 %. Heritage ㉒ "vanilla abstention is image-content blind" 의 multi-step 발현 — 강력 confirm. Cost-of-pass 차이는 vanilla 가 broken 이라 marginal (image_blind 가 token 절감하지만 success 도 낮아 cost-of-pass 비슷). Figure: `paired_image_blind_vs_vanilla.png` + `image_blind_token_savings.png`.

**5.4 Step-1 action breakdown (Finding ④).** Vanilla agent 의 step 1 LLM action: search 30 %, click_asin 70 %, **buy_now 0 %**, click_option 0 %. Architecture 가 commit 의도를 결코 갖지 못함 — finding ① 의 mechanism. Heritage ⑧ "model fails to recognize 'I already know'" 의 가장 깨끗한 distributional 증거. Figure: `step1_action_breakdown.png` + `step1_action_reward.png`.

**5.5 Cohort split — easy vs hard goal (Finding ⑤).** goal-text spec count 별 split (easy n_specs ≤ 1, hard ≥ 2): easy cohort 가 모든 condition 에서 1.5–2× 높은 reward (budget_prompt easy 31 % vs hard 21–23 % loose). Budget 늘려도 gap 안 좁아짐. Heritage ⑪ "saves hard" 부분 *direction-refute*. Figure: `cohort_reward_vs_budget.png`.

### Section 6 — Cross-domain validation: GAIA HAL leaderboard (~0.7 페이지)

**6.1 Setup.** Public HAL GAIA 리더보드 pull (32 agent runs, 2026-04-25 snapshot). 두 dominant framework × 15 matched LLM backbones.

**6.2 Result (Finding ⑥).** **26 / 32 (81 %) Pareto-dominated** on cost vs accuracy. **6-point Pareto frontier 전체가 leaner framework** (HAL Generalist Agent), HF Open Deep Research 에서 0 점. Same-model paired (15 LLMs run under both frameworks): leaner 가 cost-of-pass 14 / 15 win, median 3.3× advantage. 단 한 예외 (o3 Medium under HAL) 는 configuration anomaly 추정. Figure: `hal_leaderboard_pareto.png` + `hal_leaderboard_paired_models.png`.

**6.3 Caveat.** Observational, not causal — different agents, not same agent at varying B. Section 5 의 controlled WebShop sweep 이 인과적 backbone. Phase 4A controlled budget sweep on GAIA 가 future work.

### Section 7 — Discussion (~1 페이지)

**7.1 Why architecture matters more than budget.** WebShop 의 reward 함수가 *exact attribute matching* 을 요구하기 때문에, 성공 trajectory 의 critical sub-task 두 개는 (a) 옳은 product 선택 (search query 의 quality 가 결정) 과 (b) 옳은 attribute option click (deterministic spec 매칭이 결정) 이다. LLM 호출의 marginal 가치는 (a) 에서만 검출 가능 — query generation 이 한 곳의 high-leverage decision. 추가 LLM 호출은 marginal 가치 없이 토큰만 소비; 같은 retrieval 결과 위에서 결정론적 click 시퀀스가 vanilla LLM-driven navigation 보다 더 안정적으로 옳은 옵션에 도달. 이는 budget B 변경 (1 LLM call → 15 LLM call) 이 cost-of-pass 를 단조적으로 *나쁘게* 만들고, architecture 변경 (vanilla → hybrid) 이 두 자릿수 개선을 만드는 이유.

**7.2 Heritage prediction verdict.** 4 prediction 각 verdict:

| Heritage | Prediction | New framework verdict |
|---|---|---|
| ⑧ "model fails to recognize 'I already know'" | 첫 observation 으로 commit 충분한 task 에서 끝없이 iterate | **Strongly corroborated**. Vanilla 의 0 % buy_now (finding ④), rule-based 가 70 % loose 도달 (finding ①). |
| ⑪ "budget hurts easy / saves hard" | budget 늘리면 hard cohort 가 살아남 | **Direction-refute**. Easy/hard gap 이 budget 변화 무관하게 일정 (finding ⑤). |
| ⑮ "anti-calibration flip at b=3" | B=3 근처에서 regime change | **Refute**. B=3 cell 직접 측정, smooth trend (finding ②). |
| ㉒ "vanilla abstention is image-content blind" | 이미지 가려도 commit-rate 안 변함 | **Strongly corroborated**. Image_blind paired Δ ≈ 0, token cost halved (finding ③). |

**7.3 Operational rule.** *"LLM 의 역할을 retrieval call 한 번에 bound 하라; 나머지 모든 navigation·matching·stopping 결정은 결정론적 정책으로."* 이전 framework 의 운영 규칙 ("LLM 이 retrieval call 을 재발행 못하게 하라") 의 strengthening — 첫 retrieval call 도 fully LLM-driven architecture 에 embed 하지 말 것. WebShop 위에서는 1 LLM call (HybridOptionAware) 가 0 LLM call (RuleBased) 보다 strict success 50× 우위 (50 % vs 1 %), 그러나 15 LLM call (Vanilla) 보다는 두 자릿수 우위 — sweet spot 이 명백히 1.

**7.4 Limitations.**
- Single env (WebShop) controlled sweep + cross-validation 만 GAIA 의 observational. Phase 4A controlled GAIA budget sweep 미실행.
- Single VLM (Qwen2.5-VL-7B-Instruct). Pixtral · LLaVA · Gemini family cross-model 미검증.
- WebShop 의 BM25 dominance 가 env-specific 가능성. 다른 retrieval substrate (dense, hybrid) 에서 결과 shift 가능.
- Temperature=0.0 결정론적 sampling. Stochastic exploration 의 cost-of-pass impact 미검증.
- Fallback 폐지 framework 는 본 paper 의 *방법론적 결정*. 다른 평가에서 fallback 의 역할이 다를 수 있음.

**7.5 Future work.** Phase 4A controlled GAIA sweep; multi-VLM extension; multi-retrieval substrate study.

### Acknowledgments + References

표준. `vlm_budget_eval/` 의 18 finding 을 cite.

---

## Headline figures + tables (paper text 용 번호; 본 paper 내 figure 번호는 LaTeX 시점에 결정)

| 본 paper figure | 파일 | 출처 |
|---|---|---|
| Figure 1a | `budget_sweep_pareto.png` | Phase C4 |
| Figure 1b | `architecture_pareto.png` | Phase D5 |
| Figure 2 | `image_blind_token_savings.png` 또는 `image_blind_first_divergence.png` | Phase E1 |
| Figure 3 | `step1_action_breakdown.png` | Phase E2 |
| Figure 4 | `cohort_reward_vs_budget.png` | Phase E3 |
| Figure 5 | `hal_leaderboard_pareto.png` | Phase F1 (preserved) |
| Figure 6 | `hal_leaderboard_paired_models.png` | Phase F1 (preserved) |
| Table 1 | `runs/sweep_phase_c/summary.json` 의 markdown 형 | Phase C4 |
| Table 2 | `runs/arch_comparison/summary.json` 의 markdown 형 | Phase D5 |
| Table 3 | Heritage prediction verdict (Section 7.2) | Phase G4 |

---

## Resolved questions (Phase G 결정 후)

1. **Title commitment.** Working title: "Cost-of-pass for VLM agents: a Pareto evaluation of architecture choices on WebShop".
2. **Section 3 length.** 1 page (4 prediction summary table + 한 단락 each).
3. **㉒ "image-blind" verdict.** Strongly corroborated (paired Δ ≈ 0, finding ③).
4. **B=3 anti-calibration flip (heritage ⑮) verdict.** Refute (smooth trend at B=3 cell, finding ②).
5. **Architecture winner.** HybridOptionAware (1 LLM call + deterministic option matching) — strict 50 % at 178 tokens, cost-of-pass(strict) 356.

## 이 outline 이 *commit 안 하는* 것

- Author list, exact venue, exact figure 렌더링 style.
- Prose tone (academic vs popular).
- Specific paragraph ordering 안에서 section 안의 paragraph order.
- Headline framing (위 한 줄 주장은 *preliminary*).

*Outline draft 끝.*
