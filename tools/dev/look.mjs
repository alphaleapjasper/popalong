// Takes screenshots of the running app: node tools/dev/look.mjs <out-dir> <book[:page]|shelf[:scroll]>... [--size=WxH] [--tap=id] [--after=ms] [--settle=ms] [--look=0] [--port=5199]
// It runs in the plainest look until everything has settled, then draws one frame in the look that was asked for.
import { chromium } from 'playwright-core';

const [out, ...rest] = process.argv.slice(2);
const flag = (name, fallback) => rest.find((a) => a.startsWith(`--${name}=`))?.split('=')[1] ?? fallback;
const [width, height] = flag('size', '1280x800').split('x').map(Number);
const url = `http://localhost:${flag('port', '5199')}/?look=3`;
const shots = rest.filter((a) => !a.startsWith('--'));
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH ?? '/opt/pw-browsers/chromium',
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});

for (const shot of shots) {
  const [book, page = '1'] = shot.split(':');
  const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: Number(flag('dpr', '1')), hasTouch: width < 900, screen: { width, height } });
  const tab = await context.newPage();
  const problems = [];
  tab.on('console', (m) => ['error', 'warning'].includes(m.type()) && !m.text().includes('GPU stall') && problems.push(m.text().slice(0, 400)));
  tab.on('pageerror', (e) => problems.push(e.message));
  await tab.goto(book === 'shelf' ? url : `${url}#${book}`);
  await tab.waitForSelector('html.ready', { timeout: 40000 });
  if (book === 'shelf') {
    await tab.waitForTimeout(1500);
    await tab.evaluate((share) => {
      const shelf = document.querySelector('.shelf');
      shelf.scrollTop = share * (shelf.scrollHeight - shelf.clientHeight);
    }, Number(page) <= 1 && shot.includes(':') ? Number(page) : 0);
    await tab.waitForTimeout(Number(flag('settle', '2500')));
  } else {
    await tab.waitForFunction(() => window.popalong.scene === 'reading' && window.popalong.ready, null, { timeout: 40000 });
    if (Number(page) > 1) {
      // Straight to the page, without turning every one in between.
      await tab.evaluate((n) => window.studio.open.book.turnTo(n), Number(page));
    }
    await tab.waitForFunction((n) => window.popalong.page === n && window.popalong.ready && window.popalong.open > 0.99 && window.studio.open.book.spread(n).rise.value > 0.99, Number(page), { timeout: 40000 });
    await tab.waitForTimeout(1200);
    const tap = flag('tap');
    if (tap) {
      await tab.evaluate((id) => window.studio.open.reader.tap(id), tap);
      await tab.waitForTimeout(Number(flag('after', '600')));
    }
  }
  await tab.evaluate((look) => {
    const { stage } = window.studio;
    stage.pace.current = look;
    stage.pace.note = () => false;
    stage.lamp.shadow.mapSize.setScalar(look < 2 ? 2048 : 1024);
    stage.lamp.shadow.map?.dispose();
    stage.lamp.shadow.map = null;
    stage.renderer.shadowMap.autoUpdate = true;
    stage.setSharpness();
    // Hold this moment, drawn in full.
    stage.renderer.setAnimationLoop(null);
    stage.lens.tilt = stage.freedom;
    stage.render(0);
  }, Number(flag('look', '0')));
  const name = `${out}/${book}-${page}-${width}x${height}${flag('tap') ? '-tap' : ''}.png`;
  await tab.screenshot({ path: name, timeout: 60000 });
  const info = await tab.evaluate(() => ({ triangles: window.studio.stage.renderer.info.render.triangles, calls: window.studio.stage.renderer.info.render.calls }));
  console.log(name, JSON.stringify(info), problems.length ? [...new Set(problems)].slice(0, 5) : 'clean');
  await context.close();
}
await browser.close();
