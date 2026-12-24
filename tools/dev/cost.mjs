// Says what one picture costs to draw: node tools/dev/cost.mjs <book[:page]|shelf[:scroll]>... [--size=1440x900] [--dpr=2] [--looks=0,1,2,3] [--port=5199]
// Counts shapes and pixels, and times each part on the processor. The times mean nothing by themselves; compare them with each other.
// To save time it draws a ninth of the pixels, and multiplies.
import { chromium } from 'playwright-core';

const args = process.argv.slice(2);
const flag = (name, fallback) => args.find((a) => a.startsWith(`--${name}=`))?.split('=')[1] ?? fallback;
const [width, height] = flag('size', '1440x900').split('x').map(Number);
const SHRINK = 3;
const looks = flag('looks', '0,1,2,3').split(',').map(Number);
const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH ?? '/opt/pw-browsers/chromium',
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});
const context = await browser.newContext({ viewport: { width, height }, screen: { width, height } });
await context.addInitScript(() => Object.defineProperty(window, 'devicePixelRatio', { get: () => window.sharpness ?? 0.12 }));
for (const shot of args.filter((a) => !a.startsWith('--'))) {
  const [book, page = '1'] = shot.split(':');
  const tab = await context.newPage();
  tab.on('pageerror', (e) => console.log('!', e.message));
  await tab.goto(`http://localhost:${flag('port', '5199')}/?look=3${book === 'shelf' ? '' : `#${book}`}`);
  await tab.waitForFunction(() => window.studio?.stage, null, { timeout: 60000 });
  if (book === 'shelf') await tab.waitForSelector('html.ready', { state: 'attached', timeout: 90000 });
  else await tab.waitForFunction(() => window.popalong.scene === 'reading' && window.popalong.ready, null, { timeout: 90000 });
  await tab.evaluate(async ({ book, page }) => {
    const app = window.studio;
    app.loop.stop();
    const pass = async (seconds) => {
      for (let i = 0; i < seconds * 30; i += 1) {
        app.step(1 / 30);
        if (i % 3 === 0) await new Promise((go) => setTimeout(go, 4));
      }
    };
    if (book === 'shelf') {
      const shelf = document.querySelector('.shelf');
      shelf.scrollTop = Number(page) <= 1 ? Number(page) * (shelf.scrollHeight - shelf.clientHeight) : 0;
      for (let i = 0; i < 200 && window.popalong.arriving; i += 1) { await pass(0.2); await new Promise((go) => setTimeout(go, 60)); }
    } else {
      if (Number(page) !== window.popalong.page) app.open.book.turnTo(Number(page));
      for (let i = 0; i < 400; i += 1) {
        await pass(0.3);
        if (window.popalong.page === Number(page) && window.popalong.ready && app.open.book.spread(Number(page))?.rise.value > 0.99) break;
      }
    }
    await pass(1.5);
  }, { book, page: shot.includes(':') ? page : book === 'shelf' ? '0' : '1' });
  for (const look of looks) {
    const cost = await tab.evaluate(({ look, dpr, SHRINK }) => {
      const { stage } = window.studio;
      const { renderer, lens } = stage;
      const gl = renderer.getContext();
      stage.pace.current = look;
      stage.pace.note = stage.pace.weigh = () => false;
      window.sharpness = dpr;
      stage.lamp.shadow.mapSize.setScalar(stage.shadowSize);
      stage.lamp.shadow.map?.dispose();
      stage.lamp.shadow.map = null;
      stage.setSharpness();
      const pixels = renderer.domElement.width * renderer.domElement.height;
      const size = `${renderer.domElement.width}x${renderer.domElement.height}`;
      renderer.setPixelRatio(renderer.getPixelRatio() / SHRINK);
      renderer.setSize(stage.width, stage.height, false);
      lens.resize();
      const speck = new Uint8Array(4);
      const settle = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, speck);
      const sum = {};
      let part = 'scene';
      const note = (n) => { const s = (sum[part] ??= { calls: 0, triangles: 0, ms: 0 }); s.calls += 1; s.triangles += n; };
      const undo = [];
      const swap = (on, name, make) => { const own = Object.hasOwn(on, name), was = on[name]; on[name] = make(was.bind(on)); undo.push(() => (own ? (on[name] = was) : delete on[name])); };
      swap(gl, 'drawElements', (f) => (m, n, ...r) => { if (m === 4) note(n / 3); f(m, n, ...r); });
      swap(gl, 'drawArrays', (f) => (m, a, n) => { if (m === 4) note(n / 3); f(m, a, n); });
      swap(gl, 'drawElementsInstanced', (f) => (m, n, t, o, c) => { if (m === 4) note((n / 3) * c); f(m, n, t, o, c); });
      swap(gl, 'drawArraysInstanced', (f) => (m, a, n, c) => { if (m === 4) note((n / 3) * c); f(m, a, n, c); });
      const timed = (name) => (f) => (...r) => { settle(); const was = part, from = performance.now(); part = name; f(...r); settle(); (sum[name] ??= { calls: 0, triangles: 0, ms: 0 }).ms += performance.now() - from; part = was; };
      const go = () => { renderer.shadowMap.needsUpdate = true; stage.frames = 0; stage.render(0); settle(); };
      go(); go(); // The first ones teach the chip its shaders.
      for (const key of Object.keys(sum)) delete sum[key];
      swap(renderer.shadowMap, 'render', timed('shadows'));
      swap(lens, 'run', timed('lens'));
      const from = performance.now();
      go();
      const all = performance.now() - from;
      for (const back of undo.reverse()) back();
      const fur = [];
      stage.scene.traverseVisible((o) => o.isSkinnedMesh && o.geometry.userData.all && fur.push(o));
      for (const o of fur) o.visible = false;
      go();
      const before = performance.now();
      go();
      const bald = performance.now() - before;
      for (const o of fur) o.visible = true;
      window.sharpness = 0.12;
      return { size, pixels, all, bald, sum };
    }, { look, dpr: Number(flag('dpr', '2')), SHRINK });
    const say = ({ calls, triangles, ms }) => `${calls} calls ${(triangles / 1000).toFixed(0)}k triangles${ms ? ` ${ms.toFixed(0)} ms` : ''}`;
    console.log(`${shot} look ${look} ${cost.size}: ${cost.all.toFixed(0)} ms (${cost.bald.toFixed(0)} without fur)  ${Object.entries(cost.sum).map(([k, v]) => `${k}: ${say(v)}`).join(' | ')}`);
  }
  await tab.close();
}
await browser.close();
