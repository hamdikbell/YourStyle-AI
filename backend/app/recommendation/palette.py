import json
from pathlib import Path

RULES = json.loads((Path(__file__).resolve().parents[1] / "knowledge_base" / "color_rules.json")
                   .read_text(encoding="utf-8"))
MIN_CONFIDENCE = 0.5


def build_palette(skin: dict, override_undertone: str | None = None) -> dict:
    tone = override_undertone or skin["undertone"]
    needs_confirmation = override_undertone is None and skin["confidence"] < MIN_CONFIDENCE
    if needs_confirmation:
        tone = "neutral"          # prudence : palette neutre tant que non confirmée

    base = RULES["undertone"][tone]
    depth = RULES["depth"][skin["depth"]]
    best = list(dict.fromkeys(depth["favor"] + base["best"]))
    neutrals = [c for c in base["neutrals"] if c not in depth["avoid"]]
    avoid = list(dict.fromkeys(base["avoid"] + depth["avoid"]))
    best = [c for c in best if c not in avoid and c not in neutrals]

    return {
        "undertone_used": tone,
        "depth": skin["depth"],
        "needs_confirmation": needs_confirmation,
        "best": best,
        "neutrals": neutrals,
        "avoid": avoid,
        "hex": {c: RULES["hex"].get(c) for c in best + neutrals + avoid},
    }


def color_score(color: str, palette: dict) -> float:
    if color in palette["avoid"]:
        return 0.0
    if color in palette["best"]:
        return 1.0
    if color in palette["neutrals"]:
        return 0.7
    return 0.4                     # couleur hors règles : ni bonne ni mauvaise