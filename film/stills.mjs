// Photographs every page, and the bookcase, for the film: node film/stills.mjs [--tall] [book...|shelf]
// --tall takes them the way a phone shows them, for the vertical film.
import { mkdirSync } from 'node:fs';
import { chromium } from 'playwright-core';

const tall = process.argv.includes('--tall');
const books = process.argv.slice(2).filter((a) => !a.startsWith('--'));
const home = process.env.FILM_HOST ?? 'http://localhost:5199';
const out = tall ? 'film/stills/tall' : 'film/stills';
mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH ?? '/opt/pw-browsers/chromium', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const finest = () => {
  const { stage } = window.studio;
  stage.pace.current = 0;
  stage.pace.note = () => false;
  stage.setSharpness();
  stage.lamp.shadow.mapSize.setScalar(2048);
  stage.lamp.shadow.map?.dispose();
  stage.lamp.shadow.map = null;
  stage.renderer.shadowMap.autoUpdate = true;
  stage.renderer.setAnimationLoop(null);
  stage.render(0);
};
for (const book of books) {
  if (book.startsWith('screen-')) {
    // A phone with a book open, but the book itself taken away: the film puts it back, standing on the glass.
    const [, name, page] = book.split('-');
    const tab = await browser.newPage({ viewport: { width: 414, height: 720 }, deviceScaleFactor: 2.6 });
    await tab.goto(`${home}/?look=3#${name}`);
    await tab.waitForFunction(() => window.popalong?.scene === 'reading' && window.popalong.ready && window.popalong.open > 0.99, null, { timeout: 60000 });
    await tab.evaluate((n) => window.studio.open.book.turnTo(n), Number(page));
    await tab.waitForFunction((n) => window.popalong.page === n && window.popalong.ready && window.popalong.open > 0.99, Number(page), { timeout: 60000 });
    await tab.waitForTimeout(6000);
    await tab.evaluate(() => {
      window.studio.open.book.root.visible = false;
      window.studio.stage.shade.visible = false;
      document.activeElement?.blur();
    });
    await tab.evaluate(finest);
    await tab.screenshot({ path: `${out}/${book}.png` });
    await tab.close();
    continue;
  }
  if (book === 'shelf') {
    const tab = await browser.newPage(tall ? { viewport: { width: 414, height: 720 }, deviceScaleFactor: 2.6 } : { viewport: { width: 1200, height: 690 }, deviceScaleFactor: 1.6 });
    await tab.goto(`${home}/?look=3`);
    await tab.waitForSelector('html.ready');
    await tab.waitForTimeout(16000);
    await tab.evaluate(finest);
    await tab.screenshot({ path: `${out}/shelf.png` });
    await tab.close();
    continue;
  }
  const tab = await browser.newPage(tall ? { viewport: { width: 378, height: 672 }, deviceScaleFactor: book === 'sea' ? 2.5 : 1 } : { viewport: { width: 640, height: 400 } });
  await tab.goto(`${home}/?look=3#${book}`);
  await tab.waitForFunction(() => window.popalong?.scene === 'reading' && window.popalong.ready && window.popalong.open > 0.99, null, { timeout: 60000 });
  await tab.addStyleTag({ content: '#app{display:none!important}' });
  for (let page = 1; page <= 5; page += 1) {
    if (page > 1) await tab.evaluate((n) => { const { stage } = window.studio; stage.pace.current = 3; stage.setSharpness(); stage.renderer.setAnimationLoop((now) => window.studio.frame(now)); window.studio.open.book.turnTo(n); }, page);
    await tab.waitForFunction((n) => window.popalong.page === n && window.popalong.ready && window.popalong.open > 0.99 && window.studio.open.book.spread(n).rise.value > 0.99, page, { timeout: 60000 });
    await tab.waitForTimeout(700);
    await tab.evaluate(finest);
    await tab.screenshot({ path: `${out}/${book}-${page}.jpg`, type: 'jpeg', quality: 92 });
  }
  await tab.close();
  console.log(book);
}
await browser.close();
