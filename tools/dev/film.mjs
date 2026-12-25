// Films a scene of the running app, frame by frame: node tools/dev/film.mjs <out-dir> <book:page:tap> [--seconds=6] [--size=960x600] [--look=1] [--rate=25] [--every=1] [--from=0] [--to=999] [--port=5199]
// Writes numbered JPEGs. Several copies can each film a part of it at the same time, with --from and --to.
import { chromium } from 'playwright-core';
import { mkdirSync, writeFileSync } from 'node:fs';

const [out, what, ...rest] = process.argv.slice(2);
const flag = (name, fallback) => rest.find((a) => a.startsWith(`--${name}=`))?.split('=')[1] ?? fallback;
const [book, page, tap] = what.split(':');
const [width, height] = flag('size', '960x600').split('x').map(Number);
const [rate, seconds, from, to, every] = [flag('rate', 25), flag('seconds', 6), flag('from', 0), flag('to', 1e6), flag('every', 1)].map(Number);
mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH ?? '/opt/pw-browsers/chromium', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const tab = await browser.newPage({ viewport: { width, height } });
await tab.addInitScript(() => {
  Object.defineProperty(window, 'devicePixelRatio', { get: () => window.sharpness ?? 0.12 });
  // The same dice every time, so that several copies film the same scene.
  let seed = 7;
  Math.random = () => (seed = (seed * 48271) % 2147483647) / 2147483647;
});
await tab.goto(`http://localhost:${flag('port', '5199')}/?look=3#${book}`);
await tab.waitForFunction(() => window.popalong?.scene === 'reading' && window.popalong.ready && !window.studio.dressing, null, { timeout: 90000 });
await tab.evaluate(async ({ page, tap, look }) => {
  const app = window.studio;
  app.loop.stop();
  if (page !== window.popalong.page) app.open.book.turnTo(page);
  for (let i = 0; i < 4000; i += 1) {
    app.step(1 / 30);
    if (i % 3 === 0) await new Promise((go) => setTimeout(go, 4));
    if (i > 90 && window.popalong.page === page && window.popalong.ready && window.popalong.open > 0.99 && app.open.book.spread(page)?.rise.value > 0.99) break;
  }
  let seed = 11;
  Math.random = () => (seed = (seed * 48271) % 2147483647) / 2147483647;
  app.time = 100;
  for (let i = 0; i < 90; i += 1) app.step(1 / 30);
  const { stage } = app;
  stage.pace.current = look;
  stage.pace.note = stage.pace.weigh = () => false;
  window.sharpness = 1;
  stage.setSharpness();
  app.open.book.setScale(stage.pixelsPerUnit);
  if (tap) app.open.reader.tap(tap);
}, { page: Number(page), tap, look: Number(flag('look', '1')) });
for (let n = 0; n < seconds * rate && n < to; n += 1) {
  const shot = await tab.evaluate(({ rate, wanted }) => {
    const { stage } = window.studio;
    window.studio.step(1 / rate);
    if (!wanted) return null;
    stage.render(0);
    return stage.renderer.domElement.toDataURL('image/jpeg', 0.93);
  }, { rate, wanted: n >= from && n % every === 0 });
  if (shot) writeFileSync(`${out}/${String(n).padStart(4, '0')}.jpg`, Buffer.from(shot.split(',')[1], 'base64'));
}
await browser.close();
