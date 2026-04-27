"""Phase C5 — paired sign-test for two condition pairs at each budget.

Comparisons
-----------
1. `vanilla` vs `budget_prompt`   — does prompt-level budget conditioning
                                    (system prompt + per-turn header)
                                    move reward at fixed B?
2. `image_blind` vs `vanilla`     — does the image modality contribute?
                                    (positive Δ ⇒ vanilla > image_blind ⇒
                                    images help; this comparison is signed
                                    with image_blind as A and vanilla as B,
                                    so reported `mean_delta` is
                                    image_blind − vanilla.)

Pairing
-------
Each task is run in both conditions at the same B with `session=str(task_idx)`.
We pair on `session` (string) — the runner promises this. Tasks present in
only one condition are dropped from that pair (warning printed).

Sign-test
---------
- For each pair we compute `delta = condA.final_reward - condB.final_reward`.
- Wins / ties / losses: count of (delta > 0), (delta == 0), (delta < 0).
- Two-sided binomial sign-test on the differing pairs only
  (`scipy.stats.binomtest(n_pos, n_pos+n_neg, p=0.5, alternative="two-sided")`).
- Reward delta CI: mean ± 1.96 × sem.

Outputs
-------
- `--out-summary` JSON (default `runs/sweep_phase_c/paired_summary.json`)
  with per (comparison, B) the stats above, plus discovered cells.
- `docs/figures/paired_vanilla_vs_budget_prompt.png` — bar chart Δreward by B,
  error bars = 95% CI, p-value annotated above each bar.
- `docs/figures/paired_image_blind_vs_vanilla.png` — same shape.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Optional

from scipy.stats import binomtest


COMPARISONS = [
    # (label, conditionA, conditionB)  delta = A - B
    ("vanilla_vs_budget_prompt", "vanilla", "budget_prompt"),
    ("image_blind_vs_vanilla", "image_blind", "vanilla"),
]
FIGURE_NAME = {
    "vanilla_vs_budget_prompt": "paired_vanilla_vs_budget_prompt.png",
    "image_blind_vs_vanilla": "paired_image_blind_vs_vanilla.png",
}


def _latest_utc_subdir(cell_dir: Path) -> Optional[Path]:
    if not cell_dir.is_dir():
        return None
    candidates = [
        p
        for p in cell_dir.iterdir()
        if p.is_dir()
        and (p / "trajectories.jsonl").exists()
        and (p / "trajectories.jsonl").stat().st_size > 0
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.name)


def _load_rows(cell_dir: Path) -> tuple[Optional[Path], list[dict]]:
    utc = _latest_utc_subdir(cell_dir)
    if utc is None:
        return None, []
    rows: list[dict] = []
    with (utc / "trajectories.jsonl").open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return utc, rows


def _pair_key(row: dict) -> str:
    """Pair on session (string). Falls back to str(task_idx) if session missing."""
    s = row.get("session")
    if s is not None:
        return str(s)
    return str(row.get("task_idx"))


def _index_by_session(rows: list[dict]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for r in rows:
        out[_pair_key(r)] = r
    return out


def discover_budgets(runs_dir: Path) -> list[int]:
    """Union of B values present across all conditions."""
    bs: set[int] = set()
    if not runs_dir.is_dir():
        return []
    for cond_dir in runs_dir.iterdir():
        if not cond_dir.is_dir():
            continue
        for cell_dir in cond_dir.iterdir():
            if not cell_dir.is_dir() or not cell_dir.name.startswith("b"):
                continue
            try:
                bs.add(int(cell_dir.name[1:]))
            except ValueError:
                continue
    return sorted(bs)


def compute_pair_stats(
    rows_a: list[dict], rows_b: list[dict]
) -> dict:
    """Returns sign-test + delta stats given two lists of trajectory rows."""
    idx_a = _index_by_session(rows_a)
    idx_b = _index_by_session(rows_b)
    common = sorted(set(idx_a) & set(idx_b), key=lambda s: (len(s), s))
    deltas: list[float] = []
    for s in common:
        ra = float(idx_a[s].get("final_reward", 0.0))
        rb = float(idx_b[s].get("final_reward", 0.0))
        deltas.append(ra - rb)

    n = len(deltas)
    n_pos = sum(1 for d in deltas if d > 0)
    n_neg = sum(1 for d in deltas if d < 0)
    n_zero = n - n_pos - n_neg

    if n_pos + n_neg > 0:
        try:
            res = binomtest(k=n_pos, n=n_pos + n_neg, p=0.5, alternative="two-sided")
            p_value = float(res.pvalue)
        except Exception:
            p_value = float("nan")
    else:
        p_value = float("nan")

    if n > 0:
        mean_delta = float(sum(deltas) / n)
        # sample standard deviation (ddof=1) when n>1
        if n > 1:
            var = sum((d - mean_delta) ** 2 for d in deltas) / (n - 1)
            sem = math.sqrt(var / n)
        else:
            sem = float("nan")
        ci_half = 1.96 * sem if not math.isnan(sem) else float("nan")
    else:
        mean_delta = float("nan")
        sem = float("nan")
        ci_half = float("nan")

    return {
        "n_pairs": n,
        "n_only_a": len(set(idx_a) - set(idx_b)),
        "n_only_b": len(set(idx_b) - set(idx_a)),
        "n_pos": n_pos,
        "n_neg": n_neg,
        "n_zero": n_zero,
        "mean_delta": mean_delta,
        "sem_delta": sem,
        "ci_half_95": ci_half,
        "p_value_sign_test": p_value,
    }


def _find_cell(runs_dir: Path, cond: str, B: int) -> Path:
    return runs_dir / cond / f"b{B}"


def _format_p(p: float) -> str:
    if math.isnan(p):
        return "p=nan"
    if p < 0.001:
        return "p<0.001"
    return f"p={p:.3f}"


def _bar_plot(label: str, comp_results: list[dict], out_path: Path) -> None:
    import matplotlib.pyplot as plt

    rows = [r for r in comp_results if r["n_pairs"] > 0]
    if not rows:
        # still emit a placeholder figure so downstream automation has the file
        fig, ax = plt.subplots(figsize=(7, 4.5), dpi=150)
        ax.text(
            0.5, 0.5, f"no paired data for {label}", ha="center", va="center",
            transform=ax.transAxes,
        )
        ax.set_axis_off()
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return

    rows.sort(key=lambda r: r["budget"])
    xs = [r["budget"] for r in rows]
    means = [r["mean_delta"] for r in rows]
    cis = [r["ci_half_95"] if not math.isnan(r["ci_half_95"]) else 0.0 for r in rows]

    fig, ax = plt.subplots(figsize=(7, 4.5), dpi=150)
    bar_x = list(range(len(xs)))
    bars = ax.bar(bar_x, means, yerr=cis, capsize=5, color="tab:blue", alpha=0.75)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(bar_x)
    ax.set_xticklabels([f"B={b}" for b in xs])
    ax.set_ylabel("Δreward (mean, 95% CI)")
    ax.set_title(f"Paired comparison — {label}")
    ax.grid(alpha=0.3, axis="y")

    ymax_pos = max([m + c for m, c in zip(means, cis)] + [0.0])
    ymin_neg = min([m - c for m, c in zip(means, cis)] + [0.0])
    pad = max(0.05, 0.05 * (ymax_pos - ymin_neg))
    for i, r in enumerate(rows):
        annotation = f"{_format_p(r['p_value_sign_test'])}\nn={r['n_pairs']}"
        y = means[i] + cis[i] + pad if means[i] >= 0 else means[i] - cis[i] - pad * 2
        va = "bottom" if means[i] >= 0 else "top"
        ax.annotate(
            annotation,
            xy=(bar_x[i], y),
            ha="center",
            va=va,
            fontsize=8,
        )
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs-dir", type=Path, default=Path("runs/sweep_phase_c"))
    parser.add_argument(
        "--out-summary",
        type=Path,
        default=Path("runs/sweep_phase_c/paired_summary.json"),
    )
    parser.add_argument("--out-figures", type=Path, default=Path("docs/figures"))
    args = parser.parse_args()

    args.out_figures.mkdir(parents=True, exist_ok=True)
    args.out_summary.parent.mkdir(parents=True, exist_ok=True)

    budgets = discover_budgets(args.runs_dir)
    if not budgets:
        print(f"no cells under {args.runs_dir}", file=sys.stderr)
        return 2

    summary: dict = {"comparisons": {}, "runs_dir": str(args.runs_dir)}
    for label, cond_a, cond_b in COMPARISONS:
        per_b: list[dict] = []
        for B in budgets:
            cell_a = _find_cell(args.runs_dir, cond_a, B)
            cell_b = _find_cell(args.runs_dir, cond_b, B)
            utc_a, rows_a = _load_rows(cell_a)
            utc_b, rows_b = _load_rows(cell_b)
            if utc_a is None or utc_b is None:
                missing = []
                if utc_a is None:
                    missing.append(f"{cond_a}/b{B}")
                if utc_b is None:
                    missing.append(f"{cond_b}/b{B}")
                print(f"warn: missing cell(s) for {label} B={B}: {', '.join(missing)} — skipping")
                per_b.append(
                    {
                        "label": label,
                        "cond_a": cond_a,
                        "cond_b": cond_b,
                        "budget": B,
                        "n_pairs": 0,
                        "n_only_a": 0,
                        "n_only_b": 0,
                        "n_pos": 0,
                        "n_neg": 0,
                        "n_zero": 0,
                        "mean_delta": float("nan"),
                        "sem_delta": float("nan"),
                        "ci_half_95": float("nan"),
                        "p_value_sign_test": float("nan"),
                        "missing": missing,
                    }
                )
                continue
            stats = compute_pair_stats(rows_a, rows_b)
            stats.update(
                {
                    "label": label,
                    "cond_a": cond_a,
                    "cond_b": cond_b,
                    "budget": B,
                    "utc_a": str(utc_a),
                    "utc_b": str(utc_b),
                }
            )
            per_b.append(stats)
            print(
                f"  {label}  B={B:>2}  n={stats['n_pairs']:>3}  "
                f"+={stats['n_pos']}/0={stats['n_zero']}/-={stats['n_neg']}  "
                f"Δ={stats['mean_delta']:+.3f} ± {stats['ci_half_95']:.3f}  "
                f"{_format_p(stats['p_value_sign_test'])}"
            )
        summary["comparisons"][label] = per_b

        fig_path = args.out_figures / FIGURE_NAME[label]
        _bar_plot(label, per_b, fig_path)
        print(f"wrote {fig_path}")

    args.out_summary.write_text(json.dumps(summary, indent=2, default=str))
    print(f"\nwrote {args.out_summary}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
