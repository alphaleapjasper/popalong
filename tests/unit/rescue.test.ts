import { Color, Group, Mesh, MeshStandardMaterial, PerspectiveCamera, SphereGeometry, Vector3 } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import type { Script } from '../../src/core/script';
import { Beacon } from '../../src/film/Beacon';
import { Copter } from '../../src/film/Copter';
import { FireEngine, FOLDED, lift, LIMITS, rammed, tipOf } from '../../src/film/FireEngine';
import { aimed, Hose, pointing } from '../../src/film/Hose';
import { Leaves } from '../../src/film/Leaves';
import { PoliceCar } from '../../src/film/PoliceCar';
import { roundBow } from '../../src/film/Rainbow';
import { inPool, spot, SQUARE } from '../../src/film/square';

const FRAME = 1 / 60;
const RAD = Math.PI / 180;
type Part = readonly [name: string, on: string | null, x: number, y: number, z: number];
/** A model that is only its joints: a name, the joint that it hangs on, and where it is. */
const file = (parts: readonly Part[]): GLTF => {
  const scene = new Group();
  const all = new Map<string, Group>();
  for (const [name, on, x, y, z] of parts) { const part = new Group(); part.name = name; part.position.set(x, y, z); all.set(name, part); (on ? all.get(on) ?? scene : scene).add(part); }
  return { scene } as unknown as GLTF;
};
function* frames(script: Script, update: () => void): Generator<number> {
  script.next();
  for (let t = 0; t < 60; t += FRAME) { const { done } = script.next(FRAME); update(); yield t; if (done) return; }
}

const wheels = (side: number, high: number, front: number, back: number): readonly Part[] => [['wheelFR', null, -side, high, front], ['wheelFL', null, side, high, front], ['wheelBR', null, -side, high, back], ['wheelBL', null, side, high, back]];
const engineFile = (): GLTF => file([
  ['body-joint', null, 0, 0, 0], ['table-joint', 'body-joint', 0, 2.015, -3.527], ['ladder-joint', 'table-joint', 0, 0.553, -0.593], ['mid-joint', 'ladder-joint', 0, 0, 0], ['fly-joint', 'mid-joint', 0, 0, 0],
  ['cage-joint', 'fly-joint', 0, -0.206, 9.658], ['gun-joint', 'cage-joint', 0, 0.427, 0.829], ['lift-ram', null, 0, 0, 0], ['lift-rod-joint', null, 0, 0, 0], ['bell-joint', 'body-joint', 0, 0, 0],
  ...(['jackFL', 'jackFR', 'jackBL', 'jackBR'] as const).flatMap((name): Part[] => [[name, 'body-joint', name.endsWith('L') ? 0.9 : -0.9, 0.727, 0], [`${name}-foot`, name, 0, 0, 0]]),
  ...(['blueL', 'redL', 'redR', 'blueR'] as const).map((name): Part => [`spin-${name}`, 'body-joint', 0, 2.3, 4]), ...wheels(1.035, 0.506, 2.86, -2.856),
]);
const carFile = (): GLTF => file([['body-joint', null, 0, 0, 0], ['helm-joint', 'body-joint', -0.34, 0.84, 0.4], ...wheels(0.735, 0.297, 1.455, -1.205)]);
const copterFile = (): GLTF => file([['copter-joint', null, 0, 0, 0], ['head-joint', 'copter-joint', 0, 2.76, 0], ['tail-joint', 'copter-joint', 0.36, 2.38, -6.53]]);

