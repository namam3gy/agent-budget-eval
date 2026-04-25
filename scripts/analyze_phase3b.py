"""Phase 3b analysis: option-aware fallback sweep + headline plot.

Compares Phase 3b (option-aware fallback) against the matched Phase 2
hard_truncation cells at B ∈ {1, 2, 4, 8}. Strict-threshold success is
the headline metric; loose / medium / mean reward are reported for
context.

Output:
  docs/figures/phase3b_strict_vs_budget.png
  docs/figures/phase3b_pareto_strict.png
  runs/phase3b_summary.json

Usage:
  uv run python scripts/analyze_phase3b.py
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path


_RUN_RE = re.compile(r".*_b(\d+)$")


def load_traj(run: Path) -> list[dict]:
    rows: list[dict] = []
    with (run / "trajectories.jsonl").open() as f:
        for line in f:
            rows.append(json.loads(line))
    return rows


def metrics(rows: list[dict]) -> dict:
    n = len(rows)
    if not n:
        return {}
    rewards = [r["final_reward"] for r in rows]
    total_t = sum(r["total_prompt_tokens"] + r["total_completion_tokens"] for r in rows)
    n_loose = sum(1 for r in rows if r["done"] and r["final_reward"] > 0)
    n_medium = sum(1 for r in rows if r["done"] and r["final_reward"] >= 0.5)
    n_strict = sum(1 for r in rows if r["done"] and r["final_reward"] >= 1.0)
    return {
        "n": n,
        "loose": n_loose,
        "medium": n_medium,
        "strict": n_strict,
        "mean_reward": statistics.fmean(rewards),
        "tokens_per_episode": total_t / n,
        "cop_loose": total_t / max(n_loose, 1),
        "cop_medium": total_t / max(n_medium, 1),
        "cop_strict": total_t / max(n_strict, 1),
    }


def discover(base: Path, glob: str) -> dict[int, Path]:
    out: dict[int, Path] = {}
    for cond_dir in base.glob(glob):
        if not cond_dir.is_dir():
            continue
        for run in cond_dir.iterdir():
            m = _RUN_RE.match(run.name)
            if not m or not (run / "trajectories.jsonl").exists():
                continue
            B = int(m.group(1))
            if B not in out or run.name > out[B].name:
                out[B] = run
    return out


def main() -> int:
    base = Path("runs")
    p3 = discover(base, "phase3b_option_aware")
    p2 = discover(base, "phase2_hard_truncation")

    summary: dict = {"phase3b": {}, "phase2_hard_truncation": {}}
    for B, run in sorted(p3.items()):
        summary["phase3b"][B] = metrics(load_traj(run))
        summary["phase3b"][B]["run"] = str(run)
    for B, run in sorted(p2.items()):
        summary["phase2_hard_truncation"][B] = metrics(load_traj(run))
        summary["phase2_hard_truncation"][B]["run"] = str(run)

    # Print headline
    print()
    print("Phase 3b option-aware vs Phase 2 hard_truncation (loose/medium/strict success per 100):")
    print()
    Bs_p3 = sorted(p3.keys())
    Bs_p2 = sorted(p2.keys())
    Bs = sorted(set(Bs_p3) | set(Bs_p2))
    print(f"{'B':>3} | {'p3-loose':>8} {'p3-med':>7} {'p3-strict':>9} | {'p2-loose':>8} {'p2-med':>7} {'p2-strict':>9} | {'Δstrict':>7}")
    for B in Bs:
        p3m = summary["phase3b"].get(B, {})
        p2m = summary["phase2_hard_truncation"].get(B, {})
        if not p3m or not p2m:
            continue
        delta = p3m.get("strict", 0) - p2m.get("strict", 0)
        print(
            f"{B:>3} | {p3m.get('loose', '-'):>8} {p3m.get('medium', '-'):>7} {p3m.get('strict', '-'):>9} | "
            f"{p2m.get('loose', '-'):>8} {p2m.get('medium', '-'):>7} {p2m.get('strict', '-'):>9} | {delta:>+7}"
        )

    # Plot 1: strict success vs B
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7, 4.5), dpi=150)
    if Bs_p3:
        ax.plot(
            Bs_p3,
            [summary["phase3b"][B]["strict"] for B in Bs_p3],
            "o-",
            color="tab:green",
            linewidth=1.6,
            markersize=8,
            label="phase3b (option-aware fallback)",
        )
    if Bs_p2:
        ax.plot(
            Bs_p2,
            [summary["phase2_hard_truncation"][B]["strict"] for B in Bs_p2],
            "s-",
            color="tab:orange",
            linewidth=1.6,
            markersize=7,
            label="phase2 (skip-options fallback)",
        )
    ax.set_xscale("log", base=2)
    ax.set_xlabel("step budget B")
    ax.set_ylabel("strict success (n / 100)")
    ax.set_title("Phase 3b: strict-threshold success vs budget — option-aware vs skip-options")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig_dir = Path("docs/figures")
    fig_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(fig_dir / "phase3b_strict_vs_budget.png")
    plt.close(fig)

    # Plot 2: Pareto (strict)
    fig, ax = plt.subplots(figsize=(7, 5), dpi=150)
    if Bs_p3:
        xs = [summary["phase3b"][B]["tokens_per_episode"] for B in Bs_p3]
        ys = [summary["phase3b"][B]["strict"] / 100 for B in Bs_p3]
        ax.plot(xs, ys, "o-", color="tab:green", linewidth=1.6, markersize=8,
                label="phase3b option-aware")
        for B, x, y in zip(Bs_p3, xs, ys):
            ax.annotate(f"B={B}", (x, y), textcoords="offset points", xytext=(5, 4), fontsize=8)
    if Bs_p2:
        xs = [summary["phase2_hard_truncation"][B]["tokens_per_episode"] for B in Bs_p2]
        ys = [summary["phase2_hard_truncation"][B]["strict"] / 100 for B in Bs_p2]
        ax.plot(xs, ys, "s-", color="tab:orange", linewidth=1.6, markersize=7,
                label="phase2 hard_truncation (skip options)")
        for B, x, y in zip(Bs_p2, xs, ys):
            ax.annotate(f"B={B}", (x, y), textcoords="offset points", xytext=(5, -8), fontsize=8)
    ax.set_xscale("log")
    ax.set_xlabel("tokens per episode (mean)")
    ax.set_ylabel("strict success rate")
    ax.set_title("Phase 3b Pareto: strict-threshold cost vs success")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / "phase3b_pareto_strict.png")
    plt.close(fig)

    out_path = base / "phase3b_summary.json"
    out_path.write_text(json.dumps(summary, indent=2, default=str))
    print()
    print(f"wrote {out_path}")
    print(f"wrote {fig_dir}/phase3b_strict_vs_budget.png")
    print(f"wrote {fig_dir}/phase3b_pareto_strict.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
