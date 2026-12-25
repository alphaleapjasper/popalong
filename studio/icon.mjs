// Makes the picture for phones and tabs: npm run icon
// It is the sun at the top of the bookcase, over the morning meadow, photographed in the app itself.
import { execFile } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { promisify } from 'node:util';
import { chromium } from 'playwright-core';
import { createServer } from 'vite';

const [WIDTH, HEIGHT] = [2560, 1600];
/** How much of the world is shown round the sun, which is 1 across from its middle to its edge. */
const ROUND = 1.5;

const port = 5318;
const server = await createServer({ server: { port, strictPort: true, hmr: false, watch: null }, logLevel: 'error' });
await server.listen();
const folder = mkdtempSync(join(tmpdir(), 'popalong-'));
await promisify(execFile)('node', ['tools/dev/look.mjs', folder, 'shelf:0', '--look=0', `--size=${WIDTH}x${HEIGHT}`, '--dpr=2', '--alone', `--port=${port}`]);
await server.close();

const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH ?? '/opt/pw-browsers/chromium' });
const page = await browser.newPage();
const shelf = readFileSync(join(folder, 'shelf-0.png')).toString('base64');
for (const side of [512, 192, 180]) {
  const icon = await page.evaluate(
    async ({ shelf, side, ROUND }) => {
      const picture = await createImageBitmap(await (await fetch(`data:image/png;base64,${shelf}`)).blob());
      const canvas = Object.assign(document.createElement('canvas'), { width: side, height: side });
      const pen = canvas.getContext('2d');
      pen.imageSmoothingQuality = 'high';
      // It never hangs quite still, so look for it: it is the only big thing that is so orange.
      const small = new OffscreenCanvas(640, 400);
      const look = small.getContext('2d');
      look.drawImage(picture, 0, 0, 640, 400);
      const { data } = look.getImageData(0, 0, 320, 220);
      const found = Array.from({ length: 320 * 220 }, (_, i) => i).filter((i) => data[i * 4] > 170 && data[i * 4] - data[i * 4 + 2] > 85);
      const share = picture.width / 640;
      const [x, y] = [(i) => i % 320, (i) => Math.floor(i / 320)].map((of) => (found.reduce((sum, i) => sum + of(i), 0) / found.length) * share);
      const half = Math.sqrt(found.length / Math.PI) * share * ROUND;
      pen.drawImage(picture, x - half, y - half * 0.94, half * 2, half * 2, 0, 0, side, side);
      return canvas.toDataURL('image/png').split(',')[1];
    },
    { shelf, side, ROUND },
  );
  writeFileSync(`public/icon-${side}.png`, Buffer.from(icon, 'base64'));
}
await browser.close();
console.log('icon');
process.exit(0);
