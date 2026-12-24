// The game screen (openspec change full-turn): draws what lib/game.js decides, and turns taps into its orders. No rule lives
// here. Nothing 3D runs until a game is started.
'use strict';
const { el, icon } = UI, D = EXO_DATA, G = GAME, T = D.game, W = D.combat, TUNE = D.movement, facs = D.factions.factions, worlds = D.worlds.worlds, classes = D.world_classes.classes;
UI.top('Exoplanet', `
<p>A whole game, from landing to an ending, against one to three computer factions. This is the first draft to play. It saves itself in this browser after every order.</p>
<h3>The menu</h3><p>Continue goes back to your last game. Load holds the copies you save and the last state of each game you left, all in this browser only. Playtests to watch are there too. Multiplayer is a draft of the screen: rooms are not built yet.</p>
<h3>Your first turns</h3><p>Pick your colony unit and press Found. Your first city starts with a free Works. Then choose what the city builds and what to research. Send the scout out with Explore. The round key bottom right always takes you to the next thing that waits for you, and ends the turn when nothing does.</p>
<h3>Units</h3><div class="scroll"><table>
<tr><td><b>Move</b></td><td>Click a unit, then right click a hex to plan its move. The unit is put down, so you can click other things. Right click the same hex again to go now. On a touch screen, press Move and tap the hex, then tap it again to go now. To change a plan, pick the unit again. Blue hexes are its next move: this turn, or the next one when it has no moves left. Point at any hex to see the way and the turns. A plan left alone is walked at End turn, over as many turns as it takes.</td></tr>
<tr><td><b>Attack</b></td><td>At war, right click an enemy to see the odds, and again to attack. On a touch screen, press Move and tap the enemy twice.</td></tr>
<tr><td><b>Pass, Sleep, Guard</b></td><td>Pass skips this turn. Sleep skips every turn until a new enemy is in sight. Guard does the same without waking, and gives cover: 25%, then 50%.</td></tr>
<tr><td><b>Sharing a hex</b></td><td>One soldier to a hex. A colony unit may share it. Tap a name to pick that unit.</td></tr></table></div>
<h3>Cities</h3><div class="scroll"><table>
<tr><td><b>Building</b></td><td>A city builds one thing at a time. A district needs a hex: the best one is marked gold. Automate hands the choice to the city.</td></tr>
<tr><td><b>People</b></td><td>Each district needs one person to work it, except a Habitat or a Garden. With too few people the city works the ones it needs most, and the rest are ringed gray. Food and housing bring more people.</td></tr>
<tr><td><b>On water</b></td><td>With Sealed Hulls, any people can found and build on shallow water. The Tidewrights can from the start, and get more food there.</td></tr>
<tr><td><b>Defending</b></td><td>Only a unit inside defends a city. An empty one is taken by whoever walks in. Each enemy soldier beside a city, past the first, takes ${Math.round(T.city.siege_cover_lost * 100)}% of the cover the city gives.</td></tr>
<tr><td><b>Energy</b></td><td>Pays for units past the free ones. It can also finish a build, or buy research.</td></tr></table></div>
<h3>Undo, the log and the flat map</h3><div class="scroll"><table>
<tr><td><b>Undo, Redo</b></td><td>Takes back orders of this turn, one at a time. A fight, a ruin, anything that brought a new hex into sight and End turn stay done, and so does all before them.</td></tr>
<tr><td><b>Log</b></td><td>Every turn so far, with what happened in it. Slide back and watch the map as you knew it then. The game itself stays where it is.</td></tr>
<tr><td><b>Flat</b></td><td>The same map as flat hexes with icons. Everything works in it, and it asks far less of a phone. Fights are settled at once.</td></tr></table></div>
<h3>Winning</h3><p>Be the last people standing, or reach your faction's own ending. Tap your emblem to see it. On turn ${T.last_turn} the best score wins.</p>
<h3>Computer factions</h3><p>They play by your rules and see only what their units see. Calm and Fierce change what their cities make and how soon they fight.</p>
<h3>Not in it yet</h3><p>The leaders moving and speaking, sound, events and hazards, the council, roads, trade routes, and most of the units' special rules. A unit shows its rule only when it works.</p>
<h3>Controls</h3><p>Drag to pan, wheel or pinch to zoom. The view never turns: it looks further down as you zoom out. M: flat map. U: undo. Shift U: redo. L: log. Enter: next, or end turn. N or Tab: next unit. Space: go now, attack, or skip a fight. B: found a city. P: pass. Z: sleep. G: guard. X: explore. C or Esc: cancel. R: research. V: close up. Q: slow.</p>`);
if (/\.(github\.io|fly\.dev)$/.test(location.hostname)) document.querySelector('#top a').remove(); // the tracker is the owner's own page
const shelf = (name) => ({ read() { try { return localStorage.getItem(name); } catch (e) { return null; } }, write(s) { try { if (s) localStorage.setItem(name, s); else localStorage.removeItem(name); } catch (e) { /* storage blocked: the game lasts as long as the page */ } } }), keep = shelf('exoplanet.game'), keepLog = shelf('exoplanet.log'), keepFlat = shelf('exoplanet.flat');
let g = null, me = 0, S, cam, land, lab, F, mat, pieces = new Map(), wrecks = [], builds = new Map(), sel = null, city = null, placing = null, aim = null, hover = null, busy = false, run = 0, idle = [], view = null, last = null, close = false, slow = false, unread = [], steps = [], hexes = new Map(), flat = null, flatOn = keepFlat.read() === '1', past = null, marks = [], ways = [], ver = 0, tape = null, sent = null, moving = null, touch = matchMedia('(pointer: coarse)').matches; /** `tape` is the playtest being watched: a game nobody is playing, never saved. */
/** Whether the flat map is up. A replay has a switch of its own and opens in 3D. */
const isFlat = () => (past ? past.flat : flatOn);
const facOf = (id) => G.faction(g, id), color = (id) => facOf(id).colors.accent, stage = document.getElementById('stage'), tileOf = (o) => g.map.tiles.get(o.k), mine = (o) => o.owner === me, seen = (k) => g.players[me].seen.has(k), known = (k) => g.players[me].known.has(k);

const nameOf = (f) => f.leader.name.split(' ')[0], facePic = (f) => el('img', { src: `people/${f.id}.webp`, alt: '' }), bust = (f) => el('figure.bust', { style: `--c:${f.colors.accent}` }, facePic(f), el('figcaption', {}, nameOf(f)));

// ---- The menu and its screens are in menu.js
/** Open the saved game. Null when there is none, or it is too old to read. */
function resume() { const text = keep.read(), s = text && G.load(text, D); if (!s) return null; G.loadLog(s, keepLog.read()); return open(s).then(() => true); }

// ---- Addresses: every screen has its own (#game, #flat, #city-3, #research, #factions, #log-45, #playtests, #watch-ada-82), so Back, a refresh and a link all work
const place = () => (screen || !g ? (pageAt === 'playtests' ? 'playtests' : shown || 'menu') : past ? (tape ? `watch-${tape.id}-` : 'log-') + past.live.log[past.i].n : pageAt || (city ? 'city-' + city.id : isFlat() ? 'flat' : 'game'));
let pageAt = null, due_ = 0, going = 0;
/** Put the address of what is on screen in the bar, once things have settled. A new turn of the same replay takes the old one's place. */
function here() { clearTimeout(due_); due_ = setTimeout(() => { if (going) return; const now = place(), was = location.hash.slice(1); if (now === (was || 'menu')) return; try { if (/^(log|watch)-/.test(now) && now.replace(/\d+$/, '') === was.replace(/\d+$/, '')) history.replaceState(null, '', '#' + now); else location.hash = now; } catch (e) { /* a frame that keeps its address: the game does without */ } }, 0); }
/** Go to an address. One that no longer leads anywhere ends at the nearest screen that does. */
async function visit(name) {
  const [kind, a, b] = name.split('-'); going++;
  try {
    if (kind === 'watch') { const x = D.playtests.games.find((t) => t.id === a && t.end); if (x) { if (!(tape && past && tape.id === a)) { if (past) closePast(true); await watch(x); } if (past) turnTo(at_(b)); return; } }
    if (tape) closePast(true); if (kind === 'playtests') { loadScreen(); playtests(); return; } if (shutTop) shutTop(); if (!kind || kind === 'watch' || SCREENS[kind]) { (SCREENS[kind] || menu)(); return; }
    if (!g && !(await resume())) { menu(); return; } if (screen) unscreen(); if (past && kind !== 'log') closePast(); if (kind !== 'city' && city) { city = placing = null; }
    if (kind === 'log') { if (past) turnTo(at_(a)); else openPast(Math.max(0, g.log.findIndex((r) => r.n === +a))); } else if (kind === 'research') research(); else if (kind === 'factions') people(); else if (kind === 'city') { const c = g.cities.find((x) => x.id === +a && mine(x)); if (c) { open_(c); look(tileOf(c)); } } else if ((kind === 'flat' || kind === 'game') && flatOn !== (kind === 'flat')) setFlat(kind === 'flat');
    if (!past) refresh();
  } finally { going--; here(); }
}
const at_ = (n) => Math.max(0, past.live.log.findIndex((r) => r.n === +n));
addEventListener('hashchange', () => { const to = location.hash.slice(1) || 'menu'; if (to === place()) return; if (busy) { history.replaceState(null, '', '#' + place()); return; } visit(to); });
// ---- Playtests: whole games already played, watched in the log
const HOW = { last: 'the last people standing', score: 'best score at the last turn', out: 'the last city fell' };
function playtests() {
  page('Playtests', el('div', {}, el('p.dim', {}, 'Whole games a computer playtester played on this page.'), el('div.scroll.tapes', {}, D.playtests.games.filter((x) => x.end).map((x) => { const f = facs.find((y) => y.id === x.setup.faction), w = facs.find((y) => y.id === x.end.winner); return el('button.tape', { style: `--c:${f.colors.accent}`, onclick: () => watch(x) }, facePic(f), el('span', {}, el('b', {}, `${nameOf(f)}, ${x.setup.world}`), el('small', {}, `${x.end.turn} turns. ${x.end.won ? 'Won' : w ? `Lost to ${nameOf(w)}` : 'Lost'}: ${HOW[x.end.how] || T.endings[(w || f).id].name}`))); }))));
}
/** Open a recorded game at its first turn and play it through. The player's own save is left alone. */
async function watch(x) {
  if (shutTop) shutTop(); if (!(window.WATCH || {})[x.id]) { const s = el('script', { src: `lib/watch/${x.id}.js${window.HOT ? HOT.v : ''}` }); await new Promise((ok) => { s.onload = s.onerror = ok; document.head.append(s); }); } const rec = (window.WATCH || {})[x.id]; if (!rec) { UI.toast('That game could not be opened'); return; }
  tape = { ...x, did: rec.did }; const game = G.create(D, rec.setup); game.log = rec.log; game.over = { winner: Math.max(0, rec.setup.factions.indexOf(x.end.winner)), how: x.end.how }; await open(game, true);
}
/** The setup a new game starts from: rivals are drawn from the map's own number, so a map is always the same game. */
function setup() {
  const w = worlds.find((x) => x.name === pickUp.world), s = T.sizes[pickUp.size], seed = w.setting.seed + (pickUp.map - 1) * 7919, R = EXO.rng(EXO.fork(seed, 'rivals')), pool = facs.map((f) => f.id).filter((f) => f !== pickUp.faction), others = []; while (others.length < s.rivals) others.push(pool.splice(Math.floor(R() * pool.length), 1)[0]);
  return { world: w.name, seed, cols: s.cols, rows: s.rows, level: pickUp.level, factions: [pickUp.faction, ...others], human: 0 };
}

