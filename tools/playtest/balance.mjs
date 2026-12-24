// Computer against computer, with no page: what each people makes by a given turn, and who wins how.
//   node tools/playtest/balance.mjs <worlds, comma> <maps> <level> <size> [last turn] [first,last faction number]
import { createRequire } from 'node:module';
import { readFileSync, readdirSync } from 'node:fs';
const need = createRequire(import.meta.url), G = need('../../docs/mockups/lib/game.js'), C = need('../../docs/mockups/lib/core.js'), D = {}; for (const f of readdirSync('data').filter((f) => f.endsWith('.json'))) D[f.slice(0, -5)] = JSON.parse(readFileSync('data/' + f, 'utf8'));
const [ws, maps = '3', level = 'even', size = 'standard', last = '250', part = '0,99'] = process.argv.slice(2), facs = D.factions.factions.map((f) => f.id), T = D.game, rows = [], t0 = Date.now(), marks = [20, 40, 60, 100, 150];
for (const world of ws.split(',')) for (let m = 1; m <= +maps; m++) for (let i = +part.split(',')[0]; i < Math.min(facs.length, +part.split(',')[1]); i++) {
  if (Date.now() - t0 > 100000) break; const w = D.worlds.worlds.find((x) => x.name === world), s = T.sizes[size], seed = w.setting.seed + (m - 1) * 7919, factions = Array.from({ length: s.rivals + 1 }, (_, n) => facs[(i + n * [1, 3, 5][m % 3]) % facs.length]); if (new Set(factions).size < factions.length) continue; const g = G.create(D, { world, seed, cols: s.cols, rows: s.rows, level, factions, human: -1 }), at = factions.map(() => ({})); let lost = 0;
  while (!g.over && g.turn < +last) { for (const p of g.players) { if (p.out) continue; G.begin(g, p.id); for (const e of G.think(g, p.id)); if (g.over) break; } if (marks.includes(g.turn)) g.players.forEach((p) => { at[p.id][g.turn] = [Math.round(G.income(g, p.id).industry), Math.round(G.income(g, p.id).science), G.citiesOf(g, p.id).length, Math.max(0, ...G.citiesOf(g, p.id).map((c) => c.strain | 0))]; }); G.round(g); }
  rows.push({ world, cls: w.setting.class, m, factions, turn: g.turn, winner: g.over ? factions[g.over.winner] : null, how: g.over && g.over.how, at, out: factions.filter((f, i) => g.players[i].out) });
}
console.log(rows.length, 'games in', Date.now() - t0, 'ms');
for (const f of facs) { const mine = rows.filter((r) => r.factions.includes(f)), med = (L) => L.sort((a, b) => a - b)[L.length >> 1]; console.log(f.padEnd(11), 'games', mine.length, 'won', mine.filter((r) => r.winner === f).length, '| industry, science, cities, strain at', marks.map((t) => { const v = mine.map((r) => r.at[r.factions.indexOf(f)][t]).filter(Boolean); return v.length ? `T${t}: ${[0, 1, 2, 3].map((i) => med(v.map((x) => x[i]))).join('/')}` : ''; }).join('  ')); }
const by = {}; rows.forEach((r) => { const k = `${r.winner} ${r.how}`; (by[k] = by[k] || []).push(r.turn); }); for (const k in by) console.log(k, by[k].sort((a, b) => a - b).join(' '));
