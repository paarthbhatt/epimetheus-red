// Headless check of the built site: serves gtm/site/ via `vite preview`, loads every
// page, scrolls it, and fails on console errors, broken internal links, a missing or
// duplicate h1, images without alt, or horizontal overflow. Screenshots go to .verify/.
// 3D: pages in ACCENTED must end on a live stage (webgpu, or webgl2 under --webgl) with
// a canvas mounted; under --reduced every page must render with no canvas at all.
// Usage: npm run verify [-- --webgl] [-- --reduced] [-- --mobile] [-- --page=home]
// Needs a local Chromium; set CHROME_PATH if it is not /usr/bin/chromium.
import { preview } from 'vite';
import puppeteer from 'puppeteer-core';
import { mkdirSync } from 'node:fs';

const PAGES = {
  home: '',
  platform: 'platform/',
  how: 'how-it-works/',
  research: 'research/',
  teardown: 'research/supportbot-teardown/',
  assessment: 'assessment/',
  about: 'about/',
};

// Pages that carry a 3D layer: Home's hero stage, and one ambient accent per sub-page.
// Below 900px the hero accents (platform, how, research, about) are off by design.
const ACCENTED = new Set(['home', 'platform', 'how', 'research', 'assessment', 'about']);
const MOBILE_ACCENTED = new Set(['home', 'assessment']);

const argv = process.argv.slice(2);
const args = new Set(argv);
const only = argv.find((a) => a.startsWith('--page='))?.slice(7);
const tag = [args.has('--webgl') && 'webgl', args.has('--reduced') && 'reduced', args.has('--mobile') && 'mobile']
  .filter(Boolean)
  .join('-') || 'default';
const out = `.verify/${tag}`;
mkdirSync(out, { recursive: true });

const port = 4179;
const origin = `http://localhost:${port}/`;
const server = await preview({ preview: { port, strictPort: true }, build: { outDir: '../site' } });

const browser = await puppeteer.launch({
  executablePath: process.env.CHROME_PATH || '/usr/bin/chromium',
  headless: 'new',
  args: ['--enable-unsafe-webgpu', '--enable-unsafe-swiftshader', '--use-angle=swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'],
});
const mobile = args.has('--mobile');
const failures = [];
const links = new Set();

for (const [name, path] of Object.entries(PAGES)) {
  if (only && only !== name) continue;
  const page = await browser.newPage();
  await page.setViewport(mobile ? { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true } : { width: 1440, height: 900 });
  if (args.has('--reduced')) await page.emulateMediaFeatures([{ name: 'prefers-reduced-motion', value: 'reduce' }]);

  const errors = [];
  page.on('console', (m) => {
    const where = m.stackTrace()[0];
    if (m.type() === 'error') errors.push(`${m.text()} @ ${where?.url ?? ''}:${where?.lineNumber ?? ''}`);
    if (m.type() === 'warn' || m.type() === 'warning') console.log(`  [${name}] warn:`, m.text().slice(0, 200));
  });
  page.on('pageerror', (e) => errors.push(e.stack || String(e)));
  page.on('requestfailed', (r) => errors.push(`request failed: ${r.url()} (${r.failure()?.errorText})`));
  page.on('response', (r) => {
    if (r.status() >= 400 && r.url().startsWith(origin)) errors.push(`HTTP ${r.status()}: ${r.url()}`);
  });

  await page.evaluateOnNewDocument(() => {
    window.__lcp = 0;
    new PerformanceObserver((l) => {
      for (const e of l.getEntries()) window.__lcp = e.startTime;
    }).observe({ type: 'largest-contentful-paint', buffered: true });
  });

  const url = origin + path + (args.has('--webgl') ? '?webgl' : '');
  await page.goto(url, { waitUntil: 'networkidle0', timeout: 60000 });
  await new Promise((r) => setTimeout(r, name === 'home' ? 3500 : 1200));

  const facts = await page.evaluate(() => ({
    lcp: window.__lcp,
    stage: document.documentElement.dataset.stage ?? '-',
    h1: document.querySelectorAll('h1').length,
    noAlt: [...document.images].filter((i) => !i.hasAttribute('alt')).map((i) => i.src),
    overflow: document.documentElement.scrollWidth - innerWidth,
    links: [...document.querySelectorAll('a[href]')].map((a) => a.href),
    title: document.title,
  }));
  console.log(`[${tag}] ${name}: lcp=${Math.round(facts.lcp)}ms stage=${facts.stage} h1=${facts.h1}`);
  if (facts.h1 !== 1) errors.push(`expected exactly one h1, found ${facts.h1}`);
  if (facts.noAlt.length) errors.push(`images without alt: ${facts.noAlt.join(', ')}`);
  if (facts.overflow > 1) errors.push(`horizontal overflow of ${facts.overflow}px`);
  facts.links.filter((l) => l.startsWith(origin)).forEach((l) => links.add(l.split('#')[0]));

  const total = await page.evaluate(() => document.documentElement.scrollHeight - innerHeight);
  const stops = name === 'home' ? Number(process.env.STOPS || 18) : Math.min(10, Math.max(3, Math.ceil(total / 900)));
  for (let i = 0; i <= stops; i++) {
    const y = Math.round((total * i) / stops);
    await page.evaluate((y) => window.scrollTo(0, y), y);
    await new Promise((r) => setTimeout(r, name === 'home' ? 1200 : 500));
    await page.screenshot({ path: `${out}/${name}-${String(i).padStart(2, '0')}.png` });
  }
  const late = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  if (late > 1) errors.push(`horizontal overflow of ${late}px after scrolling`);

  // 3D contract. Accents mount lazily near the viewport, so check after the scroll pass.
  const reduced = args.has('--reduced');
  const expect3D = !reduced && (mobile ? MOBILE_ACCENTED : ACCENTED).has(name);
  if (expect3D) {
    await page
      .waitForFunction(() => ['webgpu', 'webgl2'].includes(document.documentElement.dataset.stage), { timeout: 30000 })
      .catch(() => {});
  }
  const end = await page.evaluate(() => ({
    stage: document.documentElement.dataset.stage ?? '-',
    canvases: document.querySelectorAll('canvas').length,
  }));
  console.log(`[${tag}] ${name}: stage after scroll=${end.stage} canvases=${end.canvases}`);
  if (expect3D) {
    const want = args.has('--webgl') ? ['webgl2'] : ['webgpu', 'webgl2'];
    if (!want.includes(end.stage)) errors.push(`expected a live 3D stage (${want.join('/')}), got ${end.stage}`);
    if (!end.canvases) errors.push('expected a 3D canvas, found none');
  }
  if (reduced) {
    if (end.canvases) errors.push(`reduced motion must render no 3D, found ${end.canvases} canvas`);
    if (!['poster', 'static', '-'].includes(end.stage)) errors.push(`reduced motion stage should be static, got ${end.stage}`);
  }

  if (errors.length) failures.push(`${name}:\n    ${errors.join('\n    ')}`);
  await page.close();
}

// Every same-origin link on every page must resolve.
for (const l of links) {
  const res = await fetch(l);
  if (!res.ok) failures.push(`broken link: ${l} -> ${res.status}`);
}
console.log(`[${tag}] checked ${links.size} internal links`);

await browser.close();
await server.close();
if (failures.length) {
  console.error(`[${tag}] FAILED\n  ` + failures.join('\n  '));
  process.exit(1);
}
console.log(`[${tag}] all pages clean; screenshots in ${out}/`);
