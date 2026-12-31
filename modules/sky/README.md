# What sky is this?

A person picks a photo of the sky, and their own phone finds which stars are in it. The photo is not sent anywhere.

This folder makes the light catalogs and holds the answer key. The program that finds the place is TypeScript, the same one that runs on the phone.

State on 31 December 2026: the program finds the sky in `site/src/scenes/sky/`, and the page is live at https://oldlight.refute.science/sky/. The run of the false alarm is over, and nothing got a place: see "What came out" below.

## The rule for "it fits"

Written before the program exists, and before opening any photo that is not of the sky.

**Words.** The *work image* is the photo with its longest side reduced to 3,000 pixels at most. *r* is 0.2% of the longest side of the work image: 6 pixels in 3,000. The *points* are the 200 brightest spots found in it that look like stars, or all of them if there are fewer (see "What changed"). The *stars* are as many of the brightest catalog stars as there are points, among those that a place and a lens put inside the frame. A *match* is one point and one star, each used once, less than *r* apart.

**The lens** has six numbers: three for where it points and turns, one for the zoom, two for the bend towards the edges. The long side of the photo may cover from 8 to 120 degrees.

A photo gets a place only if all four are true:

1. **At least 12 matches.** They give 24 numbers, for the six of the lens.
2. **Chance below one in a billion, on matches that did not make the lens.** The lens is measured with half of the matches, taken by turns in order of brightness, and judged with the points of the other half. The chance is the binomial one that tetra3 uses: each point has the chance *p* = stars × π *r*² / area of falling near a star by luck. It is multiplied by the number of places tried in that photo, with every zoom and with both the normal and the mirrored sky, and has to stay under 1e-9.
3. **At least 5 matches in the half that judges.**
4. **Median distance of the matches at most half of *r*.** Matches by luck have a median of 0.71 *r*.

If any fails, the page says that it could not recognize the sky, and gives no place, not even as a guess.

**After a photo is accepted,** the lens is measured once more, with up to 800 points and two numbers more, for how far the axis of the lens falls from the middle of the photo. That is for the names and the measures. It never decides if a photo fits.

**A mirrored photo.** The mirrored sky is also tried. If only that one fits, the page gives the place together with a notice that the photo is mirrored. It never gives it without the notice. If both fit, the photo shows a sky and its reflection, and the one with the smaller chance of being luck stays.

**Bright enough?** The page has three answers: yes, no, and we cannot tell. The faintest star that shows is measured in each photo. If the catalog ends before the photo does, the limit is "at least this faint", and something fainter than that is "we cannot tell".

### What changed, on 30 December 2026

Written after the free photos of the sky were opened, and before any photo of "What must never fit" was. The four conditions and all their limits are the same.

The first program knew 3 of the first 7 free photos that it tried, with 8 seconds for each. In the others, the brightest spots were windows, snow, leaves and lamps, and the stars came after them. So what counts as a point changed:

- **It has to look like a star:** small, round, and with an even background around it. Its light is summed over its own size.
- **It cannot be on the ground:** a piece of the photo where most of the strong spots do not look like stars is left out.
- **At most three from the same small corner,** 1.2% of the longest side, so that a row of lamps does not take the list.
- **Three readings of each photo.** One takes only the upper half, where there is no ground and no water. One takes the whole photo and is strict about the even background, for photos with trees and roofs. The last one takes the whole photo and is not strict, for a sky so full of stars that they touch. Each one is judged by itself with the four conditions, with the area and the stars of its own part. The places tried in all three are added in condition 2.

The search also goes deeper in wide photos: up to the 16 brightest points, and more stars of the list. Every place tried is counted.

**The lake.** The reading of the upper half came from one photo. The program said that it was mirrored, and no caption said what it was. With only the sky of that photo, it found the same region the right way round. With only the water, it found it mirrored. It had read the reflection of the stars in the lake, and the notice would have been wrong. Now it reads the sky first.

The same photo, mirrored by us, then came out as a normal sky without the notice, because the reflection of a reflection looks right. So when a mirrored sky fits, or when every match is in the lower half, the program looks for the other sky with the same lens, and keeps the stronger. Water shows fewer stars.

The free photos were used to make these choices. So the number of them that the program knows says that it works on those, and does not measure how often it will work on a new photo.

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

Run of 30 December 2026, in Node on a computer, with the photos opened by Python and the stars of the SAO catalog. It is not the browser and not a phone yet.

