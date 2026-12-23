"""Generate the graphical abstract, frontmatter plates and figure registry offline."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs/manuscript/figures"
OUT = ROOT / "output/figures"
INK, TEAL, ORANGE, GREY, LIGHT = "#102942", "#00655e", "#b84f1b", "#5d7079", "#e8f0ef"


def load():
    return json.loads((ROOT / "data/measurements.json").read_text(encoding="utf-8"))["evidence"]


def clean(ax):
    ax.set_facecolor("white")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#b7c6cc")
    ax.tick_params(colors=INK, labelsize=9)


def box(ax, x, y, w, h, text, fc=LIGHT, ec=TEAL, fs=10, color=INK, weight="normal"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.02",
                                linewidth=1.4, edgecolor=ec, facecolor=fc, transform=ax.transAxes))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            color=color, weight=weight, transform=ax.transAxes)


def arrow(ax, xy1, xy2, color=TEAL):
    ax.add_patch(FancyArrowPatch(xy1, xy2, arrowstyle="-|>", mutation_scale=15, color=color,
                                 linewidth=1.8, transform=ax.transAxes))


def primary(a):
    return a["settings"]["primary-mask0.70-budget200"]["summary"]


def cover(a):
    s = primary(a)
    em, qy = s["exact_match"], s["query_yes_rate"]
    fig = plt.figure(figsize=(13.2, 8.0), facecolor="white")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.2, 1.0], width_ratios=[1.15, 1.0],
                          left=0.04, right=0.97, top=0.90, bottom=0.10, hspace=0.28, wspace=0.16)
    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    ax.text(0.0, 1.16, "PARTICIPATORY BUDGETING", transform=ax.transAxes, fontsize=10, color=TEAL, weight="bold")
    ax.text(0.0, 0.98, "Whose priorities remain\nuncertain after\nthe vote?", transform=ax.transAxes,
            fontsize=24, color=INK, weight="bold", va="top", linespacing=1.12)
    ax.text(0.0, 0.50, "All 20 Toulouse 2022 ballot sets (7,014 ballots, 199 projects).\n"
            "Synthetic ballot dropout hides cells; a sealed evaluator scores exact\n"
            "allocation match and coverage under a fixed greedy-approval rule.",
            transform=ax.transAxes, fontsize=10.5, color=GREY, va="top")
    box(ax, 0.02, 0.05, 0.27, 0.24, "20 districts\n7,014 ballots\n199 projects", fs=9.5)
    box(ax, 0.36, 0.05, 0.25, 0.24, "Greedy approval\nbudget check\n70% dropout", fc="#fff4ec", ec=ORANGE, fs=9.5)
    box(ax, 0.68, 0.05, 0.28, 0.24, "200 queries\nuniform vs\nuncertainty", fs=9.5)
    arrow(ax, (0.29, 0.17), (0.36, 0.17)); arrow(ax, (0.61, 0.17), (0.68, 0.17), color=ORANGE)
    ax = fig.add_subplot(gs[0, 1]); clean(ax)
    for i, (metric, label) in enumerate([("exact_match", "Exact allocation match"), ("query_yes_rate", "Query yes rate")]):
        vals = [s[metric]["uniform_mean"], s[metric]["uncertainty_mean"]]
        x = [i * 2.0, i * 2.0 + 0.7]
        bars = ax.bar(x, vals, width=0.65, color=[GREY, TEAL])
        for bar, v in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width() / 2, v + 0.01, f"{v:.3f}", ha="center", fontsize=8.5, color=INK)
        ax.text(i * 2.0 + 0.35, -0.075, label, ha="center", fontsize=8.5, color=INK)
    ax.set_xticks([]); ax.set_ylim(0, 0.95)
    ax.set_ylabel("Proportion", color=INK)
    ax.set_title("Primary setting (70% dropout, 200 queries)", color=INK, fontsize=11, loc="left")
    ax = fig.add_subplot(gs[1, 0]); clean(ax)
    metrics = [("exact_match", "Exact match"), ("jaccard", "Jaccard"), ("query_yes_rate", "Yes rate"),
               ("small_group_coverage_gap", "Small-group gap"), ("rare_group_coverage_gap", "Rare-group gap")]
    diffs = [s[m]["difference_uncertainty_minus_uniform"] for m, _ in metrics]
    lo = [s[m]["difference_uncertainty_minus_uniform"] - s[m]["ci95_low"] for m, _ in metrics]
    hi = [s[m]["ci95_high"] - s[m]["difference_uncertainty_minus_uniform"] for m, _ in metrics]
    y = list(range(len(metrics)))
    colors = [TEAL if s[m]["ci95_low"] > 0 or s[m]["ci95_high"] < 0 else GREY for m, _ in metrics]
    ax.errorbar(diffs, y, xerr=[lo, hi], fmt="o", color=TEAL, ecolor=GREY, capsize=3, lw=1.5, ms=6)
    ax.axvline(0, color="#b7c6cc", lw=1)
    ax.set_yticks(y, [label for _, label in metrics], fontsize=8.5)
    ax.set_xlabel("Uncertainty minus uniform (95% t interval)", color=INK)
    ax.set_title("Paired district differences", color=INK, fontsize=11, loc="left")
    ax = fig.add_subplot(gs[1, 1]); ax.axis("off")
    cg = s["small_group_coverage_gap"]
    box(ax, 0.0, 0.58, 1.0, 0.36,
        f"COVERAGE GAP (small groups)\ndifference {cg['difference_uncertainty_minus_uniform']:+.4f}\n"
        f"95% interval [{cg['ci95_low']:+.4f}, {cg['ci95_high']:+.4f}]", fc="#fff1e8", ec=ORANGE, fs=9.2)
    box(ax, 0.0, 0.10, 0.48, 0.38, "GATE\n20/20 allocations\nbudget-checkable", fs=9.0)
    box(ax, 0.52, 0.10, 0.48, 0.38, "SCOPE\none city/year\nsynthetic dropout", fs=9.0)
    fig.text(0.04, 0.025, "GNN Research Study 20 - Pabulib Toulouse 2022; synthetic missingness; no population-representation or causal claim.",
             fontsize=8.5, color=GREY)
    fig.savefig(FIG / "cover.png", dpi=150, facecolor="white"); plt.close(fig)


def design(a, p):
    fig, ax = plt.subplots(figsize=(12.0, 6.8), facecolor="white"); ax.axis("off")
    ax.text(0.0, 1.05, "Design at a glance", transform=ax.transAxes, fontsize=20, weight="bold", color=INK)
    box(ax, 0.02, 0.56, 0.29, 0.32,
        "DATA\n20 Toulouse 2022 districts\n7,014 complete ballots\n199 projects\nfixed greedy-approval rule", fs=9.3)
    box(ax, 0.36, 0.56, 0.29, 0.32,
        "SYNTHETIC MASKING\nballot dropout 50 / 70 / 85%\nindependent of votes\nfixed query budgets\n100 or 200 queries", fs=9.3)
    box(ax, 0.70, 0.56, 0.28, 0.32,
        "POLICIES\nuniform cell query\nuncertainty-targeted cell query\nbundle-aware posterior\nLaplace smoothing", fs=9.3)
    arrow(ax, (0.315, 0.72), (0.355, 0.72)); arrow(ax, (0.655, 0.72), (0.695, 0.72))
    box(ax, 0.02, 0.18, 0.46, 0.28,
        "GATES\nall 20 allocations budget-checkable\nsealed view invariant to hidden ballots\npublic traces contain no hidden cells", fs=9.6)
    box(ax, 0.52, 0.18, 0.46, 0.28,
        "OUTCOMES\nexact match; Jaccard overlap\nquery yes rate\ncoverage gaps for small / rare groups\npaired district intervals", fs=9.6)
    fig.text(0.02, 0.04, f"Districts: 20; primary paired worlds: 160; settings: {len(p['settings'])}; "
             f"t critical (df=19): {a['t_critical_df19']:.4f}.", fontsize=9, color=GREY)
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(FIG / "design.png", dpi=150, facecolor="white"); plt.close(fig)


def results(a):
    s = primary(a)
    fig, ax = plt.subplots(figsize=(12.0, 6.4), facecolor="white"); clean(ax)
    metrics = [("exact_match", "Exact match"), ("jaccard", "Jaccard"), ("query_yes_rate", "Query yes rate")]
    x = [0, 1, 2]
    vals_u = [s[m]["uniform_mean"] for m, _ in metrics]
    vals_i = [s[m]["uncertainty_mean"] for m, _ in metrics]
    bars1 = ax.bar([i - 0.18 for i in x], vals_u, width=0.34, color=GREY, label="uniform")
    bars2 = ax.bar([i + 0.18 for i in x], vals_i, width=0.34, color=TEAL, label="uncertainty")
    for bars in (bars1, bars2):
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.015, f"{bar.get_height():.3f}",
                    ha="center", fontsize=8, color=INK)
    ax.set_xticks(x, [label for _, label in metrics])
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Mean across 20 districts", color=INK)
    ax.set_title("Primary setting: 70% dropout, 200 queries, 8 paired replicates per district", color=INK, fontsize=11, loc="left")
    ax.legend(frameon=False, loc="upper right")
    fig.tight_layout(); fig.savefig(FIG / "results.png", dpi=150, facecolor="white"); plt.close(fig)


def sensitivity(a):
    fig, ax = plt.subplots(figsize=(12.0, 6.4), facecolor="white"); clean(ax)
    labels = ["50% / 200q", "70% / 200q", "85% / 200q", "70% / 100q"]
    keys = ["sensitivity-mask0.50-budget200", "primary-mask0.70-budget200", "sensitivity-mask0.85-budget200", "sensitivity-mask0.70-budget100"]
    u = [a["settings"][k]["summary"]["exact_match"]["uniform_mean"] for k in keys]
    i = [a["settings"][k]["summary"]["exact_match"]["uncertainty_mean"] for k in keys]
    x = list(range(len(keys)))
    b1 = ax.bar([xi - 0.18 for xi in x], u, width=0.34, color=GREY, label="uniform")
    b2 = ax.bar([xi + 0.18 for xi in x], i, width=0.34, color=TEAL, label="uncertainty")
    for bars in (b1, b2):
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.015, f"{bar.get_height():.3f}",
                    ha="center", fontsize=8, color=INK)
    ax.set_xticks(x, labels)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Exact allocation match", color=INK)
    ax.set_xlabel("Mask rate / query budget", color=INK)
    ax.set_title("Exact allocation match across dropout and budget settings", color=INK, fontsize=12, loc="left")
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout(); fig.savefig(FIG / "sensitivity.png", dpi=150, facecolor="white"); plt.close(fig)


def checks(a, p):
    fig, axes = plt.subplots(1, 2, figsize=(12.0, 6.4), facecolor="white")
    ax = axes[0]; clean(ax)
    s = primary(a)
    names = ["small_group_coverage_gap", "rare_group_coverage_gap", "all_voter_coverage_gap"]
    val = [s[n]["difference_uncertainty_minus_uniform"] for n in names]
    lo = [s[n]["difference_uncertainty_minus_uniform"] - s[n]["ci95_low"] for n in names]
    hi = [s[n]["ci95_high"] - s[n]["difference_uncertainty_minus_uniform"] for n in names]
    y = list(range(len(names)))
    ax.errorbar(val, y, xerr=[lo, hi], fmt="o", color=TEAL, ecolor=GREY, capsize=3, lw=1.5, ms=6)
    ax.axvline(0, color="#b7c6cc", lw=1)
    ax.set_yticks(y, ["Small-group gap", "Rare-group gap", "All-voter gap"])
    ax.set_xlabel("Uncertainty minus uniform (95% t interval)", color=INK)
    ax.set_title("Coverage-gap differences with intervals", color=INK, fontsize=11, loc="left")
    ax = axes[1]; ax.axis("off")
    rows = [
        ("Complete-ballot allocations", "20 / 20 budget-checkable"),
        ("Policy sealing", "invariant to hidden ballots"),
        ("Public traces", "no unqueried hidden approvals"),
        ("Primary paired worlds", "160"),
        ("Query budget primary", "200"),
        ("Mask rate primary", "0.70"),
    ]
    ax.text(0.0, 1.02, "Allocation, sealing and primary gates", transform=ax.transAxes, fontsize=12, weight="bold", color=INK)
    for idx, (k, v) in enumerate(rows):
        yy = 0.86 - idx * 0.14
        ax.text(0.02, yy, k, transform=ax.transAxes, fontsize=9.5, color=GREY)
        ax.text(0.98, yy, v, transform=ax.transAxes, fontsize=9.5, color=TEAL, weight="bold", ha="right")
    fig.tight_layout(); fig.savefig(FIG / "checks.png", dpi=150, facecolor="white"); plt.close(fig)


def registry():
    entries = [
        ("design.png", "fig:design", "Design at a glance: 20 Toulouse 2022 Pabulib district ballot sets (7,014 ballots, 199 projects); fixed greedy-approval rule; synthetic ballot dropout at 50%, 70% and 85%; 100- or 200-query budgets; uniform versus uncertainty-directed cell queries; and a sealed evaluator with evaluator-only small and rare preference groups."),
        ("results.png", "fig:results", "Primary setting (70% dropout, 200 queries): uniform versus uncertainty-directed exact allocation match, Jaccard overlap and query yes rate across 20 districts with 95% t intervals on paired district differences."),
        ("sensitivity.png", "fig:sensitivity", "Exact allocation match under uniform and uncertainty-directed querying across four dropout and query-budget settings (50%, 70% and 85% dropout at 200 queries; 70% dropout at 100 queries)."),
        ("checks.png", "fig:checks", "Allocation-rule and sealing gates: all 20 complete-ballot greedy allocations are budget-checkable, hidden-ballot policy choices are invariant to replacing unqueried ballots, and public traces contain no unqueried hidden approvals."),
    ]
    records = [{"filename": f, "caption": c, "label": l, "metadata": {"alt_text": c}, "generated_by": "scripts/illustrate.py"}
               for f, l, c in entries]
    FIG.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    (FIG / "figure_registry.json").write_text(json.dumps({"schema_version": "template-infrastructure-figure-registry-v1", "figures": records}, indent=2) + "\n", encoding="utf-8")
    for path in FIG.iterdir():
        if path.suffix in {".png", ".json"}:
            shutil.copyfile(path, OUT / path.name)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    ev = load(); a, p = ev["analysis.json"], ev["protocol.json"]
    cover(a); design(a, p); results(a); sensitivity(a); checks(a, p); registry()


if __name__ == "__main__":
    main()
