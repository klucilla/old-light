# Status

One line per module, so work can resume from here if a session stops.

| Module | Session | State | Next step |
| --- | --- | --- | --- |
| site | luz-0-maestro | Online: a home page that says what this is, the news of the day, the projects and how to help, in this order; one bar on every page; a parade of examples on each page, and the scoreboard. All five pages have five examples. Round 4 started on 27 December 2026. The site opens in the language of the device, and a robot compares the three planet catalogs every day (`tools/diary/`) | The daily showcase (`docs/daily.md`): the robot runs on a clock of its own, because the schedule of GitHub has not started it once, and tells a story a day of Worlds, Stars, Planets and Asteroids. All five collectors are on main since 29 December 2026. The page "What we have found" shows the 29 files of `claims/` on 17 pages, and has the button "Do you think it is wrong?". Before the photos, "Adopt" shows on a map of the sky where we will look. The owner published the first release, v2026.12, on 29 December 2026. The address of all the versions at Zenodo is 10.5281/zenodo.25760119. "Adopt" says who is the first to look, and how many of the five have looked. The card button was measured, and waits until Today has its five stories (`docs/notes/card-button.md`) |
| planets | luz-1-planetas | 5 examples ready: one known, four possible errors. The answer key passes. The owner sent the message to NASA on 27 December 2026 (`modules/planets/drafts/nasa-email.md`) | 19 possible errors in `claims/`, 3 of them confirmed by Exoplanet.eu. Hunt 1: 8,200 planets, 9 of those files, and 2 more found while checking the papers again. The message to Exoplanet.eu went out on 27 December 2026. Hunt 2, impossible densities: 426 more planets and nothing by the rule. It led to 1 more possible error, 343 masses that lost the label "estimated" or "upper limit". The owner sent two more on 27 December 2026: a correction to Exoplanet.eu and a message to the Open Exoplanet Catalogue. The second message to NASA waits for the answer to the first. The 629 flags were all looked at (`modules/planets/hunts/01-sources.csv` and `01-sources-rest.csv`). Of the last 492 rows, 189 were settled with a paper, a claim or the catalogs, 302 only with the numbers, and 1 was not read. To test those 302, 30 were drawn and read in the sources: no hidden slip, which still allows up to 11.6% (`modules/planets/hunts/01-sample.md`). They gave 19 more planets with a possible error, in `planets-digits`, `planets-other-line` and one more row of `planets-eu-wobble-angle`. The last 61 rows gave 8 more planets, in `planets-digits`, `planets-other-line` and `planets-paper-tables`. On 28 December 2026 Exoplanet.eu had corrected 21 rows after our notice, 17 in `planets-eu-wobble-angle` and 4 in `planets-single-cells`, and the pages of seven K2 planets had a note with the cause of `planets-solar-radii`. The next message to each of the three catalogs is a draft that waits for the owner. Hunt 3, errata: at least 39 of the 2,760 papers that NASA cites have one, 150 could not be checked. 38 of the 42 errata were read, and 9 changed numbers of 16 planets. The Open Exoplanet Catalogue still has the old number of two planets, Kepler-538 b and TOI-1408 b: the claim is `planets-oec-before-errata`. Exoplanet.eu has old numbers of the three planets of HD 48948: the claim is `planets-eu-before-erratum`. NASA has an old distance of the star Gl 725 B, which its source corrected: the claim is `planets-nasa-old-distance`. Hunt 4 compared the other 4,479 stars with the same source, and found two more, Kepler-633 and Kepler-636 (`modules/planets/hunts/04-old-distances.md`). The lines are in the second message to NASA. Missing: 4 errata, 3 of them because the site of Nature was off the air (`modules/planets/hunts/03-errata.md`). The daily story is ready: what changed in the catalogs, or one of 42 possible errors that can be drawn (65 before three claims were confirmed), and an archive of stars that moved (`modules/planets/planets/daily.py`). The next stories of the archive are listed in `modules/planets/daily/ideas.md`. Wait for the rest of the rows of Exoplanet.eu, and for the answers of NASA and the Open Exoplanet Catalogue. Not explained yet: how ExoFOP got 0.0003 for TOI-6478 b and 0.607 for TOI-178 f |
| witness | luz-2-testemunha | Six known cases in the parade. Hunt 1, 50 nearby supernovas: done, 3 candidates (SN 2024ahv, SN 2021qvv, SN 2021smj). Hunt 2, the TESS films: done, 113 opened, 29 searched, 84 blind because of scattered light, 0 candidates. The films show 6 supernovas before their first record, all already published, and 2 more signals are not settled (SN 2021wlw, SN 2020cyj), now closed. Hunt 3, supernovas that another telescope recorded first: done, 123 searched, 34 of them without any photo, 5 candidates (SN 2022ubg, SN 2021bhd, SN 2020xqj, SN 2022acfz and, weak, SN 2024jz). Archive: complete, 54 stories ready. Hunt 4, the 681 brightest that nobody looked at: the rule and the list were committed on 30 December 2026, and it runs on the computer of the project, for 1 to 4 days | The 8 candidates are in `claims/`, SN 2024jz as a weak one. Next, the 8 in the official program of ZTF (`modules/witness/hunts/zfps-eight.md`): only the owner runs the command |
| stars | luz-3-estrelas | Six examples on real plates: T Coronae Borealis, SN 1987A, SN 1979C in the galaxy M100, SU Tauri, FU Orionis and Chi Cygni. Answer key 20 of 20. Hunt 1 done: 477 stars searched, 0 candidates, 19 left undecided (one plate each, all already in VSX). Hunt 2, supernovae on plates before the discovery: the 22 with a plate in the last 3 days are done, 1 weak candidate (SN 1986G: a faint smudge on one plate, nothing sent before a second photo), 1 undecided (SN 1983U), 3 known (SN 1985L was corrected: C.-Y. Shao had it on the same plate in July 1985), 17 that could not be tested. The 23 of the 10-day group are done too: 0 candidates, 1 undecided (SN 1982R), 2 known, 3 not there yet, 17 that could not be tested. The last 30 are done: 0 candidates, 1 known, 2 not there yet, 27 that could not be tested. The list of 75 is closed. Hunt 3, on SN 1981A: a dot on two plates did not pass a test against a photo by other people, so it is not a candidate and left the count. Hunt 4, the 61 that could not be tested: 8 had a better place, 0 candidates, 1 not there yet (SN 1917A, with a weak mark under the cut that we tell), 7 still not tested. A better place was not enough for them. Daily story ready: a known variable that changed this week, on two Harvard plates and in the ZTF alert. The archive of stories is complete, 54 with the six examples (more ideas in `modules/stars/daily/next.md`) | A second photo of SN 1986G was looked for in ten archives: six have none, four could not be asked. The two Anglo-Australian plates are from four weeks after the discovery. Two plates in Edinburgh, of March and November 1981, would show where SN 1981A was: asking for them needs the owner's yes, and a new rule first. Harvard Bulletin 641, of 1917, may say if Harvard looked at its plates for SN 1917A: ADS refuses it. A hunt among stars that are in no list, without plates exposed twice. Fill 1989 to 2014 and after 2020 (AAVSO, ASAS-SN were offline) and copy the credit sentence of VSX (its site was offline) |
| asteroids | luz-4-asteroides | First scene ready, with 144 real photos added up in the browser. Answer key: 3 of 3 known asteroids, 12 of 12 planted, 0 false alarms in 10 shuffles. The same search runs on a graphics card, 50 times faster, and on the visitor's after a click on "help". One candidate in `claims/`, looked for on three other nights and not confirmed: two dots pass on 19 December 2019, which by the rule settles nothing, and two deep photos of 30 January 2020 do not show it (56% and 76% chance of seeing it, from each dot). Of 10 near-Earth asteroids drawn by lot, 10 show up in photos older than their first report, with 0 false alarms in 480 empty places; one with a bad orbit, used as answer key, did not come back (`modules/asteroids/hunts/adopt-10.md`) | The page "Adopt an asteroid" is online since 28 December 2026 (https://oldlight.refute.science/adopt/), with the real queue: 89 near-Earth asteroids and 42 of the main belt, packed with nobody looking (`modules/asteroids/hunts/adopt-queue.md`). The places of 2025 DD1 photo by photo: stopped for good on 28 December 2026. The program did not pass its third and last proof, so 2025 DD1 was not measured and the request to the MPC is not sent (`modules/asteroids/hunts/2025-dd1.md`). The daily story is ready, with an archive (`modules/asteroids/daily/ideas.md`), and never uses an asteroid that could be in the queue (`modules/asteroids/README.md`). Not known yet: how many days a week will have news. Next, the contemplate mode, which is not made. The twenty new pieces of sky were closed on 29 December 2026: the program searched all of them, and nobody opened the result, because the check needs photos of an archive that was too slow (`modules/asteroids/README.md`). After that, a search on the visitor's card that covers new sky, not the same photos again |
| worlds | luz-5-mundos | Five examples. Two hunts done: 60 strips of the Moon, 3,998 km2, no candidate. The second one, 50 strips in sharper photos, found 46 places where the ground changed and 23 false alarms, and passed a new blind test, 11 of 11. Event 2-1 shows a small dark pit, but in one photo only. The story of the day collects a new Perseverance photo with the same place from orbit and one photo of the landing, and has an archive of the rover and of other subjects | The archive has its 60. The Moon in the story of the day, when LROC has a new release, expected about January 2027. A second sharp photo of 2-1 with a low Sun, if LRO takes one. A next hunt needs a rule for holes under 5 m, tested on new craters. One place of the Moon that changed between 2013 and 2016 was measured again by another session, which as far as we can tell had not seen the first size, and the owner sent the message to the LROC team on 29 December 2026. It waits for an answer (`modules/worlds/hunts/change-8-1.md`) |

