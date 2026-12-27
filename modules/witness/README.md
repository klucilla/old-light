# witness

Who photographed the explosion without knowing? Given an explosion, this module asks public archives which photos cover that exact spot, and were taken before anyone knew.

## Answer key: SN 2023ixf

The search finds the photo that the ZTF telescope took on 19 May 2023 at 07:45 UTC, 9.7 hours before the discovery image. Daniel Perley and Ido Irani had already reported it, so it tests the search. It is not a finding of ours.

| Check | Ours | Published |
| --- | --- | --- |
| Photos between the explosion and the discovery, whole sky | 439 | |
| Photos that cover the star | 1 | 1 |
| Brightness in that photo, green filter | 15.88 | 15.87 ± 0.01 |
| Two days earlier | nothing, down to about 20.7 | nothing, down to 21.27 |

`tests/` runs offline on recorded archive answers and a small cutout of the real photos.

## Run it

```
uv sync
uv run pytest                          # the answer key, offline
uv run pytest -m live                  # the same question, asked to the archive now
uv run python -X utf8 -m witness.archives   # asks the 54 archives that share the ObsTAP index
uv run python -X utf8 -m witness.build      # downloads the frames and draws the photos for the site
uv run python -X utf8 -m witness.sky        # the 439 photos and the stars of the globe
```

`raw/` and `cache/` hold downloads and git ignores both. `witness.build` downloads about 190 MB.

## Files

| File | What it does |
| --- | --- |
| `witness/find.py` | The search: which photos cover this point, between two moments |
| `witness/key.py` | What the papers say, with the DOI of each number |
| `witness/irsa.py` | Questions and downloads, IRSA archive (ZTF) |
| `witness/photos.py` | Puts frames on one grid and measures the star |
| `witness/archives.py` | Asks every ObsTAP archive. The answers are in `archives.json` |
| `witness/record.py` | Records the small files that the tests use |
| `partnership-astrobin.md` | Draft of a request to AstroBin. Not sent |

## Credit

Photos: ZTF, Caltech and IPAC. The [IPAC image policy](https://www.ipac.caltech.edu/page/image-use-policy) allows any use with credit. The full acknowledgment is on the scene's page. Processing: [Masci et al. 2018](https://doi.org/10.1088/1538-3873/aae8ac). Stars: Bright Star Catalogue, 5th edition, from [HEASARC](https://heasarc.gsfc.nasa.gov/w3browse/star-catalog/bsc5p.html).
