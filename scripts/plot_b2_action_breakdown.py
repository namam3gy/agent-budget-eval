"""Generate `docs/figures/phase3b_b2_action_stratified.png`: visualize the
㉜ finding — re-search vs ASIN re-selection split of B=2 step-1 LLM
action × paired reward outcome.

Run: uv run python scripts/plot_b2_action_breakdown.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt


def main() -> int:
    data = json.loads(Path("runs/phase3b_b2_action_breakdown.json").read_text())
    by_kind = data["by_action_kind"]
    re_search_qlen = data["re_search_query_length"]

    # Bar chart: better/same/worse per action kind
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    ax1, ax2 = axes

    kinds = ["re-search", "click ASIN"]
    colors = {"better": "tab:green", "same": "lightgray", "worse": "tab:red"}
    width = 0.6
    xs = list(range(len(kinds)))

    bottoms = [0] * len(kinds)
    for cat in ("better", "same", "worse"):
        ys = [by_kind.get(k, {}).get(cat, 0) for k in kinds]
        ax1.bar(xs, ys, width, bottom=bottoms, color=colors[cat], label=cat,
                edgecolor="white", linewidth=0.7)
        bottoms = [b + y for b, y in zip(bottoms, ys)]

    # Annotate p-values inside each bar
    for i, k in enumerate(kinds):
        d = by_kind.get(k, {})
        n = d.get("better", 0) + d.get("same", 0) + d.get("worse", 0)
        p = d.get("p_two_sided", float("nan"))
        ax1.text(i, n + 1.5,
                 f"n={n}\nbetter {d.get('better',0)} / same {d.get('same',0)} / worse {d.get('worse',0)}\np={p:.4f}",
                 ha="center", va="bottom", fontsize=9)

    ax1.set_xticks(xs)
    ax1.set_xticklabels(kinds, fontsize=11)
    ax1.set_ylabel("# of paired sessions")
    ax1.set_title("Phase 3b B=2 step-1 LLM action × paired outcome vs B=1 (㉜)\n"
                  "re-search loses 87% of decided pairings (p≈0.007); click-ASIN is even (NS)")
    ax1.set_ylim(0, max(bottoms) + 14)
    ax1.legend(loc="upper right", fontsize=9)
    ax1.grid(axis="y", alpha=0.3)

    # Right panel: re-search query length distribution
    cats = ["shorter", "same", "longer"]
    vals = [re_search_qlen[c] for c in cats]
    pcts = [100 * v / sum(vals) for v in vals]
    bar_colors = ["tab:red", "lightgray", "tab:green"]
    ax2.bar(cats, vals, color=bar_colors, edgecolor="white", linewidth=0.7)
    for i, (v, p) in enumerate(zip(vals, pcts)):
        ax2.text(i, v + 0.3, f"{v}\n({p:.0f}%)", ha="center", va="bottom", fontsize=10)
    ax2.set_ylabel(f"# of re-searches (n={sum(vals)})")
    ax2.set_title("Re-search query length vs original step-0 query\n"
                  "66% of LLM re-searches drop information (shorter query)")
    ax2.set_ylim(0, max(vals) + 5)
    ax2.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    out = Path("docs/figures/phase3b_b2_action_stratified.png")
    plt.savefig(out, dpi=110)
    plt.close()
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
