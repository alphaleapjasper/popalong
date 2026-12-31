import type { Cue } from './SeaReel';
import type { Sounds } from './Shot';

export type Note = readonly [at: number, sound: string, volume: number, rate?: number, length?: number];

export interface Score {
  /** Every sound of a film, for the list of files to fetch. */
  readonly soundsIn: (take: string) => string[];
  /** `level` is lower for something nobody asked for, so that the storyteller can be heard. */
  readonly cues: (play: Sounds, take: string, level?: number) => Cue[];
}

export const scoreOf = (score: Readonly<Record<string, readonly Note[]>>): Score => ({
  soundsIn: (take) => [...new Set((score[take] ?? []).map(([, sound]) => sound))],
  cues: (play, take, level = 1) =>
    (score[take] ?? []).map(([at, sound, volume, rate = 1, length]) => ({ at, run: () => play(sound, { volume: volume * level, rate, ...(length ? { length } : {}) }) })),
});
