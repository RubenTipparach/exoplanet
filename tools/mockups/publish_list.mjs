// The files a mockup page needs, as the list the artifact publish tool takes: node tools/mockups/publish_list.mjs terrain
import fs from 'node:fs';
import path from 'node:path';
import { gltfPieces, gltfText } from './gltf_text.mjs';
const D = path.resolve('docs/mockups'), page = process.argv[2] + '.html', html = fs.readFileSync(`${D}/${page}`, 'utf8'), out = new Set([...html.matchAll(/(?:src|href)="((?:lib|ui|people|shots)\/[^"]+)"/g)].map((m) => m[1])); let text = html;
for (const f of out) if (!/(data|unit_pics|district_pics)\.js$|skins\.css$/.test(f)) text += fs.readFileSync(`${D}/${f}`, 'utf8');
if ((text.match(/\bUI\.face\(|\bface\(f/g) || []).length === 0) text = text.replace(/^  function face\(id, wide\).*$/m, '');          // a page that shows no leader needs none of their pictures
for (const m of text.matchAll(/(?:\.\.\/)?((?:ui|people|shots)\/(?:[\w-]+\/)*)([\w-]*(?:\$\{[^}]*\})?[\w-]*)\.(png|jpg|webp|glb)/g)) { const all = fs.readdirSync(`${D}/${m[1]}`).filter((f) => f.endsWith(m[3])); for (const f of all) if (m[2].includes('$') ? f.startsWith(m[2].split('$')[0]) && (/^still/.test(m[2]) || !/^still/.test(f)) : f === `${m[2]}.${m[3]}`) out.add(m[1] + f); }
if (out.has('lib/leader3d.js')) for (const d of ['people/', 'people/2/', 'people/wall/']) for (const f of fs.readdirSync(`${D}/${d}`)) if (/\.(glb|webp)$/.test(f)) out.add(d + f);          // the live leaders, whose names are put together in script
if (/lib\/watch\//.test(text)) for (const f of fs.readdirSync(`${D}/lib/watch`)) out.add('lib/watch/' + f);
if (/Movie\.gate/.test(html)) for (const f of fs.readdirSync(`${D}/film`)) if (f.startsWith(process.argv[2] + '-')) out.add('film/' + f);
/** Models the artifact host cannot review as one file, so visitors would be shut out: these go out in pieces. */
const IN_PIECES = ['people/remade.glb'];
const put = (as, data) => { const to = path.resolve('.cache/publish', as); fs.mkdirSync(path.dirname(to), { recursive: true }); fs.writeFileSync(to, data); return { as, path: to }; };
/** A .glb goes out as text: visitors on a public link are not sent the binary. */
function file(f) {
  if (!f.endsWith('.glb')) return [{ as: f, path: `${D}/${f}` }]; const as = f.replace(/glb$/, 'gltf.json'), glb = fs.readFileSync(`${D}/${f}`); if (!IN_PIECES.includes(f)) return [put(as, gltfText(glb))];
  const { text, files } = gltfPieces(glb, path.basename(f, '.glb')); return [put(as, text), ...files.map((p) => put(`${path.dirname(f)}/${p.name}`, p.data))];
}
console.log(JSON.stringify([{ as: 'index.html', path: `${D}/${page}` }, ...[...out].sort().flatMap(file)]));
