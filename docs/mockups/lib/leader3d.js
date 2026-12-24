// The seven leaders, live: loads a rigged figure (people/<faction>.glb, from tools/blender/rig_leaders.py), lights it as its
// place was lit, and moves it. The figure rests in the pose it was sculpted in, and every motion is a turn away from that
// pose, in data/leader_moves.json. Feet stay planted, and a hand that holds something or rests on a hip stays there.
// Angles are degrees about the figure's own axes: x bends forward, y turns to their left, z leans to their right.
'use strict';
const Leader3D = (() => {
  const T = THREE, V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z), rad = Math.PI / 180, ease = (t) => t * t * (3 - 2 * t), clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  // Blender's AgX, medium high contrast, so the live figure and the rendered place share one film (fit after B. Wrensch's minimal AgX, MIT).
  T.ShaderChunk.tonemapping_pars_fragment = T.ShaderChunk.tonemapping_pars_fragment.replace('vec3 CustomToneMapping( vec3 color ) { return color; }', `vec3 CustomToneMapping( vec3 c ) { c *= toneMappingExposure;
    c = mat3(0.842479062253094, 0.0423282422610123, 0.0423756549057051, 0.0784335999999992, 0.878468636469772, 0.0784336, 0.0792237451477643, 0.0791661274605434, 0.879142973793104) * c;
    c = clamp((log2(max(c, 1e-10)) + 12.47393) / 16.5, 0.0, 1.0); vec3 a = c * c, b = a * a; c = 15.5 * b * a - 40.14 * b * c + 31.96 * b - 6.868 * a * c + 0.4298 * a + 0.1191 * c - 0.00232;
    c = pow(max(c, 0.0), vec3(1.18)); float l = dot(c, vec3(0.2126, 0.7152, 0.0722)); c = l + 1.12 * (c - l);
    c = mat3(1.19687900512017, -0.0528968517574562, -0.0529716355144438, -0.0980208811401368, 1.15190312990417, -0.0980434501171241, -0.0990297440797205, -0.0989611768448433, 1.15107367264116) * c; return pow(clamp(c, 0.0, 1.0), vec3(2.2)); }`);
  const EYE = V(0, 1.32, 5.2), LOOK = V(0, 0.955, 0), HIGH = 2.26, DIST = EYE.distanceTo(LOOK);          // the camera the places were rendered with (scene_kit.shoot)

  /** A value along [[t, ...values], ...], eased between keys. */
  function along(keys, t) { if (t <= keys[0][0]) return keys[0].slice(1); for (let i = 1; i < keys.length; i++) if (t < keys[i][0]) { const a = keys[i - 1], b = keys[i], u = ease((t - a[0]) / (b[0] - a[0])); return a.slice(1).map((v, k) => v + (b[k + 1] - v) * u); } return keys[keys.length - 1].slice(1); }
  /** What a mouth does to say a line: [[seconds, open, round], ...]. Vowels open it, lips meet on m, b and p. */
  function speech(line) { const out = [[0, 0, 0]]; let t = 0.12; for (const w of line.toLowerCase().match(/[a-z']+|[.,:?!]/g) || []) { if (/[.,:?!]/.test(w)) { out.push([t, 0, 0]); t += w === ',' ? 0.18 : 0.34; out.push([t, 0, 0]); continue; } for (const s of w.match(/[mbp]|[^aeiouymbp']+|[aeiouy]+/g) || []) { if (/[mbp]/.test(s)) { out.push([t, 0, 0]); t += 0.05; } else if (/[aeiouy]/.test(s)) { out.push([t + 0.05, /[a]/.test(s) ? 0.8 : /[oe]/.test(s) ? 0.55 : 0.34, /[ouw]/.test(s) ? 0.8 : 0]); t += 0.125; } else { out.push([t, 0.12, /w/.test(s) ? 0.6 : 0]); t += 0.045 * Math.min(2, s.length); } } t += 0.03; } out.push([t + 0.1, 0, 0]); return out; }

  /** How far an expression has come, for the mouth and brows and for the eyes. The eyes follow the mouth; it comes slowly, swells once more while it is
      held, and lets go more slowly than it came, the mouth before the eyes. `when` is [name, starts, how much, lets go] in seconds, `my` whose it is. */
  function swell(when, my, t) {
    const [, from, much, to] = when, on = my.onset, off = my.release, up = (a, b) => ease(clamp((t - a) / (b - a), 0, 1)), grow = 1 + my.swell * up(from + on, from + on + (to - from - on) * 0.6), lag = my.late, go = to + off * 0.35;
    return { face: much * 0.92 * up(from, from + on) * grow * (1 - up(to, to + off)), eyes: much * up(from + lag, from + lag + on * 1.15) * grow * (1 - up(go, go + off)), end: go + off };
  }
  /** Lay an expression (a mix of the face's shapes, `faces` in data/leader_moves.json) on a face, by how far it has come. */
  function wear(face, mix, k, eyes = k) { for (const n in mix) face[n] = (face[n] || 0) + mix[n] * (n === 'squint' ? eyes : k); return face; }

  class Figure {
    constructor(gltf, id, moves, set = 1) {
      this.root = gltf.scene; this.id = id; this.info = gltf.scene.userData; this.my = (set === 2 ? moves.second : moves.leaders)[id]; this.idle = moves.idle; this.manner = { ...moves.idle.manner, ...this.my.manner }; this.faces = { ...moves.faces, ...this.my.faces }; this.bones = {}; this.morphs = []; this.act = null; this.turn = 0; this.face = {}; this.skirt = [0, 0, 0, 0]; this.next = 1.5; this.dart = [0, 0]; this.mien = {}; this.want = {}; for (const n in this.faces) this.mien[n] = this.want[n] = 0; this.mull = 1; this.seed = 7 + id.length * 13;
      this.root.traverse((o) => { if (o.isBone) this.bones[o.name] = o; if (o.isMesh) { o.frustumCulled = false; o.castShadow = o.material.name !== 'glass' && !/^glow/.test(o.material.name); o.receiveShadow = o.castShadow; if (o.morphTargetDictionary) this.morphs.push(o); } });
      this.root.updateMatrixWorld(true); this.rest = {}; for (const [n, b] of Object.entries(this.bones)) this.rest[n] = { q: b.quaternion.clone(), p: b.position.clone(), w: b.getWorldQuaternion(new T.Quaternion()), at: b.getWorldPosition(V()) };
      this.pins = [['thighL', 'shinL', 'footL', 'root'], ['thighR', 'shinR', 'footR', 'root'], ...Object.entries(this.my.hold || {}).map(([s, to]) => ['arm' + s, 'fore' + s, 'hand' + s, to])].map(([a, b, c, to]) => { const inv = this.bones[to].matrixWorld.clone().invert(); return { a, b, c, to, p: this.rest[c].at.clone().applyMatrix4(inv), q: this.rest[to].w.clone().invert().multiply(this.rest[c].w) }; });
    }
    rand() { let t = (this.seed += 0x6d2b79f5); t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }
    play(name) { const m = this.my.moves[name]; this.act = { m, name, t: 0, mouth: speech(m.line) }; this.act.end = Math.max(m.seconds, this.act.mouth[this.act.mouth.length - 1][0], ...m.feel.map((f) => swell(f, this.manner, 0).end)) + 0.4; this.act.held = 0; return m.line; }
    /** Bring the end of a two-bone limb back to where it belongs. */
    reach(k) {
      const { a, b, c, to } = k, A = this.bones[a], B = this.bones[b], C = this.bones[c], N = this.bones[to], goal = k.p.clone().applyMatrix4(N.matrixWorld), pa = A.getWorldPosition(V()), pb = B.getWorldPosition(V()), pc = C.getWorldPosition(V()), l1 = pa.distanceTo(pb), l2 = pb.distanceTo(pc), d = clamp(pa.distanceTo(goal), Math.abs(l1 - l2) + 1e-4, (l1 + l2) * 0.9998), u = pa.clone().sub(pb).normalize(), v = pc.clone().sub(pb).normalize(), now = Math.acos(clamp(u.dot(v), -1, 1)), want = Math.acos(clamp((l1 * l1 + l2 * l2 - d * d) / (2 * l1 * l2), -1, 1)), n = u.clone().cross(v);
      const spin = (bone, q) => { const w = bone.getWorldQuaternion(new T.Quaternion()).premultiply(q); bone.quaternion.copy(bone.parent.getWorldQuaternion(new T.Quaternion()).invert().multiply(w)); bone.updateWorldMatrix(false, true); };
      if (n.lengthSq() > 1e-9) spin(B, new T.Quaternion().setFromAxisAngle(n.normalize(), want - now)); C.getWorldPosition(pc); spin(A, new T.Quaternion().setFromUnitVectors(pc.sub(pa).normalize(), goal.sub(pa).normalize())); C.quaternion.copy(B.getWorldQuaternion(new T.Quaternion()).invert().multiply(N.getWorldQuaternion(new T.Quaternion()).multiply(k.q))); C.updateWorldMatrix(false, true);
    }
    update(time, dt, eye) {
      const I = this.idle, turn = {}, add = (n, v, k = 1) => { const t = turn[n] || (turn[n] = [0, 0, 0]); for (let i = 0; i < 3; i++) t[i] += (v[i] || 0) * k; }, wave = (s, p = 0) => Math.sin((time / s + p) * Math.PI * 2), calm = this.my.calm || 1;
      for (const [n, w] of Object.entries(I.sway)) add(n, w.turn, wave(w.seconds, w.phase) * calm); for (const s of ['L', 'R']) for (const [i, f] of ['index', 'middle', 'ring', 'little', 'thumb'].entries()) if (!(this.my.hold || {})[s] && !(this.my.still || []).includes(s)) add(f + '0' + s, [I.fingers * wave(5.3, i * 0.13 + (s === 'L' ? 0.4 : 0)), 0, 0]);
      const face = { blink: this.my.lids || 0 }; let line = null, calmly = 1;
      if (this.act) {
        const { m, t, mouth, end } = this.act, k = ease(clamp((end - t) / 0.6, 0, 1)), [o, r] = along(mouth, t); for (const [n, keys] of Object.entries(m.turn)) add(n, along(keys, t), k); const lift = m.face.brows ? along(m.face.brows, t)[0] * k : 0; wear(face, { browL: 0.7, browR: 0.7 }, lift);
        for (const f of m.feel) { const g = swell(f, this.manner, t); wear(face, this.faces[f[0]], g.face * k, g.eyes * k); this.act.held = Math.max(this.act.held, Math.min(1, g.face)); }
        calmly = 1 - this.act.held * k; const wide = Math.max(face.smileL || 0, face.smileR || 0); face.press = (face.press || 0) * (1 - Math.min(1, o * 1.6)); face.open = Math.max(face.open || 0, o * 0.85); face.round = r * 0.7 * (1 - Math.min(1, 0.7 * wide)); line = m.line; this.act.t += dt; if (this.act.t > end) this.act = null;
      }
      // Between gestures the face rests in its own way (`rest`), and thoughts cross it (`muse`), as much as the leader lets them (`lively`). Neither shows through an expression that is meant.
      this.mull -= dt; if (this.mull < 0) { const list = this.my.muse || [], pick = list[Math.floor(this.rand() * (list.length + 1))], n = (0.45 + 0.4 * this.rand()) * (this.my.lively ?? 0); this.mull = 1.8 + this.rand() * 3.2; for (const x in this.want) this.want[x] = x === pick ? n : 0; }
      let busy = 0; for (const n in this.mien) { this.mien[n] += (this.want[n] - this.mien[n]) * (1 - Math.exp(-dt * 3.2)); busy += this.mien[n]; wear(face, this.faces[n], this.mien[n] * calmly); } for (const [n, k] of Object.entries(this.my.rest || {})) wear(face, this.faces[n], k * calmly * (1 - Math.min(1, busy)));
      this.next -= dt; if (this.next < 0) { this.next = this.rand() < 0.18 ? 0.32 : 2.2 + this.rand() * 3.8; this.shut = 0.17; if (this.rand() < 0.5) this.dart = [(this.rand() - 0.5) * 7, (this.rand() - 0.5) * 4]; } if (this.shut > 0) { face.blink = Math.max(face.blink, Math.sin(clamp(this.shut / 0.17, 0, 1) * Math.PI) ** 0.6); this.shut -= dt; }
      // The head, then the eyes, go to whoever is looking.
      this.root.rotation.y = this.turn; const h = this.rest.head.at, to = eye.clone().applyAxisAngle(V(0, 1, 0), -this.turn).sub(h), yaw = Math.atan2(to.x, to.z) / rad, was = Math.atan2(EYE.x - h.x, EYE.z - h.z) / rad, off = clamp(((yaw - was + 540) % 360) - 180, -75, 75) * (Math.abs(((yaw + 540) % 360) - 180) > 120 ? 0 : 1); this.gaze = (this.gaze || 0) + (off - (this.gaze || 0)) * (1 - Math.exp(-dt * 5)); const g = this.gaze; add('neck', [0, g * 0.25, 0]); add('head', [0, g * 0.38, 0]); const e = clamp(g * 0.37, -24, 24);
      // Some listen to something else while you wait (`aside`: eyes up, eyes round, head round, head down), and look at you when they speak.
      const A = this.my.aside || [0, 0, 0]; this.away = (this.away ?? 1) + ((this.act ? 0 : 1) - (this.away ?? 1)) * (1 - Math.exp(-dt * 4)); add('head', [(A[3] || 0) * this.away, A[2] * this.away, 0]); const j = 1 - 0.7 * this.away * (A[1] ? 1 : 0); for (const s of ['L', 'R']) add('eye' + s, [this.dart[1] * j - A[0] * this.away, clamp(e + this.dart[0] * j + A[1] * this.away, -30, 30), 0]);
      const Q = new T.Quaternion(), E = new T.Euler(); for (const [n, b] of Object.entries(this.bones)) { const r = this.rest[n], t = turn[n]; b.position.copy(r.p); b.quaternion.copy(r.q); if (t) { Q.setFromEuler(E.set(t[0] * rad, t[1] * rad, t[2] * rad, 'YXZ')); b.quaternion.multiply(r.w.clone().invert().multiply(Q).multiply(r.w)); } }
      const sway = this.my.sway ?? 1, H = this.bones.hips, up = this.rest.root.w.clone().invert(), mv = I.shift.map((a, i) => a * wave(I.shift_seconds, i * 0.17) * calm * sway); mv[1] = -Math.abs(I.shift[1]) * sway - Math.abs(mv[1]) - Math.abs(mv[0]) * 0.2; H.position.add(V(...mv).applyQuaternion(up));
      // Cloth below the hips lags a little and settles.
      const S = this.skirt, vx = (mv[0] - (this.mx ?? mv[0])) / Math.max(dt, 1e-3), vz = this.turn - (this.lt ?? this.turn); this.mx = mv[0]; this.lt = this.turn; const step = Math.min(dt, 0.033); S[1] += (-60 * S[0] - 7 * S[1] - vx * 900 - clamp(vz / Math.max(dt, 1e-3), -3, 3) * 40) * step; S[0] = clamp(S[0] + S[1] * step, -5, 5); if (this.bones.skirt) { Q.setFromEuler(E.set(0.8 * wave(4.7) * rad, 0, S[0] * rad)); this.bones.skirt.quaternion.multiply(this.rest.skirt.w.clone().invert().multiply(Q).multiply(this.rest.skirt.w)); }
      this.root.updateMatrixWorld(true); for (const k of this.pins) this.reach(k);
      const plain = { smile: Math.max(face.smileL || 0, face.smileR || 0), frown: Math.max(face.frown || 0, face.knit || 0), brows: Math.max(face.browL || 0, face.browR || 0) };          // the second set has only these three
      for (const o of this.morphs) for (const [n, i] of Object.entries(o.morphTargetDictionary)) o.morphTargetInfluences[i] = clamp((o.morphTargetDictionary.smileL === undefined && plain[n]) || face[n] || 0, 0, 1.1); return line;
    }
    drop() { this.root.traverse((o) => { if (o.isMesh) { o.geometry.dispose(); for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap']) o.material[k] && o.material[k].dispose(); o.material.dispose(); } }); }
  }

  /** A leader's text copy (tools/mockups/gltf_text.mjs) back into the .glb it was made from. One sent in pieces needs their bytes, in order. */
  function unpack(text, bytes) {
    const json = JSON.parse(text), pieces = json.pieces, raw = pieces ? null : atob(json.buffers[0].uri.split(',')[1]), size = pieces ? json.buffers[0].byteLength : raw.length; delete json.pieces; delete json.buffers[0].uri;
    const head = new TextEncoder().encode(JSON.stringify(json)), pad = (n) => (n + 3) & ~3, a = pad(head.length), b = pad(size), at = 28 + a;
    const out = new Uint8Array(at + b), d = new DataView(out.buffer); [0x46546c67, 2, out.length, a, 0x4e4f534a].forEach((x, i) => d.setUint32(i * 4, x, true)); out.fill(32, 20, 20 + a); out.set(head, 20); d.setUint32(20 + a, b, true); d.setUint32(24 + a, 0x004e4942, true);
    if (raw) for (let i = 0; i < size; i++) out[at + i] = raw.charCodeAt(i); else pieces.forEach((p, i) => { if (bytes[i].length !== p.size) throw Error(p.file + ' is cut short'); out.set(bytes[i], at + p.at); }); return out.buffer;
  }
  /** One piece's bytes: a picture as it is, or a stretch of the body as text. */
  async function piece(url) {
    const r = await fetch(url); if (!r.ok) throw Error(r.status); return url.endsWith('.json') ? Uint8Array.from(atob((await r.json()).base64), (c) => c.charCodeAt(0)) : new Uint8Array(await r.arrayBuffer());
  }
  /** A leader's model: the .glb, or, on a page whose host does not send one, its copy as text. */
  async function model(path) {
    try { const r = await fetch(path + '.glb'), b = r.ok && await r.arrayBuffer(); if (b && b.byteLength > 28 && new DataView(b).getUint32(0, true) === 0x46546c67) return b; } catch (e) { /* the text copy is next */ }
    const r = await fetch(path + '.gltf.json'); if (!r.ok) throw Error(r.status); const text = await r.text(), { pieces } = JSON.parse(text), from = path.replace(/[^/]*$/, '');
    return unpack(text, pieces && await Promise.all(pieces.map((p) => piece(from + p.file))));
  }

  /** One figure in front of the picture of its place. The place is an <img> behind a clear canvas; zooming enlarges both alike. */
  function view(el, place, moves) {
    const cam = new T.PerspectiveCamera(30, 1, 0.5, 40), v = { fig: null, zoom: 1, near: 0, goal: 0, shift: 0, onLine: null, fail: null }, small = innerWidth < 800; cam.position.copy(EYE); cam.lookAt(LOOK); let lights = [], want = 0, said = null;
    const s = World3D.stage(el, (time, dt) => { v.near += (v.goal - v.near) * (1 - Math.exp(-dt * 5)); lay(); if (v.fig) { const l = v.fig.update(time, dt, cam.position); if (l !== said) { said = l; v.onLine && v.onLine(l); } } if (v.fig) { cam.updateMatrixWorld(); v.fig.root.updateMatrixWorld(true); behind.value.setFromMatrixPosition(v.fig.bones.head.matrixWorld).add(UP).applyMatrix4(cam.matrixWorldInverse); } s.renderer.render(s.scene, cam); }, { alpha: true, ratio: Math.min(2, devicePixelRatio || 1), rest: 40 });
    s.renderer.physicallyCorrectLights = true; s.renderer.toneMapping = T.CustomToneMapping; s.renderer.setClearColor(0, 0); const floor = new T.Mesh(new T.CircleGeometry(1.5, 48).rotateX(-Math.PI / 2), new T.ShadowMaterial({ opacity: 0.38 })); floor.receiveShadow = true; floor.position.y = 0.004; s.scene.add(floor); const pm = new T.PMREMGenerator(s.renderer);
    function lay() { const w = s.w, h = s.h, ph = Math.max(h, w * 9 / 16), pw = ph * 16 / 9, z = 1 + v.near * 2.9, head = v.fig ? v.fig.info.head[2] : 1.6, scale = ph / HIGH, sx = v.shift * w * (1 - v.near * 0.5), fx = w / 2 + sx, fy = h / 2 - (head - 0.02 - LOOK.y) * scale, cx = w / 2 + (fx - w / 2) * v.near, cy = h / 2 + (fy - h / 2) * v.near, ox = clamp(cx - w / z / 2, 0, w - w / z) - sx * (z > 1.01 ? (1 / z) * v.near : 0), oy = clamp(cy - h / z / 2, 0, h - h / z) - (ph - h) * 0.4 * (1 - v.near);          // a view wider than 16:9 loses more from the floor than from over the head
      cam.aspect = w / h; cam.fov = 2 * Math.atan(HIGH / 2 / DIST * h / ph) / rad; cam.setViewOffset(w, h, ox - sx, oy, w / z, h / z); cam.updateProjectionMatrix(); place.style.cssText = `position:absolute;left:0;top:0;width:${pw}px;height:${ph}px;transform-origin:0 0;transform:translate(${(-clamp(ox, 0, w - w / z) + (w - pw) / 2) * z}px,${(-oy + (h - ph) / 2) * z}px) scale(${z})`; }
    /** Combed hair: fine lines along a lock, light and dark, the same drawing for its color and its relief. */
    let combed = null;
    function strands(soft) {      // soft: a ribbon of glossy hair, its lines only just there
      if (combed && combed.soft === soft) return combed; const pale = soft ? 0.4 : 1; const c = document.createElement('canvas'); c.width = 512; c.height = 64; const g = c.getContext('2d'), next = EXO.rng(7);
      g.fillStyle = soft ? '#dcdcdc' : '#c4c4c4'; g.fillRect(0, 0, 512, 64); for (let i = 0; i < 420; i++) { const x = next() * 512, l = next(); g.strokeStyle = l < 0.55 ? `rgba(60,60,60,${(0.06 + 0.2 * next()) * pale})` : `rgba(255,255,255,${(0.08 + 0.26 * next()) * pale})`; g.lineWidth = 1.6 + 4 * next(); g.beginPath(); g.moveTo(x, -2); g.bezierCurveTo(x + 5 * next() - 2.5, 20, x + 8 * next() - 4, 44, x + 10 * next() - 5, 66); g.stroke(); }
      const map = new T.CanvasTexture(c); map.encoding = T.sRGBEncoding; map.flipY = false; const bump = new T.CanvasTexture(c); bump.flipY = false; return (combed = { map, bump, soft });
    }

    /** A lamp behind the figure must not shine through the head onto the side of the nose. Only the front lamp casts a drawn shadow, for a phone's sake:
        the lamps behind light what faces them, as seen from the middle of the head. */
    const behind = { value: new T.Vector3() }, UP = new T.Vector3(0, 0.1, 0), LAMP = 'getSpotLightInfo( spotLight, geometry, directLight );';
    const blocked = (sh) => { sh.uniforms.uHead = behind; sh.fragmentShader = `#define RIM ${sh.rim || '1.0'}\nuniform vec3 uHead;\n` + sh.fragmentShader.replace('#include <lights_fragment_begin>', T.ShaderChunk.lights_fragment_begin.replace(LAMP, LAMP + `
      { vec3 out_ = -vViewPosition - uHead, lamp_ = spotLight.position - uHead; float far_ = length(out_); if (lamp_.z < 0.0) directLight.color *= RIM * mix(1.0, smoothstep(0.05, 0.6, dot(out_ / max(far_, 1e-4), normalize(lamp_))), smoothstep(0.55, 0.3, far_)); }`)); };
    /** The inside of a mouth is painted a deep red, and lamps reach it badly: it must not shine when it opens, nor be a black hole. */
    const sheen = (sh) => { blocked(sh); sh.fragmentShader = sh.fragmentShader.replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\nmaterial.specularF90 = 0.3;'); };      // hair seen edge on does not turn white: the lamps behind had left gray patches at the temples
    const within = (sh) => { blocked(sh); sh.fragmentShader = sh.fragmentShader.replace('#include <output_fragment>', 'outgoingLight *= 1.0 - mix(0.85, 0.55, smoothstep(0.014, 0.030, diffuseColor.g)) * (1.0 - smoothstep(0.036, 0.050, diffuseColor.g)) * smoothstep(2.6, 3.8, diffuseColor.r / max(diffuseColor.g, 1e-4));\n#include <output_fragment>'); };
    /** The second set's surfaces: quieter skin, whites of the eye that sit in shade, and a lock of hair that frays into strands at its sides and its end. */
    let frayed = null;
    function fray() {
      if (frayed) return frayed; const c = document.createElement('canvas'); c.width = 1024; c.height = 256; const g = c.getContext('2d'), next = EXO.rng(11); g.fillStyle = '#000'; g.fillRect(0, 0, 1024, 256);
      for (let k = 0; k < 4; k++) for (let i = 0; i < 90; i++) { const u = (i + next()) / 90, x = (k + u) * 256, side = Math.abs(u - 0.5) * 2, end = 256 * (1 - 0.42 * next() - 0.40 * side ** 3 * next()); g.strokeStyle = '#fff'; g.lineWidth = 2.2 + 2.6 * next() * (1 - side * 0.5); g.beginPath(); g.moveTo(x, 256); g.lineTo(x + 5 * next() - 2.5, 256 - end); g.stroke(); }
      g.fillStyle = '#fff'; g.fillRect(506, 122, 12, 12);          // a bun or a braid has no place of its own in the unwrap: it all reads the middle, so the middle is whole
      const t = new T.CanvasTexture(c); t.flipY = false; t.wrapS = T.RepeatWrapping; return (frayed = t);
    }
    function real(m) {
      if (m.name === 'skin') { m.normalScale.setScalar(1); m.envMapIntensity = 0.42; }
      if (m.name === 'eyes') { m.roughness = 0.1; m.envMapIntensity = 0.6; m.color.setScalar(0.74); }
      if (m.name === 'hair' || m.name === 'whiskers') { m.alphaMap = fray(); m.alphaTest = 0.5; m.bumpScale = 0.0009; m.roughness = 0.5; m.envMapIntensity = 0.35; }
    }

    /** The place's own colors light the figure from all round, and its lamps are the ones it was rendered with, unless the leader has a `light` of
        their own in leader_moves.json: lamps as [place in metres, watts, color, height aimed at], the first of which casts the one drawn shadow. */
    function light(info, img) {
      lights.forEach((l) => { s.scene.remove(l); l.target && s.scene.remove(l.target); l.dispose && l.dispose(); }); lights = []; const c = document.createElement('canvas'); c.width = 256; c.height = 128; const g = c.getContext('2d'); g.filter = 'blur(3px)'; g.drawImage(img, 0, 0, 256, 128); const t = new T.CanvasTexture(c); t.encoding = T.sRGBEncoding; t.mapping = T.EquirectangularReflectionMapping; const old = s.scene.environment; s.scene.environment = pm.fromEquirectangular(t).texture; old && old.dispose(); t.dispose();
      const put = (l) => { s.scene.add(l); lights.push(l); return l; }, own = v.fig.my.light, amb = (own && own.amb) || info.amb || ['#445', 0.5]; put(new T.AmbientLight(amb[0], amb[1] * Math.PI * 0.17)); const lamps = own ? own.lamps : [...info.lights.map(([p, w, , c]) => [p, w * 1.75, c, 1.25]), [[-1.1, -3.6, 1.0], 20, info.lights[0][3], 0.45], [[1.5, 1.7, 1.9], 170, info.lights[1][3], 0.5]];
      lamps.forEach(([p, w, col, at], i) => { const l = put(new T.SpotLight(new T.Color(col).lerp(new T.Color(1, 1, 1), !own && i && p[1] < 0 ? 0.55 : 0), w / Math.PI * (p[1] > 0 ? 0.3 : 0.58), 0, 0.9, 1, 2)); l.position.set(p[0], p[2], -p[1]); l.target.position.set(0, at, 0); s.scene.add(l.target); if (i === 0) { l.castShadow = true; l.shadow.mapSize.setScalar(small ? 1024 : 2048); l.shadow.camera.near = 0.8; l.shadow.camera.far = 7; l.shadow.bias = -0.0006; l.shadow.normalBias = 0.006; l.shadow.radius = 5; } }); info.lamps.filter(([p]) => !own && !lamps.some(([q]) => Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]) < 0.05)).slice(0, 2).forEach(([p, w, c]) => { const l = put(new T.PointLight(new T.Color(...c), w / Math.PI / 4, 0, 2)); l.position.set(p[0], p[2], -p[1]); });
    }
    async function show(id, set = 1) {
      const my = ++want, at = set === 2 ? 'people/2/' : 'people/'; v.goal = 0; place.src = `${at}${id}-place.webp`;
      try { const [buf] = await Promise.all([model(at + id), place.decode().catch(() => {})]); if (my !== want) return; const g = await new Promise((ok, no) => new T.GLTFLoader().parse(buf, '', ok, no)); if (my !== want) return; if (v.fig) { s.scene.remove(v.fig.root); v.fig.drop(); }
        v.fig = new Figure(g, id, moves, set); const comb = strands(!!v.fig.my.hair); g.scene.traverse((o) => { if (!o.isMesh) return; const m = o.material; m.envMapIntensity = 0.32; if (m.name === 'eyes') { m.roughness = 0.12; m.envMapIntensity = 0.8; m.color.setScalar(0.86); } if (m.name === 'skin') { m.normalScale.setScalar(0.8); m.roughness = 1; m.onBeforeCompile = within; } if ((m.name === 'hair' || m.name === 'whiskers') && o.geometry.attributes.uv) { m.onBeforeCompile = v.fig.my.hair ? (sh) => { sh.rim = '0.25'; sheen(sh); } : sheen; m.map = comb.map; m.bumpMap = comb.bump; m.bumpScale = v.fig.my.hair ? 0.0002 : 0.0005; m.roughness = v.fig.my.hair || 0.42; m.envMapIntensity = v.fig.my.hair ? 0.12 : 0.45; } if (set === 2) real(m); if (m.map) m.map.anisotropy = 8; if (m.normalMap) m.normalMap.anisotropy = 4; if (m.name === 'glass') { m.transparent = true; m.depthWrite = false; m.envMapIntensity = 1.6; } if (/^glow/.test(m.name)) m.emissiveIntensity = 3;  }); light(v.fig.info, place); s.scene.add(v.fig.root); return v.fig;
      } catch (e) { console.error(e); v.fail && v.fail(e); }
    }
    let grab = null; const c = s.renderer.domElement; c.style.position = 'relative'; c.addEventListener('pointerdown', (e) => { c.setPointerCapture(e.pointerId); grab = [e.clientX, v.fig ? v.fig.turn : 0]; }); c.addEventListener('pointermove', (e) => { if (grab && v.fig) v.fig.turn = grab[1] + (e.clientX - grab[0]) / Math.min(700, s.w) * 3.6; }); for (const n of ['pointerup', 'pointercancel']) c.addEventListener(n, () => { grab = null; }); c.addEventListener('wheel', (e) => { e.preventDefault(); v.goal = clamp(v.goal - e.deltaY * 0.0015, 0, 1); }, { passive: false }); return Object.assign(v, { show, stage: s, cam });
  }
  return { view, Figure, speech, along, swell, unpack };
})();
window.Leader3D = Leader3D;
