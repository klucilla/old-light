/** The date written in a JPEG, and nothing else: the place, the camera and the rest are passed over. */
export type When = { /** as the camera wrote it: 2021-04-21T23:10 */ local: string; /** +hh:mm, when the camera wrote it */ zone: string | null };

const DATE = 0x9003, ZONE = 0x9011, MORE = 0x8769;

/** Reads the first pieces of the file. Null when there is no date, or when it makes no sense. */
export function readWhen(bytes: Uint8Array): When | null {
  try {
    const v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    if (v.getUint16(0) !== 0xffd8) return null;
    for (let o = 2; o + 4 < v.byteLength; ) {
      const mark = v.getUint16(o), size = v.getUint16(o + 2);
      if (mark >> 8 !== 0xff || mark === 0xffda) return null;
      if (mark === 0xffe1 && v.getUint32(o + 4) === 0x45786966) return inside(v, o + 10); // "Exif"
      o += 2 + size;
    }
  } catch {
    // A file that ends too early, or that is broken, has no date for us
  }
  return null;
}

function inside(v: DataView, start: number): When | null {
  const small = v.getUint16(start) === 0x4949, u16 = (o: number) => v.getUint16(start + o, small), u32 = (o: number) => v.getUint32(start + o, small);
  const entry = (list: number, tag: number) => { for (let i = 0; i < u16(list); i++) if (u16(list + 2 + 12 * i) === tag) return list + 2 + 12 * i; return null; };
  const text = (o: number | null) => {
    if (o === null) return '';
    const n = Math.min(u32(o + 4), 32), from = n > 4 ? u32(o + 8) : o + 8;
    let s = '';
    for (let i = 0; i < n; i++) { const c = v.getUint8(start + from + i); if (!c) break; s += String.fromCharCode(c); }
    return s;
  };
  const more = entry(u32(4), MORE);
  if (more === null) return null;
  const list = u32(more + 8), d = /^(\d{4}):(\d\d):(\d\d) (\d\d):(\d\d)/.exec(text(entry(list, DATE))), zone = text(entry(list, ZONE));
  if (!d || +d[1]! < 1900 || +d[2]! < 1 || +d[2]! > 12 || +d[3]! < 1 || +d[3]! > 31) return null;
  return { local: `${d[1]}-${d[2]}-${d[3]}T${d[4]}:${d[5]}`, zone: /^[+-]\d\d:\d\d$/.test(zone) ? zone : null };
}

/** In milliseconds, UTC. Without a zone, the one of this device: that is where most photos are opened. */
export const moment = (local: string, zone: string | null): number => Date.parse(zone ? `${local}:00${zone}` : local);
