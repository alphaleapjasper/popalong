import { describe, expect, it } from 'vitest';
import { bookFormat } from '../../src/core/layout';
import { makeTerrain } from '../../src/core/terrain';
import { LIBRARY } from '../../src/data/library';
import { SETS } from '../../src/data/sets';

const spreads = LIBRARY.flatMap((book) => book.spreads);

describe('the scenery', () => {
  it('has a design of its own for every page', () => {
    expect(spreads.filter(({ scenery }) => !SETS[scenery]).map((s) => s.scenery)).toEqual([]);
    expect(Object.keys(SETS).sort()).toEqual(spreads.map((s) => s.scenery).sort());
  });

  it('keeps every prop on the book', () => {
    for (const [name, { props }] of Object.entries(SETS))
      for (const { prop, at } of props) {
        expect(Math.abs(at[0]), `${prop} in ${name}`).toBeLessThanOrEqual(1);
        expect(Math.abs(at[1]), `${prop} in ${name}`).toBeLessThanOrEqual(1);
      }
  });

  it('stands big things at the back, where they hide nobody', () => {
    const big = new Set(['barn', 'viaduct', 'bed', 'tree-oak', 'fire-station', 'shipwreck', 'greenhouse', 'bookshelf', 'tree-jungle', 'garage']);
    for (const [name, { props }] of Object.entries(SETS))
      for (const { prop, at } of props) if (big.has(prop)) expect(at[1], `${prop} in ${name}`).toBeLessThan(-0.45);
  });
});

describe.each(['wide', 'tall'] as const)('the land on a %s book', (shape) => {
  const format = bookFormat(shape === 'wide' ? 1.6 : 0.5);

  it('is level enough for everybody to stand up straight', () => {
    for (const spread of spreads) {
      const terrain = makeTerrain(SETS[spread.scenery]?.land ?? {}, format);
      for (const { x, z, id } of spread.puppets) {
        const at = [x * (format.pageWidth - 0.22), -format.pageDepth * 0.2 + 0.1 + z * 2] as const;
        const here = terrain.height(...at);
        expect(here, `${id} in ${spread.scenery}`).toBeGreaterThanOrEqual(0);
        expect(here, `${id} in ${spread.scenery}`).toBeLessThan(0.16);
      }
    }
  });

  it('meets the paper at its edges', () => {
    const { height, halfWidth, halfDepth } = makeTerrain({}, format);
    expect(height(halfWidth, 0)).toBeLessThan(0.02);
    expect(height(0.5, halfDepth)).toBeLessThan(0.02);
  });

  it('dips where there is water', () => {
    const { height, wetness } = makeTerrain({ ponds: [{ at: [0.3, 0.2], size: [0.5, 0.4] }], brook: { points: [[-0.9, 0.5], [-0.2, 0.5]], width: 0.4 } }, format);
    const [x, z] = [0.3 * format.pageWidth, (0.2 * format.pageDepth) / 2];
    expect(wetness(x, z)).toBe(1);
    expect(wetness(-0.5 * format.pageWidth, (0.5 * format.pageDepth) / 2)).toBe(1);
    expect(wetness(0, 0)).toBe(0);
    expect(height(x, z)).toBeLessThan(height(x, z - 0.9));
  });
});
