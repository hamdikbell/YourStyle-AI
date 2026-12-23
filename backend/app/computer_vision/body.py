from pathlib import Path
import urllib.request

import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
import cv2

from backend.app.computer_vision.hair import segment

URL = ("https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
       "pose_landmarker_full/float16/latest/pose_landmarker_full.task")
MODEL = Path(__file__).resolve().parents[3] / "models" / "pose_landmarker_full.task"
_pose = None

# (épaules/hanches, taille/hanches) : valeurs PROVISOIRES, à vérifier sur plusieurs silhouettes
SHAPES = {
    "hourglass": (1.00, 0.72),
    "pear": (0.86, 0.80),
    "inverted_triangle": (1.16, 0.86),
    "rectangle": (1.00, 0.90),
    "apple": (1.02, 1.00),
}
LABELS = {"hourglass": "Sablier", "pear": "Poire (triangle)", "inverted_triangle": "Triangle inversé",
          "rectangle": "Rectangle", "apple": "Pomme (ovale)"}
SCALE = np.array([0.08, 0.08])


def _landmarker():
    global _pose
    if _pose is None:
        if not MODEL.exists():
            MODEL.parent.mkdir(exist_ok=True)
            urllib.request.urlretrieve(URL, MODEL)
        opts = vision.PoseLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(MODEL)), num_poses=1)
        _pose = vision.PoseLandmarker.create_from_options(opts)
    return _pose


def _run(row: np.ndarray, cx: int):
    """Largeur du segment continu de pixels 'personne' qui contient cx (les bras séparés sont exclus)."""
    n = len(row)
    cx = min(max(cx, 0), n - 1)
    if not row[cx]:
        near = np.flatnonzero(row[max(cx - 12, 0): cx + 13])
        if near.size == 0:
            return 0, cx, cx
        cx = max(cx - 12, 0) + int(near[np.argmin(np.abs(near - (cx - max(cx - 12, 0))))])
    l = r = cx
    while l > 0 and row[l - 1]:
        l -= 1
    while r < n - 1 and row[r + 1]:
        r += 1
    return r - l + 1, l, r


def analyze_body(rgb: np.ndarray) -> dict:
    h, w = rgb.shape[:2]
    res = _landmarker().detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb)))
    if not res.pose_landmarks:
        return {"ok": False, "reason": "no_body"}
    P = res.pose_landmarks[0]
    pts = np.array([[p.x * w, p.y * h] for p in P])
    vis = np.array([p.visibility for p in P])
    if (vis[[11, 12, 23, 24, 27, 28]] < 0.5).any() or (pts[[27, 28], 1] > h * 0.99).any():
        return {"ok": False, "reason": "body_not_fully_visible"}

    mask = segment(rgb) != 0
    mask = _remove_arms(mask, pts)
    sy, hy = pts[[11, 12], 1].mean(), pts[[23, 24], 1].mean()
    T = hy - sy
    if T < 0.08 * h:
        return {"ok": False, "reason": "body_too_small"}
    cx = int(pts[[11, 12, 23, 24], 0].mean())

    def rows(y0, y1):
        return [(min(max(y, 0), h - 1), *_run(mask[min(max(y, 0), h - 1)], cx))
                for y in range(int(y0), int(y1) + 1)]

    sh = rows(sy + 0.08 * T, sy + 0.08 * T)[0]
    wr = rows(sy + 0.45 * T, sy + 0.85 * T)
    sm = np.convolve([r[1] for r in wr], np.ones(5) / 5, mode="same")
    k = int(np.argmin(sm[2:-2])) + 2
    wa, wa_w = wr[k], float(sm[k])
    hi = max(rows(hy, hy + 0.25 * T), key=lambda r: r[1])
    if min(sh[1], wa_w, hi[1]) < 10:
        return {"ok": False, "reason": "silhouette_not_found"}

    sh_hip, wa_hip = sh[1] / hi[1], wa_w / hi[1]
    x = np.array([sh_hip, wa_hip])
    raw = {s: float(np.exp(-0.5 * np.sum(((x - np.array(p)) / SCALE) ** 2))) for s, p in SHAPES.items()}
    best, total = max(raw.values()), sum(raw.values()) or 1.0
    ranking = sorted(({"shape": s, "label": LABELS[s], "prob": round(v / total, 3)}
                      for s, v in raw.items()), key=lambda r: -r["prob"])

    
    conf = min(0.5, ranking[0]["prob"] * min(1.0, best / 0.3))
    
    return {
        "ok": True, "uncertain": best < 0.1, "arms_close": False,
        "ratios": {"shoulders_hips": round(sh_hip, 3), "waist_hips": round(wa_hip, 3)},
        "widths_px": {"shoulders": int(sh[1]), "waist": int(wa_w), "hips": int(hi[1])},
        "shape": ranking[0]["shape"], "label": ranking[0]["label"],
        "confidence": round(conf, 2), "ranking": ranking[:3],
        "debug_rows": {"shoulders": sh, "waist": wa, "hips": hi},"debug_mask": mask,
    }

def shape_from_answers(hips: str, waist: str) -> str:
    """hips : 'wider' | 'equal' | 'narrower' (par rapport aux épaules) ; waist : 'marked' | 'straight' | 'rounded'."""
    if waist == "rounded":
        return "apple"
    if hips == "wider":
        return "pear"
    if hips == "narrower":
        return "inverted_triangle"
    return "hourglass" if waist == "marked" else "rectangle"

def _remove_arms(mask, pts):
    """Retire bras et mains de la silhouette : le tronc seul reste."""
    cut = np.zeros(mask.shape, np.uint8)
    for s, e, wr, ix in ((11, 13, 15, 19), (12, 14, 16, 20)):   # épaule, coude, poignet, index
        start = pts[s] + 0.3 * (pts[e] - pts[s])                 # on garde la zone de l'épaule
        up = np.linalg.norm(pts[e] - pts[s])
        fo = np.linalg.norm(pts[wr] - pts[e])
        cv2.line(cut, tuple(start.astype(int)), tuple(pts[e].astype(int)), 1, max(3, int(0.45 * up)))
        cv2.line(cut, tuple(pts[e].astype(int)), tuple(pts[wr].astype(int)), 1, max(3, int(0.45 * fo)))
        cv2.line(cut, tuple(pts[wr].astype(int)), tuple(pts[ix].astype(int)), 1, max(3, int(0.6 * fo)))
        cv2.circle(cut, tuple(pts[ix].astype(int)), max(2, int(0.2 * fo)), 1, -1)
    return mask & (cut == 0)