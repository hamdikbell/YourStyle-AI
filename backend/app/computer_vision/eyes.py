import cv2
import numpy as np
from skimage.color import lab2rgb, rgb2lab

# (centre de l'iris, 4 points du bord) et contour de l'ouverture de l'œil correspondant
EYES = {
    "a": (468, [469, 470, 471, 472],
          [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246], (159, 145, 33, 133)),
    "b": (473, [474, 475, 476, 477],
          [362, 382, 381, 380, 374, 373, 390, 249, 263, 466, 388, 387, 386, 385, 384, 398], (386, 374, 362, 263)),
}
MIN_IRIS_PX = 14


def _eye(rgb, lm, key):
    c, ring, poly_ids, (top, bot, left, right) = EYES[key]
    center = lm[c]
    r = float(np.mean([np.linalg.norm(lm[i] - center) for i in ring]))
    h, w = rgb.shape[:2]
    openness = float(np.linalg.norm(lm[top] - lm[bot]) / (np.linalg.norm(lm[left] - lm[right]) + 1e-9))
    x0, x1 = max(int(center[0] - r - 3), 0), min(int(center[0] + r + 4), w)
    y0, y1 = max(int(center[1] - r - 3), 0), min(int(center[1] + r + 4), h)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    dist = np.hypot(xx - center[0], yy - center[1])
    ring_mask = (dist >= 0.45 * r) & (dist <= 0.85 * r) & (yy >= center[1] - 0.15 * r)   # moitié basse, hors ombre de la paupière
    poly = np.zeros((h, w), np.uint8)
    cv2.fillPoly(poly, [lm[poly_ids].astype(np.int32)], 1)
    local = ring_mask & (poly[y0:y1, x0:x1] > 0)             # uniquement ce qui est visible
    full = np.zeros((h, w), bool)
    full[y0:y1, x0:x1] = local
    return {"iris_px": 2 * r, "openness": openness, "mask": full}


def _name(L, a, b):
    chroma = float(np.hypot(a, b))
    if b < -3 and chroma > 6:
        return "bleu"
    if a < -2 and b > 2 and chroma > 8:
        return "vert"
    if chroma < 9 and L > 38:
        return "gris"
    if L < 22:
        return "brun très foncé"
    if L < 32:
        return "brun foncé"
    if L < 42:
        return "brun"
    if chroma > 22:
        return "noisette / ambre"
    return "brun clair"


def analyze_eyes(rgb, landmarks_px) -> dict:
    lm = np.asarray(landmarks_px, dtype=float)
    if lm.shape[0] < 478:
        return {"ok": False, "reason": "no_iris_landmarks"}
    eyes = [_eye(rgb, lm, k) for k in EYES]
    if min(e["openness"] for e in eyes) < 0.15:
        return {"ok": False, "reason": "eyes_closed"}
    iris = min(e["iris_px"] for e in eyes)
    if iris < MIN_IRIS_PX:
        return {"ok": False, "reason": "iris_too_small", "iris_px": round(iris, 1)}

    mask = eyes[0]["mask"] | eyes[1]["mask"]
    px = rgb[mask]
    if len(px) < 40:
        return {"ok": False, "reason": "not_enough_iris_pixels"}
    lab = rgb2lab(px.reshape(-1, 1, 3) / 255.0).reshape(-1, 3)
    lab = lab[(lab[:, 0] > 8) & (lab[:, 0] < 75)]                  # retire reflets et noir pur
    if len(lab) < 30:
        return {"ok": False, "reason": "not_enough_iris_pixels"}
    lab = lab[lab[:, 0] <= np.percentile(lab[:, 0], 90)]           # retire les plus lumineux
    L, a, b = np.median(lab, axis=0)
    rgb_c = (lab2rgb(np.array([[[L, a, b]]]))[0, 0] * 255).clip(0, 255).astype(int)

    conf = 0.3 + 0.3 * min(1.0, (iris - MIN_IRIS_PX) / 16)
    if len(lab) < 150:
        conf *= 0.7
    return {
        "ok": True,
        "name": _name(L, a, b),
        "hex": "#%02x%02x%02x" % tuple(rgb_c),
        "lab": [round(float(L), 1), round(float(a), 1), round(float(b), 1)],
        "iris_px": round(iris, 1),
        "n_pixels": int(len(lab)),
        "confidence": round(min(conf, 0.6), 2),
        "debug_mask": mask,
    }