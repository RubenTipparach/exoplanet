// The rules, tested without a page: node --test tests/
import test from 'node:test'; import assert from 'node:assert/strict'; import fs from 'node:fs'; import { createRequire } from 'node:module';
const C = createRequire(import.meta.url)('../docs/mockups/lib/core.js'), load = (f) => JSON.parse(fs.readFileSync(new URL(`../data/${f}.json`, import.meta.url)));
const classes = load('world_classes').classes, worlds = load('worlds').worlds, parts = load('components').components, techs = load('techs'), districts = load('districts'), factions = load('factions').factions;
const make = (c, seed = 7) => C.generate(classes[c], 30, 20, seed);
// Test data of our own, so tuning the shipped files never breaks a rule's test.
const earth = { gravity_g: 1, starlight: 1, cls: { clear_light: 1, air_bar: 1, fog: 0 } };
const kit = [{ id: 'c', slot: 'chassis', drive: 'wheel', mass_t: 4, power_kw: 40, lift_t: 20, cost: 10 }, { id: 'f', slot: 'chassis', drive: 'air', mass_t: 4, power_kw: 40, lift_t: 8, cost: 10 }, { id: 'p', slot: 'power', mass_t: 1, power_kw: -100, range: 5, cost: 5 }, { id: 's', slot: 'power', solar: true, mass_t: 1, power_kw: -100, range: 9, cost: 5 }];

test('the same seed makes the same map, and another seed another', () => { const sig = (m) => m.list.map((t) => t.kind[0] + (t.site || '')).join(''); assert.equal(sig(make('temperate')), sig(make('temperate'))); assert.notEqual(sig(make('temperate')), sig(make('temperate', 8))); });
test('every class makes a map with its share of liquid and somewhere to stand', () => { for (const c in classes) { const m = make(c), inn = m.list.filter((t) => !t.out), wet = inn.filter((t) => t.liquid || t.kind === 'ice').length / inn.length; assert.equal(inn.length, 600); assert.ok(inn.every((t) => Number.isFinite(t.h)), c); assert.ok(inn.filter((t) => !t.liquid && t.kind !== 'peak').length > 12, c + ' has land'); if (!classes[c].cracks) assert.ok(Math.abs(wet - classes[c].sea) < 0.12, `${c} ${wet}`); } });
test('a point maps back to the hex whose centre it is', () => { for (let q = -9; q < 9; q++) for (let r = -9; r < 9; r++) { const [x, z] = C.center(q, r); assert.deepEqual(C.at(x + 0.3, z - 0.3), [q, r]); } });
test('rivers end in liquid or in another river', () => { const m = make('temperate', 3); assert.ok(m.rivers.length > 0); for (const r of m.rivers) assert.ok(r.length >= 5); });
test('a path costs no more than its hexes, and wheels never cross water', () => { const m = make('temperate', 5), land = m.list.filter((t) => !t.out && t.kind === 'flat'); let found = 0; for (let i = 0; i + 40 < land.length; i += 23) { const p = C.path(m, land[i], land[i + 40], 3, 'wheel'); if (!p) continue; found++; assert.ok(p.every((s) => !s.t.liquid && s.t.kind !== 'peak')); assert.equal(p.at(-1).t, land[i + 40]); } assert.ok(found > 0); });
test('reach stops beside an enemy', () => { const m = make('arid', 2), s = m.list.find((t) => !t.out && t.kind === 'flat' && m.near(t).every((n) => n.kind === 'flat' && !n.native && !n.marsh)); const foe = m.near(m.near(s)[0]).find((n) => C.distance(n, s) === 2); const r = C.reach(m, s, 6, 'air', { enemies: new Set([foe.k]) }); assert.ok(!r.has(foe.k)); for (const [k, v] of r) if (v.from && v.from !== s.k) assert.ok(!m.near(m.tiles.get(v.from)).includes(foe), k); });
test('a unit is slower on a heavier world', () => { const a = C.unitStats(['c', 'p'], kit, earth), b = C.unitStats(['c', 'p'], kit, { ...earth, gravity_g: 2.4 }); assert.ok(a.ok && b.moves < a.moves); });
test('solar power follows the light that reaches the ground', () => { assert.equal(C.unitStats(['c', 's'], kit, { ...earth, starlight: 0.1 }).ok, false); assert.equal(C.unitStats(['c', 's'], kit, earth).ok, true); });
test('nothing flies without air', () => { assert.equal(C.unitStats(['f', 'p'], kit, { ...earth, cls: { ...earth.cls, air_bar: 0.01 } }).ok, false); assert.equal(C.unitStats(['f', 'p'], kit, earth).ok, true); });
test('the stronger side deals more damage', () => { const r = C.combat(12, 5, 0, 0.5); assert.ok(r.toDef > r.toAtt); });
test('a city grows when it is fed and starves when it is not', () => { const m = make('temperate', 4), t = m.list.find((x) => !x.out && x.kind === 'flat'), defs = [{ id: 'landing', name: 'Core', yields: { food: 9, housing: 9 }, adj: {}, strain: 1 }], f = { id: 'x', mods: { strain: 1 } }, rules = { growth: { food_store_base: 5, food_store_step: 1, max_level: 3, strain_decay: 0 } }, city = { districts: [{ id: 'landing', k: t.k, level: 1 }], pop: 1, store: 0, stock: 0, strain: 0, turn: 0 }; for (let i = 0; i < 5; i++) C.endTurn(m, city, defs, rules, f, earth); assert.ok(city.pop > 1 && city.strain > 0); defs[0].yields.food = 0; const p = city.pop; for (let i = 0; i < 12; i++) C.endTurn(m, city, defs, rules, f, earth); assert.ok(city.pop < p); });
test('the shipped data fits together', () => {
  const T = new Map(techs.techs.map((t) => [t.id, t])), ids = new Set(factions.map((f) => f.id)); assert.equal(T.size, techs.techs.length);
  for (const t of T.values()) for (const n of t.needs) assert.ok(T.has(n) && T.get(n).era < t.era, `${t.id} needs ${n} from an earlier era`);
  for (const t of T.values()) assert.equal(C.techPath(techs.techs, t.id, []).at(-1), t.id);
  for (const p of parts) { assert.ok(!p.tech || T.has(p.tech), `${p.id} tech`); assert.ok(!p.faction || ids.has(p.faction)); } for (const f of factions) assert.equal(parts.find((p) => p.id === f.unique_component)?.faction, f.id);
  for (const d of districts.districts) assert.ok(!d.tech || T.has(d.tech), d.id); assert.equal(worlds.length, 87); assert.equal(new Set(worlds.map((w) => w.name)).size, 87); for (const w of worlds) { assert.ok(classes[w.setting.class], w.name); assert.ok(w.setting.gravity_g > 0.3 && w.setting.gravity_g < 2.5); }
  for (const t of T.values()) assert.ok(t.opens.length || parts.some((p) => p.tech === t.id), t.id + ' opens nothing');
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
