// The seven live leaders: every faction has a rigged figure within budget, its moves name bones it has, and nothing it wears
// passes through it. Reads the real files the page loads, for both sets the owner compares (people/ and people/2/).
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import { gltfPieces, gltfText } from '../tools/mockups/gltf_text.mjs';
const moves = JSON.parse(fs.readFileSync('data/leader_moves.json')), ids = JSON.parse(fs.readFileSync('data/factions.json')).factions.filter((f) => !f.leader.masked).map((f) => f.id), pair = ids.filter((id) => moves.second[id]);      // the second set was made for the first seven only
const SETS = [{ set: 1, P: 'docs/mockups/people/', ids }, { set: 2, P: 'docs/mockups/people/2/', ids: pair }];
const SHAPES = ['blink', 'browL', 'browR', 'frown', 'grin', 'knit', 'open', 'press', 'round', 'smileL', 'smileR', 'sneer', 'squint', 'wide', 'worry'];
const glb = (P, id) => { const b = fs.readFileSync(`${P}${id}.glb`); assert.equal(b.readUInt32LE(8), b.length, id + ' is cut short'); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12))); };
const lib = () => { const w = { atob, TextEncoder, THREE: { ShaderChunk: { tonemapping_pars_fragment: '' }, Vector3: class { distanceTo() { return 1; } } } }; w.window = w; vm.runInNewContext(fs.readFileSync('docs/mockups/lib/leader3d.js', 'utf8'), w); return w.Leader3D; };

