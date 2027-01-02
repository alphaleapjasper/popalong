import { existsSync, readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { sentencesOf } from '../../src/core/sentences';
import { coverFile, filmFile, isNative, isNativeBook } from '../../src/data/files';
import { FILM_NOISES } from '../../src/data/noises';
import { scoreOn } from '../../src/film/hareCues';
import { files, PAGES, spreadOf, type Page } from '../../src/film/hareLayout';
import { actsOf, closeUp, PHOTO, seaFraming } from '../../src/film/seaLayout';

const HIGH = 2 * Math.tan((19 * Math.PI) / 180);
const NUMBERS = Object.keys(PAGES).map(Number) as Page[];
const folder = (page: Page): string => `public/films/hare-${page}/full`;
/** How large a film is, from the header of its first track. */
const sizeOf = (file: string): [width: number, height: number] => {
  const bytes = readFileSync(file);
  const at = bytes.indexOf('avc1', bytes.indexOf('stsd'));
  return [bytes.readUInt16BE(at + 28), bytes.readUInt16BE(at + 30)];
};

describe('The Tortoise and the Hare as photographs', () => {
  it('needs no graphics chip, and is fetched again by everybody who has the pop-up book', () => {
    const edition = (file: string): string => file.slice(file.indexOf('?v='));
    expect(isNativeBook('hare') && isNative('hare-1')).toBe(true);
    expect(edition(coverFile('cover-hare'))).not.toBe(edition(coverFile('cover-bus')));
    expect(edition(filmFile('hare-1', 'plate.webp'))).toBe(edition(coverFile('cover-hare')));
  });
});

describe.each(NUMBERS)('The Tortoise and the Hare page %i', (page) => {
  const { cast, extras = [], finale, gaze, middle, reach, scenery = [], told } = PAGES[page];
  const spread = spreadOf(page);

  it('has a film for everybody in the story, in both formats and in the size that the layout says', () => {
    expect(cast.map(({ id }) => id).sort()).toEqual(spread.puppets.map(({ id }) => id).sort());
    for (const file of files(page)) {
      expect(existsSync(`${folder(page)}/${file}`), file).toBe(true);
      if (file.endsWith('.mp4')) expect(existsSync(`${folder(page)}/${file.replace('.mp4', '.webm')}`), file).toBe(true);
    }
    for (const { name, box: [l, t, r, b] } of [...scenery, ...cast.flatMap((one) => [one.rest, ...actsOf(one)]), ...extras.flatMap(actsOf)]) {
      expect(sizeOf(`${folder(page)}/${name}.mp4`), name).toEqual([r - l, b - t]);
      expect(Math.min(l, t)).toBeGreaterThanOrEqual(0);
      expect(r).toBeLessThanOrEqual(PHOTO.width);
      expect(b).toBeLessThanOrEqual(PHOTO.height);
    }
  });

  it.each([[390, 844], [360, 740], [412, 915], [820, 1180], [1280, 720]])('shows everybody on a screen of %i × %i, whoever the camera looks at', (width, height) => {
    const frame = seaFraming(width / height, middle, reach);
    const pixel = height / HIGH;
    // In a big scene the camera has a way of its own, and nobody else can be touched meanwhile.
    for (const looked of cast.filter(({ call }) => !call.isScene)) {
      const { at: [x, y], zoom } = closeUp(looked, cast, gaze, frame.width < HIGH);
      for (const { id, hit: [l, t, r, b] } of cast) {
        // The place that is looked at stays where it is, all others move away from it.
        const across = pixel * (frame.left + (frame.width * (x + ((l + r) / 2 - x) * zoom)) / PHOTO.width) + width / 2;
        const down = height / 2 - pixel * (frame.top - (frame.height * (y + ((t + b) / 2 - y) * zoom)) / PHOTO.height);
        expect(across, `${id} while ${looked.id} is looked at`).toBeGreaterThan(8);
        expect(across, `${id} while ${looked.id} is looked at`).toBeLessThan(width - 8);
        expect(down, id).toBeGreaterThan(40);
        expect(down, id).toBeLessThan(height * 0.87);
      }
    }
  });

  it.each([[390, 844], [360, 800], [412, 915]])('cuts nobody off on a phone of %i × %i', (width, height) => {
    const { left, width: wide } = seaFraming(width / height, middle, reach);
    const pixel = height / HIGH;
    for (const { id, hit: [l, , r] } of cast) {
      // A finger's room around somebody small may be outside, and so may the tip of a tail.
      expect(pixel * (left + (wide * l) / PHOTO.width) + width / 2, id).toBeGreaterThan(-8);
      expect(pixel * (left + (wide * r) / PHOTO.width) + width / 2, id).toBeLessThan(width + 8);
    }
  });

  it('acts out words that are in the story, by those who are on the page', () => {
    const words = sentencesOf(spread.text).flatMap((sentence) => sentence.split(/\s+/));
    for (const [word, names] of Object.entries(told)) {
      expect(words[Number(word)]).toBeDefined();
      for (const name of names) expect(cast.some(({ id }) => id === name)).toBe(true);
    }
    // Everybody joins in at the end, one by one or in the one scene in which all of them are.
    const isScene = cast.some(({ id, call }) => call.isScene && finale.includes(id));
    expect([...finale].sort()).toEqual(isScene ? [finale[0]] : cast.map(({ id }) => id).sort());
  });

  it('fetches every sound that is made on it', () => {
    const made = new Set([...cast, ...extras].flatMap((one) => actsOf(one)).flatMap(({ name }) => scoreOn(page).soundsIn(name)));
    expect([...FILM_NOISES[`hare-${page}`]].sort()).toEqual([...made].sort());
  });
});
