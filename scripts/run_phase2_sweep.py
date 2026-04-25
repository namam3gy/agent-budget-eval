"""Phase 2: budget sweep for one condition × one budget.

Three conditions:
  - `budget_prompt`        — `BudgetConditionedAgent` (system prompt mentions
                             the budget; per-turn `[Remaining steps: K of N]`).
  - `hard_truncation`      — `VanillaAgent` with `max_steps=B` (no prompt
                             change). The Pareto comparator.
  - `image_blind_fallback` — `ImageBlindAgent` with fallback at `max_steps=B`.
                             For the heritage-㉒ paired test with tighter CIs
                             (post-advisor concern that the no-fallback
                             image-blind run had only 7–10 successes / 100).

All three wrap the deterministic forced-commit fallback
(`commit_on_exhaust=True`) so low-B cells are not structurally 0-success.

Output dir: `runs/phase2_<condition>/<UTC>_b<B>/`
  - trajectories.jsonl
  - meta.json

Usage:
  uv run python scripts/run_phase2_sweep.py --condition budget_prompt --budget 8
  uv run python scripts/run_phase2_sweep.py --condition hard_truncation --budget 4 --n-tasks 100
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from agent_budget_eval.agents.budget_conditioned import BudgetConditionedAgent
from agent_budget_eval.agents.image_blind import ImageBlindAgent
from agent_budget_eval.agents.vanilla import (
    DEFAULT_MODEL,
    DEFAULT_VLLM_BASE_URL,
    VanillaAgent,
)
from agent_budget_eval.env import WebShopEnv


CONDITIONS = ("budget_prompt", "hard_truncation", "image_blind_fallback")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--condition", choices=CONDITIONS, required=True)
    parser.add_argument("--budget", type=int, required=True, help="step budget B")
    parser.add_argument("--n-tasks", type=int, default=100)
    parser.add_argument("--max-commit-steps", type=int, default=6)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--vllm-base-url", default=DEFAULT_VLLM_BASE_URL)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument(
        "--out-base", type=Path, default=Path("runs"), help="parent dir for output"
    )
    args = parser.parse_args()

    env = WebShopEnv()
    print(f"env info: {env.info()}")

    from openai import OpenAI

    client = OpenAI(base_url=args.vllm_base_url, api_key="EMPTY")
    served = [m.id for m in client.models.list().data]
    print(f"vllm models: {served}")

    if args.condition == "budget_prompt":
        agent: VanillaAgent = BudgetConditionedAgent(
            env=env,
            client=client,
            model=args.model,
            temperature=args.temperature,
            max_steps=args.budget,
        )
    elif args.condition == "image_blind_fallback":
        agent = ImageBlindAgent(
            env=env,
            client=client,
            model=args.model,
            temperature=args.temperature,
            max_steps=args.budget,
        )
    else:
        agent = VanillaAgent(
            env=env,
            client=client,
            model=args.model,
            temperature=args.temperature,
            max_steps=args.budget,
        )

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = args.out_base / f"phase2_{args.condition}" / f"{stamp}_b{args.budget}"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "trajectories.jsonl"
    meta_path = out_dir / "meta.json"

    AGENT_NAME_BY_COND = {
        "budget_prompt": "budget_conditioned",
        "hard_truncation": "vanilla",
        "image_blind_fallback": "image_blind",
    }
    meta = {
        "phase": "2",
        "condition": args.condition,
        "agent": AGENT_NAME_BY_COND[args.condition],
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
                f"task {task_idx:>3}/{args.n_tasks}: agent_steps={ep.n_steps:>2} "
                f"commit_steps={ep.n_commit_fallback_steps} "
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
