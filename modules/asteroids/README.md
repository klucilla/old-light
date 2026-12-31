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

Result on 27 December 2026 (29 tests, half of them on the graphics card):

| Test | Result |
| --- | --- |
| Known asteroids found | 3 of 3. The faintest, 2013 JB82, reaches 3.8 in its best single photo and 12 in the sum |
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

## Is the candidate there on another night?

Not that we can say. The rules were published before the photos were downloaded.

| Night | What came out | Where |
| --- | --- | --- |
| 19 December 2019, 60 photos | Two dots pass, in a noisy part of the sky. By the rule, we cannot tell | `hunts/second-night.md` |
| 18 December 2019, 39 photos | Too shallow and too noisy to say anything | `hunts/third-night.md` |
| 30 January 2020, 2 deep photos from Chile | Not confirmed. From the first dot of December, one smudge passes that was already there years before (56% chance of seeing ours). From the second, nothing (76%) | `hunts/third-night.md` |

```powershell
uv run --group build python -m asteroids.second_night fetch   # then search, some hours
uv run --group build python -m asteroids.third_night look     # 18 December
uv run --group build python -m asteroids.chile fetch          # 30 January, 670 MB. Then gate, then look
```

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

For the same path the two sums differ by 0.00001 at most. The signals of the search differ a little (12.6 against 12.0 for 2013 JB82) because numpy adds the photos in blocks of 12 first, to save time, and the card adds each one where it belongs.

**How the photos travel.** Each pixel is a whole number from -7 to 7, two in one byte, and what the rounding takes from a pixel goes to its neighbours. The 144 photos weigh 1.5 MB instead of 3.3, the sums lose 4% of their signal, and the answer key is the same. In the test with fakes, these go through the same rounding.

On the site the card stays asleep until the visitor clicks "Help search", inside "How do we know?". The search is spread over 6 seconds there, with a stop button on the photo.

## Build the site data again

```powershell
uv run --group build python -m asteroids.fetch   # about 10 minutes, 500 MB in cache/, resumes where it stopped
uv run --group build python -m asteroids.build   # writes site/public/data/asteroids/
```

The archive refuses more than a few connections per address, so the download uses two.

## Do 10 named asteroids show up in old photos?

Yes, 10 of 10, with 0 false alarms in 480 empty places and 240 of 240 fakes recovered. An asteroid with a badly known orbit, 2021 DG1, was not found. The rule, written before, and the result are in [`hunts/adopt-10.md`](hunts/adopt-10.md).

Can one of them, 2025 DD1, be measured one photo at a time, as the Minor Planet Center needs? Not by our program. It was tried three times on asteroids whose place is well known and did not pass. The last time, one asteroid of three had two positions farther than 3 times their own error, and the rule allowed one. So 2025 DD1 was not measured by it and nothing is sent. The rules, the tables and the reasons are in [`hunts/2025-dd1.md`](hunts/2025-dd1.md).

How many more could be adopted? Counted from the lists, without opening a photo: 103 of 2,309 near-Earth asteroids fit the same rule, and 93 of them have not been looked at. In the main belt, 42 of 500 drawn by lot fit, which means about 3,500 of 41,348. See [`hunts/adopt-queue.md`](hunts/adopt-queue.md).

The page "Adopt an asteroid" is in `site/src/scenes/adopt/`. `asteroids/adoption.py` packs its photos, and [`adopt-server/`](adopt-server/README.md) is its small server. Its queue has 131 asteroids that nobody has looked at in these photos, as far as we know: 89 near Earth, and 42 of the main belt that open when the 89 are done. A program checked the files and no picture was opened. One known example, 2018 RM2, shows what a dot looks like.

## Twenty new pieces of sky: closed without a result

The program searched all twenty between 27 and 28 December 2026, two nights each. **We did not open what it found, so we cannot say if there is anything.** What is missing is to join the two nights, and then to check up to ten of the strongest pairs on their photos. The program deletes the large photos of a finished square, as the rule says, so that
check needs them from the archive IRSA again, and on 29 December 2026 it was too slow for that. The numbers were also measured once, and today we ask for twice.

