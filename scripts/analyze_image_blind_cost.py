"""Phase E1 — image-blind cost ablation on the Phase C3 sweep.

Reads `<runs-dir>/{vanilla,image_blind}/b<B>/<UTC>/trajectories.jsonl` for
every B that has both conditions, and produces:

- Paired (per session) token deltas — image_blind vs vanilla.
- `image_blind_token_savings.png` — % savings vs B (per-cell mean of
  `(vanilla_tokens − image_blind_tokens) / vanilla_tokens`, with paired
  fallback to per-cell aggregate when sessions don't pair).
- `image_blind_cost_comparison.png` — cost-of-pass(loose) vs B for both
  conditions (log Y).

Robust to missing cells: any B that lacks one or both conditions is dropped
with a warning. Empty input still produces well-formed (placeholder) figures.

Usage
-----
  uv run python scripts/analyze_image_blind_cost.py \
      --runs-dir runs/sweep_phase_c \
      --out-figures docs/figures \
      --out-summary runs/sweep_phase_c/image_blind_cost_summary.json
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Optional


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


def _index_by_session(rows: list[dict]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for r in rows:
        s = r.get("session")
        key = str(s) if s is not None else str(r.get("task_idx"))
        out[key] = r
    return out


def _safe_div(num: float, den: float) -> float:
    return num / den if den != 0 else float("inf")


def _safe_mean(xs: list[float]) -> float:
    return float(sum(xs) / len(xs)) if xs else float("nan")


def _row_total_tokens(row: dict) -> int:
    return int(row.get("total_prompt_tokens", 0)) + int(row.get("total_completion_tokens", 0))


def discover_budgets(runs_dir: Path, conds: list[str]) -> list[int]:
    bs: set[int] = set()
    for cond in conds:
        cond_dir = runs_dir / cond
        if not cond_dir.is_dir():
            continue
        for cell_dir in cond_dir.iterdir():
            if cell_dir.is_dir() and cell_dir.name.startswith("b"):
                try:
                    bs.add(int(cell_dir.name[1:]))
                except ValueError:
                    continue
    return sorted(bs)


def cost_of_pass_loose(rows: list[dict]) -> tuple[float, int, int]:
    """(cop, n_loose_success, n_total). cop = sum_total / n_succ."""
    if not rows:
        return float("nan"), 0, 0
    total_t = sum(_row_total_tokens(r) for r in rows)
    n_succ = sum(1 for r in rows if float(r.get("final_reward", 0.0)) > 0)
    return (
        total_t / n_succ if n_succ > 0 else float("inf"),
        n_succ,
        len(rows),
    )


def compute_per_b_stats(
    rows_v: list[dict], rows_ib: list[dict]
) -> dict:
    idx_v = _index_by_session(rows_v)
    idx_ib = _index_by_session(rows_ib)
    common = sorted(set(idx_v) & set(idx_ib), key=lambda s: (len(s), s))

    paired_savings_frac: list[float] = []  # (v - ib) / v per session
    paired_token_deltas: list[int] = []   # ib_tok - v_tok per session (negative ⇒ ib cheaper)
    for s in common:
        v_t = _row_total_tokens(idx_v[s])
        ib_t = _row_total_tokens(idx_ib[s])
        paired_token_deltas.append(ib_t - v_t)
        if v_t > 0:
            paired_savings_frac.append((v_t - ib_t) / v_t)

    mean_savings = _safe_mean(paired_savings_frac) if paired_savings_frac else float("nan")
    # Aggregate metric: primary number for the savings plot. Per-session mean
    # of `(v-ib)/v` is dominated by tiny-denominator outliers (sessions where
    # vanilla terminated cheaply). The aggregate `(mean_v - mean_ib) / mean_v`
    # is the headline % savings.
    mean_v_tokens = _safe_mean([float(_row_total_tokens(r)) for r in rows_v])
    mean_ib_tokens = _safe_mean([float(_row_total_tokens(r)) for r in rows_ib])
    if mean_v_tokens > 0:
        agg_savings_frac = (mean_v_tokens - mean_ib_tokens) / mean_v_tokens
    else:
        agg_savings_frac = float("nan")

    cop_v_loose, n_succ_v, n_v = cost_of_pass_loose(rows_v)
    cop_ib_loose, n_succ_ib, n_ib = cost_of_pass_loose(rows_ib)

    return {
        "n_paired": len(common),
        "n_only_vanilla": len(set(idx_v) - set(idx_ib)),
        "n_only_image_blind": len(set(idx_ib) - set(idx_v)),
        "mean_savings_frac": mean_savings,
        "agg_savings_frac": agg_savings_frac,
        "mean_token_delta_ib_minus_v": _safe_mean([float(d) for d in paired_token_deltas]),
        "mean_v_tokens": mean_v_tokens,
        "mean_ib_tokens": mean_ib_tokens,
        "cost_of_pass_loose_vanilla": cop_v_loose,
        "cost_of_pass_loose_image_blind": cop_ib_loose,
        "n_loose_success_vanilla": n_succ_v,
        "n_loose_success_image_blind": n_succ_ib,
        "n_vanilla": n_v,
        "n_image_blind": n_ib,
    }


def _savings_plot(per_b: list[dict], out_path: Path) -> None:
    import matplotlib.pyplot as plt

    rows = [r for r in per_b if not math.isnan(r["agg_savings_frac"])]
    fig, ax = plt.subplots(figsize=(7, 4.5), dpi=150)
    if not rows:
        ax.text(
            0.5, 0.5, "no paired data", ha="center", va="center", transform=ax.transAxes
        )
        ax.set_axis_off()
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return
    rows.sort(key=lambda r: r["budget"])
    xs = [r["budget"] for r in rows]
    ys = [r["agg_savings_frac"] * 100.0 for r in rows]
    ax.plot(xs, ys, "-o", color="tab:green", alpha=0.85, label="(vanilla − image_blind) / vanilla")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xlabel("env-step budget B")
    ax.set_ylabel("token savings (%)")
    ax.set_title("Image-blind token savings vs vanilla (per-cell mean)")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def _cop_plot(per_b: list[dict], out_path: Path) -> None:
    import matplotlib.pyplot as plt

    rows = [
        r
        for r in per_b
        if math.isfinite(r["cost_of_pass_loose_vanilla"])
        or math.isfinite(r["cost_of_pass_loose_image_blind"])
    ]
    fig, ax = plt.subplots(figsize=(7, 4.5), dpi=150)
    if not rows:
        ax.text(
            0.5, 0.5, "no data", ha="center", va="center", transform=ax.transAxes
        )
        ax.set_axis_off()
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return
    rows.sort(key=lambda r: r["budget"])
    xs = [r["budget"] for r in rows]
    ys_v = [r["cost_of_pass_loose_vanilla"] for r in rows]
    ys_ib = [r["cost_of_pass_loose_image_blind"] for r in rows]
    # Replace inf with NaN for plotting (gaps); matplotlib drops NaN in line
    def _scrub(ys: list[float]) -> list[float]:
        return [y if math.isfinite(y) else float("nan") for y in ys]

    ax.plot(xs, _scrub(ys_v), "-o", color="tab:blue", alpha=0.85, label="vanilla")
    ax.plot(xs, _scrub(ys_ib), "-o", color="tab:green", alpha=0.85, label="image_blind")
    ax.set_yscale("log")
    ax.set_xlabel("env-step budget B")
    ax.set_ylabel("cost-of-pass loose (total tokens / loose success, log)")
    ax.set_title("Image-blind cost-of-pass comparison vs vanilla")
    ax.grid(alpha=0.3, which="both")
    ax.legend()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs-dir", type=Path, default=Path("runs/sweep_phase_c"))
    parser.add_argument("--out-figures", type=Path, default=Path("docs/figures"))
    parser.add_argument(
        "--out-summary",
        type=Path,
        default=Path("runs/sweep_phase_c/image_blind_cost_summary.json"),
    )
    args = parser.parse_args()

    args.out_figures.mkdir(parents=True, exist_ok=True)
    args.out_summary.parent.mkdir(parents=True, exist_ok=True)

    budgets = discover_budgets(args.runs_dir, ["vanilla", "image_blind"])
    if not budgets:
        print(f"no cells under {args.runs_dir}", file=sys.stderr)

    per_b: list[dict] = []
    for B in budgets:
        cell_v = args.runs_dir / "vanilla" / f"b{B}"
        cell_ib = args.runs_dir / "image_blind" / f"b{B}"
        utc_v, rows_v = _load_rows(cell_v)
        utc_ib, rows_ib = _load_rows(cell_ib)
        if utc_v is None or utc_ib is None:
            missing = []
            if utc_v is None:
                missing.append(f"vanilla/b{B}")
            if utc_ib is None:
                missing.append(f"image_blind/b{B}")
            print(f"warn: B={B} missing {', '.join(missing)} — skipping")
            continue
        stats = compute_per_b_stats(rows_v, rows_ib)
        stats.update({"budget": B, "utc_vanilla": str(utc_v), "utc_image_blind": str(utc_ib)})
        per_b.append(stats)
        print(
            f"  B={B:>2}  n_paired={stats['n_paired']:>3}  "
            f"savings={stats['agg_savings_frac']*100:+.1f}%  "
            f"cop_v={stats['cost_of_pass_loose_vanilla']:.0f}  "
            f"cop_ib={stats['cost_of_pass_loose_image_blind']:.0f}"
        )

    summary_payload = {"runs_dir": str(args.runs_dir), "per_budget": per_b}
    args.out_summary.write_text(json.dumps(summary_payload, indent=2, default=str))
    print(f"\nwrote {args.out_summary}")

    savings_path = args.out_figures / "image_blind_token_savings.png"
    cop_path = args.out_figures / "image_blind_cost_comparison.png"
    _savings_plot(per_b, savings_path)
    _cop_plot(per_b, cop_path)
    print(f"wrote {savings_path}")
    print(f"wrote {cop_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
