from pathlib import Path
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi import File, Form, UploadFile
from backend.app.services.clothsy_service import ClothsyError, RESULTS, run_tryon
from backend.app.db import similar_products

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
app.mount("/results", StaticFiles(directory=RESULTS), name="results")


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



@app.post("/tryon")
async def tryon(
    photo: UploadFile = File(...),
    product_id: int = Form(...),
    consent: bool = Form(...),
    adult: bool = Form(...),
):
    if not (consent and adult):
        raise HTTPException(400, "Consent and adult confirmation are required")
    row = catalog[catalog["id"] == product_id]
    if row.empty:
        raise HTTPException(404, "Product not found")
    raw = await photo.read()
    if len(raw) > 8_000_000:
        raise HTTPException(413, "Photo too large (8 MB max)")
    item = row.iloc[0]
    try:
        res = await run_tryon(raw, DATA / "processed" / "images" / item["path"],
                              item["name"], product_id)
    except ClothsyError as e:
        raise HTTPException(502, {"code": e.code, "message": str(e)})
    return {"result_url": f"/results/{res['file']}", "cached": res["cached"],
            "ai_generated": True}


@app.get("/recommend/similar/{product_id}")
def recommend_similar(
    product_id: int,
    category: str | None = None,
    color: str | None = None,
    gender: str | None = None,
    usage: str | None = None,
    limit: int = Query(10, le=50),
):
    rows = similar_products(product_id, category, color, gender, usage, limit)
    if not rows:
        raise HTTPException(404, "No similar products (check id or filters)")
    return rows