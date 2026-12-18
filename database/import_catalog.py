import os
import numpy as np, pandas as pd, psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from supabase import create_client

load_dotenv()
URL = os.environ["SUPABASE_URL"].rstrip("/")
BUCKET = "catalog"

c = pd.read_parquet("data/catalog/catalog.parquet")
e = np.load("data/embeddings/embeddings.npy")
assert len(c) == len(e)

sb = create_client(URL, os.environ["SUPABASE_SERVICE_KEY"])
try:
    sb.storage.create_bucket(BUCKET, options={"public": True})
except Exception as ex:
    print("bucket:", ex)

for i, p in enumerate(c["path"], 1):
    with open(f"data/processed/images/{p}", "rb") as f:
        sb.storage.from_(BUCKET).upload(
            p, f.read(), {"content-type": "image/jpeg", "upsert": "true"})
    if i % 100 == 0:
        print("images:", i)

rows = [
    (int(r.id), r.name, r.gender, r.category, r.article_type, r.color,
     r.season, r.usage, r.path,
     f"{URL}/storage/v1/object/public/{BUCKET}/{r.path}", e[int(r.emb_index)])
    for r in c.itertuples()
]

with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
    register_vector(conn)
    with conn.cursor() as cur:
        cur.executemany(
            """insert into products
               (id,name,gender,category,article_type,color,season,usage,path,image_url,embedding)
               values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
               on conflict (id) do update set
               name=excluded.name, gender=excluded.gender, category=excluded.category,
               article_type=excluded.article_type, color=excluded.color,
               season=excluded.season, usage=excluded.usage, path=excluded.path,
               image_url=excluded.image_url, embedding=excluded.embedding""",
            rows)
    conn.commit()
print("OK:", len(rows), "produits importés")