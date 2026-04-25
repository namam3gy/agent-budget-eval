"""Phase 3d-ii: search + LLM ASIN disambiguation + option-aware fallback.

Per ㉙'s decomposition, 27/53 strict misses at Phase 3b B=1 are bounded by
ASIN choice. This runner adds one LLM call after the search to pick the
best matching ASIN before the option-aware fallback finishes.

Output: `runs/phase3d_asin_disambig/<UTC>/`

Usage:
  uv run python scripts/run_phase3d_asin_disambig.py --n-tasks 100
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from agent_budget_eval.agents.asin_disambig import AsinDisambigAgent
from agent_budget_eval.agents.vanilla import (
    DEFAULT_MODEL,
    DEFAULT_VLLM_BASE_URL,
)
from agent_budget_eval.env import WebShopEnv


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n-tasks", type=int, default=100)
    parser.add_argument("--max-commit-steps", type=int, default=10)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--vllm-base-url", default=DEFAULT_VLLM_BASE_URL)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument(
        "--out-dir", type=Path, default=Path("runs/phase3d_asin_disambig")
    )
    args = parser.parse_args()

    env = WebShopEnv()
    print(f"env info: {env.info()}")

    from openai import OpenAI

    client = OpenAI(base_url=args.vllm_base_url, api_key="EMPTY")
    served = [m.id for m in client.models.list().data]
    print(f"vllm models: {served}")

    agent = AsinDisambigAgent(
        env=env,
        client=client,
        model=args.model,
        temperature=args.temperature,
    )

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = args.out_dir / stamp
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "trajectories.jsonl"
    meta_path = out_dir / "meta.json"

    meta = {
        "phase": "3d-ii",
        "condition": "asin_disambig",
        "agent": "asin_disambig",
        "fallback_policy": "OptionAwareCommitter",
        "max_steps": 2,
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
                f"task {task_idx:>3}/{args.n_tasks}: agent={ep.n_steps} commit={ep.n_commit_fallback_steps} "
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
