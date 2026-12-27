/** The "save video" button: draws the scene again, frame by frame, into a short vertical video. */
import { beam } from './band';
import { canvas as makeCanvas, clamp, context, hexToRgb, mix, smooth } from './paint';
import { drawFrame } from './stage';
import { ANTIQUE, fontsReady, MODERN, NIGHT, SILVER, WHITE } from './theme';
import type { Ctx, Example, Lang, SceneFactory, SceneInstance, Stage } from './types';

export const CLIP = { w: 1080, h: 1350, fps: 30 } as const;
const SCALE = 2;
const W = CLIP.w / SCALE, H = CLIP.h / SCALE, HEAD = 128, FOOT = 84;

/** Without a `path` of its own, a scene opens on the old side, reveals the new one and settles in the middle. */
export function clipPath(t: number, seconds: number): number {
  const k = clamp(t / seconds);
  if (k < 0.14) return 0.96;
  if (k < 0.62) return mix(0.96, 0.1, smooth(0.14, 0.62, k));
  return mix(0.1, 0.5, smooth(0.62, 0.86, k));
}

/** Breaks text into lines that fit `width`. */
export function wrap(measure: (s: string) => number, text: string, width: number): string[] {
  const lines: string[] = [];
  let line = '';
  for (const word of text.split(' ')) {
    const longer = line ? `${line} ${word}` : word;
    if (line && measure(longer) > width) {
      lines.push(line);
      line = word;
    } else line = longer;
  }
  return line ? [...lines, line] : lines;
}

function frameText(g: Ctx, content: Example, lang: Lang, side: 'old' | 'new'): void {
  const old = side === 'old';
  g.fillStyle = old ? content.glass : NIGHT;
  g.fillRect(0, 0, W, HEAD);
  g.fillRect(0, H - FOOT, W, FOOT);
  g.fillStyle = old ? SILVER : WHITE;
  g.textAlign = 'left';
  const size = old ? 35 : 31, step = 40;
  g.font = old ? `700 ${size}px ${ANTIQUE}` : `800 ${size}px ${MODERN}`;
  const lines = wrap((s) => g.measureText(s).width, content.phrase[lang], W - 48);
  lines.forEach((line, i) => g.fillText(line, 24, HEAD / 2 + 12 + (i - (lines.length - 1) / 2) * step));
  g.font = old ? `700 21px ${ANTIQUE}` : `800 19px ${MODERN}`;
  g.fillText('Old light. New discoveries.', 24, H - FOOT + 36);
  g.font = old ? `400 17px ${ANTIQUE}` : `400 16px ${MODERN}`;
  g.fillText('oldlight.refute.science', 24, H - FOOT + 61);
  if (!content.note) return;
  g.textAlign = 'right';
  wrap((s) => g.measureText(s).width, content.note[lang], 170).forEach((line, i, all) =>
    g.fillText(line, W - 24, H - FOOT + 61 - (all.length - 1 - i) * 21),
  );
}

export async function makeClip(
  factory: SceneFactory,
  example: string,
  content: Example,
  lang: Lang,
  onProgress: (done: number) => void,
): Promise<{ blob: Blob; extension: 'mp4' | 'webm' }> {
  await fontsReady(4000);
  const stage: Stage = {
    example, w: W, h: H - HEAD - FOOT, dpr: SCALE, wide: false, cx: 0.5,
    glass: hexToRgb(content.glass), lang, where: 'clip', still: false, host: null, tools: null, repaint: () => {},
  };
  const scene = await factory(stage);
  const c = makeCanvas(CLIP.w, CLIP.h), g = context(c);
  const seconds = content.clipSeconds, frames = Math.round(seconds * CLIP.fps);
  const text = { old: makeCanvas(CLIP.w, CLIP.h), new: makeCanvas(CLIP.w, CLIP.h) };
  for (const side of ['old', 'new'] as const) {
    const q = context(text[side]);
    q.scale(SCALE, SCALE);
    frameText(q, content, lang, side);
  }
  const draw = (i: number) => drawClip(g, scene, stage, text, i / CLIP.fps, seconds);
  try {
    return (await encode(c, frames, draw, onProgress)) ?? (await record(c, frames, draw, onProgress));
  } finally {
    scene.dispose?.();
  }
}

