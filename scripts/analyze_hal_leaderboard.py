"""Phase 4 Scope B: HAL leaderboard re-analysis (⑥).

Data fetched from https://hal.cs.princeton.edu/gaia (32 agents as of
2026-04-25). For each agent we have: name, model, overall accuracy,
per-level accuracy, total cost in USD, runs count.

The WebShop experiment (now superseded by Phase D architecture comparison) tested "iteration is noise" at the
*budget-sweep* level: same agent, different B. The HAL data tests it at
the *framework* level: same model, different agent framework, single
operating point each. The hypothesis: if "iteration is noise" generalizes,
the more iteration-heavy frameworks should be Pareto-dominated on
cost-of-pass.

Two analyses:
  (1) Pareto frontier on (cost, accuracy) over all 32 agents — count how
      many points are dominated.
  (2) Same-model paired comparison: HAL Generalist Agent vs HF Open Deep
      Research at matched models. HF Open Deep Research is the more
      iteration-heavy framework (multi-step deep search loop); HAL
      Generalist Agent uses a leaner orchestration.

Output:
  runs/hal_leaderboard/leaderboard.json (parsed)
  runs/hal_leaderboard/pareto.json
  runs/hal_leaderboard/summary.txt
  docs/figures/hal_leaderboard_pareto.png
  docs/figures/hal_leaderboard_paired_models.png

Run:
  uv run python scripts/analyze_hal_leaderboard.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt


# Data from https://hal.cs.princeton.edu/gaia, snapshot 2026-04-25.
# Each row: (rank, agent_framework, model, accuracy_pct, level1_pct, level2_pct,
#           level3_pct, cost_usd, runs)
DATA: list[tuple] = [
    (1, "HAL Generalist Agent", "Claude Sonnet 4.5 (Sept 2025)", 74.55, 82.07, 72.68, 65.39, 178.20, 2),
    (2, "HAL Generalist Agent", "Claude Sonnet 4.5 High (Sept 2025)", 70.91, 77.36, 74.42, 46.15, 179.86, 1),
    (3, "HAL Generalist Agent", "Claude Opus 4.1 High (Aug 2025)", 68.48, 71.70, 70.93, 53.85, 562.24, 1),
    (4, "HAL Generalist Agent", "Claude Opus 4 High (May 2025)", 64.85, 71.70, 67.44, 42.31, 665.89, 1),
    (5, "HAL Generalist Agent", "Claude-3.7 Sonnet High (Feb 2025)", 64.24, 67.92, 63.95, 57.69, 122.49, 1),
    (6, "HAL Generalist Agent", "Claude Opus 4.1 (Aug 2025)", 64.24, 71.70, 66.28, 42.31, 641.86, 1),
    (7, "HF Open Deep Research", "GPT-5 Medium (Aug 2025)", 62.80, 73.58, 62.79, 38.46, 359.83, 1),
    (8, "HAL Generalist Agent", "GPT-5 Medium (Aug 2025)", 59.39, 67.92, 58.14, 46.15, 104.75, 1),
    (9, "HAL Generalist Agent", "o4-mini Low (Apr 2025)", 58.18, 71.70, 51.16, 53.85, 73.26, 1),
    (10, "HF Open Deep Research", "Claude Opus 4 (May 2025)", 57.58, 66.04, 56.98, 42.31, 1686.07, 1),
    (11, "HAL Generalist Agent", "Claude-3.7 Sonnet (Feb 2025)", 56.36, 62.26, 55.81, 46.15, 130.68, 1),
    (12, "HAL Generalist Agent", "Claude Haiku 4.5 (Oct 2025)", 56.36, 62.26, 51.16, 61.54, 130.81, 1),
    (13, "HF Open Deep Research", "o4-mini High (Apr 2025)", 55.76, 69.81, 51.16, 42.31, 184.87, 1),
    (14, "HAL Generalist Agent", "o4-mini High (Apr 2025)", 54.55, 60.38, 53.49, 46.15, 59.39, 1),
    (15, "HF Open Deep Research", "GPT-4.1 (Apr 2025)", 50.30, 58.49, 50.00, 34.62, 109.88, 1),
    (16, "HAL Generalist Agent", "GPT-4.1 (Apr 2025)", 49.70, 52.83, 55.81, 23.08, 74.19, 1),
    (17, "HF Open Deep Research", "o4-mini Low (Apr 2025)", 47.88, 58.49, 47.67, 26.92, 80.80, 1),
    (18, "HF Open Deep Research", "Claude-3.7 Sonnet (Feb 2025)", 36.97, 39.62, 39.53, 23.08, 415.15, 1),
    (19, "HF Open Deep Research", "Claude-3.7 Sonnet High (Feb 2025)", 35.76, 45.28, 33.72, 23.08, 113.65, 1),
    (20, "HAL Generalist Agent", "Gemini 2.0 Flash (Feb 2025)", 32.73, 43.40, 32.56, 11.54, 7.80, 1),
    (21, "HF Open Deep Research", "o3 Medium (Apr 2025)", 32.73, 39.62, 31.40, 23.08, 136.39, 1),
    (22, "HF Open Deep Research", "Claude Sonnet 4.5 (Sept 2025)", 30.91, 37.74, 31.40, 15.38, 451.84, 1),
    (23, "HF Open Deep Research", "Claude Sonnet 4.5 High (Sept 2025)", 30.91, 39.62, 27.91, 23.08, 535.00, 1),
    (24, "HAL Generalist Agent", "DeepSeek R1 (Jan 2025)", 30.30, 43.40, 27.91, 11.54, 73.19, 1),
    (25, "HAL Generalist Agent", "Claude Opus 4 (May 2025)", 30.30, 33.96, 27.91, 30.77, 272.76, 1),
    (26, "HAL Generalist Agent", "DeepSeek V3 (Mar 2025)", 29.39, 38.68, 31.97, 1.93, 17.40, 2),
    (27, "HF Open Deep Research", "DeepSeek V3 (Mar 2025)", 28.48, 35.85, 30.23, 7.69, 76.64, 1),
    (28, "HF Open Deep Research", "Claude Opus 4.1 (Aug 2025)", 28.48, 41.51, 24.42, 15.38, 1306.85, 1),
    (29, "HAL Generalist Agent", "o3 Medium (Apr 2025)", 28.48, 37.74, 26.74, 15.38, 2828.54, 1),
    (30, "HF Open Deep Research", "Claude Opus 4.1 High (Aug 2025)", 25.45, 35.85, 23.26, 11.54, 1473.64, 1),
    (31, "HF Open Deep Research", "DeepSeek R1 (Jan 2025)", 24.85, 30.19, 24.42, 15.38, 143.08, 1),
    (32, "HF Open Deep Research", "Gemini 2.0 Flash (Feb 2025)", 19.39, 24.53, 19.77, 7.69, 18.82, 1),
]


def to_records(data: list[tuple]) -> list[dict]:
    out = []
    for rank, framework, model, acc, l1, l2, l3, cost, runs in data:
        cop = cost / (acc / 100.0) if acc > 0 else float("inf")
        out.append({
            "rank": rank,
            "framework": framework,
            "model": model,
            "accuracy_pct": acc,
            "level1_pct": l1,
            "level2_pct": l2,
            "level3_pct": l3,
            "cost_usd": cost,
            "runs": runs,
            "cost_of_pass_usd": round(cop, 2),
        })
    return out


def find_pareto(records: list[dict]) -> tuple[list[dict], list[dict]]:
    """Return (frontier, dominated). A point (cost, acc) is on the
    frontier if no other point has lower cost AND ≥ accuracy AND a
    strictly better dimension somewhere."""
    on_frontier = []
    dominated = []
    for r in records:
        is_dominated = False
        for s in records:
            if s is r:
                continue
            if s["cost_usd"] <= r["cost_usd"] and s["accuracy_pct"] >= r["accuracy_pct"]:
                if s["cost_usd"] < r["cost_usd"] or s["accuracy_pct"] > r["accuracy_pct"]:
                    is_dominated = True
                    break
        if is_dominated:
            dominated.append(r)
        else:
            on_frontier.append(r)
    on_frontier.sort(key=lambda r: r["cost_usd"])
    return on_frontier, dominated


def matched_model_pairs(records: list[dict]) -> list[dict]:
    """For each model that appears under both frameworks, build a paired
    comparison."""
    by_model = {}
    for r in records:
        by_model.setdefault(r["model"], []).append(r)
    pairs = []
    for model, rs in by_model.items():
        if len(rs) != 2:
            continue
        if {r["framework"] for r in rs} != {"HAL Generalist Agent", "HF Open Deep Research"}:
            continue
        hal = next(r for r in rs if r["framework"] == "HAL Generalist Agent")
        hf = next(r for r in rs if r["framework"] == "HF Open Deep Research")
        pairs.append({
            "model": model,
            "hal_acc": hal["accuracy_pct"], "hal_cost": hal["cost_usd"],
            "hf_acc": hf["accuracy_pct"],   "hf_cost": hf["cost_usd"],
            "acc_delta_hal_minus_hf": round(hal["accuracy_pct"] - hf["accuracy_pct"], 2),
            "cost_ratio_hf_over_hal": round(hf["cost_usd"] / hal["cost_usd"], 2),
            "cop_hal": hal["cost_of_pass_usd"],
            "cop_hf":  hf["cost_of_pass_usd"],
            "cop_ratio_hf_over_hal": round(hf["cost_of_pass_usd"] / hal["cost_of_pass_usd"], 2),
        })
    pairs.sort(key=lambda p: p["model"])
    return pairs


def make_pareto_plot(records: list[dict], frontier: list[dict], out_path: Path) -> None:
    plt.figure(figsize=(9, 6))
    framework_color = {
        "HAL Generalist Agent": "tab:blue",
        "HF Open Deep Research": "tab:orange",
    }
    for fw, color in framework_color.items():
        xs = [r["cost_usd"] for r in records if r["framework"] == fw]
        ys = [r["accuracy_pct"] for r in records if r["framework"] == fw]
        plt.scatter(xs, ys, s=40, alpha=0.7, color=color, label=fw, edgecolors="white", linewidths=0.5)
    fx = [r["cost_usd"] for r in frontier]
    fy = [r["accuracy_pct"] for r in frontier]
    plt.plot(fx, fy, "k--", linewidth=1, alpha=0.5, label=f"Pareto frontier ({len(frontier)} pts)")
    # Annotate frontier points with model abbreviation
    for r in frontier:
        plt.annotate(
            r["model"].split(" (")[0][:18],
            (r["cost_usd"], r["accuracy_pct"]),
            xytext=(5, 5), textcoords="offset points", fontsize=7,
        )
    plt.xscale("log")
    plt.xlabel("Total cost on GAIA (USD, log scale)")
    plt.ylabel("Accuracy on GAIA (%)")
    plt.title("HAL leaderboard GAIA: cost vs accuracy across 32 agents (Phase 4 Scope B / ⑥)")
    plt.legend(loc="lower right")
    plt.grid(alpha=0.3, which="both")
    plt.tight_layout()
    plt.savefig(out_path, dpi=110)
    plt.close()


def make_paired_plot(pairs: list[dict], out_path: Path) -> None:
    if not pairs:
        return
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
    models = [p["model"].split(" (")[0][:18] for p in pairs]
    x = list(range(len(pairs)))
    hal_acc = [p["hal_acc"] for p in pairs]
    hf_acc  = [p["hf_acc"]  for p in pairs]
    width = 0.4
    ax1.bar([i - width/2 for i in x], hal_acc, width, color="tab:blue", label="HAL Generalist", alpha=0.85)
    ax1.bar([i + width/2 for i in x], hf_acc,  width, color="tab:orange", label="HF Open Deep Research", alpha=0.85)
    ax1.set_ylabel("Accuracy on GAIA (%)")
    ax1.set_title(f"Same model, two frameworks: accuracy (n={len(pairs)} matched)")
    ax1.set_xticks(x); ax1.set_xticklabels(models, rotation=45, ha="right", fontsize=8)
    ax1.legend(); ax1.grid(alpha=0.3, axis="y")

    cop_hal = [p["cop_hal"] for p in pairs]
    cop_hf  = [p["cop_hf"]  for p in pairs]
    ax2.bar([i - width/2 for i in x], cop_hal, width, color="tab:blue",   label="HAL Generalist", alpha=0.85)
    ax2.bar([i + width/2 for i in x], cop_hf,  width, color="tab:orange", label="HF Open Deep Research", alpha=0.85)
    ax2.set_ylabel("Cost-of-pass (USD / accuracy frac)")
    ax2.set_title("Same model, two frameworks: cost-of-pass")
    ax2.set_xticks(x); ax2.set_xticklabels(models, rotation=45, ha="right", fontsize=8)
    ax2.set_yscale("log")
    ax2.legend(); ax2.grid(alpha=0.3, axis="y", which="both")

    plt.tight_layout()
    plt.savefig(out_path, dpi=110)
    plt.close()


def main() -> int:
    records = to_records(DATA)
    out_dir = Path("runs/hal_leaderboard")
    out_dir.mkdir(parents=True, exist_ok=True)

    (out_dir / "leaderboard.json").write_text(json.dumps(
        {"snapshot_date": "2026-04-25", "source": "https://hal.cs.princeton.edu/gaia",
         "records": records}, indent=2))

    frontier, dominated = find_pareto(records)
    pairs = matched_model_pairs(records)

    (out_dir / "pareto.json").write_text(json.dumps(
        {"frontier": frontier, "dominated": dominated,
         "n_total": len(records),
         "n_on_frontier": len(frontier),
         "n_dominated": len(dominated),
         "matched_model_pairs": pairs,
        }, indent=2))

    figs_dir = Path("docs/figures")
    figs_dir.mkdir(exist_ok=True)
    make_pareto_plot(records, frontier, figs_dir / "hal_leaderboard_pareto.png")
    make_paired_plot(pairs, figs_dir / "hal_leaderboard_paired_models.png")

    n_hal_better_acc = sum(1 for p in pairs if p["acc_delta_hal_minus_hf"] > 0)
    n_hal_cheaper   = sum(1 for p in pairs if p["cost_ratio_hf_over_hal"] > 1.0)
    n_hal_better_cop = sum(1 for p in pairs if p["cop_ratio_hf_over_hal"] > 1.0)

    lines = [
        "Phase 4 Scope B — HAL leaderboard analysis (⑥)",
        f"snapshot 2026-04-25, source https://hal.cs.princeton.edu/gaia",
        "",
        f"  total agents:           {len(records)}",
        f"  on Pareto frontier:     {len(frontier)}",
        f"  Pareto-dominated:       {len(dominated)} ({100*len(dominated)/len(records):.0f}%)",
        "",
        "Pareto frontier (sorted by cost, ascending):",
    ]
    for r in frontier:
        lines.append(
            f"    ${r['cost_usd']:>9,.2f}  {r['accuracy_pct']:5.2f}%  "
            f"{r['framework']:<24} {r['model']}"
        )
    lines.extend([
        "",
        "Most expensive Pareto-dominated agents (top-10 by cost):",
    ])
    for r in sorted(dominated, key=lambda r: -r["cost_usd"])[:10]:
        lines.append(
            f"    ${r['cost_usd']:>9,.2f}  {r['accuracy_pct']:5.2f}%  "
            f"{r['framework']:<24} {r['model']}"
        )

    lines.extend([
        "",
        f"Same-model paired comparisons (n={len(pairs)} models in both frameworks):",
        f"  HAL framework more accurate:        {n_hal_better_acc} / {len(pairs)}",
        f"  HAL framework cheaper:              {n_hal_cheaper} / {len(pairs)}",
        f"  HAL framework better cost-of-pass:  {n_hal_better_cop} / {len(pairs)}",
        "",
        "Detail (model | HAL acc/cost | HF acc/cost | cost-of-pass ratio HF/HAL):",
    ])
    for p in pairs:
        lines.append(
            f"  {p['model'][:38]:<38} | "
            f"HAL {p['hal_acc']:5.2f}% / ${p['hal_cost']:>8,.2f} | "
            f"HF  {p['hf_acc']:5.2f}% / ${p['hf_cost']:>8,.2f} | "
            f"cop_ratio = {p['cop_ratio_hf_over_hal']:5.2f}×"
        )

    (out_dir / "summary.txt").write_text("\n".join(lines))
    print("\n".join(lines))
    print()
    print(f"wrote {out_dir / 'leaderboard.json'}")
    print(f"wrote {out_dir / 'pareto.json'}")
    print(f"wrote {out_dir / 'summary.txt'}")
    print(f"wrote {figs_dir / 'hal_leaderboard_pareto.png'}")
    print(f"wrote {figs_dir / 'hal_leaderboard_paired_models.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