describe('the ladder of the fire engine', () => {
  const parked = (): FireEngine => { const engine = new FireEngine(engineFile()); engine.stand(0.35, 0, -13.4, 40 * RAD); engine.root.updateMatrixWorld(true); return engine; };

  it('gets to where it is wanted', () => {
    for (const far of [9.7, 11, 13, 15]) for (const high of [0, 3, 6, 9]) {
      const [x, y] = tipOf(lift(far, high));
      expect(x).toBeCloseTo(far, 6);
      expect(y).toBeCloseTo(high, 6);
    }
    expect(lift(9.658, -0.206).up).toBeCloseTo(0, 3);
    expect(lift(9.658, -0.206).out).toBeCloseTo(0, 3);
  });

  it('brings the cage to the chimney, level, and asks no more of itself than it can do', () => {
    const engine = parked();
    const way = SQUARE.chimney.clone().sub(engine.heel).setY(0);
    const place = SQUARE.chimney.clone().addScaledVector(way, -10.6 / way.length());
    const reach = engine.towards(place);
    expect(reach.up).toBeLessThan(LIMITS.up);
    expect(reach.out).toBeGreaterThan(0);
    expect(reach.out).toBeLessThan(LIMITS.out);
    for (const _ of frames(engine.move(reach, 3.4), () => engine.update(FRAME, 0))) void _;
    for (let t = 0; t < 4; t += FRAME) engine.update(FRAME, 0);
    engine.root.updateMatrixWorld(true);
    expect(engine.inCage(0, 0, 0).distanceTo(place)).toBeLessThan(0.12);
    // Nobody falls out of it.
    expect(engine.inCage(0, 1, 0).sub(engine.inCage(0, 0, 0)).angleTo(new Vector3(0, 1, 0))).toBeLessThan(0.02);
  });

  it('has rams that are never shorter or longer than they can be', () => {
    for (let up = 0; up <= LIMITS.up; up += 0.05) {
      const { from, to, long } = rammed(up);
      expect(long).toBeGreaterThan(LIMITS.ram[0]);
      expect(long).toBeLessThan(LIMITS.ram[1]);
      expect(Math.hypot(to[0] - from[0], to[1] - from[1])).toBeCloseTo(long, 6);
    }
    expect(rammed(0.8).long).toBeGreaterThan(rammed(0).long);
  });

  it('puts the end of its rams on the ladder, however high that is', () => {
    const engine = parked();
    for (const _ of frames(engine.move({ round: 1.2, up: 0.7, out: 3 }, 2), () => engine.update(FRAME, 0))) void _;
    for (let t = 0; t < 4; t += FRAME) engine.update(FRAME, 0);
    engine.root.updateMatrixWorld(true);
    const [rod, ladder] = ['lift-rod-joint', 'ladder-joint'].map((name) => engine.root.getObjectByName(name) as Group) as [Group, Group];
    expect(rod.getWorldPosition(new Vector3()).distanceTo(ladder.localToWorld(new Vector3(0, 2.331 - 2.568, -2.145 + 4.12)))).toBeLessThan(0.002);
  });

  it('swings a little when it stops, and comes to rest', () => {
    const engine = parked();
    const at: number[] = [];
    for (const _ of frames(engine.move({ round: 1.5, up: 0.8, out: 5 }, 2.5), () => engine.update(FRAME, 0))) void _;
    engine.root.updateMatrixWorld(true);
    const stopped = engine.inCage(0, 0, 0);
    for (let t = 0; t < 5; t += FRAME) { engine.update(FRAME, 0); engine.root.updateMatrixWorld(true); at.push(engine.inCage(0, 0, 0).distanceTo(stopped)); }
    expect(Math.max(...at)).toBeGreaterThan(0.02);
    expect(Math.max(...at)).toBeLessThan(0.8);
    expect(Math.abs((at.at(-1) as number) - (at.at(-30) as number))).toBeLessThan(0.012);
  });

  it('stands on its legs before it works, and does not move about on them', () => {
    const engine = parked();
    for (const _ of frames(engine.brace(true, 1), () => engine.update(FRAME, 0))) void _;
    engine.shove(-0.02, 0.1, 0.1);
    for (let t = 0; t < 1; t += FRAME) engine.update(FRAME, t);
    engine.root.updateMatrixWorld(true);
    for (const name of ['jackFL-foot', 'jackBR-foot']) expect((engine.root.getObjectByName(name) as Group).getWorldPosition(new Vector3()).y - 0.205).toBeCloseTo(0, 1);
    for (const _ of frames(engine.move(FOLDED, 0.5), () => engine.update(FRAME, 0))) void _;
    expect(engine.reached).toEqual(FOLDED);
  });
});

describe('water', () => {
  it('comes down where the gun was aimed', () => {
    const from = SQUARE.chimney.clone().add(new Vector3(-4.6, 0.6, 9));
    const speed = 12.6;
    const pitch = aimed(from, SQUARE.chimney, speed) as number;
    expect(pitch).toBeGreaterThan(-0.5);
    expect(pitch).toBeLessThan(Math.PI / 4 + 0.1);
    let nearest = Infinity;
    const hose = new Hose(new Color(), new Color(), (at) => { nearest = Math.min(nearest, at.distanceTo(SQUARE.chimney)); return at.y < 0; });
    hose.isOn = true;
    const yaw = Math.atan2(SQUARE.chimney.x - from.x, SQUARE.chimney.z - from.z);
    for (let t = 0; t < 2; t += FRAME) hose.update(FRAME, from, pointing(yaw, pitch), speed, new Vector3());
    expect(nearest).toBeLessThan(0.25);
    expect(hose.mesh.visible).toBe(true);
    // What is in the air still comes down after somebody has turned it off.
    hose.isOn = false;
    for (let t = 0; t < 4; t += FRAME) hose.update(FRAME, from, pointing(yaw, pitch), speed, new Vector3());
    expect(hose.mesh.visible).toBe(false);
  });

  it('does not get to places that are too far away', () => {
    expect(aimed(new Vector3(), new Vector3(0, 0, 40), 12)).toBeNull();
  });
});

