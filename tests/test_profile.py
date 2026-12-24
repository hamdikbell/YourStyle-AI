import json, sys
from backend.app.computer_vision.appearance import build_profile

path = sys.argv[1] if len(sys.argv) > 1 else "data/test/portrait.jpeg"
r = build_profile(open(path, "rb").read())
print(json.dumps(r, indent=2, ensure_ascii=False, default=str))