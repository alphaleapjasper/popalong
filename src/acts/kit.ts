import { Vector3 } from 'three';
import { all, curves, during, every, over, wait, type Script } from '../core/script';
import type { Act, Cast, Gait, Player } from '../scene/Show';

/** Bits of acting that several scenes have in common. */
export { after, all, always, curves, during, every, over, wait, times } from '../core/script';
export type { Script } from '../core/script';
export type { Act, Cast, Extra, Player, Turn } from '../scene/Show';

const { sin, cos, PI } = Math;

/** An act for one. */
export const solo = (script: (c: Cast, me: Player) => Script): Act => ({ script: (c) => script(c, c.me) });

/** An act that needs others as well. */
export const act = (others: readonly string[], script: (c: Cast, me: Player) => Script): Act => ({ with: others, script: (c) => script(c, c.me) });

export const above = (at: Vector3, up: number, side = 0, near = 0): Vector3 => at.clone().add(new Vector3(side, up, near));

/** Keeps a place on the pages. */
export const within = (c: Cast, at: Vector3, edge = 0.4): Vector3 => new Vector3(Math.max(edge - c.wide, Math.min(c.wide - edge, at.x)), at.y, Math.max(-0.75, Math.min(1.45, at.z)));

/**
 * Places on a round trip that starts and ends at home. `rx` is how far it goes sideways: to the right if it is above 0.
 * `rz` is how far it goes: towards the reader if it is above 0, and to the back if it is below.
 */
export function round(c: Cast, me: Player, rx: number, rz: number, points = 8): Vector3[] {
  const { home } = me;
  return Array.from({ length: points }, (_, i) => {
    const a = ((i + 1) / points) * PI * 2;
    return i === points - 1 ? home : within(c, new Vector3(home.x + sin(a) * rx, home.y, home.z + (1 - cos(a)) * 0.5 * rz));
  });
}

/** Opens up and calls out, with their whole body. */
export function* call(me: Player, count = 2, seconds = 0.42, back = -16): Script {
  me.pose('b');
  for (let i = 0; i < count; i += 1) {
    yield* all(me.bend('head', [back, 0, i % 2 ? 7 : -7], seconds * 0.45, curves.out), over(seconds * 0.45, (t) => (me.part.squash = -0.1 * t)));
    yield* all(me.bend('head', [4, 0, 0], seconds * 0.55), over(seconds * 0.55, (t) => (me.part.squash = -0.1 * (1 - t))));
  }
  yield* me.bend('head', [0, 0, 0], 0.15);
  me.pose(me.actor.pose);
}

/** Runs round in a ring and comes home. */
export function* lap(c: Cast, me: Player, gait: Gait, speed: number, rx: number, rz: number, along?: (t: number, dt: number) => void): Script {
  yield* me.tour(round(c, me, rx, rz), { gait, speed }, along);
  yield* me.front(0.25);
}

/** Flies round in a ring and comes home. */
export function* flight(c: Cast, me: Player, seconds: number, rx: number, up: number, rz: number, along?: (t: number, dt: number) => void): Script {
  const { home } = me;
  const places = Array.from({ length: 10 }, (_, i) => {
    const a = ((i + 1) / 10) * PI * 2;
    if (i === 9) return home;
    const at = within(c, new Vector3(home.x + sin(a) * rx, home.y, home.z + (1 - cos(a)) * 0.5 * rz), 0.3);
    at.y = Math.min(c.sky * 1.02, home.y + (1 - cos(a)) * 0.5 * up + sin(a * 2) * 0.12);
    return at;
  });
  yield* me.fly(places, seconds, { bank: 1, ...(along ? { along } : {}) });
  yield* me.front(0.3);
}

/** Loops the loop, sideways across the page. `way` is 1 to go right and -1 to go left. */
export function* loopTheLoop(me: Player, radius: number, seconds: number, way: 1 | -1 = 1, laps = 1, along?: (t: number, dt: number) => void): Script {
  const from = me.feet;
  const { part, toy } = me;
  const airborne = toy.airborne;
  toy.airborne = true;
  part.walks = false;
  part.pivot = 0.5;
  yield* me.turn(way * 90, 0.25);
  yield* over(seconds, (t, dt) => {
    const a = t * laps * PI * 2;
    me.put(new Vector3(from.x + sin(a) * radius * way, from.y + (1 - cos(a)) * radius, from.z));
    part.pitch = -a;
    along?.(t, dt);
  }, (t) => t + sin(t * PI * 2) * -0.06);
  part.pitch = part.pivot = 0;
  part.walks = true;
  toy.airborne = airborne;
}

/** Goes down out of sight, and pops up again somewhere else. */
export function* burrow(c: Cast, me: Player, places: readonly Vector3[], mud = ['#8a5a3a', '#a9764c']): Script {
  me.still();
  const down = -me.tall * 1.08;
  const hidden = (at: Vector3): Vector3 => above(at, down);
  const dig = (): void => {
    c.throw('bead', above(me.feet, me.tall * 0.1), { colours: mud, count: 7, way: new Vector3(0, 1.8, 0.2), stray: 0.8, size: 1.2, life: 0.7 });
  };
  for (const place of [...places, me.home]) {
    const from = me.feet;
    dig();
    yield* over(0.28, (t) => me.put(new Vector3().lerpVectors(from, hidden(from), t)), curves.in);
    me.part.size = 0.001;
    yield* wait(0.22);
    me.put(hidden(place));
    me.part.size = 1;
    c.sound('pop', 0.5);
    dig();
    yield* over(0.34, (t) => me.put(new Vector3().lerpVectors(hidden(place), place, t)), curves.over);
    yield* me.swing('head', [0, 26, 0], 1, 0.45);
  }
}

/** Snores, for as long as something else goes on. */
export const snoring = (c: Cast, me: Player, up = 0.8, side = 0.2): Script => every(0.75, () => c.zed(me.at(up, 0.2, side)));

/** Shakes itself dry. */
export function* shakeDry(c: Cast, me: Player): Script {
  yield* during(me.shiver(0.8, 2.2), every(0.09, () => c.throw('drop', me.at(0.6), { colours: ['#8fe0ff', '#d8f6ff'], count: 3, way: new Vector3(0, 0.9, 0), stray: 1.6, size: 0.9, life: 0.6 })));
}

/** Walks up to somebody and gives them a hug. Both of them have to be in the scene. */
export function* hug(c: Cast, me: Player, them: Player, gait: Gait = 'waddle', speed = 1): Script {
  const side = Math.sign(me.home.x - them.home.x) || 1;
  const near = above(them.feet, 0, side * (me.wide + them.wide) * 0.3, 0.06);
  yield* me.go(near, { gait, speed });
  yield* all(me.turn(-side * 62, 0.3), them.turn(side * 62, 0.3));
  yield* all(me.bend('armL', [-70, 0, 20], 0.3), me.bend('armR', [-70, 0, -20], 0.3), me.lean(6, 0, 0.3), them.squish(0.1, 0.5));
  c.hearts(above(them.at(1), 0.1), 6);
  yield* during(all(me.dance(3, 1.3, 5), them.dance(3, 1.3, 5)), every(0.4, () => c.hearts(them.at(1), 2)));
  yield* all(me.bend('armL', [0, 0, 0], 0.25), me.bend('armR', [0, 0, 0], 0.25), them.front(0.4));
}


