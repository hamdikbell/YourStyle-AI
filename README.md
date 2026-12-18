# YourStyle AI

**Agentic personal stylist with virtual try-on.**
Built for HackTheFashion Global'26 · Track: **Styling & Wardrobe**

> Status: work in progress (submission deadline: Dec 31, 2026).

## What it does

From one selfie and a short style questionnaire, YourStyle AI:

1. Estimates the user's color palette (face landmarks, skin tone clustering in CIELAB), with a confidence score and manual correction.
2. Builds a style profile (Old Money, Minimalist, Casual Chic, ...).
3. Composes 3 outfits from a fashion catalog. An LLM critic scores each outfit and triggers a new search when the score is low.
4. Explains why each outfit suits the user.
5. Lets the user try the selected garment on their own photo with the **Clothsy AI try-on API**.

## Why it matters

- Shoppers can't tell how a piece will look on them, and returns are costly for brands.
- YourStyle AI links styling advice and try-on in a single flow: analysis, palette, outfit, try-on.

## Architecture

```
Next.js (Vercel)  -->  FastAPI (Docker)
                          |
                  LangGraph Orchestrator
        +-------------+-----------+-------------+
        |             |           |             |
   Vision/Color   Style Agent  Stylist Agent  Try-On Agent
   (MediaPipe,    (Gemini)     (pgvector +    (Clothsy API,
    OpenCV)                     Gemini critic) polling, cache)
                          |
              Supabase (Postgres + pgvector + private Storage)
```

Design rules:
- Geometry and color measurements are computed in Python, never by the LLM.
- The LLM (Gemini Flash) interprets preferences and writes explanations.
- The Clothsy API key stays on the server and never reaches the browser.

## Tech stack

Python, FastAPI, LangGraph, Pydantic, MediaPipe, OpenCV, scikit-image, FashionCLIP, Gemini Flash, Supabase (PostgreSQL + pgvector + Storage), Next.js, TypeScript, Tailwind CSS, Docker.

## Clothsy AI API usage

- Server-side only (`clothsy_service.py`).
- Flow: upload the user photo, start the try-on (`consent: true`, product title included), poll until completion, then store the result image in our own storage (result URLs expire after 24 hours).
- Cache: same photo + same garment = no new credit spent.
- Failed try-ons are retried a limited number of times.
- Every result is labeled "AI generated" in the interface.

## Catalog and data

- Source: [Fashion Product Images Dataset](https://www.kaggle.com/datasets/paramaggarwal/fashion-product-images-dataset) (Kaggle).
- Filtered to about 1,350 adult-oriented products (topwear, bottomwear, dresses, shoes, bags), balanced by color.
- Images resized to 768 px max; FashionCLIP embeddings (512 dimensions) computed once.
- Build notebook: `<https://www.kaggle.com/code/hamdikbell/yourstyle-catalog-build>`

Expected local layout (not committed to Git):

```
data/
  catalog/catalog.parquet
  embeddings/embeddings.npy
  processed/images/*.jpg
```

## Getting started

```bash
git clone https://github.com/hamdikbell/YourStyle-AI.git
cd yourstyle-ai

python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r backend/requirements.txt

cp .env.example .env   # then fill in your keys
python tests/check_data.py   # should print OK
```

Environment variables (see `.env.example`):

| Variable | Purpose |
|---|---|
| `CLOTHSY_API_KEY` | Clothsy AI try-on API (server only) |
| `GEMINI_API_KEY` | Gemini Flash |
| `SUPABASE_URL`, `SUPABASE_SERVICE_KEY` | Supabase project |
| `DATABASE_URL` | PostgreSQL connection string |

## Project structure

```
backend/    FastAPI app, agents, computer vision, recommendation
frontend/   Next.js app
data/       Catalog, embeddings, images (local only)
notebooks/  Experiments and data preparation
database/   SQL schema and import scripts
tests/      Data checks and agent tests
```

## Responsible use

- Photos are processed only with explicit user consent.
- Adults only: no minors, and no minor product images in the catalog.
- Photos are stored privately and can be deleted at any time.
- Skin tone and morphology estimates are uncertain; the app shows a confidence level and lets users correct results.
- No deceptive, harassing or explicit use.

## Roadmap

- [x] Catalog preparation and FashionCLIP embeddings
- [ ] Vision/Color agent
- [ ] Style agent
- [ ] Stylist agent with critic loop
- [ ] Clothsy try-on service
- [ ] LangGraph orchestration
- [ ] Frontend
- [ ] Deployment and demo

## License

MIT