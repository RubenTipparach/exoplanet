// Put the playable game in one folder, ready for GitHub Pages: the page as index.html and only the files it uses.
//   node tools/build_site.mjs [out folder, _site]
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
const out = process.argv[2] || '_site', list = JSON.parse(execFileSync('node', ['tools/mockups/publish_list.mjs', 'play'], { encoding: 'utf8' }));
fs.rmSync(out, { recursive: true, force: true }); let bytes = 0;
for (const f of list) { const to = path.join(out, f.as); fs.mkdirSync(path.dirname(to), { recursive: true }); fs.copyFileSync(f.path, to); bytes += fs.statSync(to).size; }
fs.writeFileSync(path.join(out, '.nojekyll'), ''); // or Pages would drop files it takes for templates
console.log(`${out}: ${list.length} files, ${(bytes / 1e6).toFixed(1)} MB`);
