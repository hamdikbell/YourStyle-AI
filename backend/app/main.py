from pathlib import Path
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

load_dotenv()

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"

app = FastAPI(title="YourStyle AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

catalog = pd.read_parquet(DATA / "catalog" / "catalog.parquet")
embeddings = np.load(DATA / "embeddings" / "embeddings.npy")
assert len(catalog) == len(embeddings)

app.mount("/images", StaticFiles(directory=DATA / "processed" / "images"), name="images")


@app.get("/health")
def health():
    return {"status": "ok", "products": len(catalog)}


@app.get("/catalog")
def list_catalog(
    category: str | None = None,
    color: str | None = None,
    limit: int = Query(20, le=100),
):
    df = catalog
    if category:
        df = df[df["category"].str.lower() == category.lower()]
    if color:
        df = df[df["color"].str.lower() == color.lower()]
    return df.head(limit).to_dict(orient="records")


@app.get("/catalog/{product_id}")
def get_product(product_id: int):
    row = catalog[catalog["id"] == product_id]
    if row.empty:
        raise HTTPException(404, "Product not found")
    return row.iloc[0].to_dict()