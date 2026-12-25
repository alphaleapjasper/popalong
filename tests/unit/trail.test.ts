import { describe, expect, it } from 'vitest';
import { Trail } from '../../src/core/trail';

describe('the way a snail has come', () => {
  it('starts out straight behind it', () => {
    const trail = new Trail(1.5);
    trail.start(2, 3, Math.PI / 2);
    expect(trail.at(1).x).toBeCloseTo(1);
    expect(trail.at(1).z).toBeCloseTo(3);
  });

  it('goes round the corner where the snail did, and does not cut it', () => {
    const trail = new Trail(1.5);
    trail.start(0, 0, 0);
    for (let z = 0; z <= 1; z += 0.01) trail.add(0, z, 0);
    for (let x = 0; x <= 0.5; x += 0.01) trail.add(x, 1, Math.PI / 2);
    // Half a length back it was still at the corner, and further back on the first road.
    expect(trail.at(0.5).x).toBeCloseTo(0, 1);
    expect(trail.at(1).x).toBeCloseTo(0, 1);
    expect(trail.at(1).z).toBeCloseTo(0.5, 1);
  });

  it('swings round behind a snail that turns on the spot', () => {
    const trail = new Trail(1.5);
    trail.start(0, 0, 0);
    for (let i = 1; i <= 90; i += 1) trail.add(0, 0, (i / 90) * (Math.PI / 2));
    // Not all the way: it drags.
    expect(trail.at(1).x).toBeLessThan(-0.6);
    expect(trail.at(1).z).toBeLessThan(-0.2);
  });

  it('never remembers more than it has to', () => {
    const trail = new Trail(1);
    trail.start(0, 0, 0);
    for (let i = 0; i < 5000; i += 1) trail.add(0, i * 0.05, 0);
    expect(trail.at(0.9).z).toBeCloseTo(4999 * 0.05 - 0.9, 3);
    expect((trail as unknown as { points: unknown[] }).points.length).toBeLessThan(40);
  });
});
