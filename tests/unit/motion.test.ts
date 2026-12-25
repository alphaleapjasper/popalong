import { describe, expect, it } from 'vitest';
import { BONES, clipOf, going, isDown, mirroredAt, moveAt, turnAt, type ClipName, type Turn4 } from '../../src/core/motion';

const WAYS: readonly ClipName[] = ['stroll', 'walk', 'jog', 'run'];
const GESTURES: readonly ClipName[] = ['stand', 'fret', 'wave', 'cheer', 'clap', 'shrug', 'laugh', 'tell'];
const blank = (): Turn4 => [0, 0, 0, 1];
/** Degrees between two turns. */
const apart = (a: Turn4, b: Turn4): number => (2 * Math.acos(Math.min(1, Math.abs(a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]))) * 180) / Math.PI;

describe('recorded motions', () => {
  it('has a turn for every bone in every picture', () => {
    for (const name of [...WAYS, ...GESTURES]) {
      const clip = clipOf(name);
      expect(clip.turns).toHaveLength(clip.count * BONES.length * 3);
      expect(clip.moves).toHaveLength(clip.count * 3);
    }
  });

  it('goes round without a jump, and never jerks', () => {
    for (const name of [...WAYS, ...GESTURES]) {
      const clip = clipOf(name);
      const steps = WAYS.includes(name) ? clip.count + 1 : clip.count - 1;
      for (let bone = 0; bone < BONES.length; bone += 1)
        for (let i = 0; i < steps; i += 1) expect(apart(turnAt(clip, bone, i / clip.count, blank()), turnAt(clip, bone, (i + 1) / clip.count, blank()))).toBeLessThan(50);
    }
  });

  it('goes further the more they hurry, and changes smoothly from one way to the next', () => {
    let last = 0;
    for (let pace = 0.3; pace < 5; pace += 0.1) {
      const { far, mix } = going(pace);
      expect(mix).toBeGreaterThanOrEqual(0);
      expect(mix).toBeLessThanOrEqual(1);
      expect(far).toBeGreaterThan(last - 0.35);
      last = far;
    }
    expect(going(4).far).toBeGreaterThan(going(1).far * 1.5);
  });

  it('starts every round as the left foot comes down', () => {
    for (const name of WAYS) {
      const clip = clipOf(name);
      expect(isDown(clip, 0, 'L')).toBe(true);
      expect(isDown(clip, -0.5 / clip.count, 'L')).toBe(false);
      expect(isDown(clip, 0.55, 'R')).toBe(true);
    }
  });

  it('has a foot on the ground in every moment of a walk, but not of a run', () => {
    const inAir = (name: ClipName): boolean => Array.from({ length: 60 }, (_, i) => i / 60).some((at) => !isDown(clipOf(name), at, 'L') && !isDown(clipOf(name), at, 'R'));
    expect(inAir('stroll')).toBe(false);
    expect(inAir('walk')).toBe(false);
    expect(inAir('run')).toBe(true);
  });

  it('stays about where it is', () => {
    for (const name of [...WAYS, ...GESTURES]) for (let i = 0; i <= 20; i += 1) for (const q of moveAt(clipOf(name), i / 20)) expect(Math.abs(q)).toBeLessThan(0.45);
  });

  it('waves with the other hand in a mirror', () => {
    const wave = clipOf('wave');
    const [left, right] = [BONES.indexOf('armL'), BONES.indexOf('armR')];
    const [a, b] = [turnAt(wave, right, 0.4, blank()), mirroredAt(wave, left, 0.4, blank())];
    expect(b[0]).toBeCloseTo(a[0]);
    expect(b[1]).toBeCloseTo(-a[1]);
    expect(b[2]).toBeCloseTo(-a[2]);
  });
});