describe('the police car', () => {
  it('rolls where its wheels point, and never sideways, while it drives', () => {
    const car = new PoliceCar(carFile());
    car.stand(-3.7, 0, -9.5, 27 * RAD);
    let [before, worst, jump, was] = [car.place.clone(), 0, 0, 0];
    for (const _ of frames(car.drive([spot(-3.7, 9.5), spot(-2.6, 7.4), spot(-0.5, 5.6), spot(2.9, 5.0), spot(7.1, 4.8)], { pace: 9, speedsUp: 5, brakes: 5 }), () => car.update(FRAME, 0))) {
      void _;
      const went = car.place.clone().sub(before);
      jump = Math.max(jump, went.length() - was);
      was = went.length();
      if (went.length() > 0.02) worst = Math.max(worst, Math.abs(Math.atan2(went.x * Math.cos(car.facing) - went.z * Math.sin(car.facing), went.x * Math.sin(car.facing) + went.z * Math.cos(car.facing))));
      before = car.place.clone();
    }
    // The middle of a car goes a little to the side in a bend. Its wheels do not.
    expect(worst).toBeLessThan(0.28);
    // Nor does it start, or stop, with a jump.
    expect(jump).toBeLessThan(0.03);
    expect(car.place.distanceTo(spot(7.1, 4.8))).toBeLessThan(0.3);
  });

  it('slides to a stop exactly in its place, always slower, and turns all the way round', () => {
    const car = new PoliceCar(carFile());
    const [fast, to, yaw] = [9.2, spot(-3.7, 9.5), 27 * RAD];
    const way = new Vector3(Math.sin(16 * RAD), 0, -Math.cos(16 * RAD));
    const from = to.clone().addScaledVector(way, -PoliceCar.slides(fast));
    car.stand(from.x, 0, from.z, Math.PI - 16 * RAD);
    car.speed = fast;
    let [before, last, spun, was] = [from.clone(), Infinity, 0, car.facing];
    for (const _ of frames(car.slide(to, yaw), () => car.update(FRAME, 0))) {
      void _;
      const step = car.place.distanceTo(before);
      if (step > 1e-4) { expect(step).toBeLessThanOrEqual(last + 1e-3); last = step; expect(car.place.clone().sub(before).angleTo(way)).toBeLessThan(0.02); }
      const turn = Math.atan2(Math.sin(car.facing - was), Math.cos(car.facing - was));
      // No car spins faster than once in a second.
      expect(Math.abs(turn) / FRAME).toBeLessThan(6);
      spun += turn;
      [before, was] = [car.place.clone(), car.facing];
    }
    expect(car.place.distanceTo(to)).toBeLessThan(1e-6);
    expect(Math.abs(spun)).toBeGreaterThan(120 * RAD);
    expect(Math.atan2(Math.sin(car.facing - yaw), Math.cos(car.facing - yaw))).toBeCloseTo(0, 5);
  });

  it('grips the stones as hard as rubber can', () => {
    // From this speed, over this far: that is how much it is slowed down.
    expect(9.2 ** 2 / 2 / PoliceCar.slides(9.2)).toBeLessThan(9.81 * 0.8);
  });
});

describe('the helicopter', () => {
  const fly = (): { copter: Copter; run: (script: Script, each?: () => void) => void } => {
    const copter = new Copter(copterFile(), new Color());
    copter.stand(spot(-7.2, 42, 11.5), 62 * RAD);
    let time = 0;
    return { copter, run: (script, each) => { for (const _ of frames(script, () => { copter.update(FRAME, time += FRAME); each?.(); })) void _; } };
  };

  it('leans the way it wants to go, and back to stop', () => {
    const { copter, run } = fly();
    const leans: number[] = [];
    // Straight ahead, seen from where it looks.
    copter.stand(spot(0, 60, 10), 0);
    run(copter.fly([spot(0, 10, 10)], { pace: 11, speedsUp: 3.5, brakes: 2.7 }), () => leans.push(copter.leaning[0]));
    expect(leans[45] as number).toBeGreaterThan(0.12);
    expect(Math.min(...leans.slice(-90))).toBeLessThan(-0.08);
    expect(Math.max(...leans.map(Math.abs))).toBeLessThan(0.45);
    expect(copter.place.distanceTo(spot(0, 10, 10))).toBeLessThan(0.1);
  });

  it('never jumps', () => {
    const { copter, run } = fly();
    let [before, fastest] = [copter.place.clone(), 0];
    let was = copter.facing;
    run(copter.fly([spot(-6, 32, 11.4), spot(-4.4, 21.5, 8.6), spot(-1.7, 10.2, 6.1)], { pace: 11.5, speedsUp: 3.6, brakes: 2.7 }, () => 80 * RAD), () => {
      fastest = Math.max(fastest, copter.place.distanceTo(before) / FRAME);
      expect(Math.abs(copter.facing - was) / FRAME).toBeLessThan(2.5);
      [before, was] = [copter.place.clone(), copter.facing];
    });
    expect(fastest).toBeLessThan(12.5);
  });

  it('has a cable that never gets longer than it is, and what hangs on it swings', () => {
    const { copter, run } = fly();
    copter.out = 4;
    let furthest = 0;
    run(copter.fly([spot(-4, 25, 9), spot(0, 10, 7)], { pace: 10, speedsUp: 3.5, brakes: 2.7 }), () => {
      expect(copter.hook.distanceTo(copter.winch)).toBeLessThan(4 + 1e-6);
      furthest = Math.max(furthest, Math.hypot(copter.hook.x - copter.winch.x, copter.hook.z - copter.winch.z));
    });
    expect(furthest).toBeGreaterThan(0.4);
    // And whoever stands on the ground stays there.
    copter.out = 9;
    copter.ground = 1.2;
    for (let t = 0; t < 3; t += FRAME) copter.update(FRAME, t);
    expect(copter.hook.y).toBeCloseTo(1.2, 2);
  });
});

