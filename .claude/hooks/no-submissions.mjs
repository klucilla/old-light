// Nothing leaves this project by itself: findings go to the Minor Planet Center and to the Transient Name Server
// only through their web forms, sent by the owner. This hook stops commands and code that carry the addresses that
// receive real reports. The test addresses pass, and so do searches. README.md, next to this file, lists examples of both.
//
// It is a barrier against mistakes, not a perfect lock: an address built in a clever enough way can still get past it.
// The patterns below are written with [_] and [-] so that this file does not carry the addresses either.
import { readFileSync, statSync } from 'node:fs';
import { extname, isAbsolute, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

// https://www.minorplanetcenter.net/iau/info/commandlinesubmissions.html lists the endings obs, xml and psv,
// each one with a twin for tests. No key is needed, so a single wrong command would be a real report.
const MPC = /submit[_](?:obs|xml|psv)(?!_test(?![a-z0-9]))/i;
const MPC_ANY = /minorplanetcenter\.net\/(?:[a-z0-9_-]+\/)*submit[_](?![a-z0-9]+_test(?![a-z0-9]))/i;
// Once the pieces are put together there is no space after the address, so the end of the word cannot be checked.
const MPC_JOINED = /submit[_](?:obs|xml|psv)(?!_test)/i;
const MPC_BUILT = /submit[_][$%{<]/i;

// https://www.wis-tns.org/content/tns-newsfeed: everything that writes is under api, then set. Searches are under get.
// https://www.wis-tns.org/content/tns-getting-started gives the practice site, https://sandbox.wis-tns.org.
// Data files have thousands of letters and digits with no space. The names before the address are looked for only from where
// a word starts, or by hand in hostBefore: a pattern that tries again at every letter takes minutes there.
const TNS_WRITE =
  /api\/+(?:set(?![a-z0-9])(?:\/+[a-z0-9-]+)?|bulk[-]report(?!-reply)|file[-]upload)|bulk[-]report(?!-reply|s)|prop[-]period/gi;
const TNS_HOST = /(?:(?<![a-z0-9-]\.?)(?:[a-z0-9-]+\.)+)?wis-tns\.(?:org|weizmann\.ac\.il)|(?<![a-z0-9-])[a-z0-9-]+-tns\.weizmann\.ac\.il/gi;
const PRACTICE = /^sandbox[.-]/i;

const decode = (s) => s.replace(/%([0-9a-f]{2})/gi, (_, h) => String.fromCharCode(parseInt(h, 16)));
/** The same text as a program would join it: no quotes, plus signs, spaces, line breaks or escapes between the pieces. */
const joined = (s) => decode(s).replace(/\\u002f/gi, '/').replace(/["'`+\s\\^]/g, '');

/** The name of the site just before the address that starts at `at`, or an empty text. */
function hostBefore(text, at, from = 0) {
  let end = at;
  while (end > from && text[end - 1] === '/') end--;
  if (end === at) return '';
  let start = end;
  while (start > from && /[a-z0-9.-]/i.test(text[start - 1])) start--;
  return text.slice(start, end);
}

function mpc(text) {
  const whole = [text, decode(text)];
  if (whole.some((t) => MPC.test(t) || MPC_ANY.test(t)) || MPC_JOINED.test(joined(text))) return 'an address of the Minor Planet Center that receives real reports';
  if (MPC_BUILT.test(text) && /minorplanetcenter/i.test(text)) return 'an address of the Minor Planet Center built from pieces';
  return null;
}

function tns(text) {
  for (const t of [text, decode(text), joined(text)]) {
    const hosts = t.match(TNS_HOST) ?? [];
    let from = 0;
    for (const match of t.matchAll(TNS_WRITE)) {
      const [found] = match, host = /^api/i.test(found) ? hostBefore(t, match.index) : '';
      const whole = host === hostBefore(t, match.index, from); // false when the last find ends inside this name
      from = match.index + found.length;
      if (whole && PRACTICE.test(host) && /tns/i.test(host)) continue; // this very address is the practice site
      if (/tns/i.test(host)) return 'the address of the Transient Name Server that receives real reports';
      const clearly = /bulk[-]report|prop[-]period/i.test(host + found);
      if (!clearly && !hosts.length) continue; // some other service with the same words
      if (!hosts.length || hosts.some((h) => !PRACTICE.test(h))) return 'the part of the Transient Name Server API that receives real reports';
    }
  }
  return null;
}

/** Says why a text would send a real report, or null when it is fine. */
export const reason = (text) => mpc(text) ?? tns(text);

/** Notes and pages for people may name the addresses. Anything else counts as code. */
export const isProse = (path) => ['.md', '.markdown', '.pdf', '.png', '.jpg', '.webp'].includes(extname(path).toLowerCase());
const RUNS = /\.(?:py|ipynb|js|mjs|cjs|ts|mts|sh|bash|ps1|psm1|bat|cmd|rb|pl|php|r|sql|toml|cfg|ini|ya?ml|json|txt|curl|http)$/i;

function read(path) {
  try {
    return statSync(path).size < 4e6 ? readFileSync(path, 'utf8') : '';
  } catch {
    return '';
  }
}

const strings = (v) => (typeof v === 'string' ? [v] : v && typeof v === 'object' ? Object.values(v).flatMap(strings) : []);

/** Takes what Claude Code is about to do and says why it must not happen, or null. */
export function check({ tool_name: tool = '', tool_input: input = {}, cwd = '.' }) {
  const at = (p) => (isAbsolute(p) ? p : resolve(cwd, p));
  const file = input.file_path ?? input.notebook_path;
  if (/^(?:Write|Edit|MultiEdit|NotebookEdit)$/.test(tool)) {
    if (file && isProse(file)) return null;
    const why = reason(strings(input).join('\n'));
    if (why) return why;
    // An edit may finish an address that the file already had by half.
    if (tool !== 'Edit' || !file) return null;
    const now = read(at(file)), { old_string: a = '', new_string: b = '', replace_all: all } = input;
    return reason(all ? now.split(a).join(b) : now.replace(a, () => b));
  }
  const text = strings(input).join('\n');
  const why = reason(text);
  if (why) return why;
  if (!/^(?:Bash|PowerShell|Monitor)$|terminal|powershell/i.test(tool)) return null;
  // Programs named in the command: the address may be inside them.
  const words = text.match(/"[^"\n]+"|'[^'\n]+'|[^\s"'`;|&<>()=]+/g) ?? [];
  const names = new Set(words.map((w) => w.replace(/^["']|["']$/g, '')).filter((w) => RUNS.test(w)));
  for (const name of [...names].slice(0, 40)) {
    const inside = reason(read(at(name.replace(/^\/([a-z])\//i, '$1:/'))));
    if (inside) return `${inside}, inside ${name}`;
  }
  return null;
}

/** The words that the session and the owner read. */
export const message = (why) =>
  `Blocked by Old Light: this has ${why}. Nothing was sent. ` +
  'Put the finding in modules/<folder>/drafts/, in the format of the official site, and tell luz-0-maestro: the owner sends it through the form. ' +
  'For tests use the addresses that end in _test or the sandbox site. Do not look for a way around this.';

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  let why;
  try {
    why = check(JSON.parse(readFileSync(0, 'utf8')));
  } catch (error) {
    why = `something this hook could not read (${error.message})`;
  }
  if (why) {
    console.error(message(why));
    process.exitCode = 2; // 2 stops the tool and shows the message
  }
}
