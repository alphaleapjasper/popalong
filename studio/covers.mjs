// Makes the covers from the pictures in art/photos: npm run covers [-- lion bus]
// The pictures are taken by studio/photo.py. Here each one gets its title in cut-paper letters. Upright phones have
// narrow books, so they show the whole picture. Wide books leave out some of the sky.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright-core';
import { createServer } from 'vite';

const only = process.argv.slice(2);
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
  const photo = `data:image/webp;base64,${readFileSync(`art/photos/${cover}.webp`).toString('base64')}`;
  for (const { file, width, height, quality } of SIZES) {
    const picture = await page.evaluate(
      async ({ id, photo, width, height, quality }) => {
        const image = new Image();
        image.src = photo;
        await image.decode();
        const canvas = document.createElement('canvas');
        [canvas.width, canvas.height] = [width, height];
        const pen = canvas.getContext('2d');
        pen.imageSmoothingQuality = 'high';
        const tall = height / width > 1.5;
        const scale = width / image.width;
        // Everybody stands at the bottom, so it is the top that goes.
        // Give the rooster's comb, the whale's nose and Coco's head some air below the second line of the title.
        const shift = tall ? 0 : width * ({ sun: 0.055, sea: 0.03, coco: 0.15 }[id] ?? 0);
        pen.drawImage(image, 0, height - image.height * scale + shift, width, image.height * scale);
        const book = window.LIBRARY.find((b) => b.id === id);
        window.stickTitle(pen, book, width * (tall ? 0.515 : 0.51), height * (tall ? 0.042 : 0.028), width * 0.85, width * (tall ? 0.27 : 0.17));
        const blob = await new Promise((done) => canvas.toBlob(done, 'image/webp', quality));
        const bytes = new Uint8Array(await blob.arrayBuffer());
        let text = '';
        for (let i = 0; i < bytes.length; i += 32768) text += String.fromCharCode(...bytes.subarray(i, i + 32768));
        return btoa(text);
      },
      { id, photo, width, height, quality },
    );
    writeFileSync(`public/covers/${file(cover)}.webp`, Buffer.from(picture, 'base64'));
  }
  console.log(id);
}
await browser.close();
await server.close();
