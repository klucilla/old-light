/** What the page says about the night of a city, in the two languages. The numbers come from `heaven.ts`. */
import type { Lang, Text } from '../shared/types';
import { up, DARKER, DAY, LOW, MINUTE, type Here, type Tonight, type Window } from './heaven.ts';
import type { Body } from '../scenes/sky/planets.ts';

export type City = [zone: string, lat: number, lon: number, en: string, pt: string];
export interface Figure { name: Text; lines: number[][] }

export const BODY: Record<Body, Text> = {
  moon: { en: 'Moon', pt: 'Lua' }, mercury: { en: 'Mercury', pt: 'Mercúrio' }, venus: { en: 'Venus', pt: 'Vênus' },
  mars: { en: 'Mars', pt: 'Marte' }, jupiter: { en: 'Jupiter', pt: 'Júpiter' }, saturn: { en: 'Saturn', pt: 'Saturno' },
};
const SIDES: Text[] = [
  { en: 'north', pt: 'norte' }, { en: 'northeast', pt: 'nordeste' }, { en: 'east', pt: 'leste' }, { en: 'southeast', pt: 'sudeste' },
  { en: 'south', pt: 'sul' }, { en: 'southwest', pt: 'sudoeste' }, { en: 'west', pt: 'oeste' }, { en: 'northwest', pt: 'noroeste' },
];
export const side = (az: number): Text => SIDES[Math.round(az / 45) % 8]!;

/** The clock of the city: year, month, day, hour and minute there. */
export function clockIn(zone: string) {
  const f = new Intl.DateTimeFormat('en-US', { timeZone: zone, hourCycle: 'h23', year: 'numeric', month: 'numeric', day: 'numeric', hour: 'numeric', minute: 'numeric' });
  return (when: number) => {
    const p = Object.fromEntries(f.formatToParts(when).map((x) => [x.type, Number(x.value)]));
    return { month: p.month!, day: p.day!, hour: p.hour! % 24, minute: p.minute! };
  };
}
export type Clock = ReturnType<typeof clockIn>;

export function time({ hour: h, minute: m }: { hour: number; minute: number }, lang: Lang): string {
  const two = String(m).padStart(2, '0');
  if (lang === 'pt') return h === 0 && !m ? 'meia-noite' : h === 12 && !m ? 'meio-dia' : `${h}h${m ? two : ''}`;
  return h === 0 && !m ? 'midnight' : h === 12 && !m ? 'noon' : `${h % 12 || 12}${m ? `:${two}` : ''} ${h < 12 ? 'AM' : 'PM'}`;
}
/** "às 21h", "à 1h", "à meia-noite", "ao meio-dia". */
const at = (c: { hour: number; minute: number }): Text => {
  const pt = time(c, 'pt');
  return { en: `at ${time(c, 'en')}`, pt: `${pt === 'meio-dia' ? 'ao' : pt === 'meia-noite' || c.hour === 1 || c.hour === 0 ? 'à' : 'às'} ${pt}` };
};
const cap = (s: string) => s[0]!.toUpperCase() + s.slice(1);
const both = (f: (l: Lang) => string): Text => ({ en: f('en'), pt: f('pt') });

const HIGH = 72;
const height = (alt: number): Text =>
  alt < 25 ? { en: 'low, near the horizon', pt: 'baixo, perto do horizonte' } : alt < 55 ? { en: 'halfway up', pt: 'a meia altura' } : { en: 'high up', pt: 'bem alto' };

export interface Said {
  /** The one line that matters. */
  look: Text;
  /** What helps to find it. */
  help: Text[];
  /** The Moon and each planet that can be seen, when and to what side. */
  rows: { body: Body; name: Text; when: Text; where: Text }[];
  /** The ones that cannot be seen. */
  hidden: Text | null;
  /** The figures that are up at the moment of the drawing, by side. */
  figures: Text[];
}

const phase = (lit: number, grows: boolean): Text =>
  lit > 0.97 ? { en: 'full', pt: 'cheia' } : lit < 0.03 ? { en: 'new', pt: 'nova' } : grows ? { en: 'growing', pt: 'crescente' } : { en: 'shrinking', pt: 'minguante' };

/** To ten minutes, and always inside the stretch: nobody waits for a planet that has gone. */
function stretch(w: Window, now: number, clock: Clock): Text {
  const ten = 10 * MINUTE, from = clock(Math.ceil(w.from / ten) * ten), to = clock(Math.floor(w.to / ten) * ten);
  const end = both((l) => (w.late ? (l === 'pt' ? 'clarear' : 'dawn') : time(to, l)));
  if (w.to - w.from > DAY - ten) return { en: 'all day and all night', pt: 'o dia e a noite toda' };
  if (w.from <= now) return { en: `now, until ${end.en}`, pt: `agora, até ${end.pt}` };
  if (w.early && w.late) return { en: 'all night', pt: 'a noite toda' };
  if (w.early) return { en: `from nightfall until ${end.en}`, pt: `do escurecer até ${end.pt}` };
  return { en: `from ${time(from, 'en')} until ${end.en}`, pt: `${at(from).pt.replace(/^às /, 'das ').replace(/^à /, 'da ').replace(/^ao /, 'do ')} até ${end.pt}` };
}

const list = (all: string[], and: string) => (all.length < 2 ? all.join('') : `${all.slice(0, -1).join(', ')} ${and} ${all.at(-1)}`);

