import { describe, expect, it } from 'vitest';
import { blown, puff, type Air, type Mote } from '../../src/film/Pollen';

const still: Air = { time: 0, tall: 9 / 16, finger: null };
const mote = (more: Partial<Mote> = {}): Mote => ({ x: 0.5, y: 0.5, vx: 0, vy: 0, near: 0.5, phase: 1, ...more });
/** What becomes of a mote in the given seconds. */
const after = (first: Mote, seconds: number, air: (time: number) => Air = (time) => ({ ...still, time })): Mote => {
  let now: Mote | null = first;
  for (let t = 0; t < seconds; t += 1 / 60) now = now && blown(now, 1 / 60, air(t));
  if (!now) throw new Error('It is gone');
  return now;
};

describe('pollen in the garden', () => {
  it('wanders slowly, and never quite the same way as another mote', () => {
    const [a, b] = [after(mote(), 2), after(mote({ phase: 4 }), 2)];
    const way = Math.hypot(a.x - 0.5, a.y - 0.5);
    expect(way).toBeGreaterThan(0.001);
    expect(way).toBeLessThan(0.08);
    expect(a.x).not.toBeCloseTo(b.x, 4);
  });

  it('is carried away by a finger, in a swirl, and comes to rest again', () => {
    const finger = { x: 0.47, y: 0.5 };
    const stirred = after(mote(), 0.4, (time) => ({ ...still, time, finger }));
    const calm = after(mote(), 0.4);
    expect(stirred.x - calm.x).toBeGreaterThan(0.004);
    // Round the finger as well, and not only away from it.
    expect(Math.abs(stirred.y - calm.y)).toBeGreaterThan(0.002);
    const later = after(stirred, 4);
    expect(Math.hypot(later.vx, later.vy)).toBeLessThan(0.002);
  });

  it('is not disturbed by a finger on the other side of the page', () => {
    const far = after(mote(), 0.4, (time) => ({ ...still, time, finger: { x: 0.95, y: 0.1 } }));
    expect(far.x).toBeCloseTo(after(mote(), 0.4).x, 6);
  });

  it('comes in on one side when it leaves on the other', () => {
    const { x, y } = after(mote({ x: 1.0195, vx: 0.4 }), 0.2);
    expect(x).toBeLessThan(0.2);
    expect(y).toBeGreaterThan(0);
    expect(after(mote({ y: -0.0195, vy: -0.4 }), 0.2).y).toBeGreaterThan(0.8);
  });

  it('rises in a little cloud where somebody touches an empty place, and is gone after a while', () => {
    const cloud = puff({ x: 0.3, y: 0.6 }, 12, () => 0.5);
    expect(cloud).toHaveLength(12);
    for (const { x, y } of cloud) expect(Math.hypot(x - 0.3, y - 0.6)).toBeLessThan(0.03);
    expect(() => after(cloud[0]!, 0.5)).not.toThrow();
    expect(() => after(cloud[0]!, 6)).toThrow('gone');
  });

  it('does not change the mote it is given', () => {
    const first = Object.freeze(mote());
    expect(blown(first, 1 / 60, still)).not.toBe(first);
    expect(first).toEqual(mote());
  });
});
