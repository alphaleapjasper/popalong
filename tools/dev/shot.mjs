// Pictures of a page made at the new standard: node tools/dev/shot.mjs <out.png> [--tap=rocket] [--at=0,1.5,3] [--before=rocket,moon: taps whose scenes are over already] [--size=1280x720] [--cols=3] [--crop=x0,y0,x1,y1] [--dpr=1] [--port=5199] [--film=space-1]
// --at: seconds after the tap. --cols: how many of them side by side, made small enough for a page of 1920.
import { chromium } from 'playwright-core';
import { writeFileSync } from 'node:fs';
const [out, ...rest] = process.argv.slice(2);
const flag = (name, fallback) => rest.find((a) => a.startsWith(`--${name}=`))?.slice(name.length + 3) ?? fallback;
const size = flag('size', '1280x720'); const [w, h] = size.split('x').map(Number); const dpr = Number(flag('dpr', '1'));
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH ?? '/opt/pw-browsers/chromium', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: w, height: h } });
page.on('pageerror', (e) => console.log('ERROR', e.message)); page.on('console', (m) => m.type() === 'error' && !m.text().includes('404') && console.log(m.text().slice(0, 900)));
await page.goto(`http://localhost:${flag('port', '5199')}/tools/dev/shot.html?film=${flag('film', 'space-1')}&size=${size}&dpr=${dpr}`);
await page.waitForSelector('html.ready', { state: 'attached', timeout: 40000 });
const at = flag('at', '0').split(',').map(Number); const tap = flag('tap', ''); const before = flag('before', ''); const crop = flag('crop', '0,0,1,1').split(',').map(Number); const cols = Number(flag('cols', String(Math.min(3, at.length))));
const url = await page.evaluate(async ({ at, tap, before, crop, cols }) => {
  const s = window.studio; s.run(2); for (const id of before.split(',').filter(Boolean)) { s.shot.tap(id); s.run(9); } if (tap) s.shot.tap(tap); let t = 0; const c = s.renderer.domElement; const [x0, y0, x1, y1] = crop;
  const [sw, sh] = [c.width * (x1 - x0), c.height * (y1 - y0)]; const k = Math.min(1, 1920 / cols / sw); const [tw, th] = [Math.round(sw * k), Math.round(sh * k)];
  const sheet = document.createElement('canvas'); sheet.width = tw * cols; sheet.height = th * Math.ceil(at.length / cols); const g = sheet.getContext('2d'); g.imageSmoothingQuality = 'high'; const took = [];
  for (const [i, until] of at.entries()) { s.run(until - t); t = until; const a = performance.now(); s.draw(); took.push(performance.now() - a); g.drawImage(c, c.width * x0, c.height * y0, sw, sh, (i % cols) * tw, Math.floor(i / cols) * th, tw, th); await new Promise((go) => setTimeout(go, 0)); }
  console.log('drawn'); return { url: sheet.toDataURL('image/png'), took: took.map(Math.round), heard: s.heard, busy: s.shot.isBusy };
}, { at, tap, before, crop, cols });
writeFileSync(out, Buffer.from(url.url.split(',')[1], 'base64')); console.log('ms', url.took.join(' '), '| heard', url.heard.join(' '), '| busy', url.busy);
await browser.close();
