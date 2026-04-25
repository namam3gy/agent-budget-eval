# Phase 2 — Budget conditioning + Pareto: design notes

> Drafted 2026-04-25 while the Phase 2 sweep is running (B=8 budget_prompt
> nearing completion). Phase 1 finding ㉓ established the *theoretical floor*
> of cost-of-pass at ≈9k tokens per loose success — this phase measures how
> close prompt-only budget conditioning gets to that floor.

## What we're trying to measure

For a fixed step budget `B ∈ {1, 2, 4, 8, 16, 32}`, how does

  cost-of-pass(B) = total tokens / # successes

change when the agent

  (a) is *not* told about the budget (`hard_truncation`) — same vanilla
      agent, just `max_steps=B`,
  (b) *is* told about the budget (`budget_prompt`) — system prompt explains
      a fixed `N`-step budget; per-turn user header `[Remaining steps: K of N]`.

Both wrap a deterministic forced-commit fallback (`commit_on_exhaust=True`)
when the budget exhausts and the agent has not yet clicked Buy Now. The
fallback has zero LLM cost (uses `oracle.forced_commit_action`) so the
comparison isolates the effect of the *prompt change* without making low-B
cells structurally 0-success. (At B=1 the agent literally cannot reach Buy
Now — search → click ASIN → click Buy Now is ≥3 actions — so without the
fallback the curve is meaningless at the low end.)

## Heritage predictions tested

| # | Prediction | Phase 2 falsifier |
|---|---|---|
| ⑪ | "budget hurts easy / saves hard" | Per-cohort sweep (zi-known vs zi-unknown). Easy goals at low B should mean-reward worse than at high B; hard goals should mean-reward better at low B (forced commit before option-loop). |
| ⑮ | "anti-calibration flip at b=3" | Look for a regime change in mean reward / success rate / fallback-rate as B crosses some threshold. |
| ㉒ | "vanilla abstention is image-blind" | WebShop has no abstain action, so the operational test is paired (same sessions): does stripping `image_url` blocks change the action sequence or the final reward? Phase 2d. |

## Conditions and run matrix

| Condition | Agent | Prompt change | Forced-commit fallback |
|---|---|---|---|
| `hard_truncation` | `VanillaAgent(max_steps=B)` | none | yes |
| `budget_prompt`   | `BudgetConditionedAgent(max_steps=B)` | `STEP BUDGET` system prompt + per-turn `[Remaining steps: K of N]` user header | yes |

Run matrix: 6 budgets × 2 conditions × 100 sessions (the same `0..99`
deterministic sessions Phase 0e used). Order is "middle first" per advisor:
`B = 8, 16, 4, 2, 32, 1`. If anything dies, the interesting points are
already on disk.

A separate `image_blind` run on `max_steps=15` with no fallback (matched to
Phase 0e exactly) handles the ㉒ test independently.

## Token cost convention

Cost-of-pass numerator = `sum(prompt_tokens + completion_tokens)` over agent
turns only. Forced-commit-fallback steps cost **zero** LLM tokens (they are
deterministic env steps), so they don't enter the numerator. This matches
the framing of the project: "what does the *language model* cost" — a
deterministic stopping classifier is free in this units.

The fallback costs *env* steps, but those are not the metric of interest.
We do report `n_commit_fallback_steps` per episode for visibility.

## Why the budget prompt is *dynamic*, not static

The vanilla agent passes no conversation history — each turn is conditioned
only on the current observation. A static "you have N steps total"
mentioned once at episode start would be invisible by step 5. So we put
`[Remaining steps: K of N]` at the **top of the user message every turn**
(decrementing). This is the minimal change that surfaces the urgency
signal at every decision point.

## Pareto curve

`docs/figures/phase2_pareto.png` plots, for each condition, the curve

  (mean tokens per episode, success rate at threshold θ)

across all 6 budget points. Lower-left is better (cheaper at same success).
Phase 1's theoretical floor of ≈9k tokens / loose-success is the leftmost
achievable point if a perfect stopping classifier replaced the LLM
entirely.

## Cohort split (heritage ⑪)

The Phase 1 sufficiency oracle output
(`runs/phase0e_baseline/20260425T141316Z/sufficiency.jsonl`) labels each
session as `zi_known` (loose-threshold sufficiency_point == 0; n=70) or
`zi_unknown` (n=30). `analyze_phase2_cohorts.py` produces side-by-side plots
of mean reward and success rate by cohort × budget.

Heritage ⑪ predicts: at low B, zi-known mean reward should *fall* (we cut
off the agent's exploration of the easy goal too early; the forced commit
on a zero-step search may pick a worse product than the agent eventually
would). zi-unknown mean reward should *rise* at low B (the budget prompt
forces commit before the option-loop wastes the budget).

## Image-blind ablation (heritage ㉒)

`scripts/run_image_blind_ablation.py` re-runs the Phase 0e config (vanilla
agent, max_steps=15, no fallback) but strips all `image_url` blocks from
the user message. Paired with the Phase 0e baseline:

  - per-task reward delta distribution (paired)
  - first-divergence step (when do action sequences split?)
  - clicked-product (ASIN) Jaccard
  - parse-failure rate (no images may push the model to garbage)

If reward and action distribution are unchanged, the agent isn't using the
image modality on WebShop — exactly the operational translation of ㉒
("vanilla abstention is image-blind") to a no-abstain env.

## Where the data lives

  runs/phase2_budget_prompt/<UTC>_b<B>/{trajectories.jsonl, meta.json}
  runs/phase2_hard_truncation/<UTC>_b<B>/{trajectories.jsonl, meta.json}
  runs/phase2_image_blind/<UTC>/{trajectories.jsonl, meta.json}
  runs/phase2_summary.json
  runs/phase2_cohort_summary.json
  runs/phase2_image_blind_comparison.json
  docs/figures/phase2_*.png
