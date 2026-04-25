"""Phase 2 cohort split: does the budget effect differ by zi-known status?

Reads Phase 1 oracle's `sufficiency.jsonl` to label each session as
`zi-known` (loose-threshold sufficiency_point == 0) or `zi-unknown`. Joins
this label onto each Phase 2 sweep run and reports per-cohort metrics.

This is the heritage prediction ⑪ ("budget hurts easy / saves hard") test:
- zi-known cohort = "easy" goals (oracle wins from step 0).
- zi-unknown cohort = "hard" goals.
- Predicts: budget_prompt at low B should hurt zi-known mean reward
  (premature commit on a worse product) and save zi-unknown mean reward
  (forced commit before option-loop gets stuck).

Output:
  docs/figures/phase2_cohort_reward_vs_budget.png
  docs/figures/phase2_cohort_succrate_vs_budget.png
  runs/phase2_cohort_summary.json

Usage:
  uv run python scripts/analyze_phase2_cohorts.py
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path
from typing import Optional


_RUN_RE = re.compile(r".*_b(\d+)$")


def load_zi_known_set(
    sufficiency_path: Path, threshold: str = "loose_any_match"
) -> set[str]:
    """Return the set of session IDs with sufficiency_point[threshold] == 0."""
    out: set[str] = set()
    with sufficiency_path.open() as f:
        for line in f:
            r = json.loads(line)
            sp = r.get("sufficiency_point", {}).get(threshold)
            if sp == 0:
                out.add(str(r["session"]))
    return out


def load_traj(run: Path) -> list[dict]:
    rows: list[dict] = []
    with (run / "trajectories.jsonl").open() as f:
        for line in f:
            rows.append(json.loads(line))
    return rows


def discover_runs(base: Path = Path("runs")) -> dict[tuple[str, int], Path]:
    out: dict[tuple[str, int], Path] = {}
    for cond_dir in base.glob("phase2_*"):
        if not cond_dir.is_dir() or cond_dir.name == "phase2_image_blind":
            continue
        condition = cond_dir.name.removeprefix("phase2_")
        for run in cond_dir.iterdir():
            m = _RUN_RE.match(run.name)
            if not m:
                continue
            B = int(m.group(1))
            if not (run / "trajectories.jsonl").exists():
                continue
            key = (condition, B)
            if key not in out or run.name > out[key].name:
                out[key] = run
    return out


def split_cohort(rows: list[dict], zi_known_sessions: set[str]) -> dict[str, list[dict]]:
    known: list[dict] = []
    unknown: list[dict] = []
    for r in rows:
        s = str(r.get("session"))
        (known if s in zi_known_sessions else unknown).append(r)
    return {"zi_known": known, "zi_unknown": unknown}


def cohort_metrics(rows: list[dict]) -> dict:
    if not rows:
        return {
            "n": 0,
            "mean_reward": float("nan"),
            "done_rate": float("nan"),
            "loose_success_rate": float("nan"),
            "medium_success_rate": float("nan"),
            "tokens_per_episode_mean": float("nan"),
            "fallback_rate": float("nan"),
        }
    rewards = [r["final_reward"] for r in rows]
    return {
        "n": len(rows),
        "mean_reward": statistics.fmean(rewards),
        "done_rate": sum(1 for r in rows if r["done"]) / len(rows),
        "loose_success_rate": sum(1 for r in rows if r["done"] and r["final_reward"] > 0)
        / len(rows),
        "medium_success_rate": sum(
            1 for r in rows if r["done"] and r["final_reward"] >= 0.5
        )
        / len(rows),
        "tokens_per_episode_mean": statistics.fmean(
            r["total_prompt_tokens"] + r["total_completion_tokens"] for r in rows
        ),
        "fallback_rate": sum(1 for r in rows if r.get("commit_fallback_done"))
        / len(rows),
    }


def plot_cohort_metric(
    summaries: dict,
    metric: str,
    ylabel: str,
    title: str,
    out_path: Path,
) -> None:
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), dpi=150, sharey=True)
    cohort_names = ["zi_known", "zi_unknown"]
    for ax, cohort in zip(axes, cohort_names):
        for cond in sorted({c for (c, _b) in summaries.keys()}):
            Bs = sorted({b for (c, b) in summaries.keys() if c == cond})
            ys = [summaries[(cond, B)][cohort][metric] for B in Bs]
            ax.plot(Bs, ys, marker="o", label=cond)
        ax.set_xscale("log", base=2)
        ax.set_xlabel("step budget B")
        ax.set_ylabel(ylabel)
        ax.set_title(f"{title} — {cohort}")
        ax.grid(alpha=0.3)
        ax.legend()
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def main() -> int:
    suff_path = Path("runs/phase0e_baseline/20260425T141316Z/sufficiency.jsonl")
    if not suff_path.exists():
        print(f"sufficiency labels missing: {suff_path}", file=sys.stderr)
        return 2

    zi_known = load_zi_known_set(suff_path, "loose_any_match")
    print(f"zi-known sessions (loose): {len(zi_known)}")

    runs = discover_runs(Path("runs"))
    if not runs:
        print("no Phase 2 runs found", file=sys.stderr)
        return 2

    summaries: dict[tuple[str, int], dict] = {}
    for key, run_dir in sorted(runs.items()):
        rows = load_traj(run_dir)
        cohorts = split_cohort(rows, zi_known)
        summaries[key] = {
            "zi_known": cohort_metrics(cohorts["zi_known"]),
            "zi_unknown": cohort_metrics(cohorts["zi_unknown"]),
            "run_dir": str(run_dir),
        }
        zk = summaries[key]["zi_known"]
        zu = summaries[key]["zi_unknown"]
        print(
            f"{key[0]:>16}  B={key[1]:>2}  "
            f"zi-known(n={zk['n']}): r={zk['mean_reward']:.3f} loose_succ={zk['loose_success_rate']:.2f}  "
            f"zi-unknown(n={zu['n']}): r={zu['mean_reward']:.3f} loose_succ={zu['loose_success_rate']:.2f}"
        )

    fig_dir = Path("docs/figures")
    fig_dir.mkdir(parents=True, exist_ok=True)

    plot_cohort_metric(
        summaries,
        "mean_reward",
        "mean final reward",
        "Phase 2: cohort × budget",
        fig_dir / "phase2_cohort_reward_vs_budget.png",
    )
    plot_cohort_metric(
        summaries,
        "loose_success_rate",
        "loose success rate",
        "Phase 2: cohort × budget",
        fig_dir / "phase2_cohort_succrate_vs_budget.png",
    )

    out_path = Path("runs/phase2_cohort_summary.json")
    payload = {f"{c}__b{b}": v for (c, b), v in summaries.items()}
    payload["zi_known_count"] = len(zi_known)
    out_path.write_text(json.dumps(payload, indent=2, default=str))
    print()
    print(f"wrote {out_path}")
    print(f"wrote {fig_dir}/phase2_cohort_reward_vs_budget.png + 1 sibling")
    return 0


if __name__ == "__main__":
    sys.exit(main())