// ---- Opening a game: grow the ground, stand everyone on it
async function open(game, taped) {
  if (!taped) tape = null;
  const n = ++run, wait = el('div', { id: 'wait' }, `Growing ${game.w.name}`); document.body.append(wait); await new Promise((ok) => setTimeout(ok, 60)); if (n !== run) { wait.remove(); return; }
  g = game; me = Math.max(0, g.setup.human); idle = []; view = null; last = null; sel = city = placing = aim = hover = null; busy = false; unread = []; steps = []; undos = []; redos = []; stuck = ''; hexes.clear(); past = null; logBox.hidden = logBar.hidden = true; if (cam) showFlat();
  if (!S) { S = World3D.stage(stage, frame, { rest: 20 }); S.paused = true; } S.paused = true; for (const p of pieces.values()) S.scene.remove(p.g); for (const p of wrecks) S.scene.remove(p.g); for (const b of builds.values()) { S.scene.remove(b.m); b.m.geometry.dispose(); } pieces.clear(); wrecks = []; builds.clear(); if (F) F.dispose(); if (land) land.dispose();
  land = World3D.build(S.scene, g.map, g.w, { grid: 0.26, step: UI.small() ? 0.22 : 0.15 }); F = Fight3D.create(S.scene, land, g.map.cls, W, null, g.setup.seed);
  if (!cam) { cam = World3D.camera(S.renderer.domElement, g.map, tap); cam.onOrder = send; stage.addEventListener('contextmenu', (e) => { e.preventDefault(); const b = e.target.closest('button'); if (b && !touch) { if (b.spot) send(b.spot()); else back(); } }); cam.min = 2.4; cam.max = 46; cam.onHover = (t) => { if (t !== hover && !UI.small()) { hover = t; paint(); } }; lab = World3D.labels(stage, cam); S.renderer.domElement.addEventListener('pointerdown', () => { if (view) { if (view.out) view = null; else view.to = null; bare(true); } }); S.renderer.domElement.setAttribute('aria-label', 'Map'); flat = Flat.create(stage, cam); setFlat(flatOn); }
  F.dispose(); F = Fight3D.create(S.scene, land, g.map.cls, W, cam, g.setup.seed); useOpts(); cam.map = g.map; mat = Build3D.material(land.uniforms, { lit: EXO.clamp(0.85 - (g.w.measured.starlight_earth ?? 0.3) * g.map.cls.clear_light * 0.45, 0.3, 0.8) });
  hud.hidden = false; UI.skin(facOf(me)); const home = G.citiesOf(g, me)[0] || G.unitsOf(g, me)[0]; if (home) Object.assign(cam, { x: tileOf(home).x, z: tileOf(home).z }); showFlat.dist = innerWidth < innerHeight ? 15 : 12; Object.assign(cam, { dist: flatOn ? flatDist() : showFlat.dist, goal: null, shiftY: 0 });
  if (tape) { if (screen) { screen.remove(); screen = shown = null; } wait.remove(); S.paused = false; window.MOCKUP_SCENE = S.scene; openPast(0); past.play = true; turnTo(0, true); return; }
  if (g.turn === 1 && !g.players[me].begun) { G.begin(g, me); g.players[me].begun = true; } if (screen) { screen.remove(); screen = shown = null; } sync(); wait.remove(); S.paused = false; window.MOCKUP_SCENE = S.scene; sel = null; if (g.over) finale(); else next(true); refresh();
}

// ---- Models: one for each unit and district the player can see
/** Where a unit stands on its hex: in the open yard of a city, or to one side when it shares. */
function spot(u) { const t = tileOf(u), town = g.cities.some((c) => c.districts.some((o) => o.k === u.k)), pal = g.units.some((o) => o !== u && o.k === u.k), side = pal ? (G.isCivil(G.kindOf(g, u.kind)) ? -0.36 : 0.30) : 0; return Object.assign(Object.create(t), { x: t.x + side, z: t.z + (town ? 0.46 : pal ? 0.12 : 0) }); }
function piece(u) {
  const age = G.age(g, u); let p = pieces.get(u.id); if (p) p.u = u; if (p && p.age === age && u.hp <= p.hp) return p; const was = p; if (p) S.scene.remove(p.g); const kind = G.kindOf(g, u.kind), m = Build3D.unitMaterial(land.uniforms, {}), f = facOf(u.owner), at = spot(u);
  p = { id: u.id, u, kind, f, mat: m, g: Units3D.build(kind.id, f, m, age, kind.drive !== D.units.units.find((x) => x.id === kind.id).drive), age, s: G.stat(g, u), t: at, at, hp: u.hp, side: u.owner === me ? 0 : 1, yaw: was ? was.yaw : (u.owner % 2 ? 2.6 : 0.5), path: [] }; p.g.scale.setScalar(1.0); p.g.userData.flying = kind.drive === 'air'; S.scene.add(p.g); pieces.set(u.id, p); Units3D.settle(p.g, at.x, at.z, p.yaw, land, kind.drive); F.enlist(p); float(p); return p;
}
let hull = null; /** What a land unit crosses liquid on: two sealed tubes under a deck. */
function float(p) {
  const need = p.at.liquid && !['hull', 'sub', 'air'].includes(p.kind.drive); if (!need) { if (p.float) p.float.visible = false; return; } if (p.float) { p.float.visible = true; return; }
  if (!hull) { const b = new Build3D.Builder(), grey = Build3D.col('#565f64'), dark = Build3D.col('#2c3337'); for (const z of [-0.26, 0.26]) b.tube([[-0.50, 0.06, z], [-0.40, 0.03, z], [0, 0.02, z], [0.40, 0.03, z], [0.54, 0.09, z]], 0.075, dark, Build3D.M.hull, 0.06, 12); b.loft([[-0.44, 0.075, 0.105, 0.30, 0.30, 0.01], [0.44, 0.075, 0.105, 0.30, 0.30, 0.01]], grey, Build3D.M.hull); hull = b; }
  p.float = Build3D.mesh(hull, mat); p.float.position.y = -0.08; p.g.add(p.float);
}
/** Bring the models in step with the game: new units, districts that changed, what is in sight. */
function sync() {
  const live = new Set(g.units.map((u) => u.id)); for (const [id, p] of pieces) if (!live.has(id) && !p.path.length) { F.clear(p); pieces.delete(id); }
  for (const u of g.units) { const p = piece(u), at = spot(u); p.s = G.stat(g, u); if (!p.path.length && !(F.busy && last && (p === last.a || p === last.b)) && (at.k !== p.at.k || at.x !== p.at.x || at.z !== p.at.z)) { p.t = p.at = at; Units3D.settle(p.g, at.x, at.z, p.yaw, land, p.kind.drive); } float(p); }
  const now = new Set(); for (const c of g.cities) { const f = facOf(c.owner); for (const o of c.districts) { if (!known(o.k)) continue; now.add(o.k); const t = tileOf(o), links = g.map.near(t).filter((n) => c.districts.some((x) => x.k === n.k)), sig = [o.id, o.level, f.id, ...links.map((l) => l.k)].join('|'), old = builds.get(o.k); if (old && old.sig === sig) continue; if (old) { S.scene.remove(old.m); old.m.geometry.dispose(); } land.clear(o.k, o.id === 'garden' ? 0.75 : o.id === 'dig' ? 0.25 : f.id === 'understory' ? 0.3 : 0); const m = City3D.district(o, t, g.map, f, links, land.height, mat, true); S.scene.add(m); builds.set(o.k, { sig, m }); } } for (const [k, b] of builds) if (!now.has(k)) { S.scene.remove(b.m); b.m.geometry.dispose(); builds.delete(k); land.regrow(k); }
  fog();
}
const inView = (p) => mine(p.u) || seen(p.at.k);
function fog() { land.visible(g.players[me].seen, g.players[me].known); for (const p of pieces.values()) p.g.visible = inView(p); land.stand(new Set([...pieces.values()].filter((p) => p.g.visible).map((p) => p.at.k))); }
/** Forget the wrecks of earlier fights. */
const sweep = () => { for (const p of wrecks) F.clear(p); wrecks = []; };

// ---- The frame
let drawn = 0;
function frame(t, dt, s) { if (!cam || !g) return; glide(dt); cam.update(dt, s.w, s.h, view ? view.y : 0); if (past) { replay(dt); if (past.flat) { flat.draw(pastView(), `p${past.i}`, s.w, s.h); return; } dt *= T.replay_rate; } if (!isFlat()) land.tick(t, cam, cam.dist); walkAll(dt); F.tick(dt, [...pieces.values(), ...wrecks]); tags(); lab.tick(s.w, s.h); if (isFlat()) flat.draw(liveView(), F.busy || [...pieces.values()].some((p) => p.path.length) ? t : ver, s.w, s.h); else land.render(s.renderer, s.scene, cam.cam); if (t - drawn > 0.12) { drawn = t; frameBox(); } }
function walkAll(dt) {
  for (const p of pieces.values()) {
    if (p.path.length) { const n = p.path[0], q = p.g.position, dx = n.x - q.x, dz = n.z - q.z, d = Math.hypot(dx, dz), da = ((Math.atan2(-dz, dx) - p.yaw + Math.PI * 3) % (Math.PI * 2)) - Math.PI, v = Math.abs(da) > 0.9 ? 0.8 : p.side ? 4.6 : 3.4, k = Math.min(d, v * dt); p.yaw += EXO.clamp(da, -dt * 8, dt * 8); Units3D.settle(p.g, q.x + (d ? dx / d : 0) * k, q.z + (d ? dz / d : 0) * k, p.yaw, land, p.kind.drive); p.g.userData.move(dt, v); if (d <= k + 0.01) { p.path.shift(); p.at = n; p.g.visible = inView(p); float(p); if (!p.path.length) { p.g.userData.move(0, 0); const done = p.done; p.done = null; if (done) done(); } } } else if (p.kind.drive === 'air' && p.see > 0 && p.g.visible && !F.busy) p.g.userData.move(dt, 1);
  }
}
/** Walk a model along hexes it has already crossed in the game. */
function stroll(p, trod) { if (!trod.length) return Promise.resolve(); const end = g.units.includes(p.u) ? spot(p.u) : trod[trod.length - 1]; p.path = [...trod.slice(0, -1), end.k === trod[trod.length - 1].k ? end : trod[trod.length - 1]]; p.t = p.path[p.path.length - 1]; return new Promise((ok) => { p.done = ok; }); }
/** Show one thing the game reports. What nobody of ours can see happens at once and unseen. */
async function show(e, quick) {
  const n = run; if (e.t === 'walk') { const p = piece(e.u); if (mine(e.u) || [e.from, ...e.trod.map((t) => t.k)].some(seen)) await stroll(p, e.trod); }
  else if (e.t === 'fight') {
    const a = pieces.get(e.a.id), b = pieces.get(e.b.id), open_ = mine(e.a) || mine(e.b) || (seen(b.at.k) && seen(e.a.k)); if (open_) { a.g.visible = b.g.visible = true; if (e.steps.length) await stroll(a, e.steps); if (n !== run) return; last = { a, b, out: e.out }; if (close && !isFlat()) closeUp(a, b); const over = F.play(a, b, arm(a), arm(b), e.out, e.n); if (isFlat()) F.finish(); refresh(); await over; if (n !== run) return; leave(); }
    for (const [p, u] of [[a, e.a], [b, e.b]]) { p.hp = u.hp; p.see = Math.max(0, u.hp); if (u.hp <= 0) { pieces.delete(u.id); if (open_) wrecks.push(p); else F.clear(p); } } if (e.city && e.a.hp > 0) await stroll(a, [tileOf(e.a)]);
  } if (n === run && !quick) sync();
}
const arm = (p) => W.weapons[W.units[p.kind.id]];

