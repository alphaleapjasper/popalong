import { Color, Group, Vector3 } from 'three';
import type { GLTF } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import type { Script } from '../../src/core/script';
import { FIELD, fence, spot } from '../../src/film/airfield';
import { Balloon } from '../../src/film/Balloon';
import { Biplane } from '../../src/film/Biplane';
import { Windsock } from '../../src/film/Windsock';

const FRAME = 1 / 60;
const RAD = Math.PI / 180;
/** A model that is only its joints. */
const file = (...names: readonly string[]): GLTF => { const scene = new Group(); for (const name of names) { const part = new Group(); part.name = name; scene.add(part); } return { scene } as unknown as GLTF; };
const parked = (at = new Vector3(), yaw = 0): Biplane => { const plane = new Biplane(file('flap-left', 'flap-right', 'tilt-joint', 'steer-joint', 'wheel-left', 'wheel-right'), new Color()); plane.stand(at, yaw); return plane; };
function* frames(script: Script, update: (time: number) => void): Generator<number> {
  script.next();
  for (let t = 0; t < 60; t += FRAME) { const { done } = script.next(FRAME); update(t); yield t; if (done) return; }
}
const nose = (plane: Biplane): Vector3 => plane.on(0, 0, 1).sub(plane.on(0, 0, 0));
const left = (plane: Biplane): Vector3 => plane.on(1, 0, 0).sub(plane.on(0, 0, 0));

describe('the biplane', () => {
  it('stands on its wheels with its tail down', () => {
    const plane = parked(spot(9, 27), 0.4);
    for (let t = 0; t < 3; t += FRAME) plane.update(FRAME, t);
    expect(Math.asin(nose(plane).y) / RAD).toBeGreaterThan(10);
    expect(Math.asin(nose(plane).y) / RAD).toBeLessThan(12.5);
    expect(plane.on(0, 0, 0).distanceTo(spot(9, 27))).toBeLessThan(0.03);
  });

  it('gathers speed on the ground, lifts its tail first, and only then leaves it', () => {
    const plane = parked();
    let [fast, tail] = [0, 90];
    for (const _ of frames(plane.go([30, 60, 75, 100, 130].map((far, i) => new Vector3(0, [0, 0, 1, 7, 15][i] as number, far)), { pace: () => 25, speedsUp: 6, brakes: 4 }), (t) => plane.update(FRAME, t))) {
      void _;
      expect(plane.speed).toBeGreaterThanOrEqual(fast - 1e-6);
      fast = plane.speed;
      if (!plane.isUp && plane.place.z > 40) tail = Math.min(tail, Math.asin(nose(plane).y) / RAD);
      if (plane.isUp) expect(plane.speed).toBeGreaterThan(15);
    }
    expect(tail).toBeLessThan(4);
    expect(plane.place.y).toBeCloseTo(15, 1);
    expect(Math.asin(nose(plane).y) / RAD).toBeGreaterThan(3);
  });

  it('leans into a bend, as far as its speed asks for', () => {
    const circle = (round: number): number => {
      const plane = parked(new Vector3(round, 30, 0));
      plane.speed = 22;
      let leaned = 0;
      // Round to its left: from in front to where its left wing points.
      const points = Array.from({ length: 24 }, (_, i) => { const a = -(i / 24) * Math.PI * 1.5; return new Vector3(Math.cos(a) * round, 30, -Math.sin(a) * round); }).map((p) => new Vector3(-p.x, p.y, p.z));
      for (const t of frames(plane.go(points, { pace: () => 22, speedsUp: 4, brakes: 4 }, true), (now) => plane.update(FRAME, now))) if (t > 2.5 && t < 3.2) leaned = Math.asin(left(plane).y) / RAD;
      return leaned;
    };
    const [wide, narrow] = [circle(80), circle(45)];
    // What holds it up also has to pull it round: the tangent of its lean is v² / (g · r).
    expect(Math.abs(wide)).toBeGreaterThan(Math.atan(22 ** 2 / 9.81 / 80) / RAD - 5);
    expect(Math.abs(wide)).toBeLessThan(Math.atan(22 ** 2 / 9.81 / 80) / RAD + 5);
    expect(Math.abs(narrow)).toBeGreaterThan(Math.atan(22 ** 2 / 9.81 / 45) / RAD - 6);
    expect(Math.abs(narrow)).toBeGreaterThan(Math.abs(wide) + 10);
  });

  it('is never below the ground', () => {
    const plane = parked();
    for (const _ of frames(plane.go([new Vector3(0, 6, 0), new Vector3(0, 1.2, 20), new Vector3(0, 0.3, 28), new Vector3(0, 0, 34), new Vector3(0, 0, 60)], { pace: () => 17, speedsUp: 4, brakes: 4, low: true }, true), (t) => plane.update(FRAME, t))) {
      void _;
      expect(plane.place.y).toBeGreaterThanOrEqual(0);
      for (const x of [-0.86, 0.86]) expect(plane.on(x, 0, 0).y).toBeGreaterThan(-0.14);
    }
    expect(plane.place.y).toBe(0);
  });
});

describe('the balloon', () => {
  it('takes its time, never jerks, and comes back to where it was', () => {
    const balloon = new Balloon(file('basket-joint'), FIELD.sun, new Color());
    const home = spot(8, 80, 3);
    balloon.stand(home);
    let [was, fastest, before] = [3, 0, 0];
    const run = (seconds: number, from: number): void => { for (let t = 0; t < seconds; t += FRAME) { balloon.update(FRAME, from + t); const speed = (balloon.place.y - was) / FRAME; fastest = Math.max(fastest, Math.abs(speed)); expect(Math.abs(speed - before) / FRAME).toBeLessThan(14); [was, before] = [balloon.place.y, speed]; } };
    run(1, 0);
    balloon.towards(home.clone().setY(16), 5);
    run(7, 1);
    expect(balloon.place.y).toBeGreaterThan(14);
    expect(fastest).toBeLessThan(5.5);
    balloon.towards(home, 8);
    run(12, 8);
    expect(balloon.place.distanceTo(home)).toBeLessThan(1);
  });
});

describe('the airfield', () => {
  it('has a windsock that hangs on its pole and points downwind', () => {
    const sock = new Windsock(5.6);
    for (let t = 0; t < 5; t += FRAME) sock.update(FRAME, t);
    const cloth = sock.root.children[1] as unknown as { geometry: { getAttribute(name: string): { array: Float32Array; count: number } } };
    const { array, count } = cloth.geometry.getAttribute('position');
    expect([...array].every(Number.isFinite)).toBe(true);
    expect(array[(count - 1) * 3]).toBeGreaterThan(1.4);
    expect(array[1]).toBeGreaterThan(4.8);
  });

  it('has a fence that hides things, and is never seen itself', () => {
    const { children } = fence();
    expect(children.length).toBeGreaterThan(80);
    for (const part of children) expect((part as unknown as { material: { colorWrite: boolean } }).material.colorWrite).toBe(false);
  });
});