for (const { set, P, ids } of SETS) test(`set ${set}: every faction has a live leader with a skeleton, a face that moves and a place`, () => {
  for (const id of ids) {
    const g = glb(P, id), names = new Set(g.nodes.map((n) => n.name)), skin = g.meshes.find((m) => m.name === 'skin');
    for (const n of ['hips', 'spine', 'chest', 'neck', 'head', 'skirt', 'eyeL', 'eyeR', ...['L', 'R'].flatMap((s) => ['arm', 'fore', 'hand', 'thigh', 'shin', 'foot', 'index0', 'thumb2'].map((b) => b + s))]) assert.ok(names.has(n), `${id} has no ${n}`);
    assert.deepEqual([...skin.extras.targetNames].sort(), set === 1 ? SHAPES : ['blink', 'brows', 'frown', 'open', 'round', 'smile'], id); assert.ok(fs.existsSync(`${P}${id}-place.webp`) && fs.existsSync(`${P}${id}.webp`), id + ' has no place or portrait'); assert.ok(g.meshes.some((m) => m.name === 'eyes'), id + ' has no eyes');
  }
});
for (const { set, P, ids } of SETS) test(`set ${set}: a leader fits a phone: 150,000 triangles and 7 MB at most`, () => { for (const id of ids) { const g = glb(P, id), n = g.meshes.flatMap((m) => m.primitives).reduce((s, p) => s + g.accessors[p.indices].count / 3, 0); assert.ok(n <= 150000, `${id}: ${n} triangles`); assert.ok(fs.statSync(`${P}${id}.glb`).size <= 7 * 1048576, id + ' is too heavy'); } });
for (const { set, P, ids } of SETS) test(`set ${set}: every move turns bones the leader has, and ends where it began`, () => {
  for (const id of ids) { const names = new Set(glb(P, id).nodes.map((n) => n.name)), my = (set === 2 ? moves.second : moves.leaders)[id]; assert.deepEqual(Object.keys(my.moves), ['greet', 'agree', 'refuse']); for (const [m, v] of Object.entries(my.moves)) { assert.ok(v.line, `${id} ${m} says nothing`); for (const [b, keys] of Object.entries(v.turn)) { assert.ok(names.has(b), `${id} ${m}: no bone ${b}`); assert.deepEqual(keys[keys.length - 1].slice(1), [0, 0, 0], `${id} ${m} ${b}`); assert.ok(keys.every((k, i) => !i || k[0] > keys[i - 1][0]), `${id} ${m} ${b} goes back in time`); } } }
});
for (const { set, P, ids } of SETS) test(`set ${set}: nothing a leader wears passes more than 4 mm through their face, hands or feet`, () => { const fit = JSON.parse(fs.readFileSync(P + 'fit.json')); for (const id of ids) assert.deepEqual(fit[id].clips, [], id); });
// Owner, 2026-12-22: "you can see through seams where she should have skin". Areas are square centimetres, seen from 14 sides (rig_leaders.py faults).
for (const { set, P, ids } of SETS) test(`set ${set}: no look from outside lands on the back of a surface, and no two pieces lie in one plane`, () => { const fit = JSON.parse(fs.readFileSync(P + 'fit.json')), sum = (b) => Object.values(b).reduce((s, x) => s + x[0], 0); for (const id of ids) { assert.ok(sum(fit[id].holes) <= 3, `${id} shows holes: ${JSON.stringify(fit[id].holes)}`); assert.ok(sum(fit[id].flicker) <= 3, `${id} flickers: ${JSON.stringify(fit[id].flicker)}`); } });
test('a mouth opens on vowels, meets on m, b and p, and is shut when the line is done', () => { const { speech, along } = lib(), k = speech('Bob, agreed.'); assert.equal(along(k, 0)[0], 0); assert.ok(Math.max(...k.map((x) => x[1])) > 0.5); assert.equal(k[k.length - 1][1], 0); assert.ok(k.every((x, i) => !i || x[0] >= k[i - 1][0])); });
// Owner, 2026-12-24: "try differnt face shapes for different expressions". An expression that is meant starts at the mouth and leaves it first.
test('an expression starts at the mouth, reaches the eyes later, and leaves the mouth first', () => {
  const { swell } = lib(); for (const id of ids) for (const [n, m] of Object.entries(moves.leaders[id].moves)) for (const f of m.feel) {
    const my = { ...moves.idle.manner, ...moves.leaders[id].manner }, [, from, , to] = f, at = (t) => swell(f, my, t), end = at(0).end, share = (t, k) => at(t)[k] / at(to)[k];
    assert.ok(to - from > my.onset, `${id} ${n}: lets go before it is there`); assert.equal(at(Math.min(from, 0)).face, 0); assert.ok(at(end + 1e-6).face < 1e-9 && at(end + 1e-6).eyes < 1e-9, `${id} ${n} never ends`);
    assert.ok(share(from + my.onset * 0.5, 'face') > share(from + my.onset * 0.5, 'eyes'), `${id} ${n}: the eyes come first`); assert.ok(share(to + my.release * 0.6, 'face') < share(to + my.release * 0.6, 'eyes'), `${id} ${n}: the eyes let go first`);
  }
});
test('every expression is a mix of shapes a face has, and every feeling and mood is one of them', () => {
  for (const set of ['leaders', 'second']) for (const id of set === 'second' ? pair : ids) { const my = moves[set][id], faces = { ...moves.faces, ...my.faces }; for (const mix of Object.values(faces)) for (const [n, k] of Object.entries(mix)) assert.ok(SHAPES.includes(n) && k > 0 && k <= 1, `${id}: ${n} ${k}`);
    for (const n of [...Object.keys(my.rest || {}), ...(my.muse || []), ...Object.values(my.moves).flatMap((m) => m.feel.map((f) => f[0]))]) assert.ok(faces[n], `${id}: no face for ${n}`); }
});
test('nobody smiles while they say no', () => {
  const { swell, speech } = lib(); for (const id of ids) { const my = moves.leaders[id], faces = { ...moves.faces, ...my.faces }, manner = { ...moves.idle.manner, ...my.manner }, m = my.moves.refuse, said = id === 'quorum' ? 2.2 : speech(m.line).at(-1)[0];          // Ada-of-Nine's ninth mind laughs once the no is said
    for (let t = 0; t < said; t += 0.05) { let up = 0, down = 0; for (const f of m.feel) { const k = swell(f, manner, t).face, x = faces[f[0]]; up += k * Math.max(x.smileL || 0, x.smileR || 0); down += k * ((x.frown || 0) + (x.press || 0) + (x.knit || 0)); } assert.ok(up < 0.2, `${id} smiles at ${t}`); if (t > 1 && t < said - 0.4) assert.ok(down > 0.15, `${id} looks pleased at ${t}`); } }
});
// Owner, 2026-12-22: "beard is uneven". 0 is the same on both sides of the face, 1 is all on one side (rig_leaders.py lopsided).
for (const { set, P, ids } of SETS) test(`set ${set}: a beard and a mustache grow as much on one side of the face as on the other`, () => { const fit = JSON.parse(fs.readFileSync(P + 'fit.json')); for (const id of set === 2 ? ['watch'] : ['tidewright', 'halden', 'watch']) { const b = Object.entries(fit[id].lopsided || {}); assert.ok(b.length, id + ' was not measured'); for (const [n, x] of b) assert.ok(x <= 0.1, `${id} ${n}: ${x}`); } });
// Paint is looked up by place in the unwrap: where two places share a texel, one wears the other's paint (the flecks once on Ilse's ear,
// with 2,000 to 3,500 texels shared). A few hundred are slivers that borrow a neighbor's paint on purpose (rig_leaders.py lend).
for (const { set, P, ids } of SETS) test(`set ${set}: no two places on a leader share the same paint`, () => {
  for (const id of ids) {
    const b = fs.readFileSync(`${P}${id}.glb`), g = glb(P, id), bin = 28 + b.readUInt32LE(12), p = g.meshes.find((m) => m.name === 'skin').primitives[0], N = 1024;
    const read = (n, size) => { const a = g.accessors[n], v = g.bufferViews[a.bufferView], at = bin + (v.byteOffset || 0) + (a.byteOffset || 0), step = v.byteStride || size * 2; return (i, k) => b.readUInt16LE(at + i * step + k * 2); };
    const uv = read(p.attributes.TEXCOORD_0, 2), ix = read(p.indices, 1), held = new Uint8Array(N * N); let shared = 0, used = 0;
    for (let i = 0; i < g.accessors[p.indices].count; i += 3) {
      const [A, B, C] = [0, 1, 2].map((k) => { const n = ix(i + k, 0); return [uv(n, 0) / 65535 * N, uv(n, 1) / 65535 * N]; }), d = (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0]); if (Math.abs(d) < 1e-6) continue;
      const lo = (k) => Math.max(0, Math.floor(Math.min(A[k], B[k], C[k]))), hi = (k) => Math.min(N - 1, Math.ceil(Math.max(A[k], B[k], C[k])));
      for (let y = lo(1); y <= hi(1); y++) for (let x = lo(0); x <= hi(0); x++) {
        const X = x + 0.5 - A[0], Y = y + 0.5 - A[1], u = (X * (C[1] - A[1]) - Y * (C[0] - A[0])) / d, v = ((B[0] - A[0]) * Y - (B[1] - A[1]) * X) / d;
        if (u > 0.05 && v > 0.05 && u + v < 0.95) { if (held[y * N + x]) shared++; else { held[y * N + x] = 1; used++; } }
      }
    }
    assert.ok(used > N * N * 0.2, `${P}${id}: only ${used} texels in use`); assert.ok(shared <= 400, `${id}: ${shared} texels are shared`);
  }
});
// Owner, 2026-12-24: "Fix it for visitors". A public page's host does not send .glb files, so a leader also goes out as text.
const cut = (b) => { const at = 20 + b.readUInt32LE(12); return [JSON.parse(b.subarray(20, at)), b.subarray(at + 8)]; };
const same = (src, back) => { const [a, x] = cut(src), [b, y] = cut(back); assert.equal(back.readUInt32LE(8), back.length); assert.deepEqual(b, a); assert.ok(x.equals(y), 'the buffer changed'); };
test('a leader sent as text comes back as the same model', () => { const src = fs.readFileSync('docs/mockups/people/quorum.glb'); same(src, Buffer.from(lib().unpack(gltfText(src)))); });
test('a leader sent in pieces comes back as the same model, and a piece cut short is refused', () => {
  const src = fs.readFileSync('docs/mockups/people/remade.glb'), { text, files } = gltfPieces(src, 'remade'), bytes = files.map((f) => new Uint8Array(f.name.endsWith('.json') ? Buffer.from(JSON.parse(f.data).base64, 'base64') : f.data));
  assert.equal(files.filter((f) => f.name.endsWith('.webp')).length, 6); assert.equal(new Set(files.map((f) => f.name)).size, files.length); same(src, Buffer.from(lib().unpack(text, bytes)));
  assert.throws(() => lib().unpack(text, bytes.map((b, i) => (i ? b : b.subarray(1)))), /cut short/);
});
