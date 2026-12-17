#!/usr/bin/env python3
"""
gate_and_select.py -- Apply the gate tau, rank by potency, write the top-K corpus.

This is the step between docking and fine-tuning. It turns docked_scores.csv
(every molecule we scored) into topk.smi (the small, curated training set that
REINVENT4 will actually learn from).

The gated scoring function (research plan, Section 1.4.3):

        S(m) = -log10(IC50(m))   if p_bind(m) >= tau
        S(m) = 0                 otherwise

Molecules below the gate are discarded outright. Survivors are ranked by S and
the best K are written out. Boltz-2 reports affinity_pred_value as log10(IC50)
in micromolar, so S is just its negation -- no unit conversion needed.

Outputs
    topk.smi          <- the training corpus; one SMILES per line, no header.
                         This is what transfer_learning.toml points at.
    topk_detail.csv   <- same molecules with all their scores, for the record.
    selection_summary.txt  <- the numbers to paste into the manuscript.

Usage (login node, fast -- no GPU):
    python iterations/P38_MAPK14/1/transfer_learning/gate_and_select.py
"""

import os
import sys

import numpy as np
import pandas as pd

# ----------------------------------------------------------------- CONFIG
# CHANGE THIS LINE to your own personal folder code (the 3+3 code, e.g. abcxyz).
REPO_ROOT = "/anvil/projects/x-bio220114/abcxyz/REINVENT_Boltz_Pipeline"

TARGET = "P38_MAPK14"
ITERATION = 1

# Set these from your calibration run and from check_coverage.py.
TAU = 0.30   # binder-probability gate
TOP_K = 200  # size of the fine-tuning corpus

DOCKED = f"iterations/{TARGET}/{ITERATION}/docking/docked_scores.csv"
OUT_DIR = f"iterations/{TARGET}/{ITERATION}/transfer_learning"
OUT_SMI = f"{OUT_DIR}/topk.smi"
OUT_CSV = f"{OUT_DIR}/topk_detail.csv"
OUT_TXT = f"{OUT_DIR}/selection_summary.txt"


def main():
    if os.path.isdir(REPO_ROOT):
        os.chdir(REPO_ROOT)
    os.makedirs(OUT_DIR, exist_ok=True)

    if not os.path.exists(DOCKED):
        sys.exit(f"ERROR: missing {DOCKED}\nRun collect_scores.py first.")

    df = pd.read_csv(DOCKED)
    n_docked = len(df)

    # --- drop anything Boltz-2 failed to score -------------------------
    df = df.dropna(subset=["p_bind", "affinity_pred_value"])
    n_scored = len(df)

    # --- deduplicate: the same SMILES must never appear twice ----------
    # Duplicates would be over-weighted during fine-tuning.
    df = df.drop_duplicates(subset="SMILES", keep="first")
    n_unique = len(df)

    # --- apply the gate ------------------------------------------------
    passed = df[df["p_bind"] >= TAU].copy()
    n_passed = len(passed)

    if n_passed == 0:
        sys.exit(
            f"ERROR: no molecules passed tau = {TAU}.\n"
            "Lower tau, or re-check the calibration run."
        )

    # --- rank by potency and take the top K ----------------------------
    passed["S"] = -passed["affinity_pred_value"]  # -log10(IC50 uM)
    passed = passed.sort_values("S", ascending=False)

    k = min(TOP_K, n_passed)
    if k < TOP_K:
        print(f"WARNING: only {n_passed} molecules passed the gate; "
              f"using K = {k} instead of {TOP_K}.")
    if k < 100:
        print("WARNING: fewer than 100 training molecules. Fine-tuning on a "
              "corpus this small tends to collapse diversity -- consider "
              "lowering tau or docking more molecules.")

    top = passed.head(k).copy()
    fraction_of_pool = k / n_passed

    # --- write the training corpus -------------------------------------
    # One SMILES per line, no header: REINVENT4 reads the first column.
    with open(OUT_SMI, "w") as fh:
        for smi in top["SMILES"]:
            fh.write(f"{smi}\n")

    keep = [c for c in ("mol_id", "SMILES", "p_bind",
                        "affinity_pred_value", "S") if c in top.columns]
    top[keep].to_csv(OUT_CSV, index=False)

    # --- summary --------------------------------------------------------
    ic50 = 10 ** (-top["S"])
    lines = [
        "=" * 64,
        f"TOP-K SELECTION -- {TARGET} iteration {ITERATION}",
        "=" * 64,
        f"  tau (binder gate)        : {TAU}",
        f"  K (requested / actual)   : {TOP_K} / {k}",
        "",
        f"  docked molecules         : {n_docked}",
        f"  with valid scores        : {n_scored}",
        f"  unique SMILES            : {n_unique}",
        f"  passed the gate          : {n_passed} "
        f"({100 * n_passed / n_unique:.1f}% of unique)",
        f"  selected for fine-tuning : {k} "
        f"({100 * fraction_of_pool:.1f}% of the gated pool)",
        "",
        "  Selected set:",
        f"    p_bind   min/median/max : {top['p_bind'].min():.3f} / "
        f"{top['p_bind'].median():.3f} / {top['p_bind'].max():.3f}",
        f"    IC50 uM  best/median/worst : {ic50.min():.4f} / "
        f"{ic50.median():.4f} / {ic50.max():.3f}",
        "",
        f"  corpus written to : {OUT_SMI}",
        "=" * 64,
    ]
    if fraction_of_pool > 0.8:
        lines.insert(-1, "  NOTE: K uses >80% of the gated pool, so selection is")
        lines.insert(-1, "  barely selective. Lower K or lower tau if you can.")

    report = "\n".join(lines)
    print(report)
    with open(OUT_TXT, "w") as fh:
        fh.write(report + "\n")


if __name__ == "__main__":
    main()
