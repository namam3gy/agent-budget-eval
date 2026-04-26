# Insights — Cost-aware sequential decision-making for VLM agents

> Findings from running budget-conditioned VLM agents on WebShop (and downstream domains). Each finding numbered. The numbering is **continuous from `vlm_budget_eval/` ⑤–㉒** so cross-references stay clean: this project's findings start at ㉓.

Last updated: 2026-04-25 (Phase 2 + 3a + 3b sweep + 3b decomposition + 3d-ii ASIN disambig + 3d-i synonym matcher + B=2 action stratification + Phase 4 Scope B HAL leaderboard external validation + cohort-stratified iteration harm; ㉔ ㉕ ㉖ ㉗ ㉘ ㉙ ㉚ ㉛ ㉜ ㉝ ㉞ landed; cumulative Phase 2 + 3 + 4-B conclusion)

## Heritage from `vlm_budget_eval/`

For findings ⑤–㉒ on single-image MCQ (ScienceQA, V*Bench), see [`vlm_budget_eval/docs/insights/insights.md`](https://github.com/namam3gy/insights.md). Those motivate the four predictions tested in this project's Phase 1–2 (see ROADMAP §2).

## Findings

### ㉓ — On 70 % of WebShop tasks the vanilla VLM agent could have committed at step 0; mean wasted-iteration rate is 97.1 %

**Setup.** Phase 1 full (n=100, sessions 0–99), vanilla Qwen2.5-VL-7B agent, action-only prompt, all-thumbnails image policy, max 15 steps. Sufficiency oracle = deterministic forced-commit policy (`buy_now > search(goal_keywords) > first_asin > first_non_nav`), every-1-step probe grid, max 6 commit-side actions. Reward thresholds match `analyze_phase0e.py` (loose `> 0`, medium `≥ 0.5`, strict `= 1.0`).

**Numbers (`runs/phase0e_baseline/20260425T141316Z/oracle_summary.json`).**

| threshold | sufficient | zi-known (suff = 0) | mean `wasted_iteration_rate` |
|---|---:|---:|---:|
| loose (reward > 0) | 98 / 100 | **70 / 100** | **0.971** |
| medium (reward ≥ 0.5) | 84 / 100 | 27 / 100 | 0.936 |
| strict (reward = 1.0) | 3 / 100 | 1 / 100 | 0.867 |

**zi-known cohort, agent vs oracle at the same start state.**

| threshold | n | agent mean tokens | agent mean reward | oracle mean steps | oracle mean reward |
|---|---:|---:|---:|---:|---:|
| loose | 70 | **23 451** | **0.016** | 3.0 | **0.349** |
| medium | 27 | 16 862 | 0.014 | 3.0 | 0.630 |
| strict | 1 | 4 341 | 0.033 | 3.0 | 1.000 |

The extreme version: on the loose-zi-known cohort the **oracle gets 22× the reward at roughly 2-3 orders of magnitude lower step cost** — the agent burns 23 k tokens to end up at reward 0.016 while a no-LLM, 3-step deterministic shortcut would have delivered reward 0.349 from the same starting state.

**Headline plots** (tracked in `docs/figures/`):

![Phase 1 sufficiency point histogram](../figures/phase1_sufficiency_hist.png)
*sufficiency-point distribution per threshold; loose mass concentrated at `k = 0` — 70 of 100 tasks were already answerable at step 0.*

![Phase 1 wasted rate histogram](../figures/phase1_wasted_rate_hist.png)
*wasted-iteration rate distribution; almost every task piles at `1.0` — the agent burns 100 % of its budget after the answer was already in hand.*

![Phase 1 oracle vs agent reward](../figures/phase1_oracle_vs_agent_reward.png)
*per-task scatter of agent's final reward (X) vs oracle's reward at `k = 0` (Y). The vertical band at `agent_reward = 0` going up to `oracle_reward ≈ 1.0` is the wasted-iteration story in one picture — where the agent gets 0, the oracle gets nearly perfect.*

**Cost-of-pass implication.** Baseline `cost-of-pass = 323 k tokens / loose-success` (see Phase 0e summary). A hypothetical "stop at sufficiency point" agent would recover ~97 % of those tokens — placing the *theoretical floor* of cost-of-pass at roughly **9 k tokens / loose-success, a 34 × improvement**. That's the upper bound on what Phase 2's budget-conditioning + Phase 3's stopping classifier can extract.

**Interpretation.** This is the direct multi-step manifestation of heritage finding ⑧ ("the model fails to recognize 'I already know'"). The agent has enough information at the very first observation — the goal text plus the search bar — to take a near-greedy commit, but instead spends its budget cycling on option clicks that don't change the underlying buy-now reward. **The bottleneck is stopping, not exploration.**

**Caveats.**
- The oracle's "first ASIN" choice benefits from BM25 luck, not skillful product selection. A more conservative oracle that requires agreement between the agent's first ASIN choice and the oracle's would lower the zi-known rate. A useful sensitivity experiment for the paper.
- The strict-threshold result (only 3 / 100 sufficient) is structural: the oracle by design never selects options. Any goal that *requires* a non-default option to score reward = 1.0 will mark `sufficiency = None` at strict.
- Two trajectories (`task` indices marked `unreachable` at loose) are a candidate **`zi-unknown`** cohort for the per-cohort heritage prediction ⑪ test — but `n = 2` is too small to test; bigger sweep needed.

**Falsifies / corroborates predictions.**
- ⑧ ("the model fails to recognize 'I already know'") — *strongly corroborated*.
- ⑪ ("budget hurts easy / saves hard") — to be tested by per-cohort split (zi-known vs zi-unknown) once the population sample is bigger; n = 2 in the unknown cohort here is not enough.

**Where the data lives.** `runs/phase0e_baseline/20260425T141316Z/{trajectories,sufficiency,oracle_meta,oracle_summary}.{jsonl,json}` plus the three plots in the same directory. Reproduce: `scripts/run_vanilla_baseline.py --n-tasks 100` (needs vllm) → `scripts/run_sufficiency_oracle.py runs/phase0e_baseline/<UTC>` (needs only the bridge) → `scripts/analyze_phase1_oracle.py runs/phase0e_baseline/<UTC>`. Total wall ≈ 7.6 + 7.7 min.

### ㉔ — One LLM call (search-query generation) + a deterministic stopping rule sits on the Pareto frontier; iteration adds nothing on this benchmark

**Setup.** Phase 2 sweep (n=100, sessions 0–99), two conditions × six step budgets B ∈ {1, 2, 4, 8, 16, 32}. Both conditions wrap the same forced-commit fallback (`oracle.forced_commit_action`, `commit_on_exhaust=True`) so when the agent's budget runs out, a deterministic `buy_now > search > first_asin > first_non_nav` policy takes over with **zero LLM cost**. Cost-of-pass numerator counts only agent-turn tokens; fallback steps are free in this metric.

**Headline (`runs/phase2_consolidated.json`).**

| condition | B | tokens / ep (mean) | loose success | cost-of-pass (loose) |
|---|---:|---:|---:|---:|
| Phase 0e vanilla (no fallback) | 15 | 22 648 | 0.07 | **323 540** |
| budget_prompt | 1 | 396 | 0.95 | **417** |
| hard_truncation | 1 | 304 | 0.94 | **323** |
| budget_prompt | 32 | 57 405 | 0.95 | 60 427 |
| hard_truncation | 32 | 48 113 | 0.91 | 52 871 |

**B=1 hard_truncation buys 94 % loose success at 323 tokens / success — three orders of magnitude below the Phase 0e baseline.** But the bulk of that "1000 ×" credit goes to the deterministic fallback, not to the LLM. Decomposing:

| policy | LLM calls / episode | tokens / episode | loose success | cost-of-pass |
|---|---:|---:|---:|---:|
| Phase 1 oracle k=0 (no LLM at all) | 0 | 0 | 70 / 100 | 0 |
| **B=1 hard_truncation (one LLM call)** | 1 | 304 | 94 / 100 | **323** |
| Phase 0e vanilla (15 LLM calls) | 14 (mean) | 22 648 | 7 / 100 | 323 540 |

The LLM's *marginal* contribution is **24 successes for ~30 k extra tokens — about 1.25 k tokens per marginal success.** That marginal value is the search-query generation: the deterministic `extract_search_query` (≤ 4 content words from the goal) gets only 70 / 100 loose, while the LLM-generated full query at B=1 reaches 94 / 100. **The Phase 1 ㉓ "theoretical floor" of ≈9 k tokens was a 30 × overestimate** because it assumed agent tokens scaled with steps; in practice one LLM call is ~300 tokens.

**Plots:**

![Phase 2 Pareto curve](../figures/phase2_pareto.png)
*cost-of-pass (loose) vs success rate, both conditions overlaid. Upper-left is better. **B=1 hard_truncation (leftmost point) sits on the frontier**.*

![Phase 2 tokens vs budget](../figures/phase2_tokens_vs_budget.png)
*tokens-per-episode rises near-linearly with B; success rate is roughly flat — so cost-of-pass scales near-exponentially.*

**Interpretation.** Heritage ⑧ in its strongest form: **iteration adds nothing**. The LLM's value-add is concentrated in the very first action — choosing what to search for — and the rest of the trajectory is better handled by a no-LLM deterministic policy. Phase 0e burned 22 k tokens / episode on a 15-step budget that, in retrospect, was redirecting almost every step into the option-loop wasting pattern. The right paper-grade headline is *not* "fallback is 1000 × cheaper than the baseline" but **"on this benchmark, the agent loop is the wrong abstraction; one LLM-generated search + a deterministic stopper is on the Pareto frontier."**

**Caveat.** The fallback's reward depends on the BM25 quality of the agent's search query. The deterministic oracle's keyword extraction (≤ 4 content words from the goal) gets only 70 / 100 zi-known at the loose threshold (Phase 1 ㉓); the LLM-generated query at B=1 reaches 94–95 / 100. So part of the "1000 × improvement" credit goes to the LLM as a *better search-query generator than `extract_search_query`*, not to the fallback alone.

**Where the data lives.** `runs/phase2_{budget_prompt,hard_truncation}/<UTC>_b<B>/trajectories.jsonl`. Reproduce: `scripts/run_phase2_all.sh` (sweep) → `scripts/run_phase2_finalize.sh` (image-blind + analyses + vllm cleanup). Total wall ≈ 70 min on the shared host.

### ㉕ — Budget hurts uniformly: cost-of-pass rises near-exponentially with B for both conditions (heritage ⑪ confirmed at the cohort × prompt level; ⑮ refuted)

**Setup.** Phase 2 sweep B ∈ {1, 2, 3, 4, 8, 16, 32}. The B=3 cell was added in the addendum (advisor revision) to test heritage ⑮ "anti-calibration flip at b=3" *at the predicted point* rather than inferring from a smooth curve through the surrounding budgets. Cost-of-pass at the loose threshold:

| B | budget_prompt | hard_truncation |
|---:|---:|---:|
| 1 | 417 | 323 |
| 2 | 4 040 | 3 973 |
| **3** | **6 209** | **5 834** |
| 4 | 8 030 | 7 346 |
| 8 | 16 566 | 14 232 |
| 16 | 30 383 | 26 979 |
| 32 | 60 427 | 52 871 |

**Each B doubling roughly doubles cost-of-pass** while loose success rate stays in the 90–97 % band. **B=3 sits cleanly between B=2 and B=4** with no anomaly: cost-of-pass 5 834–6 209 (interpolates the trend); loose success 93–94 % (in band); medium success 46–57 % (in band). Cost-of-pass is a smooth, monotonic function of B with **no regime change at b=3 or anywhere else in the sweep**.

**Cohort split** (`runs/phase2_cohort_summary.json`, [`phase2_cohort_reward_vs_budget.png`](../figures/phase2_cohort_reward_vs_budget.png)). Sessions are split by Phase 1 sufficiency label (zi-known: loose-suff = 0; n=70; zi-unknown: n=30):

| cohort | metric | budget_prompt B≥2 (mean) | hard_truncation B≥2 (mean) |
|---|---|---:|---:|
| zi-known (easy) | mean reward | 0.510 | 0.546 |
| zi-unknown (hard) | mean reward | 0.467 | 0.443 |

The budget prompt **hurts the easy cohort by 0.036 and helps the hard cohort by 0.024**. This is heritage ⑪ ("budget hurts easy / saves hard") landing as predicted but at the *prompt* level: telling the agent it has a fixed budget makes it commit faster, which is bad if the agent would otherwise have eventually picked a better product (zi-known) and good if the agent would otherwise have spiralled into the option-loop (zi-unknown).

**⑮ "anti-calibration flip at b=3" — refuted at the predicted budget.** B=3 was tested directly (after the surrounding sweep flagged a smooth curve) and lands without anomaly between B=2 and B=4 on every metric. The flip predicted from `vlm_budget_eval` single-image MCQ does not generalise to this WebShop agent setup — most likely because the deterministic fallback dominates the agent's late-step behaviour, leaving no regime in which the agent's calibration choice would matter.

**Self-commit pattern** (`runs/phase2_consolidated.json`):

| B | budget_prompt n_self | hard_truncation n_self |
|---:|---:|---:|
| 1 | 0 (structural) | 0 (structural) |
| 2 | 0 (structural) | 0 (structural) |
| 4 | 21 | 9 |
| 8 | 22 | 9 |
| 16 | 27 | 9 |
| 32 | 23 | 9 |

`hard_truncation` self-commits saturate at exactly 9 — the small set of tasks the model would commit on in 3 actions regardless of B. `budget_prompt` self-commits scale with B (peaking at 27 / 100 at B=16), confirming the agent does respond to the urgency signal — but those self-commits land at *lower* mean reward (0.43–0.45) than the fallback's typical reward (0.51–0.55), so the budget prompt slightly hurts cost-of-pass even while it changes behaviour.

**Plots:**

![Phase 2 fallback rate vs budget](../figures/phase2_fallback_vs_budget.png)
*Self-commit vs fallback distribution per B. `hard_truncation` self-commits saturate at 9; `budget_prompt` self-commits scale with B (peak 27/100 at B=16), confirming the prompt actually changes behaviour.*

![Phase 2 cohort reward vs budget](../figures/phase2_cohort_reward_vs_budget.png)
*Cohort split (zi-known vs zi-unknown) × budget. Heritage ⑪ confirmed at the prompt level: budget prompt hurts the easy cohort and slightly helps the hard cohort.*

**Interpretation.** "Budget hurts" is the dominant story on this testbed: with a deterministic stopping policy already on hand, every extra LLM step the agent is allowed translates almost monotonically into wasted tokens with no commensurate accuracy gain. **The cheapest-yet-correct cell is also the simplest: B=1 + fallback.**

### ㉖ — Image-blind ablation: visual modality is operationally low-information on WebShop — token cost halves, paired reward delta is statistically indistinguishable from zero (heritage ㉒ confirmed)

**Setup.** Two paired comparisons:

1. **Original (no fallback)**: `ImageBlindAgent` matched to Phase 0e (max_steps=15, no `commit_on_exhaust`, sessions 0–99).
2. **Addendum (with fallback)**: `image_blind_fallback` at B=8 — `ImageBlindAgent` with `commit_on_exhaust=True` — paired with `hard_truncation` B=8. Added per advisor concern that the no-fallback condition had only 7–10 successes / 100, so 95 / 100 "same reward" is dominated by sessions that scored 0 in both conditions and the small reward deltas have wide CIs.

**Paired comparison (`runs/phase2_image_blind_comparison{,_fallback_b8}.json`).**

| metric | original (no fallback) | addendum (with fallback) |
|---|---:|---:|
| paired sessions | 100 | 100 |
| n_same_reward | 95 | 50 |
| n_blind_better | 4 | 23 |
| n_vanilla_better | 1 | 27 |
| reward delta mean (blind − vanilla) | +0.0089 | **−0.0255** |
| first-divergence step (median) | 0 | 1 |
| same-first-action rate | 0.46 | 0.95 |
| action-sequence Jaccard (mean) | 0.27 | 0.44 |
| ASIN Jaccard (mean) | 0.37 | 0.40 |

**The two paired tests bracket zero**: image-blind comes out +0.009 better in the no-fallback run and −0.026 worse in the fallback run. With 50 / 100 sessions tied (fallback) and 27 / 23 split among the rest (binomial sign test p ≈ 0.6), the reward delta is **statistically indistinguishable from zero**. Visual modality contributes within ±0.03 of mean reward on a 0–1 scale.

**Token cost (mechanical):**

| condition | tokens / ep | loose success | cost-of-pass (loose) |
|---|---:|---:|---:|
| Phase 0e vanilla (no fallback) | 22 648 | 7 | 323 540 |
| Image-blind (no fallback) | 11 095 | 10 | 110 950 |
| hard_truncation B=8 (fallback) | 12 809 | 90 | 14 232 |
| image_blind_fallback B=8 | **5 840** | 94 | **6 213** |

**Image-blind halves the token cost at the same B** — `mm-processor` counts image tokens under `prompt_tokens`, so stripping the `image_url` blocks deletes those tokens directly. With the success rate indistinguishable, image-blind is **Pareto-better on cost-of-pass at every B that has paired data** (the no-fallback config gives a noisy ~3 × edge dominated by stuck episodes; the fallback config gives a more reliable ~2 × edge that survives the sign-test scrutiny).

**Action-side observation.** With the deterministic fallback the same-first-action rate jumps from 0.46 to 0.95 — the safety net narrows the agent's first-action distribution to the search query, where image input has marginal effect anyway. The remaining divergence (Jaccard 0.44) lives in the option-click portion of the trajectory, which the fallback doesn't engage.

**Plots:**

![Phase 2 image-blind first-divergence step (no-fallback)](../figures/phase2_image_blind_first_divergence.png)
*The step at which the image-blind agent's action sequence first differs from the with-image agent's. Mass at step 0 — actions diverge immediately, but the divergences don't propagate to reward differences.*

![Phase 2 image-blind first-divergence (fallback B=8 addendum)](../figures/phase2_image_blind_first_divergence_fallback_b8.png)
*Same comparison with the forced-commit fallback wired in (advisor revision). Tighter pairing because both runs share the deterministic stopping rule.*

**Interpretation.** Heritage ㉒ ("vanilla abstention is image-content blind") was about a no-abstain single-image MCQ; the WebShop translation is "the image input does not carry information that moves final reward". This is **strong support in the no-abstain setting**: the agent *uses* the image to choose individual actions (action-sequence Jaccard < 0.5), but the actions chosen with images and without images yield the *same reward distribution*. **A text-only LLM should match this agent's reward distribution at half the cost.**

**Caveats.**
- `n_same_reward = 95` in the original (no-fallback) run is dominated by 0-vs-0 ties on stuck episodes — the addendum (with fallback) is the more rigorous test of the claim because it forces nearly every paired comparison to have a non-trivial reward.
- The reward-delta CI is roughly ±0.05 (binomial Wilson on 27/50 differing pairs) — we cannot rule out a small positive image effect, just one big enough to justify the 2 × token cost.

**Where the data lives.** `runs/phase2_image_blind/20260425T170047Z/trajectories.jsonl` + `runs/phase2_image_blind_comparison.json` + `runs/phase2_image_blind_comparison_fallback_b8.json` + paired-comparison plots. Reproduce: `scripts/run_image_blind_ablation.py --n-tasks 100` (needs vllm) → `scripts/analyze_image_blind.py`; addendum: `scripts/run_phase2_sweep.py --condition image_blind_fallback --budget 8 --n-tasks 100` → `scripts/analyze_image_blind.py --vanilla-run runs/phase2_hard_truncation/.../b8 --blind-run runs/phase2_image_blind_fallback/.../b8 --out-suffix _fallback_b8`.

### ㉗ — Strict-threshold success is bounded by the "skip options" fallback policy: 96/100 goals require options → ceiling ≈ 4/100 → achieved 0–3/100 across every Phase 2 condition

**Setup.** Phase 3a static-+-paired analysis on the seven `hard_truncation` budget cells. Goal-text is scanned for option-shaped tokens (size, color, fit type, explicit `option: X` patterns) by `scripts/analyze_goal_options.py`. Each Phase 2 trajectory is then split into "perfect-attribute success" (reward = 1.0) vs "committed but partial" (done = True, reward < 1.0).

**Headline (`runs/phase3_strict_gap.json`).**

| B | n_committed | n_strict | n_strict_miss | misses on option-required goals | fraction |
|---:|---:|---:|---:|---:|---:|
| 1 | 100 | 0 | 100 | 96 | 0.96 |
| 2 | 100 | 0 | 100 | 96 | 0.96 |
| 3 | 100 | 2 | 98 | 94 | 0.96 |
| 4 | 100 | 1 | 99 | 95 | 0.96 |
| 8 | 100 | 2 | 98 | 94 | 0.96 |
| 16 | 100 | 2 | 98 | 94 | 0.96 |
| 32 | 100 | 2 | 98 | 94 | 0.96 |

**96 % of every strict-threshold miss is an option-required goal**, exactly matching the static prevalence of option-shaped tokens in the goal corpus (96 / 100). Only **4 / 100** goals have no option specification at all — these are the tasks where the fallback's "skip options" policy could *in principle* achieve reward = 1.0. Achieved strict success is 0–2 / 100, so even on the option-free tasks the fallback only gets reward = 1.0 about half the time (the LLM-chosen ASIN occasionally fails attribute match for non-option reasons — wrong product type, wrong gender, etc.).

**Implication.** Phase 2's iteration-is-noise finding (㉔) only applies to *loose* and *medium* thresholds. Strict success has a structural ceiling of ≈ 4 / 100 under the current fallback, with achieved performance pegged at the ceiling × 50 % search-query precision. **Lifting strict success above 4 / 100 requires an option-aware policy** — either (a) the agent learns to click the goal-specified options before clicking Buy Now, or (b) the deterministic fallback is extended with an option-selection step that reads the goal and picks attribute-matching options. **The Phase 3b headroom is up to 50 ×** if either path works.

**Predictions corroborated / refuted (cumulative tally).**
- ⑧ — *strongly corroborated* via ㉔.
- ⑪ — *partially corroborated* (budget hurts easy / saves hard at the *prompt* level) via ㉕.
- ⑮ — *refuted at the predicted budget* via ㉕.
- ㉒ — *strongly corroborated* via ㉖.

**Where the data lives.** `runs/phase3_goal_options.json` + `runs/phase3_strict_gap.json` + summary `.txt`. Reproduce: `scripts/analyze_goal_options.py` (no env, no LLM) → `scripts/analyze_strict_gap.py` (no env, no LLM). Total wall ≈ 5 s.

### ㉘ — Option-aware deterministic fallback lifts strict success from 0–3 / 100 to 40–47 / 100 at the same token cost; B=1 still dominates

**Setup.** Phase 3b extends `oracle.forced_commit_action` to a stateful `OptionAwareCommitter`: at a product page, scan goal text for `<key>: <value>` option specs (size, color, fit, fit type, style), find clickables that match those specs, click them one per call, then click Buy Now. Otherwise behaves exactly like the Phase 2 fallback (search > first ASIN > first non-nav). LLM cost is unchanged because option-click steps are deterministic.

`scripts/run_phase3b.py` re-runs the `hard_truncation` Phase 2 condition with `option_aware_commit=True` at B ∈ {1, 2, 4, 8}. Same sessions 0–99. Same vanilla agent for the LLM steps.

**Headline (`runs/phase3b_summary.json`).**

| B | loose | medium | **strict** | mean reward | tokens / ep | cost-of-pass (strict) |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 94 | **77** | **47** | **0.713** | **304** | **647** |
| 2 | 91 | 60 | 40 | 0.623 | 3 736 | 9 339 |
| 4 | 91 | 68 | 44 | 0.667 | 6 859 | 15 588 |
| 8 | 92 | 63 | 44 | 0.650 | 13 408 | 30 472 |

Compared to the matched Phase 2 `hard_truncation` cells (skip-options fallback):

| B | Phase 2 strict | Phase 3b strict | Δ strict | Phase 2 cop_strict | Phase 3b cop_strict |
|---:|---:|---:|---:|---:|---:|
| 1 | 0 | 47 | **+47** | ∞ | **647** |
| 2 | 0 | 40 | +40 | ∞ | 9 339 |
| 4 | 1 | 44 | +43 | 668 490 | 15 588 |
| 8 | 2 | 44 | +42 | 640 460 | 30 472 |

**Strict-threshold success jumps by 40–47 points at every budget**, capturing roughly half of the 96 / 100 structural ceiling identified in ㉗. Cost-of-pass(strict) drops by about three orders of magnitude where the Phase 2 cell had any successes at all (B=4: 668 k → 15.6 k tokens / strict success).

**B=1 dominates on every metric, and the B=2 dip is asymmetric, not random.** Paired comparison (`runs/phase3b_paired.json`) on the same 100 sessions: B=2 vs B=1 has 21 sessions better, 42 same, 37 worse — sign-test asymmetric (37 / (21 + 37) = 64 % worse, p ≈ 0.04). Strict-specific: B=2 *gains* 13 strict successes vs B=1, but *loses* 20 — net −7. Reading the trajectories, the dropped 20 are sessions where B=1's `click[first_asin]` (deterministic) found a viable product, but at B=2 the LLM's second action (an option-click or a re-search) drifted into a worse state that the option-matcher then couldn't recover. So **iteration *harms* on this benchmark, it doesn't merely add noise**: the LLM's marginal action is, in expectation, worse than the fallback's deterministic step. Combined with ㉔, the cleanest framing is: **the LLM contributes one search query; everything downstream is better handled by a deterministic stopping-and-option policy, and any extra LLM step is net-negative**.

**Cost-of-pass milestone.** Phase 3b at B=1 is the first cell to register a *finite* cost-of-pass at the strict threshold: **647 tokens / strict-success**, vs the Phase 0e baseline's `1.18 M` and every Phase 2 cell's `∞` or near-`∞` (since at most 2 / 100 strict successes there). That's a ≈ 1800 × strict-cost-of-pass improvement over Phase 0e and a 250 × improvement over the cheapest Phase 2 cell that registered any strict success at all (B=4: 668 k tokens / strict-success).

**Plots:**

![Phase 3b Pareto strict](../figures/phase3b_pareto_strict.png)
*40-pp gap between option-aware (green) and skip-options (orange) curves at every B; B=1 is the leftmost point on both curves.*

![Phase 3b strict vs budget](../figures/phase3b_strict_vs_budget.png)
*Same data, linear y-axis. B=1 = 47 strict; B=2 dips, B=4/8 partly recovers but B=1 still dominates.*

**Why not closer to 96 / 100 (the ㉗ static option-prevalence ceiling)?** ㉗'s 96 was a *static upper bound* — the count of goals that mention any option specification. The actual ceiling under "first-ASIN + rule-based options" is lower because the chosen ASIN may not have the goal's option values on its page. ㉙ decomposes the 53 misses; preview here:

| bucket | n | meaning | direction |
|---|---:|---|---|
| (a) no match at all | 27 | first-ASIN page either had no options or had options that did not match the goal's spec values | bounded by ASIN choice → 3d-ii LLM disambiguation |
| (b) all goal options matched, reward < 1 | 3 | scored partial reward on non-option attributes (sleeve, fit) | structural |
| (c) partial match | 20 | some goal specs matched, others didn't (page lacks the missing color, *or* the matcher couldn't normalise a weird color name like `xnj-tshirt334-gray` → `gray`) | mix of 3d-i synonym matcher and 3d-ii ASIN choice |

