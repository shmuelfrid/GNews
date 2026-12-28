// State: cached in localStorage for instant start, and synced to the viewer's own
// private artifact database when the page runs on claude.ai.
const KEY = 'kalos.v1';
const EMPTY = { profile: null, plan: null, log: [], weights: [], settings: {}, updated: 0 };
let state = { ...EMPTY }, doc = null, writing = false, dirty = false;
const subs = new Set();
try { state = { ...EMPTY, ...JSON.parse(localStorage.getItem(KEY) || '{}') }; } catch {}

export function todayISO(d = new Date()) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}
const local = () => { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch {} };
const emit = () => subs.forEach(f => f(state));

async function push() {
  if (!doc) return;
  if (writing) { dirty = true; return; }
  writing = true;
  try { await doc.set({ json: JSON.stringify(state), updated: state.updated }); }
  catch (e) { console.warn('Kalos: could not sync', e); }
  writing = false;
  if (dirty) { dirty = false; push(); }
}

async function connect() {
  const claude = globalThis.claude;
  if (!claude?.use) return;
  const [db, user] = await Promise.all([claude.use('db'), claude.use('user')]);
  const id = db && user && await user.id();
  if (!id) return;
  const d = db.doc(`data/users/${id}/state`);
  const snap = await d.get();
  if (snap.exists) {
    const r = snap.data();
    if (r.updated > state.updated) { state = { ...EMPTY, ...JSON.parse(r.json) }; local(); emit(); }
    doc = d;
    if (state.updated > r.updated) push();
  } else if (!snap.metadata?.fromCache) { doc = d; if (state.updated) push(); }
}
const connected = connect().catch(e => console.warn('Kalos: local only', e));

export const store = {
  // Resolves quickly: synced state if it arrives in time, otherwise the local copy.
  ready: Promise.race([connected, new Promise(r => setTimeout(r, state.profile ? 600 : 4000))]),
  get: () => state,
  set(patch) { state = { ...state, ...patch, updated: Date.now() }; local(); push(); emit(); },
  reset() { state = { ...EMPTY, updated: Date.now() }; local(); push(); emit(); },
  on(fn) { subs.add(fn); return () => subs.delete(fn); },
};
