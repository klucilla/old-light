# Hunt 1: the other columns, and two more catalogs

Written on 27 December 2026, before downloading any of the data below. The commit that adds this file is the proof. Changes go in the last section, with the reason.

**Question.** In which planets does a listed temperature, size, mass or distance not fit the numbers next to it? And where do three public catalogs tell different stories about the same planet?

## Data

| Catalog | What | Licence |
| --- | --- | --- |
| NASA Exoplanet Archive | `pscomppars` (one row per planet, mixed sources) and `ps` (one row per planet and paper) | public, with the credit line in the README |
| [Exoplanet.eu](https://exoplanet.eu/catalog/) | the whole table, as CSV | [CC BY 4.0](https://exoplanet.eu/catalog_new/legal_notice/), read on 27 December 2026 |
| [Open Exoplanet Catalogue](https://github.com/OpenExoplanetCatalogue/open_exoplanet_catalogue) (OEC) | `systems.xml.gz` | [MIT](https://github.com/OpenExoplanetCatalogue/open_exoplanet_catalogue#readme), read on 27 December 2026 |

## Already seen, so not blind

From the first scene. These can go in the parade but do not count as finds of this hunt.

- NASA, transiting planets: energy against temperature, energy against the star, transit depth against the two sizes (82 of 4,614 more than 2x off), and temperature against the star for the rows flagged by the energy.
- OEC: orbit against Kepler's third law (12 of 2,519 more than 2x off, HD 39392 b the worst).
- TOI-6478 b, TOI-178 f, TOI-1136 d and TOI-4600 c, in every column.

Transit depth is left out for that reason. The size check uses the radius ratio, which we never looked at.

## Half and half

Planets are split in two by the SHA-256 of the name of the star, so a whole system falls on one side. Half A is opened first, to find bugs in the program and traps in the rule. If the rule has to change, the change is written below and committed. Half B is opened once, after that. The numbers of the two halves are reported apart.

## The checks inside one catalog

Each check compares a listed value with the value that its neighbours give. `r` = listed / expected. The normal range comes from physics and from how far two honest papers usually are, not from the data.

| Check | Listed | Expected | Normal `r` | NASA | EU | OEC |
| --- | --- | --- | --- | --- | --- | --- |
| `temperature` | equilibrium temperature | star temperature x sqrt(star radius / 2a), `a` from Kepler | 0.7 to 1.4 | yes | yes | yes |
| `size` | planet radius | radius ratio x star radius | 0.8 to 1.25 | yes | | |
| `size-units` | radius in Earths | radius in Jupiters x 11.209 | 0.97 to 1.03 | yes | | |
| `mass-units` | mass in Earths | mass in Jupiters x 317.83 | 0.97 to 1.03 | yes | | |
| `mass` | mass, or mass x sin i | from the star's wobble K, period, star mass, eccentricity | 0.67 to 1.5 | yes | yes | |
| `density` | density | mass / radius cubed | 0.5 to 2 | yes | | |
| `gravity` | planet log g | mass / radius squared | 0.5 to 2 | | yes | |
| `orbit` | size of the orbit | Kepler's third law | 0.8 to 1.25 | yes | yes | seen |
| `orbit-in-stars` | a / star radius | Kepler's third law / star radius | 0.67 to 1.5 | yes | | |
| `distance` | distance to the star system | 1000 / parallax | 0.8 to 1.25 | yes | | |
| `angle` | angular distance | orbit / distance to the star system | 0.8 to 1.25 | | yes | |

Left out: upper and lower limits; planets around two stars (`cb_flag`); eccentricity above 0.5 in `temperature`; directly imaged planets in `temperature`, because they glow on their own; masses that come from a mass-radius relation; true masses with no inclination in `mass`, unless the planet transits; parallaxes smaller than 5 times their error in `distance`.

## The same planet in two catalogs

Match by name or by any alternate name, letter included, **and** by position in the sky, within 2 arcminutes. A name that matches with a position that does not is counted as "not matched", never as a disagreement.

Compared: period (1.05x), orbit (1.25x), radius (1.25x), mass with mass or minimum mass with minimum mass (1.5x), equilibrium temperature (1.4x), distance to the star (1.25x).

The catalogs are not independent. OEC imports from NASA since 2020 and its planet files stopped in October 2023. So each disagreement gets a label:

- **another paper**: the odd value is within 2% of a value that some paper in NASA's `ps` gives. An old or a different result, not an error.
- **unexplained**: no paper in `ps` gives it.

## When is it a flag

1. `r` is outside the normal range, **and**
2. `ln r` is more than 3 times the published errors of all the values together. For each value we use the larger of its two errors. A value with no published error gets the median relative error of its column, and the row is marked.

## When is it a possible error

A flag alone is not a find. In NASA's table it can be two papers that disagree. For every flag we recompute the check with the numbers of one paper at a time, from `ps`, and label it:

- **mixed**: each paper agrees with itself, only the mix fails. Counted, not a find.
- **one paper**: the numbers of a single paper fail among themselves.
- **cannot tell**: no paper has all the values.

Then we read the source for the 10 largest flags of each check in each catalog, and for every group of 5 or more flags that share a source. It is a **possible error** only if the source gives another number, or if one paper contradicts itself and no definition explains it (one-sided heat, a different radius, an eccentric orbit, sin i).

**The unit is the cause.** Ten rows with the same cause are one find.

## Is it already known

In this order: the notes and known issues of each catalog, Pagés Navarrete 2026, an erratum of the paper, and ADS with the name of the planet. Known: "already known". Nowhere: `claims/`.

## False alarm

1. **Only the errors.** Make every check true, move each value at random inside its published error, and count the flags. Also with the range alone, without the 3 sigma.
2. **One paper against itself.** The share of flags in `ps`, where all values of a row come from one paper. It should be lower than in the mixed table.
3. **Planted mistakes.** 500 rows with one value multiplied by 3, 10, 1/3 or 1/10. The share that is caught says how blind the check is.

The answer key in `tests/` keeps passing.

## The scoreboard

- **Searched:** different planets with at least one check, in any of the three catalogs.
- **Candidates:** causes that are a possible error and that we did not find in any list.
- **Confirmed by other people:** 0 until somebody outside says so.

Nothing found also goes to the scoreboard.

## Changes

**Before any download, 27 December 2026.** Three details that the program needed: Exoplanet.eu and OEC count only planets that they list as confirmed, `density` needs a true mass and not a minimum mass, and a value with no error in a planet that only Exoplanet.eu gives (`angle`) uses the errors of the other values alone.

**After half A, before half B, 27 December 2026.** Half B is still closed. What half A taught us:

1. **`b` is not `B`.** The program matched the planet HD 3651 b with the brown dwarf HD 3651 B, and GJ 229 the same way. The last letter of a name now keeps its case. This was our mistake, not the catalogs'.
2. **Planets that glow on their own.** Exoplanet.eu lists measured temperatures of young or heavy objects in the same column. `temperature`, and the temperature between catalogs, now need a planet that transits.
3. **The errors were too small on one side.** An error of 60% moves the logarithm more downward than upward. Sigma now takes the larger side. Before this, errors alone would have made more flags than we saw in `density` and `mass`.
4. **Rounding.** A paper that says 0.007 Jupiters and 2.1 Earths does not contradict itself. `size-units` and `mass-units` now accept half a unit in the last digit.
5. **Old distances.** Before Gaia, honest distances to faint stars were off by up to 2x, and `ps` cannot say who is right because its distance does not come from the paper. Between catalogs, the distance now needs 2x.
6. **Slips with a signature.** A ratio within 3% of 1000, 100, 10, 317.83 (Earth masses in Jupiter), 11.209 (Earth sizes in Jupiter), 3.2616 (light years in a parsec) or 2 is labelled as a likely slip, in the checks where a single value explains it. To know how many land there by chance, we count the same flags around neighbours of those numbers (x1.1, x1.2, /1.1, /1.2).
7. **Swapped letters.** When two catalogs give different periods, we look for the same period (within 1%) in another planet of the same star.
8. **Who is the odd one.** When a planet is in all three catalogs and two agree within the cut, the third is marked.

The flags of half A are recounted with this rule and stay apart from half B.

## Results so far, 27 December 2026

[Hunt 2](02-density.md) adds 426 planets to the 8,200 below. The scoreboard of the page shows the sum, 8,626.

Half B was opened once, with the final rule. Counted over both halves: 56924 checks 8200 planets 629 flags. The tables are `01-half-a.csv.gz`, `01-half-b.csv.gz` and the two `-two-catalogs` files.

Flags against what the published errors alone would give (half A + half B):

| Check | Checked | Flags | Errors alone |
| --- | --- | --- | --- |
| NASA distance | 6,035 | 15 + 14 | 0.3 + 0.4 |
| NASA orbit | 5,591 | 13 + 8 | 2.6 + 3.4 |
| NASA orbit-in-stars | 4,633 | 114 + 129 | 22 + 20 |
| NASA temperature | 4,613 | 20 + 22 | 11 + 10 |
| NASA size | 4,664 | 14 + 11 | 12 + 11 |
| NASA mass | 2,421 | 7 + 3 | 6.8 + 6.1 |
| NASA density | 2,267 | 1 + 2 | 8.2 + 9.1 |
| Exoplanet.eu mass | 2,489 | 30 + 24 | 7.0 + 7.2 |
| Exoplanet.eu orbit | 4,786 | 32 + 18 | 3.6 + 3.2 |
| Exoplanet.eu angle | 767 | 43 + 26 | 0.8 + 1.0 |
| Exoplanet.eu temperature | 2,227 | 19 + 14 | 1.4 + 1.4 |
| Exoplanet.eu gravity | 207 | 2 + 5 | 2.2 + 2.5 |
| OEC orbit (seen before) | 2,428 | 17 + 13 | 1.3 + 1.4 |
| OEC temperature | 1,148 | 3 + 5 | 0.8 + 0.9 |

**NASA's size, mass and density columns show nothing beyond their own errors.** That is a result too. A single row there can still be wrong.

**Nine possible errors** from this hunt, each one a cause and not a planet, each one in `claims/`. Every source was read in the paper itself, still on 27 December 2026. `uv run python -m planets.slips` prints the rows beside the papers.

| Claim | Where | What seems to have happened | Rows read |
| --- | --- | --- | --- |
| [planets-eu-earth-masses](../../../claims/planets-eu-earth-masses.yaml) | Exoplanet.eu | Earth masses in a column of Jupiter masses, and once the opposite | 5 |
| [planets-eu-km-per-second](../../../claims/planets-eu-km-per-second.yaml) | Exoplanet.eu | km/s in a column of m/s | 9 |
| [planets-oec-earth-units](../../../claims/planets-oec-earth-units.yaml) | Open Exoplanet Catalogue | Earth sizes in a column of Jupiters | 3 |
| [planets-oec-star-temperature](../../../claims/planets-oec-star-temperature.yaml) | Open Exoplanet Catalogue | The star's temperature given to the planet | 2 |
| [planets-eu-wobble-angle](../../../claims/planets-eu-wobble-angle.yaml) | Exoplanet.eu | The wobble of the star in place of the distance between star and companion | 17 |
| [planets-eu-gravity-units](../../../claims/planets-eu-gravity-units.yaml) | Exoplanet.eu | Gravity in m/s2 in a column of logarithms | 2 |
| [planets-solar-radii](../../../claims/planets-solar-radii.yaml) | NASA, Exoplanet.eu and one paper | Orbits in radii of the Sun in a column of star radii | 16 |
| [planets-single-cells](../../../claims/planets-single-cells.yaml) | Exoplanet.eu and Open Exoplanet Catalogue | Single numbers that are not the ones in the paper | 7 |
| [planets-paper-tables](../../../claims/planets-paper-tables.yaml) | five papers, copied by the three catalogs | One number that does not fit the rest of its own table | 7 |

The last two may be eleven separate slips. Two of the seven single numbers came later, from rows seen before [hunt 2](02-density.md). A third, the mass of TOI-2374 b, was flagged by this hunt with a ratio of 6.15 and was only read on 27 December 2026. We count them as two, to be careful. The rows of the first four and of `planets-single-cells` are in `01-slips.csv`, the others in `01-other-quantity.csv`.

**Two more did not come out of the rule.** They showed up while the papers were being checked again, so they count as possible errors of the module and not of this hunt.

| Claim | Where | What seems to have happened | Rows read |
| --- | --- | --- | --- |
| [planets-eu-other-companion](../../../claims/planets-eu-other-companion.yaml) | Exoplanet.eu | The mass of another companion, farther out, given to a small planet | 4 |
| [planets-oec-old-radii](../../../claims/planets-oec-old-radii.yaml) | Open Exoplanet Catalogue | Sizes from before the erratum of the paper | 3 |

### The 10 largest flags of each check

133 flags, all with a verdict in `01-sources.csv`:

| Verdict | Flags |
| --- | --- |
| Possible error | 35 |
| Mixed papers, each one agrees with itself | 36 |
| Explained by a definition, a limit, rounding or another object, or seen before the rule | 30 |
| Already known | 18 |
| Source of the number not found | 14 |
| Not read | 0 |

"Mixed" comes from the program, from the page of the catalog, or from both. The other verdicts come from the source.

### The other 495 flags

Looked at on 28 December 2026. Three flags are repeated, so `01-sources-rest.csv` has 492 rows:

| Verdict | Flags | In an older claim | From a paper | From the rows of the catalogs | Read because of the draw | From the numbers alone |
| --- | --- | --- | --- | --- | --- | --- |
| Possible error | 52 | 25 | 26 | 1 | 0 | 0 |
| Mixed papers | 224 | 0 | 13 | 16 | 25 | 170 |
| Explained | 153 | 0 | 50 | 11 | 6 | 86 |
| Already known | 28 | 0 | 1 | 12 | 1 | 14 |
| Source of the number not found | 34 | 0 | 25 | 9 | 0 | 0 |
| Not read | 1 | 0 | 0 | 0 | 0 | 0 |

**Most of these were not read in a paper.** The last column is a program, `planets/verdicts.py`. It says "mixed" when the row joins numbers of different papers, or when an angle fits an older orbit or an older distance of the planet. It says "explained" when the Kepler table fits the orbit apart from the star. A slip could still hide there. The column `read` of each row says where its verdict came from.

**We tested that column with a draw.** 30 of its 302 rows were read in the sources, and [no slip was hidden](01-sample.md). With 30 rows, up to 11.6% could still be. The draw did find five distances with the wrong cause written beside them, and they are corrected.

**Flags that look like a digit, a decimal point or a unit came first.** 66 of the 629 have that look, and 12 were in the first pass. Of the other 54, 17 were settled with a paper, a claim or the catalogs, and 37 with the numbers alone. All the 37 are orbits in star radii, or distances, at NASA.

**One rule for "possible error".** The paper has to show which number of the row is wrong, and we have to know what the listed number is: another quantity, another planet, a digit or a decimal point. When the paper shows another number and we do not know where the listed one came from, it is "source not found". That is the case of PPL 15 b, 2MASS J1839+4424 b, upsilon Andromedae d, HIP 12961 b, HAT-P-34 b and the star of HD 41004 Bb.

**19 planets with a new possible error**, read again on 28 December 2026 and now in three claims:

- [planets-digits](../../../claims/planets-digits.yaml): six planets with one wrong digit or with the decimal point in the wrong place. Seven after the last 61 rows.
- [planets-other-line](../../../claims/planets-other-line.yaml): 12 planets with a number of another planet or of another quantity. 17 after the last 61 rows, and 19 with two found by hand on 28 December 2026.
- [planets-eu-wobble-angle](../../../claims/planets-eu-wobble-angle.yaml) grew from 17 to 18 rows, with LHS 1610 b.

Kepler-538 b is one more flag, and it is in [hunt 3](03-errata.md).

- **Two left the list.** WASP-3 Ab (2850 K) and HAT-P-26 b (590 K) have in Exoplanet.eu a number that is in the paper. One is the temperature of the light that arrives, and the other was read in the air of the planet. The [readme](https://exoplanet.eu/readme/) of the catalog describes the column as the temperature that the authors calculate from a model, so both may be there on purpose.
- **A proof that does not need the paper.** For 18 of the 19 planets, other numbers of the same row already show that something is wrong. The sums are in `tests/test_slips.py`. The other one is HD 89839 b. In many rows the error bar is a proof too: it is the one of the paper, beside another value.
- **A digit or a decimal point:** BEBOP-3 (AB)b has a period of 347 days, and the paper has 547. WASP-91 b has 1.798581, and the paper has 2.798581. HD 134113 b has an eccentricity of 0.0891, and the paper has 0.891. SCR J1214-2345 b has an orbit of 370 au, and the 3.5 arcseconds of the paper give about 37.
- **HD 164922 d is not only a slip of the catalog.** A table of [Rosenthal et al. 2021](https://arxiv.org/abs/2105.11583) prints the numbers of planet e with the letter d. Another table of the same paper has them with the letter e.
- **Still there on 28 December 2026:** all the rows, in the three catalogs. They were read twice from the disk, and once more in the copy that the catalog diary made that day.
- **Errata:** Crossref has none for the papers that we could look up.
- **Did somebody see it before?** We asked ADS about each planet, together with the names of the catalogs, on 28 December 2026. Only the titles were read, and at most the first 12 answers of each. Eleven of those papers use the catalogs, and we searched their text for words like "wrong" and "typo" next to our planets. Nothing. The list of errors in papers of NASA and the proposals of the Open Exoplanet Catalogue have nothing either. The Issues of that catalogue are turned off. Somebody may have told the catalogs in private.

### The last 61 rows

Read later on 28 December 2026. One is still closed: FN Lyr b, in a journal that is not free. Twelve are temperatures from ExoFOP, a cause that we had already found, and in all twelve the energy in the same row of ExoFOP is off by more than 2 times too. Seven are possible errors, and an eighth came from reading the page of another pulsar again:

| Planet | Listed | What the source says |
| --- | --- | --- |
| HD 167665 b, Exoplanet.eu | 20.5 Jupiters, 2.929 au and three more | the numbers of HD 168443 c. The right line has 61.29 Jupiters and 5.604 au |
| UScoCTIO 66 b, Exoplanet.eu | orbit of 31.7 au | 31.7 is the direction on the sky, in degrees. The orbit is 10.19 au |
| [DRS2009] 1996 b, Exoplanet.eu | orbit of 232.5 au | made with an angle of 0.77 arcseconds, and the paper gives this star 0.22 |
| PSR J1810+1744 b, Exoplanet.eu | period of 1.7 hours | the pulsar spins in 1.7 thousandths of a second. The orbit takes 3.5561 hours |
| Kepler-808 b, Exoplanet.eu | orbit of 0.0166 au | 0.0116 au |
| KIC 9451096 b, Exoplanet.eu | speed of 167 m/s | 167 km/s, and it is the speed of the small body itself. Its stars should have about 1.6 km/s |
| TOI-4427 b, NASA | size ratio of 0.1073 | the paper prints it, equal to the planet in the next column. The rest of its column gives 0.136 |
| PSR B1802-07 b, Exoplanet.eu | period of 0.071 days | the paper repeats the name of the line above. The numbers are of J1807-2459A, which the catalog also lists |

- **Read twice.** Each number was read in the text of the paper and again in another copy: the LaTeX source of the paper, or the page of the journal downloaded a second time. Exoplanet.eu was downloaded again for the second reading, and NASA was asked again.
- **A proof that does not need the paper.** HD 167665 b joins two sources in one row. The smallest mass and the speed are of the right star, and that is why the smallest mass is above the mass.
- **Did somebody see it before?** ADS by the name of each object, the list of errors in papers of NASA, the errata in Crossref, and the text of the later papers that we could open. Nothing. Laycock et al. 2025 ([review of the planets of pulsars](https://doi.org/10.3847/1538-4357/adb1a8)) counts the rows of Exoplanet.eu and mentions neither of the two pulsars above.
- **12 new "source not found".** Among them TOI-2048 b, with 0.19 au in two catalogs, where the paper only prints 32.9 radii of the star, about 0.12 au.

### Corrected by the catalog after our notice

Exoplanet.eu was read again on 28 December 2026, at 20:44 and 20:45 (UTC), and compared with the copy of 01:06 in the branch `catalogs` (commit b6ae619). The two downloads are equal. Each row of our tables was compared one by one.

| Claim | Rows | What the catalog has now |
| --- | --- | --- |
| [planets-eu-wobble-angle](../../../claims/planets-eu-wobble-angle.yaml) | 17 of 18 corrected | The wobble is gone from the column of the 17 rows that were sent. LHS 1610 b was not sent |
| [planets-single-cells](../../../claims/planets-single-cells.yaml) | 4 of 7 corrected | TOI-2379 b 1002.5 m/s, TOI-402 Ab 1006 K, HIP 41378 b 0.232 and V1298 Tau c 0.4505 Jupiter radii |
| [planets-solar-radii](../../../claims/planets-solar-radii.yaml) | cause confirmed, 0 corrected | The page of each of the seven K2 planets has a note with the cause and the right orbit. The column has the old numbers |
| [planets-eu-gravity-units](../../../claims/planets-eu-gravity-units.yaml) | 0 of 2 | TIC 65910228 b went from 95.0 to 95.1, still in m/s2. TOI-1422 b is the same |
| Earth masses, km/s, other companion | 0 of 18 | The same numbers |

- **The entry TOI-2374 with no letter,** which joined two objects, was removed. It was a doubt in our message and is in no claim.
- **One row changed to another wrong number.** The k of TOI-2374 Bb went from 29.6 to 112.9 m/s, which is the value of TOI-677 b. TOI-677 b still has 0.2, and the mass of TOI-2374 Bb still is 1.194.
- **HD 99706 c has the period of its neighbor in the table.** The catalog lists 1123 days. In Table 5 of [Bryan et al. 2016](https://arxiv.org/abs/1601.07595) that is HD 102329 c, in the next line, and HD 99706 c has 1278 +151 -198. The errors in the catalog are 151 and 198. NASA has 1278. The errors of k in the same row are 29 and 25 m/s, and the paper has 2.9 and 2.5.
- **These last two did not come out of the rule.** The owner of the project found them. With a ratio of 1.14, the period of HD 99706 c is also closer to the right one than any other row of the table. Both are in [planets-other-line](../../../claims/planets-other-line.yaml).
- **Did somebody see them before?** ADS has 6 papers since 2016 with the name HD 99706, and none with TOI-2374 and 112.9 together. NASA's list of errors in papers has neither. [Luhn et al. 2020](https://arxiv.org/abs/2004.13734) say that more data do not fit the two planets of Bryan et al., and do not mention the catalog. The two papers of Teng et al. (2022 and 2023) were not opened.
- **HD 118203 c changed on the same day.** It is in none of our tables or messages, so it does not count.

The dates show that the corrections came after our notice. The pages that we read do not mention this project.

### An old distance at NASA

**Gl 725 B, one of the nearest stars with a planet.** NASA lists 6.84 parsecs, and the star is at 3.52. We had called this row "already known", like the other distances of the TESS Input Catalog (TIC). It is not the same case: today the TIC has 3.52. On 28 December 2026 we looked for the origin.

- **Where 6.84 came from.** Versions 7 (2018), 8 (2019) and 8.1 of the TIC list 6.8423567 for this star, TIC 392572237, with no parallax. Versions 8 and 8.1 have the star twice, and the second entry, from Gaia, has 3.52247. After that the authors joined the pairs of this kind ([Paegert et al. 2021](https://arxiv.org/abs/2108.04778), section 3.1.2), and now the first entry has 3.52247 too. NASA keeps the number from before.
- **Proofs that do not need the TIC.** The parallax in the same row gives 3.51. The other star of the pair is on the same page at 3.5214. [The paper of the planet](https://arxiv.org/abs/2601.22815) says 3.5231. Gaia DR2 and DR3 give 3.52.
- **Who noticed.** The authors of the TIC corrected their own catalog, and the credit for that is theirs. The page of the star at NASA has no warning, unlike the one of GJ 411. The list of errors in papers and ADS have nothing. So the possible error is only the copy at NASA: [planets-nasa-old-distance](../../../claims/planets-nasa-old-distance.yaml).
- **Other rows of NASA:** compared later the same day in [hunt 4](04-old-distances.md). Two more stars, Kepler-633 and Kepler-636.
- **Not known:** how the TIC got 6.84 in 2018. The other 17 stars of the group have today the same distance in both.

### Already known

**Distances from the TESS Input Catalog (TIC) v8.** 23 planets of 17 stars. Our first text said 29 planets of 22 stars. The [draw](01-sample.md) showed that the distances of Kepler-345, Kepler-1512, Kepler-756 and TCP J05074264+2447555 come from other papers, so they went to "mixed". For GJ 411 (Lalande 21185) NASA lists 5.68 parsecs next to a parallax that gives 2.55. MAST has the same pair in the TIC itself, so the slip is there and not at NASA. [NASA's page](https://exoplanetarchive.ipac.caltech.edu/overview/GJ-411) warns that the TIC distance may be missing or incorrect. GJ 273 (Luyten's star), 5.92 against 3.80, has the same cause and no warning on its page. We count it as the same known problem and not as a find. Gl 725 B was in this group too, and left it on 28 December 2026: see [its own case](#an-old-distance-at-nasa). For Kepler-1640, HATS-12 and WASP-103 the TIC has a distance and no parallax.

**Bryan et al. 2016, Table 5.** NASA and Exoplanet.eu list 5.69 Jupiters for HD 99706 c. The wobble, the period and the star in the same table give 0.96, with the period of 1278 days and the eccentricity of 0.411. (This text said 0.97 until 28 December 2026.) [Trifonov et al. 2022](https://arxiv.org/abs/2206.03899), in their note 4, suspect a typo in the mass of HD 33142 c, in the same table, or in the mass of its star. They do not explain it. Nobody that we found names HD 99706 c, but the doubt about the table is known, so the mass is not a find. The period of the same planet in Exoplanet.eu is another matter: see [what changed on 28 December](#corrected-by-the-catalog-after-our-notice). The [Gaia paper of December 2026](https://arxiv.org/abs/2612.15775) notes that the wobble it saw for HD 99706 c is over 4 times smaller than expected, which would fit a mass that is too high.

**HD 110113 b.** The Open Exoplanet Catalogue lists 4.55 Jupiters, and the paper has 4.55 Earths. The GitHub user hirokisnd noticed it first and [proposed the correction](https://github.com/OpenExoplanetCatalogue/open_exoplanet_catalogue/commit/8e4d24c145e1fc5c21c385065b7c9beac4e5e2c8) on 24 December 2026. We had counted it as ours and took it out.

**HD 39392 b.** The same person, in the same proposal, corrects its orbit from 0.11 to 1.08 au. We had seen it too, before the rule, and never counted it. The proposal touches 11 systems, and none of the others is in our claims.

**Seen before the rule.** In the Open Exoplanet Catalogue, the orbits of Kepler-445 b, c, d and Kepler-446 b, c, d are the a/R* of [Muirhead et al. 2015](https://arxiv.org/abs/1501.01305) turned into au without the size of the star. The cause is clear, but this check was not blind, so it does not count.

### What was not read

- **Errata were not checked in the first pass,** although the rule asked for them. That is how the old size of TOI-2076 c got into our table. Checked on 27 December 2026 for all the papers behind the claims, in Crossref (`updated-by`, and then by title, because it does not always link an erratum) and against NASA's copy of the same papers (`ps`). Two have corrections that matter to look at: Hedges et al. 2021, with [new sizes](https://doi.org/10.3847/1538-3881/ac4477), and Cañas et al. 2023, where the [correction](https://doi.org/10.3847/1538-4365/acfb7e) touches other stars. Not in Crossref, or too new to have an erratum: Bell et al. 2024, Kalinowski et al. 2026, Barbato et al. 2026, Marcussen et al. 2026, Thomas et al. 2026 and Pagés Navarrete 2026.
- **The proposals on GitHub were not checked either.** Now all 713 of the Open Exoplanet Catalogue were searched by file. Only HD 110113 and HD 39392 were there.
- **What the checks could not see.** `mass` needs the mass of the star, and Exoplanet.eu has none for Gaia-15 B b. K2-123 b, K2-153 b, K2-174 b, K2-321 b and K2-166 c have no wobble, and `density` ran only at NASA. [Hunt 2](02-density.md) runs the density in the other two catalogs.
- **K2-166 c, 6.0 Jupiters in Exoplanet.eu.** The page cites a [paper about a brown dwarf](https://arxiv.org/abs/2405.10841) that does not mention the planet. K2166 is there a setting of the instrument. The source of the number was not found, so it is in no claim.
- **14 of the 133 flags have a source that we did not find**, most of them pulsars in Exoplanet.eu. GJ 504 b is now one of them, and PSR B1802-07 b and TOI-2274 b left the list. They are named in `01-sources.csv`.
- **Flags after the 10th of each check** were read only when they share the cause of a claim. That is how the mass of TOI-2374 b (1.194 in place of 0.194) was missed. It is now row 134 of `01-sources.csv`. The other flags are in the next section.
- **Groups of 5 or more flags that share a source:** ExoFOP temperatures and TIC distances have a known cause. The shapes of shadows in the Kepler candidate tables were not read one by one.
- **Swapped letters between catalogs:** HD 148164, TOI-1346, K2-352, K2-381, K2-368, GJ 3138, HD 93385, HD 160691. May be two naming habits, not mistakes.
- **TOI-2374 in Exoplanet.eu** joins two objects in one entry: the planet TOI-2374 b and the variable star SBSS 1108+574. Not counted, but it is in the message.

### Is it known?

Searched on 27 December 2026, with the `ads-search` workflow, by the names of the planets, of the catalogs and of the TIC. None of the papers that we opened reports these rows or these slips, except the typo of Bryan et al. above.

- The 56 results of the broad query, left closed in the first pass: the full text of 48 searched, and only the title of the other 8 seen, about instruments, disks and other subjects.
- The two Exo-MerCat papers (Alei et al. [2020](https://arxiv.org/abs/2002.01834) and [2025](https://arxiv.org/abs/2502.08473)), which merge these same catalogs, and their public list of replacements. Also [Bashi et al. 2018](https://arxiv.org/abs/1808.10236), which compares catalogs.
- For the new claims, nine later papers about the same planets, searched for words such as "typo" and "discrepancy".

- [NASA's list of errors in papers](https://exoplanetarchive.ipac.caltech.edu/docs/lit_discrepancies.html), last updated on 15 July 2026: of our planets, only TOI-677 is there, for its coordinates in another paper. Since August 2026 the notes are on the page of each system, and we did not open those.

One limit: a private message to a catalog would not show.
