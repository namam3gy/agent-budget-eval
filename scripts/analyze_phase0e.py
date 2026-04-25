"""Analyze a phase 0e vanilla baseline run.

Inputs: a single run directory containing `trajectories.jsonl` + `meta.json`.
Outputs (written into the same run dir):
  - summary.json          — headline metrics (success rates, cost-of-pass, etc.)
  - reward_hist.png       — final-reward histogram
  - steps_hist.png        — step-count histogram
  - tokens_vs_reward.png  — per-episode tokens vs final reward scatter

Headline number: **cost-of-pass** (Wang et al., 2508.02694) =
total tokens spent across all episodes / number of episodes that succeeded
at a given reward threshold.

Three reward thresholds are reported because WebShop's continuous reward
admits multiple notions of "success":
  - reward > 0      — any attribute matched at all (loose)
  - reward >= 0.5   — at least half of the goal attributes matched (medium)
  - reward == 1.0   — perfect match (strict)

Usage:
  uv run python scripts/analyze_phase0e.py runs/phase0e_baseline/<UTC>
  uv run python scripts/analyze_phase0e.py            # picks the latest run
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from pathlib import Path
from typing import Optional


REWARD_THRESHOLDS = [
    ("loose_any_match", lambda r, done: done and r > 0),
    ("medium_half", lambda r, done: done and r >= 0.5),
    ("strict_perfect", lambda r, done: done and r >= 1.0),
]


def _quantiles(values: list[float], qs: list[float]) -> dict[str, float]:
    if not values:
        return {f"q{int(q * 100)}": float("nan") for q in qs}
    sv = sorted(values)
    out: dict[str, float] = {}
    for q in qs:
        # linear interpolation
        idx = q * (len(sv) - 1)
        lo = int(math.floor(idx))
        hi = int(math.ceil(idx))
        out[f"q{int(q * 100)}"] = (
            sv[lo] if lo == hi else sv[lo] + (sv[hi] - sv[lo]) * (idx - lo)
        )
    return out


def _safe_mean(values: list[float]) -> float:
    return statistics.fmean(values) if values else float("nan")


def _safe_div(num: float, den: int) -> float:
    return num / den if den > 0 else float("inf")


def load_run(run_dir: Path) -> tuple[list[dict], dict]:
    traj_path = run_dir / "trajectories.jsonl"
    meta_path = run_dir / "meta.json"
    rows: list[dict] = []
    with traj_path.open() as f:
        for line in f:
            rows.append(json.loads(line))
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    return rows, meta


def summarize(rows: list[dict]) -> dict:
    n = len(rows)
    n_done = sum(1 for r in rows if r["done"])
    rewards = [r["final_reward"] for r in rows]
    steps = [r["n_steps"] for r in rows]
    prompt_t = [r["total_prompt_tokens"] for r in rows]
    comp_t = [r["total_completion_tokens"] for r in rows]
    total_t = [p + c for p, c in zip(prompt_t, comp_t)]

    parse_failed_steps = sum(
        sum(1 for s in r["steps"] if s.get("parse_failed")) for r in rows
    )
    total_steps = sum(steps)

    cost_of_pass: dict[str, float] = {}
    n_success: dict[str, int] = {}
    for name, pred in REWARD_THRESHOLDS:
        successes = sum(1 for r in rows if pred(r["final_reward"], r["done"]))
        n_success[name] = successes
        cost_of_pass[name] = _safe_div(sum(total_t), successes)

    return {
        "n_tasks": n,
        "n_done": n_done,
        "done_rate": n_done / n if n else float("nan"),
        "n_success": n_success,
        "success_rate": {k: v / n if n else float("nan") for k, v in n_success.items()},
        "cost_of_pass_total_tokens_per_success": cost_of_pass,
        "reward": {
            "mean": _safe_mean(rewards),
            **_quantiles(rewards, [0.0, 0.25, 0.5, 0.75, 1.0]),
        },
        "steps": {
            "mean": _safe_mean([float(s) for s in steps]),
            **_quantiles([float(s) for s in steps], [0.0, 0.25, 0.5, 0.75, 1.0]),
            "total": total_steps,
        },
        "tokens": {
            "prompt_per_episode_mean": _safe_mean([float(p) for p in prompt_t]),
            "completion_per_episode_mean": _safe_mean([float(c) for c in comp_t]),
            "total_prompt": sum(prompt_t),
            "total_completion": sum(comp_t),
            "total": sum(total_t),
            "prompt_per_step_mean": _safe_div(sum(prompt_t), total_steps),
            "completion_per_step_mean": _safe_div(sum(comp_t), total_steps),
        },
        "parse_failed_steps": parse_failed_steps,
        "parse_failed_rate": parse_failed_steps / total_steps if total_steps else 0.0,
    }


def plot_reward_hist(rows: list[dict], path: Path) -> None:
    import matplotlib.pyplot as plt

    rewards = [r["final_reward"] for r in rows]
    fig, ax = plt.subplots(figsize=(6, 4), dpi=150)
    ax.hist(rewards, bins=20, range=(0, 1), edgecolor="black")
    ax.set_xlabel("final reward")
    ax.set_ylabel("episodes")
    ax.set_title(f"Phase 0e: vanilla baseline reward distribution (n={len(rewards)})")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_steps_hist(rows: list[dict], path: Path) -> None:
    import matplotlib.pyplot as plt

    steps = [r["n_steps"] for r in rows]
    done_steps = [r["n_steps"] for r in rows if r["done"]]
    fig, ax = plt.subplots(figsize=(6, 4), dpi=150)
    if steps:
        ax.hist(steps, bins=range(0, max(steps) + 2), edgecolor="black", alpha=0.6, label="all")
    if done_steps:
        ax.hist(done_steps, bins=range(0, max(steps) + 2), edgecolor="black", alpha=0.6, label="done=True")
    ax.set_xlabel("steps in episode")
    ax.set_ylabel("episodes")
    ax.set_title(f"Phase 0e: steps per episode (n={len(rows)})")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_tokens_vs_reward(rows: list[dict], path: Path) -> None:
    import matplotlib.pyplot as plt

    xs = [r["total_prompt_tokens"] + r["total_completion_tokens"] for r in rows]
    ys = [r["final_reward"] for r in rows]
    colors = ["tab:green" if r["done"] else "tab:red" for r in rows]
    fig, ax = plt.subplots(figsize=(6, 4), dpi=150)
    ax.scatter(xs, ys, c=colors, alpha=0.6, edgecolors="black", linewidths=0.3)
    ax.set_xlabel("total tokens (prompt + completion) per episode")
    ax.set_ylabel("final reward")
    ax.set_title("Phase 0e: per-episode tokens vs reward (green=done, red=truncated)")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def latest_run(base: Path) -> Optional[Path]:
    if not base.exists():
        return None
    candidates = [p for p in base.iterdir() if p.is_dir() and (p / "trajectories.jsonl").exists()]
    return max(candidates, key=lambda p: p.name) if candidates else None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "run_dir",
        type=Path,
        nargs="?",
        help="run directory (default: latest under runs/phase0e_baseline/)",
    )
    args = parser.parse_args()

    run_dir = args.run_dir or latest_run(Path("runs/phase0e_baseline"))
    if run_dir is None or not (run_dir / "trajectories.jsonl").exists():
        print("no run found", file=sys.stderr)
        return 2

    print(f"analyzing {run_dir}")
    rows, meta = load_run(run_dir)
    summary = summarize(rows)
    summary["meta"] = meta

    summary_path = run_dir / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, default=str))
    print(f"wrote {summary_path}")

    plot_reward_hist(rows, run_dir / "reward_hist.png")
    plot_steps_hist(rows, run_dir / "steps_hist.png")
    plot_tokens_vs_reward(rows, run_dir / "tokens_vs_reward.png")
    print(f"wrote {run_dir / 'reward_hist.png'}")
    print(f"wrote {run_dir / 'steps_hist.png'}")
    print(f"wrote {run_dir / 'tokens_vs_reward.png'}")

    print()
    print("=== headline ===")
    print(f"n_tasks: {summary['n_tasks']}")
    print(f"done rate: {summary['done_rate']:.3f}")
    for name, _ in REWARD_THRESHOLDS:
        print(
            f"  success ({name}): {summary['n_success'][name]} / {summary['n_tasks']} "
            f"= {summary['success_rate'][name]:.3f}, "
            f"cost-of-pass = {summary['cost_of_pass_total_tokens_per_success'][name]:.1f} tokens"
        )
    print(f"mean reward: {summary['reward']['mean']:.3f}")
    print(f"mean steps:  {summary['steps']['mean']:.2f}")
    print(
        f"tokens: prompt={summary['tokens']['total_prompt']}, "
        f"completion={summary['tokens']['total_completion']}, "
        f"prompt/ep={summary['tokens']['prompt_per_episode_mean']:.0f}"
    )
    print(f"parse-failed step rate: {summary['parse_failed_rate']:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
