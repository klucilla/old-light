# Adopt: do 10 named asteroids show up in old photos?

Written on 27 December 2026, before any photo of these ten asteroids was opened. The date that counts is the one GitHub gave to the
pull request. Nothing above "What came out" changes after that.

**The question.** The owner wants a page where a visitor adopts a near-Earth asteroid and looks for it in a photo older than its first
report. That only works if the asteroids do show up. So: of 10 drawn by lot, how many do?

## Who is in the draw

- Near-Earth asteroids in JPL's database first reported from September 2018 on, with a condition code of 0 to 4 (JPL's scale goes from 0, the best orbit, to 9).
- Out: every name in NASA's Sentry and in ESA's risk list on the day of the draw. Those belong to the people whose job they are.
- Out: names older than the first observation in JPL's orbit, such as Didymos. There, JPL leaves the older reports out, and "before the first
  report" would be wrong.
- That leaves 2,309 asteroids. We put them in random order (seed 1801) and go down the list until 10 have enough photos.

## Which photos count

We read only the archive's list (place, time, depth), never a photo. A photo counts when:

- it was taken at least one day before the first report, and the archive does not mark it as bad;
- the asteroid falls inside the picture, 100 arcseconds or more from the edge of the square;
- JPL's 3 sigma ellipse is at most 3 arcseconds long on that date (half axis), so there is only one place to look;
- the asteroid moves at most 120 arcseconds per hour, so it stays a dot;
- the brightness JPL predicts would give a signal of 2 or more in that single photo.

An asteroid enters with 5 photos or more and a predicted signal of 10 or more in the sum. At most the 60 best photos are used.

## The ten

| Asteroid | Size on the magnitude scale (H) | First report | Photos | Nights | Photos from | Brightness predicted | Signal predicted |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2020 RR2 | 24.9 | 2020-09-10 | 16 | 7 | 2020-08-23 to 2020-09-06 | 20.9 to 21.8 | 12 |
| 2019 BJ5 | 18.1 | 2019-01-17 | 17 | 9 | 2018-12-13 to 2019-01-11 | 20.7 to 21.6 | 27 |
| 2022 MA1 | 22.5 | 2022-06-05 | 11 | 3 | 2022-05-31 to 2022-06-03 | 21.6 to 21.8 | 11 |
| 2024 TB22 | 19.2 | 2020-11-03 | 32 | 17 | 2020-09-16 to 2020-10-29 | 21.6 to 21.8 | 16 |
| 2019 CE5 | 23.4 | 2019-02-11 | 18 | 11 | 2018-11-10 to 2019-01-11 | 21.2 to 21.5 | 13 |
| 2020 WA5 | 21.8 | 2020-11-25 | 13 | 9 | 2020-10-21 to 2020-11-19 | 20.2 to 21.9 | 23 |
| 2019 PJ | 23.8 | 2019-08-05 | 5 | 4 | 2019-07-26 to 2019-08-01 | 20.3 to 21.2 | 14 |
| 2025 DD1 | 19.3 | 2025-02-18 | 14 | 10 | 2024-12-04 to 2025-01-16 | 19.5 to 21.1 | 23 |
| 2018 RM2 | 21.6 | 2018-09-06 | 36 | 15 | 2018-08-15 to 2018-09-04 | 20.7 to 21.8 | 26 |
| 2021 PR2 | 22.5 | 2021-08-06 | 14 | 8 | 2021-07-07 to 2021-08-02 | 20.1 to 21.4 | 22 |

It took 288 names to fill the ten; 45 of them had at least one photo that counts.

## How we look

1. Squares of 120 arcseconds around the predicted place, from the archive's difference photos (the stars are already taken out).
2. 300 orbits drawn from JPL's own errors, each followed through all the photos with the pull of the planets (JPL Horizons). For each orbit we
   add up the light at its places, giving more weight to the photos where the asteroid should stand out more. The best orbit counts.
3. **An asteroid shows up** when the sum has a signal of 5 or more, and still 4 or more after we take its strongest photo out.

## Controls

- **Empty places:** the same search at 48 places around each asteroid, 15 to 64 arcseconds away: 480 in all. We say how many "show up".
- **Fakes:** at 24 of those places, a fake with exactly the brightness JPL predicts. The share we get back says what we could have seen.
- **Answer key:** 2021 DG1, found in these photos by Li, Geringer-Sameth and Golovich (arXiv 2510.07588), whose place was off by more than half a degree. The same code follows
  the one direction in which its orbit is badly known. Control: the same photos slid at random along that line, 20 times.

## What we will say

- The number, whatever it is: "N of 10 show up", next to the false alarms and the share of fakes recovered.
- JPL's brightness can be off by half a magnitude or more, and an asteroid that turns changes too. One that does not show up may just be fainter.
- These are asteroids that already have a name and an owner of the discovery. Showing up in an older photo is not a discovery of a new asteroid. It makes
  its known history longer. Each one that shows up is checked against the reports kept by the Minor Planet Center before we call it unreported.

## The code

