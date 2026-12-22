// Takes screenshots of the running app: node tools/dev/look.mjs <out-dir> <book[:page]|shelf>... [--size=WxH] [--tap=id]
import { chromium } from '@playwright/test';

const [out, ...rest] = process.argv.slice(2);
const flag = (name, fallback) => rest.find((a) => a.startsWith(`--${name}=`))?.split('=')[1] ?? fallback;
const [width, height] = flag('size', '1280x800').split('x').map(Number);
const url = flag('url', 'http://localhost:5199/');
const shots = rest.filter((a) => !a.startsWith('--'));
const browser = await chromium.launch({ args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });

await Promise.all(
  shots.map(async (shot) => {
    const [book, page = '1'] = shot.split(':');
    const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1, hasTouch: width < 900 });
    const tab = await context.newPage();
    const problems = [];
    tab.on('console', (m) => ['error', 'warning'].includes(m.type()) && problems.push(m.text()));
    tab.on('pageerror', (e) => problems.push(e.message));
    await tab.goto(book === 'shelf' ? url : `${url}#${book}`);
    await tab.waitForSelector('html.ready', { timeout: 30000 });
    if (book !== 'shelf') {
      for (let i = 1; i < Number(page); i += 1) {
        await tab.waitForTimeout(1900);
        await tab.keyboard.press('ArrowRight');
      }
      await tab.waitForTimeout(3000);
      const tap = flag('tap');
      if (tap) {
        await tab.evaluate((id) => document.querySelector(`[data-puppet="${id}"]`)?.click(), tap);
        await tab.waitForTimeout(Number(flag('after', '420')));
      }
    } else await tab.waitForTimeout(900);
    const name = `${out}/${book}-${page}-${width}x${height}.png`;
    await tab.screenshot({ path: name });
    console.log(name, problems.length ? problems.slice(0, 4) : 'clean');
    await context.close();
  }),
);
await browser.close();
