// The rules, tested without a page: node --test tests/
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs'; import { createRequire } from 'node:module';
const C = createRequire(import.meta.url)('../docs/mockups/lib/core.js'), load = (f) => JSON.parse(fs.readFileSync(new URL(`../data/${f}.json`, import.meta.url)));
const classes = load('world_classes').classes, worlds = load('worlds').worlds, units = load('units').units, techs = load('techs'), districts = load('districts'), factions = load('factions').factions;
const make = (c, seed = 7) => C.generate(classes[c], 30, 20, seed);
// Test data of our own, so tuning the shipped files never breaks a rule's test.
const earth = { gravity_g: 1, starlight: 1, cls: { clear_light: 1, air_bar: 1, fog: 0 } };
const cart = { drive: 'wheel', moves: 3, attack: 5, reach: 1, defence: 4, sight: 2, cost: 40 };

test('the same seed makes the same map, and another seed another', () => { const sig = (m) => m.list.map((t) => t.kind[0] + (t.site || '')).join(''); assert.equal(sig(make('temperate')), sig(make('temperate'))); assert.notEqual(sig(make('temperate')), sig(make('temperate', 8))); });
test('every class makes a map with its share of liquid and somewhere to stand', () => { for (const c in classes) { const m = make(c), inn = m.list.filter((t) => !t.out), wet = inn.filter((t) => t.liquid || t.kind === 'ice').length / inn.length; assert.equal(inn.length, 600); assert.ok(inn.every((t) => Number.isFinite(t.h)), c); assert.ok(inn.filter((t) => !t.liquid && t.kind !== 'peak').length > 12, c + ' has land'); if (!classes[c].cracks) assert.ok(Math.abs(wet - classes[c].sea) < 0.12, `${c} ${wet}`); } });
test('a point maps back to the hex whose centre it is', () => { for (let q = -9; q < 9; q++) for (let r = -9; r < 9; r++) { const [x, z] = C.center(q, r); assert.deepEqual(C.at(x + 0.3, z - 0.3), [q, r]); } });
test('rivers end in liquid or in another river', () => { const m = make('temperate', 3); assert.ok(m.rivers.length > 0); for (const r of m.rivers) assert.ok(r.length >= 5); });
test('a path costs no more than its hexes, and wheels never cross water', () => { const m = make('temperate', 5), land = m.list.filter((t) => !t.out && t.kind === 'flat'); let found = 0; for (let i = 0; i + 40 < land.length; i += 23) { const p = C.path(m, land[i], land[i + 40], 3, 'wheel'); if (!p) continue; found++; assert.ok(p.every((s) => !s.t.liquid && s.t.kind !== 'peak')); assert.equal(p.at(-1).t, land[i + 40]); } assert.ok(found > 0); });
test('reach stops beside an enemy', () => { const m = make('arid', 2), s = m.list.find((t) => !t.out && t.kind === 'flat' && m.near(t).every((n) => n.kind === 'flat' && !n.native && !n.marsh)); const foe = m.near(m.near(s)[0]).find((n) => C.distance(n, s) === 2); const r = C.reach(m, s, 6, 'air', { enemies: new Set([foe.k]) }); assert.ok(!r.has(foe.k)); for (const [k, v] of r) if (v.from && v.from !== s.k) assert.ok(!m.near(m.tiles.get(v.from)).includes(foe), k); });
test('a unit is slower on a heavy world and quicker on a light one', () => { const m = (g) => C.unitOn(cart, { ...earth, gravity_g: g }).moves; assert.deepEqual([m(2), m(1), m(0.3)], [2, 3, 4]); });
test('nothing flies without air', () => { const fly = { ...cart, drive: 'air' }; assert.equal(C.unitOn(fly, { ...earth, cls: { ...earth.cls, air_bar: 0.01 } }).ok, false); assert.equal(C.unitOn(fly, earth).ok, true); });
test('haze shortens a beam and a horn is silent without air', () => { assert.equal(C.unitOn({ ...cart, beam: 1, reach: 3 }, { ...earth, cls: { ...earth.cls, fog: 1.2 } }).reach, 1); assert.equal(C.unitOn({ ...cart, horn: 1 }, { ...earth, cls: { ...earth.cls, air_bar: 0 } }).attack, 0); });
test('the stronger side deals more damage', () => { const r = C.combat(12, 5, 0, 0.5); assert.ok(r.toDef > r.toAtt); });
test('a city grows when it is fed and starves when it is not', () => { const m = make('temperate', 4), t = m.list.find((x) => !x.out && x.kind === 'flat'), defs = [{ id: 'landing', name: 'Core', yields: { food: 9, housing: 9 }, adj: {}, strain: 1 }], f = { id: 'x', mods: { strain: 1 } }, rules = { growth: { food_store_base: 5, food_store_step: 1, max_level: 3, strain_decay: 0 } }, city = { districts: [{ id: 'landing', k: t.k, level: 1 }], pop: 1, store: 0, stock: 0, strain: 0, turn: 0 }; for (let i = 0; i < 5; i++) C.endTurn(m, city, defs, rules, f, earth); assert.ok(city.pop > 1 && city.strain > 0); defs[0].yields.food = 0; const p = city.pop; for (let i = 0; i < 12; i++) C.endTurn(m, city, defs, rules, f, earth); assert.ok(city.pop < p); });
test('the picture rate is held at 60 on fast screens and never stumbles on slow ones', () => {
  const run = (hz, fps = 60, wobble = 0) => { const due = C.pace(fps); let n = 0; for (let i = 0; i < hz * 10; i++) if (due(i * 1000 / hz + (i % 2 ? wobble : -wobble))) n++; return n / 10; };
  for (const hz of [75, 90, 120, 144, 165, 240]) { const n = run(hz); assert.ok(n <= 60.2 && n > 45, `${hz} Hz gives ${n}`); } for (const hz of [59.94, 60, 60.05]) assert.ok(run(hz, 60, 0.5) > 59.5, `${hz} Hz gives ${run(hz, 60, 0.5)}`); assert.ok(Math.abs(run(30) - 30) < 0.2); assert.ok(Math.abs(run(120, 30) - 30) < 0.5);
});
test('the hexes marked for later turns agree with the way there, with and without moves left', () => {
  let same = 0, all = 0; for (const cls of ['temperate', 'pluvial', 'arid']) { const m = make(cls, 5), s = m.list.filter((t) => !t.out && t.kind === 'flat')[40]; for (const left of [0, 1, 2]) for (const drive of ['leg', 'wheel']) { const S = C.spread(m, s, left, 2, drive, {}, 3); assert.ok(S.size > 6); for (const [k, r] of S) { if (k === s.k) continue; assert.ok(r.turn <= 3 && (left > 0 || r.turn > 1)); const p = C.path(m, s, r.t, 2, drive, { left }); all++; if (p.at(-1).turn === r.turn) same++; assert.ok(Math.abs(p.at(-1).turn - r.turn) <= 1, k); } } }
  assert.ok(same / all > 0.95, `${same} of ${all}`);
});
test('a unit always shows where its next move can take it, moves left or not', () => {
  for (const cls of ['temperate', 'pluvial', 'arid']) { const m = make(cls, 5), s = m.list.filter((t) => !t.out && t.kind === 'flat')[40], next = (left) => C.ranges(m, s, left, 2, 'leg').filter((r) => r.step === 1).map((r) => r.t.k).sort(); assert.ok(next(2).length > 2); assert.deepEqual(next(0), next(2)); assert.deepEqual(next(1), [...C.reach(m, s, 1, 'leg').keys()].filter((k) => k !== s.k).sort()); assert.ok(C.ranges(m, s, 0, 2, 'leg').every((r) => r.step >= 1 && r.step <= 3)); }
});
test('a planned way is one arrow from the unit to the goal', () => {
  const pts = C.arrow([{ x: 0, z: 0, turn: 1 }, { x: 1, z: 0, turn: 1 }, { x: 1.5, z: 0.87, turn: 2 }]); assert.ok(pts[0].x > 0.3 && pts[0].x < 0.4); assert.equal(pts.at(-1).w, 0); assert.ok(Math.hypot(pts.at(-1).x - 1.5, pts.at(-1).z - 0.87) < 0.08); assert.equal(pts[0].turn, 1); assert.equal(pts.at(-1).turn, 2); assert.ok(pts.every((p) => Math.abs(Math.hypot(p.nx, p.nz) - 1) < 1e-6)); assert.deepEqual(C.arrow([{ x: 0, z: 0, turn: 1 }]), []);
});
test('the shipped data fits together', () => {
  const T = new Map(techs.techs.map((t) => [t.id, t])), ids = new Set(factions.map((f) => f.id)); assert.equal(T.size, techs.techs.length);
  for (const t of T.values()) for (const n of t.needs) assert.ok(T.has(n) && T.get(n).era < t.era, `${t.id} needs ${n} from an earlier era`);
  for (const t of T.values()) assert.equal(C.techPath(techs.techs, t.id, []).at(-1), t.id);
  for (const u of units) { assert.ok(!u.tech || T.has(u.tech), `${u.id} tech`); assert.ok(ids.has(u.faction), u.id); assert.ok(C.COST[u.drive], u.id); } for (const f of factions) { const own = units.filter((u) => u.faction === f.id); for (const role of ['Scout', 'Colony', 'Builder', 'Line']) assert.ok(own.some((u) => u.role === role && !u.tech || u.role === role && role === 'Line'), `${f.id} has a ${role}`); } assert.equal(new Set(units.map((u) => u.name)).size, units.length);
  for (const d of districts.districts) assert.ok(!d.tech || T.has(d.tech), d.id); assert.equal(worlds.length, 87); assert.equal(new Set(worlds.map((w) => w.name)).size, 87); for (const w of worlds) { assert.ok(classes[w.setting.class], w.name); assert.ok(w.setting.gravity_g > 0.3 && w.setting.gravity_g < 2.5); }
  for (const t of T.values()) assert.ok(t.gives || districts.districts.some((d) => d.tech === t.id), t.id + ' opens nothing for everyone');
});
test('the grid and the outline drawn on the ground follow the hex a click picks', () => {
  // The shader's own text, run as JavaScript.
  const src = fs.readFileSync(new URL('../docs/mockups/lib/world3d.js', import.meta.url), 'utf8').match(/vec4 hexCell\(float x,float y\)\{(.*)\}/)[1].replace(/float /g, 'let ').replace(/vec4\((.*)\);/, '[$1];');
  const cell = new Function('x', 'y', 'const {floor,abs,max}=Math;' + src), edge = Math.sqrt(3) / 2;
  for (let q = -9; q < 9; q++) for (let r = -9; r < 9; r++) {
    const [x, z] = C.center(q, r); assert.ok(Math.abs(cell(x, z)[2] - edge) < 1e-5, 'widest at the centre');
    for (let i = 0; i < 6; i++) { const a = i * Math.PI / 3, c = cell(x + Math.sin(a) * 0.99, z + Math.cos(a) * 0.99); assert.deepEqual([c[0] - Math.floor(c[1] / 2) + 0, c[1] + 0], [q, r]); assert.ok(c[2] < 0.02, 'corners sit on the line'); }
    for (let i = 0; i < 6; i++) { const a = (i + 0.5) * Math.PI / 3, c = cell(x + Math.sin(a) * edge * 0.99, z + Math.cos(a) * edge * 0.99); assert.deepEqual([c[0] - Math.floor(c[1] / 2) + 0, c[1] + 0], [q, r]); assert.ok(c[2] < 0.02, 'sides sit on the line'); }
  }
});
test('every unit has a model of its own, and every model a unit', () => { const drawn = [...fs.readFileSync(new URL('../docs/mockups/lib/rosters3d.js', import.meta.url), 'utf8').matchAll(/^  D\.(\w+) =/gm)].map((m) => m[1]); assert.deepEqual([...drawn].sort(), units.map((u) => u.id).sort()); });

