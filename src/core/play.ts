import type { ColourName, Lesson, PuppetDef, SpreadDef } from '../data/types';

/** What a child has done on the page that is open. */
export interface PlayState {
  /** Ids of everything tapped so far. */
  readonly found: readonly string[];
  readonly colour?: ColourName;
}

export interface TapResult {
  readonly state: PlayState;
  /** True only on the tap that completes the page. */
  readonly foundAll: boolean;
  readonly puppet?: PuppetDef;
  readonly sound?: string;
  /** Word or number that bursts out of the puppet. */
  readonly label?: string;
  /** Voice clip to speak after the sound. */
  readonly say?: string;
}

const NUMBER_CLIPS = ['word-one', 'word-two', 'word-three', 'word-four', 'word-five'] as const;

interface Lines {
  readonly label: string;
  readonly say?: string;
}

function linesFor(lesson: Lesson, spread: SpreadDef, puppet: PuppetDef, before: PlayState): Lines {
  const isNew = !before.found.includes(puppet.id);
  if (lesson === 'counting' && puppet.counts && isNew) {
    const counted = spread.puppets.filter((p) => p.counts && before.found.includes(p.id)).length;
    const say = NUMBER_CLIPS[counted];
    return { label: String(counted + 1), ...(say ? { say } : {}) };
  }
  if (lesson === 'countdown' && puppet.counts && isNew) {
    const lights = spread.puppets.filter((p) => p.counts);
    const left = lights.length - lights.filter((p) => before.found.includes(p.id)).length;
    const say = NUMBER_CLIPS[left - 1];
    return { label: String(left), ...(say ? { say } : {}) };
  }
  if (lesson === 'colours' && puppet.colour) return { label: puppet.word, say: `word-${puppet.colour}` };
  if (lesson === 'bedtime' && puppet.stays && !isNew) return { label: 'Zzz' };
  return { label: puppet.word, ...(puppet.say ? { say: puppet.say } : {}) };
}

export function startSpread(_spread: SpreadDef): PlayState {
  return { found: [] };
}

export function tapPuppet(state: PlayState, lesson: Lesson, spread: SpreadDef, id: string): TapResult {
  const puppet = spread.puppets.find((p) => p.id === id);
  if (!puppet) return { state, foundAll: false };
  const isNew = !state.found.includes(id);
  const found = isNew ? [...state.found, id] : state.found;
  const colour = puppet.colour ?? state.colour;
  return {
    state: { found, ...(colour ? { colour } : {}) },
    foundAll: isNew && found.length === spread.puppets.length,
    puppet,
    sound: puppet.sound,
    ...linesFor(lesson, spread, puppet, state),
  };
}
