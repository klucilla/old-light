# stars

T Coronae Borealis on Harvard's glass plates, measured from 1898 to 1989, plus Gaia from 2014 to 2020. The pipeline downloads the measurements and plate pictures, checks the method against a known answer, and writes light files to `site/public/data/stars/` (about 800 KB).

```powershell
uv run pytest                                  # the answer key, offline, about a second
uv run python -X utf8 -m stars.key             # prints the verdict on each of the 20 stars
uv run --group build python -m stars.build     # writes the files of T Coronae Borealis for the site
uv run --group build python -X utf8 -m stars.showcase   # writes the films of the other four stars
uv run --locked python -X utf8 -m stars.daily --day 2026-12-29 --state <folder> --out <empty folder>   # the story of the day
```

| File | What it does |
| --- | --- |
| `stars/api.py` | Asks the DASCH DR7 API and keeps every answer in `cache/`, so nothing is downloaded twice |
| `stars/curve.py` | Drops the bad measurements, joins the rest, and says whether a star changes |
| `stars/key.py` | The answer key: which stars, and where the limits come from |
| `stars/gaia.py` | Asks the Gaia DR4 archive, and keeps the answers too |
| `stars/sweep.py`, `stars/hunt.py`, `stars/report.py` | The hunt: choice of stars, the search in a curve, and the tables with the false alarm |
| `stars/check.py`, `stars/look.py`, `stars/flash.py` | What is already known, the pictures of the plates, and the test for flashes on one plate |
| `stars/early.py`, `stars/before.py`, `stars/early_run.py` | The second hunt: the count, the comparison of two plates, and the tables with the false alarm |
| `stars/early_check.py`, `stars/published.py` | The checks on one image (place, brightness, asteroids, date), and what was already measured |
| `stars/card.py` | The two pictures of a card of "What we have found": the same piece of two plates, on one scale of grey |
| `stars/build.py` | The curve, the plates and the modern photo of T Coronae Borealis |
| `stars/showcase.py` | The films of plates of SN 1987A, SU Tauri, FU Orionis and Chi Cygni, lined up star by star, and the colour photo of each |
| `stars/search.py`, `stars/search_measure.py` | The daily search: stars that changed this week and are not in VSX, looked for on the plates. The second file measures its false alarm and its answer key. Rule and numbers: [hunts/daily-changed.md](hunts/daily-changed.md) |
| `stars/daily.py`, `daily/archive/` | The daily story, and the ones ready for a day without news |
| `stars/shelf.py`, `daily/next.md` | The photos of the archive that come from the big telescopes, and the ideas to spare |

## The answer key

Ten known variables from VSX must come out as changing, and ten standard stars from Landolt (1992) as steady. Both lists were fixed before we saw their plate curves. The limits come from 60 other stars in the field of T Coronae Borealis. The first run got 20 out of 20 and nothing was tuned afterwards. The curves used by the tests are in `tests/data/`.

Twenty stars are a check on the method, not a measure of its error rate.

## Hunts

| Hunt | Searched | Candidates |
| --- | --- | --- |
| [Explosions and disappearances in 500 stars](hunts/2026-12-500-stars.md) | 477 ([table](hunts/2026-12-500-stars/table.csv)) | 0 |
| [Supernovae on a plate before anybody noticed](hunts/2026-12-before-discovery.md) | 14 of 75: 5 of the first 22 ([table](hunts/2026-12-before-discovery/verdicts-3.csv)), 6 of the next 23 ([table](hunts/2026-12-before-discovery/verdicts-10.csv)) and 3 of the last 30 ([table](hunts/2026-12-before-discovery/verdicts-30.csv)) | 1, and weak: SN 1986G, a faint smudge on one plate. Nothing is sent before a second photo confirms it. We [looked in ten archives](hunts/2026-12-second-photo-1986g.md): six have none, four could not be asked |
| [Is the dot SN 1981A?](hunts/2026-12-sn-1981a.md) | A second look at one supernova of the hunt above, so it adds nothing to the count | 0. The dot did not pass the test against a photo by other people, of October 1981. The file says why that photo is weak evidence |
| [The ones that could not be tested, with better places](hunts/2026-12-better-places.md) | 1 of the 61 that hunt 2 could not test: SN 1917A. 8 of them had a better place, and 7 still cannot be tested ([table](hunts/2026-12-better-places/verdicts.csv)) | 0 |

## The daily story

Every day the robot of [docs/daily.md](../../docs/daily.md) asks `stars/daily.py` for one star that changed this week, in three photos: two Harvard plates and the alert. It is a story and not a hunt: only stars that VSX already lists as variable get in, so the label is always `story` and nothing here counts as searched.

1. The latest alerts of ZTF, through ALeRCE, are matched by place (2 arcseconds) with the variables of VSX that change by 3 magnitudes or more.
2. In one filter, the last alert of the week has to differ from one 3 to 10 days older by 5 times the error, and by 0.15 magnitude for the red stars that pulse or 0.5 for the others, which flicker every night. Measures with an error of 0.1 or more are left out.
3. DASCH gives every plate of the star, looked up within 2 arcseconds, so that the numbers are never those of a neighbour. The two plates come from the same camera, with 2.5 magnitudes between them, or with the star missing from a plate that goes that deep.
4. The two plates are opened and measured: on one the star is round and at least 12 times the noise, and on the other at least 4 times weaker, with nothing that clear beside it in the circle.
5. An alert photo with more than 5% missing is not used. The star that fails gives its place to the next, and the text says how many were passed over for want of plates. Those are written down and not opened again on other days.

