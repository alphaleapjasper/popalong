import { describe, expect, it } from 'vitest';
import { bookFormat } from '../../src/core/layout';
import { bookcaseModels, PEEKERS } from '../../src/data/bookcase';
import { setModels } from '../../src/data/files';
import { LIBRARY } from '../../src/data/library';
import { SETS } from '../../src/data/sets';
import { factsOf, fitToy, hasModel } from '../../src/data/toys';

const puppets = LIBRARY.flatMap((book) => book.spreads.flatMap((spread) => spread.puppets));

describe('the toys', () => {
  it('has a model for everybody in every book', () => {
    expect([...new Set(puppets.map((p) => p.art))].filter((art) => !hasModel(art))).toEqual([]);
  });

  it('gives everybody bones, so that they can move', () => {
    expect([...new Set(puppets.map((p) => p.art))].filter((art) => factsOf(art).kind !== 'toy')).toEqual([]);
    expect(Object.values(PEEKERS).filter((art) => factsOf(art).kind !== 'toy')).toEqual([]);
  });

  it('has a model for everything on the scenery and the bookcase', () => {
    const wanted = [...Object.keys(SETS).flatMap(setModels), ...bookcaseModels()];
    expect([...new Set(wanted)].filter((name) => !hasModel(name))).toEqual([]);
  });

  it('keeps models light enough for a tablet', () => {
    for (const art of new Set(puppets.map((p) => p.art))) expect(factsOf(art).triangles, art).toBeLessThan(64_000);
  });

  it('says so when there is no such model', () => {
    expect(() => factsOf('unicorn')).toThrow('unicorn');
  });
});

describe('making a toy the right size', () => {
  it('stands as tall as the story asks', () => {
    const { height } = fitToy('horse', 1.75);
    expect(height).toBeCloseTo(1.75);
  });

  it('never lets anyone sprawl across the page', () => {
    // Real animals on all fours may be longer than they are tall, but never longer than one page of the two.
    for (const { art, h } of puppets.filter(({ art }) => !factsOf(art).vast)) expect(fitToy(art, h).width, art).toBeLessThanOrEqual((factsOf(art).long ? 3 : h * 1.5) + 0.001);
  });

  it('lets only the one big whale be longer, and even that fits on the book of an upright phone', () => {
    const vast = puppets.filter(({ art }) => factsOf(art).vast);
    expect([...new Set(vast.map(({ art }) => art))]).toEqual(['whale']);
    const { pageWidth, puppetScale } = bookFormat(0.46);
    for (const { art, h } of vast) expect(fitToy(art, h * puppetScale).width, art).toBeLessThan(pageWidth * 2 * 0.9);
  });

  it('puts feet on the ground, and leaves moles in it', () => {
    expect(fitToy('starfish', 2).foot).toBeLessThan(0);
    expect(fitToy('mole', 1).foot).toBeCloseTo(0);
  });

  it('knows who grows when tapped', () => {
    expect(fitToy('sunflower-bud', 1).stretch).toBeGreaterThan(1.3);
    expect(fitToy('cow', 1).stretch).toBeLessThan(1.2);
  });
});
