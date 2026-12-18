import os
import numpy as np, pandas as pd

def find(name, is_dir=False):
    for r, d, f in os.walk("data"):
        if (name in d) if is_dir else (name in f):
            return os.path.join(r, name)
    raise FileNotFoundError(name)

cat_path = find("catalog.parquet")
emb_path = find("embeddings.npy")

# dossier d'images : celui qui contient le plus de .jpg
best, best_n = None, 0
for r, d, f in os.walk("data"):
    n = sum(x.endswith(".jpg") for x in f)
    if n > best_n:
        best, best_n = r, n

c = pd.read_parquet(cat_path)
e = np.load(emb_path)
missing = [p for p in c["path"] if not os.path.exists(os.path.join(best, p))]

print("catalogue :", cat_path, c.shape)
print("embeddings:", emb_path, e.shape)
print("images    :", best, best_n)
print("manquantes:", len(missing))
assert len(c) == len(e) == best_n == 1350 and not missing
print("OK")