"""Opens photos as the page does (turned by EXIF, gray, 3,000 pixels at most) and gives them to the program of the page, in Node."""
import io
import json
import struct
import subprocess
from pathlib import Path

from PIL import Image, ImageOps

RUN = Path(__file__).resolve().parents[1] / "tests" / "look.mts"
LONGEST = 3000


def gray(raw: bytes) -> Image.Image:
    im = Image.open(io.BytesIO(raw))
    im = ImageOps.exif_transpose(im).convert("L")
    if max(im.size) > LONGEST:
        k = LONGEST / max(im.size)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.BOX)
    return im


def job(ident: str, im: Image.Image | None = None, **more) -> bytes:
    head = {"id": ident, **more} if im is None else {"id": ident, "w": im.width, "h": im.height, **more}
    text = json.dumps(head).encode()
    return struct.pack("<I", len(text)) + text + (im.tobytes() if im else b"")


def look(jobs: list[bytes]) -> list[dict]:
    r = subprocess.run(["node", str(RUN)], input=b"".join(jobs), capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode()[-1500:])
    return [json.loads(line) for line in r.stdout.decode().splitlines()]