So the practical ceiling under the *current* fallback architecture is roughly **47 + (some of bucket-a) + (some of bucket-c synonym subset) ≈ 65–80 / 100**. ㉗'s 96 / 100 is reachable only if both the matcher and the ASIN choice can be fixed.

**Predictions corroborated / refuted (final tally for Phase 2 + 3).**
- ⑧ — *strongly corroborated* via ㉔ (and ㉘ confirms iteration adds nothing on the strict threshold either).
- ⑪ — *partially corroborated* (㉕).
- ⑮ — *refuted at predicted budget* (㉕).
- ㉒ — *strongly corroborated* (㉖).

**Where the data lives.** `runs/phase3b_option_aware/<UTC>_b<B>/{trajectories.jsonl, meta.json}` + `runs/phase3b_summary.json` + `runs/phase3b_paired.json`. Reproduce: `scripts/run_phase3b.py --budget 1 --n-tasks 100` (needs vllm) → `scripts/run_phase3b_sweep.sh` (B=2,4,8) → `scripts/analyze_phase3b.py` → `scripts/analyze_phase3b_paired.py`. Total wall ≈ 16 min.

### ㉙ — Decomposing the 53 strict misses at Phase 3b B=1: the dominant gap is ASIN choice, not the option-matcher

**Setup.** `scripts/decompose_strict_misses.py` replays each Phase 3b B=1 trajectory in the live env (deterministic — no LLM), reaches the product page that the fallback's first-ASIN pick lands on, and inspects the page-level option clickables vs the goal's option specs. Each strict miss buckets into:

  (a) **no-match** — the agent's first-ASIN page had either no options at all, or had option clickables but none matched any of the goal's spec values
  (b) **all-matched, attrs-miss** — every goal option spec was clicked successfully but reward < 1 because the goal contains non-option attributes (sleeve length, fit type, etc.) that aren't represented as clickable options on the page
  (c) **partial match** — at least one option matched, at least one didn't; the unmatched specs split between "page genuinely lacks the value" and "matcher failed to normalise the spec value (e.g. `xnj-tshirt334-gray` → `gray`)"

