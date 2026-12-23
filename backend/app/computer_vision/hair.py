import urllib.request
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
from skimage.color import lab2rgb, rgb2lab

URL = ("https://storage.googleapis.com/mediapipe-models/image_segmenter/"
       "selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite")
MODEL = Path(__file__).resolve().parents[3] / "models" / "selfie_multiclass.tflite"
HAIR = 1                                   # classes : 0 fond, 1 cheveux, 2 peau corps, 3 peau visage, 4 vêtements, 5 autre
_seg = None


def _segmenter():
    global _seg
    if _seg is None:
        if not MODEL.exists():
            MODEL.parent.mkdir(exist_ok=True)
            urllib.request.urlretrieve(URL, MODEL)
        opts = vision.ImageSegmenterOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(MODEL)),
            output_category_mask=True)
        _seg = vision.ImageSegmenter.create_from_options(opts)
    return _seg


def segment(rgb: np.ndarray) -> np.ndarray:
    res = _segmenter().segment(mp.Image(image_format=mp.ImageFormat.SRGB,
                                        data=np.ascontiguousarray(rgb)))
    mask = np.array(res.category_mask.numpy_view())
    if mask.ndim == 3:
        mask = mask[..., 0]
    if mask.shape[:2] != rgb.shape[:2]:
        mask = cv2.resize(mask, (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_NEAREST)
    return mask


def _name(L: float, a: float, b: float) -> str:
    chroma = float(np.hypot(a, b))
    hue = float(np.degrees(np.arctan2(b, a)))
    if chroma < 8 and L > 62:
        return "gris / blanc"
    if chroma < 8 and L > 45:
        return "gris"
    if hue < 50 and chroma > 25 and L < 60:
        return "roux / auburn"
    if L < 12:
        return "noir"
    if L < 20:
        return "brun très foncé"
    if L < 30:
        return "brun foncé"
    if L < 40:
        return "châtain"
    if L < 50:
        return "châtain clair"
    if L > 62 and hue > 65:
        return "blond"
    return "blond foncé"


def analyze_hair(rgb: np.ndarray, mask: np.ndarray | None = None) -> dict:
    if mask is None:
        mask = segment(rgb)
    hair = mask == HAIR
    share = float(hair.mean())
    k = max(3, int(0.004 * rgb.shape[1]))
    hair = cv2.erode(hair.astype(np.uint8), np.ones((k, k), np.uint8)) > 0
    px = rgb[hair]
    if share < 0.015 or len(px) < 800:
        return {"ok": False, "reason": "hair_not_visible", "hair_share": round(share, 3)}

    lab = rgb2lab(px.reshape(-1, 1, 3) / 255.0).reshape(-1, 3)
    lo, hi = np.percentile(lab[:, 0], [8, 92])                 # retire reflets et ombres dures
    lab = lab[(lab[:, 0] >= lo) & (lab[:, 0] <= hi)]
    med = np.median(lab, axis=0)
    L, a, b = med
    dominance = float((np.linalg.norm(lab - med, axis=1) < 15).mean())
    rgb_c = (lab2rgb(np.array([[[L, a, b]]]))[0, 0] * 255).clip(0, 255).astype(int)

    conf = min(0.85, 0.4 + 0.5 * dominance)
    if share < 0.04:
        conf *= 0.7
    return {
        "ok": True,
        "name": _name(L, a, b),
        "hex": "#%02x%02x%02x" % tuple(rgb_c),
        "lab": [round(float(L), 1), round(float(a), 1), round(float(b), 1)],
        "hair_share": round(share, 3),
        "confidence": round(conf, 2),
    }