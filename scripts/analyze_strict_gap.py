"""Phase 3a: diagnose why strict-threshold success is 0-3 / 100 across all conditions.

The Phase 2 fallback policy `forced_commit_action` deliberately *never*
selects options — at a product page with options, it just clicks Buy Now
with the defaults. If a goal requires e.g. `size: xx-large`, the fallback
will mark that attribute as missing and reward < 1.

This script joins:
  1. Per-task goal text + option-detection labels (`runs/phase3_goal_options.json`)
  2. Per-task final reward + commit fallback actions
     (from `runs/phase2_hard_truncation/<UTC>_b<B>/trajectories.jsonl`)

and asks: of the strict-threshold misses, how many are **option-required**
goals where the fallback skipped option selection? If the answer is most
of them, Phase 3b (option-aware policy) is high-value.

Output:
  runs/phase3_strict_gap.json
  runs/phase3_strict_gap_summary.txt

Usage:
  uv run python scripts/analyze_strict_gap.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path


HARD_TRUNCATION_RUNS = {
    1: "20260425T161234Z_b1",
    2: "20260425T160918Z_b2",
    3: "20260425T172622Z_b3",
    4: "20260425T154931Z_b4",
    8: "20260425T152400Z_b8",
    16: "20260425T153822Z_b16",
    32: "20260425T163824Z_b32",
}


def load_goal_options() -> dict[str, dict]:
    path = Path("runs/phase3_goal_options.json")
    payload = json.loads(path.read_text())
    return {str(r["session"]): r for r in payload["per_task"]}


def load_traj(run: Path) -> list[dict]:
    rows: list[dict] = []
    with (run / "trajectories.jsonl").open() as f:
        for line in f:
            rows.append(json.loads(line))
    return rows


def commit_skipped_options(traj: dict) -> bool:
    """Did the deterministic fallback skip option selection on this episode?

    True if any commit_fallback_action is `click[buy now]` directly from a
    product page where options exist (heuristic: any other commit step
    starting with `click[<non-asin>]` indicates fallback navigation, but
    the typical pattern when options are skipped is a direct buy_now).
    """
    actions = traj.get("commit_fallback_actions", [])
    if not actions:
        return False
    # If the *only* fallback action is buy_now and reward < 1, it likely
    # skipped options on a product page.
    if any(a.lower() == "click[buy now]" for a in actions):
        # We don't have the page state here, so we proxy: if reward < 1.0
        # and an option-required goal, we attribute the gap to skipped
        # options.
        return True
    return False


def main() -> int:
    options_by_session = load_goal_options()

    summary: dict = {}
    rows_out: list[dict] = []
    for B, run_name in HARD_TRUNCATION_RUNS.items():
        run = Path("runs/phase2_hard_truncation") / run_name
        if not run.exists():
            continue
        rows = load_traj(run)

        n = len(rows)
        n_strict = sum(1 for r in rows if r.get("done") and r.get("final_reward", 0) >= 1.0)
        n_committed = sum(1 for r in rows if r.get("done"))
        n_strict_miss = n_committed - n_strict

        # Bin the misses by option requirement
        n_miss_option_required = 0
        n_miss_no_options = 0
        partial_credit_misses: list[float] = []
        for r in rows:
            if not r.get("done"):
                continue
            if r.get("final_reward", 0) >= 1.0:
                continue
            sess = str(r.get("session"))
            opt = options_by_session.get(sess, {})
            partial_credit_misses.append(r.get("final_reward", 0))
            if opt.get("has_size") or opt.get("has_color") or opt.get("has_explicit_option"):
                n_miss_option_required += 1
            else:
                n_miss_no_options += 1

        summary[f"B={B}"] = {
            "n_committed": n_committed,
            "n_strict": n_strict,
            "n_strict_miss": n_strict_miss,
            "n_miss_option_required": n_miss_option_required,
            "n_miss_no_options": n_miss_no_options,
            "fraction_misses_option_required": (
                n_miss_option_required / n_strict_miss if n_strict_miss else 0
            ),
            "miss_reward_mean": (
                sum(partial_credit_misses) / len(partial_credit_misses)
                if partial_credit_misses
                else 0
            ),
        }

        rows_out.append(
            {
                "B": B,
                "run": str(run),
                **summary[f"B={B}"],
            }
        )

    out_path = Path("runs/phase3_strict_gap.json")
    out_path.write_text(json.dumps({"per_budget": summary, "rows": rows_out}, indent=2))

    lines = ["Phase 3a: strict-threshold diagnostic — hard_truncation across B"]
    lines.append("")
    lines.append(
        f"{'B':>3}  {'committed':>10}  {'strict':>7}  {'misses':>7}  "
        f"{'opt-req':>8}  {'no-opt':>7}  {'frac-opt':>8}  {'miss-r':>7}"
    )
    for B, run_name in sorted(HARD_TRUNCATION_RUNS.items()):
        s = summary[f"B={B}"]
        lines.append(
            f"{B:>3}  {s['n_committed']:>10}  {s['n_strict']:>7}  {s['n_strict_miss']:>7}  "
            f"{s['n_miss_option_required']:>8}  {s['n_miss_no_options']:>7}  "
            f"{s['fraction_misses_option_required']:>8.2f}  {s['miss_reward_mean']:>7.3f}"
        )
    lines.append("")
    lines.append(
        "Interpretation: 'frac-opt' = of the episodes that committed but "
        "did NOT reach reward=1.0, what fraction had an option-shaped "
        "specification in the goal? If high (>0.9), the strict ceiling "
        "is bounded by the fallback's 'skip options' policy."
    )
    txt = "\n".join(lines)
    txt_path = Path("runs/phase3_strict_gap_summary.txt")
    txt_path.write_text(txt)
    print(txt)
    print()
    print(f"wrote {out_path}")
    print(f"wrote {txt_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