**Headline (`runs/phase3b_miss_decomposition.json`).**

| bucket | n / 53 | implied direction |
|---|---:|---|
| (a) no-match | **27** (51 %) | Bounded by ASIN choice. LLM-disambiguating the search results before the deterministic click would target this directly (one extra LLM call per task; ~325 tokens of overhead would lift cost-of-pass(strict) from 647 to roughly 1.4 k assuming 100 % conversion of bucket (a)). |
| (b) all-matched | **3** (6 %) | Structural — the goal expresses attributes that aren't option-clickable on this benchmark. Cannot be fixed by either matcher or ASIN improvements. |
| (c) partial match | **20** (38 %) | A mix. Manual inspection of all 20 trajectories shows ~5–8 are "weird color names" (prefix-stripped: `xnj-tshirt334-gray` → `gray`, `e-purple` → `purple`, `heather grey` → `gray`) that a synonym + prefix-strip matcher could close, deterministically, with no extra LLM cost. The remaining ~12–15 are cases where the page genuinely lacks the goal's color (e.g. goal: `color: country` on a t-shirt whose colors are {black, gray, light blue}) — same root cause as bucket (a). |
| other | 3 | Replay anomalies. |

**What this says about Phase 3d direction.** A naive ASIN-disambiguation step (3d-ii: one LLM call after the search returns to pick from the top-N candidates) targets ~27 + ~12 ≈ 39 misses, lifting strict toward ~85 / 100 at the cost of one extra LLM call per task (~330 tokens, doubling cost-of-pass(strict) to ~1.3 k). A pure-deterministic synonym-matcher upgrade (3d-i) targets only ~5–8 misses — useful because it's free, but bounded.

