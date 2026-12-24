import type { BookId } from '../data/types';
import type { Act } from '../scene/Show';
import { bus } from './bus';
import { coco } from './coco';
import { dino } from './dino';
import { feel } from './feel';
import { fire } from './fire';
import { grapes } from './grapes';
import { hare } from './hare';
import { lion } from './lion';
import { night } from './night';
import { sea } from './sea';
import { seed } from './seed';
import { space } from './space';
import { sun } from './sun';
import { wind } from './wind';
import { wolf } from './wolf';

/** The acts on one page, by the id of whoever is tapped. */
export type PageActs = Readonly<Record<string, Act>>;

/** Every book's scenes, page by page. What anybody does when they are tapped is written in here. */
export const ACTS: Readonly<Record<BookId, readonly PageActs[]>> = { sun, sea, coco, bus, night, hare, grapes, wolf, lion, wind, dino, fire, space, seed, feel };
