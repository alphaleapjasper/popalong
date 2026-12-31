import { existsSync, readFileSync, statSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { scoreOn } from '../../src/film/cocoCues';
import { GARDEN, gardenFiles, spreadOf, type Garden } from '../../src/film/cocoLayout';
import { actsOf, closeUp, PHOTO, seaFraming } from '../../src/film/seaLayout';
import { bookFiles } from '../../src/app/offline';
import { bookcaseModels } from '../../src/data/bookcase';
import { cocoBook } from '../../src/data/books/coco';
import { coverFile, filmFile, isNative, isNativeBook, modelFile } from '../../src/data/files';
import { FILM_NOISES } from '../../src/data/noises';
import { sentencesOf } from '../../src/core/sentences';

const HIGH = 2 * Math.tan((19 * Math.PI) / 180);
const PAGES = Object.keys(GARDEN).map(Number) as Garden[];
const folder = (page: Garden): string => `public/films/coco-${page}/full`;
/** How large a film is, from the header of its first track. */
const sizeOf = (file: string): [width: number, height: number] => {
  const bytes = readFileSync(file);
  const at = bytes.indexOf('avc1', bytes.indexOf('stsd'));
  return [bytes.readUInt16BE(at + 28), bytes.readUInt16BE(at + 30)];
};

describe('What Colour Is Coco?', () => {
  it('needs no models and no graphics chip', () => {
    expect(PAGES).toHaveLength(cocoBook.spreads.length);
    expect(isNativeBook('coco') && isNative('coco-5')).toBe(true);
    const files = bookFiles(cocoBook);
    // Some of them sit on the bookcase as well.
    const onTheBookcase = bookcaseModels();
    for (const { art } of cocoBook.spreads.flatMap(({ puppets }) => puppets)) if (!onTheBookcase.includes(art)) expect(files).not.toContain(modelFile(art));
  });

  it('is fetched again by everybody who has the pop-up book', () => {
    const edition = (file: string): string => file.slice(file.indexOf('?v='));
    expect(edition(coverFile('cover-coco'))).not.toBe(edition(coverFile('cover-bus')));
    expect(edition(filmFile('coco-1', 'plate.webp'))).toBe(edition(coverFile('cover-coco')));
  });
});

describe.each(PAGES)('What Colour Is Coco? page %i', (page) => {
  const { cast, coco, finale, gaze, middle, told } = GARDEN[page];
  const spread = spreadOf(page);

  it('has a film for everybody in the story, in both formats', () => {
    expect(cast.map(({ id }) => id)).toEqual(spread.puppets.map(({ id }) => id));
    for (const file of gardenFiles(page)) {
      expect(existsSync(`${folder(page)}/${file}`), file).toBe(true);
      if (file.endsWith('.mp4')) expect(existsSync(`${folder(page)}/${file.replace('.mp4', '.webm')}`), file).toBe(true);
    }
  });

  it('knows a coat for every colour that can be asked for, and they weigh next to nothing', () => {
    const asked = spread.puppets.flatMap(({ id, colour }) => (colour ? [[id, colour]] : []));
    expect(Object.entries(coco.colours)).toEqual(asked);
    for (const [, colour] of asked) expect(statSync(`${folder(page)}/tint-${colour}.webp`).size).toBeLessThan(12_000);
  });

  it('can only colour Coco in films that say where the skin has gone', () => {
    for (const { id, rest, ...swimmer } of cast) {
      for (const take of [rest, ...actsOf({ id, rest, ...swimmer })]) {
        expect(take.far === undefined, take.name).toBe(id !== 'coco');
        const [l, t, r, b] = take.box;
        // The picture above, and the places below it.
        expect(sizeOf(`${folder(page)}/${take.name}.mp4`), take.name).toEqual([r - l, (b - t) * (take.far === undefined ? 1 : 2)]);
      }
    }
  });

  it('shows nobody else with a piece of Coco, which would stay pale', () => {
    const left = Math.min(coco.body.nose, coco.body.tail);
    const right = Math.max(coco.body.nose, coco.body.tail);
    for (const { id, rest, call } of cast) {
      if (id === 'coco') continue;
      for (const { box: [l, , r] } of [rest, call]) expect(r <= left || l >= right || page !== 1, id).toBe(true);
    }
  });

  it.each([[390, 844], [360, 740], [412, 915], [820, 1180], [1280, 720]])('shows everybody on a screen of %i × %i, whoever the camera looks at', (width, height) => {
    const frame = seaFraming(width / height, middle);
    const pixel = height / HIGH;
    for (const looked of cast) {
      const { at: [x, y], zoom } = closeUp(looked, cast, gaze, frame.width < HIGH);
      for (const { id, hit: [l, t, r, b] } of cast) {
        // The place that is looked at stays where it is, all others move away from it.
        const across = pixel * (frame.left + (frame.width * (x + ((l + r) / 2 - x) * zoom)) / PHOTO.width) + width / 2;
        const down = height / 2 - pixel * (frame.top - (frame.height * (y + ((t + b) / 2 - y) * zoom)) / PHOTO.height);
        expect(across, `${id} while ${looked.id} is looked at`).toBeGreaterThan(22);
        expect(across, `${id} while ${looked.id} is looked at`).toBeLessThan(width - 22);
        expect(down, id).toBeGreaterThan(45);
        expect(down, id).toBeLessThan(height * 0.87);
      }
    }
  });

  it.each([[390, 844], [820, 1180], [1280, 720], [2560, 900]])('never shows where the photograph ends on a screen of %i × %i', (width, height) => {
    const { left, width: wide } = seaFraming(width / height, middle);
    const half = Math.min((HIGH * width) / height, wide) / 2;
    expect(left).toBeLessThanOrEqual(-half + 1e-9);
    expect(left + wide).toBeGreaterThanOrEqual(half - 1e-9);
  });

  it('keeps the whole of Coco in the photograph', () => {
    const [l, t, r, b] = coco.box;
    expect(Math.min(l, t)).toBeGreaterThanOrEqual(0);
    expect(r).toBeLessThanOrEqual(PHOTO.width);
    expect(b).toBeLessThanOrEqual(PHOTO.height);
    for (const x of [coco.body.nose, coco.body.tail]) expect(x > l && x < r).toBe(true);
  });

  it('acts out words that are in the story, by animals that are on the page', () => {
    const words = sentencesOf(spread.text).flatMap((sentence) => sentence.split(/\s+/));
    for (const [word, names] of Object.entries(told)) {
      expect(words[Number(word)]).toBeDefined();
      for (const name of names) expect(cast.some(({ id }) => id === name)).toBe(true);
    }
    for (const name of finale) expect(cast.some(({ id }) => id === name)).toBe(true);
  });

  it('lets Coco change along with the story, in the order in which the colours are read', () => {
    const words = sentencesOf(spread.text).flatMap((sentence) => sentence.split(/\s+/)).map((word) => word.toLowerCase().replace(/\W/g, ''));
    const colourOf = (id: string) => coco.colours[id];
    const read = words.filter((word) => Object.values(coco.colours).some((colour) => colour === word));
    const worn = Object.entries(told).sort(([a], [b]) => Number(a) - Number(b)).flatMap(([, names]) => names).map(colourOf).filter(Boolean);
    expect(worn).toEqual(read);
  });

  it('fetches every sound that is made on it', () => {
    const made = new Set(cast.flatMap((swimmer) => actsOf(swimmer)).flatMap(({ name }) => scoreOn(page).soundsIn(name)));
    expect([...FILM_NOISES[`coco-${page}`]].sort()).toEqual([...made].sort());
  });
});