// ---- Close up, only when its key is on. The view goes straight in and never turns.
function closeUp(a, b) { if (!view) view = { home: { x: cam.x, z: cam.z, dist: cam.dist }, y: 0 }; const x = (a.at.x + b.at.x) / 2, z = (a.at.z + b.at.z) / 2, d = Math.hypot(b.at.x - a.at.x, b.at.z - a.at.z), dist = (d + 1.7) * (innerWidth < innerHeight ? 1.9 : UI.small() ? 1.15 : 1); view.to = { x, z, dist, y: Math.max(0, land.height(x, z)) + 0.28 }; view.out = false; const front = (p) => p.z - z > 0.7 && p.z - z < dist && Math.abs(p.x - x) < 0.8 + d * 0.5; land.stand(new Set([...[...pieces.values()].map((p) => p.at.k), ...g.map.list.filter((t) => !t.out && front(t)).map((t) => t.k)])); for (const p of pieces.values()) if (p !== a && p !== b && front(p.at)) p.g.visible = false; }
const bare = () => fog();
function leave() { if (view) { view.to = { ...view.home, y: 0 }; view.out = true; } }
function glide(dt) { if (!view || !view.to) return; const k = 1 - Math.exp(-dt * 5), o = view.to; for (const n of ['x', 'z', 'dist']) cam[n] += (o[n] - cam[n]) * k; view.y += (o.y - view.y) * k; if (view.out && Math.abs(cam.dist - o.dist) < 0.03 && Math.abs(view.y) < 0.02) view = null; }

// ---- Orders. Each goes through `doing`, which keeps what it takes to undo it, unless luck or something hidden came into it
const free = () => !busy && !past && !g.over;
let undos = [], redos = [], stuck = '', within = false;
function doing(fn) { if (within || !g) return fn(); if (busy) return undefined; within = true; const game = g, was = G.mark(g, me); try { return fn(); } finally { within = false; if (g === game) book(was); } }
function book(was) { const no = G.lasting(g, was); if (no) { undos = []; redos = []; stuck = no; } else if (G.save(g) !== was.text) { undos.push(was.text); if (undos.length > 40) undos.shift(); redos = []; stuck = ''; } tools(); }
/** Undo, or do again: the game goes back to a text of itself, and the view to what changed. */
function turnBack(from, to, none) {
  if (!free()) return; if (!from.length) { UI.toast(none); return; } const old = new Map(g.units.map((u) => [u.id, [u.k, u.goal, u.duty, u.passed].join()])), was = city && city.id, held = sel && sel.id; to.push(G.save(g)); G.restore(g, from.pop());
  const told_ = new Set(g.news.map((x) => x.turn + x.text)); unread = unread.filter((x) => told_.has(x.turn + x.text)); tell(); for (const u of g.units) { const p = pieces.get(u.id); if (p) { p.u = u; p.see = u.hp; p.sig = null; } } hexes.clear(); aim = placing = hover = null; city = g.cities.find((c) => c.id === was) || null; const hit = G.unitsOf(g, me).find((u) => old.get(u.id) !== [u.k, u.goal, u.duty, u.passed].join()); sel = city ? null : hit || g.units.find((u) => u.id === held) || null; sync(); if (hit && !city) look(tileOf(hit)); refresh(); offers();
}
const undo = () => turnBack(undos, redos, stuck || 'Nothing to undo'), redo = () => turnBack(redos, undos, 'Nothing to redo');
/** Go to whatever waits next: a unit with no orders. `quiet` leaves the view alone when it is already near. */
function next(quiet) { const L = G.waiting(g, me); if (!L.length) { if (!quiet) UI.toast('Every unit has its orders'); return false; } const i = L.indexOf(sel); pick(L[(i + 1) % L.length], true); return true; }
/** The words for giving an order, and which kind of pointer was used last. */
const press_ = () => (touch ? 'Tap' : 'Right click'); addEventListener('pointerdown', (e) => { touch = e.pointerType !== 'mouse'; }, true);
const inMove = () => !!moving && moving === sel;
function pick(u, go) { sel = u; sent = moving = null; city = placing = aim = null; if (go) look(tileOf(u)); refresh(); }
const look = (t) => { const w = cam.dist * 0.28; if (Math.abs(cam.x - t.x) > w || Math.abs(cam.z - t.z) > w * 0.7) cam.goal = { x: t.x, z: t.z }; };
/** After an order: carry on to the next unit when this one is done. */
function done() { moving = null; sync(); refresh(); if (g.over) { finale(); return; } if (sel && !G.waiting(g, me).includes(sel)) { const n = run, was = sel; setTimeout(() => { if (n === run && free() && sel === was && !aim && !document.querySelector('.modal')) { if (!next(true)) { if (!g.units.includes(sel)) sel = null; refresh(); } } }, 450); } }
async function go(u) { if (!free() || !u || !u.goal) return; if (u.left <= 0) { UI.toast('No moves left. It goes at End turn'); return; } const from = u.k, n = run; busy = true; const trod = bookAs(() => G.walk(g, u)); refresh(); if (trod && trod.length) await show({ t: 'walk', u, from, trod }); else UI.toast(trod && u.goal ? 'Others stand in the way. It waits' : 'The way is shut'); if (n !== run) return; busy = false; tell(); done(); }
/** Book an order given while the page is already busy showing it. */
const bookAs = (fn) => { if (within) return fn(); const was = G.mark(g, me), r = fn(); book(was); return r; };
async function strike(u, b) { if (!free()) return; const n = run; busy = true; aim = null; const e = bookAs(() => G.attack(g, u, b)); refresh(); if (e) await show({ t: 'fight', ...e }); if (n !== run) return; busy = false; if (e) { const A = G.kindOf(g, u.kind).name, B = G.kindOf(g, e.b.kind).name; UI.toast(e.b.hp <= 0 ? `${A} destroyed ${B}${e.city ? ' and took ' + e.city.name : ''}` : u.hp <= 0 ? `${A} was lost` : `${A} hit ${B} for ${e.out.toDef}${e.out.back ? `, and lost ${e.out.toAtt}` : ''}`); } if (!g.units.includes(sel)) sel = null; tell(); done(); }
function settle(u) { if (!free()) return; const no = G.foundRefusal(g, me, tileOf(u)); if (no) { UI.toast(no); return; } const c = doing(() => G.found(g, u)); if (!c) return; sel = null; city = c; sync(); done(); if (UI.small()) refresh(); }
function order(what) { doing(() => order_(what)); }
function order_(what) { const u = sel; if (!free() || !u) return; if (what === 'pass') { G.cancel(u, g); u.passed = true; G.act(g, 'pass', me, u.id); } else if (what === 'cancel') { G.cancel(u, g); aim = null; refresh(); return; } else G.duty(g, u, what); aim = null; done(); }
/** Step back out of whatever is in hand, one thing at a time: placing, an attack, a city, a planned way, then the unit itself. Escape and Cancel, and right click where it gives no order. `wake` also ends a standing order. */
function back(wake) {
  if (!g || !free()) return; const u = sel && g.units.includes(sel) ? sel : null; if (placing) placing = null; else if (aim) aim = null; else if (inMove()) moving = null; else if (city) city = null; else if (u && mine(u) && (u.goal || (wake && (u.duty || u.passed)))) { order('cancel'); hover = null; } else sel = null; hover = null; refresh();
}
function tap(t) { if (past) { tapPast(t); return; } doing(() => tap_(t)); }
/** What lies on a hex, for a click on it: my units, an enemy, a city I know of, and the unit in hand. */
function at(t) { const here = g.units.filter((u) => u.k === t.k && (mine(u) || seen(t.k))), own = here.filter(mine); return { own, foe: here.length && !own.length ? G.unitAt(g, t) : null, c: known(t.k) ? G.cityAt(g, t) : null, u: sel && g.units.includes(sel) ? sel : null }; }
/** Left click or a tap: pick what is there, and never move anything. A finger has no right click, so the Move key makes the next tap an order. */
function tap_(t) {
  if (!g || !t || t.out || !free()) return; if (placing) { const c = city, no = G.districtRefusal(g, c, placing, t); if (no) { UI.toast(no); return; } if (hover !== t) { hover = t; refresh(); return; } G.build(g, c, { kind: 'district', id: placing, k: t.k }); placing = null; hover = null; G.complete(g, c); sync(); refresh(); return; }
  const { own, foe, c, u } = at(t); if (inMove()) { if (u.k === t.k) back(); else send_(t); return; } if (touch && !u && goAgain(t)) return; sent = null;
  if (u && own.includes(u)) { const i = own.indexOf(u); if (i + 1 < own.length) pick(own[i + 1]); else if (c && mine(c)) open_(c); else if (own.length > 1) pick(own[0]); refresh(); return; }
  if (own.length) { pick(own[0]); return; }
  if (foe) { if (!G.atWar(g, me, foe.owner)) UI.toast(`At peace with ${facOf(foe.owner).name}. Tap their emblem to change that`); else if (u) UI.toast(touch ? 'Press Move, then tap the enemy' : 'Right click to attack'); return; }
  if (c && mine(c)) open_(c); else { sel = city = aim = hover = null; refresh(); }
}
/** Right click: the order for the unit in hand, planned at the first click and carried out at the second. With no unit in hand it steps back. */
function send(t) { if (past) return; if (!g || !free()) return; if (placing || city || !t || t.out) { back(); return; } if (!sel && !(sent && sent.goal === t.k)) return; if (sel && sel.k === t.k) { back(); return; } doing(() => send_(t)); }
function send_(t) {
  const { own, foe, c, u } = at(t); if (!u) { goAgain(t); return; } sent = null;
  if (foe && !G.atWar(g, me, foe.owner)) { UI.toast(`At peace with ${facOf(foe.owner).name}. Tap their emblem to change that`); return; }
  if (foe) { if (aim === foe) { strike(u, foe); return; } if (!G.stat(g, u).attack) UI.toast('Unarmed'); else if (u.fought) UI.toast('Already fought this turn'); else if (G.stand(g, u, foe)) { aim = foe; u.goal = null; } else { const near = g.map.near(t).filter((n) => !G.unitAt(g, n) && G.path(g, u, n)).sort((a, b) => EXO.distance(a, tileOf(u)) - EXO.distance(b, tileOf(u)))[0]; if (near) plan(u, near); else UI.toast('Too far to reach'); } refresh(); return; }
  aim = null; const inWay = own.find((o) => G.isCivil(G.kindOf(g, o.kind)) === G.isCivil(G.kindOf(g, u.kind))); if (inWay) { UI.toast(`${G.kindOf(g, inWay.kind).name} is there. Move it first`); refresh(); return; }
  if (c && !mine(c) && !G.atWar(g, me, c.owner)) { UI.toast(`${c.name} belongs to ${facOf(c.owner).name}`); return; } if (u.goal === t.k) go(u); else plan(u, t); refresh();
}
/** The second click on a way just planned: its unit was put down, and goes now. */
function goAgain(t) { const u = sent; if (!u || !g.units.includes(u) || u.goal !== t.k) return false; if (u.left > 0) { sel = u; sent = null; } go(u); return true; }
/** Plan a way and put the unit down, so the next click is free for something else. */
function plan(u, t) { if (!G.path(g, u, t)) { UI.toast(t.liquid && !G.player(g, me).tech.has('sealed_hulls') ? 'No way there. Sealed Hulls lets land units cross liquid' : 'No way there'); return; } G.send(g, u, t.k); sent = u; sel = hover = moving = null; UI.toast(arrives(u)); }
const arrives = (u) => { const p = G.path(g, u, g.map.tiles.get(u.goal)), n = p ? p[p.length - 1].turn : 0; return `${n === 1 ? 'Arrives this turn' : `Arrives in ${n} turns`}. ${u.left > 0 ? `${press_()} again to go now` : 'Goes at End turn'}`; };
const open_ = (c) => { city = c; sel = placing = aim = null; refresh(); };
/** The one thing the round key does now. */
function todo() {
  if (g.over) return ['See the ending', finale]; const p = g.players[me]; if (!p.goal && D.techs.techs.some((t) => !p.tech.has(t.id)) && G.citiesOf(g, me).length) return ['Research', research]; const c = G.citiesOf(g, me).find((x) => !x.project && !x.rest && !x.auto); if (c) return ['City waiting', () => { open_(c); look(tileOf(c)); }];
  if (G.waiting(g, me).length) return ['Next unit', () => next()]; return ['End turn', endTurn];
}
async function endTurn() {
  if (!free()) return; const n = run; busy = true; aim = placing = hover = null; unread = []; undos = []; redos = []; stuck = 'A turn cannot be undone'; g.offers.filter((o) => o.to === me).forEach((o) => G.refuse(g, o)); sweep(); refresh();
  for (const e of G.carry(g, me)) { await show(e); if (n !== run) return; } if (g.over) { busy = false; finale(); return; }
  for (const p of g.players) { if (p.id === me || p.out) continue; stir = p.id; readouts(); await new Promise((ok) => setTimeout(ok, 0)); if (n !== run) return; G.begin(g, p.id); sync(); for (const e of G.think(g, p.id)) { await show(e); if (n !== run) return; } if (g.over) break; }
  stir = -1; sweep(); if (!g.over) { G.round(g); keepLog.write(G.saveLog(g)); } if (!g.over) { G.begin(g, me); G.wake(g, me).forEach((u) => UI.toast(`${G.kindOf(g, u.kind).name} wakes: enemy in sight`)); } busy = false; tell(); sel = sel && g.units.includes(sel) ? sel : null; city = null; sync(); if (g.over || G.player(g, me).out) { refresh(); finale(); return; } offers(); next(true); refresh();
}
let stir = -1, told = 0;
/** Gather what the game has said to us since the last look. */
function tell() { const all = g.news.filter((x) => x.to === me && !x.read); all.forEach((x) => { x.read = 1; }); unread = [...all.filter((x) => x.kind !== 'fight' || busy).reverse(), ...unread].slice(0, 5); }

