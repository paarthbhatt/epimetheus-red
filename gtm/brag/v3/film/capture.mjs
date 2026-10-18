// Usage: node capture.mjs stills t1,t2,...  |  node capture.mjs video <ffmpeg> <out.mp4> [from] [to]
// Serves this folder over http (ES modules + importmap), drives window.renderFrame(t) and
// captures each composited frame (WebGL canvas + HTML type layer).
import { chromium } from 'playwright';
import { spawn } from 'node:child_process';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';

const [mode, a1, a2, a3, a4] = process.argv.slice(2);
const FPS = 30, DUR = 40.8;
const root = path.resolve('.');
const types = {
  '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png',
  '.jpg': 'image/jpeg', '.json': 'application/json', '.woff2': 'font/woff2', '.ogg': 'audio/ogg',
};
const server = http.createServer((req, res) => {
  const f = path.join(root, decodeURIComponent(req.url.split('?')[0]));
  if (!f.startsWith(root) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(res);
}).listen(0);
const port = server.address().port;

const executablePath = process.env.CHROME_PATH || '/usr/bin/chromium';
const browser = await chromium.launch({ executablePath,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
const errors = [];
page.on('console', (m) => { if (m.type() === 'error') { errors.push(`console: ${m.text()}`); console.log('[page]', m.text()); } });
page.on('pageerror', (e) => { errors.push(`pageerror: ${e.message}`); console.log('[pageerror]', e.message); });
await page.goto(`http://127.0.0.1:${port}/index.html`);
await page.waitForFunction(() => window.ready, null, { timeout: 120000 });
await page.evaluate(async () => { await window.ready;
  await Promise.all([['Chakra Petch', 600], ['JetBrains Mono', 400], ['Inter', 400]].map(([f, w]) => document.fonts.load(`${w} 40px "${f}"`))); });
const frame = async (t) => { await page.evaluate((t) => window.renderFrame(t), t); };

if (mode === 'stills') {
  fs.mkdirSync('stills', { recursive: true });
  for (const t of a1.split(',').map(Number)) {
    const t0 = Date.now(); await frame(t); await page.screenshot({ path: `stills/t${t.toFixed(2)}.png` });
    console.log('still', t, Date.now() - t0, 'ms');
  }
} else {
  const from = Math.round((+a3 || 0) * FPS), to = Math.round((+a4 || DUR) * FPS);
  const ff = spawn(a1, ['-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', a2], { stdio: ['pipe', 'ignore', 'inherit'] });
  const t0 = Date.now();
  for (let f = from; f < to; f++) {
    await frame(f / FPS);
    const buf = await page.screenshot({ type: 'jpeg', quality: 94 });
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if (f % 30 === 0) console.log('frame', f, '/', to, `${((Date.now() - t0) / (f - from + 1)).toFixed(0)} ms/f`);
  }
  ff.stdin.end(); await new Promise((r) => ff.on('close', r));
}
// WebGPU teardown can leave Chromium waiting on SwiftShader in the sandbox. The
// frames/video are already flushed at this point, so bound cleanup and exit rather
// than leaving the capture process alive after a successful render.
await Promise.race([
  browser.close().catch(() => {}),
  new Promise((resolve) => setTimeout(resolve, 2000)),
]);
server.close();
if (errors.length) {
  console.error(`capture failed with ${errors.length} page error(s)`);
  process.exit(1);
}
process.exit(0);
