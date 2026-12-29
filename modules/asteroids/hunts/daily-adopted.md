# The daily search: asteroids of "Adopt" with five answers

Written on 29 December 2026, before the program measured anything. The date that counts is the one of the commit. Nothing above "What came out" changes after that. If it has to, we say so here.

**The question.** Each piece of "Adopt an asteroid" is one asteroid that already has a name, in photos older than its first report. When five people have looked at a piece, it leaves the page. Then, and only then, the program measures it: does the
asteroid show up?

**Nobody looks at the photos of the queue.** No person, no picture, no test and no log. The program is tried only on the ten asteroids of `adopt-10.md`, which are already public.

## Where it looks

- `GET https://old-light-adopt.old-light.workers.dev/done`, the public list of the pieces with five answers. It never says what people answered, and the program does not know it either. Nothing changes in the server.
- The photos the page already shows, in `site/public/data/adopt/`. They are in the repository, so the search of the day asks nothing of the archive of the photos.
- At most **5 pieces a day**, in the order of the queue. The others wait. A piece is measured once.

## The measure

Each file has squares of 97 by 97 arcseconds, with the place NASA/JPL gives in the middle, and one weight a photo. The code is the one of `asteroids/stack.py`.

1. The place may be wrong by a few arcseconds. The program tries every place, and every slow and steady drift, that stays within **3.5 arcseconds** of the middle from the first photo to the last: the 3 of `adopt-10.md`, and half a pixel. The drift goes in steps of 0.7.
2. A photo with a hole at a place does not count there.
3. **A lead** is a sum with a signal **above 7**, and **above 3 in each half** of the photos, in order of time. These are `THRESHOLD` and `HALF` of `stack.py`, fixed for another search and not changed here. So one bad photo is not enough.

## Control

All on the ten asteroids of `adopt-10.md`, with the same cut:

- **Answer key:** how many of the ten come back. With other code and a lower cut (5) all ten showed up, and the weakest had 8.1. We expect most, and not always all.
- **Empty places:** the same measure at places 8 arcseconds apart in the same squares, 16 or more from the middle.
- **Photos in negative:** the same places, with light and dark exchanged.
- **Photos slid at random:** each photo moved by its own amount, up to 30 arcseconds each way, 100 times for each asteroid. This stands for the shuffled order. The squares already follow the asteroid, so to shuffle the order alone changes almost nothing and would measure nothing.
- **Fakes:** a dot with the brightness JPL predicts, at some of the empty places. The share that comes back says what the search can see.

**The limit:** one false lead a week. With 5 pieces a day that is 35 pieces a week, so the false alarm has to be below 1 in 35 pieces, in each of the three controls. If it is not, the cut goes up, in a commit of its own.

## What it says, and what it does not

- **What a lead means:** an asteroid that already has a name is probably in photos older than its first report. It is not a new asteroid. We expect most pieces to give one, because all ten did.
- **The search file** has how many pieces were measured, how many leads, and the signal of each one as a whole number. The name of the piece, the number of photos and the place are not there. The number at the end of a lead goes by the strength of the signal, not by the order of the queue.
- **The place we measure is written nowhere.** The branch `daily` and the logs of GitHub are public, so the program does not print it, does not keep it and does not put it in an error message. Who checks the lead runs the program with `--tell` on their own computer, and
  it says the piece and the place on the screen. On GitHub `--tell` refuses to run.
- **What stays public anyway:** its memory lists the pieces already measured, by day. The server already says which ones have five answers, the photos are on the site and this code is open. So with some work anybody can repeat the measure and find which piece a lead is.
  We do not say it. We cannot hide it.
- An asteroid that does not pass may just be fainter than predicted. The program does not say that it is not there.

## Measuring again

`--again <lead>` downloads all the photos of the piece again from the archive, makes the squares again and measures with the same cut. The list of photos is `hunts/adopt-queue-photos.csv`: names, times and predicted places, from lists. The lead stands only if it passes again.
The whole number may change by one, because the files of the site are rounded.

## What came out

29 December 2026, with the cut of the rule. Nothing above changed. `uv run --locked python -X utf8 -m asteroids.alarm` makes the table, `hunts/daily-adopted.csv`. It ran twice, in separate runs, with the photos read from the disk, and the two tables are the same.

