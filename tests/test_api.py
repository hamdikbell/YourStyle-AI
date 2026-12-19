import json, sys
import httpx

PHOTO = sys.argv[1] if len(sys.argv) > 1 else "data/test/portrait.jpeg"
answers = {"gender": "Men", "occasion": "Work or office",
           "vibes": ["Timeless and refined", "Clean and simple"],
           "season": "Fall", "avoid_colors": ["Orange"], "free_text": ""}

with httpx.stream("POST", "http://127.0.0.1:8000/analyze", timeout=180,
                  files={"portrait": ("p.jpg", open(PHOTO, "rb"), "image/jpeg")},
                  data={"answers": json.dumps(answers), "consent": "true", "adult": "true"}) as r:
    print("HTTP", r.status_code)
    for line in r.iter_lines():
        if not line.startswith("data: "):
            continue
        e = json.loads(line[6:])
        if e["event"] == "progress":
            print("…", e["label"])
        elif e["event"] == "error":
            print("ERREUR", e["code"], e["messages"])
        else:
            print("RÉSULTAT:", len(e["outfits"]), "tenues | à confirmer:", e["palette"]["needs_confirmation"])
            for k, o in enumerate(e["outfits"], 1):
                print(k, [i["name"] for i in o["items"]])