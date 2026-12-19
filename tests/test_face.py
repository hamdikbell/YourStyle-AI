from backend.app.computer_vision.face import analyze_face

raw = open("data/test/portrait.jpeg", "rb").read()
r = analyze_face(raw)
print("visage:", r["face_found"])
print("problèmes:", r["issues"])
print("qualité:", r["quality"])
print("image:", r["image_rgb"])