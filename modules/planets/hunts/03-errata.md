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

## Result of part 1: at least 39 papers

Counted on 28 December 2026, before opening any erratum. The whole table is `03-papers.csv.gz`.

| Group | Papers |
| --- | ---: |
| With a notice | 38 |
| Cited by NASA only through the correction | 1 |
| Not a paper of its own: the correction of one of the 38, which NASA also cites | 1 |
| No notice found | 2,570 |
| Not checked | 150 |
| **All** | **2,760** |

So it is at least 39 papers, 1.5% of the 2,610 that we found in Crossref. NASA uses them for 80 planets. There are 42 notices: 41 of the 38 papers, because three of them have two, and the one that NASA cites alone.

**Not checked, 150.** 97 are in places where we cannot look up a journal, volume and page: 66 are arXiv papers, and most of the others are in small journals. The other 53 were not in Crossref with that volume and first page.

**By way.** One paper can be found by more than one: title 38, place 18, link of the publisher 14, DOI 1. With the link alone we would have 14 papers and not 38.

**How good our own ways are.** 14 papers have the link, and our own ways find all 14. But no journal has 10 of them, so by the rule the share is "not measured" for every journal. None of the 14 is in Astronomy & Astrophysics or in MNRAS. There we do not know how many we miss.

| Journal | Papers | With a notice | Not checked |
| --- | ---: | ---: | ---: |
| Astronomy & Astrophysics | 798 | 2 | 4 |
| AJ | 668 | 6 | 0 |
| ApJ and ApJ Letters | 568 | 12 | 11 |
| MNRAS | 380 | 10 | 24 |
| Others | 346 | 9 | 111 |

**What changed after the rule was written.** None of this looked at a number of a planet or at a catalog.

1. **Whole journals.** Asking paper by paper was too slow. For A&A, AJ, ApJ and MNRAS we downloaded the list of all papers by year and searched it here. We compared the two ways in the 613 papers of these journals that had been asked one by one before: 605 gave the same answer, and in 8 the list did not have the paper. The cause was an answer of Crossref that came short in the middle. Now what is missing from the list is asked one by one.
2. **Short answers.** The same defect could hide notices, so we asked for all of them again and compared the amount with the total that Crossref gives. That brought 33 notices that neither way had given before. None of them is about one of our papers. One question still came short: Scientific Reports gave 10,625 of 10,654. Only one of our papers is in that journal.
3. **Italics.** The marks of italics inside a title hid the "(Corrigendum)" of Astronomy & Astrophysics. We take them out.
4. **A title that differs by a letter or two.** We saw a second erratum of Cappetta et al. 2012 with "3.35 day" where the paper says "3.35 d". Now 95% of equal letters is enough. The first version of this change dropped the title of Hedges et al. 2021, because it took the "TO" of "TOI" for the "to" of "Correction to". It is fixed and has a test, and the 38 papers did not change.
5. **The place needs an author too.** A notice about nebulae quoted a wrong volume and page, and fell on Dong et al. 2025, a paper about a planet. The place now also asks for one author in common, as the title already did. The first count had this wrong tie, and it goes to the false alarms of part 3.
6. **The table of finds.** The robot that watches the catalogs reads `01-slips.csv` with fixed columns. So the finds go there with the same columns, and the address of each erratum goes to a table of this hunt.

**What comes next.** 42 notices is less than 60, so all of them will be read, with no draw.

## Part 2: which numbers changed

It starts only after the number of part 1 is written here and committed.

- We read every erratum, in the page of the journal or on arXiv, and note each number of a planet that changed: mass, size, period, distance to the star, eccentricity, inclination, temperature, density. The old and the new number go to a table, with where we read them.
- If there are more than 60 to read, the order is the one of the sha256 of the bibcode, so that we do not choose. The ones left over are "not read".
- An erratum that we cannot open is "not read". One that changes no number of a planet is "no number changed".
- An abstract is not enough to say that nothing changed.

## Result of part 2: 9 errata changed numbers of 16 planets

Read on 28 December 2026, before opening the catalogs for these planets. `03-notices.csv` has the 42 errata, and `03-changes.csv` has each old and new number. A review of this page, after the comparison, corrected the result of three errata: WASP-18 b, WASP-5 b and Chan et al. 2011. The first text said 8 errata, 15 planets and 6 not read.

| Result | Errata |
| --- | ---: |
| Changed a number of our list | 9 |
| Took a number back and gave no new one | 1 |
| No number of our list changed | 28 |
| Not read | 4 |

