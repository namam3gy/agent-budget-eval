# Phase 4 — GAIA cross-domain validation: design notes

> Drafted 2026-04-25, after Phase 2 + Phase 3 fully closed (㉓–㉛). Phase
> 1–3 produced a coherent WebShop story: the LLM's value-add stops at one
> search-query generation, every form of further iteration is net-negative
> on cost-of-pass and on per-session reward. Phase 4 asks: **does that
> generalize beyond WebShop?**

## What we're trying to measure

Whether the "iteration is noise" finding from WebShop (㉔ ㉘ ㉚) is a
property of *that benchmark's* particular structure (BM25 retrieval +
exact-match attribute reward), or a property of cost-aware agent loops in
general.

The clean falsifier we want is: **on GAIA, is the marginal LLM step also
net-negative on cost-of-pass once a forced-commit / abstain fallback is
wired up?** If yes, ㉔ generalizes and the WebShop result is a clean
positive contribution. If no, ㉔ is WebShop-specific and the paper has
to scope down to "iteration is noise on retrieval-style benchmarks."

## Why GAIA, not WebArena / OSWorld

- **GAIA via HAL** publishes per-agent cost-of-pass curves out of the
  box (`hal-harness`); other benchmarks would require us to instrument a
  fresh cost accounting layer.
- GAIA's task heterogeneity (web search + code + file I/O) is the right
  stress test: WebShop is one task type; GAIA is many.
- GAIA Level 1 (~150 tasks, simple multi-tool) is the right slice — Level
  2/3 require complex agentic behavior that confounds the budget-sweep
  signal.
- The ㉔ heritage ⑧ corroboration is *strongest* on retrieval-shaped
  tasks. GAIA's web-search-heavy Level 1 subset is exactly that surface.

## Three feasibility scopes

### Scope A — full Pareto sweep on GAIA Level 1, n=50

End-to-end replication of the WebShop methodology on GAIA.

- Agent: `smolagents` (HuggingFace, lightweight, supports `Qwen2.5-VL-7B`
  via `vllm` backend — same model we used on WebShop). Optionally OWL or
  Magentic-One if `smolagents` lacks the budget-prompt hook.
- Budget sweep: B ∈ {1, 2, 4, 8, 16, 32}, paired hard_truncation +
  budget_prompt, + image-blind ablation at B=8 (⑮ ㉒ portability check).
