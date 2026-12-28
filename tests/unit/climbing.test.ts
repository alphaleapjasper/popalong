import { describe, expect, it } from 'vitest';
import { along, bell, CLIMB, FOOT, gone, HAND, hipsAt, limbAt, weightAt } from '../../src/film/climbing';

const steps = Array.from({ length: 1201 }, (_, i) => i / 200);
const moves = ({ t }: { readonly t: number }): boolean => t > 0 && t < 1;

describe('going up a ladder', () => {
  it('has a foot in the air for about two fifths of the time, as people have, and never both', () => {
    let up = 0;
    for (const rung of steps) {
      const feet = ([0, 1] as const).filter((pair) => moves(limbAt(rung, pair, FOOT, 1)));
      expect(feet.length).toBeLessThanOrEqual(1);
      if (moves(limbAt(rung, 0, FOOT, 1))) up += 1;
    }
    expect(up / steps.length).toBeGreaterThan(0.36);
    expect(up / steps.length).toBeLessThan(0.43);
  });

  it('never lets go with both hands, and holds on with three of her four for more than a third of the time', () => {
    let three = 0;
    for (const rung of steps) {
      const hands = ([0, 1] as const).filter((pair) => moves(limbAt(rung, pair, HAND, 1))).length;
      const feet = ([0, 1] as const).filter((pair) => moves(limbAt(rung, pair, FOOT, 1))).length;
      expect(hands).toBeLessThanOrEqual(1);
      if (hands + feet <= 1) three += 1;
    }
    expect(three / steps.length).toBeGreaterThan(0.36);
  });

  it('puts every hand and every foot on the next rung but one, and lets nothing hang in the air when she stands still', () => {
    for (const rung of [2, 3, 4, 5, 9]) for (const pair of [0, 1] as const) {
      for (const when of [FOOT, HAND]) expect(moves(limbAt(rung, pair, when, 0))).toBe(false);
      const at = (when: typeof FOOT): number => { const { from, t } = limbAt(rung, pair, when, 0); return from + 2 * t; };
      expect(at(FOOT)).toBeCloseTo((rung - pair) % 2 === 0 ? rung : rung + 1, 9);
      expect(at(HAND)).toBeCloseTo((rung - pair) % 2 === 0 ? rung : rung - 1, 9);
    }
  });

  it('takes her hips up all the time, faster when she pushes, and one rung with every step', () => {
    let [least, most] = [9, 0];
    for (let i = 1; i < steps.length; i += 1) {
      const speed = (hipsAt(steps[i] as number) - hipsAt(steps[i - 1] as number)) * 200;
      [least, most] = [Math.min(least, speed), Math.max(most, speed)];
    }
    expect(least).toBeGreaterThan(0.2);
    expect(most).toBeLessThan(2);
    for (const rung of [0, 1, 5]) expect(hipsAt(rung)).toBeCloseTo(rung, 9);
  });

  it('has her weight over the foot that stands while the other one is in the air', () => {
    for (const rung of steps) {
      if (rung % 2 > 0.02 && rung % 2 < FOOT.to) expect(weightAt(rung)).toBeGreaterThan(0);
      if (rung % 2 > 1.02 && rung % 2 < 1 + FOOT.to) expect(weightAt(rung)).toBeLessThan(0);
    }
  });

  it('takes a foot round the rung that it passes, and down on the next one', () => {
    const { foot } = CLIMB;
    expect(along(0, foot.late)).toBe(0);
    expect(along(1, foot.late)).toBe(1);
    for (let t = 0; t <= 1; t += 0.01) if (Math.abs(along(t, foot.late) - 0.5) < 0.12) expect(foot.out * bell(t, foot.top)).toBeGreaterThan(0.12);
  });

  it('sets off and comes to rest without a jerk', () => {
    const [rungs, pace, gets] = [5, 0.75, 0.7];
    const whole = rungs * pace + gets;
    expect(gone(0, rungs, pace, gets)).toBe(0);
    expect(gone(whole, rungs, pace, gets)).toBeCloseTo(rungs, 9);
    let last = 0;
    for (let t = 1 / 60; t <= whole; t += 1 / 60) {
      const speed = (gone(t, rungs, pace, gets) - gone(t - 1 / 60, rungs, pace, gets)) * 60 * pace;
      expect(speed).toBeGreaterThanOrEqual(0);
      expect(Math.abs(speed - last)).toBeLessThan(0.05);
      last = speed;
    }
  });
});