// ---- What is drawn over the map
let fenced = '';
/** The borders on the 3D map, drawn again only when land changes hands or more of it is known. */
function fences(known_) { const sig = run + '|' + [...g.land].filter(([k]) => known_.has(k)).map(([k, l]) => k + ':' + l.city.owner).join(); if (sig === fenced) return; fenced = sig; land.borders(EXO.borders(g.map, (k) => (g.land.has(k) ? g.land.get(k).city.owner : undefined), known_), color); }
function paint() {
  if (!g || !land) return; const E = [], L = [], u = sel && g.units.includes(sel) ? sel : null, P = g.players[me], put = (t, c, a) => E.push([t, c, a]);
  fences(P.known);
  if (city && !placing && mine(city)) for (const k of G.sum(g, city).idle) put(g.map.tiles.get(k), '#9aa4ab', 0.8);
  if (city && placing) { const ok = G.spots(g, city, placing), best = G.bestSpot(g, city, placing); for (const t of ok) put(t, t === hover ? '#ffffff' : best && t === best.t ? '#ffe08a' : '#8fc46a', t === hover || (best && t === best.t) ? 0.95 : 0.6); for (const t of new Set([best && best.t, ok.includes(hover) ? hover : null].filter(Boolean))) L.push({ key: 'p' + t.k, x: t.x, y: Math.max(0, t.h) + 0.35, z: t.z, node: el('div.plate.gain', {}, UI.yields(G.preview(g, city, placing, t), { sign: true })) }); } else if (city) for (const o of city.districts) put(tileOf(o), '#ffffff', 0.35);
  const W = [], along = (w, list, k, short) => { const pts = EXO.arrow([{ ...at3(tileOf(w)), turn: list[0] && list[0].turn }, ...list.map((s) => ({ ...at3(s.t), turn: s.turn }))], 0.34, short); if (pts.length) W.push({ pts, alpha: k }); }, at3 = (t) => ({ x: t.x, z: t.z });
  const route = (w, goal, k, tag) => { const p = G.path(g, w, goal); if (p && p.length) along(w, p, k < 0.4 ? 0.45 : k < 1 ? 0.85 : 1); if (p) p.forEach((s, i) => { const end = i === p.length - 1; if (end || p[i + 1].turn !== s.turn) put(s.t, s.turn === 1 ? '#ffe08a' : '#d9a441', (end ? 0.95 : 0.5) * k); if (tag && (end || p[i + 1].turn !== s.turn)) L.push({ key: 'n' + s.t.k, x: s.t.x, y: Math.max(0, s.t.h) + 0.25, z: s.t.z, node: el('div.turnno' + (k < 1 ? '.faint' : end ? '.end-at' : ''), {}, s.turn) }); }); };
  for (const w of G.unitsOf(g, me)) if (w !== u && w.goal) route(w, g.map.tiles.get(w.goal), w === sent ? 1 : 0.3, w === sent);
  if (u && mine(u) && !busy) { const s = G.stat(g, u), o = G.opt(g, u); for (const t of EXO.nextMove(g.map, tileOf(u), u.left, s.moves, s.drive, o)) if (!isFlat() || P.known.has(t.k)) put(t, ...TUNE.range_mark); put(tileOf(u), '#ffffff', 0.9);
    if (s.attack && !u.fought) for (const b of g.units) if (G.atWar(g, me, b.owner) && seen(b.k) && G.unitAt(g, b) === b && G.stand(g, u, b, o)) put(tileOf(b), '#ee5a3a', b === aim ? 1 : 0.75); if (aim) { const w = G.stand(g, u, aim, o); if (w) { w.steps.forEach((t) => put(t, '#ffe08a', 0.5)); along(u, [...w.steps, tileOf(aim)].map((t) => ({ t, turn: 1 })), 1, 0.42); } } else if (u.goal) route(u, g.map.tiles.get(u.goal), 1, true); else if (hover && !hover.out && hover.k !== u.k) route(u, hover, 0.5, true); }
  marks = E; ways = W; land.overlay(E); land.arrows(W); steps = L;
}
const DOING = { sleep: 'sleep', guard: 'defence', explore: 'explore' };
function tags() {
  const L = [...steps], far = cam.dist > 24; for (const p of pieces.values()) { if (!p.g.visible) continue; const u = p.u, war = !mine(u) && G.atWar(g, me, u.owner), named = u === sel || u === aim, sig = [p.see, named, u === aim, u.duty, !!u.goal, war, u.passed].join('|'); if (p.sig !== sig) { p.sig = sig; const ic = mine(u) && (DOING[u.duty] || (u.goal && 'move')); p.tag = el('button.tag' + (war ? '.war' : '') + (u === sel ? '.sel' : '') + (u === aim ? '.aim' : ''), { style: `--c:${color(u.owner)}`, 'aria-label': `${p.kind.name}, ${facOf(u.owner).name}`, tabindex: '-1', onclick: () => { if (!free()) return; if (mine(u)) pick(u); else tap(tileOf(u)); } }, named || ic ? el('span', {}, ic ? icon(ic) : '', named ? p.kind.name : '') : '', el('i', {}, el('u', { style: `width:${p.see / 24 * 100}%` }), el('b', { style: `width:${p.see / 24 * 100}%` }))); p.tag.spot = () => tileOf(p.u); } if (!isFlat() && (!far || named)) L.push({ key: 'u' + u.id, x: p.g.position.x, y: p.g.position.y + p.rig.top + 0.2, z: p.g.position.z, node: p.tag }); }
  for (const p of [...pieces.values(), ...wrecks]) if (p.pop && F.clock - p.pop.t < 1.7) { const a = F.clock - p.pop.t; if (p.popN !== p.pop.n) { p.popN = p.pop.n; p.popEl = el('div.hurt', {}, '-' + p.pop.n); } p.popEl.style.opacity = Math.min(1, (1.7 - a) * 2.5); L.push({ key: 'h' + p.id, x: p.g.position.x, y: p.g.position.y + p.rig.top + 0.5 + a * 0.1, z: p.g.position.z, node: p.popEl }); } else if (p.pop) { p.pop = null; p.popN = null; }
  for (const c of g.cities) { if (!known(c.k)) continue; const t = tileOf(c), sig = [c.name, c.pop, c.owner, mine(c) && c.project ? c.project.id + G.turnsLeft(g, c) : '', mine(c) && !c.project && !c.rest].join('|'); let n = hexes.get(c.id); if (!n || n.sig !== sig) { const q = c.project; n = { sig, node: el('button.town' + (mine(c) && !q && !c.rest ? '.idle' : ''), { style: `--c:${color(c.owner)}`, tabindex: '-1', onclick: () => { if (!free()) return; if (mine(c)) open_(c); else people(); } }, icon(facOf(c.owner).id), c.name, el('em', {}, c.pop), mine(c) && q ? el('small', {}, `${G.turnsLeft(g, c)} turn${G.turnsLeft(g, c) > 1 ? 's' : ''}`) : '') }; n.node.spot = () => t; hexes.set(c.id, n); } L.push({ key: 'c' + c.id, x: t.x, y: Math.max(0, t.h) + 1.15, z: t.z - 0.15, node: n.node }); } lab.set(L);
}

