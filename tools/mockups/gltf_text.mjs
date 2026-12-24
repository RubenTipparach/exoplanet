// A leader's .glb as embedded glTF: the same model as JSON text, its one buffer a data: URI. The artifact host does not send .glb files to
// visitors on a public link, and does send .json. Made when a page is published, into .cache/, never committed: the .glb is the source.
// `Leader3D.unpack` (docs/mockups/lib/leader3d.js) turns it back into the same .glb.
export function gltfText(glb) {
  if (glb.toString('latin1', 0, 4) !== 'glTF') throw Error('not a glb'); const n = glb.readUInt32LE(12), at = 20 + n, json = JSON.parse(glb.subarray(20, at));
  json.buffers[0].uri = 'data:application/octet-stream;base64,' + glb.subarray(at + 8, at + 8 + glb.readUInt32LE(at)).toString('base64'); return JSON.stringify(json);
}
/** The same copy in pieces, for a model the host cannot review as one file: { text, files: [{ name, data }] }. Each texture goes out as the
 *  picture it is and the rest as stretches of text, `step` bytes at most. `text` lists them with the place each has in the buffer.
 *  Padding between textures is zeros, as the buffer starts, and is left out. */
export function gltfPieces(glb, id, step = 1 << 20) {
  const n = glb.readUInt32LE(12), at = 20 + n, json = JSON.parse(glb.subarray(20, at)), size = glb.readUInt32LE(at), bin = glb.subarray(at + 8, at + 8 + size), files = []; json.buffers[0].byteLength = size; json.pieces = []; let done = 0, parts = 0;
  const add = (file, from, to, data) => { json.pieces.push({ file, at: from, size: to - from }); files.push({ name: file, data }); };
  const body = (to) => { if (bin.subarray(done, to).every((x) => !x)) return void (done = to); for (; done < to; done = Math.min(to, done + step)) { const end = Math.min(to, done + step); add(`${id}-part${++parts}.json`, done, end, JSON.stringify({ base64: bin.subarray(done, end).toString('base64') })); } };
  for (const { name, at: from, length } of json.images.map((m) => { const v = json.bufferViews[m.bufferView]; return { name: m.name, at: v.byteOffset || 0, length: v.byteLength }; }).sort((a, b) => a.at - b.at)) { body(from); add(`${id}-${name}.webp`, from, from + length, bin.subarray(from, from + length)); done = from + length; }
  body(size); return { text: JSON.stringify(json), files };
}
