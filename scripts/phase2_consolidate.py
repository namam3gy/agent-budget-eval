"""Phase 2 paper-table consolidation: one CSV-shaped roll-up + Markdown for insights.

Pulls together (Phase 0e baseline, Phase 2 sweep, Phase 2 image-blind) into a
single normalized table that can be pasted into the insights doc. The table
is keyed by (condition, B) and reports: n_done, n_self_commit, n_fallback,
mean_reward, cost_of_pass at three thresholds, fallback_rate.

Usage:
  uv run python scripts/phase2_consolidate.py
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path
from typing import Optional


_RUN_RE = re.compile(r".*_b(\d+)$")


def latest_under(base: Path) -> Optional[Path]:
    if not base.exists():
        return None
    cs = [p for p in base.iterdir() if p.is_dir() and (p / "trajectories.jsonl").exists()]
    return max(cs, key=lambda p: p.name) if cs else None


def load_traj(run: Path) -> list[dict]:
    with (run / "trajectories.jsonl").open() as f:
        return [json.loads(line) for line in f]


def metrics(rows: list[dict]) -> dict:
    n = len(rows)
    if not n:
        return {}
    rewards = [r["final_reward"] for r in rows]
    total_t = sum(r["total_prompt_tokens"] + r["total_completion_tokens"] for r in rows)
    n_loose = sum(1 for r in rows if r["done"] and r["final_reward"] > 0)
    n_medium = sum(1 for r in rows if r["done"] and r["final_reward"] >= 0.5)
    n_strict = sum(1 for r in rows if r["done"] and r["final_reward"] >= 1.0)
    n_done = sum(1 for r in rows if r["done"])
    n_self = sum(1 for r in rows if r["done"] and not r.get("commit_fallback_done"))
    n_fallback = sum(1 for r in rows if r.get("commit_fallback_done"))
    return {
        "n": n,
        "n_done": n_done,
        "n_self_commit": n_self,
        "n_fallback": n_fallback,
        "n_loose": n_loose,
        "n_medium": n_medium,
        "n_strict": n_strict,
        "mean_reward": statistics.fmean(rewards),
        "median_reward": statistics.median(rewards),
        "tokens_total": total_t,
        "tokens_per_episode": total_t / n,
        "cost_of_pass_loose": total_t / max(n_loose, 1),
        "cost_of_pass_medium": total_t / max(n_medium, 1),
        "cost_of_pass_strict": total_t / max(n_strict, 1),
        "fallback_rate": n_fallback / n,
    }


def discover_phase2(base: Path) -> dict[tuple[str, int], Path]:
    out: dict[tuple[str, int], Path] = {}
    for cond_dir in base.glob("phase2_*"):
        if cond_dir.name in {"phase2_image_blind"}:
            continue
        if not cond_dir.is_dir():
            continue
        condition = cond_dir.name.removeprefix("phase2_")
        for run in cond_dir.iterdir():
            m = _RUN_RE.match(run.name)
            if not m or not (run / "trajectories.jsonl").exists():
                continue
            B = int(m.group(1))
            key = (condition, B)
            if key not in out or run.name > out[key].name:
                out[key] = run
    return out


def main() -> int:
    base = Path("runs")
    rows: list[dict] = []

    # Phase 0e baseline
    p0e = latest_under(base / "phase0e_baseline")
    if p0e is not None:
        m = metrics(load_traj(p0e))
        m.update({"condition": "phase0e_vanilla", "budget": "15", "run": str(p0e)})
        rows.append(m)

    # Phase 2 sweep
    runs = discover_phase2(base)
    for (cond, B), run in sorted(runs.items()):
        m = metrics(load_traj(run))
        m.update({"condition": cond, "budget": str(B), "run": str(run)})
        rows.append(m)

    # Phase 2 image-blind
    blind = latest_under(base / "phase2_image_blind")
    if blind is not None:
        m = metrics(load_traj(blind))
        m.update({"condition": "image_blind_vanilla", "budget": "15", "run": str(blind)})
        rows.append(m)

    # Print table
    cols = [
        "condition",
        "budget",
        "n",
        "n_done",
        "n_self_commit",
        "n_fallback",
        "mean_reward",
        "n_loose",
        "n_medium",
        "tokens_per_episode",
        "cost_of_pass_loose",
        "cost_of_pass_medium",
        "fallback_rate",
    ]
    print("| " + " | ".join(cols) + " |")
    print("|" + "|".join("---" for _ in cols) + "|")
    for r in rows:
        cells: list[str] = []
        for c in cols:
            v = r.get(c, "")
            if isinstance(v, float):
                if "rate" in c:
                    cells.append(f"{v:.2f}")
                elif "cost_of_pass" in c or "tokens" in c:
                    cells.append(f"{v:,.0f}")
                else:
                    cells.append(f"{v:.3f}")
            else:
                cells.append(str(v))
        print("| " + " | ".join(cells) + " |")

    out_path = Path("runs/phase2_consolidated.json")
    out_path.write_text(json.dumps(rows, indent=2, default=str))
    print(f"\nwrote {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
