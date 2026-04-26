"""Phase C4 — Pareto + per-cell roll-up for the budget sweep.

Inputs
------
- `--runs-dir`     root of the sweep tree, expected layout
                   `<runs-dir>/<condition>/b<B>/<UTC>/trajectories.jsonl`.
                   If multiple `<UTC>` subdirs exist for the same cell, the
                   most recently named one is used (lexicographic sort).
- `--out-figures`  directory for the 5 PNGs.
- `--out-summary`  JSON dump of the per-cell stats list.

Outputs
-------
- `summary.json`                            — flat list of per-cell dicts.
- `<runs-dir>/summary.md`                   — markdown table grouped by condition.
- `docs/figures/budget_sweep_pareto.png`           — cost-of-pass(loose) vs success% (loose).
- `docs/figures/budget_sweep_pareto_medium.png`    — same, medium threshold.
- `docs/figures/budget_sweep_pareto_strict.png`    — same, strict threshold.
- `docs/figures/budget_sweep_tokens_vs_budget.png` — mean total tokens vs B.
- `docs/figures/budget_sweep_success_vs_budget.png` — success rate vs B (3 thresholds × 3 conditions).

Per-cell stats
--------------
- `n_tasks`, `mean_reward`
- `loose_success`  = mean( final_reward > 0 )
- `medium_success` = mean( final_reward >= 0.5 )
- `strict_success` = mean( final_reward >= 1.0 )
- `mean_prompt_tokens`, `mean_completion_tokens`, `mean_total_tokens`
- `mean_env_steps`
- `n_done`, `n_buy_now`, `n_invalid_total`, `mean_invalid_per_task`
- `cost_of_pass_{loose,medium,strict}` = sum(total tokens) / n_<thresh>_success
  (`inf` when 0 successes)

Cost-of-pass uses the same metric as `analyze_phase0e.py` (Wang et al.
2508.02694) — total tokens spent across all episodes / number of episodes
that crossed the reward threshold.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Optional


CONDITION_ORDER = ["vanilla", "budget_prompt", "image_blind"]
CONDITION_COLORS = {
    "vanilla": "tab:blue",
    "budget_prompt": "tab:orange",
    "image_blind": "tab:green",
}
THRESHOLDS = [
    ("loose", lambda r: r > 0),
    ("medium", lambda r: r >= 0.5),
    ("strict", lambda r: r >= 1.0),
]


def _latest_utc_subdir(cell_dir: Path) -> Optional[Path]:
    """Pick the most recent <UTC>/ inside a cell dir that contains a non-empty
    trajectories.jsonl. Returns None if no such subdir exists."""
    if not cell_dir.is_dir():
        return None
    candidates = [
        p
        for p in cell_dir.iterdir()
        if p.is_dir() and (p / "trajectories.jsonl").exists() and (p / "trajectories.jsonl").stat().st_size > 0
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.name)


def _load_cell(cell_dir: Path) -> tuple[Optional[Path], list[dict], dict]:
    """Returns (utc_subdir, rows, meta) or (None, [], {}) if not found."""
    utc = _latest_utc_subdir(cell_dir)
    if utc is None:
        return None, [], {}
    rows: list[dict] = []
    with (utc / "trajectories.jsonl").open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    meta_path = utc / "meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    return utc, rows, meta


def _safe_div(num: float, den: float) -> float:
    return num / den if den > 0 else float("inf")


def _safe_mean(xs: list[float]) -> float:
    return float(sum(xs) / len(xs)) if xs else float("nan")


def _count_buy_now_episodes(rows: list[dict]) -> int:
    n = 0
    for r in rows:
        for s in r.get("steps", []):
            action = (s.get("action") or "").lower()
            if action.startswith("click[buy now"):
                n += 1
                break
    return n


def summarize_cell(condition: str, budget: int, rows: list[dict]) -> dict:
    n = len(rows)
    rewards = [float(r.get("final_reward", 0.0)) for r in rows]
    n_steps = [int(r.get("n_steps", 0)) for r in rows]
    prompt_t = [int(r.get("total_prompt_tokens", 0)) for r in rows]
    comp_t = [int(r.get("total_completion_tokens", 0)) for r in rows]
    total_t = [p + c for p, c in zip(prompt_t, comp_t)]
    invalid = [int(r.get("invalid_action_count", 0)) for r in rows]
    n_done = sum(1 for r in rows if r.get("done"))
    n_buy_now = _count_buy_now_episodes(rows)

    n_succ: dict[str, int] = {}
    cop: dict[str, float] = {}
    succ_rate: dict[str, float] = {}
    sum_total = sum(total_t)
    for name, pred in THRESHOLDS:
        s = sum(1 for r in rewards if pred(r))
        n_succ[name] = s
        cop[name] = _safe_div(float(sum_total), float(s))
        succ_rate[name] = (s / n) if n else float("nan")

    return {
        "condition": condition,
        "budget": budget,
        "n_tasks": n,
        "mean_reward": _safe_mean(rewards),
        "loose_success": succ_rate["loose"],
        "medium_success": succ_rate["medium"],
        "strict_success": succ_rate["strict"],
        "n_loose_success": n_succ["loose"],
        "n_medium_success": n_succ["medium"],
        "n_strict_success": n_succ["strict"],
        "mean_prompt_tokens": _safe_mean([float(x) for x in prompt_t]),
        "mean_completion_tokens": _safe_mean([float(x) for x in comp_t]),
        "mean_total_tokens": _safe_mean([float(x) for x in total_t]),
        "sum_total_tokens": sum_total,
        "mean_env_steps": _safe_mean([float(x) for x in n_steps]),
        "n_done": n_done,
        "n_buy_now": n_buy_now,
        "n_invalid_total": sum(invalid),
        "mean_invalid_per_task": _safe_mean([float(x) for x in invalid]),
        "cost_of_pass_loose": cop["loose"],
        "cost_of_pass_medium": cop["medium"],
        "cost_of_pass_strict": cop["strict"],
    }


def discover_cells(runs_dir: Path) -> list[tuple[str, int, Path]]:
    """Walk `<runs-dir>/<condition>/b<B>/` and return sorted (cond, B, dir)."""
    out: list[tuple[str, int, Path]] = []
    if not runs_dir.is_dir():
        return out
    for cond_dir in sorted(runs_dir.iterdir()):
        if not cond_dir.is_dir():
            continue
        cond = cond_dir.name
        for cell_dir in sorted(cond_dir.iterdir()):
            if not cell_dir.is_dir() or not cell_dir.name.startswith("b"):
                continue
            try:
                B = int(cell_dir.name[1:])
            except ValueError:
                continue
            out.append((cond, B, cell_dir))
    return out


def _pareto_plot(
    cells: list[dict],
    threshold_name: str,
    success_key: str,
    cop_key: str,
    out_path: Path,
) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7, 5), dpi=150)
    seen = set()
    for cond in CONDITION_ORDER:
        sub = [c for c in cells if c["condition"] == cond]
        sub.sort(key=lambda c: c["budget"])
        xs = [c[success_key] * 100.0 for c in sub if math.isfinite(c[cop_key])]
        ys = [c[cop_key] for c in sub if math.isfinite(c[cop_key])]
        bs = [c["budget"] for c in sub if math.isfinite(c[cop_key])]
        if not xs:
            continue
        seen.add(cond)
        color = CONDITION_COLORS.get(cond, None)
        ax.plot(xs, ys, "-o", label=cond, color=color, alpha=0.85)
        for x, y, B in zip(xs, ys, bs):
            ax.annotate(
                f"B={B}",
                (x, y),
                textcoords="offset points",
                xytext=(5, 4),
                fontsize=8,
                color=color,
            )
    ax.set_yscale("log")
    ax.set_xlabel(f"{threshold_name}-success rate (%)")
    ax.set_ylabel("cost-of-pass (total tokens / success, log)")
    ax.set_title(f"Phase C: budget sweep Pareto ({threshold_name} threshold)")
    ax.grid(alpha=0.3, which="both")
    if seen:
        ax.legend()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def _tokens_vs_budget_plot(cells: list[dict], out_path: Path) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7, 5), dpi=150)
    for cond in CONDITION_ORDER:
        sub = [c for c in cells if c["condition"] == cond]
        sub.sort(key=lambda c: c["budget"])
        if not sub:
            continue
        xs = [c["budget"] for c in sub]
        ys = [c["mean_total_tokens"] for c in sub]
        ax.plot(xs, ys, "-o", label=cond, color=CONDITION_COLORS.get(cond), alpha=0.85)
    ax.set_xlabel("env-step budget B")
    ax.set_ylabel("mean total tokens per episode")
    ax.set_title("Phase C: token cost vs budget")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def _success_vs_budget_plot(cells: list[dict], out_path: Path) -> None:
    """Faceted plot — one subplot per condition, three lines per subplot."""
    import matplotlib.pyplot as plt

    conds_with_data = [c for c in CONDITION_ORDER if any(x["condition"] == c for x in cells)]
    n = max(len(conds_with_data), 1)
    fig, axes = plt.subplots(1, n, figsize=(5 * n, 4.5), dpi=150, sharey=True, squeeze=False)
    for ax, cond in zip(axes[0], conds_with_data):
        sub = [c for c in cells if c["condition"] == cond]
        sub.sort(key=lambda c: c["budget"])
        xs = [c["budget"] for c in sub]
        for thresh_name, key in [("loose", "loose_success"), ("medium", "medium_success"), ("strict", "strict_success")]:
            ys = [c[key] * 100.0 for c in sub]
            ax.plot(xs, ys, "-o", label=thresh_name, alpha=0.85)
        ax.set_xlabel("env-step budget B")
        ax.set_title(cond)
        ax.grid(alpha=0.3)
        ax.set_ylim(-3, 103)
        ax.legend(fontsize=8)
    axes[0][0].set_ylabel("success rate (%)")
    fig.suptitle("Phase C: success rate vs budget")
    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def write_summary_md(cells: list[dict], path: Path) -> None:
    cols = [
        "budget",
        "n_tasks",
        "mean_reward",
        "loose_success",
        "medium_success",
        "strict_success",
        "mean_total_tokens",
        "mean_env_steps",
        "n_done",
        "n_buy_now",
        "mean_invalid_per_task",
        "cost_of_pass_loose",
        "cost_of_pass_medium",
        "cost_of_pass_strict",
    ]
    lines = [
        "# Phase C — budget sweep summary",
        "",
        f"Total cells: {len(cells)}",
        "",
    ]
    for cond in CONDITION_ORDER:
        sub = [c for c in cells if c["condition"] == cond]
        if not sub:
            continue
        sub.sort(key=lambda c: c["budget"])
        lines.append(f"## {cond}")
        lines.append("")
        lines.append("| " + " | ".join(cols) + " |")
        lines.append("|" + "|".join(["---"] * len(cols)) + "|")
        for c in sub:
            row_vals = []
            for col in cols:
                v = c[col]
                if isinstance(v, float):
                    if math.isinf(v):
                        row_vals.append("inf")
                    elif math.isnan(v):
                        row_vals.append("nan")
                    elif col.startswith("cost_of_pass") or col == "mean_total_tokens":
                        row_vals.append(f"{v:.1f}")
                    elif col.endswith("_success") or col == "mean_reward":
                        row_vals.append(f"{v:.3f}")
                    else:
                        row_vals.append(f"{v:.2f}")
                else:
                    row_vals.append(str(v))
            lines.append("| " + " | ".join(row_vals) + " |")
        lines.append("")
    path.write_text("\n".join(lines))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs-dir", type=Path, default=Path("runs/sweep_phase_c"))
    parser.add_argument("--out-figures", type=Path, default=Path("docs/figures"))
    parser.add_argument(
        "--out-summary", type=Path, default=Path("runs/sweep_phase_c/summary.json")
    )
    args = parser.parse_args()

    cells_disc = discover_cells(args.runs_dir)
    if not cells_disc:
        print(f"no cells found under {args.runs_dir}", file=sys.stderr)
        return 2

    args.out_figures.mkdir(parents=True, exist_ok=True)
    args.out_summary.parent.mkdir(parents=True, exist_ok=True)

    summaries: list[dict] = []
    for cond, B, cell_dir in cells_disc:
        utc, rows, meta = _load_cell(cell_dir)
        if utc is None:
            print(f"skip {cond}/b{B}: no trajectories.jsonl found in {cell_dir}")
            continue
        s = summarize_cell(cond, B, rows)
        s["utc_dir"] = str(utc)
        s["meta_n_tasks"] = meta.get("n_tasks")
        summaries.append(s)
        print(
            f"  {cond:>14s} B={B:>2}  n={s['n_tasks']:>3}  "
            f"loose={s['loose_success']:.3f}  medium={s['medium_success']:.3f}  "
            f"strict={s['strict_success']:.3f}  "
            f"mean_tokens={s['mean_total_tokens']:.0f}  "
            f"cop_loose={s['cost_of_pass_loose']:.0f}"
        )

    args.out_summary.write_text(json.dumps(summaries, indent=2, default=str))
    print(f"\nwrote {args.out_summary}")

    md_path = args.runs_dir / "summary.md"
    write_summary_md(summaries, md_path)
    print(f"wrote {md_path}")

    pareto_loose = args.out_figures / "budget_sweep_pareto.png"
    pareto_medium = args.out_figures / "budget_sweep_pareto_medium.png"
    pareto_strict = args.out_figures / "budget_sweep_pareto_strict.png"
    tokens_vs_b = args.out_figures / "budget_sweep_tokens_vs_budget.png"
    succ_vs_b = args.out_figures / "budget_sweep_success_vs_budget.png"

    _pareto_plot(summaries, "loose", "loose_success", "cost_of_pass_loose", pareto_loose)
    _pareto_plot(summaries, "medium", "medium_success", "cost_of_pass_medium", pareto_medium)
    _pareto_plot(summaries, "strict", "strict_success", "cost_of_pass_strict", pareto_strict)
    _tokens_vs_budget_plot(summaries, tokens_vs_b)
    _success_vs_budget_plot(summaries, succ_vs_b)

    print(f"wrote {pareto_loose}")
    print(f"wrote {pareto_medium}")
    print(f"wrote {pareto_strict}")
    print(f"wrote {tokens_vs_b}")
    print(f"wrote {succ_vs_b}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
