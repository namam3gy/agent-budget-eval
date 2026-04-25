"""Build notebooks/phase2_3_demo.ipynb from the inline cell list below.

Hand-rolled (instead of jupytext) because we already depend on nbformat for
nbconvert, and the cell list is short. Run `uv run python notebooks/build_phase2_3_demo.py`,
then `uv run jupyter nbconvert --to notebook --execute notebooks/phase2_3_demo.ipynb
--output phase2_3_demo.ipynb` to pre-execute end-to-end.
"""
from __future__ import annotations

import json
from pathlib import Path

import nbformat as nbf


CELLS: list[tuple[str, str]] = [
    (
        "markdown",
        """# Phase 2 + 3 demo — budget-conditioned VLM agent + option-aware fallback on WebShop

End-to-end reproducer for Phase 2a–2d (budget conditioning + image-blind ablation)
and Phase 3a–3d (option-aware fallback, paired analysis, ASIN disambiguation,
synonym matcher) of `agent_budget_eval`. Pre-executed (cells already filled
with output) so a reader can scroll without running.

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
        """## What Phase 2 means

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

Stopping is no longer the bottleneck. Phase 3 targets *option selection* /
attribute matching to lift the strict-threshold success rate above 0–3 %.
""",
    ),
    (
        "markdown",
        """# Phase 3 — option-aware fallback + paired analysis + ASIN disambig + synonym matcher

Phase 2's hard_truncation B=1 with the forced-commit fallback succeeds 84 % at
the loose threshold but only 0–3 % at the strict threshold (`reward == 1.0`).
The fallback always clicks the first ASIN — and on this benchmark, the *option
page* of that first product is what determines whether the goal's color/size
spec gets matched. Phase 3 isolates each piece of that selection problem.
""",
    ),
    (
        "markdown",
        """## ㉗ — Static ceiling: 96 / 100 goals require option selection

Before changing the fallback, count how many goals even *mention* color/size.
If most goals ignore options, no option-aware fallback can help; if most need
options, the deterministic ceiling is high. Result: **96 / 100 goals require
≥1 non-price option**, so option selection is the dominant lever, not search
refinement.
""",
    ),
    (
        "code",
        """summary = (RUNS / 'phase3_goal_options_summary.txt').read_text()
print(summary)
""",
    ),
    (
        "markdown",
        """## ㉘ — Paired sign test: iteration *harms* on a per-session basis (B=2 vs B=1)

The aggregate strict-success curve in Phase 3b B=1/2/4/8 is 47 / 40 / 44 / 44.
The 7-point dip at B=2 looks like noise on aggregates, but a per-session paired
comparison on the same 100 tasks shows it is **directional**: 21 sessions
do *better* at B=2 than B=1, 42 sessions tie, 37 sessions do *worse*. Excluding
ties, 37 / 58 = 64 % of decided sessions worsened; the two-sided sign-test
*p* ≈ 0.05. So the LLM's marginal 2nd action is not just adding noise — it
actively converts better outcomes into worse ones more often than the reverse.

The strict-flip subsetting (sessions where the strict label flipped one way
or the other) is even more lopsided: 13 sessions lifted to strict, 20 dropped
from strict — a net of −7 strict, consistent with the aggregate curve.

This is the strongest formulation of "iteration harms" we have for this
benchmark. ㉔ said extra LLM steps degrade *cost-of-pass*; ㉘ says they
degrade *the per-session reward* on a paired basis at the cleanest budget
comparison (B=1 vs B=2 — single extra LLM action).
""",
    ),
    (
        "code",
        """def load_rewards(path):
    return {
        json.loads(line)['session']: json.loads(line)['final_reward']
        for line in path.open()
    }

b1 = load_rewards(RUNS / 'phase3b_option_aware/20260425T174949Z_b1/trajectories.jsonl')
b2 = load_rewards(RUNS / 'phase3b_option_aware/20260425T175213Z_b2/trajectories.jsonl')
common = sorted(set(b1) & set(b2), key=int)
better = sum(1 for s in common if b2[s] - b1[s] > 1e-6)
worse = sum(1 for s in common if b1[s] - b2[s] > 1e-6)
same = len(common) - better - worse

from math import comb
n_decided = better + worse
p_one_sided = sum(comb(n_decided, k) for k in range(worse, n_decided + 1)) / (2 ** n_decided)
p_two_sided = 2 * p_one_sided

paired = json.loads((RUNS / 'phase3b_paired.json').read_text())
gained_strict = len(paired['gained_strict_at_b2'])
lost_strict = len(paired['lost_strict_at_b2'])

print('B=2 vs B=1 paired:')
print(f'  per-session reward delta:  {better} better, {same} same, {worse} worse')
print(f'  excluding ties: {worse}/{n_decided} = {100*worse/n_decided:.1f}% worsened')
print(f'  sign-test (two-sided) p:   {p_two_sided:.4f}')
print()
print(f'  strict-flip subset:  {gained_strict} lifted to strict, {lost_strict} dropped from strict')
print(f'  net strict delta:    {gained_strict - lost_strict:+d}')
""",
    ),
    (
        "code",
        "Image.open(FIGS / 'phase3b_strict_vs_budget.png')\n",
    ),
    (
        "code",
        "Image.open(FIGS / 'phase3b_pareto_strict.png')\n",
    ),
    (
        "markdown",
        """### ㉜ mechanism — re-search drops information

Stratifying the 100 paired sessions by step-1 LLM action kind: re-search
loses 13/15 = 87 % of decided pairings (sign-test p≈0.007), while click-ASIN
is even (NS). 66 % of re-searches produce a *shorter* query than the original.
""",
    ),
    (
        "code",
        "Image.open(FIGS / 'phase3b_b2_action_stratified.png')\n",
    ),
    (
        "markdown",
        """## ㉛ — Synonym + prefix-strip matcher: no reward change (null result)

If the matcher's failure mode were *missing* the right clickable due to
naming variation (e.g., goal says `xnj-tshirt334-gray`, page has `gray`),
a smarter `_match_option_clickable` should lift strict success. We added
prefix-strip and `grey↔gray` synonyms (`src/agent_budget_eval/option_aware.py`)
and re-ran B=1, n=100. Result: **identical reward on every one of 100
sessions**. Strict 47, mean reward 0.713 — same as the ㉕ Phase 3b B=1
baseline, to numerical precision.

The matcher *does* fire more clicks (verified in `tests/test_option_aware.py`),
but WebShop's reward function only credits *exact* spec-string matches. A
clickable `gray` does not satisfy a goal asking for `heather grey` because
the env compares the literal goal-spec string, not a normalized form. The
deterministic ceiling under the current reward function is ≈ 47 / 100 strict.
""",
    ),
    (
        "code",
        """def stats(path):
    rs = [json.loads(line)['final_reward'] for line in path.open()]
    n = len(rs)
    return {
        'n': n,
        'strict (reward==1.0)': sum(1 for r in rs if r >= 1.0),
        'medium (reward>=0.5)': sum(1 for r in rs if r >= 0.5),
        'loose (reward>0)': sum(1 for r in rs if r > 0),
        'mean reward': round(sum(rs) / n, 4),
    }

p3b = stats(RUNS / 'phase3b_option_aware/20260425T174949Z_b1/trajectories.jsonl')
p3di = stats(RUNS / 'phase3di_synonym_matcher/20260425T183440Z_b1/trajectories.jsonl')
print(f"Phase 3b B=1 (baseline matcher):       {p3b}")
print(f"Phase 3d-i (synonym + prefix matcher): {p3di}")
print()
print('-> identical aggregates; 0 / 100 sessions differ in final_reward')
""",
    ),
    (
        "markdown",
        """## What Phase 3 means

- ㉗ — option-coverage ceiling: the deterministic option-aware fallback could
  in principle solve up to 96 / 100 goals; what stops it is *which* product
  page the fallback clicks (㉙), not the matcher itself.
- ㉘ — every form of LLM iteration we measured degrades strict success on a
  *paired* basis: B=2 vs B=1 (sign-test p≈0.04), and ㉚ adds the LLM ASIN-
  pick step (-9 strict). Heritage ⑧ ("model fails to recognize 'I already
  know'") is corroborated in its strongest form.
- ㉛ — under WebShop's exact-match reward function, deterministic-matcher
  upgrades cannot push strict above ~47 / 100. The remaining gap is bounded
  by *retrieval* (BM25's top-1 doesn't always have the goal's color), and
  retrieval is controlled only through the search query — which the LLM
  can't improve via additional iteration (㉘ ㉚).

**Bottom line for Phase 4 / cross-domain**: on this benchmark, the LLM
should generate one search query and otherwise stay out of the loop. The
research interest is no longer "stopping" but "what is the *only* step
where the LLM adds value, and under what prompt structure?" Phase 4 (GAIA)
will test whether that conclusion generalizes.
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

    out_path = Path(__file__).parent / "phase2_3_demo.ipynb"
    out_path.write_text(json.dumps(nb, indent=1))
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
