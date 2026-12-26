// Takes pictures of the running app: node tools/dev/look.mjs <out-dir> <book[:page]|shelf[:scroll]>... [--size=WxH] [--tap=id] [--after=s] [--look=0] [--dpr=1] [--port=5199] [--hud]
// Until everything is in place it draws a tiny picture, and time only passes when it is told to. Then it draws one frame in full.
import { chromium } from 'playwright-core';
import { writeFileSync } from 'node:fs';

const [out, ...rest] = process.argv.slice(2);
const flag = (name, fallback) => rest.find((a) => a.startsWith(`--${name}=`))?.split('=')[1] ?? fallback;
const [width, height] = flag('size', '1280x800').split('x').map(Number);
const shots = rest.filter((a) => !a.startsWith('--'));
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH ?? '/opt/pw-browsers/chromium',
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});
const context = await browser.newContext({ viewport: { width, height }, hasTouch: width < 900, screen: { width, height } });
await context.addInitScript(() => Object.defineProperty(window, 'devicePixelRatio', { get: () => window.sharpness ?? 0.12 }));
let open = '';
let tab;
const problems = [];
for (const shot of shots) {
  const [book, page = '1'] = shot.split(':');
  const began = Date.now();
  if (book !== open) {
    await tab?.close();
    tab = await context.newPage();
    tab.on('console', (m) => ['error', 'warning'].includes(m.type()) && !m.text().includes('GPU stall') && problems.push(m.text().slice(0, 900)));
    tab.on('pageerror', (e) => problems.push(e.message));
    await tab.goto(`http://localhost:${flag('port', '5199')}/?look=3${book === 'shelf' ? '' : `#${book}`}`);
    await tab.waitForFunction(() => window.studio?.stage, null, { timeout: 60000 });
    await tab.waitForFunction(() => !window.studio.dressing, null, { timeout: 60000 });
    if (book === 'shelf') await tab.waitForSelector('html.ready', { state: 'attached', timeout: 90000 });
    else await tab.waitForFunction(() => window.popalong.scene === 'reading' && window.popalong.ready, null, { timeout: 90000 });
    open = book;
  }
  await tab.evaluate(async ({ book, page, tap, after }) => {
    const app = window.studio;
    app.loop.stop();
    const pass = async (seconds, done = () => false) => {
      for (let i = 0; i < seconds * 30 && !done(); i += 1) {
        app.step(1 / 30);
        if (i % 3 === 0) await new Promise((go) => setTimeout(go, 4));
      }
    };
    if (book === 'shelf') {
      const shelf = document.querySelector('.shelf');
      shelf.scrollTop = Number(page) <= 1 ? Number(page) * (shelf.scrollHeight - shelf.clientHeight) : 0;
      for (let i = 0; i < 200 && window.popalong.arriving; i += 1) { await pass(0.2); await new Promise((go) => setTimeout(go, 60)); }
      return pass(4);
    }
    if (Number(page) !== window.popalong.page) app.open.book.turnTo(Number(page));
    for (let i = 0; i < 400; i += 1) {
      await pass(0.3);
      await new Promise((go) => setTimeout(go, 20));
      if (window.popalong.page === Number(page) && window.popalong.ready && window.popalong.open > 0.99 && (app.projector.solid === 1 || app.open.book.spread(Number(page))?.rise.value > 0.99)) break;
    }
    await pass(1.5);
    if (tap) { app.open.reader.tap(tap); await pass(after); }
  }, { book, page: shot.includes(':') ? page : book === 'shelf' ? '0' : '1', tap: flag('tap'), after: Number(flag('after', '1.2')) });
  const picture = await tab.evaluate(({ look, dpr, alone }) => {
    const { stage } = window.studio;
    stage.pace.current = look;
    stage.pace.note = stage.pace.weigh = () => false;
    window.sharpness = dpr;
    stage.lamp.shadow.mapSize.setScalar(look < 2 ? 2048 : 1024);
    stage.lamp.shadow.map?.dispose();
    stage.lamp.shadow.map = null;
    stage.setSharpness();
    if (window.popalong.scene === 'reading') stage.lens.tilt = stage.place ? 0 : 1;
    // Only the first landscape with the sun in front of it, lower down. For the app's icon.
    if (alone) {
      const { wall, friends, ruler } = window.studio.shelf;
      const sun = friends.find(({ def }) => def.art === 'sun-awake').root;
      for (const { group } of wall.bands) {
        group.visible = group === sun.parent;
        for (const thing of group.children) thing.visible = thing === group.children[0] || thing === sun;
      }
      sun.position.y -= 0.17 * window.innerHeight * ruler.unit;
      sun.position.x += 0.15 * window.innerWidth * ruler.unit;
    }
    stage.render(0);
    const url = stage.renderer.domElement.toDataURL('image/png');
    window.sharpness = 0.12;
    stage.pace.current = 3;
    stage.setSharpness();
    return { url, triangles: stage.renderer.info.render.triangles };
  }, { look: Number(flag('look', '0')), dpr: Number(flag('dpr', '1')), alone: rest.includes('--alone') });
  const name = `${out}/${book}-${page}${width < height ? '-tall' : ''}${flag('tap') ? `-${flag('tap')}` : ''}.png`;
  writeFileSync(name, Buffer.from(picture.url.split(',')[1], 'base64'));
  console.log(name, `${((Date.now() - began) / 1000).toFixed(0)}s`, problems.length ? [...new Set(problems)].slice(0, 4) : 'clean');
}
await browser.close();
