import os, time, mimetypes, httpx
from dotenv import load_dotenv
import hashlib

load_dotenv()
BASE = "https://api.clothsyai.fabricvton.com/api/v1"
H = {"Authorization": f"Bearer {os.environ['CLOTHSY_API_KEY']}"}

PERSON = "data/test/model.jpeg"   # change en .png si besoin
GARMENT = "data/processed/images/42209.jpg"

def upload(c, path):
    ctype = mimetypes.guess_type(path)[0] or "image/jpeg"
    with open(path, "rb") as f:
        r = c.post(f"{BASE}/images", files={"file": (os.path.basename(path), f, ctype)})
    print("upload", path, r.status_code, r.text[:200])
    r.raise_for_status()
    return r.json()["id"]

with httpx.Client(headers=H, timeout=60) as c:
    person = upload(c, PERSON)
    garment = upload(c, GARMENT)

    key = hashlib.sha256(f"{PERSON}|{GARMENT}".encode()).hexdigest()[:32]
    r = c.post(
        f"{BASE}/tryons",
        headers={"Idempotency-Key": key},
        json={
            "personImageId": person,
            "garmentImageId": garment,
            "title": "Purple summer dress",
            "consent": True,
        },
    )
    print("create", r.status_code, r.text[:300])
    r.raise_for_status()
    tid = r.json()["id"]

    while True:
        s = c.get(f"{BASE}/tryons/{tid}").json()
        print(s.get("status"))
        if s.get("status") in ("success", "failed"):
            print(s)
            break
        time.sleep(3)