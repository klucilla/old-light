/** What the page of a project shows, and in which order: the story of the day, and then only what this device has not seen. */
import type { Story } from './story';

export type Told = Story & { key: string };
/** One of the examples of the page: its words and its scene are already in the page. */
export interface Fixed {
  key: string;
  /** The picture that goes with its link. */
  share?: string | null;
}
export interface Deck {
  /** Which story opens the page on each day, from yesterday to two weeks ahead. The robot chose them. */
  opens: Record<string, string>;
  /** How many of the days ahead stay out of the deck. */
  hold: number;
  /** All of them, news first: `day/2026-12-28`, `archive/doughnut`, `example/mira`. */
  order: string[];
  stories: Record<string, Told | Fixed>;
}

/** The story of the day changes at midnight in Brasília, for everybody. Brazil has no summer time. */
export const dayInBrasilia = (now: Date): string => new Date(now.getTime() - 3 * 3_600_000).toISOString().slice(0, 10);
export const idOf = (name: string): string => name.slice(name.indexOf('/') + 1);

/** The story in the address: `/stars/mira/`, or `/stars/#mira` in the links of before. */
export const askedIn = ({ pathname, hash }: { pathname: string; hash: string }): string => decodeURIComponent(hash.slice(1) || (pathname.split('/')[2] ?? ''));

export interface Dealt {
  /** The story of the day. Null when no story has rested enough: the page then goes straight to the deck. */
  opener: string | null;
  names: string[];
  /** Another story opens the page tomorrow. */
  more: boolean;
}
/** `asked` is the story in the address. It comes first, even when it was seen before: somebody sent it. */
export function deal(deck: Deck, seen: ReadonlySet<string>, day: string, asked = ''): Dealt {
  const there = (name?: string) => (name && deck.stories[name] ? name : null);
  const opener = there(deck.opens[day]);
  const ahead = Object.keys(deck.opens).filter((d) => d > day).sort();
  const held = new Set(ahead.slice(0, deck.hold).map((d) => deck.opens[d]!));
  const sent = asked ? there(deck.order.find((name) => idOf(name) === asked)) : null;
  const rest = deck.order.filter((name) => there(name) && !held.has(name) && !seen.has(deck.stories[name]!.key));
  return { opener, names: [...new Set([sent, opener, ...rest].filter((name) => name !== null))], more: ahead.length > 0 };
}
