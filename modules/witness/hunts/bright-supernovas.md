# Hunt 4: the brightest supernovas that hunt 3 left, in the ZTF photos

**Question.** The same as in [hunt 3](nearby-supernovas-2.md): is there a public ZTF photo that shows the supernova before the first detection written in the Transient Name Server (TNS)?

Written on 30 December 2026, before any TNS page of the list was read and before any photo of it was asked for.

## What is new, and what is not

**One thing changes: the order.** Hunt 3 took the 250 nearest supernovas. This one takes the brightest: every supernova that is left, with a peak brighter than magnitude 17.

All the rest is the rule of hunt 3, as it stands after its two changes: the columns, the first record, who is searched, the four windows, the formula, the restless spots, the numbers that are measured twice, what counts and what counts as searched. If something here and there seems to disagree, only what is written here under "The list", "One cut for all" and "The run" is different.

**The group was chosen after the result of hunt 3 was known**, by the owner of the project. A brighter supernova is easier to see in its first days. We did not check whether the finds of hunt 3 were the bright ones, so this is a reason and not a result.

## The list

1. The names come from the same copy of the public list of the ZTF Bright Transient Survey (BTS) as in hunt 3: read on 28 December 2026, 1,625,597 bytes, SHA-256 `df2891059cd2dbac855d190e6c716e05e747cde14c187be8f314ce9d5c9aeaf9`. A copy read on 30 December 2026 at 13:13 UTC (1,626,408 bytes, SHA-256 starting with `ce80c8a5cac3`) passes the same number of supernovas.
2. Items 2 to 5 of hunt 3: classified as a supernova, a redshift above zero, declination of -28 degrees or more, brightest day from 15 June 2019 to 30 June 2025.
3. Four names have two rows. Each name counts once, with its brighter row.
4. Out: every name that an earlier hunt in these photos already decided or opened (the table below).
5. A peak, in the same list, below 17.0. Sort by that peak, brightest first, then by name. **Take all of them.**

The names are fixed in [bright-supernovas-names.csv](bright-supernovas-names.csv) and the numbers in [bright-supernovas.json](bright-supernovas.json).

| What | Supernovas | Peak below 17 |
| --- | ---: | ---: |
| Pass the columns | 8,622 | 863 |
| Searched in hunts 1 and 3 | 173 | 112 |
| Photos opened for another reason: SN 2023ixf, the answer key, and the two loose ends of hunt 3, SN 2021wlw and SN 2020cyj | 3 | 1 |
| Left hunt 3 at the TNS step: ZTF was first, the first record is from long before the discovery, or outside the dates | 127 | 69 |
| **Never looked at** | **8,319** | **681** |

**The 127 were not searched, and we do not call them "never looked at" either.** No photo of theirs was opened, but their TNS page was read, and the same rule would leave them out again. With them, 8,446 supernovas have no photo opened by us.

Other counts were made before this one, from the same copy of the list. They come out like this:

| Count | How to get it |
| --- | --- |
| 8,473 and 687 | It also lets in the types that begin with "SLSN" (superluminous) and the names that do not begin with "SN", almost all "AT". It counts each name once, and takes out hunt 1, the 250 of hunt 3, the 29 supernovas searched in the TESS films, and the 3 names of item 6 of hunt 3 |
| 8,499 and 690 | The same types and names, but it counts rows and not names, one row without a name included, and leaves the 29 of the TESS films in |
| 8,325 and 683 | The types and names of hunt 3, with no limit in declination. It takes out hunt 1 and the 250 of hunt 3, but not the 2 of them that were outside the dates, nor the 3 supernovas whose photos were opened for another reason |

**The supernovas of the [TESS films](tess-films.md) stay in.** Of the 29 searched there, 3 are among the 681: SN 2020aatc, SN 2024bhp and SN 2024jii. We never opened a ZTF photo of them. On the scoreboard they will count once.

The list of hunt 3 took types that begin with "SN" and names that begin with "SN". We keep that, because only the order was to change.

**Then the TNS decides, as in hunt 3.** The page of each of the 681 is read, as a guest, one at a time, with 12 seconds between pages. ZTF was first, outside the dates, or a first record more than 100 days before the discovery: listed and not searched. All the others are searched, however many they are. In hunt 3 that was about half. The list with the first records gets its own commit before any photo is asked for.

## One cut for all

- **The cut is calculated once, for the whole hunt**, and not for each piece. With one cut for each piece, each would be allowed almost one false hit, and they would add up.
- So windows A, B and C of **every** supernova to search are measured first. B takes out the restless spots. C sets the cut: it starts at 5 and goes up in steps of 0.5 until less than 1 false hit is expected in the whole search.
- **We expect it to go up.** In hunt 3, with 123 supernovas and 1,719 photos to search, 0.81 false hits were expected at a cut of 5. Here there should be nearly three times as many photos, and the cut still has to promise less than 1.
- The cut gets its own commit before the hunt window is opened, and the program refuses to open it before that. We keep whatever comes out, even if the search gets nearly blind.
- The less than 1 is for this hunt alone. It adds to the 0.81 of hunt 3. If the supernovas with a fainter peak are searched one day, that is another hunt, with its own cut.

