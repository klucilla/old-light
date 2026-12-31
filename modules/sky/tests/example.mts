/** The names of one photo, made ahead by the same program that runs on the phone. Used by sky/example.py. */
import { readFileSync } from 'node:fs';
import { measure } from '../../../site/src/scenes/sky/measure.ts';
import { marksOf, nightOf, strangers, type Figures, type Names, type Things } from '../../../site/src/scenes/sky/names.ts';
import { points } from '../../../site/src/scenes/sky/points.ts';
import { refine, solve, unpack } from '../../../site/src/scenes/sky/solve.ts';

const data = (f: string) => readFileSync(new URL(`../../../site/public/data/${f}`, import.meta.url)), read = <T>(f: string) => JSON.parse(data(f).toString('utf8')) as T;
const input = readFileSync(0), n = input.readUInt32LE(0), { w, h } = JSON.parse(input.toString('utf8', 4, 4 + n)) as { w: number; h: number };
const stars = unpack(data('sky/stars.bin')), things = read<Things>('sky/things.json'), found = points({ w, h, at: Float32Array.from(input.subarray(4 + n)) }), a = solve(w, h, found, stars);
if (!a.place) throw new Error(a.why);
const place = refine(a.place, w, h, found, stars), m = measure(place, w, h, found, stars), marks = marksOf(place, w, h, found, stars, read<Names>('sky/names.json'), things, read<{ lines: Figures }>('adopt/sky.json').lines, m);
const night = nightOf(place, w, h, found, stars, things, m, Date.parse(`${process.argv[2]}T12:00:00Z`)), all = [...marks.marks, ...night.marks, ...strangers(place, w, h, found, stars, things, night.marks)];
process.stdout.write(JSON.stringify({ day: process.argv[2], wide: Math.round(place.wide), mirrored: place.mirrored, seen: m.seen, inside: m.inside, limit: m.limit, ...marks, marks: all, night: { ...night, marks: [] } }) + '\n');
