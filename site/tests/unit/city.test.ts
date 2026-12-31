/** "The sky of your city tonight", against JPL Horizons. The rule and its limits are in modules/sky/city/RULE.md, written before the comparison. */
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import type { Body } from '../../src/scenes/sky/planets';
import cities from '../../src/today/cities.json';
import { bodies, canSee, DAY, LOW, nextHalf, sunUp, targetAt, tonight, type Star } from '../../src/today/heaven';
import sky from '../../src/today/stars.json';
import { clockIn, say, side, time, type City, type Figure } from '../../src/today/tonight';

type At = [height: number, side: number, magnitude: number | null];
const key = JSON.parse(readFileSync(resolve(import.meta.dirname, '../../../modules/sky/tests/city.json'), 'utf8')) as {
  when: string[]; days: string[]; cities: Record<string, { lat: number; lon: number; at: Record<Body | 'sun', At[]>; sun: Record<string, ['r' | 's', string][]> }>;
};
const all = cities as City[], stars = sky.stars as Star[], figures = sky.figures as Figure[], D = Math.PI / 180;
const utc = (s: string) => Date.parse(s.length === 16 ? `${s.replace(' ', 'T')}:00Z` : `${s.replace(/-([A-Z][a-z]{2})-/, ' $1 ')} UTC`);
const city = (name: string) => all.find((c) => c[3] === name)!;
const night = (name: string, when: string) => {
  const c = city(name), clock = clockIn(c[0]), now = Date.parse(when), t = tonight(now, { lat: c[1], lon: c[2] }, stars, (w) => clock(w).minute);
  return { t, w: say(t, now, c, figures), clock };
};
const apart = (a: { alt: number; az: number }, b: { alt: number; az: number }) =>
  Math.acos(Math.min(1, Math.sin(a.alt * D) * Math.sin(b.alt * D) + Math.cos(a.alt * D) * Math.cos(b.alt * D) * Math.cos((a.az - b.az) * D))) / D;

describe('the sky over a city', () => {
  it('is where JPL Horizons puts it, in 12 cities and 8 moments', () => {
    let n = 0;
    for (const [name, c] of Object.entries(key.cities)) for (const [i, w] of key.when.entries()) {
      for (const b of [{ body: 'sun' as const, mag: 0, ...sunUp(utc(w), c) }, ...bodies(utc(w), c)]) {
        const [alt, az, mag] = c.at[b.body][i]!, limit = b.body === 'moon' ? 2 : 1, where = `${b.body}, ${name}, ${w}`;
        expect(Math.abs(b.alt - alt), where).toBeLessThan(limit);
        expect(Math.abs(((b.az - az + 540) % 360) - 180) * Math.cos(alt * D), where).toBeLessThan(limit);
        if (b.body !== 'sun' && b.body !== 'moon' && apart({ alt, az }, { alt: c.at.sun[i]![0], az: c.at.sun[i]![1] }) >= 15) expect(Math.abs(b.mag - mag!), where).toBeLessThan(0.3);
        n++;
      }
    }
    expect(n).toBe(672);
  });
  it('has the Sun on the horizon at the minute that Horizons gives, and no sunrise where there is none', () => {
    let n = 0;
    for (const [name, c] of Object.entries(key.cities)) for (const d of key.days) {
      const events = c.sun[d]!;
      for (const [, at] of events) expect(Math.abs(sunUp(utc(at), c).alt + 0.833), `${name}, ${at}`).toBeLessThan(0.3), n++;
      let changes = 0;
      for (let t = utc(`${d} 00:00`); t < utc(`${d} 00:00`) + DAY; t += 300_000) if (sunUp(t, c).alt > -0.833 !== sunUp(t + 300_000, c).alt > -0.833) changes++;
      expect(changes > 0, `${name}, ${d}`).toBe(events.length > 0);
    }
    expect(n).toBeGreaterThan(80);
  });
  it('never says that something can be seen by day or too low, by the numbers of Horizons', () => {
    for (const [name, c] of Object.entries(key.cities)) for (const [i, w] of key.when.entries()) {
      const sun = sunUp(utc(w), c).alt, t = targetAt(utc(w), c, stars);
      for (const b of bodies(utc(w), c)) if (canSee(b.body, b.alt, sun)) {
        expect(c.at.sun[i]![0], `${b.body}, ${name}, ${w}`).toBeLessThan(-5);
        expect(c.at[b.body][i]![0], `${b.body}, ${name}, ${w}`).toBeGreaterThan(LOW - 1);
      }
      if (t) expect(c.at.sun[i]![0]).toBeLessThan(-5);
      if (t?.best && t.body !== 'star') for (const [other, at] of Object.entries(c.at)) if (!['sun', 'moon', t.body].includes(other) && at[i]![0] > LOW) expect(at[i]![2]!, `${t.body} against ${other}, ${name}, ${w}`).toBeGreaterThan(c.at[t.body as Body][i]![2]!);
    }
  });
});

