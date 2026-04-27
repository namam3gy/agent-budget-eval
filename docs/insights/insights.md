# Insights — Cost-aware sequential decision-making for VLM agents

> **2026-04-26 reset**: framework changed (B = env step). Findings ㉓–㉞ all invalidated. New framework's findings start at ① in Phase G of the rework plan. (vlm_budget_eval heritage ⑤–㉒ stays as citation.)

Last updated: 2026-04-26 (B-as-env-step rework, Phase G1 findings written)

## Heritage from `vlm_budget_eval/`

For findings ⑤–㉒ on single-image MCQ (ScienceQA, V*Bench), see [`vlm_budget_eval/docs/insights/insights.md`](https://github.com/namam3gy/insights.md). Those motivate the four predictions tested in this project's new framework experiments (see ROADMAP §2).

## Findings

### ① — Architecture choice dominates budget choice for cost-of-pass; HybridOptionAware (1 LLM call + deterministic option matching) dominates every other architecture

**Setup.** Phase D 4-architecture comparison (n=100, env_step_budget=15, same 100 sessions). Four agents:

- `RuleBasedAgent`: 0 LLM calls. goal text → rule-based query extraction → search → first ASIN → buy_now.
- `HybridAgent`: 1 LLM call (search query only); everything else is rule-based.
- `HybridOptionAwareAgent`: HybridAgent + `OptionAwareCommitter` (extract goal spec → click matching option → buy_now).
- `VanillaAgent`: full LLM-driven (one LLM call at every env step).

**Headline numbers (`runs/arch_comparison/summary.json`).**

| Architecture | mean_reward | loose | medium | strict | tokens/episode | cost-of-pass(loose) | cost-of-pass(strict) |
|---|---:|---:|---:|---:|---:|---:|---:|
| rule_based | 0.244 | 70 % | 27 % | 1 % | **0** | 0 | 0 |
| hybrid | 0.566 | 95 % | 73 % | 0 % | 178 | 187 | ∞ |
| **hybrid_option_aware** | **0.762** | **95 %** | **81 %** | **50 %** | 178 | 187 | **356** |
| vanilla | 0.038 | 9 % | 3 % | 0 % | 24,580 | 273,109 | ∞ |

**Paired sign-tests** (same 100 sessions × 4 architecture pairs, `runs/arch_comparison/summary.json` paired_comparisons):

| Comparison | n_paired | +/=/− | mean Δreward | p-value |
|---|---:|---:|---:|---:|
| rule_based < hybrid | 100 | 13 / 22 / 65 | −0.32 | 1.8 × 10⁻⁹ |
| hybrid < hybrid_option_aware | 100 | 0 / 20 / 80 | −0.20 | **1.7 × 10⁻²⁴** |
| **hybrid_option_aware > vanilla** | 100 | **95** / 3 / 2 | **+0.72** | **6.0 × 10⁻²⁶** |
| **rule_based > vanilla** | 100 | 68 / 28 / 4 | +0.21 | 4.6 × 10⁻¹⁶ |

**Headline plots:**

![Architecture Pareto (loose threshold)](../figures/architecture_pareto.png)

*Figure 1: Architecture comparison @ B=15 cost-of-pass(loose) Pareto. X = loose-success rate, Y = mean tokens/episode (log scale). All four points are evaluated on the same 100 sessions. **HybridOptionAware (loose 95 %, 178 tokens) and RuleBased (loose 70 %, 0 tokens) sit at the two endpoints of the Pareto frontier — Vanilla is wholesale dominated to the lower-right**.*

![Architecture Pareto (strict threshold)](../figures/architecture_pareto_strict.png)

*Figure 2: Strict-threshold architecture Pareto. **HybridOptionAware achieves 50 % strict success at 356 tokens — alone on the strict cost-of-pass frontier**. Hybrid and vanilla score 0 strict success (cost-of-pass = ∞); without deterministic option matching, exact attribute matching is unreachable.*

![Architecture paired deltas](../figures/architecture_paired_deltas.png)

*Figure 3: Mean reward delta (95 % CI) of all four paired comparisons. Every comparison is significant at the 1 % level (sign-test p ≪ 0.001).*

**Interpretation.**

This single table is the project's *headline* finding: **a vanilla LLM-driven agent (15 LLM calls, 24 k tokens / episode) performs worse than a rule-based agent (0 LLM calls, 0 tokens)**. p = 4.6 × 10⁻¹⁶ — overwhelming. A vanilla architecture that issues an extra LLM call at *every* env step underperforms a simple deterministic policy that exploits the BM25 retrieval signal.

The pattern in the successful architectures: **bound the LLM's role to one high-leverage step (search query generation)** + **handle all downstream navigation with rules** + **match goal specs deterministically**. Combining all three (HybridOptionAware) reaches 50 % strict. A single LLM call + ~3 env steps on average = 178 tokens / episode.

**Caveats.**
- All four architectures run at the same *budget* (env_step_budget = 15). RuleBased and Hybrid use ~3 steps on average (search → click → buy) and terminate; vanilla uses all 15 steps and almost always maxes out (rarely reaches buy_now).
- HybridOptionAware's 50 % strict is likely the *current ceiling of the reward function* — WebShop's reward requires *exact* spec matching.
- All results use temperature=0.0 deterministic sampling. Stochastic exploration is untested.

**Falsifies / corroborates.**
- Heritage ⑧ "model fails to recognize 'I already know'" — *strongly corroborated*. Vanilla wanders endlessly on the 70 % of tasks where committing on the first env step (search) suffices. RuleBased reaches 70 % from the same starting state.
- Heritage ⑪ "budget hurts easy / saves hard" — agent loop *direction-refute*. See ⑤.

**Data location.** `runs/arch_comparison/{rule_based,hybrid,hybrid_option_aware,vanilla}/b15/<UTC>/trajectories.jsonl` + `runs/arch_comparison/summary.json` + `docs/figures/architecture_pareto*.png` + `architecture_paired_deltas.png`. Reproduce: `bash scripts/run_architecture_comparison.sh` → `uv run python scripts/analyze_architecture_comparison.py`. Wall ≈ 18 min (vllm required).

---

### ② — Vanilla LLM-driven agent has effectively broken cost-of-pass at every budget B; budget_prompt's "Remaining steps" hint makes a measurable difference but stays capped

**Setup.** Phase C budget sweep: `vanilla / budget_prompt / image_blind` × B ∈ {3, 4, 6, 8, 10, 15} × n=100 sessions. Every cell evaluated paired on the same 100 sessions. All conditions are *fallback-free* — fail to issue buy_now within budget and reward is 0.

**Headline numbers (`runs/sweep_phase_c/summary.json`).**

| Condition | B | mean_r | loose | medium | strict | tokens/ep | cost-of-pass(loose) |
|---|---:|---:|---:|---:|---:|---:|---:|
| vanilla | 3 | 0.04 | 9 % | 3 % | 0 % | 5,419 | 60,209 |
| vanilla | 4 | 0.00 | 0 % | 0 % | 0 % | 5,399 | ∞ |
| vanilla | 6 | 0.00 | 0 % | 0 % | 0 % | 6,047 | ∞ |
| vanilla | 8 | 0.01 | 4 % | 0 % | 0 % | 12,475 | 311,869 |
| vanilla | 10 | 0.04 | 9 % | 3 % | 0 % | 16,436 | 182,621 |
| vanilla | 15 | 0.04 | 9 % | 3 % | 0 % | 24,580 | 273,109 |
| budget_prompt | 3 | 0.10 | **22 %** | 9 % | 0 % | 5,676 | **25,798** |
| budget_prompt | 4 | 0.11 | 17 % | 16 % | 1 % | 6,436 | 37,861 |
| budget_prompt | 6 | 0.10 | 22 % | 9 % | 0 % | 11,598 | 52,718 |
| budget_prompt | 8 | 0.10 | 20 % | 10 % | 2 % | 15,901 | 79,507 |
| budget_prompt | 10 | 0.11 | 22 % | 11 % | 1 % | 19,447 | 88,393 |
| budget_prompt | 15 | 0.12 | 24 % | 11 % | 2 % | 27,090 | 112,874 |

**Paired sign-tests, vanilla vs budget_prompt** (same 100 sessions, 6 budgets):

| B | n_paired | +/=/− | mean Δreward | p-value |
|---:|---:|---:|---:|---:|
| 3 | 100 | 2 / 81 / 17 | −0.058 | 7.3 × 10⁻⁴ |
| 4 | 100 | 0 / 83 / 17 | −0.111 | 1.5 × 10⁻⁵ |
| 6 | 100 | 0 / 78 / 22 | −0.102 | 4.8 × 10⁻⁷ |
| 8 | 100 | 2 / 79 / 19 | −0.094 | 2.2 × 10⁻⁴ |
| 10 | 100 | 1 / 84 / 15 | −0.071 | 5.2 × 10⁻⁴ |
| 15 | 100 | 1 / 82 / 17 | −0.079 | 1.4 × 10⁻⁴ |

**Headline plots.**

![Budget sweep Pareto (loose threshold)](../figures/budget_sweep_pareto.png)

*Figure 4: Cost-of-pass(loose) Pareto curve. X = loose-success rate, Y = cost-of-pass (log scale). 3 conditions × 6 budgets. **budget_prompt dominates vanilla and image_blind at the same budget**. Even so, the cost-of-pass of every condition is two orders of magnitude above HybridOptionAware's 187 in finding ① (Figure 1).*

![Tokens vs Budget](../figures/budget_sweep_tokens_vs_budget.png)

*Figure 5: Mean tokens/episode rises near-linearly with budget B across all conditions.*

![Success vs Budget](../figures/budget_sweep_success_vs_budget.png)

*Figure 6: Success rate (3 thresholds) vs budget. budget_prompt's loose-success plateaus around 22 % — adding budget does not lift it.*

**Interpretation.**

The vanilla architecture is *broken*. The 0 % loose success at B=4–6 is a direct consequence of the new framework's invalid-action no-op + no-fallback combination: the agent tries non-search actions on the home page, wastes steps, and never reaches buy_now within B steps. budget_prompt's "Remaining steps" hint signals *commit urgency* and lifts loose-success to ~22 %, but no further.

This result is used in *paper Section 5* as the *motivation* for the architecture comparison (finding ①). The narrative: "When you only look at the budget sweep, vanilla is broken and budget_prompt offers a small lift; but if you change the architecture to hybrid, cost-of-pass at the same budget improves by two orders of magnitude."

**Caveats.**
- The new env_error handler (`webshop_server.py` fix `fd4f1c1`) converts ~7 % of WebShop server errors into a graceful done=True/reward=0. Unlike the prior framework's fallback, this is not a deterministic commit policy but plain task failure. Some tasks classified as graceful termination (i.e. done=1 but reward=0) account for part of vanilla's 0 % numbers.
- budget_prompt uses a hard-coded "[Remaining steps: K of N]" prompt — prompt-design sensitivity is untested.

**Falsifies / corroborates.**
- Heritage ⑮ "anti-calibration flip at b=3" — directly tested at the B=3 cell. No anomaly (vanilla loose 9 % at B=3, budget_prompt 22 % at B=3, smooth trend). **Refute** (consistent with prior framework).
- Heritage ⑧ — vanilla's broken behavior is another manifestation of failing to recognize "I already know". (① corroborates this in stronger form.)

**Data location.** `runs/sweep_phase_c/{vanilla,budget_prompt,image_blind}/b{3,4,6,8,10,15}/<UTC>/trajectories.jsonl` + `summary.json` + `paired_summary.json`. Reproduce: `bash scripts/run_budget_sweep.sh` → `uv run python scripts/analyze_budget_sweep.py` → `analyze_paired_comparisons.py`. Wall ≈ 90 min.

---

### ③ — Image modality contributes ~0 reward; image-blind agent saves ~64 % tokens but the broken architecture limits the value of those savings

**Setup.** `image_blind` cell of the Phase C sweep × C5 paired comparison + Phase E1 token-saving analysis.

**Paired sign-tests, image_blind vs vanilla** (same 100 sessions):

| B | n_paired | +/=/− | mean Δreward | p-value |
|---:|---:|---:|---:|---:|
| 3 | 100 | 0 / 94 / 6 | −0.027 | 0.031 |
| 4 | 100 | 0 / 100 / 0 | 0.000 | NaN (no diff) |
| 6 | 100 | 5 / 95 / 0 | +0.023 | 0.063 |
| 8 | 100 | 6 / 92 / 2 | +0.028 | 0.289 |
| 10 | 100 | 1 / 97 / 2 | −0.003 | 1.0 |
| 15 | 100 | 1 / 97 / 2 | −0.003 | 1.0 |

**Token savings (image_blind vs vanilla, paired):**

| B | mean tokens vanilla | mean tokens image_blind | aggregate savings |
|---:|---:|---:|---:|
| 3 | 5,419 | 1,943 | **64 %** |
| 4 | 5,399 | 1,934 | 64 % |
| 6 | 6,047 | 4,620 | 24 % |
| 8 | 12,475 | 6,081 | 51 % |
| 10 | 16,436 | 7,681 | 53 % |
| 15 | 24,580 | 11,694 | 52 % |

**Headline plots.**

![Image-blind paired](../figures/paired_image_blind_vs_vanilla.png)

*Figure 7: paired Δreward (image_blind − vanilla) at each B. Statistically indistinguishable from 0 at every B (a weak negative effect at B=3 with p=0.031, but the magnitude of −0.027 is small).*

![Image-blind token savings](../figures/image_blind_token_savings.png)

*Figure 8: image_blind token-saving ratio vs B. 24–64 % savings — across nearly every budget.*

![Image-blind cost comparison](../figures/image_blind_cost_comparison.png)

*Figure 9: cost-of-pass(loose) comparison. image_blind saves tokens, but its success rate is also low (only 3–8 % loose success), so cost-of-pass is similar to or slightly higher than vanilla.*

**Interpretation.**

A multi-step manifestation of heritage ㉒ "vanilla abstention is image-content blind" — strongly confirmed: removing images from the prompt does not shift the reward distribution. Images carry no information that ends up in the final reward.

Token savings are mechanical: WebShop's image_url block accounts for ~64 % of the prompt (~3,500 tokens) — stripping it cuts those tokens directly. But because *success rates themselves are low* (loose 0–10 % for both vanilla and image_blind), the cost-of-pass difference is marginal. As the architecture comparison (finding ①) shows, hybrid_option_aware achieves 178 tokens / 95 % loose — two orders of magnitude more efficient.

**Caveats.**
- The large `n_zero` in paired comparisons at B=3, 4, 6 (94–100 / 100 same reward) reflects high failure rates in both conditions; 0-vs-0 ties dominate. Same pattern at B=10, 15.
- Image information may help on *some* tasks — average 0 effect does not mean 0 effect on every task. But since the paper's main claim is *aggregate cost-of-pass*, the average suffices.

**Falsifies / corroborates.**
- Heritage ㉒ — *strongly confirms*. paired Δ ≈ 0, token cost halved.

**Data location.** `runs/sweep_phase_c/image_blind/b<B>/<UTC>/` + `image_blind_cost_summary.json`. Reproduce: sweep with image_blind cells + `scripts/analyze_image_blind_cost.py`.

---

### ④ — Step-1 LLM action distribution stratification — vanilla splits step 1 between search and click_asin 30/70 and earns ~0 reward from either

**Setup.** Phase E2 step-1 action breakdown. For vanilla agent episodes, classify the step-1 (= second env step) LLM action by kind:
- `search`: a new search query
- `click_asin`: an ASIN-shaped clickable click
- `click_buy_now`: a buy_now click (instant commit)
- `click_option`: an option click (color, size, etc.)
- `other`: anything else

**Headline numbers (`runs/sweep_phase_c/step1_action_summary.json`).**

| B | n_classified | search | click_asin | click_buy_now | click_option | other |
|---:|---:|---:|---:|---:|---:|---:|
| 3 | 100 | 34 | 66 | 0 | 0 | 0 |
| 4 | 73 | 28 | 45 | 0 | 0 | 0 |
| 6 | 59 | 20 | 39 | 0 | 0 | 0 |
| 8 | 97 | 25 | 72 | 0 | 0 | 0 |
| 10 | 100 | 30 | 70 | 0 | 0 | 0 |
| 15 | 100 | 30 | 70 | 0 | 0 | 0 |

**Headline plots.**

![Step-1 action breakdown](../figures/step1_action_breakdown.png)

*Figure 10: vanilla step-1 action distribution. 30 % search, 70 % click_asin. **0 % buy_now, 0 % click_option** — the agent shows no commit intent at step 1.*

![Step-1 action reward](../figures/step1_action_reward.png)

*Figure 11: mean reward by action kind. Both are essentially 0.*

**Interpretation.**

Reproduces the prior framework's ㉜ ("re-search loses 87 % of the time") mechanism analysis inside the new framework. The new framework has no fallback, so paired B=k vs B=k+1 comparisons are not meaningful (different agents); instead we examine *the distribution of step-1 actions themselves*.

Key observation: **the vanilla agent attempts commit (`buy_now`) *zero times* at step 1.** Every episode goes to a navigation action (search again or ASIN click). The architecture simply has no commit intent — another manifestation of heritage ⑧.

This finding directly connects to finding ①'s architecture comparison: vanilla is broken not because of the *number* of LLM calls but their *placement*. Hybrid scopes the LLM call to step 0 (query decision) and processes every subsequent step with rule-based commit intent — reaching 95 % loose.

**Caveats.**
- `n_classified < 100` at B=4, 6 means some episodes never reach step 1 (graceful done at step 0 due to env error or invalid action). This explains part of vanilla's 0 % loose.
- The new framework has no fallback, so ㉜'s paired comparison is not possible — this finding is *distributional*.

**Falsifies / corroborates.**
- Heritage ⑧ corroborated (combined with ① and ③, the support is overwhelming).

**Data location.** `runs/sweep_phase_c/step1_action_summary.json`. Reproduce: `scripts/analyze_step_action_breakdown.py`.

---

### ⑤ — Cohort split (n_specs ≤ 1 = easy, n_specs ≥ 2 = hard): the easy cohort earns ~1.5–2× higher reward across every condition; heritage ⑪ "iteration saves hard" cannot be tested on vanilla (both cohorts at 0 %)

**Setup.** Phase E3 cohort split — partition by goal-text spec count (easy n_specs ≤ 1, hard ≥ 2). Of the 100 sessions, 16 are easy and 84 are hard.

**Headline numbers (`runs/sweep_phase_c/cohort_summary.json`).**

| Condition | B | cohort | n | mean_reward | loose-success |
|---|---:|---|---:|---:|---:|
| budget_prompt | 3 | easy | 16 | 0.21 | 31 % |
| budget_prompt | 3 | hard | 84 | 0.07 | 21 % |
| budget_prompt | 10 | easy | 16 | 0.19 | 31 % |
| budget_prompt | 10 | hard | 84 | 0.10 | 20 % |
| budget_prompt | 15 | easy | 16 | 0.19 | 31 % |
| budget_prompt | 15 | hard | 84 | 0.10 | 23 % |
| vanilla | 3 | easy | 16 | 0.04 | 13 % |
| vanilla | 3 | hard | 84 | 0.04 | 8 % |
| vanilla | 15 | easy | 16 | 0.04 | 13 % |
| vanilla | 15 | hard | 84 | 0.04 | 8 % |

**Headline plot.**

![Cohort reward vs budget](../figures/cohort_reward_vs_budget.png)

*Figure 12: easy vs hard cohort × budget × condition. budget_prompt's easy cohort earns 0.19–0.21 reward, hard 0.07–0.10. Adding budget barely raises hard-cohort reward.*

**Interpretation.**

Heritage ⑪ "budget hurts easy / saves hard" — on vanilla the comparison is meaningless (both cohorts near 0 % loose). On budget_prompt, easy ~31 % and hard ~20–23 % — *adding budget does not close the easy-hard gap*. The "saves hard" half of ⑪ is *direction-refuted* (consistent with the prior framework's ㉞).

The cohort finding under the new framework instead is: **easy goals are fundamentally easier (fewer plausible options → BM25's first result is the answer)**, and no budget level rescues the hard cohort. Only an architecture change (finding ①) closes this gap — HybridOptionAware reaches 50 % strict (most of these gains come from the hard cohort).

**Caveats.**
- The easy cohort n=16 is small. Effect direction is robust but binary success-rate CI is around ±0.12.
- Spec count is a proxy for cohort difficulty — other proxies (BM25 score, goal length) would also work. Continues the spirit of the prior framework's ㉗ static analysis.

**Falsifies / corroborates.**
- Heritage ⑪ — varying budget in the agent loop does not change the easy/hard gap. *Direction-refute*.

**Data location.** `runs/sweep_phase_c/cohort_summary.json` (per-cell cohort reward). Reproduce: `scripts/analyze_cohort_split.py`.

---

### ⑥ — HAL GAIA leaderboard cross-domain validation (preserved): leaner agent frameworks wholesale Pareto-dominate iteration-heavy ones

> This finding was *㉝* under the prior framework. It is an analysis of framework-independent external data (HAL Princeton GAIA leaderboard) and remains valid under the new framework. Reintroduced under the new numbering.

**Setup.** Phase F1 — public HAL GAIA leaderboard snapshot (2026-04-25). 32 agent runs across two dominant frameworks × 15 matched LLM backbones.

**Headline numbers (`runs/hal_leaderboard/`).**

- **26 / 32 (81 %) Pareto-dominated** on cost vs accuracy.
- The **6-point Pareto frontier is *entirely* the leaner framework** (HAL Generalist Agent). Zero frontier points from HF Open Deep Research (iteration-heavy).
- Same-model paired (15 LLMs run under both frameworks): **leaner wins cost-of-pass on 14 / 15, median 3.3× advantage**.
- One exception: o3 Medium under HAL — likely a configuration anomaly.

**Headline plots.**

![HAL leaderboard Pareto](../figures/hal_leaderboard_pareto.png)

*Figure 13: 32 GAIA agents, cost (USD, log) vs accuracy (%). Black dotted line = Pareto frontier. **All 6 frontier points are blue (HAL Generalist, leaner)**, 0 points orange (HF Open Deep Research, iteration-heavy).*

![HAL leaderboard paired-models](../figures/hal_leaderboard_paired_models.png)

*Figure 14: 15 pairs running the same LLM backbone under both frameworks. Left: accuracy. Right: cost-of-pass (log). leaner wins cost-of-pass on 14 / 15.*

**Interpretation.**

The paper's *cross-benchmark replication*: the same pattern as the architecture difference in our controlled WebShop budget sweep (finding ①) appears in *external* data on framework difference. WebShop is retrieval-shopping; GAIA is multi-tool research — both domains show "leaner agent (fewer LLM calls, rule heavy) dominates iteration-heavy".

**Caveats.**
- Observational, not causal. Different agents, not the same agent at varying B. The controlled WebShop sweep is the causal backbone.
- HAL is GAIA Level 1; the paper's architecture comparison is on WebShop. Direct transfer between the two environments is future work.

**Falsifies / corroborates.**
- Heritage ⑧ — extends the LLM "I already know" failure to a multi-tool environment via inference.

**Data location.** `runs/hal_leaderboard/` (preserved from prior framework). Reproduce: `uv run python scripts/sanity_hal_leaderboard.py`.

---

## Cumulative conclusion (2026-04-26)

Six findings accumulated under the new framework (B = env step, no fallback):

> **On WebShop, the *difference between agent architectures* dominates the *difference between budgets B* in determining cost-of-pass.**
>
> *A vanilla LLM-driven agent (one LLM call at every env step) is **outperformed by a rule-based agent (0 LLM calls)** at every budget tested* (paired sign-test p = 4.6 × 10⁻¹⁶).
>
> *The best architecture **bounds the LLM's role to a single search-query call + uses deterministic rules for the rest of navigation + uses a deterministic option matcher**: HybridOptionAware achieves 50 % strict success at cost-of-pass(strict) = 356 tokens.*
>
> *The same pattern shows up on the HAL GAIA leaderboard's 32-agent comparison — leaner frameworks wholesale Pareto-dominate iteration-heavy ones.*

This conclusion is the backbone of **paper Section 5 (results)** and **Section 7 (discussion)**. It is the multi-step + multi-architecture manifestation of heritage ⑧, and refutes ⑪ and ⑮ in the new framework as well.

The paper's preliminary operational rule:

> **"Bound the LLM's role to one retrieval call; handle every subsequent navigation, matching, and stopping decision with a deterministic policy."**

A *strengthening* of the prior framework's operational rule ("don't let the LLM reissue retrieval calls"): the very first retrieval call should *also not be embedded in a fully LLM-driven architecture* — go hybrid.
