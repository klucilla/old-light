"""Makes the reduced copies of the free photos that GitHub runs: 500 KB at most each, with nothing hidden inside. `python -m sky.small`"""
import io
from pathlib import Path

from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parents[1]
OUT = HERE / "tests" / "photos"
SKIES = ["sky-01", "sky-02", "sky-03", "sky-04", "sky-05", "sky-07", "sky-08", "sky-12"]
OTHERS = ["city-06", "rain-05", "blur-04", "dark-02"]
MOST = 500_000


def small(im: Image.Image) -> bytes:
    for side in (3000, 2600, 2200, 1900, 1600, 1300):
        less = im.copy()
        less.thumbnail((side, side), Image.LANCZOS)
        for quality in (88, 80):
            raw = io.BytesIO()
            less.save(raw, "WEBP", quality=quality, method=6)
            if raw.tell() <= MOST:
                return raw.getvalue()
    raise ValueError("still too large")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for k in SKIES + OTHERS:
        im = ImageOps.exif_transpose(Image.open(HERE / "cache" / "photos" / f"{k}.jpg")).convert("RGB")
        (OUT / f"{k}.webp").write_bytes(small(Image.frombytes("RGB", im.size, im.tobytes())))
