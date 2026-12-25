import { describe, expect, it } from 'vitest';
import { backAt, between, habitOf, liftAt, partOf, reachAt, wayOf, type Habit, type HabitName } from '../../src/core/gaits';
import { foreLeg, footOf, hindLeg, lengthOf, type Leg } from '../../src/core/legs';
import { Walker, type Course, type Footing } from '../../src/core/walker';

const habit = (name: HabitName): Habit => habitOf(name) as Habit;
const EVERYBODY: readonly HabitName[] = ['dog', 'wolf', 'fox', 'cat', 'lion', 'bear', 'horse', 'cow', 'deer', 'sheep', 'pig', 'elephant', 'dinosaur', 'giant', 'raccoon', 'hare', 'mouse', 'squirrel', 'tortoise'];
/** Hip heights a second, for a Froude number. */
const at = (name: HabitName, froude: number): number => Math.sqrt((froude * 9.81) / habit(name).hip);

describe('how animals go', () => {
  it('walks when it is slow, trots when it is quicker and gallops flat out', () => {
    const { beats: walk } = wayOf(habit('dog'), at('dog', 0.2));
    // Left hind, left fore, right hind, right fore: four beats, one after the other.
    expect([...walk]).toEqual([...walk].sort((a, b) => a - b));
    expect(new Set(walk).size).toBe(4);
    const { beats: trot } = wayOf(habit('dog'), at('dog', 1));
    expect(trot[1]).toBeCloseTo(trot[2]);
    expect(trot[3] % 1).toBeCloseTo(trot[0]);
    const { beats: gallop, flex } = wayOf(habit('dog'), at('dog', 6));
    expect(gallop[2] - gallop[0]).toBeLessThan(0.2);
    expect(flex).toBeGreaterThan(0.2);
  });

  it('keeps two feet or more on the ground in a walk, and leaves it altogether in a gallop', () => {
    const down = (name: HabitName, froude: number, round: number): number => {
      const way = wayOf(habit(name), at(name, froude));
      return way.beats.filter((beat, i) => partOf(round, beat) < (i % 2 ? way.fore : way.hind)).length;
    };
    const rounds = Array.from({ length: 200 }, (_, i) => i / 200);
    for (const name of EVERYBODY) expect(Math.min(...rounds.map((r) => down(name, 0.15, r)))).toBeGreaterThanOrEqual(2);
    for (const name of ['dog', 'cat', 'horse', 'hare'] as const) expect(Math.min(...rounds.map((r) => down(name, 6, r)))).toBe(0);
    // An elephant never does, however much it hurries.
    expect(Math.min(...rounds.map((r) => down('elephant', 3, r)))).toBeGreaterThan(0);
  });

  it('makes a mouse scurry and an elephant stroll', () => {
    expect(wayOf(habit('mouse'), at('mouse', 0.3)).time).toBeLessThan(0.35);
    expect(wayOf(habit('elephant'), at('elephant', 0.1)).time).toBeGreaterThan(1.2);
  });

  it('does as the story asks', () => {
    expect(wayOf(habit('horse'), 1, 'gallop').rock).toBeGreaterThan(0);
    expect(wayOf(habit('horse'), 9, 'walk').rock).toBe(0);
    // A hare has no trot. It hops.
    expect(wayOf(habit('hare'), 2, 'trot').flex).toBeGreaterThan(0.2);
  });

  it('changes from one way to another without a foot going the long way round', () => {
    const [a, b] = [wayOf(habit('dog'), 1, 'walk'), wayOf(habit('dog'), 9, 'gallop')];
    const half = between(a, b, 0.5);
    half.beats.forEach((beat, i) => expect(Math.abs(beat - (a.beats[i] ?? 0))).toBeLessThanOrEqual(0.25 + 1e-9));
    expect(between(a, b, 0)).toEqual(a);
  });

  it('is highest over straight legs in a walk, and lowest there in a trot', () => {
    const [walk, trot] = [wayOf(habit('cow'), 1, 'walk'), wayOf(habit('cow'), 4, 'trot')];
    expect(backAt(walk, walk.hind / 2).hips).toBeGreaterThan(0);
    expect(backAt(trot, trot.hind / 2).hips).toBeLessThan(0);
  });

  it('lifts a foot and puts it down again without a jolt', () => {
    expect(liftAt(0)).toBeCloseTo(0);
    expect(liftAt(1)).toBeCloseTo(0);
    expect(reachAt(0.02)).toBeLessThan(0.001);
    expect(1 - reachAt(0.98)).toBeLessThan(0.001);
  });
});

