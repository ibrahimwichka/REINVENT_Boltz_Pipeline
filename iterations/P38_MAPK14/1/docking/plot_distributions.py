import pandas as pd, numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

D = "iterations/P38_MAPK14/1/docking"
df = pd.read_csv(f"{D}/docked_scores.csv")
df["log10_IC50_uM"] = df["affinity_pred_value"]
df["IC50_uM"] = 10 ** df["log10_IC50_uM"]

n = len(df)
print(f"n docked = {n} ({n/4845*100:.1f}% of 4845)")
for col in ["p_bind", "log10_IC50_uM"]:
    s = df[col]
    print(f"\n{col}: mean={s.mean():.3f} std={s.std():.3f} var={s.var():.4f} "
          f"min={s.min():.3f} max={s.max():.3f}")
    print("  percentiles 10/25/50/75/90:",
          [round(s.quantile(q), 3) for q in (.1, .25, .5, .75, .9)])
print(f"\nIC50 (uM) median={df.IC50_uM.median():.2f}, 10th pct={df.IC50_uM.quantile(.1):.2f}")
print(f"p_bind >= 0.85: {(df.p_bind >= 0.85).sum()} | >= 0.70: {(df.p_bind >= 0.70).sum()} | >= 0.50: {(df.p_bind >= 0.50).sum()}")

fig, ax = plt.subplots(1, 2, figsize=(11, 4))
ax[0].hist(df.p_bind, bins=12, edgecolor="black")
ax[0].axvline(0.85, color="red", ls="--", label="tau = 0.85")
ax[0].set(title=f"p_bind distribution (n={n})", xlabel="p_bind", ylabel="molecules")
ax[0].legend()
ax[1].hist(df.log10_IC50_uM, bins=12, edgecolor="black")
ax[1].set(title="Predicted IC50 distribution", xlabel="log10(IC50) in uM (lower = stronger)", ylabel="molecules")
plt.tight_layout()
plt.savefig(f"{D}/docking_distributions.png", dpi=150)
print("saved docking_distributions.png")
