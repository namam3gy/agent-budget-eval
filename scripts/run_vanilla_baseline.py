"""Vanilla VLM baseline on WebShop (env-step-budgeted).

This is the *measurement* run that produces the headline numbers for
Section 3 of the paper plan: success rate, reward distribution, step-count
distribution, total token cost, and cost-of-pass.

Aggregation lives in `scripts/analyze_phase0e.py` so this script stays a
straight runner that just emits trajectories.jsonl + a small run-meta file.

Prereqs (both must be running):
  scripts/start_webshop_server.sh &        # bridge :8765
  scripts/start_vllm.sh           &        # vllm  :8001

Usage:
  uv run python scripts/run_vanilla_baseline.py [--n-tasks 100] [--env-step-budget 15]

Output: `runs/phase0e_baseline/<UTC>/trajectories.jsonl` + `meta.json`.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from agent_budget_eval.agents.vanilla import (
    DEFAULT_MODEL,
    DEFAULT_VLLM_BASE_URL,
    VanillaAgent,
)
from agent_budget_eval.env import WebShopEnv


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n-tasks", type=int, default=100)
    parser.add_argument("--env-step-budget", type=int, default=15)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--vllm-base-url", default=DEFAULT_VLLM_BASE_URL)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--out-dir", type=Path, default=Path("runs/phase0e_baseline"))
    args = parser.parse_args()

    env = WebShopEnv()
    print(f"env info: {env.info()}")

    from openai import OpenAI

    client = OpenAI(base_url=args.vllm_base_url, api_key="EMPTY")
    served = [m.id for m in client.models.list().data]
    print(f"vllm models: {served}")

    agent = VanillaAgent(
        env=env,
        client=client,
        model=args.model,
        temperature=args.temperature,
        env_step_budget=args.env_step_budget,
    )

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = args.out_dir / stamp
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "trajectories.jsonl"
    meta_path = out_dir / "meta.json"

    meta = {
        "phase": "0e",
        "agent": "vanilla",
        "model": args.model,
        "vllm_base_url": args.vllm_base_url,
        "temperature": args.temperature,
        "n_tasks": args.n_tasks,
        "env_step_budget": args.env_step_budget,
        "started_at_utc": stamp,
        "env_info": env.info(),
    }
    meta_path.write_text(json.dumps(meta, indent=2))

    t_run0 = time.time()
    with out_path.open("w") as f:
        for task_idx in range(args.n_tasks):
            t0 = time.time()
            try:
                # Deterministic session per task_idx so the Phase 1 oracle
                # can replay each trajectory against the same goal.
                ep = agent.run_episode(session=str(task_idx))
            except Exception as exc:  # noqa: BLE001 - report and continue
                print(f"task {task_idx}: ERROR {type(exc).__name__}: {exc}")
                continue
            wall = round(time.time() - t0, 2)
            row = dataclasses.asdict(ep)
            row["task_idx"] = task_idx
            row["wall_seconds"] = wall
            f.write(json.dumps(row) + "\n")
            f.flush()
            print(
                f"task {task_idx:>3}/{args.n_tasks}: steps={ep.n_steps:>2} "
                f"reward={ep.final_reward:.3f} done={int(ep.done)} "
                f"prompt={ep.total_prompt_tokens:>5} comp={ep.total_completion_tokens:>3} "
                f"({wall}s)"
            )
    total_wall = round(time.time() - t_run0, 1)

    meta["finished_at_utc"] = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    meta["total_wall_seconds"] = total_wall
    meta_path.write_text(json.dumps(meta, indent=2))

    env.close()
    print()
    print(f"wrote {out_path}")
    print(f"wrote {meta_path}")
    print(f"total wall: {total_wall}s")
    print("next: uv run python scripts/analyze_phase0e.py", out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