| What | Five with an answer | The other three |
| --- | --- | --- |
| Got a place | 5 | 3 |
| Center, from the expected one | 0.03 to 0.06 degree | no answer to compare |
| Stars down to 6.5 near a point | 756 to 800, of 764 to 807 in the frame | 752 to 772, of 761 to 780 |
| The same, with a smaller circle and without luck | 721 to 761 | 723 to 730 |
| Median distance, photo in full size | 0.59 to 0.65 pixel | 0.60 to 0.63 pixel |

The more than 700 stars are asked of the smaller number, the one without luck. The table is of the program as it is now, and two runs gave the same numbers.

- **The first run failed the last line.** The median was 1.2 to 1.4 pixels, over the limit of 1.0. The distances were not spread at random: they pointed the same way in each part of the photo, and turned together with the photos that were turned. So it was the camera: the axis of its lens does not fall in the middle of the photo. The two numbers measured after a photo is accepted are for that. No limit changed, and neither did the way a photo is accepted.
- **Stars near a point by luck.** These photos have 7,000 to 8,800 points. We move the sky 2 to 5 degrees, eight times, and count the stars that still fall near a point: about 1 in 100. The number that the page shows has them taken away (`measure.ts`).

**The sum of seven of those photos** is the ready example of the page, by permission of its author, who is not named. It has no place on Earth inside. It proves nothing about the program, because it is cleaner than a common photo. The names on it have to come from the program, running there. On 30 December the thirteen places of the program fell within 1.5 pixel of a picture made before by another program, which shows Antares, Shaula, Kaus Australis, M4, M6, M7, M8, M17, M19, M22, M28, M62 and the direction of the center of the galaxy.

**Free photos of the sky.** At least 8, from other cameras and lenses, from a phone to a wide angle. The author, the licence and the link of each are written down, and only public domain, CC0 or CC BY are used. The place of each is written before the program sees it, from the caption or from a person who knows the constellations. They run on GitHub.

Run of 30 December 2026, on one processor of a computer. "Off" is how far the landmark fell from where a person had put it, in parts of the longest side.

| Photo | What a person saw before | Place | Off | Time |
| --- | --- | --- | --- | --- |
| sky-01 | Orion, no position written | yes | by eye | 0.6 s |
| sky-02 | Pleiades and Orion's belt | yes | 0.1% | 3.4 s |
| sky-03 | Orion nebula | yes | 0.2% | 0.1 s |
| sky-04 | Orion over a house | yes | 0.2% | 7 s |
| sky-05 | Orion nebula and Pleiades | yes | 0.2% | 5 s |
| sky-06 | Big Dipper, no position written | yes | by eye | 0.2 s |
| sky-08 | Southern Cross, no position written | yes | by eye | 0.4 s |
| sky-09 | Milky Way behind trees | **no** | | 62 s, to the end |
| sky-10 | Milky Way over hills | **no** | | 57 s, to the end |
| sky-14 | center of the Milky Way, no position written | yes | by eye | 55 s |

- **8 of the 10 that count got a place,** and in all 8 the landmarks are where they should be. In four of them nobody had written the position before, only the name: we drew the place of the star over the photo and looked. That is a weaker check.
- **With a limit of 10 seconds they would be 7.** sky-14 needs almost a minute here, and more on a phone.
- **sky-02 passes close to the limit:** its chance is 1 in 10 to the 10, and the rule asks for 9.
- Two photos have no caption that says what they are, sky-07 and sky-12. Both got a place, and do not count.
- sky-13 covers about 4 degrees, less than the rule accepts. It got no place, as it should.
- **Mirrored,** the ten that had a place came out in the same place with the notice, and the other three without a place.

GitHub runs copies of eight of them, reduced to 500 KB at most: 01, 02, 03, 04, 05, 07, 08 and 12. sky-06 stays out because it shows three people, and sky-14 because it is slow.

### New photos, one time

By the order of the owner of 30 December 2026. The photos above were used to improve the program, so 8 of 10 cannot be the number of the page. This one can. Written before looking for any of the new photos.