describe('lamps that go round', () => {
  it('never flash more than three times a second', () => {
    for (const [phases, name] of [[[0, 0, 0.5, 0.5], 'the fire engine'], [[0, 0.5], 'the police car']] as const) {
      const on = new Group();
      const lamps = phases.map((late) => { const dome = new Mesh(new SphereGeometry(0.1, 4, 4)); on.add(dome); const lamp = new Beacon(dome, new MeshStandardMaterial(), new Color(1, 0, 0), new Vector3(0, 2, 0), on, null, late); lamp.isOn = true; return lamp; });
      on.position.set(0, 0, -10);
      on.updateMatrixWorld(true);
      let [flashes, wasBright] = [0, false];
      for (let t = 0; t < 10; t += FRAME) {
        for (const lamp of lamps) lamp.update(FRAME, 0.4, new Vector3(0, 1.5, 0));
        const isBright = Math.max(...lamps.map(({ shines }) => shines)) > 0.35;
        if (isBright && !wasBright) flashes += 1;
        wasBright = isBright;
      }
      expect(flashes / 10, name).toBeGreaterThan(1);
      expect(flashes / 10, name).toBeLessThanOrEqual(3);
    }
  });

  it('shine steadily for whoever reads calmly', () => {
    const [on, dome] = [new Group(), new Mesh(new SphereGeometry(0.1, 4, 4))];
    on.add(dome);
    const lamp = new Beacon(dome, new MeshStandardMaterial(), new Color(1, 0, 0), new Vector3(), on, null, 0);
    lamp.isOn = true;
    const seen: number[] = [];
    for (let t = 0; t < 4; t += FRAME) { lamp.update(FRAME, 0, new Vector3(0, 1.5, 9), true); if (t > 2) seen.push(lamp.shines); }
    expect(Math.max(...seen) - Math.min(...seen)).toBeLessThan(0.01);
    expect(seen[0]).toBeGreaterThan(0.2);
  });
});

describe('the square', () => {
  it('has a chimney in the right place for a rainbow: with the low sun behind us, just inside of the bow', () => {
    expect(SQUARE.sun.z).toBeGreaterThan(0.5);
    const camera = new PerspectiveCamera(30, 1.6);
    camera.position.copy(SQUARE.eye);
    const off = roundBow(SQUARE.chimney.clone().sub(SQUARE.eye).normalize(), SQUARE.sun);
    expect(off).toBeGreaterThan(34);
    expect(off).toBeLessThan(44);
  });

  it('has leaves that lie still until a wind gets under them, and come down again', () => {
    const leaves = new Leaves([spot(1, 5), spot(-1, 6), spot(0.5, 7)]);
    const read = (): number[] => [...leaves.mesh.instanceMatrix.array];
    leaves.update(FRAME, 0);
    const before = read();
    leaves.press(spot(0, 6, 9), 1.2, 4, FRAME);
    leaves.update(FRAME, 0.1);
    expect(read()).toEqual(before);
    for (let t = 0; t < 1; t += FRAME) { leaves.press(spot(0, 6, 6), 9, 2, FRAME); leaves.update(FRAME, t); }
    const high = [13, 29, 45].map((k) => read()[k] as number);
    expect(Math.max(...high)).toBeGreaterThan(0.02);
    for (let t = 0; t < 12; t += FRAME) leaves.update(FRAME, t);
    for (const k of [13, 29, 45]) expect(read()[k] as number).toBeLessThan(0.02);
    expect(inPool(spot(-1.4, 6.5))).toBe(true);
    expect(inPool(spot(0, 30))).toBe(false);
  });
});