// ---- The readouts round the map
const ribbon = el('div.ribbon'), lead = el('div.lead'), news = el('div.news'), met = el('div.met'), hand = el('div.panel', { id: 'hand' }), handBody = el('div.body'), dialMap = el('canvas', { width: 380, height: 380, 'aria-label': 'Map of the planet' }), dialBox = el('canvas', { width: 380, height: 380, 'aria-hidden': 'true' }), endKey = el('button.end'), toolBox = el('div.tools'), leftNote = el('div.left'), dial = el('div.dial', {}, dialMap, dialBox, leftNote, endKey), plate = el('div.panel', { id: 'odds' }), plateBody = el('div.body'), hud = el('div', { hidden: true }, ribbon, lead, news, met, hand, dial, toolBox, plate); hand.append(handBody); plate.append(plateBody); document.body.append(hud);
new ResizeObserver(() => document.documentElement.style.setProperty('--hand', hand.hidden ? '0px' : hand.offsetHeight + 'px')).observe(hand);
document.getElementById('top').append(UI.key('Menu', () => { if (screen) { if (screen.back) screen.back(); } else if (!busy) menu(); }));
const res = (ic, v, more, title) => el('span.res', { title }, icon(ic), el('b.num', {}, v), more ? el('small.num', {}, more) : null), signed = (n) => (n >= 0 ? '+' : '') + Math.round(n);
/** Write on the round key: wrapped at its words, and smaller until the longest one fits the face. */
function label(text) { if (endKey.textContent === text) return; const w = el('span', {}, text); endKey.replaceChildren(w); for (let n = parseFloat(getComputedStyle(endKey).fontSize); w.clientWidth && w.scrollWidth > w.clientWidth && n > 9; n -= 0.5) w.style.fontSize = n + 'px'; }
function readouts() {
  const p = g.players[me], inc = G.income(g, me), cs = G.citiesOf(g, me), q = G.queue(g, me), t = q[0] && G.techOf(g, q[0]), cost = t ? G.techCost(g, t) : 1, turns = t ? Math.max(1, Math.ceil((cost - p.prog) / Math.max(0.1, inc.science))) : 0;
  ribbon.replaceChildren(el('div.plate', {}, res('energy', Math.floor(p.energy), signed(inc.energy), 'Energy saved, and what each turn adds'), res('science', signed(inc.science), '', 'Science each turn'), res('housing', cs.length, '', 'Cities'), res('pop', cs.reduce((s, c) => s + c.pop, 0), '', 'People'), el('span.turn', {}, el('b.num', {}, `Turn ${g.turn}`), el('small', {}, g.w.name))));
  lead.replaceChildren(el('button.head', { style: `--c:${color(me)}`, 'aria-label': `${facOf(me).leader.name}. Your faction and its ending`, onclick: people }, facePic(facOf(me)), el('b.nm', {}, nameOf(facOf(me)))), el('button.plate.learn', { onclick: research, 'aria-label': 'Research' }, el('span', {}, el('small', {}, t ? `Learning, ${turns} turn${turns > 1 ? 's' : ''}` : 'Research'), el('b', {}, t ? t.name : 'Choose a goal'), el('span.meter', {}, el('i', { style: `width:${t ? Math.min(100, 100 * p.prog / cost) : 0}%` })))));
  met.replaceChildren(...p.met.filter((id) => !g.players[id].out).map((id) => el('button' + (G.atWar(g, me, id) ? '.war' : ''), { style: `--c:${color(id)}`, 'aria-label': `${facOf(id).leader.name}, ${facOf(id).name}, ${G.atWar(g, me, id) ? 'at war' : 'at peace'}`, onclick: people }, facePic(facOf(id)), el('i'), el('b.nm', {}, nameOf(facOf(id))))));
  news.replaceChildren(...unread.map((x) => el('button' + (x.kind ? '.' + x.kind : ''), { onclick: () => { if (x.k) cam.goal = { x: g.map.tiles.get(x.k).x, z: g.map.tiles.get(x.k).z }; unread = unread.filter((y) => y !== x); readouts(); } }, x.text)));
  const [name, run_] = todo(), n = G.waiting(g, me).length; label(busy ? (stir >= 0 ? facOf(stir).short : 'Wait') : name); endKey.onclick = () => { if (!busy) run_(); }; endKey.disabled = busy; leftNote.textContent = !busy && name === 'Next unit' ? `${n} waiting` : ''; tools();
}
/** The four keys over the round map. Undo stays pressable when it has nothing to take back, and says why. */
function tools() {
  const k = (ic, name, on, dim, more) => el('button.key.order' + (dim ? '.dim' : ''), { onclick: on, title: more, 'aria-disabled': dim ? 'true' : null, 'aria-pressed': name === 'Flat' ? String(flatOn) : null }, icon(ic, name === 'Flat' && flatOn ? 'var(--on-ink)' : null), el('span', {}, name));
  const held = [...toolBox.children].indexOf(document.activeElement); toolBox.replaceChildren(k('undo', 'Undo', undo, !undos.length || busy, stuck || 'Take back the last order'), k('redo', 'Redo', redo, !redos.length || busy, 'Do it again'), k('log', 'Log', () => openPast(), !g.log.length || busy, 'Every turn so far'), k('hex', 'Flat', () => setFlat(!flatOn), false, 'The map as flat hexes with icons')); if (held >= 0) toolBox.children[held].focus(); // or the next Enter would go to the round key
}
/** The planet drawn flat, as far as we know it. */
let scale = null; function drawDial() { const m = g.map, c = m.cls, x = dialMap.getContext('2d'), N = 380, s = N / Math.hypot(m.W, m.H) * 1.02, ox = N / 2 - m.W / 2 * s, oy = N / 2 - m.H / 2 * s, r = s * 1.05 / Math.sqrt(3) * Math.hypot(m.near(m.list[0])[0].x - m.list[0].x, m.near(m.list[0])[0].z - m.list[0].z), P = g.players[me]; scale = { s, ox, oy }; x.fillStyle = '#0a0f12'; x.fillRect(0, 0, N, N); for (const t of m.list) { if (!P.known.has(t.k) || t.out) continue; const l = g.land.get(t.k); x.fillStyle = l && t.k !== l.city.k ? color(l.city.owner) : Flat.ground(t, c); x.globalAlpha = P.seen.has(t.k) ? 1 : 0.6; x.beginPath(); for (let i = 0; i < 6; i++) { const a = Math.PI / 6 + i * Math.PI / 3; x.lineTo(ox + t.x * s + Math.cos(a) * r, oy + t.z * s + Math.sin(a) * r); } x.fill(); } x.globalAlpha = 1; const dot = (t, col, w) => { x.fillStyle = '#05080a'; x.beginPath(); x.arc(ox + t.x * s, oy + t.z * s, w + 2, 0, 7); x.fill(); x.fillStyle = col; x.beginPath(); x.arc(ox + t.x * s, oy + t.z * s, w, 0, 7); x.fill(); }; for (const u of g.units) if (mine(u) || P.seen.has(u.k)) dot(tileOf(u), color(u.owner), 3.5); for (const k of g.cities) if (P.known.has(k.k)) dot(tileOf(k), '#fff', 5.5); }
function frameBox() { if (!scale) return; const x = dialBox.getContext('2d'), { s, ox, oy } = scale, h = cam.dist * Math.tan(cam.cam.fov * Math.PI / 360), w = h * cam.cam.aspect; x.clearRect(0, 0, 380, 380); x.strokeStyle = '#fff'; x.lineWidth = 3; if (isFlat()) { const v = cam.dist * 0.36, u = v * innerWidth / innerHeight; x.strokeRect(ox + (cam.x - u) * s, oy + (cam.z - v) * s, u * 2 * s, v * 2 * s); return; } x.beginPath(); const top = h / Math.sin(cam.pitch); x.moveTo(ox + (cam.x - w * 1.25) * s, oy + (cam.z - top * 1.2) * s); x.lineTo(ox + (cam.x + w * 1.25) * s, oy + (cam.z - top * 1.2) * s); x.lineTo(ox + (cam.x + w * 0.85) * s, oy + (cam.z + top * 0.85) * s); x.lineTo(ox + (cam.x - w * 0.85) * s, oy + (cam.z + top * 0.85) * s); x.closePath(); x.stroke(); }
dialMap.onclick = (e) => { const b = dialMap.getBoundingClientRect(), k = 380 / b.width; if (scale) cam.goal = { x: ((e.clientX - b.left) * k - scale.ox) / scale.s, z: ((e.clientY - b.top) * k - scale.oy) / scale.s }; };

