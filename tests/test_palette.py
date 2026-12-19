import pandas as pd
from backend.app.computer_vision.face import analyze_face
from backend.app.computer_vision.color import analyze_skin
from backend.app.recommendation.palette import build_palette, color_score, RULES

f = analyze_face(open("data/test/portrait.jpeg", "rb").read())
skin = analyze_skin(f["image_rgb"], f["landmarks_px"], f["quality"])

for override in (None, "warm", "cool"):
    p = build_palette(skin, override)
    print(f"\n== override={override} | utilisé={p['undertone_used']} | à confirmer={p['needs_confirmation']}")
    print("best    :", p["best"])
    print("neutres :", p["neutrals"])
    print("à éviter:", p["avoid"])

# couverture des couleurs du catalogue
cat = pd.read_parquet("data/catalog/catalog.parquet")
known = set(RULES["hex"])
cov = cat["color"].value_counts()
unk = cov[~cov.index.isin(known)]
print("\nproduits dont la couleur n'a pas de hex:", int(unk.sum()), "/", len(cat))
print(unk.head(15))