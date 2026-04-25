"""Phase 3b: decompose the 53 strict-threshold misses at B=1 into causes.

For each miss, replay the trajectory in the live env (deterministic — no
LLM needed since we recorded the agent's first action and the fallback is
deterministic) and inspect the product-page clickables. Bucket each miss:

  (a) goal-spec value DOES NOT appear among product-page clickables
      → bounded by ASIN choice, not option-matcher
  (b) goal-spec value DOES appear and committer clicked it, but reward < 1
      → bounded by other goal attributes (sleeve, fit type, etc. that aren't
        options on the page)
  (c) goal had multiple options, matcher clicked some but not the right ones
      → option-matcher precision

Output:
  runs/phase3b_miss_decomposition.json
  runs/phase3b_miss_decomposition_summary.txt

Usage:
  uv run python scripts/decompose_strict_misses.py [--budget 1]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from agent_budget_eval.env import WebShopEnv
from agent_budget_eval.option_aware import (
    OptionAwareCommitter,
    extract_goal_options,
)


def replay_and_inspect(env: WebShopEnv, traj: dict) -> dict:
    """Re-run the agent's recorded actions + option-aware fallback, but
    record what option specs *appeared* on the product page and which
    matched."""
    session = str(traj["session"])
    obs = env.reset(session=session)
    goal_options = extract_goal_options(obs.text)

    # Replay agent steps (recorded)
    for s in traj["steps"]:
        obs, info = env.step(s["action"])
        if info.done:
            return {
                "session": session,
                "goal_options": goal_options,
                "options_on_product_page": {},
                "matched": [],
                "missed": list(goal_options.keys()),
                "reward": info.reward,
                "done": True,
                "n_commit_steps": 0,
            }

    # Now mimic the option-aware fallback but capture which clickables
    # matched which spec. Re-run forced commit policy step-by-step.
    committer = OptionAwareCommitter()
    matched: list[dict] = []
    missed: list[str] = []
    options_on_page: dict[str, list[str]] = {}
    n_commit = 0
    while not info.done if False else True:  # readable loop
        # Snapshot product-page state before next action
        clickables = obs.available_actions.get("clickables", [])
        is_product_page = (
            "buy now" in [c.lower() for c in clickables]
            and not obs.available_actions.get("has_search_bar", False)
        )
        if is_product_page:
            # Lift options on this page (everything except nav and ASIN)
            for c in clickables:
                cl = c.lower()
                if cl in {"buy now", "back to search", "< prev", "next >",
                          "description", "features", "reviews"}:
                    continue
                if cl.startswith("b") and len(cl) == 10:
                    continue
                options_on_page.setdefault("page_options", []).append(c)
            break

        action = committer.next_action(obs)
        if action is None:
            break
        obs, info = env.step(action)
        n_commit += 1
        if info.done:
            return {
                "session": session,
                "goal_options": goal_options,
                "options_on_product_page": options_on_page,
                "matched": matched,
                "missed": list(goal_options.keys()),
                "reward": info.reward,
                "done": True,
                "n_commit_steps": n_commit,
            }
        if n_commit > 6:
            break

    # On the product page, walk through option specs and try to match
    page_options = options_on_page.get("page_options", [])
    page_options_lower = [c.lower() for c in page_options]
    for key, value in goal_options.items():
        sv = value.lower().strip()
        match = None
        # Exact match first
        for c in page_options:
            cl = c.lower()
            if cl == sv:
                match = c
                break
        if match is None:
            for c in page_options:
                cl = c.lower()
                if sv in cl or cl in sv:
                    match = c
                    break
        if match is not None:
            matched.append({"key": key, "goal_value": value, "matched_clickable": match})
        else:
            missed.append(key)

    # Now actually run the rest of the fallback to get the final reward
    while not info.done and n_commit < 10:
        action = committer.next_action(obs)
        if action is None:
            break
        obs, info = env.step(action)
        n_commit += 1

    return {
        "session": session,
        "goal_options": goal_options,
        "options_on_product_page": page_options,
        "matched": matched,
        "missed": missed,
        "reward": info.reward,
        "done": info.done,
        "n_commit_steps": n_commit,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--budget", type=int, default=1)
    args = parser.parse_args()

    # Discover the run dir
    runs_dir = Path("runs/phase3b_option_aware")
    matching = [p for p in runs_dir.iterdir() if p.is_dir() and p.name.endswith(f"_b{args.budget}")]
    if not matching:
        print(f"no runs at b={args.budget}", file=sys.stderr)
        return 2
    run = max(matching, key=lambda p: p.name)
    print(f"using run: {run}")

    rows: list[dict] = []
    with (run / "trajectories.jsonl").open() as f:
        for line in f:
            rows.append(json.loads(line))

    misses = [r for r in rows if r["done"] and r["final_reward"] < 1.0]
    print(f"strict misses to decompose: {len(misses)}")

    env = WebShopEnv()

    bucket_a = []  # goal option doesn't appear on page
    bucket_b = []  # all goal options matched but reward<1
    bucket_c = []  # partial match (some matched, some missed)
    others = []
    detailed: list[dict] = []
    for i, traj in enumerate(misses):
        try:
            d = replay_and_inspect(env, traj)
        except Exception as exc:  # noqa: BLE001
            others.append({"session": traj.get("session"), "error": str(exc)})
            continue
        detailed.append(d)
        if not d["goal_options"]:
            others.append({"session": d["session"], "reason": "no_goal_options"})
            continue
        if not d["matched"] and d["missed"]:
            bucket_a.append(d)
        elif d["matched"] and d["missed"]:
            bucket_c.append(d)
        elif d["matched"] and not d["missed"]:
            bucket_b.append(d)
        else:
            others.append({"session": d["session"], "reason": "no-options-found"})
        if (i + 1) % 10 == 0:
            print(f"  processed {i + 1}/{len(misses)}")

    env.close()

    summary = {
        "n_total_misses": len(misses),
        "bucket_a_no_match": len(bucket_a),
        "bucket_b_all_matched": len(bucket_b),
        "bucket_c_partial": len(bucket_c),
        "bucket_others": len(others),
    }

    out_path = Path("runs/phase3b_miss_decomposition.json")
    out_path.write_text(json.dumps({
        "summary": summary,
        "detailed": detailed,
        "others": others,
    }, indent=2, default=str))

    txt = [
        "Phase 3b strict-miss decomposition (B=1)",
        "",
        f"  total misses:      {summary['n_total_misses']}",
        f"  (a) no match (goal option absent on page):  {summary['bucket_a_no_match']}",
        f"  (b) all matched, attrs miss (sleeve/fit/etc.): {summary['bucket_b_all_matched']}",
        f"  (c) partial match:  {summary['bucket_c_partial']}",
        f"  (other):            {summary['bucket_others']}",
        "",
        "Bucket (a) → 3d-ii (LLM ASIN disambiguation) high-value if dominant.",
        "Bucket (b) → strict ceiling on this benchmark is structural.",
        "Bucket (c) → 3d-i (synonym tables / smarter matcher) high-value.",
    ]
    txt_path = Path("runs/phase3b_miss_decomposition_summary.txt")
    txt_path.write_text("\n".join(txt))
    print()
    print("\n".join(txt))
    print()
    print(f"wrote {out_path}")
    print(f"wrote {txt_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