- **The program is frozen.** It is `points.ts` and `solve.ts` of the commit `a160d0a`. It runs one time over the new photos, and nothing in it is adjusted because of what comes out.
- **The limit of time of the page is 30 seconds of search on the phone.** We take a phone to be 6 times slower than one processor of this computer, which is still to be measured on a real one. So here a photo counts only if its place comes within **5 seconds** of search. The search goes on to the end anyway, and the table also says how many had a place within 10 seconds and with no limit.
- **Which photos.** At least 10, from Wikimedia Commons, public domain, CC0 or CC BY, in the order that the search of the site gives them. One for each author, and no author of the photos above. At least 4 taken with a phone, by the camera written in the file, and at least 4 with ground in them.
- **Left out by looking:** star trails, telescopes and other narrow views, fisheyes and panoramas over 120 degrees, montages, drawings or words over the sky, less than 1,000 pixels, and photos where the person cannot tell which stars are there. How many were left out, and why, goes in the table. The last reason makes the photos easier than what people will bring, because a sky that nobody can read does not come in.
- **The answer** is one or two landmarks for each photo, with the position in the photo, written and committed before the program sees it.
- **Right** is a place, not mirrored, with every landmark less than 2% of the longest side from where the person put it. A place with a landmark out of there is a wrong place, and is counted apart.

**The photos, chosen before the program saw any.** 21 photos of 21 authors, 6 of them taken with a phone and 16 with ground. The answers, the links and the list of what was left out are in [`new-photos.json`](tests/new-photos.json).

- The searches on Commons gave 311 photos. Four of the searches were refused by the site, which was busy. We went down the list until the minimums above were met, and stopped at photo 93.
- The stars of each photo were named by looking. A separate calculation, which uses nothing of the program, then checked that the distances between the named stars fit the sky and that the photo is not mirrored. The landmarks fit within 0.6% of the longest side.
- Looking for the first time was not enough for one of them: `new-16`, of a phone, was almost left out for having few stars, until the pattern of Capella, Gemini and Betelgeuse was found.

| Left out | How many |
| --- | --- |
| Telescope or other narrow view | 16 |
| Drawing, or words over the sky | 12 |
| Same photo or same author as another one, or the agency of two of the old photos | 9 |
| Fisheye, or panorama over 120 degrees | 8 |
| Day, ground or another subject | 8 |
| No stars, or too few of them to tell where it is | 8 |
| Montage, or made of pictures taken apart | 6 |
| Star trails | 4 |
| The person could not tell which stars are there | 1 |

**Two more rules, also written before the run.**

- The number of the page is only one: how many of the 21 come out right within 5 seconds. The ones within 10 seconds and with no limit are information, and do not take its place.
- If the phone, once measured, is more than 6 times slower, the number is made again from the same times, already written in [`once.jsonl`](tests/once.jsonl). Never from another run.

The run is `python -m sky.once`, one photo at a time, on four processors where nothing else of this project runs. The search uses one thread. It keeps each answer and refuses to look twice at the same photo.

### What came out of the new photos

Run on 30 December 2026, one time. **Within 5 seconds, 15 of the 21 came out right, and none in a wrong place.** This is the number of the page.

| | Right | Wrong place | No place |
| --- | --- | --- | --- |
| **Within 5 seconds, the number of the page** | **15** | **0** | **6** |
| Within 10 seconds, for information | 16 | 0 | 5 |
| With no limit, for information | 20 | 0 | 1 |

Of the 6 taken with a phone, 5 came out right within 5 seconds. Of the 16 with ground, 12.

"Off" is the distance from the program to the worst landmark, as a part of the longest side of the photo. The rule asks for less than 2%. "Seconds" is the search only, on one processor of this computer.