it('calls a star the brightest point only by a wide lead, because its brightness comes from an old list', () => {
  const here = { lat: -23.5, lon: -46.6 }, when = Date.parse('2027-01-01T02:00Z');
  // Brighter than any planet, and at the same height: only the lead between the two changes
  const best = (lead: number) => targetAt(when, here, [[96, -52.7, -9, 'One'], [96, -52.7, -9 + lead, 'Two']])!;
  expect([best(0.45), best(0.55), best(0.65)].map((t) => t.best)).toEqual([false, false, true]);
  expect(best(0.65).name).toBe('One');
});

describe('the night', () => {
  it('keeps its word in every city, all year', () => {
    for (const [i, c] of all.entries()) for (let k = i % 2; k < 12; k += 2) {
      const here = { lat: c[1], lon: c[2] }, clock = clockIn(c[0]), now = Date.UTC(2027, k, 1 + ((i * 7) % 27), (i * 5 + k * 7) % 24, i % 60), where = `${c[3]}, ${new Date(now).toISOString()}`;
      const t = tonight(now, here, stars, (w) => clock(w).minute), sun = (w: number) => sunUp(w, here).alt;
      expect(t.when, where).toBeGreaterThanOrEqual(now);
      expect(t.when - now, where).toBeLessThan(1.6 * DAY);
      if (t.live) expect(t.when, where).toBe(now);
      if (t.target || t.moon) expect(sun(t.when), where).toBeLessThanOrEqual(-6);
      if (t.target) expect(t.target.alt, where).toBeGreaterThanOrEqual(LOW);
      for (const { body, window: w } of t.seen) if (w) {
        expect(w.to, where).toBeGreaterThan(now);
        for (const m of [w.from + 60_000, (w.from + w.to) / 2, w.to - 60_000]) expect(sun(m), `${body}, ${where}`).toBeLessThan(-5.9), expect(bodies(m, here).find((b) => b.body === body)!.alt, `${body}, ${where}`).toBeGreaterThan(LOW - 0.1);
      }
      const words = JSON.stringify(say(t, now, c, figures));
      expect(words, where).not.toMatch(/undefined|NaN|null null/);
    }
  });
  it('is the one that goes on after midnight, and the next one after dawn', () => {
    const late = night('São Paulo', '2027-01-01T05:00Z'), morning = night('São Paulo', '2027-01-01T11:00Z');
    expect(late.t.live).toBe(true);
    expect(late.w.look.pt).toBe('Agora, olhe para o nordeste: o ponto mais brilhante é Júpiter.');
    expect(morning.t.live).toBe(false);
    expect(time(morning.clock(morning.t.when), 'pt')).toBe('20h');
    expect(morning.clock(morning.t.when).day).toBe(1);
  });
  it('speaks in the hour of the city, also where the clock is 45 minutes off', () => {
    const minute = clockIn('Asia/Kathmandu');
    expect([0, 30]).toContain(minute(nextHalf(Date.parse('2027-05-01T13:52Z'), (w) => minute(w).minute)).minute);
    expect(night('Tokyo', '2026-12-31T06:00Z').w.look.en).toMatch(/^At [56](:30)? PM, look /);
  });
  it('counts the next 24 hours where it is dark all day, and promises no dawn', () => {
    for (const hour of ['2026-12-31T09:00Z', '2026-12-31T11:00Z', '2026-12-31T20:00Z', '2027-01-20T09:00Z']) {
      const { t, w } = night('Longyearbyen', hour), c = city('Longyearbyen'), here = { lat: c[1], lon: c[2] }, now = Date.parse(hour);
      expect(t.live).toBe(true);
      expect(JSON.stringify(w.rows)).not.toMatch(/dawn|nightfall|"all night"/);
      for (const { body, window } of t.seen) {
        const up = Array.from({ length: 24 * 6 }, (_, i) => now + i * 600_000).filter((m) => canSee(body, bodies(m, here).find((b) => b.body === body)!.alt, sunUp(m, here).alt)).length;
        if (up > 4) expect(window, `${body}, ${hour}`).not.toBeNull();
        if (!up) expect(window, `${body}, ${hour}`).toBeNull();
      }
    }
    expect(night('Longyearbyen', '2026-12-31T11:00Z').w.rows.map((r) => r.body)).toEqual(['saturn', 'jupiter', 'mars']);
  });
  it('says when the Sun does not set, does not rise, or does not go low enough', () => {
    const summer = night('Tromsø', '2027-06-21T11:00Z'), winter = night('Tromsø', '2026-12-31T11:00Z'), pale = night('Helsinki', '2027-06-21T11:00Z');
    expect(summer.w.look.en).toBe('Tonight the sky does not get dark.');
    expect(summer.w.help[0]!.pt).toBe('O Sol não se põe.');
    expect(summer.w.rows).toEqual([]);
    expect(winter.w.help.at(-1)!.pt).toBe('O Sol não nasce nestes dias.');
    expect(winter.t.target).not.toBeNull();
    expect(pale.t.target).toBeNull();
    expect(pale.w.figures).toEqual([]);
  });
});

