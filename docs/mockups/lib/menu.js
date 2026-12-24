// The game's menu: Continue, New Game, Multiplayer, Load, Options, and the screens behind them. Drawn over a still picture of a
// planet, with the 3D stopped. It shares play.js's names (g, open, keep, page and the rest), and play.js starts it.
'use strict';

// ---- Saved games. The game being played is in localStorage and saved at every step. Kept copies are in IndexedDB, which has room for them
const SAVES = {
  door: null,
  open() { return this.door || (this.door = new Promise((ok, no) => { const r = indexedDB.open('exoplanet', 1); r.onupgradeneeded = () => r.result.createObjectStore('saves', { keyPath: 'id' }); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); }).catch((e) => { this.door = null; throw e; })); },
  async ask(mode, fn) { const db = await this.open(); return new Promise((ok, no) => { const t = db.transaction('saves', mode), r = fn(t.objectStore('saves')); t.oncomplete = () => ok(r.result); t.onerror = t.onabort = () => no(t.error); }); },
  list() { return this.ask('readonly', (s) => s.getAll()).then((L) => L.filter((x) => x.id !== 'log').sort((a, b) => b.when - a.when)); }, put(x) { return this.ask('readwrite', (s) => s.put(x)); }, drop(id) { return this.ask('readwrite', (s) => s.delete(id)); },
};
/** The log of the game being played. It outgrows localStorage in a long game of many players, so it is kept here. */
const keepLog = { write(text) { oldLog.write(null); return (text ? SAVES.put({ id: 'log', text }) : SAVES.drop('log')).catch(() => {}); }, async read() { try { const x = await SAVES.ask('readonly', (s) => s.get('log')); return (x && x.text) || oldLog.read(); } catch (e) { return oldLog.read(); } } };
const keepId = shelf('exoplanet.id'), newId = () => Date.now().toString(36);
/** The game in localStorage as one record, with what a list needs to show it. */
function current() { const text = keep.read(); if (!text) return null; try { const o = JSON.parse(text); return { game: keepId.read() || 'first', turn: o.turn, world: o.setup.world, faction: o.setup.factions[Math.max(0, o.setup.human)], when: Date.now(), text }; } catch (e) { return null; } }
/** Keep a copy: `own` is one the player asked for, otherwise it is the last state of a game being left, one for each game. */
async function store(own) { const c = current(); if (!c) return false; try { await SAVES.put({ ...c, log: await keepLog.read(), own, id: own ? 'save-' + newId() : 'auto-' + c.game }); if (!own) for (const x of (await SAVES.list()).filter((y) => !y.own).slice(10)) await SAVES.drop(x.id); return true; } catch (e) { return false; } }
/** Put a kept copy back in play. The game it takes the place of is kept first. */
async function load(x) { const c = current(); if (c && c.game !== x.game && !(await store(false))) { UI.toast('No room to keep the game you are in'); return; } if (!G.load(x.text, D)) { UI.toast('That save is from an older draft'); return; } if (past) closePast(true); g = null; keep.write(x.text); await keepLog.write(x.log); keepId.write(x.game); await resume(); }
async function landNow() { const c = current(); if (c && !(await store(false))) UI.toast('The last game could not be kept'); keepId.write(newId()); await open(G.create(D, setup())); }

// ---- Options, kept in this browser
const keepOpts = shelf('exoplanet.options'), OPTS = Object.assign({ fps: UI.small() || matchMedia('(pointer: coarse)').matches ? 30 : 60, sharp: 1, close: false, slow: false }, JSON.parse(keepOpts.read() || '{}'));
function setOpt(k, v) { OPTS[k] = v; keepOpts.write(JSON.stringify(OPTS)); useOpts(); }
function useOpts() { close = OPTS.close; slow = OPTS.slow; if (S) S.tune(OPTS); if (F) F.rate = slow ? W.timing.slow : 1; }