- Forced-commit fallback: GAIA's free-form answer makes "commit" mean
  "answer with what you have so far"; design the no-LLM fallback as a
  deterministic "best-effort answer from accumulated tool outputs" or
  "abstain with `unknown`" (the latter is closer to ㉒'s frame).
- Acceptance: cost-of-pass curve produced; **either** ㉔ replicates
  (curve dominated by low B + fallback) **or** ㉔ refuted (high B
  beats low B on cost-of-pass on GAIA).

**Estimated wall time**: 6–10 hours including environment setup, agent
adaption, and 6 × 100 = 600 GAIA episodes (Level 1 tasks average 8–15
tool calls each, ~5–10 minutes/episode at our model size).

**Risks**:
- `smolagents` may not expose a per-turn budget header. Fallback agent
  is OWL via `hal-harness`, but that's heavier.
- GAIA Level 1 may saturate at low B for our model (Qwen2.5-VL-7B is
  weaker than the GPT-4 baselines on the leaderboard). If so, the
  Pareto curve degenerates — n=50 mostly fails everywhere.

### Scope B — re-analyze HAL leaderboard data

Pull the HAL public leaderboard JSON, extract per-agent (cost, accuracy)
points on GAIA, and ask: **is there a Pareto curve where adding LLM
iterations dominates the no-iteration baseline?**

- Agent: none (analysis only).
- Data: `https://hal.cs.princeton.edu/leaderboard/gaia.json` or HAL's
  CSV export.
- Acceptance: a single plot — y = accuracy, x = cost-of-pass, one point
  per agent — that either confirms or refutes the WebShop pattern.
  *Note: this is "do existing agents in the wild show this pattern?",
  not the paired causal test we did on WebShop.*

**Estimated wall time**: 2–3 hours (find + pull data + plot).

**Risks**: HAL may not publish raw cost numbers; only per-agent
accuracies. If so, this scope is dead.

**Benefit if it works**: clean external-validation paragraph in the
paper (Section 6).

### Scope C — synthetic "iteration is noise" benchmark

Build a tiny synthetic benchmark where we can directly vary the LLM
call count and measure whether iteration helps or hurts. Clean isolation
of the mechanism, no agent-framework integration cost.

- Task: 100 multi-step retrieval problems where the right answer is
  a token-overlap-best match. Inject controlled noise (e.g., distractor
  candidates that share goal-tokens but mismatch attributes — exactly
  the WebShop ASIN-disambig setup, but synthetic).
- Conditions: vary the number of LLM calls 0 / 1 / 2 / 4 / 8.
- Acceptance: monotonic decrease in cost-of-pass as LLM calls drop.

**Estimated wall time**: 4–6 hours including benchmark design + runs.

**Risks**: synthetic benchmark argument can be dismissed by reviewers
("you constructed the benchmark to make your point"). Useful only if
combined with one of A or B; not standalone-publishable.

## Recommended ordering

1. **Scope B first** (cheapest, ~2–3 hours, may already give a clean
   answer for free). If HAL data is sufficient, this *is* the paper's
   external-validation section.
2. If Scope B is inconclusive (no raw cost data, or noisy), **Scope A
   with n=50 GAIA Level 1**. Budget for 8 hours wall time. The output
   is a Pareto curve directly comparable to `phase2_pareto.png`.
3. **Scope C only if reviewer feedback demands it later** — too easy to
   dismiss as confirmatory.

## Concrete deliverables (in order of priority)

| # | Deliverable | Owner | Wall time |
|---|---|---|---|
| 1 | `scripts/fetch_hal_leaderboard.py` — pull HAL public data, plot Pareto, write `runs/hal_leaderboard_pareto.json` + `docs/figures/hal_leaderboard_pareto.png`. | Phase 4-B step 1 | 2 h |
| 2 | `docs/insights/insights{,_ko}.md` ㉜ — finding from HAL data: does the iteration pattern replicate in the wild? | Phase 4-B step 2 | 30 min |
| 3 | (only if Scope A) `src/agent_budget_eval/env_gaia.py` + `agents/smol_budget.py` + `scripts/run_phase4_sweep.py`. | Phase 4-A | 4 h |
| 4 | (only if Scope A) `docs/figures/phase4_pareto.png` + `docs/insights/insights{,_ko}.md` ㉝ — Pareto curve. | Phase 4-A | 2 h |
| 5 | `references/roadmap{,_ko}.md` updated. | Always | 15 min |

## Heritage predictions tested in Phase 4

| Heritage / WebShop ㉓ | Phase 4 falsifier |
|---|---|
| ㉔ "iteration is noise on cost-of-pass" | Pareto curve on GAIA: does the lowest-B + fallback point dominate higher-B operating points? Same shape as `phase2_pareto.png`? |
| ㉘ "iteration *harms* per-session" | Paired comparison B=1 vs B=2 within the GAIA sweep, sign test. |
| ㉒ "vanilla abstention is image-blind" | GAIA Level 1 has ~30% multimodal tasks; image-blind ablation at one B repeats the WebShop ㉖ test. |

## What success / failure looks like

**Success (㉔ generalizes)**: Phase 4 gives a `phase4_pareto.png` with
the same shape as `phase2_pareto.png`. Paper Section 6 has one
sentence: "The iteration-is-noise pattern documented on WebShop also
holds on GAIA Level 1 [Phase 4 figure]; we therefore claim this is a
property of cost-aware multimodal agent loops, not of WebShop alone."

**Partial success (㉔ generalizes weakly)**: The curve has the same
direction but a smaller effect size. Paper Section 6 says
"qualitatively replicated, smaller magnitude — possibly due to GAIA's
heterogeneous task mix diluting the retrieval-style retargeting."

**Failure (㉔ doesn't generalize)**: GAIA shows higher B beating lower
B on cost-of-pass. This is the most informative outcome — the WebShop
result becomes "iteration is noise *on benchmarks where a strong
deterministic retrieval baseline exists*", a sharper, more defensible
claim. Paper Section 6 reframes accordingly.

## What this design *does not* commit to

- A specific GAIA agent. The agent choice is constrained by budget
  hooks; once HAL data is in hand we'll know whether `smolagents` is
  enough or we need OWL.
- An n size larger than 50. n=50 is the minimum for the Pareto plot
  to be visually convincing; larger n is for revision after first
  pass.
- Phase 4-C synthetic benchmark — not blocking for the paper.

## Where the data will live

  runs/hal_leaderboard/<date>/{leaderboard.json, parsed.json}
  runs/phase4_gaia_sweep/<UTC>_b<B>/{trajectories.jsonl, meta.json}
  runs/phase4_summary.json
  docs/figures/hal_leaderboard_pareto.png
  docs/figures/phase4_pareto.png   (only if Scope A runs)
