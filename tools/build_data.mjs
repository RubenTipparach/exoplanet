// Write docs/mockups/lib/data.js from data/*.json, so the pages and the game read one copy. `--check` fails if stale.
import fs from 'node:fs';
const files = ['worlds', 'world_classes', 'factions', 'units', 'techs', 'districts', 'leader_moves', 'movement', 'combat', 'game', 'wild', 'wonders', 'pioneers', 'space', 'space_techs', 'playtests'];
const data = Object.fromEntries(files.map((f) => [f, JSON.parse(fs.readFileSync(`data/${f}.json`, 'utf8'))]));
const text = '// Written by tools/build_data.mjs from data/*.json. Never edited by hand.\nwindow.EXO_DATA = ' + JSON.stringify(data) + ';\n', out = 'docs/mockups/lib/data.js';
if (process.argv.includes('--check')) { if (fs.readFileSync(out, 'utf8') !== text) { console.error(out + ' is stale: run node tools/build_data.mjs'); process.exit(1); } } else fs.writeFileSync(out, text);
