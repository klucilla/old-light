# Hunt 3: errata that did not reach the catalogs

Rule written on 27 December 2026, before the count and before the comparison. The program is `planets/errata.py` and its answer key is `tests/test_errata.py`.

## The question

A paper gives a number. Later the authors publish an erratum with another number. Do the catalogs still show the first one?

The idea came from one case. The erratum of [Hedges et al. 2021](https://doi.org/10.3847/1538-3881/ac06cd) changed the sizes of TOI-2076 and TOI-1807, and the Open Exoplanet Catalogue still has the old ones.

## Part 1: how many papers have an erratum

**Where.** Every paper that the `ps` table of NASA cites for a planet, in the file of 27 December 2026: 2,760. Two more links in that table are not papers: the page with the tables of the Kepler team, and ExoFOP.

**How a paper is found.** NASA gives the bibcode and not the DOI. We ask Crossref for the first author, the journal and the year, and keep the record with the same volume and the same first page. If there is none, or two with different titles, the paper is "not checked".

**How an erratum is found.** In three ways, because the first one is weak:

1. **The link of the publisher:** `updated-by` in the record of the paper, or `update-to` in the record of the erratum.
2. **The title:** we ask for all the notices of each journal (erratum, corrigendum, correction, addendum, retraction) and look for the ones that carry the title of the paper and share one of its first three authors. Or that carry its year, volume and page.
3. **The DOI:** Astronomy & Astrophysics gives a corrigendum the DOI of the paper with an "e" at the end.

The link is weak because most journals do not make it. Astronomy & Astrophysics has 1 and MNRAS has 4, and these two journals have 1,178 of the papers. So a count with the link alone would be far too low there.

**What we will say.** Three groups, always the three together: with a notice, no notice found, and not checked. A paper goes to "not checked" when it has no DOI in Crossref, when we do not find it or when Crossref does not answer. It never goes to "no notice found".

The number is "at least". It is given by way, and given again after part 2, without the notices that the reader finds tied to the wrong paper.

**How good our own ways are.** We look at the papers that have the link of the publisher and count how many the title, the place or the DOI find too. The share is given for each journal, because each one writes its notices in its own style. With fewer than 10 linked papers it is "not measured", and that will be the case of Astronomy & Astrophysics and MNRAS.

**What we asked Crossref before this rule:** how many notices each of ten journals has, with the link and by title. The records of Hedges et al. 2021 and Fortney et al. 2007, with their errata. 23 papers drawn by lot or by hand to test the search, without asking for their errata. The four links of Nature and three more papers to test the program, whose records came with the field for errata and we did not print it. And the titles of three corrigenda of Astronomy & Astrophysics, to see how it numbers them.

## Part 2: which numbers changed

It starts only after the number of part 1 is written here and committed.

- We read every erratum, in the page of the journal or on arXiv, and note each number of a planet that changed: mass, size, period, distance to the star, eccentricity, inclination, temperature, density. The old and the new number go to a table, with where we read them.
- If there are more than 60 to read, the order is the one of the sha256 of the bibcode, so that we do not choose. The ones left over are "not read".
- An erratum that we cannot open is "not read". One that changes no number of a planet is "no number changed".
- An abstract is not enough to say that nothing changed.

## Part 3: the comparison

The rows go to a table with the same columns as `01-slips.csv`, plus the number of the erratum. In the same files of 27 December 2026 for NASA, Exoplanet.eu and the Open Exoplanet Catalogue.

**The old number is still there** when all of these are true:

1. The value in the catalog is equal to the old number, rounded to the digits of whichever has fewer. Jupiter and Earth units are converted before, and then 1% of difference is allowed.
2. It is not equal to the new number by the same test.
3. At NASA, the row cites this paper. The other two catalogs do not say which paper each number comes from. There, no other paper in the `ps` table may give the same number for that planet.
4. The planet is the same by name, with the names of the three catalogs joined as in hunt 1.

**It counts as a find** if all the four are true and the new number is outside the error that the catalog shows, or differs from the old one by more than 5%. Smaller changes go to the table as "old, small change" and not to `claims/`. All the finds of one catalog are one claim, because the cause is the same.

**It does not count:**

- **What we had seen before:** the sizes of TOI-2076 b, c and d and of TOI-1807 b, which are in `planets-oec-old-radii` and `01-sources.csv`. The program must find them again. That is the answer key.
- **A row that the catalog changed to a newer paper.** Then nobody needs the erratum.
- **An erratum published after 27 October 2026.** The catalogs did not have two months yet. It goes to the table as "too recent".
- **What somebody has already noticed:** the list of errors in papers of NASA, the proposals of the Open Exoplanet Catalogue on GitHub, and ADS. It goes to the table as "already known", with credit.

## False alarm

- **Shuffled:** each pair of old and new numbers is given to another planet of the list, 1,000 times. How many times does the catalog have the old number of a planet that is not that one?
- **The other way around:** how many rows have the new number? If almost none has the old or the new, the comparison is not seeing the catalogs.
- **A notice tied to the wrong paper:** the reader confirms the paper in the text of every erratum. The ones that are wrong are counted here.

## The scoreboard

It counts planets, and only the ones whose erratum was read and whose number was compared in at least one catalog. A planet that hunts 1 or 2 already counted does not count again.

## What this hunt cannot see

- **An erratum with another title, and with no link.**
- **A correction that never became an erratum,** for example a new version on arXiv.
- **The papers that only Exoplanet.eu or the Open Exoplanet Catalogue used,** because the list of papers comes from NASA.
- **The 2,760 are what NASA cites today.** If NASA replaced a paper after its erratum, that paper is not here.