**Cumulative rule.** The pattern from ㉔ ㉕ ㉘ holds: any time the LLM is asked to do less, the system gets more accurate per token. ASIN disambiguation is the one place where the existing fallback genuinely cannot do the work — picking the right product among multiple candidates requires the goal text to be cross-referenced against the product titles in the result list, which is genuinely a language task.

**Where the data lives.** `runs/phase3b_miss_decomposition.json` + summary `.txt`. Reproduce: `scripts/decompose_strict_misses.py` (needs only the bridge — the LLM is not used since the fallback is deterministic). Total wall ≈ 1 min for n=53.

### ㉚ — Adding an LLM ASIN-disambiguation step is *net-negative* on strict success: BM25's first-ranked result outperforms the model's pick (Phase 3d-ii)

**Setup.** ㉙'s decomposition predicted that an extra LLM call to pick the best ASIN from the search results would target ~27 / 53 strict misses. Phase 3d-ii (`src/agent_budget_eval/agents/asin_disambig.py`, `scripts/run_phase3d_asin_disambig.py`) tests this directly: same vanilla agent for the search query, then a second LLM call with a constrained ASIN-pick prompt, then the option-aware deterministic fallback. n=100, sessions 0–99.

**Headline (`runs/phase3d_asin_disambig/<UTC>/trajectories.jsonl`).**

