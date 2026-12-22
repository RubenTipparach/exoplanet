// The leaders' small portraits (people/<faction>.webp), taken from the live figures on the Factions page.
//   NODE_PATH=$(npm root -g) node tools/mockups/portraits.mjs
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os';
const { chromium } = createRequire(import.meta.url)('playwright'), root = path.resolve('docs/mockups'), T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css' };
const server = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(root) || !fs.existsSync(f)) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }).end(fs.readFileSync(f)); }); await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
const browser = await chromium.launch({ proxy: process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY, bypass: 'localhost,127.0.0.1' } : undefined, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), page = await browser.newPage({ viewport: { width: 640, height: 640 } });
await page.goto(`http://127.0.0.1:${server.address().port}/factions.html?awake`); await page.waitForFunction(() => window.MOCKUP_READY); await page.addStyleTag({ content: 'body>*:not(#stage),#stage>div,#stage>p{display:none!important}#stage{inset:0!important}' });
for (const id of JSON.parse(fs.readFileSync('data/factions.json')).factions.map((f) => f.id)) { await page.evaluate((n) => window.MOCKUP_SHOTS[n + '-face'](), id); const t = path.join(os.tmpdir(), `${id}.png`); await page.screenshot({ path: t }); execFileSync('python3', ['-c', `from PIL import Image; Image.open(${JSON.stringify(t)}).convert("RGB").crop((60, 0, 580, 520)).resize((256, 256), Image.LANCZOS).save("docs/mockups/people/${id}.webp", quality=88, method=6)`]); console.log(id); }
await browser.close(); server.close();
