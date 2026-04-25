"""Phase 0b: scripted-policy smoke run on WebShop through the HTTP bridge.

Goal: confirm the bridge survives a full episode (reaches `done=True`),
exercise every action type (search → click ASIN → click options → click buy now),
and produce per-step trajectories on disk that downstream Phase 1 / 2 can analyse.

Prereq: bridge server is running. Easiest:
    scripts/start_webshop_server.sh &

Usage:
    uv run python scripts/run_scripted_smoke.py [--n-tasks 5] [--max-steps 15]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from agent_budget_eval.env_client import StepResult, WebShopBridgeClient


STOPWORDS = {
    "a", "an", "the", "with", "for", "and", "or", "of", "in", "to", "on",
    "by", "at", "from", "is", "me", "my", "i", "find", "buy", "get",
}
NAV_CLICKABLES = {
    "back to search", "< prev", "next >", "description", "features",
    "reviews", "attributes",
}


def extract_search_query(observation: str, max_words: int = 4) -> str:
    """Heuristic: take the first ~4 content words after 'Find me'.

    Goals look like 'Find me <description> with <attributes> and price ...'.
    """
    match = re.search(r"Instruction:\s*\[SEP\]\s*(.+?)\s*\[SEP\]", observation, re.DOTALL)
    goal = match.group(1) if match else observation
    after_find = re.sub(r"^\s*find me\s+", "", goal, flags=re.IGNORECASE)
    words = re.findall(r"[a-z][a-z']*", after_find.lower())
    content = [w for w in words if w not in STOPWORDS][:max_words]
    return " ".join(content) if content else "shoes"


def scripted_action(observation: str, available_actions: dict) -> Optional[str]:
    """Deterministic policy for the smoke test.

    Priorities, in order:
      1. If buy/buy-now is available, click it (terminates the episode).
      2. If the search bar is the only thing available, search using the goal.
      3. Otherwise, click the first non-navigation, non-back clickable
         (covers ASINs first on a search page, options on a product page).
    """
    clickables = available_actions.get("clickables", [])
    for c in clickables:
        if "buy now" in c.lower():
            return f"click[{c}]"
    if available_actions.get("has_search_bar"):
        return f"search[{extract_search_query(observation)}]"
    for c in clickables:
        if c.lower() not in NAV_CLICKABLES:
            return f"click[{c}]"
    return f"click[{clickables[0]}]" if clickables else None


def run_one_episode(client: WebShopBridgeClient, max_steps: int) -> dict:
    reset = client.reset()
    initial_obs = reset["observation"]
    available_actions = reset["available_actions"]
    session = reset.get("session")
    steps: list[dict] = []
    done = False
    final_reward = 0.0
    terminated = False
    for step_idx in range(max_steps):
        action = scripted_action(initial_obs if step_idx == 0 else steps[-1]["observation"], available_actions)
        if action is None:
            break
        result: StepResult = client.step(action)
        steps.append(
            {
                "step": step_idx,
                "action": action,
                "observation": result.observation,
                "available_actions": result.available_actions,
                "reward": result.reward,
                "done": result.done,
                "info": result.info,
            }
        )
        available_actions = result.available_actions
        final_reward = result.reward
        if result.done:
            done = True
            terminated = True
            break
    return {
        "session": session,
        "initial_observation": initial_obs,
        "steps": steps,
        "n_steps": len(steps),
        "final_reward": final_reward,
        "done": done,
        "terminated": terminated,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n-tasks", type=int, default=5)
    parser.add_argument("--max-steps", type=int, default=15)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("runs/phase0b_smoke"),
    )
    args = parser.parse_args()

    client = WebShopBridgeClient()
    info = client.info()
    print(f"bridge info: {info}")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = args.out_dir / stamp
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "trajectories.jsonl"

    rewards: list[float] = []
    steps: list[int] = []
    with out_path.open("w") as f:
        for task_idx in range(args.n_tasks):
            t0 = time.time()
            traj = run_one_episode(client, args.max_steps)
            traj["task_idx"] = task_idx
            traj["wall_seconds"] = round(time.time() - t0, 2)
            f.write(json.dumps(traj) + "\n")
            rewards.append(traj["final_reward"])
            steps.append(traj["n_steps"])
            print(
                f"task {task_idx}: steps={traj['n_steps']} reward={traj['final_reward']:.3f} "
                f"done={traj['done']} ({traj['wall_seconds']}s)"
            )

    print()
    print(f"wrote {out_path}")
    print(f"mean steps: {sum(steps) / len(steps):.1f}")
    print(f"mean reward: {sum(rewards) / len(rewards):.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