## The search of every day

Rules and contract in `docs/daily-search.md`. A program only gives leads: it never touches `claims/` or the scoreboard.

**Four searches are on:** planets, witness, stars and asteroids. **Worlds is off,** because its two rules failed their own tests.

| Project | State | False alarm, measured before |
| --- | --- | --- |
| planets | On. The first day only kept the copy of the three catalogs, so it looked at 0 rows | 0.3 to 1.2 a month. It does not see an old number that stayed after an erratum (0 of 14) |
| witness | On. Since 30 December 2026 it also has a queue: a place that stayed behind comes back until it is looked at or a reason is written. The first run of the robot closed the 37 places of 28 October in 3 minutes, with 0 leads: 32 without the star, 3 unclear, 2 without a usable photo. It was the same as on our computer | 0 in 2,937 empty places. With the queue, one a week at the very worst |
| asteroids | On since 29 December 2026, 22:33 UTC. It measures a piece of "Adopt" only after five people answered. The proof with a known asteroid came out the same in two separate runs, on 29 December 2026: 35 photos downloaded again from the archive in each, 26.43 and 26.44 for the signal. The archive lists 36 and does not have one of them. The second measure has a job of its own, of up to two hours (`slow-search.yml`) | 1 in 1,000 |
| stars | On. The first run of the robot looked at 7 stars in 9 minutes, with 0 leads, the same as on our computer. On 30 December 2026 it said "nothing new", and that was wrong: our question to Fink lost the start of every night. It was fixed on the same day, and the night of 29 December was searched again, with 0 leads | 0 in 667 ordinary stars. It gave back 14 of 17 known ones |
| worlds | Off. Two rules were written, and both failed their own tests: the second found 9 of 22 published craters, and it needed 11 (`modules/worlds/hunts/daily-pairs-2.md`). The third and last try is on Mars, with the CTX camera, by the owner's order of 30 December 2026 | 0.7 to 1.1 a week, and the limit is 1. In the practice test of the first rule 3 of 10 leads were false, and of the second 2 of 6. The limit was 1 |

