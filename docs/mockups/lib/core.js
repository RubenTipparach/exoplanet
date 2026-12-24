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
  /** Hexes on different grounds (`on`) are never near each other. */
  const FAR = 999, distance = (a, b) => (a.on || '') !== (b.on || '') ? FAR : (Math.abs(a.q - b.q) + Math.abs(a.r - b.r) + Math.abs(a.q + a.r - b.q - b.r)) / 2;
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
  function generate(cls, cols, rows, seed, pad = 7, on = '') {
    const tiles = new Map(), S = (n) => fork(seed, n), list = [], W = SQ3 * cols, H = 1.5 * rows, cx = W / 2, cz = H / 2, pits = []; if (cls.craters) { const r = rng(S('pits')); for (let i = 0; i < cols * rows / 26; i++) pits.push([r() * W, r() * H, 1.6 + 2.6 * r() * r()]); }
    for (let row = -pad; row < rows + pad; row++) for (let col = -pad; col < cols + pad; col++) {
      const r = row, q = col - Math.floor(row / 2), [x, z] = center(q, r), f = 0.085;
      const wx = x + 5 * (noise(x * 0.09, z * 0.09, S('wx')) - 0.5), wz = z + 5 * (noise(x * 0.09, z * 0.09, S('wz')) - 0.5);
      const plate = ridge(wx * 0.055, wz * 0.055, S('ridge')), e = fbm(wx * f, wz * f, S('land'), 5) + 0.38 * Math.pow(plate, 3) * fbm(x * 0.04, z * 0.04, S('belt'), 2);
      const sun = Math.hypot((x - cx) / W, (z - cz) / H) * 2; // distance from the point under the star, 1 at the map's edge
      const t = { q, r, col, row, x, z, k: on + key(q, r), out: row < 0 || col < 0 || row >= rows || col >= cols, e: cls.eye ? e * 0.5 + 0.5 * smooth(0.05, 1.1, sun) : e, sun, plate, ...(on ? { on, cls } : {}), wet: fbm(x * 0.11, z * 0.11, S('wet'), 4), rough: noise(x * 0.31, z * 0.31, S('rough')) };
      if (cls.craters) for (const [a, b, c] of pits) { const d = Math.hypot(x - a, z - b) / c; if (d < 1.35) t.e += d < 0.75 ? -0.10 : 0.13 * (1 - Math.abs(d - 1) / 0.35); }
      if (cls.cracks) t.e = 0.5 + 0.35 * e - (Math.abs(fbm(wx * 0.07, wz * 0.07, S('crack'), 3) - 0.5) < 0.022 ? 0.6 : 0);
      tiles.set(t.k, t); list.push(t);
    }
    const beside = new Map(), near = (t) => { let L = beside.get(t.k); if (!L) beside.set(t.k, L = DIRS.map(([a, b]) => tiles.get((t.on || '') + key(t.q + a, t.r + b))).filter(Boolean)); return L; }; // asked for all the time, so each answer is kept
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
      t.marsh = t.kind === 'flat' && t.wet > 0.60 && !t.cold && !cls.barren && cls.sea > 0.08 && cls.liquid !== 'lava';
      t.native = !cls.barren && (t.kind === 'flat' || t.kind === 'hill') && !t.cold && fbm(t.x * 0.17, t.z * 0.17, S('native'), 3) > 0.52;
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
    if (!cls.barren) place('ruin', Math.max(2, Math.round(n / 210)), 7, (t) => dry(t));
    place('vent', Math.round(n / (cls.liquid === 'lava' ? 60 : 260)), 4, (t) => dry(t) && t.plate > 0.62);
    place('lode', Math.round(n / 75), 3, (t) => t.kind === 'hill' || t.kind === 'flat');
    return { cls, cols, rows, seed, pad, tiles, list, rivers, edges, W, H, near, on, pits, get: (q, r, o = on) => tiles.get(o + key(q, r)) };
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
    amph: { flat: 1, hill: 2, peak: X, shallow: 1, deep: 2, ice: 1 }, hull: { flat: X, hill: X, peak: X, shallow: 1, deep: 1, ice: X }, sub: { flat: X, hill: X, peak: X, shallow: 2, deep: 1, ice: 1 }, air: { flat: 1, hill: 1, peak: 2, shallow: 1, deep: 1, ice: 1 } };
  /** Moves to step from hex a to its neighbour b, for a drive on this map. `opt.sealed` lets a land drive cross liquid, slowly. */
  function stepCost(map, a, b, drive, opt = {}) {
    if (!b || b.out || (opt.only && !opt.only.has(b.k)) || (opt.closed && opt.closed.has(b.k))) return X; let c = COST[drive][b.kind]; if (opt.sealed && c === X && b.liquid) c = 2; if ((b.cls || map.cls).liquid === 'lava' && b.liquid && drive !== 'air') return X;
    if (drive !== 'air' && c < X) { if (opt.roughFree) c = Math.min(c, 1); if (b.marsh && !opt.roughFree) c += drive === 'leg' ? 1 : drive === 'track' ? 1 : 2; if (b.native && !opt.nativeFree && !opt.roughFree) c += drive === 'wheel' ? 1 : 0; if (map.edges.has(edgeKey(a.k, b.k)) && !a.liquid && !b.liquid && drive !== 'sub' && !opt.roughFree) c += 1; if (map.roads && map.roads.has(a.k) && map.roads.has(b.k)) c = 0.5; }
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
  /** One step of a journey over turns: `was` is { turn, left } before it, and a unit with nothing left starts it next turn. */
  function pace_(map, a, b, was, moves, drive, opt) { let { turn, left } = was; if (left <= 0) { turn++; left = moves; } left = Math.max(0, left - stepCost(map, a, b, drive, opt)); if (opt.enemies && map.near(b).some((n) => opt.enemies.has(n.k))) left = 0; return { turn, left }; }
  /** The hexes a unit's next move can take it to: this turn, or the next one when it has nothing left. Hexes somebody stands on are left out. */
  const nextMove = (map, start, left, moves, drive, opt = {}) => [...reach(map, start, left > 0 ? left : moves, drive, opt).values()].filter((r) => r.t !== start && !r.full).map((r) => r.t);
  /** The cheapest path over any number of turns (A*). Returns [{ t, turn, left }] or null. */
  function path(map, start, goal, moves, drive, opt = {}) {
    if (!goal || goal === start || (goal.on || '') !== (start.on || '')) return null; const foe = opt.enemies || new Set(), g = new Map([[start.k, 0]]), from = new Map(), open = [start], h = (t) => distance(t, goal) * 0.5, shut = new Set();
    while (open.length) {
      open.sort((a, b) => g.get(a.k) + h(a) - g.get(b.k) - h(b)); const t = open.shift(); if (t === goal) break; if (shut.has(t.k)) continue; shut.add(t.k);
      for (const n of map.near(t)) { const s = stepCost(map, t, n, drive, opt); if (s === X || foe.has(n.k) || (opt.avoid && n !== goal && opt.avoid.has(n.k))) continue; const c = g.get(t.k) + s; if (!g.has(n.k) || c < g.get(n.k) - 1e-9) { g.set(n.k, c); from.set(n.k, t); open.push(n); } }
    }
    if (!from.has(goal.k)) return null; const out = []; for (let t = goal; t !== start; t = from.get(t.k)) out.unshift(t);
    let at = { turn: 1, left: opt.left ?? moves }, prev = start; return out.map((t) => { at = pace_(map, prev, t, at, moves, drive, opt); prev = t; return { t, ...at }; });
  }
  /**
   * What a unit walks of an order right now: the hexes it reaches with the moves it has `left`, stopping short of a hex a
   * friend holds. Returns { steps: [{ t, left }], turns, arrived }, or null when there is no way.
   */
  function march(map, start, goal, left, moves, drive, opt = {}) {
    const full = opt.occupied || new Set(), first = (q) => { const steps = left > 0 ? q.filter((s) => s.turn === 1) : []; while (steps.length && full.has(steps[steps.length - 1].t.k)) steps.pop(); return steps; };
    let p = path(map, start, goal, moves, drive, { ...opt, left }), steps = p && first(p); if (!p) return null;
    // Nowhere to stop on the short way this turn: go round whoever stands on it, unless waiting for them is quicker
    if (left > 0 && !steps.length) { const round = path(map, start, goal, moves, drive, { ...opt, left, avoid: full }), s = round && first(round); if (s && s.length && round[round.length - 1].turn <= p[p.length - 1].turn + 2) { p = round; steps = s; } }
    return { steps, turns: p[p.length - 1].turn, arrived: steps.length === p.length };
  }
  /**
   * Where a unit exploring by itself goes next: the hex that shows the most new ground for the turns it takes, over ground
   * already `known` (a set of keys), never beside an enemy. Every pick shows something new, so it always ends. Null when done.
   */
  function explore(map, start, moves, drive, range, known, opt = {}) {
    const o = { ...opt, only: known }, foe = o.enemies || new Set(), full = o.occupied || new Set(), cost = new Map([[start.k, 0]]), open = [start], watched = (t) => map.near(t).some((n) => foe.has(n.k)), shut = new Set(); let best = null;
    while (open.length) {
      open.sort((a, b) => cost.get(a.k) - cost.get(b.k) || (a.k < b.k ? -1 : 1)); const t = open.shift(); if (shut.has(t.k)) continue; shut.add(t.k);
      if (t !== start && !full.has(t.k)) { let gain = 0; for (const k of sight(map, t, range)) if (!known.has(k) && !map.tiles.get(k).out) gain++; if (o.finds && o.finds.has(t.k)) gain += o.find_worth; const score = gain / Math.max(1, Math.ceil(cost.get(t.k) / moves)); if (gain && (!best || score > best.score)) best = { t, score }; }
      for (const n of map.near(t)) { const s = stepCost(map, t, n, drive, o); if (s === X || foe.has(n.k) || watched(n)) continue; const c = cost.get(t.k) + s; if (!cost.has(n.k) || c < cost.get(n.k) - 1e-9) { cost.set(n.k, c); open.push(n); } }
    }
    return best && best.t;
  }
  /** The enemy that wakes a sleeper: the first in the hexes it sees that was not there when it lay down. */
  const wakes = (sees, foes, before) => foes.find((f) => sees.has(f.k) && !before.has(f.id)) || null;
  /** Cover on a hex, with the turns a unit has stood guard there. `tuning` is data/movement.json. */
  const cover = (t, guard, tuning) => (tuning.cover[t.kind] || 0) + (t.native ? tuning.cover.native : 0) + (guard ? tuning.guard_cover[Math.min(guard, tuning.guard_cover.length) - 1] : 0);
  /** Hexes seen from `t`, `range` out; peaks and hills hide what is behind them. */
  function sight(map, t, range) {
    const kept = map.sights || (map.sights = new Map()), id = t.k + '|' + range, had = kept.get(id); if (had) return had; const out = new Set([t.k]), eye = t.h + 0.25;
    for (let dq = -range; dq <= range; dq++) for (let dr = -range; dr <= range; dr++) { const o = map.get(t.q + dq, t.r + dr, t.on); if (!o) continue; const d = distance(t, o); if (!d || d > range) continue; let clear = true; for (let i = 1; i < d && clear; i++) { const [q, r] = at(t.x + ((o.x - t.x) * i) / d + 1e-5, t.z + ((o.z - t.z) * i) / d + 1e-5), m = map.get(q, r, t.on); if (m && m.h > Math.max(eye, o.h) + 0.12) clear = false; } if (clear) out.add(o.k); } kept.set(id, out); return out;
  }

  // ---- Units: what a stack of parts does on a given world.
  /** A unit's numbers in an age: soldiers of the Line grow stronger with each, everyone else stays as made. */
  function inAge(s, unit, age, ages) { const n = unit.role === 'Line' ? ages[age].line_strength : 1; return n === 1 ? s : { ...s, attack: Math.round(s.attack * n), defence: Math.round(s.defence * n) }; }
  /** The age a unit is made in, 0 up: the last of `ages` to begin by the era of the tech that opens it. */
  function ageOf(unit, techs, ages) { const t = unit.tech && techs.find((x) => x.id === unit.tech), era = t ? t.era : 0; let n = 0; ages.forEach((a, i) => { if (era >= a.from_era) n = i; }); return n; }
  /**
   * A unit's numbers on one world. `world` is { gravity_g, cls }. Weight slows what touches the ground, air decides what
   * flies and what is heard, and haze cuts a beam short. `ok` is false where the unit cannot serve at all.
   */
  function unitOn(unit, world, faction, rules = {}) {
    const g = world.gravity_g, air = world.cls.air_bar, notes = [], fly = unit.drive === 'air', wet = unit.drive === 'hull' || unit.drive === 'sub'; let { moves, attack, reach } = unit, ok = true;
    if (fly) { if (air < 0.2 && !unit.thrust) { ok = false; notes.push('Too little air to fly in'); } else if (air > 1.4) { moves += 1; notes.push('Thick air: one more move'); } }
    else if (!wet) { if (g > 1.4) { moves -= 1; notes.push(`${g.toFixed(1)} g: one move less`); } else if (g < 0.6) { moves += 1; notes.push(`${g.toFixed(1)} g: one more move`); } }
    if (unit.beam && world.cls.fog >= 1 && reach > 1) { reach = 1; notes.push('Haze: the beam reaches one hex'); }
    if (unit.horn && air < 0.3) { attack = 0; notes.push('No air to carry the sound'); }
    return { ok, notes, moves: Math.max(1, moves), attack, reach, defence: unit.defence, sight: unit.sight, drive: unit.drive, cost: Math.round(unit.cost * (faction === 'halden' ? 0.75 : 1) * (rules.unit_cost || 1) * ((rules.drive_cost || {})[unit.drive] || 1)) };
  }
  /** Damage each side takes in one exchange, from strength, cover and seeded luck (0-1). */
  function combat(att, def, cover, luck) { const a = att, d = def * (1 + cover), base = 12 * Math.pow(a / d, 0.7); return { toDef: Math.round(clamp(base * (0.8 + 0.4 * luck), 1, 24)), toAtt: Math.round(clamp(12 * Math.pow(d / a, 0.7) * (0.8 + 0.4 * (1 - luck)) * 0.8, 0, 24)) }; }
  const HEALTH = 24;
  /**
   * One fight, start to end: the forecast and the result are both this. Sides are { attack, defence, reach, hp }; the
   * hurt fight weaker. A defender that cannot reach does not answer, and whoever destroys the other keeps 1 health.
   */
  function clash(a, b, dist, cover, luck) {
    const fit = (u) => 0.5 + 0.5 * u.hp / HEALTH, r = combat(a.attack * fit(a), Math.max(1, b.defence) * fit(b), cover, luck), back = b.attack > 0 && dist <= b.reach, toDef = Math.min(r.toDef, b.hp), beaten = toDef >= b.hp;
    return { toDef, toAtt: back ? Math.min(r.toAtt, beaten ? a.hp - 1 : a.hp) : 0, back, beaten };
  }
  /** Split a loss over `n` volleys in whole numbers that add up to it, uneven by seeded chance. */
  function shares(total, n, rnd) { const w = Array.from({ length: n }, () => 0.7 + 0.6 * rnd()), sum = w.reduce((s, v) => s + v, 0), out = []; let run = 0, given = 0; for (const v of w) { run += v; const upto = Math.round((total * run) / sum); out.push(upto - given); given = upto; } return out; }
  /** How many of a squad's figures still stand. */
  const standing = (hp, men) => Math.ceil((Math.max(0, hp) / HEALTH) * men);

  // ---- Borders.
  /** The outline of each owner's land as smooth lines: [{ owner, closed, pts: [[x, z, nx, nz]] }], where n points into the land. `owner(k)` is a hex's owner or undefined. A line runs through the middles of the outer edges, rounded, and stops where the land beyond is not in `known`. */
  function borders(map, owner, known) {
    const at_ = (x, z) => Math.round(x * 50) + ',' + Math.round(z * 50), next = new Map(), ends = new Map(), edges = [];
    for (const t of map.list) {
      const who = t.out || !known.has(t.k) ? undefined : owner(t.k); if (who === undefined) continue;
      for (const [q, r] of DIRS) {
        const n = map.get(t.q + q, t.r + r); if (n && !n.out && (owner(n.k) === who)) continue; const [dx, dz] = center(q, r), a = Math.atan2(dz, dx), c = (s) => [t.x + Math.cos(a + s * Math.PI / 6), t.z + Math.sin(a + s * Math.PI / 6)], e = { who, from: at_(...c(-1)), to: at_(...c(1)), mid: [t.x + dx / 2, t.z + dz / 2] };
        edges.push(e); next.set(who + '|' + e.from, e); ends.set(who + '|' + e.to, e);
      }
    }
    const out = [], done = new Set(); for (const e of edges) {
      if (done.has(e)) continue; let first = e, closed = false; for (let p = ends.get(e.who + '|' + e.from); p; p = ends.get(p.who + '|' + p.from)) { if (p === e) { closed = true; break; } first = p; } if (closed) first = e;
      let pts = []; for (let p = first; p && !done.has(p); p = next.get(p.who + '|' + p.to)) { done.add(p); pts.push(p.mid); } if (pts.length < 2) continue;
      for (let i = 0; i < 3; i++) { const n = pts.length, q = closed ? [] : [pts[0]]; for (let j = 0; j < (closed ? n : n - 1); j++) { const [ax, az] = pts[j], [bx, bz] = pts[(j + 1) % n]; q.push([ax * 0.75 + bx * 0.25, az * 0.75 + bz * 0.25], [ax * 0.25 + bx * 0.75, az * 0.25 + bz * 0.75]); } if (!closed) q.push(pts[n - 1]); pts = q; }
      const n = pts.length; out.push({ owner: e.who, closed, pts: pts.map(([x, z], i) => { const a = pts[closed ? (i + n - 1) % n : Math.max(0, i - 1)], b = pts[closed ? (i + 1) % n : Math.min(n - 1, i + 1)], dx = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dx, dz) || 1; return [x, z, -dz / l, dx / l]; }) });
    }
    return out;
  }

  /** A planned way as one arrow: `list` is [{ x, z, turn }] from the unit to the goal, the result [{ x, z, nx, nz, w, turn }] along a rounded line, w being half its width there. It starts `from` past the unit, stops `short` of the goal and ends in a head. */
  function arrow(list, from = 0.34, short = 0.06) {
    let pts = list.map((p) => ({ ...p })); for (let i = 0; i < 3; i++) { const q = [pts[0]]; for (let j = 0; j + 1 < pts.length; j++) { const a = pts[j], b = pts[j + 1], at_ = (f) => ({ x: a.x + (b.x - a.x) * f, z: a.z + (b.z - a.z) * f, turn: b.turn }); q.push(at_(0.25), at_(0.75)); } q.push(pts.at(-1)); pts = q; }
    const far = [0]; for (let i = 1; i < pts.length; i++) far.push(far[i - 1] + Math.hypot(pts[i].x - pts[i - 1].x, pts[i].z - pts[i - 1].z)); const end = far.at(-1) - short, neck = end - 0.36; if (neck <= from) return [];
    const spot = (d) => { let i = 1; while (i < far.length - 1 && far[i] < d) i++; const a = pts[i - 1], b = pts[i], l = far[i] - far[i - 1] || 1, f = (d - far[i - 1]) / l, dx = (b.x - a.x) / l, dz = (b.z - a.z) / l; return { x: a.x + (b.x - a.x) * f, z: a.z + (b.z - a.z) * f, nx: -dz, nz: dx, turn: b.turn }; };
    const out = [], n = Math.ceil((neck - from) / 0.09); for (let i = 0; i <= n; i++) out.push({ ...spot(from + (neck - from) * i / n), w: 0.075 }); for (let i = 0; i <= 4; i++) out.push({ ...spot(neck + (end - neck) * i / 4), w: 0.23 * (1 - i / 4) }); return out;
  }

  /** A limit on pictures a second: call it with the time in ms at every screen refresh, draw when it says yes. Never faster than `fps` on average, and it does not stumble on a screen that runs at just that rate. */
  function pace(fps) { const gap = 1000 / fps; let due = 0; return (now) => { if (now < due - 1.5) return false; due = now - due > gap ? now + gap : due + gap - (now < due ? 0.05 : 0); return true; }; }

  // ---- Cities.
  const isKind = { wet: (t) => t.marsh || t.river || (t.liquid && t.shore), native: (t) => t.native, hill: (t) => t.kind === 'hill' || t.kind === 'peak', vent: (t) => t.site === 'vent', ruin: (t) => t.site === 'ruin', liquid: (t) => t.liquid, flat: (t) => t.kind === 'flat' && !t.native };
  /** Why a district may not go on this hex, or null. `afloat` is for a people who can build on shallow water. */
  function districtRefusal(map, city, d, t, faction, afloat = false) {
    if (!t || t.out) return 'Off the map'; if (city.districts.some((o) => o.k === t.k)) return 'Already built on'; if (!map.near(t).some((n) => city.districts.some((o) => o.k === n.k))) return 'Must touch the city';
    const sea = (faction.mods.flat_liquid || (afloat && t.kind === 'shallow')) && t.liquid && map.cls.liquid !== 'lava'; if (t.kind === 'peak') return 'Too steep'; if (d.on === 'ruin' && t.site !== 'ruin') return 'Only on a ruin';
    if (d.on === 'liquid' && !(t.liquid && t.kind === 'shallow')) return 'Only on shallow liquid'; if (d.on === 'liquid' && map.cls.liquid === 'lava') return 'Not on lava'; if (d.on === 'land' && t.liquid && !sea) return 'Only on land'; return null;
  }
  /** One district's yields and why, line by line. A neighbor in `off` stands idle and lends nothing. */
  function districtYield(map, city, o, defs, faction, world, off) {
    const d = defs.find((x) => x.id === o.id), t = map.tiles.get(o.k), out = {}, why = [], add = (y, v, w) => { if (!v) return; out[y] = (out[y] || 0) + v; why.push([w, y, v]); };
    for (const [y, v] of Object.entries(d.yields)) add(y, v * (v > 0 ? o.level : 1) * (d.light && y === 'energy' ? Math.min(1.5, world.starlight * world.cls.clear_light) : 1), d.name);
    for (const [kind, gives] of Object.entries(d.adj)) { const n = map.near(t).filter((m) => { const b = city.districts.find((c) => c.k === m.k); return isKind[kind] ? isKind[kind](m) && (!b || kind !== 'native') : b && b.id === kind && !(off && off.has(b.k)); }).length; for (const [y, v] of Object.entries(gives)) add(y, v * n, `${n} beside: ${kind}`); }
    for (const [y, v] of Object.entries(d.more || {})) add(y, v, 'Research'); const own = faction.rules && faction.rules.district && faction.rules.district[o.id]; if (own) for (const [y, v] of Object.entries(own)) if (y !== 'strain') add(y, v, faction.short);
    if (t.native && faction.mods.flat_native && o.id !== 'landing') add('food', 1, 'Growth kept'); if (t.liquid && faction.mods.flat_liquid) add('food', 1, 'Open water'); if (t.site === 'ruin' && faction.mods.flat_ruin) add('science', faction.mods.flat_ruin, 'Archive'); return { out, why, strain: (d.strain + (own && own.strain || 0)) * (d.strain > 0 ? o.level * 0.5 + 0.5 : 1) };
  }
  /** What a district costs this faction on this hex, in industry. */
  const districtCost = (map, d, t, faction) => Math.round(d.cost * (faction.id === 'halden' ? 0.75 : 1) * (faction.id === 'tidewright' && !t.liquid && !t.shore ? 1.5 : 1));
  /** The districts nobody works, as a set of hexes. With `city.hands` set, each district that needs a worker takes that many people, and people go first where the city lacks something: food, then power, then whatever makes most. */
  function idle(city, defs, faction, rows) {
    const none = new Set(); if (!city.hands) return none; const jobs = rows.filter((r) => !r.free); let hands = Math.floor(city.pop / city.hands); if (jobs.length <= hands) return none;
    const mod = (k) => faction.mods[k] ?? 1, gives = (r, k) => (r.out[k] || 0) * (r.out[k] > 0 ? mod(k) : 1), rest = rows.filter((r) => r.free); let food = rest.reduce((s, r) => s + gives(r, 'food'), 0), power = rest.reduce((s, r) => s + gives(r, 'energy'), 0) + ((city.each ? city.each.energy || 0 : 0) + ((faction.rules || {}).person_energy || 0)) * city.pop, eats = city.pop * ((faction.rules || {}).eats || 1);
    const left = jobs.slice(); while (hands-- > 0 && left.length) { let best = 0, top = -1e9; left.forEach((r, i) => { const f = gives(r, 'food'), e = gives(r, 'energy'), v = f * (food < eats + 2 ? 4 : 0.3) + e * (power + e < 0 || power < 0 ? 4 : 0.6) + gives(r, 'industry') + gives(r, 'science') * 1.2 + gives(r, 'trade') * 0.7 + gives(r, 'housing') * 0.3; if (v > top + 1e-9) { top = v; best = i; } }); const [r] = left.splice(best, 1); food += gives(r, 'food'); power += gives(r, 'energy'); }
    left.forEach((r) => none.add(r.k)); return none;
  }
  /** The whole city's turn: what it makes, what it eats, and what the land pays. `city.each` is what one person adds and `city.shift` what a double shift multiplies industry by, if a game sets them. */
  function cityTurn(map, city, defs, faction, world) {
    const y = { food: 0, industry: 0, energy: 0, science: 0, housing: 0, trade: 0 }; let strain = 0; const rows = city.districts.map((o) => ({ ...districtYield(map, city, o, defs, faction, world), k: o.k, free: defs.find((d) => d.id === o.id).unstaffed })), off = idle(city, defs, faction, rows); for (let r of rows) { if (off.has(r.k)) continue; if (off.size) r = districtYield(map, city, city.districts.find((o) => o.k === r.k), defs, faction, world, off); for (const k in r.out) y[k] += r.out[k]; strain += r.strain; }
    for (const k in y) if (y[k] > 0) y[k] *= faction.mods[k] ?? 1; for (const k in city.each || {}) y[k] += city.each[k] * city.pop; y.energy += ((faction.rules || {}).person_energy || 0) * city.pop; if (y.energy < 0) { y.industry *= 0.5; y.science *= 0.5; } if (city.double && faction.id === 'halden') { y.industry *= city.shift || 2; strain *= 2; } strain = strain > 0 ? strain * (faction.mods.strain ?? 1) : strain; for (const k in y) y[k] = Math.round(y[k] * 10) / 10;
    return { ...y, surplus: Math.round((y.food - city.pop * ((faction.rules || {}).eats || 1)) * 10) / 10, strain: Math.round(strain * 10) / 10, idle: off };
  }
  /** Advance a city one turn in place, returning what happened. */
  function endTurn(map, city, defs, rules, faction, world) {
    const c = cityTurn(map, city, defs, faction, world), g = rules.growth, log = []; city.turn++; city.stock += c.industry; city.store += c.surplus; city.strain = clamp(city.strain + c.strain - g.strain_decay, 0, 100); if (rules.strain_steps && city.strain >= rules.strain_steps[2].at && city.turn % 4 === 0) { const hit = city.districts.filter((o) => o.id !== 'landing').sort((a, b) => districtYield(map, city, b, defs, faction, world).strain - districtYield(map, city, a, defs, faction, world).strain)[0]; if (hit) { log.push(`Swarm: ${defs.find((d) => d.id === hit.id).name} ${hit.level > 1 ? 'damaged' : 'lost'}`); if (hit.level > 1) hit.level--; else city.districts.splice(city.districts.indexOf(hit), 1); } } const need = g.food_store_base + g.food_store_step * city.pop;
    if (city.store >= need && city.pop < c.housing) { city.store -= need; city.pop++; log.push(`Population ${city.pop}`); const grow = city.districts.filter((o) => o.level < g.max_level && o.id !== 'garden').sort((a, b) => a.level - b.level)[0]; if (grow && city.pop > city.districts.reduce((s, o) => s + o.level, 0)) { grow.level++; log.push(`${defs.find((d) => d.id === grow.id).name} grew to level ${grow.level}`); } } else if (city.store < 0) { city.store = 0; if (city.pop > 1) { city.pop--; log.push('Hunger: one leaves'); } } else if (city.store > need) city.store = need; return { ...c, log };
  }

  // ---- Research.
  /** What the learned techs add up to: { more: { district: { yield: n } }, each: { yield: n }, and every other bonus by its name }. */
  function gains(techs, known) {
    const out = { more: {}, each: {}, strain: 0, build: 0, attack: 0, defence: 0, heal_health: 0, sight_hexes: 0, moves: 0, moves_civil: 0, free_units: 0, cover: 0, hurry: 0, launch: 0, survey: 0, works_yield: 0, ships: 0, colony_renown: 0 };
    for (const t of techs) if (known.has(t.id)) for (const { district, each, add, ...rest } of t.gives || []) { if (district) { const m = out.more[district] = out.more[district] || {}; for (const [y, v] of Object.entries(rest)) m[y] = (m[y] || 0) + v; } else if (each) out.each[each] = (out.each[each] || 0) + add; else for (const [k, v] of Object.entries(rest)) out[k] += v; }
    return out;
  }
  /** One bonus in words, with the icon and the short figure that stand for it: [{ icon, short, text }]. */
  function gainText(b, defs) {
    const sign = (v) => (v > 0 ? '+' : '-') + Math.abs(v), pct = (v) => Math.round(Math.abs(v) * 100) + '%', { district, each, add, ...rest } = b;
    if (each) return [{ icon: each, short: sign(add), text: `${sign(add)} ${each} from every person` }];
    if (district) return Object.entries(rest).map(([y, v]) => ({ icon: y, short: sign(v), text: `${sign(v)} ${y} ${district === 'landing' ? 'in every city' : 'from every ' + defs.find((d) => d.id === district).name}` }));
    const say = { strain: (v) => ['strain', '-' + pct(v), `Cities strain the planet ${pct(v)} less`], build: (v) => ['industry', '-' + pct(v), `Units and districts cost ${pct(v)} less`], attack: (v) => ['attack', '+' + pct(v), `Every unit attacks ${pct(v)} harder`], defence: (v) => ['defence', '+' + pct(v), `Every unit defends ${pct(v)} better`], heal_health: (v) => ['native', sign(v), `Resting units heal ${v} more`], sight_hexes: (v) => ['sight', sign(v), `Every unit sees ${v} hex farther`], moves: (v) => ['move', sign(v), `${sign(v)} move for every unit`], moves_civil: (v) => ['move', sign(v), `${sign(v)} move for colony units and scouts`], free_units: (v) => ['pop', sign(v), `${v} more units with no upkeep`], cover: (v) => ['defence', '+' + pct(v), `${pct(v)} more cover for whoever holds a city`], hurry: (v) => ['energy', '-' + pct(v), `Finishing a build costs ${pct(v)} less energy`], launch: (v) => ['rocket', '-' + pct(v), `Launching to orbit costs ${pct(v)} less`],
      survey: (v) => ['aim', sign(v), `Surveys find ${v} more in every site`], works_yield: (v) => ['industry', '+' + pct(v), `Works in space send home ${pct(v)} more`], ships: (v) => ['rocket', sign(v), `${v} more ${v > 1 ? 'ships' : 'ship'} at once`], colony_renown: (v) => ['star', sign(v), `${sign(v)} renown from every space colony`] };
    return Object.entries(rest).map(([k, v]) => { const [icon, short, text] = say[k](v); return { icon, short, text }; });
  }
  /** What a tech costs in science, from the price of each era (`pace.tech_cost_by_era`). */
  const techCost = (t, by_era) => by_era[t.era - 1];
  /** Everything still to learn before `id`, in an order that can be researched, cheapest era first. */
  function techPath(techs, id, known) { const T = new Map(techs.map((t) => [t.id, t])), out = [], seen = new Set(known); const go = (i) => { if (seen.has(i)) return; seen.add(i); const t = T.get(i); if (!t) throw new Error('unknown tech ' + i); [...t.needs].sort((a, b) => T.get(a).era - T.get(b).era).forEach(go); out.push(i); }; go(id); return out; }

  /** The colour of a star's light at a temperature in kelvin, as [r, g, b] in 0-1 (Tanner Helland's fit). */
  function starColor(k) { const t = k / 100, l = Math.log, r = t <= 66 ? 255 : 329.7 * Math.pow(t - 60, -0.1332), g = t <= 66 ? 99.47 * l(t) - 161.12 : 288.1 * Math.pow(t - 60, -0.0755), b = t >= 66 ? 255 : t <= 19 ? 0 : 138.5 * l(t - 10) - 305.04; return [r, g, b].map((v) => clamp(v, 0, 255) / 255); }

  /** Count a council vote. `ballots` is [{ votes, say }], say is 'yea', 'nay' or anything else for no vote. A tie fails. */
  function council(ballots) { const sum = (w) => ballots.reduce((n, b) => n + (b.say === w ? b.votes : 0), 0), yea = sum('yea'), nay = sum('nay'); return { yea, nay, out: ballots.reduce((n, b) => n + b.votes, 0) - yea - nay, passes: yea > nay }; }
  /** Whether a phone stops drawing: nobody has touched it for `rest` seconds and nothing is moving. A turn being played always counts as moving. */
  const rests = (idle_s, rest_s, moving) => !moving && idle_s > rest_s;
  /** The nearest place to (x, z) a camera `dist` away may look at: a little in from the map's edge. */
  function standAt(map, x, z, dist) { const mx = Math.min(map.W * 0.3, dist * 0.12), mz = Math.min(map.H * 0.3, dist * 0.12); return [clamp(x, mx, map.W - mx), clamp(z, mz, map.H - 1.5 - mz)]; }
  return { inAge, standAt, nextMove, pace, rests, arrow, gains, gainText, SQ3, HEALTH, clash, shares, standing, mix, hash, rng, fork, noise, fbm, ridge, clamp, smooth, DIRS, key, center, distance, FAR, at, edgeKey, generate, tileYield, COST, stepCost, reach, path, march, explore, wakes, cover, sight, borders, ageOf, unitOn, combat, council, isKind, districtRefusal, districtYield, districtCost, cityTurn, endTurn, techCost, techPath, starColor };
});