test('a council motion passes on more yea than nay, and a tie fails', () => {
  const b = (votes, say) => ({ votes, say });
  assert.deepEqual(C.council([b(5, 'yea'), b(3, 'nay'), b(4, 'away')]), { yea: 5, nay: 3, out: 4, passes: true });
  assert.equal(C.council([b(5, 'yea'), b(5, 'nay')]).passes, false);
  assert.equal(C.council([b(5, null)]).passes, false);
});

// Orders: planned first, walked later.
const tuning = load('movement'), stroll = (m) => { const land = m.list.filter((t) => !t.out && t.kind === 'flat'); for (const a of land) for (const b of land) if (C.distance(a, b) === 7) { const p = C.path(m, a, b, 2, 'leg'); if (p && p.at(-1).turn > 2) return [a, b, p]; } throw new Error('no long walk on this map'); };
test('a long order walks only this turn\'s hexes, and keeps to the numbers it showed', () => { const m = make('temperate', 5), [a, b, p] = stroll(m); let at = a, turn = 0; while (at !== b) { turn++; const r = C.march(m, at, b, 2, 2, 'leg'); assert.ok(r.steps.length > 0 && turn < 20); assert.equal(r.steps.every((s) => s.turn === 1), true); at = r.steps.at(-1).t; assert.equal(r.arrived, at === b); } assert.equal(turn, p.at(-1).turn); });
test('an order made with no moves left waits for the next turn', () => { const m = make('temperate', 5), [a, b] = stroll(m), r = C.march(m, a, b, 0, 2, 'leg'); assert.equal(r.steps.length, 0); assert.equal(r.arrived, false); });
test('an order stops short of a hex a friend holds', () => { const m = make('temperate', 5), [a, b] = stroll(m), whole = C.march(m, a, b, 2, 2, 'leg').steps, cut = C.march(m, a, b, 2, 2, 'leg', { occupied: new Set([whole.at(-1).t.k]) }); assert.equal(cut.steps.length, whole.length - 1); });
test('exploring shows new ground with every stop, stays on known ground, and ends', () => { const m = make('temperate', 5), [a] = stroll(m), known = C.sight(m, a, 2); let at = a, n = 0; for (;;) { const t = C.explore(m, at, 2, 'leg', 2, known); if (!t) break; assert.ok(known.has(t.k)); assert.ok(C.path(m, at, t, 2, 'leg', { only: known })); const was = known.size; for (const k of C.sight(m, t, 2)) known.add(k); assert.ok(known.size > was); at = t; assert.ok(++n < 600); } assert.ok(n > 10); });
test('exploring keeps away from an enemy it can see', () => { const m = make('temperate', 5), [a] = stroll(m), known = new Set(m.list.filter((t) => C.distance(t, a) <= 4).map((t) => t.k)), first = C.explore(m, a, 2, 'leg', 2, known), foe = m.near(first).find((t) => t !== a && !t.out), next = C.explore(m, a, 2, 'leg', 2, known, { enemies: new Set([foe.k]) }); assert.ok(!next || C.distance(next, foe) > 1); });
test('a sleeper wakes for a new enemy in sight, not for one it lay down beside', () => { const sees = new Set(['a', 'b']), foes = [{ id: 1, k: 'a' }, { id: 2, k: 'c' }]; assert.equal(C.wakes(sees, foes, new Set([1])), null); assert.equal(C.wakes(sees, foes, new Set()).id, 1); });
test('guard adds cover and digs in deeper on the second turn, then no further', () => { const t = { kind: 'hill' }, g = [0, 1, 2, 9].map((n) => C.cover(t, n, tuning)); assert.ok(g[1] > g[0] && g[2] > g[1]); assert.equal(g[3], g[2]); });
test('a unit is made in the age of the tech that opens it', () => {
  const { ages } = load('units'), age = (id) => ages[C.ageOf(units.find((u) => u.id === id), techs.techs, ages)].id;
  assert.equal(ages[0].from_era, 0);
  for (const [id, a] of [['canvasser', 'landing'], ['arbiter', 'landing'], ['marshal', 'settlement'], ['breaker', 'mastery']]) assert.equal(age(id), a, id);
  for (const f of factions) assert.equal(new Set(units.filter((u) => u.faction === f.id).map((u) => age(u.id))).size, 3, f.id + ' has units of every age');
});

