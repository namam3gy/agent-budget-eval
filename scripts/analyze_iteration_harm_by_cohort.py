"""㉞: cohort-stratified ㉘ analysis. Heritage ⑪ predicted "budget hurts
easy / saves hard". Phase 2 cohort analysis (㉕) found a small effect at
the prompt level. Here we ask the same question for ㉘'s "iteration
harms" finding: does iteration harm zi-known sessions more than
zi-unknown? In other words, is the LLM's harmful re-search particularly
costly when the goal was already inferable from BM25-first?

Cohort definition (from `runs/phase0e_baseline/<UTC>/sufficiency.jsonl`):
  zi-known: loose-threshold sufficiency_point == 0 (n=70)
  zi-unknown: otherwise (n=30)

For Phase 3b B=1 vs B=2 paired comparison, stratify by cohort:
  - zi-known sessions: how many better/same/worse?
  - zi-unknown sessions: same?
  - Run sign tests in each cohort.

Output:
  runs/phase3b_iteration_harm_by_cohort.json
  runs/phase3b_iteration_harm_by_cohort.txt
"""
from __future__ import annotations

import json
from collections import defaultdict
from math import comb
from pathlib import Path


def load_rewards(path: Path) -> dict[str, float]:
    return {
        json.loads(line)["session"]: json.loads(line)["final_reward"]
        for line in path.open()
    }


def two_sided_p(better: int, worse: int) -> float:
    n = better + worse
    if n == 0:
        return 1.0
    extreme = max(better, worse)
    p_one = sum(comb(n, k) for k in range(extreme, n + 1)) / (2**n)
    return min(2 * p_one, 1.0)


def main() -> int:
    suff_path = Path("runs/phase0e_baseline/20260425T141316Z/sufficiency.jsonl")
    cohort: dict[str, str] = {}
    with suff_path.open() as f:
        for line in f:
            o = json.loads(line)
            sp = o["sufficiency_point"]["loose_any_match"]
            cohort[o["session"]] = "zi-known" if sp == 0 else "zi-unknown"

    n_zi_known = sum(1 for v in cohort.values() if v == "zi-known")
    n_zi_unknown = sum(1 for v in cohort.values() if v == "zi-unknown")
    print(f"cohort sizes: zi-known={n_zi_known}, zi-unknown={n_zi_unknown}")

    runs = {
        1: Path("runs/phase3b_option_aware/20260425T174949Z_b1/trajectories.jsonl"),
        2: Path("runs/phase3b_option_aware/20260425T175213Z_b2/trajectories.jsonl"),
        4: Path("runs/phase3b_option_aware/20260425T175459Z_b4/trajectories.jsonl"),
        8: Path("runs/phase3b_option_aware/20260425T175921Z_b8/trajectories.jsonl"),
    }
    rewards = {B: load_rewards(p) for B, p in runs.items()}

    rows: list[dict] = []
    for B in [2, 4, 8]:
        if B not in rewards:
            continue
        common = sorted(set(rewards[1]) & set(rewards[B]), key=int)
        for cname in ("zi-known", "zi-unknown"):
            sess = [s for s in common if cohort.get(s) == cname]
            better = sum(1 for s in sess if rewards[B][s] - rewards[1][s] > 1e-6)
            worse  = sum(1 for s in sess if rewards[1][s] - rewards[B][s] > 1e-6)
            same   = len(sess) - better - worse
            mean_delta = (
                sum(rewards[B][s] - rewards[1][s] for s in sess) / len(sess)
                if sess else 0.0
            )
            rows.append({
                "B": B,
                "cohort": cname,
                "n": len(sess),
                "better": better,
                "same": same,
                "worse": worse,
                "mean_delta": round(mean_delta, 4),
                "sign_test_two_sided_p": round(two_sided_p(better, worse), 4),
            })

    payload = {
        "cohort_sizes": {"zi-known": n_zi_known, "zi-unknown": n_zi_unknown},
        "rows": rows,
    }
    Path("runs/phase3b_iteration_harm_by_cohort.json").write_text(
        json.dumps(payload, indent=2)
    )

    lines = [
        "Phase 3b paired comparison vs B=1, stratified by zi-known/unknown cohort (㉞)",
        "",
        f"{'B':>3} {'cohort':<10} {'n':>3} {'better':>6} {'same':>6} {'worse':>6} {'mean Δ':>8} {'p two-sided':>12}",
    ]
    for r in rows:
        lines.append(
            f"  B={r['B']:>1} {r['cohort']:<10} {r['n']:>3} "
            f"{r['better']:>6} {r['same']:>6} {r['worse']:>6} "
            f"{r['mean_delta']:>+8.4f} {r['sign_test_two_sided_p']:>12.4f}"
        )

    Path("runs/phase3b_iteration_harm_by_cohort.txt").write_text("\n".join(lines))
    print("\n".join(lines))
    print()
    print("wrote runs/phase3b_iteration_harm_by_cohort.{json,txt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
