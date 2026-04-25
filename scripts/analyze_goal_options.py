"""Phase 3 prep: count how many of the 100 goals require non-default options.

Strict-threshold success (reward = 1.0) is bounded by goal distribution: a
goal that doesn't specify any options can be solved by the deterministic
fallback (which never selects options). A goal that specifies size, color,
or another option must be matched on the option page for reward = 1.0.

The static analysis: scan each goal text for option-shaped tokens (size,
color, fit type, price specifications). If a goal mentions any, mark it
as `option_required`.

Output:
  runs/phase3_goal_options.json — per-session option requirement
  runs/phase3_goal_options_summary.txt — counts + headline

Usage:
  uv run python scripts/analyze_goal_options.py
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path


# Heuristic option-detection regexes. Goals usually look like:
# "Find me [adjectives] [product type] [color: X], [size: Y], [price: < N]"
# We scan for typical option-like specifications.
SIZE_RE = re.compile(
    r"\b(size|fit|fit type|sizes?|x-small|x-large|xx-large|xxx-large|small|medium|large|"
    r"\d+(\.\d)?(in|inch|cm|mm|ft|x\d+(\.\d)?))\b",
    re.IGNORECASE,
)
COLOR_RE = re.compile(
    r"\b(color|colour|colored|coloured|black|white|red|blue|green|yellow|brown|grey|gray|"
    r"orange|pink|purple|silver|gold|navy|teal|maroon|beige)\b",
    re.IGNORECASE,
)
PRICE_RE = re.compile(r"price\s*(?::|<|less than|under)\s*\$?\d+", re.IGNORECASE)
EXPLICIT_OPT_RE = re.compile(r"\b(option|version|style|model)\s*:\s*\w+", re.IGNORECASE)


def goal_text_from(observation: str) -> str:
    """Extract the goal text from the WebShop initial observation."""
    m = re.search(r"Instruction:\s*\[SEP\]\s*(.+?)\s*\[SEP\]", observation, re.DOTALL)
    return m.group(1) if m else observation


def detect_options(goal: str) -> dict:
    return {
        "has_size": bool(SIZE_RE.search(goal)),
        "has_color": bool(COLOR_RE.search(goal)),
        "has_price": bool(PRICE_RE.search(goal)),
        "has_explicit_option": bool(EXPLICIT_OPT_RE.search(goal)),
    }


def main() -> int:
    # Use the deterministic 0e baseline (sessions 0-99) so this aligns with
    # Phase 1 / Phase 2 cohort labels.
    traj_path = Path("runs/phase0e_baseline/20260425T141316Z/trajectories.jsonl")
    if not traj_path.exists():
        print(f"missing: {traj_path}", file=sys.stderr)
        return 2

    rows = []
    with traj_path.open() as f:
        for line in f:
            rows.append(json.loads(line))

    out: list[dict] = []
    for r in rows:
        goal = goal_text_from(r["initial_observation"])
        opts = detect_options(goal)
        opts.update(
            {
                "session": r.get("session"),
                "task_idx": r["task_idx"],
                "goal": goal,
            }
        )
        out.append(opts)

    n = len(out)
    n_size = sum(1 for r in out if r["has_size"])
    n_color = sum(1 for r in out if r["has_color"])
    n_price = sum(1 for r in out if r["has_price"])
    n_any_option = sum(
        1 for r in out if r["has_size"] or r["has_color"] or r["has_explicit_option"]
    )

    summary = {
        "n": n,
        "n_with_size_token": n_size,
        "n_with_color_token": n_color,
        "n_with_price_token": n_price,
        "n_with_any_non_price_option": n_any_option,
        "fraction_option_required": n_any_option / n if n else 0,
    }

    out_path = Path("runs/phase3_goal_options.json")
    out_path.write_text(json.dumps({"summary": summary, "per_task": out}, indent=2))

    # Pretty print
    lines = [
        "Phase 3 prep: per-goal option requirement",
        f"n_tasks: {n}",
        f"n_with_size_token: {n_size}",
        f"n_with_color_token: {n_color}",
        f"n_with_price_token: {n_price}",
        f"n_with_any_non_price_option: {n_any_option} ({n_any_option/n:.0%})",
        "",
        "Sample 'option-required' goals:",
    ]
    for r in out[:5]:
        if r["has_size"] or r["has_color"] or r["has_explicit_option"]:
            lines.append(f"  task {r['task_idx']}: {r['goal'][:120]}")
    lines.append("")
    lines.append("Sample 'option-free' goals:")
    for r in out[:20]:
        if not (r["has_size"] or r["has_color"] or r["has_explicit_option"]):
            lines.append(f"  task {r['task_idx']}: {r['goal'][:120]}")

    txt = "\n".join(lines)
    txt_path = Path("runs/phase3_goal_options_summary.txt")
    txt_path.write_text(txt)
    print(txt)
    print()
    print(f"wrote {out_path}")
    print(f"wrote {txt_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
