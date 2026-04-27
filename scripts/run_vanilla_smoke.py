"""Vanilla VLM agent smoke test on a small number of WebShop tasks.

Prereqs (both must be running):
  scripts/start_webshop_server.sh &   # bridge on :8765
  scripts/start_vllm.sh           &   # vllm on :8000

Usage:
  uv run python scripts/run_vanilla_smoke.py [--n-tasks 2] [--env-step-budget 15]

Output: `runs/phase0d_smoke/<UTC>/trajectories.jsonl` — one line per episode,
with per-step (observation, action, raw_completion, prompt_tokens,
completion_tokens, reward, done).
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
    parser.add_argument("--n-tasks", type=int, default=2)
    parser.add_argument("--env-step-budget", type=int, default=15)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--vllm-base-url", default=DEFAULT_VLLM_BASE_URL)
    parser.add_argument("--out-dir", type=Path, default=Path("runs/phase0d_smoke"))
    args = parser.parse_args()

    env = WebShopEnv()
    print(f"env info: {env.info()}")

    from openai import OpenAI

    client = OpenAI(base_url=args.vllm_base_url, api_key="EMPTY")
    print(f"vllm models: {[m.id for m in client.models.list().data]}")

    agent = VanillaAgent(env=env, client=client, model=args.model, env_step_budget=args.env_step_budget)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = args.out_dir / stamp
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "trajectories.jsonl"

    rewards: list[float] = []
    steps: list[int] = []
    p_toks: list[int] = []
    c_toks: list[int] = []
    with out_path.open("w") as f:
        for task_idx in range(args.n_tasks):
            t0 = time.time()
            ep = agent.run_episode()
            wall = round(time.time() - t0, 2)
            row = dataclasses.asdict(ep)
            row["task_idx"] = task_idx
            row["wall_seconds"] = wall
            f.write(json.dumps(row) + "\n")
            rewards.append(ep.final_reward)
            steps.append(ep.n_steps)
            p_toks.append(ep.total_prompt_tokens)
            c_toks.append(ep.total_completion_tokens)
            print(
                f"task {task_idx}: steps={ep.n_steps} reward={ep.final_reward:.3f} "
                f"done={ep.done} prompt_toks={ep.total_prompt_tokens} "
                f"completion_toks={ep.total_completion_tokens} ({wall}s)"
            )

    env.close()
    print()
    print(f"wrote {out_path}")
    if rewards:
        print(f"mean steps: {sum(steps) / len(steps):.1f}")
        print(f"mean reward: {sum(rewards) / len(rewards):.3f}")
        print(f"mean prompt tokens / episode: {sum(p_toks) / len(p_toks):.0f}")
        print(f"mean completion tokens / episode: {sum(c_toks) / len(c_toks):.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
