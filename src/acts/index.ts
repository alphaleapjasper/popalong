import type { BookId } from '../data/types';
import type { Act } from '../scene/Show';
import { bus } from './bus';
import { dino } from './dino';
import { fire } from './fire';
import { space } from './space';

/** The acts on one page, by the id of whoever is tapped. */
export type PageActs = Readonly<Record<string, Act>>;

/** Every book's scenes, page by page. What anybody does when they are tapped is written in here. */
export const ACTS: Readonly<Record<BookId, readonly PageActs[]>> = {
  sun: [], sea: [], coco: [], bus, night: [],
  hare: [], grapes: [], wolf: [], lion: [], wind: [],
  dino, fire, space, seed: [], feel: [],
};
