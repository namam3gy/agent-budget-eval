"""Phase 3b paired analysis: B=1 vs B=2 — does iteration *harm* strict success?

advisor flagged that strict success of 47 / 40 / 44 / 44 (B=1 / 2 / 4 / 8)
isn't "iteration is noise" — the 7-point drop at B=2 specifically suggests
the agent's LLM-driven 2nd action degrades the fallback's first-ASIN choice.

This script walks the same 100 sessions in both runs, asks per-session
"did the B=2 episode reward beat, match, or lose to the B=1 episode?", and
emits the asymmetry.
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path


def load_traj(run: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    with (run / "trajectories.jsonl").open() as f:
        for line in f:
            r = json.loads(line)
            out[str(r["session"])] = r
    return out


def main() -> int:
    runs = {
        1: Path("runs/phase3b_option_aware/20260425T174949Z_b1"),
        2: Path("runs/phase3b_option_aware/20260425T175213Z_b2"),
        4: Path("runs/phase3b_option_aware/20260425T175459Z_b4"),
        8: Path("runs/phase3b_option_aware/20260425T175921Z_b8"),
    }
    trajs = {B: load_traj(p) for B, p in runs.items()}

    print("Phase 3b paired comparison: each row vs B=1 baseline")
    print()
    print(f"{'B vs B=1':>9} | {'better':>6} {'same':>6} {'worse':>6} | {'mean Δ':>8}")
    base = trajs[1]
    for B in [2, 4, 8]:
        other = trajs[B]
        common = sorted(set(base) & set(other), key=int)
        deltas: list[float] = []
        better = same = worse = 0
        strict_better = strict_worse = 0
        for s in common:
            r1 = base[s]["final_reward"]
            r2 = other[s]["final_reward"]
            d = r2 - r1
            deltas.append(d)
            if abs(d) < 1e-6:
                same += 1
            elif d > 0:
                better += 1
            else:
                worse += 1
            # strict-specific
            if r1 < 1.0 and r2 >= 1.0:
                strict_better += 1
            if r1 >= 1.0 and r2 < 1.0:
                strict_worse += 1
        print(
            f"  B={B:>2}    | {better:>6} {same:>6} {worse:>6} | {statistics.fmean(deltas):>+8.4f}  "
            f"strict: gained {strict_better}, lost {strict_worse}"
        )

    # also examine which sessions changed strict status
    print()
    print("Per-session strict change at B=2 vs B=1:")
    other = trajs[2]
    common = sorted(set(base) & set(other), key=int)
    gained_at_b2 = []
    lost_at_b2 = []
    for s in common:
        r1 = base[s]["final_reward"]
        r2 = other[s]["final_reward"]
        if r1 < 1.0 and r2 >= 1.0:
            gained_at_b2.append((s, r1, r2))
        if r1 >= 1.0 and r2 < 1.0:
            lost_at_b2.append((s, r1, r2))
    print(f"  gained strict at B=2: {len(gained_at_b2)}  → sessions {[s for s, _, _ in gained_at_b2]}")
    print(f"  lost strict at B=2:   {len(lost_at_b2)}  → sessions {[s for s, _, _ in lost_at_b2]}")

    out_path = Path("runs/phase3b_paired.json")
    payload = {
        "base": str(runs[1]),
        "compared": {str(B): str(p) for B, p in runs.items() if B != 1},
        "gained_strict_at_b2": [
            {"session": s, "b1_reward": r1, "b2_reward": r2}
            for s, r1, r2 in gained_at_b2
        ],
        "lost_strict_at_b2": [
            {"session": s, "b1_reward": r1, "b2_reward": r2}
            for s, r1, r2 in lost_at_b2
        ],
    }
    out_path.write_text(json.dumps(payload, indent=2))
    print(f"\nwrote {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