- **Most errata are not about numbers of planets:** an author who was missing, an affiliation, a figure, a word in the title.
- **Not read, 4.** The first text said 7. Three were read later on 28 December 2026 in open copies of the text of the publisher, at Zenodo, and change no number: [TOI-270](https://zenodo.org/records/14345680), [AU Mic](https://zenodo.org/records/14400234) and [LTT 9779](https://zenodo.org/records/14458524). Three more are of Nature and Nature Astronomy, and the site gave the error 503, to the program and in the browser. The planets are Kepler-37 b, c and d, DMPP-1 b, c, d and e and TOI-1853 b. The open copies of these are behind a test against robots, did not answer, or have only the summary. The other is of WASP-5 b, in a Japanese journal. Its free extract speaks only of affiliations, and the rule says that a summary is not enough.
- **Taken back with no new number:** WASP-18 b. The clock of the telescope was 85 seconds late, and the authors ask people not to use the times and the period of the paper. NASA has no period in that row.
- **Another planet:** the erratum of Chan et al. 2011 is about WASP-12 b, by a tenth of the error or less. NASA cites the paper for HAT-P-3 b.
- **HD 48948 took two steps.** The journal asked for a test against robots, and we stopped there. Later on 28 December 2026 we found the first version in the [open copy of the University of St Andrews](https://research-repository.st-andrews.ac.uk/handle/10023/30204), and read the old numbers there. By then we had already seen what the catalogs list. The numbers in the table of the paper leave no choice, but this reading was not blind.
- **The largest change is in MOA-2008-BLG-379L b.** The summary of the published paper had the numbers in the wrong places: 0.56 Jupiter masses where the table of the same paper has 4.1.
- **Seen before the reading ended:** we already knew from hunt 1 that NASA and the Open Exoplanet Catalogue list 0.4669 au for Kepler-538 b and that arXiv has 0.3548 in its second version. And we knew the answer key, TOI-2076 and TOI-1807.
- The orbit in star radii, the size ratio, the speed of the star and the light received are in the table too. The rule did not list them.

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

## Result of part 3: five planets with an old number, in two catalogs

Compared on 28 December 2026 with `planets/old_numbers.py`, in the files of 27 December. `03-compared.csv` has the 90 cells that were compared, of 16 planets.

| Planet | Number | Open Exoplanet Catalogue | Erratum says |
| --- | --- | ---: | ---: |
| Kepler-538 b | distance to the star, au | 0.4669 | 0.3548 |
| TOI-1408 b | period, days | 4.4247110 | 4.4247173 |

| Planet | Number | Exoplanet.eu | Erratum says |
| --- | --- | ---: | ---: |
| HD 48948 b | temperature, K | 957 | 715 |
| HD 48948 c | temperature, K | 553 | 413 |
| HD 48948 d | temperature, K | 349 | 261 |
| HD 48948 c | eccentricity | 0.55 | 0.11 |
| HD 48948 d | eccentricity | 0.055 | 0.13 |

- **Still there on 28 December 2026,** in the files of the Open Exoplanet Catalogue on GitHub, and in the copy of Exoplanet.eu that the catalog diary made that day.
- **Kepler-538 b** is a change of 24%.
- **TOI-1408 b** is a change of half a second. It counts because the new period is 3.9 times the error away from the old one.
- **HD 48948** was waiting in the first text, because we had not read the first version of the paper. Now we have. The authors say that the temperatures had a mathematical error. The formula of the paper, with its own star and orbits, gives the numbers of the erratum. For planet d the change in the eccentricity is small beside its error, 0.055 ± 0.044 and then 0.13 ± 0.11.
- **NASA does not count.** It has the same old numbers, but in rows that are not the first any more: it shows a newer paper for Kepler-538 b and TOI-1408 b, and the erratum itself for HD 48948. The rule leaves those rows out. Our first text counted them, and that was wrong.
- **Nobody noticed, as far as we looked.** ADS has only three texts that name HD 48948: the paper, its erratum and a thesis whose text we did not read. The star is not in NASA's list of errors in papers. The other two planets are not in NASA's list of errors in papers or in the proposals of the Open Exoplanet Catalogue on GitHub. On ADS, a search for the two planets with the old numbers or the word "erratum" gave back only the erratum of Kepler-538 b and the paper of TOI-1408 b. No paper there names the Open Exoplanet Catalogue together with one of the two planets.
- **Already known: TOI-2048 b.** Exoplanet.eu and the Open Exoplanet Catalogue have the old size, 2.06 Earths, and the erratum says 2.61. But NASA wrote the new size in its [list of errors in papers](https://exoplanetarchive.ipac.caltech.edu/docs/lit_discrepancies.html), told by the authors. So by the rule it does not count, and the credit is theirs.
- **Answer key:** the four sizes of TOI-2076 and TOI-1807 were found again in the Open Exoplanet Catalogue. The first run missed TOI-2076 c, because that catalog has 4.438 Earths in a column of Jupiters. The program now looks for the number without conversion too.
- **Old, small change:** 16 cells of TOI-1408 b, Kepler-1704 b and WASP-12 b.

**The false alarm:**

| Catalog | Old number by chance, other planets of the list | Old number by chance, whole catalog | Cells with the new number |
| --- | ---: | ---: | ---: |
| NASA | 0.076 | 0.113 | 24 |
| Exoplanet.eu | 0.397 | 0.137 | 5 |
| Open Exoplanet Catalogue | 0.145 | 0.099 | 3 |

- The two columns of chance are how many old numbers appear each time all the pairs are shuffled, in 1,000 times. The rule asked for the first. The second is there because our list is short.
- **The 0.397 of Exoplanet.eu** comes mostly from one tie: HD 48948 b really has an eccentricity of 0.055, the old number of planet d. Without the two eccentricities of that star it is 0.164.
- **A notice tied to the wrong paper:** 1, the one of Dong et al. 2025, seen in the count and before the reading. Among the ones that were read, none.

**The claims** are [planets-eu-before-erratum](../../../claims/planets-eu-before-erratum.yaml), about HD 48948, and [planets-oec-before-errata](../../../claims/planets-oec-before-errata.yaml), about the other two. Both were written on 28 December 2026. When the papers of the second were read again, two things came up:

- **Kepler-538 b has a proof that does not need the erratum.** The period and the mass of the star in the same file of the catalogue give 0.355 au.
- **For TOI-1408 b the erratum is not the last word.** Korth et al. 2024 found that another planet moves its transits by about 8 minutes, and it has other periods, 4.424703 and 4.42587 days.

**The scoreboard of the page did not change.** The 16 planets that were compared had all been counted by hunts 1 or 2, so it stays at 8,626.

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
