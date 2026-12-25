import itertools

import numpy as np
from skimage.color import deltaE_ciede2000, rgb2lab

from backend.app.db import load_catalog
from backend.app.recommendation.outfits import SLOT
from backend.app.recommendation.palette import RULES

HEX = RULES["hex"]
NEUTRAL = {"Black", "White", "Grey", "Charcoal", "Beige", "Cream", "Off White", "Navy Blue",
           "Grey Melange", "Taupe", "Brown", "Tan", "Khaki", "Coffee Brown", "Mushroom Brown",
           "Nude", "Silver"}
USAGE = {
    "Daily casual": ["Casual"],
    "Work or office": ["Smart Casual", "Formal"],
    "Evening or party": ["Party", "Smart Casual", "Formal"],
    "Sport or active": ["Sports", "Casual"],
}
SPORT_BAGS = {"Backpacks", "Rucksacks", "Duffel Bag", "Laptop Bag"}


def _lab(hexa: str) -> np.ndarray:
    rgb = np.array([[[int(hexa[i:i + 2], 16) for i in (1, 3, 5)]]], dtype=float) / 255.0
    return rgb2lab(rgb)[0, 0]


def _dist(lab: np.ndarray, labs: list) -> float:
    if not labs:
        return 99.0
    arr = np.array(labs)
    return float(deltaE_ciede2000(np.broadcast_to(lab, arr.shape), arr).min())


def _item(r) -> dict:
    return {"slot": r.slot, "id": int(r.id), "name": r.name, "color": r.color,
            "article_type": r.article_type, "image_url": r.image_url,
            "score": round(float(r.score), 3), "c": float(r.c)}


def _loud(items) -> int:
    return sum(i["color"] not in NEUTRAL for i in items)


def _rank(c) -> float:
    base = float(np.mean([i["score"] for i in c]))
    loud = _loud(c)
    if loud > 2:
        return base - 1.0                      # exclu dans la pratique
    colors = {i["color"] for i in c if i["color"] not in NEUTRAL}
    bonus = 0.0
    if loud == 2 and len(colors) == 1:
        bonus -= 0.10                          # deux pièces de la même couleur vive
    if loud >= 1 and len(c) - loud >= 1:
        bonus += 0.08                          # au moins un neutre pour équilibrer
    return base + bonus


def _pool(d, slot: str, k: int = 6) -> list[dict]:
    s = d[d.slot == slot]
    neu = s[s["color"].isin(NEUTRAL)].nlargest(k, "score")
    loud = s[~s["color"].isin(NEUTRAL)].nlargest(k, "score")
    return [_item(r) for r in list(neu.itertuples()) + list(loud.itertuples())]


def _compose(d, n: int, occasion: str) -> list[dict]:
    top = {s: _pool(d, s) for s in ("top", "bottom", "shoes", "bag", "onepiece", "layer")}
    combos = [list(p) for p in itertools.product(top["top"], top["bottom"], top["shoes"])]
    combos += [list(p) for p in itertools.product(top["onepiece"], top["shoes"])]
    ranked = sorted(combos, key=_rank, reverse=True)

    chosen, used, mains, shoe_colors, n_one = [], set(), set(), set(), 0
    for relax in (0, 1):
        for c in ranked:
            if len(chosen) == n:
                break
            ids = {i["id"] for i in c}
            main = c[0]
            shoe = next(i for i in c if i["slot"] == "shoes")
            one = main["slot"] == "onepiece"
            if ids & used or _loud(c) > 2 or (one and n_one >= 1 + relax):
                continue
            if not relax and (main["color"] in mains or shoe["color"] in shoe_colors):
                continue
            chosen.append({"score": round(_rank(c), 3), "items": list(c)})
            used |= ids
            mains.add(main["color"])
            shoe_colors.add(shoe["color"])
            n_one += one

    for o in chosen:                                   # couche et sac : facultatifs
        for slot in ("layer", "bag"):
            for cand in top[slot]:
                if cand["id"] in used or cand["c"] < 0.6:
                    continue
                if cand["color"] not in NEUTRAL and _loud(o["items"]) >= 1:
                    continue
                if slot == "bag" and cand["article_type"] in SPORT_BAGS and occasion != "Sport or active":
                    continue
                o["items"].append(cand)
                used.add(cand["id"])
                break
    return chosen


def build_looks(palette: dict, gender: str, occasion: str, n: int = 3) -> list[dict]:
    d = load_catalog().copy()
    d["slot"] = d["article_type"].map(SLOT)
    d = d.dropna(subset=["slot"])
    if gender != "Both":
        d = d[d["gender"].isin([gender, "Unisex"])]
    d = d[d["color"].isin(HEX)]

    like = [_lab(s["hex"]) for s in palette["signature"] + palette["accents"]]
    neutral = [_lab(s["hex"]) for s in palette["neutrals"]]
    avoid = [_lab(s["hex"]) for s in palette["avoid"]]
    cache: dict[str, float] = {}

    def color_score(name: str) -> float:
        if name not in cache:
            lab = _lab(HEX[name])
            db, dn, da = _dist(lab, like), _dist(lab, neutral), _dist(lab, avoid)
            c = max(1 - db / 45, 0.8 * (1 - dn / 45), 0.0)
            if da < 12 and da < min(db, dn):
                c *= 0.3
            cache[name] = min(c, 1.0)
        return cache[name]

    d["c"] = d["color"].map(color_score)
    d = d[d["c"] > 0.25].copy()
    ok = USAGE[occasion]
    d["u"] = d["usage"].map(lambda u: 1.0 if u in ok else 0.3)
    d["score"] = 0.65 * d["c"] + 0.35 * d["u"]

    c_by_id = dict(zip(d["id"], d["c"]))
    looks = _compose(d, n, occasion)
    for o in looks:
        o["match"] = int(round(100 * float(np.mean([c_by_id[i["id"]] for i in o["items"]]))))
        o["explanation"] = "Des couleurs proches de ta palette, avec au plus deux accents de couleur."
    return looks