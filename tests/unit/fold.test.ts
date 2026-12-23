import { describe, expect, it } from 'vitest';
import { dot, pageBend, pageDirection, pageNormal, room } from '../../src/core/fold';

const RIGHT_FLAT = 0;
const LEFT_FLAT = Math.PI;

describe('page frames', () => {
  it('lays the right page to the right and the left page to the left', () => {
    expect(pageDirection(RIGHT_FLAT).x).toBeCloseTo(1);
    expect(pageDirection(LEFT_FLAT).x).toBeCloseTo(-1);
  });

  it('faces both flat pages upwards', () => {
    expect(pageNormal(RIGHT_FLAT, 'right').y).toBeCloseTo(1);
    expect(pageNormal(LEFT_FLAT, 'left').y).toBeCloseTo(1);
  });

  it('makes the pages face each other when the book is nearly shut', () => {
    const right = pageNormal(RIGHT_FLAT, 'right');
    const left = pageNormal(0.001, 'left');
    expect(dot(right, left)).toBeCloseTo(-1, 3);
  });
});

describe('a page being turned', () => {
  it('lies flat at both ends of the turn, however fast it lands', () => {
    for (const speed of [-20, 0, 20]) {
      expect(pageBend(RIGHT_FLAT, speed)).toBeCloseTo(0);
      expect(pageBend(LEFT_FLAT, speed)).toBeCloseTo(0);
    }
  });

  it('trails behind the way it is going', () => {
    expect(pageBend(Math.PI / 2, 5)).toBeGreaterThan(0.2);
    expect(pageBend(Math.PI / 2, -5)).toBeLessThan(-0.2);
  });

  it('never folds over on itself', () => {
    for (let angle = 0; angle <= Math.PI; angle += 0.05)
      for (const speed of [-50, -3, 0, 3, 50]) expect(Math.abs(pageBend(angle, speed))).toBeLessThan(1);
  });
});

describe('room for the scenery', () => {
  it('is all there when the book is open, and none at all when it is shut', () => {
    expect(room(Math.PI)).toBe(1);
    expect(room(0)).toBe(0);
  });

  it('puts everything away before the pages are close enough to touch it', () => {
    expect(room(Math.PI * 0.3)).toBe(0);
  });

  it('only ever grows as the page opens', () => {
    let before = -1;
    for (let opening = 0; opening <= Math.PI; opening += 0.05) {
      expect(room(opening)).toBeGreaterThanOrEqual(before);
      before = room(opening);
    }
  });
});
