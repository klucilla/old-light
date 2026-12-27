import { describe, expect, it } from 'vitest';
import { keyMove, MAX, MIN } from '../../src/shared/band';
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
    expect(keyMove(0.5, 'Tab')).toBeNull();
  });
});

it('draws the same random numbers from the same seed', () => {
  const a = rng(42), b = rng(42);
  expect([a(), a(), a()]).toEqual([b(), b(), b()]);
});
