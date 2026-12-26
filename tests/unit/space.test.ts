import { Group, Vector3 } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import { Dust } from '../../src/film/Dust';
import { Ship, type Stop } from '../../src/film/Ship';
import { towards } from '../../src/film/SpaceFilm';

const FRAME = 1 / 60;
const EYE = new Vector3();

describe('the rocket in space', () => {
  const build = (): Ship => {
    const ship = new Ship({ scene: new Group() } as unknown as GLTF);
    ship.stand(new Vector3(-2, -3, -30), new Vector3(-5, 2, -14), 0.4);
    return ship;
  };
  const nose = (ship: Ship): Vector3 => new Vector3(0, 1, 0).applyQuaternion(ship.root.quaternion);
  const trip = (ship: Ship): Stop[] => [
    { at: ship.rest, when: 0, push: 1 },
    { at: ship.rest.addScaledVector(ship.ahead, 20), when: 2, push: 1 },
    { at: new Vector3(-400, 100, -900), when: 3.5, push: 1 },
    { at: new Vector3(300, 0, -3000), when: 6, push: 1 },
    { at: ship.rest.addScaledVector(ship.ahead, -300), when: 8, push: 0.2 },
    { at: ship.rest.addScaledVector(ship.ahead, -20), when: 10, push: 0, brakes: true },
    { at: ship.rest, when: 12, push: 0 },
  ];

  it('points from its tail to its nose', () => {
    const ship = build();
    expect(ship.ahead.angleTo(new Vector3(-3, 5, 16))).toBeLessThan(1e-4);
    expect(ship.root.scale.x * ship.long).toBeCloseTo(new Vector3(-3, 5, 16).length(), 5);
  });

  it('goes where its nose points, and is back where it was in the end', () => {
    const ship = build();
    const script = ship.fly(trip(ship));
    script.next();
    const was = ship.root.position.clone();
    let [longest, seconds] = [0, 0];
    for (; seconds < 20; seconds += FRAME) {
      const { done } = script.next(FRAME);
      ship.update(FRAME, seconds, EYE);
      const step = ship.root.position.clone().sub(was);
      longest = Math.max(longest, step.length());
      // On its way it never flies sideways or backwards.
      if (seconds > 2.5 && seconds < 9.5 && step.length() > 0.5) expect(nose(ship).angleTo(step), `${seconds.toFixed(1)} s`).toBeLessThan(0.75);
      was.copy(ship.root.position);
      if (done) break;
    }
    expect(seconds).toBeCloseTo(12, 0);
    // It never jumps: even far away, where it is quick, it takes many pictures to get past anything.
    expect(longest).toBeLessThan(45);
    for (let t = 0; t < 4; t += FRAME) ship.update(FRAME, t, EYE);
    expect(ship.isAway).toBe(false);
    expect(ship.root.position.distanceTo(ship.rest)).toBeLessThan(0.4);
    expect(nose(ship).angleTo(ship.ahead)).toBeLessThan(0.1);
    expect(ship.root.scale.x * ship.long).toBeCloseTo(new Vector3(-3, 5, 16).length(), 5);
  });

  it('never shoots past the place where it comes to rest', () => {
    const ship = build();
    const script = ship.fly(trip(ship));
    script.next();
    for (let t = 0; t < 12.5; t += FRAME) {
      if (script.next(FRAME).done) break;
      if (t > 10.2) expect(ship.root.position.clone().sub(ship.rest).dot(ship.ahead)).toBeLessThan(0.05);
    }
  });

  it('only shakes the camera when it comes past', () => {
    const ship = build();
    expect(ship.shakes(EYE)).toBe(0);
    const script = ship.fly(trip(ship));
    script.next();
    const felt: number[] = [];
    for (let t = 0; t < 12.5; t += FRAME) {
      if (script.next(FRAME).done) break;
      ship.update(FRAME, t, EYE);
      felt.push(ship.shakes(EYE));
    }
    expect(Math.max(...felt)).toBeGreaterThan(0.3);
    expect(felt[Math.round(5 / FRAME)]).toBeLessThan(0.001);
  });
});

describe('a place in the sky', () => {
  it('is said in degrees to the right and up', () => {
    expect(towards(0, 0, 10).distanceTo(new Vector3(0, 0, -10))).toBeLessThan(1e-9);
    expect(towards(90, 0, 10).distanceTo(new Vector3(10, 0, 0))).toBeLessThan(1e-9);
    expect(towards(0, 90, 10).distanceTo(new Vector3(0, 10, 0))).toBeLessThan(1e-9);
  });
});

describe('dust where there is no air', () => {
  it('flies in an arc, falls back, and is gone', () => {
    const dust = new Dust(1.62);
    dust.throw(new Vector3(), new Vector3(0, 1.62, 0), 40, 0);
    const heights = (): number[] => Array.from(dust.points.geometry.getAttribute('position').array as Float32Array).filter((_, i) => i % 3 === 1 && i < 120);
    for (let t = 0; t < 0.6; t += FRAME) dust.update(FRAME, 700);
    expect(Math.max(...heights())).toBeGreaterThan(0.3);
    // Nothing up there hangs in the air for longer than its throw lasts.
    for (let t = 0; t < 3.2; t += FRAME) dust.update(FRAME, 700);
    expect(Math.max(...heights())).toBeLessThan(0);
  });

  it('is only drawn while there is some', () => {
    const dust = new Dust(1.62);
    dust.update(FRAME, 700);
    expect(dust.points.visible).toBe(false);
    dust.ring(new Vector3(), 0.5, 10);
    dust.update(FRAME, 700);
    expect(dust.points.visible).toBe(true);
  });
});

