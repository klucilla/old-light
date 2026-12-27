"""Builds the light files of the scene: the curve, the plates and one modern photo of the same sky.

    uv run --group build python -m stars.build
"""
import base64
import csv
import gzip
import io
import json
import urllib.parse
import urllib.request
from datetime import UTC, datetime, timedelta

import numpy as np

from . import api, curve, key

OUT = key.ROOT.parent.parent / "site" / "public" / "data" / "stars"
RAW = key.ROOT / "raw"
RA, DEC = key.FIELD
SIZE = 800  # pixels of a plate picture. It covers 20 arcminutes of sky

# One sharp plate every few years, and one per night with a measurement during the explosion of February 1946.
PLATES = """i6455 i28786 i33056 i34749 md1083 mc16809 i41179 mc21432 mc24885 ir3 ir1513 ir5798 i58796
ai40047 ac39496 ai40062 ai40065 ee2387 ee2399 rh13802 ee2404 mc34601
ir10580 mc37081 rh16094 dny169 ir12521 dnb663 dnb2347 dnb3088 dnb6205""".split()

# Photoelectric B magnitudes by Gordon & Kron, as listed in Table 4 of Schaefer 2023, https://arxiv.org/abs/2303.04933
LAB = [(2431861.961, 3.68, 0.03), (2431863.951, 4.85, 0.03)]
# The same paper: peak at JD 2431860.0, magnitude 2.0 in V, seen by eye. The rise took hours
PEAK = (2431860.0, 2.0)
# Two ways to tie Gaia's blue band to B, both from Schaefer 2023: one B measurement of 2015 and the mean B of 2015 to 2022
ANCHOR = (2457369.676, 10.924)
MEAN_B = 10.81
GAIA = ("https://gea.esac.esa.int/data-server/data?RETRIEVAL_TYPE=EPOCH_PHOTOMETRY&ID=1220110705972528512"
        "&FORMAT=csv&DATA_STRUCTURE=DATAMODEL_GAIA&RELEASE=Gaia%20DR4")
SKY = "https://alasky.cds.unistra.fr/hips-image-services/hips2fits?" + urllib.parse.urlencode({
    "hips": "CDS/P/PanSTARRS/DR1/color-i-r-g", "width": 1600, "height": 800, "fov": 0.8, "projection": "TAN",
    "coordsys": "icrs", "ra": RA, "dec": DEC, "format": "jpg"})


def keep(name: str, url: str) -> bytes:
    """Downloads a file once."""
    file = RAW / name
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=300) as r:
            file.write_bytes(r.read())
    return file.read_bytes()


def years(jd) -> np.ndarray:
    return 1900 + (np.asarray(jd) - 2415020.5) / 365.25


def day(jd: float) -> str:
    return (datetime(2000, 1, 1, 12, tzinfo=UTC) + timedelta(days=jd - 2451545)).strftime("%Y-%m-%d")


def by_year(c: curve.Curve, least: int = 1) -> list[tuple[int, float, float, int]]:
    """Median and its error for each year."""
    out = []
    for y in np.unique(np.floor(c.year)):
        inside = np.floor(c.year) == y
        m = c.mag[inside]
        if len(m) >= least:
            out.append((int(y), float(np.median(m)), float(1.2533 * np.median(c.err[inside]) / np.sqrt(len(m))), len(m)))
    return out


def floor() -> float:
    """How much the yearly value of a star that never changes still wanders, from the ten stable stars."""
    wander = []
    for s in json.loads((key.DATA / "stars.json").read_text("utf8")):
        if not s["changes"]:
            mids = np.array([m for _, m, _, _ in by_year(key.load(s["name"]).good(), 5)])
            wander.extend(mids - np.median(mids))
    return float(np.percentile(np.abs(wander), 68))


def gaia() -> tuple[np.ndarray, np.ndarray]:
    rows = csv.DictReader(io.StringIO(keep("gaia/tcrb_dr4.csv", GAIA).decode()))
    seen = [(float(r["bp_obs_time"]) + 2455197.5, float(r["bp_mag"])) for r in rows if r["bp_obs_time"] and r["bp_mag"]]
    return tuple(np.array(sorted(x for x in seen if np.isfinite(x[1]))).T)


