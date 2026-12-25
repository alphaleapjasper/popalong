// Film strips of animals on the move, from the side: node tools/dev/walk.mjs <out.png> <name,name...> [--speed=1,3] [--pace=walk,trot] [--frames=10] [--every=0.08] [--view=90] [--cell=320]
import { chromium } from 'playwright-core';

const [out, names, ...rest] = process.argv.slice(2);
const { port = '5199', ...ask } = Object.fromEntries(rest.map((a) => a.replace(/^--/, '').split('=')));
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH ?? '/opt/pw-browsers/chromium',
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});
const page = await browser.newPage({ viewport: { width: 800, height: 600 } });
page.on('pageerror', (e) => console.log('error', e.message));
await page.goto(`http://localhost:${port}/tools/dev/walk.html?${new URLSearchParams({ names, ...ask })}`);
await page.waitForSelector('html.done', { state: 'attached', timeout: 100000 });
const { failed, slips } = await page.evaluate(() => window.sheet);
for (const [who, facts] of Object.entries(slips)) console.log(who, JSON.stringify(facts));
if (failed.length) console.log(failed.join('\n'));
await page.locator('canvas').screenshot({ path: out });
await browser.close();
