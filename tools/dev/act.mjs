// Film strips of scenes: node tools/dev/act.mjs <out.png> [--tall] [--every=0.4] [--most=12] fire:4:ladder fire:5:firefighter ...
// Up to six pictures in a row (--cols=6). Needs `npm run dev -- --port 5199`. A second tap in the same scene is written fire:4:ladder+kitten@3
import { chromium } from 'playwright-core';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';

const [out, ...rest] = process.argv.slice(2);
const flag = (name, fallback) => rest.find((a) => a.startsWith(`--${name}=`))?.split('=')[1] ?? fallback;
const tall = rest.includes('--tall');
const every = Number(flag('every', '0.4'));
const most = Number(flag('most', '12'));
const cols = Number(flag('cols', tall ? '9' : '6'));
const scenes = rest.filter((a) => !a.startsWith('--'));
const size = tall ? { width: 300, height: 560 } : { width: 560, height: 350 };
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH ?? '/opt/pw-browsers/chromium', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const folder = mkdtempSync(`${tmpdir()}/acts-`);
const page = await browser.newPage({ viewport: size });
const problems = [];
page.on('pageerror', (e) => problems.push(e.message));
const rows = [];
let open = '';
for (const [r, scene] of scenes.entries()) {
  const [book, number, who] = scene.split(':');
  const [first, ...more] = who.split('+');
  const later = more.map((m) => m.split('@')).map(([id, at]) => ({ id, at: Number(at) }));
  if (open !== book) {
    await page.goto('about:blank');
    await page.goto(`${process.env.FILM_HOST ?? 'http://localhost:5199'}/?look=${flag('look', '2')}#${book}`);
    await page.addStyleTag({ content: '.bar,.reader,.sound,.label{opacity:0!important}' });
    await page.waitForFunction(() => window.popalong?.scene === 'reading' && window.popalong.ready && window.popalong.open > 0.99, null, { timeout: 60000 });
    open = book;
  }
  // From here on, time only passes when it is told to.
  await page.evaluate(async (n) => {
    const app = window.studio;
    app.stage.renderer.setAnimationLoop(null);
    if (n > 1) app.open.reader.stopShow();
    app.open.book.turnTo(n);
    for (let i = 0; i < 4000; i += 1) {
      app.step(1 / 40);
      if (i > 60) await new Promise((go) => setTimeout(go, 15));
      if (i > 60 && app.open.book.spread(n)?.isUp && app.open.book.openAmount > 0.99 && window.popalong.ready) break;
    }
    for (let i = 0; i < 90; i += 1) app.step(1 / 40);
  }, Number(number));
  const files = [];
  await page.evaluate((id) => window.studio.open.reader.tap(id), first);
  for (let f = 0; f < most; f += 1) {
    const playing = await page.evaluate(({ every, f, later }) => {
      const app = window.studio;
      const steps = Math.round(every * 60);
      for (let i = 0; i < steps; i += 1) {
        const t = (f * steps + i) / 60;
        for (const { id, at } of later) if (t <= at && at < t + 1 / 60) app.open.reader.tap(id);
        app.step(1 / 60);
      }
      app.stage.render(0);
      return app.open.reader.show?.isPlaying ?? false;
    }, { every, f, later });
    const file = `${folder}/${r}-${f}.png`;
    writeFileSync(file, await page.screenshot());
    files.push(file);
    if (!playing && f > 1) break;
  }
  rows.push({ scene, files });
}
await browser.close();
writeFileSync(`${folder}/rows.json`, JSON.stringify({ rows, every, out, tall, cols }));
execFileSync('python3', ['-c', `
import json,sys
from PIL import Image,ImageDraw
d=json.load(open(sys.argv[1]+'/rows.json')); rows=d['rows']; n=d['cols']; total=sum(len(r['files']) for r in rows)
w=1960//n; h=round(w*(560/300 if d['tall'] else 350/560))
o=Image.new('RGB',(w*n,h*-(-total//n)))
i=0
for k,r in enumerate(rows):
    for x,f in enumerate(r['files']):
        im=Image.open(f).convert('RGB').resize((w-2,h-2),Image.LANCZOS); p=ImageDraw.Draw(im); p.text((3,2),(r['scene'] if x==0 else '%.1f'%((x+1)*d['every'])),fill='white',stroke_width=2,stroke_fill='black'); p.rectangle((0,0,w,3),fill='#e33' if k%2 else '#33e'); o.paste(im,(i%n*w,i//n*h)); i+=1
o.save(d['out'])
`, folder]);
for (const p of new Set(problems)) console.log('PROBLEM', p);
console.log(rows.map(({ scene, files }) => `${scene} ${(files.length * every).toFixed(1)}s`).join('  '));
