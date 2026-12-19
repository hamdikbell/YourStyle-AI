import json, sys
from backend.app.agents.style_agent import build_style_profile
from backend.app.agents.stylist_agent import run_stylist
from backend.app.db import load_catalog
from backend.app.recommendation.palette import build_palette

threshold = float(sys.argv[1]) if len(sys.argv) > 1 else 7.0
answers = {"gender": "Men", "occasion": "Work or office",
           "vibes": ["Timeless and refined", "Clean and simple"],
           "season": "Fall", "avoid_colors": ["Orange"],
           "free_text": "I like neutral colors and well-cut jackets."}

profile = build_style_profile(answers)
palette = build_palette({"undertone": "neutral", "depth": "light", "confidence": 0.35})
res = run_stylist(load_catalog(), profile, palette, threshold)

print("critique disponible:", res["critic_available"])
print("\n--- JOURNAL ---")
for e in res["log"]:
    print(json.dumps(e, ensure_ascii=False))
print("\n--- TENUES ---")
for k, o in enumerate(res["outfits"], 1):
    print(f"\nTenue {k} | moteur {o['score']} | critique {o.get('critic_score')}")
    for i in o["items"]:
        print(f"  {i['slot']:9} {i['name']} ({i['color']})")
    print("  >", o["explanation"])