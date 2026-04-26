# Paper Outline (B-as-env-step framework)

> Drafted 2026-04-26. Phase G4 fills in result-dependent placeholders from G1 (insights ①–⑥).
>
> Heritage: vlm_budget_eval's 18 findings (⑤–㉒) provide the motivation; this paper's new findings start at ① ②...
>
> Target venue: EMNLP 2026 (June deadline) or NeurIPS 2026.

---

## One-line claim (committed after Phase G results)

> *"On WebShop, the LLM agent's architecture choice determines cost-of-pass more strongly than the budget choice — a vanilla LLM-driven agent (24 k tokens, loose 9 %) is outperformed by a rule-based agent (0 tokens, loose 70 %) at the same budget, and is dominated by HybridOptionAware (1 LLM call + deterministic option matching) by 1,460× on cost-of-pass."*

A strong form of the prior framework's "iteration is noise": even 0 LLM calls beat vanilla. The architecture effect dominates the budget effect by two orders of magnitude.

## Working title (committed)

**"Cost-of-pass for VLM agents: a Pareto evaluation of architecture choices on WebShop"** — methodological, broad. Backup candidates if peer review pushes for an empirical title:

- "When LLM iteration helps and when it doesn't: a Pareto study on WebShop" — empirical, results-driven.
- "Budget vs architecture: which lever moves cost-of-pass for VLM web agents?" — provocative.

---

## Section structure

### Section 1 — Introduction (~1 page)

**Problem statement.** Web/GUI agent frameworks (Operator, Claude Computer Use, OS-Atlas, Magentic-One) issue tens to hundreds of LLM calls per task. The call cost (= token cost) often exceeds the task's own value. A methodology is needed to *measure* and *reduce* that wastage.

**Limitation of existing evaluation.** Existing web/GUI agent papers report accuracy at a *single operating point*. Protocols that report the full cost-vs-accuracy tradeoff curve are absent.

**Contributions of this paper**:
- C1 (cost-of-pass evaluation protocol): extend Wang et al.'s metric to multi-step + multi-modal. Produce a Pareto curve via budget sweep, not a single point.
- C2 (architecture-aware comparison): show that the cost-of-pass difference between vanilla LLM-driven, hybrid (LLM-augmented rule), and pure rule baselines dominates the difference between budgets.
- C3 (cross-benchmark replication): the controlled WebShop budget sweep + the framework-level dominance pattern in the GAIA HAL leaderboard replicate in the *same shape*.

**Page-1 headline figures**: `budget_sweep_pareto.png` (controlled, n=100) next to `architecture_pareto.png` (4-arch comparison) — both on the same plane, visualizing budget effect vs architecture effect.

### Section 2 — Related Work (~1 page)

Three subsections.

**2.1 Cost-aware test-time scaling.** FrugalGPT (Chen et al., 2305) — model cascading. RouteLLM. **Efficient Agents (Wang et al., 2508.02694)** — *adopt* the metric vocabulary. **BATS / Budget Tracker (2511.17006)** — text agent budget conditioning, framing competitor. This paper is its multimodal · multi-step counterpart.

**2.2 Web/GUI agent benchmarks.** WebShop (primary, Yao et al. 2022), WebArena, OSWorld, GAIA. WebShop choice justified — replayable + multi-modal + continuous reward + fast.

**2.3 Heritage from `vlm_budget_eval/`.** Source of this paper's 4 testable predictions (⑧ ⑪ ⑮ ㉒). The heritage paper produced 18 findings (⑤–㉒) on single-image MCQ; this paper validates the four of them on the multi-step agent loop.

### Section 3 — Motivation: heritage's 4 testable predictions (~1 page)

| Heritage | One-line prediction (single-image MCQ) | This paper's test |
|---|---|---|
| ⑧ | "model fails to recognize 'I already know'" | Phase E mechanism diagnostic |
| ⑪ | "budget hurts easy / saves hard" | Phase E cohort split |
| ⑮ | "anti-calibration flip at b=3" | Phase C budget sweep cell B=3 directly |
| ㉒ | "vanilla abstention is image-content blind" | Phase C image-blind ablation |

One paragraph each + summary table; no figure (the heritage data is in vlm_budget_eval).

### Section 4 — Method (~1.5 pages)

**4.1 Testbed.** WebShop env wrapper (`src/agent_budget_eval/env.py`); two-Python-env split + HTTP bridge; Qwen2.5-VL-7B on vllm GPU 1. Goal text → BM25 search → option-laden product page → buy. Continuous reward (0–1) over attribute matching.

**4.2 Cost-of-pass formalization.** Adopt Wang et al.'s definition:
$$\text{cost-of-pass}(\theta) = \frac{\sum_T \text{tokens}(T)}{|\{T : \text{reward}(T) \geq \theta\}|}$$
Threshold sweep: loose (`>0`), medium (`≥0.5`), strict (`=1.0`).

**4.3 Definition of budget B (key methodological point).** B = number of env steps. Each env action = 1 budget unit. Independent of whether an LLM is called — rule-based agents count env steps the same way. **Fallback abolished**: failure to issue buy_now within budget = task failure (reward 0). **Invalid action no-op**: when the model issues an invalid action, env state is unchanged but budget is still consumed.

