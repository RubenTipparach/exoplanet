// Play one whole game through the page and keep its own log, for "Watch a playtest" on the start screen:
//   NODE_PATH=$(npm root -g) node tools/playtest/whole.mjs <game id in data/playtests.json>     writes docs/mockups/lib/watch/<id>.js
// The pilot plays the round the way a person does. Where it would hand back control, the plan says what comes next.
import fs from 'node:fs';
import { launch } from './driver.mjs';
import { Pilot } from './pilot.mjs';
const id = process.argv[2], most = Number(process.env.WHOLE_MIN || 25) * 60000, P0 = JSON.parse(fs.readFileSync('data/playtests.json')).games.find((x) => x.id === id), t0 = Date.now(), H = await launch({ width: 1280, height: 720, calm: true }); await H.start(P0.setup);
const P = new Pilot(H, { ...P0.plan }); let stuck = 0, turn = 0, s = await P.see();
while (!s.over && !s.out && Date.now() - t0 < most) {
  if (P0.march && s.turn >= P0.march && s.theirs.length) { const home = s.cities[0], t = s.theirs.slice().sort((a, b) => P.dist(a.k, home.k) - P.dist(b.k, home.k))[0]; if (P.plan.target !== t.k) P.plan.target = t.k; }
  const { why } = await P.turns(5, 40); s = await P.see(); stuck = s.turn === turn ? stuck + 1 : 0; turn = s.turn; console.log(id, 'turn', s.turn, Math.round((Date.now() - t0) / 1000) + 's', 'cities', s.cities.length, why || ''); if (stuck > 5) break;
}
const did = {}; for (const d of P.log) { const L = [...new Set(d.did.filter((x) => x.includes(': ')))].slice(0, 8); if (L.length) did[d.turn] = L; }
for (const d of P.log) for (const x of d.did) if (/Launched|together|sets off|a works|surveys|Space|fills up|Welcome|cannot reach/.test(x)) console.log(id, 'space', d.turn, x);
const text = await H.ev(() => { G.note(g); return G.saveLog(g); }), o = await H.ev(() => ({ turn: g.turn, ship: g.log.find((r) => r.acts.some((a) => a[0] === 'sky' && a[1] === me && a[2] === 'fly'))?.n, won: !!g.over && g.over.winner === me, winner: g.over ? facOf(g.over.winner).id : null, how: g.over ? g.over.how : g.players[me].out ? 'out' : 'stopped' })); fs.mkdirSync('docs/mockups/lib/watch', { recursive: true });
if (s.over || s.out) { const F = 'data/playtests.json', all = JSON.parse(fs.readFileSync(F)); all.games.find((x) => x.id === id).end = o; fs.writeFileSync(F, `{\n  "about": ${JSON.stringify(all.about)},\n  "games": [\n${all.games.map((x) => '    ' + JSON.stringify(x)).join(',\n')}\n  ]\n}\n`); fs.writeFileSync(`docs/mockups/lib/watch/${id}.js`, `// A whole game, played by tools/playtest/whole.mjs. Do not edit.\n(window.WATCH = window.WATCH || {})[${JSON.stringify(id)}] = ${JSON.stringify({ did, ...JSON.parse(text) })};\n`); } else fs.writeFileSync(process.env.S + `/${id}.unfinished.json`, text);
console.log(id, JSON.stringify(o), Math.round(text.length / 1024) + ' KB', H.errors?.length ? H.errors : ''); await H.close(); process.exit(0);
