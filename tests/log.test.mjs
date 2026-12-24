import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
const need = createRequire(import.meta.url), G = need('../docs/mockups/lib/game.js'), C = need('../docs/mockups/lib/core.js');
const data = Object.fromEntries(['worlds', 'world_classes', 'factions', 'units', 'techs', 'districts', 'movement', 'combat', 'game'].map((f) => [f, JSON.parse(readFileSync(new URL(`../data/${f}.json`, import.meta.url)))]));
const world = (cls) => data.worlds.worlds.find((w) => w.setting.class === cls);
const start = (cls, factions, more = {}) => G.create(data, { world: world(cls).name, seed: world(cls).setting.seed, cols: 26, rows: 17, level: 'even', factions, human: -1, ...more });
// ---- Taking orders back, and the log
const play = (g, to = Infinity) => { while (!g.over && g.turn < to) { for (const p of g.players) { G.begin(g, p.id); for (const e of G.think(g, p.id)) assert.ok(e.t); if (g.over) return g; } G.round(g); } return g; };
const roomy = (g, u) => g.map.near(G.tile(g, u)).find((t) => G.path(g, u, t) && !G.unitAt(g, t));
test('an order that shows nothing new can be undone and done again', () => {
  const g = start('temperate', ['charter', 'watch']), u = G.unitsOf(g, 0).find((x) => G.armed(g, x)), was = G.mark(g, 0); u.goal = roomy(g, u).k; assert.equal(G.lasting(g, was), null); const after = G.save(g); G.restore(g, was.text); assert.equal(G.save(g), was.text); assert.equal(g.units.find((x) => x.id === u.id).goal, null); G.restore(g, after); assert.equal(G.save(g), after);
  const m = G.mark(g, 0), c = G.found(g, G.unitsOf(g, 0)[0]); assert.ok(c); assert.ok(g.land.size); G.restore(g, m.text); assert.equal(g.cities.length, 0); assert.equal(g.land.size, 0); assert.equal(G.unitsOf(g, 0).length, 3);
});
test('a fight, a ruin, new ground and a turn cannot be undone, even ground known but out of sight', () => {
  const g = start('temperate', ['charter', 'watch']), u = G.unitsOf(g, 0).find((x) => G.armed(g, x)), p = g.players[0]; let was = G.mark(g, 0); g.fights++; assert.match(G.lasting(g, was), /fight/); was = G.mark(g, 0); p.ruins.push('x'); assert.match(G.lasting(g, was), /ruin/); was = G.mark(g, 0); g.turn++; assert.match(G.lasting(g, was), /turn/);
  const c = G.found(g, G.unitsOf(g, 1)[0]); was = G.mark(g, 0); c.owner = 0; assert.match(G.lasting(g, was), /taken city/); c.owner = 1;
  g.map.list.forEach((t) => p.known.add(t.k)); was = G.mark(g, 0); u.k = g.map.list.find((t) => !t.out && !t.liquid && C.distance(t, G.tile(g, u)) > 8).k; G.look(g, 0); assert.match(G.lasting(g, was), /sights/);
});
test('the log holds every turn, shows only what was known then, and survives a save', () => {
  const g = play(start('temperate', ['charter', 'watch']), 60); g.setup.human = 0; assert.equal(g.log.length, 59); const r = G.recall(g, 40), early = G.recall(g, 5); assert.equal(r.turn, 41); assert.ok(early.known.size < r.known.size); assert.ok(r.units.every((u) => u.owner === 0 || r.seen.has(u.k))); assert.ok(r.cities.every((c) => c.districts.every((o) => r.known.has(o.k)))); assert.ok(g.log.some((x) => x.news.length));
  const all = g.log.map((x, i) => G.recall(g, i)), last = all[all.length - 1], twin = play(start('temperate', ['charter', 'watch']), 59); assert.equal(all[58 - 1].turn, 58); assert.ok(last.units.length); for (const p of twin.players) { G.begin(twin, p.id); for (const e of G.think(twin, p.id)) assert.ok(e.t); } assert.deepEqual(last.units.filter((u) => u.owner === 0).map((u) => u.id + u.k).sort(), G.unitsOf(twin, 0).map((u) => u.id + u.k).sort());
  assert.ok(!G.save(g).includes('"known":"')); const b = G.load(G.save(g), data); assert.ok(G.loadLog(b, G.saveLog(g))); assert.deepEqual(b.log, g.log); assert.equal(G.loadLog(start('arid', ['halden', 'watch']), G.saveLog(g)), false); play(g); assert.equal(G.recall(g, 5).known.size, g.map.list.length);
});
test('the log of four factions on the largest map stays small enough for a browser', () => {
  const g = play(start('temperate', ['charter', 'halden', 'watch', 'archive'], { cols: data.game.sizes.large.cols, rows: data.game.sizes.large.rows }), 120); assert.ok(G.saveLog(g).length < 6e5, `${G.saveLog(g).length} characters`);
});
