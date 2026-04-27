# Cost-aware sequential decision-making for VLM agents

**The bottom line.** Modern agentic VLM systems — Operator, Claude Computer Use, UI-TARS, OS-Atlas, GUI agents in general — call the underlying VLM dozens of times per task and consume token budgets that often eclipse the cost of the task itself. A growing body of evidence (BATS, Efficient Agents, BudgetMLAgent) shows that much of this consumption is **wasteful**: the agent has had enough information to commit at step *k* but iterates to step *3k* anyway. The clean research opportunity this project targets is **measuring and reducing that wastage on a controllable web/GUI testbed without sacrificing task success**. The primary testbed is `WebShop` (Yao et al., NeurIPS 2022) — a live, replayable shopping environment with continuous reward, multi-modal observations, and ≤10 steps per task. The secondary anchor is GAIA via the Princeton HAL leaderboard, which already publishes token-cost-vs-accuracy data points for many baseline agents.

This project is the natural sequel to `vlm_budget_eval/`, which established (in 18 findings, ⑤–㉒) that even on a single-image multiple-choice task the model fails to recognize "I already know", abstains in the wrong direction once budget is available, and ignores image content when deciding to abstain. The agent-loop pivot moves those diagnostic findings out of toy MCQ and into a setting that actually matches the user-facing inference economics that motivated the line of work.

---

## Part 1 — Literature review

### Thread A: Web/GUI agent benchmarks

The mature benchmarks in this space split by realism vs experimental control. **WebShop** (Yao et al., NeurIPS 2022, 2207.01206) is the cleanest controlled environment — a synthetic shopping site with 12k goals × 1.18M products, all locally hosted in a Python lib, with a continuous reward (0–1) over attribute matching. **WebArena** (Zhou et al., ICLR 2024, 2307.13854) and its multimodal extension **VisualWebArena** (Koh et al., ACL 2024, 2401.13649) provide realistic multi-site environments running in Docker — Reddit, GitLab, OSS shopping. **OSWorld** (Xie et al., NeurIPS 2024, 2404.07972) and **OSWorld-Human** (2506.16042) push further to desktop OS automation in VMs. **Mind2Web** (Deng et al., NeurIPS 2023, 2306.06070) is a static dataset of 2350 web tasks with action-sequence annotations across 137 sites — ideal for offline analysis but no live env. **GAIA** (Mialon et al., 2311.12983) is a 466-task assistant benchmark with first-class token-cost accounting via the Princeton HAL leaderboard.

For this project's needs, WebShop is the right starter: minimal infrastructure (Python install, no Docker), continuous reward, multi-modal pages, and ~10-step trajectories that fit in tens of minutes per 100-task run. WebArena/OSWorld are paper-relevant but operationally heavier — they should be tackled after the metric and method are stable.

### Thread B: Cost-aware test-time scaling and tool-use efficiency

The text-LLM community has made budget-aware test-time scaling a first-class research area. **L1 / LCPO** (Aggarwal & Welleck, CMU 2025, 2503.04697), **TALE** (Han et al., ACL Findings 2025, 2412.18547), **Elastic Reasoning** (Xu et al., Salesforce 2025, 2505.05315), and **AdaCoT** (Lou et al., 2505.11896) RL-train models to honor a length specified in the prompt or to trigger CoT only on complex queries. **Chain of Draft** (Xu et al., Zoom, 2502.18600) compresses reasoning steps. **s1 / budget forcing** (Muennighoff et al., EMNLP 2025, 2501.19393) is the cheapest baseline — prepend a budget to the prompt and truncate. The Sui et al. **"Stop Overthinking" survey** (TMLR 2025, 2503.16419) and Feng et al.'s multimodal-aware survey (2503.21614) confirm the multimodal gap.

Agent-side, **FrugalGPT** (Chen, Zaharia, Zou, TMLR 2024, 2305.05176), **RouteLLM** (Ong et al., ICLR 2025, 2406.18665), **Hybrid LLM** (Ding et al., ICLR 2024, 2404.14618), and **AutoMix** (Madaan et al., NeurIPS 2024, 2310.12963) cascade between cheap and expensive models. **BudgetMLAgent** (Gandhi et al., 2411.07464) hard-caps tool-call counts. **Efficient Agents / cost-of-pass** (Wang et al., 2508.02694) retains 96.7% of OWL performance at 28.4% lower cost-of-pass on GAIA — *the* metric vocabulary this project should adopt. **BATS / Budget Tracker** (2511.17006, Nov 2025) introduced unified token+tool-call cost metric for LLM web-search agents — the chief framing competitor; this project must position itself as the multimodal counterpart with image + multi-step environment costs that BATS does not model.

### Thread C: VLM agent training (the deployment side)

