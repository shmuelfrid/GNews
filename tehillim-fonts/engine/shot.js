// usage: node shot.js <html> <png> [width=1200] [dpr=2] [fullpage=1]
const { chromium } = require('playwright');
(async () => {
  const [html, png, width = '1200', dpr = '2', full = '1'] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: +width, height: 900 }, deviceScaleFactor: +dpr });
  await page.goto('file://' + require('path').resolve(html));
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(150);
  await page.screenshot({ path: png, fullPage: full === '1' });
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
