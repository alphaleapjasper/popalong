// Makes the covers from the paintings in art/paper-edition: npm run covers [-- lion bus]
// Each painting gets its title in cut-paper letters. Wide books show it as it is. Upright phones have narrow books, so
// there the sky is carried on upwards, and nobody loses an ear at the side.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { createServer } from 'vite';

const only = process.argv.slice(2);
/** How much of the painting's width a narrow cover shows, and where the middle of that is. */
const VIEWS = {
  sun: [0.97, 0.5], sea: [0.87, 0.475], coco: [0.85, 0.5], bus: [0.9, 0.47], dino: [0.86, 0.5],
  night: [0.9, 0.52], fire: [0.97, 0.5], hare: [0.98, 0.5], space: [0.9, 0.5], grapes: [0.88, 0.52],
  seed: [0.96, 0.52], wolf: [0.92, 0.48], feel: [1, 0.5], wind: [1, 0.5], lion: [0.94, 0.5],
};
const SIZES = [
  { file: (n) => `${n}-tall`, width: 840, height: 1416, quality: 0.88 },
  { file: (n) => n, width: 1000, height: 1190, quality: 0.88 },
  { file: (n) => `small/${n}`, width: 588, height: 700, quality: 0.86 },
];

const server = await createServer({ server: { port: 5317, strictPort: true }, logLevel: 'error' });
await server.listen();
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH ?? '/opt/pw-browsers/chromium' });
const page = await browser.newPage();
page.on('pageerror', (e) => console.log('ERROR', e.message));
await page.route('**/cover-maker', (route) => route.fulfill({ contentType: 'text/html', body: '<!doctype html><title>Covers</title>' }));
await page.goto('http://localhost:5317/cover-maker');
await page.evaluate(async () => {
  await import('/node_modules/@fontsource/londrina-solid/latin-900.css');
  await document.fonts.load('900 100px "Londrina Solid"', 'Popalong');
  const [{ LIBRARY }, { stickTitle }] = await Promise.all([import('/src/data/library.ts'), import('/src/scene/cover.ts')]);
  Object.assign(window, { LIBRARY, stickTitle });
});
const books = await page.evaluate(() => window.LIBRARY.map(({ id, cover }) => ({ id, cover })));
mkdirSync('public/covers/small', { recursive: true });
for (const { id, cover } of books) {
  if (only.length && !only.includes(id)) continue;
  const painting = `data:image/webp;base64,${readFileSync(`art/paper-edition/pictures/${cover}.webp`).toString('base64')}`;
  for (const { file, width, height, quality } of SIZES) {
    const picture = await page.evaluate(
      async ({ id, painting, width, height, quality, view }) => {
        const image = new Image();
        image.src = painting;
        await image.decode();
        const canvas = document.createElement('canvas');
        [canvas.width, canvas.height] = [width, height];
        const pen = canvas.getContext('2d');
        pen.imageSmoothingQuality = 'high';
        const tall = height / width > image.height / image.width + 0.01;
        const [shown, middle] = tall ? view : [1, 0.5];
        const scale = width / (image.width * shown);
        const left = Math.min(0, Math.max(width - image.width * scale, width / 2 - image.width * middle * scale));
        const art = [image.width * scale, image.height * scale];
        const sky = height - art[1];
        // The sky goes on upwards as its own reflection, a strip at a time, so that there is never a seam.
        const strip = 130;
        for (let up = sky, n = 0; up > 0; up -= strip * scale, n += 1) {
          pen.save();
          pen.translate(left, up);
          if (n % 2 === 0) pen.scale(1, -1);
          else pen.translate(0, -strip * scale);
          pen.drawImage(image, 0, 0, image.width, strip, 0, n % 2 === 0 ? -0.5 : 0, art[0], strip * scale + 1);
          pen.restore();
        }
        // A wide book is a little shorter than the painting, and can spare some of the sky.
        pen.drawImage(image, left, sky, ...art);
        const book = window.LIBRARY.find((b) => b.id === id);
        window.stickTitle(pen, book, width * (tall ? 0.515 : 0.51), height * (tall ? 0.042 : 0.035), width * 0.85, width * (tall ? 0.27 : 0.2));
        const blob = await new Promise((done) => canvas.toBlob(done, 'image/webp', quality));
        const bytes = new Uint8Array(await blob.arrayBuffer());
        let text = '';
        for (let i = 0; i < bytes.length; i += 32768) text += String.fromCharCode(...bytes.subarray(i, i + 32768));
        return btoa(text);
      },
      { id, painting, width, height, quality, view: VIEWS[id] },
    );
    writeFileSync(`public/covers/${file(cover)}.webp`, Buffer.from(picture, 'base64'));
  }
  console.log(id);
}
await browser.close();
await server.close();
