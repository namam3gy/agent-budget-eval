"""Phase F1 — lightweight sanity check for the existing HAL leaderboard data.

The framework rework (Phase A/B) didn't touch `runs/hal_leaderboard/` —
the leaderboard analysis (㉝) is independent of the WebShop env. This script
just re-reads the saved `leaderboard.json` + `pareto.json`, asserts the
expected headline numbers (32 agents, 26 dominated, 6 on frontier, 15
matched-model pairs) still hold, and prints them.

Doesn't regenerate figures — the figures' mtimes are diagnostically useful
(they tell you the framework era when the data was produced). If you want
to regenerate, call `scripts/analyze_hal_leaderboard.py` directly.

Usage
-----
  uv run python scripts/sanity_hal_leaderboard.py
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


EXPECTED = {
    "n_total": 32,
    "n_on_frontier": 6,
    "n_dominated": 26,
    "n_matched_pairs": 15,
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--runs-dir", type=Path, default=Path("runs/hal_leaderboard")
    )
    args = parser.parse_args()

    leaderboard_path = args.runs_dir / "leaderboard.json"
    pareto_path = args.runs_dir / "pareto.json"
    summary_path = args.runs_dir / "summary.txt"

    if not leaderboard_path.exists():
        print(f"ERROR: missing {leaderboard_path}", file=sys.stderr)
        return 2
    if not pareto_path.exists():
        print(f"ERROR: missing {pareto_path}", file=sys.stderr)
        return 2

    leaderboard = json.loads(leaderboard_path.read_text())
    pareto = json.loads(pareto_path.read_text())

    n_records = len(leaderboard.get("records", []))
    n_total = pareto.get("n_total")
    n_on_frontier = pareto.get("n_on_frontier")
    n_dominated = pareto.get("n_dominated")
    n_matched = len(pareto.get("matched_model_pairs", []))

    print(f"snapshot_date: {leaderboard.get('snapshot_date')}")
    print(f"source: {leaderboard.get('source')}")
    print(f"records: {n_records}")
    print(f"n_total: {n_total}")
    print(f"n_on_frontier: {n_on_frontier}")
    print(f"n_dominated: {n_dominated} ({100 * n_dominated / max(n_total, 1):.0f}%)")
    print(f"matched_model_pairs: {n_matched}")
    if summary_path.exists():
        print(f"summary.txt mtime: {summary_path.stat().st_mtime:.0f}")

    actual = {
        "n_total": n_total,
        "n_on_frontier": n_on_frontier,
        "n_dominated": n_dominated,
        "n_matched_pairs": n_matched,
    }
    ok = True
    for key, exp in EXPECTED.items():
        got = actual.get(key)
        marker = "OK" if got == exp else "MISMATCH"
        print(f"  {key}: got={got} expected={exp} [{marker}]")
        if got != exp:
            ok = False
    if not ok:
        print("FAIL: HAL leaderboard headline numbers drifted", file=sys.stderr)
        return 3
    print("PASS: HAL leaderboard sanity OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
