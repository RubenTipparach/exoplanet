import test from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
const need = createRequire(import.meta.url), G = need('../docs/mockups/lib/game.js'), C = need('../docs/mockups/lib/core.js');
const data = Object.fromEntries(['worlds', 'world_classes', 'factions', 'units', 'techs', 'districts', 'movement', 'combat', 'game', 'wild', 'wonders', 'pioneers', 'space', 'space_techs', 'playtests'].map((f) => [f, JSON.parse(readFileSync(new URL(`../data/${f}.json`, import.meta.url)))]));
const world = (cls) => data.worlds.worlds.find((w) => w.setting.class === cls);
const start = (cls, factions, more = {}) => G.create(data, { world: world(cls).name, seed: world(cls).setting.seed, cols: 26, rows: 17, level: 'even', factions, human: -1, ...more });
/** Play one round of every faction, checking that nobody stands where they cannot. */
function round(g, check = true) {
  for (const p of g.players) {
    G.begin(g, p.id); for (const e of G.think(g, p.id)) assert.ok(e.t);
    if (check) { const at = new Set(); for (const u of g.units) { const k = u.k + G.isCivil(G.kindOf(g, u.kind)); assert.ok(!at.has(k), `two units on ${u.k}, turn ${g.turn}`); at.add(k); assert.ok(G.canStand(g, u.owner, G.kindOf(g, u.kind).drive, G.tile(g, u)), `${u.kind} on bad ground`); } }
    if (g.over) return;
  }
  G.round(g);
}
const play = (g, to = Infinity) => { while (!g.over && g.turn < to) round(g); return g; };