## The second reading, written after the cut of 33 and before the search

Written on 31 December 2026, by a decision of the owner of the project. **When we wrote it, we knew that the cut was 33. No photo of the hunt window had been asked for.**

**The cut of 33 stays the official result**, as the rule above says. The second reading does not replace it. Both are published, whatever they show.

**The new rule, the same for all 247 supernovas, applied by the program and not by hand:**

1. A place leaves the second reading if another object of the ZTF alerts is within **3 arcseconds** of the position in our list, and its first alert is from **before the hunt window opens**, 30 days before T0. 3 arcseconds is the radius of the rule of the position and of the search for the peak.
2. "Another object" means a ZTF name that is not the name of the supernova in our list. An object that ZTF announced later than that date takes nobody out, because it can be a second name of the supernova itself.
3. The restless spots of window B stay out, as before.
4. The cut is calculated again with the places that are left, with the same formula: it starts at 5 and goes up in steps of 0.5 until less than 1 false hit is expected.
5. The measurements are the same in both readings: same photos, same positions, same signals. Only who is in and the cut change.
6. **The hunt window is opened once**, for both readings, after both cuts are in a commit. The program refuses before that.
7. **What only the second reading shows is a "lead"**, even where the rule of hunt 3 would say "seen". It passes the four tests before anybody calls it a candidate.

The program compares the dates of the alerts and does not show them. It writes the names, the distances, and "yes" or "no".

**Limits.**

- The position is the median of the alerts within 3 arcseconds, and it can fall between two objects, or away from the supernova. We found this after the control was measured, and it does not change here. Some of these places are in the second reading too. There the search can miss light, with any cut.
- **The false hits expected in the two readings are added.** The sum is an upper limit, because the photos are the same. It also adds to the 0.81 of hunt 3.
- This reading was chosen after we saw the control. That is why it is not the official one.

The places are in [bright-supernovas-second-places.csv](bright-supernovas-second-places.csv) and the cut in [bright-supernovas-second-cut.json](bright-supernovas-second-cut.json). Each gets its commit before the search.

## Why the reading was added, and what was already known then

**Why.** At a cut of 5 there are 17 false alarms in C, and 16 of them are at one place: SN 2024gyr, beside ZTF23aagkutf, an object that ZTF had announced in its own alerts in 2023. One known light sets the cut for the other supernovas. At 33, the search sees 25% of the stars of magnitude 19.

**What we knew when we wrote the second reading.**

- Which objects ZTF announced within 3 arcseconds of each of the 247 places. Their names carry the year.
- That without SN 2024gyr, and with nothing else changed, the cut would be 5, with 0.96 false hits expected. We had not calculated it with this rule.
- That the 17th alarm is at SN 2022eui. By the letter of item 2 it stays in, because its only object has the name in our list, even if that name is from 2018. Its alarm counts. SN 2022eui and SN 2024fjp are measured away from their place in the list, 1.24 and 0.59 arcseconds.
- For SN 2024gyr, the session that runs this hunt also saw the dates of the first and last ZTF alerts of the supernova itself, on 31 December 2026, after the cut of 33 was calculated. The hunt is not supposed to see them. If SN 2024gyr gives any signal, another session judges it.

## The run

- One connection to IRSA. The daily robot of this module has the other.
- Processors 14 and 15, and no others.
- The brightest first, in runs of 20 supernovas. Every photo is one line, written as soon as it is measured. After a stop, the program goes on from the last whole line.
- **If the computer stops in the middle of a run**, every photo that this run had measured is measured again in a separate run, as hunt 3 did after the power went out.
- When IRSA or the TNS does not answer, the program waits, longer each time. No answer is not an empty photo.
- The answer key, SN 2023ixf, is measured again with this program before the first photo of the list.
- Before the cut, and again after the search, we ask once more for each file that the archive said it does not have.

## What happens with a hit

The same as in hunt 3: "seen" and "lead" by the rule, then the eye, which can only take a hit away, then the search for who saw it before.

A candidate must also pass the four tests of the project ([next-phase.md](../../../docs/next-phase.md)): the answer key, the numbers made again from zero by a session that did not see the first ones, the search in ADS and in the official lists, and the false alarm measured.

**The result stops with the owner of the project.** Until then nothing goes to `claims/`, to the scoreboard or to the site, and nothing is sent to anybody. Finding nothing is also a result.
