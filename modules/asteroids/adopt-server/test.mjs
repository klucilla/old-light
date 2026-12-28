/** Against the Worker on this PC. First `npm run db` and `npm run dev`, then `npm test`. It empties the local database. */
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { before, test } from 'node:test';
import pieces from './src/pieces.json' with { type: 'json' };

const [FULL, ONCE, NEVER] = pieces;

const API = 'http://localhost:8787', PAGE = 'http://localhost:5184';
const sql = (command) =>
  JSON.parse(execFileSync(process.execPath, ['node_modules/wrangler/bin/wrangler.js', 'd1', 'execute', 'old-light-adopt', '--local', '--json', '--command', command], { encoding: 'utf8' }))[0].results;
const post = (body, origin = PAGE) =>
  fetch(`${API}/answer`, { method: 'POST', headers: { 'content-type': 'application/json', origin }, body: typeof body === 'string' ? body : JSON.stringify(body) });
const list = async () => (await fetch(`${API}/done`, { headers: { origin: PAGE } })).json();
const done = async () => (await list()).done;

before(() => sql('DELETE FROM answers'));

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
