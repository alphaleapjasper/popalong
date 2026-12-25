import { describe, expect, it } from 'vitest';
import { Craft, type CraftKind } from '../../src/core/craft';

/** Moves a craft along a course for a while, and returns what it did. */
function sail(kind: CraftKind, course: (t: number) => { x: number; z: number; heading: number }, seconds: number): { t: number; pitch: number; roll: number; heave: number }[] {
  const craft = new Craft(kind);
  const log = [];
  for (let t = 0; t < seconds; t += 1 / 60) {
    craft.update(1 / 60, course(t));
    log.push({ t, pitch: craft.pitch, roll: craft.roll, heave: craft.heave });
  }
  return log;
}
const mean = (log: readonly { readonly t: number; readonly pitch: number; readonly roll: number }[], of: 'pitch' | 'roll', from: number, to: number): number => {
  const some = log.filter(({ t }) => t >= from && t < to);
  return some.reduce((sum, each) => sum + each[of], 0) / some.length;
};

describe('what flies and what floats', () => {
  it('rocks a little when it goes nowhere, and never lies quite still', () => {
    for (const kind of ['rotor', 'wing', 'hull', 'bag'] as const) {
      const log = sail(kind, () => ({ x: 0, z: 0, heading: 0 }), 12);
      const most = Math.max(...log.map(({ roll }) => Math.abs(roll)));
      expect(most).toBeGreaterThan(0.004);
      expect(most).toBeLessThan(0.13);
    }
  });

  it('tips a helicopter nose down to go forwards, and nose up to stop', () => {
    const log = sail('rotor', (t) => ({ x: 0, z: t < 1 ? 0 : t < 3 ? 2 * (t - 1) ** 2 / 2 : t < 5 ? 4 + 4 * (t - 3) - (t - 3) ** 2 : 8, heading: 0 }), 5);
    expect(mean(log, 'pitch', 2, 3)).toBeGreaterThan(0.08);
    expect(mean(log, 'pitch', 4.3, 5)).toBeLessThan(mean(log, 'pitch', 2, 3) - 0.1);
  });

  it('banks a helicopter into a turn, and heels a boat out of it', () => {
    // Round to its left.
    const ring = (t: number): { x: number; z: number; heading: number } => ({ x: 1 - Math.cos(t * 1.5), z: Math.sin(t * 1.5), heading: t * 1.5 });
    expect(mean(sail('rotor', ring, 6), 'roll', 2, 6)).toBeLessThan(-0.05);
    expect(mean(sail('hull', ring, 8), 'roll', 2, 8)).toBeGreaterThan(0.05);
  });

  it('never turns anything upside down', () => {
    for (const kind of ['rotor', 'wing', 'hull', 'bag'] as const) for (const { pitch, roll } of sail(kind, (t) => ({ x: Math.sin(t * 5) * 0.8, z: Math.cos(t * 7) * 0.6, heading: t * 4 }), 8)) expect(Math.hypot(pitch, roll)).toBeLessThan(0.95);
  });
});
