import { describe, expect, it } from 'vitest';
import { FOOT, HAND, hipsAt, limbAt, weightAt } from '../../src/film/climbing';

const steps = Array.from({ length: 1201 }, (_, i) => i / 200);
const moves = ({ t }: { readonly t: number }): boolean => t > 0 && t < 1;

describe('going up a ladder', () => {
  it.each([0, 1])('leaves three of her four where they are, or lets a hand and a foot overlap for a moment only (flow %d)', (flow) => {
    let both = 0;
    for (const rung of steps) {
      const hands = ([0, 1] as const).filter((pair) => moves(limbAt(rung, pair, HAND, flow)));
      const feet = ([0, 1] as const).filter((pair) => moves(limbAt(rung, pair, FOOT, flow)));
      expect(hands.length).toBeLessThanOrEqual(1);
      expect(feet.length).toBeLessThanOrEqual(1);
      if (hands.length && feet.length) both += 1;
    }
    expect(both / steps.length).toBeLessThan(0.25);
  });

  it('puts every hand and every foot on the next rung but one', () => {
    for (const pair of [0, 1] as const) for (let rung = pair; rung < 8; rung += 2) {
      const at = (up: number): number => { const { from, t } = limbAt(up, pair, FOOT, 0); return from + 2 * t; };
      expect(at(rung)).toBeCloseTo(rung, 9);
      expect(at(rung + 1)).toBeCloseTo(rung + 2, 9);
    }
  });

  it('takes her hips up one rung with every step, never down, and hardly at all while a foot is in the air', () => {
    for (const flow of [0, 0.5, 1]) for (let i = 1; i < steps.length; i += 1) expect(hipsAt(steps[i] as number, flow)).toBeGreaterThanOrEqual(hipsAt(steps[i - 1] as number, flow) - 1e-9);
    for (const flow of [0, 1]) for (const rung of [0, 1, 5]) expect(hipsAt(rung, flow)).toBeCloseTo(rung, 9);
    expect(hipsAt(0.45, 0)).toBeLessThan(0.15);
  });

  it('has her weight over the foot that stands while the other one is in the air', () => {
    for (const rung of steps) {
      if (moves(limbAt(rung, 0, FOOT, 0)) && rung % 1 < 0.5) expect(weightAt(rung)).toBeLessThan(0);
      if (moves(limbAt(rung, 1, FOOT, 0)) && rung % 1 < 0.5) expect(weightAt(rung)).toBeGreaterThan(0);
    }
  });
});
