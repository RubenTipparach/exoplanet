// A playtester's hands and eyes on docs/mockups/play.html. It opens the real page headless and plays it only through what a
// person can press: hexes, tags, keys and the map dial. Drawing is skipped while nobody watches; the page's own clock is
// stepped instead, so a game that takes hours in software rendering takes minutes. Every press is noted, with the save it
// was made from, so tools/playtest/film.mjs can play any turn again and record it.
import { createRequire } from 'node:module';
import path from 'node:path';
import fs from 'node:fs';
import http from 'node:http';
const { chromium } = createRequire(import.meta.url)('playwright');
const ROOT = path.resolve(process.env.PLAY_ROOT || 'docs/mockups'), MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.mp4': 'video/mp4' };

/** Runs in the page before its own scripts: long timers wait on a clock we step. */
function clock() {
  const real = window.setTimeout.bind(window), q = []; let now = 0, id = 1e6;
  window.setTimeout = (f, ms = 0, ...a) => { if (ms < 100) return real(f, ms, ...a); q.push({ at: now + ms, f, a, id: ++id }); return id; };
  const clear = window.clearTimeout.bind(window); window.clearTimeout = (i) => { const n = q.findIndex((x) => x.id === i); if (n >= 0) q.splice(n, 1); else clear(i); };
  window.PT = { real, errors: [], run(dt) { now += dt * 1000; for (const x of q.filter((x) => x.at <= now)) { q.splice(q.indexOf(x), 1); x.f(...x.a); } } };
}

