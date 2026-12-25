import { describe, expect, it } from 'vitest';
import { effort, flapAt, linkAt, riseAt, squeezeAt, strokeOf } from '../../src/core/strokes';

const round = Array.from({ length: 201 }, (_, i) => i / 200);

describe('how things swim', () => {
  it('beats a tail up and down if it breathes air, and from side to side if it does not', () => {
    expect(strokeOf('dolphin')?.kind).toBe('fluke');
    expect(strokeOf('whale')?.kind).toBe('fluke');
    expect(strokeOf('fish')?.kind).toBe('tail');
    expect(strokeOf('teapot')).toBeNull();
  });

  it('is slower the bigger it is', () => {
    expect(strokeOf('whale')?.idle).toBeLessThan(strokeOf('dolphin')?.idle ?? 0);
    expect(strokeOf('dolphin')?.idle).toBeLessThan(strokeOf('fish')?.idle ?? 0);
  });

  it('sends a wave down the tail that grows on its way', () => {
    const swing = (link: number): number => Math.max(...round.map((t) => Math.abs(linkAt(t, link, 5, 1))));
    for (let i = 1; i < 5; i += 1) expect(swing(i)).toBeGreaterThan(swing(i - 1));
    const peak = (link: number): number => round.reduce((best, t) => (linkAt(t, link, 5, 1) > linkAt(best, link, 5, 1) ? t : best), 0);
    expect(peak(3)).toBeGreaterThan(peak(0));
  });

  it('starts and ends every beat the same, without a jolt', () => {
    for (const f of [flapAt, squeezeAt, riseAt]) {
      expect(f(1)).toBeCloseTo(f(0), 5);
      for (let i = 1; i < round.length; i += 1) expect(Math.abs(f(round[i] ?? 0) - f(round[i - 1] ?? 0))).toBeLessThan(0.05);
    }
  });

  it('closes a bell faster than it opens it', () => {
    const closed = round.reduce((best, t) => (squeezeAt(t) > squeezeAt(best) ? t : best), 0);
    expect(closed).toBeLessThan(0.3);
    expect(squeezeAt(closed)).toBeCloseTo(1);
  });

  it('works harder the faster it goes, up to a point', () => {
    expect(effort(0)).toBe(0);
    expect(effort(1)).toBeGreaterThan(effort(0.3));
    expect(effort(50)).toBeLessThanOrEqual(1);
  });
});
