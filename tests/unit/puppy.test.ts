import { Bone, BufferGeometry, Group, MeshStandardMaterial, Skeleton, SkinnedMesh, Vector3 } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import type { Script } from '../../src/core/script';
import { Puppy } from '../../src/film/Puppy';

const FRAME = 1 / 60;
/** Where its joints are, in metres (see studio/shots/puppy.py). Only the left side: the right one is its mirror image. */
const JOINTS: Readonly<Record<string, readonly [string, number, number, number]>> = {
  hips: ['', 0, 0.245, -0.15], spine: ['hips', 0, 0.25, -0.04], chest: ['spine', 0, 0.25, 0.085], neck: ['chest', 0, 0.285, 0.15], head: ['neck', 0, 0.356, 0.222], jaw: ['head', 0, 0.35, 0.262], tail0: ['hips', 0, 0.272, -0.208], tail1: ['tail0', 0, 0.3, -0.268], tail2: ['tail1', 0, 0.35, -0.318],
  earL0: ['head', 0.044, 0.432, 0.218], earL1: ['earL0', 0.066, 0.372, 0.228], armL: ['chest', 0.046, 0.21, 0.118], foreL: ['armL', 0.054, 0.134, 0.092], wristL: ['foreL', 0.053, 0.05, 0.112], legL: ['hips', 0.046, 0.222, -0.15], shinL: ['legL', 0.062, 0.133, -0.104], hockL: ['shinL', 0.057, 0.069, -0.188], pawL: ['hockL', 0.056, 0.024, -0.172],
};
function puppy(): Puppy {
  const [scene, bones] = [new Group(), new Map<string, Bone>()];
  const add = (name: string, up: string, at: Vector3): void => {
    const bone = Object.assign(new Bone(), { name });
    const parent = up ? (bones.get(up) as Bone) : scene;
    parent.updateWorldMatrix(true, false);
    bone.position.copy(parent.worldToLocal(at));
    parent.add(bone);
    bones.set(name, bone);
  };
  for (const [name, [up, x, y, z]] of Object.entries(JOINTS)) add(name, up, new Vector3(x, y, z));
  for (const [name, [up, x, y, z]] of Object.entries(JOINTS)) if (/L\d?$/.test(name)) add(name.replace('L', 'R'), up.replace('L', 'R'), new Vector3(-x, y, z));
  const hide = new SkinnedMesh(new BufferGeometry(), new MeshStandardMaterial({ name: 'hide' }));
  scene.add(hide);
  hide.bind(new Skeleton([...bones.values()]));
  return new Puppy({ scene, animations: [] } as unknown as GLTF);
}
const low = (who: Puppy, name: string): Vector3 => (who.root.getObjectByName(name) as Bone).getWorldPosition(new Vector3());
function* frames(script: Script, who: Puppy): Generator<number> {
  script.next();
  for (let t = 0; t < 20; t += FRAME) { const { done } = script.next(FRAME); who.update(FRAME, t); who.root.updateMatrixWorld(true); yield t; if (done) return; }
}

describe('the puppy', () => {
  for (const speed of [1.2, 2.8]) it(`goes at ${speed} metres a second and no paw slides`, () => {
    const who = puppy();
    who.stand(0, 0, 0, 0);
    let last: Vector3 | null = null;
    for (const t of frames(who.go([new Vector3(0.3, 0, 1.5), new Vector3(0, 0, 3)], speed), who)) {
      void t;
      const { at, up } = who.sole('foreL');
      if (last && up === 0) expect(at.distanceTo(last)).toBeLessThan(speed * FRAME * 1.2);
      if (up === 0 && last && at.distanceTo(last) > 1e-6) expect(at.distanceTo(last)).toBeLessThan(0.02);
      last = up === 0 ? at.clone() : null;
    }
    expect(who.place.distanceTo(new Vector3(0, 0, 3))).toBeLessThan(0.01);
    expect(who.sole('hindR').up).toBe(0);
  });

  it('puts its paws where they belong: the joint above a paw is where the paw is', () => {
    const who = puppy();
    who.stand(1, 0, 2, 0.6);
    for (const t of frames(who.sit(), who)) void t;
    for (const [leg, bone] of [['foreL', 'wristL'], ['foreR', 'wristR'], ['hindL', 'pawL'], ['hindR', 'pawR']] as const) {
      const [paw, joint] = [who.sole(leg).at, low(who, bone)];
      expect(Math.hypot(paw.x - joint.x, paw.z - joint.z)).toBeLessThan(0.055);
      expect(joint.y).toBeLessThan(0.09);
    }
  });

  it('turns all the way round and stands as it did', () => {
    const who = puppy();
    who.stand(0, 0, 0, 0);
    for (const t of frames(who.turn(Math.PI), who)) void t;
    expect(Math.cos(who.way)).toBeCloseTo(-1, 3);
    expect(low(who, 'hips').y).toBeCloseTo(0.245, 1);
  });
});
