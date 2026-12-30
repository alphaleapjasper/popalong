import { existsSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bookFiles, libraryFiles } from '../../src/app/offline';
import { coverFile, filmFiles, filmOf, isNativeBook, modelFile, placeFile, placeFiles, setModels, surfaceFile } from '../../src/data/files';
import { findBook, LIBRARY } from '../../src/data/library';

describe('saving the books for offline reading', () => {
  it('lists only files that exist, so nothing in the books is missing', () => {
    expect(libraryFiles().filter((file) => !existsSync(`public/${file.split('?')[0]}`))).toEqual([]);
  });

  it.each(LIBRARY.map((book) => [book.title, book] as const))('keeps every voice, sound and model of %s', (_, book) => {
    const files = new Set(bookFiles(book));
    expect(files).toContain(`./audio/${book.music}.mp3`);
    for (const spread of book.spreads) {
      expect(files).toContain(`./audio/${spread.voice}.mp3`);
      if (isNativeBook(book.id)) {
        for (const clip of filmFiles(filmOf(spread)!)) expect(files).toContain(clip);
      } else {
        for (const prop of setModels(spread.scenery)) expect(files).toContain(modelFile(prop));
      }
      for (const puppet of spread.puppets) {
        expect(files).toContain(`./audio/${puppet.sound}.mp3`);
        if (puppet.say) expect(files).toContain(`./audio/${puppet.say}.mp3`);
        if (!isNativeBook(book.id)) expect(files).toContain(modelFile(puppet.art));
      }
    }
  });

  it('does not download obsolete farm models or backgrounds alongside the films', () => {
    const files = bookFiles(findBook('sun')!);
    expect(files).not.toContain(modelFile('sun-sleepy'));
    expect(files).not.toContain(placeFile('sun-1', 'place.webp'));
    expect(files).toContain('./audio/peck.mp3');
  });

  it('manages without narration, for a book nobody has recorded yet', () => {
    const { titleVoice: _title, ...book } = findBook('seed')!;
    const silent = { ...book, spreads: book.spreads.map(({ voice: _voice, ...spread }) => spread) };
    const files = bookFiles(silent);
    expect(files.some((file) => /undefined|title-seed|seed-1\.mp3/.test(file))).toBe(false);
    expect(files).toContain(modelFile('sunflower'));
  });

  it('includes the surfaces that everything is made of', () => {
    expect(bookFiles(findBook('coco')!)).toEqual(expect.arrayContaining(['fur', 'bark', 'cloth'].map((name) => surfaceFile(name))));
  });

  it('includes the real places round the pages, in the shape in which the screen is held', () => {
    expect(bookFiles(findBook('bus')!, 'full')).toEqual(expect.arrayContaining(placeFiles('bus-1', 'wide')));
    expect(bookFiles(findBook('bus')!, 'small')).toEqual(expect.arrayContaining(placeFiles('bus-1', 'tall')));
    expect(bookFiles(findBook('bus')!, 'small')).not.toContain(placeFile('bus-1', 'place.webp'));
  });

  it('has one picture of the light, whichever way up the screen is held', () => {
    expect(placeFile('bus-2-tall', 'around.hdr')).toBe(placeFile('bus-2', 'around.hdr'));
    expect(placeFile('bus-2-tall', 'place.webp')).not.toBe(placeFile('bus-2', 'place.webp'));
  });

  it('includes the cover', () => {
    expect(bookFiles(findBook('coco')!)).toContain(coverFile('cover-coco'));
  });

  it('does not drag the whole library along with one book', () => {
    expect(bookFiles(findBook('dino')!).length).toBeLessThan(libraryFiles().length / 3);
  });
});