| Control, on the ten public asteroids | Passed | Tried |
| --- | --- | --- |
| **Answer key:** the ten come back | 10 | 10 |
| **Fakes** as bright as predicted | 280 | 280 |
| **Empty places** | 0 | 1,120 |
| **Photos in negative** | 0 | 1,120 |
| **Photos slid at random** | 1 | 1,000 |

- **False leads:** the worst control is 1 in 1,000. With 5 pieces a day that is about one false lead in 7 months. The limit was one a week. With 95% confidence it is below one in 5 weeks, if each try counts on its own. They do not quite, because they all come
  from the same ten squares of the sky.
- **The whole queue has 131 pieces**, so at 1 in 1,000 we expect 0.1 false leads in all of it.
- **The weakest of the ten is close to the cut:** 2022 MA1 has 7.3. A fainter one stays out, and that is not a mistake of the search.
- **The halves do the work.** Empty places reach a signal of 9.7 and the photos in negative 8.7, always from one part of the photos. Without the cut in each half there would be false leads.
- **Time:** 0.1 seconds for a piece of 60 photos, on one processor of this computer. Five pieces take less than a second, so a day of GitHub's 20 minutes is far away. Only `--again` needs the archive, for the 5 to 60 photos of one piece.
- **`--again` was tried without the internet:** the photos of 2018 RM2, read from the disk in place of the archive, give the same 26.43 as the file of the site. It has not been tried with the archive itself, because on this day the archive was failing and another
  search was using it.
- **What we saw of the queue:** nothing. On this day no piece had five answers.

## Changed on 29 December 2026, before any piece of the queue was measured

**Why.** When the queue was packed, the noise of the sums outside the circle went from 0.83 to 1.43. In the ten public asteroids it goes only from 0.87 to 1.07, so the table above says nothing about the noisier pieces. We made the ten louder on purpose: 1.25 times gives 3, 4 and 4 false
alarms in the three controls, and 1.64 times gives 22, 26 and 25, about 2%. With 5 noisy pieces a day that would be 0.8 false leads a week, too close to the limit.

**The change.** The program measures the noise of the sum with no drift, only at more than 10 arcseconds from the middle and where there is a measurement. When it is above 1, the signal of the whole and of each half is divided by it. When it is below 1, nothing changes. So the new
rule can only stop more, never let more through. The cut stays at 7 and 3.

**What we measure now, with the new rule:** the same controls, on the ten as they are and on the ten made 1.25 and 1.64 times louder. The limit is the same, one false lead a week, and it has to hold in the three.

**What came out, with the new rule.** Again in two separate runs, with the same table. This is the table in `hunts/daily-adopted.csv` now.

| The ten | Fakes found | Empty places | Negative | Slid at random |
| --- | --- | --- | --- | --- |
| as they are | 280 of 280 | 0 of 1,120 | 0 of 1,120 | 1 of 1,000 |
| 1.25 times louder | 280 of 280 | 0 of 1,120 | 0 of 1,120 | 1 of 1,000 |
| 1.64 times louder | 279 of 280 | 0 of 1,120 | 0 of 1,120 | 1 of 1,000 |

- The ten still come back, all of them. Only 2019 CE5 changes, from 10.1 to 9.4. In the louder rows this proves nothing, because there the asteroid was made brighter together with the noise. The fakes were not, so they are the test.
- The false leads stay at about one in 7 months, also in a noisy piece.
- Louder photos made here are not the same as a piece with something left of the stars, which can leave spots. The three controls cannot say how often that happens in the queue. That is one more reason to check every lead.

## Said more plainly: what the public can work out

"With some work", written above, is too mild. The memory of the robot is in the public branch `daily`, with the pieces measured each day. When all the pieces of a day give a lead, and we expect that on most days, that list already says which ones they are, with no work at all. The place where the orbit
puts each one is public too. What stays private is only what we measure: how far from that place the dot is, up to 3.5 arcseconds, and its drift. The program cannot do better, because it has to remember what it measured and the server already lists the finished pieces.

## Changed on 29 December 2026, by an order of the owner, before any piece of the queue was measured