function drawClip(
  g: Ctx, scene: SceneInstance, stage: Stage, text: { old: HTMLCanvasElement; new: HTMLCanvasElement }, t: number, seconds: number,
): void {
  const p = scene.path?.(t) ?? clipPath(t, seconds), x = p * W, cut = Math.round(clamp(x, 0, W) * SCALE);
  g.setTransform(1, 0, 0, 1, 0, 0);
  if (cut > 0) g.drawImage(text.old, 0, 0, cut, CLIP.h, 0, 0, cut, CLIP.h);
  if (cut < CLIP.w) g.drawImage(text.new, cut, 0, CLIP.w - cut, CLIP.h, cut, 0, CLIP.w - cut, CLIP.h);
  g.setTransform(SCALE, 0, 0, SCALE, 0, HEAD * SCALE);
  drawFrame(g, scene, stage, { t, p, x });
  g.setTransform(SCALE, 0, 0, SCALE, 0, 0);
  beam(g, x, H);
}

/** Encodes as fast as the device can. Returns null when the browser has no video encoder. */
async function encode(c: HTMLCanvasElement, frames: number, draw: (i: number) => void, onProgress: (done: number) => void) {
  if (typeof VideoEncoder === 'undefined') return null;
  const mb = await import('mediabunny');
  const quality = new mb.Quality({ bitrate: 6_000_000 });
  const size = { width: CLIP.w, height: CLIP.h, quality };
  // H.264 in MP4 plays everywhere people share videos. WebM is for browsers that cannot make it.
  const h264 = await mb.getFirstEncodableVideoCodec(['avc'], size);
  const codec = h264 ?? (await mb.getFirstEncodableVideoCodec(['vp9', 'vp8'], size));
  if (!codec) return null;
  const target = new mb.BufferTarget();
  const output = new mb.Output({ format: h264 ? new mb.Mp4OutputFormat() : new mb.WebMOutputFormat(), target });
  const source = new mb.CanvasSource(c, { codec, quality });
  output.addVideoTrack(source, { frameRate: CLIP.fps });
  await output.start();
  for (let i = 0; i < frames; i++) {
    draw(i);
    await source.add(i / CLIP.fps, 1 / CLIP.fps);
    if (i % 6 === 0) {
      onProgress(i / frames);
      await new Promise((r) => setTimeout(r)); // lets the page breathe
    }
  }
  await output.finalize();
  const extension = h264 ? 'mp4' as const : 'webm' as const;
  return { blob: new Blob([target.buffer!], { type: `video/${extension}` }), extension };
}

/** Plan B: records the canvas in real time. */
async function record(c: HTMLCanvasElement, frames: number, draw: (i: number) => void, onProgress: (done: number) => void) {
  const type = ['video/mp4', 'video/webm'].find((m) => typeof MediaRecorder !== 'undefined' && MediaRecorder.isTypeSupported(m));
  if (!type) throw new Error('This browser cannot make videos');
  draw(0);
  const recorder = new MediaRecorder(c.captureStream(CLIP.fps), { mimeType: type, videoBitsPerSecond: 6_000_000 });
  const parts: Blob[] = [];
  recorder.ondataavailable = (e) => parts.push(e.data);
  const stopped = new Promise((r) => (recorder.onstop = r));
  recorder.start();
  const begin = performance.now();
  await new Promise<void>((done) => {
    const step = () => {
      const i = Math.floor(((performance.now() - begin) / 1000) * CLIP.fps);
      if (i >= frames) return done();
      draw(i);
      onProgress(i / frames);
      requestAnimationFrame(step);
    };
    step();
  });
  recorder.stop();
  await stopped;
  return { blob: new Blob(parts, { type }), extension: type.endsWith('mp4') ? 'mp4' as const : 'webm' as const };
}
