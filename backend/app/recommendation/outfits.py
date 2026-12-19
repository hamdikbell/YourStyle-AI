import itertools
import pandas as pd
from backend.app.agents.style_agent import STYLES
from backend.app.recommendation.palette import color_score

SLOT = {
    "Tshirts": "top", "Shirts": "top", "Tops": "top", "Tunics": "top",
    "Sweaters": "top", "Sweatshirts": "top",
    "Trousers": "bottom", "Jeans": "bottom", "Shorts": "bottom", "Skirts": "bottom",
    "Leggings": "bottom", "Track Pants": "bottom", "Capris": "bottom", "Jeggings": "bottom",
    "Dresses": "onepiece", "Jumpsuit": "onepiece",
    "Casual Shoes": "shoes", "Formal Shoes": "shoes", "Sports Shoes": "shoes",
    "Flats": "shoes", "Heels": "shoes",
    "Handbags": "bag", "Clutches": "bag", "Backpacks": "bag", "Rucksacks": "bag",
    "Messenger Bag": "bag", "Laptop Bag": "bag", "Duffel Bag": "bag", "Jackets": "layer",
}
NEUTRALS = {"Black", "White", "Grey", "Charcoal", "Beige", "Cream", "Off White",
            "Navy Blue", "Grey Melange", "Taupe", "Brown"}
W = {"color": 0.40, "style": 0.35, "usage": 0.15, "season": 0.10}


def score_products(catalog: pd.DataFrame, profile, palette: dict) -> pd.DataFrame:
    d = catalog.copy()
    d["slot"] = d["article_type"].map(SLOT)
    d = d.dropna(subset=["slot"])
    if profile.gender != "Both":
        d = d[d["gender"].isin([profile.gender, "Unisex"])]
    d = d[~d["color"].isin(profile.avoid_colors)]
    d["c"] = d["color"].map(lambda c: color_score(c, palette))
    d = d[d["c"] > 0].copy()

    def style_score(r):
        s = 0.0
        for sid, w in profile.styles.items():
            st = STYLES[sid]
            s += w * (0.7 * (r["article_type"] in st["article_types"]) + 0.3 * (r["color"] in st["colors"]))
        return s

    d["s"] = d.apply(style_score, axis=1)
    d["u"] = d["usage"].map(lambda u: 1.0 if u in profile.usage else 0.3)
    d["se"] = d["season"].map(lambda x: 1.0 if profile.season in ("Any", x) else 0.5)
    d["score"] = W["color"] * d["c"] + W["style"] * d["s"] + W["usage"] * d["u"] + W["season"] * d["se"]
    return d


def harmony(items: list[dict]) -> float:
    colors = {i["color"] for i in items if i["color"] not in NEUTRALS}
    bonus = 0.08 if len(colors) <= 2 else -0.08
    names = [i["name"].lower() for i in items if i["slot"] in ("top", "bottom")]
    if sum("stripe" in n for n in names) >= 2:
        bonus -= 0.10
    return bonus


def _item(r) -> dict:
    return {"slot": r.slot, "id": int(r.id), "name": r.name, "color": r.color,
            "image_url": r.image_url, "score": round(float(r.score), 3),
            "style": round(float(r.s), 3), "usage_ok": bool(r.u == 1.0)}


def compose(scored: pd.DataFrame, k: int = 8, n: int = 3, exclude_ids: set | None = None,
            extra_min: float = 0.6) -> list[dict]:
    exclude_ids = exclude_ids or set()
    pool = scored[~scored["id"].isin(exclude_ids)]
    top = {s: [_item(r) for r in pool[pool.slot == s].nlargest(k, "score").itertuples()]
           for s in ("top", "bottom", "shoes", "bag", "onepiece", "layer")}

    combos = [list(p) for p in itertools.product(top["top"], top["bottom"], top["shoes"])]
    combos += [list(p) for p in itertools.product(top["onepiece"], top["shoes"])]

    ranked = sorted(
        ({"score": round(sum(i["score"] for i in c) / len(c) + harmony(c), 3), "items": c} for c in combos),
        key=lambda o: o["score"], reverse=True)

    chosen, used, used_colors, shoe_colors = [], set(), set(), set()
    n_onepiece = 0
    for o in ranked:
        ids = {i["id"] for i in o["items"]}
        main = o["items"][0]                              # haut ou robe
        shoe = next(i for i in o["items"] if i["slot"] == "shoes")
        is_one = main["slot"] == "onepiece"
        if (ids & used or main["color"] in used_colors
                or shoe["color"] in shoe_colors or (is_one and n_onepiece >= 2)):
            continue
        chosen.append(o)
        used |= ids
        used_colors.add(main["color"])
        shoe_colors.add(shoe["color"])
        n_onepiece += is_one
        if len(chosen) == n:
            break

    for o in chosen:                                   # couche et sac : facultatifs
        for slot in ("layer", "bag"):
            for cand in top[slot]:
                if (cand["id"] not in used and cand["score"] >= extra_min
                        and (cand["usage_ok"] or (slot == "layer" and "blazer" in cand["name"].lower()))
                        and cand["style"] >= 0.25):
                    o["items"].append(cand)
                    used.add(cand["id"])
                    break
    return chosen