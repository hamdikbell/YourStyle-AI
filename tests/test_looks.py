from backend.app.computer_vision.appearance import build_profile
from backend.app.recommendation.looks import build_looks
from backend.app.recommendation.shades import build_detailed_palette

p = build_profile(open("data/test/portrait.jpeg", "rb").read())
for tone in ("warm", "cool"):
    pal = build_detailed_palette(p["skin"], p["hair"], p["eyes"], tone)
    print("\n==", tone)
    for k, o in enumerate(build_looks(pal, "Women", "Daily casual"), 1):
        print(k, f"{o['match']}%", [(i["slot"], i["name"], i["color"]) for i in o["items"]])