import { existsSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bookFiles, libraryFiles } from '../../src/app/offline';
import { findBook, LIBRARY } from '../../src/data/library';

describe('saving the books for offline reading', () => {
  it('lists only files that exist, so nothing in the books is missing', () => {
    expect(libraryFiles().filter((file) => !existsSync(`public/${file}`))).toEqual([]);
  });

  it.each(LIBRARY.map((book) => [book.title, book] as const))('keeps every voice, sound and scene of %s', (_, book) => {
    const files = new Set(bookFiles(book));
    expect(files).toContain(`./audio/${book.music}.mp3`);
    for (const spread of book.spreads) {
      expect(files).toContain(`./audio/${spread.voice}.mp3`);
      expect(files).toContain(`./art/scene-${spread.scenery}-back.webp`);
      for (const puppet of spread.puppets) {
        expect(files).toContain(`./audio/${puppet.sound}.mp3`);
        if (puppet.say) expect(files).toContain(`./audio/${puppet.say}.mp3`);
        for (const pose of ['a', 'b']) expect(files).toContain(`./art/${puppet.art}-${pose}.webp`);
      }
    }
  });

  it('manages without narration, for a book nobody has recorded yet', () => {
    const { titleVoice: _title, ...book } = findBook('seed')!;
    const silent = { ...book, spreads: book.spreads.map(({ voice: _voice, ...spread }) => spread) };
    const files = bookFiles(silent);
    expect(files.some((file) => /undefined|title-seed|seed-1\.mp3/.test(file))).toBe(false);
    expect(files).toContain('./art/scene-seed-1-back.webp');
  });

  it('includes every colour Coco can turn', () => {
    const files = bookFiles(findBook('coco')!);
    for (const colour of ['red', 'blue', 'green']) expect(files).toContain(`./art/coco-${colour}-a.webp`);
  });

  it('does not drag the whole library along with one book', () => {
    expect(bookFiles(findBook('dino')!).length).toBeLessThan(libraryFiles().length / 4);
  });
});