The circle in the middle of each photo shows 63 arcseconds, the size of a ZTF alert photo. It is the same photo enlarged on the plates. In the last one, the circle is this week's alert, and the field around it is the Digitized Sky Survey, from plates of 1975 to 1998.

BT Monocerotis is in the archive by hand. DASCH filed the bright dot of its explosion under a star 3.7 arcseconds away, so the rule above would leave it out, and the text gives no magnitude for that plate.

**Rubin** does not replace ZTF here yet. On 28 December 2026 none of 25 bright long-period variables of the south, picked at random, was in its alerts, and none of 5,924 recent alerts of variable stars was one of our stars. Its photos have about 30 pixels, some 6 arcseconds, and are not turned to the north. If the ZTF alerts stop, the collector ends with "nothing new" and the robot uses the archive.

## What to know about the curve

- The plates caught the explosion on 9 February 1946, less than a day after the peak estimated by Schaefer (2023). The star burnt the glass, so those 25 plates only give a lower limit.
- The two measurements near the top, 10 and 12 February 1946, are photoelectric (Gordon and Kron, listed by Schaefer).
- Gaia's blue band is not the blue of the plates. Its points are moved by 0.88 magnitude.
- The top of the dotted line is that published peak: magnitude 2.0 in V, seen by eye. Everything else is in B, so its height is approximate.
- There is nothing between 1989 and 2014 here.
- None of this is new. Schaefer measured this star on the same plates.

**The questions** of the robot are in `ASKS`, in `stars/daily.py`, each with its answer. One that is in the archive, or was asked on another day, is not asked again. When a kind of star has none left, its stars are passed over, and when no kind has, the collector ends with "nothing new" and the archive gives the story.

**The archive** has two kinds of story. Four are stars like the ones above, kept from old days. The others come from Hubble, Webb, ESO, ALMA, Euclid, GALEX, Spitzer, WISE, the Event Horizon Telescope, the Solar Dynamics Observatory and Harvard plates: `stars/shelf.py` downloads, turns and cuts their photos, and the words are written by hand. Each question is asked once, and its answer opens "How do we know?".

## Sources