(This framework is cleaner than the [Phase 5 prior paper outline]'s "B = LLM calls + forced-commit fallback" — Section 7.4 limitations discusses the implications of removing fallback.)

**4.4 Conditions.**
- *Budget sweep* (Phase C): vanilla / budget_prompt / image_blind × B ∈ {3, 4, 6, 8, 10, 15} × n=100.
- *Architecture comparison* (Phase D): rule_based / hybrid / hybrid_option_aware / vanilla × B=15 × n=100.

**4.5 Statistical methodology.** Paired comparison on the same 100 sessions. Sign-test for significance. CI for reward delta.

### Section 5 — WebShop Results (~2 pages)

Headline-first. Section uses **architecture-first ordering**: the paper's strongest result (architecture comparison) is up front in 5.1, with budget sweep as its motivation in 5.2.

**5.1 Architecture comparison at B=15 (Finding ①).** Page-1 headline. 4-architecture paired comparison @ B=15, n=100:

| Architecture | loose | medium | strict | tokens/ep | cost-of-pass(loose) | cost-of-pass(strict) |
|---|---:|---:|---:|---:|---:|---:|
| rule_based | 70 % | 27 % | 1 % | 0 | 0 | 0 |
| hybrid | 95 % | 73 % | 0 % | 178 | 187 | ∞ |
| **hybrid_option_aware** | 95 % | 81 % | **50 %** | 178 | 187 | **356** |
| vanilla | 9 % | 3 % | 0 % | 24,580 | 273,109 | ∞ |

Paired sign-test rule_based > vanilla: p = 4.6 × 10⁻¹⁶; hybrid_option_aware > vanilla: p = 6.0 × 10⁻²⁶. Headline figure: `architecture_pareto.png` + `architecture_pareto_strict.png`. Vanilla is wholesale dominated on every metric. Cost-of-pass ratio = 273,109 / 187 ≈ **1,460×**.

**5.2 Cost-of-pass curve under budget sweep (Finding ②).** Hold the vanilla architecture fixed and sweep budget B; cost-of-pass barely moves — motivation for finding ①. 3 conditions (vanilla / budget_prompt / image_blind) × 6 budgets × n=100. Vanilla loose-success at every B is 0–9 %, cost-of-pass(loose) 60 k–273 k tokens. budget_prompt's "Remaining steps" hint plateaus at ~22 %. Headline figure: `budget_sweep_pareto.png` + `budget_sweep_success_vs_budget.png`. **Architecture change (5.1) vs budget change (5.2) on cost-of-pass: two decades vs a fraction of one decade**.

**5.3 Image modality's reward contribution (Finding ③).** image_blind vs vanilla paired sign-test: paired Δreward ≈ 0 at every B (B=3 a weak negative p=0.031, magnitude −0.027). Token saving 24–64 %. Multi-step manifestation of heritage ㉒ "vanilla abstention is image-content blind" — strongly confirmed. Cost-of-pass difference is marginal because vanilla is broken (image_blind saves tokens but success is also low, so cost-of-pass is similar). Figure: `paired_image_blind_vs_vanilla.png` + `image_blind_token_savings.png`.

**5.4 Step-1 action breakdown (Finding ④).** Vanilla agent step-1 LLM action: 30 % search, 70 % click_asin, **0 % buy_now**, 0 % click_option. The architecture never has commit intent — the mechanism behind finding ①. Cleanest distributional evidence of heritage ⑧ "model fails to recognize 'I already know'". Figure: `step1_action_breakdown.png` + `step1_action_reward.png`.

**5.5 Cohort split — easy vs hard goal (Finding ⑤).** Split by goal-text spec count (easy n_specs ≤ 1, hard ≥ 2): the easy cohort earns 1.5–2× higher reward in every condition (budget_prompt easy 31 % vs hard 21–23 % loose). Adding budget does not close the gap. Heritage ⑪ "saves hard" *direction-refute*. Figure: `cohort_reward_vs_budget.png`.

### Section 6 — Cross-domain validation: GAIA HAL leaderboard (~0.7 page)

**6.1 Setup.** Public HAL GAIA leaderboard pull (32 agent runs, 2026-04-25 snapshot). Two dominant frameworks × 15 matched LLM backbones.

**6.2 Result (Finding ⑥).** **26 / 32 (81 %) Pareto-dominated** on cost vs accuracy. The **6-point Pareto frontier is *entirely* the leaner framework** (HAL Generalist Agent), zero from HF Open Deep Research. Same-model paired (15 LLMs run under both frameworks): leaner wins cost-of-pass on 14 / 15, median 3.3× advantage. One exception (o3 Medium under HAL) is likely a configuration anomaly. Figure: `hal_leaderboard_pareto.png` + `hal_leaderboard_paired_models.png`.

**6.3 Caveat.** Observational, not causal — different agents, not the same agent at varying B. Section 5's controlled WebShop sweep is the causal backbone. A controlled budget sweep on GAIA (Phase 4A) is future work.

### Section 7 — Discussion (~1 page)

**7.1 Why architecture matters more than budget.** WebShop's reward function requires *exact attribute matching*, so the two critical sub-tasks of any successful trajectory are (a) selecting the right product (decided by search-query quality) and (b) clicking the right attribute options (decided by deterministic spec matching). LLM marginal value is detectable only on (a) — query generation is the one high-leverage decision. Additional LLM calls consume tokens with no marginal value; on the same retrieval result, a deterministic click sequence reaches the right options more reliably than vanilla LLM-driven navigation. This is why varying B (1 LLM call → 15 LLM calls) makes cost-of-pass monotonically *worse*, while changing architecture (vanilla → hybrid) yields a two-order-of-magnitude improvement.

**7.2 Heritage prediction verdict.** Verdict on each of the 4 predictions:

| Heritage | Prediction | New framework verdict |
|---|---|---|
| ⑧ "model fails to recognize 'I already know'" | endless iteration on tasks where committing on the first observation suffices | **Strongly corroborated**. Vanilla 0 % buy_now (finding ④), rule-based reaches 70 % loose (finding ①). |
| ⑪ "budget hurts easy / saves hard" | adding budget rescues the hard cohort | **Direction-refute**. Easy/hard gap is constant under budget changes (finding ⑤). |
| ⑮ "anti-calibration flip at b=3" | regime change near B=3 | **Refute**. Direct measurement at B=3 cell — smooth trend (finding ②). |
| ㉒ "vanilla abstention is image-content blind" | hiding images doesn't change commit-rate | **Strongly corroborated**. image_blind paired Δ ≈ 0, token cost halved (finding ③). |

**7.3 Operational rule.** *"Bound the LLM's role to one retrieval call; handle every subsequent navigation, matching, and stopping decision with a deterministic policy."* A strengthening of the prior framework's operational rule ("don't let the LLM reissue retrieval calls") — the very first retrieval call should *also not be embedded in a fully LLM-driven architecture*. On WebShop, 1 LLM call (HybridOptionAware) beats 0 LLM calls (RuleBased) by 50× on strict success (50 % vs 1 %), but beats 15 LLM calls (Vanilla) by two orders of magnitude — the sweet spot is clearly one.

**7.4 Limitations.**
- Single env (WebShop) controlled sweep + only the GAIA observational cross-validation. Phase 4A controlled GAIA budget sweep not run.
- Single VLM (Qwen2.5-VL-7B-Instruct). Pixtral · LLaVA · Gemini family cross-model checks not done.
- WebShop's BM25 dominance may be env-specific. Different retrieval substrates (dense, hybrid) may shift the result.
- Temperature=0.0 deterministic sampling. The cost-of-pass impact of stochastic exploration is not tested.
- Removing fallback is a *methodological decision* of this paper. Other evaluations may give fallback a different role.

**7.5 Future work.** Phase 4A controlled GAIA sweep; multi-VLM extension; multi-retrieval-substrate study.

### Acknowledgments + References

Standard. Cite the 18 findings of `vlm_budget_eval/`.

---

## Headline figures + tables (numbering for paper text; the actual paper figure numbering will be assigned in LaTeX)

| Paper figure | File | Source |
|---|---|---|
| Figure 1a | `budget_sweep_pareto.png` | Phase C4 |
| Figure 1b | `architecture_pareto.png` | Phase D5 |
| Figure 2 | `image_blind_token_savings.png` or `image_blind_first_divergence.png` | Phase E1 |
| Figure 3 | `step1_action_breakdown.png` | Phase E2 |
| Figure 4 | `cohort_reward_vs_budget.png` | Phase E3 |
| Figure 5 | `hal_leaderboard_pareto.png` | Phase F1 (preserved) |
| Figure 6 | `hal_leaderboard_paired_models.png` | Phase F1 (preserved) |
| Table 1 | markdown form of `runs/sweep_phase_c/summary.json` | Phase C4 |
| Table 2 | markdown form of `runs/arch_comparison/summary.json` | Phase D5 |
| Table 3 | Heritage prediction verdict (Section 7.2) | Phase G4 |

---

## Resolved questions (decided in Phase G)

1. **Title commitment.** Working title: "Cost-of-pass for VLM agents: a Pareto evaluation of architecture choices on WebShop".
2. **Section 3 length.** 1 page (4-prediction summary table + one paragraph each).
3. **㉒ "image-blind" verdict.** Strongly corroborated (paired Δ ≈ 0, finding ③).
4. **B=3 anti-calibration flip (heritage ⑮) verdict.** Refute (smooth trend at B=3 cell, finding ②).
5. **Architecture winner.** HybridOptionAware (1 LLM call + deterministic option matching) — strict 50 % at 178 tokens, cost-of-pass(strict) 356.

## What this outline does *not* commit

- Author list, exact venue, exact figure-rendering style.
- Prose tone (academic vs popular).
- Specific paragraph ordering within sections.
- Headline framing (the one-line claim above is *preliminary*).

*Outline draft end.*
