# What sky is this?

A person picks a photo of the sky, and their own phone finds which stars are in it. The photo is not sent anywhere.

This folder makes the light catalogs and holds the answer key. The program that finds the place is TypeScript, the same one that runs on the phone.

State on 30 December 2026: the program finds the sky in `site/src/scenes/sky/`, and there is no page. What must never fit was not tried yet.

## The rule for "it fits"

Written before the program exists, and before opening any photo that is not of the sky.

**Words.** The *work image* is the photo with its longest side reduced to 3,000 pixels at most. *r* is 0.2% of the longest side of the work image: 6 pixels in 3,000. The *points* are the 200 brightest spots found in it, or all of them if there are fewer. The *stars* are as many of the brightest catalog stars as there are points, among those that a place and a lens put inside the frame. A *match* is one point and one star, each used once, less than *r* apart.

**The lens** has six numbers: three for where it points and turns, one for the zoom, two for the bend towards the edges. The long side of the photo may cover from 8 to 120 degrees.

A photo gets a place only if all four are true:

1. **At least 12 matches.** They give 24 numbers, for the six of the lens.
2. **Chance below one in a billion, on matches that did not make the lens.** The lens is measured with half of the matches, taken by turns in order of brightness, and judged with the points of the other half. The chance is the binomial one that tetra3 uses: each point has the chance *p* = stars × π *r*² / area of falling near a star by luck. It is multiplied by the number of places tried in that photo, with every zoom and with both the normal and the mirrored sky, and has to stay under 1e-9.
3. **At least 5 matches in the half that judges.**
4. **Median distance of the matches at most half of *r*.** Matches by luck have a median of 0.71 *r*.

If any fails, the page says that it could not recognize the sky, and gives no place, not even as a guess.

**After a photo is accepted,** the lens is measured once more, with up to 800 points and two numbers more, for how far the axis of the lens falls from the middle of the photo. That is for the names and the measures. It never decides if a photo fits.

**A mirrored photo.** The mirrored sky is also tried. If only that one fits, the page gives the place together with a notice that the photo is mirrored. It never gives it without the notice.

**Bright enough?** The page has three answers: yes, no, and we cannot tell. The faintest star that shows is measured in each photo. If the catalog ends before the photo does, the limit is "at least this faint", and something fainter than that is "we cannot tell".

## The answer key

**Private photos.** Eight photos that are not ours to show. The test reads them in memory, from a path in an environment variable, and is skipped without it. The path, the names, the dates, the places on Earth, the points and the pictures never go to the repository, to a log or to a message. A failure says only which number in the list failed.

Five have an answer written before, by another program. Their order is not used: the five centers found have to be the five expected ones.

| What | Has to be |
| --- | --- |
| Center | within 0.5 degree of the expected one |
| Two photos of the same place, one of them turned | the same center within 0.5 degree, and a different turn |
| Stars down to magnitude 6.5 that match | more than 700 in each |
| Median distance | at most 1.0 pixel of the photo in full size |

The other three have no answer: what comes out is reported, and is not counted as right.

First run, 30 December 2026, in Node on a computer, with the photos opened by Python and the stars of Hipparcos. It is not the browser and not a phone yet.

| What | Five with an answer | The other three |
| --- | --- | --- |
| Got a place | 5 | 3 |
| Center, from the expected one | 0.03 to 0.05 degree | no answer to compare |
| Stars down to 6.5 near a point | 767 to 807, of 769 to 810 in the frame | 762 to 776, of 768 to 781 |
| Median distance, photo in full size | 0.65 to 0.70 pixel | 0.68 to 0.71 pixel |

Before the axis of the lens was free, the median was 1.2 to 1.4 pixels, over the limit of 1.0. The limit did not change. These photos have 13,000 to 20,000 points, so a few of the stars counted may be near a point by luck.


**The sum of seven of those photos** is the ready example of the page, by permission of its author, who is not named. It has no place on Earth inside. It proves nothing about the program, because it is cleaner than a common photo. The names on it have to come from the program, running there. On 30 December the thirteen places of the program fell within 1.5 pixel of a picture made before by another program, which shows Antares, Shaula, Kaus Australis, M4, M6, M7, M8, M17, M19, M22, M28, M62 and the direction of the center of the galaxy.

**Free photos of the sky.** At least 8, from other cameras and lenses, from a phone to a wide angle. The author, the licence and the link of each are written down, and only public domain, CC0 or CC BY are used. The place of each is written before the program sees it, from the caption or from a person who knows the constellations. They run on GitHub.

