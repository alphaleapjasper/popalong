import { describe, expect, it } from 'vitest';
import { weightiest } from '../../src/film/Breeze';

describe('the wind in a photograph', () => {
  it('stands still around the films that are seen, the largest first', () => {
    const covers = [{ box: [0, 0, 10, 10], solid: 1 }, { box: [0, 0, 100, 100], solid: 0.4 }, { box: [0, 0, 500, 500], solid: 0 }] as const;
    expect(weightiest(covers).map(({ solid }) => solid)).toEqual([0.4, 1]);
    expect(weightiest(Array.from({ length: 12 }, () => covers[0]))).toHaveLength(8);
  });
});
