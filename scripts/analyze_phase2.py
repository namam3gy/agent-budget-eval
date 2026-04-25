"""Phase 2 analysis: Pareto curve + budget sweep summaries.

Reads every `runs/phase2_<condition>/<UTC>_b<B>/trajectories.jsonl`, computes
the same headline metrics as `analyze_phase0e.py` per (condition, B), and
emits the comparison artifacts:

  docs/figures/phase2_pareto.png          (cost-of-pass vs success rate)
  docs/figures/phase2_reward_vs_budget.png
  docs/figures/phase2_donerate_vs_budget.png
  docs/figures/phase2_tokens_vs_budget.png
  runs/phase2_summary.json                (machine-readable rollup)

Usage:
  uv run python scripts/analyze_phase2.py
"""
from __future__ import annotations

import json
import math
import re
import statistics
import sys
from pathlib import Path
from typing import Optional


REWARD_THRESHOLDS = [
    ("loose_any_match", lambda r, done: done and r > 0),
    ("medium_half", lambda r, done: done and r >= 0.5),
    ("strict_perfect", lambda r, done: done and r >= 1.0),
]


_RUN_RE = re.compile(r".*_b(\d+)$")


def _safe_div(num: float, den: int) -> float:
    return num / den if den > 0 else float("inf")


def _safe_mean(values: list[float]) -> float:
    return statistics.fmean(values) if values else float("nan")


def load_run(run_dir: Path) -> tuple[list[dict], dict]:
    rows: list[dict] = []
    with (run_dir / "trajectories.jsonl").open() as f:
        for line in f:
            rows.append(json.loads(line))
    meta = json.loads((run_dir / "meta.json").read_text())
    return rows, meta


def summarize(rows: list[dict], meta: dict) -> dict:
    n = len(rows)
    n_done = sum(1 for r in rows if r["done"])
    rewards = [r["final_reward"] for r in rows]
    agent_steps = [r["n_steps"] for r in rows]
    commit_steps = [r.get("n_commit_fallback_steps", 0) for r in rows]
    prompt_t = [r["total_prompt_tokens"] for r in rows]
    comp_t = [r["total_completion_tokens"] for r in rows]
    total_t = [p + c for p, c in zip(prompt_t, comp_t)]

    cost_of_pass: dict[str, float] = {}
    n_success: dict[str, int] = {}
    for name, pred in REWARD_THRESHOLDS:
        successes = sum(1 for r in rows if pred(r["final_reward"], r["done"]))
        n_success[name] = successes
        cost_of_pass[name] = _safe_div(sum(total_t), successes)

    # Fraction of episodes whose terminating buy_now came from the deterministic
    # commit fallback (= agent never clicked buy_now itself).
    n_with_commit_fallback = sum(1 for r in rows if r.get("commit_fallback_done"))

    return {
        "n_tasks": n,
        "n_done": n_done,
        "done_rate": n_done / n if n else float("nan"),
        "n_with_commit_fallback": n_with_commit_fallback,
        "fallback_rate": n_with_commit_fallback / n if n else float("nan"),
        "n_success": n_success,
        "success_rate": {k: v / n if n else float("nan") for k, v in n_success.items()},
        "cost_of_pass_total_tokens_per_success": cost_of_pass,
        "reward": {
            "mean": _safe_mean(rewards),
            "median": statistics.median(rewards) if rewards else float("nan"),
        },
        "agent_steps": {"mean": _safe_mean([float(s) for s in agent_steps])},
        "commit_steps": {"mean": _safe_mean([float(s) for s in commit_steps])},
        "tokens": {
            "prompt_per_episode_mean": _safe_mean([float(p) for p in prompt_t]),
            "completion_per_episode_mean": _safe_mean([float(c) for c in comp_t]),
            "total_prompt": sum(prompt_t),
            "total_completion": sum(comp_t),
            "total": sum(total_t),
        },
        "meta": {k: meta.get(k) for k in ("condition", "budget", "n_tasks", "model")},
    }


def discover_runs(base: Path = Path("runs")) -> dict[tuple[str, int], Path]:
    """Return {(condition, B): latest_run_dir}."""
    out: dict[tuple[str, int], Path] = {}
    for cond_dir in base.glob("phase2_*"):
        if not cond_dir.is_dir():
            continue
        condition = cond_dir.name.removeprefix("phase2_")
        for run in cond_dir.iterdir():
            if not run.is_dir():
                continue
            m = _RUN_RE.match(run.name)
            if not m:
                continue
            B = int(m.group(1))
            traj = run / "trajectories.jsonl"
            if not traj.exists():
                continue
            key = (condition, B)
            # If multiple runs at the same B, keep the latest (lex-sorted name).
            if key not in out or run.name > out[key].name:
                out[key] = run
    return out


def pivot_by_condition(
    summaries: dict[tuple[str, int], dict],
) -> dict[str, dict[int, dict]]:
    out: dict[str, dict[int, dict]] = {}
    for (cond, B), s in summaries.items():
        out.setdefault(cond, {})[B] = s
    return out


