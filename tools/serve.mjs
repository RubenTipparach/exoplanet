// Serve the game. No dependencies: the same file runs on your computer and on Fly.io.
//   node tools/serve.mjs              the mockups as they are, watched: save a file and the open page takes it (http://localhost:8080/play.html)
//   node tools/serve.mjs _site        a built site (tools/build_site.mjs), as deployed
// PORT and HOST can be set; HOST is 127.0.0.1 unless a built site is served.
import { execFile } from 'node:child_process';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import zlib from 'node:zlib';

const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.mp4': 'video/mp4', '.webm': 'video/webm', '.glb': 'model/gltf-binary', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg' };
const sha = (s) => createHash('sha256').update(s).digest('hex').slice(0, 12);
const files = (dir, out = []) => { for (const e of fs.readdirSync(dir, { withFileTypes: true })) { const p = path.join(dir, e.name); if (e.isDirectory()) files(p, out); else out.push(p); } return out; };
/** What hot.js compares: one mark for the styles and one for everything else, from names, sizes and times. */
export function version(dir) { const mark = (L) => sha(L.sort().map((p) => { const s = fs.statSync(p); return `${p}|${s.size}|${s.mtimeMs}`; }).join('\n')), all = files(dir).filter((p) => /\.(html|js|css)$/.test(p)); return { css: mark(all.filter((p) => p.endsWith('.css'))), js: mark(all.filter((p) => !p.endsWith('.css'))) }; }

/** The server for one folder. `watch` works out version.json at each ask, and `before` runs first (it rebuilds the data). */
export function serve(dir, { watch = false, before = () => {} } = {}) {
  const root = path.resolve(dir), kept = new Map();
  return http.createServer(async (q, r) => {
    const end = (code, body = '', head = {}) => { r.writeHead(code, { 'x-content-type-options': 'nosniff', 'referrer-policy': 'no-referrer', ...head }); r.end(q.method === 'HEAD' ? undefined : body); };
    try {
      if (q.method !== 'GET' && q.method !== 'HEAD') return end(405, '', { allow: 'GET, HEAD' });
      const url = new URL(q.url, 'http://x'), name = decodeURIComponent(url.pathname); if (watch && name === '/version.json') { await before(); return end(200, JSON.stringify(version(root)), { 'content-type': TYPES['.json'], 'cache-control': 'no-store' }); }
      let f = path.join(root, name.endsWith('/') ? name + 'index.html' : name); if (name.includes('\0') || (f !== root && !f.startsWith(root + path.sep)) || name.split('/').some((s) => s.startsWith('.'))) return end(404, 'Not found');
      if (watch && name === '/' && !fs.existsSync(f)) return end(302, '', { location: '/play.html' });
      if (!fs.existsSync(f) || !fs.statSync(f).isFile()) { if (path.extname(name)) return end(404, 'Not found'); return end(302, '', { location: '/' }); } // an address with no file behind it opens the game
      const s = fs.statSync(f), type = TYPES[path.extname(f)] || 'application/octet-stream', etag = `"${s.size.toString(36)}-${Math.round(s.mtimeMs).toString(36)}"`, head = { 'content-type': type, etag, 'cache-control': url.searchParams.has('v') && !watch ? 'public, max-age=31536000, immutable' : 'no-cache', vary: 'accept-encoding' };
      if (q.headers['if-none-match'] === etag) return end(304, '', head);
      const range = /^bytes=(\d*)-(\d*)$/.exec(q.headers.range || ''); if (range && (range[1] || range[2])) { const a = range[1] ? +range[1] : Math.max(0, s.size - range[2]), b = range[1] && range[2] ? Math.min(+range[2], s.size - 1) : s.size - 1; if (a > b) return end(416, '', { 'content-range': `bytes */${s.size}` }); r.writeHead(206, { ...head, 'content-range': `bytes ${a}-${b}/${s.size}`, 'content-length': b - a + 1, 'accept-ranges': 'bytes' }); if (q.method === 'HEAD') return r.end(); return fs.createReadStream(f, { start: a, end: b }).pipe(r); }
      if (/^(text|application\/json)/.test(type) && s.size > 1024) { const how = /\bbr\b/.test(q.headers['accept-encoding'] || '') ? 'br' : /\bgzip\b/.test(q.headers['accept-encoding'] || '') ? 'gzip' : ''; if (how) { const k = `${how}|${f}|${etag}`; if (!kept.has(k)) { const body = fs.readFileSync(f); kept.set(k, new Promise((ok, no) => { const done = (e, z) => (e ? no(e) : ok(z)); if (how === 'br') zlib.brotliCompress(body, { params: { [zlib.constants.BROTLI_PARAM_QUALITY]: watch ? 1 : 5 } }, done); else zlib.gzip(body, done); })); } const z = await kept.get(k); return end(200, z, { ...head, 'content-encoding': how, 'content-length': z.length }); } }
      r.writeHead(200, { ...head, 'content-length': s.size, 'accept-ranges': 'bytes', 'x-content-type-options': 'nosniff', 'referrer-policy': 'no-referrer' }); if (q.method === 'HEAD') return r.end(); fs.createReadStream(f).pipe(r);
    } catch (e) { if (!r.headersSent) end(e instanceof URIError ? 400 : 500, 'Could not serve that'); else r.destroy(); }
  });
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const built = process.argv[2], port = Number(process.env.PORT || 8080), host = process.env.HOST || (built ? '0.0.0.0' : '127.0.0.1'); let making = null;
  const newest = (dir) => Math.max(...files(dir).map((p) => fs.statSync(p).mtimeMs)), before = () => { if (!making && newest('data') > fs.statSync('docs/mockups/lib/data.js').mtimeMs) making = new Promise((ok) => { execFile('node', ['tools/build_data.mjs'], (e, o, err) => { if (e) console.error(err || e.message); const t = new Date(); if (!e) fs.utimesSync('docs/mockups/lib/data.js', t, t); making = null; ok(); }); }); return making; };
  const server = serve(built || 'docs/mockups', built ? {} : { watch: true, before }); server.listen(port, host, () => console.log(built ? `Serving ${built} on ${host}:${port}` : `http://localhost:${port}/play.html, taking changes as you save them`));
  for (const s of ['SIGINT', 'SIGTERM']) process.on(s, () => { server.close(); server.closeAllConnections(); process.exit(0); });
}
