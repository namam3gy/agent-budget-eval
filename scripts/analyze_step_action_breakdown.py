"""Phase E2 — per-step LLM action stratification at step 1.

For each B in the budget sweep (default condition: vanilla), look at the
agent's action at step 1 (i.e. the *second* env step — step index 0 is the
first action, almost always a search). Classify the step-1 action and
report:

  - distribution of step-1 action types per B (stacked bar chart)
  - mean reward per (action type, B) (line plot)

Action types
------------
- `search`         — `search[...]`
- `click_buy_now`  — `click[buy now]`
- `click_asin`     — `click[<asin-shaped token>]` (ASIN: `b` + 9 alphanum)
- `click_option`   — `click[<other clickable>]` (color/size/fit selectors,
                     non-nav, non-ASIN, non-buy)
- `other`          — couldn't parse, or no step 1 (only 1 step in episode)

We use `_LOWER_ASIN_RE` from `option_aware.py` for the ASIN regex.

Outputs
-------
- `--out-summary` JSON: per (B, action_type) frequency + mean reward.
- `docs/figures/step1_action_breakdown.png`  — stacked bar chart per B.
- `docs/figures/step1_action_reward.png`     — mean reward per action × B.

Usage
-----
  uv run python scripts/analyze_step_action_breakdown.py \
      --runs-dir runs/sweep_phase_c \
      --condition vanilla \
      --out-figures docs/figures \
      --out-summary runs/sweep_phase_c/step1_action_summary.json
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Optional

from agent_budget_eval.option_aware import _LOWER_ASIN_RE


ACTION_TYPES = ["search", "click_buy_now", "click_asin", "click_option", "other"]
ACTION_COLORS = {
    "search": "tab:blue",
    "click_buy_now": "tab:red",
    "click_asin": "tab:green",
    "click_option": "tab:orange",
    "other": "tab:gray",
}

_ACTION_RE = re.compile(r"^\s*(search|click)\s*\[\s*(.+?)\s*\]\s*$", re.IGNORECASE | re.DOTALL)


def classify_action(action: str) -> str:
    if not action:
        return "other"
    m = _ACTION_RE.match(action)
    if not m:
        return "other"
    verb = m.group(1).lower()
    inner = m.group(2).strip().lower()
    if verb == "search":
        return "search"
    # verb == click
    if inner == "buy now":
        return "click_buy_now"
    if _LOWER_ASIN_RE.match(inner):
        return "click_asin"
    return "click_option"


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


def discover_budgets_for_condition(runs_dir: Path, condition: str) -> list[int]:
    cond_dir = runs_dir / condition
    bs: set[int] = set()
    if not cond_dir.is_dir():
        return []
    for cell_dir in cond_dir.iterdir():
        if cell_dir.is_dir() and cell_dir.name.startswith("b"):
            try:
                bs.add(int(cell_dir.name[1:]))
            except ValueError:
                continue
    return sorted(bs)


def stratify_step1(rows: list[dict]) -> dict:
    """Returns dict: action_type -> {n: int, rewards: list[float]} (skipping
    sessions with len(steps) < 2)."""
    out: dict[str, dict] = {at: {"n": 0, "rewards": []} for at in ACTION_TYPES}
    n_skipped = 0
    for r in rows:
        steps = r.get("steps") or []
        if len(steps) < 2:
            n_skipped += 1
            continue
        action = (steps[1].get("action") or "").strip()
        kind = classify_action(action)
        out[kind]["n"] += 1
        out[kind]["rewards"].append(float(r.get("final_reward", 0.0)))
    out["__skipped__"] = {"n": n_skipped}
    return out


def _stacked_bar_plot(per_b: list[dict], out_path: Path, condition: str) -> None:
    import matplotlib.pyplot as plt

    rows = [r for r in per_b if r["n_classified"] > 0]
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    if not rows:
        ax.text(0.5, 0.5, "no data", ha="center", va="center", transform=ax.transAxes)
        ax.set_axis_off()
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return
    rows.sort(key=lambda r: r["budget"])
    xs = [r["budget"] for r in rows]
    bar_x = list(range(len(xs)))
    bottoms = [0.0] * len(xs)
    for at in ACTION_TYPES:
        fracs = [
            (r["counts"][at] / r["n_classified"]) * 100.0 for r in rows
        ]
        ax.bar(
            bar_x, fracs, bottom=bottoms, color=ACTION_COLORS[at], alpha=0.85, label=at,
        )
        bottoms = [b + f for b, f in zip(bottoms, fracs)]
    ax.set_xticks(bar_x)
    ax.set_xticklabels([f"B={b}" for b in xs])
    ax.set_ylabel("fraction of step-1 actions (%)")
    ax.set_title(f"Step-1 action distribution per budget ({condition})")
    ax.legend(loc="upper right", fontsize=8)
    ax.set_ylim(0, 105)
    ax.grid(alpha=0.3, axis="y")
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def _reward_line_plot(per_b: list[dict], out_path: Path, condition: str) -> None:
    import matplotlib.pyplot as plt

    rows = [r for r in per_b if r["n_classified"] > 0]
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=150)
    if not rows:
        ax.text(0.5, 0.5, "no data", ha="center", va="center", transform=ax.transAxes)
        ax.set_axis_off()
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return
    rows.sort(key=lambda r: r["budget"])
    xs = [r["budget"] for r in rows]
    for at in ACTION_TYPES:
        ys: list[float] = []
        for r in rows:
            mr = r["mean_reward_by_type"].get(at)
            ys.append(mr if mr is not None else float("nan"))
        if all(math.isnan(y) for y in ys):
            continue
        ax.plot(xs, ys, "-o", color=ACTION_COLORS[at], alpha=0.85, label=at)
    ax.set_xlabel("env-step budget B")
    ax.set_ylabel("mean final reward")
    ax.set_title(f"Step-1 action mean reward per budget ({condition})")
    ax.grid(alpha=0.3)
    ax.set_ylim(-0.05, 1.05)
    ax.legend(fontsize=8)
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs-dir", type=Path, default=Path("runs/sweep_phase_c"))
    parser.add_argument("--condition", default="vanilla")
    parser.add_argument("--out-figures", type=Path, default=Path("docs/figures"))
    parser.add_argument(
        "--out-summary",
        type=Path,
        default=Path("runs/sweep_phase_c/step1_action_summary.json"),
    )
    args = parser.parse_args()

    args.out_figures.mkdir(parents=True, exist_ok=True)
    args.out_summary.parent.mkdir(parents=True, exist_ok=True)

    budgets = discover_budgets_for_condition(args.runs_dir, args.condition)
    if not budgets:
        print(
            f"no cells under {args.runs_dir / args.condition}", file=sys.stderr
        )
        return 2

    per_b: list[dict] = []
    for B in budgets:
        cell_dir = args.runs_dir / args.condition / f"b{B}"
        utc, rows = _load_rows(cell_dir)
        if utc is None:
            print(f"warn: missing {args.condition}/b{B}")
            continue
        strat = stratify_step1(rows)
        n_classified = sum(strat[at]["n"] for at in ACTION_TYPES)
        counts = {at: strat[at]["n"] for at in ACTION_TYPES}
        mean_reward_by_type = {
            at: _safe_mean(strat[at]["rewards"]) for at in ACTION_TYPES if strat[at]["rewards"]
        }
        per_b.append(
            {
                "budget": B,
                "n_total_sessions": len(rows),
                "n_classified": n_classified,
                "n_skipped_short_episode": strat["__skipped__"]["n"],
                "counts": counts,
                "mean_reward_by_type": mean_reward_by_type,
                "utc_dir": str(utc),
            }
        )
        cdesc = " ".join(f"{at}={counts[at]}" for at in ACTION_TYPES)
        print(f"  B={B:>2}  n_classified={n_classified:>3}  {cdesc}")

    summary_payload = {
        "runs_dir": str(args.runs_dir),
        "condition": args.condition,
        "per_budget": per_b,
    }
    args.out_summary.write_text(json.dumps(summary_payload, indent=2, default=str))
    print(f"\nwrote {args.out_summary}")

    breakdown_path = args.out_figures / "step1_action_breakdown.png"
    reward_path = args.out_figures / "step1_action_reward.png"
    _stacked_bar_plot(per_b, breakdown_path, args.condition)
    _reward_line_plot(per_b, reward_path, args.condition)
    print(f"wrote {breakdown_path}")
    print(f"wrote {reward_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