// ---- The unit or the city in hand
const act = (ic, name, on, o = {}) => el('button.key.order', { onclick: on, disabled: o.off, title: o.title, 'aria-pressed': o.on == null ? null : String(o.on) }, icon(ic, o.on ? 'var(--on-ink)' : null), el('span', {}, name));
function says(u) { if (aim) return `${press_()} ${G.kindOf(g, aim.kind).name} again to attack`; if (u.duty === 'sleep') return 'Asleep until a new enemy comes in sight'; if (u.duty === 'guard') return `On guard: ${Math.round(EXO.cover({}, u.guard, TUNE) * 100)}% cover`; if (u.duty === 'explore') return 'Exploring. Goes at End turn'; if (u.goal) return arrives(u); if (u.passed) return 'Passed this turn'; if (G.kindOf(g, u.kind).found) return G.foundRefusal(g, me, tileOf(u)) || 'A city can stand here'; return touch && !inMove() ? 'Press Move to plan a move' : u.left > 0 ? `${press_()} a hex to plan a move` : 'No moves left. Blue is next turn'; }
function unitPanel(u) {
  const k = G.kindOf(g, u.kind), s = G.stat(g, u), cv = G.cover(g, u), off = busy; return [el('div.who', {}, el('img', { src: UNIT_PICS[u.kind], alt: '' }), el('div', {}, el('h2', {}, k.name), el('small', {}, `${k.role}, health ${u.hp} of ${EXO.HEALTH}`), G.PLAYED.has(u.kind) ? el('p', {}, k.rule) : '')), el('div.nums', {}, res('move', Math.round(Math.max(0, u.left) * 10) / 10, `of ${s.moves}`, 'Moves left'), res('attack', s.attack || 0, s.reach > 1 ? `reach ${s.reach}` : '', 'Attack'), res('defence', s.defence, cv ? `+${Math.round(cv * 100)}%` : '', 'Defense, and cover here'), res('sight', s.sight, '', 'Sight')), el('div.dim', { role: 'status', style: 'font-size:13px' }, says(u)),
    el('div.orders', {}, k.found ? act('housing', 'Found', () => settle(u), { off: off || !!G.foundRefusal(g, me, tileOf(u)), title: 'Found a city here' }) : touch ? '' : act('move', 'Go now', () => go(u), { off: off || !u.goal || u.left <= 0 }), touch ? act('move', 'Move', () => { moving = inMove() ? null : u; aim = null; refresh(); }, { off, on: inMove(), title: 'The next tap on the map gives the order' }) : '', touch && u.goal && u.left > 0 ? act('turn', 'Go now', () => go(u), { off }) : act('turn', 'Pass', () => order('pass'), { off, on: !!u.passed }), act('sleep', 'Sleep', () => order('sleep'), { off, on: u.duty === 'sleep' }), act('defence', 'Guard', () => order('guard'), { off, on: u.duty === 'guard' }), touch && k.found ? '' : act('explore', 'Explore', () => order('explore'), { off, on: u.duty === 'explore' }), act('cancel', 'Cancel', () => back(true), { off, title: 'Drop the order, then put the unit down' }))];
}
function cityPanel(c) {
  const y = G.sum(g, c), q = c.project, cost = G.projectCost(g, c), ch = G.choices(g, c), hurry = q ? G.hurryCost(g, c) : 0, need = g.rules.growth.food_store_base + g.rules.growth.food_store_step * c.pop, shut = UI.key('✕', () => { city = placing = null; refresh(); }, { label: 'Close' }), head = el('div.head2', {}, el('h2', {}, c.name), shut), turns = (n) => { const t = G.turnsLeft(g, c, n); return t > 98 ? 'Never' : `${t} turn${t > 1 ? 's' : ''}`; }; shut.classList.add('x');
  if (placing) return [head, el('div', {}, el('b', {}, G.districtOf(g, placing).name), el('div.dim', {}, hover && !G.districtRefusal(g, c, placing, hover) ? 'Tap the hex again to build there' : 'Tap a lit hex. Gold is the best one')), el('div.row.fill', {}, UI.key('Best hex', () => { const b = G.bestSpot(g, c, placing); if (b) { hover = b.t; tap(b.t); } }), UI.key('Back', () => { placing = null; hover = null; refresh(); }))];
  const choose = (o) => () => doing(() => { if (!free()) return; if (o.kind === 'district') { placing = o.id; hover = null; } else { G.build(g, c, { kind: o.kind, id: o.id }); G.complete(g, c); sync(); } refresh(); }), row = (o, pic, line) => el('button.pick', { 'aria-pressed': String(!!q && q.kind === o.kind && q.id === o.id), onclick: choose(o) }, pic ? el('img', { src: pic, alt: '' }) : '', el('span', {}, el('b', {}, o.name), el('small', {}, line)), el('em.num', {}, icon('industry'), ' ', o.cost, el('small', {}, turns(o.cost))));
  const crowded = c.pop >= y.housing, full = c.pop / Math.max(1, y.housing);
  return [head, el('div.nums', { style: 'flex-wrap:wrap' }, res('pop', c.pop, `of ${Math.floor(y.housing)}`, 'People, and how many can be housed'), res('food', signed(y.surplus), `${Math.max(0, Math.round(c.store))}/${need}`, 'Food each turn, and the store that lets the city grow'), res('industry', signed(y.industry), `${Math.floor(c.stock)}`, 'Industry each turn, and what is saved'), res('energy', signed(y.energy), '', 'Energy each turn'), res('science', signed(y.science), '', 'Science each turn'), res('strain', Math.round(c.strain), signed(y.strain), 'Strain on the land')), y.energy < 0 ? el('div.bad', {}, 'No power: industry and science are halved') : crowded ? el('div.bad', {}, 'No room to grow: build a Habitat') : y.surplus < 0 ? el('div.bad', {}, 'Not enough food') : '', y.idle.size ? el('div.bad', {}, `${y.idle.size} ${y.idle.size > 1 ? 'districts stand' : 'district stands'} idle: nobody to work ${y.idle.size > 1 ? 'them' : 'it'}`) : '',
    q ? el('div', {}, el('div', { style: 'display:flex;justify-content:space-between' }, el('b', {}, q.kind === 'unit' ? G.kindOf(g, q.id).name : q.kind === 'ending' ? G.ending(g, me).name : G.districtOf(g, q.id).name), el('span.num', {}, turns(cost))), el('span.meter', {}, el('i', { style: `width:${Math.min(100, 100 * c.stock / cost)}%` })), el('div.row.fill', { style: 'margin-top:6px' }, UI.key(`Finish: ${hurry} energy`, () => { if (doing(() => G.hurry(g, c))) { UI.toast('Done at the start of next turn'); refresh(); } }, { disabled: !hurry || g.players[me].energy < hurry }), UI.key('Stop', () => { doing(() => G.build(g, c, null)); refresh(); }))) : el('div', { style: 'color:var(--accent)' }, c.rest ? 'Building nothing, saving industry' : 'What should it build?'),
    facOf(me).id === 'halden' ? UI.key(`Double shift: ${Math.round((T.shift - 1) * 100)}% more industry, twice the strain`, () => { doing(() => { G.set(g, c, 'double', !c.double); }); refresh(); }, { on: c.double }) : '',
    el('div', {}, ch.ending ? row(ch.ending, null, ch.ending.line) : '', el('h3', {}, 'Districts'), ch.districts.length ? ch.districts.map((o) => row(o, null, o.line)) : el('p.dim', {}, 'Nothing can be placed yet'), el('h3', {}, 'Units'), ch.units.map((o) => { const s = EXO.unitOn(G.kindOf(g, o.id), g.world, facOf(me).id); return row(o, UNIT_PICS[o.id], G.kindOf(g, o.id).found ? 'Founds a new city' : `${o.role}. Attack ${s.attack}, defense ${s.defence}, moves ${s.moves}`); }), el('div.row.fill', { style: 'margin-top:4px' }, UI.key('Automate', () => { doing(() => { G.set(g, c, 'auto', !c.auto); if (c.auto && !c.project) { G.build(g, c, G.decide(g, c)); G.complete(g, c); } }); sync(); refresh(); }, { on: !!c.auto, title: 'The city picks what to build whenever it is done' }), q ? '' : UI.key('Build nothing', () => { doing(() => { G.set(g, c, 'rest', true); G.set(g, c, 'auto', false); }); city = null; refresh(); })))];
}

// ---- The plate in the middle: the odds before a fight, its keys while it plays
const bar = (u, lo, hi, foe) => { const w = (n) => `${Math.max(0, Math.min(24, n)) / 24 * 100}%`; return el('div.hp' + (foe ? '.foe' : ''), {}, el('i', { style: `width:${w(u.hp)}` }), el('u', { style: `left:${w(u.hp - hi)};width:${w(hi - lo)}` }), el('s', { style: `left:${w(u.hp - lo)};width:${w(lo)}` })); };
const face = (u, lo, hi, side) => el('div.side.' + side, {}, el('img', { src: UNIT_PICS[u.kind], alt: '' }), el('div', {}, el('b', {}, G.kindOf(g, u.kind).name), G.stat(g, u).attack ? el('small', {}, W.weapons[W.units[u.kind]].name) : el('small', {}, 'Unarmed'), bar(u, lo, hi, side === 'r'), el('div', {}, hi ? el('span.bad', {}, lo === hi ? `Loses ${hi}` : `Loses ${lo}-${hi}`) : el('span.good', {}, 'Loses nothing'), ` of ${u.hp}`)));
const closeKey = () => UI.key('Close up', () => { setOpt('close', !close); if (close && F.busy && last) closeUp(last.a, last.b); else if (!close && view) leave(); refresh(); }, { on: close, title: 'Go in close for each fight' });
function odds() {
  const u = sel, b = aim; plate.hidden = !(F.busy || (u && b && !busy)); if (plate.hidden) return; if (F.busy) { plateBody.replaceChildren(el('div.line', {}, el('b', {}, last.a.kind.name), ' against ', el('b', {}, last.b.kind.name)), el('div.row.keys', {}, UI.key('Slow', () => { setOpt('slow', !slow); refresh(); }, { on: slow }), UI.key('Skip', () => F.finish()), closeKey())); return; }
  const at = G.stand(g, u, b); if (!at) { aim = null; plate.hidden = true; return; } const lo = G.forecast(g, u, b, at.t, 0), hi = G.forecast(g, u, b, at.t, 1), cv = G.cover(g, b, u, at.t), town = G.cityAt(g, tileOf(b)), held = town ? G.siege(g, town, u, at.t) : 1, why = [`Attack ${G.stat(g, u, at.t).attack} against defense ${G.stat(g, b).defence}`]; if (at.steps.length) why.unshift(`Walks ${at.steps.length} ${at.steps.length > 1 ? 'hexes' : 'hex'} first`); if (cv) why.push(`${Math.round(cv * 100)}% cover`); if (held < 1) why.push(`surrounding it took ${Math.round((1 - held) * 100)}% of the city's cover`); if (u.hp < 24) why.push('you are hurt'); if (b.hp < 24) why.push('it is hurt'); if (!lo.back) why.push('it cannot answer from there');
  plateBody.replaceChildren(el('div.vs', {}, face(u, hi.toAtt, lo.toAtt, 'l'), el('div.mid', {}, icon('attack')), face(b, lo.toDef, hi.toDef, 'r')), el('div.why', {}, why.join(', ')), el('div.row.keys', {}, UI.key('Attack', () => strike(u, b)), UI.key('Cancel', () => { aim = null; refresh(); }), closeKey()));
}
let keptAt = '';
function refresh() {
  if (!g) return; paint(); if (past) return; readouts(); drawDial(); const u = sel && g.units.includes(sel) ? sel : null, scroll = handBody.scrollTop, who = city ? 'c' + city.id + placing : 'u'; hand.hidden = !(city || u) || (UI.small() && !!(aim || (F && F.busy))); if (city) handBody.replaceChildren(...cityPanel(city).filter(Boolean)); else if (u) handBody.replaceChildren(...unitPanel(u)); handBody.scrollTop = who === keptAt ? scroll : 0; keptAt = who; hand.classList.toggle('tall', !!city && !placing); ver++; cam.shiftY = innerWidth < innerHeight && !hand.hidden ? (city && !placing ? 0.17 : 0.08) : 0; odds(); if (!busy && !tape) keep.write(g.over ? null : G.save(g)); here();
}

// ---- The strategic view: the same map as flat hexes with icons. The 3D world stands still behind it
const roleOf = (id) => G.kindOf(g, id).role, hexesOf = (land_) => new Map([...land_].map(([k, l]) => [k, l.city.owner]));
function setFlat(on) { flatOn = on; keepFlat.write(on ? '1' : null); showFlat(); if (g) refresh(); }
const flatDist = () => (innerWidth < innerHeight ? 34 : UI.small() ? 20 : 30); /** How far off the flat map opens: more of it than the 3D one shows. */
function showFlat() { const on = isFlat(); if (on === !!cam.flat) return; cam.flat = on ? flat.over : null; flat.el.hidden = !on; flat.stale(); if (on) showFlat.dist = view ? view.home.dist : cam.dist; view = null; if (on) { cam.dist = Math.max(cam.dist, flatDist()); } else { cam.dist = Math.min(cam.dist, showFlat.dist || cam.dist); if (g) fog(); } }
const liveView = () => ({ map: g.map, known: g.players[me].known, seen: g.players[me].seen, land: hexesOf(g.land), color, emblem: (id) => facOf(id).id, role: roleOf, sel: sel && sel.id, marks, ways, cities: g.cities, units: [...pieces.values()].filter(inView).map((p) => ({ id: p.id, owner: p.u.owner, kind: p.u.kind, hp: p.see ?? p.u.hp, k: p.u.k, duty: mine(p.u) && (DOING[p.u.duty] || (p.u.goal ? 'move' : null)), ...(p.path.length ? { x: p.g.position.x, z: p.g.position.z } : {}) })) });

