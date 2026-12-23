import { describe, expect, it } from 'vitest';
import { ease, pull, smoothstep, still } from '../../src/core/spring';

const run = (damping: number, seconds: number, step: number): { at: number; most: number } => {
  let spring = still(0);
  let most = 0;
  for (let t = 0; t < seconds; t += step) {
    spring = pull(spring, 1, 12, damping, step);
    most = Math.max(most, spring.at);
  }
  return { at: spring.at, most };
};

describe('springs', () => {
  it('settles on its goal', () => {
    expect(run(0.4, 3, 1 / 60).at).toBeCloseTo(1, 2);
  });

  it('overshoots when it is bouncy, and does not when it is stiff', () => {
    expect(run(0.35, 2, 1 / 60).most).toBeGreaterThan(1.15);
    expect(run(1, 2, 1 / 60).most).toBeLessThanOrEqual(1.001);
  });

  it('does not fly apart when a frame takes far too long', () => {
    expect(run(0.35, 8, 0.4).at).toBeCloseTo(1, 1);
  });
});

describe('easing', () => {
  it('ends up in the same place however the time is sliced', () => {
    let little = 0;
    for (let i = 0; i < 10; i += 1) little = ease(little, 1, 4, 0.01);
    expect(little).toBeCloseTo(ease(0, 1, 4, 0.1), 6);
  });

  it('works backwards too', () => {
    expect(smoothstep(1, 0, 0.2)).toBeGreaterThan(0.8);
    expect(smoothstep(0, 1, -5)).toBe(0);
  });
});
