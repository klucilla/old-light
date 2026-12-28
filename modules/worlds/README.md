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

## Sources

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
