// Renders public/icon.svg to the PNG sizes phones ask for.
import { chromium } from '@playwright/test';
import { readFile } from 'node:fs/promises';

const svg = await readFile('public/icon.svg', 'utf8');
const browser = await chromium.launch();
for (const size of [180, 192, 512]) {
  const page = await browser.newPage({ viewport: { width: size, height: size } });
  // Phones round the corners themselves, so the PNGs are full squares.
  await page.setContent(`<style>body{margin:0}svg{display:block;width:100vw}</style>${svg.replace('rx="112"', '')}`);
  await page.screenshot({ path: `public/icon-${size}.png` });
}
await browser.close();
