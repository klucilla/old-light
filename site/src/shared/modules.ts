import type { SceneFactory } from './types';

/** Folder names, in the order they appear on the home page. */
export const MODULES = ['planets', 'witness', 'stars', 'asteroids', 'worlds'] as const;
export type ModuleId = (typeof MODULES)[number];

/** Each scene is its own chunk and only loads when it is about to be seen. */
export const loadScene: Record<ModuleId, () => Promise<{ default: SceneFactory }>> = {
  planets: () => import('../scenes/planets/scene'),
  witness: () => import('../scenes/witness/scene'),
  stars: () => import('../scenes/stars/scene'),
  asteroids: () => import('../scenes/asteroids/scene'),
  worlds: () => import('../scenes/worlds/scene'),
};

export const isModule = (id: string | undefined): id is ModuleId => MODULES.includes(id as ModuleId);

/** Address of a file in `site/public/data/<folder>/`. */
export const dataUrl = (id: ModuleId, file: string) => `${import.meta.env.BASE_URL}data/${id}/${file}`;