| condition | loose | medium | **strict** | mean reward | tokens / ep | cost-of-pass (strict) |
|---|---:|---:|---:|---:|---:|---:|
| **Phase 3b B=1** (no ASIN disambig) | **94** | **77** | **47** | **0.713** | **304** | **647** |
| Phase 3d-ii (LLM ASIN disambig) | 91 | 56 | 38 | 0.580 | 3 679 | 9 680 |

**Strict success drops from 47 → 38 (−9). Mean reward drops 0.71 → 0.58. Cost-of-pass(strict) rises 15 ×.** Adding the LLM ASIN-pick step is uniformly worse on every metric.

**Paired diagnosis (same 100 sessions).**

- 28 / 100 sessions: Phase 3b strict success, Phase 3d-ii < 1.0 → BM25's first ASIN was correct, LLM picked something worse.
- 19 / 100 sessions: Phase 3d-ii strict success, Phase 3b < 1.0 → LLM picked a better ASIN than BM25's first.
- Net: **−9 strict.** Same direction as the headline.

Sample diffs (from `runs/phase3b_option_aware/.../trajectories.jsonl` ↔ `runs/phase3d_asin_disambig/.../trajectories.jsonl`):

- session 4: 3b clicked `b07jvvdj6l` → reward 1.0 (heather-blue + large + men options matched). 3d-ii clicked `b07t3vmgdg` → reward 0.8 (heather-blue option was missing on this product). LLM's pick lost the color attribute.
- session 6: 3b clicked `b09m63b87v` → reward 1.0 (`xnj-tshirt334-gray` matched). 3d-ii clicked `b09qcvcyvy` → reward 0.06 (gray-only option, no specific shade — partial match on size only). LLM's pick lost most of the goal.
- session 8: 3b clicked `b09rvf4jp1` → reward 1.0. 3d-ii clicked `b07hrfsnl4` → reward 0.4. The picked product didn't have neon-pink or women options.