- DASCH, Harvard: <https://dasch.cfa.harvard.edu/>, cited as they ask in <https://dasch.cfa.harvard.edu/citing/>. This work has made use of data provided by Digital Access to a Sky Century @ Harvard (DASCH), which has been partially supported by NSF grants AST-0407380, AST-0909073, and AST-1313370. Work on DASCH Data Release 7 received support from the Smithsonian American Women’s History Initiative Pool.
- Grindlay et al. 2012, <https://doi.org/10.1017/S1743921312000166>
- Schaefer 2023, <https://arxiv.org/abs/2303.04933>
- Gaia DR4 epoch photometry, credited as they ask in the [DR4 instructions](https://gea.esac.esa.int/archive/documentation/GDR4/Miscellaneous/sec_credit_and_citation_instructions/). This work has made use of data from the European Space Agency (ESA) mission Gaia (https://www.cosmos.esa.int/gaia), processed by the Gaia Data Processing and Analysis Consortium (DPAC, https://www.cosmos.esa.int/web/gaia/dpac/consortium). Funding for the DPAC has been provided by national institutions, in particular the institutions participating in the Gaia Multilateral Agreement.
- Pan-STARRS DR1 colour picture, credited as they ask in <https://panstarrs.stsci.edu/>. The Pan-STARRS1 Surveys (PS1) and the PS1 public science archive have been made possible through contributions by the Institute for Astronomy, the University of Hawaii, the Pan-STARRS Project Office, the Max-Planck Society and its participating institutes, the Max Planck Institute for Astronomy, Heidelberg and the Max Planck Institute for Extraterrestrial Physics, Garching, The Johns Hopkins University, Durham University, the University of Edinburgh, the Queen's University Belfast, the Harvard-Smithsonian Center for Astrophysics, the Las Cumbres Observatory Global Telescope Network Incorporated, the National Central University of Taiwan, the Space Telescope Science Institute, the National Aeronautics and Space Administration under Grant No. NNX08AR22G issued through the Planetary Science Division of the NASA Science Mission Directorate, the National Science Foundation Grant No. AST-1238877, the University of Maryland, Eotvos Lorand University (ELTE), the Los Alamos National Laboratory, and the Gordon and Betty Moore Foundation.
- The cut-out of that picture, credited as they ask in <https://alasky.cds.unistra.fr/hips-image-services/hips2fits>. This research made use of hips2fits, a service provided by CDS.
- SkyMapper colour picture (SN 1987A), credited as they ask in <https://skymapper.anu.edu.au/how-to-cite/>. The national facility capability for SkyMapper has been funded through ARC LIEF grant LE130100104 from the Australian Research Council, awarded to the University of Sydney, the Australian National University, Swinburne University of Technology, the University of Queensland, the University of Western Australia, the University of Melbourne, Curtin University of Technology, Monash University and the Australian Astronomical Observatory. SkyMapper is owned and operated by The Australian National University's Research School of Astronomy and Astrophysics. The survey data were processed and provided by the SkyMapper Team at ANU. The SkyMapper node of the All-Sky Virtual Observatory (ASVO) is hosted at the National Computational Infrastructure (NCI). Development and support of the SkyMapper node of the ASVO has been funded in part by Astronomy Australia Limited (AAL) and the Australian Government through the Commonwealth's Education Investment Fund (EIF) and National Collaborative Research Infrastructure Strategy (NCRIS), particularly the National eResearch Collaboration Tools and Resources (NeCTAR) and the Australian National Data Service Projects (ANDS).
- Digitized Sky Survey colour picture (Chi Cygni), with the credit given by the CDS. The Digitized Sky Surveys were produced at the Space Telescope Science Institute under U.S. Government grant NAG W-2166. The images of these surveys are based on photographic data obtained using the Oschin Schmidt Telescope on Palomar Mountain and the UK Schmidt Telescope. The plates were processed into the present compressed digital form with the permission of these institutions. The National Geographic Society - Palomar Observatory Sky Atlas (POSS-I) was made by the California Institute of Technology with grants from the National Geographic Society. The Second Palomar Observatory Sky Survey (POSS-II) was made by the California Institute of Technology with funds from the National Science Foundation, the National Geographic Society, the Sloan Foundation, the Samuel Oschin Foundation, and the Eastman Kodak Corporation. The Oschin Schmidt Telescope is operated by the California Institute of Technology and Palomar Observatory. The UK Schmidt Telescope was operated by the Royal Observatory Edinburgh, with funding from the UK Science and Engineering Research Council (later the UK Particle Physics and Astronomy Research Council), until 1988 June, and thereafter by the Anglo-Australian Observatory. The blue plates of the southern Sky Atlas and its Equatorial Extension (together known as the SERC-J), as well as the Equatorial Red (ER), and the Second Epoch [red] Survey (SES) were all taken with the UK Schmidt. Supplemental funding for sky-survey work at the ST ScI is provided by the European Southern Observatory.
- Hubble, SN 1987A in 2017, <https://esahubble.org/images/heic1704a/>. NASA, ESA, and R. Kirshner (Harvard-Smithsonian Center for Astrophysics and Gordon and Betty Moore Foundation) and P. Challis (Harvard-Smithsonian Center for Astrophysics)
- Hubble, the ring of SN 1987A in 2006, <https://esahubble.org/images/heic0704a/>. NASA, ESA, and R. Kirshner (Harvard-Smithsonian Center for Astrophysics)
- Hubble, V838 Monocerotis in May, September and December 2002, <https://esahubble.org/news/heic0304/>. NASA, European Space Agency, and H.E. Bond (STScI)
- Hubble, the Horsehead Nebula in 2012, <https://esahubble.org/images/heic1307a/>. NASA, ESA, and the Hubble Heritage Team (AURA/STScI). The dates of the photo are from the [archive of STScI](https://archive.stsci.edu/prepds/heritage/horsehead)
- Hubble, the Crab Nebula in 1999 and 2024, <https://esahubble.org/news/heic2607/>. NASA, ESA, STScI, W. Blair (JHU). Image Processing: J. DePasquale (STScI)
- Hubble, the Egg Nebula in September and October 2002, <https://esahubble.org/images/opo0309a/>. NASA/ESA and The Hubble Heritage Team STScI/AURA)
- Hubble, the Egg Nebula in August and October 2009, <https://esahubble.org/images/heic2604a/>. ESA/Hubble & NASA, B. Balick (University of Washington). The dates are the ones of the photos with the same filters in [MAST](https://mast.stsci.edu/), programme 11580
- Hubble, the Cat's Eye Nebula on 4 May 2002, <https://esahubble.org/images/heic0414a/>. ESA, NASA, HEIC and The Hubble Heritage Team (STScI/AURA). The day is from [NASA](https://science.nasa.gov/asset/hubble/the-cats-eye-nebula-dying-star-creates-fantasy-like-sculpture-of-gas-and-dust/)
- Euclid and Hubble, the Cat's Eye Nebula in July 2024, <https://esahubble.org/images/potm2602a/>. ESA/Hubble & NASA, ESA Euclid/Euclid Consortium/NASA/Q1-2025, J.-C. Cuillandre & E. Bertin (CEA Paris-Saclay), Z. Tsvetanov. The month is the one of the northern deep field in the first data of Euclid ([paper](https://arxiv.org/abs/2503.15334)). The page of the photo does not give it
- Nordic Optical Telescope, R Aquarii in 1997, <https://www.eso.org/public/images/potw1850b/>. T. Liimets et al./ESO
- VLT, R Aquarii in September 2012, <https://www.eso.org/public/images/potw1850a/>. ESO. The month is from the [archive of ESO](https://archive.eso.org/), programme 089.D-0429
- Hubble, R Aquarii from 2013 to 2023, <https://esahubble.org/images/heic2413a/>. NASA, ESA, M. Stute, M. Karovska, D. de Martin & M. Zamani (ESA/Hubble). The years are from [NASA](https://science.nasa.gov/asset/hubble/r-aquarii-wfc3-image/)
- ALMA, R Sculptoris in October 2011, <https://www.eso.org/public/images/eso1239a/>. ALMA (ESO/NAOJ/NRAO)/M. Maercker et al. The month is from the archive of ALMA, project 2011.0.00131.S, at 345 GHz
- VLT Interferometer, R Sculptoris in 2014, <https://www.eso.org/public/images/potw1807a/>. ESO/M. Wittkowski (ESO). The year is from the archive of ESO, programme 093.D-0015
- Solar Dynamics Observatory, the Sun on 3 October 2024 and on 14 December 2023, with the same credit as below. The flare: [NOAA](https://www.spaceweather.gov/news/another-r3-strong-flare-erupts-region-3842-03-october-2024). Why the Sun is painted: [NASA](https://www.nasa.gov/image-article/solar-dynamics-observatory-shows-suns-rainbow-of-wavelengths/). Why it is white: [NASA](https://spaceplace.nasa.gov/blue-sky/en/). The bright line in a photo of a flare: [paper](https://arxiv.org/abs/1407.7343)
- Hubble, the Veil Nebula in November 1994 and August 1997, <https://esahubble.org/images/heic0712a/>. NASA, ESA, and the Hubble Heritage (STScI/AURA)-ESA/Hubble Collaboration. Acknowledgment: J. Hester (Arizona State University). The dates are from [NASA](https://science.nasa.gov/asset/hubble/veil-nebula-segment-2/), which gives both for the picture
- Hubble, the Veil Nebula in April 2015, <https://esahubble.org/images/heic1520a/>. NASA, ESA, Hubble Heritage Team. The month is from [NASA](https://science.nasa.gov/asset/hubble/veil-nebula-supernova-remnant/)
- Hubble, the Cone Nebula on 2 April 2002, <https://esahubble.org/images/heic0206c/>. NASA, Holland Ford (JHU), the ACS Science Team and ESA. The day is from [NASA](https://science.nasa.gov/asset/hubble/cone-nebula-ngc-2264-star-forming-pillar-of-gas-and-dust/)
- VLT, the Cone Nebula in January 2022, <https://www.eso.org/public/images/eso2215a/>. ESO. The month is from the archive of ESO, programme 106.21VY
- VLT, the Jewel Box on 5 April 2007, <https://www.eso.org/public/images/eso0940a/>. ESO/Y. Beletsky. The day is from the archive of ESO, programme 60.A-9203: five short photos in each filter add up to the times on the page
- Hubble, the Jewel Box in March 2009, <https://esahubble.org/images/heic0913a/>. NASA/ESA and Jesús Maíz Apellániz (Instituto de Astrofísica de Andalucía, Spain). The month is from MAST, programme 11981
- Galaxy Evolution Explorer, Mira in November and December 2006, <https://science.nasa.gov/photojournal/miras-tail-there-all-along/>. NASA/JPL-Caltech/POSS-II/DSS. The dates are on the [page of GALEX](https://www.galex.caltech.edu/media/glx2007-04r_img01.html). We use only the upper half, which is the one of GALEX
- ALMA, Mira in February and May 2014, <https://www.eso.org/public/images/potw1447a/>. ESO/S. Ramstedt (Uppsala University, Sweden) & W. Vlemmings (Chalmers University of Technology, Sweden). The dates are in the [paper](https://arxiv.org/abs/1410.1529)
- Hubble, the Ring Nebula in October 1998, <https://esahubble.org/images/opo9901a/>. Hubble Heritage Team (AURA/STScI/NASA/ESA )
- Webb, the Ring Nebula on 4 August 2022, <https://esawebb.org/images/weic2320b/>. ESA/Webb, NASA, CSA, M. Barlow, N. Cox, R. Wesson. The day is from [NASA](https://science.nasa.gov/asset/webb/ring-nebula-nircam-image/)
- Hubble, Mystic Mountain in February and March 2010, <https://esahubble.org/images/heic1007a/> and <https://esahubble.org/images/heic1007b/>. NASA, ESA, M. Livio and the Hubble 20th Anniversary Team (STScI). The months are from [NASA](https://science.nasa.gov/asset/hubble/comparison-views-of-mystic-mountain/)
- NTT, RS Puppis on 27 January 2007, <https://www.eso.org/public/images/eso0805a/>. ESO. The [paper](https://arxiv.org/abs/0802.1501) lists only one night with the filters of a colour picture
- Hubble, RS Puppis on 26 March 2010, <https://esahubble.org/images/heic1323a/>. NASA, ESA, and the Hubble Heritage Team (STScI/AURA)-Hubble/Europe Collaboration Acknowledgment: H. Bond (STScI and Penn State University). The day is from [NASA](https://science.nasa.gov/asset/hubble/cepheid-variable-star-rs-puppis/)
- Hubble, Herbig-Haro 46/47 on 29 March 2019, <https://esahubble.org/images/potw2107a/>. ESA/Hubble & NASA, B. Nisini. The day is from MAST, programme 15178
- Webb, Herbig-Haro 46/47 on 24 May 2023, <https://science.nasa.gov/asset/webb/herbig-haro-4647-nircam-image/>. NASA, ESA, CSA; Image Processing: Joseph DePasquale (STScI), Anton Koekemoer (STScI)
- Hubble, NGC 3603 on 5 March 1999, <https://esahubble.org/images/opo9920a/>. Wolfgang Brandner (JPL/IPAC), Eva K. Grebel (Univ. Washington), You-Hua Chu (Univ. Illinois Urbana-Champaign), and NASA/ESA. The day is from [NASA](https://science.nasa.gov/asset/hubble/nebula-ngc-3603-shows-life-cycle-of-stars/)
- Hubble, NGC 3603 in August and December 2009, <https://esahubble.org/images/opo1022a/>. NASA, ESA, R. O'Connell (University of Virginia), F. Paresce (National Institute for Astrophysics, Bologna, Italy), E. Young (Universities Space Research Association/Ames Research Center), the WFC3 Science Oversight Committee, and the Hubble Heritage Team (STScI/AURA)
- Webb, the light echoes near Cassiopeia A on 19 August, 16 September and 30 September 2024, <https://science.nasa.gov/asset/webb/cassiopeia-a-light-echoes-nircam-images/>. NASA, ESA, CSA, STScI, Jacob Jencson (Caltech/IPAC)
- Spitzer, Zeta Ophiuchi in 2007, <https://science.nasa.gov/photojournal/massive-star-makes-waves/>. NASA/JPL-Caltech. The year is the one of the photo in 24 microns, of 11 April 2007, in this [paper](https://arxiv.org/abs/2203.06331). The days of the shorter waves were not found
- WISE, Zeta Ophiuchi in 2010, <https://science.nasa.gov/photojournal/zeta-ophiuchi-runaway-star-plowing-through-space-dust/>. NASA/JPL-Caltech/UCLA. The page gives no day. WISE looks at right angles to the Sun, and before the photo came out it had passed this star only in 2010
- Solar Dynamics Observatory, the Sun on 7, 9 and 11 May 2024, with the same credit as below. On the photo of 9 May the Sun is 3764 pixels wide, so the Earth would be 34.5, and the group of spots is 607, or 17 Earths. The story says more than fifteen, because the edge of the group depends on how dark a spot must be
- Hubble, NGC 346 in July 2004, <https://esahubble.org/images/heic0502a/>. NASA, ESA and A. Nota (STScI/ESA). The month is from MAST, programme 10248
- Webb, NGC 346 in June and October 2022, <https://esawebb.org/images/weic2301a/>. NASA, ESA, CSA, STScI, A. Pagan (STScI). The months are from [NASA](https://science.nasa.gov/asset/webb/ngc-346-nircam-image/)
- Hubble, the Orion Nebula from January 1994 to March 1995, <https://esahubble.org/images/opo9545a/>. NASA, ESA, C.R. O'Dell (Rice University), and S.K. Wong (Rice University). The months are from [NASA](https://science.nasa.gov/missions/hubble/panoramic-hubble-picture-surveys-star-birth-proto-planetary-systems-in-the-great-orion-nebula/)
- Hubble, the Orion Nebula from October 2004 to April 2005, <https://esahubble.org/images/heic0601a/>. NASA, ESA, M. Robberto ( Space Telescope Science Institute/ESA) and the Hubble Space Telescope Orion Treasury Project Team. The months are from [NASA](https://science.nasa.gov/asset/hubble/hubbles-sharpest-view-of-the-orion-nebula/), which also names a camera in Chile, of December 2001
- Webb, the Orion Bar in September 2022, <https://esawebb.org/images/weic2315b/>. ESA/Webb, NASA, CSA, M. Zamani (ESA/Webb), the PDRs4All ERS Team. The month is from the [paper](https://arxiv.org/abs/2308.16732)
- Hubble, Pismis 24 in April 2002 and April 2006, <https://esahubble.org/images/heic0619a/>. NASA, ESA and Jesús Maíz Apellániz (Instituto de Astrofísica de Andalucía, Spain). Acknowledgement: Davide De Martin (ESA/Hubble). The page lists two cameras, and the months are the ones of each in MAST, programmes 9091 and 10602
- Webb, Pismis 24 on 6 September 2024, <https://science.nasa.gov/asset/webb/pismis-24-nircam-image/>. NASA, ESA, CSA, STScI; Image Processing: Alyssa Pagan (STScI)
- Solar Dynamics Observatory, the Sun on 10 September 2017, with the same credit as below. The [flare](https://www.nasa.gov/feature/goddard/2017/active-region-on-sun-continues-to-emit-solar-flares) peaked at 12:06 p.m. EDT on one page of NASA and at 12:47 on [another](https://svs.gsfc.nasa.gov/12706/), so the story gives only the times of the photos
- Hubble, the Bubble Nebula in October and November 1997 and April 1999, <https://esahubble.org/images/opo0004a/>. NASA/ESA, Donald Walter (South Carolina State University), Paul Scowen and Brian Moore (Arizona State University)
- Hubble, the Bubble Nebula in February 2016, <https://esahubble.org/images/heic1608a/>. NASA, ESA, Hubble Heritage Team. The month is from [NASA](https://science.nasa.gov/asset/hubble/bubble-nebula-ngc-7635/)
- Hubble, the Boomerang Nebula in 2005, <https://esahubble.org/images/opo0525a/>. NASA, ESA and The Hubble Heritage Team STScI/AURA
- ALMA, the Boomerang Nebula until April 2015, <https://www.eso.org/public/images/potw1724a/>. ALMA (ESO/NAOJ/NRAO)/R. Sahai. The month is the last one in the [paper](https://arxiv.org/abs/1703.06929) of the same author and year. The page of the photo does not name the paper, so this is a deduction
- Hubble, Hubble's Variable Nebula on 5 February 1995, <https://esahubble.org/images/opo9935c/>. NASA/ESA and The Hubble Heritage Team (AURA/STScI). The day is from [NASA](https://science.nasa.gov/asset/hubble/hubbles-variable-nebula-ngc-2261/)
- Hubble, the jet of M87 in February 1998, <https://esahubble.org/images/opo0020a/>. The Hubble Heritage Team (STScI/AURA) and NASA/ESA. The month is from [NASA](https://science.nasa.gov/asset/hubble/black-hole-powered-jet-of-electrons-and-sub-atomic-particles-streams-from-center-of-galaxy-m87/)
- ALMA, the jet of M87 in April 2017, <https://www.eso.org/public/images/eso2105d/>. ALMA (ESO/NAOJ/NRAO), Goddi et al. The month is from the [paper](https://arxiv.org/abs/2105.02272)
- Hubble, NGC 602 in July 2004, <https://esahubble.org/images/heic0702a/>. NASA, ESA and the Hubble Heritage Team (STScI/AURA)-ESA/Hubble Collaboration. The month is from MAST, programme 10248
- Webb, NGC 602 in April and July 2023, <https://esawebb.org/images/weic2425c/>. ESA/Webb, NASA & CSA, P. Zeidler, E. Sabbi, A. Nota, M. Zamani (ESA/Webb). The page has no day. The months are the only ones that MAST has before the photo came out, programme 2662
- Webb, WR 140 on 27 July 2022, <https://esawebb.org/images/weic2501e/>, and in September 2023, <https://esawebb.org/images/weic2501d/>. NASA, ESA, CSA, STScI, E. Lieb (University of Denver), R. Lau (NSF NOIRLab), J. Hoffman (University of Denver). The day of the first is from [MAST](https://mast.stsci.edu/), programme 1349
- VLT and NTT, Barnard 68 in March 1999, <https://www.eso.org/public/images/eso0102a/> and <https://www.eso.org/public/images/eso0102b/>. ESO. The dates are in the [press release](https://www.eso.org/public/news/eso0102/)
- Solar Dynamics Observatory, the Sun on 10 December 2019, 8 August 2024 and 15 December 2026, and its north pole on 14, 17 and 18 March 2023, with the same credit as below. How many spots there were in August 2024: [NOAA](https://www.spaceweather.gov/news/solar-cycle-25-likely-reached-highest-sunspot-number-over-20-years). What the tornado was: [The Weather Network](https://www.theweathernetwork.com/en/news/science/space/nasa-spots-magnetic-plasma-tornado-swirling-on-the-sun)
- Hubble, NGC 6302 on 27 July 2009, <https://esahubble.org/images/heic0910h/>. NASA, ESA and the Hubble SM4 ERO Team
- Hubble, NGC 6302 in October 2019 and March 2020, <https://esahubble.org/images/heic2011b/>. NASA, ESA, and J. Kastner (RIT). The dates are the ones of the photos of this nebula in MAST, programme 15953. The page of [NASA](https://science.nasa.gov/asset/hubble/ngc-6302-the-butterfly-nebula/) says May 2019 to March 2020, so the first month is not certain
- Hubble, Eta Carinae in September 1995, <https://esahubble.org/images/opo9623a/>. Jon Morse (University of Colorado), and NASA/ESA. The date is from [NASA](https://science.nasa.gov/asset/hubble/the-doomed-star-eta-carinae/)
- Hubble, Eta Carinae in March and July 2018, <https://esahubble.org/images/heic1912a/>. NASA, ESA, N. Smith (University of Arizona, Tucson), and J. Morse (BoldlyGo Institute, New York). The dates are from [NASA](https://science.nasa.gov/asset/hubble/eta-carinae-observations-in-uv-light-uncover-magnesium-embedded-in-warm-gas/). How bright it was in 1843: <https://esahubble.org/images/potw1208a/>
- Hubble, XZ Tauri in 1995, 1998 and 2000, <https://esahubble.org/images/opo0032d/>, <https://esahubble.org/images/opo0032e/> and <https://esahubble.org/images/opo0032f/>. NASA, John Krist (Space Telescope Science Institute), Karl Stapelfeldt (Jet Propulsion Laboratory), Jeff Hester (Arizona State University), Chris Burrows (European Space Agency/Space Telescope Science Institute).
- Hubble, the jet of M87 in February 1998, <https://esahubble.org/images/opo0020a/>. The Hubble Heritage Team (STScI/AURA) and NASA/ESA. The date is from [NASA](https://science.nasa.gov/asset/hubble/black-hole-powered-jet-of-electrons-and-sub-atomic-particles-streams-from-center-of-galaxy-m87/)
- Event Horizon Telescope, the black hole of M87 in April 2017, <https://www.eso.org/public/images/eso1907a/>. EHT Collaboration. The dates are in the [paper](https://ui.adsabs.harvard.edu/abs/2019ApJ...875L...4E/abstract): 5, 6, 10 and 11 April
- Hubble, the Tarantula Nebula in October 2011, <https://esahubble.org/images/heic1206a/>, with the long credit of the page, which is whole in the story. The date is in the [press release](https://esahubble.org/news/heic1206/)
- Webb, the Tarantula Nebula on 2 June 2022, <https://esawebb.org/images/weic2212a/>. NASA, ESA, CSA, and STScI. The day is from [NASA](https://science.nasa.gov/asset/webb/tarantula-nebula-nircam-image/)
- Hubble, the Pillars of Creation on 1 April 1995, <https://esahubble.org/images/opo9544a/>. Jeff Hester and Paul Scowen (Arizona State University), and NASA/ESA
- Hubble, the Pillars of Creation in September 2014, <https://esahubble.org/images/heic1501a/>. NASA, ESA/Hubble and the Hubble Heritage Team. Both dates are from [NASA](https://science.nasa.gov/asset/hubble/hubble-revisits-the-famous-pillars-of-creation-to-celebrate-25th-anniversary/)
- Hubble, the jet HH 34 in 1994 and 2007, <https://esahubble.org/images/heic1113b/>. NASA, ESA, and P. Hartigan (Rice University)
- Hubble, HH 34 on 31 January 2019, <https://esahubble.org/images/potw2210a/>. ESA/Hubble & NASA, B. Nisini. The page has no date for the photo: it is from [MAST](https://mast.stsci.edu/), programme 15178, the only photos of HH 34 by Nisini under that name
- Hubble, the middle of Omega Centauri on 15 July 2009, <https://esahubble.org/images/heic0910g/>. NASA, ESA and the Hubble SM4 ERO Team
- Hubble and Kitt Peak, the Helix Nebula in November 2002, <https://esahubble.org/images/heic0307a/>. NASA, NOAO, ESA, the Hubble Helix Nebula Team, M. Meixner (STScI), and T.A. Rector (NRAO). The date is of the [Hubble part](https://science.nasa.gov/asset/hubble/close-up-of-the-helix-nebula-3/)
- Hubble, WR 124 in March 1997, <https://esahubble.org/images/potw1533a/>. ESA/Hubble & NASA Acknowledgement: Judy Schmidt (geckzilla.com). The date is from [NASA](https://science.nasa.gov/asset/hubble/nebula-m1-67-around-star-wr124/), for the first version of the same photos
- Hubble, Cassiopeia A in 2004, <https://esahubble.org/images/heic0609a/>. NASA, ESA, and the Hubble Heritage (STScI/AURA)-ESA/Hubble Collaboration. Acknowledgement: Robert A. Fesen (Dartmouth College, USA) and James Long (ESA/Hubble). The year is from [ESA/Webb](https://esawebb.org/images/weic2311c/)
- Webb, the Pillars of Creation on 14 August 2022, <https://esawebb.org/images/weic2216b/>. NASA, ESA, CSA, STScI; J. DePasquale, A. Koekemoer, A. Pagan (STScI).
- Webb, the edge of the Helix Nebula on 24 October 2024, <https://esawebb.org/images/weic2601a/>. NASA, ESA, CSA, STScI, A. Pagan (STScI)
- Webb, WR 124 on 2 and 10 June 2022, <https://esawebb.org/images/weic2307a/>. NASA, ESA, CSA, STScI, Webb ERO Production Team
- Webb, Cassiopeia A on 5 November 2022, <https://esawebb.org/images/weic2330a/>. NASA, ESA, CSA, STScI, D. Milisavljevic (Purdue University), T. Temim (Princeton University), I. De Looze (University of Gent). The days of the four are from NASA: [Pillars](https://science.nasa.gov/asset/webb/pillars-of-creation-nircam-image/), [Helix](https://science.nasa.gov/asset/webb/helix-nebula-nircam/), [WR 124](https://science.nasa.gov/asset/webb/wr-124-nircam-and-miri-composite-image/) and [Cassiopeia A](https://science.nasa.gov/asset/webb/cassiopeia-a-nircam-image/)
- VLT, Betelgeuse in 2019 and 2020, <https://www.eso.org/public/images/eso2109a/>. ESO/M. Montargès et al.
- ALMA, R Doradus in July and August 2023, <https://www.eso.org/public/images/eso2412b/>. ALMA (ESO/NAOJ/NRAO)/W. Vlemmings et al.
- VLT, the Horsehead Nebula in 2000, <https://www.eso.org/public/images/eso0202a/>. ESO
- VLT, the stars around Sagittarius A* in 2021, <https://www.eso.org/public/news/eso2119/>. ESO/GRAVITY collaboration
- Solar Dynamics Observatory, the Sun on 24, 26 and 28 October 2022, credited as they ask in the [rules for data use](https://sdo.gsfc.nasa.gov/data/rules.php). Courtesy of NASA/SDO and the AIA, EVE, and HMI science teams. What the dark places are: <https://svs.gsfc.nasa.gov/5102/>
- Solar Dynamics Observatory, the Moon in front of the Sun on 25 July 2025, with the same credit. That it was the Moon: [Live Science](https://www.livescience.com/space/the-sun/nasa-spacecraft-snaps-images-of-lunar-transit-and-earth-eclipse-on-the-same-day-see-the-photos), from the notes of the team
- Williamina Fleming and plate B2312: <https://en.wikipedia.org/wiki/Horsehead_Nebula>. The page of the Harvard plate stacks refused our program, so it was not read. Her work as a maid: <https://en.wikipedia.org/wiki/Williamina_Fleming>
- Sloan Digital Sky Survey colour picture (SN 1979C), Data Release 9 through the CDS, credited as they ask in the [image use policy](https://www.sdss.org/collaboration/image-use-policy/) and the [SDSS-III acknowledgment](https://www.sdss3.org/collaboration/boiler-plate.php). Funding for SDSS-III has been provided by the Alfred P. Sloan Foundation, the Participating Institutions, the National Science Foundation, and the U.S. Department of Energy Office of Science. The SDSS-III web site is http://www.sdss3.org/. SDSS-III is managed by the Astrophysical Research Consortium for the Participating Institutions of the SDSS-III Collaboration including the University of Arizona, the Brazilian Participation Group, Brookhaven National Laboratory, Carnegie Mellon University, University of Florida, the French Participation Group, the German Participation Group, Harvard University, the Instituto de Astrofisica de Canarias, the Michigan State/Notre Dame/JINA Participation Group, Johns Hopkins University, Lawrence Berkeley National Laboratory, Max Planck Institute for Astrophysics, Max Planck Institute for Extraterrestrial Physics, New Mexico State University, New York University, Ohio State University, Pennsylvania State University, University of Portsmouth, Princeton University, the Spanish Participation Group, University of Tokyo, University of Utah, Vanderbilt University, University of Virginia, University of Washington, and Yale University.
- Discovery of SN 1979C: IAU Circular 3348, 23 April 1979, <https://www.cbat.eps.harvard.edu/iauc/03300/03348.html>
- Clayton 2012, on SU Tauri and its kind, <https://arxiv.org/abs/1206.3448>
- Lacour et al. 2009, on Chi Cygni, <https://arxiv.org/abs/0910.3869>
- Hartmann and Kenyon 1996, on FU Orionis and its kind, <https://doi.org/10.1146/annurev.astro.34.1.207>
- List of supernovae, Central Bureau for Astronomical Telegrams (CBAT), <https://www.cbat.eps.harvard.edu/lists/Supernovae.html>, and its circulars. They may be linked but not copied, so they stay out of the repository
- Asiago Supernova Catalogue, Barbon et al., VizieR B/sn, <https://cdsarc.cds.unistra.fr/viz-bin/cat/B/sn>
- Open Supernova Catalog, Guillochon et al. 2017, <https://doi.org/10.3847/1538-4357/835/1/64>
- Gaia DR3 positions (SN 1981A) and the parallaxes of the 12 brightest stars in front of M100, through the copy at GAVO, <https://dc.g-vo.org/tap>, with the same credit to ESA and DPAC as above
- The photo of NGC 1532 of October 1981: Sandage and Fomalont 1993, <https://ui.adsabs.harvard.edu/abs/1993ApJ...407...14S>, measured and not copied here. Its reference is a UK Schmidt plate of the Digitized Sky Survey, credited above, with Chi Cygni
- APASS, AAVSO, through DASCH. SkyBoT, IMCCE, <https://ssp.imcce.fr/webservices/skybot/>
- Lists of plates asked for a second photo of SN 1986G: UK Schmidt Telescope, <https://www.roe.ac.uk/ifa/wfau/ukstu/pltcat.html>. Wide-Field Plate Database, Tsvetkov et al. 1997, VizieR VI/90. APPLAUSE DR4, <https://www.plate-archive.org/>. Münster Flare Survey through GAVO, <https://dc.g-vo.org/flare_survey/q/web/info>. StarGlass, Harvard, <https://starglass.cfa.harvard.edu/>. We found no fixed credit sentence on the pages of these lists that we opened
- VSX, AAVSO, <https://vsx.aavso.org/>, Watson, Henden and Price 2006, and its copy in VizieR, [B/vsx](https://cdsarc.cds.unistra.fr/viz-bin/cat/B/vsx). The daily story asks for it on the day and keeps no copy. On 27 and 28 December 2026 the site and the [data usage guidelines](https://www.aavso.org/data-usage-guidelines) did not open, so the credit sentence is still to be copied. Landolt 1992, <https://doi.org/10.1086/116242>
- The list of the daily search: alerts of ZTF through [Fink](https://fink-portal.org/) (Möller et al. 2021, <https://doi.org/10.1093/mnras/staa3602>). We keep the names of the stars already looked at, and not the alerts.
- ZTF alerts, the last photo of each daily story, through [ALeRCE](https://alerce.science/) (Förster et al. 2021, <https://doi.org/10.3847/1538-3881/abe9bc>). ZTF is credited as it asks in the [release notes](https://irsa.ipac.caltech.edu/data/ZTF/docs/releases/ztf_release_notes_latest), section 1.a. The sentence goes with each photo, in `stars/daily.py`. We found no fixed sentence for ALeRCE

## Terms of the pictures

Read on 27 December 2026.

- **Plates:** Harvard lifted its access restrictions on DASCH data in 2024 and asks for [credit and citation](https://dasch.cfa.harvard.edu/citing/). [Harvard Library](https://library.harvard.edu/policy-access-digital-reproductions-works-public-domain) allows free use of its open reproductions of works in the public domain. We found no written licence that names the newer plates, so do not put these pictures under a licence of our own.
- **Colour photo:** the CDS version is under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), with credit to the PS1 Science Consortium and the CDS.

- **Hubble photos:** [CC BY 4.0](https://esahubble.org/copyright/). The credit must stay visible with the picture and unchanged, so the scene draws it on the photo.
- **Webb photos:** [CC BY 4.0](https://esawebb.org/copyright/), with the full credit, unchanged and in sight. Read on 28 December 2026.
- **ESO photos:** [CC BY 4.0](https://www.eso.org/public/outreach/copyright/), with the full credit, unchanged and in sight. Read on 28 December 2026.
- **Solar Dynamics Observatory photos:** [not copyrighted unless noted](https://sdo.gsfc.nasa.gov/data/rules.php), with the credit above. Read on 28 December 2026.
- **SDSS photo:** [CC BY](https://www.sdss.org/collaboration/image-use-policy/), credited to the Sloan Digital Sky Survey. The CDS version is under ODbL 1.0.
- **SkyMapper and DSS photos:** the CDS versions, with the credits above. The [DSS colour version](https://alasky.cds.unistra.fr/DSS/DSSColor/properties) is under ODbL 1.0.
- **ZTF alert photos:** the alerts are public, and we found no separate licence for them. The [IPAC image policy](https://www.ipac.caltech.edu/page/image-use-policy) covers the images on its own sites, with credit.

`raw/` and `cache/` hold downloads. Git ignores both. `../../tools/clean/proofs.csv` has the fingerprint and the address of
the photos of the archive (`raw/shelf`) and of the answers of Harvard to the closed hunts (`cache/dasch`). Harvard wants a request
with a body: in those addresses it is what comes after the `#`. `api.ask` with that body downloads the answer
into a file with the same name. The fingerprint is of the copy on this disk: a new copy has the same pixels or the same rows, not the
same bytes. The files at the place of any supernova of hunts 2 to 4 are left out: they support SN 1986G,
with its false alarm of about 1 in 100. `hunts/2026-12-cache-1986g.csv` has those near SN 1986G itself that could be named, with the plate of
each cutout. The files of asteroids (`skybot-`) and those without a name also stay, because they have no proof.
