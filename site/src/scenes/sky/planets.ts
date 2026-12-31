/**
 * Where the planets and the Moon are among the stars, on the date of the photo.
 * Planets: "Keplerian Elements for Approximate Positions of the Major Planets", E. M. Standish, JPL, table 1, for 1800 to 2050 (https://ssd.jpl.nasa.gov/planets/approx_pos.html).
 * Moon: the short formula of the Astronomical Almanac, good to a third of a degree from the middle of the Earth. From the ground it can be one degree away from there.
 */
const DEG = Math.PI / 180;
export type Body = 'mercury' | 'venus' | 'mars' | 'jupiter' | 'saturn' | 'moon';
export type Spot = { body: Body; ra: number; dec: number; /** degrees from the Sun */ sun: number; /** how bright, in magnitudes */ mag: number };

/** a, e, I, L, long. of perihelion, long. of node, and how much each changes in a century */
const ELEMENTS: Record<'earth' | Exclude<Body, 'moon'>, number[]> = {
  mercury: [0.38709927, 0.20563593, 7.00497902, 252.2503235, 77.45779628, 48.33076593, 0.00000037, 0.00001906, -0.00594749, 149472.67411175, 0.16047689, -0.12534081],
  venus: [0.72333566, 0.00677672, 3.39467605, 181.9790995, 131.60246718, 76.67984255, 0.0000039, -0.00004107, -0.0007889, 58517.81538729, 0.00268329, -0.27769418],
  earth: [1.00000261, 0.01671123, -0.00001531, 100.46457166, 102.93768193, 0, 0.00000562, -0.00004392, -0.01294668, 35999.37244981, 0.32327364, 0],
  mars: [1.52371034, 0.0933941, 1.84969142, -4.55343205, -23.94362959, 49.55953891, 0.00001847, 0.00007882, -0.00813131, 19140.30268499, 0.44441088, -0.29257343],
  jupiter: [5.202887, 0.04838624, 1.30439695, 34.39644051, 14.72847983, 100.47390909, -0.00011607, -0.00013253, -0.00183714, 3034.74612775, 0.21252668, 0.20469106],
  saturn: [9.53667594, 0.05386179, 2.48599187, 49.95424423, 92.59887831, 113.66242448, -0.0012506, -0.00050991, 0.00193609, 1222.49362201, -0.41897216, -0.28867794],
};
type V = [number, number, number];

/** From the Sun, in astronomical units, on the plane of the ecliptic of 2000. */
function at(name: keyof typeof ELEMENTS, T: number): V {
  const k = ELEMENTS[name], [a, e, I, L, w, O] = [0, 1, 2, 3, 4, 5].map((i) => k[i]! + k[i + 6]! * T) as [number, number, number, number, number, number];
  const M = (((L - w) % 360) * Math.PI) / 180, p = (w - O) * DEG, o = O * DEG, i = I * DEG;
  let E = M + e * Math.sin(M);
  for (let n = 0; n < 8; n++) E -= (E - e * Math.sin(E) - M) / (1 - e * Math.cos(E));
  const x = a * (Math.cos(E) - e), y = a * Math.sqrt(1 - e * e) * Math.sin(E), cp = Math.cos(p), sp = Math.sin(p), co = Math.cos(o), so = Math.sin(o), ci = Math.cos(i), si = Math.sin(i);
  return [(cp * co - sp * so * ci) * x + (-sp * co - cp * so * ci) * y, (cp * so + sp * co * ci) * x + (-sp * so + cp * co * ci) * y, sp * si * x + cp * si * y];
}
const minus = (a: V, b: V): V => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const apart = (a: V, b: V) => Math.acos(Math.max(-1, Math.min(1, (a[0] * b[0] + a[1] * b[1] + a[2] * b[2]) / Math.hypot(...a) / Math.hypot(...b)))) / DEG;
const TILT = 23.43928 * DEG;
/** From the ecliptic to right ascension and declination, both of 2000. */
function equator([x, y, z]: V): { ra: number; dec: number } {
  const v = y * Math.cos(TILT) - z * Math.sin(TILT), u = y * Math.sin(TILT) + z * Math.cos(TILT);
  return { ra: (Math.atan2(v, x) / DEG + 360) % 360, dec: Math.atan2(u, Math.hypot(x, v)) / DEG };
}

