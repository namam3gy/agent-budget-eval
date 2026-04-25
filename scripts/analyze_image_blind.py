"""Phase 2d: paired comparison of vanilla vs image-blind on the same 100 sessions.

Heritage prediction ㉒: vanilla Qwen2.5-VL-7B largely doesn't ground decisions
on image content on WebShop, so stripping all `image_url` blocks should leave
behavior unchanged. The operational test is paired:

  - same sessions 0..99 (deterministic goal mapping)
  - vanilla Phase 0e ↔ image-blind Phase 2d
  - compare:
      (a) per-task reward — Wilcoxon-style sign distribution + mean delta
      (b) action sequence overlap (Jaccard) and first-divergence step
      (c) clicked-product (ASIN) identity rate
      (d) parse-failure rate (no images may push the model to garbage output)

Output:
  runs/phase2_image_blind_comparison.json
  docs/figures/phase2_image_blind_first_divergence.png

Usage:
  uv run python scripts/analyze_image_blind.py [--vanilla-run <PATH>] [--blind-run <PATH>]
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Optional


def latest_run(base: Path) -> Optional[Path]:
    if not base.exists():
        return None
    candidates = [p for p in base.iterdir() if p.is_dir() and (p / "trajectories.jsonl").exists()]
    return max(candidates, key=lambda p: p.name) if candidates else None


def load_traj(run: Path) -> dict[str, dict]:
    """Return {session_id: episode_record}."""
    out: dict[str, dict] = {}
    with (run / "trajectories.jsonl").open() as f:
        for line in f:
            r = json.loads(line)
            out[str(r["session"])] = r
    return out


def first_divergence(a: list[str], b: list[str]) -> int:
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i
    return min(len(a), len(b))


def jaccard(a: list[str], b: list[str]) -> float:
    sa, sb = set(a), set(b)
    if not sa and not sb:
        return 1.0
    return len(sa & sb) / len(sa | sb)


def clicked_asins(steps: list[dict]) -> list[str]:
    out: list[str] = []
    for s in steps:
        a = s.get("action", "")
        if a.startswith("click[b") and len(a) >= len("click[b") + 9:
            tok = a[len("click["):-1]
            if len(tok) == 10 and tok.startswith("b"):
                out.append(tok)
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--vanilla-run",
        type=Path,
        default=None,
        help="Phase 0e baseline dir (default: latest under runs/phase0e_baseline/)",
    )
    parser.add_argument(
        "--blind-run",
        type=Path,
        default=None,
        help="Phase 2d image-blind dir (default: latest under runs/phase2_image_blind/)",
    )
    parser.add_argument(
        "--out-suffix",
        type=str,
        default="",
        help="suffix for output file names (e.g. '_fallback_b8' for the addendum)",
    )
    args = parser.parse_args()

    vanilla_run = args.vanilla_run or latest_run(Path("runs/phase0e_baseline"))
    blind_run = args.blind_run or latest_run(Path("runs/phase2_image_blind"))

    if vanilla_run is None or blind_run is None:
        print("missing run directory", file=sys.stderr)
        return 2

    print(f"vanilla: {vanilla_run}")
    print(f"blind:   {blind_run}")

    v = load_traj(vanilla_run)
    b = load_traj(blind_run)
    common = sorted(set(v) & set(b), key=int)
    print(f"paired sessions: {len(common)}")

    deltas: list[float] = []
    same_reward = 0
    blind_better = 0
    vanilla_better = 0
    first_divs: list[int] = []
    full_seq_jaccards: list[float] = []
    asin_overlap: list[float] = []
    same_first_action = 0
    parse_fail_v = 0
    parse_fail_b = 0
    for s in common:
        rv = v[s]
        rb = b[s]
        delta = rb["final_reward"] - rv["final_reward"]
        deltas.append(delta)
        if abs(delta) < 1e-6:
            same_reward += 1
        elif delta > 0:
            blind_better += 1
        else:
            vanilla_better += 1
        actions_v = [step["action"] for step in rv["steps"]]
        actions_b = [step["action"] for step in rb["steps"]]
        first_divs.append(first_divergence(actions_v, actions_b))
        full_seq_jaccards.append(jaccard(actions_v, actions_b))
        asin_overlap.append(jaccard(clicked_asins(rv["steps"]), clicked_asins(rb["steps"])))
        if actions_v and actions_b and actions_v[0] == actions_b[0]:
            same_first_action += 1
        parse_fail_v += sum(1 for step in rv["steps"] if step.get("parse_failed"))
        parse_fail_b += sum(1 for step in rb["steps"] if step.get("parse_failed"))

    n = len(common)
    summary = {
        "n_paired": n,
        "vanilla_run": str(vanilla_run),
        "blind_run": str(blind_run),
        "reward_delta_mean": statistics.fmean(deltas) if deltas else float("nan"),
        "reward_delta_median": statistics.median(deltas) if deltas else float("nan"),
        "n_same_reward": same_reward,
        "n_blind_better": blind_better,
        "n_vanilla_better": vanilla_better,
        "fraction_same_first_action": same_first_action / n if n else float("nan"),
        "first_divergence_mean": statistics.fmean(first_divs) if first_divs else float("nan"),
        "first_divergence_median": (
            statistics.median(first_divs) if first_divs else float("nan")
        ),
        "action_jaccard_mean": (
            statistics.fmean(full_seq_jaccards) if full_seq_jaccards else float("nan")
        ),
        "asin_jaccard_mean": (
            statistics.fmean(asin_overlap) if asin_overlap else float("nan")
        ),
        "vanilla_total_parse_failed_steps": parse_fail_v,
        "blind_total_parse_failed_steps": parse_fail_b,
    }

    out_path = Path(f"runs/phase2_image_blind_comparison{args.out_suffix}.json")
    out_path.write_text(json.dumps(summary, indent=2, default=str))

    fig_dir = Path("docs/figures")
    fig_dir.mkdir(parents=True, exist_ok=True)

    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), dpi=150)
    ax = axes[0]
    if first_divs:
        ax.hist(first_divs, bins=range(0, max(first_divs) + 2), edgecolor="black")
    ax.set_xlabel("first-divergence step")
    ax.set_ylabel("paired episodes")
    ax.set_title("Phase 2d: vanilla vs image-blind first divergence")
    ax.grid(alpha=0.3)

    ax = axes[1]
    ax.hist(deltas, bins=20, edgecolor="black")
    ax.set_xlabel("reward delta (blind − vanilla)")
    ax.set_ylabel("paired episodes")
    ax.set_title("Phase 2d: reward delta distribution")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    out_fig = fig_dir / f"phase2_image_blind_first_divergence{args.out_suffix}.png"
    fig.savefig(out_fig)
    plt.close(fig)

    print()
    print("=== headline ===")
    for k, val in summary.items():
        if isinstance(val, float):
            print(f"  {k}: {val:.4f}")
        else:
            print(f"  {k}: {val}")
    print()
    print(f"wrote {out_path}")
    print(f"wrote {out_fig}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
