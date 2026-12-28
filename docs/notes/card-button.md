# Does "a different night for each visitor" fit the free plan?

Measured on 28 December 2026, before building anything. The question is the owner's: the button that searches for asteroids on the visitor's graphics card, with a piece of sky for each visitor and none repeated.

**Decided on the same day:** the page Today comes first. The button waits until it is on air with its five stories.

**Short answer.** It fits. What limits it is the room for the photos, not the server. But the visitor's card would add almost no computing power, because the slow part is the download of the photos, and that stays with us.

## What one search weighs

The night on the site today: 144 photos of 304 by 184 pixels, 1.50 MB as it travels. A card searches it in 0.23 seconds ([README](../../modules/asteroids/README.md)).

## The limits

| What | Free limit | One search uses | So it allows |
| --- | --- | --- | --- |
| Room on the site | 500 MB, our own rule. The site has 39 MB, and we keep 61 for the daily photos | 1.50 MB | about 266 pieces at the same time |
| Traffic of GitHub Pages | 100 GB a month, a soft limit | 1.50 MB | about 66,000 searches a month |
| Requests to the Worker | 100,000 a day | 4 at most: the list, the answer, and the two questions the browser asks first | 25,000 searches a day |
| Rows read in the database | 5 million a day | 266, with one row for each piece | about 18,000 searches a day |
| Rows written | 100,000 a day | 3 at most | about 33,000 searches a day |

The plan in [`next-phase.md`](../next-phase.md) gives each piece to two people. So 266 pieces are enough for 532 searches, and then a new batch has to be made.

"Adopt an asteroid" shares the same limits. With its 131 asteroids complete, one visit reads about 1,320 rows, which allows about 3,800 visits a day.

## What a batch costs us

One square of the camera, with about 50 photos in one night, is a download of about 350 MB and gives 56 to 67 pieces of the size above. A batch of 266 pieces is 4 or 5 squares, less than 2 GB, with two connections.

## What the visitor's card really adds

One card does a piece in 0.23 seconds, so 266 pieces take about one minute on a single PC. Two volunteers for each piece would do the same minute of work. The reason to have the button is to take part, and to have more eyes on the result. It is not more computing power, and the site should not say that it is.

## Not measured

- How many nights in the archive have 45 photos or more of the same field. The count was too heavy for the archive, which stopped answering while it ran, and it was not repeated. The rule of the [twenty pieces](https://github.com/klucilla/old-light/pull/32) names four fields on two nights of February 2019. That is up to 512 squares of the camera, or some 30,000 pieces, enough to start.
- Phones and weak cards. The 0.23 seconds are from a Radeon RX 7800 XT.

## Sources, read on 28 December 2026

- [Limits of Cloudflare Workers](https://developers.cloudflare.com/workers/platform/limits/) and [prices of the database D1](https://developers.cloudflare.com/d1/platform/pricing/)
- [Limits of GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)
