import { describe, expect, it } from 'vitest';
import { MOVE_SECONDS, poseAt, REST } from '../../src/core/moves';
import { MOVES } from '../../src/data/types';

describe.each(MOVES)('the %s move', (move) => {
  it('starts and ends exactly at rest, so taps can repeat forever', () => {
    for (const t of [0, 1]) {
      const pose = poseAt(move, t);
      for (const key of Object.keys(REST) as (keyof typeof REST)[]) expect(pose[key]).toBeCloseTo(REST[key], 3);
    }
  });

  it('visibly does something in between', () => {
    const moved = Array.from({ length: 21 }, (_, i) => poseAt(move, i / 20)).some(
      (p) => Math.abs(p.x) + Math.abs(p.y) + Math.abs(p.tilt) + Math.abs(p.spin) + Math.abs(p.scaleY - 1) > 0.06,
    );
    expect(moved).toBe(true);
  });

  it('never sinks through the page or turns inside out', () => {
    for (let t = 0; t <= 1; t += 0.02) {
      const pose = poseAt(move, t);
      expect(pose.y).toBeGreaterThanOrEqual(-0.13);
      expect(pose.scaleX).toBeGreaterThan(0.5);
      expect(pose.scaleY).toBeGreaterThan(0.5);
    }
  });

  it('is short enough to hold a toddler', () => {
    expect(MOVE_SECONDS[move]).toBeLessThanOrEqual(2.4);
  });
});

describe('launching', () => {
  it('leaves the page completely, then pops back up ready to go again', () => {
    expect(poseAt('launch', 0.7).y).toBeGreaterThan(1.5);
    expect(poseAt('launch', 0.84).fold).toBeGreaterThan(0.4);
    expect(poseAt('launch', 0.84).y).toBe(0);
  });
});

describe('driving', () => {
  it('folds flat at the edge of the book, then pops up on the far side', () => {
    const before = poseAt('drive', 0.47);
    const after = poseAt('drive', 0.53);
    expect(before.x).toBeGreaterThan(0.8);
    expect(after.x).toBeLessThan(-0.8);
    expect(before.fold).toBeGreaterThan(0.5);
    expect(after.fold).toBeGreaterThan(0.5);
  });
});
