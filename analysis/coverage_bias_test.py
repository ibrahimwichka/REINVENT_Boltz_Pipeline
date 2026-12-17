#!/usr/bin/env python3
"""
check_coverage.py -- Can we run transfer learning on a PARTIAL docking run?

Iteration 1 docked fewer molecules than the 5,000 we generated, because the
24-hour dock.sh walltime ran out partway through. This script decides whether
the molecules we DID dock are still a usable basis for gating + top-K selection,
or whether we have to re-dock before fine-tuning.

It runs four tests:

  TEST 1  Is the docked subset BIASED?
          The whole argument rests on this. REINVENT4 samples molecules
          independently, so generation order carries no information about
          molecule quality. If that holds, then even a contiguous block of
          mol_ids is statistically a RANDOM sample of the full batch, and a
          partial run is just a smaller unbiased draw -- not a skewed one.
          We test it rather than assume it.

  TEST 2  How big is the gated pool at each candidate tau?
          Transfer learning needs K molecules. If the gated pool is smaller
          than K, that tau/K combination is simply impossible.

  TEST 3  How much potency do we give up by having fewer candidates?
          Fewer molecules to choose from means the top-K bar is lower.
          This quantifies that cost instead of hand-waving it.

  TEST 4  Separation vs. the known actives (sanity check on Boltz-2 itself).

Usage (login node, fast -- no GPU):
    python iterations/P38_MAPK14/1/transfer_learning/check_coverage.py
"""

import os
import sys

import numpy as np
import pandas as pd

# ----------------------------------------------------------------- CONFIG
# CHANGE THIS LINE to your own personal folder code (the 3+3 code, e.g. abcxyz).
REPO_ROOT = "/anvil/projects/x-bio220114/abcxyz/REINVENT_Boltz_Pipeline"

TARGET = os.environ.get("TARGET", "P38_MAPK14")  # override: TARGET=CDK2 python ...
N_GENERATED = 5000  # what sampling.toml asked for

DOCKED = f"iterations/{TARGET}/1/docking/docked_scores.csv"
GENERATED = f"iterations/{TARGET}/1/generation/generated_molecules.csv"
CALIBRATION = f"threshold/{TARGET}/calibration_results.csv"

TAU_CANDIDATES = (0.2, 0.3, 0.4, 0.5)
K_CANDIDATES = (100, 200, 300, 500)


