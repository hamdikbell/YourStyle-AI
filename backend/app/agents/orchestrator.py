from typing import Optional, TypedDict
from langgraph.graph import END, START, StateGraph

from backend.app.agents.style_agent import build_style_profile
from backend.app.agents.stylist_agent import run_stylist
from backend.app.computer_vision.color import analyze_skin
from backend.app.computer_vision.face import analyze_face
from backend.app.db import load_catalog
from backend.app.recommendation.palette import build_palette

BLOCKING = {"no_face", "multiple_faces", "face_too_small"}


class State(TypedDict, total=False):
    portrait: bytes
    answers: dict
    override_undertone: Optional[str]
    threshold: float
    issues: list
    warnings: list
    skin: dict
    palette: dict
    profile: dict
    result: dict
    error: str


def vision_node(s: State):
    f = analyze_face(s["portrait"])
    issues = f["issues"]
    if BLOCKING & set(issues):
        return {"error": "photo_rejected", "issues": issues}
    skin = analyze_skin(f["image_rgb"], f["landmarks_px"], f["quality"])
    if not skin.get("ok"):
        return {"error": "skin_not_measurable", "issues": issues}
    return {"skin": skin, "warnings": issues, "issues": issues}


def style_node(s: State):
    return {"profile": build_style_profile(s["answers"]).model_dump()}


def palette_node(s: State):
    return {"palette": build_palette(s["skin"], s.get("override_undertone"))}


def stylist_node(s: State):
    from backend.app.agents.style_agent import StyleProfile
    profile = StyleProfile(**s["profile"])
    return {"result": run_stylist(load_catalog(), profile, s["palette"], s.get("threshold", 7.0))}


def after_vision(s: State):
    return END if s.get("error") else ["palette", "style"]


g = StateGraph(State)
g.add_node("vision", vision_node)
g.add_node("style", style_node)
g.add_node("palette", palette_node)
g.add_node("stylist", stylist_node)
g.add_edge(START, "vision")
g.add_conditional_edges("vision", after_vision)
g.add_edge(["palette", "style"], "stylist")
g.add_edge("stylist", END)
graph = g.compile()