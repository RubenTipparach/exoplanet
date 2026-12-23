// Render every unit to a transparent picture, docs/mockups/ui/units/<id>.png (384 x 264), with the page's own models, so a
// picture can never differ from the unit. Give ids to render only those. Prints the heaviest unit.
//   NODE_PATH=$(npm root -g) node tools/mockups/render_units.mjs [id ...]
import { createRequire } from 'node:module';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright'), root = path.resolve('docs/mockups'), out = path.join(root, 'ui/units'); fs.mkdirSync(out, { recursive: true });
const server = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(root) || !fs.existsSync(f)) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css' }[path.extname(f)] || 'image/png' }).end(fs.readFileSync(f)); }); await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
const browser = await chromium.launch({ proxy: process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY, bypass: '127.0.0.1' } : undefined, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), page = await browser.newPage({ viewport: { width: 500, height: 400 } }); page.on('pageerror', (e) => { console.error(e.message); process.exitCode = 1; });
await page.goto(`http://127.0.0.1:${server.address().port}/units.html?live`); await page.waitForFunction(() => window.MOCKUP_READY); await page.evaluate(() => { S.paused = true; }); const only = process.argv.slice(2), tri = {};
for (const { id } of JSON.parse(fs.readFileSync('data/units.json')).units) { if (only.length && !only.includes(id)) continue; const [url, t] = await page.evaluate((i) => window.renderUnit(i), id); tri[id] = Math.round(t); fs.writeFileSync(path.join(out, id + '.png'), Buffer.from(url.split(',')[1], 'base64')); }
await browser.close(); server.close(); console.log(Object.keys(tri).length, 'units; triangles', Object.entries(tri).sort((a, b) => b[1] - a[1]).slice(0, 5).map((x) => x.join(' ')).join(', '));
