import numpy as np

# Contour du visage, de l'oreille au menton (gauche et droite, mêmes positions)
LEFT = [234, 93, 132, 58, 172, 136, 150, 149, 176, 148, 152]
RIGHT = [454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152]

# Valeurs de référence PROVISOIRES : (longueur/largeur, front/largeur,
# largeur à l'angle de la mâchoire/largeur, rétrécissement vers le menton)
SHAPES = {
    "oval":    (1.38, 0.78, 0.78, 0.65),
    "round":   (1.15, 0.80, 0.85, 0.70),
    "square":  (1.20, 0.82, 0.90, 0.75),
    "heart":   (1.30, 0.84, 0.72, 0.58),
    "diamond": (1.35, 0.70, 0.76, 0.62),
    "long":    (1.55, 0.80, 0.82, 0.68),
}
SCALE = np.array([0.12, 0.05, 0.06, 0.08])
LABELS = {"oval": "Ovale", "round": "Rond", "square": "Carré",
          "heart": "Cœur (triangle inversé)", "diamond": "Losange", "long": "Allongé"}
MAX_YAW = 0.15


def _d(lm, a, b) -> float:
    return float(np.linalg.norm(lm[a] - lm[b]))


def _turn(lm, ids, i) -> float:
    a, b, c = lm[ids[i - 1]], lm[ids[i]], lm[ids[i + 1]]
    v1, v2 = b - a, c - b
    cos = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-9)
    return float(np.degrees(np.arccos(np.clip(cos, -1, 1))))


def analyze_face_shape(landmarks_px) -> dict:
    lm = np.asarray(landmarks_px, dtype=float)
    cheek = _d(lm, 234, 454)
    yaw = abs(_d(lm, 1, 234) - _d(lm, 1, 454)) / cheek
    issues = ["head_turned"] if yaw > MAX_YAW else []

    turns = {i: (_turn(lm, LEFT, i) + _turn(lm, RIGHT, i)) / 2 for i in range(3, 8)}
    k = max(turns, key=turns.get)                           # angle de la mâchoire
    width = lambda i: _d(lm, LEFT[i], RIGHT[i])
    jaw = width(k)
    low = width(min(k + 2, 9))

    feats = {
        "length_width": _d(lm, 10, 152) / cheek,
        "forehead_width": _d(lm, 54, 284) / cheek,
        "jaw_angle_width": jaw / cheek,
        "chin_taper": low / jaw,
    }
    x = np.array(list(feats.values()))
    raw = {s: float(np.exp(-0.5 * np.sum(((x - np.array(p)) / SCALE) ** 2)))
           for s, p in SHAPES.items()}
    best_raw = max(raw.values())
    total = sum(raw.values()) or 1.0
    ranking = sorted(({"shape": s, "label": LABELS[s], "prob": round(v / total, 3)}
                      for s, v in raw.items()), key=lambda r: -r["prob"])

    fit = min(1.0, best_raw / 0.3)
    conf = min(0.6, ranking[0]["prob"] * fit)       # plafond tant que les valeurs ne sont pas calibrées
    if yaw > 0.10:
        conf *= 0.7
    return {
        "ok": not issues,
        "issues": issues,
        "uncertain": best_raw < 0.1,
        "yaw": round(yaw, 3),
        "gonion_points": [LEFT[k], RIGHT[k]],
        "features": {n: round(float(v), 3) for n, v in feats.items()},
        "fit": round(best_raw, 3),
        "shape": ranking[0]["shape"],
        "label": ranking[0]["label"],
        "confidence": round(conf, 2),
        "ranking": ranking[:3],
    }