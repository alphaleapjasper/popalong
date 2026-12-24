import { describe, expect, it } from 'vitest';
import { dressingFor, roleOf } from '../../src/data/bookcase';
import { findBook, LIBRARY } from '../../src/data/library';
import { BOOK_IDS } from '../../src/data/types';
import { PLACES } from '../../src/data/places';

describe('the library', () => {
  it('has three shelves of five books, each with five spreads', () => {
    expect(LIBRARY).toHaveLength(15);
    expect(LIBRARY.map((book) => book.id).sort()).toEqual([...BOOK_IDS].sort());
    for (const book of LIBRARY) expect(book.spreads).toHaveLength(5);
  });

  it('gives every spread at least three things to tap', () => {
    for (const book of LIBRARY)
      for (const spread of book.spreads) expect(spread.puppets.length).toBeGreaterThanOrEqual(3);
  });

  it('never repeats a puppet id within a spread', () => {
    for (const book of LIBRARY)
      for (const spread of book.spreads) {
        const ids = spread.puppets.map((p) => p.id);
        expect(new Set(ids).size).toBe(ids.length);
      }
  });

  it('keeps every puppet on the page', () => {
    for (const book of LIBRARY)
      for (const spread of book.spreads)
        for (const p of spread.puppets) {
          expect(Math.abs(p.x)).toBeLessThanOrEqual(0.8);
          // The scenery stands at the back, unless the page is out in a real place, where all of it is free.
          expect(p.z).toBeGreaterThanOrEqual(spread.scenery in PLACES ? -0.45 : 0);
          expect(p.z).toBeLessThanOrEqual(0.9);
        }
  });

  it('counts from one to five in the counting book', () => {
    const counts = findBook('sea')!.spreads.map((s) => s.puppets.filter((p) => p.counts).length);
    expect(counts).toEqual([1, 2, 3, 4, 5]);
  });

  it('gives Coco at least two colours to try on every page', () => {
    for (const spread of findBook('coco')!.spreads)
      expect(new Set(spread.puppets.flatMap((p) => p.colour ?? [])).size).toBeGreaterThanOrEqual(2);
  });

  it('keeps the words short enough for a toddler', () => {
    for (const book of LIBRARY)
      for (const spread of book.spreads) expect(spread.text.split(/\s+/).length).toBeLessThanOrEqual(13);
  });

  it('has a sound for everyone who lives on the bookcase', () => {
    const friends = [2, 3, 5].flatMap((columns) => dressingFor(columns).friends.map(({ art }) => art));
    expect(friends.filter((art) => !roleOf(art))).toEqual([]);
  });

  it('has a view for every shelf, whatever the shape of the screen', () => {
    for (const columns of [2, 3, 5]) expect(dressingFor(columns).views).toHaveLength(Math.ceil(LIBRARY.length / columns));
  });

  it('names at least one thing aloud on every page of the finding-out books', () => {
    for (const id of ['dino', 'fire', 'space', 'seed', 'feel'])
      for (const spread of findBook(id)!.spreads)
        expect(spread.puppets.some((p) => p.say)).toBe(true);
  });

  it('does not find books that are not there', () => {
    expect(findBook('nope')).toBeUndefined();
  });
});