/** Brightness, from the formulas of the Astronomical Almanac that J. Meeus gives in "Astronomical Algorithms", chapter 41. `i`: degrees between the Sun and us, seen from the planet. */
const BRIGHT: Record<Exclude<Body, 'moon'>, (i: number) => number> = {
  mercury: (i) => -0.42 + 0.038 * i - 0.000273 * i ** 2 + 0.000002 * i ** 3,
  venus: (i) => -4.4 + 0.0009 * i + 0.000239 * i ** 2 - 0.00000065 * i ** 3,
  mars: (i) => -1.52 + 0.016 * i,
  jupiter: (i) => -9.4 + 0.005 * i,
  saturn: (i) => -8.88 + 0.044 * i,
};
/** What the rings of Saturn add. `to`: from us to Saturn. */
function rings(to: V): number {
  const l = Math.atan2(to[1], to[0]), b = Math.atan2(to[2], Math.hypot(to[0], to[1])), i = 28.075 * DEG;
  const open = Math.abs(Math.sin(i) * Math.cos(b) * Math.sin(l - 169.51 * DEG) - Math.cos(i) * Math.sin(b));
  return -2.6 * open + 1.25 * open ** 2;
}

/** The Sun among the stars of 2000. */
export function sunOf(when: number): { ra: number; dec: number } {
  return equator(minus([0, 0, 0], at('earth', century(when))));
}
const century = (when: number) => (when / 86400000 + 2440587.5 + 69 / 86400 - 2451545) / 36525;

/** The years for which the elements above are good. */
export const KNOWN = { from: 1800, to: 2050 };

/** `when` in milliseconds since 1970, UTC. */
export function planets(when: number): Spot[] {
  const T = century(when), earth = at('earth', T), sun = minus([0, 0, 0], earth), s = (d: number) => Math.sin(d * DEG);
  const out: Spot[] = (['mercury', 'venus', 'mars', 'jupiter', 'saturn'] as const).map((body) => {
    // the light left the planet a little before
    let to = minus(at(body, T), earth);
    to = minus(at(body, T - (Math.hypot(...to) * 0.0057755183) / 36525), earth);
    const from = minus(to, sun), phase = apart(to, from);
    return { body, ...equator(to), sun: apart(to, sun), mag: BRIGHT[body](phase) + 5 * Math.log10(Math.hypot(...to) * Math.hypot(...from)) + (body === 'saturn' ? rings(to) : 0) };
  });
  const long = 218.32 + 481267.881 * T + 6.29 * s(135 + 477198.87 * T) - 1.27 * s(259.3 - 413335.36 * T) + 0.66 * s(235.7 + 890534.22 * T) + 0.21 * s(269.9 + 954397.74 * T) - 0.19 * s(357.5 + 35999.05 * T) - 0.11 * s(186.5 + 966404.03 * T);
  const lat = 5.13 * s(93.3 + 483202.02 * T) + 0.28 * s(228.2 + 960400.89 * T) - 0.28 * s(318.3 + 6003.15 * T) - 0.17 * s(217.6 - 407332.21 * T), l = (long - 1.397 * T) * DEG, b = lat * DEG; // 1.397: back to the sky of 2000
  const moon: V = [Math.cos(b) * Math.cos(l), Math.cos(b) * Math.sin(l), Math.sin(b)];
  const away = 180 - apart(moon, sun);
  out.push({ body: 'moon', ...equator(moon), sun: apart(moon, sun), mag: -12.73 + 0.026 * away + 4e-9 * away ** 4 });
  return out;
}
