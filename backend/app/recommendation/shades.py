# (nom, hex, température W/C/N, valeur L/M/D, clarté soft/bright/deep, famille, tendance 2027)
SHADES = [
    ("Rose poudré", "#E8C9C6", "N", "L", "soft", "rose", False),
    ("Vieux rose", "#C99A9F", "C", "M", "soft", "rose", False),
    ("Rose bonbon", "#F4A6C0", "C", "L", "bright", "rose", False),
    ("Fuchsia", "#D81B7A", "C", "D", "bright", "rose", False),
    ("Framboise", "#B5195B", "C", "D", "deep", "rose", False),
    ("Rose saumon", "#F4A38C", "W", "L", "soft", "rose", False),
    ("Rose thé", "#E6B7A9", "W", "L", "soft", "rose", False),
    ("Rouge tomate", "#D8402B", "W", "M", "bright", "rouge", False),
    ("Rouge cerise", "#C8102E", "C", "M", "bright", "rouge", False),
    ("Rouge primaire", "#D0021B", "N", "M", "bright", "rouge", True),
    ("Rouge brique", "#A63D2F", "W", "D", "soft", "rouge", False),
    ("Bordeaux", "#6D1A2B", "C", "D", "deep", "rouge", False),
    ("Corail", "#FF7F6B", "W", "M", "bright", "orange", False),
    ("Pêche", "#F9C5A5", "W", "L", "soft", "orange", False),
    ("Abricot", "#F6A56B", "W", "M", "soft", "orange", False),
    ("Orange brûlé", "#CC5500", "W", "D", "deep", "orange", False),
    ("Terracotta", "#C0644A", "W", "M", "soft", "orange", False),
    ("Rouille", "#A9441F", "W", "D", "soft", "orange", False),
    ("Jaune souci", "#F2A900", "W", "M", "bright", "jaune", True),
    ("Jonquille", "#F6D55C", "W", "L", "bright", "jaune", True),
    ("Banane", "#F3E08A", "W", "L", "soft", "jaune", True),
    ("Moutarde", "#C8962B", "W", "D", "soft", "jaune", False),
    ("Citron", "#F2E24C", "C", "L", "bright", "jaune", False),
    ("Beurre", "#F5E6B3", "W", "L", "soft", "jaune", False),
    ("Vert olive", "#6B6B2F", "W", "D", "soft", "vert", False),
    ("Vert mousse", "#7A8450", "W", "M", "soft", "vert", False),
    ("Vert kaki", "#8A8A4A", "W", "M", "soft", "vert", False),
    ("Vert pomme", "#8DB600", "W", "M", "bright", "vert", False),
    ("Vert sauge", "#A3B18A", "N", "L", "soft", "vert", False),
    ("Vert menthe", "#B9E4D0", "C", "L", "soft", "vert", False),
    ("Vert émeraude", "#0E7C5F", "C", "D", "bright", "vert", False),
    ("Vert forêt", "#1E4D3A", "N", "D", "deep", "vert", False),
    ("Turquoise aqua", "#19B5C9", "N", "M", "bright", "bleu", True),
    ("Bleu canard", "#0F6E7A", "N", "D", "deep", "bleu", False),
    ("Bleu ciel", "#A7CDEB", "C", "L", "soft", "bleu", False),
    ("Bleu poudré", "#B4C8DC", "C", "L", "soft", "bleu", False),
    ("Bleu cobalt", "#1F5FBF", "C", "M", "bright", "bleu", True),
    ("Bleu denim", "#4A6FA5", "N", "M", "soft", "bleu", False),
    ("Bleu pétrole", "#1F4E5F", "N", "D", "soft", "bleu", False),
    ("Bleu marine", "#1F2A56", "C", "D", "deep", "bleu", False),
    ("Lavande", "#BBA8DD", "C", "L", "soft", "violet", False),
    ("Lilas", "#C9A7D6", "C", "L", "soft", "violet", False),
    ("Mauve", "#A67B9E", "N", "M", "soft", "violet", False),
    ("Améthyste", "#8E5FB5", "C", "M", "bright", "violet", False),
    ("Prune", "#5E2750", "C", "D", "deep", "violet", False),
    ("Aubergine", "#3F1D3F", "N", "D", "deep", "violet", False),
    ("Camel", "#C19A6B", "W", "M", "soft", "neutre", False),
    ("Caramel", "#B7793F", "W", "M", "soft", "neutre", False),
    ("Chocolat", "#4E2E1F", "W", "D", "deep", "neutre", False),
    ("Café", "#6F4E37", "W", "D", "soft", "neutre", False),
    ("Taupe", "#8B7D6B", "N", "M", "soft", "neutre", False),
    ("Greige", "#A89F94", "W", "M", "soft", "neutre", False),
    ("Beige sable", "#D8C3A5", "W", "L", "soft", "neutre", False),
    ("Crème", "#F5EBD7", "W", "L", "soft", "neutre", False),
    ("Écru", "#E8DCC0", "W", "L", "soft", "neutre", False),
    ("Blanc cassé", "#F3F0E8", "N", "L", "soft", "neutre", False),
    ("Blanc pur", "#FFFFFF", "C", "L", "bright", "neutre", False),
    ("Gris perle", "#D6D6D8", "C", "L", "soft", "neutre", False),
    ("Gris anthracite", "#3B3F45", "C", "D", "deep", "neutre", False),
    ("Noir", "#111111", "C", "D", "deep", "neutre", False),
]

