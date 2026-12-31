# worlds

Lines up an Apollo 15 photo from 1971 with an LRO photo from 2009 and looks for craters that are only in the second one. It finds the one [the LRO camera team published](https://lroc.im-ldi.com/posts/205), at 16.92 N, 40.50 E, without being told where to look.

## Run it

```powershell
uv run pytest                               # the answer key, offline, about 30 seconds
uv run python -m worlds.sources             # downloads the originals to raw/, about 2.2 GB
uv run python -m worlds.strip               # searches three strips and counts false alarms
uv run python -m worlds.build               # writes the light files the scene uses
uv run python -m worlds.build --fixtures    # cuts the photos the tests use
```

`raw/` and `cache/` hold downloads and results. Git ignores both.

## How it works

1. `align.py` tries every turn, with and without a mirror, then follows small patches to bend the old photo over the new one. It measures its error on patches it did not use: 1.2 m here. Ground where the photos still do not agree is left out.
2. `detect.py` looks for bright spots in the new photo. For each one it asks what fits better: "it was already there" or "there was nothing". A hit must also fade in every direction, as a splash does.
3. `strip.py` runs this over whole strips and counts how often it is wrong.

## How often it is wrong

| Photos | Area | Called new | Same photos in reverse |
| --- | --- | --- | --- |
| 1971 and 2009, strip with the crater | 56 km2 | 1, the crater | 1 |
| 1971 and 2009, strip next door | 64 km2 | 0 | 4 |
| 2009 and 2024, crater in both | 62 km2 | 0 | 0 |

In reverse every hit is an error, because craters do not go away.

**Read these counts with care.**

- The score and its limits were written while looking at the strip with the crater, so that count is kind. The first score we tried ranked the crater second; we changed the formula after looking at it.
- The limit is a score of 5. The crater gets 10.5 in the full search, and the best spot next door gets 4.8, so that zero is a near miss. On the small photos of the tests there is less ground to learn from, and the crater gets only 5.7.
- We froze the rules (commit `9ff6fb6`) and only then opened the strip next door. That blind run gave **34 false alarms in 66 km2**, all in two corners where the photos had not lined up ([every hit](blind-run.json)). We added the check that leaves such ground out, and the count fell to 0. The strip is no longer blind for that check. A new one is still needed.
- Two pieces at the south end of the first strip lie outside the film we downloaded and are refused.
- The tests also paste the crater on quiet ground at ten random places and ask for at least eight finds.

## The hunt

A second rule compares LRO photos with later LRO photos under the same light. It was frozen, passed a blind test (10 of 12 published craters, no false alarm in 176 km2) and then searched ten strips of the Moon, 1,266 km2. **It found 19 places where the ground changed and no new crater that we can stand behind.** Ten more events were false alarms. The rule, the test and every event are in [hunts/lro-pairs.md](hunts/lro-pairs.md).

The second hunt used the same rule on fifty more strips, 2,732 km2, with sharper photos and four dates for each place. It passed a new blind test (11 of 11 craters, no false alarm in 119 km2). **It found 46 places where the ground changed, 23 false alarms and no candidate.** One bright spot of about 3 m shows a small dark pit in a photo with a low Sun, but only in one photo, and our rule asks for two. All of it is in [hunts/sharp-pairs.md](hunts/sharp-pairs.md).

```powershell
uv run python -m worlds.known run blind     # the blind test again, about 1 GB
uv run python -m worlds.known run blind2    # the second one, in sharper photos
uv run python -m worlds.known run still2    # and its quiet ground
uv run python -m worlds.hunt                # the ten strips, about 7 GB. Erases each pair when it is done
uv run python -m worlds.hunt hunt2          # the fifty strips of the second hunt
uv run python -m worlds.third 5-6           # one event in photos of other dates. The second hunt: hunt2/2-1
uv run python -m worlds.pit                 # the small dark pit of event 2-1, about 250 MB
uv run python -m worlds.showcase            # the pictures of the other four examples
```

## The search of every day, which is not turned on

A robot could compare one pair of old photos a day, about 60 km2 of the Moon, with a tighter cut. We wrote the rule first and tested it. **It failed one of its tests**, with three false alarms in 1,193 km2 where the rule allowed one, so the robot does not run it. The rule, the numbers and the word of each lead are in [hunts/daily-pairs.md](hunts/daily-pairs.md).

We then wrote a second rule, with one more cut, and tested it on 40 strips that nobody had opened. **It failed too:** it found 9 of 22 published craters, and it needed 11. So the search stays off. The numbers are in [hunts/daily-pairs-2.md](hunts/daily-pairs-2.md).

The last try was on Mars, with old photos of the CTX camera: a new dark spot between two photos of the same place. **It failed while we were still tuning it.** In three rounds, the best official count was 44 of 120 known impacts with at most one false alarm, and it needed 60. So the closed test was never opened, and Worlds stops trying a search of every day. The rule, the numbers and what fooled it are in [hunts/daily-mars.md](hunts/daily-mars.md).

> Em português: a busca diária da Lua fica desligada porque, no teste, ela achou só 9 de 22 crateras já conhecidas, e precisava achar 11. Em Marte, a última tentativa, ela achou 44 de 120 impactos já conhecidos, e precisava de 60.

```powershell
uv run python -m worlds.trial practice      # the test that failed, about 12 GB. Erases each pair when it is done
uv run python -m worlds.close practice      # its leads close up, and how much each one changed
uv run python -m worlds.second craters      # the test that the second rule failed
```

## The story of the day

Every day a robot asks for a story of Mars in three photos: the place **before**, from orbit, with nobody there; the **landing** of Perseverance; and what the rover sees **now**. The contract is in [docs/daily.md](../../docs/daily.md).

```powershell
uv run python -X utf8 -m worlds.daily --day 2026-12-28 --state raw/state --out raw/out   # about a minute
uv run python -X utf8 -m worlds.arrival      # the 22 photos of the landing again, from the raw files
uv run python -X utf8 -m worlds.shelf        # the 12 stories of the rover again
uv run python -X utf8 -m worlds.album        # the other stories of the archive again, from the plans in daily/album/
uv run python -X utf8 -m worlds.place        # new copies of the ground around the robot
```

- **Now.** `photo.py` picks the photo with a fixed rule and no AI. The rule, its two tests and its one failure are in [daily/choice.md](daily/choice.md).
- **Before.** The survey's position for each orbit photo is off by 110 to 340 metres. `place.py` fits the photo to the map that guided the landing, every time, and refuses a weak match. The limit was 0.5 at first. One place of the archive missed it by a hair, and we lowered it to 0.4 after that. What covers the lower limit: in 1,920 tries at wrong places it accepts none, and the best wrong match was 0.16. The four weakest matches of the archive, 0.40 to 0.57, were compared with other orbit photos of the same ground, each fitted on its own: they agree within 4 to 26 metres. In nine orbit photos taken after the landing, between sols 6 and 1889, the rover itself shows up within 12 metres of the point, three of them after sol 1300, where the ground is harder. The page says about 30 metres.
- **When the survey does not answer.** `daily/orbit/` keeps pieces of two HiRISE photos, of 21 and 26 February 2019, 5 km wide, around the place where the rover was in December 2026. They serve until it leaves that ground. Then run `worlds.place` again. An answer that is not a piece (HTTP 206) is refused before it is read: a whole photo has 907 MB.
- **The beam.** It comes from the attitude and the camera direction written in each photo. For 1,362 photos of the colour camera it agrees with the map's own heading: the middle 80% within 1 degree, the worst 5 degrees.
- **After.** The landing was filmed by six cameras. The list dates these photos by the day they reached Earth, so they were picked by hand, once, and carry the day of the landing.
- **The archive.** For the days without a new photo. 12 stories come from the rover. The others tell of other moons, Saturn, the Moon, the Earth and Mars from orbit: each has a plan in `daily/album/`, with the address of the three photos and the piece we show, and `album.py` builds it. What comes next is in [daily/album/README.md](daily/album/README.md).
- **New means new.** Only photos that reached Earth after the last story count. In a replay of 4 to 28 December 2026 this gave 6 stories in 25 days. The other days belong to the archive.

## Sources

### The story of the day

Read on 28 December 2026.

- **Photos of the rover and of the landing.** [Mars 2020 raw images](https://mars.nasa.gov/mars2020/multimedia/raw-images/), through the list the page itself uses. Each photo carries its credit, NASA/JPL-Caltech or NASA/JPL-Caltech/ASU. [NASA's rules](https://www.nasa.gov/nasa-brand-center/images-and-media/): its images are generally not under copyright, and it asks to be named as the source.
- **The route.** The waypoints of the [Perseverance map](https://science.nasa.gov/mission/mars-2020-perseverance/location-map/).
- **Photos from orbit.** HiRISE, prepared by the [USGS](https://stac.astrogeology.usgs.gov/api/collections/mro_hirise_uncontrolled_observations), CC0. Credit: NASA/JPL-Caltech/UArizona.
- **The map of the landing.** `daily/landing-map.webp` is a piece of the [Mars 2020 Terrain Relative Navigation CTX mosaic](https://doi.org/10.5066/P9GV1ND3), R. L. Fergason and others, USGS, CC0. We only made it smaller.
- **Who did it before.** The way to unfold the colour of a grey raw photo is common knowledge among people who process these images; we learned it from [mars-raw-utils](https://github.com/MarsRaw/mars-raw-utils), MIT License. We used the idea, not the code. The form of the photo list is explained in [mars2020api](https://github.com/out-of-cheese-error/mars2020api).
- **The other stories of the archive.** Each story.json has the page and the credit of its three photos, and we only cut and resize them, except where the next lines say more.
  - The photos of Mars and of Hyperion are from the [NASA Image and Video Library](https://images.nasa.gov/), under the NASA rules above. Days and colour notes were read in the captions of the [JPL Photojournal](https://science.nasa.gov/photojournal/), in the copy of the [Ring-Moon Systems Node](https://pds-rings.seti.org/press_releases/). For PIA09654 the caption gives 4 April 2007 and other records give 5 April, so the page says only the month.
  - The photos of Saturn, its moons, Europa, InSight, the Earth from far away and Dubai from the Space Station are from the same library, with the credit of each page. PIA21436 has two photos of Pan side by side: we keep one and put more black sky around it. PIA25695 is Image data: NASA/JPL-Caltech/SwRI/MSSS Image processing: Kevin M. Gill, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).
  - Apollo 11: [AS11-40-5877](https://images.nasa.gov/details/as11-40-5877) and [AS11-40-5880](https://images.nasa.gov/details/as11-40-5880). The site from orbit is LROC M175124932R, in [this post](https://lroc.im-ldi.com/posts/484), taken on 5 November 2011. The picture of the post has letters printed on it, so ours comes from the [calibrated file](https://data.lroc.im-ldi.com/lroc/view_lroc/LRO-L-LROC-3-CDR-V1.0/M175124932RC): 220 lines of it, with square pixels and east on the right. Credit: NASA/GSFC/Arizona State University.
  - Mount St. Helens: U.S. Geological Survey, public domain, [17 May](https://www.usgs.gov/media/images/mount-st-helens-may-17-1980-one-day-devastating-er), [18 May](https://www.usgs.gov/media/images/plinian-eruption-column-may-18-1980-mount-st-helens) and [10 September 1980](https://www.usgs.gov/media/images/mount-st-helens-soon-after-may-18-1980-eruption). The first and the last are by Harry Glicken.
  - Dubai in 2000: [NASA Earth Observatory](https://science.nasa.gov/earth/earth-observatory/world-of-change/dubai/), from the ASTER camera. That page names no author, so the credit is NASA Earth Observatory. [Another page](https://science.nasa.gov/earth/earth-observatory/palm-islands-dubai-7040/) of the same subject says: NASA images courtesy of the NASA/GSFC/MITI/ERSDAC/JAROS, and U.S./Japan ASTER Science Team.
  - Apollo 16: [AS16-113-18339](https://images.nasa.gov/details/as16-113-18339) and AS16-117-18841, from the [Apollo Lunar Surface Journal](https://apollojournals.org/alsj/a16/images16.html). The site from orbit is LROC M175179080, in the post [Orion, Up Close](https://lroc.im-ldi.com/posts/520), taken on 6 November 2011 according to the [archive of LROC](https://data.lroc.im-ldi.com/lroc/view_lroc/LRO-L-LROC-3-CDR-V1.0/M175179080LC). Credit: NASA/GSFC/Arizona State University.
  - Aral Sea: [World of Change](https://science.nasa.gov/earth/earth-observatory/world-of-change/aral-sea/), NASA Earth Observatory, MODIS on the Terra satellite. The day is in the name of each file.
  - Rondônia: [World of Change](https://science.nasa.gov/earth/earth-observatory/world-of-change/amazon-deforestation/), NASA Earth Observatory, MODIS on the Terra satellite. The page names no author of the photos. The day is in the name of each file.
  - Columbia Glacier: [World of Change](https://science.nasa.gov/earth/earth-observatory/world-of-change/columbia-glacier/). NASA images by Jesse Allen and Robert Simmon, using Landsat 4, 5, 7, and 8 data from the USGS Global Visualization Viewer. The day is in the name of each file, and the colours are changed.
  - Mimas, Saturn, Io, Phobos, the helicopter, the landing shell, the Eye of the Sahara and the three whole Earths are from the NASA library, with the credit of each page. PIA26340 is Image data: NASA/JPL-Caltech/SwRI/MSSS Image processing by Andrea Luck (CC BY); its page gives no version of the licence. The day of PIA25179 is in [the news of NASA](https://www.nasa.gov/missions/mars-2020-perseverance/perseverance-rover/nasas-perseverance-rover-captures-video-of-solar-eclipse-on-mars/). PIA12570 is square, and we put more black sky on its sides. PIA01971 says 4 March in the time of California, so the page says only the month. The photo of June 1965 says only the days of the flight. art002e000192 was taken with the south up, and we turned it.
  - The Moon on the Earth: [EPIC](https://epic.gsfc.nasa.gov/), the camera of the DSCOVR probe, 9 March 2016 at 01:41, 21 August 2017 at 18:14 and 8 April 2024 at 18:32, universal time. Its [Image Use Policy](https://epic.gsfc.nasa.gov/about) lets anybody use the images again and asks for the credit of the NASA EPIC Team.
  - The cars of the Moon, the wheels, the Nile at night, the volcanoes, the whirls of dust, the iron stones, Saturn against the Sun, Triton and the aurora are from the NASA library, with the credit of each page. The day of each one is in its caption. AS15-88-11901 says only 31 July to 2 August 1971, so the page says the month. The holes that write letters are explained in [PIA16111](https://pds-rings.seti.org/press_releases/pages/PIA16xxx/PIA16111.html).
  - The Moon in front of the Earth: EPIC again, 11 February 2021 at 00:41 and 01:41, universal time, and Galileo, 16 December 1992.
  - The falls of ice and the spiders of Mars: the day comes from the page of each photo at [HiRISE](https://www.uahirise.org/), ESP_042572_2640, ESP_037626_0985 and ESP_056927_0940, or from the caption.
  - Surveyor 3 from above: LROC [M175428601R](https://data.lroc.im-ldi.com/lroc/view_lroc/LRO-L-LROC-3-CDR-V1.0/M175428601RC), 8 November 2011. The [page of the camera](https://lroc.im-ldi.com/images/1135) has it with letters printed on it, so we cut the same place from the raw file.
  - The sea, the hurricanes, the night clouds and Iapetus are from the NASA library, with the credit and the day of each caption.

### The page

Read on 27 December 2026. The credit lines are copied from the pages that ask for them.

- **1971 photo.** Apollo 15 panoramic camera, AS15-P-9527, raw film scan. Raw scans are in the public domain. Credit asked in <https://apollo.im-ldi.com/ABOUT_SCANS/index.html>: NASA/JSC/Arizona State University
- **2009 and 2024 photos.** LRO narrow angle camera, M108971316L, M108971316R and M1488735380R, from the NASA Planetary Data System, public domain. Credit asked in <https://lroc.im-ldi.com/about/terms>: NASA/GSFC/Intuitive Machines
- **Maps of the dive.** LROC WAC Global Morphology Mosaic, through the USGS map server. It is made of LROC images, so it takes the same line: NASA/GSFC/Intuitive Machines. The [USGS page](https://astrogeology.usgs.gov/search/map/moon_lro_lroc_wac_global_morphology_mosaic_100m) gives no credit line and says "Please cite authors": Speyerer, E. J., Robinson, M. S., Denevi, B. W., & LROC Science Team (2011). Lunar Reconnaissance Orbiter Camera global morphological map of the Moon. Paper presented at the 42nd Lunar Planetary Science Conference, Lunar and Planetary Science Institute, Houston, TX. <https://www.lpi.usra.edu/meetings/lpsc2011/pdf/2387.pdf>
- **The turning Moon.** [CGI Moon Kit](https://svs.gsfc.nasa.gov/4720), NASA's Scientific Visualization Studio, by Ernie Wright. It asks for no credit line: its [questions page](https://science.nasa.gov/svs/svs-faq) says the content is in the public domain. NASA's [media guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/) ask only that NASA be acknowledged as the source.
- **The answer key.** [The LROC post about this crater](https://lroc.im-ldi.com/posts/205). We link to it and do not copy its pictures. Its 2009 caption uses the older line, NASA/GSFC/Arizona State University.

### The other examples of the parade

Four changes that other teams found. We only lined up the public photos.

- **McGetchin crater.** LRO narrow angle camera, M1404174663L (April 2022) and M1534216531L (May 2026). Credit: NASA/GSFC/Intuitive Machines. Size, date and name come from [A new 222-m diameter lunar crater](https://pmc.ncbi.nlm.nih.gov/articles/PMC13580579/), Science Advances, 2026.
- **The star on Mars.** CTX, G01_018712_1840 (2010) and D18_034285_1837 (2013), from the NASA Planetary Data System. Credit: NASA/JPL-Caltech/MSSS. The color photo is HiRISE, [PIA17932](https://images.nasa.gov/details/PIA17932). Credit there: NASA/JPL-Caltech/Univ. of Arizona. The [HiRISE page](https://www.uahirise.org/ESP_034285_1835) asks for NASA/JPL-Caltech/UArizona.
- **The Mars crater that shook the ground.** CTX, G18_025234_2165 (2011) and U17_077719_2154 (2023). Credit: NASA/JPL-Caltech/MSSS. The date and the ice come from [NASA](https://www.nasa.gov/missions/insight/nasas-insight-lander-detects-stunning-meteoroid-impact-on-mars/).
- **Io.** Galileo, 4 April and 19 September 1997, [PIA00744](https://www.jpl.nasa.gov/images/pia00744-arizona-sized-io-eruption/). Credit: NASA/JPL/University of Arizona.

For research with the archive's LRO data, the LROC terms ask for these references:

- Robinson, M.S., et. al. (2010). Lunar Reconnaissance Orbiter Camera (LROC) Instrument Overview, Space Science Reviews, Vol 150, pp. 81-124.
- Humm, D.C., et. al. (2015). Flight Calibration of the LROC Narrow Angle Camera, Space Science Reviews Online, pg. 1-43.
- Mahanti, P., et. al. (2015). Inflight Calibration of the Lunar Reconnaissance Orbiter Camera Wide Angle Camera, Space Science Reviews Online, pg. 1-38.
- Speyerer, E.J., et. al. (2012). In-Flight Geometric Calibration of the Lunar Reconnaissance Orbiter Camera, Int. Arch. Photogramm. Remote Sens. Spatial Inf. Sci., XXXIX-B4, pg 511-516.
- Robinson, M.S., Lunar Reconnaissance Orbiter Camera Experimental Data Record, LRO-L-LROC-2-EDR-V1.0, NASA Planetary Data System (2010).
