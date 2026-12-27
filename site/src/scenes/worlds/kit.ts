/** What every example of this page shares: files, paper behind the words, labels and the path of the band. */
import { dataUrl } from '../../shared/modules';
import { bake, lay, night, plate, say, smooth } from '../../shared/paint';
import { ANTIQUE, MODERN, SILVER, WHITE } from '../../shared/theme';
import type { Ctx, Stage } from '../../shared/types';

const files = new Map<string, Promise<HTMLImageElement>>();
export const load = (name: string) => {
  let file = files.get(name);
  if (!file) {
    const image = new Image();
    image.src = dataUrl('worlds', `${name}.webp`);
    file = image.decode().then(() => image);
    file.catch(() => files.delete(name));
    files.set(name, file);
  }
  return file;
};

/** Where the free area starts: on a wide screen the words take the left part. */
export const leftEdge = (s: Stage) => (s.wide ? s.w * 0.455 : 0);

export const paper = (s: Stage) => {
  const { w, h, wide } = s, x0 = leftEdge(s);
  const backs = [bake(s, (g) => plate(g, s, 71)), bake(s, (g) => night(g, s, 37))] as const;
  /** The sheet the words are written on: solid behind them, then it lets the picture show. */
  const sheets = backs.map((back) =>
    bake(s, (g) => {
      if (!x0) return;
      lay(g, s, back);
      g.globalCompositeOperation = 'destination-in';
      const q = g.createLinearGradient(x0 - 26, 0, x0 + 26, 0);
      q.addColorStop(0, '#000');
      q.addColorStop(1, 'transparent');
      g.fillStyle = q;
      g.fillRect(0, 0, w, h);
    }),
  );

  /** Year and credit in a box of their own, clear of the grip at the bottom of a phone. */
  const label = (g: Ctx, year: string, credit: string, fresh: boolean) => {
    const at = fresh ? w - 18 : x0 + 18, align = fresh ? 'right' : 'left', top = wide ? h - (year ? 82 : 46) : 10;
    const big = fresh ? `800 38px ${MODERN}` : `700 40px ${ANTIQUE}`, small = `400 11px ${MODERN}`, tall = year ? 64 : 28;
    g.font = big;
    let width = g.measureText(year).width;
    g.font = small;
    width = Math.max(width, g.measureText(credit).width);
    g.fillStyle = fresh ? 'rgba(19,14,22,.82)' : 'rgba(218,219,215,.9)';
    g.fillRect((fresh ? at - width : at) - 10, top, width + 20, tall);
    say(g, year, at, top + 38, big, fresh ? WHITE : SILVER, align);
    say(g, credit, at, top + tall - 10, small, fresh ? WHITE : SILVER, align);
  };
  return { backs, sheets, label };
};

/** The band waits on one side of the spot, crosses it, waits longer on the other side, and comes back. */
export const sweep = (s: Stage, span: number, t: number) => {
  const c = t % 7.6;
  return s.cx + span * (1 - 2 * smooth(0.6, 2, c) + 2 * smooth(5.4, 7, c));
};
