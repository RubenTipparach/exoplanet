// Tests of the space program, its research, wonders and pioneers, raiders and free cities, and games past seven factions: node --test tests/space.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
const need = createRequire(import.meta.url), G = need('../docs/mockups/lib/game.js'), SPACE = need('../docs/mockups/lib/space.js'), { Sky, Folk, Wild } = G;
const data = Object.fromEntries(['worlds', 'world_classes', 'factions', 'units', 'techs', 'districts', 'movement', 'combat', 'game', 'wild', 'wonders', 'pioneers', 'space', 'space_techs'].map((f) => [f, JSON.parse(readFileSync(new URL(`../data/${f}.json`, import.meta.url)))]));
const world = (cls) => data.worlds.worlds.find((w) => w.setting.class === cls);
const start = (factions = ['charter', 'halden'], more = {}) => G.create(data, { world: world('temperate').name, seed: world('temperate').setting.seed, cols: 34, rows: 22, level: 'even', factions, human: -1, wild: { camps: 3, free: 2 }, ...more });
const play = (g, to) => { while (!g.over && g.turn < to) { for (const p of g.players) { G.begin(g, p.id); for (const e of G.think(g, p.id)) assert.ok(e.t); if (g.over) return g; } G.round(g); } return g; };
/** A people with a city, a launch yard and money, and a ship of the given parts filled in low orbit. */
const yard = (parts, fuel = 1e9) => { const g = start(), u = G.unitsOf(g, 0).find((x) => G.kindOf(g, x.kind).found), c = G.found(g, u), p = g.players[0]; c.districts.push({ id: 'pad', k: c.k, level: 1 }); p.energy = 1e5; const s = Sky.of(g, 0), low = Sky.sys(g).low; s.stores[low] = parts.slice(); const ship = Sky.assemble(g, 0); for (const x of parts) assert.ok(Sky.fit(g, 0, ship, x, true)); Sky.fill(g, 0, ship, fuel); Sky.rest(g, 0, ship); return { g, c, p, s, low, ship, S: Sky.sys(g) }; };
const PLAIN = ['methane_engine', 'tank', 'tank', 'rover', 'works_kit', 'drill'];
/** Fly to a node over as many turns as it takes. */
const goTo = (g, ship, n) => { Sky.send(g, 0, ship, n); for (let i = 0; i < 40 && ship.goal !== null; i++) { Sky.fly(g, 0, ship); Sky.rest(g, 0, ship); } return ship.at === n; };
const near = (g, ship, ok = () => true) => Sky.sys(g).nodes.filter((n) => n.site && ok(n)).map((n) => [n, Sky.way(g, 0, ship, n.id)]).filter(([, r]) => !r.no && r.short <= 0).sort((a, b) => a[1].fuel - b[1].fuel || a[1].burns - b[1].burns).map((x) => x[0]);

