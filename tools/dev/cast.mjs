// Contact sheet of models: node tools/dev/cast.mjs <out.png> <name,name...> [--poses=ab] [--from=/public/models/] [--cell=300] [--cols=6] [--yaw=0]
import { chromium } from 'playwright-core';

const [out, names, ...rest] = process.argv.slice(2);
const flags = Object.fromEntries(rest.map((a) => a.replace(/^--/, '').split('=')));
const { port = '5199', ...ask } = flags;
const count = names.split(',').length * (ask.poses ?? 'ab').length;
const cell = Number(ask.cell ?? 300);
const cols = Math.min(Number(ask.cols ?? 6), count);
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH ?? '/opt/pw-browsers/chromium',
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});
const page = await browser.newPage({ viewport: { width: cell * cols, height: cell * Math.ceil(count / cols) } });
page.on('console', (m) => m.type() === 'error' && console.log(m.text().slice(0, 600)));
page.on('pageerror', (e) => console.log('error', e.message));
await page.goto(`http://localhost:${port}/tools/dev/cast.html?${new URLSearchParams({ names, ...ask, cols: String(cols) })}`);
await page.waitForSelector('html.done', { state: 'attached', timeout: 90000 });
const { failed } = await page.evaluate(() => window.sheet);
if (failed.length) console.log(failed.join('\n'));
await page.screenshot({ path: out });
await browser.close();