def plot_pareto(by_cond: dict[str, dict[int, dict]], out_path: Path, threshold: str) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7, 5), dpi=150)
    markers = {"budget_prompt": "o", "hard_truncation": "s"}
    colors = {"budget_prompt": "tab:blue", "hard_truncation": "tab:orange"}
    for cond, by_b in sorted(by_cond.items()):
        Bs = sorted(by_b.keys())
        xs = []
        ys = []
        for B in Bs:
            s = by_b[B]
            tokens_per_ep = s["tokens"]["total"] / max(1, s["n_tasks"])
            success_rate = s["success_rate"][threshold]
            xs.append(tokens_per_ep)
            ys.append(success_rate)
        ax.plot(
            xs,
            ys,
            marker=markers.get(cond, "x"),
            color=colors.get(cond, "tab:gray"),
            label=cond,
            linewidth=1.6,
            markersize=7,
        )
        for B, x, y in zip(Bs, xs, ys):
            ax.annotate(f"B={B}", (x, y), textcoords="offset points", xytext=(5, 4), fontsize=8)
    ax.set_xscale("log")
    ax.set_xlabel("tokens per episode (mean)")
    ax.set_ylabel(f"success rate ({threshold})")
    ax.set_title(f"Phase 2 Pareto: cost vs success ({threshold})")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def plot_metric_vs_budget(
    by_cond: dict[str, dict[int, dict]],
    metric_fn,
    ylabel: str,
    title: str,
    out_path: Path,
    log_x: bool = True,
) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7, 4.5), dpi=150)
    markers = {"budget_prompt": "o", "hard_truncation": "s"}
    colors = {"budget_prompt": "tab:blue", "hard_truncation": "tab:orange"}
    for cond, by_b in sorted(by_cond.items()):
        Bs = sorted(by_b.keys())
        xs = Bs
        ys = [metric_fn(by_b[B]) for B in Bs]
        ax.plot(
            xs,
            ys,
            marker=markers.get(cond, "x"),
            color=colors.get(cond, "tab:gray"),
            label=cond,
            linewidth=1.6,
            markersize=7,
        )
    if log_x:
        ax.set_xscale("log", base=2)
    ax.set_xlabel("step budget B")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def main() -> int:
    base = Path("runs")
    runs = discover_runs(base)
    if not runs:
        print("no Phase 2 runs found", file=sys.stderr)
        return 2

    summaries: dict[tuple[str, int], dict] = {}
    for key, run in sorted(runs.items()):
        rows, meta = load_run(run)
        s = summarize(rows, meta)
        s["run_dir"] = str(run)
        summaries[key] = s
        print(
            f"{key[0]:>16}  B={key[1]:>2}  n={s['n_tasks']}  "
            f"done={s['done_rate']:.2f}  "
            f"loose_succ={s['success_rate']['loose_any_match']:.2f}  "
            f"med_succ={s['success_rate']['medium_half']:.2f}  "
            f"reward={s['reward']['mean']:.3f}  "
            f"tokens/ep={s['tokens']['total']/max(1, s['n_tasks']):.0f}  "
            f"cop_loose={s['cost_of_pass_total_tokens_per_success']['loose_any_match']:.0f}"
        )

    fig_dir = Path("docs/figures")
    fig_dir.mkdir(parents=True, exist_ok=True)
    by_cond = pivot_by_condition(summaries)

    plot_pareto(by_cond, fig_dir / "phase2_pareto.png", "loose_any_match")
    plot_pareto(by_cond, fig_dir / "phase2_pareto_medium.png", "medium_half")
    plot_metric_vs_budget(
        by_cond,
        lambda s: s["reward"]["mean"],
        "mean final reward",
        "Phase 2: mean reward vs budget",
        fig_dir / "phase2_reward_vs_budget.png",
    )
    plot_metric_vs_budget(
        by_cond,
        lambda s: s["done_rate"],
        "done rate (any reward)",
        "Phase 2: done rate vs budget",
        fig_dir / "phase2_donerate_vs_budget.png",
    )
    plot_metric_vs_budget(
        by_cond,
        lambda s: s["tokens"]["total"] / max(1, s["n_tasks"]),
        "tokens per episode (mean)",
        "Phase 2: token cost vs budget",
        fig_dir / "phase2_tokens_vs_budget.png",
    )
    plot_metric_vs_budget(
        by_cond,
        lambda s: s["fallback_rate"],
        "fraction of episodes that needed forced commit",
        "Phase 2: fallback usage vs budget",
        fig_dir / "phase2_fallback_vs_budget.png",
    )

    summary_payload = {
        "summaries": {f"{c}__b{b}": v for (c, b), v in summaries.items()},
    }
    out_path = base / "phase2_summary.json"
    out_path.write_text(json.dumps(summary_payload, indent=2, default=str))
    print()
    print(f"wrote {out_path}")
    print(f"wrote {fig_dir}/phase2_pareto.png + 4 supporting plots")
    return 0


if __name__ == "__main__":
    sys.exit(main())
