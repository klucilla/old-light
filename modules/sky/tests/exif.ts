/** Puts a small EXIF in a JPEG, for the tests: date, zone, turn, a place on Earth and a name of a phone. The place is the North Pole. */
export function withExif(jpeg: Uint8Array, { date, zone, turn = 1, place = false }: { date?: string; zone?: string; turn?: number; place?: boolean }): Uint8Array {
  const b: number[] = [], u16 = (v: number) => [v & 255, (v >> 8) & 255], u32 = (v: number) => [...u16(v & 65535), ...u16(v >>> 16)], text = (s: string) => [...s, '\0'].map((c) => c.charCodeAt(0));
  type Entry = [tag: number, type: number, count: number, value: number[]];
  /** One list of entries at `from`, and after it what does not fit in four bytes. */
  const dir = (all: Entry[], from: number): number[] => {
    let out = from + 2 + 12 * all.length + 4;
    const head = u16(all.length), tail: number[] = [];
    for (const [tag, type, count, value] of all) {
      head.push(...u16(tag), ...u16(type), ...u32(count));
      if (value.length <= 4) head.push(...value, ...Array<number>(4 - value.length).fill(0));
      else { head.push(...u32(out)); tail.push(...value); out += value.length; }
    }
    return [...head, 0, 0, 0, 0, ...tail];
  };
  const str = (tag: number, s: string): Entry => [tag, 2, s.length + 1, text(s)], parts = (v: number[]) => v.flatMap((x) => [...u32(x), ...u32(1)]);
  const inner = [...(date ? [str(0x9003, date)] : []), ...(zone ? [str(0x9011, zone)] : [])], where: Entry[] = [str(1, 'N'), [2, 5, 3, parts([90, 0, 0])], str(3, 'E'), [4, 5, 3, parts([0, 0, 0])]];
  const main = (a: number, c: number): Entry[] => [str(0x010f, 'SECRETPHONE'), [0x0112, 3, 1, u16(turn)], [0x8769, 4, 1, u32(a)], ...(place ? [[0x8825, 4, 1, u32(c)] as Entry] : [])];
  const a = 8 + dir(main(0, 0), 8).length, more = dir(inner, a), c = a + more.length;
  b.push(...text('Exif'), 0, 0x49, 0x49, 42, 0, ...u32(8), ...dir(main(a, c), 8), ...more, ...(place ? dir(where, c) : []));
  const size = b.length + 2;
  // The place is told a second time in an XMP, as some programs do, and there is a comment
  const part = (mark: number, words: string) => { const w = text(words), n = w.length + 2; return [0xff, mark, n >> 8, n & 255, ...w]; };
  const extra = place ? [...part(0xe1, 'http://ns.adobe.com/xap/1.0/\0<x:xmpmeta><exif:GPSLatitude>SECRETPLACE</exif:GPSLatitude></x:xmpmeta>'), ...part(0xfe, 'SECRETCOMMENT')] : [];
  return new Uint8Array([0xff, 0xd8, 0xff, 0xe1, size >> 8, size & 255, ...b, ...extra, ...jpeg.slice(2)]);
}
