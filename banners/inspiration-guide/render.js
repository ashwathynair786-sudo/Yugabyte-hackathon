// Render the inspiration guide. Run from the repo root:
//   node banners/inspiration-guide/render.js body   -> guide-body.pdf (with footer)
//   node banners/inspiration-guide/render.js cover  -> cover.pdf + cover PNG
const { chromium } = require('playwright');
const path = require('path');
const dir = __dirname;

(async () => {
  const what = process.argv[2];
  const b = await chromium.launch();
  if (what === 'body') {
    const p = await b.newPage();
    await p.goto('file://' + path.join(dir, 'guide-body.html'), { waitUntil: 'networkidle' });
    await p.evaluate(() => document.fonts.ready);
    await p.pdf({
      path: path.join(dir, 'guide-body.pdf'), format: 'A4', printBackground: true, preferCSSPageSize: true,
      displayHeaderFooter: true, headerTemplate: '<span></span>',
      footerTemplate: `<div style="width:100%;padding:0 17mm;font-family:'Roboto Mono',monospace;font-size:7px;letter-spacing:.12em;color:#8a8796;display:flex;justify-content:space-between;-webkit-print-color-adjust:exact">
        <span>CONTEXTCON · INSPIRATION GUIDE</span><span><span class="pageNumber"></span></span></div>`,
    });
    console.log('body pdf');
  } else if (what === 'cover') {
    const p = await b.newPage({ viewport: { width: 794, height: 1123 } });
    await p.goto('file://' + path.join(dir, 'cover.html'), { waitUntil: 'networkidle' });
    await p.evaluate(() => document.fonts.ready);
    await p.pdf({ path: path.join(dir, 'cover.pdf'), format: 'A4', printBackground: true, preferCSSPageSize: true });
    const hi = await b.newPage({ viewport: { width: 794, height: 1123 }, deviceScaleFactor: 3.125 });
    await hi.goto('file://' + path.join(dir, 'cover.html'), { waitUntil: 'networkidle' });
    await hi.evaluate(() => document.fonts.ready);
    await hi.locator('.cover').screenshot({ path: path.join(dir, 'contextcon-inspiration-guide-cover-2481x3509.png') });
    console.log('cover pdf + png');
  }
  await b.close();
})();
