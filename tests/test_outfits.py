from backend.app.agents.style_agent import build_style_profile
from backend.app.db import load_catalog
from backend.app.recommendation.outfits import compose, score_products
from backend.app.recommendation.palette import build_palette

answers = {"gender": "Men", "occasion": "Work or office",
           "vibes": ["Timeless and refined", "Clean and simple"],
           "season": "Fall", "avoid_colors": ["Orange"],
           "free_text": "I like neutral colors and well-cut jackets."}
profile = build_style_profile(answers)
palette = build_palette({"undertone": "neutral", "depth": "light", "confidence": 0.35})

cat = load_catalog()
print("catalogue:", cat.shape)
scored = score_products(cat, profile, palette)
print("produits éligibles:", len(scored), scored["slot"].value_counts().to_dict())

for n, o in enumerate(compose(scored), 1):
    print(f"\nTenue {n} | score {o['score']}")
    for i in o["items"]:
        print(f"  {i['slot']:9} {i['name']} ({i['color']}) {i['score']}")

print("\nVestes éligibles:")
print(scored[scored.slot == "layer"][["name", "usage", "score"]].to_string())