Production VLM agents — **Operator** (Anthropic), **Claude Computer Use**, **CogAgent** (Hong et al., CVPR 2024 Highlight, 2312.08914), **ShowUI** (Lin et al., CVPR 2025, 2411.17465) with UI-guided visual-token pruning, **UGround** (Gou et al., ICLR 2025 Oral, 2410.05243), **OS-Atlas** (Wu et al., ICLR 2025, 2410.23218), **Aguvis** (Xu et al., ICML 2025, 2412.04454), **UI-TARS** (2501.12326), and **UI-TARS-2** (2509.02544) — each consume tokens at production scale. None of these papers report the cost-vs-accuracy Pareto frontier of their agents under varying budget conditions; they report a single operating point.

This project's contribution can land in their gap by providing the *evaluation protocol* that surfaces wasteful iteration in any of these production systems.

### Thread D: Calibration, stopping rules, and information-sufficiency in agents

The relevant LLM/VLM calibration literature is well-mapped: **R-Tuning** (Zhang et al., NAACL 2024 Outstanding, 2311.09677), **Reliable VQA** (Whitehead et al., ECCV 2022) with the Effective Reliability Φ metric, **MM-UPD** (Miyai et al., ECCV 2024, 2403.20331), **AbstentionBench** (Kirichenko et al., 2506.09038, which finds reasoning fine-tuning *degrades* abstention). For information-seeking dialogue: **CLAM** (Kuhn et al., 2212.07769), **Self-Ask** (Press et al., EMNLP Findings 2023, 2210.03350), **MediQ** (Li et al., NeurIPS 2024, 2406.00922).

The 18 findings from `vlm_budget_eval/` (⑤–㉒) operationalize many of these calibration concepts on single-image MCQ. Carrying them into multi-step agent loops is the natural extension.

### Thread E: Direct heritage — `vlm_budget_eval/`

`vlm_budget_eval/` documented (in INSIGHTS ⑤–㉒) that on a simple ScienceQA + V*Bench MCQ setup, a frontier VLM:
- requests almost the same amount of information whether the answer was already known or genuinely unknown (⑧, ⑫);
- has budget-accuracy curves that flip in opposite directions between cohorts at b=1 (⑪);
- abstains in the wrong direction past b=3 — anti-calibration (⑮);
- ignores image content when deciding to abstain even on image-required tasks (⑯, ㉒).

These findings predict — but do not test — the same wasteful behaviour on multi-step agent loops. The current project's job is to make those predictions concrete and measurable on a real agent task.

---

## Part 2 — Gap analysis

### What's genuinely novel

Three contributions, in priority order:

**1. A cost–performance Pareto evaluation protocol for VLM web/GUI agents.** Existing work reports a single operating point (success rate at one cost setting). This project reports a Pareto frontier. The headline scalar is `cost-of-pass = total_tokens / n_successful_tasks` (Wang et al., 2508.02694), measured across a budget sweep. The diagnostic scalar is `budget_compliance_rate` (% of trajectories where actual cost ≤ assigned budget).

**2. An architecture-aware comparison that surfaces a budget-dominating effect.** Holding the budget fixed and varying the agent architecture moves cost-of-pass by two orders of magnitude on WebShop, while holding the architecture fixed and varying budget moves it by less than one decade. A vanilla LLM-driven agent (one LLM call per env step) is outperformed by a rule-based agent (zero LLM calls) at the same budget; the best architecture (HybridOptionAware: one LLM call to generate the search query + rule-based navigation + deterministic option matching) reaches strict 50 % at 178 tokens / episode. See findings ① and ② in `docs/insights/insights{,_ko}.md`.

### Most serious scooping risks

- **BATS** (2511.17006) is the chief framing competitor. They cover budget-aware test-time scaling for tool-augmented LLM agents on web search. Differentiation: visual observation tokens have different cost structure (a screenshot is ~hundreds to thousands of tokens depending on resolution), and multi-step image streams introduce a partial-observability dimension BATS does not model. The Pareto-on-WebShop framing is unclaimed.
- **Efficient Agents / cost-of-pass** (2508.02694) introduces the metric this project should adopt. Position as "cost-of-pass for *VLM* agents under a Pareto sweep on WebShop", citing prominently.
- **BudgetMLAgent** caps tool calls at training time, not test time; not a direct overlap.
- Production VLM agent papers (UI-TARS-2, OS-Atlas) are downstream targets, not competitors.

---

## Part 3 — Concrete Experiment Plan

The new B-as-env-step framework's experiment plan executed across four phases (C–F). Each phase ran on a controlled WebShop testbed (Qwen2.5-VL-7B-Instruct, two-Python-env split, HTTP bridge) with paired evaluation on the same 100 sessions per cell, no fallback, and B = env step. Findings ①–⑥ in `docs/insights/insights.md` are the outcome.