The owner turned the search on, with three changes: what passes is **not a lead**. It is "a known asteroid, seen in an older photo", counted apart. There is one notice a week, with all of them together. And it does not go to the check by the AI: the code measures again, and that is enough.
Where this section and the ones above do not agree, this one counts. The cut does not change: 7, 3 in each half, 3.5 arcseconds, divided by the noise when it is above 1.

**1. The date comes first.** The program asks NASA/JPL for the first report of the asteroid, as it is on that day. If a photo of the piece is not older than that day, the sentence "older than its first report" is not true. Then the piece is left out, and nobody measures it.

**2. Two measures for each piece, by the program itself.**

- The first, with the squares of the site.
- The second, with every photo downloaded again from the archive and packed again by the same steps.
- **Every piece gets both, also when the first one says no.** A list of "the ones that wait for the second measure" would say in public which ones passed the first.

**3. The two agree** when they have the same photos, by number and by day, and
- both pass, the two signals differ by 0.5 or less, and the two dots are 1 arcsecond or less from each other in the middle of the time. Then it goes to `known`. Or
- both do not pass. Then it was looked at, and there is nothing to say.

Anything else is **"did not match"**: it is not in `known`, it stays in the memory with the numbers and without the name of the piece, and it counts in `left_out`. It is not tried again on its own. A session looks at it.

**What the second measure is good for.** It uses the same photos of the sky, so it catches a mistake of a file, of a computer or of the packing. It does not catch a dot that is in the photos and is not the asteroid. For that there is only the false alarm above: about one false in 7 months.

**4. The archive is asked gently.** One connection, one photo at a time, a pause of 1 second between them. When it does not answer, the program waits 30, 60 and 90 seconds, and then stops for the day.

**5. The time.** A photo took about 3 seconds when the queue was packed, and the pieces have 20 photos in the middle and 60 at most. After 14 minutes the program does not ask for another photo. A piece that would not fit in the time that is left is not begun, except the first one of the
day. What is not finished is done from the start on another day, behind the ones that were not tried yet. No photo is kept from one day to the next.

**6. What it writes.** `leads` is always empty. `known` has a name for each one, with a number that goes by the strength of the first signal among the pieces of that day, and may skip some. The two signals are whole numbers. Still no name of a piece, no place and no number of photos. `looked` counts only the
pieces with two measures that agree. The ones that wait, that did not match or that have an older report are in `left_out`, with the reason.

**7. The answer key for the second measure** is the known example, 2018 RM2, with the archive itself. It is done when the archive is free, and before the search is turned on.

## Changed on 29 December 2026, before any piece of the queue was measured: two lists for the date

What NASA/JPL calls the first observation is the first one that its orbit uses, and it can leave older reports out. So the program also asks the Minor Planet Center for every report it has of that asteroid, in its public list of observations. The first report is **the older of the two dates**. If one of
the two does not answer, the piece waits for another day. A report that somebody sent and that is still waiting there, or that was never tied to this asteroid, is in neither list. The sentence cannot know about that.

**What came out of the two lists, on 29 December 2026.** From lists only, for all the 131 pieces and the example. The two dates are the same for 131 of the 132. The other one is 2022 OQ16: NASA/JPL says 26 July 2022, and the Minor Planet Center has four reports of the night of 18 May 2017, from Pan-STARRS 1 in
Hawaii. Our photos of it are from June and July 2022, so the sentence is not true for it, and the program will leave it out. For the other 130 it is true on this day. The page of Adopt says only since when an asteroid is known, and nothing there has to change.

## The answer key of the second measure

- **29 December 2026, 15:18 to 15:25 UTC: no answer.** The known example, 2018 RM2, with the archive itself. The first of its 36 photos was asked for four times, with the pauses of the rule, and none came. The program stopped for the day after 7 minutes, wrote that the piece waits, and said nothing about the asteroid. So
  the way out for a silent archive was tried for real. The second measure was not, and the search stays off until it is.
- **29 December 2026, 15:51 to 17:13 UTC: no answer again.** One photo only, the first of 2018 RM2, asked for five times, at 15:51, 15:57, 16:08, 16:29 and 17:12, with longer pauses each time. The archive took the connection every time, and in 60 seconds the photo did not come. So there is still no second measure with the archive
  itself, and nothing here says anything about the asteroid.
