// Wonders and pioneers (openspec change wonders-and-pioneers). Wonders and space colonies make renown, renown draws people of
// note, and each of them makes one thing better near where they stay: a city, a unit, a ship, or a works in space.
(function (root, make) { const node = typeof module === 'object'; const F = make(node ? require('./core.js') : root.EXO); if (node) module.exports = F; else root.FOLK = F; })(this, (C) => {
  'use strict';
  const DO = { come: (p, id, kind, name) => { p.folk.push({ id, kind, name, at: null, ready: 0 }); }, post: (p, id, t, at, ready) => { Object.assign(p.folk.find((f) => f.id === id), { at: { t, id: at }, ready }); } };
  const put = (p, [what, ...a]) => { p.folk = p.folk || []; DO[what](p, ...a); };
  function join(H) {
    const D = (g) => g.data.pioneers, wonders = (g) => g.data.wonders.wonders, wonder = (g, id) => wonders(g).find((w) => w.id === id), did = (g, id, ...a) => { H.act(g, 'folk', id, ...a); put(g.players[id], a); };
    const kindOf = (g, f) => D(g).kinds.find((k) => k.id === f.kind), folk = (g, id) => g.players[id].folk || [];

    // ---- Wonders. `g.wonders` says which city each stands in
    /** Count again whose wonders are whose: a wonder goes with its city. */
    function crown(g) { for (const p of g.players) { const L = Object.entries(g.wonders || {}).filter(([, c]) => { const x = g.cities.find((y) => y.id === c); return x && x.owner === p.id; }).map(([w]) => w); p.marvels = L; } }
    /** Wonders a city could start now, with who else is known to be on it left out: that is the race. */
    const open = (g, id) => (g.setup.wild ? wonders(g).filter((w) => !(w.id in (g.wonders || {})) && g.players[id].tech.has(w.tech)) : []);
    function finish(g, c, w) { g.wonders = { ...g.wonders, [w]: c.id }; H.act(g, 'wonder', c.owner, w, c.id); crown(g); const it = wonder(g, w); for (const p of g.players) if (!p.wild && !p.out) H.say(g, p.id, p.id === c.owner ? `${c.name} finished ${it.name}` : p.met.includes(c.owner) ? `${H.faction(g, c.owner).name} finished ${it.name}` : `${it.name} was finished far away`, p.id === c.owner || p.known.has(c.k) ? c.k : null, 'city'); H.wish(g, c.owner, 'wonder'); for (const o of g.cities) if (o !== c && o.project && o.project.kind === 'wonder' && o.project.id === w) { o.project = null; o.rest = false; } }

    // ---- Renown, and who it draws
    /** Renown a turn: wonders, arcologies, works and colonies in space, a friendly Lyceum. */
    function renown(g, id) {
      const R = D(g).renown, s = g.players[id].space; let n = (g.players[id].marvels || []).length * g.data.wonders.renown + H.citiesOf(g, id).reduce((a, c) => a + c.districts.filter((o) => o.id === 'arcology').length, 0) * R.arcology;
      if (s) { const more = H.Sky.perk(g, id).colony_renown; n += H.Sky.towns(g, id).length * (R.colony + more); n += Object.keys(s.works).length * R.works; for (const k of Object.values(s.stations || {})) n += k ? (R.colony + more) : R.station; for (const k of Object.keys(s.works)) n += at(g, id, 'works', +k).reduce((a, x) => a + (x.works.renown || 0), 0); } return n + H.gift(g, id, 'renown');
    }
    const need = (g, id) => { const p = g.players[id]; return D(g).renown_first + D(g).renown_step * ((p.came || 0)); };
    /** The kinds a people may choose between when someone comes: the same three for the same game and number. */
    function choices(g, id) { const L = D(g).kinds.map((k, i) => [C.hash(g.players[id].came || 0, id, i, g.setup.seed), k]).sort((a, b) => a[0] - b[0]).map((x) => x[1]); return L.slice(0, D(g).offer); }
    /** Take in a pioneer of a kind. They start in the capital. */
    function welcome(g, id, kind) { const p = g.players[id]; if (!p.calls) return null; const n = g.next++, pick = (L, s) => L[Math.floor(C.hash(n, id, s, g.setup.seed) * L.length)]; p.calls--; p.came = (p.came || 0) + 1; did(g, id, 'come', n, kind, `${pick(D(g).first, 3)} ${pick(D(g).last, 4)}`); const f = folk(g, id).find((x) => x.id === n); home(g, id, f, true); return f; }
    /** Send a pioneer somewhere: 'city', 'unit', 'ship' or 'works'. It takes them a few turns to settle in. */
    function post(g, id, f, t, at_) { if (f.at && f.at.t === t && f.at.id === at_) return; did(g, id, 'post', f.id, t, at_, g.turn + D(g).move_turns); }
    function home(g, id, f, quick) { const L = H.citiesOf(g, id), c = L.find((x) => x.capital) || L[0]; if (c) did(g, id, 'post', f.id, 'city', c.id, g.turn + (quick ? 0 : D(g).move_turns)); else f.at = null; }
    /** Bring home whoever stayed with something that is gone. */
    function tidy(g, id) { const s = g.players[id].space; for (const f of folk(g, id)) { const a = f.at, ok = a && (a.t === 'city' ? H.citiesOf(g, id).some((c) => c.id === a.id) : a.t === 'unit' ? H.unitsOf(g, id).some((u) => u.id === a.id) : a.t === 'ship' ? s && s.ships.some((x) => x.id === a.id) : s && a.id in s.works); if (!ok) home(g, id, f); } }
    /** The bonuses of the pioneers settled in at a place. */
    const at = (g, id, t, n) => folk(g, id).filter((f) => f.at && f.at.t === t && f.at.id === n && f.ready <= g.turn).map((f) => kindOf(g, f)).filter((k) => k[t]);
    /** What pioneers near a city add to it: { food: 0.2, build: -0.2 }. Two of a kind do not add up. */
    function near(g, c) { const out = {}, L = folk(g, c.owner); if (!L.length) return out; for (const f of L) { if (!f.at || f.at.t !== 'city' || f.ready > g.turn) continue; const o = g.cities.find((x) => x.id === f.at.id), k = kindOf(g, f); if (!o || !k.city || C.distance(H.tile(g, o), H.tile(g, c)) > D(g).near_hexes) continue; for (const [y, v] of Object.entries(k.city)) out[y] = Math.abs(v) > Math.abs(out[y] || 0) ? v : out[y]; } return out; }

    function begin(g, id) { const p = g.players[id]; tidy(g, id); p.renown = (p.renown || 0) + renown(g, id); const n = need(g, id); if (!p.calls && p.renown >= n) { p.renown -= n; p.calls = 1; H.say(g, id, 'Someone of note wants to join you', null, 'pioneer'); } }
    /** A computer people take whoever helps most and put them where they work. */
    function think(g, id) {
      const p = g.players[id]; if (p.calls) { const L = choices(g, id), have = new Set(folk(g, id).map((f) => f.kind)); welcome(g, id, (L.find((k) => !have.has(k.id)) || L[0]).id); } const s = p.space, cs = H.citiesOf(g, id);
      for (const f of folk(g, id)) { const k = kindOf(g, f); if (f.kind === 'prospector' && s && s.ships[0] && f.at && f.at.t !== 'ship') post(g, id, f, 'ship', s.ships[0].id); else if (k.unit && !k.city && f.at && f.at.t === 'city') { const u = H.unitsOf(g, id).find((x) => H.kindOf(g, x.kind).role === 'Scout'); if (u) post(g, id, f, 'unit', u.id); } else if (k.city && f.at && f.at.t === 'city' && cs.length > 2) { const sum = (c) => cs.filter((o) => C.distance(H.tile(g, o), H.tile(g, c)) <= D(g).near_hexes).length, now = cs.find((c) => c.id === f.at.id), best = cs.slice().sort((a, b) => sum(b) - sum(a) || a.id - b.id)[0]; if (now && sum(best) > sum(now) + 1) post(g, id, f, 'city', best.id); } }
    }
    return { wonders, wonder, open, finish, crown, renown, need, choices, welcome, post, folk, at, near, begin, think, kindOf };
  }
  return { put, join };
});
