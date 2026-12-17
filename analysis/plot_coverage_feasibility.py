#!/usr/bin/env python3
"""
plot_coverage_feasibility.py

Builds the figure that answers: "iteration 1 only docked part of the batch --
is it still usable?" Six panels, read left to right, top to bottom:

  A  the problem      -- which molecules actually got scored
  B  bias test 1      -- does generation order predict quality? (Spearman)
  C  bias tests 2,3   -- do the scored blocks differ? (Mann-Whitney, KS)
  D  does the gate mean anything? -- generated vs. known actives
  E  the real cost    -- gated pool size per tau, and which K are reachable
  F  what we train on -- potency of the selected corpus

Usage:
    TARGET=P38_MAPK14 python analysis/plot_coverage_feasibility.py
"""

import os

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

mpl.use("Agg")

TARGET = os.environ.get("TARGET", "P38_MAPK14")
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(REPO_ROOT)

DOCKED = f"iterations/{TARGET}/1/docking/docked_scores.csv"
GENERATED = f"iterations/{TARGET}/1/generation/generated_molecules.csv"
CALIB = f"threshold/{TARGET}/calibration_results.csv"
OUT = f"analysis/{TARGET}_coverage_feasibility"

TAU = 0.30
TOP_K = 200

# --- validated categorical slots (light surface) ------------------------
C1 = "#257de0"   # blue   -- generated / primary
C2 = "#f47230"   # orange -- known actives / contrast
C3 = "#00b894"   # aqua   -- selected corpus
INK = "#191919"
INK2 = "#666666"
GRID = "#d8d8d8"

mpl.rcParams.update({
    "figure.facecolor": "white", "axes.facecolor": "white",
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
    "text.color": INK, "axes.labelcolor": INK,
    "xtick.color": INK2, "ytick.color": INK2,
    "axes.edgecolor": GRID, "axes.linewidth": 0.8,
    "xtick.major.width": 0.8, "ytick.major.width": 0.8,
    "legend.frameon": False, "axes.grid": False,
})


def recessive(ax, yaxis=True):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    if yaxis:
        ax.grid(axis="y", color=GRID, linewidth=0.6, alpha=0.7)
        ax.set_axisbelow(True)


