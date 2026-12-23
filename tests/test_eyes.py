import sys
import cv2, numpy as np
from backend.app.computer_vision.face import analyze_face
from backend.app.computer_vision.eyes import analyze_eyes

path = sys.argv[1] if len(sys.argv) > 1 else "data/test/portrait.jpeg"
f = analyze_face(open(path, "rb").read())
if not f["face_found"]:
    raise SystemExit(f"pas de visage : {f['issues']}")
rgb, lm = f["image_rgb"], f["landmarks_px"]
r = analyze_eyes(rgb, lm)
print({k: v for k, v in r.items() if k != "debug_mask"})

if r.get("debug_mask") is not None:
    over = rgb.copy()
    m = r["debug_mask"]
    over[m] = (0.3 * over[m] + 0.7 * np.array([255, 0, 255])).astype(np.uint8)
    pts = lm[[33, 133, 362, 263, 159, 145, 386, 374]]
    x0, y0 = pts.min(axis=0).astype(int) - 25
    x1, y1 = pts.max(axis=0).astype(int) + 25
    crop = over[max(y0, 0):y1, max(x0, 0):x1]
    crop = cv2.resize(crop, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
    name = path.replace("\\", "/").rsplit("/", 1)[-1].split(".")[0]
    cv2.imwrite(f"data/test/eyes_{name}.png", cv2.cvtColor(crop, cv2.COLOR_RGB2BGR))
    print(f"aperçu : data/test/eyes_{name}.png")