// The leaders' small portraits (people/<faction>.webp, people/2/ for the second set) and the wider ones on the compare wall
// (people/wall/<faction>-<set>.webp), taken from the live figures on the Factions page.
//   NODE_PATH=$(npm root -g) node tools/mockups/portraits.mjs [1 or 2 [faction ...]]
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import os from 'node:os';
const { chromium } = createRequire(import.meta.url)('playwright'), root = path.resolve('docs/mockups'), T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css' };
const server = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(root) || !fs.existsSync(f)) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }).end(fs.readFileSync(f)); }); await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
const browser = await chromium.launch({ proxy: process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY, bypass: 'localhost,127.0.0.1' } : undefined, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), page = await browser.newPage({ viewport: { width: 640, height: 640 } });
await page.goto(`http://127.0.0.1:${server.address().port}/factions.html?awake`); await page.waitForFunction(() => window.MOCKUP_READY); await page.addStyleTag({ content: 'body>*:not(#stage),#stage>div,#stage>p{display:none!important}#stage{inset:0!important}' });
const crop = (from, box, size, to) => execFileSync('python3', ['-c', 'import sys; from PIL import Image; a = sys.argv; b = [int(x) for x in a[2].split(",")]; w = [int(x) for x in a[3].split(",")]; Image.open(a[1]).convert("RGB").crop(b).resize(w, Image.LANCZOS).save(a[4], quality=88, method=6)', from, box, size, to]);
const { second } = JSON.parse(fs.readFileSync('data/leader_moves.json')); fs.mkdirSync('docs/mockups/people/wall', { recursive: true });
for (const set of process.argv[2] ? [+process.argv[2]] : [1, 2]) for (const id of JSON.parse(fs.readFileSync('data/factions.json')).factions.filter((f) => !f.leader.masked).map((f) => f.id).filter((id) => set === 1 || second[id]).filter((x) => process.argv.length < 4 || process.argv.slice(3).includes(x))) {
  const t = path.join(os.tmpdir(), `${id}-${set}.png`), shot = async (near) => { await page.evaluate(([id, set, near]) => window.LEADER_POSE(id, set, near), [id, set, near]); await page.screenshot({ path: t }); };
  await shot(1); crop(t, '60,0,580,520', '256,256', `docs/mockups/people/${set === 2 ? '2/' : ''}${id}.webp`); await shot(0.62); crop(t, '64,0,576,640', '480,600', `docs/mockups/people/wall/${id}-${set}.webp`); console.log(set, id);
}
await browser.close(); server.close();
