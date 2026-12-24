// Everyone who is not one of the seven factions (openspec change wild-and-free): raiders in camps, and free cities. Each is a player like
// any other, marked `wild`, so fights, sight and borders treat them as they treat everyone. No drawing here.
(function (root, make) { const node = typeof module === 'object'; const W = make(node ? require('./core.js') : root.EXO); if (node) module.exports = W; else root.WILD = W; })(this, (C) => {
  'use strict';
  /** The factions the wild players belong to, shaped like those in data/factions.json. */
  function peoples(data) {
    if (!data.wild) return []; const R = data.wild.raiders, plain = (o) => ({ mods: { strain: 1 }, belief: o.line, ...o, leader: { name: o.name, title: o.trade || '' } });
    return [plain({ ...R, id: 'raiders', wild: 'raiders' }), ...data.wild.cities.map((c) => plain({ ...c, short: c.name, wild: 'free' }))];
  }
  function join(H) {
    const D = (g) => g.data.wild, raiders = (g) => g.players.find((p) => p.wild === 'raiders'), frees = (g) => g.players.filter((p) => p.wild === 'free' && !p.out), isRaider = (g, id) => g.players[id].wild === 'raiders', level = (g) => D(g).raiders.levels[g.setup.level];
    const roll = (g, a, b) => C.hash(g.turn, a, C.fork(11, b), g.setup.seed), dry = (t) => !t.out && !t.liquid && t.kind !== 'peak';

    /** Put them on the map once the factions have landed. `taken` are the hexes the factions start on. */
    function settle(g, taken) {
      const W = g.setup.wild; if (!W) return; g.camps = []; g.bond = {}; g.wants = {}; const size = H.landSizes(g), order = D(g).cities.map((c, i) => [C.hash(i, 5, 2, g.setup.seed), c]).sort((a, b) => a[0] - b[0]).map((x) => x[1]), add = (faction, wild) => { const p = H.person(g, g.players.length, faction, false); p.wild = wild; g.players.push(p); return p; };
      add('raiders', 'raiders'); const spots = g.map.list.filter((t) => dry(t) && t.kind !== 'ice' && t.col > 1 && t.row > 1 && t.col < g.map.cols - 2 && t.row < g.map.rows - 2 && size.get(t.k) > 5), held = [...taken];
      for (const f of order.slice(0, W.free)) { let best = null, top = -1e9; for (const t of spots) { const far = Math.min(...held.map((o) => C.distance(o, t))); if (far < D(g).free.apart_hexes) continue; const v = H.siteScore(g, t, 0) + Math.min(far, 12) * 0.6; if (v > top) { top = v; best = t; } } if (!best) break; held.push(best); const p = add(f.id, 'free'), c = H.raise(g, p.id, f.name, best, 0); for (const d of ['works', 'hydro']) { const b = H.bestSpot(g, c, d); if (b) H.grow(g, c, d, b.t); } guard(g, p.id, c); }
      for (let i = 0; i < W.camps; i++) camp(g, held);
    }
    const guard = (g, id, c) => { const like = D(g).cities.find((x) => x.id === g.players[id].faction).like, k = [...g.kinds.values()].find((x) => x.faction === like && x.role === 'Line'), u = H.spawn(g, id, k.id, H.tile(g, c)); if (u) u.guard = 1; return u; };
    /** Pitch a camp out of everyone's sight, away from cities and other camps. */
    function camp(g, far = []) {
      const R = D(g).raiders, id = raiders(g).id, L = g.map.list.filter((t) => dry(t) && !t.site && !g.land.has(t.k) && !g.units.some((u) => u.k === t.k) && !g.players.some((p) => !p.wild && p.seen.has(t.k)) && g.camps.every((c) => C.distance(t, H.tile(g, c)) >= R.apart_hexes) && g.cities.every((c) => C.distance(t, H.tile(g, c)) >= 5) && far.every((o) => C.distance(t, o) >= 5));
      if (!L.length) return null; const t = L[Math.floor(roll(g, g.next, 'camp') * L.length)], c = { id: g.next++, k: t.k, due: g.turn + R.first_turn - 6 + Math.floor(roll(g, g.next, 'due') * 8) }; g.camps.push(c); H.act(g, 'camp', id, t.k); raid(g, c); return c;
    }
    /** One more raider comes out of a camp, in whatever machine they have taken by then. */
    function raid(g, c) { const ages = D(g).raiders.ages.filter((a) => a.from_turn <= g.turn), L = ages[ages.length - 1].kinds.filter((k) => H.canStand(g, raiders(g).id, H.kindOf(g, k).drive, H.tile(g, c))); if (!L.length) return null; const u = H.spawn(g, raiders(g).id, L[Math.floor(roll(g, c.id, 'kind') * L.length)], H.tile(g, c)); if (u) u.camp = c.id; return u; }
    /** Someone who is not a raider stands in a camp: it burns, and they take what was in it. */
    function burn(g, u) { const c = (g.camps || []).find((x) => x.k === u.k); if (!c || isRaider(g, u.owner)) return; g.camps = g.camps.filter((x) => x !== c); H.act(g, 'burn', u.owner, c.k); const p = g.players[u.owner], Z = D(g).raiders.prize, n = Math.round(Z.energy + Z.energy_per_turn_number * g.turn); if (p.wild) return; p.energy += n; p.prog += Z.science; H.say(g, p.id, `Raider camp burned: ${n} energy and ${Z.science} science`, c.k, 'city'); wish(g, p.id, 'camp'); }

    // ---- Free cities: standing, gifts and wants
    const key = (free, id) => `${free}|${id}`, standing = (g, free, id) => (g.bond || {})[key(free, id)] || 0, lift = (g, free, id, n) => { g.bond[key(free, id)] = C.clamp(standing(g, free, id) + n, 0, 100); };
    /** Who a free city counts as its best friend: the highest standing past `ally`, or null. */
    function ally(g, free) { let best = null; for (const p of g.players) if (!p.wild && !p.out) { const s = standing(g, free, p.id); if (s >= D(g).free.ally && (best === null || s > standing(g, free, best))) best = p.id; } return best; }
    /** What free cities give a people of one yield each turn. */
    function gift(g, id, what) { let n = 0; if (!g.bond) return 0; for (const f of frees(g)) { const v = D(g).cities.find((c) => c.id === f.faction).gives[what]; if (v && !H.atWar(g, id, f.id) && standing(g, f.id, id) >= D(g).free.friend) n += v * (ally(g, f.id) === id ? 2 : 1); } return Math.round(n * (what === 'renown' || what === 'data' ? 1 : 1 + g.turn / D(g).free.gift_grows_every_turns) * 10) / 10; }
    function give(g, id, free) { const F = D(g).free, p = g.players[id]; if (p.energy < F.gift_energy || H.atWar(g, id, free)) return false; p.energy -= F.gift_energy; H.act(g, 'gift', id, free, F.gift_energy); lift(g, free, id, F.gift_standing); return true; }
    /** A people did something a free city may have asked for. */
    function wish(g, id, what) { if (!g.wants) return; for (const f of frees(g)) { const w = g.wants[f.id]; if (!w || w.what !== what || w.until < g.turn || (w.done || []).includes(id) || !g.players[id].met.includes(f.id)) continue; w.done = [...(w.done || []), id]; lift(g, f.id, id, D(g).free.want_standing); H.say(g, id, `${H.faction(g, f.id).name} is grateful`, null, 'peace'); } }
    function want(g, f) { const w = g.wants[f.id]; if (w && w.until >= g.turn) return; const L = ['camp', 'ruin', ...(g.turn > 60 ? ['wonder', 'launch'] : []), ...(g.turn > 100 ? ['claim'] : [])], what = L[Math.floor(roll(g, f.id, 'want') * L.length)]; g.wants[f.id] = { what, until: g.turn + D(g).free.want_turns, done: [] }; }
    /** Once a round: standing fades, camps come back in the dark. */
    function round(g) { if (!g.camps) return; for (const k of Object.keys(g.bond)) g.bond[k] = Math.max(0, g.bond[k] - D(g).free.fade); const R = D(g).raiders; if (g.camps.length < g.setup.wild.camps && g.turn % R.back_every_turns === 0 && g.turn < R.last_new_turn) camp(g); }

    // ---- Their turns
    /** A computer people keep one free city sweet when they have energy to spare. */
    function court(g, id) { const p = g.players[id]; if (!g.bond || p.energy < 160) return; const f = frees(g).filter((x) => p.met.includes(x.id) && !H.atWar(g, id, x.id) && standing(g, x.id, id) < 90).sort((a, b) => standing(g, b.id, id) - standing(g, a.id, id) || a.id - b.id)[0]; if (f) give(g, id, f.id); }
    function* think(g, id) { if (isRaider(g, id)) yield* ride(g, id); else yield* keep(g, id); }
    function* keep(g, id) {
      const p = g.players[id], F = D(g).free, c = H.citiesOf(g, id)[0]; if (!c) return; want(g, p); if (g.turn % F.grow_every_turns === 0) { const d = F.grow[(g.turn / F.grow_every_turns - 1) % F.grow.length], b = H.bestSpot(g, c, d); if (b && c.districts.length < 7) H.grow(g, c, d, b.t); }
      const men = H.unitsOf(g, id); if (men.length < F.guards + (g.turn > 90 ? 1 : 0) && g.turn % F.guard_every_turns === id % F.guard_every_turns) guard(g, id, c); for (const u of men) { if (!g.units.includes(u)) continue; const hit = H.bestAttack(g, u, u.k === c.k); if (hit) { const r = H.attack(g, u, hit.b); if (r) { yield { t: 'fight', ...r }; continue; } } if (u.k !== c.k && !H.unitAt(g, c)) { const e = H.go(g, u, H.tile(g, c)); if (e) yield e; } else if (C.distance(H.tile(g, u), H.tile(g, c)) > 2) { const e = H.approach(g, u, H.tile(g, c), 2); if (e) yield e; } else if (!u.guard) u.guard = 1; }
      const E = p.met.filter((q) => !g.players[q].wild && standing(g, id, q) >= F.friend && !H.atWar(g, id, q)), gives = D(g).cities.find((x) => x.id === p.faction).gives; if (gives.soldier_every_turns) for (const q of E) { const every = Math.round(gives.soldier_every_turns / (ally(g, id) === q ? 2 : 1)), home = H.citiesOf(g, q)[0]; if (g.turn % every === 0 && home) { const f = g.players[q].faction, k = [...g.kinds.values()].find((x) => x.faction === f && x.role === 'Line'); if (H.spawn(g, q, k.id, H.tile(g, home))) H.say(g, q, `${H.faction(g, id).name} sends a ${k.name}`, home.k, 'built'); } }
    }
    /** Raiders: one stays with each camp, the rest go for whoever is near. One that reaches a city with nobody on guard robs it and is gone. */
    function* ride(g, id) {
      const R = D(g).raiders, L = level(g); for (const c of g.camps) if (g.turn >= c.due && H.unitsOf(g, id).filter((u) => u.camp === c.id).length < 1 + L.roam) { c.due = g.turn + L.every + Math.floor(roll(g, c.id, 'next') * 4); raid(g, c); }
      const stay = new Set(); for (const c of g.camps) { const u = H.unitsOf(g, id).find((x) => x.k === c.k); if (u) stay.add(u); }
      for (const u of H.unitsOf(g, id)) {
        if (!g.units.includes(u)) continue; const hit = H.bestAttack(g, u, stay.has(u)); if (hit) { const r = H.attack(g, u, hit.b); if (r) { yield { t: 'fight', ...r }; continue; } } if (stay.has(u) || g.turn < R.first_turn) continue; const me = H.tile(g, u), prey = g.cities.filter((c) => C.distance(H.tile(g, c), me) <= R.far_hexes).sort((a, b) => C.distance(H.tile(g, a), me) - C.distance(H.tile(g, b), me) || a.id - b.id)[0];
        if (prey && C.distance(H.tile(g, prey), me) > 1) { const e = H.approach(g, u, H.tile(g, prey), 1); if (e) yield e; } else if (!prey) { const near = g.map.near(me).filter((t) => dry(t) && H.roomFor(g, u, t) && H.canStand(g, id, H.kindOf(g, u.kind).drive, t)), t = near[Math.floor(roll(g, u.id, 'roam') * near.length)]; if (t) { const e = H.go(g, u, t); if (e) yield e; } }
        if (prey && g.units.includes(u) && C.distance(H.tile(g, prey), H.tile(g, u)) === 1 && !g.units.some((x) => x.k === prey.k && x.owner === prey.owner && H.armed(g, x))) { const p = g.players[prey.owner], n = Math.min(R.loot_energy, Math.floor(p.energy)); p.energy -= n; H.act(g, 'rob', id, prey.id, n); H.say(g, p.id, `Raiders robbed ${prey.name}: ${n} energy gone`, prey.k, 'bad'); H.drop(g, u); }
      }
    }
    return { settle, raiders, frees, isRaider, burn, standing, ally, gift, give, wish, round, court, think };
  }
  return { peoples, join };
});
