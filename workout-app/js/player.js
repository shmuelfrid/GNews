// Full-screen guided workout. Timers run on wall-clock time, so a throttled or hidden tab stays correct.
import { h, icon, exImg, sheet, toast, reduced } from './ui.js';
import { store, todayISO } from './store.js';
import { EXERCISES } from './exercises.js';
import { flatten, swap, adapt } from './plan.js';

/* ---------- pieces shared with app.js ---------- */
const PATTERN = {
  push: ['Push', 'strength', 'coral'], pull: ['Pull', 'bar', 'lilac'], legs: ['Legs', 'walk', 'apricot'], glutes: ['Glutes', 'flame', 'coral'],
  core: ['Core', 'shield', 'lilac'], cardio: ['Cardio', 'bolt', 'apricot'], mobility: ['Mobility', 'stretch', 'lilac'],
};
export const pattern = id => { const [label, ico, tint] = PATTERN[EXERCISES[id]?.pattern] || PATTERN.mobility; return { label, ico, tint }; };
export const exName = id => EXERCISES[id]?.name || String(id).replace(/-/g, ' ');
export const target = it => (it.reps ? `${it.reps} reps` : `${it.secs} s`) + (it.side === true ? ' each side' : '');
export const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;

const dead = new Set();
// Exercise artwork on a flat tint field; falls back animated -> still -> icon.
export function pic(id, { still = false, cls = '', lazy = false } = {}) {
  const p = pattern(id), box = h('div', { class: `pic ${cls}`, 'data-tint': p.tint });
  const srcs = [...new Set([exImg(id, { still }), exImg(id, { still: true })])].filter(s => !dead.has(s));
  const fall = () => { box.classList.add('noart'); box.replaceChildren(icon(p.ico)); };
  if (!srcs.length) { fall(); return box; }
  const img = h('img', { alt: '', width: 480, height: 480, decoding: 'async', loading: lazy ? 'lazy' : null, src: srcs[0] });
  img.addEventListener('error', () => {
    dead.add(srcs.shift()); const at = img.parentNode;
    if (srcs.length) img.src = srcs[0];
    else if (at) { at.classList.add('noart'); at.replaceChildren(icon(p.ico)); }
  });
  box.append(img);
  return box;
}

// MET-based estimate from session intensity, time and body weight.
export const estKcal = (day, minutes, kg = 65) => {
  const met = day.type === 'recovery' ? 2.5 : [3, 3, 4, 5.5][day.intensity || 2];
  return Math.round(met * 3.5 * kg / 200 * minutes);
};

export function exerciseInfo(id) {
  const x = EXERCISES[id];
  return h('div', { class: 'exinfo' }, pic(id, { cls: 'exinfo-pic' }),
    h('ol', { class: 'cues' }, (x.cues || []).map(c => h('li', {}, c))),
    x.breath && h('div', { class: 'exnote' }, icon('wave'), h('p', {}, h('b', {}, 'Breathing '), x.breath)),
    x.mistake && h('div', { class: 'exnote' }, icon('info'), h('p', {}, h('b', {}, 'Watch for '), x.mistake)));
}

export function savedSession(dayIndex) {
  const s = store.get().settings.session;
  return s && s.dayIndex === dayIndex && s.i > 0 && Date.now() - s.ts < 18 * 36e5 ? s : null;
}
const setSettings = p => store.set({ settings: { ...store.get().settings, ...p } });

