import { Group, MeshPhysicalMaterial, MeshStandardMaterial, Vector3 } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import type { Script } from '../../src/core/script';
import { bend, Digger, pinned, PINS, RAMS, type Hold } from '../../src/film/Digger';
import { Dumper, TIPS } from '../../src/film/Dumper';
import { Mixer, POURS } from '../../src/film/Mixer';
import { cone, Soil } from '../../src/film/Soil';
import { spot } from '../../src/film/works';

const FRAME = 1 / 60;
const earth = new MeshStandardMaterial();
/** A model that is only its joints: a name, the joint that it hangs on, and where it is. */
const file = (...parts: readonly (readonly [string, string | null, number, number, number])[]): GLTF => {
  const scene = new Group();
  const all = new Map<string, Group>();
  for (const [name, on, x, y, z] of parts) { const part = new Group(); part.name = name; part.position.set(x, y, z); all.set(name, part); (on ? all.get(on) ?? scene : scene).add(part); }
  return { scene } as unknown as GLTF;
};
function* frames(script: Script, update: () => void): Generator<number> {
  script.next();
  for (let t = 0; t < 60; t += FRAME) { const { done } = script.next(FRAME); update(); yield t; if (done) return; }
}
const far = (a: readonly [number, number], b: readonly [number, number]): number => Math.hypot(a[0] - b[0], a[1] - b[1]);

describe('the digger', () => {
  /** Ways that it holds its bucket on the page. */
  const holds: readonly Hold[] = [
    { ahead: 6.0, high: 1.55, scoop: -0.95 }, { ahead: 6.1, high: 3.9, scoop: -1.95 }, { ahead: 6.4, high: 3.1, scoop: 0.30 }, { ahead: 5.0, high: 1.75, scoop: -0.6 }, { ahead: 3.8, high: 2.6, scoop: -2.05 },
    { ahead: 6.6, high: 3.55, scoop: -1.90 }, { ahead: 6.4, high: 3.35, scoop: 0.42 }, { ahead: 6.2, high: 3.6, scoop: -0.3 }, { ahead: 5.2, high: 3.35, scoop: 0.52 },
  ];

  it('holds its bucket where its driver wants it', () => {
    for (const hold of holds) {
      const { bucket, teeth } = pinned(bend(hold));
      expect(bucket[0]).toBeCloseTo(hold.ahead, 3);
      expect(bucket[1]).toBeCloseTo(hold.high, 3);
      expect(far(bucket, teeth)).toBeCloseTo(far(PINS.bucket, PINS.teeth), 6);
    }
  });

  it('has rams that are never shorter or longer than they can be, and links that do not stretch', () => {
    for (const from of holds) for (const to of holds) for (let k = 0; k <= 1; k += 0.1) {
      const [a, b] = [bend(from), bend(to)];
      const pins = pinned({ boom: a.boom + (b.boom - a.boom) * k, stick: a.stick + (b.stick - a.stick) * k, bucket: a.bucket + (b.bucket - a.bucket) * k });
      for (const [name, p, q] of [['low', pins.lowA, pins.lowB], ['top', pins.topA, pins.topB], ['end', pins.endA, pins.joint]] as const) {
        expect(far(p, q), `${name} ${JSON.stringify([from, to, k])}`).toBeGreaterThan(RAMS[name][0]);
        expect(far(p, q), `${name} ${JSON.stringify([from, to, k])}`).toBeLessThan(RAMS[name][1]);
      }
      expect(far(pins.rocker, pins.joint)).toBeCloseTo(far(PINS.rocker, PINS.joint), 2);
      expect(far(pins.joint, pins.hook)).toBeCloseTo(far(PINS.joint, PINS.hook), 2);
    }
  });

  it('puts both ends of every ram on its pins', () => {
    const joints = [['tracks-joint', null, 0, 0, 0], ['house-joint', null, 0, 1.008, 0], ['boom-joint', 'house-joint', 0, 0.895, 0.158], ['stick-joint', 'boom-joint', 0, 1.310, 5.588], ['bucket-joint', 'stick-joint', 0, -2.552, 1.543], ['arms-joint', 'stick-joint', 0, -2.174, 1.335], ['links-joint', 'stick-joint', 0, -1.6, 1.499]] as const;
    const digger = new Digger(file(...joints, ...['low', 'top', 'end'].flatMap((name) => [[`${name}-ram`, null, 0, 0, 0], [`${name}-rod-joint`, null, 0, 0, 0]] as const)), earth);
    digger.stand(new Vector3(3, 0, -9), 0.7, holds[5] as Hold, 0.4);
    digger.root.updateMatrixWorld(true);
    const at = (name: string, y: number, z: number): Vector3 => (digger.root.getObjectByName(name) as Group).localToWorld(new Vector3(0, y, z));
    for (const [barrel, rod, on, from, to] of [['low-ram', 'low-rod-joint', 'boom-joint', 'lowA', 'lowB'], ['top-ram', 'top-rod-joint', 'stick-joint', 'topA', 'topB']] as const) {
      const [a, b] = [at(barrel, 0, 0), at(rod, 0, 0)];
      const [home, pin] = [on === 'boom-joint' ? PINS.boom : PINS.stick, PINS[to]];
      expect(b.distanceTo(at(on, pin[1] - home[1], pin[0] - home[0]))).toBeLessThan(0.004);
      expect(a.distanceTo(digger.pin(from))).toBeLessThan(0.004);
      // The barrel points at the other end.
      expect(at(barrel, 1, 0).sub(a).angleTo(b.clone().sub(a))).toBeLessThan(0.002);
    }
    // The joint between its two links is where both of them say it is.
    expect(at('links-joint', PINS.hook[1] - PINS.joint[1], PINS.hook[0] - PINS.joint[0]).distanceTo(at('bucket-joint', PINS.hook[1] - PINS.bucket[1], PINS.hook[0] - PINS.bucket[0]))).toBeLessThan(0.006);
    expect(at('arms-joint', PINS.joint[1] - PINS.rocker[1], PINS.joint[0] - PINS.rocker[0]).distanceTo(at('links-joint', 0, 0))).toBeLessThan(0.006);
  });
});

