/**
 * Keeps the answers of "Adopt an asteroid": the piece, yes or no, and the time. The page works without it.
 *
 *   GET  /done     { "done": ["2020-rr2"], "looks": { "2020-rr2": 5, "2019-pj": 1 } }   who has five answers, and how many each one has
 *   POST /answer   { "piece": "2019-pj", "seen": true }  gives  { "kept": true, "look": 2 }   this was the second answer
 *
 * It says how many people answered, and never what they answered: the next one has to look with their own eyes.
 *
 * And what a visitor says with one tap about a page of the site, as a number that goes up by one:
 *
 *   POST /say      { "about": "findings/some-name", "say": "published", "link": "https://doi.org/..." }  gives  { "heard": true }
 *   GET  /said     { "findings/some-name": { "published": 2, "links": ["https://doi.org/..."], "other links": 1 } }
 *
 * The link is optional. /said shows only the links to known places of astronomy: what else people paste is for the owner to read.
 */
import pieces from './pieces.json' with { type: 'json' };

const ENOUGH = 5; // people for each piece
const SITES = ['https://oldlight.refute.science'];
const LOCAL = /^http:\/\/(localhost|127\.0\.0\.1):\d+$/;
const KNOWN = new Set(pieces);

const WORDS = { findings: ['flaw', 'other', 'published'], pages: ['liked', 'lost', 'broken'] };
const PAGE = /^(home|today|adopt|findings|(findings|planets|witness|stars|asteroids|worlds)(\/[a-z0-9][a-z0-9-]{0,59})?)$/;
const PLACES = ['doi.org', 'arxiv.org', 'adsabs.harvard.edu', 'wis-tns.org', 'minorplanetcenter.net', 'astronomerstelegram.org', 'cbat.eps.harvard.edu', 'iopscience.iop.org', 'aanda.org', 'academic.oup.com', 'exoplanetarchive.ipac.caltech.edu', 'exoplanet.eu', 'ztf.caltech.edu', 'cds.unistra.fr'];
const MOST = { rows: 4000, taps: 9999, links: 1000, linksOfOne: 20 }; // so that nobody can fill the database

const reply = (origin, status, body, headers = {}) =>
  new Response(body === undefined ? null : JSON.stringify(body), {
    status,
    headers: {
      ...(body === undefined ? {} : { 'content-type': 'application/json' }),
      ...(origin ? { 'access-control-allow-origin': origin } : {}),
      vary: 'Origin',
      'cache-control': 'no-store',
      ...headers,
    },
  });

/** The body, or null when it is too long or is not what the page sends. */
async function answerIn(request) {
  if (Number(request.headers.get('content-length') ?? 0) > 200) return null;
  const text = await request.text();
  if (text.length > 200) return null;
  try {
    const { piece, seen } = JSON.parse(text);
    return KNOWN.has(piece) && typeof seen === 'boolean' ? { piece, seen } : null;
  } catch {
    return null;
  }
}

/** What a visitor said, or null when the page does not send that. */
async function wordIn(request) {
  if (Number(request.headers.get('content-length') ?? 0) > 600) return null;
  const text = await request.text();
  if (text.length > 600) return null;
  try {
    const { about, say, link } = JSON.parse(text);
    if (typeof about !== 'string' || !PAGE.test(about) || !WORDS[about.startsWith('findings/') ? 'findings' : 'pages'].includes(say)) return null;
    if (link === undefined) return { about, say };
    if (say !== 'published' || typeof link !== 'string' || link.length > 300) return null;
    const url = new URL(link);
    return url.protocol === 'https:' && !url.username && !url.password ? { about, say, link: url.href } : null;
  } catch {
    return null;
  }
}
const known = (link) => {
  const { hostname } = new URL(link);
  return PLACES.some((place) => hostname === place || hostname.endsWith(`.${place}`));
};
/** Every word and how many people said it. `last` is the day, and only the owner sees it in the database. */
async function said(env) {
  const [{ results: words }, { results: links }] = await env.DB.batch([
    env.DB.prepare('SELECT about, say, n FROM said ORDER BY about, say'),
    env.DB.prepare('SELECT about, link FROM links ORDER BY rowid'),
  ]);
  const all = {};
  for (const { about, say, n } of words) (all[about] ??= {})[say] = n;
  for (const { about, link } of links) {
    const one = (all[about] ??= {});
    if (known(link)) (one.links ??= []).push(link);
    else one['other links'] = (one['other links'] ?? 0) + 1;
  }
  return all;
}

