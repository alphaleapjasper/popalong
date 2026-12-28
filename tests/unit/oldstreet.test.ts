import { Raycaster, Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { down, facing, OLD, SUNNY, walls } from '../../src/film/oldstreet';

/** The sun, as the street sees it: across it, and along it. */
const across = (v: Vector3): readonly [number, number] => [v.x * Math.cos(OLD.way) - v.z * Math.sin(OLD.way), -v.x * Math.sin(OLD.way) - v.z * Math.cos(OLD.way)];

describe('the old street', () => {
  it('knows its own directions', () => {
    const [x, y] = across(down(3.5, 12));
    expect(x).toBeCloseTo(3.5);
    expect(y).toBeCloseTo(12);
    // Whoever looks at us from far down the street looks towards the camera.
    expect(Math.cos(facing(0, -1))).toBeGreaterThan(0.9);
  });

  it('has the station on the right, and the sun low on the left, a little behind us', () => {
    const [x, y] = across(OLD.sun);
    expect(x).toBeLessThan(-0.9);
    expect(y).toBeLessThan(0);
    expect(OLD.sun.length()).toBeCloseTo(1);
    expect(down(OLD.side, OLD.gates[2]).x).toBeGreaterThan(4);
  });

  it('hides whoever is behind the station, but not what is in the open gate', () => {
    const hidden = walls();
    hidden.updateMatrixWorld(true);
    const blocks = (to: Vector3): boolean => {
      const ray = new Raycaster(OLD.eye, to.clone().sub(OLD.eye).normalize(), 0, to.distanceTo(OLD.eye));
      return ray.intersectObjects(hidden.children).length > 0;
    };
    expect(blocks(down(16, 29, 2))).toBe(true);
    expect(blocks(down(OLD.side + 0.6, OLD.gates[2] + 0.3, 1.2))).toBe(false);
    expect(blocks(down(4, 10, 1))).toBe(false);
  });

  it('is sunny where everybody stands, and shady far down the street and next to us', () => {
    // The same sum that the shader does.
    const smooth = (a: number, b: number, v: number): number => { const t = Math.max(0, Math.min(1, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
    const sunny = new Function('p', 'smoothstep', SUNNY.replace('float', 'const')) as (p: Vector3, s: typeof smooth) => number;
    expect(sunny(down(2.7, 4.6), smooth)).toBeGreaterThan(0.95);
    expect(sunny(down(0.4, 13.4), smooth)).toBeGreaterThan(0.95);
    expect(sunny(down(1, 45), smooth)).toBeLessThan(0.05);
    expect(sunny(down(1, 1), smooth)).toBeLessThan(0.05);
  });
});
