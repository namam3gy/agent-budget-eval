"""Phase C budget sweep driver — one (condition, B, n) cell per invocation.

Three conditions share the same env-step-budget API; this driver dispatches
on `--condition` and writes a single `<UTC>/trajectories.jsonl` + `meta.json`
into the supplied `--out-dir`. The orchestrator (`run_budget_sweep.sh`)
loops over the (condition × B) grid and calls this script once per cell.

Heritage: this is the post-rework rewrite of the deleted
`scripts/run_phase2_sweep.py`. The old script's `commit_on_exhaust` /
`max_commit_steps` knobs are gone — agents now only take `env_step_budget`.

Conditions
----------
- `vanilla`        — `VanillaAgent` (no prompt-budget hint, full image input)
- `budget_prompt`  — `BudgetConditionedAgent` (system prompt + per-turn
                     `[Remaining steps: K of N]`, full image input)
- `image_blind`    — `ImageBlindAgent` (`VanillaAgent` minus `image_url`
                     content blocks)

Output
------
`<out-dir>/<UTC>/trajectories.jsonl`     — one episode JSON per line
`<out-dir>/<UTC>/meta.json`              — config + roll-up stats

Usage
-----
  uv run python scripts/run_budget_sweep.py \
      --condition vanilla --env-step-budget 6 --n-tasks 100 \
      --out-dir runs/sweep_phase_c/vanilla/b6
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import subprocess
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


CONDITIONS = ("vanilla", "budget_prompt", "image_blind")


def _build_agent(condition: str, **kwargs) -> VanillaAgent:
    if condition == "vanilla":
        return VanillaAgent(**kwargs)
    if condition == "budget_prompt":
        return BudgetConditionedAgent(**kwargs)
    if condition == "image_blind":
        return ImageBlindAgent(**kwargs)
    raise ValueError(f"unknown condition: {condition}")


def _git_sha() -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL
        )
        return out.decode().strip()
    except Exception:
        return "unknown"


def _count_buy_now(steps: list[dict]) -> int:
    """1 if any step issued a `click[buy now]` action, else 0 — episode-level."""
    for s in steps:
        action = (s.get("action") or "").lower()
        if action.startswith("click[buy now"):
            return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--condition", choices=CONDITIONS, required=True)
    parser.add_argument("--env-step-budget", type=int, required=True)
    parser.add_argument("--n-tasks", type=int, default=100)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--vllm-base-url", default=DEFAULT_VLLM_BASE_URL)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument(
        "--out-dir",
        type=Path,
        required=True,
        help="parent dir for the <UTC> stamp (e.g. runs/sweep_phase_c/vanilla/b6)",
    )
    args = parser.parse_args()

    env = WebShopEnv()
    print(f"env info: {env.info()}")

    from openai import OpenAI

    client = OpenAI(base_url=args.vllm_base_url, api_key="EMPTY")
    served = [m.id for m in client.models.list().data]
    print(f"vllm models: {served}")

    agent = _build_agent(
        args.condition,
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

    meta: dict = {
        "condition": args.condition,
        "agent_class": type(agent).__name__,
        "env_step_budget": args.env_step_budget,
        "budget": args.env_step_budget,  # alias for downstream analyzers
        "model": args.model,
        "vllm_base_url": args.vllm_base_url,
        "temperature": args.temperature,
        "n_tasks": args.n_tasks,
        "git_sha": _git_sha(),
        "started_at_utc": stamp,
        "env_info": env.info(),
    }
    meta_path.write_text(json.dumps(meta, indent=2))

    rewards: list[float] = []
    steps_per_ep: list[int] = []
    prompt_toks: list[int] = []
    comp_toks: list[int] = []
    invalid_total = 0
    n_done = 0
    n_buy_now = 0

    t_run0 = time.time()
    with out_path.open("w") as f:
        for task_idx in range(args.n_tasks):
            t0 = time.time()
            try:
                ep = agent.run_episode(session=str(task_idx))
            except Exception as exc:  # noqa: BLE001 — report and continue
                print(f"task {task_idx}: ERROR {type(exc).__name__}: {exc}")
                continue
            wall = round(time.time() - t0, 2)
            row = dataclasses.asdict(ep)
            row["task_idx"] = task_idx
            row["wall_seconds"] = wall
            row["condition"] = args.condition
            row["env_step_budget"] = args.env_step_budget
            f.write(json.dumps(row) + "\n")
            f.flush()

            rewards.append(ep.final_reward)
            steps_per_ep.append(ep.n_steps)
            prompt_toks.append(ep.total_prompt_tokens)
            comp_toks.append(ep.total_completion_tokens)
            invalid_total += ep.invalid_action_count
            if ep.done:
                n_done += 1
            n_buy_now += _count_buy_now(row["steps"])

            print(
                f"task {task_idx:>3}/{args.n_tasks}: steps={ep.n_steps:>2} "
                f"reward={ep.final_reward:.3f} done={int(ep.done)} "
                f"prompt={ep.total_prompt_tokens:>6} comp={ep.total_completion_tokens:>4} "
                f"invalid={ep.invalid_action_count} ({wall}s)"
            )
    total_wall = round(time.time() - t_run0, 1)

    n_actual = len(rewards)

    def _mean(xs: list[float]) -> float:
        return float(sum(xs) / len(xs)) if xs else float("nan")

    meta.update(
        {
            "finished_at_utc": datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
            "total_wall_seconds": total_wall,
            "mean_steps": _mean([float(s) for s in steps_per_ep]),
            "mean_reward": _mean(rewards),
            "mean_prompt_tokens": _mean([float(p) for p in prompt_toks]),
            "mean_completion_tokens": _mean([float(c) for c in comp_toks]),
            "n_done": n_done,
            "n_buy_now": n_buy_now,
            "n_invalid_actions_total": invalid_total,
            "n_actual": n_actual,
        }
    )
    meta_path.write_text(json.dumps(meta, indent=2))

    env.close()
    print()
    print(f"wrote {out_path}")
    print(f"wrote {meta_path}")
    print(
        f"summary: condition={args.condition} B={args.env_step_budget} "
        f"n={n_actual} mean_reward={meta['mean_reward']:.3f} "
        f"mean_steps={meta['mean_steps']:.2f} done={n_done} buy_now={n_buy_now} "
        f"invalid={invalid_total}"
    )
    print(f"total wall: {total_wall}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
