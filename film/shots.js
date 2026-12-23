import { advert } from './shots/advert.js';
import { flat } from './shots/flat.js';
import { end, night } from './shots/night.js';
import { friends, stories, wall } from './shots/numbers.js';
import { tablet } from './shots/tablet.js';
import { title } from './shots/title.js';
import { worlds } from './shots/worlds.js';
import { LATE } from './smoke.js';

// The rocket takes one more bar than the rest of the film was cut for. Everybody after it keeps their own clock, and comes on later.
for (const shot of [tablet, advert, stories, wall, friends, night, end]) shot.late = LATE;

/** The film, in order. */
export const SHOTS = [flat, title, worlds, tablet, advert, stories, wall, friends, night, end];
