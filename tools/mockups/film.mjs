// Record a mockup page's world as a short loop for movie mode (docs/mockups/lib/movie.js): fixed steps of the page's own
// clock, one canvas picture a step, the end faded into the start, H.264 and a still. Square, so it fills a phone either way.
//   NODE_PATH=$(npm root -g) node tools/mockups/film.mjs terrain [shot,...]      FILM_SIZE, FILM_SECONDS to change them
import { createRequire } from 'node:module';
import { spawn, execFileSync } from 'node:child_process';
import path from 'node:path';
import fs from 'node:fs';
import http from 'node:http';
const { chromium } = createRequire(import.meta.url)('playwright');
const [page_, only] = process.argv.slice(2), N = Number(process.env.FILM_SIZE || 960), SEC = Number(process.env.FILM_SECONDS || 8), FPS = 24, FADE = 18, OUT = path.resolve('docs/mockups/film'), root = path.resolve('docs/mockups');
// Where the camera goes: t runs 0 to 1 and comes back to where it began.
const DRIFT = 'cam.x = home.x + 1.7 * Math.sin(t * 6.28319); cam.z = home.z + 0.7 * Math.sin(t * 12.56637); cam.yaw = home.yaw + 0.16 * Math.sin(t * 6.28319); cam.dist = home.dist * (1 - 0.12 * Math.sin(t * 3.14159) ** 2);';
const PAGES = {
  terrain: { shots: Object.keys(JSON.parse(fs.readFileSync('data/world_classes.json')).classes), set: 'cam.dist = 15; cam.pitch = 0.62;', path: DRIFT },
  movement: { shots: ['reach'], set: 'cam.dist = Math.min(cam.dist, 13);', path: DRIFT }, city: { shots: ['charter'], set: '', path: DRIFT }, units: { shots: ['charter'], set: '', path: 'cam.yaw = home.yaw + 0.22 * Math.sin(t * 6.28319);' },
  fight: { shots: ['film'], set: '', path: '' },
  worlds: { shots: ['temperate'], set: '', home: '({ yaw, pitch })', path: 'yaw = home.yaw + 0.7 * Math.sin(t * 6.28319);' },
};
const P = PAGES[page_], MIME = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp' };
const server = http.createServer((q, r) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (!f.startsWith(root) || !fs.existsSync(f)) return r.writeHead(404).end(); r.writeHead(200, { 'content-type': MIME[path.extname(f)] || 'application/octet-stream' }).end(fs.readFileSync(f)); }); await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
const browser = await chromium.launch({ proxy: process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY, bypass: 'localhost,127.0.0.1' } : undefined, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: N, height: N } }); page.on('pageerror', (e) => { console.error(e.message); process.exitCode = 1; });
await page.goto(`http://127.0.0.1:${server.address().port}/${page_}.html?live&awake`, { timeout: 240000 }); await page.waitForFunction(() => window.MOCKUP_READY, null, { timeout: 240000 });
for (const shot of P.shots) {
  if (only && !only.split(',').includes(shot)) continue;
  const n = SEC * FPS, tmp = path.join(OUT, `.${page_}-${shot}.mp4`), out = path.join(OUT, `${page_}-${shot}`), t0 = Date.now();
  await page.evaluate(`S.paused = true; MOCKUP_SHOTS[${JSON.stringify(shot)}](); ${P.set} window.home = ${P.home || '({ x: cam.x, z: cam.z, yaw: cam.yaw, dist: cam.dist })'}; for (let i = 0; i < 4; i++) S.step(1 / 24);`);
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', String(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '12', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], { stdio: ['pipe', 'inherit', 'inherit'] }), done = new Promise((ok) => ff.on('close', ok));
  for (let i = 0; i < n + FADE; i++) { const b = Buffer.from((await page.evaluate(`{ const t = ${i / n}; ${P.path} S.step(1 / ${FPS}); S.renderer.domElement.toDataURL('image/jpeg', 0.95); }`)).split(',')[1], 'base64'); if (i === FADE) fs.writeFileSync(out + '.jpg', b); if (!ff.stdin.write(b)) await new Promise((ok) => ff.stdin.once('drain', ok)); }
  ff.stdin.end(); await done;
  // The last frames, taken past the loop's end, fade out over the first ones, so the water never jumps.
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', tmp, '-filter_complex', `[0]trim=start_frame=${n}:end_frame=${n + FADE},setpts=PTS-STARTPTS,format=yuva420p,fade=out:0:${FADE}:alpha=1[tail];[0]trim=end_frame=${n},setpts=PTS-STARTPTS[head];[head][tail]overlay=eof_action=pass,format=yuv420p`, '-c:v', 'libx264', '-crf', '25', '-maxrate', '2400k', '-bufsize', '4800k', '-preset', 'slow', '-profile:v', 'high', '-movflags', '+faststart', '-an', out + '.mp4']); fs.unlinkSync(tmp);
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', out + '.jpg', '-q:v', '5', out + '.still.jpg']); fs.renameSync(out + '.still.jpg', out + '.jpg'); console.log(shot, Math.round((Date.now() - t0) / 1000) + ' s', Math.round(fs.statSync(out + '.mp4').size / 1024) + ' KB');
}
await browser.close(); server.close();
