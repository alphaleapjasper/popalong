import type { Cue } from './SeaReel';
import type { Sounds } from './Shot';

type Note = readonly [at: number, sound: string, volume: number, rate?: number, length?: number];

/** What is heard in every film, and when. Timed by hand, on the film's own clock. */
const SCORE: Readonly<Record<string, readonly Note[]>> = {
  'whale-1': [[0, 'whale', 0.8], [0.3, 'whoosh', 0.3, 0.6], [6.4, 'whale', 0.35, 1.06]],
  'whale-blow': [[0.12, 'whoosh', 0.8, 0.8], [0.22, 'spray', 0.6, 0.85], [1.7, 'whale', 0.5]],
  starfish: [[0.1, 'starfish', 0.8], [1.9, 'starfish', 0.4, 1.12]],
  clam: [[0.15, 'clam', 0.8], [0.78, 'clap', 0.5, 0.7, 0.3], [1.9, 'sparkle', 0.4]],
  'turtle-1': [[0.1, 'turtle', 0.8], [0.9, 'whoosh', 0.32, 0.7], [2.65, 'whoosh', 0.3, 0.62]],
  'turtle-2': [[0.1, 'turtle', 0.8, 0.92], [0.9, 'whoosh', 0.32, 0.74], [2.65, 'whoosh', 0.3, 0.66]],
  seahorse: [[0.15, 'seahorse', 0.8], [0.9, 'seahorse', 0.5, 1.12], [1.5, 'pop', 0.3]],
  'crab-1': [[0.1, 'steps', 0.34, 1.5, 1.2], [1.8, 'steps', 0.34, 1.6, 1], [3.24, 'crab', 0.85, 1, 0.5], [3.71, 'crab', 0.85, 1.06, 0.5]],
  'crab-2': [[0.1, 'crab', 0.6, 0.94], [1.98, 'crab', 0.9, 0.94, 0.5]],
  'crab-3': [[0.1, 'steps', 0.32, 1.7, 1.2], [1.8, 'steps', 0.32, 1.8, 1], [3.35, 'crab', 0.85, 1.06, 0.5]],
  chest: [[0.1, 'chest', 0.85], [1.2, 'sparkle', 0.5], [3.85, 'bump', 0.6, 0.8], [4.2, 'bump', 0.25, 0.95]],
  'jellyfish-1': [[0.1, 'jellyfish', 0.8], [1.2, 'jellyfish', 0.4, 1.1], [2.9, 'whoosh', 0.16, 0.56]],
  'jellyfish-2': [[0.1, 'jellyfish', 0.8, 0.92], [1.2, 'jellyfish', 0.4, 1.02], [2.9, 'whoosh', 0.16, 0.58]],
  'jellyfish-3': [[0.1, 'jellyfish', 0.8, 1.08], [1.2, 'jellyfish', 0.4, 1.18], [2.9, 'whoosh', 0.16, 0.60]],
  'jellyfish-4': [[0.1, 'jellyfish', 0.8, 1.16], [1.2, 'jellyfish', 0.4, 1.26], [2.9, 'whoosh', 0.16, 0.62]],
  octopus: [[0.2, 'whoosh', 0.3, 0.8], [2.1, 'octopus', 0.9]],
  'fish-1': [[0.1, 'fish', 0.6], [0.8, 'splash', 0.4, 1.3], [2.0, 'splash', 0.7, 1.2]],
  'fish-2': [[0.1, 'fish', 0.6, 1.05], [0.8, 'splash', 0.4, 1.36], [2.0, 'splash', 0.7, 1.26]],
  'fish-3': [[0.1, 'fish', 0.6, 1.1], [0.8, 'splash', 0.4, 1.42], [2.0, 'splash', 0.7, 1.32]],
  'fish-4': [[0.1, 'fish', 0.6, 1.15], [0.8, 'splash', 0.4, 1.48], [2.0, 'splash', 0.7, 1.38]],
  'fish-5': [[0.1, 'fish', 0.6, 1.2], [0.8, 'splash', 0.4, 1.54], [2.0, 'splash', 0.7, 1.44]],
  // It calls, dips under, bursts out, dives in, and calls again when it is back.
  dolphin: [[0.1, 'dolphin', 0.9], [0.5, 'splash', 0.2, 1.3], [1.3, 'splash', 0.55], [3.3, 'splash', 0.85, 0.9], [5.4, 'splash', 0.2, 1.3], [5.9, 'dolphin', 0.5, 1.08]],
  pufferfish: [[0.2, 'pufferfish', 0.9], [2.1, 'pop', 0.4, 0.8]],
};

/** Every sound of a film, for the list of files to fetch. */
export const soundsIn = (take: string): string[] => [...new Set((SCORE[take] ?? []).map(([, sound]) => sound))];

/** `level` is lower for something nobody asked for, so that the storyteller can be heard. */
export const seaCues = (play: Sounds, take: string, level = 1): Cue[] =>
  (SCORE[take] ?? []).map(([at, sound, volume, rate = 1, length]) => ({ at, run: () => play(sound, { volume: volume * level, rate, ...(length ? { length } : {}) }) }));
