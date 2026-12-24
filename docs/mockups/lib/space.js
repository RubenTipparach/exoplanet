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
  function system(world, D, seed) { let best = null, top = -1e9; for (let i = 0; i < 40 && top < 24; i++) { const s = grow(world, D, seed, i), v = clearness(s); if (v > top) { top = v; best = s; } } return best; }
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
      const moon = { id: 1, name: called(), type: 'moon', kind: 'S', zone: 1, r: 18 }; let put = null; for (let i = 0; i < 80 && !put; i++) { const v = a - 0.3 - (i % 20) * 0.12, d = 74 + Math.floor(i / 20) * 14, q = [hi[0] + Math.cos(v) * d, hi[1] + Math.sin(v) * d]; if (nodes.every((n) => n === high || Math.hypot(n.x - q[0], n.y - q[1]) > 48) && Math.hypot(q[0] - c[0], q[1] - c[1]) > 72) put = q; } put = put || [hi[0], hi[1] - 80]; Object.assign(moon, { x: put[0], y: put[1] }); bodies.push(moon); const mb = add('burn', (hi[0] + put[0]) / 2, (hi[1] + put[1]) / 2, 1); link(high, mb); link(mb, site(put[0], put[1], 1, moon, 'S', 2, 0, 1)); }
    // The giant needs the widest part of its band, so it is placed early
    { const got = branch(4, (P) => { const c = P(132, 210); return [P(52, 70), [c[0], c[1], 118]]; }, (p) => Math.abs(Math.cos(p.a)) > 0.72); if (got) {
      const [b, c] = got.pts, body = { id: bodies.length, name: called(), type: 'giant', kind: 'G', x: c[0], y: c[1], r: 62, zone: 4, air: true }; bodies.push(body); const a = Math.atan2(b[1] - c[1], b[0] - c[0]), orbit = chain(got.p, [['burn', b[0], b[1]], ['orbit', c[0] + Math.cos(a + 0.35) * 84, c[1] + Math.sin(a + 0.35) * 84, { body: body.id }]], 4);
      const scoop = add('land', c[0] + Math.cos(a - 0.25) * 60, c[1] + Math.sin(a - 0.25) * 60, 4, { rad: 3 }); link(orbit, scoop); link(scoop, site(c[0] + Math.cos(a - 0.9) * 34, c[1] + Math.sin(a - 0.9) * 34, 4, body, 'G', 5, 0, 3)); let from = orbit;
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
    const P = ship.parts.map((id) => D.parts.find((x) => x.id === id)), engine = P.filter((x) => x.slot === 'engine').sort((a, b) => b.exhaust_km_s - a.exhaust_km_s)[0] || null, sum = (k) => P.reduce((n, x) => n + (x[k] || 0), 0), more = (k) => folk.reduce((n, f) => n + (f[k] || 0), 0), dry = sum('mass_t');
    const drill = Math.max(0, ...P.map((x) => x.drill || 0)), out = { dry, tank: sum('tank_t'), engine, burns: engine ? engine.burns : 0, land: engine ? engine.land : -1, coast: D.coast_nodes + more('coast'), survey: Math.max(0, ...P.map((x) => x.survey || 0)), drill: drill ? drill + more('drill') : 0, shield: Math.max(0, ...P.map((x) => x.shield || 0)), kits: P.filter((x) => x.works).length, colony: Math.max(0, ...P.map((x) => x.colony || 0)) }; out.survey = out.survey ? out.survey + more('survey') : 0;
    out.range = engine ? Math.floor(Math.log((dry + ship.fuel) / dry) * engine.exhaust_km_s / D.burn_km_s + 1e-9) : 0; return out;
  }
  /** Fuel one burn takes, in tonnes, from a ship that weighs `wet` now. */
  const burnFuel = (D, engine, wet) => wet * (1 - Math.exp(-D.burn_km_s / engine.exhaust_km_s));
  /** Fuel needed aboard to do `n` burns and arrive dry. */
  const fuelFor = (D, s, n) => (s.engine ? s.dry * (Math.exp(n * D.burn_km_s / s.engine.exhaust_km_s) - 1) : Infinity);
  /** Why a ship cannot go to a node at all, or null. */
  function shut(sys, s, n) { if (!s.engine) return 'No engine'; if ((n.rad || 0) > s.shield) return `Radiation ${n.rad}: needs a stronger shield`; if (n.site && n.site.land > s.land) return 'Too heavy to land on with this engine'; return null; }
  /**
   * The way from node to node: { steps: [{ n, turn, burns, coast, fuel }], burns, turns, short } or { no: why }. Thrifty saves burns, quick saves turns.
   * `left` is what the ship still has this turn, `short` the fuel it lacks in tonnes, 0 when it can go.
   */
  function route(D, sys, ship, s, to, left, quick) {
    const N = sys.nodes, goal = N[to], bar = shut(sys, s, goal); if (bar) return { no: bar }; if (ship.at === to) return { no: 'Already there' };
    const W = quick ? 1.2 * s.coast / s.burns : 60, best = new Map([[ship.at, 0]]), from = new Map(), open = new Set([ship.at]), ok = (n) => (n.rad || 0) <= s.shield && (!n.site || n.id === to);
    while (open.size) { let a = -1, c = Infinity; for (const i of open) { const v = best.get(i); if (v < c || (v === c && i < a)) { c = v; a = i; } } open.delete(a); if (a === to) break; for (const b of N[a].to) { const n = N[b]; if (!ok(n)) continue; const v = c + 1 + (BURNS.has(n.kind) ? W : 0); if (v < (best.get(b) ?? Infinity) - 1e-9) { best.set(b, v); from.set(b, a); open.add(b); } } }
    if (!from.has(to)) return { no: 'No way there past the radiation' }; const list = []; for (let a = to; a !== ship.at; a = from.get(a)) list.unshift(N[a]);
    let turn = 1, burns = left.burns, coast = left.coast, wet = s.dry + ship.fuel, all = 0; const steps = list.map((n) => { const b = BURNS.has(n.kind) ? 1 : 0; if (coast < 1 || burns < b) { turn++; burns = s.burns; coast = s.coast; } coast--; if (b) { burns--; all++; wet -= burnFuel(D, s.engine, wet); } return { n, turn, burns, coast, fuel: Math.max(0, wet - s.dry) }; });
    return { steps, burns: all, turns: turn, short: Math.max(0, fuelFor(D, s, all) - ship.fuel - 1e-6) };
  }
  /** What a survey of a site finds: how rich it is, 1 to 5, or 0 for nothing worth having. Decided by the map's seed, better with a better survey. */
  const richness = (seed, n, survey) => C.clamp(Math.floor(C.hash(seed, n.id, C.fork(9, 'rich'), 3) * (n.site.size + 1.2)) + (survey - 1), 0, 5);

  // ---- What a people have out there, and the one place it changes
  const fresh = () => ({ data: 0, techs: [], goal: null, pad: [], stores: {}, ships: [], claims: {}, works: {}, colonies: {}, dry: {}, first: false });
  const drop = (L, id) => { const i = L.indexOf(id); if (i >= 0) L.splice(i, 1); return i >= 0; };
  /** Do one thing that lasts. The game and a replay both come through here. */
  const DO = {
    part: (s, id) => { s.pad.push(id); }, launch: (s, id, low) => { drop(s.pad, id); (s.stores[low] = s.stores[low] || []).push(id); s.first = true; }, ship: (s, id, name, at) => { s.ships.push({ id, name, at, parts: [], fuel: 0, goal: null, quick: false, burns: 0, coast: 0 }); },
    fit: (s, ship, id, on) => { const x = s.ships.find((o) => o.id === ship), st = s.stores[x.at] = s.stores[x.at] || []; if (on) { drop(st, id); x.parts.push(id); } else { drop(x.parts, id); st.push(id); } }, lost: (s, ship) => { s.ships = s.ships.filter((o) => o.id !== ship); }, scrap: (s, ship) => { const x = s.ships.find((o) => o.id === ship); (s.stores[x.at] = s.stores[x.at] || []).push(...x.parts); s.ships = s.ships.filter((o) => o !== x); },
    fuel: (s, ship, t) => { s.ships.find((o) => o.id === ship).fuel = t; }, fly: (s, ship, at, t) => { Object.assign(s.ships.find((o) => o.id === ship), { at, fuel: t }); }, claim: (s, n, rich) => { s.claims[n] = rich; delete s.dry[n]; }, dry: (s, n, survey) => { s.dry[n] = survey; },
    works: (s, n, ship, kit) => { drop(s.ships.find((o) => o.id === ship).parts, kit); s.works[n] = { make: null, stock: 0 }; }, colony: (s, n, ship, kit, size) => { drop(s.ships.find((o) => o.id === ship).parts, kit); s.colonies[n] = size; }, made: (s, n, id) => { (s.stores[n] = s.stores[n] || []).push(id); }, field: (s, id) => { s.techs.push(id); },
  };
  const put = (p, [what, ...a]) => { p.space = p.space || fresh(); DO[what](p.space, ...a); };

  /** The rest needs the game: `H` holds its helpers. */
  function join(H) {
    const data = (g) => g.data.space, sys = (g) => { if (!g.system) Object.defineProperty(g, 'system', { value: system(g.w, data(g), g.w.setting.seed), enumerable: false, configurable: true, writable: true }); return g.system; };
    const of = (g, id) => { const p = g.players[id]; return p.space || (p.space = fresh()); }, partOf = (g, id) => data(g).parts.find((x) => x.id === id), techs = (g) => g.data.space_techs.techs, techOf = (g, id) => techs(g).find((t) => t.id === id);
    /** Log it, then do it. */
    const did = (g, id, ...a) => { of(g, id); H.act(g, 'sky', id, ...a); put(g.players[id], a); };
    const perk = (g, id) => C.gains(techs(g), new Set(of(g, id).techs)), folkOn = (g, id, t, at) => H.folkAt(g, id, t, at), shipOf = (g, id, n) => of(g, id).ships.find((x) => x.id === n), stats = (g, id, ship) => shape(data(g), ship, folkOn(g, id, 'ship', ship.id).map((k) => k.ship || {}));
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
    const liftCost = (g, id, t) => Math.max(1, Math.ceil(t * data(g).launch_energy_per_t_g * g.world.gravity_g * Math.max(0.1, (1 + H.perks(g, id).launch) * (1 + perk(g, id).launch))));
    /** Throw a finished part into low orbit. Returns why not, or null. */
    function launch(g, id, part) { const s = of(g, id), p = g.players[id], n = liftCost(g, id, partOf(g, part).mass_t); if (!s.pad.includes(part)) return 'Not on the pad'; if (!pads(g, id)) return 'Needs a Launch yard'; if (p.energy < n) return `Needs ${n} energy`; const first = !s.first; p.energy -= n; did(g, id, 'launch', part, sys(g).low); s.data += data(g).data.launch; if (first) H.wish(g, id, 'launch'); return null; }
    const shipLimit = (g, id) => data(g).ships + perk(g, id).ships;
    /** Lay down a ship where parts are stored: low orbit, or any works. */
    function assemble(g, id, at = sys(g).low) { const s = of(g, id); if (s.ships.length >= shipLimit(g, id)) return null; const n = g.next++, words = ['Patience', 'Long Way', 'Second Dawn', 'Plain Speech', 'Good Neighbor', 'Small Hours', 'Steady Hand', 'Open Door', 'Far Shore', 'First Light', 'Even Keel', 'Quiet Resolve']; did(g, id, 'ship', n, words[Math.floor(C.hash(n, id, 5, g.setup.seed) * words.length)], at); return shipOf(g, id, n); }
    const docked = (g, id, ship) => ship.at === sys(g).low || ship.at in of(g, id).works;
    /** Put a part from the store here onto a ship, or take one off. Fuel over what the tanks hold is lost. */
    function fit(g, id, ship, part, on) { const s = of(g, id), L = on ? s.stores[ship.at] || [] : ship.parts; if (!L.includes(part) || (!docked(g, id, ship) && on)) return false; const old = on && partOf(g, part).slot === 'engine' && ship.parts.find((x) => partOf(g, x).slot === 'engine'); did(g, id, 'fit', ship.id, part, on ? 1 : 0); if (old) did(g, id, 'fit', ship.id, old, 0); const cap = stats(g, id, ship).tank; if (ship.fuel > cap) did(g, id, 'fuel', ship.id, cap); rest(g, id, ship); if (!ship.parts.length) did(g, id, 'scrap', ship.id); return true; }
    /** Lift fuel from the planet into a ship in low orbit, as much as the energy buys up to `t` tonnes. */
    function fill(g, id, ship, t = Infinity) { const p = g.players[id], s = stats(g, id, ship), each = liftCost(g, id, 100) / 100, n = Math.floor(Math.min(t, s.tank - ship.fuel, p.energy / each)); if (ship.at !== sys(g).low || !pads(g, id) || n < 1) return 0; p.energy -= Math.ceil(n * each); did(g, id, 'fuel', ship.id, ship.fuel + n); return n; }
    /** Leave a ship where it is, with everything on it. */
    const abandon = (g, id, ship) => did(g, id, 'lost', ship.id);
    /** Give a ship a fresh turn's burns and coasting. */
    const rest = (g, id, ship) => { const s = stats(g, id, ship); ship.burns = s.burns; ship.coast = s.coast; };

    // ---- Flying
    const way = (g, id, ship, to) => route(data(g), sys(g), ship, stats(g, id, ship), to, { burns: ship.burns, coast: ship.coast }, ship.quick);
    /** Plan a flight, or null to drop the plan. */
    function send(g, id, ship, to) { ship.goal = to; H.act(g, 'course', id, ship.id, to === null ? -1 : to); }
    /** Fly as much of the plan as this turn allows. Returns the nodes passed. */
    function fly(g, id, ship) {
      if (ship.goal === null) return []; const r = way(g, id, ship, ship.goal); if (r.no || r.short > 0) { H.say(g, id, `${ship.name}: ${r.no || `needs ${Math.ceil(r.short)} t more fuel`}`, null, 'bad'); ship.goal = null; return []; }
      const now = r.steps.filter((x) => x.turn === 1); if (!now.length) return []; const end = now[now.length - 1]; did(g, id, 'fly', ship.id, end.n.id, Math.round(end.fuel * 100) / 100); ship.burns = end.burns; ship.coast = end.coast; if (ship.at === ship.goal) { ship.goal = null; H.say(g, id, `${ship.name} is at ${nameOf(g, ship.at)}`, null, 'built'); } return now.map((x) => x.n.id);
    }
    const nameOf = (g, n) => { const S = sys(g), x = S.nodes[n], b = x.body !== undefined && S.bodies[x.body]; if (x.name) return x.name; if (x.site) { const same = S.nodes.filter((y) => y.site && y.body === x.body); return b.name + (same.length > 1 ? (same[0] === x ? ' north' : ' south') : ''); } return b ? `Orbit of ${b.name}` : S.zones[x.zone].name; };

    // ---- At a site
    /** What a ship can do where it stands: { survey, dig, works, colony }, each null when it can, or the reason it cannot. */
    function able(g, id, ship) {
      const n = sys(g).nodes[ship.at], s = of(g, id), t = stats(g, id, ship), who = n.site ? holder(g, n.id) : null, mine = who === id, none = 'Land on a site first';
      return { survey: !n.site ? none : mine ? 'Already yours' : who !== null ? 'Another people hold it' : !t.survey ? 'Needs a Survey rover' : (s.dry[n.id] || 0) >= t.survey ? 'Nothing here for this rover' : null, dig: !n.site ? none : ship.fuel >= t.tank - 0.01 ? 'Tanks are full' : n.id in s.works ? null : !t.drill ? 'Needs a drill' : !n.site.water ? 'No water here' : null, works: !n.site ? none : !mine ? 'Claim it first' : n.id in s.works ? 'Already a works' : !t.kits ? 'Needs a Works kit' : null, colony: !n.site ? none : !(n.id in s.works) ? 'Needs a works first' : (s.colonies[n.id] || 0) >= t.colony ? (t.colony ? 'Already a colony' : 'Needs a Crew module') : null };
    }
    /** Look at a site and claim it if it is worth having. Returns how rich it is. */
    function survey(g, id, ship) { if (able(g, id, ship).survey) return null; const s = of(g, id), t = stats(g, id, ship).survey + perk(g, id).survey, n = sys(g).nodes[ship.at], r = richness(g.setup.seed, n, t), at = nameOf(g, n.id); g.finds = (g.finds || 0) + 1; ship.burns = 0; if (r) { did(g, id, 'claim', n.id, r); s.data += data(g).data.find; H.wish(g, id, 'claim'); H.say(g, id, `${at} is yours: ${data(g).kinds[n.site.kind].name}, richness ${r}`, null, 'built'); } else { did(g, id, 'dry', n.id, stats(g, id, ship).survey); s.data += data(g).data.find / 2; H.say(g, id, `${at} has nothing worth having`, null, 'bad'); } return r; }
    /** Tonnes of fuel a ship makes here in a turn. */
    const digs = (g, id, ship) => { const n = sys(g).nodes[ship.at], s = of(g, id); return !n.site ? 0 : Math.max(n.id in s.works ? data(g).works_fuel_t : 0, stats(g, id, ship).drill * n.site.water * data(g).drill_t_per_water); };
    function dig(g, id, ship) { if (able(g, id, ship).dig || ship.dug === g.turn) return 0; const t = Math.min(digs(g, id, ship), stats(g, id, ship).tank - ship.fuel); ship.dug = g.turn; did(g, id, 'fuel', ship.id, Math.round((ship.fuel + t) * 100) / 100); ship.burns = 0; return t; }
    /** Unpack a works kit, or a crew module, from the ship onto the site it stands on. */
    function unpack(g, id, ship, what) { if (able(g, id, ship)[what]) return false; const best = ship.parts.map((x) => partOf(g, x)).filter((x) => x[what]).sort((a, b) => b[what] - a[what] || b.mass_t - a.mass_t)[0], at = nameOf(g, ship.at); if (what === 'works') did(g, id, 'works', ship.at, ship.id, best.id); else did(g, id, 'colony', ship.at, ship.id, best.id, best.colony); H.say(g, id, what === 'works' ? `A works stands on ${at}` : `People live on ${at} now`, null, 'built'); learn(g, id); if (!ship.parts.length) did(g, id, 'scrap', ship.id); return true; }
    /** The exotic parts a works can make: only on its own kind of ground. */
    const makes = (g, id, n) => data(g).parts.filter((x) => x.made === sys(g).nodes[n].site.kind && knows(g, id, x));
    function order(g, id, n, part) { const w = of(g, id).works[n]; w.make = part; H.act(g, 'make', id, +n, part || ''); }
    const speed = (g, id, n) => { const W = data(g).works; return Math.round((W.industry + W.industry_per_rich * of(g, id).claims[n]) * (1 + folkOn(g, id, 'works', +n).reduce((s, k) => s + (k.works.speed || 0), 0)) * 10) / 10; };

    // ---- What it all brings home each turn
    /** What one works sends home. */
    function yields(g, id, n) { const s = of(g, id), k = data(g).kinds[sys(g).nodes[n].site.kind], more = (1 + perk(g, id).works_yield) * (1 + (s.colonies[n] || 0) * data(g).colony_yield) * (1 + folkOn(g, id, 'works', +n).reduce((a, x) => a + (x.works.yield || 0), 0)); return Object.fromEntries(Object.entries(k.gives).map(([y, v]) => [y, Math.round(v * s.claims[n] * more * 10) / 10])); }
    function income(g, id) { const out = { energy: 0, science: 0, industry: 0, data: 0 }, p = g.players[id], s = p.space, D = data(g).data; if (!s) { out.data = pads(g, id) * D.yard; return out; } for (const n of Object.keys(s.works)) for (const [y, v] of Object.entries(yields(g, id, n))) out[y] += v; out.data = pads(g, id) * D.yard + Object.keys(s.claims).length * D.claim + Object.keys(s.works).length * D.works + Object.values(s.colonies).reduce((a, b) => a + b, 0) * D.colony; for (const n of Object.keys(s.works)) out.data += folkOn(g, id, 'works', +n).reduce((a, k) => a + (k.works.data || 0), 0); return out; }
    /** Start a people's turn in space. */
    function begin(g, id, inc) { if (!g.players[id].space && !inc.data) return; const s = of(g, id); s.data += inc.data; for (const [n, w] of Object.entries(s.works)) { if (!w.make) continue; w.stock += speed(g, id, n); const part = partOf(g, w.make); if (w.stock >= part.cost) { w.stock = 0; w.make = null; did(g, id, 'made', +n, part.id); H.say(g, id, `${nameOf(g, n)} finished ${part.name}`, null, 'built'); } } for (const x of s.ships) rest(g, id, x); learn(g, id); }
    const score = (g, id) => { const s = g.players[id].space, S = data(g).score; return s ? Object.keys(s.claims).length * S.claim + Object.keys(s.works).length * S.works + Object.values(s.colonies).reduce((a, b) => a + b, 0) * S.colony : 0; };

    // ---- The computer's program: one ship at a time, out to the nearest ground worth having, a works there, then the next
    /** The ground a people want most: what the next tech asks for, else whatever is near. */
    function wanted(g, id, ship) { const s = of(g, id), t = stats(g, id, ship), S = sys(g), ask = new Set(techs(g).filter((x) => !s.techs.includes(x.id) && x.needs.every((n) => s.techs.includes(n))).flatMap((x) => lacks(g, id, x).map((l) => l.kind))); let best = null; for (const n of S.nodes) { if (!n.site || holder(g, n.id) !== null || (s.dry[n.id] || 0) >= t.survey) continue; const r = way(g, id, ship, n.id); if (r.no || fuelFor(data(g), t, r.burns) > t.tank) continue; const v = r.burns * 2 + r.turns - (ask.has(n.site.kind) ? 6 : 0) - n.site.size; if (!best || v < best.v) best = { v, n, r }; } return best; }
    const strip = (g, id, ship) => { for (const x of ship.parts.slice()) fit(g, id, ship, x, false); };
    /** The best a people can build on the ground for a slot. */
    const finest = (g, id, slot) => groundParts(g, id).filter((x) => x.slot === slot && (x.burns || 2) > 1).sort((a, b) => (b.exhaust_km_s || b.tank_t) - (a.exhaust_km_s || a.tank_t))[0];
    function think(g, id) {
      const p = g.players[id]; if (!p.space && !pads(g, id)) return; const s = of(g, id), low = sys(g).low; if (!s.goal) { const t = techs(g).filter((x) => !s.techs.includes(x.id) && x.needs.every((n) => s.techs.includes(n))).sort((a, b) => lacks(g, id, a).length - lacks(g, id, b).length || a.era - b.era)[0]; if (t) seek(g, id, t.id); }
      for (const part of s.pad.slice()) if (p.energy > liftCost(g, id, partOf(g, part).mass_t) + 30) launch(g, id, part);
      const store = s.stores[low] || [], best = (slot) => store.map((x) => partOf(g, x)).filter((x) => x.slot === slot).sort((a, b) => (b.exhaust_km_s || b.tank_t) - (a.exhaust_km_s || a.tank_t))[0]; if (!s.ships.length && !(s.idle > g.turn) && best('engine') && store.filter((x) => partOf(g, x).slot === 'tank').length > 1 && store.includes('rover') && store.some((x) => partOf(g, x).drill) && store.some((x) => partOf(g, x).works)) { const ship = assemble(g, id); if (ship) for (const x of [best('engine').id, ...store.filter((y) => partOf(g, y).slot === 'tank').slice(0, 3), 'rover', store.find((y) => partOf(g, y).works), store.find((y) => partOf(g, y).drill), ...store.filter((y) => partOf(g, y).shield).slice(0, 1), ...(store.includes('crew_module') ? ['crew_module'] : [])]) fit(g, id, ship, x, true); }
      for (const ship of s.ships.slice()) {
        if (ship.goal === null) { const can = able(g, id, ship); if (!can.survey) survey(g, id, ship); if (!able(g, id, ship).works) unpack(g, id, ship, 'works'); if (s.ships.includes(ship) && !able(g, id, ship).colony) unpack(g, id, ship, 'colony'); if (!s.ships.includes(ship)) continue; const t = stats(g, id, ship); if (!t.kits) { if (ship.at === low || ship.at in s.works) strip(g, id, ship); else abandon(g, id, ship); continue; }
          const w = wanted(g, id, ship), home = ship.at === low; if (!w) { if (home) { strip(g, id, ship); s.idle = g.turn + data(g).ai_waits_turns; } else if (!able(g, id, ship).dig) dig(g, id, ship); else abandon(g, id, ship); continue; } if (w.r.short > 0) { if (home) fill(g, id, ship, Math.ceil(w.r.short) + 2); else if (able(g, id, ship).dig) { abandon(g, id, ship); continue; } else dig(g, id, ship); if (way(g, id, ship, w.n.id).short > 0) continue; } send(g, id, ship, w.n.id); }
        fly(g, id, ship);
      }
      for (const [n, w] of Object.entries(s.works)) if (!w.make) { const L = makes(g, id, n).filter((x) => !(s.stores[n] || []).includes(x.id)); if (L.length) order(g, id, n, L[0].id); }
    }
    /** The part a computer people would build next for a ship of the plain kind, or null when it has all it needs. */
    function lacking(g, id) { const s = of(g, id), low = sys(g).low, have = [...s.pad, ...(s.stores[low] || []), ...s.ships.flatMap((x) => (stats(g, id, x).kits ? x.parts : []))], making = H.citiesOf(g, id).filter((c) => c.project && c.project.kind === 'part').map((c) => c.project.id), all = [...have, ...making], n = (x) => all.filter((y) => y === x).length, top = finest(g, id, 'engine'); if (!all.some((x) => partOf(g, x).slot === 'engine' && partOf(g, x).exhaust_km_s >= top.exhaust_km_s)) return top.id; if (n('tank') < 2) return 'tank'; if (!n('rover')) return 'rover'; if (!all.some((x) => partOf(g, x).works)) return 'works_kit'; if (!n('drill')) return 'drill'; if (s.techs.includes('long_stay') && !n('crew_module') && Object.keys(s.works).length > 1) return 'crew_module'; return null; }
    return { sys, of, partOf, techOf, did, perk, shipOf, stats, holder, held, fieldCost, lacks, line, seek, learn, pads, groundParts, partCost, liftCost, launch, abandon, shipLimit, assemble, docked, fit, fill, rest, way, send, fly, nameOf, able, survey, digs, dig, unpack, makes, order, speed, yields, income, begin, score, think, lacking };
  }
  return { system, shape, burnFuel, fuelFor, route, richness, fresh, put, join, BURNS };
});
