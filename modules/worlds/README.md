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

## Photos and credit

| | File | Credit |
| --- | --- | --- |
| 1971 | AS15-P-9527, raw film scan, [public domain](https://apollo.im-ldi.com/ABOUT_SCANS/index.html) | NASA/JSC/Arizona State University |
| 2009 | M108971316L and R | NASA/GSFC/Arizona State University |
| 2024 | M1488735380R | NASA/GSFC/Arizona State University |

**Maps** for the turning Moon and the dive: the [CGI Moon Kit](https://svs.gsfc.nasa.gov/4720) (`lroc_color_poles_4k.tif`) and the [LROC WAC mosaic](https://astrogeology.usgs.gov/search/map/moon_lro_lroc_wac_global_morphology_mosaic_100m) from the USGS map server. Credit: NASA/GSFC/Arizona State University.