describe('earth', () => {
  const heap = (): Soil => new Soil({ wide: 5, deep: 5, step: 0.1, low: () => 0, high: () => 0, rough: 0 }, earth);

  it('is never lost, and never steeper than it can be', () => {
    const soil = heap();
    for (let i = 0; i < 180; i += 1) { soil.pour(0.2, -0.1, 0.01, 0.3); soil.update(FRAME); }
    for (let t = 0; t < 4; t += FRAME) soil.update(FRAME);
    expect(soil.much).toBeCloseTo(1.8, 2);
    let steepest = 0;
    for (let x = -2; x < 2; x += 0.1) for (let z = -2; z < 2; z += 0.1) steepest = Math.max(steepest, ((soil.height(x, z) ?? 0) - (soil.height(x + 0.1, z) ?? 0)) / 0.1);
    expect(steepest).toBeGreaterThan(0.4);
    expect(steepest).toBeLessThan(Math.tan(soil.steep) * 1.12);
  });

  it('is gone from where a blade went through it, and as much is in the bucket', () => {
    const soil = new Soil({ wide: 6, deep: 6, step: 0.1, low: () => 0, high: (x, z) => Math.max(0, cone(2, 2.8)(x, z)), rough: 0 }, earth);
    const before = soil.much;
    const taken = soil.cut(0.5, 0, 0.8, 0.8, () => 0.9);
    expect(taken).toBeGreaterThan(0.3);
    expect(before - soil.much).toBeCloseTo(taken, 4);
  });

  it('runs out of what it lies in when that is tipped, and not before', () => {
    const soil = new Soil({ wide: 1.4, deep: 1.8, step: 0.06, low: () => 0, high: () => 0.3, rough: 0, open: true }, earth);
    let out = 0;
    const run = (tilt: number, seconds: number): void => { soil.tilt = tilt; for (let t = 0; t < seconds; t += FRAME) soil.update(FRAME, (_, much) => (out += much)); };
    const all = soil.much;
    run(0.25, 2);
    expect(out).toBe(0);
    run(TIPS, 2.5);
    expect(out).toBeGreaterThan(all * 0.75);
    expect(out + soil.much).toBeCloseTo(all, 3);
  });
});

