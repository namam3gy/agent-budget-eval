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

**1. A cost–performance Pareto evaluation protocol for VLM web/GUI agents.** Existing work reports a single operating point (success rate at one cost setting). This project reports a Pareto frontier. The headline scalar is `cost-of-pass = total_tokens / n_successful_tasks` (Wang et al., 2508.02694), measured across a budget sweep. The diagnostic scalars are `wasted_iteration_rate` (steps after sufficiency vs total steps) and `budget_compliance_rate` (% of trajectories where actual cost ≤ assigned budget).

**2. A "sufficiency point" estimator for agent trajectories.** The natural difficulty in measuring wastefulness is identifying when, in a trajectory, the agent had enough information to commit. This project proposes an oracle-based estimator: at each step, fork the trajectory, force the agent to commit, and check whether the resulting answer would have succeeded. The earliest step where forced commit succeeds is the sufficiency point. Wastefulness = total_steps − sufficiency_step. Implementable in WebShop because the env is replayable.

**3. A budget-conditional policy that improves cost-of-pass on WebShop without losing task success.** The training-side contribution: an agent trained with explicit budget conditioning + sufficiency-aware stopping outperforms vanilla agents on cost-of-pass at every budget level. Methods to consider: budget-prompt forcing (cheap), DPO over (high-cost-correct, low-cost-correct) pairs (mid-cost), GRPO with explicit cost penalty (expensive but most likely to win).

### Most serious scooping risks

- **BATS** (2511.17006) is the chief framing competitor. They cover budget-aware test-time scaling for tool-augmented LLM agents on web search. Differentiation: visual observation tokens have different cost structure (a screenshot is ~hundreds to thousands of tokens depending on resolution), and multi-step image streams introduce a partial-observability dimension BATS does not model. The Pareto-on-WebShop framing is unclaimed.
- **Efficient Agents / cost-of-pass** (2508.02694) introduces the metric this project should adopt. Position as "cost-of-pass for *VLM* agents under a Pareto sweep on WebShop", citing prominently.
- **BudgetMLAgent** caps tool calls at training time, not test time; not a direct overlap.
- Production VLM agent papers (UI-TARS-2, OS-Atlas) are downstream targets, not competitors.

---

## Part 3 — Concrete experiment plan (rough; refine as ROADMAP advances)

### Base setup

- **Env**: WebShop (princeton-nlp/WebShop). Goal/product index pre-built. ~10 steps/task on average. 100-task evaluation subset for fast iteration; expand to full 12k for final.
- **Model**: Qwen2.5-VL-7B-Instruct (open, matches `vlm_budget_eval/`). Optional secondary: Qwen2.5-VL-32B for scaling, LLaVA-OneVision-7B for cross-VLM check.
- **Hardware**: 1× H200 sufficient for 7B inference; train on 4× H200 if RL is involved.

### Phase 0 — Setup and first baseline
- Install WebShop, smoke-test on 5 tasks, confirm env works inside the project venv.
- Wrap WebShop env in our action/observation interface compatible with the budget-tracking layer.
- Run one vanilla agent (Qwen2.5-VL-7B with simple ReAct prompt) on 100 tasks. Record: per-task step count, per-step token count (input+output), final reward.

### Phase 1 — Define and measure wastefulness
- Implement the **sufficiency-point oracle**: at each step *k*, fork the trajectory, force the agent to commit (search + buy with current information), record final reward. The earliest *k* with reward ≥ threshold = sufficiency point.
- Compute baseline distribution of `wasted_iteration_rate`. First headline: "vanilla VLM agent on WebShop has X wasted steps per successful task."
- Compute baseline `cost-of-pass`.

### Phase 2 — Budget-conditional policy
- Add a budget number to the system prompt at every step (`Remaining steps: N` or `Remaining tokens: T`). Sweep budgets from generous (=full) to tight.
- Plot cost-of-pass and reward vs budget. The Pareto curve is the headline figure.
- Compare to two cheap baselines: (a) hard truncation at fixed step count, (b) random early-stop probability.

### Phase 3 — Improve the policy
- Two paths, depending on what Phase 2 reveals:
  - If the bottleneck is **stopping** (model wants to keep going past sufficiency), train a stop classifier on (state, "would forced commit succeed?") pairs.
  - If the bottleneck is **redundant exploration** (model revisits product pages already seen), train an information-novelty estimator and condition the policy on it.
- Both can be implemented with SFT or DPO before considering full RL/GRPO.

### Phase 4 — Cross-domain validation
- Re-run the Pareto evaluation on GAIA (HAL leaderboard alignment) and one of {VisualWebArena, OSWorld}.
- Confirm or refute whether the WebShop findings generalize.

### Phase 5 — Paper draft
- Section 3 motivation: cite `vlm_budget_eval/` 18 findings as preliminary diagnostic.
- Section 4 method: budget-conditional policy + sufficiency-point oracle.
- Section 5 evaluation: WebShop Pareto + GAIA cross-domain check.

---

## Part 4 — Paper framing

Three candidate titles:
1. **"Cost-of-pass for VLM agents: a Pareto evaluation on WebShop"** — methodological, EMNLP-style.
2. **"Knowing when to stop: budget-conditional policies for multimodal web agents"** — narrative, ties to ⑮ anti-calibration.
3. **"Frugal eyes on the web: Pareto-optimal stopping for VLM agents"** — memorable, aligns with FrugalGPT lineage.

Primary venue: **EMNLP 2026** (June deadline). Calibration/abstention/efficiency papers fit naturally. Backup: NeurIPS 2026 if the policy-learning component matures into a method-heavy contribution.

The single biggest predictor of acceptance is whether reviewers see, on page one, a Pareto curve that no competitor paper can produce — current VLM agent papers report a single operating point; we report the curve.

## Conclusion

The pivot from `vlm_budget_eval/` to `agent_budget_eval/` keeps the empirical methodology (budget conditioning, sufficiency-aware stopping, image-blindness diagnostics) and moves the experimental surface to the multi-step agent loop where the inference cost actually lives. WebShop is the right starter for its operational simplicity and continuous reward; GAIA via HAL is the right cross-domain anchor. The 18 findings from the prior project become Section 3 motivation rather than the headline; the headline becomes the Pareto frontier curve that quantifies how much of current VLM agent token consumption is wasteful.
