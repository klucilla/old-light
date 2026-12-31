/**
 * The sky over a city: how high, and to what side, at any moment. Everything is counted here, on the device of the person.
 * What counts as right, and the limits, are in `modules/sky/city/RULE.md`. The answer key is JPL Horizons.
 */
import { planets, sunOf, type Body } from '../scenes/sky/planets.ts';

const DEG = Math.PI / 180;
export const DAY = 86_400_000, MINUTE = 60_000;
export interface Here { lat: number; lon: number }
/** Degrees above the horizon, and degrees from north through east. Without the bending of the air. */
export interface Up { alt: number; az: number }
export interface Lit extends Up { body: Body; mag: number }
/** Right ascension and declination of 2000 in degrees, magnitude, and a name when the star has one. */
export type Star = [number, number, number, string?];

const centuries = (when: number) => (when / DAY + 2440587.5 - 2451545) / 36525;

/** From the stars of 2000 to the horizon of a place. The axis of the Earth turns slowly, so the sky of today is a third of a degree away from the one of 2000. */
export function up(ra: number, dec: number, when: number, { lat, lon }: Here): Up {
  const T = centuries(when), a = (ra + 0.6406161 * T) * DEG, d = dec * DEG, n = 0.556753 * T * DEG;
  const A = Math.cos(d) * Math.sin(a), B = Math.cos(n) * Math.cos(d) * Math.cos(a) - Math.sin(n) * Math.sin(d), C = Math.sin(n) * Math.cos(d) * Math.cos(a) + Math.cos(n) * Math.sin(d);
  const now = Math.atan2(A, B) + 0.6406161 * T * DEG, stars = 280.46061837 + 360.98564736629 * (when / DAY + 2440587.5 - 2451545);
  const H = (stars + lon) * DEG - now, f = lat * DEG, c = Math.sqrt(1 - C * C);
  return { alt: Math.asin(Math.sin(f) * C + Math.cos(f) * c * Math.cos(H)) / DEG, az: (Math.atan2(-c * Math.sin(H), C * Math.cos(f) - c * Math.cos(H) * Math.sin(f)) / DEG + 360) % 360 };
}

export const sunUp = (when: number, here: Here): Up => {
  const s = sunOf(when);
  return up(s.ra, s.dec, when, here);
};

/** The planets and the Moon over a place. */
export function bodies(when: number, here: Here): Lit[] {
  const T = centuries(when), c = (d: number) => Math.cos(d * DEG);
  return planets(when).map(({ body, ra, dec, mag }) => {
    const p = up(ra, dec, when, here);
    if (body === 'moon') {
      // The Moon is near: from the ground it is up to one degree lower than from the middle of the Earth
      const near = Math.sin((0.9508 + 0.0518 * c(135 + 477198.87 * T) + 0.0095 * c(259.3 - 413335.36 * T) + 0.0078 * c(235.7 + 890534.22 * T) + 0.0028 * c(269.9 + 954397.74 * T)) * DEG);
      p.alt = Math.atan2(Math.sin(p.alt * DEG) - near, Math.cos(p.alt * DEG)) / DEG;
    }
    return { body, mag, ...p };
  });
}

/** Lower than this, houses, trees and haze hide it. */
export const LOW = 10;
/** Nobody finds a planet that is there for less than this. */
const SHORT = 20 * MINUTE;
/** How far the Sun must be under the horizon. */
export const DARK = -6, DARKER = -9, NIGHT = -12;
const needs = (body: Body | 'star') => (body === 'moon' || body === 'venus' || body === 'jupiter' ? DARK : DARKER);
export const canSee = (body: Body | 'star', alt: number, sun: number): boolean => alt >= LOW && sun <= needs(body);
/** As bright as it looks from the ground: the lower it is, the more air is in the way. */
export const through = (mag: number, alt: number) => mag + 0.25 / Math.sin(Math.max(alt, 2) * DEG);

/** The moment between `a` and `b` when `yes` changes, to a few seconds. */
function edge(a: number, b: number, yes: (when: number) => boolean): number {
  const first = yes(a);
  while (b - a > 5000) {
    const m = (a + b) / 2;
    if (yes(m) === first) a = m;
    else b = m;
  }
  return (a + b) / 2;
}
/** All the stretches between `from` and `to` when `yes` is true. */
function stretches(from: number, to: number, yes: (when: number) => boolean): [number, number][] {
  const out: [number, number][] = [], step = 10 * MINUTE;
  let since: number | null = yes(from) ? from : null;
  for (let t = from; t < to; t += step) {
    const next = Math.min(to, t + step), now = yes(next);
    if (now && since === null) since = edge(t, next, yes);
    else if (!now && since !== null) out.push([since, edge(t, next, yes)]), (since = null);
  }
  if (since !== null) out.push([since, to]);
  return out;
}

/** The same moment is asked many times: count it once. */
function once<T>(f: (when: number) => T): (when: number) => T {
  const kept = new Map<number, T>();
  return (when) => {
    if (!kept.has(when)) kept.set(when, f(when));
    return kept.get(when)!;
  };
}

export interface Window { from: number; to: number; /** the side at the first moment that still matters */ az: number; /** from the first dark until the last */ early: boolean; late: boolean }
export interface Target { body: Body | 'star'; name?: string; alt: number; az: number; best: boolean }
export interface Tonight {
  kind: 'night' | 'pale';
  /** The Sun does not set, or does not rise, in this night or in the day before it. */
  sun: 'both' | 'never sets' | 'never rises';
  sunset: number | null;
  sunrise: number | null;
  /** The moment of the drawing and of the sentence, and if it is now. */
  when: number;
  live: boolean;
  /** Height of the Sun at that moment, and its side. */
  sunAt: Up;
  target: Target | null;
  /** The Moon can be seen at that moment. */
  moon: boolean;
  /** How much of the Moon is lit, from 0 to 1, and if it grows. */
  lit: number;
  grows: boolean;
  /** `gone`: it could be seen earlier in this night. */
  seen: { body: Body; window: Window | null; gone: boolean }[];
}

