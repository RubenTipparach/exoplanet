// Put the playable game in one folder, ready for GitHub Pages or Fly.io: the page as index.html and only the files it uses. Each
// script and style is asked for by its contents (?v=), so a new deploy is never mixed with old files, and version.json tells hot.js.
//   node tools/build_site.mjs [out folder, _site]
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
const out = process.argv[2] || '_site', list = JSON.parse(execFileSync('node', ['tools/mockups/publish_list.mjs', 'play'], { encoding: 'utf8' }));
fs.rmSync(out, { recursive: true, force: true }); let bytes = 0;
for (const f of list) { const to = path.join(out, f.as); fs.mkdirSync(path.dirname(to), { recursive: true }); fs.copyFileSync(f.path, to); bytes += fs.statSync(to).size; }
const sum = (L) => { const h = createHash('sha256'); for (const f of L) h.update(f).update(fs.readFileSync(path.join(out, f))); return h.digest('hex').slice(0, 12); }, code = list.map((f) => f.as).filter((f) => /\.(js|css|html)$/.test(f)).sort(), version = { id: sum(code).slice(0, 7) }, built = new Date().toISOString();
const page = path.join(out, 'index.html'); fs.writeFileSync(page, fs.readFileSync(page, 'utf8').replace(/(src|href)="(lib\/[^"?]+)"/g, (_, a, f) => `${a}="${f}?v=${sum([f])}"`).replace('<meta charset="utf-8">', `<meta charset="utf-8"><meta name="version" content="${version.id}" data-built="${built}">`)); fs.writeFileSync(path.join(out, 'version.json'), JSON.stringify(version));
fs.writeFileSync(path.join(out, '.nojekyll'), ''); // or Pages would drop files it takes for templates
console.log(`${out}: ${list.length} files, ${(bytes / 1e6).toFixed(1)} MB`);
