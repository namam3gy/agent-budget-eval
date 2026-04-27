"""Phase D5 — architecture comparison analysis.

Reads `<runs-dir>/<arch>/b<B>/<UTC>/trajectories.jsonl` for each of the four
agent architectures (rule_based, hybrid, hybrid_option_aware, vanilla) at the
same env-step-budget, and produces:

- Per-architecture cell stats (cost-of-pass at 3 thresholds, mean tokens, etc.)
  in the same shape as `analyze_budget_sweep.py`.
- Paired (per session_idx) reward delta + sign-test for the four meaningful
  pair comparisons:
    rule_vs_hybrid       — does adding 1 LLM call help vs no LLM?
    hybrid_vs_hoa        — does adding option matching help?
    hoa_vs_vanilla       — does going full LLM-driven help vs hybrid+committer?
    rule_vs_vanilla      — extreme: 0 LLM vs full LLM
- `architecture_pareto.png`/`_medium.png`/`_strict.png` — 4-point Pareto
  curves keyed by architecture (cost-of-pass at threshold T on Y, success%
  at threshold T on X, log Y-axis).
- `architecture_paired_deltas.png` — bar chart of mean Δreward with 95% CI
  for the three primary pair comparisons (rule_vs_hybrid, hybrid_vs_hoa,
  hoa_vs_vanilla). p-values annotated.

Notes
-----
- We discover budgets by globbing under each arch dir; if architectures live
  in different `b<B>` cells, each arch's stats use its own B (mixed-budget
  comparisons would be confusing — assume the orchestrator pinned B).
- Pairs match on `session` (string from `_pair_key`), same convention as
  `analyze_paired_comparisons.py`.

Usage
-----
  uv run python scripts/analyze_architecture_comparison.py \
      --runs-dir runs/arch_comparison \
      --out-figures docs/figures \
      --out-summary runs/arch_comparison/summary.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Optional

from scipy.stats import binomtest


ARCH_ORDER = ["rule_based", "hybrid", "hybrid_option_aware", "vanilla"]
ARCH_COLORS = {
    "rule_based": "tab:gray",
    "hybrid": "tab:green",
    "hybrid_option_aware": "tab:orange",
    "vanilla": "tab:blue",
}
THRESHOLDS = [
    ("loose", lambda r: r > 0),
    ("medium", lambda r: r >= 0.5),
    ("strict", lambda r: r >= 1.0),
]
PAIRS = [
    # (label, arch_a, arch_b)  delta = A - B
    ("rule_vs_hybrid", "rule_based", "hybrid"),
    ("hybrid_vs_hoa", "hybrid", "hybrid_option_aware"),
    ("hoa_vs_vanilla", "hybrid_option_aware", "vanilla"),
    ("rule_vs_vanilla", "rule_based", "vanilla"),
]
PRIMARY_PAIRS = ("rule_vs_hybrid", "hybrid_vs_hoa", "hoa_vs_vanilla")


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


def _load_rows(cell_dir: Path) -> tuple[Optional[Path], list[dict], dict]:
    utc = _latest_utc_subdir(cell_dir)
    if utc is None:
        return None, [], {}
    rows: list[dict] = []
    with (utc / "trajectories.jsonl").open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    meta_path = utc / "meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    return utc, rows, meta


def _safe_div(num: float, den: float) -> float:
    return num / den if den > 0 else float("inf")


def _safe_mean(xs: list[float]) -> float:
    return float(sum(xs) / len(xs)) if xs else float("nan")


def _count_buy_now_episodes(rows: list[dict]) -> int:
    n = 0
    for r in rows:
        for s in r.get("steps", []):
            action = (s.get("action") or "").lower()
            if action.startswith("click[buy now"):
                n += 1
                break
    return n


def summarize_cell(architecture: str, budget: int, rows: list[dict]) -> dict:
    n = len(rows)
    rewards = [float(r.get("final_reward", 0.0)) for r in rows]
    n_steps = [int(r.get("n_steps", 0)) for r in rows]
    prompt_t = [int(r.get("total_prompt_tokens", 0)) for r in rows]
    comp_t = [int(r.get("total_completion_tokens", 0)) for r in rows]
    total_t = [p + c for p, c in zip(prompt_t, comp_t)]
    invalid = [int(r.get("invalid_action_count", 0)) for r in rows]
    n_done = sum(1 for r in rows if r.get("done"))
    n_buy_now = _count_buy_now_episodes(rows)

    n_succ: dict[str, int] = {}
    cop: dict[str, float] = {}
    succ_rate: dict[str, float] = {}
    sum_total = sum(total_t)
    for name, pred in THRESHOLDS:
        s = sum(1 for r in rewards if pred(r))
        n_succ[name] = s
        cop[name] = _safe_div(float(sum_total), float(s))
        succ_rate[name] = (s / n) if n else float("nan")

    return {
        "architecture": architecture,
        "budget": budget,
        "n_tasks": n,
        "mean_reward": _safe_mean(rewards),
        "loose_success": succ_rate["loose"],
        "medium_success": succ_rate["medium"],
        "strict_success": succ_rate["strict"],
        "n_loose_success": n_succ["loose"],
        "n_medium_success": n_succ["medium"],
        "n_strict_success": n_succ["strict"],
        "mean_prompt_tokens": _safe_mean([float(x) for x in prompt_t]),
        "mean_completion_tokens": _safe_mean([float(x) for x in comp_t]),
        "mean_total_tokens": _safe_mean([float(x) for x in total_t]),
        "sum_total_tokens": sum_total,
        "mean_env_steps": _safe_mean([float(x) for x in n_steps]),
        "n_done": n_done,
        "n_buy_now": n_buy_now,
        "n_invalid_total": sum(invalid),
        "mean_invalid_per_task": _safe_mean([float(x) for x in invalid]),
        "cost_of_pass_loose": cop["loose"],
        "cost_of_pass_medium": cop["medium"],
        "cost_of_pass_strict": cop["strict"],
    }


def _pair_key(row: dict) -> str:
    s = row.get("session")
    if s is not None:
        return str(s)
    return str(row.get("task_idx"))


def _index_by_session(rows: list[dict]) -> dict[str, dict]:
    return {_pair_key(r): r for r in rows}


def compute_pair_stats(rows_a: list[dict], rows_b: list[dict]) -> dict:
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


def discover_arch_cells(runs_dir: Path) -> dict[str, tuple[int, Path]]:
    """For each arch present, pick its (highest-numbered) b<B> cell. Returns
    a dict architecture -> (budget, cell_dir). Architectures with no cells
    are absent."""
    out: dict[str, tuple[int, Path]] = {}
    if not runs_dir.is_dir():
        return out
    for arch_dir in sorted(runs_dir.iterdir()):
        if not arch_dir.is_dir() or arch_dir.name not in ARCH_ORDER:
            continue
        # find b<B> cells with non-empty trajectories
        bcells: list[tuple[int, Path]] = []
        for cell_dir in arch_dir.iterdir():
            if not cell_dir.is_dir() or not cell_dir.name.startswith("b"):
                continue
            try:
                B = int(cell_dir.name[1:])
            except ValueError:
                continue
            if _latest_utc_subdir(cell_dir) is not None:
                bcells.append((B, cell_dir))
        if not bcells:
            continue
        # pick the highest-budget cell available (the comparison should pin
        # one B; if there are multiple, pick the most permissive)
        bcells.sort(key=lambda t: t[0], reverse=True)
        out[arch_dir.name] = bcells[0]
    return out


def _format_p(p: float) -> str:
    if math.isnan(p):
        return "p=nan"
    if p < 0.001:
        return "p<0.001"
    return f"p={p:.3f}"


def _pareto_plot(
    cells: list[dict],
    threshold_name: str,
    success_key: str,
    cop_key: str,
    out_path: Path,
    budget: Optional[int],
) -> None:
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7, 5), dpi=150)
    plotted = 0
    for arch in ARCH_ORDER:
        sub = [c for c in cells if c["architecture"] == arch]
        if not sub:
            continue
        c = sub[0]  # one cell per arch
        if not math.isfinite(c[cop_key]):
            continue
        x = c[success_key] * 100.0
        y = c[cop_key]
        ax.scatter(
            [x],
            [y],
            color=ARCH_COLORS.get(arch),
            s=80,
            alpha=0.85,
            edgecolors="black",
            linewidths=0.6,
            label=arch,
        )
        ax.annotate(
            arch,
            (x, y),
            textcoords="offset points",
            xytext=(7, 4),
            fontsize=8,
            color=ARCH_COLORS.get(arch),
        )
        plotted += 1

    ax.set_yscale("log")
    ax.set_xlabel(f"{threshold_name}-success rate (%)")
    ax.set_ylabel("cost-of-pass (total tokens / success, log)")
    title_b = f"B={budget}" if budget is not None else "B=?"
    ax.set_title(f"Architecture comparison at {title_b} ({threshold_name} threshold)")
    ax.grid(alpha=0.3, which="both")
    if plotted:
        ax.legend(loc="best", fontsize=8)
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def _paired_deltas_plot(
    pair_results: list[dict], out_path: Path, budget: Optional[int]
) -> None:
    import matplotlib.pyplot as plt

    rows = [r for r in pair_results if r["label"] in PRIMARY_PAIRS and r.get("n_pairs", 0) > 0]
    if not rows:
        fig, ax = plt.subplots(figsize=(7, 4.5), dpi=150)
        ax.text(
            0.5, 0.5, "no paired data", ha="center", va="center", transform=ax.transAxes
        )
        ax.set_axis_off()
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return

    # preserve PRIMARY_PAIRS ordering
    rows.sort(key=lambda r: PRIMARY_PAIRS.index(r["label"]))

    fig, ax = plt.subplots(figsize=(7, 4.5), dpi=150)
    bar_x = list(range(len(rows)))
    means = [r["mean_delta"] for r in rows]
    cis = [r["ci_half_95"] if not math.isnan(r["ci_half_95"]) else 0.0 for r in rows]
    ax.bar(bar_x, means, yerr=cis, capsize=5, color="tab:blue", alpha=0.75)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(bar_x)
    ax.set_xticklabels([r["label"] for r in rows], rotation=20, ha="right")
    ax.set_ylabel("Δreward = A − B (mean, 95% CI)")
    title_b = f"B={budget}" if budget is not None else "B=?"
    ax.set_title(f"Architecture paired comparisons at {title_b}")
    ax.grid(alpha=0.3, axis="y")

    ymax_pos = max([m + c for m, c in zip(means, cis)] + [0.0])
    ymin_neg = min([m - c for m, c in zip(means, cis)] + [0.0])
    pad = max(0.05, 0.05 * max(1e-9, ymax_pos - ymin_neg))
    for i, r in enumerate(rows):
        annotation = f"{_format_p(r['p_value_sign_test'])}\nn={r['n_pairs']}"
        y = (
            means[i] + cis[i] + pad
            if means[i] >= 0
            else means[i] - cis[i] - pad * 2
        )
        va = "bottom" if means[i] >= 0 else "top"
        ax.annotate(annotation, xy=(bar_x[i], y), ha="center", va=va, fontsize=8)
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def write_summary_md(
    cells: list[dict], pair_results: list[dict], path: Path, budget: Optional[int]
) -> None:
    cols = [
        "architecture",
        "budget",
        "n_tasks",
        "mean_reward",
        "loose_success",
        "medium_success",
        "strict_success",
        "mean_total_tokens",
        "mean_env_steps",
        "n_done",
        "n_buy_now",
        "cost_of_pass_loose",
        "cost_of_pass_medium",
        "cost_of_pass_strict",
    ]
    title_b = f"B={budget}" if budget is not None else "mixed B"
    lines = [
        f"# Architecture comparison summary ({title_b})",
        "",
        f"Total cells: {len(cells)}",
        "",
        "## Per-architecture stats",
        "",
        "| " + " | ".join(cols) + " |",
        "|" + "|".join(["---"] * len(cols)) + "|",
    ]
    by_arch = {c["architecture"]: c for c in cells}
    for arch in ARCH_ORDER:
        c = by_arch.get(arch)
        if c is None:
            continue
        row_vals: list[str] = []
        for col in cols:
            v = c[col]
            if isinstance(v, float):
                if math.isinf(v):
                    row_vals.append("inf")
                elif math.isnan(v):
                    row_vals.append("nan")
                elif col.startswith("cost_of_pass") or col == "mean_total_tokens":
                    row_vals.append(f"{v:.1f}")
                elif col.endswith("_success") or col == "mean_reward":
                    row_vals.append(f"{v:.3f}")
                else:
                    row_vals.append(f"{v:.2f}")
            else:
                row_vals.append(str(v))
        lines.append("| " + " | ".join(row_vals) + " |")
    lines.append("")

    lines.extend([
        "## Paired sign-tests (per session_idx)",
        "",
        "| pair (A vs B) | n | +/0/- | Δ mean | 95% CI half | p-value |",
        "|---|---|---|---|---|---|",
    ])
    for r in pair_results:
        if r["n_pairs"] == 0:
            lines.append(
                f"| {r['label']} | 0 | 0/0/0 | nan | nan | nan |"
            )
            continue
        lines.append(
            f"| {r['label']} | {r['n_pairs']} | "
            f"{r['n_pos']}/{r['n_zero']}/{r['n_neg']} | "
            f"{r['mean_delta']:+.3f} | {r['ci_half_95']:.3f} | "
            f"{_format_p(r['p_value_sign_test'])} |"
        )
    lines.append("")
    path.write_text("\n".join(lines))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs-dir", type=Path, default=Path("runs/arch_comparison"))
    parser.add_argument("--out-figures", type=Path, default=Path("docs/figures"))
    parser.add_argument(
        "--out-summary",
        type=Path,
        default=Path("runs/arch_comparison/summary.json"),
    )
    args = parser.parse_args()

    args.out_figures.mkdir(parents=True, exist_ok=True)
    args.out_summary.parent.mkdir(parents=True, exist_ok=True)

    arch_cells = discover_arch_cells(args.runs_dir)
    if not arch_cells:
        print(f"no architecture cells under {args.runs_dir}", file=sys.stderr)
        return 2

    # Single shared B if all architectures used the same budget. Otherwise
    # take the union; the figure title will note "mixed".
    budgets = {b for b, _ in arch_cells.values()}
    if len(budgets) == 1:
        shared_budget: Optional[int] = next(iter(budgets))
    else:
        shared_budget = None

    cells_summary: list[dict] = []
    rows_by_arch: dict[str, list[dict]] = {}
    for arch in ARCH_ORDER:
        if arch not in arch_cells:
            print(f"skip {arch}: no trajectories")
            continue
        B, cell_dir = arch_cells[arch]
        utc, rows, meta = _load_rows(cell_dir)
        if utc is None:
            print(f"skip {arch}/b{B}: no trajectories.jsonl found")
            continue
        rows_by_arch[arch] = rows
        s = summarize_cell(arch, B, rows)
        s["utc_dir"] = str(utc)
        s["meta_n_tasks"] = meta.get("n_tasks")
        cells_summary.append(s)
        print(
            f"  {arch:>22s} B={B:>2}  n={s['n_tasks']:>3}  "
            f"loose={s['loose_success']:.3f}  medium={s['medium_success']:.3f}  "
            f"strict={s['strict_success']:.3f}  "
            f"mean_tokens={s['mean_total_tokens']:.0f}  "
            f"cop_loose={s['cost_of_pass_loose']:.0f}"
        )

    pair_results: list[dict] = []
    for label, arch_a, arch_b in PAIRS:
        rows_a = rows_by_arch.get(arch_a, [])
        rows_b = rows_by_arch.get(arch_b, [])
        if not rows_a or not rows_b:
            print(f"skip pair {label}: missing one side ({arch_a} or {arch_b})")
            pair_results.append(
                {
                    "label": label,
                    "arch_a": arch_a,
                    "arch_b": arch_b,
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
                }
            )
            continue
        stats = compute_pair_stats(rows_a, rows_b)
        stats.update({"label": label, "arch_a": arch_a, "arch_b": arch_b})
        pair_results.append(stats)
        print(
            f"  {label:>22s}  n={stats['n_pairs']:>3}  "
            f"+={stats['n_pos']}/0={stats['n_zero']}/-={stats['n_neg']}  "
            f"Δ={stats['mean_delta']:+.3f} ± {stats['ci_half_95']:.3f}  "
            f"{_format_p(stats['p_value_sign_test'])}"
        )

    summary_payload = {
        "runs_dir": str(args.runs_dir),
        "shared_budget": shared_budget,
        "per_architecture": cells_summary,
        "paired_comparisons": pair_results,
    }
    args.out_summary.write_text(json.dumps(summary_payload, indent=2, default=str))
    print(f"\nwrote {args.out_summary}")

    md_path = args.runs_dir / "summary.md"
    write_summary_md(cells_summary, pair_results, md_path, shared_budget)
    print(f"wrote {md_path}")

    pareto_loose = args.out_figures / "architecture_pareto.png"
    pareto_medium = args.out_figures / "architecture_pareto_medium.png"
    pareto_strict = args.out_figures / "architecture_pareto_strict.png"
    paired_path = args.out_figures / "architecture_paired_deltas.png"

    _pareto_plot(
        cells_summary, "loose", "loose_success", "cost_of_pass_loose",
        pareto_loose, shared_budget,
    )
    _pareto_plot(
        cells_summary, "medium", "medium_success", "cost_of_pass_medium",
        pareto_medium, shared_budget,
    )
    _pareto_plot(
        cells_summary, "strict", "strict_success", "cost_of_pass_strict",
        pareto_strict, shared_budget,
    )
    _paired_deltas_plot(pair_results, paired_path, shared_budget)

    print(f"wrote {pareto_loose}")
    print(f"wrote {pareto_medium}")
    print(f"wrote {pareto_strict}")
    print(f"wrote {paired_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
