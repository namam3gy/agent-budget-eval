# Insights — Cost-aware sequential decision-making for VLM agents

> Findings from running budget-conditioned VLM agents on WebShop (and downstream domains). Each finding numbered. The numbering is **continuous from `vlm_budget_eval/` ⑤–㉒** so cross-references stay clean: this project's findings start at ㉓.

Last updated: 2026-04-25 (Phase 2 sweep complete; ㉔ ㉕ ㉖ ㉗ landed, n=100 each)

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
- [`phase1_sufficiency_hist.png`](../figures/phase1_sufficiency_hist.png) — sufficiency-point distribution per threshold; loose mass concentrated at `k = 0`.
- [`phase1_wasted_rate_hist.png`](../figures/phase1_wasted_rate_hist.png) — wasted-iteration rate distribution; almost everything piles at `1.0`.
- [`phase1_oracle_vs_agent_reward.png`](../figures/phase1_oracle_vs_agent_reward.png) — per-task scatter of agent's final reward vs oracle's reward at `k = 0`. The vertical band at `agent_reward = 0` going up to `oracle_reward ≈ 1.0` is the wasted-iteration story in one picture.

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

### ㉔ — A deterministic forced-commit fallback collapses cost-of-pass by ~1000× (323 540 → 323 tokens / loose-success at B=1)

**Setup.** Phase 2 sweep (n=100, sessions 0–99), two conditions × six step budgets B ∈ {1, 2, 4, 8, 16, 32}. Both conditions wrap the same forced-commit fallback (`oracle.forced_commit_action`, `commit_on_exhaust=True`) so when the agent's budget runs out, a deterministic `buy_now > search > first_asin > first_non_nav` policy takes over with **zero LLM cost**. Cost-of-pass numerator counts only agent-turn tokens; fallback steps are free in this metric.

**Headline (`runs/phase2_consolidated.json`).**

| condition | B | tokens / ep (mean) | loose success | cost-of-pass (loose) |
|---|---:|---:|---:|---:|
| Phase 0e vanilla (no fallback) | 15 | 22 648 | 0.07 | **323 540** |
| budget_prompt | 1 | 396 | 0.95 | **417** |
| hard_truncation | 1 | 304 | 0.94 | **323** |
| budget_prompt | 32 | 57 405 | 0.95 | 60 427 |
| hard_truncation | 32 | 48 113 | 0.91 | 52 871 |

**B=1 hard_truncation buys 94 % loose success at 323 tokens / success — three orders of magnitude below the Phase 0e baseline.** The Phase 1 ㉓ analysis estimated a "theoretical floor" of ≈9 k tokens by extrapolating from agent token counts at the sufficiency point; the actual Pareto-optimal cell is **30 × cheaper than that estimate**, because at B=1 the agent contributes a single search query (~300 tokens) and the deterministic policy finishes the episode for free.

**Plots:**
- [`phase2_pareto.png`](../figures/phase2_pareto.png) — cost-of-pass (loose) vs success rate, both conditions overlaid. Lower-left is better.
- [`phase2_tokens_vs_budget.png`](../figures/phase2_tokens_vs_budget.png) — tokens-per-episode rises near-linearly with B.

**Interpretation.** Heritage ⑧ in its strongest form: the LLM is overwhelmingly the bottleneck. A single LLM call to *generate the search query* + a no-LLM stopping rule recovers > 99 % of the project's compute spend. Future agent designs on this benchmark should treat the search-query generation as the *only* place the LLM pays its way, and stopping as a separable cheap classifier.

**Caveat.** The fallback's reward depends on the BM25 quality of the agent's search query. The deterministic oracle's keyword extraction (≤ 4 content words from the goal) gets only 70 / 100 zi-known at the loose threshold (Phase 1 ㉓); the LLM-generated query at B=1 reaches 94–95 / 100. So part of the "1000 × improvement" credit goes to the LLM as a *better search-query generator than `extract_search_query`*, not to the fallback alone.

**Where the data lives.** `runs/phase2_{budget_prompt,hard_truncation}/<UTC>_b<B>/trajectories.jsonl`. Reproduce: `scripts/run_phase2_all.sh` (sweep) → `scripts/run_phase2_finalize.sh` (image-blind + analyses + vllm cleanup). Total wall ≈ 70 min on the shared host.

### ㉕ — Budget hurts uniformly: cost-of-pass rises near-exponentially with B for both conditions (heritage ⑪ confirmed at the cohort × prompt level; ⑮ refuted)

**Setup.** Same Phase 2 sweep. Cost-of-pass at the loose threshold:

| B | budget_prompt | hard_truncation |
|---:|---:|---:|
| 1 | 417 | 323 |
| 2 | 4 040 | 3 973 |
| 4 | 8 030 | 7 346 |
| 8 | 16 566 | 14 232 |
| 16 | 30 383 | 26 979 |
| 32 | 60 427 | 52 871 |

**Each B doubling roughly doubles cost-of-pass** while loose success rate stays in the 90–97 % band. There is no regime change — cost-of-pass is a smooth, monotonic function of B.

