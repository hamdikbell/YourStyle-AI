import io, urllib.request
from pathlib import Path
import cv2, numpy as np
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
from PIL import Image, ImageOps

URL = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/"
       "face_landmarker/float16/1/face_landmarker.task")
MODEL = Path(__file__).resolve().parents[3] / "models" / "face_landmarker.task"
_landmarker = None


def _get_landmarker():
    global _landmarker
    if _landmarker is None:
        if not MODEL.exists():
            MODEL.parent.mkdir(exist_ok=True)
            urllib.request.urlretrieve(URL, MODEL)
        opts = vision.FaceLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(MODEL)),
            num_faces=2,
        )
        _landmarker = vision.FaceLandmarker.create_from_options(opts)
    return _landmarker


def load_rgb(raw: bytes, max_side: int = 1024) -> np.ndarray:
    im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
    im.thumbnail((max_side, max_side))
    return np.array(im)


def analyze_face(raw: bytes) -> dict:
    rgb = load_rgb(raw)
    h, w = rgb.shape[:2]
    res = _get_landmarker().detect(
        mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))

    out = {"face_found": False, "issues": [], "quality": {}, "landmarks_px": None}
    if not res.face_landmarks:
        out["issues"].append("no_face")
        return out
    if len(res.face_landmarks) > 1:
        out["issues"].append("multiple_faces")

    lm = np.array([[p.x * w, p.y * h] for p in res.face_landmarks[0]])
    x0, y0 = lm.min(axis=0).astype(int)
    x1, y1 = lm.max(axis=0).astype(int)
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, w), min(y1, h)

    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    face = gray[y0:y1, x0:x1]
    brightness = float(face.mean()) if face.size else 0.0
    sharpness = float(cv2.Laplacian(face, cv2.CV_64F).var()) if face.size else 0.0
    ratio = float(((x1 - x0) * (y1 - y0)) / (w * h))

    if brightness < 60:
        out["issues"].append("too_dark")
    if brightness > 200:
        out["issues"].append("too_bright")
    if sharpness < 40:
        out["issues"].append("blurry")
    if ratio < 0.06:
        out["issues"].append("face_too_small")

    out.update(
        face_found=True,
        landmarks_px=lm,
        image_rgb=rgb,
        quality={"brightness": round(brightness, 1),
                 "sharpness": round(sharpness, 1),
                 "face_ratio": round(ratio, 3),
                 "n_landmarks": len(lm)},
    )
    return out