export async function launch({ width = 1280, height = 720, touch = false, calm = false } = {}) {
  const server = http.createServer((q, r) => { if (q.url.startsWith('/version.json')) { r.writeHead(200, { 'content-type': 'application/json' }).end('{"css":"0","js":"0"}'); return; } /* never a newer one in the middle of a game */ const f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(ROOT) || !fs.existsSync(f)) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }).end(fs.readFileSync(f)); });
  await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
  const browser = await chromium.launch({ proxy: process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY, bypass: 'localhost,127.0.0.1' } : undefined, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-accelerated-2d-canvas'] });
  const context = await browser.newContext({ viewport: { width, height }, hasTouch: touch, ...(calm ? { reducedMotion: 'reduce' } : {}) }), page = await context.newPage(), errors = [];
  page.on('pageerror', (e) => errors.push(e.message)); page.on('console', (m) => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
  await page.addInitScript(clock); if (calm) await page.addInitScript(() => { try { localStorage.setItem('exoplanet.space', 'flat'); } catch (e) { /* a page with no store */ } }); // nobody watches: the flat map of space, and a sky that does not move
  const H = new Hands(page, errors, `http://127.0.0.1:${server.address().port}/play.html?live&awake`); H.close = async () => { await browser.close(); server.close(); }; await H.load(); return H;
}

export class Hands {
  constructor(page, errors, url) { Object.assign(this, { page, errors, url, acts: [], camera: null }); }
  async load() { await this.page.goto(this.url, { timeout: 100000 }); await this.page.waitForFunction(() => window.MOCKUP_READY, null, { timeout: 100000 }); }
  ev(f, a) { return this.page.evaluate(f, a); }
  /** Step the page's clock without drawing until nothing moves, or, with a camera on, draw and record each step. */
  async settle(sec = 0.8, most = 120) {
    if (this.camera) return this.camera.roll(sec, most);
    return this.ev(async ([sec, most]) => {
      if (!S) return; S.paused = true; let quiet = 0, t = 0; const dt = 1 / 15;
      while (quiet < sec && t < most) { t += dt; glide(dt); cam.update(dt, S.w, S.h, view ? view.y : 0); walkAll(dt); F.tick(dt, [...pieces.values(), ...wrecks]); PT.run(dt); await new Promise((ok) => PT.real(ok, 0)); quiet = busy || F.busy || cam.goal || [...pieces.values()].some((p) => p.path.length) ? 0 : quiet + dt; }
      if (typeof past === 'undefined' || !past) { tags(); lab.tick(S.w, S.h); } return t;
    }, [sec, most]);
  }
  /** Note a press, with the save it was made from. */
  async note(a) { const [turn, save] = await this.ev(() => [g ? g.turn : 0, null]); this.acts.push({ turn, ...a }); }
  /** Where a hex is on the screen, and what lies on top of it. */
  spot(k) { return this.ev((k) => { if (cam.flat) { S.step(1 / 60); let over = null; for (let y = 6; y < S.h; y += 7) for (let x = 6; x < S.w; x += 7) { const p = cam.pick({ clientX: x, clientY: y }); if (!p || p.k !== k) continue; const e = document.elementFromPoint(x, y); if (e && (e === S.renderer.domElement || e.tagName === 'CANVAS' && e !== dialMap)) { const q = cam.pick({ clientX: x + 7, clientY: y + 7 }); if (q && q.k === k) return { x: x + 4, y: y + 4 }; } else over = e; } return over ? { over: over.className + '' } : { off: true }; } cam.update(0, S.w, S.h, view ? view.y : 0); tags(); lab.tick(S.w, S.h); const t = g.map.tiles.get(k), v = new THREE.Vector3(); let best = null; for (const [dx, dz] of [[0, 0], [0, 0.45], [0.4, 0.2], [-0.4, 0.2], [0, -0.45], [0.35, -0.3], [-0.35, -0.3]]) { v.set(t.x + dx, Math.max(0.12, t.h > 0.5 ? t.h * 0.8 : 0.12), t.z + dz).project(cam.cam); const x = (v.x * 0.5 + 0.5) * S.w, y = (0.5 - v.y * 0.5) * S.h; if (v.z > 1 || x < 4 || y < 4 || x > S.w - 4 || y > S.h - 4) continue; const e = document.elementFromPoint(x, y); if (e !== S.renderer.domElement) { best = best || { over: e ? (e.className || e.id || e.tagName) + '' : 'nothing' }; continue; } const p = cam.pick({ clientX: x, clientY: y }); if (p && p.k === k) return { x, y }; } return best || { off: true }; }, k); }
  /** Tap a hex. Off the screen, or under a panel, the map dial brings it into view first, as a person would. */
  /** Click a hex: left to pick what is there, or right, as an order for the unit in hand. */
  async hex(k, why, order) {
    let s = await this.spot(k); for (let i = 0; i < 3 && s.x === undefined; i++) { const how = await this.centre(k, i); if (!how) break; s = await this.spot(k); }
    if (s.x === undefined) { this.last = `cannot reach hex ${k}: ${JSON.stringify(s)}`; return false; }
    this.acts.push({ do: order ? 'order' : 'hex', k, why }); if (this.camera) await this.camera.point(s.x, s.y); await this.page.mouse.move(s.x, s.y); await this.page.mouse.click(s.x, s.y, { button: order ? 'right' : 'left' }); await this.settle(0.2); return true;
  }
  async centre(k, i = 0) { const p = await this.ev(([k, i]) => { drawDial(); const t = g.map.tiles.get(k), b = dialMap.getBoundingClientRect(), z = t.z + [0, 2, -2][i] * cam.dist / 12, x = t.x + [0, 2, -3][i] * cam.dist / 12; return b.width ? { x: b.left + (scale.ox + x * scale.s) * b.width / 380, y: b.top + (scale.oy + z * scale.s) * b.height / 380 } : null; }, [k, i]); if (!p) return false; const top = await this.ev((p) => document.elementFromPoint(p.x, p.y) === dialMap, p); if (!top) { this.dialMiss = (this.dialMiss || 0) + 1; await this.ev((k) => { const t = g.map.tiles.get(k); cam.goal = { x: t.x, z: t.z }; }, k); } else await this.page.mouse.click(p.x, p.y); await this.settle(0.1); return true; }
  /** Press a key or button by its words, inside `box`. Returns false when there is none to press. */
  async press(text, box = 'body', why, o = {}) {
    const p = await this.ev(([text, box, starts, label]) => { const all = [...document.querySelectorAll(box + ' button')].filter((b) => { const t = label ? b.getAttribute('aria-label') || '' : b.textContent.trim(); return (starts ? t.startsWith(text) : t === text) && b.offsetParent !== null; }), b = all.find((x) => !x.disabled); if (!b) return { no: all.length ? 'disabled' : 'missing' }; b.scrollIntoView({ block: 'nearest', inline: 'nearest' }); const r = b.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2, e = document.elementFromPoint(x, y); return { x, y, hid: !(e && (e === b || b.contains(e))) && (e ? (e.className.baseVal ?? e.className) || e.id || e.tagName : 'off screen') }; }, [text, box, !!o.starts, !!o.label]);
    if (p.no) { this.last = `${text}: ${p.no}`; return false; } if (p.hid) { this.last = `${text} is covered by ${p.hid}`; this.covered = [...(this.covered || []), this.last]; return false; }
    this.acts.push({ do: 'press', text, box, starts: !!o.starts, why }); if (this.camera) await this.camera.point(p.x, p.y); await this.page.mouse.move(p.x, p.y); await this.page.mouse.click(p.x, p.y); await this.settle(o.settle ?? 0.1); return true;
  }
  /** Right click a stop on the map of the system, which is brought into view first when it is off the edge or under the card. */
  async rail(id) {
    const p = await this.ev((id) => { const cv = document.querySelector('.rails'), n = sky.sys.nodes[id], b = cv.getBoundingClientRect(), at = () => { const [x, y] = sky.mark(n); return { x: b.left + x, y: b.top + y }; }, hit = (q) => document.elementFromPoint(q.x, q.y) === cv; let q = at(); if (!hit(q)) { sky.view.x = n.x; sky.view.y = n.y; sky.live(); q = at(); } return hit(q) ? q : null; }, id);
    if (!p) { this.last = `cannot reach stop ${id}`; return false; } this.acts.push({ do: 'rail', id }); await this.page.mouse.move(p.x, p.y); await this.page.mouse.click(p.x, p.y, { button: 'right' }); await this.settle(0.1); return true;
  }
  async pressPick(name) { return this.press(name, '#hand', null, { starts: true }); }
  async key(k, why, sec = 0.2) { this.acts.push({ do: 'key', k, why }); await this.page.keyboard.press(k); await this.settle(sec); }
  /** Start a game from the start screen, by its own controls. */
  async start({ faction, world, size, level, map }) {
    const f = await this.ev((id) => EXO_DATA.factions.factions.find((x) => x.id === id), faction); if (!await this.press('New Game', '#start')) throw new Error(this.last); if (!await this.press(f.leader.name.split(' ')[0] + f.short, '#start .peoples')) throw new Error(this.last);
    for (const [label, v] of [['Planet', world], ['Size', size], ['Level', level], ['Map', String(map)]]) if (v) await this.page.locator('#start label.f', { hasText: new RegExp('^' + label) }).first().locator('select').selectOption(v);
    if (!await this.press('Land', '#start')) throw new Error(this.last); await this.page.waitForFunction(() => g && !document.getElementById('wait') && !document.getElementById('start'), null, { timeout: 100000 }); await this.settle(1);
  }
  async resume() { await this.press('Continue', '#start', null, { starts: true }); await this.page.waitForFunction(() => g && !document.getElementById('wait') && !document.getElementById('start'), null, { timeout: 100000 }); await this.settle(0.5); }
  save() { return this.ev(() => localStorage.getItem('exoplanet.game')); }
  async restore(text) { await this.ev((t) => localStorage.setItem('exoplanet.game', t), text); await this.load(); await this.resume(); }
  async shot(file, scale) { if (await this.ev(() => !!S && !document.getElementById('start'))) await this.ev(() => { S.step(1 / 60); }); await this.page.screenshot({ path: file, timeout: 60000, ...(file.endsWith('.jpg') ? { type: 'jpeg', quality: 86 } : {}) }); }
}
