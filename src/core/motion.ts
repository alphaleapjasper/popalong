/** Motions of real people, as they were recorded. `studio/motion.py` brings them in. */

import recorded from '../data/motion.json';

export type ClipName = keyof typeof recorded.clips;
export type Turn4 = [x: number, y: number, z: number, w: number];

/** The bones that were recorded, from the hips outwards. */
export const BONES: readonly string[] = recorded.bones;

export interface Clip {
  readonly seconds: number;
  /** For a way of going: how far one round takes a body, in lengths of its leg. */
  readonly far: number;
  readonly count: number;
  /** For every picture: which feet are on the ground. 1 is the left one, 2 the right one, 3 both. */
  readonly down: string;
  readonly turns: Int16Array;
  readonly moves: Int16Array;
}

function unpacked(text: string): Int16Array {
  const bytes = Uint8Array.from(atob(text), (letter) => letter.charCodeAt(0));
  return new Int16Array(bytes.buffer);
}

const opened = new Map<ClipName, Clip>();

export function clipOf(name: ClipName): Clip {
  const known = opened.get(name);
  if (known) return known;
  const { turns, moves, ...rest } = recorded.clips[name];
  const clip: Clip = { ...rest, turns: unpacked(turns), moves: unpacked(moves) };
  opened.set(name, clip);
  return clip;
}

/** Which two pictures a moment lies between, and how far along. A way of going goes round and round; anything else stops at its last picture. */
function between({ count, far }: Clip, share: number): readonly [number, number, number] {
  if (far) {
    const at = (((share % 1) + 1) % 1) * count;
    const first = Math.floor(at) % count;
    return [first, (first + 1) % count, at - Math.floor(at)];
  }
  const at = Math.min(1, Math.max(0, share)) * (count - 1);
  const first = Math.min(count - 2, Math.floor(at));
  return [first, first + 1, at - first];
}

const UNIT = 1 / 32767;

/** How a bone is turned at a moment, from 0 to 1, as seen from in front and not from the bone it hangs from. */
export function turnAt(clip: Clip, bone: number, share: number, into: Turn4): Turn4 {
  const [a, b, t] = between(clip, share);
  const { turns } = clip;
  const [i, j] = [(a * BONES.length + bone) * 3, (b * BONES.length + bone) * 3];
  const [ax, ay, az] = [(turns[i] ?? 0) * UNIT, (turns[i + 1] ?? 0) * UNIT, (turns[i + 2] ?? 0) * UNIT];
  const [bx, by, bz] = [(turns[j] ?? 0) * UNIT, (turns[j + 1] ?? 0) * UNIT, (turns[j + 2] ?? 0) * UNIT];
  const aw = Math.sqrt(Math.max(0, 1 - ax * ax - ay * ay - az * az));
  const bw = Math.sqrt(Math.max(0, 1 - bx * bx - by * by - bz * bz));
  return mixed([ax, ay, az, aw], [bx, by, bz, bw], t, into);
}

/** Part of the way from one turn to another, the short way round. */
export function mixed(a: Readonly<Turn4>, b: Readonly<Turn4>, t: number, into: Turn4): Turn4 {
  const way = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3] < 0 ? -1 : 1;
  for (const i of [0, 1, 2, 3] as const) into[i] = a[i] * (1 - t) + b[i] * way * t;
  const long = Math.hypot(...into) || 1;
  for (const i of [0, 1, 2, 3] as const) into[i] /= long;
  return into;
}

/** The bone on the other side of the body. */
export const TWINS: readonly number[] = BONES.map((name) => {
  const twin = BONES.indexOf(name.replace(/[LR]$/, (side) => (side === 'L' ? 'R' : 'L')));
  return twin < 0 ? BONES.indexOf(name) : twin;
});

/** The same as in a mirror: whatever the right hand does, the left one does. */
export function mirroredAt(clip: Clip, bone: number, share: number, into: Turn4): Turn4 {
  turnAt(clip, TWINS[bone] ?? bone, share, into);
  into[1] = -into[1];
  into[2] = -into[2];
  return into;
}

/** Where the hips are at a moment, from where they belong: to the left, up and forwards, in lengths of a leg. */
export function moveAt(clip: Clip, share: number): readonly [number, number, number] {
  const [a, b, t] = between(clip, share);
  const { moves } = clip;
  const at = (axis: number): number => ((moves[a * 3 + axis] ?? 0) * (1 - t) + (moves[b * 3 + axis] ?? 0) * t) * UNIT;
  return [at(0), at(1), at(2)];
}

export function isDown({ down, count }: Clip, share: number, side: 'L' | 'R'): boolean {
  const at = Math.floor((((share % 1) + 1) % 1) * count);
  return (Number(down[at] ?? 3) & (side === 'L' ? 1 : 2)) > 0;
}

/** The two recorded ways of going on either side of a pace, in leg lengths a second, and how much of the second one it takes. */
export function going(pace: number): { readonly from: Clip; readonly to: Clip; readonly mix: number; readonly far: number } {
  const ways = (['stroll', 'walk', 'jog', 'run'] as const).map(clipOf);
  const speed = ({ far, seconds }: Clip): number => far / seconds;
  // Nobody hurries by degrees: at a certain pace a walk turns into a run.
  const edges = [speed(ways[0] as Clip), speed(ways[1] as Clip) * 1.12, speed(ways[2] as Clip) * 0.84, speed(ways[3] as Clip)];
  let i = 0;
  while (i < 2 && pace > (edges[i + 1] ?? 0)) i += 1;
  const [low, high] = [edges[i] ?? 0, edges[i + 1] ?? 1];
  const mix = Math.min(1, Math.max(0, (pace - low) / (high - low)));
  const [from, to] = [ways[i] as Clip, ways[i + 1] as Clip];
  return { from, to, mix, far: from.far * (1 - mix) + to.far * mix };
}
