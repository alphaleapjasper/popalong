// Shoots the film: node film/shoot.mjs <out-dir> [--tall] [--at=8,8.5,9] [--from=0 --to=61] [--every=1] [--scale=1] [--quality=0.95]
// It needs `npx vite --port 5199` running. Frames that are already there are not shot again, so it can be stopped and started.
import { existsSync, mkdirSync, writeFileSync } from 'node:fs';
import { chromium } from 'playwright-core';

const [out, ...rest] = process.argv.slice(2);
const flag = (name, fallback) => rest.find((a) => a.startsWith(`--${name}=`))?.split('=')[1] ?? fallback;
const scale = Number(flag('scale', '1'));
const every = Number(flag('every', '1'));
const FPS = 60;
const tall = rest.includes('--tall');
const home = process.env.FILM_HOST ?? 'http://localhost:5199';
// The vertical film starts two seconds in, and is told a little faster.
const opening = tall ? '2' : '0';
const wanted = flag('at') ? flag('at').split(',').map((t) => Math.round(Number(t) * FPS)) : Array.from({ length: Math.ceil(((Number(flag('to', '61')) - Number(flag('from', opening))) * FPS) / every) }, (_, i) => Math.round(Number(flag('from', opening)) * FPS) + i * every);
mkdirSync(out, { recursive: true });
const name = (n) => `${out}/f${String(n).padStart(5, '0')}.jpg`;
const left = wanted.filter((n) => flag('at') || !existsSync(name(n))).sort((a, b) => a - b);
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH ?? '/opt/pw-browsers/chromium',
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});
let page = null;
let shot = -1;
let ends = [];
const started = Date.now();
let count = 0;
for (const n of left) {
  if (page) {
    const mine = ends.findIndex((s) => n / FPS < s - 1e-6);
    if (mine !== shot) {
      await page.close();
      page = null;
    }
  }
  if (!page) {
    page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
    page.setDefaultTimeout(0);
    page.on('pageerror', (e) => console.log('ERROR', e.message));
    page.on('console', (m) => ['error', 'warning'].includes(m.type()) && !m.text().includes('GPU stall') && console.log(m.text().slice(0, 1200)));
    await page.goto(`${home}/film/index.html?look=0&scale=${scale}${tall ? '&tall' : ''}`);
    await page.waitForFunction(() => window.film, null, { timeout: 60000 });
    ends = await page.evaluate(() => window.film.SHOTS.map((s) => s.to));
    shot = ends.findIndex((s) => n / FPS < s - 1e-6);
  }
  const picture = await page.evaluate(([f, q]) => window.film.frame(f, q), [n, Number(flag('quality', '0.95'))]);
  writeFileSync(name(n), Buffer.from(picture, 'base64'));
  count += 1;
  if (count % 60 === 0) console.log(`${(n / FPS).toFixed(1)}s of film, ${((Date.now() - started) / count).toFixed(0)} ms a frame`);
}
console.log(`${count} frames in ${((Date.now() - started) / 1000).toFixed(0)} s`);
await browser.close();
