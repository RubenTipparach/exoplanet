// The space program (openspec changes space-program and space-research): the system round a world as a map of rails, parts and
// ships, the flight sums, sites, works, colonies, and the second research tree. No drawing here. game.js hands over its own
// helpers through `join`, and everything that lasts goes through `put`, so a replay does exactly what the game did.
(function (root, make) { const node = typeof module === 'object'; const S = make(node ? require('./core.js') : root.EXO); if (node) module.exports = S; else root.SPACE = S; })(this, (C) => {
  'use strict';
  const TAU = Math.PI * 2, BURNS = new Set(['burn', 'land']);

  // ---- The map. Rings of free transfer points round the star, a burn between rings, and a short branch to every body
  /**
   * The system round a world, grown from its seed: { w, h, cx, cy, nodes, bodies, rings, low }. A node is { id, x, y, kind, zone, to, rad, body, site }
   * where `to` lists the nodes it leads to and kind is ring, burn, land, orbit, air, low or site. Entering a burn or land node takes one burn.
   */
  function system(world, D, seed) { let best = null, top = -1e9; for (let i = 0; i < 40 && top < 24; i++) { const s = grow(world, D, seed, i), v = clearness(s); if (v > top) { top = v; best = s; } } return mark(best, D, seed); }
  /** What is added to the layout once it is chosen, so the stops before it keep their numbers: debris on some burns, and the Lagrange points of the larger worlds. */
  function mark(s, D, seed) {
    const N = s.nodes, S = C.fork(seed, 'hazard'), across = N.filter((n) => n.kind === 'burn' && n.to.length === 2 && n.to.every((t) => N[t].kind === 'ring')); for (const z of [3, 4]) across.filter((n) => n.zone === z).sort((a, b) => C.hash(a.id, z, S) - C.hash(b.id, z, S)).slice(0, 2).forEach((n) => { n.haz = 'debris'; }); for (const n of N) if (n.rad && n.kind === 'burn' && n.zone === 4) n.haz = 'debris';
    for (const b of s.bodies.filter((x) => x.home || x.type === 'giant' || x.type === 'dry')) for (const side of [-1, 1]) {
      const dx = b.x - s.cx, dy = (b.y - s.cy) / s.flat, rho = Math.hypot(dx, dy), a0 = Math.atan2(dy, dx); let put = null; for (let i = 0; i < 24 && !put; i++) { const a = a0 + side * (D.lagrange_deg + (i % 2 ? -1 : 1) * Math.ceil(i / 2) * 2.5) * TAU / 360, x = s.cx + rho * Math.cos(a), y = s.cy + rho * s.flat * Math.sin(a); if (x > 60 && y > 60 && x < s.w - 60 && y < s.h - 60 && N.every((n) => Math.hypot(n.x - x, n.y - y) > (n.site ? 70 : 48)) && s.bodies.every((o) => Math.hypot(o.x - x, o.y - y) > o.r + 26)) put = [Math.round(x), Math.round(y)]; }
      if (!put) continue; const n = { id: N.length, kind: 'lagrange', x: put[0], y: put[1], zone: b.zone, to: [], name: `${b.name} L${side < 0 ? 4 : 5}`, point: `L${side < 0 ? 4 : 5}` }, far = (o) => Math.hypot(o.x - n.x, o.y - n.y); N.push(n); for (const z of [b.zone, b.zone + 1]) { const o = N.filter((x) => x.kind === 'ring' && x.zone === z && !x.rad).sort((x, y) => far(x) - far(y))[0]; if (o && (z === b.zone || !n.to.length)) { n.to.push(o.id); o.to.push(n.id); } }
    } return more(s, D, seed);
  }
  /** The small moons and asteroids, last of all, so an older game finds every place where it was. Each hangs on a burn of its own; kin share the burn of a rock beside them. */
  function more(s, D, seed) {
    const N = s.nodes, M = D.more_bodies, R = C.rng(C.fork(seed, 'more bodies')), names = D.names_more.slice(), n0 = N.length, KINDS = [['V', 'M', 'S'], ['S', 'V', 'C'], ['S', 'M', 'C'], ['C', 'S', 'M', 'C', 'V', 'S'], ['C', 'I', 'C', 'S'], ['I', 'C']], WET = { C: 2, S: 1, M: 0, V: 0, I: 4 };
    const wet = (k, i) => C.clamp(WET[k] + (k === 'I' ? 0 : C.hash(i, 4, C.fork(seed, 'wet')) < 0.5 ? 1 : 0) + (k === 'C' && C.hash(i, 5, C.fork(seed, 'wet')) < 0.3 ? 1 : 0), 0, 4), free = (x, y, r) => x > 50 && y > 50 && x < s.w - 50 && y < s.h - 50 && N.every((n) => Math.hypot(n.x - x, n.y - y) >= (n.site && r > 40 ? 62 : r)) && s.bodies.every((b) => Math.hypot(b.x - x, b.y - y) >= b.r + 24), add = (kind, x, y, zone, o = {}) => { const n = { id: N.length, kind, x: Math.round(x), y: Math.round(y), zone, to: [], ...o }; N.push(n); return n; }, link = (a, b) => { a.to.push(b.id); b.to.push(a.id); };
    const body = (type, kind, size, zone, x, y, from) => { const b = { id: s.bodies.length, name: names.splice(Math.floor(R() * names.length), 1)[0], type, kind, x: Math.round(x), y: Math.round(y), r: type === 'moon' ? 10 + size * 3 : 11 + size * 3, zone, small: true }; s.bodies.push(b); link(from, add('site', x, y, zone, { body: b.id, site: { kind, size, water: wet(kind, N.length) } })); return b; };
    for (const p of s.bodies.slice()) { const from = N.slice(0, n0).find((n) => n.kind === 'orbit' && n.body === p.id && n.name !== 'Low orbit'); if (!from || p.type === 'moon') continue; for (let i = 0; i < (M.moons[p.type] || 0); i++) for (let t = 0; t < 300; t++) { const a = R() * TAU, d = p.r + 52 + R() * (p.type === 'giant' ? 190 : 110), x = p.x + Math.cos(a) * d, y = p.y + Math.sin(a) * d * 0.9, bx = (x + from.x) / 2, by = (y + from.y) / 2; if (Math.hypot(x - from.x, y - from.y) > 230 || !free(x, y, 46) || !free(bx, by, 32)) continue; const b = add('burn', bx, by, p.zone); link(from, b); body('moon', p.zone > 3 ? ['I', 'C', 'S', 'I'][i % 4] : ['S', 'V', 'C'][i % 3], 1 + Math.floor(R() * 1.6), p.zone, x, y, b); break; } }
    M.rocks.forEach((n, z) => { for (let i = 0; i < n; i++) for (let t = 0; t < 400; t++) { const L = N.filter((q) => q.kind === 'ring' && q.zone === z), p = L[Math.floor(R() * L.length)], out = 56 + R() * 60, a = p.a + (R() - 0.5) * 150 / s.rings[z], at = (o, g) => [s.cx + (s.rings[z] + o) * Math.cos(g), s.cy + (s.rings[z] + o) * s.flat * Math.sin(g)], [x, y] = at(out, a), bx = (x + p.x) / 2, by = (y + p.y) / 2; if (!free(x, y, 46) || !free(bx, by, 28) || Math.hypot(x - p.x, y - p.y) < 58) continue; const b = add('burn', bx, by, z), K = KINDS[z]; link(p, b); body('rock', K[Math.floor(R() * K.length)], 1 + Math.floor(R() ** 1.6 * 4), z, x, y, b); break; } });
    const mates = s.bodies.filter((b) => b.type === 'rock' && b.zone > 1); for (let i = 0; i < M.kin; i++) for (let t = 0; t < 300; t++) { const m = mates[Math.floor(R() * mates.length)], home = N.find((n) => n.site && n.body === m.id), from = N[home.to[0]], a = R() * TAU, d = 56 + R() * 60, x = from.x + Math.cos(a) * d, y = from.y + Math.sin(a) * d; if (!free(x, y, 46)) continue; body('rock', m.kind, 1 + Math.floor(R() * 2), m.zone, x, y, from); break; }
    return swarm(s, D, seed);
  }
  /** The rest of the belt and the comets of the dark, after everything else, again so that older places keep their numbers. The belt's rocks come in families of up to three on one burn. */
  function swarm(s, D, seed) {
    const N = s.nodes, M = D.more_bodies, R = C.rng(C.fork(seed, 'swarm')), link = (a, b) => { a.to.push(b.id); b.to.push(a.id); }, free = (x, y, r) => x > 44 && y > 44 && x < s.w - 44 && y < s.h - 44 && N.every((n) => Math.hypot(n.x - x, n.y - y) >= r) && s.bodies.every((b) => Math.hypot(b.x - x, b.y - y) >= b.r + 20), add = (kind, x, y, zone, o = {}) => { const n = { id: N.length, kind, x: Math.round(x), y: Math.round(y), zone, to: [], ...o }; N.push(n); return n; };
    const grow_ = (type, z, most, names, K, wet, family) => { let made = 0; const L = N.filter((q) => q.kind === 'ring' && q.zone === z); for (let t = 0; t < 4000 && made < most && names.length; t++) { const p = L[Math.floor(R() * L.length)], out = (R() < 0.5 ? -1 : 1) * (44 + R() * 46), a = p.a + (R() - 0.5) * 260 / s.rings[z], bx = s.cx + (s.rings[z] + out) * Math.cos(a), by = s.cy + (s.rings[z] + out) * s.flat * Math.sin(a); if (!free(bx, by, 30) || Math.hypot(bx - p.x, by - p.y) > 150) continue; const spots = []; for (let i = 0; i < 40 && spots.length < Math.min(family, most - made); i++) { const v = R() * TAU, d = 46 + R() * 22, x = bx + Math.cos(v) * d, y = by + Math.sin(v) * d; if (free(x, y, 42) && spots.every((q) => Math.hypot(q[0] - x, q[1] - y) > 44)) spots.push([x, y]); } if (!spots.length) continue;
      const b = add('burn', bx, by, z), kind = K[Math.floor(R() * K.length)]; link(p, b); for (const [x, y] of spots) { const size = 1 + Math.floor(R() ** 1.8 * 3), o = { id: s.bodies.length, name: names.splice(Math.floor(R() * names.length), 1)[0], type, kind, x: Math.round(x), y: Math.round(y), r: 10 + size * 3, zone: z, small: true }; s.bodies.push(o); link(b, add('site', x, y, z, { body: o.id, site: { kind, size, water: Math.min(4, wet[kind] + (R() < 0.4 ? 1 : 0)) } })); made++; } } };
    grow_('rock', 3, M.belt, D.names_belt.slice(), ['S', 'C', 'M', 'S', 'C', 'V'], { S: 0, C: 2, M: 0, V: 0 }, 3); grow_('comet', 5, M.comets, D.names_comets.slice(), ['I'], { I: 3 }, 1); return s;
  }
  /** How easy a layout is to read: the least room between two places, less every body that a ring runs through. */
  function clearness(s) {
    let least = 99; for (const a of s.nodes) for (const b of s.nodes) if (a.id < b.id) least = Math.min(least, Math.hypot(a.x - b.x, a.y - b.y)); const on = new Set(); for (const b of s.bodies) for (const r of s.rings) for (let i = 0; i < 90; i++) if (Math.hypot(s.cx + r * Math.cos(i * TAU / 90) - b.x, s.cy + r * s.flat * Math.sin(i * TAU / 90) - b.y) < b.r + 4) on.add(b.id); return least - on.size * 7 - (s.nodes.filter((n) => n.site).length < 24 ? 60 : 0);
  }
  function grow(world, D, seed, salt) {
    const R = C.rng(C.fork(seed, 'system' + salt)), w = 2600, h = 1700, cx = w / 2, cy = h / 2, FLAT = 0.64, RING = [215, 385, 575, 775, 975, 1230], MANY = [5, 7, 9, 11, 12, 12], nodes = [], bodies = [], home = world.measured.orbit_au || 0.1;
    const at = (rho, a) => [cx + rho * Math.cos(a), cy + rho * FLAT * Math.sin(a)], add = (kind, x, y, zone, more = {}) => { const n = { id: nodes.length, kind, x: Math.round(x), y: Math.round(y), zone, to: [], ...more }; nodes.push(n); return n; }, link = (a, b, oneWay) => { a.to.push(b.id); if (!oneWay) b.to.push(a.id); };
    const clear = (L) => L.every(([x, y, r = 46], i) => x > 60 && y > 60 && x < w - 60 && y < h - 60 && nodes.every((n) => Math.hypot(n.x - x, n.y - y) >= (n.kind === 'site' ? Math.max(r, 62) : r)) && bodies.every((b) => Math.hypot(b.x - x, b.y - y) >= b.r + 18) && L.every(([u, v], j) => j === i || Math.hypot(u - x, v - y) >= 34));
    const rings = RING.map((rho, z) => { const off = R() * TAU, L = Array.from({ length: MANY[z] }, (_, i) => { const a = off + (i + (R() - 0.5) * 0.3) * TAU / MANY[z]; return add('ring', ...at(rho, a), z, { a, ...(z ? {} : { rad: 1 }) }); }); L.forEach((n, i) => link(n, L[(i + 1) % L.length])); return L; });
    const apart = (a, b) => Math.abs(((a - b) % TAU + TAU * 1.5) % TAU - Math.PI), busy = new Set();
    for (let z = 0; z < 5; z++) { const turn = R() * TAU, n = z < 2 ? 3 : 4; for (let i = 0; i < n; i++) { const a = turn + i * TAU / n, p = rings[z].filter((x) => !busy.has(x)).sort((x, y) => apart(x.a, a) - apart(y.a, a))[0], q = rings[z + 1].filter((x) => !busy.has(x)).sort((x, y) => apart(x.a, p.a) - apart(y.a, p.a))[0]; busy.add(p).add(q); const b = add('burn', (p.x + q.x) / 2, (p.y + q.y) / 2, z + 1); link(p, b); link(b, q); } }
    const names = D.names.slice(), called = () => names.splice(Math.floor(R() * names.length), 1)[0], site = (x, y, z, body, kind, size, water, land, more = {}) => add('site', x, y, z, { body: body.id, site: { kind, size, water, land }, ...more });
    /** Find room for a branch off a ring: `shape(place, side)` returns the points it needs, place(out, along) being a point in the band outside the ring. */
    function branch(z, shape, prefer) {
      for (let t = 0; t < 900; t++) { const p = rings[z][Math.floor(R() * rings[z].length)], side = R() < 0.5 ? -1 : 1, bend = 0.6 + R() * 0.7; if (prefer && t < 500 && !prefer(p)) continue; const place = (out, along) => at(RING[z] + out, p.a + side * bend * along / RING[z]), pts = shape(place, side); if (clear(pts)) { return { p, pts }; } } return null;
    }
    const chain = (from, L, z) => L.reduce((a, [kind, x, y, more]) => { const n = add(kind, x, y, z, more); link(a, n); return n; }, from);
    const rock = (z, kind, size, water, o = {}) => { const got = branch(z, (P) => [P(o.far ? 105 : 62, 46), P(o.far ? 190 : 118, 108)]); if (!got) return; const [b, s] = got.pts, body = { id: bodies.length, name: called(), type: o.type || 'rock', kind, x: s[0], y: s[1], r: 15 + size * 3, zone: z }; const last = chain(got.p, [['burn', b[0], b[1]]], z); const n = site(s[0], s[1], z, body, kind, size, water, 0); bodies.push(body); link(last, n); };
    const wide = (p) => Math.abs(Math.cos(p.a)) > 0.6, planet = (z, sites, o) => {
      const got = branch(z, (P) => { const c = P(105, 175); return [P(48, 48), P(80, 104), [c[0], c[1], 92]]; }, wide); if (!got) return; const [b, orb, c] = got.pts, body = { id: bodies.length, name: called(), type: o.type, kind: sites[0][0], x: c[0], y: c[1], r: 34 + o.size * 4, zone: z, air: !!o.air }, orbit = chain(got.p, [['burn', b[0], b[1]], ['orbit', orb[0], orb[1], { body: body.id }]], z), a0 = Math.atan2(orb[1] - c[1], orb[0] - c[0]);
      sites.forEach(([kind, size, water], i) => { const s = sites.length > 1 ? (i ? 1 : -1) * 1.75 : 1.6, r = body.r + 14, S = site(c[0] + Math.cos(a0 + s) * r, c[1] + Math.sin(a0 + s) * r, z, body, kind, size, water, o.land), l = add('land', c[0] + Math.cos(a0 + s * 0.6) * (body.r + 46), c[1] + Math.sin(a0 + s * 0.6) * (body.r + 46), z); link(orbit, l); link(l, S); if (o.air && !i) { const v = add('air', c[0] + Math.cos(a0 + s * 0.45) * (body.r + 6), c[1] + Math.sin(a0 + s * 0.45) * (body.r + 6), z); link(orbit, v, true); link(v, S, true); } }); bodies.push(body);
    };
    // Home: low orbit, high orbit, and a small moon to start with
    let low; { const got = branch(1, (P) => { const c = P(116, 190); return [P(46, 46), P(80, 104), [c[0], c[1], 96]]; }, (p) => Math.abs(Math.cos(p.a)) > 0.6), [b, hi, c] = got.pts, body = { id: 0, name: world.name, type: 'home', x: c[0], y: c[1], r: 44, zone: 1, home: true }; bodies.push(body); const high = chain(got.p, [['burn', b[0], b[1]], ['orbit', hi[0], hi[1], { body: 0, name: 'High orbit' }]], 1), a = Math.atan2(hi[1] - c[1], hi[0] - c[0]); low = add('low', c[0] + Math.cos(a + 0.9) * 62, c[1] + Math.sin(a + 0.9) * 62, 1, { body: 0, name: 'Low orbit' }); const m = add('burn', (hi[0] + low.x) / 2 + Math.cos(a + 0.5) * 14, (hi[1] + low.y) / 2 + Math.sin(a + 0.5) * 14, 1); link(high, m); link(m, low);
      const moon = { id: 1, name: called(), type: 'moon', kind: 'S', zone: 1, r: 18 }; let put = null; for (let i = 0; i < 80 && !put; i++) { const v = a - 0.3 - (i % 20) * 0.12, d = 74 + Math.floor(i / 20) * 14, q = [hi[0] + Math.cos(v) * d, hi[1] + Math.sin(v) * d]; if (nodes.every((n) => n === high || Math.hypot(n.x - q[0], n.y - q[1]) > 48) && Math.hypot(q[0] - c[0], q[1] - c[1]) > 72) put = q; } put = put || [hi[0], hi[1] - 80]; Object.assign(moon, { x: put[0], y: put[1] }); bodies.push(moon); const mb = add('burn', (hi[0] + put[0]) / 2, (hi[1] + put[1]) / 2, 1); link(high, mb); link(mb, site(put[0], put[1], 1, moon, 'S', 2, 1, 1)); }
    // The giant needs the widest part of its band, so it is placed early
    { const got = branch(4, (P) => { const c = P(132, 210); return [P(52, 70), [c[0], c[1], 118]]; }, (p) => Math.abs(Math.cos(p.a)) > 0.72); if (got) {
      const [b, c] = got.pts, body = { id: bodies.length, name: called(), type: 'giant', kind: 'G', x: c[0], y: c[1], r: 62, zone: 4, air: true }; bodies.push(body); const a = Math.atan2(b[1] - c[1], b[0] - c[0]), orbit = chain(got.p, [['burn', b[0], b[1]], ['orbit', c[0] + Math.cos(a + 0.35) * 84, c[1] + Math.sin(a + 0.35) * 84, { body: body.id }]], 4);
      const scoop = add('land', c[0] + Math.cos(a - 0.25) * 60, c[1] + Math.sin(a - 0.25) * 60, 4, { rad: 3 }); link(orbit, scoop); link(scoop, site(c[0] + Math.cos(a - 0.9) * 34, c[1] + Math.sin(a - 0.9) * 34, 4, body, 'G', 5, 2, 3)); let from = orbit;
      [['V', 3, 0, 2, 0.98], ['I', 3, 4, 1, 1.86], ['S', 2, 1, 0, 2.80], ['I', 2, 4, 0, 3.75]].forEach(([kind, size, water, rad, v]) => { const d = 148 + (rad ? 0 : 6), x = c[0] + Math.cos(a + v) * d, y = c[1] + Math.sin(a + v) * d, moon = { id: bodies.length, name: called(), type: 'moon', kind, x, y, r: 16 + size * 2, zone: 4 }, mid = add('burn', c[0] + Math.cos(a + v - 0.42) * 108, c[1] + Math.sin(a + v - 0.42) * 108, 4, rad ? { rad } : {}); link(from, mid); bodies.push(moon); link(mid, site(x, y, 4, moon, kind, size, water, 1)); from = kind === 'I' && size === 3 ? orbit : mid; if (kind === 'V') from = orbit; }); } }
    planet(0, [['M', 3, 0]], { type: 'hot', size: 2, land: 2 }); planet(2, [['V', 4, 1], ['S', 3, 2]], { type: 'dry', size: 4, land: 3, air: true });
    rock(1, 'C', 2, 2); rock(1, 'V', 2, 0); rock(0, 'V', 1, 0); rock(2, 'M', 1, 0); rock(2, 'S', 2, 1);
    for (const [kind, size, water] of [['M', 3, 0], ['C', 3, 3], ['V', 2, 0], ['S', 2, 1], ['C', 1, 2], ['M', 2, 1]]) rock(3, kind, size, water);
    rock(4, 'C', 2, 3); rock(4, 'I', 1, 4, { type: 'comet' }); rock(4, 'M', 2, 1); planet(3, [['I', 3, 4]], { type: 'ice', size: 1, land: 1 });
    return { w, h, cx, cy, flat: FLAT, nodes, bodies, rings: RING, low: low.id, zones: D.zones.map((z) => ({ ...z, au: z.orbits * home })), lit: C.starColor(world.measured.star_teff_k) };
  }

  // ---- Parts and flight
  /** What a ship is and can do: masses in tonnes, burns a turn, the burns its fuel is good for. `folk` are the pioneers aboard, as the bonuses they bring. */
  function shape(D, ship, folk = []) {
    const P = ship.parts.map((id) => D.parts.find((x) => x.id === id)), engine = P.filter((x) => x.slot === 'engine').sort((a, b) => b.exhaust_km_s - a.exhaust_km_s)[0] || null, sum = (k) => P.reduce((n, x) => n + (x[k] || 0), 0), more = (k) => folk.reduce((n, f) => n + (f[k] || 0), 0), dry = sum('mass_t') + (P.length ? more('mass_t') : 0), power = sum('power') + (sum('power') ? more('power') : 0), heat = sum('heat'), cools = sum('cools') + more('cool'), hot = Math.max(0, heat - cools), wants = engine ? engine.needs_power || 0 : 0, idle = wants > power ? `Needs power ${wants}, has ${power}` : engine && engine.burns + more('burns') <= hot ? 'Too hot to burn: needs a Radiator' : null;
    const count = (k) => P.filter((x) => x.explore === k).length, drill = Math.max(0, ...P.map((x) => x.drill || 0)), look = (k) => { const b = Math.max(0, ...P.filter((x) => x.explore === k).map((x) => x.survey)); return b ? b + more('survey') : 0; }, out = { dry, tank: sum('tank_t') + (sum('tank_t') ? more('tank_t') : 0), engine, power, wants, heat, cools, hot, idle, aim: more('aim'), settle: 1 + more('settle'), data: more('data'), station: P.filter((x) => x.station).length, burns: engine && !idle ? engine.burns + more('burns') - hot : 0, coast: D.coast_nodes + more('coast'), draws: Object.fromEntries(['probe', 'laser', 'buggy'].map((k) => [k, (P.filter((x) => x.explore === k).sort((a, b) => b.survey - a.survey)[0] || {}).draws || 0])), survey: look('buggy'), looks: { probe: look('probe'), laser: look('laser'), buggy: look('buggy') }, has: { probe: count('probe'), laser: count('laser'), buggy: count('buggy') + (count('buggy') ? more('board') : 0) }, crews: count('buggy'), module: P.some((x) => x.explore), drill: drill ? drill + sum('boost') + more('drill') : 0, shield: Math.max(0, ...P.map((x) => x.shield || 0)) + more('shield'), kits: P.filter((x) => x.works).length, colony: Math.max(0, ...P.map((x) => x.colony || 0)) };
    out.range = engine ? Math.floor(Math.log((dry + ship.fuel) / dry) * engine.exhaust_km_s / D.burn_km_s + 1e-9) : 0; return out;
  }
  /** Fuel one burn takes, in tonnes, from a ship that weighs `wet` now. */
  const burnFuel = (D, engine, wet) => wet * (1 - Math.exp(-D.burn_km_s / engine.exhaust_km_s));
  /** Fuel needed aboard to do `n` burns and arrive dry. */
  const fuelFor = (D, s, n) => (s.engine ? s.dry * (Math.exp(n * D.burn_km_s / s.engine.exhaust_km_s) - 1) : Infinity);
  /** Burns to land on a site, or to leave it, all in one turn. */
  const heave = (D, n) => (n.site ? D.landing.burns[C.clamp(n.site.size, 1, D.landing.burns.length) - 1] : 0);
  /** Why a ship cannot go to a node at all, or null. */
  function shut(D, sys, s, n) { if (!s.engine) return 'No thruster'; if (s.idle) return s.idle; if ((n.rad || 0) > s.shield) return `Radiation ${n.rad}: needs a stronger shield`; if (heave(D, n) > s.burns) return `Landing takes ${heave(D, n)} burns in one turn. This ship has ${s.burns}`; return null; }
  /** Whether a stop is a transfer point: a place on a ring where another line meets it. */
  const crossing = (N, n) => n.kind === 'ring' && n.to.some((t) => N[t].kind !== 'ring' && N[t].kind !== 'lagrange');
  /**
   * Whether going from -> at -> to turns onto another line. Following a ring through is straight on. At a Lagrange point, and on the lines to one, turning is free.
   * A ship that has not moved this turn (from null) may leave any way it likes: it had the time to swing round.
   */
  function turns(N, from, at, to) { if (from === null || from === undefined || N[at].kind !== 'ring') return false; const a = N[from].kind, b = N[to].kind; return a !== 'lagrange' && b !== 'lagrange' && !(a === 'ring' && b === 'ring' && from !== to); }
  /** Every way a ship can take from where it is, cheapest first, as the last state at each stop. Kept for ships in the same place and shape, since nothing else changes it. */
  function flights(D, sys, ship, s, left, quick) {
    const N = sys.nodes, came = ship.from ?? null, key = [ship.at, came, left.burns, left.coast, s.burns, s.coast, s.shield, quick ? 1 : 0].join(), kept = sys.flights || (sys.flights = new Map()); if (kept.has(key)) return kept.get(key);
    const W = quick ? { burn: 8, turn: 100, haz: 0 } : { burn: 60, turn: 14, haz: 90 }, heap = [], ends = new Map(), done = new Map(), less = (a, b) => a.c < b.c || (a.c === b.c && a.i < b.i); let count = 0;
    const push = (x) => { x.i = count++; let k = heap.length; heap.push(x); while (k) { const p = (k - 1) >> 1; if (!less(heap[k], heap[p])) break; [heap[k], heap[p]] = [heap[p], heap[k]]; k = p; } }, pop = () => { const x = heap[0], y = heap.pop(); if (heap.length) { heap[0] = y; for (let k = 0; ;) { let m = k; for (const q of [2 * k + 1, 2 * k + 2]) if (q < heap.length && less(heap[q], heap[m])) m = q; if (m === k) break; [heap[k], heap[m]] = [heap[m], heap[k]]; k = m; } } return x; };
    push({ c: 0, n: ship.at, from: came, burns: left.burns, coast: left.coast, turn: 1, fresh: came === null && left.burns >= s.burns && left.coast >= s.coast, up: null, use: 0 });
    while (heap.length) {
      const x = pop(), spot = x.n * 4096 + (x.from === null ? 4095 : x.from), old = done.get(spot) || []; if (old.some((y) => y.burns >= x.burns && y.coast >= x.coast && (y.fresh || !x.fresh))) continue; old.push(x); done.set(spot, old); if (!ends.has(x.n)) ends.set(x.n, x); const a = N[x.n]; if (a.site && x.up && x.n !== ship.at) continue;
      if (!x.fresh) push({ ...x, c: x.c + W.turn, burns: s.burns, coast: s.coast, turn: x.turn + 1, from: null, fresh: true, wait: x.from });
      for (const b of a.to) {
        const n = N[b]; if ((n.rad || 0) > s.shield || x.coast < 1 || (n.site && heave(D, n) > s.burns)) continue; const pay = turns(N, x.from, x.n, b) ? D.pivot_burns : 0, own = BURNS.has(n.kind) ? 1 : 0, use = own + pay + (a.kind === 'air' ? 0 : heave(D, n)) + heave(D, a); if (use > x.burns && !(x.fresh && use - own <= s.burns)) continue;
        const got = { turn: x.turn, burns: Math.max(0, x.burns - use), coast: x.coast - 1 }; push({ c: x.c + 0.1 + use * W.burn + (n.haz ? W.haz : 0), n: b, from: x.n, ...got, got, fresh: false, up: x, use, pay, pivot: pay ? 'burn' : x.fresh && x.wait !== undefined && turns(N, x.wait, x.n, b) ? 'wait' : null });
      }
    }
    if (kept.size > 60) kept.clear(); kept.set(key, ends); return ends;
  }
  /**
   * The way from node to node: { steps: [{ n, turn, burns, coast, fuel, pivot }], burns, turns, short } or { no: why }. Thrifty saves burns, quick saves turns.
   * `pivot` is how the ship turned onto this line at the stop before: burn, wait, or null when it went straight on or turned free.
   * `left` is what the ship still has this turn, `short` the fuel it lacks in tonnes, 0 when it can go.
   */
  function route(D, sys, ship, s, to, left, quick) {
    const N = sys.nodes, bar = shut(D, sys, s, N[to]); if (bar) return { no: bar }; if (ship.at === to) return { no: 'Already there' };
    let x = flights(D, sys, ship, s, left, quick).get(to); if (!x) return { no: 'No way there past the radiation' }; const L = []; for (; x.up; x = x.up) L.unshift(x);
    let wet = s.dry + ship.fuel, all = 0; const steps = L.map((y) => { all += y.use; for (let i = 0; i < y.use; i++) wet -= burnFuel(D, s.engine, wet); return { n: N[y.n], ...y.got, fuel: Math.max(0, wet - s.dry), pivot: y.pivot }; });
    return { steps, risk: 1 - steps.reduce((k, y) => k * (1 - risk(D, s, y.n)), 1), burns: all, turns: steps[steps.length - 1].turn, short: Math.max(0, fuelFor(D, s, all) - ship.fuel - 1e-6) };
  }
  /** The chance that a stop knocks a part off a ship that passes it. */
  const risk = (D, s, n) => { const h = n.haz && D.hazards[n.haz]; return h ? Math.max(h.least, h.chance - s.shield * h.less_shield) : 0; };
  /** The chance a scan of a quality finds { rich, water } on a site: a large site hides more, and a better tool misses less. */
  function chances(D, n, quality) { const P = D.prospect, p = Math.min(P.most, P.find[C.clamp(n.site.size, 1, P.find.length) - 1] + P.per_quality * (quality - 1)); return { rich: p, water: Math.min(P.most, p * P.wet[n.site.kind]) }; }
  /** What a scan of a quality finds: { rich, water }, 0 for nothing. The ground is fixed by the map's seed; a better scan only sees more of it. */
  function prospect(D, seed, n, quality) { const p = chances(D, n, quality), h = (k) => C.hash(seed, n.id, C.fork(9, 'rich'), k); return { rich: h(3) < p.rich ? C.clamp(1 + Math.floor(h(4) * n.site.size) + (quality > 3 ? 1 : 0), 1, 5) : 0, water: h(5) < p.water ? Math.max(1, n.site.water || 0) : 0 }; }

  // ---- What a people have out there, and the one place it changes
  const fresh = () => ({ data: 0, techs: [], goal: null, pad: [], stores: {}, ships: [], claims: {}, works: {}, stations: {}, colonies: {}, dry: {}, scans: {}, first: false });
  const drop = (L, id) => { const i = L.indexOf(id); if (i >= 0) L.splice(i, 1); return i >= 0; };
  /** Do one thing that lasts. The game and a replay both come through here. */
  const DO = {
    part: (s, id) => { s.pad.push(id); }, launch: (s, id, low) => { drop(s.pad, id); (s.stores[low] = s.stores[low] || []).push(id); s.first = true; }, ship: (s, id, name, at) => { s.ships.push({ id, name, at, parts: [], fuel: 0, goal: null, quick: false, burns: 0, coast: 0 }); },
    fit: (s, ship, id, on) => { const x = s.ships.find((o) => o.id === ship), st = s.stores[x.at] = s.stores[x.at] || []; if (on) { drop(st, id); x.parts.push(id); } else { drop(x.parts, id); st.push(id); } }, lost: (s, ship) => { s.ships = s.ships.filter((o) => o.id !== ship); }, scrap: (s, ship) => { const x = s.ships.find((o) => o.id === ship); (s.stores[x.at] = s.stores[x.at] || []).push(...x.parts); s.ships = s.ships.filter((o) => o !== x); },
    fuel: (s, ship, t) => { s.ships.find((o) => o.id === ship).fuel = t; }, fly: (s, ship, at, t) => { Object.assign(s.ships.find((o) => o.id === ship), { at, fuel: t }); }, claim: (s, n, rich) => { s.claims[n] = rich; delete s.dry[n]; }, dry: (s, n, survey) => { s.dry[n] = survey; }, scan: (s, n, q, rich, water) => { (s.scans = s.scans || {})[n] = { q, rich, water }; },
    works: (s, n, ship, kit) => { drop(s.ships.find((o) => o.id === ship).parts, kit); s.works[n] = { make: null, stock: 0 }; }, colony: (s, n, ship, kit, size) => { drop(s.ships.find((o) => o.id === ship).parts, kit); s.colonies[n] = size; }, spent: (s, ship, part) => { drop(s.ships.find((o) => o.id === ship).parts, part); }, wreck: (s, n) => { delete s.works[n]; }, gone: (s, n) => { for (const k of ['claims', 'works', 'stores', 'stations']) if (s[k]) delete s[k][n]; }, station: (s, n, ship, kit) => { drop(s.ships.find((o) => o.id === ship).parts, kit); (s.stations = s.stations || {})[n] = 0; }, people: (s, n, ship, kit, size) => { drop(s.ships.find((o) => o.id === ship).parts, kit); s.stations[n] += size; },
    won: (s, n, rich, works, store) => { s.claims[n] = rich; delete s.dry[n]; if (works) s.works[n] = { make: null, stock: 0 }; if (store.length) s.stores[n] = store.slice(); }, aboard: (s, ship, part) => { s.ships.find((o) => o.id === ship).parts.push(part); }, prize: (s, id, name, at, parts, fuel) => { s.ships.push({ id, name, at, parts: parts.slice(), fuel, goal: null, quick: false, burns: 0, coast: 0 }); },
    made: (s, n, id) => { (s.stores[n] = s.stores[n] || []).push(id); }, field: (s, id) => { s.techs.push(id); },
  };
  const put = (p, [what, ...a]) => { p.space = p.space || fresh(); DO[what](p.space, ...a); };

  /** The rest needs the game: `H` holds its helpers. */
  function join(H) {
    const data = (g) => g.data.space, sys = (g) => { if (!g.system) Object.defineProperty(g, 'system', { value: system(g.w, data(g), g.w.setting.seed), enumerable: false, configurable: true, writable: true }); return g.system; };
    const of = (g, id) => { const p = g.players[id], s = p.space || (p.space = fresh()); if (!s.stations) s.stations = {}; return s; }, partOf = (g, id) => data(g).parts.find((x) => x.id === id), techs = (g) => g.data.space_techs.techs, techOf = (g, id) => techs(g).find((t) => t.id === id);
    /** Log it, then do it. */
    const did = (g, id, ...a) => { of(g, id); H.act(g, 'sky', id, ...a); put(g.players[id], a); };
    const perk = (g, id) => C.gains(techs(g), new Set(of(g, id).techs)), folkOn = (g, id, t, at) => H.folkAt(g, id, t, at), shipOf = (g, id, n) => of(g, id).ships.find((x) => x.id === n), stats = (g, id, ship) => shape(data(g), ship, [...folkOn(g, id, 'ship', ship.id).map((k) => k.ship || {}), ...(ship.parts.includes('crew') ? [data(g).crews[g.players[id].faction] || {}] : [])]);
    /** Who keeps a station at a point, or null. */
    const keeper = (g, n) => { const p = g.players.find((q) => q.space && q.space.stations && n in q.space.stations); return p ? p.id : null; };
    const holder = (g, n) => { const p = g.players.find((q) => q.space && n in q.space.claims); return p ? p.id : null; };
    /** The kinds of ground a people hold: { claims: { C: 2 }, works: { C: 1 } }. */
    function held(g, id) { const s = of(g, id), N = sys(g).nodes, tally = (L) => { const o = {}; for (const n of Object.keys(L)) { const k = N[n].site.kind; o[k] = (o[k] || 0) + 1; } return o; }; return { claims: tally(s.claims), works: tally(s.works) }; }

    // ---- The second tree
    const fieldCost = (g, t) => g.data.space_techs.cost_by_era[t.era - 1];
    /** What a tech still asks for on the ground: [{ kind, need, have, works }], only what is missing. */
    const lacks = (g, id, t) => { const h = held(g, id); return ['claims', 'works'].flatMap((w) => Object.entries(t[w] || {}).filter(([k, n]) => (h[w][k] || 0) < n).map(([k, n]) => ({ kind: k, need: n, have: h[w][k] || 0, works: w === 'works' }))); };
    const line = (g, id) => { const s = of(g, id); return s.goal ? C.techPath(techs(g), s.goal, new Set(s.techs)) : []; };
    function seek(g, id, t) { const s = of(g, id); if (s.goal === t) return; s.goal = t; if (t) H.act(g, 'aim', id, t); learn(g, id); }
    /** Spend field data on the way to the goal: the first tech in line whose ground is held. */
    function learn(g, id) { const s = of(g, id); for (;;) { const t = line(g, id).map((x) => techOf(g, x)).find((x) => x.needs.every((n) => s.techs.includes(n)) && !lacks(g, id, x).length); if (!t || s.data < fieldCost(g, t)) break; s.data -= fieldCost(g, t); did(g, id, 'field', t.id); H.say(g, id, `Learned ${t.name}`, null, 'tech'); } if (s.goal && s.techs.includes(s.goal)) s.goal = null; }

    // ---- From the ground to low orbit
    const knows = (g, id, part) => !part.tech || of(g, id).techs.includes(part.tech), pads = (g, id) => H.citiesOf(g, id).reduce((n, c) => n + c.districts.filter((o) => o.id === 'pad').length, 0);
    const groundParts = (g, id) => data(g).parts.filter((x) => !x.made && knows(g, id, x)), partCost = (g, part) => Math.round(part.cost * g.data.game.pace.cost);
    /** Energy to lift tonnes to low orbit: this planet's gravity, less what is known. */
    const liftCost = (g, id, t) => Math.max(1, Math.ceil(t * data(g).launch_energy_per_t_g * g.world.gravity_g * Math.max(0.1, (1 + H.perks(g, id).launch) * (1 + ((H.faction(g, id).rules || {}).launch || 0)) * (1 + perk(g, id).launch))));
    /** Throw a finished part into low orbit. Returns why not, or null. */
    function launch(g, id, part) { const s = of(g, id), p = g.players[id], n = liftCost(g, id, partOf(g, part).mass_t); if (!s.pad.includes(part)) return 'Not on the pad'; if (!pads(g, id)) return 'Needs a Launch yard'; if (p.energy < n) return `Needs ${n} energy`; const first = !s.first; p.energy -= n; did(g, id, 'launch', part, sys(g).low); s.data += data(g).data.launch; if (first) H.wish(g, id, 'launch'); return null; }
    const shipLimit = (g, id) => data(g).ships + perk(g, id).ships + ((H.faction(g, id).rules || {}).ships || 0);
    /** Lay down a ship where parts are stored: low orbit, or any works. */
    function assemble(g, id, at = sys(g).low) { const s = of(g, id); if (s.ships.length >= shipLimit(g, id)) return null; const n = g.next++, words = ['Patience', 'Long Way', 'Second Dawn', 'Plain Speech', 'Good Neighbor', 'Small Hours', 'Steady Hand', 'Open Door', 'Far Shore', 'First Light', 'Even Keel', 'Quiet Resolve']; did(g, id, 'ship', n, words[Math.floor(C.hash(n, id, 5, g.setup.seed) * words.length)], at); return shipOf(g, id, n); }
    const docked = (g, id, ship) => ship.at === sys(g).low || ship.at in of(g, id).works || ship.at in of(g, id).stations;
    /** Put a part from the store here onto a ship, or take one off. Fuel over what the tanks hold is lost. */
    function fit(g, id, ship, part, on) { const s = of(g, id), L = on ? s.stores[ship.at] || [] : ship.parts; if (!L.includes(part) || (!docked(g, id, ship) && on)) return false; const old = on && partOf(g, part).slot === 'engine' && ship.parts.find((x) => partOf(g, x).slot === 'engine'); did(g, id, 'fit', ship.id, part, on ? 1 : 0); if (old) did(g, id, 'fit', ship.id, old, 0); const cap = stats(g, id, ship).tank; if (ship.fuel > cap) did(g, id, 'fuel', ship.id, cap); rest(g, id, ship); if (!ship.parts.length) did(g, id, 'scrap', ship.id); return true; }
    /** Energy for a tonne of fuel where a ship is, or null where none is sold: from the planet in low orbit, and at a station of ours for more. */
    const fuelPrice = (g, id, ship) => { const k = ship.at === sys(g).low ? 1 : ship.at in of(g, id).stations ? data(g).station.fuel_price : 0; return k && pads(g, id) ? k * liftCost(g, id, 100) / 100 : null; };
    /** Lift fuel from the planet into a ship in low orbit, as much as the energy buys up to `t` tonnes. */
    function fill(g, id, ship, t = Infinity) { const p = g.players[id], s = stats(g, id, ship), each = fuelPrice(g, id, ship), n = Math.floor(Math.min(t, s.tank - ship.fuel, p.energy / each)); if (!each || n < 1) return 0; p.energy -= Math.ceil(n * each); did(g, id, 'fuel', ship.id, ship.fuel + n); return n; }
    /** Leave a ship where it is, with everything on it. */
    const abandon = (g, id, ship) => did(g, id, 'lost', ship.id);
    /** Give a ship a fresh turn's burns and coasting. */
    const rest = (g, id, ship) => { const s = stats(g, id, ship); ship.burns = s.burns; ship.coast = s.coast; ship.from = null; };

    // ---- Flying
    const way = (g, id, ship, to) => route(data(g), sys(g), ship, stats(g, id, ship), to, { burns: ship.burns, coast: ship.coast }, ship.quick);
    /** Plan a flight, or null to drop the plan. */
    function send(g, id, ship, to) { ship.goal = to; H.act(g, 'course', id, ship.id, to === null ? -1 : to); }
    /** Fly as much of the plan as this turn allows. Returns the nodes passed. */
    function fly(g, id, ship) {
      if (ship.goal === null) return []; const r = way(g, id, ship, ship.goal); if (r.no || r.short > 0) { H.say(g, id, `${ship.name}: ${r.no || `needs ${Math.ceil(r.short)} t more fuel`}`, null, 'bad'); ship.goal = null; return []; }
      const now = r.steps.filter((x) => x.turn === 1); if (!now.length) return []; const t0 = stats(g, id, ship); let hurt = false; for (let i = 0; i < now.length && !hurt; i++) { const p = risk(data(g), t0, now[i].n); if (p) { g.fights++; if (luck(g, id, 3) < p) { hurt = true; now.length = i + 1; } } } const end = now[now.length - 1]; ship.from = now.length > 1 ? now[now.length - 2].n.id : ship.at; did(g, id, 'fly', ship.id, end.n.id, Math.round(end.fuel * 100) / 100); ship.burns = end.burns; ship.coast = end.coast; reach(g, id, ship.at); if (ship.at === ship.goal) { ship.goal = null; H.say(g, id, `${ship.name} is at ${nameOf(g, ship.at)}`, null, 'built'); } if (hurt) H.say(g, id, `Debris struck ${ship.name}: lost ${smash(g, id, ship, 1).join(' and ').toLowerCase()}`, null, 'bad'); return now.map((x) => x.n.id);
    }
    const nameOf = (g, n) => { const S = sys(g), x = S.nodes[n], b = x.body !== undefined && S.bodies[x.body]; if (x.name) return x.name; if (x.haz) return data(g).hazards[x.haz].name; if (x.site) { const same = S.nodes.filter((y) => y.site && y.body === x.body); return b.name + (same.length > 1 ? (same[0] === x ? ' north' : ' south') : ''); } return b ? `Orbit of ${b.name}` : S.zones[x.zone].name; };

    // ---- At a site
    /** What a people know of a site, or null: { q, rich, water }. A claim from before scans were kept counts as fully known. */
    const scanOf = (g, id, n) => { const s = g.players[id].space; if (!s) return null; return (s.scans && s.scans[n]) || (n in s.claims ? { q: 9, rich: s.claims[n], water: sys(g).nodes[n].site.water } : null); }, waterAt = (g, id, n) => { const k = scanOf(g, id, n); return k && k.water; };
    /** The quality of the best scan a ship can make with a tool, its people and what is known counted in. */
    const quality = (g, id, ship, tool) => { const q = stats(g, id, ship).looks[tool]; return q ? q + perk(g, id).survey : 0; };
    /** The fewest water drops a site must show for a ship's tool to work there. Better people make up for a dry site. */
    function needsWater(g, id, ship, tool) { const L = ship.parts.map((x) => partOf(g, x)).filter((x) => x.explore === tool); if (!L.length) return 9; const best = L.sort((a, b) => b.survey - a.survey)[0]; return Math.max(0, best.needs_water - (quality(g, id, ship, tool) - best.survey)); }
    /** The chance the next scan finds something new here: { rich, water }, after what earlier scans ruled out. */
    function hopes(g, id, ship, tool, n) { const x = sys(g).nodes[n], k = scanOf(g, id, n), now = chances(data(g), x, quality(g, id, ship, tool)), was = k ? chances(data(g), x, k.q) : { rich: 0, water: 0 }, f = (y) => (k && k[y] ? 1 : Math.max(0, (now[y] - was[y]) / (1 - was[y]))); return { rich: f('rich'), water: f('water') }; }
    /** The tool of a ship that sees most of a site from where it is, or null. */
    const bestTool = (g, id, ship, n) => TOOLS.filter((t) => !blind(g, id, ship, t, n)).sort((a, b) => quality(g, id, ship, b) - quality(g, id, ship, a) || (a === 'probe') - (b === 'probe'))[0] || null;
    /** The hexes of other bodies a people can make out: { seen, known }. A scan shows the ground round its landing place, farther the better it was; nothing else does. */
    function sights(g, id) {
      const s = g.players[id].space, seen = new Set(), known = new Set(); if (!s) return { seen, known }; const P = data(g).prospect.sees_hexes, live = new Set([...s.ships.map((x) => x.at), ...Object.keys(s.claims).map(Number)]);
      for (const n of new Set([...live, ...Object.keys(s.scans || {}).map(Number)])) { const m = ground(g, n); if (!m || !g.grounds.includes(m.body)) continue; const pad = m.tiles.get(m.pads[n]), k = scanOf(g, id, n), far = k ? P[C.clamp(k.q, 1, P.length) - 1] : 2; for (const t of m.list) if (C.distance(t, pad) <= far) { known.add(t.k); if (live.has(n)) seen.add(t.k); } } return { seen, known };
    }
    const NONE = 'Needs a Probe, Survey laser or Buggy aboard';
    /** What a ship can do where it stands: { survey, dig, works, colony }, each null when it can, or the reason it cannot. */
    function able(g, id, ship) {
      const n = sys(g).nodes[ship.at], s = of(g, id), t = stats(g, id, ship), who = n.site ? holder(g, n.id) : null, mine = who === id, none = 'Land on a site first';
      return { station: n.kind !== 'lagrange' ? 'Only at a Lagrange point' : keeper(g, n.id) !== null ? 'A station is here already' : !t.station ? 'Needs a Station frame' : null, people: !(n.id in s.stations) ? 'Only at a station of yours' : !t.colony ? 'Needs a Crew module' : null, survey: !n.site ? none : mine ? 'Already yours' : bestTool(g, id, ship, n.id) ? null : blind(g, id, ship, 'buggy', n.id), dig: !n.site ? none : ship.fuel >= t.tank - 0.01 ? 'Tanks are full' : n.id in s.works ? null : !t.module ? NONE : waterAt(g, id, n.id) === null ? 'Scan it first' : !waterAt(g, id, n.id) ? 'No water found here' : null, works: !n.site ? none : !mine ? 'Claim it first' : n.id in s.works ? 'Already a works' : !t.kits ? 'Needs a Refinery' : !t.module ? NONE : null, colony: !n.site ? none : !ground(g, n.id) ? 'No ground to build on' : !t.colony ? 'Needs a Crew module' : !t.module ? NONE : !rooms(g, id, n.id).length ? 'No room on the ground you know. Scan it better' : null, buggy: !n.site ? none : !ground(g, n.id) ? 'No ground to drive on' : !t.has.buggy ? 'Needs a Buggy' : !shores(g, id, n.id).length ? 'No room on the ground you know. Scan it better' : null };
    }
    // ---- The grounds of the system: maps where cities stand and Buggies drive
    /** The map of the body a site is on, or null when there is none to stand on. */
    const ground = (g, n) => { const x = sys(g).nodes[n]; return x && x.site ? H.groundOf(g, x.body) : null; };
    /** The hex a site's works stands on. */
    const padOf = (g, n) => { const m = ground(g, n); return m && g.map.tiles.get(m.pads[n]); };
    /** The maps a people watch now: where their ships stand, and where they hold a claim. */
    const watched = (g, id) => { const s = g.players[id].space; return !s ? [] : [...new Set([...s.ships.map((x) => x.at), ...Object.keys(s.claims).map(Number)].map((n) => ground(g, n)).filter((m) => m && g.grounds.includes(m.body)))]; };
    /** Come to a site for the first time: its ground is charted and seen. */
    function reach(g, id, n) { const x = sys(g).nodes[n]; if (x.site && H.chart(g, id, x.body)) H.look(g, id); }
    /** The cities a people have off the planet, on one body when `n` is a site of it. */
    const towns = (g, id, n) => { const on = n === undefined ? null : H.markOf(sys(g).nodes[n].body); return H.citiesOf(g, id).filter((c) => { const t = H.tile(g, c); return t.on && (!on || t.on === on); }); };
    /** Where a people may lay a city on the body of a site. */
    const rooms = (g, id, n) => ground(g, n).list.filter((t) => g.players[id].known.has(t.k) && !t.liquid && t.kind !== 'ice' && !Object.values(ground(g, n).pads).includes(t.k) && !H.foundRefusal(g, id, t) && !g.units.some((u) => u.k === t.k && u.owner !== id));
    /** Where a Buggy may come down: open ground away from enemies. */
    const shores = (g, id, n) => { const m = ground(g, n), foe = [...g.units, ...g.cities].filter((u) => u.owner !== id && H.tile(g, u).on === m.on).map((u) => H.tile(g, u)); return m.list.filter((t) => g.players[id].known.has(t.k) && H.canStand(g, id, 'wheel', t) && !t.liquid && !g.units.some((u) => u.k === t.k) && !foe.some((f) => C.distance(f, t) < 2) && !(m.pads[n] === t.k && holder(g, n) !== null && holder(g, n) !== id)); };
    /** Lay the foundation of a city from the ship's crew module. Returns the city, or null. */
    function settle(g, id, ship, k) {
      if (able(g, id, ship).colony) return null; reach(g, id, ship.at); const t = g.map.tiles.get(k), n = ship.at; if (!rooms(g, id, n).includes(t)) return null; const best = ship.parts.map((x) => partOf(g, x)).filter((x) => x.colony).sort((a, b) => b.colony - a.colony)[0], b = sys(g).bodies[sys(g).nodes[n].body], used = new Set(g.cities.map((c) => c.name)), name = [b.name, `New ${b.name}`, `${b.name} Deep`, `${b.name} Rise`, `${b.name} Gate`].find((x) => !used.has(x)) || `${b.name} ${g.next}`;
      did(g, id, 'spent', ship.id, best.id); const c = H.raise(g, id, name, t, 0, false, Math.round(g.data.game.start.pop * best.colony * stats(g, id, ship).settle)); H.look(g, id); H.say(g, id, `${name} is founded`, c.k, 'city'); if (!ship.parts.length) did(g, id, 'lost', ship.id); return c;
    }
    /** Drive a Buggy off the ship. It has no moves left until next turn. Returns the unit, or null. */
    function land(g, id, ship, k) { if (able(g, id, ship).buggy || !shores(g, id, ship.at).some((t) => t.k === k)) return null; reach(g, id, ship.at); const lab = ship.parts.map((x) => partOf(g, x)).find((x) => x.explore === 'buggy').id === 'lab_rover'; spend(g, id, ship, 'buggy'); const u = H.spawn(g, id, data(g).crew.id, g.map.tiles.get(k)); u.left = 0; if (lab) u.lab = 1; H.look(g, id); return u; }
    /** The ship a Buggy on the ground can drive back onto, or null. */
    const rideFor = (g, u) => { const on = H.tile(g, u).on; return !on || u.kind !== data(g).crew.id ? null : of(g, u.owner).ships.find((x) => { const m = ground(g, x.at); return m && m.on === on; }) || null; };
    function lift(g, u) { const x = rideFor(g, u); if (!x || u.fought || u.left <= 0) return false; H.act(g, 'lose', u.owner, u.id); g.units.splice(g.units.indexOf(u), 1); did(g, u.owner, 'aboard', x.id, u.lab ? 'lab_rover' : 'rover'); H.look(g, u.owner); return true; }
    /** An armed unit on the hex of an enemy's works takes the claim, the works and what is stored there. */
    function seize(g, u) {
      const t = H.tile(g, u), n = Object.entries(H.groundOf(g, +t.on.slice(1, -1)).pads).filter(([, k]) => k === t.k).map(([x]) => +x)[0]; if (n === undefined) return false; const foe = holder(g, n), id = u.owner; if (foe === null || foe === id || !H.atWar(g, id, foe)) return false;
      const s = of(g, foe), rich = s.claims[n], works = n in s.works ? 1 : 0, store = (s.stores[n] || []).slice(); g.fights++; did(g, foe, 'gone', n); did(g, id, 'won', n, rich, works, store); H.say(g, id, `You took ${nameOf(g, n)}`, t.k, 'built'); H.say(g, foe, `${H.faction(g, id).name} took ${nameOf(g, n)}`, t.k, 'bad'); learn(g, id); return true;
    }

    /** How many rails apart two points are, never through a site on the way. */
    function rails(g, a, b) { const N = sys(g).nodes, seen = new Map([[a, 0]]), L = [a]; for (let i = 0; i < L.length; i++) { const c = L[i]; if (c === b) return seen.get(c); if (N[c].site && c !== a) continue; for (const n of N[c].to) if (!seen.has(n)) { seen.set(n, seen.get(c) + 1); L.push(n); } for (const n of N) if (n.to.includes(c) && !seen.has(n.id)) { seen.set(n.id, seen.get(c) + 1); L.push(n.id); } } return Infinity; }
    const airy = (g, n) => { const x = sys(g).nodes[n]; return !!x.site && !!sys(g).bodies[x.body].air; };
    /** Why a tool on a ship does not reach a point, or null: what surveys and shots have in common. */
    function far(g, id, ship, tool, n) { const t = stats(g, id, ship); if (!t.has[tool]) return `Needs a ${{ probe: 'Probe', laser: 'Survey laser', buggy: 'Buggy' }[tool]}`; if (t.draws[tool] > t.power) return `Its laser needs power ${t.draws[tool]}, the ship makes ${t.power}`; if (tool === 'laser' && ship.shot === g.turn) return 'The laser is done for this turn'; if (tool === 'laser' && airy(g, n) && ship.at !== n) return 'A laser does not pass through air'; return rails(g, ship.at, n) > data(g).arms[tool].reach ? (tool === 'buggy' ? 'Land there first' : `Out of reach: ${data(g).arms[tool].reach} rails at most`) : null; }
    /** Why a tool on a ship cannot survey a site, or null. */
    function blind(g, id, ship, tool, n) {
      const x = sys(g).nodes[n], who = x.site ? holder(g, n) : null; if (!x.site) return 'Nothing to scan'; if (who !== null && who !== id) return 'Another people hold it'; const k = scanOf(g, id, n), t = stats(g, id, ship); if (!t.has[tool]) return far(g, id, ship, tool, n);
      const part = ship.parts.map((y) => partOf(g, y)).filter((y) => y.explore === tool).sort((a, b) => b.survey - a.survey)[0]; if (part.least_size > x.site.size) return 'Too small to drive on. Use a Probe or a laser'; if (tool === 'buggy' && !ground(g, n)) return 'No ground to drive on'; const dry = needsWater(g, id, ship, tool); if (dry > (x.site.water || 0)) return `Works on ${dry} water drop${dry > 1 ? 's' : ''} or more. This site shows ${x.site.water || 'none'}`; return far(g, id, ship, tool, n) || (k && k.q >= quality(g, id, ship, tool) ? (who === id ? 'Already yours, and well known' : 'It would see nothing new') : null);
    }
    /** Scan a site with a tool, and claim it if there is something worth having. Returns what was found, { rich, water }, or null when it cannot. The draw is the map's own, so nobody can take it back and look again. */
    function survey(g, id, ship, tool = 'buggy', at = ship.at) {
      if (blind(g, id, ship, tool, at)) return null; const s = of(g, id), q = quality(g, id, ship, tool), n = sys(g).nodes[at], old = scanOf(g, id, at), f = prospect(data(g), g.setup.seed, n, q), out = { rich: Math.max(f.rich, old ? old.rich : 0), water: Math.max(f.water, old ? old.water : 0) }, name = nameOf(g, at), had = at in s.claims; g.finds = (g.finds || 0) + 1; if (tool === 'probe') spend(g, id, ship, 'probe'); else if (tool === 'laser') ship.shot = g.turn; else ship.burns = 0;
      did(g, id, 'scan', at, q, out.rich, out.water); const wet = out.water ? `, water ${out.water}` : ', no water found'; if (out.rich) { did(g, id, 'claim', at, out.rich); H.chart(g, id, n.body); if (!had) { s.data += data(g).data.find; H.wish(g, id, 'claim'); } H.say(g, id, `${name} ${had ? 'is better known' : 'is yours'}: ${data(g).kinds[n.site.kind].name.toLowerCase()}, richness ${out.rich}${wet}`, null, 'built'); } else { did(g, id, 'dry', at, q); H.chart(g, id, n.body); s.data += data(g).data.find / 2; H.say(g, id, `Nothing to mine found on ${name}${wet}`, null, 'bad'); } H.look(g, id); return out;
    }
    /** Take one tool of a kind off a ship for good. A ship with nothing left is gone. */
    function spend(g, id, ship, tool) { const part = ship.parts.find((x) => partOf(g, x).explore === tool); did(g, id, 'spent', ship.id, part); if (!ship.parts.length) did(g, id, 'lost', ship.id); else trim(g, id, ship); }
    /** Fuel over what is left of the tanks is lost with them. */
    const trim = (g, id, ship) => { const cap = stats(g, id, ship).tank; if (ship.fuel > cap) did(g, id, 'fuel', ship.id, cap); };

    // ---- Fighting: the three exploration tools, used on people at war
    /** What an enemy has at a point: [{ foe, ship }] for each ship, and { foe, site: true } for ground they hold. */
    function foes(g, id, n) { const L = []; for (const p of g.players) { if (p.id === id || !p.space) continue; for (const x of p.space.ships) if (x.at === n && x.parts.length) L.push({ foe: p.id, ship: x }); if (n in p.space.claims || n in (p.space.stations || {})) L.push({ foe: p.id, site: true, n }); } return L; }
    /** Why a ship cannot use a tool on a target, or null. */
    function safe(g, id, ship, at, tool) { const n = at.site ? at.n : at.ship.at; if (!H.atWar(g, id, at.foe)) return 'You are at peace'; if (ship.shot === g.turn) return 'It has fought this turn'; if (n === sys(g).low && at.ship && tool === 'buggy') return 'Ships cannot be boarded in low orbit'; if (at.site && tool === 'buggy') return sys(g).nodes[n].kind === 'lagrange' ? 'A crew cannot take a station' : ground(g, n) ? 'Land it, then drive onto the works' : 'No ground to drive on'; if (at.site && !(n in of(g, at.foe).works) && ground(g, n)) return 'Only a claim stands there. A Buggy can take it'; return far(g, id, ship, tool, n); }
    /** The chance that a tool does what it is for, 0 to 1. The page shows this number and the shot uses it. */
    function odds(g, id, ship, at, tool) {
      const A = data(g).arms, a = A[tool], least = A.least; if (tool === 'buggy') { const mine = stats(g, id, ship).has.buggy, d = stats(g, at.foe, at.ship).has.buggy + a.ship_guard; return Math.min(0.95, mine / (mine + d) + stats(g, id, ship).aim); }
      if (at.site) { const guns = of(g, at.foe).ships.filter((x) => x.at === at.n).reduce((k, x) => k + stats(g, at.foe, x).has.laser, 0); return Math.max(least, a.site + stats(g, id, ship).aim - guns * a.less_laser); } const t = stats(g, at.foe, at.ship); return Math.max(least, a.hit + stats(g, id, ship).aim - t.has.laser * a.less_laser - t.shield * a.less_shield);
    }
    const TOOLS = ['probe', 'laser', 'buggy'], luck = (g, id, k) => C.hash(g.setup.seed, g.fights, id * 31 + k, C.fork(g.turn, 'space fight'));
    /** Knock parts off a ship, drawn from the game's seed. Returns their names. */
    function smash(g, id, ship, n) { const L = []; for (let i = 0; i < n && ship.parts.length; i++) { const part = ship.parts[Math.floor(luck(g, id, 10 + i) * ship.parts.length)]; L.push(partOf(g, part).name); did(g, id, 'spent', ship.id, part); } if (!ship.parts.length) did(g, id, 'lost', ship.id); else { trim(g, id, ship); ship.goal = null; const s = stats(g, id, ship); ship.burns = Math.min(ship.burns, s.burns); } return L; }
    /**
     * Use a tool as a weapon. Returns { hit, tool, from, to, lost, won, back }: `lost` are the parts knocked off, `won` is 'ship' when a crew took it, `back` the
     * same for the shot a laser on the target fires back. Null when it cannot be done.
     */
    function strike(g, id, ship, at, tool) {
      if (safe(g, id, ship, at, tool)) return null; const n = at.site ? at.n : at.ship.at, p = odds(g, id, ship, at, tool), foe = at.foe, whose = at.site ? nameOf(g, n) : at.ship.name; g.fights++; ship.shot = g.turn; const out = { tool, from: ship.at, to: n, id, foe, hit: luck(g, id, 1) < p, lost: [], won: null, back: null }, theirs = of(g, foe), us = (who) => H.faction(g, who).name; if (tool === 'probe') spend(g, id, ship, 'probe');
      if (tool === 'buggy') {
        if (!out.hit) spend(g, id, ship, 'buggy');
        else { out.won = 'ship'; const x = at.ship; did(g, foe, 'lost', x.id); did(g, id, 'prize', x.id, x.name, x.at, x.parts.slice(), x.fuel); }
      } else if (out.hit && at.site) { did(g, foe, ground(g, n) ? 'wreck' : 'gone', n); out.lost = [sys(g).nodes[n].kind === 'lagrange' ? 'the station' : 'the works']; }
      else if (out.hit) out.lost = smash(g, foe, at.ship, data(g).arms[tool].parts);
      const said = !out.hit ? (tool === 'buggy' ? 'the crew was thrown back' : 'it missed') : out.won ? 'the ship was taken' : `destroyed ${out.lost.join(' and ').toLowerCase()}`, how = { probe: 'A probe', laser: 'A laser', buggy: 'A crew' }[tool]; H.say(g, id, `${how} at ${whose}: ${said}`, null, out.hit ? 'built' : 'bad'); H.say(g, foe, `${us(id)} struck ${whose} with ${how.toLowerCase()}: ${said}`, null, out.hit ? 'bad' : 'built');
      const x = at.ship && theirs.ships.find((y) => y.id === at.ship.id); if (tool !== 'buggy' && x && of(g, id).ships.includes(ship) && stats(g, foe, x).has.laser && rails(g, n, ship.at) <= data(g).arms.laser.reach && !(airy(g, ship.at) && n !== ship.at)) { const q = odds(g, foe, x, { foe: id, ship }, 'laser'), hit = luck(g, foe, 2) < q; out.back = { hit, lost: hit ? smash(g, id, ship, data(g).arms.laser.parts) : [] }; H.say(g, id, `${x.name} fired back: ${hit ? `lost ${out.back.lost.join(' and ').toLowerCase()}` : 'it missed'}`, null, hit ? 'bad' : 'built'); }
      return out;
    }

    /** Tonnes of fuel a ship makes here in a turn. */
    const digs = (g, id, ship) => { const n = sys(g).nodes[ship.at], s = of(g, id); return !n.site ? 0 : Math.max(n.id in s.works ? data(g).works_fuel_t : 0, stats(g, id, ship).drill * (waterAt(g, id, n.id) || 0) * data(g).drill_t_per_water); };
    function dig(g, id, ship) { if (able(g, id, ship).dig || ship.dug === g.turn) return 0; const t = Math.min(digs(g, id, ship), stats(g, id, ship).tank - ship.fuel); ship.dug = g.turn; did(g, id, 'fuel', ship.id, Math.round((ship.fuel + t) * 100) / 100); ship.burns = 0; return t; }
    /** Unpack a refinery from the ship onto the site it stands on. */
    function unpack(g, id, ship, what = 'works') { if (able(g, id, ship)[what]) return false; const best = ship.parts.map((x) => partOf(g, x)).filter((x) => x[what]).sort((a, b) => b[what] - a[what] || b.mass_t - a.mass_t)[0], at = nameOf(g, ship.at); did(g, id, 'works', ship.at, ship.id, best.id); H.say(g, id, `A works stands on ${at}`, null, 'built'); learn(g, id); if (!ship.parts.length) did(g, id, 'scrap', ship.id); return true; }
    /** Open a station from the ship at a Lagrange point, or move people from a crew module into one. */
    function park(g, id, ship) { if (able(g, id, ship).station) return false; const part = ship.parts.find((x) => partOf(g, x).station), at = nameOf(g, ship.at); did(g, id, 'station', ship.at, ship.id, part); H.say(g, id, `A station opens at ${at}`, null, 'built'); if (!ship.parts.length) did(g, id, 'scrap', ship.id); else trim(g, id, ship); return true; }
    function crewUp(g, id, ship) { if (able(g, id, ship).people) return false; const best = ship.parts.map((x) => partOf(g, x)).filter((x) => x.colony).sort((a, b) => b.colony - a.colony)[0], at = nameOf(g, ship.at); did(g, id, 'people', ship.at, ship.id, best.id, Math.round(best.colony * stats(g, id, ship).settle * 2) / 2); H.say(g, id, `People moved into the station at ${at}`, null, 'city'); if (!ship.parts.length) did(g, id, 'scrap', ship.id); return true; }
    /** What a station sends home, more with people in it. */
    function keeps(g, id, n) { const D = data(g).station, k = of(g, id).stations[n], out = {}; for (const [y, v] of [...Object.entries(D.gives), ...Object.entries(D.each).map(([a, b]) => [a, b * k])]) out[y] = Math.round(((out[y] || 0) + v) * 10) / 10; return out; }
    /** The exotic parts a works can make: only on its own kind of ground. */
    const makes = (g, id, n) => data(g).parts.filter((x) => x.made === sys(g).nodes[n].site.kind && knows(g, id, x));
    function order(g, id, n, part) { const w = of(g, id).works[n]; w.make = part; H.act(g, 'make', id, +n, part || ''); }
    const speed = (g, id, n) => { const W = data(g).works; return Math.round((W.industry + W.industry_per_rich * of(g, id).claims[n]) * (1 + folkOn(g, id, 'works', +n).reduce((s, k) => s + (k.works.speed || 0), 0)) * 10) / 10; };

    // ---- What it all brings home each turn
    /** How many cities a people have on the body of a site. `colonies` is what an older save has instead. */
    const settled = (g, id, n) => towns(g, id, n).length + ((of(g, id).colonies || {})[n] || 0);
    /** What one works sends home. */
    function yields(g, id, n) { const s = of(g, id), k = data(g).kinds[sys(g).nodes[n].site.kind], more = (1 + perk(g, id).works_yield) * (1 + settled(g, id, n) * data(g).colony_yield) * (1 + folkOn(g, id, 'works', +n).reduce((a, x) => a + (x.works.yield || 0), 0)); return Object.fromEntries(Object.entries(k.gives).map(([y, v]) => [y, Math.round(v * s.claims[n] * more * 10) / 10])); }
    function income(g, id) { const out = { energy: 0, science: 0, industry: 0, data: 0 }, p = g.players[id], s = p.space, D = data(g).data; if (!s) { out.data = pads(g, id) * D.yard; return out; } for (const n of Object.keys(s.works)) for (const [y, v] of Object.entries(yields(g, id, n))) out[y] += v; out.data = pads(g, id) * D.yard + Object.keys(s.claims).length * D.claim + Object.keys(s.works).length * D.works + towns(g, id).length * D.colony + Object.keys(s.stations || {}).length * data(g).station.data; for (const n of Object.keys(s.stations || {})) for (const [y, v] of Object.entries(keeps(g, id, n))) out[y] += v; for (const x of s.ships) out.data += x.parts.length ? stats(g, id, x).data : 0; for (const n of Object.keys(s.works)) out.data += folkOn(g, id, 'works', +n).reduce((a, k) => a + (k.works.data || 0), 0); return out; }
    /** Start a people's turn in space. */
    function begin(g, id, inc) { if (!g.players[id].space && !inc.data) return; const s = of(g, id); s.data += inc.data; for (const [n, w] of Object.entries(s.works)) { if (!w.make) continue; w.stock += speed(g, id, n); const part = partOf(g, w.make); if (w.stock >= part.cost) { w.stock = 0; w.make = null; did(g, id, 'made', +n, part.id); H.say(g, id, `${nameOf(g, n)} finished ${part.name}`, null, 'built'); } } for (const x of s.ships) rest(g, id, x); learn(g, id); }
    const score = (g, id) => { const s = g.players[id].space, S = data(g).score; return s ? Object.keys(s.claims).length * S.claim + Object.keys(s.works).length * S.works + Object.keys(s.stations || {}).length * S.station : 0; };

    // ---- The computer's program: one ship at a time, out to the nearest ground worth having, a works there, then the next
    /** The ground a people want most: what the next tech asks for, else whatever is near. */
    function wanted(g, id, ship) { const s = of(g, id), t = stats(g, id, ship), S = sys(g), ask = new Set(techs(g).filter((x) => !s.techs.includes(x.id) && x.needs.every((n) => s.techs.includes(n))).flatMap((x) => lacks(g, id, x).map((l) => l.kind))); let best = null; const eyes = (n) => TOOLS.some((k) => t.has[k] && t.draws[k] <= t.power && needsWater(g, id, ship, k) <= (n.site.water || 0) && !(k === 'buggy' && (n.site.size < 2 || !ground(g, n.id))) && ((scanOf(g, id, n.id) || { q: 0 }).q < quality(g, id, ship, k))); for (const n of S.nodes) { if (n.kind === 'lagrange' && t.station && keeper(g, n.id) === null) { const r = way(g, id, ship, n.id); if (!r.no && fuelFor(data(g), t, r.burns) <= t.tank) { const v = r.burns * 2 + r.turns - (Object.keys(s.stations).length ? 0 : 9); if (!best || v < best.v) best = { v, n, r }; } continue; } if (!n.site || (!t.kits && !(t.colony && t.module)) || (holder(g, n.id) !== null ? holder(g, n.id) === id || !ground(g, n.id) || !((t.has.buggy > 1 && H.atWar(g, id, holder(g, n.id))) || (t.colony && t.module && !towns(g, id, n.id).length && rooms(g, id, n.id).length)) : !eyes(n))) continue; const r = way(g, id, ship, n.id); if (r.no || fuelFor(data(g), t, r.burns) > t.tank) continue; const v = r.burns * 2 + r.turns - (ask.has(n.site.kind) ? 6 : 0) - n.site.size; if (!best || v < best.v) best = { v, n, r }; } return best; }
    /** Take a computer people's empty ship home for its next cargo. One that can neither fly nor find fuel is given up only when its place is needed. */
    function homeward(g, id, ship) {
      const s = of(g, id), low = sys(g).low; let r = way(g, id, ship, low); if (!r.no && r.short > 0) { if (fuelPrice(g, id, ship)) fill(g, id, ship, Math.ceil(r.short) + 2); else if (!able(g, id, ship).dig) dig(g, id, ship); else r = { no: true }; if (!r.no) r = way(g, id, ship, low); }
      if (r.no) { if (s.ships.length >= shipLimit(g, id)) { if (docked(g, id, ship)) strip(g, id, ship); else abandon(g, id, ship); } } else if (r.short <= 0) send(g, id, ship, low);
    }
    /** Fit a ship in low orbit out again, with the best of its own parts and those in store. */
    function refit(g, id, ship) {
      const s = of(g, id), want = stack(g, id, [...ship.parts, ...(s.stores[ship.at] || [])]); if (!want) return; const left = ship.parts.slice(), add = []; for (const x of want) { const i = left.indexOf(x); if (i < 0) add.push(x); else left.splice(i, 1); }
      for (const x of add) fit(g, id, ship, x, true); for (const x of left) if (ship.parts.filter((y) => y === x).length > want.filter((y) => y === x).length) fit(g, id, ship, x, false);
    }
    const strip = (g, id, ship) => { for (const x of ship.parts.slice()) fit(g, id, ship, x, false); };
    /** The reactor and radiators an engine needs to run at its best, chosen lightest first from the parts at hand, or null when they are not there. */
    function feeds(engine, L) { const need = engine.needs_power || 0; if (!need) return []; let best = null; for (const r of L.filter((x) => x.slot === 'reactor' && x.power >= need)) { const cold = L.filter((x) => x.slot === 'radiator').sort((a, b) => b.cools - a.cools), out = [r]; let hot = r.heat || 0; for (const c of cold) if (hot > 0) { out.push(c); hot -= c.cools; } const w = out.reduce((n, x) => n + x.mass_t, 0); if (hot <= 0 && (!best || w < best.w)) best = { w, out }; } return best && best.out; }
    /** A whole ship from the parts stored here: the best thruster it can feed, tanks, an explorer, and cargo. Null while something is missing. */
    function stack(g, id, L) {
      const P = L.map((x) => partOf(g, x)), by = (f) => P.filter(f), engine = by((x) => x.slot === 'engine').sort((a, b) => b.exhaust_km_s - a.exhaust_km_s).find((x) => x.burns > 1 && feeds(x, P)), tanks = by((x) => x.slot === 'tank').sort((a, b) => b.tank_t - a.tank_t).slice(0, 3), rovers = by((x) => x.explore === 'buggy').sort((a, b) => b.survey - a.survey), cargo = by((x) => x.works).slice(0, 1), other = by((x) => x.station).slice(0, 1); if (!engine || tanks.length < 2 || !rovers.length || !(cargo.length || other.length)) return null;
      return [engine, ...feeds(engine, P), ...tanks, ...rovers.slice(0, 2), ...cargo, ...other, ...by((x) => x.boost).slice(0, 1), ...by((x) => x.explore === 'probe' || (x.explore === 'laser' && x.draws <= feeds(engine, P).reduce((k, y) => k + (y.power || 0), 0))).slice(0, 2), ...by((x) => x.shield).sort((a, b) => b.shield - a.shield).slice(0, 1), ...by((x) => x.slot === 'crew').slice(0, 1), ...by((x) => x.colony).slice(0, 1)].map((x) => x.id);
    }
    /** The best a people can build on the ground for a slot. */
    const finest = (g, id, slot) => groundParts(g, id).filter((x) => x.slot === slot && (x.burns || 2) > 1 && (slot !== 'engine' || feeds(x, groundParts(g, id).flatMap((y) => [y, y, y, y])))).sort((a, b) => (b.exhaust_km_s || b.tank_t) - (a.exhaust_km_s || a.tank_t))[0];
    function think(g, id) {
      const p = g.players[id]; if (!p.space && !pads(g, id)) return; const s = of(g, id), low = sys(g).low; if (!s.goal) { const t = techs(g).filter((x) => !s.techs.includes(x.id) && x.needs.every((n) => s.techs.includes(n))).sort((a, b) => lacks(g, id, a).length - lacks(g, id, b).length || a.era - b.era)[0]; if (t) seek(g, id, t.id); }
      for (const part of s.pad.slice()) if (p.energy > liftCost(g, id, partOf(g, part).mass_t) + 30) launch(g, id, part);
      const store = s.stores[low] || [], plan = s.ships.length < shipLimit(g, id) && !(s.idle > g.turn) && stack(g, id, store); if (plan && !(pads(g, id) && ['crew_module', 'rover', 'crew'].includes(lacking(g, id)))) { const ship = assemble(g, id); if (ship) for (const x of plan) fit(g, id, ship, x, true); }
      for (const ship of s.ships.slice()) {
        fight(g, id, ship); if (!s.ships.includes(ship)) continue; if (raid(g, id, ship)) continue;
        if (ship.goal === null) { const can = able(g, id, ship); if (!can.survey) survey(g, id, ship, bestTool(g, id, ship, ship.at)); if (!able(g, id, ship).works) unpack(g, id, ship, 'works'); if (s.ships.includes(ship) && !able(g, id, ship).station) park(g, id, ship); if (s.ships.includes(ship) && !able(g, id, ship).people) crewUp(g, id, ship); if (s.ships.includes(ship) && !able(g, id, ship).colony && !towns(g, id, ship.at).length) { const L = rooms(g, id, ship.at).map((t) => [H.siteScore(g, t, id), t]).sort((a, b) => b[0] - a[0] || (a[1].k < b[1].k ? -1 : 1)); settle(g, id, ship, L[0][1].k); } if (!s.ships.includes(ship)) continue; if (ship.at === low) { if (s.idle > g.turn) continue; refit(g, id, ship); } const t = stats(g, id, ship); if (!t.kits && !t.station) { if (ship.at !== low) homeward(g, id, ship); continue; }
          const w = wanted(g, id, ship), home = ship.at === low; if (!w) { if (home) s.idle = g.turn + data(g).ai_waits_turns; else homeward(g, id, ship); continue; } if (w.r.short > 0) { if (fuelPrice(g, id, ship)) fill(g, id, ship, Math.ceil(w.r.short) + 2); else if (able(g, id, ship).dig) { homeward(g, id, ship); continue; } else dig(g, id, ship); if (way(g, id, ship, w.n.id).short > 0) continue; } send(g, id, ship, w.n.id); }
        fly(g, id, ship); fight(g, id, ship);
      }
      for (const [n, w] of Object.entries(s.works)) if (!w.make) { const L = makes(g, id, n).filter((x) => !(s.stores[n] || []).includes(x.id)); if (L.length) order(g, id, n, L[0].id); }
    }
    /** Land Buggies beside an enemy's works or city, keeping the last one aboard. True when any went down. */
    function raid(g, id, ship) { let any = false; while (!able(g, id, ship).buggy && stats(g, id, ship).crews > 1) { const n = ship.at, who = holder(g, n), to = who !== null && H.atWar(g, id, who) ? padOf(g, n) : g.cities.filter((c) => H.atWar(g, id, c.owner)).map((c) => H.tile(g, c)).find((t) => t.on === ground(g, n).on); if (!to) break; const t = shores(g, id, n).sort((a, b) => C.distance(a, to) - C.distance(b, to) || (a.k < b.k ? -1 : 1))[0]; if (!t || !land(g, id, ship, t.k)) break; any = true; } return any; }
    /** The best shot a computer people have with a ship, if one is worth taking. */
    function fight(g, id, ship) { if (ship.shot === g.turn || !stats(g, id, ship).module) return; const s = of(g, id); let best = null; for (const p of g.players) { if (p.id === id || !p.space || !H.atWar(g, id, p.id)) continue; const L = [...p.space.ships.filter((x) => x.parts.length).map((x) => ({ foe: p.id, ship: x })), ...[...Object.keys(p.space.claims), ...Object.keys(p.space.stations || {})].map((n) => ({ foe: p.id, site: true, n: +n }))]; for (const at of L) for (const tool of TOOLS) { if (safe(g, id, ship, at, tool)) continue; const v = odds(g, id, ship, at, tool) * (tool === 'buggy' ? 3 : 1); if (v >= 0.4 && (!best || v > best.v)) best = { v, at, tool }; } } if (best && s.ships.includes(ship)) strike(g, id, ship, best.at, best.tool); }
    /** The part a computer people would build next for a ship of the plain kind, or null when it has all it needs. */
    function lacking(g, id) { const s = of(g, id), low = sys(g).low, full = s.ships.length >= shipLimit(g, id), /* a ship that is away keeps its parts, and the next one is built without it */ have = [...s.pad, ...(s.stores[low] || []), ...s.ships.flatMap((x) => (x.at === low || full ? x.parts : []))], making = H.citiesOf(g, id).filter((c) => c.project && c.project.kind === 'part').map((c) => c.project.id), all = [...have, ...making], n = (x) => all.filter((y) => y === x).length, top = finest(g, id, 'engine'); if (!all.some((x) => partOf(g, x).slot === 'engine' && partOf(g, x).exhaust_km_s >= top.exhaust_km_s)) return top.id; { const all_ = all.map((x) => partOf(g, x)), all2 = groundParts(g, id).flatMap((y) => [y, y, y, y]), kit = feeds(all_.filter((x) => x.slot === 'engine').sort((a, b) => b.exhaust_km_s - a.exhaust_km_s)[0], [...all_, ...all2]); for (const x of new Set(kit || [])) if (n(x.id) < kit.filter((y) => y === x).length && !x.made) return x.id; } if (n('tank') < (s.idle > g.turn ? 3 : 2)) return 'tank'; /* nothing in reach: go farther */ const war = g.players.some((p) => p.id !== id && p.space && p.space.ships.length + Object.keys(p.space.claims).length && H.atWar(g, id, p.id)); if (!n('rover') && !n('lab_rover')) return s.techs.includes('spun_basalt') ? 'lab_rover' : 'rover'; if (Object.keys(s.scans || {}).length > 1 && !n('probe') && !n('core_probe')) return s.techs.includes('vacuum_smelting') ? 'core_probe' : 'probe'; if (!all.some((x) => partOf(g, x).works)) return 'works_kit'; if (s.techs.includes('long_stay') && !n('crew_module') && Object.keys(s.works).length) return 'crew_module'; if (Object.keys(s.works).length && !n('crew')) return 'crew'; if (s.techs.includes('long_stay') && Object.keys(s.works).length && !n('station_frame') && Object.keys(s.stations).length < 2) return 'station_frame'; if (war && n('rover') < 2) return 'rover'; if (war && !n('probe')) return 'probe'; return null; }
    return { crossing: (g, n) => crossing(sys(g).nodes, sys(g).nodes[n]), scanOf, waterAt, quality, needsWater, hopes, bestTool, sights, heave: (g, n) => heave(data(g), sys(g).nodes[n]), sys, of, partOf, techOf, did, perk, shipOf, stats, holder, held, fieldCost, lacks, line, seek, learn, pads, groundParts, partCost, liftCost, launch, abandon, shipLimit, assemble, docked, fit, fill, rest, way, send, fly, nameOf, able, ground, padOf, watched, towns, rooms, shores, reach, settle, land, rideFor, lift, seize, survey, blind, rails, foes, safe, odds, strike, keeper, park, crewUp, keeps, stack, feeds, fuelPrice, risk: (g, id, ship, n) => risk(data(g), stats(g, id, ship), sys(g).nodes[n]), TOOLS, digs, dig, unpack, makes, order, speed, yields, income, begin, score, think, lacking };
  }
  return { system, shape, burnFuel, fuelFor, route, turns, crossing, chances, prospect, heave, fresh, put, join, BURNS };
});