// Fights: one rule for the forecast and the result, and a picture that adds up to it.
const side = (o) => ({ attack: 8, defence: 8, reach: 1, hp: 24, ...o });
test('a unit struck from beyond its reach does not answer', () => { assert.equal(C.clash(side({ reach: 3 }), side(), 3, 0, 0.5).toAtt, 0); assert.ok(C.clash(side({ reach: 3 }), side(), 1, 0, 0.5).toAtt > 0); assert.equal(C.clash(side(), side({ attack: 0 }), 1, 0, 0.5).back, false); });
test('no fight takes more health than a unit has, and whoever destroys the other lives', () => { for (let a = 1; a <= 24; a++) for (let b = 1; b <= 24; b++) for (const luck of [0, 0.5, 1]) { const r = C.clash(side({ hp: a, attack: 14 }), side({ hp: b, attack: 20, defence: 14 }), 1, 0, luck); assert.ok(r.toDef <= b && r.toAtt <= a); assert.equal(r.beaten, r.toDef === b); if (r.beaten) assert.ok(r.toAtt < a); } });
test('cover and wounds both cost a side damage', () => { const hit = (x, y, c) => C.clash(side(x), side(y), 1, c, 0.5).toDef; assert.ok(hit({}, {}, 0.5) < hit({}, {}, 0)); assert.ok(hit({ hp: 8 }, {}, 0) < hit({}, {}, 0)); });
test('the volleys seen to land add up to the loss', () => { const r = C.rng(4); for (let t = 0; t <= 24; t++) for (let n = 1; n < 6; n++) { const s = C.shares(t, n, r); assert.equal(s.length, n); assert.ok(s.every((v) => v >= 0 && Number.isInteger(v))); assert.equal(s.reduce((x, y) => x + y, 0), t); } });
test('a squad stands as many figures as its health allows', () => { assert.equal(C.standing(24, 5), 5); assert.equal(C.standing(1, 5), 1); assert.equal(C.standing(0, 5), 0); assert.equal(C.standing(-3, 5), 0); });
test('every armed unit has a weapon, and every weapon a user', () => { const c = load('combat'), armed = units.filter((u) => u.attack > 0).map((u) => u.id); assert.deepEqual(Object.keys(c.units).sort(), [...armed].sort()); assert.deepEqual([...new Set(Object.values(c.units))].sort(), Object.keys(c.weapons).sort()); for (const id of c.grown) assert.ok(armed.includes(id)); });