**Phase C — Vanilla budget sweep.** Three conditions (`vanilla` / `budget_prompt` / `image_blind`) × six budgets (B ∈ {3, 4, 6, 8, 10, 15}) × n=100. The headline metric is cost-of-pass(loose) at three reward thresholds (loose > 0, medium ≥ 0.5, strict = 1.0), with paired sign-tests for vanilla vs budget_prompt and image_blind vs vanilla on the same session set. Conclusion (finding ②): vanilla is structurally broken at every B (loose 0–9 %, cost-of-pass 60 k–273 k tokens); budget_prompt's "Remaining steps" hint plateaus at ~22 % loose; budget alone never lifts the cost-of-pass to a usable level. Heritage ⑮ "anti-calibration flip at b=3" tested directly at B=3 cell — refute.

**Phase D — Architecture comparison.** Four architectures (`rule_based` / `hybrid` / `hybrid_option_aware` / `vanilla`) at B=15 × n=100, paired on the same session set. Conclusion (finding ①, the project's headline): a *vanilla LLM-driven agent (24 k tokens / episode) underperforms a rule-based agent (0 LLM calls)* with paired sign-test p = 4.6 × 10⁻¹⁶. The HybridOptionAware architecture (1 LLM call to generate the search query + rule-based navigation + deterministic option matching) reaches 50 % strict success at 178 tokens / episode — a Pareto cost-of-pass(strict) of 356 tokens. Architecture choice dominates budget choice by two orders of magnitude on cost-of-pass.

**Phase E — Ablations (image-blind, mechanism, cohort).** Three diagnostics on the same 100 sessions: (1) image_blind vs vanilla paired sign-test (finding ③) — image modality contributes ~0 reward; image_blind saves 64 % tokens but the broken vanilla architecture limits the value of those savings. (2) Step-1 LLM action breakdown (finding ④) — vanilla allocates step 1 between search (30 %) and click_asin (70 %), with 0 % buy_now; the architecture has no commit intent. (3) Easy/hard cohort split by goal-text spec count (finding ⑤) — easy cohort earns 1.5–2× higher reward than hard at every condition; budget does not close the gap. Heritage ⑪ "saves hard" — direction-refute. Heritage ㉒ "image-content blind" — strongly corroborated.

**Phase F — HAL GAIA leaderboard sanity (preserved).** External validation on framework-independent public data (32 GAIA agents, 2026-04-25 snapshot). Conclusion (finding ⑥): 26/32 agents Pareto-dominated on cost vs accuracy; the entire 6-point Pareto frontier is the leaner framework (HAL Generalist Agent), zero from HF Open Deep Research; same-model paired (15 LLMs) shows leaner wins cost-of-pass on 14/15 with median 3.3× advantage. The architecture-dominates-budget pattern from finding ① replicates *across benchmark structure* — WebShop retrieval-shopping → GAIA multi-tool research.

**Operational rule (from cumulative conclusion).** Bound the LLM's role to one retrieval call; handle every subsequent navigation, matching, and stopping decision with a deterministic policy. This is a strengthening of the prior project's operational rule ("don't let the LLM reissue retrieval calls"): the first retrieval call should also not be embedded in a fully LLM-driven architecture.

---

## Part 4 — Paper framing

**Working title (committed)**: *"Cost-of-pass for VLM agents: a Pareto evaluation of architecture choices on WebShop"*.

The methodological framing is broad (cost-of-pass evaluation protocol for VLM web/GUI agents) and the empirical contribution is the architecture-vs-budget comparison that surfaces an order-of-magnitude effect dominating the conventional budget knob. Two backup candidates if peer review pushes for an empirical title: "When LLM iteration helps and when it doesn't: a Pareto study on WebShop" and "Budget vs architecture: which lever moves cost-of-pass for VLM web agents?".

Primary venue: **EMNLP 2026** (June deadline). Calibration/abstention/efficiency papers fit naturally. Backup: NeurIPS 2026 if the policy-learning component matures into a method-heavy contribution.

The single biggest predictor of acceptance is whether reviewers see, on page one, a Pareto curve that no competitor paper can produce — current VLM agent papers report a single operating point; we report the curve. Page-1 figure: `budget_sweep_pareto.png` (controlled WebShop sweep) side-by-side with `architecture_pareto.png` (architecture comparison at B=15). The juxtaposition shows that varying budget moves cost-of-pass by a fraction of a decade while varying architecture moves it by two decades.

## Conclusion

The pivot from `vlm_budget_eval/` to `agent_budget_eval/` keeps the empirical methodology (budget conditioning, sufficiency-aware stopping, image-blindness diagnostics) and moves the experimental surface to the multi-step agent loop where the inference cost actually lives. WebShop is the right starter for its operational simplicity and continuous reward; GAIA via HAL is the right cross-domain anchor. The 18 findings from the prior project become Section 3 motivation rather than the headline; the headline becomes the Pareto frontier curve that quantifies how much of current VLM agent token consumption is wasteful.
