// Headless check of the built site: loads gtm/site/ via `vite preview`, scrolls every
// act, fails on console errors, and saves screenshots to .verify/.
// Usage: npm run verify [-- --webgl] [-- --reduced] [-- --mobile]
// Needs a local Chromium; set CHROME_PATH if it is not /usr/bin/chromium.
import { preview } from 'vite';
import puppeteer from 'puppeteer-core';
import { mkdirSync } from 'node:fs';

const args = new Set(process.argv.slice(2));
const tag = [args.has('--webgl') && 'webgl', args.has('--reduced') && 'reduced', args.has('--mobile') && 'mobile']
  .filter(Boolean)
  .join('-') || 'default';
const out = `.verify/${tag}`;
mkdirSync(out, { recursive: true });

const server = await preview({ preview: { port: 4179, strictPort: true }, build: { outDir: '../site' } });
const url = `http://localhost:4179/${args.has('--webgl') ? '?webgl' : ''}`;

const browser = await puppeteer.launch({
  executablePath: process.env.CHROME_PATH || '/usr/bin/chromium',
  headless: 'new',
  args: ['--enable-unsafe-webgpu', '--enable-unsafe-swiftshader', '--use-angle=swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'],
});
const page = await browser.newPage();
const mobile = args.has('--mobile');
await page.setViewport(mobile ? { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true } : { width: 1440, height: 900 });
if (args.has('--reduced')) await page.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]);

const errors = [];
page.on('console', (m) => {
  if (m.type() === 'error') errors.push(m.text() + ' @ ' + (m.stackTrace()[0]?.url ?? '') + ':' + (m.stackTrace()[0]?.lineNumber ?? '') + ':' + (m.stackTrace()[0]?.columnNumber ?? ''));
  if (m.type() === 'warn' || m.type() === 'warning') console.log('  warn:', m.text().slice(0, 200));
});
page.on('pageerror', (e) => errors.push(e.stack || String(e)));

await page.evaluateOnNewDocument(() => {
  window.__lcp = 0;
  new PerformanceObserver((l) => {
    for (const e of l.getEntries()) window.__lcp = e.startTime;
  }).observe({ type: 'largest-contentful-paint', buffered: true });
});

await page.goto(url, { waitUntil: 'networkidle0', timeout: 60000 });
await new Promise((r) => setTimeout(r, 3500));
const lcp = await page.evaluate(() => window.__lcp);
const stage = await page.evaluate(() => document.documentElement.dataset.stage);
console.log(`[${tag}] stage=${stage} lcp=${Math.round(lcp)}ms (local, unthrottled)`);

const total = await page.evaluate(() => document.documentElement.scrollHeight - innerHeight);
const stops = Number(process.env.STOPS || 14);
for (let i = 0; i <= stops; i++) {
  const y = Math.round((total * i) / stops);
  await page.evaluate((y) => window.scrollTo(0, y), y);
  await new Promise((r) => setTimeout(r, 1300));
  await page.screenshot({ path: `${out}/${String(i).padStart(2, '0')}.png` });
}

await browser.close();
await server.close();
if (errors.length) {
  console.error(`[${tag}] console errors:\n  ` + errors.join('\n  '));
  process.exit(1);
}
console.log(`[${tag}] no console errors; screenshots in ${out}/`);
