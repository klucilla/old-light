# Hunt: LRO photos against later LRO photos

**State, 27 December 2026: in development. The rule is NOT frozen. The blind test has NOT been opened. No strip has been searched, so the scoreboard is still zero strips and zero candidates.**

## Why these pairs

- The public list of the LROC team ([222 new craters](https://data.lroc.im-ldi.com/lroc/view_rdr/SHAPEFILE_GLOBAL_NEW_CRATERS)) stops at photos of April 2015. The archive goes on into 2026.
- **Not on the list does not mean new.** The team says it has [more than 600 new craters](https://www.hou.usra.edu/meetings/lpsc2026/pdf/1944.pdf), and it counted over 47,000 other surface changes. The public list has neither.

## What we learned while developing

- The rule for the 1971 film (`detect.py`) looks for bright spots only. On 3 published craters it found 1. The other two threw out dark soil.
- Pasted copies of a bright crater all came up, 108 of 108. That number was misleading: pasted copies are easier than real craters.
- `change.py` subtracts the two photos instead. In all 12 development pieces the published crater shows up, and in 11 it is the strongest signal. In piece 06 it comes third.
- `halo`, the wide splash, separates craters (5.5 to 23) from nearly everything else (below 5). Exceptions seen: 7.4, 6.6, 5.8 and 5.0.
- Many of the small signals look like real spots without a crater, not like noise. This is not checked.

These 12 pieces were used to write the rule, so none of these numbers is a test result.

## Who plays which part

`uv run python -m worlds.known plan`, seed 20261227: 57 published craters of 5 m or more fit the light rule (`same_light`).

- `develop` and `develop2`: 12, opened.
- `blind`: 12, **closed**.
- `closed`: 33, kept for a second blind test.

We moved 9 from the reserve to development after the first rule failed. No photo of the blind 12 was opened.

## Left to do, in this order

1. Choose the cuts for `score` and `halo` with the 12 development pieces. `THRESHOLD = 14` in `change.py` is an old guess and nothing uses it.
2. Pick pairs taken a short time apart, where almost nothing can have changed, to count false alarms. Swapping the order does not work alone: subtraction sees the same change both ways. `hole` was meant to tell the order, but its sign is not reliable yet.
3. Make `known.py` and `pairs.py` use `change.py`. They still use `detect.py`.
4. Write here, in numbers, what passes and what fails. Commit and push. Only then open `blind`.
5. If it passes, choose the 10 strips from the archive's tables alone, commit the list, and only then download.
6. A candidate must be missing in a second earlier photo and present in a second later one. Then look in the list, the papers and ADS.

## For the showcase

- [McGetchin crater](https://pmc.ncbi.nlm.nih.gov/articles/PMC13580579/), 222 m wide, formed in spring 2024. Before: M1273794308L and R. After: M1521345601L. At 1.3536 N, 67.1765 E. Already known. Photos not downloaded yet.
- Development pieces with a striking splash: M1105295267R and M1181863167L (dark), M1121657069L and M1182892889L (dark), M1102230943L and M1178800923L (bright).
