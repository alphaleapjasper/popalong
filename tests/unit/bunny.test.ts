import { Bone, Group, Vector3 } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import type { Script } from '../../src/core/script';
import { Bunny } from '../../src/film/Bunny';

const FRAME = 1 / 60;
/** Its bones as studio/shots/bunny.py makes them, as far as its legs need them. */
const BONES: Readonly<Record<string, readonly [string | null, number, number, number]>> = {
  hips: [null, 0, 0.190, -0.026], chest: ['hips', 0, 0.295, -0.010], neck: ['chest', 0, 0.391, -0.004], head: ['neck', 0, 0.438, -0.004],
  ...Object.fromEntries((['L', 'R'] as const).flatMap((s) => { const k = s === 'L' ? 1 : -1; return [[`leg${s}`, ['hips', 0.050 * k, 0.184, -0.030]], [`shin${s}`, [`leg${s}`, 0.071 * k, 0.124, 0.044]], [`foot${s}`, [`shin${s}`, 0.075 * k, 0.034, -0.050]], [`toes${s}`, [`foot${s}`, 0.079 * k, 0.016, 0.056]]]; })),
};
const build = (): { bunny: Bunny; at: (name: string) => Vector3 } => {
  const scene = new Group();
  const bones = new Map<string, Bone>();
  for (const [name, [up, x, y, z]] of Object.entries(BONES)) {
    const bone = Object.assign(new Bone(), { name });
    const parent = up ? BONES[up] : undefined;
    bone.position.set(x - (parent?.[1] ?? 0), y - (parent?.[2] ?? 0), z - (parent?.[3] ?? 0));
    (up ? (bones.get(up) as Bone) : scene).add(bone);
    bones.set(name, bone);
  }
  const bunny = new Bunny({ scene } as unknown as GLTF);
  bunny.stand(0, 0, 0, 0);
  return { bunny, at: (name) => { bunny.root.updateMatrixWorld(true); return (bones.get(name) as Bone).getWorldPosition(new Vector3()); } };
};
function* frames(bunny: Bunny, script: Script): Generator<number> {
  script.next();
  for (let t = 0; t < 20; t += FRAME) {
    const { done } = script.next(FRAME);
    bunny.update(FRAME, t);
    yield t;
    if (done) return;
  }
}

describe('the rabbit', () => {
  it('stands on both feet, with its joints where they were made', () => {
    const { bunny, at } = build();
    for (let t = 0; t < 1; t += FRAME) bunny.update(FRAME, t);
    expect(at('toesL').distanceTo(new Vector3(0.079, 0.016, 0.062))).toBeLessThan(0.004);
    expect(at('footL').distanceTo(new Vector3(0.075, 0.034, -0.050))).toBeLessThan(0.012);
  });

  it('never slides on a foot that is on the ground', () => {
    const { bunny, at } = build();
    const was = { L: at('toesL'), R: at('toesR') };
    let leaps = 0;
    for (const t of frames(bunny, bunny.travel([new Vector3(0.2, 0, 3.4)], 1.15, { lands: () => (leaps += 1) }))) {
      for (const side of ['L', 'R'] as const) {
        const now = at(`toes${side}`);
        if (now.y < 0.0175 && was[side].y < 0.0175) expect(Math.hypot(now.x - was[side].x, now.z - was[side].z), `${side} after ${t.toFixed(2)} s`).toBeLessThan(0.012);
        // And neither goes through it.
        expect(now.y).toBeGreaterThan(0.008);
        was[side] = now;
      }
    }
    expect(leaps).toBe(3);
    expect(bunny.place.distanceTo(new Vector3(0.2, 0, 3.4))).toBeLessThan(0.002);
  });

  it('flies as its weight says', () => {
    const { bunny, at } = build();
    const heights: number[] = [];
    for (const t of frames(bunny, bunny.travel([new Vector3(0, 0, 1.1)], 1.1))) { void t; heights.push(at('hips').y); }
    const top = heights.indexOf(Math.max(...heights));
    // Around the highest point nothing holds it but gravity.
    for (let i = top - 4; i <= top + 4; i += 1) expect(((heights[i + 1] as number) - 2 * (heights[i] as number) + (heights[i - 1] as number)) / FRAME ** 2).toBeCloseTo(-9.81, 0);
    // Before that it went down to push off, and afterwards its legs gave way.
    expect(Math.min(...heights.slice(0, top))).toBeLessThan(0.14);
    expect(Math.min(...heights.slice(top))).toBeLessThan(0.175);
  });

  it('gets up onto something and down again, and never jumps from one picture to the next', () => {
    const { bunny, at } = build();
    const up = new Vector3(0, 0.56, 0.95);
    let was = at('hips');
    for (const goal of [up, new Vector3(0, 0, 2.1)]) for (const t of frames(bunny, bunny.leap([goal]))) { const now = at('hips'); expect(now.distanceTo(was), `${t.toFixed(2)} s`).toBeLessThan(0.075); was = now; }
    expect(bunny.place.y).toBe(0);
    expect(at('toesR').y).toBeCloseTo(0.016, 2);
  });

  it('turns round with a hop, and looks where it goes', () => {
    const { bunny } = build();
    for (const t of frames(bunny, bunny.travel([new Vector3(-2, 0, 0)], 1))) void t;
    expect(Math.sin(bunny.way)).toBeCloseTo(-1, 3);
  });
});
