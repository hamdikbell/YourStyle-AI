import sys
from backend.app.computer_vision.face import analyze_face
from backend.app.computer_vision.face_shape import analyze_face_shape

for path in sys.argv[1:] or ["data/test/portrait.jpeg"]:
    f = analyze_face(open(path, "rb").read())
    print("\n==", path)
    if not f["face_found"]:
        print("pas de visage :", f["issues"])
        continue
    r = analyze_face_shape(f["landmarks_px"])
    print("mesures :", r["features"], "| rotation tête (yaw) :", r["yaw"])
    print("angle de la mâchoire (points) :", r["gonion_points"])
    print("résultat :", r["label"], "| confiance", r["confidence"], "| ajustement", r["fit"],
          "| incertain", r["uncertain"], "| problèmes", r["issues"])
    print("classement :", [(x["label"], x["prob"]) for x in r["ranking"]])