describe('the words', () => {
  it('say the hour as people do', () => {
    const say = (hour: number, minute = 0) => [time({ hour, minute }, 'en'), time({ hour, minute }, 'pt')];
    expect([say(0), say(0, 30), say(1), say(12), say(21, 5)]).toEqual([['midnight', 'meia-noite'], ['12:30 AM', '0h30'], ['1 AM', '1h'], ['noon', 'meio-dia'], ['9:05 PM', '21h05']]);
  });
  it('name the sides', () => expect([0, 22, 23, 90, 181, 270, 338].map((a) => side(a).pt)).toEqual(['norte', 'norte', 'nordeste', 'leste', 'sul', 'oeste', 'norte']));
  it('put the Southern Cross in the south of São Paulo, and never in the sky of London', () => {
    expect(night('São Paulo', '2027-05-10T23:00Z').w.figures.find((f) => f.pt.includes('Cruzeiro do Sul'))!.pt).toMatch(/^Sul: /);
    for (let m = 0; m < 12; m++) expect(JSON.stringify(night('London', new Date(Date.UTC(2027, m, 10, 23)).toISOString()).w.figures)).not.toContain('Cruzeiro');
  });
});

it('the list has the 27 capitals of Brazil, and each city has an hour that fits its place', () => {
  expect(all.findIndex((c) => c[3] === 'Lisbon')).toBe(27);
  expect(new Set(all.map((c) => c[3])).size).toBe(all.length);
  for (const [zone, lat, lon, en, pt] of all) {
    expect(Math.round(lat * 10) / 10 === lat && Math.round(lon * 10) / 10 === lon && !!en && !!pt).toBe(true);
    const at = Date.UTC(2027, 0, 15, 12), c = clockIn(zone)(at), hours = ((c.hour + c.minute / 60 - 12 + 36) % 24) - 12, off = Math.abs(((hours - lon / 15 + 36) % 24) - 12);
    expect(off, en).toBeLessThan(2.3);
  }
});
