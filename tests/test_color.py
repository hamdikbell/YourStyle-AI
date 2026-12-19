import cv2, numpy as np
from backend.app.computer_vision.face import analyze_face
from backend.app.computer_vision.color import analyze_skin, skin_mask

raw = open("data/test/portrait.jpeg", "rb").read()
f = analyze_face(raw)
assert f["face_found"], f["issues"]

res = analyze_skin(f["image_rgb"], f["landmarks_px"], f["quality"])
print(res)

# apercu visuel de la zone analysee
m = skin_mask(f["image_rgb"].shape, f["landmarks_px"])
over = f["image_rgb"].copy()
over[m] = (0.5 * over[m] + 0.5 * np.array([0, 255, 0])).astype(np.uint8)
cv2.imwrite("data/test/skin_mask.png", cv2.cvtColor(over, cv2.COLOR_RGB2BGR))
print("aperçu: data/test/skin_mask.png")