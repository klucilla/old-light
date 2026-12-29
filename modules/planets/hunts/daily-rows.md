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

Not run yet.

## Changes

**29 December 2026, after the measure on the old tables, before the first new day.** Three things.

1. A planet that rings in more than one check, or against two catalogs, is one lead. TOI-2374 rang twice for one cause. The other names are kept, so that they do not come back later.
2. The first text said 42 of 51 flags of 10 times or more. It is 42 of 50.
3. The answer key counts planets, and there are 111 of them in the 118 cells.
