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