**Cohort split** (`runs/phase2_cohort_summary.json`, [`phase2_cohort_reward_vs_budget.png`](../figures/phase2_cohort_reward_vs_budget.png)). Sessions are split by Phase 1 sufficiency label (zi-known: loose-suff = 0; n=70; zi-unknown: n=30):

| cohort | metric | budget_prompt B≥2 (mean) | hard_truncation B≥2 (mean) |
|---|---|---:|---:|
| zi-known (easy) | mean reward | 0.510 | 0.546 |
| zi-unknown (hard) | mean reward | 0.467 | 0.443 |

The budget prompt **hurts the easy cohort by 0.036 and helps the hard cohort by 0.024**. This is heritage ⑪ ("budget hurts easy / saves hard") landing as predicted but at the *prompt* level: telling the agent it has a fixed budget makes it commit faster, which is bad if the agent would otherwise have eventually picked a better product (zi-known) and good if the agent would otherwise have spiralled into the option-loop (zi-unknown).

**⑮ "anti-calibration flip at b=3" — refuted.** No regime change is visible in the cost-of-pass curve, the success-rate curve, or per-cohort reward curves. Cost-of-pass scales smoothly across B ∈ {1, 2, 4, 8, 16, 32}. The flip predicted from `vlm_budget_eval` single-image MCQ does not generalise to this WebShop agent setup — most likely because the deterministic fallback dominates the agent's late-step behaviour.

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
- [`phase2_pareto.png`](../figures/phase2_pareto.png) — both conditions monotonically rightward as B grows.
- [`phase2_cohort_reward_vs_budget.png`](../figures/phase2_cohort_reward_vs_budget.png) — the ⑪ confirmation.

**Interpretation.** "Budget hurts" is the dominant story on this testbed: with a deterministic stopping policy already on hand, every extra LLM step the agent is allowed translates almost monotonically into wasted tokens with no commensurate accuracy gain. **The cheapest-yet-correct cell is also the simplest: B=1 + fallback.**

### ㉖ — Image-blind ablation: removing all `image_url` blocks does not change reward distribution and slightly *improves* cost-of-pass (heritage ㉒ confirmed)

**Setup.** `ImageBlindAgent` is the vanilla agent with `image_url` blocks stripped from each user message. Run with the Phase 0e config (n=100, max_steps=15, no fallback, sessions 0–99) for paired comparison.

**Headline (`runs/phase2_image_blind_comparison.json`).**

| metric | value |
|---|---:|
| paired sessions | 100 |
| n_same_reward | 95 / 100 |
| n_blind_better | 4 / 100 |
| n_vanilla_better | 1 / 100 |
| reward delta mean (blind − vanilla) | **+0.0089** |
| first-divergence step (median) | 0 |
| action-sequence Jaccard (mean) | 0.273 |
| ASIN Jaccard (mean) | 0.370 |
| total parse-failed steps | 0 vs 0 |

| condition | tokens / ep | loose success | cost-of-pass (loose) |
|---|---:|---:|---:|
| Phase 0e vanilla (with images) | 22 648 | 7 / 100 | **323 540** |
| Image-blind | 11 095 | 10 / 100 | **110 950** |

**Stripping images halves the per-episode token cost and slightly raises loose success — net cost-of-pass improvement ≈ 3 ×.** Yet the action sequence diverges at *median step 0* (the agent's very first action is different in half the paired tasks) and the ASIN-overlap Jaccard is only 0.37. So the agent *does* condition on images for the immediate action choice — they just don't carry information that translates into reward outcomes on this benchmark.

**Plot:** [`phase2_image_blind_first_divergence.png`](../figures/phase2_image_blind_first_divergence.png) — left: first-divergence step distribution (mass at 0); right: reward delta (mass at 0).

**Interpretation.** Heritage ㉒ ("vanilla abstention is image-content blind") was about no-abstain conditions on a single-image MCQ; the WebShop translation is "image content does not move final reward, but it does move which option text the model latches onto when reading the page". This is the strongest possible support for ㉒ in a no-abstain setting: **the visual modality is operationally noise on this benchmark for vanilla Qwen2.5-VL-7B**. A text-only LLM should match this agent's reward distribution at half the cost.

**Caveats.**
- The per-episode token saving (22 k → 11 k) is the cost of the *image tokens*, which `mm-processor` counts under `prompt_tokens`. So removing images directly cuts those tokens.
- `vanilla` config (no fallback) has 7–10 / 100 done — most episodes get stuck in the option-loop and contribute identical "reward 0" per session, dominating the "n_same_reward = 95" stat. A version with fallback would amplify the small reward deltas; we leave that to Phase 3 if it becomes interesting.

**Predictions corroborated / refuted.**
- ⑧ — *strongly corroborated* via ㉔.
- ⑪ — *partially corroborated* (budget hurts easy / saves hard at the *prompt* level) via ㉕.
- ⑮ — *refuted* on this testbed (no regime change in cost-of-pass) via ㉕.
- ㉒ — *strongly corroborated* via ㉖.

**Where the data lives.** `runs/phase2_image_blind/20260425T170047Z/trajectories.jsonl` + `runs/phase2_image_blind_comparison.json` + paired-comparison plot. Reproduce: `scripts/run_image_blind_ablation.py --n-tasks 100` (needs vllm) → `scripts/analyze_image_blind.py`.
