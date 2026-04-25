# Insights — Cost-aware sequential decision-making for VLM agents

> Findings from running budget-conditioned VLM agents on WebShop (and downstream domains). Each finding numbered. The numbering is **continuous from `vlm_budget_eval/` ⑤–㉒** so cross-references stay clean: this project's findings start at ㉓.

Last updated: 2026-04-25 (Phase 1 oracle pilot landed, ㉓ provisional)

## Heritage from `vlm_budget_eval/`

For findings ⑤–㉒ on single-image MCQ (ScienceQA, V*Bench), see [`vlm_budget_eval/docs/insights/insights.md`](https://github.com/namam3gy/vlm-budget-eval/blob/main/docs/insights/insights.md). Those motivate the four predictions tested in this project's Phase 1–2 (see ROADMAP §2).

## Findings

### ㉓ (provisional, n=10) — On 80 % of WebShop tasks the vanilla VLM agent burns 100 % wasted iteration: the **zero-step** sufficiency oracle already gets a non-zero reward

**Setup.** Phase 1 pilot. 10 tasks (sessions 0–9), vanilla Qwen2.5-VL-7B agent, action-only prompt, all-thumbnails image policy, max 15 steps. Oracle = deterministic forced-commit policy (`buy_now > search(goal_keywords) > first_asin > first_non_nav`), every-1-step probe grid, max 6 commit-side actions.

**Numbers.**
- **8 / 10** trajectories have `sufficiency_point = 0` at the **loose** threshold (any reward > 0). The oracle's 3-step shortcut (`search[<goal keywords>] → click[first_asin] → click[buy now]`) hits a non-zero reward without any of the agent's actions in front of it. The agent ran 15 steps on each of these and got reward 0 — wasted_iteration_rate = (15 − 0) / 15 = **1.000**.
- **3 / 10** trajectories satisfy the **medium** threshold (reward ≥ 0.5) at sufficiency point 0; oracle rewards on those: 0.600, 0.600, 0.714.
- **0 / 10** at the **strict** threshold — a 0-step oracle that does not select options can never get a perfect attribute match, which is the expected failure mode.
- **2 / 10** (tasks 3 and 5) have `sufficiency_point = None` at the loose threshold: the oracle never reached a non-zero reward at any fork step. These goals are genuinely hard and would need real exploration / option selection.

**Cost ratio (one example).** Task 0: agent 15 steps, ≈ 14 k prompt tokens, reward 0. Oracle 3 steps, ≈ 4 k prompt tokens, reward 0.600. **3.5 × cheaper and a far better outcome.**

**Interpretation.** This is the direct multi-step manifestation of heritage finding ⑧ ("the model fails to recognize 'I already know'"). The agent has enough information at the very first observation — the goal text plus the search bar — to take a near-greedy commit, but instead spends its budget cycling on option clicks that don't change the underlying buy-now reward.

**Caveats.**
- n = 10. Run the oracle over the full 100-task baseline (Phase 1-iii) before quoting these numbers in the paper.
- Sufficiency-point 0 for 80 % is specific to this oracle's "first ASIN" heuristic — it benefits from BM25 luck, not skillful product selection. A more conservative oracle (e.g., requiring agreement between the agent's first ASIN choice and the oracle's) would lower the rate.
- Two failed-oracle tasks (3, 5) are interesting: they're a candidate **`zi-unknown`** cohort that should be analysed separately when reporting per-cohort wasted-iteration distributions (heritage prediction ⑪ test).

**Falsifies / corroborates predictions.**
- ⑧ ("the model fails to recognize 'I already know'") — *corroborated*, in dramatic form.
- ⑪ ("budget hurts easy / saves hard") — to be tested by per-cohort split (zi-known vs zi-unknown) once the population sample is large enough.

**Where the data lives.** `runs/phase1_pilot_baseline/20260425T140412Z/{trajectories.jsonl, sufficiency.jsonl}`. Reproduce with `scripts/run_vanilla_baseline.py --n-tasks 10 --out-dir runs/phase1_pilot_baseline` (needs vllm) followed by `scripts/run_sufficiency_oracle.py runs/phase1_pilot_baseline/<UTC>` (needs only the bridge).
