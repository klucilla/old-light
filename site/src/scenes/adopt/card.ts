/** The card on the home page: the known example adding up. The photos of the queue are for the visitors, so none of them is shown here. */
import type { SceneFactory, Stage } from '../../shared/types';
import { load, loadQueue, type Loaded } from './piece';
import { watch } from './watch';

let example: Promise<Loaded> | undefined;
const scene: SceneFactory = async (s: Stage) => {
  example ??= loadQueue().then((q) => load(q, q.example));
  return watch(await example, 7, () => {})(s);
};
export default scene;
