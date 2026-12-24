// Keeps one game open and takes orders over http, so whoever plays can look, think and go on:
//   node tools/playtest/session.mjs <port> <out dir> [width height touch]     then POST the body of an async function (H, P, X) to it
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { launch } from './driver.mjs';
const [port, out, w = 1280, h = 720, touch] = process.argv.slice(2); fs.mkdirSync(out, { recursive: true }); const H = await launch({ width: +w, height: +h, touch: !!touch }), X = { P: null, out, async reload() { X.Pilot = (await import('./pilot.mjs?' + Date.now())).Pilot; if (X.P) Object.setPrototypeOf(X.P, X.Pilot.prototype); }, keep() { fs.writeFileSync(path.join(out, 'game.json'), JSON.stringify({ setup: X.setup, size: [+w, +h], log: X.P.log, saves: X.P.saves })); } };
await X.reload(); http.createServer((q, r) => { let b = ''; q.on('data', (d) => { b += d; }); q.on('end', async () => { try { const v = await new (Object.getPrototypeOf(async () => {}).constructor)('H', 'P', 'X', b)(H, X.P, X); if (X.P && X.setup) X.keep(); r.end(typeof v === 'string' ? v : JSON.stringify(v, null, 1) + '\n'); } catch (e) { r.end('ERROR ' + e.stack + '\n'); } }); }).listen(+port, '127.0.0.1'); console.log('ready');
