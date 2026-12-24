from pathlib import Path
import json
from typing import Literal

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, field_validator

from backend.app.agents.orchestrator import graph, palette_node, stylist_node
from backend.app.agents.style_agent import QUESTIONS, StyleProfile
from backend.app.db import similar_products
from backend.app.services.clothsy_service import ClothsyError, run_tryon
from fastapi.concurrency import run_in_threadpool
from backend.app.computer_vision.appearance import build_profile

from backend.app.computer_vision.appearance import build_body, build_profile

from backend.app.recommendation.guide import build_guide
from backend.app.recommendation.shades import build_detailed_palette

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
    return Response(content=res["image"], media_type="image/jpeg",
                    headers={"Cache-Control": "no-store", "X-Cached": str(res["cached"]).lower()})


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


VIBES = set(QUESTIONS["vibes"]["options"])
LABELS = {"vision": "Analyse du visage et de la peau", "style": "Compréhension de ton style",
          "palette": "Construction de ta palette", "stylist": "Composition et critique des tenues"}
ISSUES = {"no_face": "Aucun visage détecté : envoie un portrait de face.",
          "multiple_faces": "Plusieurs visages détectés : envoie un portrait avec une seule personne.",
          "face_too_small": "Le visage est trop petit : rapproche-toi ou recadre.",
          "too_dark": "Photo trop sombre.", "too_bright": "Photo trop lumineuse.", "blurry": "Photo floue."}


class Answers(BaseModel):
    gender: Literal["Women", "Men", "Both"]
    occasion: Literal["Daily casual", "Work or office", "Evening or party", "Sport or active"]
    vibes: list[str]
    season: Literal["Summer", "Fall", "Winter", "Spring", "Any"] = "Any"
    avoid_colors: list[str] = []
    free_text: str = ""

    @field_validator("vibes")
    @classmethod
    def _vibes(cls, v):
        if not v or len(v) > 2 or any(x not in VIBES for x in v):
            raise ValueError("invalid vibes")
        return v

    @field_validator("avoid_colors")
    @classmethod
    def _avoid(cls, v):
        return v[:10]

    @field_validator("free_text")
    @classmethod
    def _text(cls, v):
        return v[:200]


class SkinIn(BaseModel):
    undertone: Literal["warm", "cool", "neutral"]
    depth: Literal["light", "medium", "deep"]
    confidence: float


class Restyle(BaseModel):
    skin: SkinIn
    profile: StyleProfile
    override_undertone: Literal["warm", "cool", "neutral"]
    threshold: float = 7.0


def _payload(s: dict) -> dict:
    res = s["result"]
    return {"skin": s.get("skin"), "palette": s["palette"], "profile": s["profile"],
            "outfits": res["outfits"], "log": res["log"], "critic_available": res["critic_available"],
            "warnings": [ISSUES.get(i, i) for i in s.get("warnings", [])]}


def _sse(obj: dict) -> str:
    return f"data: {json.dumps(obj, ensure_ascii=False, default=str)}\n\n"


@app.post("/analyze")
async def analyze(
    portrait: UploadFile = File(...),
    answers: str = Form(...),
    consent: bool = Form(...),
    adult: bool = Form(...),
    override_undertone: str | None = Form(None),
):
    if not (consent and adult):
        raise HTTPException(400, "Consent and adult confirmation are required")
    if override_undertone not in (None, "warm", "cool", "neutral"):
        raise HTTPException(422, "Invalid undertone")
    raw = await portrait.read()
    if len(raw) > 8_000_000:
        raise HTTPException(413, "Photo too large (8 MB max)")
    try:
        a = Answers.model_validate_json(answers)
    except Exception:
        raise HTTPException(422, "Invalid answers")

    state = {"portrait": raw, "answers": a.model_dump(), "override_undertone": override_undertone}

    def gen():
        final = {}
        try:
            for update in graph.stream(state, stream_mode="updates"):
                for node, out in update.items():
                    final.update(out)
                    yield _sse({"event": "progress", "node": node, "label": LABELS.get(node, node)})
            if final.get("error"):
                msgs = [ISSUES.get(i, i) for i in final.get("issues", [])]
                yield _sse({"event": "error", "code": final["error"], "messages": msgs})
            else:
                yield _sse({"event": "result", **_payload(final)})
        except Exception:
            yield _sse({"event": "error", "code": "INTERNAL", "messages": ["Erreur interne, réessaie."]})

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache"})


@app.post("/restyle")
def restyle(body: Restyle):
    s = {"skin": body.skin.model_dump(), "profile": body.profile.model_dump(),
         "override_undertone": body.override_undertone, "threshold": body.threshold}
    s.update(palette_node(s))
    s.update(stylist_node(s))
    return _payload(s)



@app.post("/profile")
async def profile(
    portrait: UploadFile = File(...),
    consent: bool = Form(...),
    adult: bool = Form(...),
):
    if not (consent and adult):
        raise HTTPException(400, "Consent and adult confirmation are required")
    raw = await portrait.read()
    if len(raw) > 8_000_000:
        raise HTTPException(413, "Photo too large (8 MB max)")
    return await run_in_threadpool(build_profile, raw)

@app.post("/body")
async def body(
    photo: UploadFile = File(...),
    gender: Literal["Women", "Men", "Both"] = Form("Women"),
    consent: bool = Form(...),
    adult: bool = Form(...),
):
    if not (consent and adult):
        raise HTTPException(400, "Consent and adult confirmation are required")
    raw = await photo.read()
    if len(raw) > 8_000_000:
        raise HTTPException(413, "Photo too large (8 MB max)")
    return await run_in_threadpool(build_body, raw, gender)


class SkinT(BaseModel):
    undertone: Literal["warm", "cool", "neutral"]
    depth: Literal["light", "medium", "deep"]
    confidence: float
    skin_lab: list[float]


class LabT(BaseModel):
    ok: bool = True
    lab: list[float] | None = None


class AdviceIn(BaseModel):
    skin: SkinT
    hair: LabT | None = None
    eyes: LabT | None = None
    face_shape: Literal["oval", "round", "square", "heart", "diamond", "long"]
    morph_shape: Literal["hourglass", "pear", "inverted_triangle", "rectangle", "apple"]
    gender: Literal["Women", "Men", "Both"] = "Women"
    occasion: Literal["Daily casual", "Work or office", "Evening or party", "Sport or active"]
    override_undertone: Literal["warm", "cool", "neutral"] | None = None


@app.post("/advice")
def advice(b: AdviceIn):
    pal = build_detailed_palette(
        b.skin.model_dump(),
        b.hair.model_dump() if b.hair else None,
        b.eyes.model_dump() if b.eyes else None,
        b.override_undertone,
    )
    guide = build_guide(b.morph_shape, b.face_shape, "Men" if b.gender == "Men" else "Women",
                        b.occasion, pal)
    return {"palette": pal, "guide": guide}