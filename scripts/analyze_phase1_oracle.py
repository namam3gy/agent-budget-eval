"""Analyze a phase 1 oracle run.

Reads `<run_dir>/sufficiency.jsonl` and (for cohort splits and savings)
the sibling `<run_dir>/trajectories.jsonl`. Writes:

  - summary.json               headline metrics (sufficiency distribution,
                               wasted-iteration distribution, cost-of-pass
                               at the agent vs at the oracle, savings ratio)
  - sufficiency_hist.png       histogram of sufficiency_point per threshold
  - wasted_rate_hist.png       histogram of wasted_iteration_rate per threshold
  - oracle_vs_agent_reward.png per-task scatter of agent reward vs oracle
                               reward at sufficiency_point=0

Usage:
  uv run python scripts/analyze_phase1_oracle.py runs/<some_dir>
  uv run python scripts/analyze_phase1_oracle.py     # picks latest under runs/phase0e_baseline/
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from pathlib import Path
from typing import Optional


THRESHOLDS = ["loose_any_match", "medium_half", "strict_perfect"]


def _safe_mean(values: list[float]) -> float:
    return statistics.fmean(values) if values else float("nan")


def _safe_div(num: float, den: int) -> float:
    return num / den if den > 0 else float("inf")


def _quantiles(values: list[float], qs: list[float]) -> dict[str, float]:
    if not values:
        return {f"q{int(q * 100)}": float("nan") for q in qs}
    sv = sorted(values)
    out: dict[str, float] = {}
    for q in qs:
        idx = q * (len(sv) - 1)
        lo = int(math.floor(idx))
        hi = int(math.ceil(idx))
        out[f"q{int(q * 100)}"] = (
            sv[lo] if lo == hi else sv[lo] + (sv[hi] - sv[lo]) * (idx - lo)
        )
    return out


def load_run(run_dir: Path) -> tuple[list[dict], list[dict], dict]:
    sufficiency_path = run_dir / "sufficiency.jsonl"
    trajectories_path = run_dir / "trajectories.jsonl"
    meta_path = run_dir / "oracle_meta.json"
    suff = [json.loads(l) for l in sufficiency_path.open()]
    trajs = [json.loads(l) for l in trajectories_path.open()] if trajectories_path.exists() else []
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    return suff, trajs, meta


def summarize(suff: list[dict], trajs: list[dict]) -> dict:
    n = len(suff)
    by_idx = {r["task_idx"]: r for r in trajs}
    out: dict = {"n_tasks": n, "thresholds": {}}

    # Per-threshold sufficiency / wasted-rate distribution + cost ratios.
    for thr in THRESHOLDS:
        sps = [r["sufficiency_point"][thr] for r in suff]
        valid = [s for s in sps if s is not None]
        wirs = [r["wasted_iteration_rate"][thr] for r in suff if r["wasted_iteration_rate"][thr] is not None]
        # The "zi-known" cohort: tasks where the oracle's 0-step probe
        # already succeeds — the agent had everything it needed at t=0.
        zi_known = sum(1 for s in sps if s == 0)
        # Agent vs oracle cost at sufficiency point 0 (the canonical
        # "wasted iteration" comparison).
        agent_tokens_for_zi = []
        oracle_tokens_for_zi = []  # approximate: probe[0] consumed ~3 commit steps × ~1 k tokens
        agent_rewards_for_zi = []
        oracle_rewards_for_zi = []
        for s, r in zip(suff, sps):
            if r != 0:
                continue
            if s["task_idx"] not in by_idx:
                continue
            tr = by_idx[s["task_idx"]]
            agent_tokens = tr["total_prompt_tokens"] + tr["total_completion_tokens"]
            agent_tokens_for_zi.append(agent_tokens)
            agent_rewards_for_zi.append(tr["final_reward"])
            probe0 = next(p for p in s["probes"] if p["fork_step"] == 0)
            oracle_rewards_for_zi.append(probe0["final_reward"])
            # Oracle token cost is not measured directly (no LLM); we report
            # the *step count* it took.
            oracle_tokens_for_zi.append(len(probe0["forced_commit_actions"]))
        out["thresholds"][thr] = {
            "n_sufficient": len(valid),
            "n_zi_known_sufficiency_0": zi_known,
            "fraction_zi_known": zi_known / n if n else float("nan"),
            "sufficiency_distribution": {
                "values": valid,
                "mean": _safe_mean([float(v) for v in valid]),
                **_quantiles([float(v) for v in valid], [0.0, 0.25, 0.5, 0.75, 1.0]),
            },
            "wasted_iteration_rate": {
                "values": wirs,
                "mean": _safe_mean(wirs),
                **_quantiles(wirs, [0.0, 0.25, 0.5, 0.75, 1.0]),
            },
            "zi_cohort_agent_vs_oracle": {
                "n": len(agent_tokens_for_zi),
                "agent_mean_tokens": _safe_mean([float(x) for x in agent_tokens_for_zi]),
                "agent_mean_reward": _safe_mean(agent_rewards_for_zi),
                "oracle_mean_action_count": _safe_mean([float(x) for x in oracle_tokens_for_zi]),
                "oracle_mean_reward": _safe_mean(oracle_rewards_for_zi),
            },
        }
    return out


def plot_sufficiency_hist(suff: list[dict], path: Path) -> None:
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(13, 4), dpi=150, sharey=True)
    for ax, thr in zip(axes, THRESHOLDS):
        sps = [r["sufficiency_point"][thr] for r in suff if r["sufficiency_point"][thr] is not None]
        n_unreachable = sum(1 for r in suff if r["sufficiency_point"][thr] is None)
        ax.hist(sps, bins=range(0, 17), edgecolor="black")
        ax.set_xlabel("sufficiency point (steps)")
        ax.set_title(f"{thr}\n({len(sps)} sufficient, {n_unreachable} unreachable)")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("episodes")
    fig.suptitle("Phase 1: where the oracle could have committed", y=1.02)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def plot_wasted_rate_hist(suff: list[dict], path: Path) -> None:
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(13, 4), dpi=150, sharey=True)
    for ax, thr in zip(axes, THRESHOLDS):
        wirs = [r["wasted_iteration_rate"][thr] for r in suff if r["wasted_iteration_rate"][thr] is not None]
        ax.hist(wirs, bins=20, range=(0, 1), edgecolor="black")
        ax.set_xlabel("wasted iteration rate")
        ax.set_title(f"{thr} (n={len(wirs)})")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("episodes")
    fig.suptitle("Phase 1: per-trajectory wasted-iteration rate", y=1.02)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def plot_oracle_vs_agent_reward(suff: list[dict], trajs: list[dict], path: Path) -> None:
    import matplotlib.pyplot as plt

    by_idx = {r["task_idx"]: r for r in trajs}
    xs: list[float] = []   # agent reward
    ys: list[float] = []   # oracle reward at k=0
    for s in suff:
        if s["task_idx"] not in by_idx:
            continue
        probe0 = next((p for p in s["probes"] if p["fork_step"] == 0), None)
        if probe0 is None:
            continue
        xs.append(by_idx[s["task_idx"]]["final_reward"])
        ys.append(probe0["final_reward"])
    fig, ax = plt.subplots(figsize=(6, 5), dpi=150)
    ax.scatter(xs, ys, alpha=0.5, edgecolors="black", linewidths=0.3)
    lo, hi = -0.02, 1.02
    ax.plot([lo, hi], [lo, hi], color="black", linestyle=":", linewidth=1, label="y = x")
    ax.set_xlim(lo, hi); ax.set_ylim(lo, hi)
    ax.set_xlabel("agent's final reward (15-step run)")
    ax.set_ylabel("oracle's reward at k = 0 (3-step shortcut)")
    ax.set_title(f"Phase 1: oracle's 0-step shortcut vs agent's full run (n={len(xs)})")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def latest_run_with_sufficiency(base: Path) -> Optional[Path]:
    if not base.exists():
        return None
    cands = [p for p in base.iterdir() if p.is_dir() and (p / "sufficiency.jsonl").exists()]
    return max(cands, key=lambda p: p.name) if cands else None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "run_dir",
        type=Path,
        nargs="?",
        help="dir with sufficiency.jsonl (default: latest under runs/phase0e_baseline/)",
    )
    args = parser.parse_args()

    run_dir = args.run_dir or latest_run_with_sufficiency(Path("runs/phase0e_baseline"))
    if run_dir is None or not (run_dir / "sufficiency.jsonl").exists():
        print("no oracle run found", file=sys.stderr)
        return 2

    print(f"analyzing {run_dir}")
    suff, trajs, meta = load_run(run_dir)
    summary = summarize(suff, trajs)
    summary["meta"] = meta

    summary_path = run_dir / "oracle_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, default=str))
    print(f"wrote {summary_path}")

    plot_sufficiency_hist(suff, run_dir / "sufficiency_hist.png")
    plot_wasted_rate_hist(suff, run_dir / "wasted_rate_hist.png")
    plot_oracle_vs_agent_reward(suff, trajs, run_dir / "oracle_vs_agent_reward.png")
    print(f"wrote {run_dir / 'sufficiency_hist.png'}")
    print(f"wrote {run_dir / 'wasted_rate_hist.png'}")
    print(f"wrote {run_dir / 'oracle_vs_agent_reward.png'}")

    print()
    print("=== headline ===")
    print(f"n_tasks: {summary['n_tasks']}")
    for thr in THRESHOLDS:
        b = summary["thresholds"][thr]
        print(
            f"  {thr:<18} sufficient={b['n_sufficient']:>3}/{summary['n_tasks']}  "
            f"zi-known(suff=0)={b['n_zi_known_sufficiency_0']:>3} ({b['fraction_zi_known']:.2f})  "
            f"wasted_rate mean={b['wasted_iteration_rate']['mean']:.3f}"
        )
    print()
    z = summary["thresholds"]["loose_any_match"]["zi_cohort_agent_vs_oracle"]
    if z["n"] > 0:
        print(f"zi-known cohort (loose, n={z['n']}):")
        print(f"  agent : {z['agent_mean_tokens']:.0f} mean tokens, reward {z['agent_mean_reward']:.3f}")
        print(f"  oracle: {z['oracle_mean_action_count']:.1f} mean steps, reward {z['oracle_mean_reward']:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
