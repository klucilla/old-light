/** One drawing for each example. Each one loads on its own, so the page opens with only the first. */
import type { SceneFactory } from '../../shared/types';

const drawings: Record<string, () => Promise<{ default: SceneFactory }>> = {
  'toi-6478-b': () => import('./dark'),
  'lalande-21185': () => import('./neighbors'),
  'toi-451-d': () => import('./bite'),
  'qatar-3-b': () => import('./twins'),
  'kmt-2023-blg-1431l-b': () => import('./scales'),
};

const scene: SceneFactory = async (s) => {
  const load = drawings[s.example];
  if (!load) throw new Error(`No drawing for ${s.example}`);
  return (await load()).default(s);
};
export default scene;
