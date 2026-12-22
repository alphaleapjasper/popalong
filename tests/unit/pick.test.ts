import { describe, expect, it } from 'vitest';
import { pickTarget, type PickTarget } from '../../src/core/pick';

const target = (id: string, left: number, depth: number, solid = true): PickTarget => ({
  id,
  bounds: { left, top: 100, right: left + 100, bottom: 200 },
  depth,
  isSolid: () => solid,
});

describe('tapping puppets with small fingers', () => {
  it('returns nothing when the tap is far from everything', () => {
    expect(pickTarget({ x: 900, y: 900 }, [target('cow', 0, 5)], 30)).toBeNull();
  });

  it('prefers the puppet standing in front', () => {
    const hit = pickTarget({ x: 60, y: 150 }, [target('back', 0, 9), target('front', 20, 4)], 30);
    expect(hit).toBe('front');
  });

  it('looks through the empty corners of a cut-out to the one behind', () => {
    const hit = pickTarget({ x: 60, y: 150 }, [target('back', 0, 9), target('front', 20, 4, false)], 30);
    expect(hit).toBe('back');
  });

  it('forgives a tap that lands just outside', () => {
    expect(pickTarget({ x: 120, y: 150 }, [target('cow', 0, 5)], 30)).toBe('cow');
  });

  it('gives a near miss to the closest puppet', () => {
    const hit = pickTarget({ x: 112, y: 150 }, [target('left', 0, 5), target('right', 130, 5)], 30);
    expect(hit).toBe('left');
  });

  it('counts a tap on the empty corner of a lone puppet', () => {
    expect(pickTarget({ x: 5, y: 105 }, [target('cow', 0, 5, false)], 30)).toBe('cow');
  });
});