export function say(t: Tonight, now: number, city: City, figures: Figure[]): Said {
  const clock = clockIn(city[0]), here: Here = { lat: city[1], lon: city[2] }, here_ = t.live ? { en: 'now', pt: 'agora' } : at(clock(t.when));
  const help: Text[] = [], g = t.target;
  let look: Text;
  if (t.kind === 'pale') look = { en: 'Tonight the sky does not get dark.', pt: 'Nesta noite o céu não escurece.' };
  else if (!g) {
    look = t.moon ? { en: `${cap(here_.en)}, only the Moon is easy to see.`, pt: `${cap(here_.pt)}, só a Lua é fácil de ver.` } : { en: 'Tonight the sky does not get dark enough for the stars.', pt: 'Nesta noite o céu não escurece o bastante para as estrelas.' };
  } else {
    const what: Text = g.body === 'star' ? { en: `the star ${g.name}`, pt: `a estrela ${g.name}` } : BODY[g.body];
    const where: Text = g.alt >= HIGH ? { en: 'look straight up', pt: 'olhe para o alto da cabeça' } : { en: `look ${side(g.az).en}`, pt: `olhe para o ${side(g.az).pt}` };
    look = g.best
      ? { en: `${cap(here_.en)}, ${where.en}: the brightest point is ${what.en}.`, pt: `${cap(here_.pt)}, ${where.pt}: o ponto mais brilhante é ${what.pt}.` }
      : { en: `${cap(here_.en)}, ${where.en} and find ${what.en}.`, pt: `${cap(here_.pt)}, ${where.pt} e procure ${what.pt}.` };
    if (g.alt < HIGH) help.push({ en: `It is ${height(g.alt).en}.`, pt: `Fica ${height(g.alt).pt}.` });
    if (t.moon) help.push(g.best ? { en: 'Only the Moon is brighter.', pt: 'Só a Lua brilha mais.' } : { en: 'The Moon is up too.', pt: 'A Lua também está no céu.' });
    if (g.body !== 'star') help.push({ en: 'A planet twinkles less than a star.', pt: 'Planeta pisca menos que estrela.' });
  }
  if (t.sun === 'never sets') help.unshift({ en: 'The Sun does not set.', pt: 'O Sol não se põe.' });
  if (t.sun === 'never rises') help.push({ en: 'The Sun does not rise these days.', pt: 'O Sol não nasce nestes dias.' });

  const moonFirst = [...t.seen].sort((a, b) => Number(b.body === 'moon') - Number(a.body === 'moon'));
  const rows = moonFirst.filter((s) => s.window).sort((a, b) => Number(b.body === 'moon') - Number(a.body === 'moon') || a.window!.from - b.window!.from).map(({ body, window }) => ({
    body,
    name: body === 'moon' ? { en: `Moon, ${phase(t.lit, t.grows).en}`, pt: `Lua ${phase(t.lit, t.grows).pt}` } : BODY[body],
    when: stretch(window!, now, clock),
    where: side(window!.az),
  }));
  const never = moonFirst.filter((s) => !s.window && !s.gone).map((s) => s.body), gone = moonFirst.filter((s) => s.gone).map((s) => s.body), names = (some: Body[], l: Lang) => list(some.map((b) => (b === 'moon' ? (l === 'pt' ? 'a Lua' : 'the Moon') : BODY[b][l])), l === 'pt' ? 'e' : 'and');
  const hidden: Text | null = !(never.length + gone.length) || t.kind === 'pale' ? null : {
    en: [never.length ? `Not tonight: ${names(never, 'en')}.` : '', gone.length ? `Already gone: ${names(gone, 'en')}.` : ''].join(' ').trim(),
    pt: [never.length ? `Hoje não dá para ver: ${names(never, 'pt')}.` : '', gone.length ? `${gone.length > 1 ? 'Já se foram' : 'Já se foi'}: ${names(gone, 'pt')}.` : ''].join(' ').trim(),
  };
  return { look, help, rows, hidden, figures: t.sunAt.alt > DARKER ? [] : figuresUp(figures, t.when, here) };
}

/** Where the middle of a figure is, or null when part of it is under the horizon or too low. */
export function middle(f: Figure, when: number, here: Here): { alt: number; az: number } | null {
  let x = 0, y = 0, z = 0, n = 0, low = 90;
  for (const l of f.lines) for (let i = 0; i < l.length; i += 2) {
    const p = up(l[i]! / 10, l[i + 1]! / 10, when, here), a = (p.az * Math.PI) / 180, h = (p.alt * Math.PI) / 180;
    x += Math.cos(h) * Math.cos(a), y += Math.cos(h) * Math.sin(a), z += Math.sin(h), n++;
    low = Math.min(low, p.alt);
  }
  const alt = (Math.atan2(z, Math.hypot(x, y)) * 180) / Math.PI;
  return low < 2 || alt < LOW + 5 ? null : { alt, az: ((Math.atan2(y, x) * 180) / Math.PI + 360) % 360 };
}

function figuresUp(figures: Figure[], when: number, here: Here): Text[] {
  const by = new Map<number, Text[]>();
  for (const f of figures) {
    const m = middle(f, when, here);
    if (!m) continue;
    const k = m.alt >= HIGH ? 4 : Math.round(m.az / 90) % 4;
    by.set(k, [...(by.get(k) ?? []), f.name]);
  }
  return [...by].sort(([a], [b]) => a - b).map(([k, all]) => {
    const where: Text = k === 4 ? { en: 'Overhead', pt: 'No alto da cabeça' } : both((l) => cap(SIDES[k * 2]![l]));
    return both((l) => `${where[l]}: ${list(all.map((x) => x[l]), l === 'pt' ? 'e' : 'and')}.`);
  });
}
