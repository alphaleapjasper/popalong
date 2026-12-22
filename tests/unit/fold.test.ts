import { describe, expect, it } from 'vitest';
import { dot, length, pageDirection, pageNormal, solveVFold, standLean } from '../../src/core/fold';

const RIGHT_FLAT = 0;
const LEFT_FLAT = Math.PI;
const PHI = (78 * Math.PI) / 180;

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

describe('V-fold scenery', () => {
  it('stands exactly upright when the book is fully open', () => {
    const { crease } = solveVFold(LEFT_FLAT, RIGHT_FLAT, PHI);
    expect(crease.x).toBeCloseTo(0);
    expect(crease.y).toBeCloseTo(1);
    expect(crease.z).toBeCloseTo(0);
  });

  it('lies inside the closed book, folded towards the reader', () => {
    const { crease } = solveVFold(0.0001, 0, PHI);
    expect(Math.abs(crease.y)).toBeLessThan(0.001);
    expect(crease.z).toBeGreaterThan(0.9);
  });

  it('keeps both panels rigid at every angle of the turn', () => {
    for (let left = 0; left <= Math.PI; left += Math.PI / 24) {
      for (let right = 0; right <= left; right += Math.PI / 24) {
        const { crease, leftBase, rightBase } = solveVFold(left, right, PHI);
        expect(length(crease)).toBeCloseTo(1, 10);
        expect(length(leftBase)).toBeCloseTo(1, 10);
        expect(length(rightBase)).toBeCloseTo(1, 10);
        // Square corners at the crease mean the paper never has to stretch.
        expect(dot(crease, leftBase)).toBeCloseTo(0, 10);
        expect(dot(crease, rightBase)).toBeCloseTo(0, 10);
      }
    }
  });

  it('keeps each panel glued to its own page', () => {
    const left = 2.1;
    const right = 0.4;
    const { leftBase, rightBase } = solveVFold(left, right, PHI);
    expect(dot(leftBase, pageNormal(left, 'left'))).toBeCloseTo(0, 10);
    expect(dot(rightBase, pageNormal(right, 'right'))).toBeCloseTo(0, 10);
  });
});

describe('standing puppets', () => {
  it('is upright on an open page and flat on a closed one', () => {
    expect(standLean(Math.PI, PHI)).toBeCloseTo(0);
    expect(standLean(0, PHI)).toBeCloseTo(PHI);
  });

  it('only ever rises as the page opens', () => {
    let previous = Infinity;
    for (let open = 0; open <= Math.PI; open += 0.05) {
      const lean = standLean(open, PHI);
      expect(lean).toBeLessThanOrEqual(previous);
      previous = lean;
    }
  });
});
