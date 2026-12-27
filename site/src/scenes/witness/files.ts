/** Downloads of this page. They are kept, because a scene is built again on every resize. */
import { dataUrl } from '../../shared/modules';

const kept = new Map<string, Promise<unknown>>();
export const keep = <T>(name: string, get: (url: string) => Promise<T>): Promise<T> => {
  let file = kept.get(name) as Promise<T> | undefined;
  if (!file) {
    file = get(dataUrl('witness', name));
    file.catch(() => kept.delete(name));
    kept.set(name, file);
  }
  return file;
};
export const photo = (name: string) =>
  keep(name, async (url) => {
    const image = new Image();
    image.src = url;
    await image.decode();
    return image;
  });
export const json = <T>(name: string) => keep(name, async (url) => (await (await fetch(url)).json()) as T);
