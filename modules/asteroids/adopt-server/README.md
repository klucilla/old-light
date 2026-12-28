# The small server of "Adopt an asteroid"

A Cloudflare Worker and a D1 database. It has one job: to know which asteroids five people have already looked at, so that they leave the page.

**On air since 28 December 2026**, with the owner's yes: https://old-light-adopt.old-light.workers.dev. Nobody publishes a new version without asking the owner.

## What it keeps

One table, `answers`, with three columns: which asteroid (`piece`), yes or no (`seen`) and the time (`at`). No name, no e-mail, no IP address. The name on the certificate never leaves the visitor's device. The Worker writes no log, and its observability is off.

## What it answers

| Request | Answer |
| --- | --- |
| `GET /done` | `{"done": ["2019-pj"]}`, the asteroids with five answers |
| `POST /answer` with `{"piece": "2019-pj", "seen": true}` | `{"kept": true}`, or `false` when it already had five |

It takes only the asteroids in `src/pieces.json` (the 89 near Earth, then the 42 of the main belt, which the page opens by itself when the 89 are complete), and only requests from the site. In `npm run dev` it also takes requests from this PC.

## Try it

```powershell
npm ci
npm run db      # makes the local database
npm run dev     # http://localhost:8787
npm test        # in another window, with the server on. It leaves its own answers in the local database
```

Then open the site with `VITE_ADOPT_API=http://localhost:8787`. With no address, or with the server off, the page works the same way: the answers wait on the visitor's device and go on the next visit.

## To publish a new version

- The owner says yes and logs in with `npx wrangler login`. No key goes into a file, a log, a pull request or a chat. Log out at the end, with `npx wrangler logout`.
- Check that the account is on the free Workers plan.
- There is only one Worker and one database, both called `old-light-adopt`. Touch nothing else in the account.
- `npm test` on the PC first, then `npx wrangler deploy`. A change in `schema.sql` goes with `npx wrangler d1 execute old-light-adopt --remote --file schema.sql`.

## Known limits

- Without keeping IP addresses, the server cannot tell five people from one person who answers five times. One device does it only once, but a program could do it. An answer is only a clue: every "yes" is tested before anything goes to `claims/`.
- Each visit reads the whole table of answers. With 131 asteroids and five answers each, that is at most 655 rows a visit.
