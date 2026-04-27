"""Phase E3 — cohort split by goal-spec count.

Since the rework removed the sufficiency oracle (`forced_commit`), define
cohorts by the count of explicit option specs in the goal text:

  - easy cohort: n_specs <= 1 (no/one explicit spec like color/size/fit/style)
  - hard cohort: n_specs >= 2 (multiple specs to satisfy)

Spec count is computed by `extract_goal_options(observation)` from
`option_aware.py`, which parses `<key>: <value>` patterns out of the goal
sentence (between the `Instruction: [SEP] ... [SEP]` markers).

For each (condition, B) cell of the C3 sweep:
  - split sessions into easy/hard cohorts
  - compute mean reward per (cohort, condition, B)
  - record per-cell counts + reward stats

Outputs
-------
- `--out-summary` JSON: per-cell per-cohort stats.
- `docs/figures/cohort_reward_vs_budget.png` — lines for (cohort × condition),
  X = B, Y = mean reward.

Usage
-----
  uv run python scripts/analyze_cohort_split.py \
      --runs-dir runs/sweep_phase_c \
      --out-figures docs/figures \
      --out-summary runs/sweep_phase_c/cohort_summary.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Optional

from agent_budget_eval.option_aware import extract_goal_options


CONDITION_ORDER = ["vanilla", "budget_prompt", "image_blind"]
CONDITION_COLORS = {
    "vanilla": "tab:blue",
    "budget_prompt": "tab:orange",
    "image_blind": "tab:green",
}
COHORT_ORDER = ["easy", "hard"]
COHORT_LINESTYLE = {"easy": "-", "hard": "--"}


def cohort_for_row(row: dict) -> str:
    """Use the row's `initial_observation` (which contains
    `Instruction: [SEP] ... [SEP]`) to count specs. Easy if <= 1, hard if >= 2."""
    obs = row.get("initial_observation") or ""
    if not obs and row.get("steps"):
        obs = row["steps"][0].get("observation") or ""
    specs = extract_goal_options(obs)
    return "hard" if len(specs) >= 2 else "easy"


def _latest_utc_subdir(cell_dir: Path) -> Optional[Path]:
    if not cell_dir.is_dir():
        return None
    candidates = [
        p
        for p in cell_dir.iterdir()
        if p.is_dir()
        and (p / "trajectories.jsonl").exists()
        and (p / "trajectories.jsonl").stat().st_size > 0
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.name)


def _load_rows(cell_dir: Path) -> tuple[Optional[Path], list[dict]]:
    utc = _latest_utc_subdir(cell_dir)
    if utc is None:
        return None, []
    rows: list[dict] = []
    with (utc / "trajectories.jsonl").open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return utc, rows


def _safe_mean(xs: list[float]) -> float:
    return float(sum(xs) / len(xs)) if xs else float("nan")


def discover_cells(runs_dir: Path) -> list[tuple[str, int, Path]]:
    out: list[tuple[str, int, Path]] = []
    if not runs_dir.is_dir():
        return out
    for cond_dir in sorted(runs_dir.iterdir()):
        if not cond_dir.is_dir() or cond_dir.name not in CONDITION_ORDER:
            continue
        for cell_dir in sorted(cond_dir.iterdir()):
            if not cell_dir.is_dir() or not cell_dir.name.startswith("b"):
                continue
            try:
                B = int(cell_dir.name[1:])
            except ValueError:
                continue
            out.append((cond_dir.name, B, cell_dir))
    return out


def split_and_summarize(rows: list[dict]) -> dict:
    by_cohort: dict[str, list[dict]] = {c: [] for c in COHORT_ORDER}
    n_specs_dist: dict[int, int] = {}
    for r in rows:
        c = cohort_for_row(r)
        by_cohort[c].append(r)
        # also track spec count for diagnostics
        obs = r.get("initial_observation") or ""
        n = len(extract_goal_options(obs))
        n_specs_dist[n] = n_specs_dist.get(n, 0) + 1
    out: dict = {"n_total": len(rows), "n_specs_distribution": n_specs_dist}
    for c, sub in by_cohort.items():
        rewards = [float(r.get("final_reward", 0.0)) for r in sub]
        n_loose = sum(1 for r in rewards if r > 0)
        out[c] = {
            "n": len(sub),
            "mean_reward": _safe_mean(rewards),
            "n_loose_success": n_loose,
            "loose_success_rate": (n_loose / len(sub)) if sub else float("nan"),
        }
    return out


def _reward_plot(cells: list[dict], out_path: Path) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
    plotted = 0
    for cond in CONDITION_ORDER:
        for cohort in COHORT_ORDER:
            sub = [c for c in cells if c["condition"] == cond]
            if not sub:
                continue
            sub.sort(key=lambda c: c["budget"])
            xs = [c["budget"] for c in sub]
            ys = [c["cohorts"][cohort]["mean_reward"] for c in sub]
            # only plot if at least one finite point
            if not any(not math.isnan(y) for y in ys):
                continue
            label = f"{cond} ({cohort})"
            ax.plot(
                xs,
                ys,
                COHORT_LINESTYLE[cohort] + "o",
                color=CONDITION_COLORS.get(cond),
                alpha=0.85,
                label=label,
            )
            plotted += 1
    ax.set_xlabel("env-step budget B")
    ax.set_ylabel("mean final reward")
    ax.set_title("Cohort-split mean reward vs budget (easy: ≤1 spec, hard: ≥2 specs)")
    ax.grid(alpha=0.3)
    ax.set_ylim(-0.05, 1.05)
    if plotted:
        ax.legend(fontsize=8, ncol=2)
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs-dir", type=Path, default=Path("runs/sweep_phase_c"))
    parser.add_argument("--out-figures", type=Path, default=Path("docs/figures"))
    parser.add_argument(
        "--out-summary",
        type=Path,
        default=Path("runs/sweep_phase_c/cohort_summary.json"),
    )
    args = parser.parse_args()

    args.out_figures.mkdir(parents=True, exist_ok=True)
    args.out_summary.parent.mkdir(parents=True, exist_ok=True)

    cells = discover_cells(args.runs_dir)
    if not cells:
        print(f"no cells under {args.runs_dir}", file=sys.stderr)
        return 2

    summaries: list[dict] = []
    for cond, B, cell_dir in cells:
        utc, rows = _load_rows(cell_dir)
        if utc is None:
            print(f"skip {cond}/b{B}: no trajectories")
            continue
        cohort_stats = split_and_summarize(rows)
        summaries.append(
            {
                "condition": cond,
                "budget": B,
                "utc_dir": str(utc),
                "n_total": cohort_stats["n_total"],
                "n_specs_distribution": cohort_stats["n_specs_distribution"],
                "cohorts": {c: cohort_stats[c] for c in COHORT_ORDER},
            }
        )
        e = cohort_stats["easy"]
        h = cohort_stats["hard"]
        print(
            f"  {cond:>14s} B={B:>2}  total={cohort_stats['n_total']:>3}  "
            f"easy: n={e['n']:>3} mean_r={e['mean_reward']:.3f}  "
            f"hard: n={h['n']:>3} mean_r={h['mean_reward']:.3f}"
        )

    args.out_summary.write_text(json.dumps(summaries, indent=2, default=str))
    print(f"\nwrote {args.out_summary}")

    fig_path = args.out_figures / "cohort_reward_vs_budget.png"
    _reward_plot(summaries, fig_path)
    print(f"wrote {fig_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
