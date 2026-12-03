"""Generate publication-grade IEEEtran vector PDF figures from verified results."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from mpl_toolkits.axes_grid1.inset_locator import inset_axes, mark_inset
from scipy.stats import spearmanr
from sklearn.metrics import precision_recall_curve

from src.contracts.e5_benchmark import generate_gas_vs_batch_plot
from src.models.phase4_xai import (
    compute_multi_baseline_shap_agreement,
    compute_oof_predictions_for_seed,
)

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif", "Times"],
        "mathtext.fontset": "stix",
        "axes.edgecolor": "#222222",
        "axes.linewidth": 0.85,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    }
)


def _fmt_p(val: float) -> str:
    if val < 1e-3:
        return f"{val:.1e}"
    return f"{val:.4f}"


def build_pr_curves_pdf(
    repo_root: Path,
    results_dir: Path,
    out_pdf: Path,
    *,
    oof_cache: dict[str, dict[str, Any]] | None = None,
) -> None:
    """Render pooled seed-42 OOF PR curves with high-recall zoom inset and 25-fold mean AP legend."""
    mc = pd.read_csv(results_dir / "model_comparison.csv").set_index("experiment")
    cache = oof_cache if oof_cache is not None else {}

    curve_specs = [
        ("E4b", "E4b: X-SPIDE + F-BIGRAM", "#0072B2", "-", 2.0),
        ("E4d", "E4d: X-SPIDE + F-BIGRAM + F-GSEM", "#D55E00", "--", 1.8),
        ("E3b", "E3b: F-BIGRAM only", "#009E73", "-.", 1.8),
        ("E4c", "E4c: X-SPIDE + F-GSEM", "#CC79A7", "-", 1.7),
        ("E1", "E1: 99 X-SPIDE baseline", "#333333", ":", 2.0),
        ("E3", "E3: F-GSTAT only", "#E69F00", "--", 1.8),
    ]

    for exp_id, *_ in curve_specs:
        if exp_id not in cache:
            cache[exp_id] = compute_oof_predictions_for_seed(
                repo_root, results_dir, exp_id, seed=42, compute_shap=False
            )

    fig, ax = plt.subplots(figsize=(6.4, 5.6))

    axins = inset_axes(
        ax,
        width="100%",
        height="100%",
        bbox_to_anchor=(0.09, 0.08, 0.43, 0.39),
        bbox_transform=ax.transAxes,
        loc="lower left",
        borderpad=0.0,
    )
    axins.set_xlim(0.68, 0.92)
    axins.set_ylim(0.65, 0.96)
    axins.set_title("High-Recall Regime", fontsize=9.5, pad=4)
    axins.grid(alpha=0.25, linestyle=":")
    axins.tick_params(labelsize=8.2)

    for exp_id, label, color, ls, lw in curve_specs:
        bundle = cache[exp_id]
        p, r, _ = precision_recall_curve(bundle["y"], bundle["oof_proba"])
        mean_ap = float(mc.loc[exp_id, "PR_AUC_mean"])
        ax.plot(r, p, color=color, linestyle=ls, linewidth=lw, label=f"{label} ({mean_ap:.4f})")
        axins.plot(r, p, color=color, linestyle=ls, linewidth=lw * 0.95)

    prevalence = float(cache["E1"]["y"].mean())
    ax.axhline(
        prevalence,
        color="#7f7f7f",
        linestyle=":",
        linewidth=1.1,
        label=f"No-skill prevalence ({prevalence:.3f})",
    )

    mark_inset(ax, axins, loc1=1, loc2=4, fc="none", ec="#777777", lw=0.8)

    ax.set_xlabel("Recall", fontsize=11)
    ax.set_ylabel("Precision", fontsize=11)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.02)
    ax.grid(alpha=0.25, linestyle=":")
    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.02),
        ncol=2,
        frameon=False,
        fontsize=8.6,
        columnspacing=1.2,
        handlelength=2.2,
    )
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_pdf, bbox_inches="tight")
    fig.savefig(out_pdf.with_suffix(".png"), dpi=220, bbox_inches="tight")
    plt.close(fig)


def build_delta_pr_auc_ci_pdf(results_dir: Path, out_pdf: Path) -> None:
    """Render forest plot of 8 pre-registered paired Delta PR-AUC tests with NB/Wilcoxon Holm columns."""
    stat_df = pd.read_csv(results_dir / "stat_tests.csv")
    prereg = stat_df[stat_df["test_suite"] == "preregistered_holm_8"].set_index("comparison")

    ordered_rows = [
        ("E4b vs E1", "E4b vs. E1  (+F-BIGRAM over baseline)"),
        ("E3c vs E3", "E3c vs. E3  (F-GSEM vs. F-GSTAT code-only)"),
        ("E4 vs E1", "E4 vs. E1  (+F-GSTAT over baseline)"),
        ("E4c vs E1", "E4c vs. E1  (+F-GSEM over baseline)"),
        ("E4d vs E4b", "E4d vs. E4b  (+F-GSEM atop F-BIGRAM)"),
        ("E2 vs E1", "E2 vs. E1  (In-fold RFECV vs. all 99)"),
        ("E4c vs E4b", "E4c vs. E4b  (F-GSEM vs. F-BIGRAM + base)"),
        ("E3c vs E3b", "E3c vs. E3b  (F-GSEM vs. F-BIGRAM code-only)"),
    ]

    fig = plt.figure(figsize=(11.4, 4.9))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.12, 1.0], wspace=0.04)
    ax = fig.add_subplot(gs[0, 0])
    ax_tbl = fig.add_subplot(gs[0, 1])

    n_rows = len(ordered_rows)
    y_positions = np.arange(n_rows)[::-1]

    ax.axvspan(-0.02, 0.02, color="#f0f0f0", zorder=0)
    ax.axvline(0.0, color="#222222", linestyle="--", linewidth=1.0, zorder=1)
    ax.axvline(0.02, color="#009E73", linestyle=":", linewidth=1.1, zorder=1)

    ax_tbl.set_xlim(0.0, 1.0)
    ax_tbl.set_ylim(-0.6, n_rows - 0.1)
    ax_tbl.axis("off")

    header_y = n_rows - 0.15
    ax_tbl.text(0.01, header_y, r"$\Delta$PR-AUC [95% NB CI]", fontsize=9.2, fontweight="bold", va="bottom")
    ax_tbl.text(0.51, header_y, r"$p_{\mathrm{Holm,\,NB}}$", fontsize=9.2, fontweight="bold", va="bottom", ha="center")
    ax_tbl.text(0.72, header_y, r"$p_{\mathrm{Holm,\,W}}$", fontsize=9.2, fontweight="bold", va="bottom", ha="center")
    ax_tbl.text(0.83, header_y, "Verdict", fontsize=9.2, fontweight="bold", va="bottom")
    ax_tbl.plot([0.0, 0.99], [n_rows - 0.35, n_rows - 0.35], color="#222222", linewidth=0.9)

    for y_pos, (comp_key, disp_label) in zip(y_positions, ordered_rows):
        r = prereg.loc[comp_key]
        delta = float(r["mean_delta"])
        lo = float(r["ci95_low"])
        hi = float(r["ci95_high"])
        p_nb = float(r.get("nb_p_holm", r["p_holm"]))
        p_w = float(r.get("wilcoxon_p_holm", r["p_holm"]))
        concl = str(r["conclusion"])

        if concl == "Confirmed Improvement":
            color, marker, short_v, bold = "#009E73", "D", "Confirmed", True
        elif hi < 0.0:
            color, marker, short_v, bold = "#D55E00", "s", "Neg. shift", p_nb < 0.05
        else:
            color, marker, short_v, bold = "#0072B2", "o", "Null", False

        ax.errorbar(
            delta,
            y_pos,
            xerr=[[max(0.0, delta - lo)], [max(0.0, hi - delta)]],
            fmt=marker,
            color=color,
            ecolor=color,
            elinewidth=1.8,
            capsize=3.8,
            markersize=6.0,
            zorder=3,
        )

        fw = "bold" if bold else "normal"
        ax_tbl.text(0.01, y_pos, f"{delta:+.4f} [{lo:+.4f}, {hi:+.4f}]", fontsize=8.8, fontweight=fw, va="center")
        ax_tbl.text(0.51, y_pos, _fmt_p(p_nb), fontsize=8.8, fontweight=fw, va="center", ha="center")
        ax_tbl.text(0.72, y_pos, _fmt_p(p_w), fontsize=8.8, va="center", ha="center")
        ax_tbl.text(0.83, y_pos, short_v, fontsize=8.8, fontweight="bold", color=color, va="center")

    ax.set_yticks(y_positions)
    ax.set_yticklabels([lbl for _, lbl in ordered_rows], fontsize=8.8)
    ax.set_ylim(-0.6, n_rows - 0.1)
    lo_min = float(prereg["ci95_low"].min())
    hi_max = float(prereg["ci95_high"].max())
    ax.set_xlim(min(-0.18, lo_min - 0.02), max(0.25, hi_max + 0.02))
    ax.set_xlabel(r"Paired $\Delta$PR-AUC (Model A $-$ Model B) with 95% Nadeau–Bengio CI ($\rho = 0.25$)", fontsize=9.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", alpha=0.2, linestyle=":")

    legend_handles = [
        Line2D([0], [0], color="#009E73", marker="D", lw=1.8, markersize=6, label=r"Confirmed ($\Delta \geq 0.02, \mathrm{CI}_{\mathrm{low}}>0, p_{\mathrm{Holm,NB}}<0.05$)"),
        Line2D([0], [0], color="#0072B2", marker="o", lw=1.8, markersize=6, label="No significant difference (CI overlaps 0)"),
        Line2D([0], [0], color="#D55E00", marker="s", lw=1.8, markersize=6, label=r"Negative shift ($\mathrm{CI}_{\mathrm{high}}<0$)"),
        Line2D([0], [0], color="#222222", linestyle="--", lw=1.0, label=r"Null ($\Delta = 0$)"),
        Line2D([0], [0], color="#009E73", linestyle=":", lw=1.2, label="MDE (+0.020)"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.56, 1.07),
        ncol=3,
        frameon=False,
        fontsize=8.5,
        columnspacing=1.2,
    )
    fig.subplots_adjust(top=0.84, bottom=0.14, left=0.28, right=0.99)
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_pdf, bbox_inches="tight")
    fig.savefig(out_pdf.with_suffix(".png"), dpi=220, bbox_inches="tight")
    plt.close(fig)


def build_shap_comparison_pdf(
    repo_root: Path,
    results_dir: Path,
    out_pdf: Path,
) -> dict[str, Any]:
    """Render two-panel Top-10 F-GSEM (E4c) vs Top-10 F-BIGRAM (E4b) TreeSHAP vector PDF."""
    xai = json.loads((results_dir / "xai_gsem_summary.json").read_text(encoding="utf-8"))
    gsem_top10 = xai["gsem_shap_ranking"][:10][::-1]

    e4b_bundle = compute_oof_predictions_for_seed(
        repo_root, results_dir, "E4b", seed=42, compute_shap=True
    )
    sv_4b = e4b_bundle["shap_values"]
    X_4b = e4b_bundle["X_eval"]
    bg_rows: list[dict[str, Any]] = []
    for j, col in enumerate(X_4b.columns):
        if not str(col).startswith("bigram__"):
            continue
        sv = sv_4b[:, j]
        xv = X_4b[col].to_numpy(dtype=np.float64)
        rho, _ = spearmanr(xv, sv)
        bg_rows.append(
            {
                "feature": str(col).removeprefix("bigram__"),
                "mean_abs_shap": float(np.mean(np.abs(sv))),
                "spearman_val_vs_shap": 0.0 if np.isnan(rho) else float(rho),
            }
        )
    bg_rows.sort(key=lambda r: r["mean_abs_shap"], reverse=True)
    bigram_top10 = bg_rows[:10][::-1]

    pos_color = "#c44e3a"
    neg_color = "#2f74a5"

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.7))

    for ax, rows, title, xlabel in [
        (ax1, gsem_top10, "(a) Top-10 F-GSEM CFG Descriptors", "Mean |SHAP| (log-odds impact, E4c OOF)"),
        (ax2, bigram_top10, "(b) Top-10 F-BIGRAM Idioms (E4b)", "Mean |SHAP| (log-odds impact, E4b OOF)"),
    ]:
        y_pos = np.arange(len(rows))
        vals = [float(r["mean_abs_shap"]) for r in rows]
        rhos = [float(r["spearman_val_vs_shap"]) for r in rows]
        labels = [str(r["feature"]) for r in rows]
        colors = [pos_color if rho >= 0 else neg_color for rho in rhos]

        ax.barh(y_pos, vals, color=colors, height=0.68, alpha=0.95)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(labels, fontsize=8.8)
        ax.set_xlabel(xlabel, fontsize=9.2)
        ax.set_title(title, fontsize=10.5, pad=8)
        max_v = max(vals) if vals else 0.1
        ax.set_xlim(0.0, max_v * 1.48)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.grid(axis="x", alpha=0.22, linestyle=":")

        for yp, v, rho in zip(y_pos, vals, rhos):
            ax.text(v + max_v * 0.02, yp, f"{v:.3f} ($\\rho$={rho:+.2f})", va="center", fontsize=8.3, color="#222222")

    legend_handles = [
        Patch(facecolor=pos_color, label=r"Higher feature value raises Ponzi risk ($\rho > 0$)"),
        Patch(facecolor=neg_color, label=r"Higher feature value lowers Ponzi risk ($\rho < 0$)"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.06),
        ncol=2,
        frameon=False,
        fontsize=9.2,
    )
    fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.94], w_pad=3.2)
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_pdf, bbox_inches="tight")
    fig.savefig(out_pdf.with_suffix(".png"), dpi=220, bbox_inches="tight")
    plt.close(fig)

    return {"e4b_top10_bigrams": bg_rows[:10]}


def build_gas_vs_batch_pdf(results_dir: Path, out_pdf: Path) -> None:
    """Render IEEE-style vector PDF (and synced PNG) of D3 scaling with verified Sepolia EIP-8037 overlays."""
    gas_df = pd.read_csv(results_dir / "E5_gas.csv")
    anvil = gas_df[gas_df["network"] == "anvil_pyevm"]
    sepolia = gas_df[gas_df["network"] == "sepolia"]

    d1_cancun = float(
        anvil[(anvil["variant"] == "D1") & (anvil["operation"] == "finalized_case_total")]["gas_per_case"].iloc[0]
    )
    d2_cancun = float(
        anvil[(anvil["variant"] == "D2") & (anvil["operation"] == "finalized_case_total")]["gas_per_case"].iloc[0]
    )
    d3_curve = anvil[
        (anvil["variant"] == "D3") & (anvil["operation"] == "batch_finalized_total")
    ].sort_values("batch_size")

    d1_sepolia = float(
        sepolia[(sepolia["variant"] == "D1") & (sepolia["operation"] == "finalized_case_total")]["gas_per_case"].iloc[0]
    )
    d3_sepolia_100 = float(
        sepolia[
            (sepolia["variant"] == "D3")
            & (sepolia["operation"] == "batch_finalized_total")
            & (sepolia["batch_size"] == 100)
        ]["gas_per_case"].iloc[0]
    )

    ns = d3_curve["batch_size"].astype(int).to_numpy()
    per_case = d3_curve["gas_per_case"].astype(float).to_numpy()

    fig, ax = plt.subplots(figsize=(6.4, 4.35))

    ax.axhline(
        d1_sepolia,
        color="#7A3E9D",
        linestyle=(0, (5, 2)),
        linewidth=1.55,
        label=f"D1 Sepolia EIP-8037 = {d1_sepolia:,.0f} gas",
        zorder=2,
    )
    ax.axhline(
        d1_cancun,
        color="#C44E3A",
        linestyle="-",
        linewidth=1.7,
        label=f"D1 Cancun / L2 = {d1_cancun:,.0f} gas",
        zorder=2,
    )
    ax.axhline(
        d2_cancun,
        color="#E69F00",
        linestyle="-.",
        linewidth=1.6,
        label=f"D2 Cancun = {d2_cancun:,.0f} gas",
        zorder=2,
    )
    ax.axhline(
        250_000,
        color="#6E4F3A",
        linestyle="--",
        linewidth=1.25,
        label="Pre-reg D1 ceiling = 250,000 gas",
        zorder=2,
    )
    ax.axhline(
        10_000,
        color="#009E73",
        linestyle=":",
        linewidth=1.8,
        label="Pre-reg D3 target = 10,000 gas/case",
        zorder=2,
    )

    ax.plot(
        ns,
        per_case,
        marker="o",
        linewidth=2.2,
        markersize=6.2,
        color="#0072B2",
        label="D3 Cancun / L2 (amortized / case)",
        zorder=4,
    )

    for x_val, y_val in zip(ns, per_case):
        if x_val == 1:
            ax.annotate(
                f"{y_val:,.0f}",
                xy=(x_val, y_val),
                xytext=(1.02, 740_000),
                ha="left",
                va="bottom",
                fontsize=8.6,
                fontweight="bold",
                color="#005282",
                arrowprops={"arrowstyle": "->", "color": "#0072B2", "lw": 0.9},
            )
            continue
        elif x_val == 100:
            xytext, va, ha = (x_val * 0.80, y_val * 0.56), "top", "right"
        elif x_val == 1000:
            xytext, va, ha = (x_val * 0.96, y_val * 1.75), "bottom", "right"
        else:
            xytext, va, ha = (x_val * 1.15, y_val * 1.28), "bottom", "left"
        ax.annotate(
            f"{y_val:,.0f}" if y_val >= 1000 else f"{y_val:,.1f}",
            xy=(x_val, y_val),
            xytext=xytext,
            ha=ha,
            va=va,
            fontsize=8.6,
            fontweight="bold",
            color="#005282",
        )

    ax.scatter(
        [100],
        [d3_sepolia_100],
        marker="D",
        s=52,
        color="#7A3E9D",
        edgecolor="white",
        linewidth=0.8,
        label=f"D3 Sepolia EIP-8037 ($N$=100) = {d3_sepolia_100:,.0f}",
        zorder=5,
    )
    ax.annotate(
        f"{d3_sepolia_100:,.0f}\n(Sepolia)",
        xy=(100, d3_sepolia_100),
        xytext=(145, d3_sepolia_100 * 1.65),
        ha="left",
        va="bottom",
        fontsize=8.3,
        fontweight="bold",
        color="#5E2A7E",
        arrowprops={"arrowstyle": "->", "color": "#7A3E9D", "lw": 0.9},
    )

    ax.axvspan(100, 1500, color="#009E73", alpha=0.07, zorder=0)
    ax.text(
        420,
        5_700,
        r"Target Zone ($N \geq 100$)",
        fontsize=8.3,
        color="#007253",
        ha="center",
    )

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(ns)
    ax.set_xticklabels([str(x) for x in ns], fontsize=9.2)
    ax.tick_params(axis="y", labelsize=9.2)
    ax.set_xlim(0.7, 1500)
    ax.set_ylim(180, d1_sepolia * 2.2)
    ax.grid(True, which="both", linestyle=":", alpha=0.32)
    ax.set_xlabel("Merkle Batch Size $N$ (cases per root)", fontsize=10.2)
    ax.set_ylabel("Amortized Gas per Finalized Case (log scale)", fontsize=10.2)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="lower left", fontsize=7.6, framealpha=0.95, edgecolor="#cccccc")

    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out_pdf, bbox_inches="tight")
    fig.savefig(out_pdf.with_suffix(".png"), dpi=220, bbox_inches="tight")
    plt.close(fig)


def build_multi_baseline_rq1_rq2_pdf(
    results_dir: Path,
    out_pdf: Path,
    out_png: Path | None = None,
) -> None:
    """Render two-panel IEEE vector PDF (and 300 DPI PNG) for multi-family RQ1 & RQ2 audit."""
    rq1_df = pd.read_csv(results_dir / "multi_baseline_rq1_leakage.csv").set_index("model_family")
    lgbm_stat = pd.read_csv(results_dir / "stat_tests.csv")
    lgbm_prereg = lgbm_stat[lgbm_stat["test_suite"] == "preregistered_holm_8"].set_index("comparison")
    multi_stat = pd.read_csv(results_dir / "multi_baseline_stat_tests.csv")
    multi_rq2 = multi_stat[multi_stat["test_suite"] == "within_family_rq2_pr_auc"].set_index("comparison")

    families: list[tuple[str, str, str]] = [
        ("lgbm", "LightGBM", "LightGBM"),
        ("xgb", "XGBoost", "XGBoost"),
        ("rf", "Random\nForest", "Random Forest"),
        ("mlp", "Tabular\nMLP", "Tabular MLP"),
    ]

    fig, (ax_a, ax_b) = plt.subplots(
        1,
        2,
        figsize=(11.8, 4.65),
        gridspec_kw={"width_ratios": [1.02, 1.15], "wspace": 0.28},
    )

    # Panel (a): RQ1 cross-family clone-leakage drop (E1_S0 vs E1)
    x = np.arange(len(families))
    width = 0.35
    s0_means = [float(rq1_df.loc[f, "E1_S0_PR_AUC_mean"]) for f, _, _ in families]
    s0_stds = [float(rq1_df.loc[f, "E1_S0_PR_AUC_std"]) for f, _, _ in families]
    e1_means = [float(rq1_df.loc[f, "E1_PR_AUC_mean"]) for f, _, _ in families]
    e1_stds = [float(rq1_df.loc[f, "E1_PR_AUC_std"]) for f, _, _ in families]
    deltas_leak = [float(rq1_df.loc[f, "Delta_PR_AUC_leak"]) for f, _, _ in families]

    bars_s0 = ax_a.bar(
        x - width / 2,
        s0_means,
        width=width,
        yerr=s0_stds,
        capsize=3.2,
        color="#56B4E9",
        edgecolor="#1F6E9C",
        linewidth=0.8,
        error_kw={"elinewidth": 1.2, "ecolor": "#1A3A4F"},
        label=r"$\mathrm{E1\_S0}$ (Random $5\times 5$)",
        zorder=3,
    )
    bars_e1 = ax_a.bar(
        x + width / 2,
        e1_means,
        width=width,
        yerr=e1_stds,
        capsize=3.2,
        color="#0072B2",
        edgecolor="#003E63",
        linewidth=0.8,
        error_kw={"elinewidth": 1.2, "ecolor": "#0A2538"},
        label=r"$\mathrm{E1}$ (Grouped $5\times 5$)",
        zorder=3,
    )

    for bar, mean_val in zip(bars_s0, s0_means):
        ax_a.text(
            bar.get_x() + bar.get_width() / 2.0,
            0.774,
            f"{mean_val:.3f}",
            ha="center",
            va="bottom",
            fontsize=8.0,
            fontweight="bold",
            color="#0B2E42",
            zorder=4,
        )
    for bar, mean_val in zip(bars_e1, e1_means):
        ax_a.text(
            bar.get_x() + bar.get_width() / 2.0,
            0.774,
            f"{mean_val:.3f}",
            ha="center",
            va="bottom",
            fontsize=8.0,
            fontweight="bold",
            color="white",
            zorder=4,
        )

    for idx, (m0, sd0, m1, sd1, d_leak) in enumerate(
        zip(s0_means, s0_stds, e1_means, e1_stds, deltas_leak)
    ):
        top_y = max(m0 + sd0, m1 + sd1) + 0.007
        ax_a.text(
            idx,
            top_y,
            f"$\\Delta$={d_leak:+.4f}",
            ha="center",
            va="bottom",
            fontsize=8.4,
            fontweight="bold",
            color="#C44E3A",
            zorder=5,
        )

    ax_a.set_xticks(x)
    ax_a.set_xticklabels([lbl_a for _, lbl_a, _ in families], fontsize=9.2)
    ax_a.set_ylim(0.76, 0.968)
    ax_a.set_ylabel("PR-AUC (25-Fold Mean $\\pm$ SD)", fontsize=9.8)
    ax_a.set_title("(a) RQ1: Clone-Leakage Drop Across Model Families", fontsize=10.4, pad=36)
    ax_a.grid(axis="y", alpha=0.24, linestyle=":", zorder=0)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.02),
        ncol=2,
        frameon=False,
        fontsize=8.6,
        columnspacing=1.2,
    )

    # Panel (b): RQ2 within-family Delta PR-AUC with 95% Nadeau-Bengio CIs
    y_rows = np.arange(len(families))[::-1]
    ax_b.axvspan(-0.02, 0.02, color="#f0f0f0", zorder=0)
    ax_b.axvline(0.0, color="#222222", linestyle="--", linewidth=1.0, zorder=1)
    ax_b.axvline(0.02, color="#009E73", linestyle=":", linewidth=1.3, zorder=1)
    for sep_y in (0.5, 1.5, 2.5):
        ax_b.axhline(sep_y, color="#e3e3e3", linewidth=0.7, zorder=0)

    max_hi = 0.055
    for y_pos, (fam_id, _, _) in zip(y_rows, families):
        if fam_id == "lgbm":
            r_4b = lgbm_prereg.loc["E4b vs E1"]
            r_4c = lgbm_prereg.loc["E4c vs E1"]
        else:
            r_4b = multi_rq2.loc[f"{fam_id}_E4b vs {fam_id}_E1"]
            r_4c = multi_rq2.loc[f"{fam_id}_E4c vs {fam_id}_E1"]

        for offset, row, color, marker, text_color in [
            (0.16, r_4b, "#009E73", "D", "#006D4E"),
            (-0.16, r_4c, "#8E44AD", "o", "#5E2A7E"),
        ]:
            delta = float(row["mean_delta"])
            lo = float(row["ci95_low"])
            hi = float(row["ci95_high"])
            concl = str(row["conclusion"])
            max_hi = max(max_hi, hi)

            ax_b.errorbar(
                delta,
                y_pos + offset,
                xerr=[[max(0.0, delta - lo)], [max(0.0, hi - delta)]],
                fmt=marker,
                color=color,
                ecolor=color,
                elinewidth=1.8,
                capsize=3.6,
                markersize=5.6,
                zorder=4,
            )
            suffix = "*" if concl == "Confirmed Improvement" else ""
            ax_b.text(
                hi + 0.0020,
                y_pos + offset,
                f"{delta:+.4f}{suffix}",
                ha="left",
                va="center",
                fontsize=8.3,
                fontweight="bold" if suffix else "normal",
                color=text_color,
                zorder=5,
            )

    ax_b.set_yticks(y_rows)
    ax_b.set_yticklabels([lbl_b for _, _, lbl_b in families], fontsize=9.2)
    ax_b.set_ylim(-0.52, len(families) - 0.48)
    ax_b.set_xlim(-0.022, max(0.076, max_hi + 0.020))
    ax_b.set_xlabel(r"Paired $\Delta$PR-AUC vs. Family E1 (95% NB CI, $\rho = 0.25$)", fontsize=9.6)
    ax_b.set_title("(b) RQ2: Structural Gain (+F-BIGRAM vs. +F-GSEM)", fontsize=10.4, pad=36)
    ax_b.grid(axis="x", alpha=0.24, linestyle=":", zorder=0)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)

    legend_b = [
        Line2D([0], [0], color="#009E73", marker="D", lw=1.8, markersize=5.6, label=r"+F-BIGRAM (E4b vs. E1; *Confirmed)"),
        Line2D([0], [0], color="#8E44AD", marker="o", lw=1.7, markersize=5.4, label=r"+F-GSEM (E4c vs. E1; Null)"),
        Line2D([0], [0], color="#009E73", linestyle=":", lw=1.3, label="MDE (+0.020)"),
    ]
    ax_b.legend(
        handles=legend_b,
        loc="lower center",
        bbox_to_anchor=(0.48, 1.005),
        ncol=2,
        frameon=False,
        fontsize=8.1,
        columnspacing=1.0,
        handlelength=1.8,
    )

    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_pdf, bbox_inches="tight")
    fig.savefig(out_pdf.with_suffix(".png"), dpi=300, bbox_inches="tight")
    if out_png is not None:
        out_png.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description="Regenerate vector PDF paper figures from results.")
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument(
        "--only",
        nargs="*",
        default=None,
        help="Subset: pr, ci, shap, gas, multi_baseline, shap_agreement",
    )
    args = parser.parse_args()

    root = args.repo_root.resolve()
    results_dir = root / "results"
    paper_figs = root / "paper" / "figures"
    selected = set(args.only) if args.only else {"pr", "ci", "shap", "gas", "multi_baseline", "shap_agreement"}

    if "pr" in selected:
        build_pr_curves_pdf(root, results_dir, paper_figs / "pr_curves.pdf")
        print(f"Saved {paper_figs / 'pr_curves.pdf'}", flush=True)
    if "ci" in selected:
        build_delta_pr_auc_ci_pdf(results_dir, paper_figs / "delta_pr_auc_ci.pdf")
        print(f"Saved {paper_figs / 'delta_pr_auc_ci.pdf'}", flush=True)
    if "shap" in selected:
        info = build_shap_comparison_pdf(root, results_dir, paper_figs / "shap_gsem_importance.pdf")
        print(f"Saved {paper_figs / 'shap_gsem_importance.pdf'} (top bigram: {info['e4b_top10_bigrams'][0]['feature']})", flush=True)
    if "gas" in selected:
        build_gas_vs_batch_pdf(results_dir, paper_figs / "gas_vs_batch.pdf")
        print(f"Saved {paper_figs / 'gas_vs_batch.pdf'}", flush=True)
    if "multi_baseline" in selected:
        fig_png = root / "figures" / "multi_baseline_rq1_rq2.png"
        build_multi_baseline_rq1_rq2_pdf(
            results_dir,
            paper_figs / "multi_baseline_rq1_rq2.pdf",
            fig_png,
        )
        print(f"Saved {paper_figs / 'multi_baseline_rq1_rq2.pdf'} and {fig_png}", flush=True)
    if "shap_agreement" in selected:
        shap_json = results_dir / "multi_baseline_shap_agreement.json"
        summary = compute_multi_baseline_shap_agreement(
            root, results_dir, seed=42, fold=0, out_path=shap_json
        )
        e4b_xgb = summary["configs"]["E4b"]["pairwise_agreement"]["xgb_vs_lgbm"]["overall"]
        e4c_xgb = summary["configs"]["E4c"]["pairwise_agreement"]["xgb_vs_lgbm"]["overall"]
        print(
            f"Saved {shap_json} ("
            f"E4b xgb/lgbm rho={e4b_xgb['spearman_rho']:.3f}, top10={e4b_xgb['top10_overlap_count']}/10; "
            f"E4c xgb/lgbm rho={e4c_xgb['spearman_rho']:.3f}, top10={e4c_xgb['top10_overlap_count']}/10)",
            flush=True,
        )


if __name__ == "__main__":
    main()
