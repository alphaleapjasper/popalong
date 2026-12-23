import { existsSync, statSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { libraryFiles } from '../../src/app/offline';
import { findBook, LIBRARY } from '../../src/data/library';
import { pictureFile, pictureSizeFor, spreadArt } from '../../src/data/pictures';

const weigh = (files: readonly string[]): number =>
  files.filter((f) => f.endsWith('.webp')).reduce((sum, file) => sum + statSync(`public/${file}`).size, 0);

describe('choosing pictures for the screen', () => {
  it.each([
    ['an upright phone', 390, 844, 'small'],
    ['a phone on its side', 932, 430, 'small'],
    ['a small tablet', 744, 1133, 'full'],
    ['a laptop', 1280, 800, 'full'],
    ['a browser that will not say', 0, 0, 'full'],
  ])('gives %s the right size', (_, width, height, size) => {
    expect(pictureSizeFor({ width, height })).toBe(size);
  });

  it('has a small copy of every picture a phone needs', () => {
    expect(libraryFiles('small').filter((file) => !existsSync(`public/${file}`))).toEqual([]);
  });

  it('about halves the download for phones', () => {
    expect(weigh(libraryFiles('small'))).toBeLessThan(weigh(libraryFiles('full')) * 0.55);
  });

  it('shares pictures that are already small', () => {
    expect(pictureFile('view-wind-1', 'small')).toBe('./art/view-wind-1.webp');
    expect(pictureFile('cover-sun', 'small')).toBe('./art/small/cover-sun.webp');
    expect(pictureFile('cover-sun', 'full')).toBe('./art/cover-sun.webp');
  });
});

describe('knowing what a page needs', () => {
  it('lists the scenery and both poses of everyone on it', () => {
    for (const book of LIBRARY)
      for (const spread of book.spreads) {
        const art = spreadArt(spread);
        expect(art).toEqual(expect.arrayContaining([`scene-${spread.scenery}-back`, `scene-${spread.scenery}-mid`]));
        for (const { art: name } of spread.puppets) expect(art).toEqual(expect.arrayContaining([`${name}-a`, `${name}-b`]));
        expect(new Set(art).size).toBe(art.length);
      }
  });

  it('includes the colours Coco changes into on that page, and no others', () => {
    const page = findBook('coco')!.spreads.find((s) => s.puppets.some((p) => p.colour === 'red'))!;
    const colours = page.puppets.flatMap((p) => (p.colour && p.colour !== 'rainbow' ? [p.colour] : []));
    const looks = spreadArt(page).filter((name) => /^coco-.+-a$/.test(name));
    expect(looks.sort()).toEqual(colours.map((c) => `coco-${c}-a`).sort());
  });
});