// ---- The log: any turn so far, drawn as it was known then. Looking changes nothing in the game
const logBox = el('div.panel', { id: 'log', hidden: true }), logBar = el('div.panel', { id: 'logbar', hidden: true }); document.body.append(logBox, logBar);
function openPast(from) {
  if (!free() && !(g && g.over && !busy)) return; if (!g.log.length) { UI.toast('The log begins when this turn ends'); return; } city = placing = aim = sel = hover = null; if (F.busy) F.finish();
  past = { live: g, i: 0, play: false, t: 0, flat: false, wide: !UI.small() }; hud.hidden = true; lab.set([]); showFlat(); turnTo(from ?? g.log.length - 1);
}
/** Leave the log. After a playtest that is the list it came from, or just the menu when `out`. */
function closePast(out) {
  run++; F.finish(); g = past.live; past = null; logBox.hidden = logBar.hidden = true; if (tape) { tape = g = null; S.paused = true; lab.set([]); if (out) return; loadScreen(); playtests(); return; }
  hud.hidden = false; stageAll(); showFlat(); flat.stale(); refresh(); if (g.over || g.players[me].out) finale();
}
/** Stand every model where the game in hand has it, at once, whatever was still moving. */
function stageAll() {
  sweep(); hexes.clear(); for (const p of pieces.values()) { p.path = []; p.done = null; p.sig = null; const u = g.units.find((x) => x.id === p.id); if (u) { p.u = u; if (u.hp <= p.hp) p.hp = p.see = u.hp; } } sync();
}
function replay(dt) {
  if (past.moving) { S.wake(); return; } if (!past.play) return; S.wake(); past.t += dt; if (past.t < (past.flat ? T.log_play_s : T.replay_pause_s)) return; past.t = 0; if (past.i >= past.live.log.length - 1) { past.play = false; turnTo(past.i); } else turnTo(past.i + 1, true);
}
/** Play a turn as it went: every player's actions in the order they were done, walks side by side and each fight in full. */
async function playTurn(i) {
  const n = run, acts = past.live.log[i].acts || []; past.moving = true; g = G.rebuild(past.live, i - 1); { const r = past.r, p = g.players[me]; p.known = r.known; p.seen = new Set([...p.seen, ...r.seen]); } stageAll(); paint();
  let walks = [], who = null; const settle_ = async () => { const all = walks; walks = []; await Promise.all(all); }, moving = new Set();
  for (const a of acts) {
    if (a[1] !== who) { await settle_(); moving.clear(); if (n !== run) return; who = a[1]; past.who.replaceChildren(`${nameOf(facOf(who))}'s turn`); past.who.style.setProperty('--c', color(who)); }
    if (a[0] === 'fight' || (a[0] === 'move' && moving.has(a[2]))) { await settle_(); moving.clear(); if (n !== run) return; }
    const e = G.apply(g, a); if (e && e.t === 'walk') { moving.add(e.u.id); walks.push(show(e, true)); } else if (e) { await show(e, true); if (n !== run) return; }
    else if (['unit', 'district', 'raze', 'found', 'take', 'out'].includes(a[0])) { sync(); paint(); }
  }
  await settle_(); if (n !== run) return; g = G.rebuild(past.live, i); stageAll(); paint(); past.moving = false; past.who.replaceChildren('');
}
/** Show one turn: its map, its numbers and its news. */
function turnTo(i, played) {
  run++; F.finish(); past.moving = false; const live = past.live; past.i = EXO.clamp(i, 0, live.log.length - 1); const r = past.r = G.recall(live, past.i), T_ = live.map.tiles; g = live; past.land = hexesOf(G.landFor(g, r.cities)); const [cities, folk, energy, science, techs] = r.sum;
  const end = past.i === live.log.length - 1;
  if (!past.slide) { const slide = el('input', { type: 'range', min: 0, max: live.log.length - 1, step: 1, 'aria-label': 'Turn', oninput: () => { past.play = false; turnTo(+slide.value); } }); past.slide = slide; past.head = el('div.when'); past.keys = el('div.row'); past.who = el('span.whose'); logBar.replaceChildren(el('div.body', {}, past.head, slide, past.keys)); }
  past.slide.value = past.i; past.head.replaceChildren(el('b', {}, `Turn ${r.turn}`), past.who, el('span.row', {}, res('housing', cities, '', 'Cities'), res('pop', folk, '', 'People'), res('energy', energy, '', 'Energy saved'), res('science', signed(science), '', 'Science each turn'), res('star', techs, '', 'Techs learned')));
  const keys_ = () => past.keys.replaceChildren(UI.key('Back', () => { past.play = false; turnTo(past.i - 1); }, { disabled: !past.i, label: 'One turn back' }), UI.key(past.play ? 'Pause' : 'Play', () => { past.play = !past.play; past.t = 0; if (past.play && past.i === live.log.length - 1) turnTo(0, true); else keys_(); }), UI.key('On', () => { past.play = false; turnTo(past.i + 1, true); }, { disabled: end, label: 'One turn on' }), UI.small() ? UI.key('News', () => { past.wide = !past.wide; turnTo(past.i); }, { on: past.wide }) : '', UI.key(past.flat ? '3D' : 'Flat', () => { past.flat = !past.flat; lab.set([]); showFlat(); flat.stale(); turnTo(past.i); }, { label: past.flat ? 'Show the 3D map' : 'Show the flat map' }), UI.key('Return', closePast, { label: tape ? 'Return to the playtests' : 'Return to the game' })); keys_();
  past.who.replaceChildren(''); if (past.flat) sweep(); else if (played) playTurn(past.i); else { g = G.rebuild(live, past.i); stageAll(); paint(); }
  logBar.hidden = false; logBox.hidden = !past.wide; if (!past.wide) return; 
  if (!past.list) { past.list = el('div.body', {}, live.log.map((q, n) => el('div.turnlog' + (q.news.length || (tape && tape.did[q.n]) ? '' : '.quiet'), {}, el('button.key', { onclick: () => { past.play = false; turnTo(n); } }, `Turn ${q.n}`), tape && tape.did[q.n] ? tape.did[q.n].map((x) => el('p.did', {}, x)) : '', q.news.length ? q.news.map(([text, k, kind]) => el('button.ev' + (kind ? '.' + kind : ''), { disabled: !k, onclick: () => { past.play = false; if (past.i !== n) turnTo(n); cam.goal = { x: T_.get(k).x, z: T_.get(k).z }; } }, text)) : tape && tape.did[q.n] ? '' : el('p.dim', {}, 'A quiet turn')))); logBox.replaceChildren(past.list); }
  acts_(r); if (past.now) { past.now.classList.remove('now'); past.now.firstChild.setAttribute('aria-pressed', 'false'); } past.now = past.list.children[past.i]; past.now.classList.add('now'); past.now.firstChild.setAttribute('aria-pressed', 'true'); past.list.scrollTop = past.now.offsetTop - 60;
  here();
}
/** What each player did in the turn shown, under its heading in the list. Rivals' orders stay hidden until the game is over. */
function acts_(r) {
  if (past.acts) past.acts.remove(); const live = past.live, log = live.log[past.i], all = tape || live.over, s = G.rebuild(live, past.i - 1), by = new Map(), say = (id, x) => { if (all || id === me) by.set(id, [...(by.get(id) || []), x]); }, un = (id) => { const u = s.units.find((x) => x.id === id); return u ? G.kindOf(live, u.kind).name : 'Unit'; }, town = (id) => (s.cities.find((c) => c.id === id) || {}).name, fac = (id) => nameOf(facOf(id)), walked = new Map(), thing = (kind, id, who) => (kind === 'unit' ? G.kindOf(live, id).name : kind === 'ending' ? T.endings[facOf(who).id].name : G.districtOf(live, id).name);
  for (const a of log.acts || []) {
    const [v, id, x, y, z, w] = a; if (v === 'move') walked.set(id, (walked.get(id) || new Set()).add(x));
    const line = { fight: () => { const foe = s.units.find((u) => u.id === y); return `${un(x)} attacked ${foe ? `${fac(foe.owner)}'s ` : ''}${un(y)}: dealt ${w}, took ${a[6]}`; }, unit: () => `${thing('unit', x)} is ready`, lose: () => `Lost ${un(x)}`, found: () => `Founded ${z}`, district: () => `${town(x)} finished ${thing('district', y)}`, raze: () => `${town(x)} lost a district`, take: () => `Took ${town(x)}`, build: () => (y ? `${town(x)} starts ${thing(y, z, id)}` : `${town(x)} stops building`), learn: () => `Learned ${G.techOf(live, x).name}`, goal: () => `Research goal: ${G.techOf(live, x).name}`, war: () => `War on ${fac(x)}`, peace: () => `Peace with ${fac(x)}`, offer: () => `Offers ${fac(x)} peace`, refuse: () => `Refuses peace with ${fac(x)}`, hurry: () => `Spent ${y} energy to finish in ${town(x)}`, fund: () => `Bought ${x} science`, ruin: () => 'Read a ruin', out: () => 'Is out of the game', duty: () => `${un(x)}: ${y}`, set: () => ({ auto: `${town(x)}: automate ${z ? 'on' : 'off'}`, rest: `${town(x)} builds nothing`, double: `${town(x)}: double shift ${z ? 'on' : 'off'}` })[y] }[v];
    if (line) say(id, line()); G.apply(s, a);
  }
  for (const [id, L] of walked) say(id, `Moved ${L.size} ${L.size > 1 ? 'units' : 'unit'}`); past.acts = el('div.acts', {}, [...by].map(([id, L]) => el('div', { style: `--c:${color(id)}` }, el('b', {}, fac(id)), [...L.reduce((m, x) => m.set(x, (m.get(x) || 0) + 1), new Map())].map(([x, n]) => el('p', {}, n > 1 ? `${x} (${n} times)` : x))))); past.list.children[past.i].append(past.acts);
}
const pastView = () => { const r = past.r, at = (k) => g.map.tiles.get(k); return { map: g.map, known: r.known, seen: r.seen, land: past.land, color, emblem: (id) => facOf(id).id, role: roleOf, names: true, cities: r.cities, units: r.units, events: r.news.filter((x) => x.k && r.known.has(x.k)), arrows: r.units.filter((u) => u.from).map((u) => ({ from: at(u.from), to: at(u.k), color: color(u.owner) })) }; };
function tapPast(t) { if (!t || !past.r.known.has(t.k)) return; const c = past.r.cities.find((x) => x.districts.some((d) => d.k === t.k)), d = c && c.districts.find((x) => x.k === t.k), says_ = [...past.r.units.filter((u) => u.k === t.k).map((u) => `${G.kindOf(g, u.kind).name}, ${facOf(u.owner).name}`), ...(c ? [`${G.districtOf(g, d.id).name} of ${c.name}`] : [])]; if (says_.length) UI.toast(says_.join('. ')); }

// ---- Research, factions and the ending
let shutTop = null; const page = (title, body) => { if (shutTop) shutTop(); shutTop = UI.modal(title, body, () => { shutTop = pageAt = null; here(); }); pageAt = { Research: 'research', Factions: 'factions', Playtests: 'playtests' }[title] || null; here(); };
let tree = null;
function research() {
  if (!g) return; const again = () => { sync(); refresh(); tree.draw(); };
  tree = TechTree.create(() => { const p = g.players[me], price = T.energy_per_science, can = Math.floor(p.energy / price); return { faction: facOf(me), known: p.tech, goal: p.goal, prog: p.prog, science: G.income(g, me).science, cost: (t) => G.techCost(g, t), keys: [UI.key(`Buy ${can} science for ${can * price} energy`, () => { doing(() => G.fund(g, me, p.energy)); tell(); again(); }, { disabled: !can || !p.goal || !free() })] }; },
    (id) => { if (!free()) return; doing(() => { G.seek(g, me, id); G.study(g, me); }); again(); });
  page('Research', tree.root); tree.draw();
}
/** What a tech gives in this game: our own units, districts, and the crossing. */
const goals = (id) => { const r = G.progress(g, id); return el('div.goals', {}, r.parts.map((x) => el('div', {}, el('span', {}, x.text, el('b.num', {}, `${x.have} of ${x.need}`)), el('span.meter', {}, el('i', { style: `width:${100 * x.have / Math.max(1, x.need)}%` })))), r.hold ? el('div', {}, el('span', {}, 'Turns in a row', el('b.num', {}, `${Math.min(r.held, r.hold)} of ${r.hold}`)), el('span.meter', {}, el('i', { style: `width:${100 * Math.min(1, r.held / r.hold)}%` }))) : ''); };
function people() {
  if (!g) return; const p = g.players[me], row = (id) => { const f = facOf(id), war = id !== me && G.atWar(g, me, id), calm = g.truces[[me, id].sort((a, b) => a - b).join('|')], left = calm === undefined ? 0 : Math.max(0, T.truce_turns - (g.turn - calm)), out = g.players[id].out; return el('div.card', { style: `--c:${f.colors.accent}` }, el('div.lead2', {}, bust(f), el('div', {}, el('h3', {}, icon(f.id), f.name), el('p', {}, `${f.leader.name}, ${f.leader.title}`), el('p.dim', {}, f.belief))), out ? el('p.bad', {}, 'Gone') : [el('p', {}, el('b', {}, G.ending(g, id).name + '. '), G.ending(g, id).line), goals(id), el('p.num', {}, `Score ${G.score(g, id)}. ${id === me ? '' : war ? 'At war with you.' : 'At peace with you.'}`),
      id === me ? '' : el('div.row.fill', {}, war ? UI.key('Offer peace', () => { if (busy) return; if (G.wantsPeace(g, id, me)) { G.makePeace(g, me, id); undos = []; redos = []; stuck = 'An answer cannot be undone'; tell(); UI.toast(`Peace with ${f.name}`); } else UI.toast(`${nameOf(f)} refuses, for now`); sync(); refresh(); people(); }) : UI.key(left ? `Truce, ${left} turns` : 'Declare war', (e) => { if (busy) return; if (e.target.dataset.sure) { doing(() => G.declare(g, me, id)); tell(); sync(); refresh(); people(); } else { e.target.dataset.sure = 1; e.target.textContent = 'Press again: war'; } }, { disabled: !!left }))]); };
  page('Factions', el('div.wide', {}, el('div.people', {}, row(me), p.met.map(row)), g.players.length - 1 > p.met.length ? el('p.dim', { style: 'margin-top:12px' }, `${g.players.length - 1 - p.met.length} more on this planet you have not met.`) : ''));
}
function offers() { const o = g.offers.find((x) => x.to === me); if (!o) return; const f = facOf(o.from); let shut; const end = (yes) => { doing(() => { if (yes) { g.offers = g.offers.filter((x) => x !== o); G.makePeace(g, me, o.from); } else G.refuse(g, o); }); if (yes) { tell(); sync(); } shut(); refresh(); offers(); }; shut = UI.modal(`${f.leader.name} offers peace`, el('div', {}, el('div.lead2', {}, bust(f), el('p', {}, `${f.name} will stop fighting if you will. A peace holds for at least ${T.truce_turns} turns.`)), el('div.row.fill', {}, UI.key('Make peace', () => end(true)), UI.key('Fight on', () => end(false))))); }
function finale() {
  G.note(g);
  const o = g.over, won = o && o.winner === me, f = o ? facOf(o.winner) : facOf(me), end = T.endings[f.id], how = !o ? 'Your last city has fallen.' : o.how === 'last' ? `${f.name} is the last people standing.` : o.how === 'score' ? `Turn ${T.last_turn} is over. ${f.name} has the best score.` : `${end.name}: ${end.line}`; keep.write(null);
  page(won ? 'You have won' : o ? `${f.name} has won` : 'You are out', el('div', {}, el('div.lead2', {}, bust(f), el('p', {}, how)), el('div.scroll', {}, el('table', {}, g.players.slice().sort((a, b) => G.score(g, b.id) - G.score(g, a.id)).map((p) => el('tr', {}, el('td', {}, el('b', {}, facOf(p.id).name)), el('td.num', {}, p.out ? 'Gone' : `Score ${G.score(g, p.id)}`), el('td.num', {}, `${G.citiesOf(g, p.id).length} cities, ${p.tech.size} techs`))))), el('div.row.fill', { style: 'margin-top:14px' }, g.log.length ? UI.key('Look back', () => { shutTop(); openPast(); }) : '', UI.key('New game', () => { shutTop(); newGame(); }))));
}

addEventListener('keydown', (e) => {
  if (past && !screen && /^(escape|l)$/i.test(e.key) && !document.querySelector('.modal')) { closePast(); return; }
  if (!g || screen || document.querySelector('.modal') || /INPUT|SELECT/.test(document.activeElement.tagName)) return; const at = document.activeElement === document.body, k = e.key.toLowerCase(); if (past) { if (k === 'm' && at) [...past.keys.children].find((b) => /^(3D|Flat)$/.test(b.textContent)).click(); if (k === ' ' && at) { e.preventDefault(); past.play = !past.play; past.t = 0; [...past.keys.children][1].textContent = past.play ? 'Pause' : 'Play'; } return; } if (e.ctrlKey || e.metaKey || e.altKey) { if (k === 'z' || k === 'y') { e.preventDefault(); if (k === 'y' || e.shiftKey) redo(); else undo(); } return; } const press = (n) => { const b = [...plateBody.querySelectorAll('button')].find((x) => x.textContent === n); if (b && !plate.hidden) b.click(); };
  if (k === 'enter' && at) { if (!busy) todo()[1](); } else if (k === 'n' || (k === 'tab' && at)) { e.preventDefault(); if (free()) next(); } else if (k === ' ' && at) { e.preventDefault(); if (F.busy) F.finish(); else if (aim) strike(sel, aim); else if (sel || sent) go(sel || sent); } else if (k === 'b' && sel && G.kindOf(g, sel.kind).found) settle(sel); else if (k === 'p') order('pass'); else if (k === 'z') order('sleep'); else if (k === 'g') order('guard'); else if (k === 'x') order('explore'); else if (k === 'c' || k === 'escape') back(k === 'c'); else if (k === 'u') { if (e.shiftKey) redo(); else undo(); } else if (k === 'l') openPast(); else if (k === 'm') setFlat(!flatOn); else if (k === 'r') research(); else if (k === 'v') { setOpt('close', !close); UI.toast(close ? 'Close up is on' : 'Close up is off'); refresh(); } else if (k === 'q') press('Slow');
});
// ---- Opening the page where it was left: the address says which screen, the last look says where the camera stood
const lastLook = { key: 'exoplanet.look', read() { try { return JSON.parse(sessionStorage.getItem(this.key)); } catch (e) { return null; } }, write() { try { sessionStorage.setItem(this.key, JSON.stringify(looking())); } catch (e) { /* storage blocked */ } } };
const looking = () => (g && cam && !tape ? { game: `${g.setup.world}|${g.setup.seed}`, x: cam.x, z: cam.z, dist: cam.dist, sel: sel && sel.id } : null);
addEventListener('pagehide', () => lastLook.write()); window.HOT_FREE = () => !busy && !(F && F.busy);
async function boot(kept) { const to = (kept && kept.place) || location.hash.slice(1); if (!to) { menu(); return; } await visit(to); const l = (kept && kept.look) || lastLook.read(); if (l && looking() && l.game === looking().game && !past) { const u = g.units.find((x) => x.id === l.sel && mine(x)); if (u && !city) sel = u; Object.assign(cam, { x: l.x, z: l.z, dist: l.dist, goal: null }); refresh(); } }

// ---- Named moments for the pictures: the player's side is played by the computer, then handed back
async function reel(o = {}) { document.querySelectorAll('.modal').forEach((m) => m.remove()); Object.assign(pickUp, { faction: 'charter', world: worlds.find((w) => w.setting.class === 'temperate').name, size: 'small', level: 'even', map: 1 }, o); const game = G.create(D, setup()); if (o.first) await o.first(game); else { while (game.turn < (o.turn || 1) && !game.over) { for (const p of game.players) { G.begin(game, p.id); for (const e of G.think(game, p.id)); if (game.over) break; } G.round(game); } if ((o.turn || 1) > 1) { G.begin(game, 0); game.players[0].begun = true; } game.news.forEach((x) => { x.read = 1; }); } await open(game); }
/** A war in the middle of a game: the first of our units that can strike an enemy it sees. */
async function battle() { S && (S.paused = false); close = false; await reel({ turn: 80, faction: 'halden', world: worlds.find((w) => w.setting.class === 'arid').name }); const foe = g.players[me].met[0]; if (foe !== undefined) G.declare(g, me, foe); let hit = null; const near = (u) => { for (const b of g.units) if (b.owner === foe && G.unitAt(g, b) === b && seen(b.k) && G.stand(g, u, b)) return [u, b]; return null; }; for (const u of G.unitsOf(g, me)) hit = hit || near(u);
  if (!hit) { const u = G.unitsOf(g, me).find((x) => G.armed(g, x) && G.kindOf(g, x.kind).drive !== 'air' && g.map.near(tileOf(x)).some((t) => t.kind === 'flat' && !G.unitAt(g, t) && !G.cityAt(g, t))), b = g.units.find((x) => x.owner === foe && G.armed(g, x)); b.k = g.map.near(tileOf(u)).find((t) => t.kind === 'flat' && !G.unitAt(g, t) && !G.cityAt(g, t)).k; sync(); hit = [u, b]; }
  [sel, aim] = hit; city = null; Object.assign(cam, { x: tileOf(aim).x, z: tileOf(aim).z, dist: innerWidth < innerHeight ? 13 : 8, goal: null }); refresh(); }
window.MOCKUP_SHOTS = {
  start: () => newGame(), menu: () => menu(), land: () => reel(), middle: async () => { await reel({ turn: 70 }); city = null; const c = G.citiesOf(g, me)[0]; if (c) Object.assign(cam, { x: tileOf(c).x, z: tileOf(c).z, dist: innerWidth < innerHeight ? 17 : 13 }); refresh(); },
  city: async () => { await reel({ turn: 45, faction: 'understory', world: worlds.find((w) => w.setting.class === 'pluvial').name }); const c = G.citiesOf(g, me)[0]; c.project = null; open_(c); Object.assign(cam, { x: tileOf(c).x - (UI.small() ? 0 : 1.6), z: tileOf(c).z, dist: 9, goal: null }); }, place: async () => { placing = 'habitat'; refresh(); }, far: async () => { await reel({ turn: 90, faction: 'halden', world: worlds.find((w) => w.setting.class === 'arid').name }); cam.dist = 34; refresh(); },
  odds: async () => { await battle(); refresh(); }, fight: async () => { await battle(); close = true; strike(sel, aim); S.paused = true; for (let i = 0; i < 600 && !F.busy; i++) { walkAll(1 / 60); if (i % 20 === 0) await 0; } for (let i = 0; i < 90; i++) glide(1 / 30); for (let i = 0; i < 82; i++) F.tick(1 / 60, [...pieces.values(), ...wrecks]); S.step(1 / 600); S.step(1 / 600); },
  research: () => research(), people: () => people(), flat: async () => { await reel({ turn: 70 }); setFlat(true); const c = G.citiesOf(g, me)[0]; if (c) { open_(c); city = null; Object.assign(cam, { x: tileOf(c).x, z: tileOf(c).z }); } refresh(); }, log: async () => { openPast(); turnTo(48); },
};