| Photo | Landmarks | Phone | Ground | Width | Seconds | Off | |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [new-01](https://commons.wikimedia.org/wiki/File:Photo_of_the_constellation_Scorpius_produced_by_NOIRLab_in_collaboration_with_Eckhard_Slawik,_a_German_astrophotographer_%28scorpius%29.jpg) | Antares, Shaula |  |  | 45° | 0.67 | 0.23% | right |
| [new-02](https://commons.wikimedia.org/wiki/File:Zion_Night_Sky_-_Flickr_-_Joe_Parks.jpg) | Betelgeuse, Rigel |  | yes | 75° | 0.75 | 0.03% | right |
| [new-03](https://commons.wikimedia.org/wiki/File:Thursday_Night_%2854060631028%29.jpg) | Polaris, Capella | yes | yes | 71° | 0.05 | 0.03% | right |
| [new-04](https://commons.wikimedia.org/wiki/File:Sailing_the_Celestial_Seas_%28ann23043z%29.jpg) | Antares, Shaula | yes | yes | 65° | 0.09 | 0.18% | right |
| [new-05](https://commons.wikimedia.org/wiki/File:Milky_way_in_Elbrus.jpg) | Altair, Rasalhague |  | yes | 96° | 52.91 | 0.04% | right, but after 5 s |
| [new-06](https://commons.wikimedia.org/wiki/File:SR_Milky_Way_-_Sagittarius_%2815335215902%29.jpg) | Altair, Nunki |  | yes | 62° | 0.57 | 0.11% | right |
| [new-07](https://commons.wikimedia.org/wiki/File:Amundsen-Scott_marsstation_ray_h_edit.jpg) | Antares, Shaula |  | yes | 65° | 0.14 | 0.04% | right |
| [new-08](https://commons.wikimedia.org/wiki/File:Constellation_Scorpius_%28ground-based_image%29_%28heic0211e%29.jpg) | Antares, Shaula |  |  | 35° | 2.85 | 0.42% | right |
| [new-09](https://commons.wikimedia.org/wiki/File:Milky_Way_from_Simeon,_Virginia.png) | M8, M7 |  |  | 24° | 8.22 | 0.48% | right, but after 5 s |
| [new-10](https://commons.wikimedia.org/wiki/File:The_Geminid_Fireball_%28ann23043v%29.jpg) | Betelgeuse, Aldebaran | yes | yes | 73° | 1.61 | 0.09% | right |
| [new-11](https://commons.wikimedia.org/wiki/File:Orion,_Sirius,_Lepus.jpg) | Betelgeuse, Procyon |  |  | 64° | 0.43 | 1.48% | right |
| [new-12](https://commons.wikimedia.org/wiki/File:Beneath_the_Milky_Way.jpg) | Antares, M8 |  | yes | 97° | 53.31 | 0.12% | right, but after 5 s |
| [new-13](https://commons.wikimedia.org/wiki/File:The_famous_Great_Bear_constellation,_looking_with_its_7_stars_on_a_cooking_pan._Wonderfull_skies_with_clear_views_at_the_stars_at_Dordogne._-_panoramio.jpg) | Dubhe, Alkaid |  | yes | 41° | 1.67 | 0.02% | right |
| [new-14](https://commons.wikimedia.org/wiki/File:The_Atacama_Large_Millimeter_Array_%28ALMA%29_by_night,_under_the_Magellanic_Clouds.jpg) | Canopus, 47 Tucanae |  | yes | 87° | 86.79 | 0.03% | right, but after 5 s |
| [new-15](https://commons.wikimedia.org/wiki/File:Untreusee_bei_Nacht_20200408_003.jpg) | Pleiades, Capella |  | yes | 65° | 1.54 | 0.24% | right |
| [new-16](https://commons.wikimedia.org/wiki/File:11_October_2024_-_18_-_00_33_51_%2854058897137%29.png) | Capella, Betelgeuse | yes | yes | | 53.98 | | no place |
| [new-17](https://commons.wikimedia.org/wiki/File:Orion_nebula_taken_with_an_18-55mm_kit_lens.jpg) | M42, Rigel |  |  | 11° | 16.85 | 0.12% | right, but after 5 s |
| [new-18](https://commons.wikimedia.org/wiki/File:Core_Of_The_Milky_Way_%28153344677%29.jpeg) | Antares, M7 |  | yes | 68° | 0.23 | 0.24% | right |
| [new-19](https://commons.wikimedia.org/wiki/File:Milky_Way_over_the_valley_of_Marukha_River,_Arkhyz,_Russi%D0%B0.jpg) | Antares, Dschubba |  | yes | 63° | 0.21 | 0.03% | right |
| [new-20](https://commons.wikimedia.org/wiki/File:La_Osa_Mayor.jpg) | Dubhe, Alkaid | yes | yes | 69° | 0.04 | 0.03% | right |
| [new-21](https://commons.wikimedia.org/wiki/File:Orion_constellation_,_Jupiter,_and_Aldebaran.jpg) | Sirius, Rigel | yes | yes | 71° | 0.06 | 0.04% | right |

- Five came out right, but late: the three widest, of 87 to 97 degrees (`new-05`, `new-12` and `new-14`), and the two narrowest, of 11 and 24 degrees (`new-17` and `new-09`). The program tries the usual widths of a phone first.
- The one with no place is `new-16`, of a phone, with few stars. It is the same one that a person almost could not read.
- **One slip.** The rule above says that nothing else of this project runs on those four processors. During the run, around `new-11` and `new-12`, another script of ours was started there by mistake, and stopped by an error within seconds. A few other short scripts ran without being tied to any processor. All of this can only make a photo slower, so it can only take from the 15, never add to it. No photo has a time between 2.9 and 8.2 seconds, so a small delay moves none of them over the line.
- With 21 photos the number is rough: 15 of 21 fits a true rate between about 50% and 86% (Wilson, 95%). It is also for photos in which a person could tell the stars.
- The raw rows are in [`once.jsonl`](tests/once.jsonl), just as the run wrote them. Nothing in the program was changed because of this table.

## What must never fit

None may be accepted. The seed of everything invented is 20261230.

| What | How many | Kept closed |
| --- | --- | --- |
| Photos of city lights at night | 6 | 2 |
| Photos of rain or snow | 6 | 2 |
| Photos of blurred lights | 6 | 2 |
| Dark photos with hot pixels, real | 4 | 1 |
| Dark photos with hot pixels, invented | 200 | |
| Points by chance, from 12 to 200 of them | 1,000 | |
| Each free photo of the sky, against a scrambled catalog | 100 for each photo | |

In a scrambled catalog each star keeps its brightness and its height in the sky, and gets another right ascension by chance. A sky that is only turned or mirrored would still be a sky, and would be no test.

For the real dark photos we planned 2 kept closed, and found only five in all with a licence that we can use.

The search runs to its end in all of these, with no limit of time. The page will have one, and will stop earlier in the same order, so it tries fewer places and never others. What is invented goes first, and the photos after it. `sky/never.py` makes the cases and writes down each answer.

Each free photo of the sky is also mirrored. It has to come out with the notice, or without a place.

### What came out

The run ended on 31 December 2026, with every case done. The files that find the points and the place, and the catalog, are the ones of the commit `a160d0a`: they did not change while it ran.

| What | Tried | Got a place |
| --- | --- | --- |
| Photos of city lights at night | 6 of 6 | 0 |
| Photos of rain or snow | 6 of 6 | 0 |
| Photos of blurred lights | 6 of 6 | 0 |
| Dark photos with hot pixels, real | 4 of 4 | 0 |
| Dark photos with hot pixels, invented | 200 of 200 | 0 |
| Points by chance | 1,000 of 1,000 | 0 |
| Scrambled catalog, over 13 photos | 1,300 of 1,300 | 0 |

One of the photos had fewer than 12 points, and the search did not even start. The 7 photos kept closed are still closed.

Every case is in [`never.csv`](tests/never.csv): how many points it had and how many places were tried. We ran 40 of them again, chosen by chance, and all 40 gave the same three answers: the same points, the same number of places tried and no place. **What zero does not say:** that a wrong place is impossible. With 1,000 sets of points and none accepted, the true rate can still be up to about 3 in 1,000, with 95% confidence. The 1,300 scrambled cases come from only 13 photos, and the real photos that are not of the sky are only 22, so they say less than their number seems to.

**If the rule changes.** The change is written here with its reason. If it happens after a photo of the first table was opened, the photos kept closed are used, with new seeds, and new photos take their place.

## The page

`/sky/`, in `site/src/scenes/sky/`. A person chooses a photo, and the device itself finds the stars and writes the names.

| File | What it does |
| --- | --- |
| `photo.ts` | Opens the photo the way the phone turned it, at most 3,000 pixels, and reads its date |
| `when.ts` | Reads the date and the time zone from the EXIF of a JPEG, and passes over the rest |
| `worker.ts` | The sums, away from the screen: `points.ts`, `solve.ts`, `measure.ts`, `names.ts` |
| `planets.ts` | Where the planets and the Moon are on a date |
| `draw.ts` | The names over the photo, the same on the screen and in the picture that is saved |

**The photo is not sent.** `site/tests/e2e/sky.spec.ts` puts in a photo that we filled with invented secrets: a place, a date, a name of a phone, a comment and a name of a file. It reads everything that leaves, from the choice to after the button that saves. Every request has to be a plain GET of a file of the site, with no body and nothing after the address, and the program may not hold any other way to send. The picture that is saved is read byte by byte: no EXIF, GPS, XMP or comment, and none of those words. We broke the page on purpose, one thing at a time, to see the test fail. It failed for a photo sent by the worker, a question to another address, a socket, a photo sent by the page without the rule below, a beacon, a date inside the address of an image, and a saved picture that kept the hidden parts.

The page also carries a rule for the browser, which forbids it to talk to other sites. With the rule in place, the photo that the broken page tried to send did not leave. The rule does not reach the worker, which is where the sums are: there, what protects the photo is the test.

**In one file.** To try the page on a phone without a server:

```powershell
cd site
npm run build
node ../modules/sky/onefile.mjs C:/some/folder/que-ceu-e-este.html
```

The program, the lists, the example and the letters go inside, 1.1 MB. This file forbids every address, for the worker too. We tried seven ways to leave it, to a server that answered, and none got there. From a page with no rule, all seven did. The links of the bar go to the site.

**The time.** The search has 30 seconds. When they are over, the page says that it did not recognize the sky and gives one tip. The page shows no time. Only the file for the test on a phone does, at the end of "How do we know?": what it has just measured on that device.

**The planets.** Compared with [JPL Horizons](https://ssd.jpl.nasa.gov/horizons/) on five dates from 2009 to 2026 (`tests/horizons.json`): the planets are off by at most 0.12 degrees, and the Moon by at most 0.09, seen from the middle of the Earth. From the ground the Moon can be 1 degree away from there, because we do not know where the person was. So its ring is wide. When the photo does not say its time zone, we use the one of the device: 12 hours wrong move the Moon by about 6 degrees, and the fastest planets by less than 1.

**A point with no name** gets a green ring and the words "we do not know yet", with the usual reasons: a plane, a satellite, a lamp, a flaw, or a planet when there is no date. The page never calls it a finding.

**The example** is the sum of 7 photos of 32 seconds, taken with a phone on 21 April 2021. Their author allowed the sum, and only the sum, to be here. It was made with the help of AI. `sky/example.py` remakes it from its pixels as WebP and puts the names with the same program. It does not prove that the program works, because a sum shows more stars than one photo.

**The invitation and the link.** The home page has one picture of the example with its names, one sentence and one button. The link to the page has a picture of its own. `node modules/sky/pictures.mjs` makes the two, in the two languages, with the same `draw.ts`, and shows only the best known names, because the pictures are small. The home page asks for its picture only when the person comes near it, about 75 kB, and before that it weighs 0.5 kB more than without the invitation. The page itself decides when: with only the `lazy` of the browser, Chrome asked for the picture before the first screen was ready on a slow connection.

**On a real phone.** The page was tried on one, on 30 December 2026, from the single file, and it worked. **Not measured yet: the time there.** What we have is from this PC, with its four processors shared with another long run:

- The page opens in 0.4 to 1.0 seconds, and three free photos took 0.9 to 4.7 seconds from the choice to the names.
- The browser can pretend to be a slow device, but it does not slow the worker, where the search is. So we ran the same worker file in the page itself, which it does slow. Asked for 4 and 6 times slower, it was really 2.1 and 2.3 times slower, by a fixed sum. There the same three photos took 1.5 to 3.9 seconds.
- An estimate, not a measure: on a device 6 times slower than this PC, the 30 seconds of the page are worth 5 seconds here. Within 5 seconds, 15 of the 21 new photos were right and none was wrong.

## Sources

Read on 30 December 2026. The lists are in `site/public/data/sky/`, written by `sky/stars.py` and `sky/things.py`.

| List | Source | Terms | Goes with Apache 2.0 |
| --- | --- | --- | --- |
| Stars | [SAO Star Catalog](https://heasarc.gsfc.nasa.gov/W3Browse/star-catalog/sao.html), Smithsonian 1966, in the version of 1989, from NASA's HEASARC | NASA lists it as "Work of the US Gov. Public Use Permitted". See below | Yes |
| Names of the stars | [IAU Catalog of Star Names](https://exopla.net/star-names/modern-iau-star-names/) | The names are "free to use" and in the public domain. The [table](https://www.pas.rochester.edu/~emamajek/WGSN/IAU-CSN.txt) that we read says CC BY for everything the IAU makes, so we name the source | Yes |
| Figures of the constellations | [d3-celestial](https://github.com/ofrohn/d3-celestial), already in `site/public/data/adopt/sky.json` | BSD 3-Clause | Yes, with its notice |
| Clusters, nebulae and galaxies | [Messier table](https://heasarc.gsfc.nasa.gov/W3Browse/general-catalog/messier.html) of NASA's HEASARC, those brighter than magnitude 7 and a few famous ones | NASA lists it as a [government work](https://www.usa.gov/government-works) for public access. HEASARC compiled it mostly from Sky Catalogue 2000.0 (Sky Publishing, 1985), a printed book: we use the place, the size and the brightness, which are facts | Yes, with the credit |
| Five of the south that Messier never saw | [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing): only the place, rounded to a hundredth of a degree | CC0 | Yes |
| Novae | [Koji's List of Recent Galactic Novae](https://asd.gsfc.nasa.gov/Koji.Mukai/novae/novae.html), NASA/GSFC, since 2008 | [NASA](https://www.nasa.gov/nasa-brand-center/images-and-media/): generally not subject to copyright in the United States, with NASA acknowledged | Yes, with the credit |
| Planets | [Approximate positions](https://ssd.jpl.nasa.gov/planets/approx_pos.html), E. M. Standish, NASA/JPL, table 1. The Moon: the short formula of the Astronomical Almanac | Formulas and numbers, which are facts | Yes |
| Supernovae | [Open Supernova Catalog](https://github.com/astrocatalogs/supernovae), its last supernova is of 2 December 2020 | MIT for the repository | Yes, with its notice |

**The stars: SAO, and not Hipparcos.** By the order of the owner of 30 December 2026: SAO if the terms and the answer key allow it, and if not, Hipparcos in a file of its own.

What we found about the terms:

- NASA's report server has the four printed volumes of 1966 ([part 1](https://ntrs.nasa.gov/citations/19660017606), [2](https://ntrs.nasa.gov/citations/19660017607), [3](https://ntrs.nasa.gov/citations/19660017608), [4](https://ntrs.nasa.gov/citations/19660017609)) and the [manual of the version of 1989](https://ntrs.nasa.gov/citations/19910021722), and marks all five as public use permitted.
- That manual says where the numbers come from: the tape of the Smithsonian, corrected by NASA's Astronomical Data Center up to May 1989, with places for the year 2000 computed by Clayton A. Smith, of the U.S. Naval Observatory. The Hipparcos satellite was launched in August 1989, so nothing in it can come from ESA. We looked for a restriction in the text of the manual and found none.
- HEASARC says that its table came from CDS (I/131A), and puts no note about licences on it. On the page of the Yale catalogue it does put one.

What we did not find:

- **The page of CDS for I/131A.** Its server answered 404 at every address that we tried. The [general terms of CDS](https://cds.unistra.fr/legals/) send the reader to the licence of each catalogue, and that one could not be read.
- **A sentence of the Smithsonian itself about copyright.** The printed introduction of 1966 was not read.
- **The terms of the older catalogues** that the Smithsonian joined in 1966.

What changes in the sky:

- **No star with a famous name is missing.** Every star that the IAU has named and that is brighter than 6 is there. All the stars of Hipparcos down to 6.5 were looked up by place: 8,862 of 8,870 are in SAO, with a median difference of 0.9 arcsecond. The brightest of the 8 that are not has magnitude 5.0 and no name.
- **Why there are 868 down to 4.5, and not 919.** Looking star by star, 85 of Hipparcos pass to the other side of 4.5, and about 30 come from it. Of the 85, 64 changed by 0.3 or less, because the brightness was measured in another way. The largest changes, up to 1.6, are double stars: SAO gives each star of the pair, and Hipparcos the light of both. So we join the stars closer than 60 arcseconds, which are one point of light in a photo of a phone. A star whose pair is not in SAO stays fainter than it looks.
- **The HD number.** For a pair with two numbers in a row, SAO gives only the lower one. Without knowing that, Castor and Toliman had no name.

**Why not Wikidata.** It declares CC0, and has a place and a V brightness for 8,728 of the stars in the Bright Star Catalogue. But its own references say that the places are from Gaia for about 7,850 of them and from Hipparcos for about 1,090, and the brightness from Tycho-2 for about 5,200. Those are data of ESA, under CC BY-NC. A label put on them by somebody else does not settle it.

The references of the Messier objects on Wikidata were traced: they are mixed, mostly 2MASS, articles and SIMBAD, and about ten places come from Gaia. One table with one origin is simpler, so they come from HEASARC.

**Not used, and why**

- **Hipparcos** ([ESA](https://www.cosmos.esa.int/web/hipparcos/catalogues)): CC BY-NC 3.0 IGO. The page of Witness uses it, with the credit and the terms written there.
- **Gaia** ([ESA](https://www.cosmos.esa.int/web/gaia-users/license)) and **Tycho-2**, which came from the same ESA mission as Hipparcos: Gaia is CC BY-NC 3.0 IGO. The terms of Tycho-2 itself were not read.
- **HYG** ([Codeberg](https://codeberg.org/astronexus/hyg)): CC BY-SA 4.0, and it is built on Hipparcos.
- **Yale Bright Star Catalogue** ([HEASARC](https://heasarc.gsfc.nasa.gov/w3browse/all/bsc5p.html)): offered only for scientific research, by someone who does not own the rights.
- **OpenNGC** ([GitHub](https://github.com/mattiaverga/OpenNGC)): CC BY-SA 4.0. It would have to stay in a file of its own under that licence.

**The brightness on that night.** The NASA list gives the date of discovery and the brightness at the peak. We found no light curve that we may use: the terms of AAVSO could not be read. So the page says "at its brightest", and never the brightness of that night. The list of supernovae does not say the colour in which the brightness was measured. One nova of the list, V6345 Sgr, has only an infrared value, which a phone does not see, and stays out.

**Times.** No page says how long it takes before it is measured on a phone.

## The method

The idea comes from [tetra3](https://github.com/esa/tetra3), by ESA, and [cedar-solve](https://github.com/smroid/cedar-solve), both under Apache 2.0: patterns of a few stars, and a chance of being wrong that decides. The code is ours, and uses triangles. [Astrometry.net](https://github.com/dstndstn/astrometry.net) is under the GPL as a whole, and no code comes from it.

## The sky of your city tonight

A card on the Today page, after the stories. The person chooses one of 180 cities in a list, and the page draws the sky over it: the horizon, the four sides, the figures, the planets that the eye can see and the Moon with its real phase. One sentence says what to look for, to what side and when. The words under the drawing say the same as the drawing.

- **Nothing goes out.** The city is not asked from the device, not guessed, and not sent. The choice stays in `localStorage`. The list, the stars and the figures come with the program, so choosing a city asks for nothing.
- **What counts as right** was written before the comparison: [`city/RULE.md`](city/RULE.md). The answer key is JPL Horizons, asked from the ground of 12 cities at 8 moments from 2026 to 2030 (`tests/city.json`, made by `city/key.py`).
- **Result:** 672 places, none outside the limits, in the first run. The largest errors: 0.07 degrees for a planet, 0.26 for the Moon, 0.11 magnitudes for a brightness. In 92 sunrises and sunsets, our Sun was at most 0.24 degrees away from the horizon at the minute of Horizons, which is given in whole minutes.
- **Where it is:** the calculation in `site/src/today/heaven.ts`, the sentences in `tonight.ts`, the drawing in `city-draw.ts`, the card in `city.ts`. The lists `cities.json` and `stars.json` come from `city/make.py`.
- **Left out:** "the star of the story of the day is there". The stories do not carry the place in the sky, so the page cannot know. It would need a new field from the robot.
- **Not done:** a real phone. Hills, buildings, clouds and the light of the city do not enter, and the page says so.

Sources: the cities and their places are from [Natural Earth](https://www.naturalearthdata.com/) 5.1.2, in the public domain. "Made with Natural Earth." Its time zones are wrong for some cities (Prague has the one of Chicago), so the zones come from the [IANA list](https://www.iana.org/time-zones), in the public domain. The stars, their names and the figures are from the lists above.

**The brightness of the stars is the one of SAO.** The first draft of the card, of 31 December 2026, took the brightness of the 24 stars with a name from the Yale catalogue, which is on our list of what we do not use. It left before the card went on the site. SAO is older, and among those 24 it differs from Yale by up to 0.8 (Acrux), 0.4 (Alpha Centauri) and 0.2 (Canopus). So a star is called "the brightest point" only when it looks 0.6 magnitudes brighter than everything else, and not 0.3. Checked against Yale in 180 cities, at 80,099 dark moments from 2027 to 2030: with 0.3 the sentence would name the wrong star 140 times, always Canopus in the place of Alpha Centauri. With 0.6, never.
