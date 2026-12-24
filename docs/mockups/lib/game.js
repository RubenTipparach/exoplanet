// A whole game of Exoplanet with nothing drawn: factions, cities, research, war and peace, and the computer factions that
// play them (openspec change full-turn). The page (play.html) shows what this file reports; tests/game.test.mjs plays whole
// games with it. Rules for hexes, moves, fights and city sums stay in core.js; the numbers are in data/game.json.
(function (root, make) { const node = typeof module === 'object'; const G = node ? make(require('./core.js'), require('./space.js'), require('./folk.js'), require('./wild.js')) : make(root.EXO, root.SPACE, root.FOLK, root.WILD); if (node) module.exports = G; else root.GAME = G; })(this, (C, SPACE, FOLK, WILD) => {
  'use strict';
  /** Helpers handed to space.js, folk.js and wild.js, filled at the end of this file. */
  const H = {}, Sky = SPACE.join(H), Folk = FOLK.join(H), Wild = WILD.join(H);
  /** Unit rules the game really plays. The page shows a unit's rule only when it is listed here. */
  const PLAYED = new Set(['canvasser', 'reliquary', 'chorus', 'lantern_guard', 'moss_ox', 'cutter', 'long_table', 'skimmer', 'raft_town', 'boarder', 'tether', 'hailstone', 'early_riser', 'cradle', 'riser', 'changeling', 'big_kin', 'caravan', 'ground_crew', 'porter', 'pest_control', 'first_steward', 'doorbreaker', 'torch']), rulesOf = (g, id) => faction(g, id).rules || {};
  const LEFT_OUT = new Set(['Builder', 'Envoy']), isCivil = (k) => !!k.found || k.role === 'Builder', isWet = (drive) => drive === 'hull' || drive === 'sub', pair = (a, b) => (a < b ? `${a}|${b}` : `${b}|${a}`);

  // ---- Grounds. Every body of the system has a map of its own, beside the planet's: its hexes carry the body's mark (`on`) and are found the same way
  const markOf = (b) => `b${b}:`;
  /** The map of a body, grown the first time it is asked for. Null for a giant and for the planet itself. */
  function groundOf(g, b) {
    const body = Sky.sys(g).bodies[b]; if (!body || body.home || body.type === 'giant') return null; const far = g.map.far || (g.map.far = new Map()), on = markOf(b); if (far.has(on)) return far.get(on);
    const X = g.data.space.grounds, look = X.type[body.type] || X.look[body.kind], { base, ...more } = look, cls = { ...g.data.world_classes.classes[base], ...more, barren: true }, sites = Sky.sys(g).nodes.filter((n) => n.site && n.body === b), size = Math.max(...sites.map((n) => n.site.size)) + (sites.length > 1 ? X.planet_more : 0), [cols, rows] = X.size_hexes[C.clamp(size, 1, X.size_hexes.length) - 1];
    const m = C.generate(cls, cols, rows, C.fork(g.w.setting.seed, 'body' + b), 7, on); m.body = b; m.world = { gravity_g: X.gravity_g[body.type], starlight: g.world.starlight / Math.pow(g.data.space.zones[body.zone].orbits, 2), cls }; for (const t of m.list) g.map.tiles.set(t.k, t); for (const e of m.edges) g.map.edges.add(e);
    const land = landSizes(g, m); m.pads = {}; sites.forEach((n, i) => { const x = m.W * (i + 1) / (sites.length + 1), z = m.H / 2, t = m.list.filter((q) => !q.out && !q.liquid && q.kind !== 'peak' && q.kind !== 'ice').sort((p, q) => (land.get(q.k) > 20) - (land.get(p.k) > 20) || Math.hypot(p.x - x, p.z - z) - Math.hypot(q.x - x, q.z - z) || (p.k < q.k ? -1 : 1))[0]; m.pads[n.id] = t.k; }); far.set(on, m); return m;
  }
  /** Chart a body: from now on its map is part of the game. */
  function chart(g, id, b) { const m = groundOf(g, b); if (!m || g.grounds.includes(b)) return m; g.grounds.push(b); act(g, 'ground', id, b); return m; }
  /** The map a hex, unit or city is on, and the world it lives under. */
  const mapAt = (g, o) => { const on = (o.on === undefined ? tile(g, o) || {} : o).on; return on ? g.map.far.get(on) : g.map; }, worldAt = (g, o) => mapAt(g, o).world || g.world;

  // ---- Looking things up
  const tile = (g, o) => g.map.tiles.get(o.k), player = (g, id) => g.players[id], faction = (g, id) => { const p = g.players[id]; return p.second ? g.peoples.get('second-' + p.faction) : g.peoples.get(p.faction); };
  const kindOf = (g, id) => g.kinds.get(id), techOf = (g, id) => g.techs.get(id), districtOf = (g, id) => g.data.districts.districts.find((d) => d.id === id);
  /** Who holds a hex: its soldier or scout if there is one, else whoever is there. A colony unit may share a hex with one of them. */
  const unitAt = (g, t) => { const L = g.units.filter((u) => u.k === t.k); return L.find((u) => !isCivil(kindOf(g, u.kind))) || L[0] || null; }, clashes = (g, u, o) => o !== u && (o.owner !== u.owner || isCivil(kindOf(g, o.kind)) === isCivil(kindOf(g, u.kind))), roomFor = (g, u, t) => !g.units.some((o) => o.k === t.k && clashes(g, u, o));
  const cityAt = (g, t) => g.cities.find((c) => c.k === t.k) || null;
  const unitsOf = (g, id) => g.units.filter((u) => u.owner === id), citiesOf = (g, id) => g.cities.filter((c) => c.owner === id);
  /** Raiders are at war with everyone, always. */
  const atWar = (g, a, b) => a !== b && (pair(a, b) in g.wars || g.players[a].wild === 'raiders' || g.players[b].wild === 'raiders'), rivals = (g) => g.players.filter((p) => !p.wild), armed = (g, u) => stat(g, u).attack > 0;
  /** What a people's research gives it, and its districts and strain with that put in. Worked out again when it learns something. */
  const worked = new WeakMap(); function perks(g, id) {
    const p = player(g, id), was = worked.get(p.tech); if (was && was.size === p.tech.size && was.marvels === p.marvels) return was; const add = C.gains([...g.data.techs.techs, ...(p.marvels && p.marvels.length ? Folk.wonders(g) : [])], p.marvels && p.marvels.length ? new Set([...p.tech, ...p.marvels]) : p.tech), f = faction(g, id), each = { ...g.data.game.each }; for (const [y, v] of Object.entries(add.each)) each[y] = (each[y] || 0) + v;
    const out = { ...add, size: p.tech.size, marvels: p.marvels, each, defs: g.data.districts.districts.map((d) => (add.more[d.id] ? { ...d, more: add.more[d.id] } : d)), faction: { ...f, mods: { ...f.mods, strain: (f.mods.strain ?? 1) * (1 + add.strain) } } }; worked.set(p.tech, out); return out;
  }
  const era = (g, id) => Math.max(0, ...[...player(g, id).tech].map((t) => techOf(g, t).era));
  /** The age a unit is made in: a Line unit keeps up with its people, the rest are of the age of their tech. */
  function age(g, u) { const k = kindOf(g, u.kind), ages = g.data.units.ages; if (k.role !== 'Line') return C.ageOf(k, g.data.techs.techs, ages); const e = era(g, u.owner); let n = 0; ages.forEach((a, i) => { if (e >= a.from_era) n = i; }); return n; }
  /** A unit's numbers here and now, with the rules of its own that depend on where it stands. */
  function stat(g, u, t = tile(g, u)) {
    const key = u.kind, at = key + (t.on || ''); let s = g.stats.get(at); if (!s) g.stats.set(at, (s = C.unitOn(kindOf(g, key), worldAt(g, t), kindOf(g, key).faction, rulesOf(g, u.owner))));
    let { attack, defence } = C.inAge(s, kindOf(g, key), age(g, u), g.data.units.ages);
    if (key === 'chorus') { const n = g.map.near(t).filter((m) => { const o = unitAt(g, m); return o && o.kind === 'chorus' && o.owner === u.owner; }).length; attack += n; defence += n; }
    if (key === 'big_kin' && g.map.near(t).some((m) => { const o = unitAt(g, m); return o && o.kind === 'changeling' && o.owner === u.owner; })) { attack += 4; defence += 4; }
    if (key === 'ground_crew' && [t, ...g.map.near(t)].some((m) => g.cities.some((c) => c.owner === u.owner && c.districts.some((o) => o.id === 'pad' && o.k === m.k)))) { attack += 4; defence += 4; }
    if (key === 'lantern_guard' && [t, ...g.map.near(t)].some((m) => m.site === 'ruin')) { attack *= 2; defence *= 2; }
    const p = perks(g, u.owner), k = kindOf(g, key), rides = Folk.at(g, u.owner, 'unit', u.id), more = (w) => rides.reduce((n, x) => n + (x.unit[w] || 0), 0); return { ...s, attack: Math.round(attack * (1 + p.attack)), defence: Math.round(defence * (1 + p.defence)), sight: s.sight + p.sight_hexes + more('sight_hexes'), moves: s.moves + (key === 'skimmer' && t.liquid ? 2 : 0) + p.moves + (k.found || k.role === 'Scout' ? p.moves_civil : 0) + more('moves') };
  }
  /** Cover for whoever stands on a hex: the ground, a turn or more on guard, and the walls of a city of their own. */
  /** How much of a city's cover is left to it, 1 to 0: each enemy soldier beside it past the first takes some. `a` is one about to strike from `at`. */
  function siege(g, c, a, at) { const t = tile(g, c), n = g.units.filter((x) => x !== a && armed(g, x) && atWar(g, x.owner, c.owner) && C.distance(tile(g, x), t) === 1).length + (a && at && C.distance(at, t) === 1 ? 1 : 0); return Math.max(0, 1 - Math.max(0, n - 1) * g.data.game.city.siege_cover_lost); }
  /** The cover a city gives whoever holds it: its walls, its Bulwarks and what its people have learned of walls. */
  const walls = (g, c) => ((c.capital ? 2 : 1) * g.data.game.city.cover * (faction(g, c.owner).mods.defence || 1) + c.districts.reduce((n, o) => n + (districtOf(g, o.id).cover || 0), 0)) * (1 + perks(g, c.owner).cover);
  function cover(g, u, a, at) { const t = tile(g, u), c = cityAt(g, t); return C.cover(t, u.guard, g.data.movement) + (c && c.owner === u.owner ? walls(g, c) * siege(g, c, a, at) * (a ? (a.kind === 'torch' ? 0 : rulesOf(g, a.owner).siege ?? 1) : 1) : 0); }
  const sealed = (g, id) => player(g, id).tech.has('sealed_hulls') && g.map.cls.liquid !== 'lava';
  /** Whether a drive of this player can stand on a hex at all. */
  function canStand(g, id, drive, t) { if (!t || t.out) return false; if (drive === 'air') return true; if (t.liquid && (t.cls || g.map.cls).liquid === 'lava') return false; return C.COST[drive][t.kind] !== Infinity || (t.liquid && !isWet(drive) && sealed(g, id)); }
  /** What a unit's way has to respect, from what its people can see. */
  function opt(g, u) {
    const enemies = new Set(), occupied = new Set(), closed = new Set(), seen = player(g, u.owner).seen, wild = player(g, u.owner).wild, takes = armed(g, u) && kindOf(g, u.kind).drive !== 'air' && !wild;
    for (const o of g.units) if (clashes(g, u, o) && (o.owner === u.owner || seen.has(o.k))) (atWar(g, u.owner, o.owner) ? enemies : occupied).add(o.k);
    for (const c of g.cities) if (c.owner !== u.owner && player(g, u.owner).known.has(c.k)) { if (!atWar(g, u.owner, c.owner) || wild) { closed.add(c.k); occupied.add(c.k); } else if (!takes) enemies.add(c.k); }
    return { enemies, occupied, closed, nativeFree: player(g, u.owner).faction === 'understory', roughFree: !!rulesOf(g, u.owner).rough_free, sealed: sealed(g, u.owner) };
  }
  const path = (g, u, t, o = opt(g, u)) => C.path(g.map, tile(g, u), t, stat(g, u).moves, kindOf(g, u.kind).drive, { ...o, left: u.left });

  // ---- News: what happened, for whoever should hear it
  const say = (g, to, text, k = null, kind = '') => { if (g.players[to].wild) return; g.news.push({ turn: g.turn, to, text, k, kind }); if (g.news.length > 200 && g.news[0].turn < g.turn) g.news.shift(); };
  const sayAll = (g, text, k, kind) => g.players.forEach((p) => say(g, p.id, text, k, kind));

  // ---- The record of play: every action of every player, in the order it happened. `note` moves it into the log each turn
  /** Write an action down: [verb, player, ...]. `apply` below says what each one means. */
  const act = (g, ...a) => { g.acts.push(a); };
  /** Steps from hex to hex as digits, 0 to 5. */
  const dirs = (g, from, trod) => { let t = g.map.tiles.get(from), s = ''; for (const n of trod) { s += C.DIRS.findIndex(([q, r]) => t.q + q === n.q && t.r + r === n.r); t = n; } return s; };
  const steps = (g, from, s) => { const L = []; let t = g.map.tiles.get(from); for (const d of s) { t = g.map.get(t.q + C.DIRS[d][0], t.r + C.DIRS[d][1], t.on); L.push(t); } return L; };
  /** Do a recorded action to a game made by `rebuild`. Returns what there is to show of it: { t: 'walk' | 'fight', ... } or null. */
  function apply(g, [verb, id, a, b, c, d, e, f]) {
    const unit = (n) => g.units.find((u) => u.id === n), city = (n) => g.cities.find((x) => x.id === n), p = g.players[id], land = () => { g.land = landFor(g, g.cities); };
    if (verb === 'ground') { if (groundOf(g, a) && !g.grounds.includes(a)) g.grounds.push(a); return null; }
    if (verb === 'sky') { SPACE.put(p, [a, b, c, d, e, f]); return null; } if (verb === 'folk') { FOLK.put(p, [a, b, c, d, e, f]); return null; }
    if (verb === 'move') { const u = unit(a), from = u.k, trod = steps(g, from, b); if (trod.length) u.k = trod[trod.length - 1].k; return { t: 'walk', u, from, trod }; }
    if (verb === 'shift') unit(a).k = b;
    else if (verb === 'fight') { const x = unit(a), y = unit(b), trod = steps(g, x.k, c); if (trod.length) x.k = trod[trod.length - 1].k; x.hp -= e; y.hp -= d; return { t: 'fight', a: x, b: y, steps: trod, out: { toDef: d, toAtt: e, back: !!f[0] }, n: f[1], city: null }; }
    else if (verb === 'unit') g.units.push({ id: b, owner: id, kind: a, k: c, hp: C.HEALTH, left: 0, fought: false, goal: null, foe: null, duty: null, guard: 0, before: [] });
    else if (verb === 'lose') g.units = g.units.filter((u) => u.id !== a);
    else if (verb === 'out') { g.units = g.units.filter((u) => u.owner !== id); p.out = true; for (const k of Object.keys(g.wars)) if (k.split('|').includes(String(id))) delete g.wars[k]; }
    else if (verb === 'found') { g.units = g.units.filter((u) => u.id !== a); g.cities.push({ id: b, owner: id, name: c, k: d, pop: g.data.game.start.pop, rest: true, project: null, districts: [{ id: 'landing', k: d, level: 1 }] }); land(); }
    else if (verb === 'district') { city(a).districts.push({ id: b, k: c, level: 1 }); land(); }
    else if (verb === 'raze') { const x = city(a); x.districts = x.districts.filter((o) => o.k !== b); land(); }
    else if (verb === 'take') { city(a).owner = id; land(); }
    else if (verb === 'camp') g.camps.push({ k: a }); else if (verb === 'burn') g.camps = g.camps.filter((x) => x.k !== a); else if (verb === 'wonder') { g.wonders = { ...g.wonders, [a]: b }; Folk.crown(g); }
    else if (verb === 'learn') p.tech.add(a); else if (verb === 'goal') p.goal = a;
    else if (verb === 'war') g.wars[pair(id, a)] = g.turn; else if (verb === 'peace') delete g.wars[pair(id, a)];
    return null;
  }

  // ---- Orders a player gives a city, a people or a unit. Everyone's go through here
  /** Set what a city builds, or null to stop. */
  function build(g, c, q) { const same = JSON.stringify(q || null) === JSON.stringify(c.project || null); c.project = q || null; if (q) c.rest = false; if (!same) act(g, 'build', c.owner, c.id, ...(q ? [q.kind, q.id, ...(q.k ? [q.k] : [])] : [])); }
  /** Set a city's switch: 'auto', 'rest' or 'double'. */
  function set(g, c, what, on) { if (!!c[what] === !!on) return; c[what] = !!on; act(g, 'set', c.owner, c.id, what, on ? 1 : 0); }
  /** Choose what a people learn toward. */
  function seek(g, id, tech) { const p = player(g, id); if (p.goal === tech) return; p.goal = tech; if (tech) act(g, 'goal', id, tech); }
  /** Plan a unit's way to a hex. */
  function send(g, u, k) { cancel(u); u.goal = k; act(g, 'plan', u.owner, u.id, k); }

  // ---- Starting
  /** How good a hex is to found on: what stands within two hexes of it. */
  function siteScore(g, t, id) {
    const sea = !!faction(g, id).mods.flat_liquid, afloat = !sea && sealed(g, id), key = t.k + sea + afloat; if (g.sites.has(key)) return g.sites.get(key); let s = 0;
    for (let q = -2; q <= 2; q++) for (let r = -2; r <= 2; r++) { const n = g.map.get(t.q + q, t.r + r, t.on); if (!n || C.distance(n, t) > 2) continue; if (n.out) { s -= 0.6; continue; } s += n.kind === 'flat' ? 1.1 : n.kind === 'hill' ? 1 : n.kind === 'peak' ? -0.3 : n.kind === 'shallow' ? (sea ? 1.3 : afloat ? 0.9 : 0.5) : n.kind === 'deep' ? (sea ? 0.6 : 0) : 0.5; if (n.native) s += 0.3; if (n.river || n.marsh) s += 0.3; if (n.site) s += 1.5; }
    g.sites.set(key, s); return s;
  }
  /** A world with little sea, or a molten one. Any faction can land on any world: here the people of the sea come on wheels. */
  const dry = (cls) => cls.liquid === 'lava' || cls.sea < 0.2;
  /** Set up everything that follows from the save: the map, the lookups. Nothing here is saved. */
  function dress(g, data) {
    g.acts = g.acts || []; g.grounds = g.grounds || [];
    const s = g.setup, w = data.worlds.worlds.find((x) => x.name === s.world), cls = data.world_classes.classes[w.setting.class];
    const hide = (k, v) => Object.defineProperty(g, k, { value: v, writable: true, enumerable: false, configurable: true });
    hide('data', data); hide('peoples', new Map([...data.factions.factions, ...WILD.peoples(data)].map((f) => [f.id, f]))); for (const f of data.factions.factions) { const s = (data.game.seconds || {})[f.id]; if (s) g.peoples.set('second-' + f.id, { ...f, ...s, second: true }); } hide('w', w); hide('world', { gravity_g: w.setting.gravity_g, starlight: w.measured.starlight_earth ?? 0.3, cls }); hide('map', C.generate(cls, s.cols, s.rows, s.seed));
    hide('kinds', new Map([...data.units.units, data.space.crew].map((u) => [u.id, dry(cls) && isWet(u.drive) && (u.found || u.role === 'Scout') ? { ...u, drive: 'amph' } : u]))); hide('techs', new Map(data.techs.techs.map((t) => [t.id, t]))); hide('stats', new Map()); hide('rules', { ...data.districts, growth: { ...data.districts.growth, food_store_base: data.game.pace.food_store_base, food_store_step: data.game.pace.food_store_step } }); hide('sites', new Map()); hide('land', new Map()); hide('log', []); (g.cities || []).forEach((c) => { c.hands = data.game.hands_per_district; }); for (const b of g.grounds) groundOf(g, b); survey(g); return g;
  }
  /** Start a game. `setup` is { world, seed, cols, rows, level, factions: [ids], human: index or -1 }. */
  function create(data, setup) {
    const T = data.game, g = dress({ v: 1, setup: { ...setup }, turn: 1, next: 1, fights: 0, players: [], units: [], cities: [], wars: {}, spoils: {}, truces: {}, offers: [], news: [], acts: [], over: null }, data);
    g.players = setup.factions.map((f, id) => ({ ...person(g, id, f, id === setup.human), ...(setup.factions.indexOf(f) < id ? { second: 1 } : {}) }));
    const taken = [], inside = g.map.list.filter((t) => !t.out && t.col > 2 && t.row > 2 && t.col < g.map.cols - 3 && t.row < g.map.rows - 3), size = landSizes(g);
    for (const p of g.players) {
      const sea = p.faction === 'tidewright' && !dry(g.world.cls), ok = inside.filter((t) => (sea ? t.kind === 'shallow' && t.shore : !t.liquid && t.kind !== 'peak' && t.kind !== 'ice')), pool = ok.length ? ok : inside.filter((t) => !t.liquid && t.kind !== 'peak'); let best = null, top = -1e9;
      for (const t of pool) { const far = taken.length ? Math.min(...taken.map((o) => C.distance(o, t))) : 12, v = siteScore(g, t, p.id) + Math.min(far, 13) * 2.4 + (sea ? 0 : Math.min(size.get(t.k) || 0, 60) * 0.12 + Math.min(size.get(t.k) || 0, 20) * 0.5); if (v > top) { top = v; best = t; } }
      taken.push(best); const roster = [...g.kinds.values()].filter((u) => u.faction === p.faction), first = roster.find((u) => u.role === 'Scout'), scout = C.unitOn(first, g.world).ok ? first : roster.find((u) => u.role === 'Line');
      for (const k of [roster.find((u) => u.role === 'Colony'), scout, roster.find((u) => u.role === 'Line')]) spawn(g, p.id, k.id, best);
    }
    // A planet of small islands: everyone lands knowing how to cross the water, or they would be stuck on the first one
    g.isles = Math.max(...size.values()) < T.start.island_hexes; if (g.isles) g.players.forEach((p) => p.tech.add('sealed_hulls'));
    g.players.forEach((p) => look(g, p.id)); Wild.settle(g, taken); g.players.forEach((p) => look(g, p.id)); return g;
  }
  const person = (g, id, faction, human) => ({ id, faction, human, tech: new Set(), goal: null, prog: 0, science: 0, energy: g.data.game.start.energy, income: 0, known: new Set(), seen: new Set(), met: [], founded: 0, ruins: [], held: 0, out: false });
  /** How many hexes of land hang together with each hex. */
  function landSizes(g, map = g.map) { const out = new Map(); for (const t of map.list) { if (t.out || t.liquid || t.kind === 'peak' || out.has(t.k)) continue; const all = [t], seen = new Set([t.k]); for (const a of all) for (const n of map.near(a)) if (!n.out && !n.liquid && n.kind !== 'peak' && !seen.has(n.k)) { seen.add(n.k); all.push(n); } all.forEach((a) => out.set(a.k, all.length)); } return out; }
  /** Where a new unit would stand: the nearest hex to `t` with room for it, or nothing when all of them are taken. */
  function berth(g, id, kind, t, ring = mapAt(g, t).list.filter((n) => C.distance(n, t) <= 3)) { const { drive } = kindOf(g, kind); return ring.filter((n) => canStand(g, id, drive, n) && n.kind !== 'peak' && roomFor(g, { owner: id, kind }, n) && !g.cities.some((c) => c.k === n.k && c.owner !== id)).sort((a, b) => !!unitAt(g, a) - !!unitAt(g, b) || C.distance(a, t) - C.distance(b, t) || (a.k < b.k ? -1 : 1))[0]; }
  /** Put a new unit on the nearest free hex it can stand on, or return null when there is none within three. */
  function spawn(g, id, kind, t) {
    const spot = berth(g, id, kind, t); if (!spot) return null;
    const u = { id: g.next++, owner: id, kind, k: spot.k, hp: C.HEALTH, left: 0, fought: false, goal: null, foe: null, duty: null, guard: 0, before: [] }; g.units.push(u); act(g, 'unit', id, kind, u.id, u.k); u.left = stat(g, u).moves; return u;
  }

  // ---- Sight
  const range = (g, u) => { const s = stat(g, u); return s.sight + (s.drive === 'air' ? 1 : 0); };
  /** Work out all a people see now, and who that lets them meet. */
  function look(g, id) {
    const p = player(g, id), seen = new Set(); for (const u of unitsOf(g, id)) for (const k of C.sight(g.map, tile(g, u), range(g, u))) seen.add(k);
    for (const c of citiesOf(g, id)) for (const o of c.districts) { const t = g.map.tiles.get(o.k); seen.add(t.k); g.map.near(t).forEach((n) => seen.add(n.k)); if (o.id === 'landing') for (const k of C.sight(g.map, t, 2)) seen.add(k); }
    if (!p.wild) { const out = Sky.sights(g, id); out.seen.forEach((k) => seen.add(k)); out.known.forEach((k) => p.known.add(k)); }
    p.seen = seen; if (p.wild) p.known = new Set(seen); else seen.forEach((k) => p.known.add(k)); meet(g, id);
  }
  function meet(g, id) {
    const p = player(g, id); if (p.wild === 'raiders') return; for (const o of [...g.units, ...g.cities]) if (o.owner !== id && player(g, o.owner).wild !== 'raiders' && !p.met.includes(o.owner) && p.seen.has(o.k)) {
      const q = player(g, o.owner); for (const [a, b] of [[p, q], [q, p]]) { if (!a.met.includes(b.id)) a.met.push(b.id); say(g, a.id, `You have met ${faction(g, b.id).name}`, o.k, 'meet'); a.energy += g.data.game.meet_energy * (rulesOf(g, a.id).meet || 0); }
    }
  }
  const canSee = (g, id, o) => o.owner === id || player(g, id).seen.has(o.k);

  // ---- Walking
  /**
   * Walk as much of a unit's order as its moves allow, seeing as it goes. It stops when someone new comes into view. Returns
   * the hexes walked, or null when the way is shut. Entering an empty enemy city takes it.
   */
  function walk(g, u) {
    const was = u.k;
    if (!u.goal) return []; const goal = g.map.tiles.get(u.goal), o = opt(g, u), m = C.march(g.map, tile(g, u), goal, u.left, stat(g, u).moves, kindOf(g, u.kind).drive, o);
    if (m && !m.steps.length && C.distance(tile(g, u), goal) > 1) return []; if (!m || (!m.steps.length && u.left > 0)) { u.goal = u.foe = null; return null; }
    const trod = [], seen = () => g.units.filter((x) => x.owner !== u.owner && player(g, u.owner).seen.has(x.k)).length; let count = seen();
    for (const s of m.steps) {
      const other = g.units.find((o) => o.k === s.t.k && clashes(g, u, o)); if (other && other.owner !== u.owner) break; if (!other && cityAt(g, s.t) && cityAt(g, s.t).owner !== u.owner && !atWar(g, u.owner, cityAt(g, s.t).owner)) break;
      trod.push(s); u.k = s.t.k; look(g, u.owner); if (other) continue; const n = seen(); if (n > count && s !== m.steps[m.steps.length - 1]) { count = n; break; } count = n; if (cityAt(g, s.t) && cityAt(g, s.t).owner !== u.owner) break;
    }
    while (trod.length && !roomFor(g, u, trod[trod.length - 1].t)) trod.pop(); if (!trod.length) { u.k = m.steps.length ? startOf(g, u, m.steps[0].t) : u.k; u.goal = null; if (u.k !== was) act(g, 'shift', u.owner, u.id, u.k); return []; }
    const end = trod[trod.length - 1]; act(g, 'move', u.owner, u.id, dirs(g, was, trod.map((s) => s.t))); u.k = end.t.k; u.left = end.left; u.guard = 0; if (u.k === u.goal) u.goal = u.foe = null; arrive(g, u); look(g, u.owner); return trod.map((s) => s.t);
  }
  const startOf = (g, u, first) => { const free = [u.k, ...g.map.near(first).map((n) => n.k)].find((k) => { return roomFor(g, u, { k }) && canStand(g, u.owner, kindOf(g, u.kind).drive, g.map.tiles.get(k)); }); return free || u.k; };
  /** What a unit finds where it stops. */
  function arrive(g, u) {
    const t = tile(g, u), c = cityAt(g, t), p = player(g, u.owner); if (c && c.owner !== u.owner && atWar(g, c.owner, u.owner)) take(g, c, u.owner);
    Wild.burn(g, u); if (t.on && armed(g, u)) Sky.seize(g, u);
    if (t.site === 'ruin' && !p.wild && !p.ruins.includes(t.k)) { p.ruins.push(t.k); act(g, 'ruin', u.owner, t.k); const r = g.data.game.ruin, n = Math.round((r.science + r.science_per_turn_number * g.turn) * (1 + Folk.at(g, u.owner, 'unit', u.id).reduce((a, x) => a + (x.unit.ruin || 0), 0))); p.prog += n; Wild.wish(g, u.owner, 'ruin'); say(g, u.owner, `${kindOf(g, u.kind).name} read a ruin: ${n} science`, t.k, 'ruin'); }
  }

  // ---- War and peace
  function declare(g, a, b) { if (a === b || atWar(g, a, b)) return; act(g, 'war', a, b); g.wars[pair(a, b)] = g.turn; g.spoils[pair(a, b)] = 0; delete g.truces[pair(a, b)]; g.offers = g.offers.filter((o) => pair(o.from, o.to) !== pair(a, b)); for (const p of g.players) if (p.id === a || p.id === b || (p.met.includes(a) && p.met.includes(b))) say(g, p.id, p.id === a ? `You are at war with ${faction(g, b).name}` : `${faction(g, a).name} declared war on ${p.id === b ? 'you' : faction(g, b).name}`, null, 'war'); }
  function makePeace(g, a, b) { if (!atWar(g, a, b)) return; act(g, 'peace', a, b); delete g.wars[pair(a, b)]; g.truces[pair(a, b)] = g.turn; g.offers = g.offers.filter((o) => pair(o.from, o.to) !== pair(a, b)); for (const u of g.units) if (u.foe) u.goal = u.foe = null; for (const p of g.players) if (p.id === a || p.id === b) say(g, p.id, `Peace with ${faction(g, p.id === a ? b : a).name}`, null, 'peace'); }
  /** Turn down an offer of peace, by a word or by silence. They do not ask again for a while. */
  function refuse(g, o) { act(g, 'refuse', o.to, o.from); g.offers = g.offers.filter((x) => x !== o); g.snubs = { ...g.snubs, [pair(o.from, o.to)]: g.turn }; }
  /** Strength in the field: what a people's armed units add up to. */
  const power = (g, id) => unitsOf(g, id).reduce((s, u) => { const v = stat(g, u); return s + (v.attack ? (v.attack + v.defence) * (0.4 + 0.6 * u.hp / C.HEALTH) : 0); }, 0);
  /** Whether a computer faction would take peace from another now. */
  function wantsPeace(g, id, other) { const since = g.turn - g.wars[pair(id, other)], sated = (g.spoils[pair(id, other)] || 0) >= g.data.game.war_ends_after_cities, r = power(g, id) / (power(g, other) + 6); return since >= 6 && (sated || r < 0.85 || (since > 22 && r < 2.5) || since > 45 || (since > 12 && r < 1.5)); }

  // ---- Fighting
  /** From where a unit would strike this turn: its own hex, or the nearest one in reach. Null when it cannot. */
  function stand(g, a, b, o = opt(g, a)) {
    const s = stat(g, a), from = tile(g, a), to = tile(g, b); if (!s.attack || a.fought) return null; if (C.distance(from, to) <= s.reach) return { t: from, steps: [] }; if (a.left <= 0 || C.distance(from, to) > s.reach + s.moves * 2) return null;
    const R = C.reach(g.map, from, a.left, s.drive, o); let best = null; for (const [, r] of R) if (r.t !== from && !r.full && roomFor(g, a, r.t) && C.distance(r.t, to) <= s.reach && (!best || r.cost < best.cost || (r.cost === best.cost && r.t.k < best.t.k))) best = r; if (!best) return null;
    const steps = []; for (let r = best; r.from; r = R.get(r.from)) steps.unshift(r.t); return { t: best.t, steps };
  }
  /** What a fight would cost both sides, at a given luck from 0 to 1. */
  /** What an attacker's own trade does to this one target: a share on its attack. */
  const edge = (g, a, b) => { const t = tile(g, b), c = cityAt(g, t); return (a.kind === 'hailstone' && !c && t.kind === 'flat') || (a.kind === 'doorbreaker' && c) || (a.kind === 'pest_control' && player(g, b.owner).wild === 'raiders') ? 2 : 1; };
  function forecast(g, a, b, at, luck) { const s = stat(g, a, at); return C.clash({ ...s, attack: s.attack * edge(g, a, b), hp: a.hp }, { ...stat(g, b), hp: b.hp }, C.distance(at, tile(g, b)), cover(g, b, a, at), luck); }
  /** One attack, walked to first if need be. Returns { a, b, steps, out, n, won, city }, or null when it cannot be made. */
  function attack(g, a, b) {
    b = unitAt(g, tile(g, b)) || b; const s = stand(g, a, b); if (!s) return null; if (!atWar(g, a.owner, b.owner)) declare(g, a.owner, b.owner);
    const from = a.k; if (s.steps.length) { a.k = s.t.k; a.guard = 0; look(g, a.owner); } const n = ++g.fights, out = forecast(g, a, b, s.t, C.hash(n, a.id, b.id, g.setup.seed)), hp = [a.hp, b.hp], place = tile(g, b), c = cityAt(g, place);
    act(g, 'fight', a.owner, a.id, b.id, dirs(g, from, s.steps), out.toDef, out.toAtt, [out.back ? 1 : 0, n]); a.hp -= out.toAtt; b.hp -= out.toDef; a.fought = true; a.goal = a.foe = a.duty = null; a.guard = 0; if (a.kind !== 'cutter') a.left = 0; if (b.duty === 'sleep') b.duty = null;
    const word = (id) => (b.hp <= 0 ? (id === a.owner ? 'destroyed' : 'lost') : a.hp <= 0 ? (id === a.owner ? 'lost' : 'destroyed') : ''); for (const [me, it, id] of [[a, b, a.owner], [b, a, b.owner]]) { const mine = kindOf(g, me.kind).name, its = kindOf(g, it.kind).name; say(g, id, word(id) === 'lost' ? `${mine} was lost to ${its}` : word(id) ? `${mine} destroyed ${its}` : `${mine} fought ${its}`, place.k, 'fight'); }
    let city = null; const fell = b.hp <= 0; if (fell) { drop(g, b); if (!unitsOf(g, b.owner).some((u) => u.k === place.k && !isCivil(kindOf(g, u.kind)))) for (const u of unitsOf(g, b.owner)) if (c && u.k === place.k) drop(g, u); if (c && c.owner !== a.owner && a.hp > 0 && !player(g, a.owner).wild && C.distance(tile(g, a), place) === 1 && canStand(g, a.owner, kindOf(g, a.kind).drive, place) && kindOf(g, a.kind).drive !== 'air') { act(g, 'move', a.owner, a.id, dirs(g, a.k, [place])); a.k = place.k; city = c; arrive(g, a); } } if (a.hp <= 0) drop(g, a); look(g, a.owner); if (!player(g, b.owner).out) look(g, b.owner);
    return { a, b, steps: s.steps, out, n, hp, city };
  }
  const drop = (g, u) => { act(g, 'lose', u.owner, u.id); g.units.splice(g.units.indexOf(u), 1); fall(g, u.owner); };
  function take(g, c, id) {
    const was = c.owner, T = g.data.game.city; g.spoils[pair(was, id)] = (g.spoils[pair(was, id)] || 0) + 1; c.owner = id; act(g, 'take', id, c.id); if (!rulesOf(g, id).keeps_people) c.pop = Math.max(1, Math.floor(c.pop * T.taken_pop_share)); player(g, id).energy += rulesOf(g, id).plunder_energy || 0; c.project = null; c.stock = 0; c.double = false; survey(g); Folk.crown(g); sayAllWho(g, [id, was], (p) => (p === id ? `You took ${c.name}` : p === was ? `${c.name} was taken by ${faction(g, id).name}` : `${faction(g, id).name} took ${c.name}`), c.k, 'city'); look(g, id); fall(g, was); if (!player(g, was).out) look(g, was);
  }
  const sayAllWho = (g, who, text, k, kind) => { for (const p of g.players) if (who.includes(p.id) || who.some((w) => p.met.includes(w))) say(g, p.id, text(p.id), k, kind); };
  /** A people with no city and nobody to found one is out. The last one left has won. */
  function fall(g, id) {
    const p = player(g, id); if (p.wild === 'raiders' || p.out || citiesOf(g, id).length || ((p.adrift || 0) < g.data.game.adrift_turns && unitsOf(g, id).some((u) => kindOf(g, u.kind).found))) return; p.out = true; act(g, 'out', id); p.goal = null; g.units = g.units.filter((u) => u.owner !== id); for (const k of Object.keys(g.wars)) if (k.split('|').includes(String(id))) delete g.wars[k]; g.offers = g.offers.filter((o) => o.from !== id && o.to !== id); sayAll(g, `${faction(g, id).name} is gone`, null, 'war');
    const left = rivals(g).filter((q) => !q.out); if (left.length === 1 && !g.over) g.over = { winner: left[0].id, how: 'last' };
  }

  // ---- Cities
  /** Give every hex near a city to the city nearest it, first come first served on a tie. */
  const survey = (g) => { g.land = landFor(g, g.cities); };
  /** The hexes a city standing on a hex may hold, nearest first come first served, in the map's own order. */
  const round_ = (g, core) => { const kept = g.map.rounds || (g.map.rounds = new Map()); let L = kept.get(core.k); if (!L) { L = []; for (const t of mapAt(g, core).list) { const d = C.distance(t, core); if (!t.out && d <= g.data.game.city.radius_hexes) L.push([t, d]); } kept.set(core.k, L); } return L; };
  function landFor(g, cities) { const land = new Map(); for (const c of cities) { for (const [t, d] of round_(g, tile(g, c))) { const had = land.get(t.k); if (!had || d < had.d) land.set(t.k, { d, city: c }); } } for (const c of cities) for (const o of c.districts) land.set(o.k, { d: 0, city: c }); return land; }
  /** Whose land a hex is: a player's number, or null. */
  const landOf = (g, t) => { const l = g.land.get(t.k); return l ? l.city.owner : null; };
  /** Why a people cannot found a city here, or null. */
  function foundRefusal(g, id, t) {
    if (!t || t.out) return 'Off the map'; if (t.kind === 'peak') return 'Too steep'; if (t.liquid && (t.cls || g.map.cls).liquid === 'lava') return 'Not on lava'; if (t.liquid && !faction(g, id).mods.flat_liquid) { if (!sealed(g, id)) return 'Needs Sealed Hulls to float'; if (t.kind !== 'shallow') return 'Too deep to float'; } const own = landOf(g, t); if (own !== null && own !== id) return 'Another people hold this land';
    return g.cities.some((c) => C.distance(tile(g, c), t) < g.data.game.city.gap_hexes) ? `Cities stand ${g.data.game.city.gap_hexes} hexes apart` : null;
  }
  /** Turn a colony unit into a city. */
  function found(g, u) {
    const id = u.owner, t = tile(g, u), T = g.data.game, p = player(g, id); if (!kindOf(g, u.kind).found || foundRefusal(g, id, t)) return null; const names = T.cities[p.faction], n = p.founded++, first = n === 0;
    const c = raise(g, id, (p.second ? 'New ' : '') + names[n % names.length] + (n >= names.length ? ' ' + (Math.floor(n / names.length) + 1) : ''), t, u.id, first, T.start.pop + (rulesOf(g, id).founding_pop || 0)); g.units.splice(g.units.indexOf(u), 1); if (first) { const id = T.start.free_district, spot = bestSpot(g, c, id); if (spot) grow(g, c, id, spot.t); } if (u.kind === 'reliquary') p.prog += 15; if (u.kind === 'caravan') { const spot = bestSpot(g, c, 'exchange'); if (spot) grow(g, c, 'exchange', spot.t); }
    look(g, id); say(g, id, `${c.name} is founded`, c.k, 'city'); return c;
  }
  /** Stand a city on a hex. `from` is the unit it was made of, 0 for none. */
  function raise(g, id, name, t, from, first = true, pop = g.data.game.start.pop) {
    const T = g.data.game, c = { id: g.next++, owner: id, by: id, name, k: t.k, capital: first, districts: [{ id: 'landing', k: t.k, level: 1 }], pop, stock: T.start.stock_industry, store: 0, strain: 0, turn: 1, double: false, each: T.each, hands: T.hands_per_district, shift: T.shift, project: null };
    act(g, 'found', id, from, c.id, c.name, c.k); g.cities.push(c); survey(g); return c;
  }
  /** Add a finished district to a city. */
  function grow(g, c, id, t) { act(g, 'district', c.owner, c.id, id, t.k); c.districts.push({ id, k: t.k, level: 1 }); survey(g); }
  /** A people's faction as it is in one city: the pioneers near it raise what it makes. */
  function local(g, c) { const p = perks(g, c.owner), near = Folk.near(g, c), ys = Object.keys(near).filter((y) => y !== 'build'); if (!ys.length) return p.faction; const mods = { ...p.faction.mods }; for (const y of ys) mods[y] = (mods[y] ?? 1) * (1 + near[y]); return { ...p.faction, mods }; }
  const sum = (g, c) => { const p = perks(g, c.owner); return C.cityTurn(mapAt(g, c), { ...c, each: p.each }, p.defs, local(g, c), worldAt(g, c)); };
  /** Why a city may not build a district on a hex, or null. */
  function districtRefusal(g, c, id, t) { if (id === 'pad' && t && t.on) return 'Only on the home planet'; const no = C.districtRefusal(mapAt(g, c), c, districtOf(g, id), t, faction(g, c.owner), sealed(g, c.owner)); if (no) return no; const l = g.land.get(t.k); return !l || l.city !== c ? 'Outside its land' : null; }
  const spots = (g, c, id) => { const at = new Map(); for (const o of c.districts) for (const n of g.map.near(g.map.tiles.get(o.k))) if (!at.has(n.k) && !districtRefusal(g, c, id, n)) at.set(n.k, n); return [...at.values()]; };
  /** What a district would add to a city, yield by yield. */
  function preview(g, c, id, t, was = sum(g, c)) { const now = sum(g, { ...c, districts: [...c.districts, { id, k: t.k, level: 1 }] }), d = {}; for (const k of ['food', 'industry', 'energy', 'science', 'housing', 'trade', 'strain']) d[k] = Math.round((now[k] - was[k]) * 10) / 10; return d; }
  /** What a yield is worth to a city now. Hungry, crowded or dark cities value what they lack. */
  function worth(c, was, d, rich) { const crowded = c.pop >= was.housing - 1, hungry = was.surplus < 2, dark = was.energy < 1; return d.food * (hungry ? 2 : was.surplus > 5 + c.pop * 0.3 ? 0.1 : crowded ? 0.5 : 1) + d.industry * 1.3 + d.energy * (dark ? 2 : rich ? 0.1 : 0.7) + d.science * 1.3 + d.housing * (crowded ? 2 : 0.3) + d.trade * 0.7 - d.strain * (c.strain > 45 ? 3 : 0.4); }
  function bestSpot(g, c, id) { const was = sum(g, c); let best = null; for (const t of spots(g, c, id)) { const gain = preview(g, c, id, t, was), v = worth(c, was, gain, player(g, c.owner).energy > 200); if (!best || v > best.v) best = { t, v, gain }; } return best; }
  /** Units this people can make at all by now. */
  const knowsUnit = (g, id, k) => k.faction === player(g, id).faction && !LEFT_OUT.has(k.role) && (k.role === 'Line' || !k.tech || player(g, id).tech.has(k.tech)) && C.unitOn(k, g.world, k.faction).ok && !(isWet(k.drive) && g.map.cls.liquid === 'lava');
  const unitCost = (g, id, k) => Math.round(C.unitOn(k, g.world, k.faction, rulesOf(g, id)).cost * g.data.game.pace.cost * (1 + perks(g, id).build) * (k.id === 'riser' ? Math.max(0.7, 1 - 0.04 * unitsOf(g, id).filter((u) => u.kind === 'riser').length) : 1)), districtCost = (g, id, d, t) => Math.round(C.districtCost(g.map, d, t, faction(g, id)) * g.data.game.pace.cost * (1 + perks(g, id).build));
  /** What pioneers near a city take off the cost of whatever it builds. */
  const cut = (g, c, n) => { const v = Folk.near(g, c).build; return v ? Math.round(n * (1 + v)) : n; }, hasPad = (c) => c.districts.some((o) => o.id === 'pad');
  /** All a city can build now: [{ kind, id, name, cost, line }]. */
  function choices(g, c) {
    const t = tile(g, c), ring = mapAt(g, t).list.filter((n) => C.distance(n, t) <= 3), open = new Map(), room = (k) => { const w = k.drive + isCivil(k); if (!open.has(w)) open.set(w, !!berth(g, c.owner, k.id, t, ring)); return open.get(w); }, units = [...g.kinds.values()].filter((k) => knowsUnit(g, c.owner, k) && room(k) && !(t.on && (isWet(k.drive) || !C.unitOn(k, worldAt(g, c), k.faction).ok)) && (!isWet(k.drive) || g.map.list.some((n) => n.liquid && !n.out && C.distance(n, t) <= 3))).map((k) => ({ kind: 'unit', id: k.id, name: k.name, cost: cut(g, c, unitCost(g, c.owner, k)), role: k.role }));
    const districts = g.data.districts.districts.filter((d) => d.id !== 'landing' && (!d.tech || player(g, c.owner).tech.has(d.tech)) && spots(g, c, d.id).length).map((d) => ({ kind: 'district', id: d.id, name: d.name, line: d.line, cost: cut(g, c, districtCost(g, c.owner, d, { liquid: true, shore: true })) })), wonders = Folk.open(g, c.owner).map((w) => ({ kind: 'wonder', id: w.id, name: w.name, line: w.line, cost: cut(g, c, wonderCost(g, w)) })), parts = hasPad(c) ? Sky.groundParts(g, c.owner).map((x) => ({ kind: 'part', id: x.id, name: x.name, line: x.line, mass_t: x.mass_t, cost: cut(g, c, Sky.partCost(g, x)) })) : []; const e = ending(g, c.owner); return { units, districts, wonders, parts, ending: e.industry && player(g, c.owner).tech.has(e.tech) ? { kind: 'ending', id: e.tech, name: e.name, line: e.line, cost: e.industry } : null };
  }
  const wonderCost = (g, w) => Math.round(w.cost * g.data.game.pace.cost);
  const projectCost = (g, c) => { const q = c.project; return !q ? 0 : q.kind === 'ending' ? ending(g, c.owner).industry : cut(g, c, q.kind === 'unit' ? unitCost(g, c.owner, kindOf(g, q.id)) : q.kind === 'wonder' ? wonderCost(g, Folk.wonder(g, q.id)) : q.kind === 'part' ? Sky.partCost(g, Sky.partOf(g, q.id)) : districtCost(g, c.owner, districtOf(g, q.id), g.map.tiles.get(q.k))); };
  /** The name of anything a city can build. */
  const nameOf = (g, id, q) => (q.kind === 'unit' ? kindOf(g, q.id).name : q.kind === 'ending' ? ending(g, id).name : q.kind === 'wonder' ? Folk.wonder(g, q.id).name : q.kind === 'part' ? Sky.partOf(g, q.id).name : districtOf(g, q.id).name);
  const turnsLeft = (g, c, cost = projectCost(g, c)) => { const s = sum(g, c).industry; return Math.max(1, s > 0 ? Math.ceil((cost - c.stock) / s) : 99); };
  /** What it takes in energy to have the project done next turn. */
  const hurryCost = (g, c) => Math.max(0, Math.ceil((projectCost(g, c) - c.stock) * g.data.game.hurry_energy_per_industry * (1 + perks(g, c.owner).hurry) * (1 + (rulesOf(g, c.owner).hurry || 0))));
  function hurry(g, c) { const p = player(g, c.owner), n = hurryCost(g, c); if (!c.project || !n || p.energy < n) return false; act(g, 'hurry', c.owner, c.id, n); p.energy -= n; c.stock = projectCost(g, c); return true; }
  function complete(g, c) {
    const q = c.project, cost = projectCost(g, c); if (!q || c.stock < cost) return; if (q.kind === 'ending') { g.over = g.over || { winner: c.owner, how: 'own' }; return; } if (q.kind === 'district') { if (districtRefusal(g, c, q.id, g.map.tiles.get(q.k))) { c.project = null; return; } grow(g, c, q.id, g.map.tiles.get(q.k)); } else if (q.kind === 'wonder') { c.stock -= cost; c.project = null; Folk.finish(g, c, q.id); return; } else if (q.kind === 'part') Sky.did(g, c.owner, 'part', q.id); else if (!spawn(g, c.owner, q.id, tile(g, c))) { say(g, c.owner, `${c.name} has no room for ${kindOf(g, q.id).name}`, c.k, 'city'); c.project = null; return; }
    c.stock -= cost; c.project = null; say(g, c.owner, `${c.name} finished ${nameOf(g, c.owner, q)}`, c.k, 'built');
  }

  // ---- Endings: the last people left, or a faction's own
  const ending = (g, id) => g.data.game.endings[player(g, id).faction];
  /** How far a people are toward their own ending: { parts: [{ text, have, need }], ready, held, hold }. `ready` is all but the waiting. */
  /** Ports the Open Sea asks for: a share of the hexes a port could stand on, so a dry planet asks for fewer. */
  const portsNeeded = (g, e) => Math.max(e.ports_least, Math.min(e.ports, Math.round(e.ports_of_shore * g.map.list.filter((t) => !t.out && t.liquid && g.map.near(t).some((n) => !n.out && !n.liquid)).length)));
  function progress(g, id) {
    const e = ending(g, id), p = player(g, id), cs = citiesOf(g, id), parts = [{ text: `Learn ${techOf(g, e.tech).name}`, have: p.tech.has(e.tech) ? 1 : 0, need: 1 }], add = (text, have, need) => parts.push({ text, have: Math.min(have, need), need }), others = rivals(g).filter((q) => q.id !== id && !q.out);
    if (p.faction === 'charter') add('Met and at peace', others.filter((q) => p.met.includes(q.id) && !atWar(g, id, q.id)).length, others.length);
    if (e.native_hexes) { let n = 0; for (const [k, l] of g.land) if (l.city.owner === id && g.map.tiles.get(k).native) n++; add('Native growth in your land', n, e.native_hexes); add('Cities at ease with the land', cs.filter((c) => c.strain <= e.strain_at_most).length, Math.max(1, cs.length)); }
    if (e.industry) add('Industry for the tether', Math.round(Math.max(0, ...cs.filter((c) => c.project && c.project.kind === 'ending').map((c) => c.stock))), e.industry);
    if (e.cities) add('Cities with a unit on guard', cs.filter((c) => unitsOf(g, id).some((u) => u.k === c.k && u.guard && armed(g, u))).length, e.cities);
    if (e.ruins) add('Ruins read', p.ruins.length, ((all) => Math.max(Math.min(e.ruins, all), Math.round(all * e.ruins_share)))(g.map.list.filter((t) => t.site === 'ruin' && !t.out).length));
    if (e.ports) add('Ports', cs.reduce((n, c) => n + c.districts.filter((o) => o.id === 'port').length, 0), portsNeeded(g, e)); if (e.flyers) add('Armed flyers', unitsOf(g, id).filter((u) => armed(g, u) && kindOf(g, u.kind).drive === 'air').length, e.flyers);
    if (e.habitats) add('Habitats', cs.reduce((n, c) => n + c.districts.filter((o) => o.id === 'habitat').length, 0), e.habitats); if (e.treasury) add('Energy in the treasury', Math.floor(p.energy), e.treasury); if (e.wonders) add('Wonders', (p.marvels || []).length, e.wonders);
    if (e.off_world) add('Works and cities off this planet', Object.keys(p.space ? p.space.claims : {}).length + cs.filter((c) => tile(g, c).on).length, e.off_world); if (e.capitals) add('Capitals that were theirs', cs.filter((c) => c.capital && c.by !== undefined && c.by !== id && !player(g, c.by).wild).length, Math.max(1, Math.min(e.capitals, Math.round((rivals(g).length - 1) * e.capitals_share))));
    if (e.pop) add('People', cs.reduce((n, c) => n + c.pop, 0), e.pop);
    return { name: e.name, line: e.line, parts, ready: cs.length > 0 && parts.every((x) => x.have >= x.need), held: p.held, hold: e.hold_turns || 0 };
  }
  /** Count a turn toward an ending that has to last, and end the game when it has. */
  function judge(g, id) { if (g.over || player(g, id).wild) return; const p = player(g, id), r = progress(g, id); if (!r.ready) { p.held = 0; return; } if (r.hold && p.held === 0) for (const o of g.players) if (o.id !== id && o.met.includes(id)) say(g, o.id, `${faction(g, id).name} will reach their ending in ${r.hold} turns: ${r.line}`, null, 'war'); if (p.held++ >= r.hold) g.over = { winner: id, how: 'own' }; }

  // ---- Research
  const techCost = (g, t) => C.techCost(t, g.data.game.pace.tech_cost_by_era);
  const queue = (g, id) => { const p = player(g, id); return p.goal ? C.techPath(g.data.techs.techs, p.goal, p.tech) : []; };
  /** Turn energy from the treasury into research. Returns the science gained. */
  function fund(g, id, energy) { const p = player(g, id), n = Math.floor(Math.min(energy, p.energy) / g.data.game.energy_per_science); if (n <= 0 || !p.goal) return 0; act(g, 'fund', id, n); p.energy -= n * g.data.game.energy_per_science; p.prog += n; study(g, id); return n; }
  /** Spend what is saved on the way to the goal. */
  function study(g, id) {
    const p = player(g, id); for (let q = queue(g, id); q.length && p.prog >= techCost(g, techOf(g, q[0])); q = queue(g, id)) {
      const t = techOf(g, q[0]); const old = era(g, id); p.prog -= techCost(g, t); p.tech.add(t.id); act(g, 'learn', id, t.id); say(g, id, `Learned ${t.name}`, null, 'tech'); const dawn = g.data.units.ages.find((a) => a.from_era > old && a.from_era <= era(g, id)); if (dawn) say(g, id, `${dawn.name} age: your ${g.data.units.units.find((u) => u.faction === p.faction && u.role === 'Line').name} carry new gear and are stronger`, null, 'tech'); if ([...g.data.districts.districts, ...g.data.units.units.filter((u) => u.faction === p.faction)].some((x) => x.tech === t.id)) citiesOf(g, id).forEach((c) => { c.rest = false; }); if (t.id === ending(g, id).tech) for (const o of g.players) if (o.id !== id && o.met.includes(id)) say(g, o.id, `${faction(g, id).name} learned ${t.name}, the key to their ending`, null, 'war');
    } if (p.goal && p.tech.has(p.goal)) p.goal = null;
  }

  // ---- Standing orders, for a people played by a person
  /** Units still waiting for an order this turn. */
  const waiting = (g, id) => unitsOf(g, id).filter((u) => !u.goal && !u.duty && !u.passed && u.left > 0 && (!u.fought || u.kind === 'cutter'));
  /** Drop whatever a unit was told to do. */
  function cancel(u, g) { if (g && (u.goal || u.duty)) act(g, 'cancel', u.owner, u.id); u.goal = u.foe = u.duty = null; u.guard = 0; u.passed = false; }
  const strangers = (g, u) => { const s = C.sight(g.map, tile(g, u), range(g, u)); return g.units.filter((o) => atWar(g, u.owner, o.owner) && s.has(o.k)).map((o) => o.id); };
  /** Give a standing order: 'sleep', 'guard' or 'explore'. The one it already has is dropped. */
  function duty(g, u, d) { const had = u.duty; cancel(u); if (had === d) return; u.duty = d; act(g, 'duty', u.owner, u.id, d); if (d === 'guard') u.guard = 1; if (d === 'sleep') u.before = strangers(g, u); }
  /** Wake sleepers that see an enemy they had not seen before. Returns those who woke. */
  const wake = (g, id) => unitsOf(g, id).filter((u) => { if (u.duty !== 'sleep' || !strangers(g, u).some((x) => !u.before.includes(x))) return false; u.duty = null; return true; });
  /** Ruins a people know of and have not read. */
  const unread = (g, id) => { const p = player(g, id); return new Set([...p.known].filter((k) => g.map.tiles.get(k).site === 'ruin' && !p.ruins.includes(k))); };
  /** Walk every plan and every explorer at the end of a turn. Yields like `think`. */
  function* carry(g, id) {
    for (const x of player(g, id).space ? player(g, id).space.ships.slice() : []) Sky.fly(g, id, x);
    for (const u of unitsOf(g, id)) {
      if (!g.units.includes(u) || u.left <= 0) continue; if (u.duty === 'explore') { const t = C.explore(g.map, tile(g, u), stat(g, u).moves, kindOf(g, u.kind).drive, range(g, u), player(g, id).known, { ...opt(g, u), finds: unread(g, id), find_worth: g.data.game.ruin.explore_worth_hexes }); if (!t) { u.duty = null; say(g, id, `${kindOf(g, u.kind).name} has nothing left to explore`, u.k); continue; } u.goal = t.k; }
      if (!u.goal) continue; const from = u.k, had = u.goal, trod = walk(g, u); if (u.duty === 'explore') u.goal = null; else if (!trod && u.k !== had) say(g, id, `${kindOf(g, u.kind).name}: the way is shut`, u.k, 'bad'); else if (trod && !trod.length && u.goal && u.stalled !== u.goal) { u.stalled = u.goal; say(g, id, `${kindOf(g, u.kind).name} waits: others stand in the way`, u.k); } if (trod && trod.length) yield { t: 'walk', u, from, trod };
    }
  }

  // ---- Turns
  const upkeep = (g, id) => { const T = g.data.game.upkeep, free = T.free_units + T.free_units_per_city * citiesOf(g, id).length + perks(g, id).free_units, watch = player(g, id).faction === 'watch'; return Math.max(0, unitsOf(g, id).filter((u) => !(watch && u.guard)).length - free) * T.energy; };
  /** Tell those who know a people that it is building its ending, when it starts and when it is half done, so that it can be stopped. */
  function warn(g, c) { if (!c.project || c.project.kind !== 'ending') return; const step = c.stock * 2 >= projectCost(g, c) ? 2 : 1; if ((c.told || 0) >= step) return; c.told = step; for (const o of g.players) if (o.id !== c.owner && o.met.includes(c.owner)) say(g, o.id, step === 1 ? `${faction(g, c.owner).name} is building ${ending(g, c.owner).name} in ${c.name}` : `${ending(g, c.owner).name} in ${c.name} is half built`, c.k, 'war'); }
  /** What a people make in a turn, all cities together. */
  function income(g, id) { const cs = citiesOf(g, id).map((c) => sum(g, c)), k = boost(g, id), sky = player(g, id).wild ? { energy: 0, science: 0, industry: 0, data: 0 } : Sky.income(g, id), gift = (y) => Wild.gift(g, id, y); return { science: cs.reduce((s, c) => s + c.science, 0) * k + sky.science + gift('science'), energy: cs.reduce((s, c) => s + Math.max(0, c.energy) + c.trade, 0) * k - upkeep(g, id) + sky.energy + gift('energy'), industry: cs.reduce((s, c) => s + c.industry, 0) + sky.industry + gift('industry'), data: sky.data + (sky.data ? gift('data') : 0), sent: sky.industry + gift('industry'), food: gift('food') }; }
  const boost = (g, id) => (player(g, id).human ? 1 : g.data.game.levels[g.setup.level].yield);
  /** Count the turns of a people that lost its last city. With no new one in time they are gone. False once they are. */
  function adrift(g, id) { const p = player(g, id); if (citiesOf(g, id).length || !p.founded) { p.adrift = 0; return true; } p.adrift = (p.adrift || 0) + 1; if (p.adrift === 1) say(g, id, `No city left. Found one within ${g.data.game.adrift_turns} turns`, null, 'war'); fall(g, id); return !p.out; }
  /** Start a people's turn: cities work, minds learn, units rest. */
  function begin(g, id) {
    const p = player(g, id), T = g.data.game; if (p.out || g.over) return; if (!adrift(g, id)) return; const inc = income(g, id); p.income = inc.energy; p.science = inc.science; { const home = citiesOf(g, id).find((c) => c.capital) || citiesOf(g, id)[0]; if (home) { home.stock += inc.sent; home.store += inc.food; } }
    for (const c of citiesOf(g, id)) { const pop = c.pop, had = c.districts.map((o) => o.k), w = perks(g, id), r = (c.each = w.each, C.endTurn(mapAt(g, c), c, w.defs, g.rules, local(g, c), worldAt(g, c))); for (const k of had) if (!c.districts.some((o) => o.k === k)) act(g, 'raze', id, c.id, k); c.stock += r.industry * (boost(g, id) - 1); r.log.forEach((l) => { if (!/^Population/.test(l)) say(g, id, `${c.name}: ${l}`, c.k, /Swarm|Hunger/.test(l) ? 'bad' : ''); }); if (c.pop !== pop || /Swarm/.test(r.log.join())) survey(g); complete(g, c); warn(g, c); if (!c.project && c.auto) build(g, c, decide(g, c)); if (!c.project) c.stock = Math.min(c.stock, T.city.idle_stock_industry); }
    p.prog += inc.science; study(g, id); p.energy += inc.energy; if (p.wild) { p.prog = 0; p.energy = C.clamp(p.energy, 0, 200); } else { Sky.begin(g, id, inc); Folk.begin(g, id); } if (p.energy < 0) { p.energy = 0; const u = unitsOf(g, id).filter((x) => !kindOf(g, x.kind).found).sort((a, b) => unitCost(g, id, kindOf(g, b.kind)) - unitCost(g, id, kindOf(g, a.kind)) || a.id - b.id)[0]; if (u) { say(g, id, `No energy to keep ${kindOf(g, u.kind).name}. It is broken up`, u.k, 'bad'); drop(g, u); } }
    for (const u of unitsOf(g, id)) { const s = stat(g, u), t = tile(g, u), home = cityAt(g, t), near = unitsOf(g, id).some((o) => o.kind === 'long_table' && C.distance(tile(g, o), t) <= 2), rested = !u.fought && (u.left >= s.moves || u.kind === 'porter'), snug = home || rulesOf(g, id).heal_anywhere || unitsOf(g, id).some((o) => o.kind === 'first_steward' && o !== u && C.distance(tile(g, o), t) <= 1); if (u.hp < C.HEALTH && (rested || near)) u.hp = Math.min(C.HEALTH, u.hp + (home && u.kind === 'early_riser' ? C.HEALTH : snug ? T.city.heal_health : u.kind === 'moss_ox' && t.native ? 6 : g.data.movement.rest_heal_health) + perks(g, id).heal_health); u.left = s.moves; u.fought = false; if (u.guard) u.guard++; u.passed = false; }
    look(g, id); judge(g, id);
  }
  /** Close the round: the next turn, or the end by score. */
  function round(g) { if (g.over) return; if (g.turn >= g.data.game.last_turn) { const best = rivals(g).filter((p) => !p.out).sort((a, b) => score(g, b.id) - score(g, a.id) || a.id - b.id)[0]; g.over = { winner: best.id, how: 'score' }; note(g); return; } note(g); g.turn++; Wild.round(g); }
  function score(g, id) { const S = g.data.game.score, cs = citiesOf(g, id); return cs.length * S.city + cs.reduce((s, c) => s + c.pop * S.pop + c.districts.length * S.district, 0) + player(g, id).tech.size * S.tech + (player(g, id).marvels || []).length * S.wonder + Sky.score(g, id); }

  // ---- Computer factions. `think` is a generator so the page can show each thing before the next one happens.
  const roll = (g, id, what) => C.hash(g.turn, id, C.fork(7, what), g.setup.seed);
  const gap = (g, a, b) => { let d = 99; for (const x of citiesOf(g, a)) for (const y of citiesOf(g, b)) d = Math.min(d, C.distance(tile(g, x), tile(g, y))); return d; };
  /** Decide on war and peace. A people start a war when they are stronger, near, and of a mind to, and seldom join one against a people already in it. */
  function treat(g, id) {
    const T = g.data.game, L = T.levels[g.setup.level], p = player(g, id), foes = p.met.filter((q) => atWar(g, id, q));
    for (const q of foes) if (wantsPeace(g, id, q)) { if (player(g, q).human) { if (!g.offers.some((o) => o.from === id && o.to === q) && !(g.turn - (g.snubs || {})[pair(id, q)] < g.data.game.offer_again_turns)) { act(g, 'offer', id, q); g.offers.push({ from: id, to: q, turn: g.turn }); } } else if (wantsPeace(g, q, id)) makePeace(g, id, q); }
    if (foes.length || g.turn < L.war_from_turn) return; for (const q of p.met) {
      if (player(g, q).out || !citiesOf(g, q).some((c) => p.known.has(c.k))) continue; const calm = g.truces[pair(id, q)]; if (calm !== undefined && g.turn - calm < T.truce_turns) continue; const free = player(g, q).wild, near = gap(g, id, q); if (near > 16) continue;
      const r = power(g, id) / (seenPower(g, id, q) + 8), close = free ? g.data.wild.free.ai_war_share : player(g, q).tech.has(ending(g, q).tech) ? 4 : rivals(g).some((o) => o.id !== id && !o.out && atWar(g, o.id, q)) ? T.pile_on_share : 1; if (roll(g, id, 'war' + q) < C.clamp(T.nature[p.faction] * L.eager * close * (r - 0.8), 0, 0.4)) { declare(g, id, q); return; }
    }
  }
  /** What a computer faction knows of another's strength: the units it sees, and a guess for each city it knows. */
  const seenPower = (g, id, q) => unitsOf(g, q).filter((u) => canSee(g, id, u)).reduce((s, u) => { const v = stat(g, u); return s + (v.attack ? v.attack + v.defence : 0); }, 0) + citiesOf(g, q).filter((c) => player(g, id).known.has(c.k)).length * 10;
  /** Choose what to learn: first what a new people need, then the key to their own ending. */
  function aim(g, id) {
    const p = player(g, id), L = ['regolith_works', 'native_culture', 'red_light_film', 'open_ledger'], landlocked = !g.players[id].ways; if (landlocked && !p.tech.has('sealed_hulls') && g.map.cls.liquid !== 'lava' && (citiesOf(g, id).length < 2 ? g.turn > 8 : g.turn > 30) && !room(g, id)) L.splice(1, 0, 'sealed_hulls'); L.push('gait_control', 'machine_judgement', 'field_ecology', 'small_reactors'); if (g.setup.wild && citiesOf(g, id).length > 1) L.splice(2, 0, 'sealed_hulls', 'pressure_vessels');
    const own = g.data.units.units.filter((u) => u.faction === p.faction && u.attack && u.tech && !p.tech.has(u.tech) && techOf(g, u.tech).era <= 7).sort((a, b) => techOf(g, a.tech).era - techOf(g, b.tech).era || (a.id < b.id ? -1 : 1)); if (own.length && (Object.keys(g.wars).some((k) => k.split('|').includes(String(id))) || L.every((t) => p.tech.has(t)))) L.unshift(own[0].tech);
    const want = [...L, ending(g, id).tech, 'arcology_frames', 'common_law'].find((t) => !p.tech.has(t)); if (want) return want; const rest = g.data.techs.techs.filter((t) => !p.tech.has(t.id)).sort((a, b) => a.era - b.era)[0]; return rest ? rest.id : null;
  }
  /** How good ground must be for a computer people to settle it. Small islands are all there is on some planets. */
  const leastSite = (g) => (g.isles ? 1 : 7);
  /** The best place a colony unit knows of and can get to. */
  function site(g, u) {
    const p = player(g, u.owner), from = tile(g, u), o = opt(g, u), drive = kindOf(g, u.kind).drive, taken = unitsOf(g, u.owner).filter((x) => x !== u && x.site).map((x) => g.map.tiles.get(x.site)), first = !citiesOf(g, u.owner).length, L = [];
    for (const k of p.known) { const t = g.map.tiles.get(k), d = C.distance(t, from); if (t.out || (first && d > 3) || d > 14 || !canStand(g, u.owner, drive, t) || foundRefusal(g, u.owner, t) || taken.some((x) => C.distance(x, t) < g.data.game.city.gap_hexes) || (t !== from && (o.occupied.has(k) || o.enemies.has(k)))) continue; const v = siteScore(g, t, u.owner) - d * (first ? 2 : 0.8); if (v > leastSite(g) || first) L.push([v, t]); }
    L.sort((a, b) => b[0] - a[0] || (a[1].k < b[1].k ? -1 : 1)); for (const [, t] of L.slice(0, 5)) if (t === from || path(g, u, t, o)) return t; return null;
  }
  /** Whether there is anywhere left to settle, judged from the capital. */
  function room(g, id) { const home = citiesOf(g, id)[0], k = g.data.units.units.find((u) => u.role === 'Colony' && u.faction === player(g, id).faction); if (!home) return false; const drive = k.drive, near = mapAt(g, home).list.find((t) => canStand(g, id, drive, t) && C.distance(t, tile(g, home)) <= 2); if (!near) return false; return !!site(g, { id: -1, owner: id, kind: k.id, k: near.k, left: 2, guard: 0 }); }
  /** Pick a city's next project by what it is worth for its cost. */
  function decide(g, c) {
    const id = c.owner, p = player(g, id), mine = unitsOf(g, id), cities = citiesOf(g, id), war = p.met.some((q) => atWar(g, id, q)), L = g.data.game.levels[g.setup.level], { units, districts, wonders, parts, ending: last } = choices(g, c), was = sum(g, c), t = tile(g, c), making = (r) => cities.filter((x) => x !== c && x.project && x.project.kind === 'unit' && r(kindOf(g, x.project.id))).length;
    const soldiers = mine.filter((u) => armed(g, u)).length + making((k) => k.attack > 0), colonies = mine.filter((u) => kindOf(g, u.kind).found).length + making((k) => k.found), scouts = mine.filter((u) => kindOf(g, u.kind).role === 'Scout').length + making((k) => k.role === 'Scout'), threat = g.units.some((u) => atWar(g, id, u.owner) && canSee(g, id, u) && C.distance(tile(g, u), t) <= 5), out = [];
    const spare = p.energy + p.income * 10 > 10, wantArmy = cities.length * (war ? 2.5 : 1.25) + g.turn / (30 / L.eager) + (threat ? 2 : 0), e = ending(g, id), flyers = e.flyers && p.tech.has(e.tech) ? e.flyers + 1 - mine.filter((u) => armed(g, u) && kindOf(g, u.kind).drive === 'air').length : 0;
    const top = was.industry >= Math.max(...cities.map((x) => sum(g, x).industry)) - 0.01, luck = C.hash(g.turn, c.id, 77, g.setup.seed); if (g.setup.wild && !threat && cities.length > 1) {
      const part = parts.length && luck < 0.7 && Sky.lacking(g, id); if (part) return { kind: 'part', id: part };
      const pad = districts.some((d) => d.id === 'pad') && !Sky.pads(g, id) && !cities.some((x) => x.project && x.project.id === 'pad') && bestSpot(g, c, 'pad'); if (pad) return { kind: 'district', id: 'pad', k: pad.t.k };
      if (wonders.length && top && luck > (ending(g, id).wonders ? 0.1 : 0.45) && !cities.some((x) => x.project && x.project.kind === 'wonder')) return { kind: 'wonder', id: wonders[Math.floor(luck * 97) % wonders.length].id };
    }
    for (const o of units) {
      const k = kindOf(g, o.id); let v = 0; if (k.role === 'Scout') v = scouts < 1 && (g.turn < 70 || (g.turn < 170 && sealed(g, id)) || p.faction === 'archive') ? 1.4 : 0; else if (k.found) v = colonies < (cities.length > 2 ? 2 : 1) && cities.length < 10 && c.pop >= 2 && !threat && room(g, id) ? 9 : 0;
      else if (k.attack && (soldiers < wantArmy || (flyers > 0 && k.drive === 'air')) && (spare || threat)) { const s = C.unitOn(k, g.world, k.faction); if (s.attack && !(isWet(k.drive) && g.map.cls.sea < 0.35)) v = (0.10 * (s.attack + s.defence) + 0.35 * (s.reach - 1) + 0.12 * s.moves) * (0.8 + 0.4 * C.hash(g.turn, c.id, C.fork(3, k.id), g.setup.seed)) * (soldiers < cities.length + 1 ? 3 : war ? 1.8 : 1) * (threat ? 2 : 1) * (e.flyers && k.drive === 'air' ? (flyers > 0 ? 3 : 1.5) : 1); }
      if (v > 0) out.push([v / Math.pow(o.cost, 0.55), { kind: 'unit', id: o.id }]);
    }
    for (const d of districts) { const b = bestSpot(g, c, d.id); const lean = (d.id === 'port' && p.faction === 'tidewright' ? 1.6 : d.id === 'garden' && p.faction === 'understory' && c.strain > 15 ? 3 : d.id === 'habitat' && e.habitats ? 1.6 : 1); if (b && b.v * lean > 0) out.push([(b.v * lean * 0.42) / Math.pow(d.cost, 0.55), { kind: 'district', id: d.id, k: b.t.k }]); }
    if (last && !threat && !cities.some((x) => x.project && x.project.kind === 'ending') && was.industry >= Math.max(...cities.map((x) => sum(g, x).industry)) - 0.01) return { kind: 'ending', id: last.id }; out.sort((a, b) => b[0] - a[0]); return out.length ? out[0][1] : null;
  }
  /** The attack worth most to a unit now, or null. `still` keeps it on its hex. */
  function bestAttack(g, u, still) {
    const o = opt(g, u), s = stat(g, u); let best = null; if (u.fought || !s.attack) return null;
    for (const b of g.units) { if (!atWar(g, u.owner, b.owner) || unitAt(g, tile(g, b)) !== b || !canSee(g, u.owner, b) || C.distance(tile(g, u), tile(g, b)) > s.moves * 2 + s.reach) continue; const at = stand(g, u, b, o); if (!at || (still && at.steps.length)) continue; const f = forecast(g, u, b, at.t, 0.5), c = cityAt(g, tile(g, b)), v = f.toDef * (stat(g, b).attack ? 1 : 0.8) - f.toAtt * 0.75 + (f.beaten ? 8 : 0) + (c ? 4 : 0) - (f.toAtt >= u.hp - 1 && !f.beaten ? 9 : 0); if (v > 0 && (!best || v > best.v)) best = { v, b }; }
    return best;
  }
  const go = (g, u, t) => { u.goal = t.k; const from = u.k, trod = walk(g, u); u.goal = null; return trod && trod.length ? { t: 'walk', u, from, trod } : null; };
  /** Walk to the nearest hex round a place that can be stood on. */
  function approach(g, u, t, close = 1) { const o = opt(g, u), me = tile(g, u), L = mapAt(g, t).list.filter((n) => !n.out && C.distance(n, t) <= close && canStand(g, u.owner, kindOf(g, u.kind).drive, n) && !o.occupied.has(n.k) && !o.enemies.has(n.k)).sort((a, b) => C.distance(a, me) - C.distance(b, me) || (a.k < b.k ? -1 : 1)); if (L.includes(me)) return null; for (const n of L.slice(0, 4)) if (path(g, u, n, o)) return go(g, u, n); return null; }
  /** A computer people's unit on another body: on to the nearest works or city of an enemy there, else on guard. */
  function* afield(g, id, u, wars) {
    const me = tile(g, u), pads = mapAt(g, me).pads, L = [...Object.entries(pads).filter(([n]) => wars.includes(Sky.holder(g, +n))).map(([, k]) => g.map.tiles.get(k)), ...g.cities.filter((c) => wars.includes(c.owner)).map((c) => tile(g, c)).filter((t) => t.on === me.on)].sort((a, b) => C.distance(a, me) - C.distance(b, me)), t = L[0];
    if (!t) { if (!u.guard) { u.guard = 1; act(g, 'duty', id, u.id, 'guard'); } return; } const e = !unitAt(g, t) && path(g, u, t) ? go(g, u, t) : approach(g, u, t, 1); if (e) yield e; const hit = g.units.includes(u) && bestAttack(g, u, true); if (hit) { const r = attack(g, u, hit.b); if (r) yield { t: 'fight', ...r }; }
  }
  /** Play a computer faction's whole turn. Yields { t: 'walk' | 'fight' | 'found', ... } after each thing it does. */
  function* think(g, id) {
    const p = player(g, id); if (p.out || g.over) return; if (p.wild) { yield* Wild.think(g, id); return; } treat(g, id); Sky.think(g, id); Folk.think(g, id); Wild.court(g, id); if (!p.goal) { seek(g, id, aim(g, id)); study(g, id); if (g.over) return; if (!p.goal) seek(g, id, aim(g, id)); }
    if (sealed(g, id) && !p.sails) { p.sails = true; unitsOf(g, id).forEach((u) => { u.done = false; }); }
    const saving = !!ending(g, id).treasury && p.tech.has(ending(g, id).tech); if (p.energy > 300 && !saving) { fund(g, id, p.energy - 200); if (g.over) return; }
    for (const u of unitsOf(g, id).filter((x) => kindOf(g, x.kind).found)) {
      let t = u.site && g.map.tiles.get(u.site); if (!t || foundRefusal(g, id, t)) { t = site(g, u); u.site = t ? t.k : null; } if (!t && !citiesOf(g, id).length && g.turn > 6) { const any = tile(g, u); if (!foundRefusal(g, id, any)) t = any; } if (!t) { if (!cityAt(g, tile(g, u)) && citiesOf(g, id).length) { const e = approach(g, u, tile(g, citiesOf(g, id).find((c) => C.distance(tile(g, c), tile(g, u)) < C.FAR) || u)); if (e) yield e; } else if (!citiesOf(g, id).length) { const far = C.explore(g.map, tile(g, u), stat(g, u).moves, kindOf(g, u.kind).drive, 2, p.known, opt(g, u)), e = far && go(g, u, far); if (e) yield e; } continue; }
      if (t.k !== u.k) { const e = go(g, u, t); if (e) yield e; else u.site = null; } if (t.k === u.k && u.left >= 0) { const c = found(g, u); if (c) yield { t: 'found', c, u }; }
    }
    for (const c of citiesOf(g, id)) { if (!c.project) build(g, c, decide(g, c)); if (c.project && c.project.kind !== 'ending' && !saving && p.energy > 60 && hurryCost(g, c) < p.energy * 0.6 && hurryCost(g, c) > 0) hurry(g, c); if (player(g, id).faction === 'halden') set(g, c, 'double', c.strain < 30); }
    const wars = p.met.filter((q) => atWar(g, id, q)), soldiers = unitsOf(g, id).filter((u) => armed(g, u)), post = new Map(), cities = citiesOf(g, id).filter((c) => !tile(g, c).on);
    for (const c of citiesOf(g, id).sort((a, b) => b.capital - a.capital)) { const t = tile(g, c), u = soldiers.filter((x) => !post.has(x) && kindOf(g, x.kind).drive !== 'air' && canStand(g, id, kindOf(g, x.kind).drive, t) && C.distance(tile(g, x), t) < C.FAR).sort((a, b) => (C.distance(tile(g, a), t) - C.distance(tile(g, b), t)) || stat(g, b).defence - stat(g, a).defence || a.id - b.id)[0]; if (u) post.set(u, c); }
    const field = soldiers.filter((u) => !post.has(u) && !tile(g, u).on), aims = g.cities.filter((c) => wars.includes(c.owner) && !tile(g, c).on && p.known.has(c.k)), mark = cities.length && aims.sort((a, b) => Math.min(...cities.map((c) => C.distance(tile(g, c), tile(g, a)))) - Math.min(...cities.map((c) => C.distance(tile(g, c), tile(g, b)))) || a.id - b.id)[0], strong = field.length >= 3 || (mark && field.length >= 2 && power(g, id) > 1.5 * seenPower(g, id, mark.owner));
    for (const u of unitsOf(g, id)) {
      if (!g.units.includes(u) || kindOf(g, u.kind).found || g.over) continue; const k = kindOf(g, u.kind), home = post.get(u), hit = bestAttack(g, u, !!home); if (hit) { const r = attack(g, u, hit.b); if (r) { yield { t: 'fight', ...r }; continue; } }
      if (home) { if (u.k !== home.k) { const e = go(g, u, tile(g, home)); if (e) yield e; } if (u.k === home.k && !u.guard) { u.guard = 1; act(g, 'duty', id, u.id, 'guard'); } continue; }
      if (tile(g, u).on) { yield* afield(g, id, u, wars); continue; }
      if (u.hp < 10 && cities.length) { const near = cities.slice().sort((a, b) => C.distance(tile(g, a), tile(g, u)) - C.distance(tile(g, b), tile(g, u)))[0], e = approach(g, u, tile(g, near), 1); if (e) yield e; continue; }
      const free = k.role === 'Scout' || (!mark && (g.turn < 45 || (p.sails && cities.length < 5)) && !isWet(k.drive)); const ruin = (k.role === 'Scout' || (!mark && p.faction === 'archive')) && k.drive !== 'hull' && [...p.known].map((q) => g.map.tiles.get(q)).filter((q) => q.site === 'ruin' && !p.ruins.includes(q.k) && C.distance(q, tile(g, u)) < 30).sort((a, b) => C.distance(a, tile(g, u)) - C.distance(b, tile(g, u)))[0]; if (ruin) { const e = path(g, u, ruin) && go(g, u, ruin); if (e) { yield e; continue; } }
      if (free && !u.done) { const t = C.explore(g.map, tile(g, u), stat(g, u).moves, k.drive, range(g, u), p.known, opt(g, u)); if (t) { const e = go(g, u, t); if (e) yield e; continue; } u.done = true; }
      if (!armed(g, u)) { if (cities.length) { const e = approach(g, u, tile(g, cities[0]), 2); if (e) yield e; } continue; }
      if (mark) { const base = cities.slice().sort((a, b) => C.distance(tile(g, a), tile(g, mark)) - C.distance(tile(g, b), tile(g, mark)))[0], t = tile(g, mark), empty = !unitAt(g, t) && p.seen.has(t.k) && k.drive !== 'air'; let e = null; if (strong && empty && path(g, u, t)) e = go(g, u, t); else e = approach(g, u, strong ? t : tile(g, base), strong ? Math.max(1, stat(g, u).reach) : 2); if (e) yield e; const again = bestAttack(g, u, true); if (again && g.units.includes(u)) { const r = attack(g, u, again.b); if (r) yield { t: 'fight', ...r }; } continue; }
      if (cities.length) { const c = cities[u.id % cities.length]; if (C.distance(tile(g, u), tile(g, c)) > 2) { const e = approach(g, u, tile(g, c), 2); if (e) yield e; } else if (!u.guard) { u.guard = 1; act(g, 'duty', id, u.id, 'guard'); } }
    }
  }

  // ---- Saving: everything but the map, which is grown again from its seed
  const save = (g) => JSON.stringify(g, (k, v) => (v instanceof Set ? { set: [...v] } : v));
  const thaw = (text) => JSON.parse(text, (k, v) => (v && v.set ? new Set(v.set) : v)), load = (text, data) => { const g = thaw(text); if (g.v !== 1) return null; return dress(g, data); };

  // ---- Taking an order back
  const holders = (g) => new Map(g.cities.map((c) => [c.id, c.owner]));
  /** How things stand before an order: hand it to `lasting` once the order is given. */
  const mark = (g, id) => ({ id, turn: g.turn, fights: g.fights, ruins: player(g, id).ruins.length, finds: g.finds || 0, held: holders(g), seen: player(g, id).seen, text: save(g) });
  /** Why what was done since a mark cannot be taken back, or null. Luck and hidden things stay: a fight, a ruin, any hex that came into sight. */
  function lasting(g, was) { const p = player(g, was.id); if (g.turn !== was.turn) return 'A turn cannot be undone'; if (g.fights !== was.fights) return 'A fight cannot be undone'; if (p.ruins.length !== was.ruins) return 'A ruin cannot be unread'; if ((g.finds || 0) !== was.finds) return 'A survey cannot be undone'; for (const c of g.cities) if (was.held.has(c.id) && was.held.get(c.id) !== c.owner) return 'A taken city cannot be undone'; for (const k of p.seen) if (!was.seen.has(k)) return 'New sights cannot be undone'; return null; }
  /** Put a game back to a saved text of the same game. The map, the lookups and the log stay. */
  function restore(g, text) { Object.assign(g, thaw(text)); survey(g); return g; }

  // ---- The log: one record a turn, of everyone, with what the player knew then. Kept beside the save, since it only grows.
  const B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
  /** Every hex of the game in a fixed order: the planet's, then each other ground's in the order they were charted. */
  const allTiles = (g) => [...g.map.list, ...g.grounds.flatMap((b) => groundOf(g, b).list)];
  const pack = (g, set) => { let s = '', n = 0; allTiles(g).forEach((t, i) => { if (set.has(t.k)) n |= 1 << (i % 6); if (i % 6 === 5) { s += B64[n]; n = 0; } }); return s + B64[n]; };
  const unpack = (g, s) => new Set(allTiles(g).filter((t, i) => i / 6 < s.length && B64.indexOf(s[Math.floor(i / 6)]) >> (i % 6) & 1).map((t) => t.k));
  /** Everyone and every city as the log has them after its first `n` records: { u, c }, each a map from id to its row. */
  function replay(g, n) { const all = { u: new Map(), c: new Map() }; for (const r of g.log.slice(0, n)) for (const k of ['u', 'c']) { for (const row of r[k]) all[k].set(row[0], row); for (const id of r.gone[k]) all[k].delete(id); } return all; }
  /** Write down how this turn ended: only the units and cities that changed since the last record, and those that are gone. */
  function note(g) {
    const me = Math.max(0, g.setup.human), p = player(g, me), last = g.log[g.log.length - 1]; if (last && last.n >= g.turn) return; const was = replay(g, g.log.length), inc = p.out ? { science: 0 } : income(g, me), mine = citiesOf(g, me);
    const now = { u: g.units.map((u) => [u.id, u.owner, u.kind, u.k, u.hp]), c: g.cities.map((c) => [c.id, c.owner, c.name, c.k, c.pop, c.districts.map((o) => (o.level > 1 ? [o.id, o.k, o.level] : [o.id, o.k]))]) }, fresh = (k) => now[k].filter((row) => JSON.stringify(row) !== JSON.stringify(was[k].get(row[0]))), gone = (k) => { const here = new Set(now[k].map((row) => row[0])); return [...was[k].keys()].filter((id) => !here.has(id)); };
    g.log.push({ n: g.turn, acts: g.acts, u: fresh('u'), c: fresh('c'), gone: { u: gone('u'), c: gone('c') }, known: pack(g, p.known), seen: pack(g, p.seen), news: g.news.filter((x) => x.turn === g.turn && x.to === me).map((x) => [x.text, x.k, x.kind]), sum: [mine.length, mine.reduce((s, c) => s + c.pop, 0), Math.floor(p.energy), Math.round(inc.science), p.tech.size] }); g.acts = [];
  }
  /** The game as it stood after record `i` of the log, or before the first for -1: a stand-in to look at and `apply` actions to. The game itself is not touched. */
  function rebuild(g, i) {
    const s = Object.create(g), own = (k, value) => Object.defineProperty(s, k, { value, writable: true, enumerable: true, configurable: true }), now = replay(g, i + 1), me = Math.max(0, g.setup.human), r = i < 0 ? null : recall(g, i);
    own('turn', r ? r.turn : 1); own('stats', new Map()); own('wars', {}); own('acts', []); own('news', []); own('offers', []); own('units', [...now.u.values()].map(([id, owner, kind, k, hp]) => ({ id, owner, kind, k, hp, left: 0, fought: false, goal: null, foe: null, duty: null, guard: 0, before: [] })));
    own('cities', [...now.c.values()].map(([id, owner, name, k, pop, d]) => ({ id, owner, name, k, pop, rest: true, project: null, districts: d.map(([id, k, level = 1]) => ({ id, k, level })) }))); own('camps', []); own('wonders', {}); own('players', g.players.map((p) => ({ ...p, space: undefined, folk: [], marvels: [],  tech: new Set(), goal: null, out: false, known: p.id === me && r ? r.known : new Set(), seen: p.id === me && r ? r.seen : new Set() })));
    for (const q of g.log.slice(0, i + 1)) for (const a of q.acts || []) if (['learn', 'goal', 'war', 'peace', 'out', 'ground'].includes(a[0])) { if (a[0] === 'out') { s.players[a[1]].out = true; for (const k of Object.keys(s.wars)) if (k.split('|').includes(String(a[1]))) delete s.wars[k]; } else apply(s, a); } else if (['sky', 'folk', 'camp', 'burn', 'wonder'].includes(a[0])) apply(s, a); Folk.crown(s); own('land', landFor(s, s.cities)); return s;
  }
  /** One turn of the log, ready to draw: only what the player knew then, or everything once the game is over. */
  function recall(g, i) {
    for (const q of g.log.slice(0, i + 1)) for (const a of q.acts || []) if (a[0] === 'ground') chart(g, a[1], a[2]);
    const r = g.log[i], me = Math.max(0, g.setup.human), all = !!g.over, every = () => new Set(allTiles(g).map((t) => t.k)), known = all ? every() : unpack(g, r.known), seen = all ? every() : unpack(g, r.seen), before = i ? g.log[i - 1] : null, saw = before && (all ? seen : unpack(g, before.seen)), now = replay(g, i + 1);
    const from = new Map(before ? [...replay(g, i).u.values()].filter((u) => u[1] === me || saw.has(u[3])).map((u) => [u[0], u[3]]) : []);
    return { turn: r.n, known, seen, sum: r.sum, news: r.news.map(([text, k, kind]) => ({ text, k, kind })), units: [...now.u.values()].filter((u) => u[1] === me || seen.has(u[3])).map(([id, owner, kind, k, hp]) => ({ id, owner, kind, k, hp, from: from.get(id) !== k ? from.get(id) : undefined })), cities: [...now.c.values()].map(([id, owner, name, k, pop, d]) => ({ id, owner, name, k, pop, districts: d.map(([id, k, level = 1]) => ({ id, k, level })).filter((o) => known.has(o.k)) })).filter((c) => c.districts.length) };
  }
  /** The log as text, and back into a game it belongs to. Turns the save has not reached are dropped. */
  const saveLog = (g) => JSON.stringify({ setup: g.setup, log: g.log });
  function loadLog(g, text) { let o = null; try { o = JSON.parse(text); } catch (e) { return false; } if (!o || JSON.stringify(o.setup) !== JSON.stringify(g.setup)) return false; if (o.log.some((r) => !r.gone)) return false; g.log = o.log.filter((r) => r.n < g.turn); return true; }

  Object.assign(H, { Sky, groundOf, chart, markOf, look, foundRefusal, act, say, tile, kindOf, faction, citiesOf, unitsOf, atWar, armed, unitAt, canStand, roomFor, landSizes, siteScore, person, raise, grow, bestSpot, spawn, attack, bestAttack, approach, go, drop, perks, folkAt: Folk.at, gift: Wild.gift, wish: Wild.wish });
  return { Sky, Folk, Wild, take, groundOf, mapAt, worldAt, markOf, rivals, nameOf, wonderCost, hasPad, perks, act, apply, rebuild, build, set, seek, send, PLAYED, landFor, mark, lasting, restore, note, recall, saveLog, loadLog, create, dress, save, load, tile, player, faction, kindOf, techOf, districtOf, unitAt, cityAt, unitsOf, citiesOf, atWar, armed, era, age, stat, cover, canStand, siege, opt, path, look, canSee, range, walk, declare, makePeace, refuse, power, wantsPeace, stand, forecast, attack, survey, landOf, foundRefusal, found, sum, spots, districtRefusal, preview, bestSpot, choices, projectCost, turnsLeft, hurryCost, hurry, complete, decide, queue, study, fund, income, upkeep, techCost, ending, progress, isCivil, unitCost, waiting, cancel, duty, wake, carry, begin, round, score, think, dry, siteScore };
});
