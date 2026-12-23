import { existsSync, statSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { libraryFiles } from '../../src/app/offline';
import { coverFile, fileSizeFor, modelFile, setModels, spreadModels } from '../../src/data/files';
import { LIBRARY } from '../../src/data/library';

const weigh = (files: readonly string[]): number => files.filter((f) => /\.(glb|webp)$/.test(f)).reduce((sum, file) => sum + statSync(`public/${file}`).size, 0);

describe('choosing files for the screen', () => {
  it.each([
    ['an upright phone', 390, 844, 'small'],
    ['a phone on its side', 932, 430, 'small'],
    ['a small tablet', 744, 1133, 'full'],
    ['a laptop', 1280, 800, 'full'],
    ['a browser that will not say', 0, 0, 'full'],
  ])('gives %s the right size', (_, width, height, size) => {
    expect(fileSizeFor({ width, height })).toBe(size);
  });

  it('has a small copy of every model and cover a phone needs', () => {
    expect(libraryFiles('small').filter((file) => !existsSync(`public/${file}`))).toEqual([]);
  });

  it('nearly halves the download for phones', () => {
    expect(weigh(libraryFiles('small'))).toBeLessThan(weigh(libraryFiles('full')) * 0.6);
  });

  it('keeps small copies in a folder of their own', () => {
    expect(modelFile('cow', 'small')).toBe('./models/small/cow.glb');
    expect(modelFile('cow', 'full')).toBe('./models/cow.glb');
    expect(coverFile('cover-sun', 'small')).toBe('./covers/small/cover-sun.webp');
  });
});

describe('knowing what a page needs', () => {
  it('lists the scenery and everyone on it, once each', () => {
    for (const { spreads } of LIBRARY)
      for (const spread of spreads) {
        const models = spreadModels(spread);
        expect(models).toEqual(expect.arrayContaining(setModels(spread.scenery)));
        expect(models).toEqual(expect.arrayContaining(spread.puppets.map((p) => p.art)));
        expect(new Set(models).size).toBe(models.length);
      }
  });

  it('complains about scenery nobody has designed', () => {
    expect(() => setModels('nowhere')).toThrow('nowhere');
  });

  it('never asks for so much that one page would take an age to arrive', () => {
    for (const { spreads } of LIBRARY)
      for (const spread of spreads) {
        const bytes = weigh(spreadModels(spread).map((name) => modelFile(name, 'small')));
        expect(bytes, spread.scenery).toBeLessThan(1_300_000);
      }
  });
});
