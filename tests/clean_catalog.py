import os, shutil
import numpy as np, pandas as pd

P_CAT = "data/catalog/catalog.parquet"
P_EMB = "data/embeddings/embeddings.npy"
IMG = "data/processed/images"
BK = "data/backup"

# Sauvegarde des originaux (une seule fois) ; relance possible sans risque
os.makedirs(f"{BK}/removed_images", exist_ok=True)
if not os.path.exists(f"{BK}/catalog.parquet"):
    shutil.copy(P_CAT, f"{BK}/catalog.parquet")
    shutil.copy(P_EMB, f"{BK}/embeddings.npy")

c = pd.read_parquet(f"{BK}/catalog.parquet")
e = np.load(f"{BK}/embeddings.npy")

pat = r"\b(?:girl|girls|girl's|boy|boys|boy's|kid|kids|kid's|kidswear|baby|infant|toddler|junior)\b"
kids = c["name"].str.contains(pat, case=False, regex=True)
kids &= ~c["id"].isin([13502, 7196])  # articles adultes (noms d'imprimés)

# Marques d'enfants non détectées par les mots-clés (à vérifier)
brands = c["name"].str.contains(
    r"gini and jony|chhota bheem|palm tree|doodle|ant kids|tantra kid",
    case=False, regex=True)
print("Marques enfants non retirées (à vérifier):")
print(c[brands & ~kids][["id", "name"]].to_string())

removed = c[kids]
for p in removed["path"]:
    src = f"{IMG}/{p}"
    if os.path.exists(src):
        shutil.move(src, f"{BK}/removed_images/{p}")

keep = c[~kids].reset_index(drop=True)
e_new = e[keep["emb_index"].values]
keep["emb_index"] = np.arange(len(keep))

keep.to_parquet(P_CAT, index=False)
np.save(P_EMB, e_new)

print("retirés:", len(removed), "| restants:", len(keep), "| embeddings:", e_new.shape)
print(keep["category"].value_counts())