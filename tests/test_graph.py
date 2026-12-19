import json
from backend.app.agents.orchestrator import graph

answers = {"gender": "Men", "occasion": "Work or office",
           "vibes": ["Timeless and refined", "Clean and simple"],
           "season": "Fall", "avoid_colors": ["Orange"],
           "free_text": "I like neutral colors and well-cut jackets."}
state = {"portrait": open("data/test/portrait.jpeg", "rb").read(), "answers": answers}

final = {}
for update in graph.stream(state, stream_mode="updates"):
    for node, out in update.items():
        print("✔", node, "->", list(out.keys()))
        final.update(out)

if final.get("error"):
    print("ERREUR:", final["error"], final.get("issues"))
else:
    print("\nSous-ton utilisé:", final["palette"]["undertone_used"],
          "| à confirmer:", final["palette"]["needs_confirmation"])
    print("Styles:", final["profile"]["styles"])
    for k, o in enumerate(final["result"]["outfits"], 1):
        print(f"\nTenue {k} | critique {o.get('critic_score')}")
        for i in o["items"]:
            print("  ", i["slot"], "-", i["name"])
        print("  >", o["explanation"])