## The sources

What each project looks at, what it does not, and which sources it uses or lacks: `docs/coverage.md`. The owner wants five new ones, one at a time and with a test, by the order at the end of `docs/many-people.md`:

| Source | Project | State on 30 December 2026 |
| --- | --- | --- |
| Mars, CTX camera | worlds | The first of three rounds of tuning did not pass: 38 of 120 known impacts, where it needed 60. The second one is being measured. The rule, the known impacts and the random places are in `modules/worlds/hunts/daily-mars.md`. The closed part was not opened |
| APPLAUSE plates | stars | The rule and the program are ready (`modules/stars/hunts/2026-12-applause.md`). Their database has no free connection. One try every 30 minutes, from GitHub, until the end of 5 January 2027 |
| TEPCat | planets | The server refuses every connection, from our computer and from GitHub. One try a day until 5 January 2027 |
| NOIRLab, DECam | witness | After hunt 4 |
| SSOIS | asteroids | The rule and the list are ready (`modules/asteroids/hunts/2026-12-ssois.md`): 60 photos of six of the ten public asteroids. They are being downloaded, and none was measured |

## Told to a source

What we found wrong in a service that we use. The owner writes, with his own account, and he is the one who answers. We look once a day.

| Source | What | Where | State |
| --- | --- | --- | --- |
| Fink, the alerts of ZTF | A question that starts exactly at 00:00:00 or at 02:24:00 UTC loses alerts, with no error | [fink-object-api, issue 226](https://github.com/astrolabsoftware/fink-object-api/issues/226), 30 December 2026 | Told, no answer yet |

Our question starts at 00:00:01, and it stays so even if they fix it. It only changes after the same test gives two equal numbers: the night of 29 December 2026, class Unknown, asked from 00:00:00 and from 00:00:01. On 30 December it gave 0 and 1,890.

## Answered with the accounts of the owner

On 30 December 2026:

| What | Answer |
| --- | --- |
| ATLAS on the eight supernovas | "Can't tell" for all eight, and none seen before our photo. In six of them ATLAS took no photo between ours and the first record (`modules/witness/hunts/atlas-eight.md`) |
| StarGlass, whole plates for the crowded places | No. A star is as wide on the whole plate as on the cutout, and 2 of 10 known stars came back, where the cut was 5 (`modules/stars/hunts/crowded.md`) |
| The list of variable stars, VSX | VizieR was down at Harvard and in France. Stars now asks NASA next, and South Africa last (`modules/stars/hunts/2026-12-vsx-nasa.md`) |
| What feeds Stars and Witness if the alerts of ZTF stop | `docs/after-ztf.md`. The telescope goes on in 2027. Nothing says that the alerts stay public |

## A new page: "What sky is this?"

By the order of the owner of 30 December 2026, with luz-1. The visitor picks a photo of the sky, and the device itself names the stars: the photo is not sent anywhere. First the licences, the program and its answer key, with no page. The page waits for the owner to try it on his phone before it goes live.

## The week

The rule is in `docs/rhythm.md`, and an example of the notice, from the rehearsal, in `docs/rhythm-example.md`. **The weekly hour is on** since 29 December 2026, with the owner's yes. The first notice is the one of Monday, 4 January 2027. Until it comes out, none of this has run by the clock.

The AI only gives an opinion. The answer key, in `docs/ai-check.md`, had 20 cases with a known answer, and the two models would have thrown away 3 of the 10 true ones, where the limit was 0. So nothing disappears or changes because of it.

| Month | Spent on the AI | Limit |
| --- | --- | --- |
| December 2026 | US$ 5.70: 4.80 on the answer key and 0.90 on the rehearsals. The book is in the branch `daily`, folder `spent/` | US$ 10 a month |

## Stories ready

Each project needs 60, with its fixed examples, so that nobody meets the same one twice in 60 days. Counted with `python tools/daily/robot.py shelf` on 29 December 2026, at 06:25 UTC.

| Project | Archive | Examples | Together |
| --- | --- | --- | --- |
| planets | 54 | 5 | 59 |
| witness | 54 | 6 | 60 |
| stars | 54 | 6 | 60 |
| asteroids | 55 | 5 | 60 |
| worlds | 55 | 5 | 60 |
