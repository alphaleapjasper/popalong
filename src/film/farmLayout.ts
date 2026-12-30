import { clamp, smoothstep } from '../core/spring';
import { sunBook } from '../data/books/sun';

export type Morning = 1 | 2 | 3 | 4 | 5;
export type Animal = 'cat' | 'hen' | 'rooster' | 'chick' | 'dog' | 'duck' | 'cow' | 'sheep' | 'horse' | 'pig';
export type Box = readonly [left: number, top: number, right: number, bottom: number];
export type Actor = {
  id: Animal;
  /** Touch rectangle in fractions of the landscape. */
  hit: Box;
  /** Bounds of the two video crops, in pixels of the 1672 × 941 master. */
  motion: Box;
  rest?: Box;
  /** A glance at a neighbour. */
  reply?: { name: string; motion: Box };
  /** Tap the animal to alternate, or touch the ground here to invite the action directly. */
  action?: { name: string; motion: Box; ground: Box; first?: boolean };
  /** Seconds from the start of the shot to the start of the recorded call. */
  delay: number;
};
interface Field {
  sun: readonly [number, number];
  cast: readonly Actor[];
  /** Vertical centre of the original photograph in its upright extension. */
  join: number;
}

// Coordinates run down from the upper left. Leave an apron around a moving head.
// Neighbours have separate tracks, even when their calls overlap.
export const FIELDS: Record<Morning, Field> = {
  1: { sun: [0.423, 0.318], join: 0.522, cast: [
    { id: 'cat', hit: [0.089, 0.237, 0.329, 0.851], motion: [160, 150, 644, 642], reply: { name: 'cat-look', motion: [86, 150, 644, 852] }, action: { name: 'cat-wash', motion: [88, 134, 646, 836], ground: [140, 666, 545, 883] }, delay: 0.18 },
    { id: 'hen', hit: [0.531, 0.144, 0.91, 0.86], motion: [764, 56, 1278, 550], rest: [792, 64, 1244, 520], action: { name: 'hen-peck', motion: [712, 58, 1568, 868], ground: [837, 651, 1508, 883] }, delay: 0.23 },
  ] },
  2: { sun: [0.481, 0.29], join: 0.534, cast: [
    { id: 'rooster', hit: [0.043, 0.18, 0.328, 0.798], motion: [312, 82, 626, 514], rest: [308, 72, 626, 506], delay: 0.02 },
    { id: 'chick', hit: [0.425, 0.579, 0.554, 0.848], motion: [706, 512, 918, 734], rest: [706, 512, 918, 734], action: { name: 'chick-peck', motion: [530, 512, 1030, 842], ground: [526, 716, 1064, 887], first: true }, delay: 0.12 },
    { id: 'hen', hit: [0.64, 0.323, 0.876, 0.805], motion: [968, 214, 1444, 674], rest: [970, 218, 1408, 634], delay: 0.1 },
  ] },
  3: { sun: [0.405, 0.269], join: 0.51, cast: [
    { id: 'dog', hit: [0.102, 0.445, 0.295, 0.811], motion: [136, 356, 548, 714], reply: { name: 'dog-look', motion: [188, 350, 562, 708] }, action: { name: 'dog-bow', motion: [94, 356, 582, 814], ground: [95, 681, 563, 878], first: true }, delay: 0.17 },
    { id: 'duck', hit: [0.374, 0.52, 0.552, 0.827], motion: [562, 404, 926, 728], action: { name: 'duck-flap', motion: [502, 354, 996, 814], ground: [580, 683, 965, 878], first: true }, delay: 0.24 },
    { id: 'cow', hit: [0.568, 0.235, 0.944, 0.796], motion: [870, 144, 1672, 680], rest: [870, 144, 1296, 548], delay: 0.13 },
  ] },
  4: { sun: [0.434, 0.204], join: 0.516, cast: [
    { id: 'sheep', hit: [0.062, 0.375, 0.304, 0.831], motion: [212, 266, 570, 616], reply: { name: 'sheep-look', motion: [206, 260, 560, 616] }, delay: 0.19 },
    { id: 'pig', hit: [0.364, 0.47, 0.577, 0.833], motion: [700, 340, 1000, 664], rest: [568, 324, 996, 690], reply: { name: 'pig-look', motion: [568, 324, 996, 690] }, action: { name: 'pig-root', motion: [550, 372, 1048, 842], ground: [521, 695, 1015, 881], first: true }, delay: 0.09 },
    { id: 'horse', hit: [0.658, 0.166, 0.957, 0.814], motion: [1018, 74, 1672, 776], rest: [1002, 80, 1404, 522], action: { name: 'horse-run', motion: [0, 64, 1672, 864], ground: [1024, 659, 1638, 879], first: true }, delay: 0.24 },
  ] },
  5: { sun: [0.451, 0.255], join: 0.505, cast: [
    { id: 'rooster', hit: [0.067, 0.45, 0.222, 0.839], motion: [136, 320, 416, 606], delay: 0.02 },
    { id: 'pig', hit: [0.242, 0.557, 0.361, 0.833], motion: [370, 442, 650, 714], rest: [370, 442, 650, 714], reply: { name: 'pig-look', motion: [366, 434, 662, 714] }, delay: 0.13 },
    { id: 'sheep', hit: [0.384, 0.398, 0.564, 0.788], motion: [698, 270, 990, 556], rest: [720, 278, 992, 548], reply: { name: 'sheep-look', motion: [694, 268, 1004, 556] }, action: { name: 'sheep-hop', motion: [590, 204, 974, 770], ground: [610, 664, 950, 871], first: true }, delay: 0.21 },
    { id: 'duck', hit: [0.573, 0.536, 0.716, 0.832], motion: [938, 412, 1244, 720], delay: 0.21 },
    { id: 'cow', hit: [0.711, 0.25, 0.951, 0.79], motion: [1070, 162, 1672, 674], rest: [1070, 162, 1388, 486], delay: 0.42 },
  ] },
};

export const spreadOf = (page: Morning) => sunBook.spreads[page - 1]!;

// Project onto the same plane for lighting, motion and touch, including during a camera move.
// On a tall display uncover the sky and ground instead of losing the animals at the edges.
export function framing(page: Morning, aspect: number, screenHeight: number) {
  const { sun, join } = FIELDS[page];
  const high = 2 * Math.tan(19 * Math.PI / 180);
  const portrait = 1 - smoothstep(0.65, 1.56, aspect);
  const short = 1 - smoothstep(360, 550, screenHeight);
  const width = high * Math.min(2.23, aspect * (1.002 + portrait * (page === 1 ? 0.17 : 0.062)));
  const height = width * 9 / 16;
  const lift = Math.min(0.051 + short * 0.029, 0.467 - (0.5 - (page === 1 ? 0.153 : 0.17)) * height / high);
  const y = high * (lift * (1 - portrait) - portrait * 0.04);
  const left = -width / 2, top = y + height / 2;
  const radius = high * (0.082 + portrait * 0.008) * clamp(aspect / 0.55, 0.65, 1);
  return {
    width, height, left, top, radius,
    // Reserve a little headroom for the camera to sway. Fit just the extra
    // sky and foreground to the screen, leaving the subjects at their true scale.
    above: Math.min(0.3164, (join - 0.16) * height / Math.max(0.001, high * 0.53 - top)),
    below: Math.min(0.3164, (0.84 - join) * height / Math.max(0.001, high * 0.53 + top - height)),
    sunX: (sun[0] - 0.5) * width * (1 - portrait),
    sunY: Math.min(0.34 * high, (top - height * sun[1]) * (1 - portrait) + portrait * high * 0.255),
  };
}
