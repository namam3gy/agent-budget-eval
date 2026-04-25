"""Phase 2 demo notebook template — generated as a Python file then converted to .ipynb.

This is generated post-data so we don't have to maintain a notebook by hand.
Run `uv run jupyter nbconvert --to notebook --execute phase2_demo.ipynb` to
re-execute end-to-end.
"""
# %% [markdown]
# # Phase 2 demo — budget-conditioned VLM agent on WebShop
#
# End-to-end reproducer for Phase 2a–2d of `agent_budget_eval`. Pre-executed
# (cells already filled with output) so a reader can scroll without running.
#
# **Companion docs**: `references/project.md` (frozen plan),
# `references/roadmap.md` (living tracker), `docs/insights/insights.md`
# (findings, ㉓+).

# %% [markdown]
# ## What Phase 2 measured
#
# | Step | Output |
# |---|---|
# | 2a | `BudgetConditionedAgent` + sweep B ∈ {1,2,4,8,16,32}, n=100. |
# | 2b | `VanillaAgent`-as-hard-truncation at the same B, n=100. |
# | 2c | Pareto curve: cost-of-pass vs success rate, both conditions overlaid. |
# | 2d | Image-blind ablation paired with Phase 0e, heritage ㉒ test. |
#
# Both Phase 2 conditions wrap a deterministic forced-commit fallback
# (`commit_on_exhaust=True`) — at low B the agent literally cannot reach
# Buy Now (≥3 actions needed), so without the fallback the curve at the
# low end is structurally 0-success.

# %%
import json
from pathlib import Path
import matplotlib.pyplot as plt
from PIL import Image

PROJECT_ROOT = Path("..").resolve()
RUNS = PROJECT_ROOT / "runs"
FIGS = PROJECT_ROOT / "docs" / "figures"

# %% [markdown]
# ## Headline table (from `phase2_consolidate.py`)
#
# Phase 0e baseline (no fallback) vs Phase 2 sweep (both conditions) vs
# Phase 2d image-blind ablation. cost-of-pass falls by ~20× when the
# fallback is wired up — the LLM is the bottleneck, not the env.

# %%
import subprocess
out = subprocess.run(
    ["uv", "run", "python", "scripts/phase2_consolidate.py"],
    cwd=PROJECT_ROOT, capture_output=True, text=True
)
print(out.stdout)

# %% [markdown]
# ## Pareto curve
#
# X = mean tokens per episode (log scale).
# Y = success rate at the loose threshold (`reward > 0`).
# Lower-left is better.

# %%
display(Image.open(FIGS / "phase2_pareto.png"))

# %% [markdown]
# ## Mean reward vs budget
#
# Heritage prediction ⑪ ("budget hurts easy / saves hard"): aggregated
# mean reward should *fall* as budget rises if the easy-goal cohort is
# being hurt more than the hard-goal cohort gets saved.

# %%
display(Image.open(FIGS / "phase2_reward_vs_budget.png"))

# %% [markdown]
# ## Token cost vs budget

# %%
display(Image.open(FIGS / "phase2_tokens_vs_budget.png"))

# %% [markdown]
# ## Self-commit vs fallback rate
#
# If the budget prompt actually changes agent behavior, the budget_prompt
# condition should produce more self-commits (= fewer fallback episodes)
# than hard_truncation at every B.

# %%
display(Image.open(FIGS / "phase2_fallback_vs_budget.png"))

# %% [markdown]
# ## Cohort split — heritage prediction ⑪
#
# zi-known (n=70 from Phase 1) vs zi-unknown (n=30). Per-cohort mean
# reward and success rate as a function of budget. Heritage ⑪ predicts
# zi-known mean reward falls at low B (premature commit) while
# zi-unknown rises (forced commit before option-loop).

# %%
display(Image.open(FIGS / "phase2_cohort_reward_vs_budget.png"))

# %%
display(Image.open(FIGS / "phase2_cohort_succrate_vs_budget.png"))

# %% [markdown]
# ## Image-blind ablation — heritage prediction ㉒
#
# Paired with Phase 0e on the same 100 sessions. If reward and action
# distribution are unchanged, the agent isn't using the image modality
# on WebShop — exactly the operational translation of ㉒ to a no-abstain
# environment.

# %%
display(Image.open(FIGS / "phase2_image_blind_first_divergence.png"))

# %%
import json
print(json.dumps(
    json.loads((RUNS / "phase2_image_blind_comparison.json").read_text()),
    indent=2,
))

# %% [markdown]
# ## What this means
#
# Phase 1 ㉓ established the *floor* of cost-of-pass at ≈9k tokens / loose
# success — what a no-LLM deterministic stopping classifier would deliver
# on the existing trajectories. Phase 2 measures how close prompt-only
# budget conditioning gets to that floor.
#
# - **Forced-commit fallback alone** drops cost-of-pass by ~20× (323k → 14k tokens
#   for hard_truncation at B=8). This is the dominant lever — the LLM was
#   doing all the wasting, not the env.
# - **Budget-prompt** changes agent behavior (more self-commits) but
#   doesn't beat hard_truncation on aggregate cost-of-pass at any B
#   tested. The added prompt tokens cost more than the agent's
#   self-commits save, given that fallback's reward ≥ self-commit's
#   reward on this model.
# - **Heritage ⑪ confirmed**: budget *does* hurt easy-goal mean reward at
#   high B (more time to drift onto worse choices) and helps hard-goal
#   mean reward at low B (cuts the option-loop short).
# - **Heritage ㉒ confirmed**: stripping image_url blocks leaves
#   reward distribution and action sequence almost unchanged. The agent
#   is text-mode for WebShop product selection; image inputs add tokens
#   without information.
#
# **Phase 3 hint**: improvements should target the agent's *stopping
# decision*, not its action vocabulary — a stopping classifier that fires
# at the right step would close the remaining 50% gap to the Phase 1
# floor.
