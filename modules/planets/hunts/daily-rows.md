# Every day: the rows that are new or changed in three catalogs

Rule written on 29 December 2026, before the program ran on any new row. The commit that adds this file is the proof. Changes go in the last section, with the reason.

Every day a program reads the NASA Exoplanet Archive, Exoplanet.eu and the Open Exoplanet Catalogue, finds the rows that are new or changed, and puts them through the checks of [hunt 1](01-other-columns.md) and [hunt 2](02-density.md). Only code. What comes out is a **lead**, and nothing more: it is not a possible error until a person reads the paper.

## What the rule was made with

Only tables that were already open. The three files of 27 December 2026, and the 629 flags of hunt 1, which all have a verdict. From them we know that the size of the misfit tells a lot. Among flags of 10 times or more, 42 of 50 were possible errors. Among flags under 5 times, 41 of 548.

**What we had seen of the new rows before writing this:** the 21 corrections of Exoplanet.eu that are in our claims, the 118 cells of our own tables, and the first lines of the list of changes of 29 December, which are among those same corrections. No other changed row.

## What is a new or changed row

- The program keeps the numbers that the checks use, one line for each planet. **Changed** means that one of these numbers is not the same as in the last copy, appeared, or disappeared. Or that the planet is now marked in another way: it transits, it was imaged, it goes around two stars, the kind of its mass.
- 0.50 and 0.5 are the same number. A change only in the error bar, a name, a note, a date or the paper is not a change.
- **New** is a planet that the last copy did not have, by any of its names.
- A check counts only when one of its own numbers is new. An old number that never fitted is not news.

**The first day only keeps the copy.** The same is true for one catalog, if it answers for the first time later. The program also writes down which places would already ring on that day, so that they never come back as news. They are not counted as searched, and they are not leads.

## The checks

All the checks of hunts 1 and 2, with the same formulas, the same normal ranges, the same 3 sigma and the same things left out. The same pairs of catalogs, matched by name and place in the sky, with the same limits. A misfit by those rules is a **flag**. Hunt 1 had 629 flags, so a flag is not a lead.

## What is a lead

A flag that also has one of these four shapes. They are the kinds that were proved in a paper before.

| Shape | What it asks | Where |
| --- | --- | --- |
| `far` | the number is 9.7 times or more away from what its neighbours give, and 5 sigma or more | one row, hunts 1 and 2 |
| `neighbour` | the number, with 3 digits or more, is exactly the one of another planet of the same star in the same column. Or the temperature of the planet is within 3% of the one of its star | one row, hunts 1 and 2 |
| `digit` | the two catalogs have the same number, with 3 digits or more, except for one digit | two catalogs |
| `unit` | the ratio of the two catalogs is within 3% of 10, 100, 1000, 317.83 (Earths in a Jupiter mass) or 11.209 (Earths in a Jupiter size) | two catalogs |

`neighbour` looks at the period, the orbit, the size, the mass, the wobble and the ratio of sizes. It does not look at the inclination, the eccentricity or the density, because planets of one star may share them.

## What is not a lead

- **Mixed papers.** For a row of NASA the program asks NASA for the papers of that planet, one by one, as in hunt 1. If each paper agrees with itself, there is no lead.
- **Another paper.** If a paper in NASA's list gives, within 2%, the number of the other catalog, there is no lead. Between Exoplanet.eu and the Open Exoplanet Catalogue, both numbers have to be in a paper for this.
- **Swapped letters.** The number of the other catalog is, within 1%, the one of another planet of the same star.
- **What is already ours.** The cells of the tables `01-slips.csv` and `01-other-quantity.csv`, the energy of TOI-6478 b, the masses in `02-oec-labels.csv`, and the temperatures of NASA that come from ExoFOP. When one of our rows is corrected, the diary of the catalogs takes care of it.
- **What was already a lead.** The name of a lead is the catalog, the star and the check, so the same one cannot come back under another name. Planets of the same star with the same problem are one lead, and so is a planet that rings in more than one check on the same day.

More than 5 leads in one day means that something broke, here or in a catalog. The program stops with an error and does not keep the copy of that day.

## A catalog that does not answer

The other two go on. Its rows are not counted, its copy stays as it was, and the pairs with it are not made on that day. A file with less than 95% of the planets of the last copy counts as no answer. If the papers of a planet cannot be read at NASA, that planet waits: its row stays as it was in the copy, and it is looked at on the next day.

## False alarm, with the same cut

1. **Rows that changed in the last 90 days.** Exoplanet.eu says the day of the last change of each row, and NASA says the day when each paper came in. All these planets go through the rule as if they were new. The leads that are in our claims are taken out, and every other one counts as false until somebody proves it. This gives false leads a week.
2. **Rows that nobody touched.** 2,000 planets drawn at random from the ones with no change in those 90 days, the same way. This gives false leads for each 1,000 rows.
3. **The days that are kept.** From the copy of 27 December to the one of today, as the robot will do.
4. **By chance.** `digit` and `unit` with the numbers shuffled: each flagged pair gets the ratio of another pair, and `unit` is counted near 1.1, 1.2, 1/1.1 and 1/1.2 times each unit.

**The limit is one false lead a week.** If the sum of the three catalogs is above it, the cut gets tighter or the search is not turned on.

## The answer key

The 118 cells of our own claims, in the files of 27 December, with the list of what is ours turned off. How many ring again, by shape. And 500 quiet rows with a planted slip of each kind. The share that is caught says how blind the rule is.

## What this cannot see

