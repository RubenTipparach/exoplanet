// A ship seen whole (openspec change space-program): the model a player can turn by hand, and a white arrow from each name to its part.
// Drawn only when something changed.
(function () {
  'use strict';
  const T = THREE, PI = Math.PI, METER = 10; /** A unit of the models is ten meters. */
  let R = null, scene, cam, ship = null, box = null, over, state = { yaw: 0.42, pitch: 0.30, zoom: 1 }, due = 0;
  /** Put a ship on show in a box. `o`: parts, faction, rows [{ id, n, name }], pick(id), on (the part in hand). */
  function open(at, o) {
    box = at; if (!R) {
      R = new T.WebGLRenderer({ antialias: true, alpha: true }); R.outputEncoding = T.sRGBEncoding; R.toneMapping = T.ACESFilmicToneMapping; R.toneMappingExposure = 0.92; R.setClearAlpha(0); R.setPixelRatio(Math.min(devicePixelRatio || 1, 2)); scene = new T.Scene(); cam = new T.PerspectiveCamera(14, 1, 0.1, 80);
      const key = new T.DirectionalLight('#fff1e0', 3.0), rim = new T.DirectionalLight('#7fb4ff', 1.6), front = new T.DirectionalLight('#ffe9cc', 0.9); key.position.set(-1.5, 2.6, 2.4); rim.position.set(1.5, 1.2, -2.6); front.position.set(0.3, 0.7, 3); scene.add(key, rim, front, new T.HemisphereLight('#a9bdd4', '#3a322a', 0.85)); hands(R.domElement);
    }
    over = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); over.setAttribute('class', 'arrows'); R.domElement.className = 'opened'; box.replaceChildren(R.domElement, over); if (ship) { scene.remove(ship.g); ship.g.traverse((x) => { if (x.geometry) { x.geometry.dispose(); } }); ship.mat.dispose(); }
    const model = Ship3D.model(o.parts, o.faction), mat = Build3D.unitMaterial(Ship3D.light(), { dust: 0, lit: 0.7 }), g = new T.Group();
    const mesh = new T.Mesh(model.geometry('space'), mat); mesh.geometry.computeBoundingBox(); const bb = mesh.geometry.boundingBox, mid = bb.getCenter(new T.Vector3()); g.add(mesh); g.children.forEach((x) => x.position.copy(mid).negate()); scene.add(g); const size = bb.getSize(new T.Vector3());
    ship = { g, o, mat, mid, size, spots: model.spots, tags: o.rows.map((r) => { const e = document.createElement('button'); e.className = 'arrowed' + (o.on === r.id ? ' on' : ''); e.textContent = r.name; e.onclick = () => o.pick(r.id); box.append(e); return { ...r, e }; }) };
    if (ship.watch) ship.watch.disconnect(); const watch = new ResizeObserver(() => draw()); watch.observe(box); ship.watch = watch; draw(); return { length_m: size.x * METER, width_m: Math.max(size.y, size.z) * METER };
  }
  const draw = () => { if (!due) due = requestAnimationFrame(() => { due = 0; paint(); }); };
  function paint() {
    if (!ship || !box || !box.isConnected) return; const r = box.getBoundingClientRect(), w = r.width, h = r.height; if (!w || !h) return; const tall = h > w * 0.95, lean = tall ? 0.95 : 0.34; R.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix();
    ship.g.quaternion.setFromAxisAngle(new T.Vector3(0, 0, 1), lean).multiply(new T.Quaternion().setFromAxisAngle(new T.Vector3(0, 1, 0), state.yaw)).multiply(new T.Quaternion().setFromAxisAngle(new T.Vector3(1, 0, 0), state.pitch));
    // How far off the player stands depends on the ship and the screen, never on how the ship is turned
    const s = ship.size, tan = Math.tan(cam.fov * PI / 360), half = s.x / 2, thick = 0.30, need = Math.max(0.5, (half * Math.sin(lean) + thick) / tan, (half * Math.cos(lean) + thick) / tan / cam.aspect); const d = need * (tall ? 1.16 : 1.04) / state.zoom + 0.3; cam.position.set(0, 0, d); cam.lookAt(0, 0, 0); cam.updateMatrixWorld(); R.render(scene, cam); ship.g.updateMatrixWorld();
    names(w, h, tall);
  }
  const spot = (a, w, h) => { const p = new T.Vector3(...a).sub(ship.mid).applyMatrix4(ship.g.matrixWorld).project(cam); return [(p.x * 0.5 + 0.5) * w, (0.5 - p.y * 0.5) * h]; };
  /** Set the names round the ship so that none lies on another, and draw an arrow from each to its part. */
  function names(w, h, tall) {
    const a = spot([0, 0, 0], w, h), z = spot([ship.size.x, 0, 0], w, h), len = Math.hypot(z[0] - a[0], z[1] - a[1]) || 1, ax = [(z[0] - a[0]) / len, (z[1] - a[1]) / len]; if (Math.hypot(z[0] - a[0], z[1] - a[1]) < 40) { ax[0] = 1; ax[1] = 0; } let nm = [ax[1], -ax[0]]; if (nm[1] > 0) nm = [-nm[0], -nm[1]];
    const away = Math.min(w, h) * (tall ? 0.30 : 0.27), L = ship.tags.map((t, i) => { const ends = ship.spots.filter((s) => s.id === t.id).flatMap((s) => s.at).slice(0, 4).map((q) => spot(q, w, h)), side = i % 2 ? -1 : 1, m = [0, 1].map((k) => ends.reduce((n, q) => n + q[k], 0) / ends.length), bw = t.e.offsetWidth, bh = Math.min(t.e.offsetHeight, 34); const r_ = document.createRange(); r_.selectNodeContents(t.e); return { t, ends, bw, bh, e_: r_.getBoundingClientRect().height + 2, x: m[0] + nm[0] * away * side, y: m[1] + nm[1] * away * side }; }), keep = [...box.parentNode.querySelectorAll('.traits,.told')].map((e) => { const q = e.getBoundingClientRect(), o = box.getBoundingClientRect(); return { x: q.left - o.left + q.width / 2, y: q.top - o.top + q.height / 2, bw: q.width, bh: q.height, set: true }; });
    const all = [...L, ...keep]; for (let k = 0; k < 160; k++) { let hit = false; for (const p of L) { p.x = EXO.clamp(p.x, p.bw / 2 + 4, w - p.bw / 2 - 4); p.y = EXO.clamp(p.y, p.bh / 2 + 4, h - p.bh / 2 - 4); for (const q of all) if (q !== p) { const dx = (p.bw + q.bw) / 2 + 8 - Math.abs(p.x - q.x), dy = (p.bh + q.bh) / 2 + 6 - Math.abs(p.y - q.y); if (dx <= 0 || dy <= 0) continue; hit = true; const f = q.set ? 1 : 0.5; if (dx < dy) { const v = (p.x < q.x || (p.x === q.x && !q.set) ? -1 : 1) * dx * f; p.x += v; if (!q.set) q.x -= v; } else { const v = (p.y < q.y ? -1 : 1) * dy * f; p.y += v; if (!q.set) q.y -= v; } } } if (!hit) break; }
    over.setAttribute('viewBox', `0 0 ${w} ${h}`); let out = ''; for (const p of L) { p.t.e.style.transform = `translate(${Math.round(p.x - p.bw / 2)}px,${Math.round(p.y - p.t.e.offsetHeight / 2)}px)`; const on = p.t.id === ship.o.on; for (const [ex, ey] of p.ends) { const dx = ex - p.x, dy = ey - p.y, f = Math.min(1, Math.min((p.bw / 2 + 3) / Math.max(1e-3, Math.abs(dx)), (Math.min(p.bh, p.e_) / 2 + 2) / Math.max(1e-3, Math.abs(dy)))), sx = p.x + dx * f, sy = p.y + dy * f, l = Math.hypot(ex - sx, ey - sy); if (l < 8) continue; const ux = (ex - sx) / l, uy = (ey - sy) / l, hx = ex - ux * 13, hy = ey - uy * 13, line = `M${sx.toFixed(1)} ${sy.toFixed(1)}L${hx.toFixed(1)} ${hy.toFixed(1)}`, head = `M${ex.toFixed(1)} ${ey.toFixed(1)}L${(hx - uy * 5).toFixed(1)} ${(hy + ux * 5).toFixed(1)}L${(hx + uy * 5).toFixed(1)} ${(hy - ux * 5).toFixed(1)}Z`; out += `<path d="${line}" class="back"/><path d="${head}" class="back"/><path d="${line}"${on ? ' class="on"' : ''}/><path d="${head}" class="head${on ? ' on' : ''}"/>`; } } over.innerHTML = out;
  }
  /** Drag sideways to turn, up or down to roll it about its own length, wheel or pinch to come closer. Nothing else changes how near it is. */
  function hands(cv) {
    const F = new Map(); let gap = 0; const zoom = (k) => { state.zoom = EXO.clamp(state.zoom * k, 0.7, 3.2); draw(); }; cv.addEventListener('pointerdown', (e) => { cv.setPointerCapture(e.pointerId); F.set(e.pointerId, [e.clientX, e.clientY]); gap = 0; });
    cv.addEventListener('pointermove', (e) => { const p = F.get(e.pointerId); if (!p) return; const dx = e.clientX - p[0], dy = e.clientY - p[1]; F.set(e.pointerId, [e.clientX, e.clientY]); if (F.size === 1) { state.yaw += dx * 0.008; state.pitch += dy * 0.008; draw(); } else { const [a, b] = [...F.values()], l = Math.hypot(a[0] - b[0], a[1] - b[1]); if (gap) zoom(l / gap); gap = l; } });
    for (const n of ['pointerup', 'pointercancel']) cv.addEventListener(n, (e) => { F.delete(e.pointerId); gap = 0; }); cv.addEventListener('wheel', (e) => { e.preventDefault(); zoom(Math.exp(-e.deltaY * 0.0012)); }, { passive: false }); cv.addEventListener('contextmenu', (e) => e.preventDefault());
  }
  /** Look at a ship afresh. */
  const fresh = () => { state = { yaw: 0.42, pitch: 0.30, zoom: 1 }; };
  window.ShipView = { open, draw, fresh, state: () => state };
})();
