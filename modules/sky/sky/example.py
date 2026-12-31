"""The ready example of the page: the sum of seven photos of a phone, authorized by the owner, and the names that the program finds in it.

    uv run python -m sky.example <the sum, in JPEG>        writes example.webp and example.json in site/public/data/sky/

The file is remade from the pixels, so nothing hidden in the original goes along. The originals are not in the repository: they say where they were taken.
"""
import io
import json
import subprocess
import sys

from PIL import Image

from .look import gray, job
from .stars import HERE, OUT

DAY = "2021-04-21"  # the day may be told, the hour not
LIMIT = 500_000


def main(path: str) -> None:
    im = Image.open(path).convert("RGB")
    clean = Image.frombytes("RGB", im.size, im.tobytes())
    for quality in range(88, 40, -4):
        buf = io.BytesIO()
        clean.save(buf, "WEBP", quality=quality, method=6)
        if buf.tell() <= LIMIT:
            break
    raw = buf.getvalue()
    (OUT / "example.webp").write_bytes(raw)
    r = subprocess.run(["node", str(HERE / "tests" / "example.mts"), DAY], input=job("example", gray(raw)), capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode()[-1500:])
    (OUT / "example.json").write_bytes(r.stdout)
    got = json.loads(r.stdout)
    print(len(raw), quality, len(r.stdout), {k: v for k, v in got.items() if k not in ("lines", "marks")}, [m["name"]["pt"] for m in got["marks"]])


if __name__ == "__main__":
    main(sys.argv[1])
