# The list of variable stars, through NASA

Written on 30 December 2026, **before any star of ours was compared with the copy of NASA**. The daily search asks VSX, the list of variable stars of the AAVSO, whether a star that changed is already known. If VSX does not answer, a known star could look new. On 30 December the copies in France and at Harvard were down, and the one in South Africa began to send answers that were cut, and then empty.

NASA keeps one more: [AAVSOVSX](https://heasarc.gsfc.nasa.gov/W3Browse/all/aavsovsx.html), open, with no key, through a [public service](https://heasarc.gsfc.nasa.gov/docs/archive/vo). It is made from the same list of the CDS.

## What was already known when this was written

- The whole list of `variables()` came with 17,970 lines, from this PC in 4 seconds and from GitHub in 3. Nobody compared the lines
- The number of omicron Ceti is 9237 in NASA's copy and at the AAVSO
- The page says that the table was last updated on 18 October 2026, the edition that the program already asks for
- Its documentation says that `min_mag_type` is `(` when `min_mag` is an amplitude. That is our `f_min`

## The proof, and its cut

The stars are those that VSX answered about before, from other copies. A place agrees when NASA has a star within 5 arcseconds.

| | What is compared | It passes when |
| --- | --- | --- |
| 1 | **The number.** The stars whose number of VSX we kept: the 3 daily stories already told, and the 6 that South Africa answered on 30 December before it was cut | All 9 are there, with the same number, name and kind. The 6 also with the same maximum, minimum and mark of amplitude |
| 2 | **Known stars.** The 366 of the 500 stars of hunt 1 that VSX had | All 366 are there by place. At least 362 have the same name, and every other one is explained |
| 3 | **Stars with an answer key.** The 17 of the daily search | All 17 are there, with the same name and kind |
| 4 | **Stars that VSX did not have.** The 1,186 ordinary stars of 29 December | None is there. One between 4.9 and 5.1 arcseconds is a matter of rounding, and is listed |
| 5 | **A whole night.** The stars of 28 December that changed. VSX had 2,659 of 2,806, which is 94.8% | NASA has from 94.3% to 95.3% |
| 6 | **The whole list.** `variables()`, read by the same program. South Africa gave 6,695 stars on 30 December | Exactly 6,695 |

**All six have to pass, twice, in separate runs.** If one fails, the copy stays off, and the reason is written here. The cut does not change after looking.

We kept few numbers, only 9, because the tables of the hunts keep the name and not the number. When Harvard or France come back, part 5 is repeated star by star, with the number.

## When an answer counts

- It ends with the count of lines, `Number of rows`, and that is how many came
- Every question about places carries one star that we know, T Coronae Borealis, at the end of the list. If it does not come back, the answer does not count
- The page of the table has to say an edition of 18 October 2026 or newer. An older one, or a page without a date, does not count
- An answer that is short, cut or empty is a **failure**, never a new star. The next copy is asked, and if none answers the search stops with an error

## How it is used

The order is Harvard, France, NASA, South Africa. An error or an empty answer goes to the next one at once. A lead whose star was asked only to NASA or to South Africa carries the same mark as before: whoever checks it has to look at the VSX of the day, at the AAVSO.

The file `vsx_csv.dat.gz` of the AAVSO is not used. On 30 December it has 20 bytes, and is empty.

## Result, 30 December 2026

**All six parts passed, in two separate runs with the same numbers.** They are in [2026-12-vsx-nasa.json](2026-12-vsx-nasa.json), and the program is `stars/nasa_proof.py`. The copy is on.

| | Asked | Came out |
| --- | ---: | --- |
| 1. The number | 9 | All 9 the same |
| 2. Known stars of hunt 1 | 366 | All 366 there, 365 with the same name |
| 3. Answer key | 17 | All 17 there, with the same name and kind |
| 4. Stars that VSX did not have | 1,186 | None there |
| 5. The night of 28 December | 2,819 | 2,662 there, 94.4% |
| 6. The whole list | | 6,695 stars |

- **The one with another name** is Gaia DR3 6042418862581174016. VSX has two entries there, and the other one, ASASSN-V J161614.24-264315.5, is closer: 0.07 against 2.5 arcseconds. Our program takes the closest
- **The night has 2,819 stars, and not 2,806.** 2,806 was the count of the trial, before the rule of the daily search. When the robot looked at that night, 7 stars went to the plates and 150 were left out for other reasons, so VSX had 2,662 of the 2,819. NASA has the same 2,662. That is the same count, and not yet the same stars one by one
- **By number we compared only 9 stars.** The 366 and the 17 were compared by place and name
- **A doubt between two kinds** is written `N|ZAND` in VSX and `N!ZAND` in NASA. The program puts the bar back. We saw this after the first two runs, so the proof was run twice again with the final program, and those are the runs in the file
- **The mark of amplitude is `Y`,** and not `(` as the documentation says. The program takes any mark as an amplitude
- **What was not proved:** the numbers of the whole night, star by star. That waits for Harvard or France

### Checked later, by number, and outside the cut

This was done after the proof, by the session that coordinates the project, and it changes no cut. The copy of VizieR in China answers, but its edition is of 14 December 2025. That is too old for the search, and good enough to compare numbers. The same whole list of `variables()` was asked there and at NASA, and compared line by line.

- China has 17,890 stars and NASA 17,970. **17,880 have the same number in both**, all less than 5 arcseconds apart. Only one is more than 1 apart: PNV J12312434-5907133, now N Cru 2025, at 2.2
- No star has the same name and another number. The mark of amplitude is the same in all of them
- 22 names, 39 kinds, 34 maxima and 34 minima differ, which fits ten months between the two editions. 10 stars are only in China, and 90 only in NASA