/* ---------- player ---------- */
export function openPlayer({ day, profile, onFinish, onClose }) {
  let cur = day, steps = flatten(day).filter(s => EXERCISES[s.ex]);
  if (!steps.length) { toast('This session has no moves yet. Try rebuilding your plan.'); return () => {}; }
  const saved = savedSession(day.index);
  const resume = saved && saved.n === steps.length && saved.i < steps.length ? saved : null;
  let i = resume?.i || 0, elapsed = resume?.elapsed || 0;
  let done = new Map((resume?.done || []).map(d => [d.k, d]));
  let phase = 'ready', paused = false, endAt = 0, dur = 0, startAt = 0, left = 0, last = Date.now(), beeped = 0, halfway = false, holdCount = 0, closed = false, notice = !!resume;
  let ui = {}, audio, lock, finished = false;
  const sound = () => store.get().settings.sound !== false;
  const voice = () => sound() && store.get().settings.voice !== false && 'speechSynthesis' in globalThis;

  /* sound */
  try { audio = new (globalThis.AudioContext || globalThis.webkitAudioContext)(); audio.resume?.(); } catch {}
  const beep = (hz = 740, len = .11, at = 0) => {
    if (!audio || !sound()) return;
    try {
      const o = audio.createOscillator(), g = audio.createGain(), t = audio.currentTime + at;
      o.frequency.value = hz; o.type = 'sine';
      g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(.22, t + .015); g.gain.exponentialRampToValueAtTime(.0001, t + len);
      o.connect(g).connect(audio.destination); o.start(t); o.stop(t + len + .02);
    } catch {}
  };
  const say = text => {
    if (!voice()) return;
    try { speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(text); u.lang = 'en'; u.rate = 1; speechSynthesis.speak(u); } catch {}
  };
  const hush = () => { try { globalThis.speechSynthesis?.cancel(); } catch {} };

  /* screen wake lock */
  const wake = async () => {
    try { if (!closed && !finished && !lock && !document.hidden) { lock = await navigator.wakeLock?.request('screen'); lock?.addEventListener('release', () => { lock = null; }); if (closed) lock?.release(); } } catch { lock = null; }
  };

  const bar = h('div', { class: 'pl-top' }), stage = h('div', { class: 'pl-stage', tabindex: '-1' }), live = h('p', { class: 'sr', 'aria-live': 'polite' });
  const el = h('div', { class: 'player', role: 'dialog', 'aria-modal': 'true', 'aria-label': `Workout: ${day.title}` }, bar, stage, live);
  const root = document.getElementById('root'), prevFocus = document.activeElement;

  const step = () => steps[i];
  const goal = s => s.reps ? `${s.reps} reps` : `${s.secs} seconds`;
  const persist = () => { if (cur.index >= 0) setSettings({ session: { dayIndex: cur.index, i, n: steps.length, elapsed: Math.round(elapsed), done: [...done.values()], ts: Date.now() } }); };

  function enter(p, secs, base = Date.now()) {
    phase = p; paused = false; beeped = 0; halfway = false; startAt = base;
    dur = secs || 0; endAt = secs ? base + secs * 1000 : 0; left = 0;
    persist(); draw();
    const s = step(), nm = exName(s.ex), side = s.side && s.side !== true ? `, ${s.side} side` : '';
    if (p === 'work') { beep(1180, .28); say(s.reps ? `${goal(s)}. Go.` : 'Go.'); }
    else if (p === 'switch') say(`Switch sides. ${s.side} side next.`);
    else say(`${p === 'rest' ? 'Rest. Next' : 'Get ready'}: ${nm}${side}, ${goal(s)}.`);
    live.textContent = p === 'work' ? `${nm}${side}, ${goal(s)}` : `${p === 'rest' ? 'Rest' : p === 'switch' ? 'Switch sides' : 'Get ready'}. Next: ${nm}${side}`;
  }
  const work = base => enter('work', step().reps ? 0 : step().secs, base);
  const isSwitch = (a, b) => a && b && a.ex === b.ex && a.side && b.side && a.side !== b.side;

  function complete(base) {
    const s = step();
    done.set(`s${i}`, { k: `s${i}`, ex: s.ex, reps: s.reps || 0, secs: s.reps ? 0 : s.secs || 0 });
    if (i >= steps.length - 1) return finish();
    const sw = isSwitch(s, steps[i + 1]);
    i++;
    enter(sw && (s.restAfter || 0) <= 10 ? 'switch' : 'rest', Math.max(s.restAfter || 0, 6), base);
  }
  function advance(base) { phase === 'work' ? complete(base) : work(base); }
  function go(d) {
    if (finished) return;
    if (d > 0 && phase !== 'work') return work();
    if (d > 0 && i >= steps.length - 1) return done.size ? finish() : quit();
    i = Math.max(0, i + d); enter('ready', 5);
  }
  function pause(on = !paused) {
    if (finished || on === paused) return;
    const now = Date.now();
    if (on) { left = endAt ? Math.max(0, endAt - now) : now - startAt; hush(); }
    else if (endAt) endAt = now + left; else startAt = now - left;
    paused = on; last = now; drawControls(); el.classList.toggle('paused', on);
    live.textContent = on ? 'Paused' : 'Resumed';
  }
  // Pause while a sheet is open, then carry on as before.
  function hold(open) {
    const was = paused; holdCount++; pause(true);
    open(() => { if (!--holdCount && !was && !closed) pause(false); if (!closed) stage.focus({ preventScroll: true }); });
  }

  function tick() {
    if (closed || finished) return;
    const now = Date.now(), dt = now - last; last = now;
    if (paused) return;
    elapsed += Math.min(Math.max(dt, 0), 9e4) / 1000;
    if (!endAt) return paint(now);
    if (now >= endAt) {
      const over = now - endAt;
      // Long absence (phone locked or tab away): move on one step and wait there.
      if (over > 3e4) { advance(now); if (!finished) pause(true); } else advance(endAt);
      return;
    }
    const s = Math.ceil((endAt - now) / 1000);
    if (s <= 3 && s !== beeped) { beeped = s; beep(740); }
    if (phase === 'work' && dur >= 30 && !halfway && s <= dur / 2) { halfway = true; say('Halfway.'); }
    paint(now);
  }
  function paint(now = Date.now()) {
    if (!ui.num) return;
    if (endAt) {
      const ms = paused ? left : endAt - now, s = Math.max(0, Math.ceil(ms / 1000));
      ui.num.textContent = s >= 60 ? `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}` : s;
      ui.arc?.setAttribute('stroke-dashoffset', 100 - Math.max(0, Math.min(1, ms / (dur * 1000))) * 100);
    } else ui.arc?.setAttribute('stroke-dashoffset', 100 - Math.min(1, (paused ? left : now - startAt) / ((step().secs || 30) * 1000)) * 100);
  }

  function ring(num, unit) {
    const t = document.createElement('template');
    t.innerHTML = '<svg viewBox="0 0 120 120" aria-hidden="true"><circle class="trk" cx="60" cy="60" r="54"/><circle class="arc" cx="60" cy="60" r="54" pathLength="100" stroke-dasharray="100 100" stroke-dashoffset="100"/></svg>';
    const svg = t.content.firstChild; ui.arc = svg.querySelector('.arc');
    ui.num = h('strong', {}, num);
    return h('div', { class: 'ring', role: 'timer', 'aria-label': unit }, svg, h('div', { class: 'ring-in' }, ui.num, h('span', {}, unit)));
  }

  function drawBar() {
    const s = step(), groups = [];
    steps.forEach((x, k) => { const g = groups.at(-1); g && g.name === x.block ? g.n++ : groups.push({ name: x.block, n: 1, from: k }); });
    const on = sound();
    bar.replaceChildren(
      h('button', { class: 'iconbtn', 'aria-label': 'Leave workout', onClick: quit }, icon('close')),
      h('div', { class: 'pl-prog' },
        h('div', { class: 'segs', role: 'progressbar', 'aria-valuemin': '0', 'aria-valuemax': String(steps.length), 'aria-valuenow': String(i), 'aria-label': 'Workout progress' },
          groups.map(g => h('i', { style: { flex: `${g.n} 1 0` } }, h('b', { style: { width: `${Math.max(0, Math.min(1, (i - g.from) / g.n)) * 100}%` } })))),
        h('p', {}, [s.block, s.rounds > 1 && `round ${s.round} of ${s.rounds}`, `${i + 1} of ${steps.length}`].filter(Boolean).join(', '))),
      h('button', { class: 'iconbtn', 'aria-label': on ? 'Mute sound and voice' : 'Turn sound on', 'aria-pressed': String(!on), onClick: () => { setSettings({ sound: !on }); if (on) hush(); drawBar(); bar.lastChild.focus(); } }, icon(on ? 'sound' : 'mute')));
  }
  function drawControls() {
    if (!ui.ctl) return;
    const rep = phase === 'work' && step().reps;
    const pbtn = big => h('button', { class: big ? 'pl-main' : 'pl-side', 'aria-label': paused ? 'Resume' : 'Pause', onClick: () => pause() }, icon(paused ? 'play' : 'pause'));
    const kids = [h('button', { class: 'pl-side', 'aria-label': 'Previous move', disabled: i === 0, onClick: () => go(-1) }, icon('prev'))];
    if (phase === 'rest' || phase === 'switch') kids.push(pbtn(), h('button', { class: 'btn', onClick: () => work() }, phase === 'rest' ? 'Skip rest' : 'I am ready'));
    else if (rep && !paused) kids.push(pbtn(), h('button', { class: 'btn', onClick: () => complete() }, icon('check'), 'Done'));
    else kids.push(pbtn(true));
    if (phase === 'work' || phase === 'ready') kids.push(h('button', { class: 'pl-side', 'aria-label': phase === 'ready' ? 'Start now' : 'Skip move', onClick: () => go(1) }, icon('skip')));
    ui.ctl.replaceChildren(...kids);
    if (ui.state) ui.state.textContent = paused ? 'Paused' : ui.stateText;
  }

  function draw() {
    ui = {}; el.classList.remove('paused'); drawBar();
    const s = step(), x = EXERCISES[s.ex], resting = phase === 'rest' || phase === 'switch';
    const side = s.side && s.side !== true ? `${s.side[0].toUpperCase()}${s.side.slice(1)} side` : null;
    const nxt = steps.slice(i + 1).find(n => n.ex !== s.ex || n.side !== s.side) || steps[i + 1];
    ui.stateText = { ready: 'Get ready', work: '', rest: 'Rest', switch: 'Switch sides' }[phase];
    ui.state = h('p', { class: 'pl-state' }, ui.stateText);
    ui.ctl = h('div', { class: 'pl-ctl' });
    const demo = pic(s.ex, { cls: 'pl-demo' });
    if (side) demo.append(h('span', { class: 'pl-tag' }, side));
    const cue = (x.cues || [])[(s.round ? s.round - 1 : i) % (x.cues?.length || 1)];
    const tools = h('div', { class: 'pl-tools' },
      h('button', { class: 'pl-tool', onClick: () => hold(end => sheet({ title: x.name, body: exerciseInfo(s.ex), onClose: end })) }, icon('info'), 'Form'),
      h('button', { class: 'pl-tool', onClick: () => hold(swapSheet) }, icon('swap'), 'Swap'),
      resting && h('button', { class: 'pl-tool', onClick: () => { if (paused) left += 15e3; else endAt += 15e3; dur += 15; paint(); } }, icon('plus'), '15 s'));
    const copy = h('div', { class: 'pl-copy' }, ui.state,
      h('h2', {}, resting && phase === 'rest' ? h('span', { class: 'pl-next' }, 'Next up ') : null, x.name),
      phase === 'work' ? h('p', { class: 'pl-cue' }, cue) : h('p', { class: 'pl-cue' }, [goal(s), side?.toLowerCase(), s.rounds > 1 && `round ${s.round} of ${s.rounds}`].filter(Boolean).join(', ')),
      h('ul', { class: 'pl-cues' }, (x.cues || []).map(c => h('li', {}, icon('check'), c))));
    const dial = phase === 'work' && s.reps ? ring(s.reps, 'reps') : ring(dur, phase === 'work' ? 'seconds' : phase === 'rest' ? 'rest' : 'starts in');
    stage.className = `pl-stage is-${phase}`;
    stage.replaceChildren(demo, h('div', { class: 'pl-panel' },
      notice && h('div', { class: 'pl-notice' }, 'Picked up where you stopped.', h('button', { onClick: () => { notice = false; i = 0; elapsed = 0; done = new Map(); enter('ready', 8); } }, 'Start over')),
      copy, dial, tools, ui.ctl,
      phase === 'work' && nxt ? h('div', { class: 'pl-up' }, pic(nxt.ex, { still: true, cls: 'thumb' }), h('p', {}, h('span', {}, 'Next up'), `${exName(nxt.ex)}, ${goal(nxt)}${nxt.side && nxt.side !== true ? `, ${nxt.side}` : ''}`)) : null));
    notice = false;
    drawControls(); paint();
    const f = document.activeElement;
    if (!f || f === document.body || !el.contains(f)) stage.focus({ preventScroll: true });
  }

  function swapSheet(end) {
    const id = step().ex, msg = h('p', { class: 'muted', role: 'status' }, 'The rest of this session updates with your choice.');
    const pick = dir => {
      const nd = swap(cur, id, profile, dir), ns = flatten(nd).filter(s => EXERCISES[s.ex]);
      const same = ns.length === steps.length && ns.every((s, k) => s.ex === steps[k].ex);
      if (same || !ns.length) { msg.textContent = `There is no ${dir === 'similar' ? 'similar' : dir} move that fits your set-up. Try another option.`; return; }
      const run = (list, upto) => { let r = 0; for (let k = 1; k <= upto; k++) if (list[k].ex !== list[k - 1].ex || list[k].round !== list[k - 1].round || list[k].block !== list[k - 1].block) r++; return r; };
      const want = run(steps, i); let k = 0;
      while (k < ns.length - 1 && run(ns, k) < want) k++;
      done = new Map([...done.values()].map((d, n) => [`b${n}`, { ...d, k: `b${n}` }]).concat());
      steps = ns; i = k; cur = nd;
      const plan = store.get().plan;
      if (cur.index >= 0 && plan) store.set({ plan: { ...plan, days: plan.days.map(d => d.index === cur.index ? cur : d) } });
      close(); enter('ready', 8);
    };
    const close = sheet({
      title: `Swap ${exName(id)}`, onClose: end,
      body: h('div', { class: 'stack' }, msg, [['easier', 'minus', 'Make it easier'], ['similar', 'swap', 'Something similar'], ['harder', 'plus', 'Make it harder']].map(([d, ic, l]) => h('button', { class: 'rowbtn', onClick: () => pick(d) }, icon(ic), h('span', {}, l), icon('next')))),
    });
  }

  function quit() {
    if (finished) return shut();
    if (!done.size) { if (i === 0) { setSettings({ session: null }); } return shut(); }
    hold(end => sheet({
      title: 'Leave this session?', onClose: end,
      body: h('p', { class: 'muted' }, `You have finished ${plural(done.size, 'set')}. Your place is kept for today, or you can log what you did.`),
      actions: [{ label: 'Keep going' }, { label: 'Leave and save my place', kind: 'soft', onClick: () => { persist(); shut(); } }, { label: 'Finish here and log it', kind: 'ghost', onClick: finish }],
    }));
  }

  function finish() {
    if (finished) return;
    finished = true; hush(); lock?.release?.(); beep(660, .16); beep(880, .16, .16); beep(1320, .4, .32);
    const sets = [...done.values()], minutes = Math.max(1, Math.round(elapsed / 60)), ts = Date.now(), before = store.get();
    const entry = {
      id: globalThis.crypto?.randomUUID?.() || String(ts), date: todayISO(), dayIndex: cur.index, title: cur.title, minutes, exercises: new Set(sets.map(s => s.ex)).size,
      sets: sets.length, reps: sets.reduce((a, s) => a + s.reps, 0), kcal: estKcal(cur, minutes, profile?.weightKg), rating: null, ts,
    };
    const basePlan = before.plan;
    store.set({ log: [...before.log, entry], settings: { ...before.settings, session: null } });
    const note = h('p', { class: 'muted', role: 'status' }, 'Your answer tunes the sessions ahead.');
    const rate = (r, b) => {
      entry.rating = r;
      const s = store.get(), log = s.log.map(l => l.id === entry.id ? { ...l, rating: r } : l);
      let plan = basePlan;
      try { if (basePlan && cur.index >= 0) plan = adapt(basePlan, log, profile) || basePlan; } catch (e) { console.warn('Kalos: could not adapt', e); }
      store.set({ log, plan });
      b.parentNode.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', String(x === b)));
      note.textContent = { easy: 'Noted. The next sessions ask a little more of you.', right: 'Lovely. The plan keeps its pace.', hard: 'Noted. The next sessions ease off a little.' }[r];
    };
    const art = h('img', { src: 'img/art/celebrate.webp', alt: '', onError: e => e.target.replaceWith(h('span', { class: 'fin-mark' }, icon('check'))) });
    const stat = (v, l) => h('div', {}, h('strong', {}, v), h('span', {}, l));
    bar.replaceChildren(); el.classList.add('is-finish');
    stage.className = 'pl-stage pl-finish';
    stage.replaceChildren(h('div', { class: 'fin-art', 'data-tint': 'apricot' }, art), h('div', { class: 'fin-copy' },
      h('h1', {}, profile?.name ? `Well done, ${profile.name}.` : 'Well done.'),
      h('p', { class: 'muted' }, `${cur.title} is in your log.`),
      h('div', { class: 'fin-stats' }, stat(minutes, minutes === 1 ? 'minute' : 'minutes'), stat(entry.exercises, entry.exercises === 1 ? 'move' : 'moves'), stat(entry.sets, entry.sets === 1 ? 'set' : 'sets'), stat(`~${entry.kcal}`, 'kcal, estimate')),
      h('h3', {}, 'How did it feel?'),
      h('div', { class: 'rate', role: 'group', 'aria-label': 'How did it feel?' }, [['easy', 'Easy'], ['right', 'Just right'], ['hard', 'Hard']].map(([v, l]) => h('button', { 'aria-pressed': 'false', onClick: e => rate(v, e.currentTarget) }, l))),
      note, h('button', { class: 'btn wide', onClick: () => shut() }, 'Finish')));
    live.textContent = 'Workout complete'; stage.focus({ preventScroll: true }); el.scrollTop = 0;
    shut.entry = entry;
  }

  function shut() {
    if (closed) return;
    closed = true; clearInterval(timer); hush(); lock?.release?.(); audio?.close?.().catch(() => {});
    document.removeEventListener('keydown', key, true); document.removeEventListener('visibilitychange', vis);
    root && (root.inert = false); document.documentElement.classList.remove('playing');
    el.classList.add('out'); setTimeout(() => el.remove(), reduced() ? 0 : 220);
    if (prevFocus?.isConnected) prevFocus.focus({ preventScroll: true });
    finished ? onFinish?.(shut.entry) : onClose?.();
  }
  function key(e) {
    if (document.querySelector('dialog[open]')) return;
    if (e.key === 'Tab') {
      const f = [...el.querySelectorAll('button:not(:disabled)')].filter(b => b.offsetParent), a = document.activeElement;
      if (!f.length) return;
      if (e.shiftKey && (a === f[0] || a === stage)) { e.preventDefault(); f.at(-1).focus(); } else if (!e.shiftKey && a === f.at(-1)) { e.preventDefault(); f[0].focus(); }
      return;
    }
    if (e.key === 'Escape') { e.preventDefault(); return quit(); }
    if (finished) return;
    if (e.key === ' ' && !e.target.closest?.('button')) { e.preventDefault(); if (!e.repeat) phase === 'work' && step().reps && !paused ? complete() : pause(); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); go(1); } else if (e.key === 'ArrowLeft') { e.preventDefault(); go(-1); }
  }
  const vis = () => { if (!document.hidden) { tick(); wake(); audio?.resume?.(); } };

  document.body.append(el); root && (root.inert = true); document.documentElement.classList.add('playing');
  document.addEventListener('keydown', key, true); document.addEventListener('visibilitychange', vis);
  const timer = setInterval(tick, 200);
  wake(); enter('ready', 8);
  return shut;
}
