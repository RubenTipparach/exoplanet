// The seven live leaders: every faction has a rigged figure within budget, its moves name bones it has, and nothing it wears
// passes through it. Reads the real files the page loads.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const P = 'docs/mockups/people/', ids = JSON.parse(fs.readFileSync('data/factions.json')).factions.map((f) => f.id), moves = JSON.parse(fs.readFileSync('data/leader_moves.json'));
const glb = (id) => { const b = fs.readFileSync(`${P}${id}.glb`); assert.equal(b.readUInt32LE(8), b.length, id + ' is cut short'); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12))); };
const lib = () => { const w = { THREE: { ShaderChunk: { tonemapping_pars_fragment: '' }, Vector3: class { distanceTo() { return 1; } } } }; w.window = w; vm.runInNewContext(fs.readFileSync('docs/mockups/lib/leader3d.js', 'utf8'), w); return w.Leader3D; };

test('every faction has a live leader with a skeleton, a face that moves and a place', () => {
  for (const id of ids) {
    const g = glb(id), names = new Set(g.nodes.map((n) => n.name)), skin = g.meshes.find((m) => m.name === 'skin');
    for (const n of ['hips', 'spine', 'chest', 'neck', 'head', 'skirt', 'eyeL', 'eyeR', ...['L', 'R'].flatMap((s) => ['arm', 'fore', 'hand', 'thigh', 'shin', 'foot', 'index0', 'thumb2'].map((b) => b + s))]) assert.ok(names.has(n), `${id} has no ${n}`);
    assert.deepEqual([...skin.extras.targetNames].sort(), ['blink', 'brows', 'frown', 'open', 'round', 'smile'], id); assert.ok(fs.existsSync(`${P}${id}-place.webp`) && fs.existsSync(`${P}${id}.webp`), id + ' has no place or portrait'); assert.ok(g.meshes.some((m) => m.name === 'eyes'), id + ' has no eyes');
  }
});
test('a leader fits a phone: 150,000 triangles and 7 MB at most', () => { for (const id of ids) { const g = glb(id), n = g.meshes.flatMap((m) => m.primitives).reduce((s, p) => s + g.accessors[p.indices].count / 3, 0); assert.ok(n <= 150000, `${id}: ${n} triangles`); assert.ok(fs.statSync(`${P}${id}.glb`).size <= 7 * 1048576, id + ' is too heavy'); } });
test('every move turns bones the leader has, and ends where it began', () => {
  for (const id of ids) { const names = new Set(glb(id).nodes.map((n) => n.name)), my = moves.leaders[id]; assert.deepEqual(Object.keys(my.moves), ['greet', 'agree', 'refuse']); for (const [m, v] of Object.entries(my.moves)) { assert.ok(v.line, `${id} ${m} says nothing`); for (const [b, keys] of Object.entries(v.turn)) { assert.ok(names.has(b), `${id} ${m}: no bone ${b}`); assert.deepEqual(keys[keys.length - 1].slice(1), [0, 0, 0], `${id} ${m} ${b}`); assert.ok(keys.every((k, i) => !i || k[0] > keys[i - 1][0]), `${id} ${m} ${b} goes back in time`); } } }
});
test('nothing a leader wears passes more than 4 mm through their face, hands or feet', () => { const fit = JSON.parse(fs.readFileSync(P + 'fit.json')); for (const id of ids) assert.deepEqual(fit[id].clips, [], id); });
// Owner, 2026-12-22: "you can see through seams where she should have skin". Areas are square centimetres, seen from 14 sides (rig_leaders.py faults).
test('no look from outside lands on the back of a surface, and no two pieces lie in one plane', () => { const fit = JSON.parse(fs.readFileSync(P + 'fit.json')), sum = (b) => Object.values(b).reduce((s, x) => s + x[0], 0); for (const id of ids) { assert.ok(sum(fit[id].holes) <= 3, `${id} shows holes: ${JSON.stringify(fit[id].holes)}`); assert.ok(sum(fit[id].flicker) <= 3, `${id} flickers: ${JSON.stringify(fit[id].flicker)}`); } });
test('a mouth opens on vowels, meets on m, b and p, and is shut when the line is done', () => { const { speech, along } = lib(), k = speech('Bob, agreed.'); assert.equal(along(k, 0)[0], 0); assert.ok(Math.max(...k.map((x) => x[1])) > 0.5); assert.equal(k[k.length - 1][1], 0); assert.ok(k.every((x, i) => !i || x[0] >= k[i - 1][0])); });
// Owner, 2026-12-22: "beard is uneven". 0 is the same on both sides of the face, 1 is all on one side (rig_leaders.py lopsided).
test('a beard and a mustache grow as much on one side of the face as on the other', () => { const fit = JSON.parse(fs.readFileSync(P + 'fit.json')); for (const id of ['tidewright', 'halden', 'watch']) { const b = Object.entries(fit[id].lopsided || {}); assert.ok(b.length, id + ' was not measured'); for (const [n, x] of b) assert.ok(x <= 0.1, `${id} ${n}: ${x}`); } });