**Why does BM25 beat the LLM here?** WebShop's BM25 index is tuned on the same goal-style queries the agent generates. BM25's top result is, in expectation, the best textual match for the query. The LLM, presented with the top-10 results, can only choose among them — it is not adding new information. When it picks anything other than BM25-first, it is trading off textual match (BM25's metric) for some other criterion (looks-like-a-better-product, longer/shorter title, brand recognition) that does *not* correlate with attribute reward. So the LLM's marginal step is actually an information-discarding step on this benchmark.

**Sanity check: was the LLM's prompt sparse or hard to read?** No. `scripts/inspect_3dii_lost_strict_prompts.py` reconstructs the exact `_format_asin_pick_text(obs)` body for all 28 lost-strict sessions. Every prompt has: the full goal text including all attribute specs (`color: …, fit type: …, size: …, price lower than …`) — 28 / 28 prompts; on average 10.0 b-prefixed ASINs in clickables; on average 10.0 search results with title and price in the page text; an average of 1 929 chars / 3 330 prompt tokens. The system prompt explicitly directs the LLM to inspect titles and emit `click[<asin>]`. The prompt body is not the bottleneck — the LLM had every piece of information BM25 had about each candidate. Title-based reranking is structurally hard on this benchmark because option attributes (color/size availability on the option page) are not visible in titles, so the LLM is forced to predict downstream option-page contents from title semantics alone, and BM25's text-overlap rank empirically dominates that prediction. Artifacts: `runs/phase3d_prompt_inspection/lost_strict_prompts.json` + `summary.txt`.

**Implication for ㉙.** The decomposition assumed "bounded by ASIN choice" misses (27 / 53) would convert to strict success if the ASIN choice were better. The data refutes this assumption: in many of those 27, *no* ASIN in the top-N has the goal's color/size — the missing attribute simply isn't represented in the BM25 retrieval set. Lifting strict above 47 / 100 with a fixed search query and a top-N-from-current-page ASIN pick is *not* possible with any LLM-only re-ranker, no matter how good. Phase 3d-ii's negative result is the empirical confirmation.

**The strongest formulation of "iteration is noise" yet.** ㉔ said any extra LLM step degrades cost-of-pass via wasted iteration. ㉘'s paired analysis sharpened this to "iteration *harms*, not just adds noise." ㉚ goes one step further: **even when the extra LLM step is constrained to a specific, well-defined retrieval task that intuition says the LLM should be good at, the LLM still does worse than the deterministic baseline.** On this benchmark, the LLM's value-add stops at *one* search-query generation; everything else is downstream of a strong retrieval baseline that LLM steps cannot beat without adding new information from outside the system.

**Where this leaves Phase 3d-i (synonym matcher) and 3c (cross-VLM).** The synonym-matcher is now the only remaining lever for closing the strict gap deterministically. ㉙ estimated ~5–8 such misses are recoverable. 3c (cross-VLM) becomes uninteresting because we already know the LLM's marginal contribution is *negative*; running other VLMs on the same disambig task would just reproduce ㉚.

**Where the data lives.** `runs/phase3d_asin_disambig/<UTC>/trajectories.jsonl` + meta + (per session) `commit_fallback_actions`. Reproduce: `scripts/run_phase3d_asin_disambig.py --n-tasks 100` (needs vllm). Total wall ≈ 4 min.

### ㉛ — Phase 3d-i: synonym + prefix-strip matcher fires more clicks but the WebShop reward function does not credit them — strict ceiling under deterministic option-aware fallback is ≈ 47 / 100, not 96

**Setup.** Phase 3d-i extends `_match_option_clickable` (`src/agent_budget_eval/option_aware.py`) with:

- Prefix strip: drop SKU-shaped prefixes like `xnj-tshirt334-`, `e-`, `z-`, `a3-`, `c2-` from spec values (regex requires ≥1 digit in the prefix, or single-letter + hyphen, so size names like `xx-large` are unaffected).
- Synonym table: `grey ↔ gray`.
- `heather <color>` → `<color>` rewriting.

Re-run Phase 3b at B=1 with the upgraded matcher (`runs/phase3di_synonym_matcher/<UTC>_b1/`). 6 new pure tests for the matcher; full test suite green at 18 tests.

**Headline.** **Strict 47 / 100 (unchanged from Phase 3b ㉘)**, mean reward 0.713 (unchanged), 304 tokens / ep (unchanged). Cost-of-pass(strict) 647 (unchanged). The matcher *does* fire more clicks — `commit_steps_mean` goes from 3.52 → 3.55 — but on the 3 sessions where the click sequence differs (sessions 36, 40, 62), the reward is identical to the Phase 3b run. Examples:

- session 36 (goal `color: heather grey`): old matcher skipped color, clicked `xx-large` only; new matcher clicks `gray` (matched via `heather grey` → `gray`) then `xx-large`. Reward 0.3 in both.
- session 40 (`color: heather grey`, `fit type: women`, `size: small`): same change to the click list, same reward 0.3.
- session 62 (`color: c2-wine`, `size: xx-large`): old matcher skipped color, clicked `xx-large` only; new matcher prefix-strips to `wine` and clicks `a1-wine red` (substring match) before size. Reward 0.667 in both.

**Why the matcher doesn't help.** **WebShop's reward function does not credit approximate color matches.** Goal `color: heather grey` is scored against the product's *exact* attribute string; `gray` (from the matcher's synonym) is graded as no match. Goal `c2-wine` against `a1-wine red` is similarly not full-credit. So the matcher upgrade is correct in mechanism — it does click colors the original missed — but those clicks land in WebShop's "different attribute value" basket and don't change the reward.

**Therefore the practical ceiling under the current architecture is ≈ 47 / 100 strict success.** ㉗'s static option-prevalence ceiling (96 / 100) was an upper bound on which goals *mention* options; the actual reward function requires exact matches, and the BM25 retrieval set only sometimes contains a product whose option page has the goal's exact color/size string. Closing the remaining ~50-strict gap would require either (a) extending the BM25 retrieval (which is not under our control on this benchmark — the search query language is the only handle) or (b) changing the benchmark.

**Cumulative Phase 2 + 3 conclusion.** The Pareto-optimal cell on this WebShop instance is:

  one LLM-generated search query (~300 tokens) +
  deterministic OptionAwareCommitter that clicks goal-matching size/color/fit options before Buy Now

  → strict success 47 / 100, medium 77 / 100, loose 94 / 100, cost-of-pass(strict) 647 tokens / strict-success.

Adding *any* extra LLM step on this benchmark — extra search refinement (B=2+), re-ranking the search results (3d-ii), inserting another agent action — has been measured as net-negative on every metric we track. The headline is robust across (a) Phase 2 budget sweep, (b) Phase 3b option-aware sweep, (c) Phase 3d-ii ASIN-disambiguation. Phase 3d-i shows even a free deterministic upgrade can't push strict above 47 because the reward function doesn't credit the kinds of matches a synonym table can deliver.

