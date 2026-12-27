# asteroids

Finds asteroids too faint for any single photo: guess a direction and a speed, slide 144 photos of one night to follow it, add them up.

- **Photos:** Zwicky Transient Facility (ZTF), field 563, CCD 15, quadrant 1, 14 January 2020: 144 photos of 30 seconds in 2.95 hours, from the public archive at [IRSA](https://irsa.ipac.caltech.edu/Missions/ztf.html). We use the archive's own star-free ("difference") photos.
- **What is already known there:** [SkyBoT](https://ssp.imcce.fr/webservices/skybot/), the list of known asteroids at one place and time. `uv run python -m asteroids.second_list` asks NASA/JPL the same question.
- **Method:** the one of [KBMOD](https://github.com/dirac-institute/kbmod), written again in numpy because KBMOD needs an NVIDIA card. Zhai et al. did the same with another ZTF night: [arXiv:1907.11299](https://arxiv.org/abs/1907.11299).

## Answer key

```powershell
uv run pytest
```

It needs no download: it runs on the very files the browser gets. The limits were fixed before the first search, at the top of `asteroids/stack.py`.

1. Find the known asteroids without being told where they are. One of them must be in no single photo.
2. Plant 12 fakes, each as strong as the noise of one photo, and get them back.
3. Deal the times out again at random, ten times, and count what lights up. Those are false alarms.

Result on 27 December 2026 (15 tests, about 85 seconds on 4 cores):

| Test | Result |
| --- | --- |
| Known asteroids found | 3 of 3. The faintest, 2013 JB82, reaches 3.4 in its best single photo and 13 in the sum |
| Planted asteroids found | 12 of 12 |
| False alarms | 0 in 10 shuffles |
| Tracks in neither list | 1, a candidate: `claims/asteroids-20200114.yaml` |

## Has somebody already seen the candidate?

```powershell
uv run --group build python -m asteroids.who_else tw38      # needs the photos in cache/
uv run --group build python -m asteroids.who_else orbits    # asks SkyBoT and NASA/JPL, about 15 minutes
uv run --group build python -m asteroids.who_else reports   # 129 MB from the Minor Planet Center
```

These only read public lists. Nothing is sent anywhere. On 27 December 2026:

- **2023 TW38, the known asteroid nearest to it, is another dot.** It is in the same photos, 345 arcseconds west of where NASA/JPL puts it. That is far, but it is on the very line where NASA/JPL says the error may be (0.1 of the way to the 3-sigma edge) and moves at the speed NASA/JPL gives, within 0.4 arcseconds per hour. Signal 11 in the sum, present in all six parts of the night, magnitude 22.9. So this is probably 2023 TW38 (we did not work out the chance of a coincidence), and the candidate is not it: it lies at 2.7 times the way to that edge, and hardly moves north, while 2023 TW38 does.
- **Other known asteroids with a poor orbit cannot be ruled out.** 67 of them have the candidate inside their 3-sigma error, which is many degrees long, and 35 of those move at a similar speed. None is known well enough to say yes or no. The table is `hunts/poor-orbits.csv`.
- **Loose reports, seen by somebody but never tied to an orbit:** the Minor Planet Center's file has 29,195 of them within 45 days. Six are in the wide box around the forecast, and no orbit of ours explains any. This is weak evidence: few telescopes report things this faint, and none of them had to be looking there.

## The same search on a graphics card

```powershell
uv run --group gpu pytest                    # the same answer key, by numpy and by the card
uv run --group gpu python -m asteroids.gpu   # finds the same tracks and times both
```

One shader, `site/src/scenes/asteroids/search.wgsl`, does the work in both places: here through [wgpu](https://github.com/pygfx/wgpu-py), and in the browser through WebGPU. It needs no CUDA, so any recent card will do. Without a card those tests are skipped, as on GitHub.

Measured on 27 December 2026 on a Ryzen 5900XT and a Radeon RX 7800 XT, for the whole search: 2,376 speeds over 144 photos.

| | numpy, one core | graphics card |
| --- | --- | --- |
| Time | 12 s | 0.23 s, or 0.6 s with the start |
| Known asteroids found | 3 of 3 | 3 of 3 |
| Planted asteroids found | 12 of 12 | 12 of 12 |
| False alarms in 10 shuffles | 0 | 0 |

For the same path the two sums differ by 0.00001 at most. The signals of the search differ a little (13.0 against 12.7 for 2013 JB82) because numpy adds the photos in blocks of 12 first, to save time, and the card adds each one where it belongs.

On the site the card stays asleep until the visitor clicks "Help search", inside "How do we know?". The search is spread over 6 seconds there, with a stop button on the photo.

## Build the site data again

```powershell
uv run --group build python -m asteroids.fetch   # about 10 minutes, 500 MB in cache/, resumes where it stopped
uv run --group build python -m asteroids.build   # writes site/public/data/asteroids/
```

The archive refuses more than a few connections per address, so the download uses two.

## Sources

The sentences are the official ones, copied unchanged on 27 December 2026 from the page linked before each one.

- **Photos:** Zwicky Transient Facility, <https://irsa.ipac.caltech.edu/Missions/ztf.html>, credited as asked in section 1.a of the [release notes](https://irsa.ipac.caltech.edu/data/ZTF/docs/releases/dr24/ztf_release_notes_dr24.pdf). Based on observations obtained with the Samuel Oschin Telescope 48-inch and the 60-inch Telescope at the Palomar Observatory as part of the Zwicky Transient Facility project. ZTF is supported by the National Science Foundation under Grants No. AST-1440341 and AST-2034437 and a collaboration including current partners Caltech, IPAC, the Oskar Klein Center at Stockholm University, the University of Maryland, University of California, Berkeley , the University of Wisconsin at Milwaukee, University of Warwick, Ruhr University, Cornell University, Northwestern University and Drexel University. Operations are conducted by COO, IPAC, and UW.
  - They also ask to cite Masci, F. J., Laher, R. R., Rusholme, B., et al. 2018, The Zwicky Transient Facility: Data Processing, Products, and Archive, PASP, 131, 995.
- **Archive of the photos:** IRSA, credited as asked in <https://irsa.ipac.caltech.edu/ack.html>. This research has made use of the NASA/IPAC Infrared Science Archive, which is funded by the National Aeronautics and Space Administration and operated by the California Institute of Technology.
  - They also ask for the DOI of the data: Zwicky Transient Facility Image Service, <https://doi.org/10.26131/IRSA539>
- **Known asteroids:** SkyBoT, IMCCE, credited as asked in <https://ssp.imcce.fr/webservices/skybot/>. This research has made use of LTE SkyBoT VO tool
- **Second list of known asteroids:** Small-Body Identification, <https://ssd-api.jpl.nasa.gov/doc/sb_ident.html>, credited as asked in <https://ssd.jpl.nasa.gov/about/>, with the date and the title filled in. NASA/JPL Solar System Dynamics. Data retrieved on 2026, December, 27. Small-Body Identification API. https://ssd.jpl.nasa.gov
- **Poor orbits:** Horizons, <https://ssd.jpl.nasa.gov/horizons/>, credited as asked in <https://ssd.jpl.nasa.gov/about/>, with the date and the title filled in. NASA/JPL Solar System Dynamics. Data retrieved on 2026, December, 27. Horizons System. https://ssd.jpl.nasa.gov
- **Loose reports:** Isolated Tracklet File, Minor Planet Center, <https://www.minorplanetcenter.net/iau/ECS/MPCAT-OBS/MPCAT-OBS.html>. Its [FAQ](https://docs.minorplanetcenter.net/mpc-ops-docs/faqs/) answers the question of how to credit it with: Data from the MPC's database is made freely available to the public. Funding for this data and the MPC's operations comes from a NASA PDCO grant (80NSSC22M0024), administered via a University of Maryland - SAO subaward (106075-Z6415201). The MPC's computing equipment is funded in part by the above award, and in part by funding from the Tamkin Foundation.
- **Method, no data used:** [KBMOD](https://github.com/dirac-institute/kbmod), whose README asks for no sentence, and Zhai et al. 2019, <https://arxiv.org/abs/1907.11299>