def picture(answer: str):
    """A plate as it looks on a light table: clear glass is white and stars are black."""
    from astropy.io import fits
    from PIL import Image

    a = fits.open(io.BytesIO(gzip.decompress(base64.b64decode(answer))))[0].data.astype(float)[::-1]
    sky = np.nanmedian(a)
    noise = 1.4826 * np.nanmedian(np.abs(a - sky))
    n = len(a)
    star = np.nanmax(a[n // 3 : 2 * n // 3, n // 3 : 2 * n // 3])
    dark = np.clip((np.nan_to_num(a, nan=sky) - sky - 0.5 * noise) / (0.8 * (star - sky)), 0, 1)
    return Image.fromarray(np.uint8(255 - 250 * dark)).resize((SIZE, SIZE), Image.LANCZOS)


def main() -> None:
    from PIL import Image

    (OUT / "plates").mkdir(parents=True, exist_ok=True)
    rows = api.lightcurve(api.star(RA, DEC))
    everything = curve.read(rows)
    good = everything.good()
    burnt = everything.burnt()
    burnt = burnt.pick((burnt.year > 1946) & (burnt.year < 1946.3))

    wander = floor()
    yearly = [[y + 0.5, round(m, 2), round(float(np.hypot(e, wander)), 2), n] for y, m, e, n in by_year(good) if y != 1946]
    # 1946 deserves every plate
    burst = good.pick((good.year >= 1946) & (good.year < 1947))
    in_1946 = [[round(float(y), 4), round(float(m), 2), round(float(np.hypot(e, wander)), 2)]
               for y, m, e in zip(burst.year, burst.mag, burst.err)]

    jd, bp = gaia()
    at = np.interp(ANCHOR[0], jd, bp)
    shifts = (ANCHOR[1] - at, MEAN_B - float(np.mean([np.median(bp[np.floor(years(jd)) == y]) for y in np.unique(np.floor(years(jd)))])))
    shift = float(np.mean(shifts))
    print(f"floor {wander:.3f} mag. Gaia shift: {shifts[0]:.2f} from one night, {shifts[1]:.2f} from the mean, using {shift:.2f}")
    modern = []
    for k in np.unique(np.floor(years(jd) * 4)):  # one point for each season
        inside = np.floor(years(jd) * 4) == k
        modern.append([round(float(np.mean(years(jd)[inside])), 3), round(float(np.median(bp[inside]) + shift), 2)])

    # What the star on screen follows: yearly values, and 1946 night by night
    lab = [[round(float(years(j)), 4), m, e] for j, m, e in LAB]
    nights: dict[int, list[float]] = {}
    for j, m in zip(burst.jd, burst.mag):
        nights.setdefault(int(j // 10), []).append(m)
    track = [[y, m] for y, m, _, _ in yearly] + [[y, m] for y, m, _ in lab] + modern
    track += [[round(float(years((k + 0.5) * 10)), 4), round(float(np.median(m)), 2)] for k, m in nights.items()]

    quiet = float(np.median(burst.mag[burst.jd < PEAK[0]]))
    track += [[round(float(years(PEAK[0] - 0.2)), 4), round(quiet, 2)], [round(float(years(PEAK[0])), 4), PEAK[1]]]

    where = {r["series"] + r["plate_number"]: r for r in rows if r["magcal_magdep"]}
    chosen = [where[p] for p in PLATES]
    answers = api.many([lambda r=r: api.ask("cutout", plate_id=f"{r['series']}{int(r['plate_number']):05d}",
                                            solution_number=int(r["solution_number"]), center_ra_deg=RA, center_dec_deg=DEC) for r in chosen])
    plates = []
    for name, r, answer in zip(PLATES, chosen, answers):
        picture(answer).save(OUT / "plates" / f"{name}.webp", quality=58, method=6)
        plates.append({"id": name, "year": round(float(years(float(r["date_jd"]))), 4), "day": day(float(r["date_jd"]))})
    Image.open(io.BytesIO(keep("sky/panstarrs-irg.jpg", SKY))).convert("RGB").save(OUT / "sky.webp", quality=72, method=6)

    data = {
        "yearly": yearly,
        "in1946": in_1946,
        "burnt": [[round(float(y), 4), round(float(m), 2)] for y, m in zip(burnt.year, burnt.mag)],
        "lab": lab,
        "peak": [round(float(years(PEAK[0])), 4), PEAK[1]],
        "modern": modern,
        "modernError": round(float(np.hypot(abs(shifts[0] - shifts[1]), wander)), 2),
        "points": [[round(float(y), 2), round(float(m), 2)] for y, m in zip(good.year, good.mag)],
        "track": sorted(track),
        "plates": plates,
    }
    (OUT / "curve.json").write_text(json.dumps(data, separators=(",", ":")) + "\n", "utf8")
    print(f"{len(good)} good points, {len(burnt)} burnt plates, {len(jd)} Gaia points, first burnt {day(burnt.jd.min())}")
    print(f"{sum(f.stat().st_size for f in OUT.rglob('*') if f.is_file()) / 1024:.0f} KB in {OUT}")


if __name__ == "__main__":
    main()
