import { statSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { filmFiles, filmOf } from '../../src/data/files';
import { FIELDS, framing, spreadOf } from '../../src/film/farmLayout';
import { touchBox } from '../../src/film/farmActions';

it('moves the chick and horse targets across the yard, leaving the piglet in front', () => {
  const chick = FIELDS[2].cast.find(({ id }) => id === 'chick')!;
  const horse = FIELDS[4].cast.find(({ id }) => id === 'horse')!;
  const pig = FIELDS[4].cast.find(({ id }) => id === 'pig')!;
  expect(touchBox(chick, 1.25)[0]).toBeLessThan(600 / 1672);
  expect(touchBox(chick, 3.75)).toEqual(touchBox(chick, 0));
  expect(touchBox(horse, 1.75)[0]).toBeLessThan(0.42);
  expect(touchBox(horse, 1.75)[3]).toBeLessThan((pig.hit[1] + pig.hit[3]) / 2);
  expect(touchBox(horse)).toEqual(horse.hit);
});

for (const page of [1, 2, 3, 4, 5] as const) {
  const { cast, join } = FIELDS[page];
  const spread = spreadOf(page);
  describe(`Wake Up, Sun! page ${page}`, () => {
    it('keeps an idle and a tap performance for every animal at the same resolution on phones and desktops', () => {
      expect(['sun', ...cast.map((actor) => actor.id)].sort()).toEqual(spread.puppets.map((p) => p.id).sort());
      const film = filmOf(spread)!;
      expect(film).toBe(`sun-${page}`);
      const clips = spread.puppets.flatMap(({ id }) => id === 'sun' ? [] : [id + '-rest.mp4', id + '.mp4']);
      for (const { reply, action } of cast) {
        if (reply) clips.push(reply.name + '.mp4');
        if (action) clips.push(action.name + '.mp4');
      }
      for (const size of ['full', 'small'] as const) {
        const files = filmFiles(film, size).map((url) => new URL(url, 'file:///').pathname);
        expect(files).toEqual(['plate.webp', 'extend.webp', ...clips].map((name) => `/films/${film}/full/${name}`));
        for (const file of files) {
          expect(statSync(`public${file}`).size).toBeGreaterThan(0);
          if (file.endsWith('.mp4')) expect(statSync('public' + file.replace('.mp4', '.webm')).size).toBeGreaterThan(0);
        }
      }
    });

    it('keeps both performances inside the same photograph and starts the sound near the first movement', () => {
      for (const { motion, rest, delay, reply, action } of cast) {
        for (const box of [motion, rest, reply?.motion, action?.motion, action?.ground]) {
          if (!box) continue;
          const [x, y, right, bottom] = box;
          expect(x).toBeGreaterThanOrEqual(0);
          expect(y).toBeGreaterThanOrEqual(0);
          expect(right).toBeGreaterThan(x);
          expect(bottom).toBeGreaterThan(y);
          expect(right).toBeLessThanOrEqual(1672);
          expect(bottom).toBeLessThanOrEqual(941);
        }
        expect(delay).toBeGreaterThanOrEqual(0);
        expect(delay).toBeLessThan(0.5);
      }
    });

    it('keeps the sun and every tap centre clear of the controls across orientations', () => {
      for (const [w, h] of [[320, 568], [390, 844], [412, 915], [768, 1024], [1024, 768], [844, 390], [1440, 800], [2560, 1080]] as const) {
        const { width, height, top, left, sunX, sunY, radius, above, below } = framing(page, w / h, h);
        const scale = h / (2 * Math.tan(19 * Math.PI / 180));
        expect((Math.abs(sunX) + radius) * scale).toBeLessThan(w / 2);
        expect((Math.abs(sunY) + radius) * scale).toBeLessThan(h / 2);
        expect(join - 0.1582 - above * (h / scale / 2 - top) / height).toBeGreaterThan(0);
        expect(join + 0.1582 + below * ((h / scale / 2 + top) / height - 1)).toBeLessThan(1);
        for (const { id, hit: [l, t, r, b] } of cast) {
          const x = w / 2 + (left + width * (l + r) / 2) * scale;
          const y = h / 2 - (top - height * (t + b) / 2) * scale;
          expect(x, id).toBeGreaterThan(24);
          expect(x, id).toBeLessThan(w - 24);
          expect(y, id).toBeGreaterThan(50);
          expect(y, id).toBeLessThan(h * 0.77);
          expect(Math.hypot(x - w / 2 - scale * sunX, y - h / 2 + scale * sunY), id).toBeGreaterThan(radius * scale);
          expect(Math.min(width * (r - l), height * (b - t)) * scale, id).toBeGreaterThan(39);
        }
      }
    });
  });
}
