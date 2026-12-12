"""Paper-ready figure builders for IS355 Group 4 (DICTATOR) X-SPIDE-G.

Every figure is generated strictly from results/raw/ using the shared Okabe-Ito
style in paper_style.py: vector PDF + 300 dpi PNG, sized natively for the 12.2 cm
(4.803 in) Springer LNCS text width (`width=\\linewidth`), no internal titles,
>= 7.5-8 pt serif fonts at 1:1 print scale, distinct markers/linestyles/hatches
for B&W legibility, and explicit n and SD/CI labels.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.patches import Patch
from scipy import stats

from paper_style import COLORS, GREY, LINES, MARKERS, save, setup

KIT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = KIT_ROOT / "results" / "raw"

# Consistent colour/marker mapping across figures
SPLIT_STYLES = {
    "random": (COLORS[0], MARKERS[0], LINES[0]),
    "group_near": (COLORS[1], MARKERS[1], LINES[1]),
}


def _ci95_t(v: np.ndarray) -> float:
    return float(stats.t.ppf(0.975, len(v) - 1) * v.std(ddof=1) / np.sqrt(len(v)))


def _nb_ci95_paired(a: np.ndarray, b: np.ndarray, nb_ratio: float = 0.25) -> tuple[float, float]:
    d = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    se = float(d.std(ddof=1) * np.sqrt(1.0 / len(d) + nb_ratio))
    h = float(stats.t.ppf(0.975, len(d) - 1) * se)
    return float(d.mean()), h


def _nb_ci95_unpaired(a: np.ndarray, b: np.ndarray, rho: float = 0.25) -> tuple[float, float]:
    va = (1.0 / len(a) + rho) * float(np.var(a, ddof=1))
    vb = (1.0 / len(b) + rho) * float(np.var(b, ddof=1))
    se = float(np.sqrt(va + vb))
    df = ((va + vb) ** 2) / ((va**2) / (len(a) - 1) + (vb**2) / (len(b) - 1))
    h = float(stats.t.ppf(0.975, df=df) * se)
    return float(a.mean() - b.mean()), h


def fig_clone_leakage(_a: argparse.Namespace) -> None:
    """Random/near PR-AUC across 4 tested families; descriptive, different folds on the same corpus.

    The historical Fig_T1-01_clone_leakage_by_family ID is retained.
    """
    df = pd.read_csv(RAW_DIR / "T1-01_runs.csv")
    df = df[df["metric"] == "pr_auc"].copy()
    fams = [("lgbm", "LightGBM"), ("xgb", "XGBoost"), ("rf", "Random Forest"), ("mlp", "Tabular MLP")]

    fig, ax = setup("lncs", height_ratio=0.39)
    rng = np.random.default_rng(42)

    for i, (fam, _label) in enumerate(fams):
        v_rand = df[df["method"] == f"{fam}_E1_S0_random"]["value"].to_numpy()
        v_near = df[df["method"] == f"{fam}_E1"]["value"].to_numpy()

        x_r = i - 0.16
        x_n = i + 0.16
        c_r, m_r, _ = SPLIT_STYLES["random"]
        c_n, m_n, _ = SPLIT_STYLES["group_near"]

        ax.scatter(x_r + rng.uniform(-0.05, 0.05, len(v_rand)), v_rand, s=9, alpha=0.45, color=c_r, marker=m_r, linewidths=0)
        ax.scatter(x_n + rng.uniform(-0.05, 0.05, len(v_near)), v_near, s=9, alpha=0.45, color=c_n, marker=m_n, linewidths=0)

        ax.errorbar(
            x_r, v_rand.mean(), yerr=_ci95_t(v_rand), fmt=m_r, color=c_r, capsize=2.5, markersize=4.5,
            label="Random 5x5 (E1_S0)" if i == 0 else None,
        )
        ax.errorbar(
            x_n, v_near.mean(), yerr=_ci95_t(v_near), fmt=m_n, color=c_n, capsize=2.5, markersize=4.5,
            label="MinHash group_near (E1)" if i == 0 else None,
        )

        delta = v_near.mean() - v_rand.mean()
        ax.text(i, max(v_rand.max(), v_near.max()) + 0.006, f"{delta:+.3f}", ha="center", va="bottom", fontsize=7.5, color="#111827")

    ax.set_xticks(range(len(fams)), [lbl for _, lbl in fams])
    ax.set_ylabel("PR-AUC (test folds)")
    ax.set_ylim(0.742, 0.968)
    ax.legend(loc="lower left", bbox_to_anchor=(0.0, 0.10), ncol=2, fontsize=7.5)
    ax.text(
        0.99, 0.015, "y truncated; rand. ref=0.118; n=25/grp; mean ± 95% t-CI",
        transform=ax.transAxes, ha="right", va="bottom", fontsize=7.2, color=GREY,
    )
    save(fig, "Fig_T1-01_clone_leakage_by_family")


def fig_t1_02_methods(_a: argparse.Namespace) -> None:
    """Fig_T1-02_pr_auc_by_method: Per-fold PR-AUC (left) & paired NB Delta vs E1 (right) at LNCS width."""
    df = pd.read_csv(RAW_DIR / "T1-02_runs.csv")
    df = df[(df["model_family"] == "lgbm") & (df["metric"] == "pr_auc")].copy()
    order = ["E3", "E3c", "E1", "E4", "E4c", "E4b", "E3b", "E4d"]
    labels = {
        "E3": "E3 (GSTAT)",
        "E3c": "E3c (GSEM)",
        "E1": "E1 (Base)",
        "E4": "E4 (+GSTAT)",
        "E4c": "E4c (+GSEM)",
        "E4b": "E4b (+BIGR)",
        "E3b": "E3b (BIGR)",
        "E4d": "E4d (Fused)",
    }

    fig, (ax1, ax2) = setup("lncs", height_ratio=0.43, ncols=2)
    rng = np.random.default_rng(7)
    base_df = df[df["method"] == "E1"].sort_values(["seed", "fold"])
    base_vals = base_df["value"].to_numpy()

    for i, meth in enumerate(order):
        sub = df[df["method"] == meth].sort_values(["seed", "fold"])
        v = sub["value"].to_numpy()
        col = COLORS[0] if meth == "E1" else (COLORS[2] if meth in ("E3b", "E4b", "E4d") else (COLORS[1] if "c" in meth else COLORS[3]))
        mk = MARKERS[i % len(MARKERS)]
        ax1.scatter(v, i + rng.uniform(-0.18, 0.18, len(v)), s=7, alpha=0.45, color=col, marker=mk, linewidths=0)
        ax1.errorbar(v.mean(), i, xerr=_ci95_t(v), fmt=mk, color=col, capsize=2.2, markersize=4.0)

        if meth != "E1":
            d_mean, d_h = _nb_ci95_paired(v, base_vals, nb_ratio=0.25)
            ax2.errorbar(d_mean, i, xerr=d_h, fmt=mk, color=col, capsize=2.2, markersize=4.0)
        else:
            ax2.scatter([0.0], [i], color=col, marker=mk, s=20, zorder=3)

    ax1.axvline(0.118184, color=GREY, linestyle=":", linewidth=0.8)
    ax1.text(0.135, 0.35, "Rand.\n0.118", fontsize=7.2, color=GREY)
    ax1.set_yticks(range(len(order)), [labels[m] for m in order])
    ax1.set_xlabel("PR-AUC (n=25, 95% t-CI)")
    ax1.set_xlim(0.08, 0.96)

    ax2.axvline(0.0, color="#111827", linestyle="-", linewidth=0.8)
    ax2.axvline(0.020, color=COLORS[2], linestyle="--", linewidth=0.9, label="MDE (+0.020)")
    ax2.set_yticks(range(len(order)), [""] * len(order))
    ax2.set_xlabel("ΔPR-AUC vs E1 (95% NB CI)")
    ax2.legend(loc="lower left", fontsize=7.2)
    fig.subplots_adjust(wspace=0.07)
    save(fig, "Fig_T1-02_pr_auc_by_method")


def fig_multi_baseline_delta(_a: argparse.Namespace) -> None:
    """Fig_T1-02_multi_baseline_delta: Paired +F-BIGRAM (E4b) vs +F-GSEM (E4c) across 4 families."""
    df = pd.read_csv(RAW_DIR / "T1-02_runs.csv")
    df = df[df["metric"] == "pr_auc"].copy()
    fams = [("lgbm", "LightGBM"), ("xgb", "XGBoost"), ("rf", "Random Forest"), ("mlp", "Tabular MLP")]

    fig, ax = setup("lncs", height_ratio=0.38)
    for i, (fam, _label) in enumerate(fams):
        b_name = "E1" if fam == "lgbm" else f"{fam}_E1"
        c_b = "E4b" if fam == "lgbm" else f"{fam}_E4b"
        c_c = "E4c" if fam == "lgbm" else f"{fam}_E4c"
        vb = df[df["method"] == b_name].sort_values(["seed", "fold"])["value"].to_numpy()
        v4b = df[df["method"] == c_b].sort_values(["seed", "fold"])["value"].to_numpy()
        v4c = df[df["method"] == c_c].sort_values(["seed", "fold"])["value"].to_numpy()

        mb, hb = _nb_ci95_paired(v4b, vb, 0.25)
        mc, hc = _nb_ci95_paired(v4c, vb, 0.25)

        ax.errorbar(
            i - 0.14, mb, yerr=hb, fmt=MARKERS[2], color=COLORS[2], capsize=3, markersize=4.8,
            label="+F-BIGRAM (E4b vs E1)" if i == 0 else None,
        )
        ax.errorbar(
            i + 0.14, mc, yerr=hc, fmt=MARKERS[1], color=COLORS[1], capsize=3, markersize=4.8,
            label="+F-GSEM (E4c vs E1)" if i == 0 else None,
        )

    ax.axhline(0.0, color="#111827", linewidth=0.8)
    ax.axhline(0.020, color=COLORS[2], linestyle="--", linewidth=0.9, label="MDE (+0.020)")
    ax.set_xticks(range(len(fams)), [lbl for _, lbl in fams])
    ax.set_ylabel("ΔPR-AUC vs E1 (95% NB CI, n=25)")
    ax.set_xlim(-0.5, len(fams) - 0.5)
    ax.set_ylim(-0.016, 0.064)
    ax.legend(loc="upper left", ncol=2, fontsize=7.3)
    save(fig, "Fig_T1-02_multi_baseline_delta")


def fig_t2_ablation(_a: argparse.Namespace) -> None:
    """Fig_T2-01_ablation_delta: Ablation & sensitivity Delta PR-AUC with 95% NB CI."""
    df = pd.read_csv(RAW_DIR / "T2-01_runs.csv")
    pr = df[df["metric"] == "pr_auc"]

    specs = [
        ("E2 RFE vs E1 (paired)", "E2", "E1", True, COLORS[0], MARKERS[0]),
        ("S1 E1 exact vs near (unpaired)", "E1_S1_group_exact", "E1", False, COLORS[3], MARKERS[3]),
        ("S1 E4c exact vs near (unpaired)", "E4c_S1_group_exact", "E4c", False, COLORS[3], MARKERS[4]),
        ("S2 E1 CBOR strip vs raw (paired)", "E1_S2_cbor_stripped", "E1", True, COLORS[2], MARKERS[2]),
        ("S2 E4c raw CBOR vs strip (paired)", "E4c_S2_raw_cbor", "E4c", True, COLORS[2], MARKERS[1]),
        ("S2 E4c both strip vs E4c (paired)", "E4c_S2_cbor_stripped", "E4c", True, COLORS[2], MARKERS[5]),
        ("S4 E4b raw ops vs norm (paired)", "E4b_S4_raw_opcodes", "E4b", True, COLORS[4], MARKERS[0]),
        ("S4 E4c raw ops vs norm (paired)", "E4c_S4_raw_opcodes", "E4c", True, COLORS[4], MARKERS[1]),
    ]

    fig, ax = setup("lncs", height_ratio=0.56)
    for i, (_lbl, var, ref, paired, col, mk) in enumerate(specs):
        va = pr[pr["method"] == var].sort_values(["seed", "fold"])["value"].to_numpy()
        vb = pr[pr["method"] == ref].sort_values(["seed", "fold"])["value"].to_numpy()
        mean_d, h = _nb_ci95_paired(va, vb, 0.25) if paired else _nb_ci95_unpaired(va, vb, 0.25)
        ax.errorbar(mean_d, i, xerr=h, fmt=mk, color=col, capsize=2.5, markersize=4.5)
        ax.text(mean_d, i - 0.18, f"{mean_d:+.4f}", ha="center", va="bottom", fontsize=7.2, color="#111827")

    ax.axvline(0.0, color="#111827", linewidth=0.8)
    ax.set_yticks(range(len(specs)), [s[0] for s in specs])
    ax.set_ylim(len(specs) - 0.35, -0.75)
    ax.set_xlabel("ΔPR-AUC vs reference (n=25 folds; 95% Nadeau-Bengio CI)")
    save(fig, "Fig_T2-01_ablation_delta")


def fig_t2_shap(_a: argparse.Namespace) -> None:
    """Fig_T2-02_shap_top10_gsem: Top-10 F-GSEM OOF TreeSHAP features across 5 seeds (n=7,446)."""
    df = pd.read_csv(RAW_DIR / "T2-02_shap_ranking.csv").head(10).iloc[::-1].reset_index(drop=True)
    has_5seed = "mean_abs_shap_5seed_mean" in df.columns and "mean_abs_shap_5seed_sd" in df.columns
    fig, ax = setup("lncs", height_ratio=0.42)
    y = np.arange(len(df))
    for i, r in df.iterrows():
        pos = float(r["spearman_val_vs_shap"]) >= 0
        col = COLORS[1] if pos else COLORS[0]
        hatch = "//" if pos else ".."
        val = float(r["mean_abs_shap_5seed_mean"]) if has_5seed else float(r["mean_abs_shap"])
        sd = float(r["mean_abs_shap_5seed_sd"]) if has_5seed else 0.0
        ax.barh(
            i, val, xerr=sd if sd > 0 else None, color=col, edgecolor="#111827",
            linewidth=0.5, hatch=hatch, height=0.68, capsize=2.0, error_kw={"elinewidth": 0.9, "ecolor": "#111827"},
        )
        ax.text(val + sd + 0.005, i, f"r_s={r['spearman_val_vs_shap']:+.2f}", va="center", fontsize=7.2)

    handles = [
        Patch(facecolor=COLORS[1], edgecolor="#111827", linewidth=0.5, hatch="//", label="r_s > 0 (raises risk)"),
        Patch(facecolor=COLORS[0], edgecolor="#111827", linewidth=0.5, hatch="..", label="r_s < 0 (lowers risk)"),
    ]
    ax.axhline(4.5, color=GREY, linestyle="--", linewidth=0.8)
    ax.text(0.408, 4.68, "F-GSEM Top-5", fontsize=7.2, color=GREY, ha="right")
    ax.set_yticks(y, df["feature"].tolist())
    ax.set_xlim(0.0, 0.415)
    ax.set_xlabel("Mean |TreeSHAP| in log-odds (mean ± SD, n=5 seeds, 7,446 contracts)")
    ax.legend(handles=handles, loc="lower right", fontsize=7.3)
    save(fig, "Fig_T2-02_shap_top10_gsem")


def fig_gas(_a: argparse.Namespace) -> None:
    """Fig_T5-01_gas_per_record: Finalized gas per case vs batch size N (log-log)."""
    df = pd.read_csv(RAW_DIR / "T5-01_gas.csv")
    agg = df[df["function"].isin(["finalized_case_total", "batch_finalized_total"])].copy()

    series = [
        ("anvil_pyevm", "D3", "Cancun D3 Merkle", COLORS[2], MARKERS[2], LINES[0]),
        ("arbitrum-sepolia", "D3", "Arb. Sepolia D3", COLORS[5], MARKERS[3], LINES[1]),
        ("sepolia", "D3", "Measured Sepolia D3", COLORS[1], MARKERS[1], LINES[2]),
        ("anvil_pyevm", "D2", "Cancun D2 (N=1)", COLORS[3], MARKERS[4], "none"),
        ("anvil_pyevm", "D1", "Cancun D1 (N=1)", COLORS[0], MARKERS[0], "none"),
        ("sepolia", "D1", "Sepolia D1 (N=1)", COLORS[4], MARKERS[5], "none"),
    ]

    fig, ax = setup("lncs", height_ratio=0.45)
    for net, var, lbl, col, mk, ls in series:
        sub = agg[(agg["network"] == net) & (agg["variant"] == var)].sort_values("input_size")
        if sub.empty:
            continue
        ax.plot(sub["input_size"], sub["gas_per_case"], color=col, marker=mk, linestyle=ls, label=lbl, markersize=4.8)

    ax.axhline(10000, color=COLORS[2], linestyle="--", linewidth=0.9, label="Target <= 10k/case")
    ax.axhline(21000, color=GREY, linestyle=":", linewidth=0.9, label="21k base tx min.")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks([1, 10, 100, 1000], ["1", "10", "100", "1000"])
    ax.set_xlabel("Batch size N (cases per finalized batch)")
    ax.set_ylabel("Finalized gas / case (gas, log)")
    ax.set_ylim(250, 3.5e6)
    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.02),
        fontsize=6.8,
        ncol=3,
        frameon=False,
        columnspacing=0.9,
        handletextpad=0.4,
    )
    save(fig, "Fig_T5-01_gas_per_record")


def fig_latency(_a: argparse.Namespace) -> None:
    """Fig_T5-02_latency_ecdf: ECDF of live D1.attest confirmation latency (Sepolia vs Arb Sepolia)."""
    df = pd.read_csv(RAW_DIR / "T5-02_latency.csv")
    fig, ax = setup("lncs", height_ratio=0.46)
    styles = [
        ("sepolia", "Ethereum Sepolia (n=30, med=10.56 s)", COLORS[0], LINES[0], MARKERS[0]),
        ("arbitrum-sepolia", "Arbitrum Sepolia (n=30, med=1.21 s)", COLORS[2], LINES[1], MARKERS[2]),
    ]
    for net, lbl, col, ls, mk in styles:
        x = np.sort(df.loc[df["network"] == net, "latency_s"].to_numpy())
        y = np.arange(1, len(x) + 1) / len(x)
        ax.step(x, y, where="post", color=col, linestyle=ls, label=lbl)
        ax.scatter(x, y, color=col, marker=mk, s=10, alpha=0.65)

    ax.axhline(0.95, color=GREY, linewidth=0.7, linestyle=":")
    ax.axhline(0.50, color=GREY, linewidth=0.7, linestyle="--")
    ax.axvline(12.0, color=COLORS[1], linewidth=0.8, linestyle="-.", label="Sepolia 1-slot ref. (12.0 s)")
    ax.text(12.15, 0.95, "p95", va="center", fontsize=7.2, color=GREY)
    ax.text(12.15, 0.50, "p50", va="center", fontsize=7.2, color=GREY)
    ax.set_xlabel("Confirmation latency to 1 receipt (seconds)")
    ax.set_ylabel("Empirical CDF (fraction of txs)")
    ax.set_xlim(0.5, 13.5)
    ax.legend(loc="center", bbox_to_anchor=(0.46, 0.72), fontsize=7.3)
    save(fig, "Fig_T5-02_latency_ecdf")


def fig_runtime(_a: argparse.Namespace) -> None:
    """Fig_T7-01_extraction_runtime: Stagewise extraction median and p95 latency (n=7,446)."""
    df = pd.read_csv(RAW_DIR / "T7-01_runtime.csv")
    stages = ["gstat", "bigram", "disasm", "gsem", "end_to_end"]
    labels = {
        "gstat": "F-GSTAT (16-d)",
        "bigram": "F-BIGRAM",
        "disasm": "CBOR + Disasm",
        "gsem": "F-GSEM (15-d CFG)",
        "end_to_end": "End-to-End Total",
    }
    sub = df.set_index("stage").loc[stages].reset_index()
    fig, ax = setup("lncs", height_ratio=0.46)
    y = np.arange(len(sub))
    for i, r in sub.iterrows():
        ax.plot([r["median_ms"], r["p95_ms"]], [i, i], color=COLORS[0], linewidth=2.0, zorder=2)
        ax.scatter([r["median_ms"]], [i], color=COLORS[0], marker=MARKERS[0], s=30, zorder=3, label="Median (ms)" if i == 0 else None)
        ax.scatter([r["p95_ms"]], [i], color=COLORS[1], marker=MARKERS[1], s=30, zorder=3, label="p95 (ms)" if i == 0 else None)
        ax.text(r["p95_ms"] + 1.5, i, f"{r['median_ms']:.1f} / {r['p95_ms']:.1f} ms", va="center", fontsize=7.2)

    ax.axvline(100.0, color=COLORS[2], linestyle="--", linewidth=0.9, label="Target p95 < 100 ms")
    ax.set_yticks(y, [labels[s] for s in sub["stage"]])
    ax.set_xlim(0.0, 114.0)
    ax.set_xlabel("Extraction latency per contract (ms; n=7,446 S_code, 0 errors)")
    ax.legend(loc="lower right", bbox_to_anchor=(0.88, 0.04), fontsize=7.3)
    save(fig, "Fig_T7-01_extraction_runtime")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in (
        "clone-leakage",
        "runs",
        "multi-baseline",
        "ablation",
        "shap",
        "gas",
        "latency",
        "runtime",
        "all",
    ):
        sub.add_parser(name)
    a = p.parse_args()
    builders = {
        "clone-leakage": fig_clone_leakage,
        "runs": fig_t1_02_methods,
        "multi-baseline": fig_multi_baseline_delta,
        "ablation": fig_t2_ablation,
        "shap": fig_t2_shap,
        "gas": fig_gas,
        "latency": fig_latency,
        "runtime": fig_runtime,
    }
    if a.cmd == "all":
        for fn in builders.values():
            fn(a)
    else:
        builders[a.cmd](a)


if __name__ == "__main__":
    main()
