import type { SetDef } from '../scenery';
import { BUS_SETS } from './bus';
import { COCO_SETS } from './coco';
import { FABLE_SETS } from './fables';
import { FINDING_OUT_SETS } from './finding-out';
import { NIGHT_SETS } from './night';
import { SEA_SETS } from './sea';
import { SUN_SETS } from './sun';

/** The design of every spread, by the name of its scenery. */
export const SETS: Readonly<Record<string, SetDef>> = { ...SUN_SETS, ...SEA_SETS, ...COCO_SETS, ...BUS_SETS, ...NIGHT_SETS, ...FABLE_SETS, ...FINDING_OUT_SETS };
