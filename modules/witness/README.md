# witness

Who photographed the explosion without knowing? Given an explosion, this module asks public archives which photos cover that exact spot, and were taken before anyone knew.

## Hunts

| Hunt | Searched | Candidates | Rule and result | Everything we searched |
| --- | --- | --- | --- | --- |
| 1. Public ZTF photos from before the first record | 50 supernovas. 8 of them have no photo in the 30 days, and one more has no usable photo | 3 | [Rule](hunts/nearby-supernovas.md) | [One line per supernova](hunts/nearby-supernovas-results.csv), [every photo](hunts/nearby-supernovas-photos.csv), [what was already known](hunts/nearby-supernovas-known.csv) |
| 2. Films of the TESS satellite that end just before the first record | 29 of 113. The other 84 films are blind, because of scattered light. SN 2020cxd was already one of the 50 | 0. The films show 6 supernovas before their first record, all already published | [Rule](hunts/tess-films.md) | [One line per supernova](hunts/tess-films-results.csv), [the false alarms](hunts/tess-films-controls.csv), [the list](hunts/tess-films-list.csv) |
| 3. Public ZTF photos of supernovas that another telescope recorded first | 123 supernovas. 34 of them have no photo in the 30 days | 5, one of them weak | [Rule and result](hunts/nearby-supernovas-2.md) | [One line per supernova](hunts/nearby-supernovas-2-results.csv), [every photo](hunts/nearby-supernovas-2-photos.csv), [what was already known](hunts/nearby-supernovas-2-known.csv), [the list](hunts/nearby-supernovas-2-list.csv) |

Each rule had its own commit before we looked. Searched in all: 201 supernovas. 42 of them had no photo in the period: 8 of hunt 1 and 34 of hunt 3. Confirmed by other people so far: 0.

## Answer key: SN 2023ixf

The search finds the photo that the ZTF telescope took on 19 May 2023 at 07:45 UTC, 9.7 hours before the discovery image. Perley and Irani (2023) had already reported it, so it tests the search. It is not a finding of ours.

| Check | Ours | Published |
| --- | --- | --- |
| Photos between the explosion and the discovery, whole sky | 439 | |
| Photos that cover the star | 1 | 1 |
| Brightness in that photo, green filter | 15.88 | 15.87 ± 0.01 |
| Two days earlier | nothing, down to about 20.7 | nothing, down to 21.27 |

`tests/` runs offline on recorded archive answers and a small cutout of the real photos.

## The other known cases

Public photos that had the explosion before anyone said so. Nothing here is our discovery. We measured each one again:

| Case | What we measured | What was published |
| --- | --- | --- |
| SN 1895B | New light on the plates of 8, 10 and 11 July 1895, 25" east and 17" north of NGC 5253. Nothing on 4 June | 16" east, 23" north. Found by Williamina Fleming on 12 December 1895 |
| Abell 370 | December 2010 minus December 2015: three points around one galaxy, 7.3, 13.5 and 5.1 times the noise | The same three points (Chen et al. 2022) |
| SN 2008D | 677 X-rays in 10 minutes on 9 January 2008, against 1 on 6 January | The flash of Soderberg et al. 2008. Here the first photo and the discovery are the same observation |
| SN 1996cr | A dot in the red light of hydrogen in April 1999, 21 times redder than the typical one of the 34 around it | Bauer et al. 2008. In 2025 there are two dots at the place, and we could not tell which one it is |
| SN 2020cxd | The TESS film in steps of 3 hours: quiet until 16 February 2020, new light from 17 February, 7.7 times the noise at 04:45 UTC and 9.5 at 07:45 | [skydex](https://github.com/macrogrants/skydex), by Josh Ludan, had it two days before us. First record on 19 February, 12:44 UTC |

## Run it

```
uv sync
uv run pytest                          # the answer key, offline
uv run pytest -m live                  # the same question, asked to the archive now
uv run python -X utf8 -m witness.archives   # asks the 54 archives that share the ObsTAP index
uv run python -X utf8 -m witness.zfps test  # what the owner would ask the photometry service of ZTF. It sends nothing
uv run python -X utf8 -m witness.build      # downloads the frames and draws the photos for the site
uv run python -X utf8 -m witness.sky        # the 439 photos and the stars of the globe
uv run python -X utf8 -m witness.examples   # the five other known cases of the parade
uv run python -X utf8 -m witness.hunt judge # hunt 1. The other steps are at the top of witness/hunt.py
uv run python -X utf8 -m witness.tess_hunt  # hunt 2: prints its steps
uv run python -X utf8 -m witness.hunt3      # hunt 3: prints its steps. Any of them can be stopped and started again
uv run python -X utf8 -m witness.shelf      # the photos of the stories in daily/archive/
uv run --locked python -X utf8 -m witness.daily --day 2026-12-29 --state <folder> --out <empty folder>   # the story of the day
uv run --locked python -X utf8 -m witness.search --day 2026-12-31 --state <folder> --out <empty folder> --beside <tables of witness.daily>   # the places that stayed behind
```

`raw/` and `cache/` hold downloads and git ignores both. `witness.build` downloads about 190 MB, and `witness.examples` about 2 GB.

## Files

| File | What it does |
| --- | --- |
| `witness/find.py` | The search: which photos cover this point, between two moments |
| `witness/zfps.py` | The eight candidates in the photometry service of ZTF: one request, which only the owner sends, and [the rules of the comparison](hunts/zfps-eight.md) |
| `witness/key.py` | What the papers say, with the DOI of each number |
| `witness/irsa.py` | Questions and downloads, IRSA archive (ZTF) |
| `witness/photos.py` | Puts frames on one grid and measures the star |
| `witness/archives.py` | Asks every ObsTAP archive. The answers are in `archives.json` |
| `witness/examples.py` | Measures and draws SN 1895B, Abell 370, SN 2008D, SN 1996cr and SN 2020cxd |
| `witness/tns.py`, `witness/hunt.py` | Hunt 1: reads the TNS as a guest, and measures the ZTF photos |
| `witness/tess_list.py`, `witness/tess.py`, `witness/tess_hunt.py` | Hunt 2: makes the list, measures a TESS film, and runs the steps in the order of the rule |
| `witness/hunt3.py` | Hunt 3: makes the list, runs the measurement of hunt 1, and measures twice every number that decides |
| `witness/disk.py` | Reads a file from the disk itself, for the second measurement of hunt 3 |
| `witness/daily.py` | The daily story and the daily search, below |
| `witness/search.py` | The queue: what the daily search left behind, below |
| `witness/findings.py` | The photos of before and after on the page of findings, one pair for each file in `claims/` |
| `witness/shelf.py`, `daily/photos.json` | The stories of the archive: which piece of which photo we show |
| `daily/ideas.md` | The stories that are ready, and one line for each of the next ones |
| `witness/record.py` | Records the small files that the tests use |
| `partnership-astrobin.md` | Request to AstroBin, and the answer of 29 December 2026: they do not run searches for other projects. We do not search there |

## The daily story

Every day the robot of [docs/daily.md](../../docs/daily.md) asks `witness/daily.py` for one supernova. ZTF opens its photos 60 days later, so each day a night of two months ago opens to everyone. The program takes the supernovas that ZTF noticed only after that night, and measures their places in the photos of the night.

- **The star is not there yet:** the usual case. It becomes a story in three photos: the night that opened, the star at its strongest, and the star now
- **The star is already there:** an automatic lead, not checked, by [a rule written before the first photo](hunts/daily-night.md). It never becomes a candidate by itself, and it does not count on the scoreboard
- **Nothing new:** the dome was shut, or no star gave three good photos. The page then says so, and takes a story from the archive

Each day it also leaves `search.json`, by the contract of docs/daily-search.md: how many places answered, what was left out and why, and the leads. `--again <lead> --out <empty folder>` asks for every file once more and measures one lead from zero.

When the newest night has no photo, or IRSA does not give its photos that day, the program takes the newest of the last 7 nights that is still to be searched. What stays behind goes to the queue.

**Its limits:** at most 60 photos of the night, 8 minutes, one connection for each site, and only the supernovas that the ZTF Bright Transient Survey classified. "Now" is the last alert of ZTF, or of Rubin when ZTF stopped. A question comes back only after the others that fit that kind of star, and never one of the archive.

## The queue

Some places get no room on their day, and some get no answer from IRSA. `witness/search.py` brings each one back every day, until it is looked at or a reason is written. It also takes the whole nights that left the 7 nights of the collector without being searched. The measurement and the cut are the same, and [the rule](hunts/daily-night.md#the-queue-what-stayed-behind-comes-back) was written before any of these photos was asked for.

It runs in the separate job of [docs/daily-search.md](../../docs/daily-search.md), with one connection: at most 80 places and 105 minutes a day. It only reads the tables of the collector. Its own memory says what happened to each place:

| File | What it keeps |
| --- | --- |
| `places.json` | One line for each place: the days without an answer, and the answer or the reason that closed it |
| `nights.json` | The whole nights that came, and how each one ended |
| `leads.json` | The leads of the queue |
| `today.json` | The last day, so that the same day again gives the same answer |

**Its limits:** it doesn't make the list of supernovas again, so a star that got its class more than two months after the night is not searched. A day ends at the fifth lead, and the rest waits for the next day. It never touches the story of the day.

## Sources

- ZTF photos, cited as they ask in the [release notes](https://irsa.ipac.caltech.edu/data/ZTF/docs/releases/ztf_release_notes_latest), section 1.a. Based on observations obtained with the Samuel Oschin Telescope 48-inch and the 60-inch Telescope at the Palomar Observatory as part of the Zwicky Transient Facility project. ZTF is supported by the National Science Foundation under Grants No. AST-1440341 and AST-2034437 and a collaboration including current partners Caltech, IPAC, the Oskar Klein Center at Stockholm University, the University of Maryland, University of California, Berkeley, the University of Wisconsin at Milwaukee, University of Warwick, Ruhr University, Cornell University, Northwestern University and Drexel University. Operations are conducted by COO, IPAC, and UW.
- Masci et al. 2018, how ZTF photos are processed, which the same page asks to cite: <https://doi.org/10.1088/1538-3873/aae8ac>
- IRSA, the archive that keeps them, cited as they ask in <https://irsa.ipac.caltech.edu/ack.html>. ZTF Image Service: <https://doi.org/10.26131/IRSA539>. This research has made use of the NASA/IPAC Infrared Science Archive, which is funded by the National Aeronautics and Space Administration and operated by the California Institute of Technology.
- Hipparcos catalogue, the stars of the globe, cited as they ask in <https://www.cosmos.esa.int/web/hipparcos/catalogues>. Credit: ESA
- Hosseinzadeh et al. 2023, <https://doi.org/10.3847/2041-8213/ace4c4>, and Hiramatsu et al. 2023, <https://doi.org/10.3847/2041-8213/acf299>: times and magnitudes only
- DASCH, the Harvard plates of 1895 and 1935, cited as they ask in <https://dasch.cfa.harvard.edu/citing/>. This work has made use of data provided by Digital Access to a Sky Century @ Harvard (DASCH), which has been partially supported by NSF grants AST-0407380, AST-0909073, and AST-1313370. Work on DASCH Data Release 7 received support from the Smithsonian American Women’s History Initiative Pool.
- Hubble photos, from MAST, cited as they ask in <https://archive.stsci.edu/publishing/mission-acknowledgements>. This research is based on observations made with the NASA/ESA Hubble Space Telescope obtained from the Space Telescope Science Institute, which is operated by the Association of Universities for Research in Astronomy, Inc., under NASA contract NAS5–26555. These observations are associated with program(s) 7273, 11591, 14038, 17731.
- TESS films, cited as they ask in <https://archive.stsci.edu/publishing/mission-acknowledgements>. This paper includes data collected with the TESS mission, obtained from the MAST data archive at the Space Telescope Science Institute (STScI). Funding for US Institutions for the TESS mission is provided by the NASA Explorer Program. STScI is operated by the Association of Universities for Research in Astronomy, Inc., under NASA contract NAS5–26555. The squares were cut by TESScut (Brasseur et al. 2019)
- Swift X-rays, cited as they ask by HEASARC. This research has made use of data and/or software provided by the High Energy Astrophysics Science Archive Research Center (HEASARC), which is a service of the Astrophysics Science Division at NASA/GSFC.
- Color photos of NGC 5253, NGC 2770 and NGC 6395: [Legacy Surveys / D. Lang (Perimeter Institute)](https://www.legacysurvey.org/acknowledgment/)
- Pickering 1896, <https://www.nature.com/articles/053256a0>. Schaefer 1995, <https://doi.org/10.1086/309549>. Cendes et al. 2020, <https://arxiv.org/abs/2001.03558>. Chen et al. 2022, <https://doi.org/10.1038/s41586-022-05252-5>. Soderberg et al. 2008, <https://doi.org/10.1038/nature06997>. Bauer et al. 2008, <https://doi.org/10.1086/589761>
- The list of hunts 1 and 3: the [ZTF Bright Transient Survey](https://sites.astro.caltech.edu/ztf/bts/bts.php). [Fremling et al. 2020](https://doi.org/10.3847/1538-4357/ab8943), [Perley et al. 2020](https://doi.org/10.3847/1538-4357/abbd98) and [Rehemtulla et al. 2024](https://doi.org/10.3847/1538-4357/ad5666)
- The first record of each supernova: the [Transient Name Server](https://www.wis-tns.org/), the official list of the International Astronomical Union, and the notes of ATLAS in it
- ATLAS, which measures one place at a time when asked, on its [forced photometry server](https://fallingstar-data.com/forcedphot/): [Tonry et al. 2018](https://doi.org/10.1088/1538-3873/aabadf), [Smith et al. 2020](https://doi.org/10.1088/1538-3873/ab936e) and [Shingles et al. 2021](https://www.wis-tns.org/astronotes/astronote/2021-7). This work has made use of data from the Asteroid Terrestrial-impact Last Alert System (ATLAS) project. The Asteroid Terrestrial-impact Last Alert System (ATLAS) project is primarily funded to search for near earth asteroids through NASA grants NN12AR55G, 80NSSC18K0284, and 80NSSC18K1575; byproducts of the NEO search include images and catalogs from the survey area. This work was partially funded by Kepler/K2 grant J1944/80NSSC19K0112 and HST GO-15889, and STFC grants ST/T000198/1 and ST/S006109/1. The ATLAS science products have been made possible through the contributions of the University of Hawaii Institute for Astronomy, the Queen’s University Belfast, the Space Telescope Science Institute, the South African Astronomical Observatory, and The Millennium Institute of Astrophysics (MAS), Chile.
- Public Rubin alerts, when ZTF stopped looking: [NSF-DOE Vera C. Rubin Observatory](https://rubinobservatory.org/), through ALeRCE
- Public ZTF alerts: [ALeRCE](https://alerce.science/), [Förster et al. 2021](https://doi.org/10.3847/1538-3881/abe9bc). Known asteroids: [SkyBoT](https://ssp.imcce.fr/webservices/skybot/), of the IMCCE. Papers: [ADS](https://ui.adsabs.harvard.edu/). ATLAS measurements of two supernovas: [MSF-91bg](https://github.com/mekhi-woods/MSF-91bg)
- Photos of the stories in `daily/archive/`: [ESA/Hubble](https://esahubble.org/copyright/), [ESA/Webb](https://esawebb.org/copyright/), [ESO](https://www.eso.org/public/copyright/), [NOIRLab](https://noirlab.edu/public/copyright/) and [Spitzer](https://www.spitzer.caltech.edu/page/image-use-policy), whose photos came from the [image library of NASA](https://images.nasa.gov/). The credit of each photo, word for word, is in the `story.json` of its story. The days when Hubble and Webb took them come from the papers named there and from the list of observations of MAST.

The 54 ObsTAP archives only answered whether they have a photo. Nothing from them is shown.

## Terms of the pictures

Read on 27 December 2026.

- **Photos:** the [IPAC image policy](https://www.ipac.caltech.edu/page/image-use-policy) allows any use of images on IPAC's public sites, with credit. We found no separate licence for ZTF data files.
- **Stars:** Hipparcos is under [CC BY-NC 3.0 IGO](https://creativecommons.org/licenses/by-nc/3.0/igo/deed.en), so not for commercial use. We did not use the Bright Star Catalogue: [HEASARC](https://heasarc.gsfc.nasa.gov/w3browse/star-catalog/bsc5p.html) offers it only for scientific research and does not own the rights.
- **Harvard plates:** same terms as in `modules/stars/README.md`: credit and citation, and no licence of our own on the pictures.
- **Hubble:** STScI says its material may be freely used as in the public domain, with credit to NASA and STScI.
- **Legacy Surveys:** [CC BY 4.0](https://www.legacysurvey.org/acknowledgment/). The credit has to be on the picture, word for word.
- **ESA/Hubble, ESA/Webb and ESO**, read on 28 December 2026: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with the full credit in a clear place, and a note of what we changed.
- **Spitzer**, read on 29 December 2026: [any use, without asking](https://www.spitzer.caltech.edu/page/image-use-policy), with the credit NASA/JPL-Caltech and without suggesting that they endorse us.
- **Amateur photos:** none is copied here.
