// A leader's .glb as embedded glTF: the same model as JSON text, its one buffer a data: URI. The artifact host does not send .glb files to
// visitors on a public link, and does send .json. Made when a page is published, into .cache/, never committed: the .glb is the source.
// `Leader3D.unpack` (docs/mockups/lib/leader3d.js) turns it back into the same .glb.
export function gltfText(glb) {
  if (glb.toString('latin1', 0, 4) !== 'glTF') throw Error('not a glb'); const n = glb.readUInt32LE(12), at = 20 + n, json = JSON.parse(glb.subarray(20, at));
  json.buffers[0].uri = 'data:application/octet-stream;base64,' + glb.subarray(at + 8, at + 8 + glb.readUInt32LE(at)).toString('base64'); return JSON.stringify(json);
}
