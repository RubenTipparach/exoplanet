// The files a mockup page needs, as the list the artifact publish tool takes: node tools/mockups/publish_list.mjs terrain
import fs from 'node:fs';
import path from 'node:path';
const D = path.resolve('docs/mockups'), page = process.argv[2] + '.html', html = fs.readFileSync(`${D}/${page}`, 'utf8'), out = new Set([...html.matchAll(/(?:src|href)="((?:lib|ui|people|shots)\/[^"]+)"/g)].map((m) => m[1])); let text = html;
for (const f of out) if (!/(data|unit_pics)\.js$|skins\.css$/.test(f)) text += fs.readFileSync(`${D}/${f}`, 'utf8');
for (const m of text.matchAll(/(?:\.\.\/)?((?:ui|people|shots)\/(?:[\w-]+\/)*)([\w-]*(?:\$\{[^}]*\})?[\w-]*)\.(png|jpg|webp|glb)/g)) { const all = fs.readdirSync(`${D}/${m[1]}`).filter((f) => f.endsWith(m[3])); for (const f of all) if (m[2].includes('$') ? f.startsWith(m[2].split('$')[0]) && (/^still/.test(m[2]) || !/^still/.test(f)) : f === `${m[2]}.${m[3]}`) out.add(m[1] + f); }
if (/lib\/watch\//.test(text)) for (const f of fs.readdirSync(`${D}/lib/watch`)) out.add('lib/watch/' + f);
if (/Movie\.gate/.test(html)) for (const f of fs.readdirSync(`${D}/film`)) if (f.startsWith(process.argv[2] + '-')) out.add('film/' + f);
console.log(JSON.stringify([{ as: 'index.html', path: `${D}/${page}` }, ...[...out].sort().map((f) => ({ as: f, path: `${D}/${f}` }))]));
