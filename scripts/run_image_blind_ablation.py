"""Phase 2d: image-blind ablation matched to Phase 0e baseline.

Same vanilla agent, same `max_steps=15`, same sessions 0..N-1, same lack of
forced-commit fallback — the *only* difference is that `image_url` blocks are
stripped from each user message. Pairs cleanly with Phase 0e:
`runs/phase0e_baseline/<UTC>/trajectories.jsonl` for paired comparison.

Heritage ㉒ predicts: action sequence and reward distribution should be
unchanged, because vanilla Qwen2.5-VL-7B largely doesn't use the image modality
to ground decisions on WebShop pages.

Usage:
  uv run python scripts/run_image_blind_ablation.py [--n-tasks 100] [--max-steps 15]
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from agent_budget_eval.agents.image_blind import ImageBlindAgent
from agent_budget_eval.agents.vanilla import (
    DEFAULT_MODEL,
    DEFAULT_VLLM_BASE_URL,
)
from agent_budget_eval.env import WebShopEnv


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n-tasks", type=int, default=100)
    parser.add_argument("--max-steps", type=int, default=15)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--vllm-base-url", default=DEFAULT_VLLM_BASE_URL)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument(
        "--out-dir", type=Path, default=Path("runs/phase2_image_blind")
    )
    args = parser.parse_args()

    env = WebShopEnv()
    print(f"env info: {env.info()}")

    from openai import OpenAI

    client = OpenAI(base_url=args.vllm_base_url, api_key="EMPTY")
    served = [m.id for m in client.models.list().data]
    print(f"vllm models: {served}")

    agent = ImageBlindAgent(
        env=env,
        client=client,
        model=args.model,
        temperature=args.temperature,
        max_steps=args.max_steps,
    )

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = args.out_dir / stamp
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "trajectories.jsonl"
    meta_path = out_dir / "meta.json"

    meta = {
        "phase": "2d_image_blind",
        "agent": "image_blind",
        "model": args.model,
        "vllm_base_url": args.vllm_base_url,
        "temperature": args.temperature,
        "n_tasks": args.n_tasks,
        "max_steps": args.max_steps,
        "started_at_utc": stamp,
        "env_info": env.info(),
    }
    meta_path.write_text(json.dumps(meta, indent=2))

    t_run0 = time.time()
    with out_path.open("w") as f:
        for task_idx in range(args.n_tasks):
            t0 = time.time()
            try:
                # Match Phase 0e exactly: no forced-commit fallback.
                ep = agent.run_episode(session=str(task_idx))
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
