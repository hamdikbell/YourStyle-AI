import sys
import cv2
import numpy as np
from backend.app.computer_vision.body import analyze_body
from backend.app.computer_vision.face import load_rgb

path = sys.argv[1] if len(sys.argv) > 1 else "data/test/model.jpeg"
rgb = load_rgb(open(path, "rb").read(), 1024)
r = analyze_body(rgb)
print({k: v for k, v in r.items() if k not in ("debug_rows", "debug_mask")})

if r.get("ok"):
    img = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    m = r["debug_mask"]
    img[m] = (0.65 * img[m] + 0.35 * np.array([255, 160, 0])).astype(np.uint8)
    for (name, (y, wd, l, rr)), c in zip(r["debug_rows"].items(), [(0, 255, 0), (0, 165, 255), (0, 0, 255)]):
        cv2.line(img, (l, y), (rr, y), c, 3)
    out = path.replace("\\", "/").rsplit("/", 1)[-1].split(".")[0]
    cv2.imwrite(f"data/test/body_{out}.png", img)
    print(f"aperçu : data/test/body_{out}.png (bleu = tronc retenu, vert épaules, orange taille, rouge hanches)")