- **29 December 2026, 17:46 to 17:51 UTC: the reason.** The archive is slow today, and we did not wait long enough. A list of folders took 10 seconds, the list of one night did not come in 60, and the same first photo of 2018 RM2 came whole, equal byte for byte to the one of 27 December, after **159 seconds**. Our limit was 60. It does
  not look like a block: the pages of the archive open in a second, there was no refusal, and the collection of Witness, on another computer, got photos of 9 places today and the same silence in 3.

## Changed on 29 December 2026, with no piece of the queue measured: 3 minutes for a photo

**The archive has up to 3 minutes to answer for each photo**, and no longer 1. The rest of point 4 stays: one connection, one photo at a time, the same pauses, four tries. Point 5 stays too: after 14 minutes no other photo is asked for, so the longest day has 17, below the 20 of the robot. On a day as slow as this one a piece does not fit, and
it waits for another day.

**The answer key runs without the 14 minutes**, only on this computer and only for 2018 RM2, because it is about the numbers and not about the time. What counts: two separate runs, each with its 36 photos downloaded again, and in each one the two measures match by point 2.

**`again.json` has two more fields**, by the new contract. `data` has every number of the answer in plain words: the two signals, the cut, and how much the two may differ. `about`, the names of the object, stays **empty**, because the name would say which piece it is. Nothing here is ever `soon`: an old photo does not lose its value
in days.

**What came out of the answer key on 29 December 2026: one run of two. The search stays off.**

| Run | Hours (UTC) | Photos from the archive | What it says |
| --- | --- | --- | --- |
| First | 17:52 to 18:25 | 36 of 36, equal byte for byte to the ones of 27 December (corrected below: 35, and one that does not exist) | **The two measures match:** signal 26.43 in the files of the site and 26.43 in the photos downloaded again, with the dot in the same place. 35 photos count in both |
| Second | 18:26 to 18:41 | none | The first photo did not come in four tries. No measure |
| Second, from the start | 19:12 to 20:11 | 27 of 36, all equal (corrected below: 26) | The 28th photo did not come in four tries. No measure |

- **What is missing:** one more separate run, with the 36 photos downloaded again and the two measures matching. The photos of the runs that stopped do not count for it. Nothing was asked for after 20:11 on this day.
- **What the archive was like:** most photos came in 2 or 3 seconds, and some took from 2 to 14 minutes, with our pauses. The slow ones were the same in both runs: the first two, and from the 24th on.
- With the 14 minutes of the robot, neither run would have finished the piece. On a day like this one the search would only say that the piece waits.

## Changed on 29 December 2026, by an order of the owner, with no piece of the queue measured: the second run may take days

Written and committed before the first photo of this run was asked for. **No limit changes:** the cut is still 7 and 3 in each half, and the two measures still have to agree within 0.5 in the signal and 1 arcsecond in the place, with the same photos.

**Why.** The archive answers well for most nights and very slowly for a few. In the two runs of today the slow ones were the same: 15 August, 29 August and 1 September 2018, eight photos of the 36. The other 28 came in 2 or 3 seconds. The owner had it measured again after that, on the same computer: the
network is fine, it does not look like a block, the archive ignores a request for part of a photo, and a slow photo does not send even its first byte. There the slow nights were 15 August and all from 29 August on.

**1. The second run may take several days.**

- Each photo that comes whole is kept in `cache/proof-2/`, with the hour and its sha256. The next day asks only for the ones that are missing.
- **It counts if** the 36 photos were downloaded again after this rule was committed, none comes from the first run or from the ones that stopped, and the two measures match by the rule above. The 27 photos of today do not count.
- The folder begins empty, and only `asteroids/proof.py` writes in it, only what the archive sends. The table `daily-adopted-proof.csv` has a line for each request, also for the ones with no answer.
- The measure reads each photo from the disk itself, and stops if the sum is not the one that was written when it came. It is made twice, in separate runs, and both have to give the same.
- The list of the 36 photos is now in the repository, `daily-adopted-example.csv`, rounded like the one of the queue, so anybody can repeat this. The first run used the numbers before rounding. With the old copies of the disk the rounded list gives 26.44 where the first run gave 26.43, and we saw
  that before this run began.
