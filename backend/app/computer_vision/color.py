import cv2, numpy as np
from skimage.color import rgb2lab
from sklearn.cluster import KMeans

OVAL = [10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,
        148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
EXCLUDE = [
    [33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246],        # oeil g
    [362,382,381,380,374,373,390,249,263,466,388,387,386,385,384,398],     # oeil d
    [61,146,91,181,84,17,314,405,321,375,291,409,270,269,267,0,37,39,40,185],  # levres
    [70,63,105,66,107,55,65,52,53,46],                                     # sourcil g
    [300,293,334,296,336,285,295,282,283,276],                             # sourcil d
]


def _hull(lm, idx):
    return cv2.convexHull(lm[idx].astype(np.int32))


def skin_mask(shape, lm):
    h, w = shape[:2]
    m = np.zeros((h, w), np.uint8)
    cv2.fillConvexPoly(m, _hull(lm, OVAL), 255)
    for idx in EXCLUDE:
        cv2.fillConvexPoly(m, _hull(lm, idx), 0)
    k = max(3, int(0.015 * w))
    return cv2.erode(m, np.ones((k, k), np.uint8)) > 0


def _undertone(hue):
    # seuils provisoires, a calibrer sur plusieurs photos
    if hue < 52:
        return "cool", 52 - hue
    if hue > 60:
        return "warm", hue - 60
    return "neutral", min(hue - 52, 60 - hue)


def analyze_skin(rgb, lm, quality):
    mask = skin_mask(rgb.shape, lm)
    px = rgb[mask]
    if len(px) < 1000:
        return {"ok": False, "reason": "not_enough_skin_pixels"}

    lab = rgb2lab(px.reshape(-1, 1, 3) / 255.0).reshape(-1, 3)
    lo, hi = np.percentile(lab[:, 0], [10, 90])      # retire ombres et reflets
    lab = lab[(lab[:, 0] >= lo) & (lab[:, 0] <= hi)]

    km = KMeans(n_clusters=3, n_init=10, random_state=0).fit(lab)
    L, a, b = km.cluster_centers_[np.bincount(km.labels_).argmax()]
    hue = float(np.degrees(np.arctan2(b, a)))
    chroma = float(np.hypot(a, b))
    tone, margin = _undertone(hue)
    depth = "light" if L > 68 else "medium" if L > 50 else "deep"

    conf = min(1.0, margin / 6) * 0.7 + 0.3          # proche d'un seuil = moins sur
    if not 90 <= quality["brightness"] <= 190:
        conf *= 0.7
    if quality["sharpness"] < 80:
        conf *= 0.8
    conf = round(min(conf, 0.85), 2)                  # plafond : photo unique, balance des blancs inconnue

    rgb_c = np.clip(__import__("skimage.color", fromlist=["lab2rgb"]).lab2rgb(
        np.array([[[L, a, b]]]))[0, 0] * 255, 0, 255).astype(int)
    return {
        "ok": True,
        "skin_lab": [round(float(L), 1), round(float(a), 1), round(float(b), 1)],
        "skin_hex": "#%02x%02x%02x" % tuple(rgb_c),
        "hue_angle": round(hue, 1),
        "chroma": round(chroma, 1),
        "undertone": tone,
        "depth": depth,
        "confidence": conf,
        "n_pixels": int(len(px)),
    }