describe('legs', () => {
  const hind: Leg = [{ up: -0.24, on: 0.03 }, { up: -0.17, on: -0.18 }, { up: -0.17, on: 0.01 }];
  const fore: Leg = [{ up: -0.23, on: -0.05 }, { up: -0.16, on: 0 }, { up: -0.09, on: 0.03 }];

  it('stands as it was made when its foot is where it was made', () => {
    for (const [leg, bend] of [[hind, hindLeg], [fore, foreLeg]] as const) for (const angle of bend(leg, footOf(leg, [0, 0, 0]), 0, 1)) expect(angle).toBeCloseTo(0, 4);
  });

  it('puts its foot exactly where it is wanted, anywhere it can reach', () => {
    for (const on of [-0.25, -0.1, 0, 0.12, 0.25])
      for (const up of [-0.5, -0.42, -0.34]) {
        for (const [leg, bend] of [[hind, hindLeg], [fore, foreLeg]] as const) {
          if (Math.hypot(on, up) > lengthOf(leg) * 0.93) continue;
          const foot = footOf(leg, bend(leg, { up, on }, 0.1));
          expect(foot.up).toBeCloseTo(up, 3);
          expect(foot.on).toBeCloseTo(on, 3);
        }
      }
  });

  it('never bends a knee or an elbow the wrong way, and never comes off its joint', () => {
    for (let on = -0.6; on <= 0.6; on += 0.05) {
      const [thigh, shin] = hindLeg(hind, { up: -0.45, on });
      const [upper, lower] = foreLeg(fore, { up: -0.4, on });
      expect(Number.isFinite(thigh + shin + upper + lower)).toBe(true);
      // The shin points further back than the thigh, and the forearm further forwards than the arm.
      expect(shin - thigh + 0.93).toBeGreaterThan(0);
      expect(lower - upper).toBeLessThan(0.22);
    }
  });
});

describe('feet', () => {
  const square: readonly Footing[] = [{ left: 0.1, on: -0.4, front: false }, { left: 0.1, on: 0.2, front: true }, { left: -0.1, on: -0.4, front: false }, { left: -0.1, on: 0.2, front: true }];
  const course = (z: number, heading = 0): Course => ({ x: 0, z, heading, aloft: false, rising: 0, pace: null, ground: () => 0 });

  function walk(name: HabitName, speed: number, seconds: number, check: (walker: Walker, before: readonly { x: number; z: number; air: number }[], time: number) => void, stop = 1e9, spin = 0): Walker {
    const walker = new Walker(habit(name), 0.6, square);
    walker.stand(course(0));
    let z = 0;
    for (let t = 0; t < seconds; t += 1 / 60) {
      z += (speed * Math.min(1, t / 0.4) * Math.max(0, Math.min(1, (stop - t) / 0.4))) / 60;
      const before = walker.feet.map(({ at: { x, z: on }, air }) => ({ x, z: on, air }));
      walker.update(1 / 60, course(z, spin * t));
      check(walker, before, t);
    }
    return walker;
  }

  it('never slides a foot that is on the ground', () => {
    for (const name of ['dog', 'elephant', 'hare'] as const)
      for (const speed of [0.3, 1, 2.6]) walk(name, speed, 4, ({ feet }, before) => feet.forEach((foot, i) => foot.air < 0 && (before[i]?.air ?? 0) < 0 && expect(Math.hypot(foot.at.x - (before[i]?.x ?? 0), foot.at.z - (before[i]?.z ?? 0))).toBeLessThan(1e-9)));
  });

  it('never leaves a foot far behind', () => {
    for (const name of EVERYBODY) walk(name, 0.9, 4, ({ feet }, _, t) => t > 1 && feet.forEach(({ swing }) => expect(Math.abs(swing)).toBeLessThanOrEqual(1)));
  });

  it('uses every foot as often as the others', () => {
    const steps = [0, 0, 0, 0];
    walk('dog', 1, 6, ({ feet }, before) => feet.forEach((foot, i) => foot.air >= 0 && (before[i]?.air ?? 0) < 0 && (steps[i] = (steps[i] ?? 0) + 1)));
    expect(Math.min(...steps)).toBeGreaterThan(5);
    expect(Math.max(...steps) - Math.min(...steps)).toBeLessThanOrEqual(1);
  });

  it('stands square again after it stops, and then stays there', () => {
    const walker = walk('cat', 0.9, 5, () => undefined, 2.5);
    expect(walker.isStill).toBe(true);
    for (const { at: { x }, left } of walker.feet) expect(Math.abs(x - left)).toBeLessThan(0.6 * 0.14);
  });

  it('steps round when it turns on the spot', () => {
    let steps = 0;
    const walker = walk('dog', 0, 2.5, ({ feet }, before) => feet.forEach((foot, i) => foot.air >= 0 && (before[i]?.air ?? 0) < 0 && (steps += 1)), 1e9, 1.6);
    expect(steps).toBeGreaterThan(6);
    for (const { heading } of walker.feet) expect(Math.abs(heading - 4)).toBeLessThan(1);
  });
});
