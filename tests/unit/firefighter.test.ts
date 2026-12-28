import { AnimationClip, Bone, BufferGeometry, Group, MeshStandardMaterial, Object3D, Quaternion, Skeleton, SkinnedMesh, Vector3 } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import type { Script } from '../../src/core/script';
import { Firefighter } from '../../src/film/Firefighter';
import { HALL, spot } from '../../src/film/hall';

const FRAME = 1 / 60;
/** Where her joints are, in metres. Only the left side: the right one is its mirror image. */
const JOINTS: Readonly<Record<string, readonly [string, number, number, number]>> = {
  Pelvis: ['', 0, 0.854, 0], Spine: ['Pelvis', 0, 0.967, 0], Spine1: ['Spine', 0, 1.089, 0], Spine2: ['Spine1', 0, 1.212, 0], Neck: ['Spine2', 0, 1.407, 0], Head: ['Neck', 0, 1.507, 0], LEye: ['Head', 0.03, 1.59, 0.04], REye: ['Head', -0.03, 1.59, 0.04],
  'L Clavicle': ['Spine2', 0.028, 1.353, -0.03], 'L UpperArm': ['L Clavicle', 0.167, 1.353, -0.04], 'L Forearm': ['L UpperArm', 0.355, 1.132, -0.06], 'L Hand': ['L Forearm', 0.515, 0.965, -0.05],
  'L Thigh': ['Pelvis', 0.094, 0.826, -0.02], 'L Calf': ['L Thigh', 0.127, 0.45, -0.01], 'L Foot': ['L Calf', 0.132, 0.102, -0.033], 'L Toe0': ['L Foot', 0.129, 0.023, 0.08],
};
function model(): GLTF {
  const [scene, bones] = [new Group(), new Map<string, Bone>()];
  const add = (name: string, up: string, at: Vector3): void => {
    const bone = new Bone();
    bone.name = name.replace(/ /g, '_');
    const parent = up ? (bones.get(up) as Bone) : scene;
    parent.updateWorldMatrix(true, false);
    bone.position.copy(parent.worldToLocal(at.clone()));
    parent.add(bone);
    bones.set(name, bone);
  };
  for (const [name, [up, x, y, z]] of Object.entries(JOINTS)) if (!name.startsWith('L ')) add(name, up, new Vector3(x, y, z));
  for (const s of ['L', 'R']) {
    const side = s === 'L' ? 1 : -1;
    for (const [name, [up, x, y, z]] of Object.entries(JOINTS)) if (name.startsWith('L ')) add(name.replace('L ', `${s} `), up.replace(/^L /, `${s} `), new Vector3(x * side, y, z));
    for (let i = 0; i < 5; i += 1) for (const [k, joint] of ['', '1', '2'].entries()) add(`${s} Finger${i}${joint}`, k ? `${s} Finger${i}${['', '1'][k - 1]}` : `${s} Hand`, new Vector3(side * (0.55 + 0.03 * k), 0.90 - 0.03 * k, -0.05 + 0.02 * (2 - i)));
  }
  scene.updateWorldMatrix(true, true);
  const helmet = new Object3D();
  helmet.name = 'helmet';
  const visor = new Object3D();
  visor.name = 'visor';
  helmet.add(visor);
  (bones.get('Head') as Bone).add(helmet);
  const skeleton = new Skeleton([...bones.values()]);
  for (const s of ['L', 'R']) { const boot = new SkinnedMesh(new BufferGeometry(), new MeshStandardMaterial({ name: 'turnout' })); boot.name = `boot${s}`; scene.add(boot); boot.bind(skeleton); }
  return { scene, animations: [new AnimationClip('idle', 1, [])] } as unknown as GLTF;
}
const joint = (who: Firefighter, name: string): Vector3 => (who.root.getObjectByName(name.replace(/ /g, '_')) as Object3D).getWorldPosition(new Vector3());
function ready(): Firefighter {
  const [scene, who] = [new Group(), new Firefighter(model())];
  who.measure();
  scene.add(who.root);
  return who;
}
function* frames(script: Script, who: Firefighter): Generator<number> {
  script.next();
  for (let t = 0; t < 30; t += FRAME) { const { done } = script.next(FRAME); who.update(FRAME, t); yield t; if (done) return; }
}