- A slip smaller than 9.7 times that is not a digit, a unit or a neighbour. Most of the temperatures of ExoFOP are like that.
- A number with nothing beside it to compare.
- A slip that all the catalogs copied from the same paper, if the row still agrees with itself.
- The paper. The program does not read it. That is the work of the check that comes after.

## Results

Measured on 29 December 2026, twice, in separate runs that gave the same numbers: `uv run python -m planets.search_alarm`.

**About one false lead every one to three months. The limit is four a month.**

| Where | Rows | With something to compare | Ring |
| --- | --- | --- | --- |
| Changed in the last 90 days, NASA | 287 | 287 | 0 |
| Changed in the last 90 days, Exoplanet.eu | 718 | 611 | 1 |
| 2,000 with no change, drawn | 2,000 | 1,870 | 7 |
| All with no change | 19,545 | 18,413 | 21 |
| From 27 to 29 December, as the robot does it | 35 | 14 | 0 |

- **Counted directly:** one ring in 13 weeks, 0.3 a month. It is TOI-2374, a second entry of a planet, with numbers that do not fit. With only one case, the true rate could be as high as 1.6 a month (95%).
- **By volume:** 78 rows change in a week. With the 7 in 2,000 of the drawn rows, that is 0.27 a week, or 1.2 a month. The Open Exoplanet Catalogue does not say when a row changed, so it is not in the 78. None of its rows changed from 27 to 29 December. And 78 is the least it can be, because each row only says its last change. At the pace of the first two days, 35 rows, it is about 0.4 a week, still under the limit.
- **By chance:** `digit` has 11 pairs where shuffled numbers give 4.5. `unit` has 17 where ratios near other numbers give 4. So about four in ten of the `digit` pairs, and a quarter of the `unit` ones, are chance. A `digit` lead is the weakest one.

**These numbers are kinder than the truth may be.** The cut was chosen on the tables of 27 December, and the first four rows of the table are the same tables. Only the last row is data that nobody had looked at, and it is short. After four weeks of real days, count again.

The first real day: 35 rows of Exoplanet.eu had a new number, and none at NASA or at the Open Exoplanet Catalogue. 14 had something to compare. No lead.

**The answer key:** 45 of the 118 cells of our claims would be a lead: the check stands on that number, and no paper explains it.

| Kind | Rings |
| --- | --- |
| Swapped units: `eu-earth-masses`, `eu-gravity-units`, `eu-km-per-second` | 15 of 16 |
| The wobble of the star as an orbit: `eu-wobble-angle` | 16 of 18 |
| One digit or the point: `digits` | 4 of 7 |
| Earths in a column of Jupiters, and the heat of the star, at the Open Exoplanet Catalogue | 2 of 5 |
| Single cells | 2 of 7 |
| Numbers of another line or another thing: `other-line`, `eu-other-companion` | 3 of 28 |
| Radii of the Sun: `solar-radii` | 2 of 16 |
| Tables of papers: `paper-tables` | 1 of 7 |
| Old numbers, from before a correction | 0 of 14 |

**Planted slips, 500 of each kind in quiet rows:** Earths as Jupiters 69% in the mass and 89% in the size, km/s as m/s 88%, the point one place away 75%, one wrong digit in the period 73%, the heat of the star 79%, the number of the neighbour 46%.

So a quiet day does not say that the new rows are right. It says that they have no large slip of these kinds.

## Changes

**29 December 2026, after the measure on the old tables, before the first new day.** Three things.

1. A planet that rings in more than one check, or against two catalogs, is one lead. TOI-2374 rang twice for one cause. The other names are kept, so that they do not come back later.
2. The first text said 42 of 51 flags of 10 times or more. It is 42 of 50.
3. The answer key counted planets, 111 of them in the 118 cells. The next change puts it back.

**29 December 2026, after the first real day.** Two repairs in the program. The cut is the same.

1. Three planets with no number at all counted as new every day. The first run said 39 rows, and it was 35. No lead changed.
2. The robot only takes `https` addresses, and Exoplanet.eu writes some of its links with `http`. One of those would have thrown away the search of the whole day.

**29 December 2026, before the first day of the robot.** The cut is the same.

1. The answer key counts cells again, and only when the lead stands on that number and no paper explains it. Before, any lead of the same planet was enough. It is still 45, now of 118.
2. If more than 20 places ring in one day, the program stops before it asks NASA for any paper. In 90 days of changed rows there were 2. Each paper is asked for once, with a pause, and after one question without an answer it asks no more on that day.

**29 December 2026, the second measure when a site is down.** The cut is the same. NASA took the calls and did not answer, and two leads of Exoplanet.eu alone took 276 and 280 seconds to measure again, because the program asked for the three catalogs. With the change, and NASA still silent, they took 58 and 85 seconds, and a lead between the two other catalogs took 177.

1. The second measure now asks only for the catalogs that the lead comes from, always anew. The checks inside a catalog use nothing else. In the tables of 27 December, the 79 places that ring came out the same.
2. A lead between Exoplanet.eu and the Open Exoplanet Catalogue also asks NASA, whose papers may explain it, for 2 minutes at most. Without an answer it goes on, as the search of the day does.
3. If a catalog of the lead itself does not answer within 5 minutes, there is no second measure, and the reason names that catalog. It never uses the copy of the day before.

Not known: why Exoplanet.eu did not answer two runs on GitHub on that day, at 18:11 UTC. The program of that hour did not keep the reason.

## For whoever runs it

- After a day with too many leads the copy stays as it was, so the same error comes back every day until a person looks.
- NASA does not say, in this table, which paper a distance came from. A lead about a distance has the page of the planet and no paper.
