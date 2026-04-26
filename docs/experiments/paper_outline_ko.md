# Paper Outline (B-as-env-step framework, draft)

> 2026-04-26 작성 시작. Phase G1-G3 결과 들어오면 수치·표·그림 채워짐. 본 outline 은 *구조* 만 잡음.
>
> Heritage: vlm_budget_eval 18 finding (⑤–㉒) 은 motivation; 본 paper 의 새 finding 은 ① ② ... 부터 시작.
>
> Target venue: EMNLP 2026 (June deadline) 또는 NeurIPS 2026.

---

## 한 줄 주장 (preliminary, 결과 보고 확정)

> *"WebShop 위에서 LLM agent 의 architecture 차이가 budget 차이보다 cost-of-pass 를 더 강하게 결정한다 — 그리고 ‘LLM 이 매 env step 의 action 을 결정하는’ vanilla architecture 는 ‘LLM 이 한 번만 호출되는’ hybrid architecture 에 의해 [TODO: 결과 들어오면 수정] 된다."*

이전 framework 의 "iteration is noise" 보다 약한 — 그러나 정직한 — claim. Hybrid 가 vanilla 보다 좋을 수도 같을 수도 있음. 결과 보고 결정.

## Working title 후보 (Phase G 에서 commit)

1. **"Cost-of-pass for VLM agents: a Pareto evaluation of architecture choices on WebShop"** — methodological, broad.
2. **"When LLM iteration helps and when it doesn't: a Pareto study on WebShop"** — empirical, results-driven.
3. **"Budget vs architecture: which lever moves cost-of-pass for VLM web agents?"** — provocative.

(이전 framework 의 "Iteration is noise" 같은 강력 claim 은 본 paper data 로 *직접* 지원 안 됨 — strict apples-to-apples 비교를 위해 architecture comparison 이 필요했고, 그게 본 paper 의 contribution.)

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

Headline-first.

**5.1 Cost-of-pass curve under budget sweep (Finding ①).** [TODO: budget_sweep_pareto.png + 핵심 숫자]

**5.2 Architecture comparison at B=15 (Finding ②).** [TODO: architecture_pareto.png + per-arch cost-of-pass]

**5.3 Image modality 의 reward 기여 (Finding ③).** [TODO: image-blind paired Δ + token cost saving]

**5.4 Step-1 action breakdown (Finding ④).** [TODO: step1_action_breakdown.png + per-action reward]

**5.5 Cohort split — easy vs hard goal (Finding ⑤).** [TODO: cohort_reward_vs_budget.png + heritage ⑪ verdict]

### Section 6 — Cross-domain validation: GAIA HAL leaderboard (~0.7 페이지)

**6.1 Setup.** Public HAL GAIA 리더보드 pull (32 agent runs, 2026-04-25 snapshot). 두 dominant framework × 15 matched LLM backbones.

**6.2 Result (Finding ⑥).** [TODO: 26/32 Pareto-dominated, 6/6 frontier 가 leaner framework, paired 14/15 leaner win, median 3.3× advantage]. Figure: `hal_leaderboard_pareto.png` + `hal_leaderboard_paired_models.png`.

**6.3 Caveat.** Observational, not causal. Phase 4A controlled budget sweep on GAIA 가 future work.

### Section 7 — Discussion (~1 페이지)

**7.1 Why architecture matters more than budget.** [TODO: 결과 보고 작성]

**7.2 Heritage prediction verdict.** ⑧ ⑪ ⑮ ㉒ 각각 confirmed / refuted / direction-changed 정리.

**7.3 Operational rule.** [TODO: 결과 보고. "B 늘리지 말고 architecture 바꿔라" 또는 약화된 form]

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
| Table 3 | Heritage prediction verdict (text only) | Phase G1 작성 시 |

---

## Open questions (Phase G 에서 결정)

1. **Title commitment.** 위 3 후보 중 결과 보고 1 개.
2. **Section 3 length.** Heritage 18 finding → 1 page 압축 vs 1.5 page split.
3. **㉒ "image-blind" 의 ablation 이 어떻게 결과 나오는가.** Phase E1 에서 결정.
4. **B=3 anti-calibration flip (heritage ⑮) 가 새 framework 에서도 refute 되나?** 본 paper 의 Phase C budget sweep cell B=3 직접 결과 보고.
5. **Architecture comparison 의 winner 가 hybrid 인지 vanilla 인지 hybrid_option_aware 인지.** Phase D 결과 보고.

## 이 outline 이 *commit 안 하는* 것

- Author list, exact venue, exact figure 렌더링 style.
- Prose tone (academic vs popular).
- Specific paragraph ordering 안에서 section 안의 paragraph order.
- Headline framing (위 한 줄 주장은 *preliminary*).

*Outline draft 끝.*