/** How much brighter than all the others the winner must look. The brightness of a star comes from an old list, so a star needs more. */
const LEAD = { planet: 0.3, star: 0.6 };
/** What to look for at one moment: the brightest point. When no point wins, a planet that is not about to go, or a star. */
export function targetAt(when: number, here: Here, stars: Star[]): Target | null {
  const sun = sunUp(when, here).alt;
  const all = [
    ...bodies(when, here).filter((b) => b.body !== 'moon').map((b) => ({ body: b.body as Body | 'star', name: undefined as string | undefined, alt: b.alt, az: b.az, mag: b.mag })),
    ...stars.filter((s) => s[3]).map((s) => ({ body: 'star' as const, name: s[3], mag: s[2], ...up(s[0], s[1], when, here) })),
  ].filter((p) => p.alt > 0).map((p) => ({ ...p, looks: through(p.mag, p.alt) })).sort((a, b) => a.looks - b.looks);
  const see = all.filter((p) => canSee(p.body, p.alt, sun));
  if (!see.length) return null;
  const best = see[0] === all[0] && (all.length < 2 || all[1]!.looks - all[0]!.looks >= LEAD[see[0]!.body === 'star' ? 'star' : 'planet']);
  const { body, name, alt, az } = best ? see[0]! : see.find((p) => p.body !== 'star' && p.alt >= LOW + 5) ?? see.find((p) => p.body === 'star') ?? see[0]!;
  return { body, name, alt, az, best };
}

/** The next full hour or half hour in the clock of the city. `minute`: which minute that clock shows. */
export const nextHalf = (when: number, minute: (when: number) => number): number => {
  const whole = Math.ceil(when / MINUTE) * MINUTE;
  return whole + ((30 - (minute(whole) % 30)) % 30) * MINUTE;
};

/** The night that matters now: the one that is going on, or the next one. */
export function tonight(now: number, here: Here, stars: Star[], minute: (when: number) => number): Tonight {
  const sun = once((t) => sunUp(t, here).alt), all = once((t) => bodies(t, here));
  const s = sunOf(now), H = (((280.46061837 + 360.98564736629 * (now / DAY + 2440587.5 - 2451545) + here.lon - s.ra - 1.28 * centuries(now)) % 360) + 360) % 360;
  let noon = now - (H / 360) * DAY;
  // In the morning, with light, the night that ended does not matter anymore
  if (now - noon > DAY / 2 && (sun(now) > DARK || (sun(now) > NIGHT && !targetAt(now, here, stars) && !canSee('moon', bodies(now, here).at(-1)!.alt, sun(now))))) noon += DAY;
  // Where it is dark for 24 hours, noon does not end anything: the night that matters is from now to the same hour tomorrow
  const always = sun(noon) <= DARK && sun(noon + DAY) <= DARK && sun(now) <= DARK;
  if (always) noon = now;
  const end = noon + DAY, low = noon + DAY / 2;
  const day = stretches(noon, end, (t) => sun(t) < -0.833), dark = stretches(noon, end, (t) => sun(t) <= DARK);
  const [a, b] = dark.length ? [dark[0]![0], dark.at(-1)![1]] : [low, low];
  let live = dark.length > 0 && now >= a && now <= b, when = now;
  if (live && now < low && sun(now) > NIGHT && !targetAt(now, here, stars)) live = false; // the first minutes: planets and stars come soon
  if (!live) {
    const deep = stretches(noon, end, (t) => sun(t) <= NIGHT)[0];
    when = Math.max(now, deep ? deep[0] : low);
    const round = nextHalf(when, minute);
    if (deep ? round <= deep[1] : sun(round) <= sun(low) + 0.5) when = round;
  }
  const moonNow = planets(when).at(-1)!, later = planets(when + DAY / 4).at(-1)!, start = Math.max(noon, now);
  const seen = planets(when).map(({ body }) => {
    const of = (t: number) => all(t).find((x) => x.body === body)!;
    const every = dark.length ? stretches(a, b, (t) => canSee(body, of(t).alt, sun(t))) : [], window = every.find((w) => w[1] - Math.max(w[0], start) > SHORT);
    if (!window) return { body, window: null, gone: every.some((w) => w[1] - w[0] > SHORT && w[0] < now) };
    const usable = stretches(a, b, (t) => sun(t) <= needs(body));
    return { body, window: { from: window[0], to: window[1], az: of(Math.max(start, window[0])).az, early: !always && window[0] - usable[0]![0] < 10 * MINUTE, late: !always && usable.at(-1)![1] - window[1] < 10 * MINUTE }, gone: false };
  });
  return {
    kind: dark.length ? 'night' : 'pale',
    sun: !day.length ? 'never sets' : day[0]![0] === noon && day.at(-1)![1] === end && day.length === 1 ? 'never rises' : 'both',
    sunset: day.length && day[0]![0] > noon ? day[0]![0] : null,
    sunrise: day.length && day.at(-1)![1] < end ? day.at(-1)![1] : null,
    when, live, sunAt: sunUp(when, here), target: dark.length ? targetAt(when, here, stars) : null,
    moon: canSee('moon', bodies(when, here).at(-1)!.alt, sun(when)),
    lit: (1 - Math.cos(moonNow.sun * DEG)) / 2, grows: later.sun > moonNow.sun, seen,
  };
}