describe('the dump truck', () => {
  const names = [['front-joint', null, 0, 0, 0], ['skip-joint', 'front-joint', 0, 0.799, 1.301], ['rear-joint', null, 0, 0, 0], ['helm-joint', 'rear-joint', 0, 1.7, -0.644], ['ram-joint', null, 0, 0, 0], ['ram-rod-joint', null, 0, 0, 0], ['wheelFR', 'front-joint', 0.679, 0.392, 1.03], ['wheelFL', 'front-joint', -0.679, 0.392, 1.03], ['wheelBR', 'rear-joint', 0.679, 0.392, -0.815], ['wheelBL', 'rear-joint', -0.679, 0.392, -0.815]] as const;

  it('never slides sideways, rolls as far as it goes, and comes home the way it went', () => {
    const dumper = new Dumper(file(...names), earth);
    dumper.stand(spot(-3.5, 12.1), 1.33);
    const long = dumper.plan(spot(-0.5, 7.6), 0.6, 3.0);
    const wheel = (name: string): { at: Vector3; turned: number; way: Vector3 } => {
      dumper.root.updateMatrixWorld(true);
      const o = dumper.root.getObjectByName(name) as Group;
      return { at: o.getWorldPosition(new Vector3()), turned: o.rotation.x, way: new Vector3(0, 0, 1).transformDirection((o.parent as Group).matrixWorld).setY(0).normalize() };
    };
    let was = ['wheelBR', 'wheelBL'].map(wheel);
    for (const _ of frames(dumper.drive(long, { pace: 2.4, speedsUp: 1.9, brakes: 2.8 }), () => dumper.update(FRAME, 0))) {
      void _;
      const now = ['wheelBR', 'wheelBL'].map(wheel);
      now.forEach(({ at, turned, way }, i) => {
        const step = at.clone().sub(was[i]!.at).setY(0);
        expect(step.length()).toBeLessThan(0.075);
        // Across the way that it looks, it hardly moves. Half of what is left is its springs.
        expect(Math.abs(step.x * way.z - step.z * way.x)).toBeLessThan(0.0035);
        expect((turned - was[i]!.turned) * 0.392).toBeCloseTo(step.x * way.x + step.z * way.z, 2);
      });
      was = now;
      // Real ones cannot bend much further than this in the middle.
      expect(Math.abs(dumper.bent)).toBeLessThan(0.65);
    }
    expect(dumper.axle.distanceTo(spot(-0.5, 7.6))).toBeLessThan(0.03);
    for (const _ of frames(dumper.drive(0, { pace: 2.3, speedsUp: 1.9, brakes: 2.5 }), () => dumper.update(FRAME, 0))) void _;
    expect(dumper.place.distanceTo(spot(-3.5, 12.1))).toBeLessThan(0.03);
    expect(dumper.facing).toBeCloseTo(1.33, 2);
  });
});

describe('the mixer', () => {
  it('pours into the wheelbarrow, and stops when its lever goes up again', () => {
    const wet = new MeshPhysicalMaterial();
    const mixer = new Mixer(file(['stand-joint', null, 0, 0, 0], ['yoke-joint', 'stand-joint', 0, 1.04, -0.004], ['drum-joint', 'yoke-joint', 0, 0.039, 0.004], ['barrow-joint', null, 0, 0, 0]), wet);
    mixer.stand(spot(1.9, 6), -0.9, Math.PI / 2);
    const before = mixer.load.much;
    mixer.goal = POURS;
    for (let t = 0; t < 1; t += FRAME) mixer.update(FRAME, t);
    expect(mixer.tipped).toBeCloseTo(POURS, 1);
    mixer.pour.runs = true;
    for (let t = 0; t < 2.5; t += FRAME) mixer.update(FRAME, t);
    expect(mixer.load.much - before).toBeGreaterThan(0.03);
    mixer.pour.runs = false;
    mixer.goal = 0;
    for (let t = 0; t < 1; t += FRAME) mixer.update(FRAME, t);
    expect(mixer.pour.mesh.visible).toBe(false);
  });
});
