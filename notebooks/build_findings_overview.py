"""Build notebooks/findings_overview.ipynb — a single-pass walkthrough of
ALL 10 findings (㉓–㉜) on `agent_budget_eval`. Pre-executed end-to-end.

Pulls numbers and figures from the runs/ directory directly (no re-running
of model code). Every code cell is a small lookup or analysis on existing
trajectory files. The notebook is the human-readable counterpart of
docs/insights/insights.md.

Run:
  uv run python notebooks/build_findings_overview.py
  uv run jupyter nbconvert --to notebook --execute notebooks/findings_overview.ipynb --output findings_overview.ipynb
"""
from __future__ import annotations

import json
from pathlib import Path

import nbformat as nbf


CELLS: list[tuple[str, str]] = [
    (
        "markdown",
        """# `agent_budget_eval` — All findings (㉓–㉞)

Pre-executed single-pass walkthrough of every finding on this project.
For each, one paragraph of headline + one figure or numerical table loaded
directly from `runs/` and `docs/figures/`.

**Companion docs (full prose)**: `docs/insights/insights.md` (EN) /
`insights_ko.md` (KO). **Reproducer notebook for Phase 2 + 3 specifically**:
`notebooks/phase2_3_demo.ipynb`. **Frozen plan**: `references/project.md`.
**Phase 4 design**: `docs/experiments/phase4_gaia_design.md`.

Numbering continues from `vlm_budget_eval/` (⑤–㉒); findings on this
project start at ㉓.
""",
    ),
    (
        "markdown",
        """## Headline punchline

> On WebShop with Qwen2.5-VL-7B-Instruct, the agent's value-add stops at
> **one search-query generation**. Any further LLM action — re-search,
> ASIN reselection, option click — has been measured net-negative on the
> Pareto frontier (cost-of-pass) AND on per-session paired reward.
> Specifically: the *first* extra LLM step is a re-search 35 % of the
> time, and re-search loses 87 % of decided pairings (㉜). The "iteration
> is noise" pattern replicates externally on the GAIA leaderboard:
> 81 % of agents are Pareto-dominated and the entire Pareto frontier is
> the leaner framework (㉝).

The paper's "operational rule" is therefore:
**one LLM-generated search query + deterministic option-aware fallback
clicks goal-matching options before Buy Now.**

Achieved cost-of-pass on WebShop n=100:
- loose threshold (`reward > 0`): **323 tokens / loose-success** — 1000× below the Phase 0e baseline.
- strict threshold (`reward == 1.0`): **647 tokens / strict-success** — 47/100 strict, the deterministic ceiling under WebShop's exact-match reward function.
""",
    ),
    (
        "code",
        """import json
from pathlib import Path
from PIL import Image

PROJECT_ROOT = Path('..').resolve()
RUNS = PROJECT_ROOT / 'runs'
FIGS = PROJECT_ROOT / 'docs' / 'figures'

def load_trajs(p):
    return [json.loads(line) for line in (PROJECT_ROOT / p).open()]
""",
    ),
    (
        "markdown",
        """## ㉓ — Vanilla agent loops past sufficiency on 70 % of zi-known tasks

Phase 1 sufficiency oracle: for each WebShop session, find the *earliest*
step at which the agent had enough information to commit (zi-point). On
70/100 tasks the zi-point was step 0 (BM25 first result alone was enough).
Mean wasted-iteration rate at the loose threshold: **97.1 %**. Heritage
⑧ ("model fails to recognize 'I already know'") confirmed strongly.
""",
    ),
    (
        "code",
        "Image.open(FIGS / 'phase1_sufficiency_hist.png')\n",
    ),
    (
        "code",
        "Image.open(FIGS / 'phase1_oracle_vs_agent_reward.png')\n",
    ),
    (
        "markdown",
        """## ㉔ — Iteration adds nothing on the Pareto frontier

Phase 2 budget sweep (B ∈ {1,2,4,8,16,32}, n=100 each, paired vs vanilla
hard_truncation). Both conditions wrap a deterministic forced-commit
fallback (`commit_on_exhaust=True`). The Pareto curve is dominated by the
**B=1 + fallback** cell — additional LLM steps move the curve *away* from
the lower-left corner (cheaper at same accuracy).
""",
    ),
    (
        "code",
        "Image.open(FIGS / 'phase2_pareto.png')\n",
    ),
    (
        "code",
        "Image.open(FIGS / 'phase2_tokens_vs_budget.png')\n",
    ),
    (
        "markdown",
        """## ㉕ — Budget-prompt hurts uniformly; heritage ⑮ refuted at predicted budget

Heritage ⑮ predicted a regime change ("anti-calibration flip") around B=3.
Phase 2 sweep included B=3 specifically; the cost-of-pass interpolates
trend cleanly with no flip. Cost-of-pass scales near-exponentially with B
because mean tokens grow ~linearly while success rate is roughly flat.
""",
    ),
    (
        "code",
        "Image.open(FIGS / 'phase2_fallback_vs_budget.png')\n",
    ),
    (
        "markdown",
        """## ㉖ — Image-blind ablation: visual modality is operationally low-information

Heritage ㉒ predicted that on tasks without an explicit abstain action,
stripping image inputs would not change behavior. Confirmed: paired reward
delta = 0 (sign test p≈0.6 on the 27/23 split among differing pairs),
token cost halved → **image-blind is Pareto-better on cost-of-pass at every B**.
The agent's first-divergence step distribution is concentrated at step 0
(action sequences split immediately), but those splits don't carry
reward-relevant information.
""",
    ),
    (
        "code",
        "Image.open(FIGS / 'phase2_image_blind_first_divergence.png')\n",
    ),
    (
        "markdown",
        """## ㉗ — 96/100 goals require option selection; matcher ceiling > 47

Static analysis of the 100 goals: 96 mention ≥1 non-price option spec
(color / size / fit type). The skip-options "click ASIN + Buy Now"
fallback caps strict success at ≈4/100, and Phase 2 conditions all hit
this ceiling at 0–3. So the next lever is option-aware fallback: clicking
goal-matching options on the product page before Buy Now.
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
        """## ㉘ — Option-aware fallback lifts strict 0–3 → 47/100; B=1 still dominates

Phase 3b: a deterministic `OptionAwareCommitter` extracts color/size/fit
from the goal text and clicks matching options before Buy Now. Sweep
B ∈ {1,2,4,8} n=100. Strict success **47 / 40 / 44 / 44** (vs Phase 2's
0/0/1/2). B=1 remains best on every metric, and the B=2 dip is **paired-
asymmetric**: 21 better, 42 same, 37 worse, two-sided sign-test p ≈ 0.05.
Iteration *harms* per-session reward.
""",
    ),
    (
        "code",
        """from math import comb
def load_rewards(path):
    return {json.loads(l)['session']: json.loads(l)['final_reward'] for l in (PROJECT_ROOT / path).open()}

b1 = load_rewards('runs/phase3b_option_aware/20260425T174949Z_b1/trajectories.jsonl')
b2 = load_rewards('runs/phase3b_option_aware/20260425T175213Z_b2/trajectories.jsonl')
b4 = load_rewards('runs/phase3b_option_aware/20260425T175459Z_b4/trajectories.jsonl')
b8 = load_rewards('runs/phase3b_option_aware/20260425T175921Z_b8/trajectories.jsonl')

def two_sided_p(better, worse):
    n = better + worse
    if n == 0: return 1.0
    extreme = max(better, worse)
    p_one = sum(comb(n, k) for k in range(extreme, n+1)) / (2**n)
    return min(2 * p_one, 1.0)

print(f"{'cmp':>10} {'better':>6} {'same':>6} {'worse':>6} {'p (two-sided)':>14}")
for B, other in [(2, b2), (4, b4), (8, b8)]:
    common = sorted(set(b1) & set(other), key=int)
    better = sum(1 for s in common if other[s] - b1[s] > 1e-6)
    worse = sum(1 for s in common if b1[s] - other[s] > 1e-6)
    same = len(common) - better - worse
    p = two_sided_p(better, worse)
    print(f"  B={B} v B=1 {better:>6} {same:>6} {worse:>6} {p:>14.4f}")
""",
    ),
    (
        "code",
        "Image.open(FIGS / 'phase3b_pareto_strict.png')\n",
    ),
    (
        "markdown",
        """## ㉙ — Strict-miss decomposition: ASIN choice dominates, not the matcher

Of the 53 strict misses at Phase 3b B=1, decomposed by replaying
trajectories and inspecting the product-page clickables:

  - **27 / 53**: bounded by ASIN choice (option spec absent on the first-ASIN's product page)
  - 3 / 53: structural (no ASIN in the top-10 has the goal's option)
  - 20 / 53: partial match (~5–8 are "weird color" cases a synonym matcher could close)

The dominant lever for closing strict gap is *which product the fallback
clicks*, not the matcher itself. Predicted ㉚: a smart ASIN-disambig step
should target ~27/53 misses.
""",
    ),
    (
        "code",
        """text = (RUNS / 'phase3b_miss_decomposition_summary.txt').read_text()
print(text)
""",
    ),
    (
        "markdown",
        """## ㉚ — LLM ASIN re-ranking is *net-negative* — BM25 first beats LLM pick

Phase 3d-ii: 2 LLM calls per episode (search + ASIN pick), then option-
aware fallback. The decomposition predicted strict toward ~85; **actual
strict 38 (vs Phase 3b's 47)** — −9. Mean reward 0.71 → 0.58. Cost-of-
pass(strict) rises 15 ×.

Verified the prompt was not the bottleneck: all 28 lost-strict sessions
had full goal + 10 ASINs + 10 search results with title+price (~3 330
prompt tokens). Title-based reranking is structurally hard because option
attributes aren't in titles, so the LLM is forced to predict downstream
option-page contents from title semantics alone, and BM25's text-overlap
empirically dominates that prediction.
""",
    ),
    (
        "code",
        """text = (RUNS / 'phase3d_prompt_inspection/summary.txt').read_text()
print(text)
""",
    ),
    (
        "markdown",
        """## ㉛ — Synonym + prefix-strip matcher: identical reward on every one of 100 sessions

Phase 3d-i extends `_match_option_clickable` with prefix-strip
(`xnj-tshirt334-` → ``), `grey↔gray`, and `heather <color>` → `<color>`
rewriting. The matcher fires more clicks (3 sessions diverge in click
sequence) but **WebShop's reward function requires *exact* attribute string
matches** — `gray` doesn't credit `heather grey`. Every of the 100 paired
sessions has the same final reward as the Phase 3b B=1 baseline.
**Practical strict ceiling on this benchmark is 47 / 100, not 96.**
""",
    ),
    (
        "code",
        """def stats(path):
    rs = [json.loads(l)['final_reward'] for l in (PROJECT_ROOT / path).open()]
    n = len(rs)
    return {
        'n': n,
        'strict (==1.0)': sum(1 for r in rs if r >= 1.0),
        'medium (>=0.5)': sum(1 for r in rs if r >= 0.5),
        'loose  (>0)':    sum(1 for r in rs if r > 0),
        'mean reward':    round(sum(rs) / n, 4),
    }

p3b  = stats('runs/phase3b_option_aware/20260425T174949Z_b1/trajectories.jsonl')
p3di = stats('runs/phase3di_synonym_matcher/20260425T183440Z_b1/trajectories.jsonl')
print(f'Phase 3b B=1 (baseline matcher):       {p3b}')
print(f'Phase 3d-i (synonym + prefix matcher): {p3di}')
""",
    ),
    (
        "markdown",
        """## ㉜ — Iteration's "harm" mechanism: re-search drops information

㉘ said iteration harms; ㉜ identifies the precise action causing the harm.
Stratifying the 100 paired B=1 vs B=2 sessions by the kind of step-1
action the LLM emitted:

| step-1 action | n | better | same | worse | sign-test (two-sided) |
|---|---:|---:|---:|---:|---:|
| **re-search** | **35** | **2** | **20** | **13** | **p ≈ 0.0074** |
| click ASIN    | 65    | 19 | 22 | 24    | p ≈ 0.54 (NS) |

Re-search loses 87 % of decided pairings; ASIN re-selection is even.
**66 % of re-searches produce a *shorter* query than the original** —
the LLM systematically drops attribute spec terms because the goal text is
already information-dense and any rewrite is a strict subset. BM25 with
fewer terms returns a noisier first result, on which the fallback then
makes a worse buy decision.

**The paper's operational rule.** *Don't let the LLM reissue the search
query.* One LLM-generated search query + deterministic option-aware
fallback dominates every iterative variant tested.
""",
    ),
    (
        "code",
        "Image.open(FIGS / 'phase3b_b2_action_stratified.png')\n",
    ),
    (
        "code",
        """text = (RUNS / 'phase3b_b2_action_breakdown.txt').read_text()
print(text)
""",
    ),
    (
        "markdown",
        """## ㉝ — Phase 4 Scope B: HAL leaderboard external validation

The cheapest test of whether ㉔ generalizes beyond WebShop: pull the GAIA
leaderboard from `hal.cs.princeton.edu/gaia` (32 agents, snapshot
2026-04-25) and check whether the more iteration-heavy framework
(HF Open Deep Research) is Pareto-dominated by the leaner one
(HAL Generalist Agent) at matched LLM backbones.

**Result**: 26/32 (81 %) of agents are Pareto-dominated. The entire
6-point Pareto frontier is the leaner framework — **0** points from
HF Open Deep Research. Same-model paired comparison on 15 LLMs run
under both: leaner framework wins cost-of-pass on 14/15 (median 3.3×).
""",
    ),
    (
        "code",
        "Image.open(FIGS / 'hal_leaderboard_pareto.png')\n",
    ),
    (
        "code",
        "Image.open(FIGS / 'hal_leaderboard_paired_models.png')\n",
    ),
    (
        "code",
        """text = (RUNS / 'hal_leaderboard/summary.txt').read_text()
# print first ~40 lines (the headline + frontier listing)
print('\\n'.join(text.splitlines()[:25]))
""",
    ),
    (
        "markdown",
        """## ㉞ — Iteration's harm magnitude scales with goal difficulty

Stratifying ㉘'s paired comparison by Phase 1's zi-known/unknown cohort:
the *probability* of harm is roughly cohort-invariant (~63 % worsen rate
either way), but the *magnitude* of harm doubles on hard goals. When
iteration hurts a zi-known session, mean reward drops 0.07; when it hurts
a zi-unknown session, mean reward drops 0.13. Heritage ⑪'s "iteration
saves hard" prediction is refuted in direction — iteration hurts hard
goals too, just with smaller statistical resolution due to n=30 cohort.
""",
    ),
    (
        "code",
        """text = (RUNS / 'phase3b_iteration_harm_by_cohort.txt').read_text()
print(text)
""",
    ),
    (
        "markdown",
        """## Heritage tally (final, Phase 2 + 3 + 4-B closed)

The 18 findings ⑤–㉒ from `vlm_budget_eval/` made four predictions about
agent loops:

| heritage | prediction | evidence here | verdict |
|---|---|---|---|
| ⑧ | "model fails to recognize 'I already know'" | ㉓ ㉔ ㉘ ㉚ ㉛ ㉜ ㉝ ㉞ | strongly corroborated (every form of iteration tested *and* on a different benchmark) |
| ⑪ | "budget hurts easy / saves hard" | ㉕ (cohort × prompt) + ㉞ (cohort × iteration) | partially corroborated at prompt level (㉕); iteration-level direction is refuted (㉞: iteration hurts both cohorts, magnitude is 2× larger on zi-unknown) |
| ⑮ | "anti-calibration flip at b=3" | ㉕ (B=3 cell tested directly) | refuted |
| ㉒ | "vanilla abstention is image-blind" | ㉖ | strongly corroborated |

## What's next

- **Phase 4 Scope A** (full GAIA Level 1 budget sweep, n=50, ~8 h). Optional now that Scope B (㉝) already provides external Pareto validation. Scope A would add the paired causal test (same agent, different B) on a non-shopping benchmark.
- **Phase 5 paper draft**. The findings as written cleanly support a Section 4–5 method + evaluation. Section 3 motivation imports the 18 `vlm_budget_eval/` findings; Section 6 closes with ㉝ as the cross-domain validation.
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

    out_path = Path(__file__).parent / "findings_overview.ipynb"
    out_path.write_text(json.dumps(nb, indent=1))
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