`asteroids/adopt.py` for all of it, with the limits at the top, and `asteroids/exposures.py` for the archive's list. The place, time and expected
brightness of every photo are in `hunts/adopt-10-photos.csv`.

```powershell
uv run --group build python -m asteroids.exposures    # the archive's list, about 25 minutes, no photo
uv run --group build python -m asteroids.adopt choose
uv run --group build python -m asteroids.adopt look
uv run --group build python -m asteroids.adopt key
```

Before this was committed we tried the code on 2020 HO8, which is not one of the ten, in 14 photos taken after its first report. It shows up with
a signal of 10.2, where 9.3 was predicted, and the 48 empty places stay below 2. The answer key was already running on 2021 DG1. The photos of the ten
were not opened.

## What came out

**Changed on 27 December 2026, after the rule was public.** The limits, the photos drawn, the count and the controls are the same.

- A cut counts only when more than half of its pixels hold a measurement. In a second try outside the ten (2019 EM1) some cuts were empty, and one
  of them spoiled the whole sum. When this changed, one of the ten had already printed its result: 2020 RR2, with a signal of 9.33. It runs again.
- The archive was refusing requests (error 503), so the program now waits and tries again, and keeps each finished asteroid.
- Written before the other nine: an asteroid that loses photos this way stays in the ten, even with fewer than 5 left. We judge it with the photos it has and
  give their number.

**10 of 10 show up.** False alarms: 0 in 480 empty places. Fakes recovered: 240 of 240.

| Asteroid | Photos used | Signal predicted | Signal | Without its best photo | Shows up | False alarms | Fakes back |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2020 RR2 | 14 (2 missing) | 11.9 | 9.3 | 8.8 | yes | 0 of 48 | 24 of 24 |
| 2019 BJ5 | 17 | 26.6 | 28.8 | 26.2 | yes | 0 of 48 | 24 of 24 |
| 2022 MA1 | 11 | 10.5 | 8.1 | 7.4 | yes | 0 of 48 | 24 of 24 |
| 2024 TB22 | 32 | 16.1 | 28.7 | 19.2 | yes | 0 of 48 | 24 of 24 |
| 2019 CE5 | 18 | 12.9 | 10.6 | 9.3 | yes | 0 of 48 | 24 of 24 |
| 2020 WA5 | 10 (3 missing) | 22.9 | 27.4 | 23.4 | yes | 0 of 48 | 24 of 24 |
| 2019 PJ | 5 | 13.7 | 21.4 | 11.3 | yes | 0 of 48 | 24 of 24 |
| 2025 DD1 | 14 | 23.4 | 24.2 | 21.9 | yes | 0 of 48 | 24 of 24 |
| 2018 RM2 | 35 (1 missing) | 26.3 | 26.5 | 25.5 | yes | 0 of 48 | 24 of 24 |
| 2021 PR2 | 12 (2 missing) | 21.6 | 24.1 | 18.9 | yes | 0 of 48 | 24 of 24 |

- **2020 RR2** came out at 9.33 again, the same as before the change.
- **Some empty places were loud.** Four asteroids had one above 5 (2024 TB22, 2019 CE5, 2025 DD1 and 2021 PR2, up to 20.1). They did not count because the
  signal came from a single photo. Without the second limit there would have been false alarms.
- **The noise was measured again on 28 December 2026.** A flaw in our program: the holes of a photo were filled with zeros and entered the measure of its noise, so a photo with many holes passed for a quiet one and
  weighed too much. In one of the 32 photos of 2024 TB22 the noise came out five times too low. Now only the measured part counts, and a test guards it (`tests/test_adopt.py`). All ten ran again: still **10 of 10**, 0 false alarms in 480 and
  240 of 240 fakes. The signal of 2024 TB22 goes from 28.7 to 19.1, and no other changes by more than 0.6. The table above is the one from the first run, and `hunts/adopt-10.csv` has the new numbers.
- **Reports.** On 27 December 2026 the Minor Planet Center's list of reports has none of the ten before the "first report" of the table. All our photos are
  older than that. So no report from these photos is in that list. We sent nothing to anyone.
- **The table** is `hunts/adopt-10.csv`.

**The answer key did not come back.** 2021 DG1 was not found, in three tries on the same 8 photos and along 14,000 arcseconds of line:

1. As written: a flaw in one photo reached a signal of 571 and hid everything else.
2. Each photo limited to a signal of 10, and the strongest left out: 10.0, when photos slid at random reach 8.0 to 10.7.
3. Each photo limited to 1.5 times what is expected there: 12.6, when photos slid at random reach 15.6.

On 28 December 2026 the second one ran again with the noise measured the new way (see above): 6.3, when photos slid at random reach 8.0. Still not found.

The code keeps the second one. We do not know whether the asteroid is fainter than predicted or our line misses it. The paper's other asteroid, 2025 FU24,
was not tried: its place is uncertain by tens of thousands of arcseconds.

**What this says about the page.** For an asteroid with a good orbit, where there is only one place to look, the idea works. For one with a bad orbit, we have
not shown that it works. And the ten are not any ten: it took 288 names to find them, because most have too few photos or are too faint.