// ---- The screens
const pickUp = { faction: 'charter', world: worlds.find((w) => w.setting.class === 'temperate').name, size: UI.small() ? 'small' : 'standard', rivals: 0, level: 'even', map: 1 };
let screen = null, shown = null; /** `shown` names the screen that is up: menu, new, multiplayer, load or options. */
/** Is there a game behind the menu to go back to? */
const behind = () => !!g && !tape;
function stand(name, body, o = {}) {
  if (tape) closePast(true); if (shutTop) shutTop(); const f = facOf_(), w = worlds.find((x) => x.name === (o.world || (behind() ? g.setup.world : (current() || pickUp).world))) || worlds[0]; UI.skin(o.skin || f);
  const to = name === 'menu' ? (behind() ? unscreen : null) : menu, next = el('div', { id: 'start', class: 'at-' + name, style: `background-image:url(ui/world-${w.setting.class}.jpg)` }, el('div.panel', {}, name === 'menu' ? '' : el('header', {}, el('h2', {}, o.title), el('button.key.x', { 'aria-label': 'Back to the menu', onclick: menu }, '✕')), body, o.foot || ''));
  if (screen) screen.replaceWith(next); else document.body.append(next); screen = next; shown = name; screen.back = to; if (S) S.paused = true; here();
}
const facOf_ = () => facs.find((x) => x.id === (behind() ? g.players[me].faction : (current() || pickUp).faction)) || facs[0];
const unscreen = () => { if (shutTop) shutTop(); if (screen) screen.remove(); screen = shown = null; UI.skin(facOf(me)); if (S) S.paused = false; here(); };
const line = (x) => `${nameOf(facs.find((f) => f.id === x.faction))}, ${x.world}, turn ${x.turn}`;
function menu() {
  if (tape) closePast(true); const c = behind() ? { faction: g.players[me].faction, world: g.setup.world, turn: (past ? past.live : g).turn } : current(), big = (name, on, more, off) => { const b = UI.key(name, on, { disabled: off }); b.classList.add('big'); if (more) b.append(el('small', {}, more)); return b; };
  stand('menu', el('div.body', {}, el('h1', {}, 'Exoplanet'), el('nav', { 'aria-label': 'Game menu' }, big('Continue', () => { if (behind()) unscreen(); else goOn(); }, c && line(c), !c), big('New Game', newGame), big('Multiplayer', multiplayer), big('Load', loadScreen), big('Options', options)), window.HOT && HOT.mine ? el('p.ver', {}, `Version ${HOT.mine}, ${new Date(HOT.built).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })}`) : ''));
}
async function goOn() { if (!(await resume())) { keep.write(null); UI.toast('That save is from an older draft'); menu(); } }
function newGame() {
  const f = facs.find((x) => x.id === pickUp.faction), w = worlds.find((x) => x.name === pickUp.world), c = classes[w.setting.class], end = T.endings[f.id], set = (k) => (v) => { pickUp[k] = v; newGame(); }, go = UI.key('Land', landNow); go.classList.add('big');
  stand('new', el('div.body', {},
    el('div.peoples', { role: 'group', 'aria-label': 'Your faction' }, facs.map((x) => el('button', { style: `--c:${x.colors.accent}`, 'aria-pressed': String(x === f), title: x.name, onclick: () => set('faction')(x.id) }, facePic(x), el('b', {}, nameOf(x)), el('small', {}, icon(x.id), x.short)))),
    el('div.two', {}, el('figure.boss', {}, el('img', { src: `people/wall/${f.id}-1.webp`, alt: '' }), el('figcaption', {}, el('b', {}, f.leader.name), f.leader.title)), el('div.about', {}, el('h2', {}, f.name), el('p', {}, f.belief), el('dl', { style: 'margin:0' }, el('dt', {}, `Your ending: ${end.name}`), el('dd', {}, end.line))),
      el('div.fields', {}, UI.select('Planet', Object.entries(classes).map(([id, k]) => [k.name, worlds.filter((x) => x.setting.class === id).map((x) => [x.name, x.name])]), w.name, set('world')), el('p.world', {}, el('b', {}, c.name), ` ${w.setting.gravity_g.toFixed(2)} g. ${c.line || ''}`), UI.select('Size', Object.entries(T.sizes).map(([id, s]) => [id, `${s.name}, ${s.cols} by ${s.rows}`]), pickUp.size, (v) => { pickUp.size = v; pickUp.rivals = 0; newGame(); }), UI.select('Players', Array.from({ length: T.sizes.huge.rivals }, (_, i) => [i + 1, String(i + 2)]).filter(([n]) => n <= T.sizes[pickUp.size].rivals * 1.5 + 1), pickUp.rivals || T.sizes[pickUp.size].rivals, (v) => { pickUp.rivals = +v; }), UI.select('Level', Object.entries(T.levels).map(([id, l]) => [id, l.name]), pickUp.level, set('level')), UI.select('Map', Array.from({ length: 12 }, (_, i) => [i + 1, `Map ${i + 1}`]), pickUp.map, (v) => { pickUp.map = +v; }), el('p.dim', { style: 'margin:0;font-size:12.5px;align-self:center' }, T.levels[pickUp.level].line)))), { title: 'New Game', foot: el('div.row.fill', {}, go), world: w.name, skin: f });
}
/** Drafted only: rooms need a service that does not exist yet (openspec/changes/online-play). Nothing here pretends to connect. */
function multiplayer() {
  const f = facOf_(), seat = (x, who) => el('div.seat', { style: `--c:${x ? x.colors.accent : '#5b6a72'}` }, x ? facePic(x) : el('i'), el('b', {}, who), el('small', {}, x ? x.short : 'Open'));
  stand('multiplayer', el('div.body', {}, el('p.soon', {}, el('b', {}, 'Not built yet. '), 'This is a draft of how a room will look.'), el('div.halves', {}, el('section', {}, el('h3', {}, 'Host a room'), el('p.dim', {}, 'You get a code to send to friends. Computer factions fill the empty seats.'), UI.key('Host', null, { disabled: true })), el('section', {}, el('h3', {}, 'Join a room'), el('label.f', {}, el('span', {}, 'Code'), el('input', { type: 'text', disabled: true, placeholder: 'ABCD' })), UI.key('Join', null, { disabled: true }))), el('h3', {}, 'Seats'), el('div.seats', {}, seat(f, 'You'), seat(null, 'Friend'), seat(null, 'Friend'), seat(facs.find((x) => x !== f), 'Computer'))), { title: 'Multiplayer' });
}
async function loadScreen() {
  const rows = el('div.saves', {}, el('p.dim', {}, 'Reading')), now = current(), row = (x, last) => { const f = facs.find((y) => y.id === x.faction), gone = last ? null : UI.key('Delete', async () => { if (gone.textContent === 'Delete') { gone.textContent = 'Sure?'; setTimeout(() => { gone.textContent = 'Delete'; }, 3000); return; } await SAVES.drop(x.id); fill(); }); return el('div.save', { style: `--c:${f.colors.accent}` }, el('button', { onclick: () => (last ? (behind() ? unscreen() : goOn()) : load(x)) }, facePic(f), el('span', {}, el('b', {}, line(x)), el('small', {}, last ? 'The game you are playing' : `${x.own ? 'Saved' : 'Left'} ${new Date(x.when).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })}`))), gone); };
  const fill = async () => { let L = [], no = ''; try { L = await SAVES.list(); } catch (e) { no = 'This browser will not keep saves here'; } const R = [now && row(now, true), ...L.filter((x) => x.own || !now || x.game !== now.game).map((x) => row(x))].filter(Boolean); rows.replaceChildren(...(R.length ? R : [el('p.dim', {}, no || 'No saved games')])); if (no && R.length) rows.append(el('p.dim', {}, no)); };
  const save = UI.key('Save now', async () => { UI.toast(await store(true) ? 'Saved' : 'Could not save here'); fill(); }, { disabled: !now }), watchKey = UI.key('Watch a playtest', playtests); for (const b of [save, watchKey]) b.classList.add('big');
  stand('load', el('div.body', {}, rows), { title: 'Load', foot: el('div.row.fill', {}, save, watchKey) }); await fill();
}
function options() {
  const row = (name, list, now, on) => el('div.opt', { role: 'group', 'aria-label': name }, el('span', {}, name), el('div.row', {}, list.map(([v, n]) => UI.key(n, () => { on(v); options(); }, { on: v === now })))), yes = [[true, 'On'], [false, 'Off']], opt = (k) => (v) => setOpt(k, v);
  stand('options', el('div.body', {}, row('Frames a second', [[30, '30'], [60, '60']], OPTS.fps, opt('fps')), row('Sharpness', [[0.7, 'Low'], [1, 'Normal'], [1.5, 'High']], OPTS.sharp, opt('sharp')), row('Map', [[false, '3D'], [true, 'Flat']], flatOn, (v) => { if (cam) setFlat(v); else { flatOn = v; keepFlat.write(v ? '1' : null); } }), row('Close up in fights', yes, OPTS.close, opt('close')), row('Slow fights', yes, OPTS.slow, opt('slow'))), { title: 'Options' });
}
const SCREENS = { menu, new: newGame, multiplayer, load: loadScreen, options };
addEventListener('keydown', (e) => { if (e.key === 'Escape' && screen && screen.back && !document.querySelector('.modal')) { e.stopImmediatePropagation(); screen.back(); } });

// Everything is loaded: open where the page was left, or at the menu
{ const h = window.claude && window.claude.hot; if (h && h.snapshot) h.snapshot(() => ({ place: place(), look: looking() })); if (h && h.ready) h.ready(boot); else boot(h && h.data); }
window.MOCKUP_READY = true;