test('every planet has a system whose rails join, with all six kinds of ground on it', () => {
  for (const w of data.worlds.worlds) { const S = SPACE.system(w, data.space, w.setting.seed), again = SPACE.system(w, data.space, w.setting.seed); assert.deepEqual(S.nodes, again.nodes, w.name); const seen = new Set([S.low]), L = [S.low]; while (L.length) for (const t of S.nodes[L.pop()].to) if (!seen.has(t)) { seen.add(t); L.push(t); } assert.equal(seen.size, S.nodes.length, w.name); assert.equal(new Set(S.nodes.filter((n) => n.site).map((n) => n.site.kind)).size, 6, w.name); }
});
test('a burn takes the fuel the rocket equation says, and more for a heavier ship', () => {
  const dv = data.space.burn_km_s, by = (dry, ex) => SPACE.fuelFor(data.space, { dry, engine: { exhaust_km_s: ex } }, 3), known = (dry, ex) => dry * (Math.exp(3 * dv / ex) - 1);
  for (const [dry, ex] of [[10, 3.7], [20, 3.7], [10, 9]]) assert.ok(Math.abs(by(dry, ex) - known(dry, ex)) < 0.05, `${by(dry, ex)} against ${known(dry, ex)}`); assert.ok(by(20, 3.7) > by(10, 3.7)); assert.ok(by(10, 9) < by(10, 3.7));
});
test('a part is launched for energy by its weight, and only with a launch yard', () => {
  const { g, c, p, s, low } = yard([]), at = p.energy; s.pad = ['works_kit', 'rover']; assert.ok(Sky.liftCost(g, 0, 8) > Sky.liftCost(g, 0, 1)); assert.equal(Sky.launch(g, 0, 'works_kit'), null); assert.equal(at - p.energy, Sky.liftCost(g, 0, 8)); assert.deepEqual(s.stores[low], ['works_kit']); c.districts = c.districts.filter((o) => o.id !== 'pad'); assert.match(Sky.launch(g, 0, 'rover'), /Launch yard/); assert.deepEqual(s.pad, ['rover']);
});
test('a ship flies out, claims a site, and its works sends things home and makes the exotic part of its ground', () => {
  const { g, s, ship } = yard(PLAIN); let done = null; for (const n of near(g, ship)) { const twin = SPACE.richness(g.setup.seed, n, 1); if (twin) { done = n; break; } } assert.ok(done, 'a first ship reaches ground worth having'); assert.ok(goTo(g, ship, done.id)); assert.ok(Sky.able(g, 0, ship).works, 'a claim comes first'); assert.ok(Sky.survey(g, 0, ship) > 0); assert.equal(Sky.holder(g, done.id), 0); assert.ok(Sky.unpack(g, 0, ship, 'works')); assert.ok(!ship.parts.includes('works_kit'));
  const home = Sky.income(g, 0); assert.ok(home.energy + home.science + home.industry > 0); s.techs = data.space_techs.techs.map((t) => t.id); const L = Sky.makes(g, 0, done.id); assert.ok(L.length); for (const x of L) assert.equal(x.made, done.site.kind); Sky.order(g, 0, done.id, L[0].id); for (let i = 0; i < 200 && !(s.stores[done.id] || []).includes(L[0].id); i++) Sky.begin(g, 0, Sky.income(g, 0)); assert.ok(s.stores[done.id].includes(L[0].id));
});
test('radiation needs a shield, and a ship that cannot make a trip is told why and keeps its fuel', () => {
  const { g, ship, S } = yard(PLAIN), bad = S.nodes.find((n) => n.site && n.rad) || S.nodes.find((n) => n.rad), r = Sky.way(g, 0, ship, bad.id); assert.ok(r.no || r.short > 0 || !r.steps.some((x) => x.n.rad), JSON.stringify(r.no)); const dry = yard(PLAIN, 1), far = dry.S.nodes.filter((n) => n.site).pop(), f = dry.ship.fuel; Sky.send(dry.g, 0, dry.ship, far.id); assert.deepEqual(Sky.fly(dry.g, 0, dry.ship), []); assert.equal(dry.ship.fuel, f); assert.equal(dry.ship.goal, null);
});
test('space research waits for the ground it asks for', () => {
  const { g, s, S } = yard([]), t = data.space_techs.techs.find((x) => x.claims && x.needs.length === 1), k = Object.keys(t.claims)[0]; s.techs = t.needs.slice(); s.data = 1e4; Sky.seek(g, 0, t.id); assert.ok(!s.techs.includes(t.id)); assert.ok(Sky.lacks(g, 0, t).length); S.nodes.filter((n) => n.site && n.site.kind === k).slice(0, t.claims[k]).forEach((n) => { s.claims[n.id] = 3; }); Sky.learn(g, 0); assert.ok(s.techs.includes(t.id)); assert.equal(s.data, 1e4 - Sky.fieldCost(g, t));
  const kinds = new Set(Object.keys(data.space.kinds)); for (const x of data.space_techs.techs) { for (const n of x.needs) assert.ok(data.space_techs.techs.some((y) => y.id === n)); for (const q of [...Object.keys(x.claims || {}), ...Object.keys(x.works || {})]) assert.ok(kinds.has(q)); assert.ok((x.gives || []).length || data.space.parts.some((p) => p.tech === x.id), `${x.name} opens something`); }
});
test('renown brings a pioneer, who helps only near where they stay', () => {
  const { g, c, p } = yard([]); p.renown = 1e4; Folk.begin(g, 0); assert.equal(p.calls, 1); const L = Folk.choices(g, 0); assert.equal(L.length, 3); assert.equal(new Set(L.map((k) => k.id)).size, 3); const k = data.pioneers.kinds.find((x) => x.city && x.city.industry); const f = Folk.welcome(g, 0, k.id); assert.equal(p.calls, 0); assert.ok(f.name); Folk.post(g, 0, f, 'city', c.id); f.ready = 0; assert.ok(Folk.near(g, c).industry > 0); f.ready = g.turn + 2; assert.ok(!Folk.near(g, c).industry, 'not while on the way');
});
test('there is one of each wonder, and it serves whoever holds its city', () => {
  const g = start(), c = G.found(g, G.unitsOf(g, 0).find((x) => G.kindOf(g, x.kind).found)), w = data.wonders.wonders[0]; g.players[0].tech.add(w.tech); g.players[1].tech.add(w.tech); assert.ok(Folk.open(g, 0).some((x) => x.id === w.id)); Folk.finish(g, c, w.id); assert.ok(!Folk.open(g, 1).some((x) => x.id === w.id)); assert.deepEqual(g.players[0].marvels, [w.id]); assert.ok(Folk.renown(g, 0) >= data.wonders.renown); c.owner = 1; Folk.crown(g); assert.deepEqual(g.players[0].marvels, []); assert.deepEqual(g.players[1].marvels, [w.id]);
});
test('raiders come from camps and hold no city, and a soldier burns a camp by standing in it', () => {
  const g = start(); assert.equal(g.camps.length, 3); const id = g.players.find((p) => p.wild === 'raiders').id; assert.ok(G.atWar(g, 0, id)); play(g, 40); assert.equal(G.citiesOf(g, id).length, 0); assert.ok(!G.rivals(g).some((p) => p.wild)); const c = g.camps[0], u = G.unitsOf(g, 0).find((x) => G.armed(g, x)), n = g.camps.length, e = g.players[0].energy; assert.ok(c && u); u.k = c.k; Wild.burn(g, u); assert.equal(g.camps.length, n - 1); assert.ok(g.players[0].energy > e);
});
test('a free city gives to its friends, twice as much to its ally, and nothing in a war', () => {
  const g = start(), f = Wild.frees(g)[0], what = Object.keys(data.wild.cities.find((c) => c.id === f.faction).gives)[0], set = (n) => { g.bond[Object.keys(g.bond)[0]] = 0; for (let i = 0; i < 200 && Wild.standing(g, f.id, 0) < n; i++) { g.players[0].energy = 1e4; assert.ok(Wild.give(g, 0, f.id)); } }; for (const p of [g.players[0]]) p.met.push(f.id); assert.equal(Wild.gift(g, 0, what), 0); set(data.wild.free.friend); const one = Wild.gift(g, 0, what); assert.ok(one > 0); set(data.wild.free.ally); assert.equal(Wild.ally(g, f.id), 0); assert.ok(Math.abs(Wild.gift(g, 0, what) - 2 * one) < 0.11); G.declare(g, 0, f.id); assert.equal(Wild.gift(g, 0, what), 0);
});
test('twelve can play: a faction taken twice is a colony of its own, with its own name, leader and colors', () => {
  const F = data.factions.factions.map((f) => f.id), z = data.game.sizes.huge, g = start(Array.from({ length: 12 }, (_, i) => F[i % 7]), { cols: z.cols, rows: z.rows, wild: { camps: z.camps, free: z.free } }), R = G.rivals(g), of = R.map((p) => G.faction(g, p.id)); assert.equal(R.length, 12); assert.equal(z.rivals, 11); for (const key of [(f) => f.name, (f) => f.leader.name, (f) => f.colors.accent]) assert.equal(new Set(of.map(key)).size, 12); for (const p of R) assert.ok(G.unitsOf(g, p.id).length >= 3); play(g, 6); assert.equal(new Set(R.map((p) => G.citiesOf(g, p.id)[0]?.name).filter(Boolean)).size, R.filter((p) => G.citiesOf(g, p.id).length).length);
});
test('orders in space can be taken back, but a survey cannot', () => {
  const { g, ship } = yard(PLAIN); g.setup.human = 0; let m = G.mark(g, 0); const n = near(g, ship)[0]; Sky.send(g, 0, ship, n.id); Sky.fly(g, 0, ship); assert.equal(G.lasting(g, m), null); G.restore(g, m.text); const back = Sky.of(g, 0).ships[0]; assert.equal(back.at, Sky.sys(g).low); assert.equal(back.goal, null); assert.ok(goTo(g, back, n.id)); m = G.mark(g, 0); Sky.survey(g, 0, back); assert.ok(G.lasting(g, m));
});
test('a whole game with everyone in it is the same twice, survives a save, and its actions tell the whole story', () => {
  const a = play(start(['halden', 'charter', 'quorum']), 90), b = play(start(['halden', 'charter', 'quorum']), 45), c = play(G.load(G.save(b), data), 90); assert.equal(G.save(a), G.save(c)); const kinds = new Set(a.log.flatMap((r) => r.acts.map((x) => x[0]))); for (const k of ['sky', 'folk', 'camp', 'wonder']) assert.ok(kinds.has(k), k);
  const s = G.rebuild(a, -1), put = (g) => g.players.map((p) => JSON.stringify({ space: p.space && { claims: p.space.claims, works: Object.keys(p.space.works), colonies: p.space.colonies, techs: p.space.techs, ships: p.space.ships.map((x) => [x.id, x.at, x.parts]) }, folk: (p.folk || []).map((f) => [f.id, f.kind]) })); for (const r of a.log) for (const act of r.acts) G.apply(s, act); assert.deepEqual(put(s), put(a)); assert.deepEqual(new Set(s.camps.map((x) => x.k)), new Set(a.camps.map((x) => x.k)));
});
