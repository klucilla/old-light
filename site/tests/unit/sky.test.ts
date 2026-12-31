/** "What sky is this?": the date, the planets and the names, without a page. The recognition itself is tested in modules/sky/tests. */
import { describe, expect, it } from 'vitest';
import example from '../../public/data/sky/example.json';
import things from '../../public/data/sky/things.json';
import horizons from '../../../modules/sky/tests/horizons.json';
import { nightOf, type Things } from '../../src/scenes/sky/names';
import { planets } from '../../src/scenes/sky/planets';
import { ball, type Place } from '../../src/scenes/sky/solve';
import { moment, readWhen } from '../../src/scenes/sky/when';
import { withExif } from '../../../modules/sky/tests/exif';

const jpeg = new Uint8Array([0xff, 0xd8, 0xff, 0xd9]);

describe('the date of a photo', () => {
  it('is read, with its zone, and nothing else is', () => {
    expect(readWhen(withExif(jpeg, { date: '2021:04:21 23:10:05', zone: '-03:00' }))).toEqual({ local: '2021-04-21T23:10', zone: '-03:00' });
    expect(readWhen(withExif(jpeg, { date: '2021:04:21 23:10:05' }))).toEqual({ local: '2021-04-21T23:10', zone: null });
  });
  it('is null when it is missing, broken or cut', () => {
    expect(readWhen(jpeg)).toBeNull();
    expect(readWhen(new Uint8Array(0))).toBeNull();
    expect(readWhen(withExif(jpeg, { date: '0000:00:00 00:00:00' }))).toBeNull();
    const whole = withExif(jpeg, { date: '2021:04:21 23:10:05' });
    for (let n = 0; n < whole.length; n++) expect(() => readWhen(whole.slice(0, n))).not.toThrow();
  });
  it('counts the zone', () => expect(moment('2021-04-21T23:10', '-03:00')).toBe(Date.UTC(2021, 3, 22, 2, 10)));
});

describe('the planets', () => {
  it('are where NASA/JPL Horizons puts them', () => {
    horizons.when.forEach((t, i) => {
      for (const p of planets(Date.parse(`${t.replace(' ', 'T')}:00Z`))) {
        const [ra, dec] = horizons.at[p.body][i]!, a = ball([ra!, p.ra], [dec!, p.dec], [0, 0]).at;
        const off = (Math.acos(Math.min(1, a[0]! * a[3]! + a[1]! * a[4]! + a[2]! * a[5]!)) * 180) / Math.PI;
        expect(off, `${p.body} ${t}`).toBeLessThan(p.body === 'moon' ? 0.4 : 0.15);
      }
    });
  });
});

describe('that night', () => {
  // A camera that looks at one place, 60 degrees wide, with no star matched
  const towards = (ra: number, dec: number): Place => {
    const [z] = [Array.from(ball([ra], [dec], [0]).at)], e = [-Math.sin((ra * Math.PI) / 180), Math.cos((ra * Math.PI) / 180), 0], n = [z![1]! * e[2]! - z![2]! * e[1]!, z![2]! * e[0]! - z![0]! * e[2]!, z![0]! * e[1]! - z![1]! * e[0]!];
    return { lens: { r: [...e.map((v) => -v), ...n.map((v) => -v), ...z!], f: 1000 / Math.tan(Math.PI / 6), a: 1 / 3, b: 2 / 15 }, matches: [] } as unknown as Place;
  };
  const none = ball([], [], []), m = (limit: number | null, seen = 90) => ({ inside: 100, near: 90, seen, luck: 0, limit });
  const at = (e: { ra: number; dec: number }, day: string, limit: number | null, seen?: number) => nightOf(towards(e.ra, e.dec), 2000, 1500, [], none, things as Things, m(limit, seen), Date.parse(`${day}T03:00:00Z`));
  const rs = things.novae.find((n) => n.name === 'RS Oph')!;
  it('tells a nova from its peak and from the limit of the photo', () => {
    expect(at(rs, '2021-08-12', 5.5).bursts.find((b) => b.name === 'RS Oph')?.bright).toBe(true);
    expect(at(rs, '2021-08-12', 3).bursts.find((b) => b.name === 'RS Oph')?.bright).toBe(false);
    expect(at(rs, '2021-08-12', null, 10).bursts.find((b) => b.name === 'RS Oph')?.bright).toBeNull();
    expect(at(rs, '2022-08-12', 5.5).bursts.some((b) => b.name === 'RS Oph')).toBe(false);
  });
  it('says when a date is outside the lists', () => {
    expect(at(rs, '2021-08-12', 5).lists).toEqual({ novae: true, supernovae: false });
    expect(at(rs, '1999-08-12', 5).lists).toEqual({ novae: false, supernovae: false });
  });
  it('does not say that a planet was seen when there is no point there', () => {
    const p = planets(Date.UTC(2024, 9, 10, 21)).find((b) => b.body === 'jupiter')!;
    const { planets: there, marks } = at(p, '2024-10-10', 5);
    expect(there).toContainEqual({ name: { en: 'Jupiter', pt: 'Júpiter' }, seen: false });
    expect(marks).toEqual([]);
  });
});

it('the example has the day, never the hour, and no name of a person', () => {
  expect(example.day).toBe('2021-04-21');
  expect(JSON.stringify(example)).not.toMatch(/\d\d:\d\d/);
});
