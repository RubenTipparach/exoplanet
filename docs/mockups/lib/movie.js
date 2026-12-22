// Movie mode (openspec change terrain): a phone plays a small recording of a page's world and draws nothing, until its
// player asks for the live one. Owner, 2026-12-22: "I need a movie mode on terrain map stuff so the shaders don't destroy
// my phone". A page keeps its own script in <script type="text/plain" id="main">, so on a phone none of it runs, no
// planet is grown and no WebGL is started before "Live 3D" is pressed. Recordings: tools/mockups/film.mjs.
'use strict';
const Movie = (() => {
  const phone = matchMedia('(pointer: coarse)').matches || Math.min(innerWidth, innerHeight) < 520, asked = location.hash === '#movie';
  const live = () => { const s = document.createElement('script'); s.textContent = document.getElementById('main').textContent; document.body.append(s); const t = document.getElementById('top'); if (t) t.querySelector('.plate').after(UI.key('Movie', () => { location.hash = 'movie'; location.reload(); }, { label: 'Play the recording and stop drawing' })); };
  /** Play through a blob when the plain file will not start: Safari wants byte ranges, and not every host gives them. */
  const load = (v, src) => { v.src = src; v.onerror = async () => { v.onerror = null; try { v.src = URL.createObjectURL(new Blob([await (await fetch(src)).arrayBuffer()], { type: 'video/mp4' })); v.play().catch(() => {}); } catch { /* the still stays up */ } }; };
  /** `page` names the recordings (film/<page>-<id>.mp4 and .jpg), `clips` is [[id, name], ...]. */
  function gate(page, title, clips) {
    if (/[?&]live/.test(location.search) || (!phone && !asked)) return live();
    const { el } = UI, v = el('video', { loop: '', muted: '', playsinline: '', preload: 'none', 'aria-label': title + ' recording' }); v.muted = true; let id = clips[0][0], on = false;
    const play = UI.key('Play', () => { on = !on; if (!on) v.pause(); else { if (!v.src) load(v, `film/${page}-${id}.mp4`); v.play().catch(() => {}); } play.textContent = on ? 'Pause' : 'Play'; });
    const pick = (x) => { id = x; window.MOVIE_PICK = x; v.pause(); v.removeAttribute('src'); v.load(); v.poster = `film/${page}-${id}.jpg`; if (on) { on = false; play.click(); } };
    const bar = el('div.moviebar', {}, clips.length > 1 ? UI.select('World', clips, id, pick) : '', play, UI.key('Live 3D', () => { v.pause(); v.removeAttribute('src'); v.load(); v.remove(); bar.remove(); document.getElementById('top').remove(); if (location.hash) history.replaceState(null, '', location.pathname + location.search); live(); }));
    UI.top(title, '<p>This is a recording, so it costs a phone almost nothing. Live 3D draws the same place on your device and lets you play with it. On a phone it runs at a lower resolution and rests when you stop touching it.</p>');
    document.head.append(el('style', { html: 'video{position:fixed;inset:0;width:100%;height:100%;object-fit:cover;background:#0d1114}.moviebar{position:fixed;left:50%;bottom:calc(14px + env(safe-area-inset-bottom));transform:translateX(-50%);z-index:5;display:flex;gap:8px;align-items:flex-end;width:max-content;max-width:calc(100vw - 20px)}.moviebar .key{min-width:84px;white-space:nowrap}.moviebar label span{color:#fff;text-shadow:0 1px 4px #000}.moviebar label,.moviebar .sel{margin:0}' }));
    document.getElementById('stage').append(v); document.body.append(bar); pick(id); window.MOCKUP_SHOTS = { movie: () => { if (!on) play.click(); } }; window.MOCKUP_READY = true;
  }
  return { gate, phone };
})();
window.Movie = Movie;
