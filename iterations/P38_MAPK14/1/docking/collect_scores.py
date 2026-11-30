import glob, json, os, re
import pandas as pd

BASE = "iterations/P38_MAPK14/1/docking"
SOURCES = [os.path.expanduser("~/p38_affinity_backup"), f"{BASE}/boltz_outputs"]
CSV = "iterations/P38_MAPK14/1/generation/generated_molecules.csv"
OUT = f"{BASE}/docked_scores.csv"

gen = pd.read_csv(CSV)
gen["mol_id"] = range(1, len(gen) + 1)

found = {}
for src in SOURCES:
    for f in glob.glob(f"{src}/**/affinity_mol_*.json", recursive=True):
        n = int(re.search(r"affinity_mol_(\d+)\.json", f).group(1))
        found[n] = f

rows = []
for n, f in found.items():
    d = json.load(open(f))
    rows.append({"mol_id": n, "p_bind": d["affinity_probability_binary"], "affinity_pred_value": d["affinity_pred_value"]})

res = pd.DataFrame(rows).sort_values("mol_id")
out = gen.merge(res, on="mol_id", how="inner")
out.to_csv(OUT, index=False)

print("generated molecules:", len(gen))
print("docked results found:", len(res), "| joined:", len(out))
print(out[["mol_id", "SMILES", "p_bind", "affinity_pred_value"]].head(3).to_string())
print(out["p_bind"].describe())