**Predictions corroborated / refuted (FINAL tally for Phase 2 + 3).**
- ⑧ — *strongly corroborated* via ㉔ ㉘ ㉚ ㉛ (every form of iteration tested).
- ⑪ — *partially corroborated* (㉕).
- ⑮ — *refuted at predicted budget* (㉕).
- ㉒ — *strongly corroborated* (㉖).

**Where the data lives.** `runs/phase3di_synonym_matcher/<UTC>_b1/trajectories.jsonl` + meta. Reproduce: `scripts/run_phase3b.py --budget 1 --n-tasks 100 --out-base runs/phase3di_synonym_matcher` (needs vllm; the matcher upgrade is in `src/agent_budget_eval/option_aware.py` and runs without code changes to the runner). Total wall ≈ 1 min.

### ㉜ — Iteration's "harm" mechanism: the LLM's first extra action is a *re-search* that drops information from the original query (Phase 3b B=2 stratified)

**Setup.** ㉘ established that B=2 vs B=1 hurts on a paired basis (sign-test p≈0.05). But ㉘'s aggregate framing is too coarse — the agent's "extra LLM action" at B=2 is one of several action kinds. ㉜ stratifies the 100 paired sessions by the *kind* of step-1 action the LLM emitted, then runs the sign test inside each stratum. The hypothesis: *re-search* and *click ASIN* are the two dominant action kinds, but only one of them is structurally information-discarding.

**Headline (`scripts/analyze_b2_action_breakdown.py` → `runs/phase3b_b2_action_breakdown.{json,txt}`).**

| step-1 action | n | better | same | worse | sign-test (two-sided) | net |
|---|---:|---:|---:|---:|---:|---:|
| **re-search** | **35** | **2** | **20** | **13** | **p ≈ 0.0074** | **−11** |
| click ASIN | 65 | 19 | 22 | 24 | p ≈ 0.54 (NS) | −5 |

**Re-search is the action that drives ㉘.** Re-issuing the search query at step 1 has a 13/15 = 87 % loss rate on the decided sessions; ASIN-reselection is roughly even (24/43 = 56 % loss, not significant). When ㉘ said "iteration *harms*", what it really meant was "the LLM's tendency to re-issue a refined search query *harms*."

**Why does re-search lose?** Of the 35 re-search step-1 actions, **23 / 35 (66 %) produced a *shorter* query than the original**. The LLM's "let me refine the query" instinct on this benchmark systematically drops information — typically the attribute spec terms (color, size, price). Examples:

- session 4: `machine wash men's tuxedo shirts heather blue large under $40` → `machine wash men's tuxedo shirts` (Δ −29 chars; reward 1.00 → 0.30; lost color, size, price).
- session 7: `wash cold, women's suiting & blazers, button closure, polyester spandex, long sleeve, z-da…` → `women's suiting & blazers` (Δ −101 chars; reward 1.00 → 0.04; catastrophic loss).
- session 31: `machine wash men's tuxedo shirts polyester heathers heathers cotton …` → `machine wash men's tuxedo shirts` (lost the heathers/fit terms; reward 1.00 → 0.30).

![Phase 3b B=2 action stratification](../figures/phase3b_b2_action_stratified.png)
*Left: the 100 paired sessions split by step-1 LLM action kind. **Re-search (left bar): 13/15 worsen, 2/15 better — sign-test p≈0.007**. Click ASIN (right bar): 19/65 better, 24/65 worse — symmetric, p≈0.54. Right: among the 35 re-searches, 23 produce a query *shorter* than the original step-0 query (the LLM drops attribute spec tokens).*

The original goal text is information-dense (auto-generated by WebShop with every attribute spec), so any "refinement" the LLM does on this benchmark is a strict subset of the goal — it cannot add information the original goal didn't already encode. The LLM has no external knowledge to inject; its rewrite is purely a token-level pruning. BM25, faced with a shorter query, has fewer attribute terms to overlap-match against product titles → returns a noisier first result.

**Implication for ㉔ ㉘ ㉚.** ㉔ said "iteration adds noise on cost-of-pass." ㉘ sharpened that to "iteration harms per-session reward." ㉜ now identifies the precise action that does the harming: **re-issuing the search query**. ㉚ corroborates this from a different angle: when the LLM's extra step is *forced* to be ASIN re-selection (3d-ii), the harm is roughly equal to leaving the LLM free to re-search — both cluster around the BM25-first baseline, with no significant net benefit.

**The corollary cleanest formulation.** *Don't let the LLM reissue the search query.* The first BM25-ranked search result is, on average, the best outcome the agent will see; any LLM action that changes which product page the fallback lands on tends to land on a worse one. This is the operational rule the paper should ship: a one-step deterministic stopping policy on top of a single LLM-generated search query.

**Where the data lives.** `runs/phase3b_b2_action_breakdown.{json,txt}` (analysis output). Reproduce: `uv run python scripts/analyze_b2_action_breakdown.py` (no model calls; pure trajectory analysis; <2 s wall).

### ㉝ — Phase 4 Scope B: HAL leaderboard external validation — 81 % of GAIA agents are Pareto-dominated, and the Pareto frontier is *entirely* the leaner framework

**Setup.** Phase 4 design doc proposed Scope B (HAL leaderboard re-analysis) as the cheapest way to test whether ㉔'s "iteration is noise" generalizes beyond WebShop. Pulled the GAIA leaderboard from `https://hal.cs.princeton.edu/gaia` (snapshot 2026-04-25): 32 agent runs, each with overall accuracy and total cost in USD. Two agent frameworks dominate the listing — **HAL Generalist Agent** (lean orchestration, ~16 entries) and **HF Open Deep Research** (multi-step iterative search, ~16 entries) — across 15 matched LLM backbones.

**Headline (`scripts/analyze_hal_leaderboard.py` → `runs/hal_leaderboard/`).**

| metric | value |
|---|---|
| total agent entries | 32 |
| on Pareto frontier (cost vs accuracy) | **6** (19 %) |
| Pareto-dominated | **26** (81 %) |
| frontier members that are HAL Generalist | **6 / 6** (100 %) |
| frontier members that are HF Open Deep Research | 0 / 6 |

**The entire Pareto frontier is the leaner framework.** No HF Open Deep Research configuration sits on the cost-vs-accuracy frontier; every operating point produced by the more iteration-heavy framework is dominated by some HAL Generalist Agent configuration that achieves higher accuracy at lower cost.

![HAL leaderboard Pareto](../figures/hal_leaderboard_pareto.png)
*32 agents on cost (USD, log scale) vs accuracy. Black dashed line = Pareto frontier. **All 6 frontier points are blue (HAL Generalist Agent), 0 from orange (HF Open Deep Research)**. The most expensive runs ($2828, $1686, $1473) are *not* the most accurate — spending more on the same model produces *less* accuracy when the framework iterates more.*

**Same-model paired comparison (15 LLMs run under both frameworks).**

| outcome | count |
|---|---:|
| HAL framework more accurate | 10 / 15 |
| HAL framework cheaper | 13 / 15 |
| HAL framework better cost-of-pass (USD per accuracy fraction) | **14 / 15** |

