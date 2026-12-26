import { Group, PerspectiveCamera, Vector3 } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import type { Script } from '../../src/core/script';
import { Boat } from '../../src/film/Boat';
import { room } from '../../src/film/Plate';
import { RIVER, viaduct } from '../../src/film/river';
import { Scooter } from '../../src/film/Scooter';
import type { Smoke } from '../../src/film/Smoke';
import { Train } from '../../src/film/Train';

const FRAME = 1 / 60;
const file = (...parts: readonly (readonly [string, number, number, number])[]): GLTF => {
  const scene = new Group();
  for (const [name, x, y, z] of parts) { const part = new Group(); part.name = name; part.position.set(x, y, z); scene.add(part); }
  return { scene } as unknown as GLTF;
};
function* frames(script: Script, update: () => void): Generator<number> {
  script.next();
  for (let t = 0; t < 60; t += FRAME) { const { done } = script.next(FRAME); update(); yield t; if (done) return; }
}

describe('the train on the viaduct', () => {
  const steam = { add: () => undefined } as unknown as Smoke;
  const train = new Train(file(['engine', 0, 0, 0], ['driver3', 0, 1.005, 3.84], ['wheel0', 0, 0.45, 9.7], ['coupling', 0, 0, 0], ['connecting', 0, 0, 0], ['crank', 0, 0, 0], ['eccentric', 0, 0, 0], ['crosshead', 0, 0, 0], ['coach', 0, 0, 0]), (along) => viaduct(along), 0);
  const part = (name: string): Group => train.root.getObjectByName(name) as Group;
  /** Where a point of something is now, seen from the engine. */
  const now = (name: string, y: number, z: number): Vector3 => { const o = part(name); o.updateMatrix(); return new Vector3(0, y, z).applyMatrix4(o.matrix); };

  it('has rods that do not stretch, with one end on the wheel and the other one going to and fro', () => {
    const [big, small] = [new Vector3(0, 1.005 - 0.333, 3.84 + 0.095), new Vector3(0, 0.955, 7.6)];
    let [least, most] = [99, -99];
    for (const _ of frames(train.run(14, { pace: 6, speedsUp: 2, brakes: 2 }), () => train.update(FRAME, steam))) {
      void _;
      const [a, b] = [now('connecting', big.y, big.z), now('connecting', small.y, small.z)];
      // The pin sits on the middle driving wheel.
      const wheel = part('driver3');
      const pin = new Vector3(0, -0.333, 0.095).applyAxisAngle(new Vector3(1, 0, 0), wheel.rotation.x).add(wheel.position);
      expect(a.distanceTo(pin)).toBeLessThan(0.002);
      expect(b.y).toBeCloseTo(small.y, 3);
      expect(part('crosshead').position.z).toBeCloseTo(b.z - small.z, 3);
      [least, most] = [Math.min(least, b.z), Math.max(most, b.z)];
    }
    // Twice as far as the pin is from the axle.
    expect(most - least).toBeCloseTo(2 * Math.hypot(0.333, 0.095), 1);
  });

  it('stops where it should, and its coaches come along on the same rails', () => {
    train.stand(-40);
    for (const _ of frames(train.run(3, { pace: 14, speedsUp: 2, brakes: 2.2 }), () => train.update(FRAME, steam))) void _;
    expect(train.at).toBeCloseTo(3, 1);
    expect(part('coach').parent?.position.distanceTo(viaduct(3 - 20.72))).toBeLessThan(0.02);
    expect(viaduct(0).y).toBe(RIVER.rails);
  });

  it('slips when it pulls away: then its driving wheels turn faster than it goes, and the others do not', () => {
    train.stand(0);
    const [before, other] = [part('driver3').rotation.x, part('wheel0').rotation.x];
    train.slips = 5;
    for (let i = 0; i < 10; i += 1) train.update(FRAME, steam);
    expect(part('driver3').rotation.x - before).toBeGreaterThan(0.4);
    expect(part('wheel0').rotation.x).toBeCloseTo(other, 5);
  });
});

