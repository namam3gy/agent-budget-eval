"""Phase 1: run the sufficiency-point oracle over a baseline trajectories file.

Reads `runs/<phase 0e or pilot baseline>/trajectories.jsonl`, probes each
trajectory with the oracle, writes `sufficiency.jsonl` next to it.

Prereq: WebShop bridge running (`scripts/start_webshop_server.sh &`). Does
NOT need the vllm server — the forced-commit policy is deterministic.

Usage:
  uv run python scripts/run_sufficiency_oracle.py runs/phase1_pilot_baseline/<UTC>
  uv run python scripts/run_sufficiency_oracle.py --every-step 2 path/to/run
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from agent_budget_eval.env import WebShopEnv
from agent_budget_eval.oracle import SufficiencyOracle


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline_dir", type=Path, help="dir containing trajectories.jsonl")
    parser.add_argument("--every-step", type=int, default=1)
    parser.add_argument("--max-commit-steps", type=int, default=6)
    parser.add_argument("--limit", type=int, default=0, help="0 = all trajectories")
    args = parser.parse_args()

    traj_path = args.baseline_dir / "trajectories.jsonl"
    if not traj_path.exists():
        print(f"no trajectories at {traj_path}", file=sys.stderr)
        return 2

    out_path = args.baseline_dir / "sufficiency.jsonl"
    meta_path = args.baseline_dir / "oracle_meta.json"

    # One env wrapper per probe — bridge is shared because there's a single
    # WebShop instance behind it. Replays must run sequentially.
    def env_factory() -> WebShopEnv:
        return WebShopEnv()

    oracle = SufficiencyOracle(
        env_factory=env_factory,
        every_step=args.every_step,
        max_commit_steps=args.max_commit_steps,
    )

    rows: list[dict] = []
    with traj_path.open() as f:
        for line in f:
            rows.append(json.loads(line))
    if args.limit:
        rows = rows[: args.limit]

    print(f"oracle on {len(rows)} trajectories from {traj_path}")
    print(f"every_step={args.every_step} max_commit_steps={args.max_commit_steps}")
    print()

    started = datetime.now(timezone.utc).isoformat()
    t_run0 = time.time()
    with out_path.open("w") as f:
        for i, traj in enumerate(rows):
            t0 = time.time()
            try:
                result = oracle.probe(traj)
            except Exception as exc:  # noqa: BLE001
                print(f"task {i}: ERROR {type(exc).__name__}: {exc}")
                continue
            wall = round(time.time() - t0, 2)
            row = dataclasses.asdict(result)
            row["wall_seconds"] = wall
            f.write(json.dumps(row) + "\n")
            f.flush()
            sp = result.sufficiency_point.get("loose_any_match")
            wir = result.wasted_iteration_rate.get("loose_any_match")
            sp_str = str(sp) if sp is not None else "-"
            wir_str = f"{wir:.3f}" if wir is not None else "-"
            print(
                f"task {i:>3}/{len(rows)}: n={result.n_baseline_steps:>2} "
                f"baseline_done={int(result.baseline_done)} "
                f"baseline_r={result.final_baseline_reward:.3f}  "
                f"loose: suff={sp_str} wasted={wir_str}  ({wall}s)"
            )
    total_wall = round(time.time() - t_run0, 1)

    meta = {
        "phase": "1",
        "baseline_dir": str(args.baseline_dir),
        "every_step": args.every_step,
        "max_commit_steps": args.max_commit_steps,
        "n_trajectories": len(rows),
        "started_at_utc": started,
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_wall_seconds": total_wall,
    }
    meta_path.write_text(json.dumps(meta, indent=2))

    print()
    print(f"wrote {out_path}")
    print(f"wrote {meta_path}")
    print(f"total wall: {total_wall}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
