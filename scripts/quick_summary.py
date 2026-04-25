"""Quick one-line headlines for a Phase 2 run dir.

Usage:
  uv run python scripts/quick_summary.py runs/phase2_budget_prompt/<UTC>_b<B>/
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: quick_summary.py <run_dir>", file=sys.stderr)
        return 2
    run = Path(sys.argv[1])
    rows: list[dict] = []
    with (run / "trajectories.jsonl").open() as f:
        for line in f:
            rows.append(json.loads(line))
    n = len(rows)
    if not n:
        print("empty run")
        return 1
    done = sum(1 for r in rows if r["done"])
    self_commit = sum(1 for r in rows if r["done"] and not r.get("commit_fallback_done"))
    fallback = sum(1 for r in rows if r.get("commit_fallback_done"))
    loose = sum(1 for r in rows if r["done"] and r["final_reward"] > 0)
    medium = sum(1 for r in rows if r["done"] and r["final_reward"] >= 0.5)
    strict = sum(1 for r in rows if r["done"] and r["final_reward"] >= 1.0)
    total_t = sum(r["total_prompt_tokens"] + r["total_completion_tokens"] for r in rows)
    mean_r = statistics.fmean(r["final_reward"] for r in rows)
    sc_r = [r["final_reward"] for r in rows if r["done"] and not r.get("commit_fallback_done")]
    fb_r = [r["final_reward"] for r in rows if r.get("commit_fallback_done")]
    print(f"=== {run.name} ===")
    print(f"n={n}  done={done}  self_commit={self_commit}  fallback={fallback}")
    print(f"loose={loose} ({loose/n:.2%})  medium={medium} ({medium/n:.2%})  strict={strict}")
    print(f"mean_reward={mean_r:.3f}  agent_steps={statistics.fmean(r['n_steps'] for r in rows):.2f}  "
          f"commit_steps={statistics.fmean(r.get('n_commit_fallback_steps', 0) for r in rows):.2f}")
    print(f"tokens: total={total_t}  mean/ep={total_t/n:.0f}")
    print(
        f"cost_of_pass: loose={total_t/max(loose,1):.0f}  medium={total_t/max(medium,1):.0f}  "
        f"strict={total_t/max(strict,1):.0f}"
    )
    if sc_r:
        print(
            f"  self-commit (n={len(sc_r)}): mean_r={statistics.fmean(sc_r):.3f}, "
            f"median_r={statistics.median(sc_r):.3f}"
        )
    if fb_r:
        print(
            f"  fallback   (n={len(fb_r)}): mean_r={statistics.fmean(fb_r):.3f}, "
            f"median_r={statistics.median(fb_r):.3f}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
