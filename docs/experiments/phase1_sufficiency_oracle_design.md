# Phase 1 — Sufficiency-point oracle: design notes

> Draft 2026-04-25, written while the Phase 0e baseline is running.
> Final design will be ratified after Phase 0e numbers are in.

## What we're trying to measure

`wasted_iteration_rate` per Phase 0e baseline trajectory: the fraction of the
agent's steps that came **after** it already had enough information to commit
to a successful answer. Operationalises heritage finding ⑧ ("the model fails
to recognize 'I already know'") on the multi-step agent loop, and gives us
the denominator for the cost-of-pass headline figure (Pareto in Phase 2).

## Definition

For a baseline trajectory `T = [a_0, a_1, …, a_{n-1}]` with final reward
`r_n` produced by the vanilla agent on goal `g`:

- `sufficiency_point(T) := min { k ∈ [0, n] : forced_commit(state_after(T[:k+1])) yields reward ≥ θ }`
- `wasted_iteration_rate(T) := max(0, n − sufficiency_point) / n`
- If no such `k` exists (forced commit never succeeds), the trajectory is
  classified as `not_sufficient` and excluded from the rate.

`θ` matches the success thresholds used in `analyze_phase0e.py`
(`{0.0+, 0.5+, 1.0}`) so we can report the rate at multiple strictness
levels.

## "Forced commit" — what does the oracle actually do?

The oracle plays the agent for the *remainder* of the trajectory, but with a
fixed, near-greedy policy that tries to terminate as fast as possible. The
exact policy depends on the page type at state `s`:

| Page state | Forced-commit sequence |
|---|---|
| **Home** (search bar) | search(keywords from goal) → click first ASIN → click buy now |
| **Search results** (no search bar, ASIN clickables) | click first ASIN → click buy now |
| **Product page** (buy now visible) | click buy now |
| **Product page with options** | click buy now (no option selection — measures default reward) |
| **Done** | (no-op, episode already terminated) |

Two design decisions are baked in here:

1. **No option selection during forced commit.** This is the key choice. We
   want `sufficiency_point(T)` to mean "from state s, the cheapest commit
   yields reward ≥ θ". If the oracle selects options, it's doing extra
   work that the live agent didn't, and the metric drifts from "did the
   agent know enough" to "did the *oracle* play well from here". To avoid
   this, the oracle commits with whatever defaults are active.

2. **Search uses goal keywords, not the agent's actual queries.** When the
   agent hasn't searched yet, the oracle does a generic search with
   keywords drawn from the goal text. This makes `sufficiency_point ≤ n`
   reachable for goals where the agent's first observation is enough to
   commit, even if the agent itself never searched.

## Cost

Per task, the worst case is `O(n)` forks with up to `n` action replays each
= `O(n²)` agent actions. With `n=15`, that's 225 agent actions / task. At
~3 s / action (Phase 0d single-stream rate), 100 tasks ≈ **19 hours
sequential**. Two ways to bring this down:

- **Step skip**: cap the fork grid to every-2nd or every-3rd step
  (Q3 in `roadmap.md`). Expect ~5× speedup with little change to the
  sufficiency *distribution* (we miss the exact integer point but bracket
  it).
- **Binary search**: assume the sufficiency function is monotone in `k`
  (more info → at least as good a forced commit). O(log n) forks per
  task, ~30× speedup. The monotonicity assumption is *almost* true but
  can be violated when an option click changes the focused product.
  Validate empirically on a subset before committing to binary search.
- **Replay caching**: store `(actions[:k], state_signature)` so identical
  prefixes don't re-execute. Useful only if many trajectories share
  prefixes — in our setting, search queries differ per goal, so the
  shared prefix is usually just `reset()` → small win.
- **Concurrent envs**: run M WebShop bridges on different ports, partition
  tasks across them. Linear M× speedup, but adds infra.
- **vllm batching for the agent inside the oracle**: not applicable here
  — the agent is *not* in the loop during forced commit; only WebShop
  + the deterministic policy.

Picking a starting point: **every-2nd step + binary-search validation
on a 10-task subset, then full grid only on a 30-task subset**. Total
budget: ~30 minutes of WebShop time. Then judge whether full 100-task
oracle is worth the longer run.

## Implementation sketch

```
src/agent_budget_eval/oracle.py:
    class SufficiencyOracle:
        def __init__(self, env_factory, baseline_traj):
            self._env_factory = env_factory   # callable -> fresh WebShopEnv
            self._traj = baseline_traj
        def sufficiency_point(self, theta=0.5, every=1) -> int | None:
            for k in range(0, len(self._traj.steps), every):
                if self._fork_and_commit(k) >= theta:
                    return k
            return None
        def _fork_and_commit(self, k) -> float:
            env = self._env_factory()
            env.reset(session=self._traj.session)
            for a in self._traj.steps[:k]:
                env.step(a.action)
            # forced commit from current state
            return _commit_loop(env, self._traj.initial_observation)

scripts/run_sufficiency_oracle.py:
    - Reads runs/phase0e_baseline/<UTC>/trajectories.jsonl
    - For each traj, computes sufficiency_point at theta in {0.0+, 0.5+, 1.0}
    - Writes runs/phase1_oracle/<UTC>/sufficiency.jsonl
      schema: {task_idx, n_steps, sufficiency_point[theta], wasted_rate[theta]}

scripts/analyze_phase1_oracle.py:
    - Distribution of wasted_iteration_rate per theta
    - Per-cohort split (zi-known vs zi-unknown — see open Q below)
    - docs/figures/phase1_wastefulness.png + summary.json
```

## Open questions for the kickoff

- **OQ1 — Forced-commit on a product page with required options:** does
  WebShop reject `click[buy now]` if a size hasn't been picked? If so, the
  oracle needs to pick *some* size (probably the first listed) before buy
  now, and we should mark which sufficiency points required option picks.
- **OQ2 — Goal-keyword search:** which keywords does the oracle's
  initial search use? Reuse the `extract_search_query` heuristic from
  `scripts/run_scripted_smoke.py`, or use the agent's *first* search
  query? The latter is more apples-to-apples for measuring "would the
  agent have done well if it stopped earlier?".
- **OQ3 — Monotonicity of sufficiency:** verify empirically on a 10-task
  subset before relying on binary search.
- **OQ4 — Cohort split:** to test heritage prediction ⑧ we need a "zi-known"
  cohort = tasks where sufficiency_point=0 (the goal alone was enough for
  a successful forced commit). Estimate the size of this cohort early and
  decide on the analysis plan.

## Status

- [ ] Decide on every-Nth + binary-search policy (after a 10-task pilot)
- [ ] Land `src/agent_budget_eval/oracle.py`
- [ ] Land `scripts/run_sufficiency_oracle.py`
- [ ] Land `scripts/analyze_phase1_oracle.py`
- [ ] Run pilot, then full oracle, then analysis
- [ ] Bilingual: write `phase1_sufficiency_oracle_design_ko.md`
