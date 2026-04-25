"""Phase 3b: hard_truncation with option-aware commit fallback.

Same as `hard_truncation` from Phase 2 (vanilla LLM agent + max_steps=B
+ commit_on_exhaust=True) but the fallback uses the option-aware
committer, which scans the goal for option specs (size, color, fit) and
clicks matching options on the product page before clicking Buy Now.

Phase 2 ㉗ showed that 96/100 strict-threshold misses are option-required
goals — the structural ceiling under the skip-options fallback is ~4/100.
Phase 3b lifts that ceiling: each goal-specified option that exists on
the product page becomes a chance for reward = 1.0.

Output: `runs/phase3b_option_aware/<UTC>_b<B>/`

Usage:
  uv run python scripts/run_phase3b.py --budget 1 --n-tasks 100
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
    parser.add_argument("--budget", type=int, required=True)
    parser.add_argument("--n-tasks", type=int, default=100)
    parser.add_argument("--max-commit-steps", type=int, default=10,
                        help="bumped from 6 — option-aware commit needs more steps "
                             "(one click per option spec before buy_now)")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--vllm-base-url", default=DEFAULT_VLLM_BASE_URL)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument(
        "--out-base", type=Path, default=Path("runs/phase3b_option_aware")
    )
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
        max_steps=args.budget,
    )

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = args.out_base / f"{stamp}_b{args.budget}"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "trajectories.jsonl"
    meta_path = out_dir / "meta.json"

    meta = {
        "phase": "3b",
        "condition": "option_aware_fallback",
        "agent": "vanilla",
        "fallback_policy": "OptionAwareCommitter",
        "budget": args.budget,
        "max_commit_steps": args.max_commit_steps,
        "model": args.model,
        "vllm_base_url": args.vllm_base_url,
        "temperature": args.temperature,
        "n_tasks": args.n_tasks,
        "started_at_utc": stamp,
        "env_info": env.info(),
    }
    meta_path.write_text(json.dumps(meta, indent=2))

    t_run0 = time.time()
    with out_path.open("w") as f:
        for task_idx in range(args.n_tasks):
            t0 = time.time()
            try:
                ep = agent.run_episode(
                    session=str(task_idx),
                    commit_on_exhaust=True,
                    max_commit_steps=args.max_commit_steps,
                    option_aware_commit=True,
                )
            except Exception as exc:  # noqa: BLE001
                print(f"task {task_idx}: ERROR {type(exc).__name__}: {exc}")
                continue
            wall = round(time.time() - t0, 2)
            row = dataclasses.asdict(ep)
            row["task_idx"] = task_idx
            row["wall_seconds"] = wall
            f.write(json.dumps(row) + "\n")
            f.flush()
            print(
                f"task {task_idx:>3}/{args.n_tasks}: agent={ep.n_steps:>2} "
                f"commit={ep.n_commit_fallback_steps} "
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
