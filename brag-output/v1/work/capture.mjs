// Usage: node capture.mjs stills t1,t2,...   |   node capture.mjs video <ffmpeg> <out.mp4>
import { chromium } from 'playwright';
import { spawn } from 'node:child_process';
import { pathToFileURL } from 'node:url';
import path from 'node:path';

const [mode, a1, a2] = process.argv.slice(2);
const FPS = 30, DUR = 22.2;
const browser = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium-1194/chrome-linux/chrome' });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
await page.goto(pathToFileURL(path.resolve('composition.html')).href, { waitUntil: 'networkidle' });
const fontsOk = await page.evaluate(async () => {
  const faces = [['Chakra Petch', 600], ['Chakra Petch', 500], ['JetBrains Mono', 400], ['JetBrains Mono', 600], ['Inter', 400], ['Inter', 600]];
  await Promise.all(faces.map(([f, w]) => document.fonts.load(`${w} 40px "${f}"`)));
  await document.fonts.ready;
  return faces.map(([f, w]) => [f, w, document.fonts.check(`${w} 40px "${f}"`)]);
});
console.log('fonts', JSON.stringify(fontsOk));

if (mode === 'stills') {
  for (const t of a1.split(',').map(Number)) {
    await page.evaluate((t) => window.render(t), t);
    await page.screenshot({ path: `stills/t${t.toFixed(2)}.png` });
  }
} else {
  const ff = spawn(a1, ['-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', a2], { stdio: ['pipe', 'inherit', 'inherit'] });
  const N = Math.round(DUR * FPS);
  for (let f = 0; f < N; f++) {
    await page.evaluate((t) => window.render(t), f / FPS);
    const buf = await page.screenshot({ type: 'jpeg', quality: 95 });
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    if (f % 60 === 0) console.log('frame', f, '/', N);
  }
  ff.stdin.end();
  await new Promise((r) => ff.on('close', r));
}
await browser.close();
