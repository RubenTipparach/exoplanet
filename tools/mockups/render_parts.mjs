// Render every workshop part to a transparent thumbnail, docs/mockups/ui/parts/<id>.png (264 x 182, shown at half
// size). The workshop page's own builders draw them, so a thumbnail can never differ from the part.
//   NODE_PATH=$(npm root -g) node tools/mockups/render_parts.mjs
import { createRequire } from 'node:module';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright'), root = path.resolve('docs/mockups'), out = path.join(root, 'ui/parts'); fs.mkdirSync(out, { recursive: true });
const server = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(root) || !fs.existsSync(f)) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css' }[path.extname(f)] || 'image/png' }).end(fs.readFileSync(f)); }); await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
const browser = await chromium.launch({ proxy: process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY, bypass: '127.0.0.1' } : undefined, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), page = await browser.newPage({ viewport: { width: 500, height: 400 } }); page.on('pageerror', (e) => { console.error(e.message); process.exitCode = 1; });
await page.goto(`http://127.0.0.1:${server.address().port}/workshop.html`); await page.waitForFunction(() => window.MOCKUP_READY); await page.evaluate(() => { S.paused = true; });
for (const { id } of JSON.parse(fs.readFileSync('data/components.json')).components) { const url = await page.evaluate((i) => window.renderPart(i), id); fs.writeFileSync(path.join(out, id + '.png'), Buffer.from(url.split(',')[1], 'base64')); }
await browser.close(); server.close(); console.log('parts', fs.readdirSync(out).length);
