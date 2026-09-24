// Renders the static poster (public/brand/poster.webp) from the real hero scene:
// the helmet held ignited and centred via ?poster, on the WebGL2 backend.
// Usage: npm run build && npm run poster && npm run build
// Needs a local Chromium (CHROME_PATH) and ImageMagick (`magick`) for the WebP encode.
import { preview } from 'vite';
import puppeteer from 'puppeteer-core';
import { execFileSync } from 'node:child_process';

const server = await preview({ preview: { port: 4182, strictPort: true }, build: { outDir: '../site' } });
const browser = await puppeteer.launch({
  executablePath: process.env.CHROME_PATH || '/usr/bin/chromium',
  headless: 'new',
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox'],
});
const page = await browser.newPage();
await page.setViewport({ width: 1600, height: 1200 });
await page.goto('http://localhost:4182/?webgl&poster', { waitUntil: 'networkidle0', timeout: 60000 });
await page.waitForFunction(() => document.documentElement.dataset.stage === 'webgl2', { timeout: 30000 });
await new Promise((r) => setTimeout(r, 4000));
await page.screenshot({ path: '.verify/poster.png', clip: { x: 300, y: 50, width: 1000, height: 1000 } });
await browser.close();
await server.close();
// Feather the square into transparency so the poster sits on any dark section.
execFileSync('magick', [
  '.verify/poster.png', '-resize', '1200x1200',
  '(', '-size', '1200x1200', 'radial-gradient:white-black', '-level', '0%,72%', ')',
  '-alpha', 'off', '-compose', 'CopyOpacity', '-composite',
  '-quality', '82', 'public/brand/poster.webp',
]);
console.log('wrote public/brand/poster.webp');
