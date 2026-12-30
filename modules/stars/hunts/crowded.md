# Crowded places: does the whole plate help?

A small test, asked by the owner. Written on 30 December 2026, before the curve or the picture of any star of this test was opened. It turns nothing on.

The daily search leaves out every star with a neighbour within 90 arcseconds that is not 2 magnitudes fainter. On a plate the two images could touch. That is about half of the stars, and most of the Milky Way. The question: with the whole plate, and not the small cutout, could they be looked at?

## What we knew before writing this

From the 1,067 light curves already saved here, with no new question to Harvard. The width is the typical one of the images of the stars, in arcseconds, and the pixel is that of the whole plate.

| Telescopes | Series | Pixel of the whole plate | Width of a star |
| --- | --- | ---: | ---: |
| The large ones | a, h, j, ma, mc | 0.65 to 1.08 | 10 to 15 |
| The middle ones | i, ir, md, mf, b | 1.79 to 2.09 | 15 to 27 |
| The small ones, with most of the plates | ac, am, dnb, rb, rh | 4.2 to 6.6 | 40 to 60 |

- The [cutout](https://dasch.cfa.harvard.edu/dr7/web-apis/) always has pixels of 1.44 arcseconds. Even on the best of these telescopes a star covers at least 6 of them
- The whole plate is open to everybody, without a key, through `mosaic_package`. The key only gives more questions in the same time. One plate weighs about 750 MB on average, and the first one that we asked about, a03393, 1.3 GB
- **So we expect that the whole plate does not separate stars better than the cutout.** What could help is something else: the limit of 90 arcseconds was made for the small telescopes, and the same limit is used for the large ones

## The idea to test

The limit of 90 arcseconds is 1.9 times the width of a star on the dnb plates. Keep that proportion for each series: **a series counts for a star when its typical width is at most the distance to the nearest neighbour divided by 1.9.** The neighbours are those of today's rule. Only series with at least 100 measurements in our saved curves have a width.

## Three questions

1. **How many stars would come back?** The stars of the night of 28 December that ZTF saw changing, that VSX does not have, and that were left out only because they touch another star. For each one we count the plates of the series that count, where Harvard measured the star. With 40 or more it would come back. We print only counts, and no brightness: these stars belong to the search, and looking at them needs a rule with its false alarm
2. **The known example.** Ten Miras of VSX, with a maximum of 13 or brighter and 3 magnitudes or more between the extremes, left out today only because they touch another star, and with 20 good measurements or more in the series that count. They are taken from the list in a random order, seed 1230, and at most 400 are tried. If fewer than ten serve, the count is made on those, half of them or more, and we say so. The search of every day looks at them, with only those series and with no other change. Finding 5 of the 10 or more means that the idea is worth a rule. Fewer means that it is not
3. **The whole plate.** One plate that showed the first Mira found again, or the first of the ten if none was. We take the plate of a large telescope with the smallest file, up to 1.5 GB. On the whole plate and on the cutout we measure the width of the same clear stars, up to 30, within 8 arcminutes. If the widths on the whole plate are less than 0.8 of those on the cutout, the whole plate helps. If not, it does not

## What it cannot say

- The false alarm in crowded places is not measured here. Two stars that melt into one on a bad night look like one that got brighter. So nothing is turned on with this test, whatever it says
- Ten stars are few

The result is written here, whatever it is.

## Result, 30 December 2026: no

**The whole plate does not help, and the idea is not worth a rule.** Crowded places stay out of the daily search, and nothing was turned on.

| Question | What came out |
| --- | --- |
| 1. How many would come back | 21 of the 75 stars. 14 of them have the neighbour at 45 arcseconds or more, 6 at 30 to 45, and only 1 closer |
| 2. The known example | **2 of 10 Miras found, and the cut was 5** |
| 3. The whole plate | On mc35408 a star is 14.5 arcseconds wide, and on the cutout 14.6. The ratio of 12 stars is 0.99, and the cut was 0.8 |

- **The two that were found are the least crowded of the ten.** MW Her and AU Her have the neighbour at 88.5 and 89.3 arcseconds, just inside today's limit of 90. With the neighbour at 49 to 62 arcseconds, none of eight was found
- **Why the others fail.** Six of the eight show no event at all. The large telescopes have fewer plates, and the rule asks for a run of odd ones. The plates that would complete it are those of the small telescopes, which are the ones left out here. For comparison, with today's rule and no neighbour the search finds 14 of its 17 known stars
- **Why the whole plate does not help.** It has finer pixels, 1.07 against 1.44 arcseconds, but the image of the star on the glass is 14 times wider than that. The size comes from the telescope and the emulsion
- **Which plate.** None of the plates that showed MW Her is of a large telescope, so we took the lightest one of a large telescope where Harvard measured that star, with 401 MB. We read only the part around the star, from the public copy and without the key. The measurement was made twice, with the same numbers
- 67 Miras were tried to reach ten. They are in [crowded-known.csv](crowded-known.csv), and the widths in [crowded-widths.csv](crowded-widths.csv)

If somebody comes back to this, the way is not a finer picture. It is to subtract the neighbour from the image, plate by plate, and that needs its own false alarm.
