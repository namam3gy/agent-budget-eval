"""Build notebooks/findings_overview.ipynb — pre-executed walkthrough of findings ①–⑥.

The notebook is *short* (one cell per finding) and reads pre-existing summary
JSON + figures from `runs/` and `docs/figures/`. It does NOT re-run any agent;
it is a pure read-only walkthrough.

Usage:
    uv run python scripts/build_findings_overview.py
    # then to pre-execute:
    uv run jupyter nbconvert --to notebook --execute --inplace notebooks/findings_overview.ipynb
"""
from __future__ import annotations

from pathlib import Path

import nbformat as nbf
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook

PROJECT_ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_PATH = PROJECT_ROOT / "notebooks" / "findings_overview.ipynb"


def build_notebook() -> nbf.NotebookNode:
    nb = new_notebook()
    cells: list = []

    # Title + intro
    cells.append(
        new_markdown_cell(
            "# Findings overview — agent_budget_eval (B-as-env-step framework)\n\n"
            "Pre-executed walkthrough of the six findings ①–⑥ produced under the "
            "2026-04-26 B-as-env-step rework. Each section pairs a key table "
            "(loaded from a `runs/*/summary.json`) with the corresponding "
            "headline figure embedded inline.\n\n"
            "Master records:\n"
            "- [`docs/insights/insights.md`](../docs/insights/insights.md) (EN)\n"
            "- [`docs/insights/insights_ko.md`](../docs/insights/insights_ko.md) (KO)\n\n"
            "Paper outline: [`docs/experiments/paper_outline.md`](../docs/experiments/paper_outline.md)."
        )
    )

    # Setup cell
    cells.append(
        new_code_cell(
            "import json\n"
            "from pathlib import Path\n"
            "\n"
            "import pandas as pd\n"
            "from IPython.display import Image, Markdown, display\n"
            "\n"
            "PROJECT_ROOT = Path('..').resolve()\n"
            "RUNS = PROJECT_ROOT / 'runs'\n"
            "FIGS = PROJECT_ROOT / 'docs' / 'figures'\n"
            "\n"
            "pd.set_option('display.float_format', lambda x: f'{x:,.3g}')\n"
            "pd.set_option('display.max_colwidth', 64)\n"
            "\n"
            "def load_json(p):\n"
            "    return json.loads(Path(p).read_text())\n"
            "\n"
            "def show_fig(name, caption=''):\n"
            "    p = FIGS / name\n"
            "    if caption:\n"
            "        display(Markdown(f'*{caption}*'))\n"
            "    return Image(filename=str(p))\n"
            "\n"
            "print('Project root:', PROJECT_ROOT)\n"
            "print('Available figures:', len(list(FIGS.glob('*.png'))))\n"
        )
    )

    # ① Architecture comparison
    cells.append(
        new_markdown_cell(
            "## ① Architecture choice dominates budget choice for cost-of-pass\n\n"
            "HybridOptionAware (1 LLM call + deterministic option matching) "
            "Pareto-dominates the vanilla LLM-driven agent on every metric at "
            "B=15 × n=100. RuleBased (0 LLM calls) also outperforms vanilla.\n\n"
            "**Headline**: cost-of-pass(loose) — vanilla 273,109 vs hybrid_option_aware 187 → ~1,460× ratio.\n\n"
            "Source: [`runs/arch_comparison/summary.json`](../runs/arch_comparison/summary.json) + [insights ①](../docs/insights/insights.md)."
        )
    )
    cells.append(
        new_code_cell(
            "summary = load_json(RUNS / 'arch_comparison' / 'summary.json')\n"
            "rows = []\n"
            "for cell in summary['per_architecture']:\n"
            "    rows.append({\n"
            "        'arch': cell['architecture'],\n"
            "        'mean_reward': cell['mean_reward'],\n"
            "        'loose %': 100.0 * cell['loose_success'],\n"
            "        'medium %': 100.0 * cell['medium_success'],\n"
            "        'strict %': 100.0 * cell['strict_success'],\n"
            "        'tokens/ep': cell['mean_total_tokens'],\n"
            "        'cop(loose)': cell['cost_of_pass_loose'],\n"
            "        'cop(strict)': cell['cost_of_pass_strict'],\n"
            "    })\n"
            "df_arch = pd.DataFrame(rows).set_index('arch')\n"
            "df_arch\n"
        )
    )
    cells.append(
        new_code_cell(
            "rows = []\n"
            "for cmp in summary['paired_comparisons']:\n"
            "    rows.append({\n"
            "        'comparison': cmp['label'],\n"
            "        'a': cmp['arch_a'],\n"
            "        'b': cmp['arch_b'],\n"
            "        'n_pairs': cmp['n_pairs'],\n"
            "        '+/=/−': f\"{cmp['n_pos']}/{cmp['n_zero']}/{cmp['n_neg']}\",\n"
            "        'mean Δ': cmp['mean_delta'],\n"
            "        'p-value': cmp['p_value_sign_test'],\n"
            "    })\n"
            "df_paired = pd.DataFrame(rows)\n"
            "df_paired\n"
        )
    )
    cells.append(
        new_code_cell(
            "show_fig('architecture_pareto.png',\n"
            "    'Architecture cost-of-pass(loose) Pareto @ B=15 × n=100. HybridOptionAware and RuleBased sit at the two endpoints; vanilla is wholesale dominated.')\n"
        )
    )
    cells.append(
        new_code_cell(
            "show_fig('architecture_pareto_strict.png',\n"
            "    'Strict-threshold Pareto. HybridOptionAware alone reaches strict 50 % at 178 tokens — cost-of-pass(strict) = 356.')\n"
        )
    )

    # ② Vanilla broken at every B
    cells.append(
        new_markdown_cell(
            "## ② Vanilla agent has broken cost-of-pass at every budget B\n\n"
            "Phase C budget sweep: vanilla / budget_prompt / image_blind × B ∈ {3,4,6,8,10,15} × n=100. "
            "Vanilla loose-success stays at 0–9 % across every B; budget_prompt's "
            "\"Remaining steps\" hint plateaus at ~22 %.\n\n"
            "Heritage ⑮ \"anti-calibration flip at b=3\" tested directly at the B=3 cell — refute (smooth trend).\n\n"
            "Source: [`runs/sweep_phase_c/summary.json`](../runs/sweep_phase_c/summary.json) + [insights ②](../docs/insights/insights.md)."
        )
    )
    cells.append(
        new_code_cell(
            "sweep_cells = load_json(RUNS / 'sweep_phase_c' / 'summary.json')\n"
            "rows = []\n"
            "for cell in sweep_cells:\n"
            "    if cell['condition'] not in ('vanilla', 'budget_prompt'):\n"
            "        continue\n"
            "    rows.append({\n"
            "        'condition': cell['condition'],\n"
            "        'B': cell['budget'],\n"
            "        'mean_r': cell['mean_reward'],\n"
            "        'loose %': 100.0 * cell['loose_success'],\n"
            "        'medium %': 100.0 * cell['medium_success'],\n"
            "        'strict %': 100.0 * cell['strict_success'],\n"
            "        'tokens/ep': cell['mean_total_tokens'],\n"
            "        'cop(loose)': cell['cost_of_pass_loose'],\n"
            "    })\n"
            "df_sweep = (pd.DataFrame(rows)\n"
            "              .sort_values(['condition', 'B'])\n"
            "              .reset_index(drop=True))\n"
            "df_sweep\n"
        )
    )
    cells.append(
        new_code_cell(
            "show_fig('budget_sweep_pareto.png',\n"
            "    'Cost-of-pass(loose) Pareto curve. budget_prompt dominates vanilla but every condition is two orders of magnitude above the architecture frontier (finding ①).')\n"
        )
    )

    # ③ Image modality
    cells.append(
        new_markdown_cell(
            "## ③ Image modality contributes ~0 reward; image-blind saves 64 % tokens\n\n"
            "image_blind vs vanilla paired sign-test: Δreward ≈ 0 at every B (B=3 weak negative p=0.031, magnitude −0.027). "
            "Mechanical token saving 24–64 % from removing image_url blocks.\n\n"
            "Heritage ㉒ \"vanilla abstention is image-content blind\" — strongly corroborated.\n\n"
            "Source: [`runs/sweep_phase_c/image_blind_cost_summary.json`](../runs/sweep_phase_c/image_blind_cost_summary.json) + [insights ③](../docs/insights/insights.md)."
        )
    )
    cells.append(
        new_code_cell(
            "ib = load_json(RUNS / 'sweep_phase_c' / 'image_blind_cost_summary.json')\n"
            "rows = []\n"
            "for cell in sorted(ib['per_budget'], key=lambda c: c['budget']):\n"
            "    rows.append({\n"
            "        'B': cell['budget'],\n"
            "        'tokens vanilla': cell['mean_v_tokens'],\n"
            "        'tokens image_blind': cell['mean_ib_tokens'],\n"
            "        'agg savings %': 100.0 * cell['agg_savings_frac'],\n"
            "    })\n"
            "df_ib = pd.DataFrame(rows)\n"
            "df_ib\n"
        )
    )
    cells.append(
        new_code_cell(
            "show_fig('paired_image_blind_vs_vanilla.png',\n"
            "    'paired Δreward (image_blind − vanilla) at each B. Statistically indistinguishable from 0 at every B.')\n"
        )
    )
    cells.append(
        new_code_cell(
            "show_fig('image_blind_token_savings.png',\n"
            "    'Token saving % vs B. 24–64 % across all budgets.')\n"
        )
    )

    # ④ Step-1 action breakdown
    cells.append(
        new_markdown_cell(
            "## ④ Vanilla step-1 LLM action: 30 % search / 70 % click_asin / 0 % buy_now\n\n"
            "Distributional evidence that the vanilla architecture has no commit intent at step 1. "
            "Every episode goes to a navigation action. Cleanest manifestation of heritage ⑧ "
            "\"model fails to recognize 'I already know'\" in the new framework.\n\n"
            "Source: [`runs/sweep_phase_c/step1_action_summary.json`](../runs/sweep_phase_c/step1_action_summary.json) + [insights ④](../docs/insights/insights.md)."
        )
    )
    cells.append(
        new_code_cell(
            "step1 = load_json(RUNS / 'sweep_phase_c' / 'step1_action_summary.json')\n"
            "rows = []\n"
            "for cell in sorted(step1['per_budget'], key=lambda c: c['budget']):\n"
            "    counts = cell['counts']\n"
            "    rows.append({\n"
            "        'B': cell['budget'],\n"
            "        'n_classified': cell['n_classified'],\n"
            "        'search': counts.get('search', 0),\n"
            "        'click_asin': counts.get('click_asin', 0),\n"
            "        'click_buy_now': counts.get('click_buy_now', 0),\n"
            "        'click_option': counts.get('click_option', 0),\n"
            "        'other': counts.get('other', 0),\n"
            "    })\n"
            "df_step1 = pd.DataFrame(rows)\n"
            "df_step1\n"
        )
    )
    cells.append(
        new_code_cell(
            "show_fig('step1_action_breakdown.png',\n"
            "    'vanilla step-1 action distribution. 0 % buy_now and 0 % click_option = no commit intent at step 1.')\n"
        )
    )

    # ⑤ Cohort split
    cells.append(
        new_markdown_cell(
            "## ⑤ Cohort split — easy/hard gap is constant under budget changes\n\n"
            "Split by goal-text spec count (easy n_specs ≤ 1, hard ≥ 2). Easy cohort earns 1.5–2× higher reward in every condition. "
            "Adding budget does not close the gap.\n\n"
            "Heritage ⑪ \"saves hard\" — direction-refute.\n\n"
            "Source: [`runs/sweep_phase_c/cohort_summary.json`](../runs/sweep_phase_c/cohort_summary.json) + [insights ⑤](../docs/insights/insights.md)."
        )
    )
    cells.append(
        new_code_cell(
            "cohort_cells = load_json(RUNS / 'sweep_phase_c' / 'cohort_summary.json')\n"
            "rows = []\n"
            "for cell in cohort_cells:\n"
            "    for name, c in cell['cohorts'].items():\n"
            "        rows.append({\n"
            "            'condition': cell['condition'],\n"
            "            'B': cell['budget'],\n"
            "            'cohort': name,\n"
            "            'n': c['n'],\n"
            "            'mean_reward': c['mean_reward'],\n"
            "            'loose %': 100.0 * c['loose_success_rate'],\n"
            "        })\n"
            "df_cohort = (pd.DataFrame(rows)\n"
            "               .sort_values(['condition', 'B', 'cohort'])\n"
            "               .reset_index(drop=True))\n"
            "df_cohort\n"
        )
    )
    cells.append(
        new_code_cell(
            "show_fig('cohort_reward_vs_budget.png',\n"
            "    'easy vs hard cohort × budget × condition. budget changes do not close the easy/hard gap.')\n"
        )
    )

    # ⑥ HAL GAIA leaderboard
    cells.append(
        new_markdown_cell(
            "## ⑥ HAL GAIA leaderboard cross-domain replication\n\n"
            "External, framework-independent validation: 32 GAIA agents (2026-04-25 snapshot). "
            "26/32 (81 %) Pareto-dominated; 6/6 frontier points are the leaner framework "
            "(HAL Generalist Agent); same-model paired (15 LLMs) — leaner wins cost-of-pass on 14/15.\n\n"
            "The architecture-dominates-budget pattern from finding ① replicates *across benchmark structure* "
            "(WebShop retrieval-shopping → GAIA multi-tool research).\n\n"
            "Source: [`runs/hal_leaderboard/`](../runs/hal_leaderboard/) + [insights ⑥](../docs/insights/insights.md)."
        )
    )
    cells.append(
        new_code_cell(
            "show_fig('hal_leaderboard_pareto.png',\n"
            "    '32 GAIA agents, cost (USD, log) vs accuracy (%). All 6 frontier points are the leaner framework.')\n"
        )
    )
    cells.append(
        new_code_cell(
            "show_fig('hal_leaderboard_paired_models.png',\n"
            "    '15 LLM backbones run under both frameworks. leaner wins cost-of-pass on 14/15.')\n"
        )
    )

    # Cumulative conclusion
    cells.append(
        new_markdown_cell(
            "## Cumulative conclusion\n\n"
            "> **On WebShop, the *difference between agent architectures* dominates the *difference between budgets B* "
            "in determining cost-of-pass.** A vanilla LLM-driven agent (one LLM call at every env step) is "
            "**outperformed by a rule-based agent (0 LLM calls)** at every budget tested (paired sign-test "
            "p = 4.6 × 10⁻¹⁶). The best architecture **bounds the LLM's role to a single search-query call + uses "
            "deterministic rules for the rest of navigation + uses a deterministic option matcher**: HybridOptionAware "
            "achieves 50 % strict success at cost-of-pass(strict) = 356 tokens. The same pattern shows up on "
            "the HAL GAIA leaderboard's 32-agent comparison — leaner frameworks wholesale Pareto-dominate "
            "iteration-heavy ones.\n\n"
            "**Operational rule**: *Bound the LLM's role to one retrieval call; handle every subsequent navigation, "
            "matching, and stopping decision with a deterministic policy.*\n\n"
            "End of walkthrough. For full statistical detail (paired sign-tests, p-values, caveats) see "
            "[`docs/insights/insights.md`](../docs/insights/insights.md)."
        )
    )

    nb["cells"] = cells
    return nb


def main() -> None:
    nb = build_notebook()
    NOTEBOOK_PATH.parent.mkdir(parents=True, exist_ok=True)
    with NOTEBOOK_PATH.open("w") as f:
        nbf.write(nb, f)
    print(f"Wrote {NOTEBOOK_PATH}")


if __name__ == "__main__":
    main()
