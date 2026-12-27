/** One drawing for each example. The first one, `three-in-the-noise`, is the search itself. */
import type { SceneFactory } from '../../shared/types';
import crowd from './crowd';
import flyby from './flyby';
import noise from './noise';
import tail from './tail';
import visitor from './visitor';

const DRAW: Record<string, SceneFactory> = { 'two-tails': tail, 'from-another-star': visitor, 'close-call': flyby, 'all-the-same-way': crowd };
const scene: SceneFactory = (s) => (DRAW[s.example] ?? noise)(s);
export default scene;