- **What it no longer shows:** that the archive gives a whole piece in one go. That is about time, and point 3 is about it.
- **Corrected on the same day, after the 28 photos of the fast nights were asked for and before anything was measured with them: the 36 are 35 photos and one that the archive does not have.** The list of the archive names `20180818367419`, of 18 August 2018, but there is no such photo. It said so on
  27 December, in the first run, and again now, and each time it did send another photo that we know it has. We wrote "36 of 36, equal byte for byte" for the first run, and "27 of 36" for the one that stopped: each of the two counted this empty answer as a photo. They were 35 photos and 26. The numbers of the measure do
  not change, because it already said that 35 photos count. So the second run is whole with **35 photos downloaded again and the same answer for the other one**, with its hour in the table. If the archive ever sends it, the two measures no longer have the same photos, and that is "did not match".

**What came out on 29 December 2026: the second run passed.** The rule was committed at 21:29 UTC, the program at 21:33:25, and the first photo was asked for at 21:33:38.

| What | Result |
| --- | --- |
| Photos | 35 of 35 downloaded again, from 21:33 to 21:45 UTC, one at a time. The archive said again that it does not have the other one. The table was committed before any measure |
| The files of the site | Signal 26.43, and 16.55 and 20.88 in the two halves |
| The photos downloaded again | Signal 26.44, and 16.56 and 20.88 in the two halves, with the dot in the same place |
| Measured twice, in separate runs, from the disk | Every number the same |
| The slow nights | 15 August: 102 and 92 seconds. 29 August: 141 and 106. 1 September: 33, 113, 47 and 13. All the others: from 2 to 7 |

The 35 photos are also equal, byte for byte, to the ones of 27 December. So the proof is whole with one day of requests: the other days were not needed. The same bytes and the same steps give the same number, so what this run shows is that the archive still sends these photos and that the program gets there from the start, and not a new fact about the asteroid.

For the last four photos, from 21:41 UTC, the daily robot was also asking this archive for the whole night, from GitHub: two connections in all, which is the most that we allow.

The 0.01 between the two signals is the rounding of the list, as said above.

**The search is on since 29 December 2026, 22:33 UTC.** The owner said yes after reading two points: the 35 photos and the answer "no such photo" for the other one, and the mark and the rounded strength of point 3, because a piece is measured only after five people answered. The sums of the 35 photos were also done again outside this project's sessions, by the Claude of the owner's chat, and they are the same. That is not a check by another person.

**2. How the archive is asked,** here and in the search of the day. This takes the place of the four tries of 3 minutes.

- One request at a time, and each photo has up to **10 minutes** in all. The program waits. It only asks again, inside those 10 minutes and after a pause, when the archive refuses or cuts the answer.
- In this run the fast nights come first, and the slow ones after. Each photo is asked for once a day at most. After three photos in a row with no answer the day is over.
- It ends on **11 January 2027**. If the run is not whole by then, we write why and stop. If the slow nights are still slow on 4 January, we prepare a short message to the people of the archive, with the nights and the times. The owner reads it and sends it. **Changed by the owner on the same day, at 19h30:** the run is whole, so there is no message on 4 January. We prepare one only if the search of the day stays stopped for seven days because of the archive. The notice of each Monday says how many times a data site did not answer.

**3. The second measure of the search has its own job on GitHub,** of up to **2 hours**, with one connection. It takes the place of the 14 minutes: with them, a piece with slow nights would never end. After 1 hour and 50 minutes no other photo is asked for. While it runs, the robot does not ask this archive for
anything else.

- **No photo is kept from one day to the next on GitHub,** and a piece that does not end is done again from the start. In a public repository other people can open what a job keeps.
- **Nothing of the queue goes to a public place, not a photo and not a name.** The squares are made in a folder that GitHub does not publish. The memory in the branch `daily`, which had the names of the pieces already measured, now has a mark in place of each name.
- **What a mark can and cannot do.** The name is not there to be read. But the list of the pieces is public, because the page needs it, so with some work anybody can make the 131 marks and compare. Only a secret key would stop that, and this project keeps none.
- **The strength of the dot** goes with each known asteroid, rounded, because the contract of the robot asks for a number. The squares of the queue are on the site, because the page draws them. So the same work, a measure of the 131 pieces, tells which ones have that number.
