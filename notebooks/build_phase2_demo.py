"""Build notebooks/phase2_demo.ipynb from the inline cell list below.

Hand-rolled (instead of jupytext) because we already depend on nbformat for
nbconvert, and the cell list is short. Run `uv run python notebooks/build_phase2_demo.py`,
then `uv run jupyter nbconvert --to notebook --execute notebooks/phase2_demo.ipynb
--output phase2_demo.ipynb` to pre-execute end-to-end.
"""
from __future__ import annotations

import json
from pathlib import Path

import nbformat as nbf


CELLS: list[tuple[str, str]] = [
    (
        "markdown",
        """# Phase 2 demo — budget-conditioned VLM agent on WebShop

End-to-end reproducer for Phase 2a–2d of `agent_budget_eval`. Pre-executed
(cells already filled with output) so a reader can scroll without running.

**Companion docs**: `references/project.md` (frozen plan),
`references/roadmap.md` (living tracker), `docs/insights/insights.md`
(findings, ㉓+).
""",
    ),
    (
        "markdown",
        """## What Phase 2 measured

| Step | Output |
|---|---|
| 2a | `BudgetConditionedAgent` + sweep B ∈ {1, 2, 4, 8, 16, 32}, n=100 each. |
| 2b | Vanilla `VanillaAgent` as hard-truncation at the same B, n=100 each. |
| 2c | Pareto curve: cost-of-pass vs success rate, both conditions overlaid. |
| 2d | Image-blind ablation paired with Phase 0e (heritage ㉒ test). |

Both Phase 2 conditions wrap a deterministic forced-commit fallback
(`commit_on_exhaust=True`) — at low B the agent literally cannot reach
Buy Now (≥3 actions needed), so without the fallback the curve at the
low end is structurally 0-success.
""",
    ),
    (
        "code",
        """import json
import subprocess
from pathlib import Path
from PIL import Image

PROJECT_ROOT = Path('..').resolve()
RUNS = PROJECT_ROOT / 'runs'
FIGS = PROJECT_ROOT / 'docs' / 'figures'
""",
    ),
    (
        "markdown",
        """## Headline table (`scripts/phase2_consolidate.py`)

Phase 0e baseline (no fallback) vs Phase 2 sweep (both conditions) vs
Phase 2d image-blind ablation. **cost-of-pass falls by ~1000× when the
fallback is wired up + the agent is restricted to one search query
(B=1 hard_truncation)** — the LLM is the bottleneck, not the env.
""",
    ),
    (
        "code",
        """out = subprocess.run(
    ['uv', 'run', 'python', 'scripts/phase2_consolidate.py'],
    cwd=PROJECT_ROOT, capture_output=True, text=True
)
print(out.stdout)
""",
    ),
    (
        "markdown",
        """## Pareto curve

X = mean tokens per episode (log scale). Y = success rate at the loose
threshold (`reward > 0`). Lower-right is *not* better on this plot — we
want the leftmost point that still has high success rate. **B=1 is the
Pareto-optimal cell** for both conditions.
""",
    ),
    (
        "code",
        "Image.open(FIGS / 'phase2_pareto.png')\n",
    ),
    (
        "markdown",
        """## Token cost vs budget

Episode-mean tokens scale near-linearly with B (so cost-of-pass scales
near-exponentially with B, since success rate is roughly flat).
""",
    ),
    (
        "code",
        "Image.open(FIGS / 'phase2_tokens_vs_budget.png')\n",
    ),
    (
        "markdown",
        """## Self-commit vs fallback rate

If the budget prompt actually changes agent behavior, the budget_prompt
condition should produce more self-commits (= fewer fallback episodes)
than hard_truncation at every B. It does — by ~2.4× at B=4 through B=32.
""",
    ),
    (
        "code",
        "Image.open(FIGS / 'phase2_fallback_vs_budget.png')\n",
    ),
    (
        "markdown",
        """## Cohort split — heritage prediction ⑪

zi-known (n=70 from Phase 1) vs zi-unknown (n=30). **Heritage ⑪ confirmed
at the prompt level**: the budget prompt hurts the easy cohort by 0.036
mean reward and helps the hard cohort by 0.024 mean reward (averaged over
B≥2). Telling the agent it has a fixed budget makes it commit faster — bad
on easy goals (would have eventually picked a better product), good on
hard goals (would otherwise have spiralled into the option-loop).
""",
    ),
    (
        "code",
        "Image.open(FIGS / 'phase2_cohort_reward_vs_budget.png')\n",
    ),
    (
        "code",
        "Image.open(FIGS / 'phase2_cohort_succrate_vs_budget.png')\n",
    ),
    (
        "markdown",
        """## Image-blind ablation — heritage prediction ㉒

Paired with Phase 0e on the same 100 sessions. **Heritage ㉒ confirmed**:
95/100 sessions get the same reward when images are stripped, mean reward
delta is +0.0089 (image-blind very slightly *better*), and per-episode
token count drops by half. Net cost-of-pass improves by ~3×.

The action sequence diverges immediately (median first-divergence step =
0) and ASIN-overlap Jaccard is 0.37 — the agent *does* condition on
images for the immediate action choice, those choices just don't carry
information that translates into reward outcomes.
""",
    ),
    (
        "code",
        "Image.open(FIGS / 'phase2_image_blind_first_divergence.png')\n",
    ),
    (
        "code",
        """print(json.dumps(
    json.loads((RUNS / 'phase2_image_blind_comparison.json').read_text()),
    indent=2,
))
""",
    ),
    (
        "markdown",
        """## What this means

Phase 1 ㉓ established the *floor* of cost-of-pass at ≈9k tokens / loose
success (extrapolated from agent token counts at the sufficiency point).
Phase 2 measured the actual achievable cost-of-pass with prompt-only
budget conditioning — and found it **30× below that floor**:

- **Forced-commit fallback alone** drops cost-of-pass by ~1000× (323 540 → 323
  tokens for hard_truncation at B=1). The Phase 1 floor estimate was overly
  conservative — the LLM can be reduced to a *single* search-query
  generation while a no-LLM stopping rule handles the rest.
- **Budget-prompt** changes agent behavior (more self-commits, scaling with
  B) but doesn't beat hard_truncation on aggregate cost-of-pass at any B
  tested. The added prompt tokens cost more than the agent's self-commits
  save, given that fallback's reward ≥ self-commit's reward on this model.
- **Heritage ⑧ confirmed in extreme form** (㉔): the LLM was overwhelmingly
  the bottleneck. **Heritage ⑪ partially confirmed** at the prompt level
  (㉕). **Heritage ⑮ refuted** on this testbed (no regime change in
  cost-of-pass). **Heritage ㉒ confirmed strongly** (㉖): images are
  operationally noise for vanilla Qwen2.5-VL-7B on WebShop.

**Phase 3 hint**: stopping is no longer the bottleneck. Improvements should
target *option selection* / attribute matching to lift the strict-threshold
success rate above 0–3 %, which is where all current conditions are stuck.
""",
    ),
]


def main() -> None:
    nb = nbf.v4.new_notebook()
    nb["cells"] = []
    for kind, src in CELLS:
        if kind == "markdown":
            nb["cells"].append(nbf.v4.new_markdown_cell(src))
        else:
            nb["cells"].append(nbf.v4.new_code_cell(src))

    nb["metadata"] = {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {"name": "python"},
    }

    out_path = Path(__file__).parent / "phase2_demo.ipynb"
    out_path.write_text(json.dumps(nb, indent=1))
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
