// Makes the picture for phones and tabs: npm run icon
// It is the sun at the top of the bookcase, over the morning meadow, photographed in the app itself.
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { chromium } from 'playwright-core';
import { createServer } from 'vite';

/** Where the sun is on a bookcase of this size, in pixels: the middle of it, and half of what is shown. */
const [WIDTH, HEIGHT, SHARP] = [1280, 800, 5];
const SUN = { x: 168, y: 95, half: 95 };

const port = 5318;
const server = await createServer({ server: { port, strictPort: true, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const folder = mkdtempSync(join(tmpdir(), 'popalong-'));
execFileSync('node', ['tools/dev/look.mjs', folder, 'shelf:0', '--look=0', `--size=${WIDTH}x${HEIGHT}`, `--dpr=${SHARP}`, `--port=${port}`], { stdio: 'inherit' });
await server.close();

const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH ?? '/opt/pw-browsers/chromium' });
const page = await browser.newPage();
const shelf = readFileSync(join(folder, 'shelf-0.png')).toString('base64');
for (const side of [512, 192, 180]) {
  const icon = await page.evaluate(
    async ({ shelf, side, SUN, SHARP }) => {
      const picture = await createImageBitmap(await (await fetch(`data:image/png;base64,${shelf}`)).blob());
      const canvas = Object.assign(document.createElement('canvas'), { width: side, height: side });
      const pen = canvas.getContext('2d');
      pen.imageSmoothingQuality = 'high';
      pen.drawImage(picture, (SUN.x - SUN.half) * SHARP, (SUN.y - SUN.half) * SHARP, SUN.half * 2 * SHARP, SUN.half * 2 * SHARP, 0, 0, side, side);
      return canvas.toDataURL('image/png').split(',')[1];
    },
    { shelf, side, SUN, SHARP },
  );
  writeFileSync(`public/icon-${side}.png`, Buffer.from(icon, 'base64'));
}
await browser.close();
console.log('icon');
process.exit(0);
