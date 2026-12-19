import json
import pandas as pd
from backend.app.agents.style_agent import STYLES, build_style_profile

cat = pd.read_parquet("data/catalog/catalog.parquet")
have = set(cat["article_type"])
for k, v in STYLES.items():
    unknown = [a for a in v["article_types"] if a not in have]
    if unknown:
        print("article_type absents pour", k, ":", unknown)
print("types du catalogue:", sorted(have))

answers = {"gender": "Men", "occasion": "Work or office",
           "vibes": ["Timeless and refined", "Clean and simple"],
           "season": "Fall", "avoid_colors": ["Orange"],
           "free_text": "I like neutral colors and well-cut jackets."}
p = build_style_profile(answers)
print(json.dumps(p.model_dump(), indent=2, ensure_ascii=False))