describe('the firefighter', () => {
  it('runs without sliding: a foot that is on the ground stays where it is', () => {
    const who = ready();
    who.stand(0, -5, 0);
    const before = { L: new Vector3(), R: new Vector3() };
    let [stood, most, up] = [0, 0, 0];
    for (const t of frames(who.go([new Vector3(0, 0, 2), new Vector3(1, 0, 8)], 3.6), who)) {
      for (const s of ['L', 'R'] as const) {
        const { at, up: high } = who.foot(s);
        if (t > 0.7 && high === 0) { if (before[s].y === 0) { most = Math.max(most, Math.hypot(at.x - before[s].x, at.z - before[s].z)); stood += 1; } }
        up = Math.max(up, high);
        before[s].set(at.x, high, at.z);
      }
    }
    expect(stood).toBeGreaterThan(40);
    expect(most).toBeLessThan(0.004);
    expect(up).toBeGreaterThan(0.2);
    expect(who.root.position.z).toBeCloseTo(8, 0);
  });

  it('stops where she wants to, and faces the way she came', () => {
    const who = ready();
    who.stand(0, 0, 0);
    for (const _ of frames(who.go([new Vector3(2, 0, 0)], 1.4, { stops: true }), who)) void _;
    expect(who.root.position.distanceTo(new Vector3(2, 0, 0))).toBeLessThan(0.02);
    expect(who.facing).toBeCloseTo(Math.PI / 2, 1);
  });

  it('slides down the pole faster and faster, holds on with both hands, and lands on her feet', () => {
    const who = ready();
    who.hang(HALL.pole, 4.5, -0.6);
    who.update(FRAME, 0);
    let [high, lands, last] = [4.5, 0, 0];
    for (const t of frames(who.slide(0.24, () => (lands += 1)), who)) {
      expect(who.air).toBeLessThanOrEqual(high);
      high = who.air;
      if (high > 0.7) for (const s of ['L', 'R']) { const hand = joint(who, `${s} Hand`); expect(Math.hypot(hand.x - HALL.pole.x, hand.z - HALL.pole.z)).toBeLessThan(0.16); }
      last = t;
    }
    expect(lands).toBe(1);
    expect(high).toBe(0);
    expect(last).toBeLessThan(3.2);
    for (const s of ['L', 'R'] as const) expect(who.foot(s).up).toBe(0);
  });

  it('keeps her head level on a ladder, and turns it without a jerk, eyes first', () => {
    const who = ready();
    const [up, out] = [new Vector3(0, Math.sin(1.29), -Math.cos(1.29)), new Vector3(0, Math.cos(1.29), Math.sin(1.29))];
    who.climbs(() => ({ up, out, at: (n: number, x = 0) => new Vector3(-x, 0, 0).addScaledVector(up, (n + 0.5) * 0.3) }), 2);
    who.watch(new Vector3(0, 6, -2));
    // In the app a recorded movement puts her bones back before every picture.
    const bones = new Map<Object3D, Quaternion>();
    who.root.traverse((o) => { if (o instanceof Bone) bones.set(o, o.quaternion.clone()); });
    const next = (t: number): void => { for (const [bone, was] of bones) bone.quaternion.copy(was); who.update(FRAME, t); };
    for (let t = 0; t < 1.5; t += FRAME) next(t);
    const climb = who.climb(6, 0.8);
    climb.next();
    const head = who.root.getObjectByName('Head') as Object3D;
    const [now, before, most] = [new Quaternion(), head.getWorldQuaternion(new Quaternion()), { speed: 0, tilt: 0, jerk: 0 }];
    let last = 0;
    for (let t = 1.5; t < 8 && !climb.next(FRAME).done; t += FRAME) {
      next(t);
      head.getWorldQuaternion(now);
      const speed = now.angleTo(before) / FRAME;
      const side = new Vector3(1, 0, 0).applyQuaternion(now);
      most.speed = Math.max(most.speed, speed);
      most.jerk = Math.max(most.jerk, Math.abs(speed - last));
      most.tilt = Math.max(most.tilt, Math.abs(Math.asin(side.y)));
      last = speed;
      before.copy(now);
    }
    expect(most.speed).toBeGreaterThan(0.1);
    expect(most.speed).toBeLessThan(3);
    expect(most.jerk).toBeLessThan(0.6);
    expect(most.tilt).toBeLessThan(0.14);
  });

  it('puts the helmet on, and it goes where her head goes', () => {
    const who = ready();
    who.stand(0, 0, 0);
    who.leaveHelmet(new Vector3(0.4, 1, 0.4), who.root.quaternion.clone());
    who.update(FRAME, 0);
    const helmet = who.root.parent?.getObjectByName('helmet') as Object3D;
    expect(helmet.getWorldPosition(new Vector3()).distanceTo(new Vector3(0.4, 1, 0.4))).toBeLessThan(1e-3);
    for (const _ of frames(who.takeHelmet(() => {}), who)) void _;
    expect(helmet.getWorldPosition(new Vector3()).distanceTo(joint(who, 'Head'))).toBeLessThan(0.05);
  });
});

describe('the hall', () => {
  it('has the same numbers in the app as where it was built', async () => {
    const { readFileSync } = await import('node:fs');
    const built = readFileSync('studio/shots/hall.py', 'utf8');
    expect(built).toContain(`POLE, HOLE, UP, SLAB = (${`${HALL.pole.x}`.replace('0.', '.')}, ${-HALL.pole.z}), ${`${HALL.hole}`.replace('0.', '.')}, ${HALL.up}, ${HALL.slab}`);
    expect(built).toContain(`EYE = ${HALL.eye.y}`);
    expect(spot(1, 2).z).toBe(-2);
  });
});
