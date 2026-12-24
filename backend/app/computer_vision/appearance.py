from backend.app.computer_vision.color import analyze_skin
from backend.app.computer_vision.eyes import analyze_eyes
from backend.app.computer_vision.face import analyze_face
from backend.app.computer_vision.face_shape import analyze_face_shape
from backend.app.computer_vision.hair import analyze_hair, segment

from backend.app.computer_vision.body import analyze_body
from backend.app.computer_vision.face import load_rgb
from backend.app.computer_vision.morphology import QUESTIONS, label as shape_label

BLOCKING = {"no_face", "multiple_faces", "face_too_small"}


def build_profile(portrait: bytes) -> dict:
    f = analyze_face(portrait)
    if not f["face_found"] or BLOCKING & set(f["issues"]):
        return {"ok": False, "issues": f["issues"] or ["no_face"]}
    rgb, lm = f["image_rgb"], f["landmarks_px"]

    skin = analyze_skin(rgb, lm, f["quality"])
    hair = analyze_hair(rgb, segment(rgb))
    eyes = analyze_eyes(rgb, lm)
    eyes.pop("debug_mask", None)
    shape = analyze_face_shape(lm)
    return {
        "ok": True,
        "warnings": f["issues"],
        "quality": f["quality"],
        "skin": skin,
        "face_shape": shape,
        "hair": hair,
        "eyes": eyes,
    }


def build_body(photo: bytes, gender: str) -> dict:
    rgb = load_rgb(photo, 1024)
    h, w = rgb.shape[:2]
    r = analyze_body(rgb)
    if not r.get("ok"):
        return {"ok": False, "reason": r.get("reason"), "questions": QUESTIONS}
    lines = {k: {"y": v[0] / h, "x0": v[2] / w, "x1": v[3] / w}
             for k, v in r["debug_rows"].items()}
    ranking = [{"shape": x["shape"], "label": shape_label(x["shape"], gender), "prob": x["prob"]}
               for x in r["ranking"]]
    return {
        "ok": True,
        "needs_confirmation": True,
        "suggestion": ranking[0]["shape"],
        "ranking": ranking,
        "ratios": r["ratios"],
        "confidence": min(r["confidence"], 0.4),
        "lines": lines,
        "questions": QUESTIONS,
    }