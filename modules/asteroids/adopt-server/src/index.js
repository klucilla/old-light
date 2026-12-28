/**
 * Keeps the answers of "Adopt an asteroid": the piece, yes or no, and the time. The page works without it.
 *
 *   GET  /done     { "done": ["2020-rr2"], "looks": { "2020-rr2": 5, "2019-pj": 1 } }   who has five answers, and how many each one has
 *   POST /answer   { "piece": "2019-pj", "seen": true }  gives  { "kept": true, "look": 2 }   this was the second answer
 *
 * It says how many people answered, and never what they answered: the next one has to look with their own eyes.
 */
import pieces from './pieces.json' with { type: 'json' };

const ENOUGH = 5; // people for each piece
const SITES = ['https://oldlight.refute.science'];
const LOCAL = /^http:\/\/(localhost|127\.0\.0\.1):\d+$/;
const KNOWN = new Set(pieces);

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
