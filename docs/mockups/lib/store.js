// The owner's answers on the tracker and the survey: one document per id in the page's own database. Outside claude.ai
// they stay in this browser. One write at a time per document, sent when typing pauses.
window.Store = function (name, onChange, onMode) {
  'use strict';
  const data = {}, busy = {}, timer = {}, KEY = 'exoplanet.' + name; let db = null, ready = false, readOnly = false;
  const local = () => { try { localStorage.setItem(KEY, JSON.stringify(data)); } catch (e) { /* storage blocked: it stays on screen */ } };
  async function send(id) {
    clearTimeout(timer[id]); timer[id] = 0; if (readOnly) return; if (!db) { if (ready) { local(); onChange(id, 'Saved in this browser only'); } return; }
    if (busy[id]) { busy[id] = 2; return; } busy[id] = 1; onChange(id, 'Saving');
    let note = 'Saved'; try { await db.collection(name).doc(id).set({ ...data[id], updatedAt: new Date().toISOString() }); } catch (e) { note = 'Not saved. Try again in a moment.'; }
    const again = busy[id] === 2; busy[id] = 0; onChange(id, note); if (again) send(id);
  }
  (async () => {
    if (!window.claude) { try { Object.assign(data, JSON.parse(localStorage.getItem(KEY) || '{}')); } catch (e) { /* nothing kept */ } ready = true; onMode('This copy is open outside claude.ai, so your answers stay in this browser.'); Object.keys(data).forEach((id) => onChange(id)); return; }
    const [d, user] = await Promise.all([window.claude.use('db'), window.claude.use('user')]);
    if (!d) { readOnly = true; onMode('Answers cannot load here. Open this page on claude.ai while signed in.'); return; }
    if (user && (await user.can('data.write')) === false) { readOnly = true; onMode('You can read this page. Only its owner can answer.'); }
    d.collection(name).onSnapshot((snap) => { for (const s of snap.docs) if (s.exists && !busy[s.id] && !timer[s.id]) { data[s.id] = { ...s.data() }; onChange(s.id); } if (!db) { db = d; ready = true; Object.keys(timer).forEach((id) => timer[id] && send(id)); onMode(''); } }, () => onMode('Live updates stopped. Reload to see the latest.'));
  })();
  return { get: (id) => data[id] || {}, locked: () => readOnly, /** Merge a change into one document; `wait` holds it until typing pauses. */
    set(id, change, wait) { if (readOnly) return; data[id] = { ...data[id], ...change }; clearTimeout(timer[id]); timer[id] = setTimeout(() => send(id), wait ? 800 : 0); onChange(id, wait ? 'Typing' : ''); } };
};
