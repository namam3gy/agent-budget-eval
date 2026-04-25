"""㉜: Decompose Phase 3b's B=2 step-1 LLM action by kind, and check whether
re-search (vs ASIN-reselection) is the action that drives ㉘'s "iteration
harms" effect.

For each of the 100 sessions paired between Phase 3b B=1 and B=2:
  - classify the B=2 step-1 LLM action: re-search / click ASIN / other
  - for each kind, count better/same/worse vs B=1 baseline
  - run a two-sided sign test on better vs worse
  - if re-search, also check whether the new query is shorter than the
    original goal-derived query (information-discarding hypothesis)

Output:
  runs/phase3b_b2_action_breakdown.json
  runs/phase3b_b2_action_breakdown.txt

Run:
  uv run python scripts/analyze_b2_action_breakdown.py
"""
from __future__ import annotations

import json
import re
from collections import Counter
from math import comb
from pathlib import Path


ASIN_RE = re.compile(r"^click\[b[0-9a-z]{9}\]$")


def load(path: Path) -> dict[str, dict]:
    return {json.loads(line)["session"]: json.loads(line) for line in path.open()}


def classify(action: str) -> str:
    al = action.lower()
    if action.startswith("search["):
        return "re-search"
    if ASIN_RE.match(al):
        return "click ASIN"
    if al.startswith("click[back to search"):
        return "back to search"
    if al.startswith("click[buy now"):
        return "buy now"
    if al.startswith("click[next"):
        return "next page"
    if al.startswith("click[< prev"):
        return "prev page"
    if al.startswith("click["):
        return "click option/spec"
    return "other"


def two_sided_sign_p(better: int, worse: int) -> float:
    n = better + worse
    if n == 0:
        return 1.0
    extreme = max(better, worse)
    p_one = sum(comb(n, k) for k in range(extreme, n + 1)) / (2**n)
    return min(2 * p_one, 1.0)


def main() -> int:
    b1 = load(Path("runs/phase3b_option_aware/20260425T174949Z_b1/trajectories.jsonl"))
    b2 = load(Path("runs/phase3b_option_aware/20260425T175213Z_b2/trajectories.jsonl"))
    common = sorted(set(b1) & set(b2), key=int)

    by_kind: dict[str, dict[str, int]] = {}
    re_search_query_len = {"shorter": 0, "same": 0, "longer": 0}
    re_search_examples: list[dict] = []

    for s in common:
        if len(b2[s]["steps"]) < 2:
            continue
        a1 = b2[s]["steps"][1]["action"]
        kind = classify(a1)
        by_kind.setdefault(kind, {"better": 0, "same": 0, "worse": 0})
        d = b2[s]["final_reward"] - b1[s]["final_reward"]
        if abs(d) < 1e-6:
            by_kind[kind]["same"] += 1
        elif d > 0:
            by_kind[kind]["better"] += 1
        else:
            by_kind[kind]["worse"] += 1

        if kind == "re-search":
            q0 = b2[s]["steps"][0]["action"][len("search["):-1]
            q1 = a1[len("search["):-1]
            if len(q1) < len(q0):
                re_search_query_len["shorter"] += 1
            elif len(q1) > len(q0):
                re_search_query_len["longer"] += 1
            else:
                re_search_query_len["same"] += 1
            if len(re_search_examples) < 5:
                re_search_examples.append({
                    "session": s,
                    "step0_query": q0,
                    "step1_query": q1,
                    "b1_reward": b1[s]["final_reward"],
                    "b2_reward": b2[s]["final_reward"],
                    "delta_chars": len(q1) - len(q0),
                })

    summary = {
        "n_sessions_paired": len(common),
        "by_action_kind": {},
        "re_search_query_length": re_search_query_len,
        "re_search_examples": re_search_examples,
    }

    lines = ["Phase 3b B=2 step-1 action × outcome breakdown (㉜)", ""]
    lines.append(f"{'action':<22} {'better':>7} {'same':>6} {'worse':>7} {'p (two-sided)':>16}")
    for kind in sorted(by_kind, key=lambda k: -(by_kind[k]["better"] + by_kind[k]["worse"])):
        c = by_kind[kind]
        b, w = c["better"], c["worse"]
        p = two_sided_sign_p(b, w)
        summary["by_action_kind"][kind] = {**c, "p_two_sided": p}
        lines.append(
            f"{kind:<22} {b:>7} {c['same']:>6} {w:>7} {p:>16.4f}"
        )

    lines.extend([
        "",
        "Of the re-searches, query-length vs the original step-0 query:",
        f"  shorter: {re_search_query_len['shorter']}",
        f"  same:    {re_search_query_len['same']}",
        f"  longer:  {re_search_query_len['longer']}",
        "",
        "Sample re-searches:",
    ])
    for ex in re_search_examples:
        lines.append(
            f"  session {ex['session']}: B=1={ex['b1_reward']:.2f} B=2={ex['b2_reward']:.2f} "
            f"Δlen={ex['delta_chars']:+d}"
        )
        lines.append(f"    step 0: {ex['step0_query'][:90]}")
        lines.append(f"    step 1: {ex['step1_query'][:90]}")

    Path("runs/phase3b_b2_action_breakdown.json").write_text(
        json.dumps(summary, indent=2)
    )
    Path("runs/phase3b_b2_action_breakdown.txt").write_text("\n".join(lines))
    print("\n".join(lines))
    print()
    print("wrote runs/phase3b_b2_action_breakdown.json")
    print("wrote runs/phase3b_b2_action_breakdown.txt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
