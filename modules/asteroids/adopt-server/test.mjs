/** Against the Worker on this PC. First `npm run db` and `npm run dev`, then `npm test`. It empties the local database. */
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { before, test } from 'node:test';

const API = 'http://localhost:8787', PAGE = 'http://localhost:5184';
const sql = (command) =>
  JSON.parse(execFileSync(process.execPath, ['node_modules/wrangler/bin/wrangler.js', 'd1', 'execute', 'old-light-adopt', '--local', '--json', '--command', command], { encoding: 'utf8' }))[0].results;
const post = (body, origin = PAGE) =>
  fetch(`${API}/answer`, { method: 'POST', headers: { 'content-type': 'application/json', origin }, body: typeof body === 'string' ? body : JSON.stringify(body) });
const done = async () => (await (await fetch(`${API}/done`, { headers: { origin: PAGE } })).json()).done;

before(() => sql('DELETE FROM answers'));

test('keeps five answers and no more, also when they arrive together', async () => {
  assert.deepEqual(await done(), []);
  const all = await Promise.all(Array.from({ length: 9 }, (_, i) => post({ piece: '2020-rr2', seen: i % 2 === 0 }).then((r) => r.json())));
  assert.equal(all.filter((a) => a.kept).length, 5);
  assert.deepEqual(await done(), ['2020-rr2']);
});

test('the table has the piece, the answer and the time, and nothing else', () => {
  const [row] = sql('SELECT * FROM answers LIMIT 1');
  assert.deepEqual(Object.keys(row), ['piece', 'seen', 'at']);
  assert.match(row.at, /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/);
});

test('refuses what the page does not send', async () => {
  for (const body of [{ piece: 'nothing', seen: true }, { piece: '2019-pj', seen: 'yes' }, { piece: '2019-pj' }, '[', 'x'.repeat(5000), 'null']) assert.equal((await post(body)).status, 400);
  assert.equal((await post({ piece: '2019-pj', seen: true }, 'https://example.com')).status, 403);
  assert.equal(sql("SELECT count(*) AS n FROM answers WHERE piece = '2019-pj'")[0].n, 0);
});

test('extra fields never reach the database', async () => {
  assert.deepEqual(await (await post({ piece: '2019-ce5', seen: false, name: 'x' })).json(), { kept: true });
  assert.deepEqual(Object.keys(sql("SELECT * FROM answers WHERE piece = '2019-ce5'")[0]), ['piece', 'seen', 'at']);
});

test('answers the browser about who may ask', async () => {
  const ask = (origin) => fetch(`${API}/answer`, { method: 'OPTIONS', headers: { origin } });
  assert.equal((await ask(PAGE)).headers.get('access-control-allow-origin'), PAGE);
  assert.equal((await ask('https://example.com')).headers.get('access-control-allow-origin'), null);
});
