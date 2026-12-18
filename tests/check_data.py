import os
import numpy as np, pandas as pd

CAT = "data/catalog/catalog.parquet"
EMB = "data/embeddings/embeddings.npy"
IMG = "data/processed/images"

c = pd.read_parquet(CAT)
e = np.load(EMB)
files = {f for f in os.listdir(IMG) if f.endswith(".jpg")}
missing = [p for p in c["path"] if p not in files]
extra = files - set(c["path"])

print("catalogue :", CAT, c.shape)
print("embeddings:", EMB, e.shape)
print("images    :", IMG, len(files))
print("manquantes:", len(missing), "| en trop:", len(extra))
assert len(c) == len(e) == len(files) and not missing and not extra
assert (c["emb_index"].values == np.arange(len(c))).all()
print("OK")