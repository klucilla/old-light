# The small server of "Adopt an asteroid"

A Cloudflare Worker and a D1 database. It has one job: to know which asteroids five people have already looked at, so that they leave the page.

**It is not published.** It runs only on this PC until the owner says yes.

## What it keeps

One table, `answers`, with three columns: which asteroid (`piece`), yes or no (`seen`) and the time (`at`). No name, no e-mail, no IP address. The name on the certificate never leaves the visitor's device. The Worker writes no log, and its observability is off.

## What it answers

| Request | Answer |
| --- | --- |
| `GET /done` | `{"done": ["2019-pj"]}`, the asteroids with five answers |
| `POST /answer` with `{"piece": "2019-pj", "seen": true}` | `{"kept": true}`, or `false` when it already had five |

It takes only the asteroids in `src/pieces.json` (the 93 near Earth, then the 42 of the main belt, which the page opens by itself when the 93 are complete), and only requests from the site. In `npm run dev` it also takes requests from this PC.

## Try it

```powershell
npm ci
npm run db      # makes the local database
npm run dev     # http://localhost:8787
npm test        # in another window, with the server on. It leaves its own answers in the local database
```

Then open the site with `VITE_ADOPT_API=http://localhost:8787`. With no address, or with the server off, the page works the same way: the answers wait on the visitor's device and go on the next visit.

## Before it goes on air

- The owner logs in with `npx wrangler login`. No key goes into a file, a log, a pull request or a chat.
- Check that the account is on the free Workers plan.
- Make only one Worker and one database, with names that begin with `old-light`, and touch nothing else in the account.
- Put the id of the new database in `wrangler.jsonc`. It is all zeros today.

## Known limits

- Without keeping IP addresses, the server cannot tell five people from one person who answers five times. One device does it only once, but a program could do it. An answer is only a clue: every "yes" is tested before anything goes to `claims/`.
- Each visit reads the whole table of answers. With 135 asteroids and five answers each, that is at most 675 rows a visit.
