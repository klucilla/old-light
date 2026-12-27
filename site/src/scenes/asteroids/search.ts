/** Tries every direction and speed on the visitor's graphics card. Same shader and same limits as modules/asteroids. */
import type { Known, Night } from './night';
import shader from './search.wgsl?raw';

/** Fixed in modules/asteroids/asteroids/stack.py before the first search. */
const WEST = [8, 45] as const, SOUTH = [-15, 15] as const, STEP = 0.7, THRESHOLD = 7, LEAST = 3, SIGMA = 0.8;
const ROOM = 1 << 14, HIT = 24; // hits that fit in one round, and bytes of each
const AT_ONCE = 8, SECONDS = 6; // a fast card would be done in a blink. This way everybody sees it, and it stays cool

export interface Track extends Omit<Known, 'V'> {
  snr: number;
}
export interface Progress {
  done: number;
  speeds: [number, number][];
  /** The strongest dot at each speed that has one. */
  best: Map<number, number>;
}
export class NoCard extends Error {}

const grid = ([from, to]: readonly [number, number]) => Array.from({ length: Math.ceil((to + STEP / 2 - from) / STEP) }, (_, i) => from + i * STEP);

/** Many neighbouring guesses light up for one object. Keep the best of each family. */
function separate(hits: Track[], reach: number): Track[] {
  const kept: Track[] = [], times = Array.from({ length: 25 }, (_, i) => (i / 12 - 1) * reach);
  let left = hits.sort((a, b) => b.snr - a.snr);
  while (left[0]) {
    const o = left[0];
    kept.push(o);
    left = left.filter((q) => times.every((t) => Math.hypot(q.x - o.x + (q.vx - o.vx) * t, q.y - o.y + (q.vy - o.vy) * t) >= 5));
  }
  return kept;
}

export async function searchNight(n: Night, stop: AbortSignal, tell: (p: Progress) => void): Promise<Track[]> {
  const adapter = await navigator.gpu?.requestAdapter().catch(() => null);
  if (!adapter || adapter.info.isFallbackAdapter) throw new NoCard();
  const gpu = await adapter.requestDevice();
  try {
    const { w, h } = n, photos = n.hours.length, order = n.hours.map((_, i) => i).sort((a, b) => n.hours[a]! - n.hours[b]!);
    const speeds = grid(WEST).flatMap((vx) => grid(SOUTH).map((vy): [number, number] => [vx, vy]));
    let round = AT_ONCE;

    const { STORAGE, UNIFORM, COPY_DST, COPY_SRC, MAP_READ } = GPUBufferUsage;
    const make = (size: number, usage: number) => gpu.createBuffer({ size, usage });
    const job = make(48, UNIFORM | COPY_DST), levels = make(Math.ceil(n.levels.length / 4) * 4, STORAGE | COPY_DST);
    const soft = make(4 * w * h * photos, STORAGE), sorted = make(4 * photos, STORAGE | COPY_DST), shifts = make(8 * photos * round, STORAGE | COPY_DST);
    const hits = make(4 + HIT * ROOM, STORAGE | COPY_SRC | COPY_DST), answer = make(hits.size, MAP_READ | COPY_DST);
    gpu.queue.writeBuffer(levels, 0, n.levels as Uint8Array<ArrayBuffer>, 0, n.levels.length & ~3);
    gpu.queue.writeBuffer(sorted, 0, new Uint32Array(order));

    const r = [0, 1, 2, 3].map((i) => Math.exp(-0.5 * (i / SIGMA) ** 2)) as [number, number, number, number], total = r[0] + 2 * (r[1] + r[2] + r[3]);
    const setup = (count: number) => {
      const data = new ArrayBuffer(48);
      new Uint32Array(data).set([w, h, photos, count, ROOM]);
      new Float32Array(data).set([n.noise, THRESHOLD, LEAST, ...r.map((v) => v / total)], 5);
      gpu.queue.writeBuffer(job, 0, data);
    };
    const module = gpu.createShaderModule({ code: shader });
    const pass = async (entryPoint: string, buffers: Record<number, GPUBuffer>) => {
      const pipeline = await gpu.createComputePipelineAsync({ layout: 'auto', compute: { module, entryPoint } });
      const group = gpu.createBindGroup({ layout: pipeline.getBindGroupLayout(0), entries: Object.entries(buffers).map(([binding, buffer]) => ({ binding: Number(binding), resource: { buffer } })) });
      return (encoder: GPUCommandEncoder, depth: number) => {
        const work = encoder.beginComputePass();
        work.setPipeline(pipeline);
        work.setBindGroup(0, group);
        work.dispatchWorkgroups(Math.ceil(w / 8), Math.ceil(h / 8), depth);
        work.end();
      };
    };
    const soften = await pass('soften', { 0: job, 1: levels, 2: soft });
    const search = await pass('search', { 0: job, 2: soft, 3: sorted, 4: shifts, 5: hits });
    setup(0);
    const first = gpu.createCommandEncoder();
    soften(first, photos);
    gpu.queue.submit([first.finish()]);

    const found: Track[] = [], best = new Map<number, number>();
    let seen = 0, last = performance.now();
    for (let i = 0; i < speeds.length; ) {
      do {
        const now = await new Promise(requestAnimationFrame); // also pauses the search while the page is hidden
        seen += Math.min(100, now - last);
        last = now;
      } while (!stop.aborted && seen < (i / speeds.length) * SECONDS * 1000);
      stop.throwIfAborted();
      const now = speeds.slice(i, i + round), slide = new Int32Array(2 * photos * now.length), begin = performance.now();
      let j = 0;
      for (const [vx, vy] of now)
        for (const k of order) {
          slide[j++] = Math.round(vx * n.hours[k]! + n.dx[k]!);
          slide[j++] = Math.round(vy * n.hours[k]! + n.dy[k]!);
        }
      gpu.queue.writeBuffer(shifts, 0, slide);
      gpu.queue.writeBuffer(hits, 0, new Uint32Array(1));
      setup(now.length);
      const encoder = gpu.createCommandEncoder();
      search(encoder, now.length);
      encoder.copyBufferToBuffer(hits, 0, answer, 0, hits.size);
      gpu.queue.submit([encoder.finish()]);
      await answer.mapAsync(GPUMapMode.READ);
      const data = new DataView(answer.getMappedRange()), count = data.getUint32(0, true);
      if (count > ROOM) throw new Error(`${count} hits do not fit in the list`);
      for (let at = 4; at < 4 + HIT * count; at += HIT) {
        const speed = i + data.getUint32(at + 8, true), [vx, vy] = speeds[speed]!, snr = data.getFloat32(at + 12, true);
        found.push({ name: '', x: data.getUint32(at, true), y: data.getUint32(at + 4, true), vx, vy, snr });
        best.set(speed, Math.max(best.get(speed) ?? 0, snr));
      }
      answer.unmap();
      i += now.length;
      // A slow card gets less to do at a time, so the page keeps moving
      if (performance.now() - begin > 60) round = Math.max(1, round >> 1);
      tell({ done: i, speeds, best });
    }
    const tracks = separate(found, Math.max(...n.hours.map(Math.abs)));
    for (const t of tracks) t.name = n.known.find((o) => Math.hypot(o.x - t.x, o.y - t.y) < 4 && Math.hypot(o.vx - t.vx, o.vy - t.vy) < 2.5)?.name ?? '';
    return tracks;
  } finally {
    gpu.destroy();
  }
}
