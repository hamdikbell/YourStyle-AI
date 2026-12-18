import asyncio, hashlib, io, os, time
from pathlib import Path
import httpx
from PIL import Image

BASE = "https://api.clothsyai.fabricvton.com/api/v1"
RESULTS = Path(__file__).resolve().parents[3] / "data" / "results"
RESULTS.mkdir(parents=True, exist_ok=True)


class ClothsyError(Exception):
    def __init__(self, message, code="CLOTHSY_ERROR"):
        super().__init__(message)
        self.code = code


def _headers():
    key = os.getenv("CLOTHSY_API_KEY")
    if not key:
        raise ClothsyError("CLOTHSY_API_KEY missing", "NO_KEY")
    return {"Authorization": f"Bearer {key}"}


def prepare_photo(raw: bytes, max_side: int = 1024) -> bytes:
    try:
        im = Image.open(io.BytesIO(raw)).convert("RGB")
    except Exception:
        raise ClothsyError("Invalid image", "INVALID_PHOTO")
    im.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=90)
    return buf.getvalue()


def cache_key(photo: bytes, product_id: int) -> str:
    return hashlib.sha256(photo + str(product_id).encode()).hexdigest()[:32]


async def _upload(c: httpx.AsyncClient, data: bytes, name: str) -> str:
    r = await c.post(f"{BASE}/images", files={"file": (name, data, "image/jpeg")})
    if r.status_code != 201:
        raise ClothsyError(r.text, "UPLOAD_FAILED")
    return r.json()["id"]


async def run_tryon(raw_photo: bytes, garment_path: Path, title: str,
                    product_id: int, retries: int = 1, timeout: int = 120) -> dict:
    photo = prepare_photo(raw_photo)
    key = cache_key(photo, product_id)
    out = RESULTS / f"{key}.jpg"
    if out.exists():
        return {"file": out.name, "cached": True}

    async with httpx.AsyncClient(headers=_headers(), timeout=60) as c:
        person_id = await _upload(c, photo, "person.jpg")
        garment_id = await _upload(c, Path(garment_path).read_bytes(), "garment.jpg")
        last_error = "unknown"

        for attempt in range(retries + 1):
            r = await c.post(
                f"{BASE}/tryons",
                headers={"Idempotency-Key": f"{key}-{attempt}"},
                json={"personImageId": person_id, "garmentImageId": garment_id,
                      "title": title, "consent": True},
            )
            if r.status_code != 202:
                raise ClothsyError(r.text, "CREATE_FAILED")
            tid = r.json()["id"]

            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                s = (await c.get(f"{BASE}/tryons/{tid}")).json()
                if s.get("status") == "success":
                    async with httpx.AsyncClient(timeout=60, follow_redirects=True) as d:
                        img = await d.get(s["resultUrl"])
                    img.raise_for_status()
                    out.write_bytes(img.content)
                    return {"file": out.name, "cached": False}
                if s.get("status") == "failed":
                    last_error = str(s)
                    break
                await asyncio.sleep(2.5)
            else:
                last_error = "timeout"

        raise ClothsyError(last_error, "TRYON_FAILED")