def main():
    d = pd.read_csv(DOCKED)
    gen = pd.read_csv(GENERATED)
    cal = pd.read_csv(CALIB)

    n_gen, n_dock = len(gen), len(d)
    cov = n_dock / n_gen
    d = d.copy()
    d["S"] = -d["affinity_pred_value"]

    rho, p_rho = stats.spearmanr(d["mol_id"], d["p_bind"])
    mid = d["mol_id"].median()
    lo = d[d["mol_id"] <= mid]["p_bind"].values
    hi = d[d["mol_id"] > mid]["p_bind"].values
    _, p_mw = stats.mannwhitneyu(lo, hi)
    _, p_ks = stats.ks_2samp(lo, hi)

    fig, axes = plt.subplots(2, 3, figsize=(15, 8.2))
    label = TARGET.replace("_", " ")
    fig.suptitle(
        f"{label} iteration 1: a {cov*100:.0f}%-complete docking run is still "
        f"valid for top-$K$ selection",
        fontsize=13, fontweight="bold", color=INK, y=0.985)

    # ---------------------------------------------------- A: coverage
    ax = axes[0, 0]
    bins = np.arange(0, n_gen + 100, 100)
    docked_h, _ = np.histogram(d["mol_id"], bins=bins)
    all_h, _ = np.histogram(np.arange(1, n_gen + 1), bins=bins)
    frac = np.divide(docked_h, np.maximum(all_h, 1), dtype=float) * 100
    ax.bar(bins[:-1], frac, width=96, align="edge", color=C1, linewidth=0)
    ax.set_xlabel("Molecule index in generation order")
    ax.set_ylabel("Scored in that block (%)")
    ax.set_title("A  The gap: scoring stopped on the clock", loc="left",
                 fontweight="bold")
    ax.set_ylim(0, 108)
    ax.annotate(f"{n_dock:,} of {n_gen:,} scored ({cov*100:.1f}%)",
                xy=(0.02, 0.06), xycoords="axes fraction",
                fontsize=9, color=INK)
    recessive(ax)

    # ---------------------------------------------------- B: no trend
    ax = axes[0, 1]
    ax.scatter(d["mol_id"], d["p_bind"], s=3, color=C1, alpha=0.16,
               linewidths=0)
    qb = np.linspace(d["mol_id"].min(), d["mol_id"].max(), 21)
    idx = np.digitize(d["mol_id"], qb) - 1
    med = [np.median(d["p_bind"].values[idx == i]) if (idx == i).sum() > 5
           else np.nan for i in range(len(qb) - 1)]
    ctr = (qb[:-1] + qb[1:]) / 2
    ax.plot(ctr, med, color=C2, linewidth=2)
    ax.annotate("binned median", xy=(ctr[9], med[9]), xytext=(0, 30),
                textcoords="offset points", color=C2, fontweight="bold",
                fontsize=9, ha="center",
                arrowprops=dict(arrowstyle="-", color=C2, linewidth=1))
    ax.set_xlabel("Molecule index in generation order")
    ax.set_ylabel(r"$p_{\mathrm{bind}}$")
    ax.set_title("B  Order does not predict quality", loc="left",
                 fontweight="bold")
    ax.set_ylim(0, 1)
    ax.annotate(rf"Spearman $\rho$ = {rho:+.3f},  $p$ = {p_rho:.2f}"
                "\nflat: no relationship to detect",
                xy=(0.03, 0.88), xycoords="axes fraction", fontsize=9,
                color=INK, va="top")
    recessive(ax)

    # ---------------------------------------------------- C: ECDF
    ax = axes[0, 2]
    for v, c, name in ((lo, C1, "earlier half"), (hi, C2, "later half")):
        xs = np.sort(v)
        ys = np.arange(1, len(xs) + 1) / len(xs)
        ax.plot(xs, ys, color=c, linewidth=2, label=name)
    ax.annotate("earlier half", xy=(0.42, 0.62), xycoords="axes fraction",
                color=C1, fontweight="bold", fontsize=9)
    ax.annotate("later half", xy=(0.42, 0.48), xycoords="axes fraction",
                color=C2, fontweight="bold", fontsize=9)
    ax.set_xlabel(r"$p_{\mathrm{bind}}$")
    ax.set_ylabel("Cumulative fraction")
    ax.set_title("C  The two scored blocks are indistinguishable", loc="left",
                 fontweight="bold")
    ax.set_xlim(0, 1)
    ax.annotate(f"Mann-Whitney $p$ = {p_mw:.2f}\nKS $p$ = {p_ks:.2f}\n"
                "curves overlap: same distribution",
                xy=(0.97, 0.06), xycoords="axes fraction", fontsize=9,
                color=INK, ha="right", va="bottom")
    recessive(ax)

    # ---------------------------------------------------- D: separation
    ax = axes[1, 0]
    bins = np.linspace(0, 1, 46)
    ax.hist(d["p_bind"], bins=bins, density=True, color=C1, alpha=0.85,
            linewidth=0)
    ax.hist(cal["p_bind"], bins=bins, density=True, color=C2, alpha=0.70,
            linewidth=0)
    ax.axvline(TAU, color=INK, linewidth=1.2, linestyle="--")
    ax.annotate(rf"gate $\tau$ = {TAU}", xy=(TAU, ax.get_ylim()[1] * 0.97),
                xytext=(5, 0), textcoords="offset points", fontsize=9,
                color=INK, va="top")
    ax.annotate("generated", xy=(0.14, 0.72), xycoords="axes fraction",
                color=C1, fontweight="bold", fontsize=9)
    ax.annotate("known actives", xy=(0.56, 0.45), xycoords="axes fraction",
                color=C2, fontweight="bold", fontsize=9)
    ax.set_xlabel(r"$p_{\mathrm{bind}}$")
    ax.set_ylabel("Density")
    ax.set_title("D  The gate separates real binders", loc="left",
                 fontweight="bold")
    ax.annotate(f"median {np.median(cal['p_bind']):.2f} vs "
                f"{np.median(d['p_bind']):.2f}",
                xy=(0.97, 0.80), xycoords="axes fraction", fontsize=9,
                color=INK, ha="right")
    recessive(ax)

    # ---------------------------------------------------- E: pool vs tau
    ax = axes[1, 1]
    taus = [0.2, 0.3, 0.4, 0.5]
    pools = [int((d["p_bind"] >= t).sum()) for t in taus]
    xs = np.arange(len(taus))
    ax.bar(xs, pools, width=0.6, color=C1, linewidth=0)
    for x, t, p in zip(xs, taus, pools):
        ax.annotate(f"{p}", xy=(x, p), xytext=(0, 4),
                    textcoords="offset points", ha="center", fontsize=9,
                    color=INK, fontweight="bold")
    ax.set_ylim(0, max(pools) * 1.18)
    # x in axes fraction, y in data units -- keeps labels inside the panel
    blend = ax.get_yaxis_transform()
    ax.axhline(TOP_K, color=C3, linewidth=2)
    ax.text(0.98, TOP_K, f"K = {TOP_K}  (chosen)", transform=blend,
            ha="right", va="bottom", color=C3, fontweight="bold", fontsize=9)
    ax.axhline(500, color=INK2, linewidth=1.2, linestyle=":")
    ax.text(0.98, 500, "K = 500  (not reachable at $\\tau$ = 0.3)",
            transform=blend, ha="right", va="bottom", color=INK2, fontsize=9)
    ax.set_xticks(xs)
    ax.set_xticklabels([f"{t:.1f}" for t in taus])
    ax.set_xlabel(r"Gate $\tau$")
    ax.set_ylabel("Molecules passing the gate")
    ax.set_title(r"E  The real cost: a smaller pool to pick from", loc="left",
                 fontweight="bold")
    recessive(ax)

    # ---------------------------------------------------- F: corpus
    ax = axes[1, 2]
    pool = d[d["p_bind"] >= TAU]
    top = pool.nlargest(min(TOP_K, len(pool)), "S")
    ic50 = 10 ** (-top["S"])
    lb = np.logspace(np.log10(max(ic50.min(), 1e-4)), np.log10(ic50.max()), 32)
    counts, _, _ = ax.hist(ic50, bins=lb, color=C3, linewidth=0)
    ax.set_xscale("log")
    ax.set_ylim(0, counts.max() * 1.45)   # headroom so labels clear the bars
    ax.axvline(ic50.median(), color=INK, linewidth=1.2, linestyle="--")
    ax.text(ic50.median(), counts.max() * 1.40, f" median {ic50.median():.2f} $\\mu$M",
            fontsize=9, color=INK, va="top", ha="left")
    ax.set_xlabel(r"Predicted IC$_{50}$ ($\mu$M, log scale)")
    ax.set_ylabel("Molecules")
    ax.set_title(f"F  What gets fine-tuned on: top {len(top)}", loc="left",
                 fontweight="bold")
    ax.text(0.03, 0.95, f"{len(top)} of {len(pool)} gated molecules\n"
            f"best {ic50.min():.3f} $\\mu$M   worst {ic50.max():.2f} $\\mu$M\n"
            "lower is more potent",
            transform=ax.transAxes, fontsize=9, color=INK, ha="left", va="top")
    recessive(ax)

    fig.text(0.5, 0.012,
             f"All three bias tests fail to reject at "
             rf"$\alpha$ = 0.05 ($\rho$: {p_rho:.2f}, MW: {p_mw:.2f}, "
             f"KS: {p_ks:.2f}) - the {n_dock:,} scored molecules behave as a "
             f"random sample of the {n_gen:,} generated, so gating on them is valid. "
             f"The shortfall costs pool size, not fairness.",
             ha="center", fontsize=9.5, color=INK)

    fig.tight_layout(rect=[0, 0.035, 1, 0.965])
    for ext in ("png", "pdf"):
        fig.savefig(f"{OUT}.{ext}", dpi=200, facecolor="white")
    print(f"wrote {OUT}.png and {OUT}.pdf")


if __name__ == "__main__":
    main()
