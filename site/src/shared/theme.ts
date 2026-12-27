export const INK = '#26366e';
export const SILVER = '#17181b';
export const NIGHT = '#130e16';
export const WHITE = '#fff6e6';

/** Font stacks for canvas text: ink notes, old print, new print. */
export const HAND = '"La Belle Aurore","Segoe Script",cursive';
export const ANTIQUE = '"Old Standard TT","Times New Roman",serif';
export const MODERN = '"Schibsted Grotesk Variable",system-ui,sans-serif';

/** Loads the fonts the canvases use. Never blocks a scene for longer than `limit` ms. */
export async function fontsReady(limit = 900): Promise<void> {
  const faces = [`20px ${HAND}`, `400 20px ${ANTIQUE}`, `700 20px ${ANTIQUE}`, `400 20px ${MODERN}`, `800 20px ${MODERN}`];
  const all = Promise.allSettled(faces.map((f) => document.fonts.load(f)));
  await Promise.race([all, new Promise((r) => setTimeout(r, limit))]);
}