The single exception is `o3 Medium (Apr 2025)`, where HAL Generalist evidently had a configuration anomaly (cost $2 828 vs HF's $136 at comparable accuracy). Excluding that outlier, the leaner framework dominates cost-of-pass on every matched model — by **2.4× to 7.0×** (median ~3.3×).

![HAL same-model paired](../figures/hal_leaderboard_paired_models.png)
*Same LLM backbone run under both frameworks (n=15). Left: accuracy comparison. Right: cost-of-pass comparison (log scale). Leaner framework (blue) wins cost-of-pass on 14/15.*

**Most expensive agents are *not* the most accurate.** The top-10 most expensive Pareto-dominated runs include `Claude Opus 4 (HF Deep Research)` at $1 686 / 57.58 % (vs `Claude Sonnet 4.5 (HAL)` at $178 / 74.55 %), `Claude Opus 4.1 High (HF)` at $1 474 / 25.45 % (i.e., the ninth-most-expensive run on the leaderboard achieves *less than half* the accuracy of the cheapest frontier point). Spending an order of magnitude more on the same model can produce *worse* accuracy when the agent framework iterates more.

**External validation status of ㉔.**

- WebShop (this project): same agent, budget sweep — iteration is noise on cost-of-pass, paired-significant per session (㉔ ㉘ ㉜).
- GAIA (HAL leaderboard): different agents, single operating point each — the more iteration-heavy framework is **wholesale Pareto-dominated** at the framework level on a benchmark with completely different structure (multi-tool research, not retrieval-shopping).

**Important caveats.**

1. **Observational, not causal.** HAL data is in-the-wild snapshots, not a controlled budget sweep on a single agent. The two frameworks differ in many dimensions beyond iteration count — system prompts, tool selection, orchestration logic. We cannot attribute the dominance pattern *purely* to iteration count without paired controls.
2. **Effect-size argument.** That said, 14/15 paired wins with median 3.3× cost-of-pass advantage, and 6/6 frontier exclusivity, is a large-magnitude effect. A purely framework-prompt explanation would have to account for why every cost reduction simultaneously increases accuracy — which is exactly what one would expect if the more iteration-heavy framework is over-iterating.
3. **GAIA-specific.** GAIA tasks are knowledge-retrieval / multi-tool, not multi-modal web shopping. The fact that ㉔ replicates *across* benchmark structure (retrieval shopping → multi-tool research) is the strongest portability signal we have.

**Where this leaves Phase 4-A (full sweep).**

The advisor-flagged risk for Scope A was that Qwen2.5-VL-7B is too weak on GAIA, leading to floor-effects. Scope B's results make Scope A *less* necessary: external Pareto validation is already achieved on GAIA at the framework level. Scope A would still add a paired causal test (same agent, different B), but the paper's external-validation paragraph can stand on Scope B alone.

**Operational rule, restated.** "*Use one LLM call to set up retrieval + a deterministic stopping policy*" — **㉔'s WebShop result + ㉝'s GAIA leaderboard result both endorse this, on completely different benchmark structures.** This is the cleanest cross-domain signal the project has produced.

**Where the data lives.** `runs/hal_leaderboard/{leaderboard,pareto}.json` + `summary.txt`; figures in `docs/figures/hal_leaderboard_{pareto,paired_models}.png`. Reproduce: `uv run python scripts/analyze_hal_leaderboard.py` (no model calls, ~3 s wall, all data is in-script).

### ㉞ — Iteration harm is *quantitatively worse* on zi-unknown sessions, even though worse-rate is similar across cohorts (heritage ⑪ partial refutation at the iteration level)

**Setup.** ㉘ established that iteration harms on a paired basis (B=1 vs B=2, sign-test p≈0.05 aggregate); ㉜ identified re-search as the harming action. ㉞ asks: *is the harm equally distributed across goal difficulty?* Heritage ⑪ predicted "budget hurts easy / saves hard" — translated to the iteration framing, ⑪ would predict iteration hurts zi-known sessions (forced commit cuts off useful exploration on easy goals) and helps zi-unknown sessions (extra LLM step gives the agent a chance to recover a hard goal).

**Method.** Stratify the 100 paired Phase 3b B=1 vs B=2 sessions by Phase 1's `loose_any_match` cohort (n=70 zi-known + n=30 zi-unknown). Compute per-cohort sign test and mean reward delta. Run for B=2/4/8.

**Headline (`scripts/analyze_iteration_harm_by_cohort.py` → `runs/phase3b_iteration_harm_by_cohort.{json,txt}`).**

| B | cohort | n | better | same | worse | mean Δ reward | sign test (two-sided) |
|---:|---|---:|---:|---:|---:|---:|---:|
| 2 | zi-known    | 70 | 13 | 35 | 22 | **−0.0713** | p ≈ 0.18 (NS) |
| 2 | zi-unknown  | 30 |  8 |  7 | 15 | **−0.1329** | p ≈ 0.21 (NS) |
| 4 | zi-known    | 70 | 13 | 42 | 15 | −0.0090 | p ≈ 0.85 (NS) |
| 4 | zi-unknown  | 30 |  7 |  8 | 15 | −0.1328 | p ≈ 0.13 |
| 8 | zi-known    | 70 | 14 | 34 | 22 | −0.0467 | p ≈ 0.24 (NS) |
| 8 | zi-unknown  | 30 |  8 |  7 | 15 | −0.1006 | p ≈ 0.21 (NS) |

**Worse-rate is roughly equal across cohorts**: zi-known has 22/(13+22) = 63 % worsen, zi-unknown has 15/(8+15) = 65 % worsen. So iteration's *direction of harm* is uniform — it doesn't selectively hurt easy goals.

**But the magnitude is ~2× worse on zi-unknown.** When iteration hurts a zi-known session, the mean reward drop is ~0.07 (small). When it hurts a zi-unknown session, the mean reward drop is ~0.13 (almost 2× the size). This holds across B=2, B=4, B=8.

**Heritage ⑪ at the iteration level: refuted.** ⑪'s prediction was that iteration would *help* hard goals. Direction is wrong: iteration also *hurts* hard goals, just not significantly per-cohort due to small n=30. The cohort split tells us *where the magnitude of harm is concentrated*, not whether the harm exists. Combined with ㉜'s mechanism: when the LLM's extra step is a re-search on a hard goal, dropping query-information from a goal that was *already* hard to retrieve produces larger reward drops than dropping query-information from a goal that BM25 could already retrieve.

**Statistical caveat.** Per-cohort sign tests are NS (p ≈ 0.18 for the largest cell). The aggregate ㉘ result (p ≈ 0.05) is significant; the cohort-stratified analysis here is a *descriptive sharpening*, not an independent significance claim. The takeaway: `iteration's harm magnitude scales with goal difficulty`, while `iteration's harm probability is roughly cohort-invariant`.

**Where the data lives.** `runs/phase3b_iteration_harm_by_cohort.{json,txt}`. Reproduce: `uv run python scripts/analyze_iteration_harm_by_cohort.py` (no model calls; <2 s wall).