describe('the scooter', () => {
  const build = (): Scooter => new Scooter(file(['body', 0, 0, 0], ['steer', 0, 0.598, 0.403], ['wheelF', 0, 0.209, 0.538], ['wheelB', 0, 0.209, -0.641], ['stand', 0, 0.235, -0.082]));

  it('leans into a bend as far as its speed says, and never further than a careful rider would', () => {
    const scooter = build();
    const round = Array.from({ length: 25 }, (_, i) => new Vector3(4 * Math.sin((i / 24) * Math.PI * 2), 0, 4 * Math.cos((i / 24) * Math.PI * 2)));
    scooter.park(round[0] as Vector3, Math.PI / 2);
    const leans: number[] = [];
    for (const t of frames(scooter.ride(round, { pace: 4, speedsUp: 3, brakes: 3 }), () => scooter.update(FRAME, 0))) { if (scooter.speed > 3.9 && t > 3) leans.push(scooter.tilt); expect(Math.abs(scooter.tilt)).toBeLessThan(0.56); }
    expect(leans.length).toBeGreaterThan(60);
    const mean = leans.reduce((a, b) => a + b, 0) / leans.length;
    // Round to its left, which is below 0.
    expect(mean).toBeCloseTo(-Math.atan(16 / (9.81 * 4)), 1);
    expect(scooter.speed).toBe(0);
  });

  it('slows down before a tight bend, and its stand folds up while it rides', () => {
    const scooter = build();
    const road = [new Vector3(0, 0, 0), new Vector3(0, 0, 8), new Vector3(0, 0, 14), new Vector3(1.4, 0, 15.4), new Vector3(2.8, 0, 14), new Vector3(2.8, 0, 6)];
    scooter.park(road[0] as Vector3, 0);
    let [straight, tight, folded] = [0, 99, 0];
    for (const _ of frames(scooter.ride(road, { pace: 6, speedsUp: 3, brakes: 3.5 }), () => scooter.update(FRAME, 0))) {
      void _;
      const { x, z } = scooter.place;
      if (z < 10 && x < 0.1) straight = Math.max(straight, scooter.speed);
      if (z > 14.9) tight = Math.min(tight, scooter.speed);
      folded = Math.max(folded, scooter.root.getObjectByName('stand')?.rotation.x ?? 0);
    }
    expect(straight).toBeGreaterThan(4.5);
    expect(tight).toBeLessThan(3.2);
    expect(folded).toBeGreaterThan(1.2);
  });
});

describe('the boat', () => {
  it('has its sails on the side away from the wind, whichever way it goes, and leans that way', () => {
    for (const [yaw, side] of [[1.4, -1], [-1.75, 1]] as const) {
      const boat = new Boat(file(['hull', 0, 0, 0], ['swing', 0, 0, 0.7], ['jib', 0, 0.93, 5.6]));
      boat.stand(new Vector3(0, 0, -18), yaw);
      for (let t = 0; t < 8; t += FRAME) boat.update(FRAME, t, RIVER.water);
      const swing = boat.root.getObjectByName('swing') as Group;
      expect(Math.sign(swing.rotation.y)).toBe(side);
      // The end of the boom is nearer to the far bank than the mast.
      const [mast, end] = [new Vector3(0, 0, 0), new Vector3(0, 0, -3)].map((v) => { boat.root.updateMatrixWorld(true); return swing.localToWorld(v); }) as [Vector3, Vector3];
      expect(end.z).toBeLessThan(mast.z - 1);
      const top = boat.at(0, 5, 0).sub(boat.at(0, 0, 0));
      expect(top.z).toBeLessThan(-0.1);
    }
  });
});

describe('the picture of a place', () => {
  it('never ends in view, however wide the screen is', () => {
    const frame = { left: -58, right: 58, bottom: -38, top: 46 };
    const camera = new PerspectiveCamera();
    for (const shape of [0.46, 1.6, 16 / 9, 21 / 9])
      for (const [pitch, fov] of [[2, 41], [-3.5, 62], [12, 20]] as const) {
        const [left, right] = room(frame, pitch, fov, shape);
        expect(left).toBeLessThanOrEqual(right);
        for (const yaw of [left, right]) {
          Object.assign(camera, { fov, aspect: shape });
          camera.updateProjectionMatrix();
          camera.rotation.set((pitch * Math.PI) / 180, (-yaw * Math.PI) / 180, 0, 'YXZ');
          camera.updateMatrixWorld();
          for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1]] as const) {
            const way = new Vector3(x, y, 0.5).unproject(camera);
            expect(Math.abs(Math.atan2(way.x, -way.z)) * (180 / Math.PI)).toBeLessThan(58);
          }
        }
      }
  });
});
