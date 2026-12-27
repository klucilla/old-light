# witness

Who photographed the explosion without knowing? Given an explosion, this module asks public archives which photos cover that exact spot, and were taken before anyone knew.

## Answer key: SN 2023ixf

The search finds the photo that the ZTF telescope took on 19 May 2023 at 07:45 UTC, 9.7 hours before the discovery image. Perley and Irani (2023) had already reported it, so it tests the search. It is not a finding of ours.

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

## Sources

- ZTF photos, cited as they ask in the [release notes](https://irsa.ipac.caltech.edu/data/ZTF/docs/releases/ztf_release_notes_latest), section 1.a. Based on observations obtained with the Samuel Oschin Telescope 48-inch and the 60-inch Telescope at the Palomar Observatory as part of the Zwicky Transient Facility project. ZTF is supported by the National Science Foundation under Grants No. AST-1440341 and AST-2034437 and a collaboration including current partners Caltech, IPAC, the Oskar Klein Center at Stockholm University, the University of Maryland, University of California, Berkeley, the University of Wisconsin at Milwaukee, University of Warwick, Ruhr University, Cornell University, Northwestern University and Drexel University. Operations are conducted by COO, IPAC, and UW.
- Masci et al. 2018, how ZTF photos are processed, which the same page asks to cite: <https://doi.org/10.1088/1538-3873/aae8ac>
- IRSA, the archive that keeps them, cited as they ask in <https://irsa.ipac.caltech.edu/ack.html>. ZTF Image Service: <https://doi.org/10.26131/IRSA539>. This research has made use of the NASA/IPAC Infrared Science Archive, which is funded by the National Aeronautics and Space Administration and operated by the California Institute of Technology.
- Hipparcos catalogue, the stars of the globe, cited as they ask in <https://www.cosmos.esa.int/web/hipparcos/catalogues>. Credit: ESA
- Hosseinzadeh et al. 2023, <https://doi.org/10.3847/2041-8213/ace4c4>, and Hiramatsu et al. 2023, <https://doi.org/10.3847/2041-8213/acf299>: times and magnitudes only

The 54 ObsTAP archives only answered whether they have a photo. Nothing from them is shown.

## Terms of the pictures

Read on 27 December 2026.

- **Photos:** the [IPAC image policy](https://www.ipac.caltech.edu/page/image-use-policy) allows any use of images on IPAC's public sites, with credit. We found no separate licence for ZTF data files.
- **Stars:** Hipparcos is under [CC BY-NC 3.0 IGO](https://creativecommons.org/licenses/by-nc/3.0/igo/deed.en), so not for commercial use. We did not use the Bright Star Catalogue: [HEASARC](https://heasarc.gsfc.nasa.gov/w3browse/star-catalog/bsc5p.html) offers it only for scientific research and does not own the rights.
- **Amateur photos:** none is copied here.
