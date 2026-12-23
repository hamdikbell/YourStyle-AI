import sys
import cv2, numpy as np
from backend.app.computer_vision.face import analyze_face
from backend.app.computer_vision.hair import analyze_hair, segment

path = sys.argv[1] if len(sys.argv) > 1 else "data/test/portrait.jpeg"
f = analyze_face(open(path, "rb").read())
if not f["face_found"]:
    raise SystemExit(f"pas de visage : {f['issues']}")
rgb = f["image_rgb"]
mask = segment(rgb)
r = analyze_hair(rgb, mask)
print(r)
print("classes présentes :", {int(c): round(float((mask == c).mean()), 3) for c in np.unique(mask)})

over = rgb.copy()
over[mask == 1] = (0.5 * over[mask == 1] + 0.5 * np.array([0, 0, 255])).astype(np.uint8)
name = path.replace("\\", "/").rsplit("/", 1)[-1].split(".")[0]
cv2.imwrite(f"data/test/hair_{name}.png", cv2.cvtColor(over, cv2.COLOR_RGB2BGR))
print(f"aperçu : data/test/hair_{name}.png")