test('computer factions play a whole game to an ending', () => {
  for (const [cls, f] of [['temperate', ['charter', 'watch']], ['oceanic', ['tidewright', 'quorum']]]) { const g = play(start(cls, f)); assert.ok(g.over); assert.ok(g.turn <= data.game.last_turn); assert.ok(g.players.some((p) => p.tech.size > 5)); assert.ok(g.players.every((p) => p.founded > 0)); }
});
test('the same setup gives the same game, saved or not', () => {
  const a = play(start('arid', ['halden', 'archive']), 60), b = play(start('arid', ['halden', 'archive']), 30), c = play(G.load(G.save(b), data), 60); assert.equal(G.save(a), G.save(c));
});
test('every faction can land and found a city on every class', () => {
  for (const cls of Object.keys(data.world_classes.classes)) for (const f of data.factions.factions) { const other = f.id === 'charter' ? 'watch' : 'charter', g = start(cls, [f.id, other]); assert.equal(G.unitsOf(g, 0).length, 3, `${f.id} on ${cls}`); play(g, 12); assert.ok(G.citiesOf(g, 0).length, `${f.id} never founded on ${cls}`); }
});
test('a colony unit may share a hex with a soldier, two soldiers may not', () => {
  const g = start('temperate', ['charter', 'watch']), [colony, scout, line] = G.unitsOf(g, 0); scout.k = line.k; assert.equal(G.opt(g, colony).occupied.has(line.k), false); assert.equal(G.opt(g, scout).occupied.has(line.k), true); colony.k = line.k; assert.notEqual(G.unitAt(g, line), colony);
});
test('an armed unit that walks into an empty enemy city takes it, and a people with nothing left is out', () => {
  const g = start('temperate', ['charter', 'watch']), [colony] = G.unitsOf(g, 1), c = G.found(g, colony); assert.ok(c); g.units = g.units.filter((u) => u.owner !== 1); const line = G.unitsOf(g, 0).find((u) => G.armed(g, u)), beside = g.map.near(G.tile(g, c)).find((t) => G.canStand(g, 0, 'leg', t) && t.kind !== 'peak');
  line.k = beside.k; line.left = 2; G.look(g, 0); G.declare(g, 0, 1); line.goal = c.k; G.walk(g, line); assert.equal(c.owner, 0); assert.equal(g.players[1].out, true); assert.deepEqual(g.over, { winner: 0, how: 'last' });
});
test('peace shuts a city to soldiers, war opens it', () => {
  const g = start('temperate', ['charter', 'watch']), c = G.found(g, G.unitsOf(g, 1)[0]), u = G.unitsOf(g, 0).find((x) => G.armed(g, x)); g.players[0].known.add(c.k); assert.ok(G.opt(g, u).occupied.has(c.k)); G.declare(g, 0, 1); assert.ok(!G.opt(g, u).occupied.has(c.k));
});
test('a computer faction does not act on an enemy it cannot see', () => {
  const run = (far) => { const g = start('temperate', ['charter', 'watch']); G.declare(g, 0, 1); const e = G.unitsOf(g, 1).find((u) => G.armed(g, u)), hidden = g.map.list.filter((t) => !t.out && t.kind === 'flat' && !g.players[0].known.has(t.k) && C.distance(t, G.tile(g, G.unitsOf(g, 0)[0])) > 8 && !G.unitAt(g, t)); e.k = hidden[far].k; G.look(g, 1); G.begin(g, 0); const out = []; for (const x of G.think(g, 0)) out.push(x.t, x.trod && x.trod.map((t) => t.k)); return JSON.stringify(out); }; assert.equal(run(0), run(5));
});
test('two turns of guard cover a city more than bare ground, and a capital most', () => {
  const g = start('temperate', ['charter', 'watch']), c = G.found(g, G.unitsOf(g, 0)[0]), u = G.unitsOf(g, 0).find((x) => G.armed(g, x)), bare = (u.k = c.k, G.cover(g, u)); c.capital = false; assert.ok(bare > G.cover(g, u)); c.owner = 1; assert.ok(G.cover(g, u) < bare);
});
test('every bonus a tech promises is one the game gives', () => {
  const cost = (g) => G.choices(g, G.citiesOf(g, 0)[0]).units[0].cost, probe = (g) => { const c = G.citiesOf(g, 0)[0], y = G.sum(g, c), u = G.unitsOf(g, 0).find((x) => G.armed(g, x)), s = G.stat(g, u), scout = G.unitsOf(g, 0).find((x) => G.kindOf(g, x.kind).role === 'Scout'); return { food: y.food, industry: y.industry, energy: y.energy, science: y.science, housing: y.housing, strain: -y.strain, cost: -cost(g), attack: s.attack, defence: s.defence, moves: s.moves, sight: s.sight, scout: G.stat(g, scout).moves, heal: G.perks(g, 0).heal_health, upkeep: G.perks(g, 0).free_units, cover: G.cover(g, { ...u, k: c.k }), hurry: -G.hurryCost(g, { ...c, stock: 0, project: { kind: 'unit', id: 'arbiter' } }) }; };
  const g = start('temperate', ['charter', 'watch']); G.found(g, G.unitsOf(g, 0)[0]); const c = G.citiesOf(g, 0)[0], land = g.map.list.filter((t) => !t.out && t.k !== c.k); data.districts.districts.filter((d) => d.id !== 'landing').forEach((d, i) => c.districts.push({ id: d.id, k: land[i * 7].k, level: 1 })); c.pop = 40;
  for (const t of data.techs.techs.filter((x) => x.gives)) { g.players[0].tech = new Set(); const a = probe(g); g.players[0].tech = new Set([t.id]); const b = probe(g), up = Object.keys(a).filter((k) => b[k] > a[k] + 1e-9), down = Object.keys(a).filter((k) => b[k] < a[k] - 1e-9); assert.ok(up.length, `${t.id} changes nothing`); assert.deepEqual(down, [], `${t.id} costs something`); for (const b_ of t.gives) for (const x of C.gainText(b_, data.districts.districts)) assert.ok(x.icon && x.short && x.text); }
});
test('each faction plays by its own rules, and no other faction does', () => {
  const on = (f, cls = 'temperate') => { const g = start(cls, [f, 'watch']); G.found(g, G.unitsOf(g, 0)[0]); return g; }, plain = on('charter'), hills = (g) => { const u = G.unitsOf(g, 0).find((x) => G.kindOf(g, x.kind).role === 'Line'), t = g.map.list.find((n) => !n.out && n.kind === 'hill'), from = g.map.near(t).find((n) => !n.out && n.kind === 'flat'); return C.stepCost(g.map, from, t, 'wheel', G.opt(g, u)); };
  assert.equal(hills(on('loft')), 1); assert.ok(hills(plain) > 1); assert.equal(on('wakened').cities[0].pop, plain.cities[0].pop + 2);
  for (const u of data.units.units.filter((x) => x.faction === 'loft' && x.drive === 'air')) assert.ok(C.unitOn(u, { gravity_g: 1, cls: { ...data.world_classes.classes.glacial, air_bar: 0 } }).ok);
  const hurt = (g) => { const u = G.unitsOf(g, 0).find((x) => G.kindOf(g, x.kind).role === 'Line'); u.k = g.map.list.find((n) => !n.out && n.kind === 'flat' && C.distance(n, G.tile(g, g.cities[0])) > 3).k; u.hp = 5; u.left = 9; u.fought = false; G.begin(g, 0); return u.hp - 5; }; assert.ok(hurt(on('remade')) > hurt(plain));
  const bill = (g) => { const c = g.cities[0]; c.project = { kind: 'district', id: 'habitat', k: G.spots(g, c, 'habitat')[0].k }; c.stock = 0; return G.hurryCost(g, c); }; assert.ok(bill(on('carriers')) < bill(plain));
  assert.ok(G.Sky.liftCost(on('outbound'), 0, 10) < G.Sky.liftCost(plain, 0, 10)); assert.equal(G.Sky.shipLimit(on('outbound'), 0), G.Sky.shipLimit(plain, 0) + 1);
  const eats = (g) => { const c = g.cities[0]; c.pop = 10; const y = G.sum(g, c); return y.food - y.surplus; }; assert.equal(Math.round(eats(plain)), 10); assert.equal(Math.round(eats(on('attendants'))), 6);
  const cover = (f) => { const g = start('temperate', ['watch', f]), c = G.found(g, G.unitsOf(g, 0)[0]), u = G.unitsOf(g, 0).find((x) => G.armed(g, x)); u.k = c.k; const a = G.unitsOf(g, 1).find((x) => G.armed(g, x)); G.declare(g, 0, 1); c.pop = 9; const v = G.cover(g, u, a, G.tile(g, a)), e = g.players[1].energy; G.take(g, c, 1); return [v, c.pop, g.players[1].energy - e]; }, [v, pop, won] = cover('sixth'), [v2, pop2, won2] = cover('charter'); assert.ok(v < v2); assert.equal(pop, 9); assert.ok(pop2 < 9); assert.ok(won >= won2 + 50);
});
test('a Bulwark adds cover to its city and a faction with no strain number of its own still counts strain', () => {
  const g = start('temperate', ['loft', 'watch']), c = G.found(g, G.unitsOf(g, 0)[0]), u = G.unitsOf(g, 0).find((x) => G.armed(g, x)); u.k = c.k; const was = G.cover(g, u); c.districts.push({ id: 'bulwark', k: g.map.near(G.tile(g, c)).find((t) => !t.out).k, level: 1 }); assert.ok(G.cover(g, u) > was); for (let i = 0; i < 3; i++) G.begin(g, 0); assert.ok(Number.isFinite(c.strain));
});
test('every new ending can be finished, and says how far along it is', () => {
  for (const f of data.factions.factions.map((x) => x.id)) { const g = start('temperate', [f, 'watch', 'charter']), r = G.progress(g, 0); assert.ok(r.parts.length >= 2, f); assert.ok(r.parts.every((x) => Number.isFinite(x.have) && x.need > 0), f); }
  const g = start('temperate', ['sixth', 'watch', 'charter']), c = G.found(g, G.unitsOf(g, 1)[0]); G.found(g, G.unitsOf(g, 0)[0]); const part = () => G.progress(g, 0).parts[1]; assert.equal(part().have, 0); G.declare(g, 0, 1); G.take(g, c, 0); assert.equal(part().have, 1);
});
test('energy hurries a project and buys research at the listed price', () => {
  const g = start('temperate', ['charter', 'watch']), c = G.found(g, G.unitsOf(g, 0)[0]), p = g.players[0]; c.project = { kind: 'district', id: 'habitat', k: G.spots(g, c, 'habitat')[0].k }; p.energy = 500; const cost = G.hurryCost(g, c); assert.ok(cost > 0); assert.ok(G.hurry(g, c)); assert.equal(p.energy, 500 - cost); G.complete(g, c); assert.equal(c.districts.length, 3); p.goal = 'open_ledger'; assert.equal(G.fund(g, 0, 4 * data.game.energy_per_science), 4);
});
test('an ending that must last counts its turns and starts again when it breaks', () => {
  const g = start('temperate', ['charter', 'watch']), p = g.players[0]; G.found(g, G.unitsOf(g, 0)[0]); G.unitsOf(g, 1)[0] && G.found(g, G.unitsOf(g, 1)[0]); p.tech.add('common_law'); p.met.push(1); g.players[1].met.push(0); assert.ok(G.progress(g, 0).ready); G.begin(g, 0); G.begin(g, 0); assert.equal(p.held, 2); G.declare(g, 1, 0); G.begin(g, 0); assert.equal(p.held, 0); G.makePeace(g, 0, 1); for (let i = 0; i <= data.game.endings.charter.hold_turns; i++) G.begin(g, 0); assert.deepEqual(g.over, { winner: 0, how: 'own' });
});
test('a plan is walked when the turn ends, and a sleeper wakes only for a new enemy', () => {
  const g = start('temperate', ['charter', 'watch']), u = G.unitsOf(g, 0).find((x) => G.armed(g, x)), to = g.map.near(G.tile(g, u)).find((t) => G.canStand(g, 0, 'leg', t) && t.kind !== 'peak' && !G.unitAt(g, t)); u.goal = to.k; assert.ok(!G.waiting(g, 0).includes(u)); for (const e of G.carry(g, 0)) assert.equal(e.t, 'walk'); assert.equal(u.k, to.k);
  G.duty(g, u, 'sleep'); G.declare(g, 0, 1); assert.deepEqual(G.wake(g, 0), []); const e = G.unitsOf(g, 1).find((x) => G.armed(g, x)); e.k = g.map.near(G.tile(g, u)).find((t) => !t.out && !G.unitAt(g, t)).k; assert.deepEqual(G.wake(g, 0), [u]); G.duty(g, u, 'explore'); G.duty(g, u, 'explore'); assert.equal(u.duty, null);
});
test('the people of the sea can finish their ending on every class', () => {
  for (const cls of Object.keys(data.world_classes.classes)) { const g = start(cls, ['tidewright', 'charter']), need = G.progress(g, 0).parts.find((x) => x.text === 'Ports').need, shore = g.map.list.filter((t) => !t.out && t.liquid && g.map.near(t).some((n) => !n.out && !n.liquid)).length; assert.ok(need >= 4 && need <= 18 && shore >= need * 2, `${cls}: ${need} ports of ${shore}`); }
});
test('a plan goes round whoever stands in the way, or waits, and is not thrown away', () => {
  const g = start('temperate', ['charter', 'watch']), u = G.unitsOf(g, 0).find((x) => G.armed(g, x)), wall = G.unitsOf(g, 0).find((x) => x !== u && !G.isCivil(G.kindOf(g, x.kind))), others = G.unitsOf(g, 0).filter((x) => x !== u && x !== wall); g.units = g.units.filter((x) => !others.includes(x)); let tried = 0;
  for (const t of g.map.list) { u.left = 1; u.goal = t.k; const at = u.k, way = !t.out && G.path(g, u, t); if (!way || way.length < 3 || C.distance(t, G.tile(g, u)) > 5) continue; const stood = wall.k; wall.k = way[0].t.k; const trod = G.walk(g, u); assert.ok(trod, `dropped on the way to ${t.k}`); assert.ok(trod.length || u.goal === t.k); if (trod.length) assert.notEqual(u.k, wall.k); u.k = at; wall.k = stood; tried++; } assert.ok(tried > 5);
});
test('a people turned down does not ask again at once, and an ending being built is announced', () => {
  const g = start('temperate', ['charter', 'halden'], { human: 0 }), c = G.found(g, G.unitsOf(g, 1)[0]); g.players[0].met.push(1); g.players[1].met.push(0); G.declare(g, 1, 0); g.turn = 40; const ask = () => { for (const e of G.think(g, 1)) assert.ok(e.t); return g.offers.some((o) => o.to === 0); }; assert.ok(ask()); G.refuse(g, g.offers[0]); assert.equal(ask(), false); g.turn += data.game.offer_again_turns; assert.ok(ask());
  c.project = { kind: 'ending', id: 'sky_tether' }; c.stock = 0; const told = () => g.news.filter((x) => x.to === 0 && /Sky Tether/.test(x.text)).length; G.begin(g, 1); G.begin(g, 1); assert.equal(told(), 1); c.stock = data.game.endings.halden.industry * 0.6; G.begin(g, 1); assert.equal(told(), 2);
});
test('explorers go round a city at peace and call at ruins they know of', () => {
  const g = start('temperate', ['charter', 'watch']), u = G.unitsOf(g, 0).find((x) => G.armed(g, x)), at = G.tile(g, u), way = g.map.list.map((t) => !t.out && G.path(g, u, t)).find((p) => p && p.length === 4), city = G.found(g, G.unitsOf(g, 1)[0]); city.k = way[1].t.k; g.map.near(way[1].t).forEach((t) => g.players[0].known.add(t.k)); g.players[0].known.add(city.k);
  const round = G.path(g, u, way[3].t); assert.ok(!round || !round.some((s) => s.t.k === city.k)); const known = new Set(g.map.list.filter((t) => !t.out).map((t) => t.k)), o = { finds: new Set([way[0].t.k]), find_worth: 12 };
  assert.equal(C.explore(g.map, at, 2, 'leg', 2, known), null); assert.equal(C.explore(g.map, at, 2, 'leg', 2, known, o).k, way[0].t.k);
});
test('every ending gives fair notice, and nobody is shut in on a small island', () => {
  for (const [id, e] of Object.entries(data.game.endings)) assert.ok(e.hold_turns || e.industry, id);
  const g = start('hycean', ['charter', 'watch']); for (const p of g.players) assert.ok(p.tech.has('sealed_hulls')); assert.ok(!start('arid', ['charter', 'watch']).players[0].tech.has('sealed_hulls'));
});
test('a people with no city left has some turns to found one, then is gone', () => {
  const g = start('temperate', ['charter', 'watch']), p = g.players[0]; G.begin(g, 0); assert.equal(p.adrift, 0); G.found(g, G.unitsOf(g, 0)[0]); const c = g.cities[0], u = G.unitsOf(g, 0)[0]; g.cities = []; u.kind = data.units.units.find((k) => k.found && k.faction === 'charter').id;
  for (let i = 1; i < data.game.adrift_turns; i++) G.begin(g, 0); assert.equal(p.out, false); g.cities = [c]; G.begin(g, 0); assert.equal(p.adrift, 0); g.cities = []; for (let i = 0; i < data.game.adrift_turns; i++) G.begin(g, 0); assert.equal(p.out, true);
});
test('a city told to build nothing asks again when a tech opens something', () => {
  const g = start('temperate', ['charter', 'watch']), c = G.found(g, G.unitsOf(g, 0)[0]), p = g.players[0]; c.rest = true; const t = data.techs.techs.find((x) => x.era === 1 && !p.tech.has(x.id) && data.districts.districts.some((d) => d.tech === x.id)); p.goal = t.id; p.prog = 1e4; G.study(g, 0); assert.ok(p.tech.has(t.id)); assert.equal(c.rest, false);
});
test('a city works only as many districts as it has people, food first, and idle ones lend nothing', () => {
  const g = start('temperate', ['halden', 'watch']), c = G.found(g, G.unitsOf(g, 0)[0]); c.pop = 30; for (const id of ['works', 'works', 'works', 'works', 'habitat', 'garden']) { const s = G.bestSpot(g, c, id); if (s) c.districts.push({ id, k: s.t.k, level: 1 }); } G.survey(g);
  const staffed = c.districts.filter((o) => !data.districts.districts.find((d) => d.id === o.id).unstaffed).length; assert.ok(staffed >= 4); const all = G.sum(g, c); assert.equal(all.idle.size, 0);
  c.pop = 2; const few = G.sum(g, c); assert.equal(few.idle.size, staffed - 2); assert.ok(few.industry < all.industry / 2); assert.equal(few.housing > 0, true); for (const k of few.idle) assert.equal(c.districts.find((o) => o.k === k).id, 'works');
  const bare = { ...c, districts: c.districts.filter((o) => !few.idle.has(o.k)) }; assert.equal(G.sum(g, bare).industry, few.industry);
});
test('soldiers round a city wear its cover down, so a capital costs them fewer lives', () => {
  const siege = (lost, seed) => {
    const g = start('arid', ['halden', 'watch'], { seed: world('arid').setting.seed + seed }); g.data = { ...data, game: { ...data.game, city: { ...data.game.city, siege_cover_lost: lost } } }; const city = G.found(g, G.unitsOf(g, 1)[0]), t = G.tile(g, city), ring = g.map.near(t).filter((n) => !n.out && !n.liquid && n.kind !== 'peak'); G.declare(g, 0, 1); if (ring.length < 6) return null;
    const guard = G.unitsOf(g, 1).find((u) => G.armed(g, u)), line = data.units.units.find((k) => k.faction === 'halden' && k.role === 'Line').id; Object.assign(guard, { k: city.k, guard: 2 }); g.units = [guard]; let used = 0, covers = [];
    for (let turn = 0; turn < 5 && g.units.includes(guard) && city.owner === 1; turn++) { for (const n of ring) if (!g.units.some((u) => u.k === n.k)) { g.units.push({ id: 900 + used++, owner: 0, kind: line, k: n.k, hp: C.HEALTH, left: 2, guard: 0, before: [] }); covers.push(G.cover(g, guard)); } for (const u of G.unitsOf(g, 0)) { u.left = 2; u.fought = false; if (g.units.includes(guard)) G.attack(g, u, guard); } guard.hp = Math.min(C.HEALTH, guard.hp + data.game.city.heal_health); }
    return { dead: used - G.unitsOf(g, 0).length, covers };
  };
  let a = 0, b = 0, n = 0; for (let s = 0; s < 6; s++) { const now = siege(data.game.city.siege_cover_lost, s), before = siege(0, s); if (!now) continue; n++; a += now.dead; b += before.dead; assert.equal(now.covers[0], before.covers[0]); assert.ok(now.covers[5] < now.covers[0] * 0.7); assert.equal(before.covers[5], before.covers[0]); }
  assert.ok(n >= 3); assert.ok(a < b, `${a} against ${b}`);
});
test('any people with Sealed Hulls can found and build on shallow water, and nobody floats without them or on lava', () => {
  const g = start('hycean', ['charter', 'watch']), wet = g.map.list.find((t) => !t.out && t.kind === 'shallow' && g.map.near(t).filter((n) => n.kind === 'shallow' && !n.out).length > 2), deep = g.map.list.find((t) => !t.out && t.kind === 'deep'); assert.equal(G.foundRefusal(g, 0, wet), null); assert.ok(G.foundRefusal(g, 0, deep));
  const u = G.unitsOf(g, 0)[0]; u.k = wet.k; const c = G.found(g, u); assert.ok(c); assert.ok(G.spots(g, c, 'habitat').some((t) => t.liquid)); g.players[0].tech.delete('sealed_hulls'); assert.ok(!G.spots(g, c, 'habitat').some((t) => t.liquid)); assert.ok(G.foundRefusal(g, 0, g.map.list.find((t) => !t.out && t.kind === 'shallow' && C.distance(t, wet) > 5)));
  const hot = start('magmatic', ['charter', 'watch']); hot.players[0].tech.add('sealed_hulls'); const lava = hot.map.list.find((t) => t.liquid && !t.out); if (lava) assert.ok(G.foundRefusal(hot, 0, lava));
});
test('the first city of every faction starts with a Works, and no later one does', () => {
  for (const f of data.factions.factions.map((x) => x.id)) for (const cls of ['temperate', 'hycean', 'glacial']) {
    const g = start(cls, [f, f === 'watch' ? 'charter' : 'watch']), u = G.unitsOf(g, 0).find((x) => G.kindOf(g, x.kind).found), kind = u.kind, c = G.found(g, u); assert.deepEqual(c.districts.map((d) => d.id).filter((d) => d !== 'exchange' || f !== 'carriers'), ['landing', 'works'], `${f} on ${cls}`);
    const at = g.map.list.find((t) => !G.foundRefusal(g, 0, t) && !G.unitAt(g, t)); if (!at) continue; const v = { id: 990, owner: 0, kind, k: at.k, hp: C.HEALTH, left: 2, guard: 0, before: [] }; g.units.push(v); assert.equal(G.found(g, v).districts.filter((d) => d.id !== 'exchange').length, 1);
  }
});
test('a border runs smooth and unbroken round land, and stops where the land is unknown', () => {
  const g = start('temperate', ['charter', 'watch']), c = g.map.list.find((t) => !t.out && g.map.near(t).length === 6 && g.map.near(t).every((n) => !n.out)), mine = new Set([c.k, ...g.map.near(c).map((n) => n.k)]), own = (k) => (mine.has(k) ? 0 : undefined), all = new Set(g.map.list.map((t) => t.k)), B = C.borders(g.map, own, all); assert.equal(B.length, 1); assert.ok(B[0].closed);
  B[0].pts.forEach(([x, z, nx, nz], i, L) => { const [ax, az] = L[(i + 1) % L.length]; assert.ok(Math.hypot(ax - x, az - z) < 0.35); assert.ok(nx * (c.x - x) + nz * (c.z - z) > 0, 'points inward'); });
  const part = C.borders(g.map, own, new Set([...all].filter((k) => k !== g.map.near(c)[0].k))); assert.ok(part.length && part.every((b) => !b.closed)); assert.equal(C.borders(g.map, (k) => (k === c.k ? 1 : own(k)), all).length, 3);
});
test('every playtest on the start screen opens on its own map, at every turn', () => {
  const list = data.playtests.games.filter((x) => x.end); assert.ok(list.length >= 3);
  for (const x of list) {
    const win = {}; new Function('window', readFileSync(`docs/mockups/lib/watch/${x.id}.js`, 'utf8'))(win); const rec = win.WATCH[x.id], g = G.create(data, rec.setup); assert.equal(rec.setup.factions[0], x.setup.faction); assert.equal(rec.setup.world, x.setup.world); g.log = rec.log; assert.equal(rec.log.at(-1).n, x.end.turn); assert.ok(rec.log.some((r) => r.acts.some((a) => a[0] === 'sky' && a[1] === 0 && a[2] === 'fly')), `${x.id} never flew`); assert.ok(G.rebuild(g, rec.log.length - 1).players.some((p) => p.space && Object.keys(p.space.claims).length)); assert.ok(rec.log.every((r) => Array.isArray(r.acts)) && rec.log.some((r) => r.acts.some((a) => a[0] === 'fight' || a[0] === 'build')));
    for (let i = 0; i < rec.log.length; i += 1 + (i % 9)) { const r = G.recall(g, i); for (const u of r.units) { const t = g.map.tiles.get(u.k); assert.ok(t && !t.out && G.kindOf(g, u.kind), `${x.id} turn ${r.turn}: ${u.kind}`); } for (const c of r.cities) for (const o of c.districts) { assert.ok(G.districtOf(g, o.id)); assert.ok(g.map.tiles.get(o.k)); } }
  }
});
test('soldiers are given new gear as each age begins, and grow stronger with it', () => {
  const g = start('temperate', ['charter', 'watch']), u = G.unitsOf(g, 0).find((x) => G.kindOf(g, x.kind).role === 'Line'), plain = (a) => data.techs.techs.find((t) => t.era === a.from_era && !(t.gives || []).some((x) => x.attack || x.defence)).id, at = data.units.ages.map((a) => { g.players[0].tech = new Set(a.from_era ? [plain(a)] : []); return [G.age(g, u), G.stat(g, u).attack, G.stat(g, u).defence]; });
  assert.deepEqual(at.map((x) => x[0]), [0, 1, 2]); at.forEach(([n, a, d]) => { const k = data.units.ages[n].line_strength; assert.ok(Math.abs(a - at[0][1] * k) <= 1 && Math.abs(d - at[0][2] * k) <= 1); }); assert.ok(at[2][1] > at[1][1] && at[1][1] > at[0][1]);
});
test('rivals seldom join a war against a people already fighting one', () => {
  const run = (share) => { let n = 0; for (let m = 0; m < 3; m++) { const d = { ...data, game: { ...data.game, pile_on_share: share } }, w = world('temperate'), g = G.create(d, { world: w.name, seed: w.setting.seed + m, cols: 26, rows: 17, level: 'fierce', factions: ['halden', 'watch', 'charter', 'sixth'], human: -1 }); while (!g.over && g.turn < 90) { for (const p of g.players) { const was = new Set(Object.keys(g.wars)); G.begin(g, p.id); for (const e of G.think(g, p.id)) void e; for (const k of Object.keys(g.wars)) if (!was.has(k)) { const ids = k.split(/\D+/).map(Number), them = ids.find((x) => x !== p.id); if (G.rivals(g).some((o) => o.id !== p.id && o.id !== them && G.atWar(g, o.id, them))) n++; } if (g.over) break; } G.round(g); } } return n; };
  assert.ok(run(0) < run(1));
});
test('a city offers no unit it has nowhere to put', () => {
  const g = start('temperate', ['charter', 'watch']), c = G.found(g, G.unitsOf(g, 0)[0]), t = G.tile(g, c), line = data.units.units.find((u) => u.faction === 'charter' && u.role === 'Line').id; g.players[0].tech.add('open_ledger'); const has = () => G.choices(g, c).units.some((u) => u.id === line); assert.ok(has());
  for (const n of g.map.list) if (!n.out && C.distance(n, t) <= 3 && !G.unitsOf(g, 0).some((u) => u.k === n.k && !G.isCivil(G.kindOf(g, u.kind)))) g.units.push({ ...G.unitsOf(g, 0).find((u) => G.armed(g, u)), id: g.next++, k: n.k }); assert.ok(!has());
});