async function route(request, env, origin) {
  const { pathname } = new URL(request.url);
  if (request.method === 'OPTIONS')
    return reply(origin, 204, undefined, { 'access-control-allow-methods': 'GET, POST', 'access-control-allow-headers': 'content-type', 'access-control-max-age': '86400' });
  if (request.method === 'GET' && pathname === '/done') {
    const { results } = await env.DB.prepare('SELECT piece, count(*) AS n FROM answers GROUP BY piece').all();
    return reply(origin, 200, { done: results.filter((r) => r.n >= ENOUGH).map((r) => r.piece), looks: Object.fromEntries(results.map((r) => [r.piece, r.n])) }, { 'cache-control': 'public, max-age=60' });
  }
  if (request.method === 'POST' && pathname === '/answer') {
    if (!origin) return reply(null, 403, { error: 'only from the site' });
    const got = await answerIn(request);
    if (!got) return reply(origin, 400, { error: 'not an answer' });
    // The sixth answer is not kept, also when two arrive together
    // The two go together, so nobody comes in between and each person gets the right number
    const [{ meta }, { results }] = await env.DB.batch([
      env.DB.prepare('INSERT INTO answers (piece, seen, at) SELECT ?1, ?2, ?3 WHERE (SELECT count(*) FROM answers WHERE piece = ?1) < ?4')
        .bind(got.piece, got.seen ? 1 : 0, new Date().toISOString().slice(0, 19) + 'Z', ENOUGH),
      env.DB.prepare('SELECT count(*) AS n FROM answers WHERE piece = ?1').bind(got.piece),
    ]);
    const kept = meta.changes === 1;
    return reply(origin, 200, kept ? { kept, look: results[0].n } : { kept });
  }
  if (request.method === 'GET' && pathname === '/said') return reply(origin, 200, await said(env));
  if (request.method === 'POST' && pathname === '/say') {
    if (!origin) return reply(null, 403, { error: 'only from the site' });
    const got = await wordIn(request);
    if (!got) return reply(origin, 400, { error: 'not a word we know' });
    const today = new Date().toISOString().slice(0, 10);
    // No row is ever deleted, so the last row number is also how many there are, and it costs one read
    const all = [env.DB.prepare(`INSERT INTO said (about, say, n, last) SELECT ?1, ?2, 1, ?3
      WHERE coalesce((SELECT max(rowid) FROM said), 0) < ?4 OR EXISTS (SELECT 1 FROM said WHERE about = ?1 AND say = ?2)
      ON CONFLICT (about, say) DO UPDATE SET n = n + 1, last = excluded.last WHERE n < ?5`).bind(got.about, got.say, today, MOST.rows, MOST.taps)];
    if (got.link) all.push(env.DB.prepare(`INSERT OR IGNORE INTO links (about, link, day) SELECT ?1, ?2, ?3
      WHERE coalesce((SELECT max(rowid) FROM links), 0) < ?4 AND (SELECT count(*) FROM links WHERE about = ?1) < ?5`).bind(got.about, got.link, today, MOST.links, MOST.linksOfOne));
    await env.DB.batch(all);
    return reply(origin, 200, { heard: true });
  }
  return reply(origin, 404, { error: 'nothing here' });
}

export default {
  async fetch(request, env) {
    const from = request.headers.get('origin') ?? '';
    const origin = SITES.includes(from) || (env.LOCAL === 'yes' && LOCAL.test(from)) ? from : null;
    try {
      return await route(request, env, origin);
    } catch {
      return reply(origin, 503, { error: 'try again later' }); // without a word about the visitor or the error
    }
  },
};
