import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { serve, version } from '../tools/serve.mjs';
const up = async (dir, o) => { const s = serve(dir, o); await new Promise((ok) => s.listen(0, '127.0.0.1', ok)); return [`http://127.0.0.1:${s.address().port}`, () => { s.closeAllConnections(); s.close(); }]; };
const folder = () => { const d = fs.mkdtempSync(path.join(os.tmpdir(), 'exo-')); fs.mkdirSync(d + '/site/lib', { recursive: true }); fs.writeFileSync(d + '/secret.txt', 'no'); fs.writeFileSync(d + '/site/index.html', '<h1>Exoplanet</h1>'); fs.writeFileSync(d + '/site/lib/a.js', '// '.padEnd(5000, 'x')); fs.writeFileSync(d + '/site/lib/a.css', 'p{}'); return d; };
test('the server gives the game its files and nothing outside its folder', async () => {
  const d = folder(), [url, stop] = await up(d + '/site'); try {
    const home = await fetch(url + '/'); assert.equal(home.status, 200); assert.match(await home.text(), /Exoplanet/); assert.equal(home.headers.get('cache-control'), 'no-cache');
    const js = await fetch(url + '/lib/a.js?v=1'); assert.match(js.headers.get('cache-control'), /immutable/); assert.equal((await js.text()).length, 5000); assert.ok(js.headers.get('content-encoding')); assert.equal((await fetch(url + '/', { headers: { 'if-none-match': home.headers.get('etag') } })).status, 304);
    for (const p of ['/%2e%2e/secret.txt', '/..%2fsecret.txt', '/lib/none.js', '/.git/config']) assert.equal((await fetch(url + p)).status, 404, p); assert.equal((await fetch(url + '/game', { redirect: 'manual' })).headers.get('location'), '/'); assert.equal((await fetch(url + '/', { method: 'POST' })).status, 405); assert.equal((await fetch(url + '/%E0%A4%A')).status, 400);
    const part = await fetch(url + '/lib/a.css', { headers: { range: 'bytes=0-1' } }); assert.equal(part.status, 206); assert.equal(await part.text(), 'p{');
  } finally { stop(); fs.rmSync(d, { recursive: true }); }
});
test('a changed style and a changed script are told apart', () => {
  const d = folder(), a = version(d + '/site'); fs.writeFileSync(d + '/site/lib/a.css', 'p{color:red}'); const b = version(d + '/site'); assert.equal(a.js, b.js); assert.notEqual(a.css, b.css); fs.writeFileSync(d + '/site/lib/a.js', '1'); const c = version(d + '/site'); assert.notEqual(b.js, c.js); assert.equal(b.css, c.css); fs.rmSync(d, { recursive: true });
});
