# Insights — Cost-aware sequential decision-making for VLM agents

> Findings from running budget-conditioned VLM agents on WebShop (and downstream domains). Each finding numbered. The numbering is **continuous from `vlm_budget_eval/` ⑤–㉒** so cross-references stay clean: this project's findings start at ㉓.

Last updated: 2026-04-25 (Phase 1 full oracle landed, ㉓ firm at n=100)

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
