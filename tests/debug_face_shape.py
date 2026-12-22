import sys
import cv2, numpy as np
from backend.app.computer_vision.face import analyze_face

CANDIDATES = [
    ("A", 127, 356), ("B", 234, 454), ("C", 93, 323), ("D", 132, 361),
    ("E", 58, 288), ("F", 172, 397), ("G", 136, 365), ("H", 150, 379), ("I", 149, 378),
]
COLORS = [(0, 255, 0), (255, 0, 0), (0, 165, 255), (0, 0, 255), (255, 0, 255),
          (0, 255, 255), (255, 255, 0), (128, 0, 255), (0, 128, 128)]

path = sys.argv[1] if len(sys.argv) > 1 else "data/test/portrait.jpeg"
f = analyze_face(open(path, "rb").read())
if not f["face_found"]:
    raise SystemExit(f"pas de visage : {f['issues']}")
lm = f["landmarks_px"]
img = cv2.cvtColor(f["image_rgb"], cv2.COLOR_RGB2BGR)
ref = np.linalg.norm(lm[234] - lm[454])

for (name, a, b), color in zip(CANDIDATES, COLORS):
    pa, pb = tuple(map(int, lm[a])), tuple(map(int, lm[b]))
    cv2.line(img, pa, pb, color, 1)
    cv2.putText(img, name, (pa[0] - 14, pa[1] + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
    cv2.putText(img, name, (pb[0] + 4, pb[1] + 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
    print(f"{name} ({a}-{b}): {np.linalg.norm(lm[a] - lm[b]) / ref:.3f}")

name = path.replace("\\", "/").rsplit("/", 1)[-1].split(".")[0]
cv2.imwrite(f"data/test/cand_{name}.png", img)
print(f"aperçu : data/test/cand_{name}.png")