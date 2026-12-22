// Screenshot a mockup page headless, one PNG per named shot, for looking at before it is shown
// (threejs-mockups skill). The page sets window.MOCKUP_SHOTS = { name: () => setView } and
// window.MOCKUP_READY = true (docs/mockups/lib/template.html). Fails on a console error or a page that
// never becomes ready. Serves docs/mockups over http so textures load. Three sizes: desktop, phone, portrait.
// SHOOT_MOVIE=1 shoots what a phone opens on: movie mode, with no 3D running.
// After Crab Breeze tools/mockups/shoot.mjs (69ce196).
//
//   NODE_PATH=$(npm root -g) node tools/mockups/shoot.mjs docs/mockups/<page>.html docs/screenshots/mockups [only,names]
import { createRequire } from 'node:module';
import path from 'node:path';
import fs from 'node:fs';
import http from 'node:http';

const { chromium } = createRequire(import.meta.url)('playwright'); // global install: run with NODE_PATH=$(npm root -g)

const [target, outDir, only] = process.argv.slice(2);
if (!target || !outDir) {
  console.error('usage: node tools/mockups/shoot.mjs <page.html|url> <out dir> [only,names]');
  process.exit(2);
}
// SHOOT_SIZES=desktop (a comma list) shoots only those sizes, for a page that is desktop-only for now.
const SIZES = [
  ['desktop', { width: 1920, height: 1080 }],
  ['phone', { width: 844, height: 390 }],
  ['portrait', { width: 390, height: 844 }],
].filter(([n]) => !process.env.SHOOT_SIZES || process.env.SHOOT_SIZES.split(',').includes(n));
const pageName = path.basename(target).replace(/\.html$/, '') || 'page';
fs.mkdirSync(outDir, { recursive: true });

const proxy = process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY, bypass: 'localhost,127.0.0.1' } : undefined;
// The 2D canvas stays on the CPU: on the software GPU every toDataURL of a painted piece reads back from swiftshader, and
// a page of painted skins took over four minutes to load (2026-11-07); WebGL still runs on swiftshader.
const browser = await chromium.launch({ proxy, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-accelerated-2d-canvas'] });
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.mp4': 'video/mp4' }, root = path.dirname(path.resolve(target));
const server = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(root) || !fs.existsSync(f)) { r.writeHead(404).end(); return; } r.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }).end(fs.readFileSync(f)); });
await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
const wait = Number(process.env.SHOOT_WAIT || 1500);
let errors = 0;
for (const [sizeName, viewport] of SIZES) {
  const page = await browser.newPage({ viewport });
  page.on('console', (m) => { if (m.type() === 'error') { errors++; console.log('console:', m.text()); } });
  page.on('pageerror', (e) => { errors++; console.log('pageerror:', e.message); });
  await page.goto(/^https?:/.test(target) ? target : `http://127.0.0.1:${server.address().port}/${path.basename(target)}${process.env.SHOOT_MOVIE ? '#movie' : '?live&awake'}`, { timeout: 240000 });
  await page.waitForFunction(() => window.MOCKUP_READY, null, { timeout: 240000 });
  const names = await page.evaluate(() => Object.keys(window.MOCKUP_SHOTS || {}));
  for (const name of names.length ? names : ['default']) {
    if (only && !only.split(',').includes(name)) continue;
    await page.evaluate((n) => window.MOCKUP_SHOTS?.[n]?.(), name);
    await page.waitForTimeout(wait);
    const file = path.join(outDir, `${pageName}-${name}-${sizeName}.png`);
    await page.screenshot({ path: file, timeout: 180000 });
    console.log('shot', file);
  }
  await page.close();
}
await browser.close();
server.close();
if (errors) {
  console.error(`${errors} console error(s)`);
  process.exit(1);
}