## What must never fit

None may be accepted. The seed of everything invented is 20261230.

| What | How many | Kept closed |
| --- | --- | --- |
| Photos of city lights at night | 6 | 2 |
| Photos of rain or snow | 6 | 2 |
| Photos of blurred lights | 6 | 2 |
| Dark photos with hot pixels, real | 4 | 2 |
| Dark photos with hot pixels, invented | 200 | |
| Points by chance, from 12 to 200 of them | 1,000 | |
| Each free photo of the sky, against a scrambled catalog | 100 for each photo | |

In a scrambled catalog each star keeps its brightness and its height in the sky, and gets another right ascension by chance. A sky that is only turned or mirrored would still be a sky, and would be no test.

Each free photo of the sky is also mirrored. It has to come out with the notice, or without a place.

**If the rule changes.** The change is written here with its reason. If it happens after a photo of the first table was opened, the photos kept closed are used, with new seeds, and new photos take their place.

## Sources

Read on 30 December 2026. Nothing here was downloaded to the repository yet.

| List | Source | Terms | Goes with Apache 2.0 |
| --- | --- | --- | --- |
| Stars | **Not decided.** We suggest [Hipparcos](https://www.cosmos.esa.int/web/hipparcos/catalogues), by ESA, as the page of Witness already does | CC BY-NC 3.0 IGO, "Credit: ESA" | No: not for commercial use. It would be a file of its own, with its own terms |
| Names of the stars | [IAU Catalog of Star Names](https://exopla.net/star-names/modern-iau-star-names/) | The names are "free to use" and in the public domain. The texts about them are CC BY, and we do not use them | Yes |
| Figures of the constellations | [d3-celestial](https://github.com/ofrohn/d3-celestial), already in `site/public/data/adopt/sky.json` | BSD 3-Clause | Yes, with its notice |
| Clusters and nebulae | [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing), the Messier objects | CC0 | Yes |
| Novae | [Koji's List of Recent Galactic Novae](https://asd.gsfc.nasa.gov/Koji.Mukai/novae/novae.html), NASA/GSFC, since 2008 | [NASA](https://www.nasa.gov/nasa-brand-center/images-and-media/): generally not subject to copyright in the United States, with NASA acknowledged | Yes, with the credit |
| Supernovae | [Open Supernova Catalog](https://github.com/astrocatalogs/supernovae), stopped in March 2023 | MIT for the repository | Yes, with its notice |

**Why the stars are not decided.** Wikidata looked like the way out, because it declares CC0 and has a place and a V brightness for 8,728 of the stars in the Bright Star Catalogue. But its own references say where the numbers come from: the places are from Gaia for about 7,850 of them and from Hipparcos for about 1,090, and the brightness is from Tycho-2 for about 5,200. Those are data of ESA, under CC BY-NC. A label of CC0 put on them by somebody else does not settle it. We did not find a list of bright stars free of this.

The references of the Messier objects were not traced yet.

**Not used, and why**

- **Gaia** ([ESA](https://www.cosmos.esa.int/web/gaia-users/license)) and **Tycho-2**, which came from the same ESA mission as Hipparcos: Gaia is CC BY-NC 3.0 IGO. The terms of Tycho-2 itself were not read.
- **HYG** ([Codeberg](https://codeberg.org/astronexus/hyg)): CC BY-SA 4.0, and it is built on Hipparcos.
- **Yale Bright Star Catalogue** ([HEASARC](https://heasarc.gsfc.nasa.gov/w3browse/all/bsc5p.html)): offered only for scientific research, by someone who does not own the rights.
- **OpenNGC** ([GitHub](https://github.com/mattiaverga/OpenNGC)): CC BY-SA 4.0. It would have to stay in a file of its own under that licence.

**The brightness on that night.** The NASA list gives the date of discovery and the brightness at the peak. We found no light curve that we may use: the terms of AAVSO could not be read. So the page says "at its brightest", and never the brightness of that night.

**Times.** No page says how long it takes before it is measured on a phone.

## The method

The idea comes from [tetra3](https://github.com/esa/tetra3), by ESA, and [cedar-solve](https://github.com/smroid/cedar-solve), both under Apache 2.0: patterns of four stars, and a chance of being wrong that decides. The code is ours. [Astrometry.net](https://github.com/dstndstn/astrometry.net) is under the GPL as a whole, and no code comes from it.
