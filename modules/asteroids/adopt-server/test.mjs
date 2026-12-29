/** Against the Worker on this PC. First `npm run db` and `npm run dev`, then `npm test`. It empties the local database. */
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { before, test } from 'node:test';
import pieces from './src/pieces.json' with { type: 'json' };

const [FULL, ONCE, NEVER] = pieces;

const API = `http://localhost:${process.env.PORT ?? 8787}`, PAGE = 'http://localhost:5184';
const sql = (command) =>
  JSON.parse(execFileSync(process.execPath, ['node_modules/wrangler/bin/wrangler.js', 'd1', 'execute', 'old-light-adopt', '--local', '--json', '--command', command], { encoding: 'utf8' }))[0].results;
const post = (body, origin = PAGE) =>
  fetch(`${API}/answer`, { method: 'POST', headers: { 'content-type': 'application/json', origin }, body: typeof body === 'string' ? body : JSON.stringify(body) });
const list = async () => (await fetch(`${API}/done`, { headers: { origin: PAGE } })).json();
const done = async () => (await list()).done;

before(() => sql('DELETE FROM answers; DELETE FROM said; DELETE FROM links'));

test('keeps five answers and no more, also when they arrive together', async () => {
  assert.deepEqual(await done(), []);
  const all = await Promise.all(Array.from({ length: 9 }, (_, i) => post({ piece: FULL, seen: i % 2 === 0 }).then((r) => r.json())));
  assert.equal(all.filter((a) => a.kept).length, 5);
  assert.deepEqual(all.filter((a) => a.kept).map((a) => a.look).sort(), [1, 2, 3, 4, 5]); // each one gets their own number
  assert.deepEqual(await done(), [FULL]);
});

test('the table has the piece, the answer and the time, and nothing else', () => {
  const [row] = sql('SELECT * FROM answers LIMIT 1');
  assert.deepEqual(Object.keys(row), ['piece', 'seen', 'at']);
  assert.match(row.at, /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/);
});

test('refuses what the page does not send', async () => {
  for (const body of [{ piece: 'nothing', seen: true }, { piece: NEVER, seen: 'yes' }, { piece: NEVER }, '[', 'x'.repeat(5000), 'null']) assert.equal((await post(body)).status, 400);
  assert.equal((await post({ piece: NEVER, seen: true }, 'https://example.com')).status, 403);
  assert.equal(sql(`SELECT count(*) AS n FROM answers WHERE piece = '${NEVER}'`)[0].n, 0);
});

test('extra fields never reach the database', async () => {
  assert.deepEqual(await (await post({ piece: ONCE, seen: false, name: 'x' })).json(), { kept: true, look: 1 });
  assert.deepEqual(Object.keys(sql(`SELECT * FROM answers WHERE piece = '${ONCE}'`)[0]), ['piece', 'seen', 'at']);
});

test('says how many people answered, and never what they answered', async () => {
  const all = await list();
  assert.deepEqual(all, { done: [FULL], looks: { [FULL]: 5, [ONCE]: 1 } });
  assert.doesNotMatch(JSON.stringify(all), /seen|true|false/);
});

test('answers the browser about who may ask', async () => {
  const ask = (origin) => fetch(`${API}/answer`, { method: 'OPTIONS', headers: { origin } });
  assert.equal((await ask(PAGE)).headers.get('access-control-allow-origin'), PAGE);
  assert.equal((await ask('https://example.com')).headers.get('access-control-allow-origin'), null);
});

const say = (body, origin = PAGE) =>
  fetch(`${API}/say`, { method: 'POST', headers: { 'content-type': 'application/json', origin }, body: typeof body === 'string' ? body : JSON.stringify(body) });
const heard = async () => (await fetch(`${API}/said`, { headers: { origin: PAGE } })).json();

test('counts what people say, and shows only links to known places', async () => {
  const about = 'findings/a-name';
  const all = await Promise.all([...Array.from({ length: 6 }, () => say({ about, say: 'flaw' })), say({ about, say: 'published' }), say({ about: 'stars/mira', say: 'liked' }), say({ about: 'home', say: 'lost' })]);
  for (const r of all) assert.deepEqual([r.status, await r.json()], [200, { heard: true }]);
  for (const link of ['https://doi.org/10.1000/1', 'https://doi.org/10.1000/1', 'https://ui.adsabs.harvard.edu/abs/1', 'https://doi.org.example.com/x', 'https://example.com/doi.org']) assert.equal((await say({ about, say: 'published', link })).status, 200);
  assert.deepEqual(await heard(), {
    [about]: { flaw: 6, published: 6, links: ['https://doi.org/10.1000/1', 'https://ui.adsabs.harvard.edu/abs/1'], 'other links': 2 },
    home: { lost: 1 },
    'stars/mira': { liked: 1 },
  });
});

test('refuses any other word, page or link', async () => {
  const about = 'findings/refused', good = 'https://doi.org/1';
  for (const body of [
    { about, say: 'liked' }, { about, say: '' }, { about, say: 'flaw', link: good }, { about: 'stars/x', say: 'flaw' }, { about: 'other/x', say: 'liked' }, { about: 'stars/X y', say: 'liked' }, { about: `stars/${'x'.repeat(61)}`, say: 'liked' },
    { about: ['findings/refused'], say: 'flaw' }, { about, say: 'published', link: 'http://doi.org/1' }, { about, say: 'published', link: 'javascript:alert(1)' }, { about, say: 'published', link: 'https://me:secret@doi.org/1' },
    { about, say: 'published', link: `https://doi.org/${'x'.repeat(300)}` }, { about, say: 'published', link: 7 }, { about, say: 'published', link: '' }, 'null', '[', 'x'.repeat(5000),
  ]) assert.equal((await say(body)).status, 400, JSON.stringify(body));
  assert.equal((await say({ about, say: 'flaw' }, 'https://example.com')).status, 403);
  assert.equal((await heard())[about], undefined);
});

test('keeps only the page, the word, the number and the day', async () => {
  await say({ about: 'findings/kept', say: 'published', link: 'https://arxiv.org/abs/1', name: 'x' });
  assert.deepEqual(Object.keys(sql("SELECT * FROM said WHERE about = 'findings/kept'")[0]), ['about', 'say', 'n', 'last']);
  const [row] = sql("SELECT * FROM links WHERE about = 'findings/kept'");
  assert.deepEqual(Object.keys(row), ['about', 'link', 'day']);
  assert.match(row.day, /^\d{4}-\d\d-\d\d$/);
});

test('nobody can fill the database', async () => {
  sql("INSERT INTO said (rowid, about, say, n, last) VALUES (4000, 'findings/full', 'flaw', 9999, '2026-01-01')");
  sql("INSERT INTO links (rowid, about, link, day) VALUES (1000, 'findings/full', 'https://doi.org/full', '2026-01-01')");
  for (const word of [{ about: 'findings/one-more', say: 'flaw' }, { about: 'findings/full', say: 'flaw' }, { about: 'findings/a-name', say: 'published', link: 'https://doi.org/late' }]) assert.equal((await say(word)).status, 200); // the page needs no bad news
  const now = await heard();
  assert.equal(now['findings/one-more'], undefined);
  assert.deepEqual(now['findings/full'], { flaw: 9999, links: ['https://doi.org/full'] });
  assert.equal(now['findings/a-name'].published, 7); // what is there still counts
  assert.equal(now['findings/a-name'].links.length, 2);
});
