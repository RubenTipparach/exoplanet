// Hot reload: when the files behind this page change, take them without losing the game. The page asks for version.json
// ({ css, js }, written by tools/serve.mjs and tools/build_site.mjs): new styles are swapped in place, anything else reloads
// the page, which opens where it was (the address says where, the save says the rest). Where there is no version.json it rests.
(function () {
  'use strict';
  const near = /^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname), EVERY = near ? 1000 : 30000, hot = { v: '' }; let had = null, timer = 0;
  const ask = async () => { const r = await fetch('version.json', { cache: 'no-store' }); if (!r.ok) throw new Error(String(r.status)); return r.json(); };
  const dress = (v) => document.querySelectorAll('link[rel=stylesheet][href^="lib/"]').forEach((old) => { const l = old.cloneNode(); l.href = old.getAttribute('href').split('?')[0] + '?v=' + v; l.onload = () => old.remove(); old.after(l); });
  async function look() {
    clearTimeout(timer); if (document.hidden) return; let wait = EVERY;
    try {
      const now = await ask(); if (!had) { had = now; hot.v = '?v=' + now.js; } else if (now.js !== had.js) { if (!window.HOT_FREE || window.HOT_FREE()) { location.reload(); return; } wait = 1000; } else if (now.css !== had.css) { had = now; dress(now.css); }
    } catch (e) { if (!had) return; /* no version file here; once there was one, a failed ask is only a lost connection */ }
    timer = setTimeout(look, wait);
  }
  document.addEventListener('visibilitychange', () => { if (had) look(); }); if (/^http/.test(location.protocol)) look(); window.HOT = hot;
})();
