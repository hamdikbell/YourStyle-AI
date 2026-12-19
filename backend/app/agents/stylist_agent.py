import json, os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
import copy
from backend.app.recommendation.outfits import _item, compose, score_products

load_dotenv()
THRESHOLD = 7.0
MAX_ITER = 2


class Critique(BaseModel):
    outfit: int
    score: float = Field(ge=0, le=10)
    issue: str = Field(max_length=200)
    weakest_slot: str


class CritiqueList(BaseModel):
    critiques: list[Critique]


class Explanations(BaseModel):
    explanations: list[str]

def _ask(prompt: str, schema, retries: int = 1):
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    for _ in range(retries + 1):
        try:
            r = client.models.generate_content(
                model=os.environ["GEMINI_MODEL"], contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json", temperature=0.2))
            data = json.loads(r.text)
            if isinstance(data, list):                    # liste nue : on l'enveloppe
                data = {next(iter(schema.model_fields)): data}
            return schema.model_validate(data)
        except Exception as e:
            print("[gemini]", type(e).__name__, str(e)[:120])
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                return None
            continue
    return None

def _describe(outfits):
    return [{"outfit": k, "items": [{"slot": i["slot"], "name": i["name"], "color": i["color"]}
                                    for i in o["items"]]} for k, o in enumerate(outfits)]


def _context(profile, palette):
    return {
        "gender": profile.gender, "occasion": profile.occasion, "season": profile.season,
        "styles": profile.styles,
        "palette": {k: palette[k] for k in ("best", "neutrals", "avoid")},
    }


def critique(outfits, profile, palette):
    prompt = f"""You are a strict fashion reviewer. Score each outfit from 0 to 10 for:
color harmony, fit with the occasion, fit with the style weights, and respect of the palette
(colors in 'avoid' are bad). 'weakest_slot' must be one of the slots of that outfit.
Use only the items given. Never invent products.
Context: {json.dumps(_context(profile, palette))}
Outfits: {json.dumps(_describe(outfits))}
Return JSON {{"critiques":[{{"outfit": <index>, "score": <0-10>, "issue": <French, max 150 chars>, "weakest_slot": <slot>}}]}}
with exactly one entry per outfit."""
    res = _ask(prompt, CritiqueList)
    if not res or len(res.critiques) != len(outfits):
        return None
    return {c.outfit: c for c in res.critiques if 0 <= c.outfit < len(outfits)}


def _repair(outfit, slot, scored, banned):
    slots = [i["slot"] for i in outfit["items"]]
    if slot not in slots:
        slot = min(outfit["items"], key=lambda i: i["score"])["slot"]
    old = next(i for i in outfit["items"] if i["slot"] == slot)
    banned.add(old["id"])
    if slot in ("layer", "bag"):
        outfit["items"] = [i for i in outfit["items"] if i["slot"] != slot]
        return old, None
    pool = scored[(scored.slot == slot) & ~scored["id"].isin(banned)
                  & (scored["color"] != old["color"])]
    others = [i["name"].lower() for i in outfit["items"]
              if i["slot"] in ("top", "bottom") and i["slot"] != slot]
    if slot in ("top", "bottom") and any("stripe" in n for n in others):
        pool = pool[~pool["name"].str.lower().str.contains("stripe")]
    cands = pool.nlargest(1, "score")
    if cands.empty:
        return old, None
    new = _item(next(cands.itertuples()))
    outfit["items"] = [new if i["slot"] == slot else i for i in outfit["items"]]
    banned.add(new["id"])
    return old, new

def _fallback_text(o):
    return "Tenue composée selon ton style et ton occasion ; la palette reste à confirmer."


def explain(outfits, profile, palette, crit=None):
    items = _describe(outfits)
    for k, d in enumerate(items):
        if crit and k in crit:
            d["critic_score"] = crit[k].score
            d["critic_issue"] = crit[k].issue
    ctx = _context(profile, palette)
    ctx["palette_confirmed"] = not palette["needs_confirmation"]
    prompt = f"""Write one explanation per outfit, in French, addressing the user as "tu", 2 short sentences each.
Rules:
- Do not repeat full product names; describe items naturally (for example "la chemise bleue rayée").
- Never claim these are the user's best or ideal colors; say they work well for the occasion and the style.
- If critic_score is below 7, mention the weakness honestly in one short clause.
- Mention only the given items and colors. Never invent details.
- Never mention the undertone or the palette confirmation; the app shows that separately.
- Explain WHY the outfit works (colors, occasion, style), do not just list the items.
Context: {json.dumps(ctx)}
Outfits: {json.dumps(items)}
Return JSON {{"explanations": [<one string per outfit, same order>]}}."""
    res = _ask(prompt, Explanations)
    if res and len(res.explanations) == len(outfits):
        return [e[:400] for e in res.explanations]
    return [_fallback_text(o) for o in outfits]


def run_stylist(catalog, profile, palette, threshold: float = THRESHOLD):
    log = []
    scored = score_products(catalog, profile, palette)
    outfits = compose(scored)
    banned = {i["id"] for o in outfits for i in o["items"]}
    crit = None
    best = {}                                    # index -> (note, tenue, critique)

    for it in range(MAX_ITER + 1):
        crit = critique(outfits, profile, palette)
        if crit is None:
            log.append({"step": "critic_unavailable", "iteration": it})
            break
        for k, c in crit.items():
            log.append({"step": "critique", "iteration": it, "outfit": k + 1,
                        "score": c.score, "issue": c.issue})
            if k not in best or c.score > best[k][0]:
                best[k] = (c.score, copy.deepcopy(outfits[k]), c)
        weak = [k for k, c in crit.items() if c.score < threshold]
        if not weak or it == MAX_ITER:
            break
        for k in weak:
            old, new = _repair(outfits[k], crit[k].weakest_slot, scored, banned)
            log.append({"step": "repair", "iteration": it, "outfit": k + 1,
                        "removed": old["name"], "added": new["name"] if new else None})

    if best:                                     # retour à la meilleure version
        for k, (s, snap, c) in best.items():
            if snap["items"] != outfits[k]["items"]:
                log.append({"step": "rollback", "outfit": k + 1, "kept_score": s})
            outfits[k] = snap
        crit = {k: v[2] for k, v in best.items()}

    texts = explain(outfits, profile, palette, crit)
    for k, o in enumerate(outfits):
        o["explanation"] = texts[k]
        if crit and k in crit:
            o["critic_score"] = crit[k].score
            o["critic_note"] = crit[k].issue
    return {"outfits": outfits, "log": log, "critic_available": crit is not None}
    