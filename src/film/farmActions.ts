import type { Actor, Box } from './farmLayout';
import type { Cue } from './FarmTake';
import type { Sounds } from './Shot';

// The visible part of the horse every six frames on the original 640 × 352 shot.
// At the far turn the piglet hides its legs. A finger there should find the piglet.
const track: readonly Box[] = [
  [419, 58, 613, 286], [413, 60, 612, 283], [355, 77, 612, 274],
  [303, 85, 616, 276], [269, 95, 607, 281], [256, 107, 530, 261],
  [257, 113, 421, 198], [255, 108, 353, 197], [239, 119, 388, 194],
  [245, 116, 444, 204], [247, 111, 502, 255], [275, 103, 536, 255],
  [324, 103, 553, 253], [406, 87, 586, 265], [475, 75, 595, 276],
  [455, 62, 598, 276], [430, 66, 628, 287], [416, 61, 632, 287],
  [417, 59, 623, 287], [419, 58, 613, 286],
];

function along(boxes: readonly Box[], seconds: number, width: number, height: number): Box {
  const pos = Math.max(0, Math.min(boxes.length - 1, seconds * 4));
  const i = Math.floor(pos);
  const start = boxes[i]!, end = boxes[i + 1] ?? start;
  const at = (k: number) => (start[k]! + (end[k]! - start[k]!) * (pos - i)) / (k % 2 === 0 ? width : height);
  return [at(0), at(1), at(2), at(3)];
}

export const horseAt = (seconds: number): Box => along(track, seconds, 640, 352);

// The chick moves outside its usual tap area while chasing kernels. Positions
// here are measured on the full photograph, every quarter of a second.
const chick: readonly Box[] = [
  [710, 544, 926, 798], [709, 550, 922, 799], [688, 563, 876, 798],
  [646, 585, 871, 806], [588, 607, 832, 809], [570, 607, 815, 813],
  [574, 604, 798, 808], [598, 567, 809, 805], [600, 563, 804, 800],
  [613, 558, 803, 801], [642, 546, 807, 797], [678, 554, 870, 796],
  [704, 561, 918, 792], [717, 554, 932, 796], [711, 546, 928, 798],
  [710, 544, 926, 798],
];

export function touchBox(actor: Actor, seconds?: number): Box {
  const [l, t, r, b] = actor.hit;
  if (seconds === undefined) return actor.hit;
  switch (actor.action?.name) {
    case 'horse-run': return horseAt(seconds);
    case 'chick-peck': return along(chick, seconds, 1672, 941);
    case 'sheep-hop': return [l, t - 0.113 * Math.max(0, 1 - Math.abs(seconds - 1) / 0.64), r, b];
    case 'duck-flap': return [0.346, 0.423, 0.579, b];
    case 'dog-bow': return [l, t, 0.32, b];
    default: return actor.hit;
  }
}

// Hoof contacts, including the quieter steps behind the piglet. Pitch and
// volume follow the weight of each landing and the distance from the camera.
const hoofbeats: readonly [frame: number, level: number, rate: number][] = [
  [10, 0.68, 0.92], [12, 0.48, 1.1], [18, 0.65, 0.97], [21, 0.75, 0.87],
  [25, 0.56, 1.07], [29, 0.53, 0.91], [32, 0.4, 1.04], [37, 0.38, 0.99],
  [41, 0.25, 0.94], [44, 0.26, 1.07], [49, 0.31, 0.97], [54, 0.32, 1.05],
  [58, 0.47, 0.91], [62, 0.37, 1.03], [67, 0.61, 0.94], [71, 0.46, 1.09],
  [77, 0.63, 1.05], [80, 0.75, 0.91], [85, 0.58, 0.97], [89, 0.63, 1.06],
  [93, 0.45, 0.96], [97, 0.51, 1.04], [100, 0.41, 0.89], [106, 0.37, 1.02],
];

export function farmCues(play: Sounds, actor: Actor, sound: string, take: string): Cue[] {
  const cue = (at: number, name: string, volume: number, rate = 1, length?: number): Cue =>
    ({ at, run: () => play(name, { volume, rate, length }) });
  switch (take) {
    case 'horse-run':
      return [cue(0.08, sound, 0.56), ...hoofbeats.map(([frame, level, rate]) => cue(frame / 24, 'hoof', level, rate))];
    case 'hen-peck':
      return [cue(0.04, sound, 0.52, 1, 0.14), cue(24 / 24, 'peck', 0.67), cue(33 / 24, 'peck', 0.54, 1.08), cue(1.6, sound, 0.7, 1, 0.61)];
    case 'chick-peck':
      return [cue(0.05, sound, 0.68), cue(28 / 24, 'peck', 0.37, 1.34), cue(32 / 24, 'peck', 0.28, 1.42), cue(2.45, sound, 0.52, 1.08)];
    case 'dog-bow':
      return [cue(0.1, sound, 0.72, 1.04, 0.3), cue(14 / 24, 'paws', 0.51), cue(52 / 24, sound, 0.68, 1, 0.32), cue(55 / 24, 'paws', 0.46, 1.07)];
    case 'duck-flap':
      return [cue(0.05, sound, 0.75), cue(10 / 24, 'feathers', 0.6, 1.06), cue(30 / 24, 'feathers', 0.53, 1.15)];
    case 'sheep-hop':
      return [cue(0.21, sound, 0.81), cue(36 / 24, 'paws', 0.61, 0.79), cue(37 / 24, 'paws', 0.4, 0.96)];
    case 'pig-root':
      return [cue(0.07, sound, 0.79, 1, 0.5), cue(13 / 24, 'snuffle', 0.67, 1.12), cue(56 / 24, sound, 0.61, 1.09, 0.48)];
    case 'cat-wash':
      return [cue(0.24, 'purr', 0.64, 1, 2.1)];
    case 'cat':
      return [cue(actor.delay, sound, 0.86), cue(1.21, 'purr', 0.32, 1, 1.5)];
    default:
      return [cue(actor.delay, sound, 0.86)];
  }
}
