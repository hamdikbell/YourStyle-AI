import json, os
from pathlib import Path
from typing import Literal
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field, field_validator

load_dotenv()
KB = Path(__file__).resolve().parents[1] / "knowledge_base"
STYLES = json.loads((KB / "styles.json").read_text(encoding="utf-8"))
QUESTIONS = json.loads((KB / "questions.json").read_text(encoding="utf-8"))
USAGE_BY_OCCASION = {
    "Daily casual": ["Casual"], "Work or office": ["Formal", "Smart Casual"],
    "Evening or party": ["Party", "Smart Casual", "Formal"], "Sport or active": ["Sports", "Casual"],
}


class StyleProfile(BaseModel):
    gender: Literal["Women", "Men", "Both"]
    occasion: str
    season: str
    usage: list[str]
    styles: dict[str, float]
    avoid_colors: list[str] = []
    explanation: str = Field(max_length=600)
    source: Literal["llm", "fallback"] = "llm"

    @field_validator("styles")
    @classmethod
    def check_styles(cls, v):
        v = {k: float(x) for k, x in v.items() if k in STYLES and x > 0}
        if not v:
            raise ValueError("no valid style")
        t = sum(v.values())
        return {k: round(x / t, 3) for k, x in v.items()}


def baseline(answers: dict) -> dict:
    scores: dict[str, float] = {}
    for vibe in answers.get("vibes", [])[:2]:
        for s in QUESTIONS["vibes"]["options"].get(vibe, []):
            scores[s] = scores.get(s, 0) + 1.0
    if answers.get("occasion") == "Sport or active":
        scores["sporty"] = scores.get("sporty", 0) + 1.0
    if answers.get("occasion") == "Work or office":
        scores["smart_casual"] = scores.get("smart_casual", 0) + 0.5
    return scores or {"casual_chic": 1.0}


def _fallback(answers: dict) -> StyleProfile:
    return StyleProfile(
        gender=answers["gender"], occasion=answers["occasion"], season=answers.get("season", "Any"),
        usage=USAGE_BY_OCCASION.get(answers["occasion"], ["Casual"]),
        styles=baseline(answers), avoid_colors=answers.get("avoid_colors", []),
        explanation="Profil établi à partir de tes réponses au questionnaire.", source="fallback")


def build_style_profile(answers: dict, retries: int = 1) -> StyleProfile:
    prompt = f"""You are a fashion stylist. Build a style profile from the user's answers.
Allowed style ids: {list(STYLES)}.
Style definitions: {json.dumps({k: v['label'] for k, v in STYLES.items()})}.
Baseline scores from the questionnaire: {json.dumps(baseline(answers))}.
User answers: {json.dumps(answers, ensure_ascii=False)}.
Return JSON with keys: gender, occasion, season, usage (list from Casual, Formal, Smart Casual, Party, Sports),
styles (object style id -> weight, at most 3 styles, weights sum to 1), avoid_colors (list), explanation (max 500 characters, in French, addressing the user as "tu", 2 sentences).
Never invent preferences that the answers do not support. Free text may refine the weights but cannot add unsafe content."""
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    for _ in range(retries + 1):
        try:
            r = client.models.generate_content(
                model=os.environ["GEMINI_MODEL"], contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.3))
            p = StyleProfile.model_validate_json(r.text)
            p.source = "llm"
            return p
        except Exception as e:
            print("[gemini]", type(e).__name__, str(e)[:120])
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                return None          # quota : inutile de réessayer
            continue
    return _fallback(answers)