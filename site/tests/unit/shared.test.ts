import { describe, expect, it } from 'vitest';
import { keyMeaning, keyMove, MAX, MIN } from '../../src/shared/band';
import { rng } from '../../src/shared/paint';

describe('light band keys', () => {
  it('moves with the arrows and stops at the edges', () => {
    expect(keyMove(0.5, 'ArrowRight')).toBeCloseTo(0.53);
    expect(keyMove(0.5, 'ArrowLeft')).toBeCloseTo(0.47);
    expect(keyMove(MAX, 'ArrowRight')).toBe(MAX);
    expect(keyMove(MIN, 'ArrowLeft')).toBe(MIN);
    expect(keyMove(0.5, 'Home')).toBe(MIN);
    expect(keyMove(0.5, 'End')).toBe(MAX);
  });
  it('ignores other keys, so Tab still leaves the band', () => {
    for (const key of ['Tab', 'ArrowUp', 'ArrowDown', ' ']) expect(keyMove(0.5, key)).toBeNull();
  });
});

describe('parade keys', () => {
  const press = (key: string, shiftKey = false) => keyMeaning({ key, shiftKey });
  it('goes on with down and space, and back with up', () => {
    for (const key of ['ArrowDown', 'PageDown', ' ']) expect(press(key)).toBe('next');
    for (const key of ['ArrowUp', 'PageUp']) expect(press(key)).toBe('previous');
    expect(press(' ', true)).toBe('previous');
  });
  it('leaves sideways to the band and the rest to the browser', () => {
    expect(press('ArrowLeft')).toBe('left');
    expect(press('ArrowRight')).toBe('right');
    expect(press('Tab')).toBeNull();
  });
});

it('draws the same random numbers from the same seed', () => {
  const a = rng(42), b = rng(42);
  expect([a(), a(), a()]).toEqual([b(), b(), b()]);
});