TEMP = {"warm": "W", "cool": "C", "neutral": "N"}
VALUE = {"L": 0, "M": 1, "D": 2}
DEPTH = {"light": 0, "medium": 1, "deep": 2}
CLARITY = {
    "low": {"soft": 1.0, "deep": 0.7, "bright": 0.6},
    "medium": {"soft": 0.85, "deep": 0.85, "bright": 0.85},
    "high": {"bright": 1.0, "deep": 1.0, "soft": 0.65},
}
METALS = {"warm": ["Or jaune", "Or rose"], "cool": ["Argent", "Or blanc"],
          "neutral": ["Or rose", "Argent", "Or jaune"]}
MIN_CONFIDENCE = 0.5
UNIVERSAL = {"Bleu marine", "Vert forêt", "Bordeaux", "Aubergine", "Bleu denim", "Bleu pétrole"}


def contrast_level(skin_L, hair_L=None, eye_L=None):
    darks = [x for x in (hair_L, eye_L) if x is not None]
    if not darks:
        return "medium"
    d = skin_L - min(darks)
    return "high" if d >= 45 else "medium" if d >= 30 else "low"


def _score(temp, value, clarity, tone, depth, contrast):
    t = TEMP[tone]
    ts = 1.0 if temp == t else 0.65 if "N" in (temp, t) else 0.15
    vs = {0: 1.0, 1: 0.7, 2: 0.35}[abs(VALUE[value] - DEPTH[depth])]
    return 0.5 * ts + 0.3 * vs + 0.2 * CLARITY[contrast][clarity]


def _out(s):
    return {"name": s[0], "hex": s[1], "family": s[5], "trend": s[6],
            "score": round(s[7], 2), "match": int(round(s[7] * 100))}


def build_detailed_palette(skin: dict, hair: dict | None = None, eyes: dict | None = None,
                           override_undertone: str | None = None) -> dict:
    needs = override_undertone is None and skin["confidence"] < MIN_CONFIDENCE
    tone = "neutral" if needs else (override_undertone or skin["undertone"])
    depth = skin["depth"]
    hair_L = hair["lab"][0] if hair and hair.get("ok") and hair.get("lab") else None
    eye_L = eyes["lab"][0] if eyes and eyes.get("ok") and eyes.get("lab") else None
    contrast = contrast_level(skin["skin_lab"][0], hair_L, eye_L)

    scored = [(*s, _score(s[2], s[3], s[4], tone, depth, contrast)) for s in SHADES]
    colors = sorted((s for s in scored if s[5] != "neutre"), key=lambda s: -s[7])
    neutrals = sorted((s for s in scored if s[5] == "neutre"), key=lambda s: -s[7])
    best = colors[:10]
    accents = [s for s in colors[10:] if s[4] == "bright" and s[7] >= 0.6][:4]
    trend = [s for s in colors if s[6] and s[7] >= 0.6][:4]
    avoid = [s for s in reversed(colors) if s[0] not in UNIVERSAL][:6]
    return {
        "undertone_used": tone, "depth": depth, "contrast": contrast, "needs_confirmation": needs,
        "near_face": [_out(s) for s in best[:5]],
        "signature": [_out(s) for s in best],
        "accents": [_out(s) for s in accents],
        "neutrals": [_out(s) for s in neutrals[:6]],
        "trend_2027": [_out(s) for s in trend],
        "avoid": [_out(s) for s in avoid],
        "metals": METALS[tone],
        "avoid_provisional": needs,
    }