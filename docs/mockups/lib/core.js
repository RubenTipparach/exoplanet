// Exoplanet's rules, with no scene and no page in them: seeded noise, hex maths, terrain generation, pathfinding,
// unit physics, city sums and the tech web. The mockups and the tests (tests/core.test.mjs) run this same file, and
// the game will port it once the mockups are approved, so a readout can never disagree with an outcome.
(function (root, make) { const C = make(); if (typeof module === 'object') module.exports = C; else root.EXO = C; })(this, () => {
  'use strict';
  const SQ3 = Math.sqrt(3);

  // ---- Randomness: integers with full avalanche, never sin() hashes.
  /** Mix a 32-bit integer (the murmur3 finaliser). */
  function mix(h) { h = Math.imul(h ^ (h >>> 16), 0x85ebca6b); h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35); return (h ^ (h >>> 16)) >>> 0; }
  /** A hash of up to three integers and a seed, in [0, 1). */
  function hash(x, y, z, seed) { return mix(mix(mix((x | 0) + Math.imul(seed | 0, 0x9e3779b1)) + (y | 0)) + (z | 0)) / 4294967296; }
  /** A seeded stream: rng() in [0, 1). Fork one per subsystem so adding a draw in one never moves another. */
  function rng(seed) { let a = mix(seed | 0); return () => { a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  const fork = (seed, name) => { let h = seed | 0; for (const c of name) h = mix(h + c.charCodeAt(0)); return h; };
  /** Value noise in [0, 1] with quintic easing. */
  function noise(x, y, seed) {
    const xi = Math.floor(x), yi = Math.floor(y), fx = x - xi, fy = y - yi, e = (t) => t * t * t * (t * (t * 6 - 15) + 10), u = e(fx), v = e(fy);
    const a = hash(xi, yi, 0, seed), b = hash(xi + 1, yi, 0, seed), c = hash(xi, yi + 1, 0, seed), d = hash(xi + 1, yi + 1, 0, seed);
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
  }
  function fbm(x, y, seed, oct = 5) { let s = 0, a = 0.5, n = 0; for (let i = 0; i < oct; i++) { s += a * noise(x, y, seed + i * 101); n += a; a *= 0.5; const t = x * 1.6 - y * 1.2; y = x * 1.2 + y * 1.6; x = t; } return s / n; }
  const ridge = (x, y, seed, oct = 4) => { let s = 0, a = 0.5, n = 0; for (let i = 0; i < oct; i++) { s += a * (1 - Math.abs(noise(x, y, seed + i * 77) * 2 - 1)); n += a; a *= 0.5; const t = x * 1.6 - y * 1.2; y = x * 1.2 + y * 1.6; x = t; } return s / n; };
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), smooth = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

  // ---- Hexes: axial (q, r), pointy top, one unit from centre to corner.
  const DIRS = [[1, 0], [1, -1], [0, -1], [-1, 0], [-1, 1], [0, 1]];
  const key = (q, r) => q + ',' + r;
  const center = (q, r) => [SQ3 * (q + r / 2), 1.5 * r];
  const distance = (a, b) => (Math.abs(a.q - b.q) + Math.abs(a.r - b.r) + Math.abs(a.q + a.r - b.q - b.r)) / 2;
  function at(x, z) { // the hex under a world point
    const r = z / 1.5, q = x / SQ3 - r / 2; let rq = Math.round(q), rr = Math.round(r); const rs = Math.round(-q - r), dq = Math.abs(rq - q), dr = Math.abs(rr - r), ds = Math.abs(rs + q + r);
    if (dq > dr && dq > ds) rq = -rr - rs; else if (dr > ds) rr = -rq - rs; return [rq + 0, rr + 0];
  }

  // ---- Terrain.
  /** Where liquid rivers may run along edges: "a|b" with the smaller key first. */
  const edgeKey = (a, b) => (a < b ? a + '|' + b : b + '|' + a);
  /**
   * Make a map: a pure function of the world class, the size in hexes and the seed.
   * Tiles past `cols` by `rows` (a border `pad` wide, `out: true`) exist only to be looked at.
   */
  function generate(cls, cols, rows, seed, pad = 7) {
    const tiles = new Map(), S = (n) => fork(seed, n), list = [], W = SQ3 * cols, H = 1.5 * rows, cx = W / 2, cz = H / 2;
    for (let row = -pad; row < rows + pad; row++) for (let col = -pad; col < cols + pad; col++) {
      const r = row, q = col - Math.floor(row / 2), [x, z] = center(q, r), f = 0.085;
      const wx = x + 5 * (noise(x * 0.09, z * 0.09, S('wx')) - 0.5), wz = z + 5 * (noise(x * 0.09, z * 0.09, S('wz')) - 0.5);
      const plate = ridge(wx * 0.055, wz * 0.055, S('ridge')), e = fbm(wx * f, wz * f, S('land'), 5) + 0.38 * Math.pow(plate, 3) * fbm(x * 0.04, z * 0.04, S('belt'), 2);
      const sun = Math.hypot((x - cx) / W, (z - cz) / H) * 2; // distance from the point under the star, 1 at the map's edge
      const t = { q, r, col, row, x, z, k: key(q, r), out: row < 0 || col < 0 || row >= rows || col >= cols, e: cls.eye ? e * 0.5 + 0.5 * smooth(0.05, 1.1, sun) : e, sun, plate, wet: fbm(x * 0.11, z * 0.11, S('wet'), 4), rough: noise(x * 0.31, z * 0.31, S('rough')) };
      if (cls.cracks) t.e = 0.5 + 0.35 * e - (Math.abs(fbm(wx * 0.07, wz * 0.07, S('crack'), 3) - 0.5) < 0.022 ? 0.6 : 0);
      tiles.set(t.k, t); list.push(t);
    }
    const near = (t) => DIRS.map(([a, b]) => tiles.get(key(t.q + a, t.r + b))).filter(Boolean);
    const inside = list.filter((t) => !t.out), rank = inside.map((t) => t.e).sort((a, b) => a - b), cut = (p) => rank[clamp(Math.floor(p * rank.length), 0, rank.length - 1)];
    const sea = cut(cls.sea), hill = cut(cls.sea + (1 - cls.sea) * 0.68), peak = cut(cls.sea + (1 - cls.sea) * 0.91);
    for (const t of list) { t.liquid = t.e < sea; }
    for (const t of list) { // one-hex puddles become shore; one-hex islets stay, they are worth finding
      if (t.liquid && !cls.cracks && near(t).every((n) => !n.liquid)) t.liquid = false;
    }
    for (const t of list) {
      const shore = near(t).some((n) => n.liquid !== t.liquid), up = t.e;
      t.cold = !!cls.eye && t.sun > 0.86 + 0.16 * (t.rough - 0.5);
      t.kind = t.liquid ? (shore ? 'shallow' : 'deep') : up >= peak ? 'peak' : up >= hill ? 'hill' : 'flat';
      if (cls.liquid === 'lava' && t.liquid) t.kind = 'shallow';
      if (t.cold) { t.ice = true; if (t.liquid) { t.kind = 'ice'; t.liquid = false; } }
      t.shore = shore;
      t.marsh = t.kind === 'flat' && t.wet > 0.60 && !t.cold && cls.sea > 0.08 && cls.liquid !== 'lava';
      t.native = (t.kind === 'flat' || t.kind === 'hill') && !t.cold && fbm(t.x * 0.17, t.z * 0.17, S('native'), 3) > 0.52;
      const v = up, land = (a, b) => clamp((v - a) / Math.max(1e-6, b - a), 0, 1);
      t.h = t.kind === 'deep' ? -0.62 : t.kind === 'shallow' ? -0.26 : t.kind === 'ice' ? 0.05 : t.kind === 'flat' ? 0.10 + 0.16 * land(sea, hill) - (t.marsh ? 0.05 : 0) : t.kind === 'hill' ? (0.36 + 0.22 * land(hill, peak)) * cls.relief : (0.95 + 0.75 * land(peak, rank[rank.length - 1])) * cls.relief;
    }
    // Rivers run corner to corner, downhill, from high ground to the sea.
    const corners = new Map();
    for (const t of list) for (let i = 0; i < 6; i++) {
      const a = Math.PI / 6 + (i * Math.PI) / 3, x = t.x + Math.cos(a), z = t.z + Math.sin(a), k = Math.round(x * 50) + ':' + Math.round(z * 50);
      let c; for (const dx of [0, 1, -1]) for (const dz of [0, 1, -1]) c = c || corners.get((Math.round(x * 50) + dx) + ':' + (Math.round(z * 50) + dz));
      if (!c) { c = { x, z, k, t: [], n: [] }; corners.set(k, c); } c.t.push(t);
    }
    const cs = [...corners.values()].filter((c) => c.t.length === 3); for (const c of cs) { c.h = c.t.reduce((s, t) => s + t.h, 0) / 3; c.wet = c.t.some((t) => t.liquid); }
    const byTile = new Map(); for (const c of cs) for (const t of c.t) (byTile.get(t.k) || byTile.set(t.k, []).get(t.k)).push(c);
    for (const c of cs) { const seen = new Set(); for (const t of c.t) for (const o of byTile.get(t.k)) if (o !== c && !seen.has(o) && o.t.filter((u) => c.t.includes(u)).length === 2) { seen.add(o); c.n.push(o); } }
    const rivers = [], edges = new Set(), R = rng(S('rivers')), taken = new Set();
    if (cls.sea > 0.08 && cls.sea < 0.75 && !cls.cracks) {
      const heads = cs.filter((c) => c.t.every((t) => !t.liquid && !t.out && !t.cold) && c.h > 0.4).sort((a, b) => b.h - a.h || (a.k < b.k ? -1 : 1)), want = Math.round(cols * rows / 130);
      for (let tries = 0; tries < want * 6 && rivers.length < want && heads.length; tries++) {
        let c = heads[Math.floor(R() * heads.length)], path = [c], used = new Set([c]);
        while (!c.wet && path.length < 40) { const next = c.n.filter((n) => !used.has(n)).sort((a, b) => (a.h + 0.1 * hash(a.x * 9, a.z * 9, 1, seed)) - (b.h + 0.1 * hash(b.x * 9, b.z * 9, 1, seed)))[0]; if (!next || next.h > c.h + 0.16) break; path.push(next); used.add(next); if (taken.has(next)) break; c = next; }
        const end = path[path.length - 1]; if (path.length < 5 || !(end.wet || taken.has(end)) || taken.has(path[0])) continue;
        for (let i = 0; i + 1 < path.length; i++) { const [a, b] = path[i].t.filter((t) => path[i + 1].t.includes(t)); edges.add(edgeKey(a.k, b.k)); a.river = b.river = true; }
        path.forEach((p) => taken.add(p)); rivers.push(path.map((p) => ({ x: p.x, z: p.z, h: p.h })));
      }
    }
    // Things worth walking to: ruins, vents and lodes, spread by keeping their distance from each other.
    const place = (name, want, gap, ok) => { const r = rng(S(name)), pool = inside.filter(ok), put = []; for (let i = 0; i < 400 && put.length < want && pool.length; i++) { const t = pool[Math.floor(r() * pool.length)]; if (put.every((p) => distance(p, t) >= gap) && !t.site) { t.site = name; put.push(t); } } return put; };
    const n = cols * rows, dry = (t) => !t.liquid && t.kind !== 'peak';
    place('ruin', Math.max(2, Math.round(n / 210)), 7, (t) => dry(t));
    place('vent', Math.round(n / (cls.liquid === 'lava' ? 60 : 260)), 4, (t) => dry(t) && t.plate > 0.62);
    place('lode', Math.round(n / 75), 3, (t) => t.kind === 'hill' || t.kind === 'flat');
    return { cls, cols, rows, seed, pad, tiles, list, rivers, edges, W, H, near, get: (q, r) => tiles.get(key(q, r)) };
  }
  /** What one hex gives a turn before anyone builds on it. */
  function tileYield(t, cls) {
    const y = { food: 0, industry: 0, energy: 0, science: 0 };
    if (t.kind === 'flat') { y.food = 2; y.industry = 1; } else if (t.kind === 'hill') { y.food = 1; y.industry = 2; } else if (t.kind === 'peak') y.science = 1; else if (t.kind === 'ice') y.food = 0;
    if (t.liquid) { if (cls.liquid === 'water') y.food = t.kind === 'shallow' ? 2 : 1; if (cls.liquid === 'brine') y.industry = 1; if (cls.liquid === 'methane') y.energy = 2; if (cls.liquid === 'lava') y.energy = 3; }
    if (t.marsh) { y.food++; y.industry = 0; } if (t.native) y.food++; if (t.river) y.food++; if (t.cold) y.food = Math.max(0, y.food - 1);
    if (t.site === 'lode') y.industry += 2; if (t.site === 'vent') y.energy += 3; if (t.site === 'ruin') y.science += 2; return y;
  }

  // ---- Moving.
  // Cost to enter a hex, by how a unit moves. Infinity means never.
  const X = Infinity, COST = { // flat hill peak shallow deep ice
    wheel: { flat: 1, hill: 2, peak: X, shallow: X, deep: X, ice: 2 }, track: { flat: 1, hill: 1, peak: 3, shallow: X, deep: X, ice: 1 }, leg: { flat: 1, hill: 1, peak: 2, shallow: 2, deep: X, ice: 1 },
    hull: { flat: X, hill: X, peak: X, shallow: 1, deep: 1, ice: X }, sub: { flat: X, hill: X, peak: X, shallow: 2, deep: 1, ice: 1 }, air: { flat: 1, hill: 1, peak: 2, shallow: 1, deep: 1, ice: 1 } };
  /** Moves to step from hex a to its neighbour b, for a drive on this map. */
  function stepCost(map, a, b, drive, opt = {}) {
    if (!b || b.out) return X; let c = COST[drive][b.kind]; if (map.cls.liquid === 'lava' && b.liquid && drive !== 'air') return X;
    if (drive !== 'air' && c < X) { if (b.marsh) c += drive === 'leg' ? 1 : drive === 'track' ? 1 : 2; if (b.native && !opt.nativeFree) c += drive === 'wheel' ? 1 : 0; if (map.edges.has(edgeKey(a.k, b.k)) && !a.liquid && !b.liquid && drive !== 'sub') c += 1; if (map.roads && map.roads.has(a.k) && map.roads.has(b.k)) c = 0.5; }
    return c;
  }
  /**
   * Every hex within `moves`, with the cheapest way there. A unit with any move left may take one more step, as in
   * Civilization V. Entering a hex next to an enemy ends the move. Returns Map key -> { cost, from }.
   */
  function reach(map, start, moves, drive, opt = {}) {
    const best = new Map([[start.k, { cost: 0, from: null, t: start }]]), open = [start]; const foe = opt.enemies || new Set(), full = opt.occupied || new Set();
    const watched = (t) => map.near(t).some((n) => foe.has(n.k));
    while (open.length) {
      open.sort((a, b) => best.get(a.k).cost - best.get(b.k).cost); const t = open.shift(), c = best.get(t.k); if (c.cost >= moves) continue; if (t !== start && watched(t)) continue;
      for (const n of map.near(t)) { const s = stepCost(map, t, n, drive, opt); if (s === X || foe.has(n.k)) continue; const cost = Math.min(moves, c.cost + s), old = best.get(n.k); if (!old || cost < old.cost - 1e-9) { best.set(n.k, { cost, from: t.k, t: n }); open.push(n); } }
    }
    for (const k of full) if (k !== start.k && best.has(k)) best.get(k).full = true; return best;
  }
  /** The cheapest path over any number of turns (A*). Returns [{ t, turn, left }] or null. */
  function path(map, start, goal, moves, drive, opt = {}) {
    if (!goal || goal === start) return null; const foe = opt.enemies || new Set(), g = new Map([[start.k, 0]]), from = new Map(), open = [start], h = (t) => distance(t, goal) * 0.5, shut = new Set();
    while (open.length) {
      open.sort((a, b) => g.get(a.k) + h(a) - g.get(b.k) - h(b)); const t = open.shift(); if (t === goal) break; if (shut.has(t.k)) continue; shut.add(t.k);
      for (const n of map.near(t)) { const s = stepCost(map, t, n, drive, opt); if (s === X || foe.has(n.k)) continue; const c = g.get(t.k) + s; if (!g.has(n.k) || c < g.get(n.k) - 1e-9) { g.set(n.k, c); from.set(n.k, t); open.push(n); } }
    }
    if (!from.has(goal.k)) return null; const out = []; for (let t = goal; t !== start; t = from.get(t.k)) out.unshift(t);
    let left = opt.left ?? moves, turn = left > 0 ? 1 : 2, prev = start; if (left <= 0) left = moves; const watched = (t) => map.near(t).some((n) => foe.has(n.k));
    return out.map((t) => { if (left <= 0) { turn++; left = moves; } left = Math.max(0, left - stepCost(map, prev, t, drive, opt)); if (watched(t)) left = 0; prev = t; return { t, turn, left }; });
  }
  /** Hexes seen from `t`, `range` out; peaks and hills hide what is behind them. */
  function sight(map, t, range) {
    const out = new Set([t.k]), eye = t.h + 0.25;
    for (const o of map.list) { const d = distance(t, o); if (!d || d > range) continue; let clear = true; for (let i = 1; i < d && clear; i++) { const [q, r] = at(t.x + ((o.x - t.x) * i) / d + 1e-5, t.z + ((o.z - t.z) * i) / d + 1e-5), m = map.get(q, r); if (m && m.h > Math.max(eye, o.h) + 0.12) clear = false; } if (clear) out.add(o.k); } return out;
  }

  // ---- Units: what a stack of parts does on a given world.
  const DRIVE_PACE = { wheel: 0.95, track: 0.72, leg: 0.85, hull: 1.1, sub: 0.9, air: 0.5 };
  /**
   * A design's numbers on one world. `ids` are component ids, `world` is { gravity_g, starlight, cls }. Gravity sets
   * weight, weight against power sets moves, starlight sets solar power, and air decides what flies.
   */
  function unitStats(ids, parts, world, faction) {
    const got = ids.map((i) => parts.find((p) => p.id === i)).filter(Boolean), by = (s) => got.filter((p) => p.slot === s), ch = by('chassis')[0], pw = by('power')[0], warn = [], sum = (f) => got.reduce((a, p) => a + (p[f] || 0), 0);
    if (!ch || !pw) return { ok: false, warn: ['Needs a chassis and power'], moves: 0, attack: 0, defence: 0, mass: 0, weight: 0, cost: 0, supply: 0, draw: 0, reach: 0, sight: 0, range: 0, science: 0 };
    const mass = sum('mass_t'), weight = mass * world.gravity_g, light = world.starlight * world.cls.clear_light, supply = -pw.power_kw * (pw.solar ? Math.min(1.5, light) : 1);
    const load = got.filter((p) => p !== ch && p.power_kw > 0).reduce((a, p) => a + p.power_kw, 0), left = supply - load, drive = Math.min(left, ch.power_kw * 1.6), air = world.cls.air_bar;
    const fatal = (t) => warn.push({ fatal: true, t }), note = (t) => warn.push({ fatal: false, t });
    if (left < ch.power_kw * 0.4) fatal(`Short of power: ${Math.round(supply)} kW made, ${Math.round(load + ch.power_kw * 0.4)} needed`);
    if (ch.drive === 'air') { const lift = ch.lift_t * Math.sqrt(air) / world.gravity_g; if (mass > lift) fatal(`Cannot take off: ${mass.toFixed(1)} t against ${lift.toFixed(1)} t of lift`); } else if ((mass - ch.mass_t) * world.gravity_g > ch.lift_t) fatal('Too heavy for this chassis here');
    if (got.some((p) => p.id === 'sonic') && air < 0.3) fatal('No air here to carry the horn');
    if (world.cls.needs_seal && !got.some((p) => p.seal)) note('Unsealed: crew loses health outdoors here');
    if (world.cls.needs_cooling && !got.some((p) => p.cool)) note('No radiator: overheats beside lava');
    if (pw.solar && light < 0.5) note(`Only ${Math.round(light * 100)}% of Earth's light reaches the ground`);
    const skin = by('skin')[0], tools = by('tool'), guns = tools.filter((p) => p.attack), haze = world.cls.fog >= 1;
    const moves = clamp(Math.round(0.62 * DRIVE_PACE[ch.drive] * Math.pow(Math.max(0, drive) / weight, 0.85)) + sum('moves'), 1, 9), cost = Math.round(sum('cost') * (faction === 'halden' ? 0.75 : 1));
    return { ok: !warn.some((w) => w.fatal), warn, moves, attack: guns.reduce((a, p) => a + p.attack, 0), reach: guns.reduce((a, p) => Math.max(a, p.haze && haze ? 1 : p.reach), 0), defence: (skin ? skin.armour : 1) + (ch.drive === 'track' ? 2 : 0), mass, weight, cost, supply, draw: load + ch.power_kw, sight: 2 + sum('sight'), range: pw.range, science: sum('science'), build: sum('build'), heal: sum('heal'), drive: ch.drive };
  }
  /** Damage each side takes in one exchange, from strength, cover and seeded luck (0-1). */
  function combat(att, def, cover, luck) { const a = att, d = def * (1 + cover), base = 12 * Math.pow(a / d, 0.7); return { toDef: Math.round(clamp(base * (0.8 + 0.4 * luck), 1, 24)), toAtt: Math.round(clamp(12 * Math.pow(d / a, 0.7) * (0.8 + 0.4 * (1 - luck)) * 0.8, 0, 24)) }; }

  // ---- Cities.
  const isKind = { wet: (t) => t.marsh || t.river || (t.liquid && t.shore), native: (t) => t.native, hill: (t) => t.kind === 'hill' || t.kind === 'peak', vent: (t) => t.site === 'vent', ruin: (t) => t.site === 'ruin', liquid: (t) => t.liquid, flat: (t) => t.kind === 'flat' && !t.native };
  /** Why a district may not go on this hex, or null. */
  function districtRefusal(map, city, d, t, faction) {
    if (!t || t.out) return 'Off the map'; if (city.districts.some((o) => o.k === t.k)) return 'Already built on'; if (!map.near(t).some((n) => city.districts.some((o) => o.k === n.k))) return 'Must touch the city';
    const sea = faction.mods.flat_liquid && t.liquid && map.cls.liquid !== 'lava'; if (t.kind === 'peak') return 'Too steep'; if (d.on === 'ruin' && t.site !== 'ruin') return 'Only on a ruin';
    if (d.on === 'liquid' && !(t.liquid && t.kind === 'shallow')) return 'Only on shallow liquid'; if (d.on === 'liquid' && map.cls.liquid === 'lava') return 'Not on lava'; if (d.on === 'land' && t.liquid && !sea) return 'Only on land'; return null;
  }
  /** One district's yields and why, line by line. */
  function districtYield(map, city, o, defs, faction, world) {
    const d = defs.find((x) => x.id === o.id), t = map.tiles.get(o.k), out = {}, why = [], add = (y, v, w) => { if (!v) return; out[y] = (out[y] || 0) + v; why.push([w, y, v]); };
    for (const [y, v] of Object.entries(d.yields)) add(y, v * (v > 0 ? o.level : 1) * (d.light && y === 'energy' ? Math.min(1.5, world.starlight * world.cls.clear_light) : 1), d.name);
    for (const [kind, gives] of Object.entries(d.adj)) { const n = map.near(t).filter((m) => { const b = city.districts.find((c) => c.k === m.k); return isKind[kind] ? isKind[kind](m) && (!b || kind !== 'native') : b && b.id === kind; }).length; for (const [y, v] of Object.entries(gives)) add(y, v * n, `${n} beside: ${kind}`); }
    if (t.native && faction.mods.flat_native && o.id !== 'landing') add('food', 1, 'Growth kept'); if (t.liquid && faction.mods.flat_liquid) add('food', 1, 'Open water'); if (t.site === 'ruin' && faction.mods.flat_ruin) add('science', faction.mods.flat_ruin, 'Archive'); return { out, why, strain: d.strain * (d.strain > 0 ? o.level * 0.5 + 0.5 : 1) };
  }
  /** What a district costs this faction on this hex, in industry. */
  const districtCost = (map, d, t, faction) => Math.round(d.cost * (faction.id === 'halden' ? 0.75 : 1) * (faction.id === 'tidewright' && !t.liquid && !t.shore ? 1.5 : 1));
  /** The whole city's turn: what it makes, what it eats, and what the land pays. */
  function cityTurn(map, city, defs, faction, world) {
    const y = { food: 0, industry: 0, energy: 0, science: 0, housing: 0, trade: 0 }; let strain = 0; for (const o of city.districts) { const r = districtYield(map, city, o, defs, faction, world); for (const k in r.out) y[k] += r.out[k]; strain += r.strain; }
    for (const k in y) if (y[k] > 0) y[k] *= faction.mods[k] ?? 1; if (y.energy < 0) { y.industry *= 0.5; y.science *= 0.5; } if (city.double && faction.id === 'halden') { y.industry *= 2; strain *= 2; } strain = strain > 0 ? strain * faction.mods.strain : strain; for (const k in y) y[k] = Math.round(y[k] * 10) / 10;
    return { ...y, surplus: Math.round((y.food - city.pop) * 10) / 10, strain: Math.round(strain * 10) / 10 };
  }
  /** Advance a city one turn in place, returning what happened. */
  function endTurn(map, city, defs, rules, faction, world) {
    const c = cityTurn(map, city, defs, faction, world), g = rules.growth, log = []; city.turn++; city.stock += c.industry; city.store += c.surplus; city.strain = clamp(city.strain + c.strain - g.strain_decay, 0, 100); if (rules.strain_steps && city.strain >= rules.strain_steps[2].at && city.turn % 4 === 0) { const hit = city.districts.filter((o) => o.id !== 'landing').sort((a, b) => districtYield(map, city, b, defs, faction, world).strain - districtYield(map, city, a, defs, faction, world).strain)[0]; if (hit) { log.push(`Swarm: ${defs.find((d) => d.id === hit.id).name} ${hit.level > 1 ? 'damaged' : 'lost'}`); if (hit.level > 1) hit.level--; else city.districts.splice(city.districts.indexOf(hit), 1); } } const need = g.food_store_base + g.food_store_step * city.pop;
    if (city.store >= need && city.pop < c.housing) { city.store -= need; city.pop++; log.push(`Population ${city.pop}`); const grow = city.districts.filter((o) => o.level < g.max_level && o.id !== 'garden').sort((a, b) => a.level - b.level)[0]; if (grow && city.pop > city.districts.reduce((s, o) => s + o.level, 0)) { grow.level++; log.push(`${defs.find((d) => d.id === grow.id).name} grew to level ${grow.level}`); } } else if (city.store < 0) { city.store = 0; if (city.pop > 1) { city.pop--; log.push('Hunger: one leaves'); } } else if (city.store > need) city.store = need; return { ...c, log };
  }

  // ---- Research.
  const techCost = (t) => Math.round(18 * Math.pow(1.62, t.era - 1));
  /** Everything still to learn before `id`, in an order that can be researched, cheapest era first. */
  function techPath(techs, id, known) { const T = new Map(techs.map((t) => [t.id, t])), out = [], seen = new Set(known); const go = (i) => { if (seen.has(i)) return; seen.add(i); const t = T.get(i); if (!t) throw new Error('unknown tech ' + i); [...t.needs].sort((a, b) => T.get(a).era - T.get(b).era).forEach(go); out.push(i); }; go(id); return out; }

  /** The colour of a star's light at a temperature in kelvin, as [r, g, b] in 0-1 (Tanner Helland's fit). */
  function starColor(k) { const t = k / 100, l = Math.log, r = t <= 66 ? 255 : 329.7 * Math.pow(t - 60, -0.1332), g = t <= 66 ? 99.47 * l(t) - 161.12 : 288.1 * Math.pow(t - 60, -0.0755), b = t >= 66 ? 255 : t <= 19 ? 0 : 138.5 * l(t - 10) - 305.04; return [r, g, b].map((v) => clamp(v, 0, 255) / 255); }

  return { SQ3, mix, hash, rng, fork, noise, fbm, ridge, clamp, smooth, DIRS, key, center, distance, at, edgeKey, generate, tileYield, COST, stepCost, reach, path, sight, unitStats, combat, isKind, districtRefusal, districtYield, districtCost, cityTurn, endTurn, techCost, techPath, starColor };
});
