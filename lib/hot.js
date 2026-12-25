// Newer versions of the page. Where it is being worked on (tools/serve.mjs) it takes new files by itself: styles are swapped in
// place, anything else reloads the page, which opens where it was. On a built site (tools/build_site.mjs, which writes the
// page's own version into it) a banner says there is a newer one, and the player picks when. Where there is no version.json it rests.
(function () {
  'use strict';
  const own = document.querySelector('meta[name=version]'), mine = own && own.content, EVERY = mine ? 30000 : 1000, hot = { v: mine ? '?v=' + mine : '', mine, built: own && own.dataset.built }; let had = null, timer = 0, banner = null, later = '';
  const ask = async () => { const r = await fetch('version.json?t=' + Date.now(), { cache: 'no-store' }); if (!r.ok) throw new Error(String(r.status)); return r.json(); };
  const dress = (v) => document.querySelectorAll('link[rel=stylesheet][href^="lib/"]').forEach((old) => { const l = old.cloneNode(); l.href = old.getAttribute('href').split('?')[0] + '?v=' + v; l.onload = () => old.remove(); old.after(l); });
  const free = () => !window.HOT_FREE || window.HOT_FREE();
  /** Take the new version: past whatever copy of the page the browser kept, and never in the middle of a turn. */
  async function update(key) { key.disabled = true; key.textContent = 'Updating'; while (!free()) await new Promise((ok) => setTimeout(ok, 300)); try { await fetch(location.pathname, { cache: 'reload' }); } catch (e) { /* the reload will say so */ } location.reload(); }
  function tell(id) {
    if (banner) banner.remove(); banner = null; if (!id || id === later) return; const key = (name, on) => { const b = document.createElement('button'); b.className = 'key'; b.textContent = name; b.onclick = () => on(b); return b; }, text = document.createElement('span');
    text.textContent = 'You are out of date. A new version is ready.'; banner = document.createElement('div'); banner.id = 'newer'; banner.className = 'plate'; banner.setAttribute('role', 'status'); banner.dataset.id = id; banner.append(text, key('Update', update), key('Later', () => { later = id; tell(null); })); document.body.append(banner);
  }
  async function look() {
    clearTimeout(timer); if (document.hidden) return; let wait = EVERY;
    try {
      const now = await ask(); if (mine) { const id = now.id !== mine ? now.id : null; if (!id !== !banner || (banner && banner.dataset.id !== id)) tell(id); } else if (!had) { had = now; hot.v = '?v=' + now.js; } else if (now.js !== had.js) { if (free()) { location.reload(); return; } } else if (now.css !== had.css) { had = now; dress(now.css); }
    } catch (e) { if (!had && !mine) return; /* no version file here; once there was one, a failed ask is only a lost connection */ }
    timer = setTimeout(look, wait);
  }
  document.addEventListener('visibilitychange', () => { if (had || mine) look(); }); if (/^http/.test(location.protocol)) addEventListener('DOMContentLoaded', look); window.HOT = hot;
})();
