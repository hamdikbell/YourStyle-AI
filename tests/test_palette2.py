import json
from backend.app.computer_vision.appearance import build_profile
from backend.app.recommendation.shades import build_detailed_palette

p = build_profile(open("data/test/portrait.jpeg", "rb").read())
for tone in (None, "warm", "cool"):
    pal = build_detailed_palette(p["skin"], p["hair"], p["eyes"], tone)
    print(f"\n== sous-ton {tone or 'photo'} -> {pal['undertone_used']} | teint {pal['depth']} | contraste {pal['contrast']} | à confirmer {pal['needs_confirmation']}")
    for k in ("near_face", "signature", "accents", "neutrals", "trend_2027", "avoid"):
        print(f"{k:11}:", ", ".join(f"{c['name']} {c['hex']}" for c in pal[k]))
    print("métaux     :", pal["metals"])