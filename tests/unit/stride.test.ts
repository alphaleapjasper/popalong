import { describe, expect, it } from 'vitest';
import { armAt, dipAt, spreadOf, stepAt, stepLength, stepsPerSecond } from '../../src/core/stride';

const { PI, cos, sin } = Math;
const round = Array.from({ length: 97 }, (_, i) => (i / 96) * PI * 2 - PI / 2);

describe('how real bodies walk', () => {
  it('covers as much ground with its feet as with its body', () => {
    for (const pace of [0.2, 0.7, 1.4, 3]) for (const two of [true, false]) expect(stepsPerSecond(pace, two) * stepLength(pace, two)).toBeCloseTo(pace);
  });

  it('takes longer steps when it is in a hurry, but never does the splits', () => {
    expect(stepLength(1.5, true)).toBeGreaterThan(stepLength(0.4, true));
    expect(spreadOf(stepLength(99, true))).toBeLessThanOrEqual(0.62);
    expect(spreadOf(stepLength(99, false))).toBeLessThanOrEqual(0.62);
  });

  it('never bends a knee or an elbow the wrong way', () => {
    for (const phase of round) {
      expect(stepAt(phase, 0.5).lower).toBeGreaterThan(0);
      expect(armAt(phase, 0.5).lower).toBeLessThan(0);
    }
  });

  it('lifts the foot that comes forward higher than the one it stands on', () => {
    const height = (phase: number): number => {
      const { upper, lower } = stepAt(phase, 0.45);
      return 1 - 0.5 * cos(upper) - 0.5 * cos(upper + lower);
    };
    // Halfway through the air, against halfway along the ground.
    expect(height(PI)).toBeGreaterThan(height(0) + 0.05);
  });

  it('keeps the sole level under the body', () => {
    const { upper, lower, foot } = stepAt(0, 0.45);
    expect(Math.abs(upper + lower + foot)).toBeLessThan(0.05);
  });

  it('swings every arm against its own leg, and starts and ends every round the same', () => {
    for (const phase of round) {
      expect(armAt(phase, 0.5).upper * stepAt(phase, 0.5).upper).toBeLessThanOrEqual(0);
      expect(stepAt(phase + PI * 2, 0.5).lower).toBeCloseTo(stepAt(phase, 0.5).lower);
      expect(dipAt(phase, 0.5)).toBeCloseTo(1 - cos(0.5 * sin(phase)));
    }
  });
});