def main():
    if os.path.isdir(REPO_ROOT):
        os.chdir(REPO_ROOT)

    for path in (DOCKED, GENERATED):
        if not os.path.exists(path):
            sys.exit(
                f"ERROR: missing {path}\n"
                "Run the docking step (Tutorial 2) and collect_scores.py first."
            )

    docked = pd.read_csv(DOCKED)
    generated = pd.read_csv(GENERATED)

    n_gen = len(generated)
    n_dock = len(docked)
    coverage = n_dock / n_gen

    print("=" * 70)
    print(f"COVERAGE REPORT -- {TARGET} iteration 1")
    print("=" * 70)
    print(f"  requested from sampling.toml : {N_GENERATED}")
    print(f"  valid unique generated       : {n_gen}")
    print(f"  successfully docked          : {n_dock}")
    print(f"  coverage                     : {100 * coverage:.1f}%")

    # ------------------------------------------------------------ TEST 1
    print("\n" + "-" * 70)
    print("TEST 1 -- Is the docked subset biased?")
    print("-" * 70)
    print("  H0: generation order (mol_id) is unrelated to molecule quality.")
    print("  If H0 holds, a partial docking run is an UNBIASED random sample.")

    try:
        from scipy import stats
    except ImportError:
        sys.exit("ERROR: scipy not found. Run: conda activate reinvent4")

    rho, p_rho = stats.spearmanr(docked["mol_id"], docked["p_bind"])
    print(f"\n  Spearman rho(mol_id, p_bind) = {rho:+.4f}   p = {p_rho:.3f}")

    # Split the docked ids into their two natural blocks (the run stopped,
    # then a backup directory contributed a later block) and compare them.
    median_id = docked["mol_id"].median()
    lo = docked[docked["mol_id"] <= median_id]["p_bind"].values
    hi = docked[docked["mol_id"] > median_id]["p_bind"].values
    _, p_mw = stats.mannwhitneyu(lo, hi)
    _, p_ks = stats.ks_2samp(lo, hi)

    print(f"  early ids: n={len(lo):5d}  median p_bind = {np.median(lo):.4f}")
    print(f"  later ids: n={len(hi):5d}  median p_bind = {np.median(hi):.4f}")
    print(f"  Mann-Whitney U p = {p_mw:.3f}")
    print(f"  KS test        p = {p_ks:.3f}")

    unbiased = (p_rho > 0.05) and (p_mw > 0.05) and (p_ks > 0.05)
    if unbiased:
        print("\n  VERDICT: no detectable bias (all p > 0.05).")
        print("  The docked subset behaves as a random sample of the batch.")
        print("  => Gating and top-K selection on it are statistically valid.")
    else:
        print("\n  VERDICT: BIAS DETECTED. Do not gate on this subset as-is.")
        print("  Flag this to the team before fine-tuning.")

    # ------------------------------------------------------------ TEST 2
    print("\n" + "-" * 70)
    print("TEST 2 -- Is the gated pool big enough for transfer learning?")
    print("-" * 70)
    print(f"  {'tau':>5} {'gated now':>10} {'est. if 100%':>13}   max usable K")
    for tau in TAU_CANDIDATES:
        n_pass = int((docked["p_bind"] >= tau).sum())
        est_full = n_pass / coverage
        print(f"  {tau:>5.2f} {n_pass:>10d} {est_full:>13.0f}   {n_pass}")

    # ------------------------------------------------------------ TEST 3
    print("\n" + "-" * 70)
    print("TEST 3 -- What does the reduced pool cost us in potency?")
    print("-" * 70)
    print("  Score S = -log10(IC50 in uM); higher = more potent.")
    docked = docked.copy()
    docked["S"] = -docked["affinity_pred_value"]

    for tau in TAU_CANDIDATES:
        pool = docked[docked["p_bind"] >= tau]
        if len(pool) == 0:
            continue
        print(f"\n  tau = {tau}  (gated pool = {len(pool)})")
        for K in K_CANDIDATES:
            if K > len(pool):
                print(f"    K={K:4d}: IMPOSSIBLE -- pool only has {len(pool)}")
                continue
            top = pool.nlargest(K, "S")
            med_ic50 = 10 ** (-top["S"].median())
            worst_ic50 = 10 ** (-top["S"].min())
            frac = K / len(pool)
            flag = "  <-- uses almost the whole pool" if frac > 0.8 else ""
            print(
                f"    K={K:4d}: median IC50 {med_ic50:8.3f} uM | "
                f"weakest {worst_ic50:8.2f} uM | {100 * frac:4.0f}% of pool{flag}"
            )

    # ------------------------------------------------------------ TEST 4
    if os.path.exists(CALIBRATION):
        print("\n" + "-" * 70)
        print("TEST 4 -- Does Boltz-2 separate known actives from generated?")
        print("-" * 70)
        calib = pd.read_csv(CALIBRATION)
        for name, v in (
            ("generated", docked["p_bind"].values),
            ("known actives", calib["p_bind"].values),
        ):
            pcts = " ".join(f"{np.percentile(v, p):.3f}" for p in (10, 50, 90))
            print(f"  {name:>14}: n={len(v):5d}  median={np.median(v):.3f}  "
                  f"(p10/p50/p90 = {pcts})")
        sep = np.median(calib["p_bind"]) - np.median(docked["p_bind"])
        print(f"\n  median separation = {sep:+.3f}")
        print("  Large positive separation means the gate is meaningful:")
        print("  real binders score high, unoptimised generated molecules do not.")

    # ------------------------------------------------------------ SUMMARY
    print("\n" + "=" * 70)
    print("WHAT TO DO WITH THIS")
    print("=" * 70)
    print("  1. Record the coverage % and the TEST 1 p-values in the manuscript")
    print("     (Methods -> deviations from protocol).")
    print("  2. Pick the LARGEST tau whose gated pool is comfortably bigger")
    print("     than your chosen K -- aim for K <= ~70% of the pool.")
    print("  3. Put that tau and K into gate_and_select.py and run it.")
    print("  4. If TEST 1 reported bias, or every tau/K pair is impossible,")
    print("     re-dock the missing molecules before fine-tuning.")


if __name__ == "__main__":
    main()
