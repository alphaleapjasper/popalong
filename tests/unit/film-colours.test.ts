import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

const FILMS = 'public/films';
/** Books whose films lie on a photograph as they are. */
const BOOKS = /^(sea|coco|lion)-\d$/;

/** The colours of the photograph, as they are written in a film: BT.709 primaries, sRGB curve, BT.709 matrix. */
const LABEL = {
  mp4: Buffer.concat([Buffer.from('colrnclx'), Buffer.from('0001000d0001', 'hex')]),
  webm: Buffer.from('55ba810d', 'hex'),
};

const films = readdirSync(FILMS)
  .filter((folder) => BOOKS.test(folder))
  .flatMap((folder) => readdirSync(join(FILMS, folder), { recursive: true, encoding: 'utf8' }).map((file) => join(FILMS, folder, file)));

describe('films that lie on a photograph', () => {
  // Without it browsers guess, and show the film brighter than the photograph around it.
  it.each(['mp4', 'webm'] as const)('say in every %s which colours they have', (kind) => {
    const all = films.filter((file) => file.endsWith(`.${kind}`));
    expect(all.length).toBeGreaterThan(0);
    expect(all.filter((file) => !readFileSync(file).includes(LABEL[kind]))).toEqual([]);
  });
});
