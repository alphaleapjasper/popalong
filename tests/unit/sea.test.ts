import { existsSync, readFileSync, statSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { bookFiles } from '../../src/app/offline';
import { bookcaseModels } from '../../src/data/bookcase';
import { seaBook } from '../../src/data/books/sea';
import { filmFiles, filmOf, isNative, isNativeBook, modelFile } from '../../src/data/files';
import { FILM_NOISES } from '../../src/data/noises';
import voices from '../../src/data/voice.json';
import { sentencesOf } from '../../src/core/sentences';
import { seaCues, soundsIn } from '../../src/film/seaCues';
import { actsOf, PHOTO, SEA, seaFiles, seaFraming, spreadAt, swimmerOf, TALL, whereabouts, type Depth } from '../../src/film/seaLayout';

const PAGES = [1, 2, 3, 4, 5] as const satisfies readonly Depth[];
const HIGH = 2 * Math.tan((19 * Math.PI) / 180);
const pathOf = (url: string): string => `public${new URL(url, 'file:///').pathname}`;

/** What a film says about its colours: the primaries, the brightness curve and the matrix. */
const coloursOf = (file: string): number[] => {
  const film = readFileSync(file);
  const at = film.indexOf('colrnclx');
  return at < 0 ? [] : [8, 10, 12].map((offset) => film.readUInt16BE(at + offset));
};

describe.each(PAGES)('One, Two, Splash! page %i', (page) => {
  const spread = spreadAt(page);
  const { cast, told, finale, scenery = [] } = SEA[page];

  it('has a film for everybody in the story, the same on phones and computers', () => {
    expect(cast.map(({ id }) => id).sort()).toEqual(spread.puppets.map(({ id }) => id).sort());
    expect(filmOf(spread)).toBe(`sea-${page}`);
    const full = filmFiles(`sea-${page}`, 'full').map(pathOf);
    expect(filmFiles(`sea-${page}`, 'small').map(pathOf)).toEqual(full);
    expect(full).toHaveLength(seaFiles(page).length);
    for (const file of full) {
      expect(existsSync(file), file).toBe(true);
      expect(statSync(file).size, file).toBeGreaterThan(1000);
      if (file.endsWith('.mp4')) expect(existsSync(file.replace('.mp4', '.webm')), `${file} for browsers without H.264`).toBe(true);
    }
  });

  it('shows films in the colours of the photograph around them, instead of letting browsers guess', () => {
    const films = filmFiles(`sea-${page}`, 'full').map(pathOf).filter((file) => file.endsWith('.mp4') && existsSync(file));
    // BT.709 colours with the brightness of sRGB, as in every photograph. Without a label, films are up to ten levels too bright.
    for (const film of films) expect(coloursOf(film), film).toEqual([1, 13, 1]);
  });

  it('leaves nobody standing still, and films everybody where they are', () => {
    for (const swimmer of cast) {
      const { hit, rest } = swimmer;
      for (const take of [...actsOf(swimmer), rest]) {
        const [l, t, r, b] = take.box;
        expect(l >= 0 && t >= 0 && r <= PHOTO.width && b <= PHOTO.height, take.name).toBe(true);
        const [x, y] = [(hit[0] + hit[2]) / 2, (hit[1] + hit[3]) / 2];
        // The fountain is above the whale, not around her.
        if (!take.beside) expect(x > l && x < r && y > t && y < b, take.name).toBe(true);
      }
    }
  });

  it('never films the whole page, which would have to be blown up and look like a film', () => {
    for (const { name, box: [l, t, r, b] } of [...cast.flatMap((one) => [one.rest, ...actsOf(one)]), ...scenery]) {
      expect(((r - l) * (b - t)) / (PHOTO.width * PHOTO.height), name).toBeLessThan(0.7);
    }
  });

  it('acts out words that are in the story, by animals that are on the page', () => {
    const words = sentencesOf(spread.text).flatMap((sentence) => sentence.split(/\s+/));
    expect((voices as Record<string, unknown[]>)[spread.voice!]).toHaveLength(words.length);
    for (const [word, names] of Object.entries(told)) {
      expect(Number(word)).toBeLessThan(words.length);
      for (const id of names) expect(swimmerOf(page, id), id).toBeDefined();
    }
    for (const id of finale) expect(swimmerOf(page, id), id).toBeDefined();
  });

  it('fetches every sound that is made on it', () => {
    const calls = spread.puppets.map(({ sound }) => sound);
    const names = [...new Set(cast.flatMap(actsOf).map(({ name }) => name))];
    const made = names.flatMap(soundsIn);
    expect([...new Set([...calls, ...made])].sort()).toEqual([...FILM_NOISES[`sea-${page}`]].sort());
    for (const name of names) {
      const cues = seaCues(() => undefined, name);
      expect(cues.length, name).toBeGreaterThan(0);
      expect(cues.map(({ at }) => at), name).toEqual(cues.map(({ at }) => at).sort((a, b) => a - b));
    }
  });

  it.each([[320, 568], [390, 844], [412, 915], [360, 840], [768, 1024], [1024, 768], [844, 390], [1280, 720], [1440, 900], [2560, 1080]] as const)('fills a screen of %i by %i, with everybody in reach of a small finger', (width, height) => {
    const { left, top, width: wide, height: high } = seaFraming(width / height);
    const pixel = height / HIGH;
    const tall = (wide * TALL.height) / TALL.width;
    const middle = top - high / 2;
    expect(middle + tall / 2, 'sky').toBeGreaterThan(HIGH / 2);
    expect(middle - tall / 2, 'sea floor').toBeLessThan(-HIGH / 2);
    for (const { id, hit: [l, t, r, b] } of cast) {
      const x = width / 2 + pixel * (left + (wide * (l + r)) / 2 / PHOTO.width);
      const y = height / 2 - pixel * (top - (high * (t + b)) / 2 / PHOTO.height);
      expect(x, id).toBeGreaterThan(22);
      expect(x, id).toBeLessThan(width - 22);
      expect(y, id).toBeGreaterThan(45);
      expect(y, id).toBeLessThan(height * 0.87);
      expect(Math.min((r - l) / PHOTO.width * wide, (b - t) / PHOTO.height * high) * pixel, id).toBeGreaterThan(30);
    }
  });
});

describe('the sea book', () => {
  it('counts one to five, and nobody can be mistaken for somebody else', () => {
    for (const page of PAGES) {
      expect(seaBook.spreads[page - 1]!.puppets.filter(({ counts }) => counts)).toHaveLength(page);
      const { cast } = SEA[page];
      for (const [i, a] of cast.entries()) for (const b of cast.slice(i + 1)) {
        const across = Math.min(a.hit[2], b.hit[2]) - Math.max(a.hit[0], b.hit[0]);
        const down = Math.min(a.hit[3], b.hit[3]) - Math.max(a.hit[1], b.hit[1]);
        expect(across > 0 && down > 0, `${a.id} and ${b.id}`).toBe(false);
      }
    }
  });

  it('follows a fish into the air', () => {
    const fish = SEA[5].cast[2]!;
    expect(whereabouts(fish)).toEqual(fish.hit);
    expect(whereabouts(fish, true)[1]).toBeLessThan(fish.hit[1]);
    expect(whereabouts(SEA[1].cast[0]!, true)).toEqual(SEA[1].cast[0]!.hit);
  });

  it('lets the sun into the water, wherever there is water to be in', () => {
    for (const page of PAGES) {
      const { sun, surface } = SEA[page];
      expect(!!sun, `page ${page}`).toBe(surface < 1);
      if (sun) for (const share of [sun.shafts, sun.nets, sun.floor, sun.from, ...sun.tint]) expect(share >= 0 && share <= 1, `page ${page}`).toBe(true);
    }
  });

  it('needs no models and no graphics chip', () => {
    expect(isNativeBook('sea')).toBe(true);
    expect(isNative('sea-3') && isNative('sun-1')).toBe(true);
    expect(isNative('space-1') || isNative(null)).toBe(false);
    const files = bookFiles(seaBook);
    const onTheBookcase = bookcaseModels();
    for (const { art } of seaBook.spreads.flatMap(({ puppets }) => puppets)) if (!onTheBookcase.includes(art)) expect(files).not.toContain(modelFile(art));
    expect(files.some((file) => file.startsWith('./places/'))).toBe(false);
  });
});