The rule still counts, as it was written before any of these photos: [`hunts/twenty-pieces.md`](https://github.com/klucilla/old-light/blob/mod/luz-4-pedacos/modules/asteroids/hunts/twenty-pieces.md), in the branch `mod/luz-4-pedacos`. The pieces do not enter the score.

## The other examples of the page

All of them are known objects in public ZTF photos. `asteroids/examples.py` downloads the photos and writes the small files of the site:

```powershell
uv run --group build python -m asteroids.examples two-tails          # asteroid Gault, 38 photos of 8 February 2019
uv run --group build python -m asteroids.examples close-call         # 2020 QG, 5 photos of 16 August 2020
uv run --group build python -m asteroids.examples from-another-star  # 3I/ATLAS, 2 photos of 28 June 2025
uv run --group build python -m asteroids.examples all-the-same-way   # one square of the camera, 49 photos of 9 February 2019, about 350 MB
```

In the last one the list of known asteroids has 39 brighter than magnitude 23.5 in the square. Adding up the 49 photos along each path, 38 reach a signal of 7. The one that does not is the faintest, of magnitude 22.8. Only the 38 are drawn.

## The daily story

Every day the robot of [docs/daily.md](../../docs/daily.md) asks `asteroids/daily.py` for one asteroid noticed in the last six months whose orbit has just become good, in three pictures: a glass plate of the 1950s, the path of the rock over the same place, and the Solar System today. It is a story and not a hunt: no photo is searched, the label is always `story`, and nothing here counts as searched.

1. JPL's list gives the asteroids with a name of the last six months and an orbit code from 0 to 4, the same limit as in the queue of "Adopt an asteroid".
2. **The first look belongs to the visitor.** The queue only takes asteroids first reported from September 2018 on, so the stories only take the ones already observed before that. JPL often gives only a year, and then the year has to be 2017 or before. The function is `ours`, and a test passes the whole queue through it. An asteroid of the other group is not even asked about.
3. A near-Earth asteroid whose orbit comes closer than 0.05 astronomical units to ours stays out. Risk lists are the job of other people.
4. The collector remembers since when each one fits. On the first day it only takes notes, so nothing old is called new. An asteroid is news for 20 days, and is told once.
5. The orbit says where the rock was on the day of the plate. If it was far, the page says that the rock is not in the photo. If the orbit does not know, the page says that. It never says that the rock is there.

On 28 December 2026 there were 862 in the group of the stories. How many become good each day is still to be seen.

`daily/archive/` has 55 stories for days without news. Sixteen are made by `asteroids/shelf.py`: worlds that a spacecraft or a radar has seen from close by, all of them known before September 2018. The others are made by `asteroids/album.py` from a plan in `daily/album/`, which says where each whole photo is and which piece of it we show: comets, stones that were hit or visited, asteroids that crossed a photo of something else, the dust that came home, and the marks of the ones that fell here. The ideas for the 60 stories are in [daily/ideas.md](daily/ideas.md). On a wide screen the page cuts the sides of the pictures, so the subject stays in the middle 500 of the 960 pixels.

## The search of the day

When five people have looked at an asteroid of "Adopt", a program measures it twice: with the photos that are already on the site, and with the same photos downloaded again from the archive. The two have to agree. Before that it asks NASA/JPL and the Minor Planet Center if our photos are still older than the first report. What passes is a known asteroid, seen in older photos, and not a new one. The program says how many, and never which one or where. On the ten public asteroids the same cut finds 10 of 10, with 1 false alarm in 3,240 tries. The rule, written before, is in [`hunts/daily-adopted.md`](hunts/daily-adopted.md).

```powershell
uv run --locked python -X utf8 -m asteroids.search --day 2026-12-30 --state <folder> --out <empty folder>
uv run --locked python -X utf8 -m asteroids.search --again <name> --state <folder> --out <empty folder>   # measures one of them again, from the archive
uv run --locked python -X utf8 -m asteroids.proof measure                                                  # the known example again. Needs its 35 photos, which `asteroids.proof ask` downloads until 11 January 2027
uv run --locked python -X utf8 -m asteroids.alarm                                                          # the false alarms, with the photos of the ten in cache/
```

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
- **Where the objects of the examples were:** Horizons, <https://ssd.jpl.nasa.gov/horizons/>, credited as asked in <https://ssd.jpl.nasa.gov/about/>, with the date and the title filled in. NASA/JPL Solar System Dynamics. Data retrieved on 2026, December, 27. Horizons System. https://ssd.jpl.nasa.gov
- **First reports of the ten in `hunts/adopt-10.md`:** Observations API, Minor Planet Center, <https://docs.minorplanetcenter.net/mpc-ops-docs/apis/get-obs/>. Its [FAQ](https://docs.minorplanetcenter.net/mpc-ops-docs/faqs/) answers the question of how to credit it with: Data from the MPC's database is made freely available to the public. Funding for this data and the MPC's operations comes from a NASA PDCO grant (80NSSC22M0024), administered via a University of Maryland - SAO subaward (106075-Z6415201). The MPC's computing equipment is funded in part by the above award, and in part by funding from the Tamkin Foundation.
- **Orbits of the ten and their errors:** Small-Body Database, <https://ssd-api.jpl.nasa.gov/doc/sbdb.html>, credited as asked in <https://ssd.jpl.nasa.gov/about/>, with the date and the title filled in. NASA/JPL Solar System Dynamics. Data retrieved on 2026, December, 27. Small-Body DataBase API. https://ssd.jpl.nasa.gov
- **The list of asteroids that could be adopted:** Small-Body Database Query, <https://ssd-api.jpl.nasa.gov/doc/sbdb_query.html>, credited as asked in <https://ssd.jpl.nasa.gov/about/>, with the date and the title filled in. NASA/JPL Solar System Dynamics. Data retrieved on 2026, December, 27. Small-Body Database Query API. https://ssd.jpl.nasa.gov
- **Risk lists, to leave those asteroids out:** Sentry, <https://ssd-api.jpl.nasa.gov/doc/sentry.html>, credited as asked in <https://ssd.jpl.nasa.gov/about/>, with the date and the title filled in. NASA/JPL Solar System Dynamics. Data retrieved on 2026, December, 27. Sentry API. https://ssd.jpl.nasa.gov. And the [risk list of ESA](https://neo.ssa.esa.int/risk-list), whose terms page shows no sentence of credit.
- **Constellations of the map of "Adopt an asteroid":** [d3-celestial](https://github.com/ofrohn/d3-celestial), Copyright (c) 2015, Olaf Frohn, under the BSD 3-Clause License. It names the [IAU constellation page](https://www.iau.org/public/themes/constellations/) as its source for the figures, with some lines changed by its author. The licence goes inside `site/public/data/adopt/sky.json`, and `asteroids/skymap.py` makes the file. The star list of d3-celestial is not used: it comes from the Hipparcos catalogue, which is not for commercial use
- **Answer key of `hunts/adopt-10.md`:** Li, Geringer-Sameth and Golovich, <https://arxiv.org/abs/2510.07588>
- **Photos from Chile, for `hunts/third-night.md`:** Astro Data Archive, <https://astroarchive.noirlab.edu/>, credited as asked in <https://noirlab.edu/science/about/scientific-acknowledgments>, with the program and the name in the file header filled in. This research draws upon DECam data as distributed by the Astro Data Archive at NSF NOIRLab. NOIRLab is managed by the Association of Universities for Research in Astronomy (AURA) under a cooperative agreement with the U.S. National Science Foundation. This project used data obtained with the Dark Energy Camera (DECam), which was constructed by the Dark Energy Survey (DES) collaboration. Funding for the DES Projects has been provided by the US Department of Energy, the US National Science Foundation, the Ministry of Science and Education of Spain, the Science and Technology Facilities Council of the United Kingdom, the Higher Education Funding Council for England, the National Center for Supercomputing Applications at the University of Illinois at Urbana-Champaign, the Kavli Institute for Cosmological Physics at the University of Chicago, Center for Cosmology and Astro-Particle Physics at the Ohio State University, the Mitchell Institute for Fundamental Physics and Astronomy at Texas A&M University, Financiadora de Estudos e Projetos, Fundação Carlos Chagas Filho de Amparo à Pesquisa do Estado do Rio de Janeiro, Conselho Nacional de Desenvolvimento Científico e Tecnológico and the Ministério da Ciência, Tecnologia e Inovação, the Deutsche Forschungsgemeinschaft and the Collaborating Institutions in the Dark Energy Survey. The Collaborating Institutions are Argonne National Laboratory, the University of California at Santa Cruz, the University of Cambridge, Centro de Investigaciones Enérgeticas, Medioambientales y Tecnológicas–Madrid, the University of Chicago, University College London, the DES-Brazil Consortium, the University of Edinburgh, the Eidgenössische Technische Hochschule (ETH) Zürich, Fermi National Accelerator Laboratory, the University of Illinois at Urbana-Champaign, the Institut de Ciències de l’Espai (IEEC/CSIC), the Institut de Física d’Altes Energies, Lawrence Berkeley National Laboratory, the Ludwig-Maximilians Universität München and the associated Excellence Cluster Universe, the University of Michigan, NSF NOIRLab, the University of Nottingham, the Ohio State University, the OzDES Membership Consortium, the University of Pennsylvania, the University of Portsmouth, SLAC National Accelerator Laboratory, Stanford University, the University of Sussex, and Texas A&M University. Based on observations at NSF Cerro Tololo Inter-American Observatory, a program of NOIRLab (NOIRLab Prop. ID 2018B-0122; PI: Rest), which is managed by the Association of Universities for Research in Astronomy (AURA) under a cooperative agreement with the U.S. National Science Foundation.
- **Which telescopes photographed the ten, for `hunts/2026-12-ssois.md`:** SSOIS, <https://www.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/en/ssois/>, credited as asked in <https://www.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/en/about.html>. This research used the facilities of the Canadian Astronomy Data Centre operated by the National Research Council of Canada with the support of the Canadian Space Agency.
  - They also ask to cite Gwyn, S. D. J., Hill, N., and Kavelaars, J. J. 2012, SSOS: A Moving-Object Image Search Tool for Asteroid Precovery, PASP, 124, 579.
- **Photos of the test in `hunts/2026-12-ssois.md`.** None of them is in this repository. The number of each observing program is in `hunts/2026-12-ssois-photos.csv` and `hunts/2026-12-ssois-fields.csv`.
  - DECam: Astro Data Archive, with the same sentence as the photos from Chile above, for these programs, with the name in the file header: 2012B-0001 (Frieman), 2014B-0404 (Schlegel), 2018A-0242 (Bechtol), 2019A-0272, 2019B-0323 and 2021A-0149 (Zenteno), 2019A-0305 (Drlica-Wagner), 2019A-0332 (Sheppard), 2020A-0058 and 2021A-0124 (Vivas), 2021A-0275 (Graham), 2022A-388025 and 2022B-297190 (Palmese and Wang).
  - MegaCam: Canada-France-Hawaii Telescope, credited as asked in <https://www.cfht.hawaii.edu/en/science/Publications/> (shorter version). Based on observations obtained at the Canada-France-Hawaiʻi Telescope (CFHT) which is operated by the National Research Council of Canada, the Institut National des Sciences de l'Univers of the Centre National de la Recherche Scientifique of France, and the University of Hawaiʻi. CFHT is located on Maunakea on Hawaiʻi Island, a mountain of considerable cultural, natural, and ecological significance. Maunakea is a sacred site to Native Hawaiians, also known as Kānaka ʻŌiwi. Quality observations are made possible by relentless effort of the entire staff at Canada-France-Hawaiʻi Telescope. Based on observations obtained with MegaPrime/MegaCam, a joint project of CFHT and CEA/DAPNIA.
  - Las Cumbres Observatory, credited as asked in <https://lco.global/observatory/acknowledgments/>. This work makes use of observations from the Las Cumbres Observatory global telescope network. This paper is based on observations made with the MuSCAT3 instrument, developed by Astrobiology Center and under financial supports by JSPS KAKENHI (JP18H05439) and JST PRESTO (JPMJPR1775), at Faulkes Telescope North on Maui, HI, operated by the Las Cumbres Observatory. They also ask to cite Brown, T. M. et al. 2013, Las Cumbres Observatory Global Telescope Network, PASP, 125, 1031. The photos are CC BY-NC 4.0.
- **Stars of that test:**
  - Gaia DR3, <https://gea.esac.esa.int/archive/>, credited as asked in its [documentation](https://gea.esac.esa.int/archive/documentation/GDR3/Miscellaneous/sec_credit_and_citation_instructions/). This work has made use of data from the European Space Agency (ESA) mission Gaia (https://www.cosmos.esa.int/gaia), processed by the Gaia Data Processing and Analysis Consortium (DPAC, https://www.cosmos.esa.int/web/gaia/dpac/consortium). Funding for the DPAC has been provided by national institutions, in particular the institutions participating in the Gaia Multilateral Agreement.
  - Pan-STARRS DR2, credited as asked in its [archive page](https://outerspace.stsci.edu/display/PANSTARRS/Pan-STARRS1+data+archive+home+page). The Pan-STARRS1 Surveys (PS1) and the PS1 public science archive have been made possible through contributions by the Institute for Astronomy, the University of Hawaii, the Pan-STARRS Project Office, the Max-Planck Society and its participating institutes, the Max Planck Institute for Astronomy, Heidelberg and the Max Planck Institute for Extraterrestrial Physics, Garching, The Johns Hopkins University, Durham University, the University of Edinburgh, the Queen's University Belfast, the Harvard-Smithsonian Center for Astrophysics, the Las Cumbres Observatory Global Telescope Network Incorporated, the National Central University of Taiwan, the Space Telescope Science Institute, the National Aeronautics and Space Administration under Grant No. NNX08AR22G issued through the Planetary Science Division of the NASA Science Mission Directorate, the National Science Foundation Grant No. AST-1238877, the University of Maryland, Eotvos Lorand University (ELTE), the Los Alamos National Laboratory, and the Gordon and Betty Moore Foundation.
  - NOIRLab Source Catalog DR2, through the Astro Data Lab, credited as asked in <https://noirlab.edu/science/about/scientific-acknowledgments>. This research uses services or data provided by the Astro Data Lab, which is part of the Community Science and Data Center (CSDC) Program of NSF NOIRLab. NOIRLab is operated by the Association of Universities for Research in Astronomy (AURA), Inc. under a cooperative agreement with the U.S. National Science Foundation.
- **Method, no data used:** [KBMOD](https://github.com/dirac-institute/kbmod), whose README asks for no sentence, and Zhai et al. 2019, <https://arxiv.org/abs/1907.11299>
- **Old plates of the daily story:** Digitized Sky Survey, <https://archive.stsci.edu/dss/>, with the acknowledgment of <https://archive.stsci.edu/dss/acknowledging.html>. The sentence goes with each photo, in `asteroids/daily.py`. The plates belong to the observatories: <https://archive.stsci.edu/dss/copyright.html>
- **The same sky in colour:** Digitized Sky Survey through hips2fits, <https://alasky.cds.unistra.fr/hips-image-services/hips2fits>. This research made use of hips2fits, a service provided by CDS.
- **Asteroids from close by, in the archive of the daily story:** NASA Photojournal, <https://science.nasa.gov/photojournal/>. The credit of each picture is the one on its page, and goes with it in `asteroids/shelf.py`. JPL's image policy, read on 28 December 2026, allows any use with the credit. A picture that belongs to somebody else says so in its caption, and has limits for commercial use: <https://www.jpl.nasa.gov/jpl-image-use-policy/>
- **Comets, visits, asteroid trails and craters, in the archive of the daily story:** the credit of each photo is the one on its page, and goes with it in `daily/album/`. Terms read on 28 December 2026.
  - NASA: the [Image and Video Library](https://images.nasa.gov/), with the photos of astronauts, of the Photojournal and of the landing of the capsule, and the pages of OSIRIS-REx, DART, New Horizons, Psyche and the Earth Observatory on nasa.gov and science.nasa.gov. <https://www.nasa.gov/nasa-brand-center/images-and-media/>
  - ESO: CC BY 4.0, with the full credit where it can be seen. <https://www.eso.org/public/outreach/copyright/>
  - ESA/Hubble: CC BY 4.0, with the full credit. <https://esahubble.org/copyright/>
  - NOIRLab: CC BY 4.0, with the full credit. <https://noirlab.edu/public/copyright/>
