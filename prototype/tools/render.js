// Выпуск мокапов из страниц прототипа: PNG-превью и одностраничный PDF на экран.
// PDF затем переводится в SVG скриптом pdf2svg.py.
//
// Запуск (нужен Playwright и Chrome/Chromium):
//   python3 prototype/tools/build.py
//   node prototype/tools/render.js            // пишет mockups/png/*.png и /tmp/pdre-mockups/*.pdf
//   python3 prototype/tools/pdf2svg.py        // пишет mockups/*.svg
const path = require('path');
const fs = require('fs');
const { chromium } = require('playwright');

const ROOT = path.resolve(__dirname, '..', '..');
const PROTO = path.join(ROOT, 'prototype');
const PNG_DIR = path.join(ROOT, 'mockups', 'png');
const PDF_DIR = process.env.PDRE_PDF_DIR || '/tmp/pdre-mockups';
const WIDTH = 1440;

const SCREENS = [
  ['01-calculation-overview', 'calculation.html'],
  ['02-route-object', 'object-route.html'],
  ['03-area-object', 'object-area.html'],
  ['04-area-coefficients', 'area-data.html'],
  ['05-eco-coefficients', 'eco-factors.html'],
  ['06-result', 'result.html'],
  ['07-states', 'states.html'],
  ['08-calculations-list', 'index.html'],
  ['09-new-calculation', 'new-calculation.html'],
  ['10-check-answers', 'check.html'],
  ['11-finalized-document', 'finalized.html'],
  ['12-stale-result', 'stale.html'],
];

(async () => {
  fs.mkdirSync(PNG_DIR, { recursive: true });
  fs.mkdirSync(PDF_DIR, { recursive: true });
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH || undefined,
    args: ['--no-sandbox'],
  });
  const page = await browser.newPage({ viewport: { width: WIDTH, height: 900 } });
  await page.emulateMedia({ media: 'screen' });
  for (const [name, file] of SCREENS) {
    await page.goto('file://' + path.join(PROTO, file));
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: path.join(PNG_DIR, name + '.png'), fullPage: true });
    const height = await page.evaluate(() => document.documentElement.scrollHeight);
    await page.pdf({
      path: path.join(PDF_DIR, name + '.pdf'),
      width: WIDTH + 'px',
      height: height + 1 + 'px',
      printBackground: true,
      pageRanges: '1',
    });
    console.log(name, WIDTH + '×' + height);
  }
  await browser.close();
})();
