/** Two kinds of picture: T Coronae Borealis, where the band is the calendar, and the films of real plates. */
import type { SceneFactory } from '../../shared/types';
import calendar from './calendar';
import film from './film';

const scene: SceneFactory = (stage) => (stage.example === 't-coronae-borealis' ? calendar(stage) : film(stage));
export default scene;
