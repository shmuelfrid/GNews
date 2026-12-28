// The plan app: Today, Plan, Moves, Progress, You.
import { h, icon, toast, sheet } from './ui.js';
import { store, todayISO } from './store.js';
import { EXERCISES } from './exercises.js';
import { STEPS } from './quizdata.js';
import { assess, buildPlan, estimateMinutes, swap, skillPath, projectWeight, flatten } from './plan.js';
import { openPlayer, pic, pattern, exName, target, plural, exerciseInfo, savedSession } from './player.js';

const TABS = [['today', 'Today', 'home'], ['plan', 'Plan', 'calendar'], ['moves', 'Moves', 'library'], ['progress', 'Progress', 'chart'], ['me', 'You', 'user']];
const WEEKDAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
const WEEK_NAMES = ['Learn the moves', 'Build the base', 'Raise the bar', 'Make it yours'];
const GLASS = 250;
const LOC = /^en\b/.test(navigator.language || '') ? navigator.language : 'en';

/* dates (local) */
const D = iso => { const [y, m, d] = iso.split('-').map(Number); return new Date(y, m - 1, d); };
const shift = (iso, n) => { const d = D(iso); d.setDate(d.getDate() + n); return todayISO(d); };
const gap = (a, b) => Math.round((D(b) - D(a)) / 864e5);
const fmt = (iso, o = { weekday: 'long', day: 'numeric', month: 'long' }) => D(iso).toLocaleDateString(LOC, o);
const short = iso => fmt(iso, { day: 'numeric', month: 'short' });
const relDay = iso => { const n = gap(todayISO(), iso); return n === 0 ? 'today' : n === 1 ? 'tomorrow' : n > 1 && n < 7 ? `on ${fmt(iso, { weekday: 'long' })}` : `on ${short(iso)}`; };

/* units */
const imperial = p => p?.units === 'imperial';
const kgOut = (kg, p) => Math.round((imperial(p) ? kg * 2.20462 : kg) * 10) / 10;
const kgIn = (v, p) => imperial(p) ? v / 2.20462 : v;
const wUnit = p => imperial(p) ? 'lb' : 'kg';
const water = (ml, p) => imperial(p) ? `${Math.round(ml / 29.5735)} fl oz` : `${Math.round(ml / 10) / 100} L`;

const setSettings = p => store.set({ settings: { ...store.get().settings, ...p } });
let retakenFrom = null;

export function renderApp(root, { onRetake }) {
  if (retakenFrom && store.get().plan && store.get().plan !== retakenFrom) setSettings({ planSince: Date.now(), session: null });
  retakenFrom = null;
  const tabOf = () => { const t = location.hash.slice(1); return TABS.some(x => x[0] === t) ? t : 'today'; };
  let tab = tabOf(), playing = false, stop = null;
  const local = { week: null, q: '', filter: 'all', free: false, low: false, month: null };

  /* ---------- derived state ---------- */
  function model() {
    const s = store.get(), today = todayISO(), plan = s.plan, since = s.settings.planSince || 0;
    const byDay = new Map();
    s.log.forEach(e => { if (e.dayIndex >= 0 && (e.ts || 0) >= since) byDay.set(e.dayIndex, e); });
    const work = plan.days.filter(d => d.type === 'workout'), open = work.filter(d => !byDay.has(d.index));
    const idx = gap(plan.start, today);
    return { ...s, today, byDay, work, open, next: open[0], idx, now: plan.days[idx], todayLogs: s.log.filter(e => e.date === today), streak: streak(s.log, s.profile, today), minutes: s.log.reduce((a, e) => a + (e.minutes || 0), 0) };
  }
  // Sessions in a row without a longer break than the plan itself leaves, plus one day of grace.
  function streak(log, p, today) {
    const ds = [...new Set(log.map(e => e.date))].sort().reverse(), days = [...(p.days?.length ? p.days : [1, 3, 5])].sort((a, b) => a - b);
    const most = Math.max(...days.map((d, i) => ((days[(i + 1) % days.length] - d + 7) % 7) || 7)) + 1;
    let n = 0, at = today;
    for (const d of ds) { if (gap(d, at) > most) break; n++; at = d; }
    return n;
  }
  const isPlayable = d => d && d.blocks?.some(b => b.items?.length);
  // The move that best pictures a day: one that matches its focus, varied from week to week.
  const LOOK = [[/leg|glute|lower/i, ['legs', 'glutes']], [/back|posture/i, ['pull']], [/arm|chest|push/i, ['push']]];
  const mainEx = d => {
    const bs = d.blocks || [], main = bs.filter(b => !/warm|cool/i.test(b.name)), ids = (main.length ? main : bs).flatMap(b => b.items.map(i => i.ex)).filter(id => id !== 'calf-raise');
    const want = LOOK.find(([re]) => re.test(`${d.focus}`))?.[1] || [], fit = [...new Set(ids.filter(id => want.includes(EXERCISES[id]?.pattern)))], pool = fit.length ? fit : [...new Set(ids)];
    return pool[Math.max(0, (d.week || 1) - 1) % (pool.length || 1)] || bs[0]?.items?.[0]?.ex;
  };
  const saveDay = d => { const { plan } = store.get(); store.set({ plan: { ...plan, days: plan.days.map(x => x.index === d.index ? d : x) } }); };

  function start(day) {
    if (!isPlayable(day)) return toast('Nothing to start here. Enjoy the rest.');
    playing = true;
    const end = () => { playing = false; stop = null; render(); };
    stop = openPlayer({ day, profile: store.get().profile, onFinish: () => { if (tab !== 'progress') go('today'); end(); }, onClose: end });
    if (!document.querySelector('.player')) { playing = false; stop = null; }
  }
  // A short, always safe mobility session for rest days.
  function resetDay(p) {
    const inj = p.injuries || [], ok = id => EXERCISES[id] && !(EXERCISES[id].stress || []).some(s => inj.includes(s)) && (['none', undefined].includes(p.pelvic) || EXERCISES[id].pelvicSafe);
    const ids = ['cat-cow', 'hip-circles', 'arm-circles', 'butterfly-stretch', 'hip-flexor-stretch', 'hamstring-fold', 'cobra', 'childs-pose'].filter(ok).slice(0, 6);
    return { index: -1, week: 0, type: 'recovery', title: 'Gentle reset', focus: 'mobility', intensity: 1, blocks: [{ name: 'Slow stretch', rounds: 1, items: ids.map(ex => ({ ex, secs: 40, rest: 8, side: !!EXERCISES[ex].unilateral })) }] };
  }

  /* ---------- day sheet ---------- */
  const targetLine = it => [target(it), it.rest ? `${it.rest} s rest` : null].filter(Boolean).join(', ');
  function openDay(day, stateNow = model()) {
    let d = day, openRow = null;
    const box = h('div', { class: 'daysheet' }), msg = h('p', { class: 'small muted', role: 'status' });
    const paint = () => {
      const logged = d.index >= 0 && stateNow.byDay.get(d.index), kids = [];
      if (d.type === 'rest' && isPlayable(d)) kids.push(h('p', { class: 'muted' }, 'A rest day. This short stretch is optional.'));
      if (d.date) kids.push(h('p', { class: 'muted' }, logged ? `Done ${short(logged.date)}, ${logged.minutes} min` : fmt(d.date)));
      if (!isPlayable(d)) { box.replaceChildren(...kids, h('div', { class: 'restnote' }, icon('moon'), h('p', {}, 'A full rest day. Muscles rebuild between sessions, so this day is part of the training.')), h('button', { class: 'btn soft wide', onClick: () => { close(); start(resetDay(store.get().profile)); } }, 'Do a gentle reset anyway')); return; }
      kids.push(h('div', { class: 'facts' }, h('span', { class: 'chip' }, icon('clock'), `${d.minutes || estimateMinutes(d)} min`), d.focus && h('span', { class: 'chip' }, cap(d.focus)), h('span', { class: 'chip' }, ['', 'Gentle', 'Steady', 'Strong'][d.intensity || 2])), msg);
      d.blocks.forEach((b, bi) => kids.push(h('section', { class: 'block' }, h('h3', {}, b.name, b.rounds > 1 && h('span', { class: 'muted' }, ` ${b.rounds} rounds`)),
        h('ul', {}, b.items.map((it, k) => {
          const key = `${bi}-${k}`, on = openRow === key;
          return h('li', { class: 'mv' }, h('div', { class: 'mv-row' },
            h('button', { class: 'mv-main', onClick: () => openMove(it.ex) }, pic(it.ex, { still: true, cls: 'thumb', lazy: true }), h('span', {}, h('b', {}, exName(it.ex)), h('small', {}, targetLine(it)), it.note && h('small', {}, it.note))),
            !logged && d.index >= 0 && h('button', { class: 'iconbtn', 'data-k': key, 'aria-expanded': String(on), 'aria-label': `Swap ${exName(it.ex)}`, onClick: () => { openRow = on ? null : key; paint(); box.querySelector(`[data-k="${key}"]`)?.focus(); } }, icon('swap'))),
            on && h('div', { class: 'swaps' }, [['easier', 'Easier'], ['similar', 'Similar'], ['harder', 'Harder']].map(([dir, l]) => h('button', { class: 'btn soft small', onClick: () => {
              const n = swap(d, it.ex, store.get().profile, dir), to = n.blocks[bi]?.items[k]?.ex;
              if (!to || to === it.ex) { msg.textContent = `There is no ${dir} move that fits your set-up.`; msg.scrollIntoView({ block: 'nearest' }); return; }
              msg.textContent = `${exName(it.ex)} is now ${exName(to)}.`; d = n; openRow = null; saveDay(d); paint(); box.querySelector(`[data-k="${key}"]`)?.focus();
            } }, l))));
        })))));
      kids.push(h('div', { class: 'sticky-act' }, h('button', { class: 'btn wide', onClick: () => { close(); start(d); } }, icon('play'), savedSession(d.index) ? 'Resume' : logged ? 'Do it again' : 'Start')));
      box.replaceChildren(...kids);
    };
    paint();
    const close = sheet({ title: d.title || 'Rest', body: box });
  }

  function openMove(id) {
    const x = EXERCISES[id]; if (!x) return;
    const link = (to, label, ic) => to && EXERCISES[to] && h('button', { class: 'rowbtn', onClick: () => { close(); openMove(to); } }, pic(to, { still: true, cls: 'thumb' }), h('span', {}, h('small', {}, label), exName(to)), icon(ic));
    const close = sheet({
      title: x.name,
      body: h('div', { class: 'stack' },
        h('div', { class: 'facts' }, h('span', { class: 'chip' }, pattern(id).label), h('span', { class: 'chip' }, `Level ${x.level}`), h('span', { class: 'chip' }, x.equip?.length ? cap(x.equip.join(', ')) : 'No equipment'), x.impact === 'high' && h('span', { class: 'chip' }, 'High impact')),
        exerciseInfo(id), link(x.easier, 'Easier version', 'next'), link(x.harder, 'Next step up', 'next')),
    });
  }

  /* ---------- Today ---------- */
  function viewToday() {
    const m = model(), p = m.profile, hr = new Date().getHours(), hello = hr < 5 ? 'Still up' : hr < 12 ? 'Good morning' : hr < 18 ? 'Good afternoon' : 'Good evening';
    const doneToday = m.todayLogs.some(e => e.dayIndex >= 0), due = m.next && m.next.date <= m.today;
    let hero;
    if (!m.next) hero = heroBox({ art: 'img/art/celebrate.webp', title: 'Plan complete', text: `You finished all ${m.work.length} sessions. Start another four weeks, built from where you are now.`, act: ['Build my next 28 days', nextPlan] });
    else if (doneToday) hero = heroBox({ art: mainEx(m.next), title: 'Done for today', text: `${plural(m.todayLogs.reduce((a, e) => a + e.minutes, 0), 'minute')} in the log. ${m.next.title} is next, ${relDay(m.next.date < m.today ? shift(m.today, 1) : m.next.date)}.`, act: ['See the next session', () => openDay(m.next)], quiet: true });
    else if (due) hero = sessionHero(m.next, m);
    else if (m.now?.type !== 'rest' && isPlayable(m.now) && !m.byDay.has(m.now.index)) hero = sessionHero(m.now, m);
    else hero = heroBox({ art: 'childs-pose', title: m.now?.type === 'recovery' ? 'Recovered' : 'Rest day', text: `Nothing to catch up on. ${m.next.title} is waiting ${relDay(m.next.date)}.`, act: ['Do a gentle reset', () => start(isPlayable(m.now) && !m.byDay.has(m.now.index) ? m.now : resetDay(p))], alt: ['Start the next session early', () => start(m.next)] });
    return h('div', { class: 'view today' },
      h('header', { class: 'hello' }, h('h1', {}, p.name ? `${hello}, ${p.name}` : hello), h('p', { class: 'muted' }, fmt(m.today))),
      hero, h('div', { class: 'side' }, weekStrip(m), h('div', { class: 'duo' }, streakCard(m), waterCard(m)), skillCard(p)), restNote(m, due, doneToday));
  }
  function heroArt(src) {
    const box = h('div', { class: 'hero-art' });
    if (src?.includes('/')) box.append(h('img', { src, alt: '', onError: e => e.target.remove() })); else if (src) box.append(pic(src, { cls: 'bare' }));
    return box;
  }
  const heroBox = ({ art, title, text, meta, act, alt, quiet }) => h('section', { class: 'hero' }, h('div', { class: 'hero-copy' }, meta, h('h2', {}, title), h('p', {}, text)), heroArt(art),
    h('div', { class: 'hero-act' }, h('button', { class: `btn wide ${quiet ? 'onplum' : ''}`, 'data-k': 'hero', onClick: act[1] }, !quiet && icon('play'), act[0]), alt && h('button', { class: 'hero-link', 'data-k': 'hero2', onClick: alt[1] }, alt[0])));
  function sessionHero(d, m) {
    const s = savedSession(d.index), n = m.work.indexOf(d) + 1, late = d.date < m.today;
    return heroBox({
      art: mainEx(d), title: d.title,
      text: [`${d.minutes || estimateMinutes(d)} min`, d.focus && d.focus !== d.title && cap(d.focus).toLowerCase(), n > 0 && `session ${n} of ${m.work.length}`].filter(Boolean).join(', ') + (late ? '. Picks up right where you left off.' : ''),
      act: [s ? `Resume at step ${s.i + 1} of ${s.n}` : 'Start', () => start(d)], alt: ['Look inside', () => openDay(d)],
    });
  }
  function weekStrip(m) {
    const w = Math.max(0, Math.min(3, Math.floor(m.idx / 7))), days = m.plan.days.slice(w * 7, w * 7 + 7);
    return h('section', { class: 'week' }, h('div', { class: 'row' }, h('h3', {}, `Week ${w + 1}`), h('span', { class: 'muted small' }, WEEK_NAMES[w])),
      h('div', { class: 'strip' }, days.map(d => {
        const done = m.byDay.has(d.index), st = done ? 'done' : d.type === 'workout' ? 'work' : 'rest', isT = d.date === m.today;
        return h('button', { class: `dot ${st} ${isT ? 'now' : ''}`, 'data-k': `d${d.index}`, 'aria-label': `${fmt(d.date)}: ${done ? 'done' : d.type === 'workout' ? d.title : 'rest'}${isT ? ', today' : ''}`, onClick: () => openDay(d) },
          h('small', {}, fmt(d.date, { weekday: 'narrow' })), h('i', {}, done ? icon('check') : d.type === 'workout' ? D(d.date).getDate() : icon(d.type === 'recovery' ? 'leaf' : 'moon')));
      })));
  }
  const streakCard = m => h('section', { class: 'card tile' }, icon('bolt'), h('strong', { class: 'big' }, m.streak), h('p', { class: 'muted small' }, m.streak ? `${m.streak === 1 ? 'session' : 'sessions'} in rhythm` : 'Your rhythm starts with one session'));
  function waterCard(m) {
    const goal = Math.max(GLASS, assess(m.profile).waterMl || 2000), log = m.settings.water || {}, ml = log[m.today] || 0;
    const add = v => { const w = Object.fromEntries(Object.entries({ ...log, [m.today]: Math.max(0, ml + v) }).sort().slice(-30)); setSettings({ water: w }); };
    return h('section', { class: 'card tile water', style: { '--fill': `${Math.min(100, ml / goal * 100)}%` } }, icon('drop'), h('strong', { class: 'big' }, water(ml, m.profile)), h('p', { class: 'muted small' }, ml >= goal ? 'Water goal reached' : `of ${water(goal, m.profile)}`),
      h('div', { class: 'wbtns' }, h('button', { class: 'round', 'data-k': 'w-', 'aria-label': 'Remove a glass', disabled: !ml, onClick: () => add(-GLASS) }, icon('minus')), h('button', { class: 'round', 'data-k': 'w+', 'aria-label': 'Add a glass of water', onClick: () => add(GLASS) }, icon('plus'))));
  }
  function skillState(p) {
    const s = skillPath(p); if (!s?.stages?.length) return null;
    const own = store.get().settings.skill?.[s.id] || 0, stages = s.stages.map((x, i) => ({ ...x, done: x.done || i < own }));
    let at = stages.findIndex(x => !x.done); if (at < 0) at = stages.length;
    return { ...s, stages, at };
  }
  function skillCard(p) {
    const s = skillState(p); if (!s) return null;
    const cur = s.stages[s.at] || s.stages.at(-1);
    return h('button', { class: 'skill', 'data-k': 'skill', onClick: () => skillSheet(p) }, h('div', { class: 'skill-copy' }, h('small', {}, `Skill path, stage ${Math.min(s.at + 1, s.stages.length)} of ${s.stages.length}`), h('h3', {}, s.at >= s.stages.length ? `${s.name}: reached` : cur.name || exName(cur.ex)), h('p', {}, cur.target && String(cur.target)),
      h('div', { class: 'pips' }, s.stages.map((x, i) => h('i', { class: x.done ? 'on' : i === s.at ? 'at' : '' })))), pic(cur.ex, { cls: 'bare', lazy: true }));
  }
  function skillSheet(p) {
    const box = h('ol', { class: 'spath' });
    const paint = () => { const s = skillState(p); box.replaceChildren(...s.stages.map((x, i) => h('li', { class: x.done ? 'done' : i === s.at ? 'at' : '' }, pic(x.ex, { still: true, cls: 'thumb' }), h('div', {}, h('b', {}, x.name || exName(x.ex)), h('p', { class: 'small muted' }, String(x.target ?? '')),
      i === s.at && h('button', { class: 'btn small', onClick: () => { setSettings({ skill: { ...store.get().settings.skill, [s.id]: i + 1 } }); paint(); } }, 'I can do this')), x.done && h('span', { class: 'tick' }, icon('check'), h('span', { class: 'sr' }, 'Reached'))))); };
    paint(); sheet({ title: skillState(p).name, body: h('div', { class: 'stack' }, h('p', { class: 'muted' }, 'Mark a stage when you meet its target with clean form. Your sessions already train towards it.'), box) });
  }
  function restNote(m, due, doneToday) {
    if (due && !doneToday) { const d = m.next; return h('section', { class: 'inside' }, h('div', { class: 'row' }, h('h3', {}, 'In this session'), h('button', { class: 'textbtn', 'data-k': 'all', onClick: () => openDay(d) }, 'Details and swaps')), h('ul', {}, uniq(d).slice(0, 8).map(id => h('li', {}, h('button', { 'data-k': `i-${id}`, onClick: () => openMove(id) }, pic(id, { still: true, lazy: true }), h('span', {}, exName(id))))))); }
    const tips = [['walk', 'Move lightly', 'A relaxed walk helps you recover without adding fatigue.'], ['moon', 'Protect your sleep', 'Strength is built between sessions, mostly while you sleep.'], ['food', 'Eat enough', `Aim for roughly ${assess(m.profile).proteinG || 90} g of protein across the day.`]];
    return h('section', { class: 'inside' }, h('h3', {}, doneToday ? 'For the rest of today' : 'Rest well'), h('ul', { class: 'tips' }, tips.map(([i, t, x]) => h('li', {}, icon(i), h('div', {}, h('b', {}, t), h('p', { class: 'muted small' }, x))))));
  }
  const uniq = d => [...new Set(d.blocks.flatMap(b => b.items.map(i => i.ex)))].filter(id => EXERCISES[id]);
  function nextPlan() { const { profile } = store.get(); store.set({ plan: buildPlan(profile, todayISO()), settings: { ...store.get().settings, planSince: Date.now(), session: null } }); toast('Your next 28 days are ready'); }

  /* ---------- Plan ---------- */
  function viewPlan() {
    const m = model(), cur = Math.max(0, Math.min(3, Math.floor(m.idx / 7))), sel = local.week ?? cur, doneN = m.work.length - m.open.length;
    return h('div', { class: 'view plan' }, h('header', {}, h('h1', {}, m.plan.title || 'Your 28 days'), h('p', { class: 'muted' }, `${short(m.plan.start)} to ${short(m.plan.days.at(-1).date)}`),
      h('div', { class: 'meter', role: 'img', 'aria-label': `${doneN} of ${m.work.length} sessions done` }, h('i', { style: { width: `${doneN / Math.max(1, m.work.length) * 100}%` } })), h('p', { class: 'small' }, `${doneN} of ${m.work.length} sessions done`)),
      h('div', { class: 'seg weeks', role: 'group', 'aria-label': 'Week' }, [0, 1, 2, 3].map(w => h('button', { 'data-k': `wk${w}`, 'aria-pressed': String(w === sel), onClick: () => { local.week = w; render(); } }, `Week ${w + 1}`))),
      [0, 1, 2, 3].map(w => h('section', { class: `pwk ${w === sel ? 'on' : ''}` }, h('div', { class: 'row' }, h('h2', {}, WEEK_NAMES[w]), h('span', { class: 'muted small' }, `Week ${w + 1}`)),
        h('div', { class: 'pdays' }, m.plan.days.slice(w * 7, w * 7 + 7).map(d => {
          const done = m.byDay.has(d.index), wd = fmt(d.date, { weekday: 'short' }), full = d.type !== 'rest' && isPlayable(d);
          return h('button', { class: `pday ${d.type} ${done ? 'done' : ''} ${d.date === m.today ? 'now' : ''}`, 'data-k': `p${d.index}`, onClick: () => openDay(d) },
            h('span', { class: 'day-date' }, h('small', {}, d.date === m.today ? 'Today' : wd), D(d.date).getDate()),
            full ? pic(mainEx(d), { still: true, lazy: true }) : h('span', { class: 'pic noart' }, icon('moon')),
            h('span', { class: 'day-copy' }, h('b', {}, d.type === 'rest' ? 'Rest' : d.title), (full || done) && h('small', {}, `${d.minutes || estimateMinutes(d)} min${done ? ', done' : ''}`)), done && h('span', { class: 'tick' }, icon('check')));
        })))));
  }

  /* ---------- Moves ---------- */
  let grid;
  function viewMoves() {
    const filters = [['all', 'All'], ...['push', 'pull', 'legs', 'glutes', 'core', 'cardio', 'mobility'].map(k => [k, cap(k)])];
    grid = h('div', { class: 'moves-grid' });
    const chip = (on, label, fn, k) => h('button', { class: 'fchip', 'data-k': k, 'aria-pressed': String(on), onClick: () => { fn(); render(); } }, label);
    const v = h('div', { class: 'view moves' }, h('header', {}, h('h1', {}, 'Moves'), h('p', { class: 'muted' }, 'Every exercise, with form cues and an easier or harder version.')),
      h('label', { class: 'search' }, h('span', { class: 'sr' }, 'Search moves'), h('input', { class: 'field', type: 'search', placeholder: 'Search moves', 'data-k': 'q', value: local.q, onInput: e => { local.q = e.target.value; paintGrid(); } })),
      h('div', { class: 'fchips' }, filters.map(([k, l]) => chip(local.filter === k, l, () => { local.filter = k; }, `f-${k}`)), chip(local.free, 'No equipment', () => { local.free = !local.free; }, 'f-free'), chip(local.low, 'Low impact', () => { local.low = !local.low; }, 'f-low')), grid);
    paintGrid(); return v;
  }
  function paintGrid() {
    const q = local.q.trim().toLowerCase(), list = Object.values(EXERCISES).filter(x => (local.filter === 'all' || x.pattern === local.filter) && (!local.free || !x.equip?.length) && (!local.low || x.impact !== 'high') && (!q || `${x.name} ${x.pattern} ${(x.areas || []).join(' ')}`.toLowerCase().includes(q)));
    grid.replaceChildren(...(list.length ? list.map(x => h('button', { class: 'move', 'data-k': `m-${x.id}`, onClick: () => openMove(x.id) }, pic(x.id, { still: true, lazy: true }), h('b', {}, x.name), h('small', { class: 'muted' }, `${pattern(x.id).label}, level ${x.level}`)))
      : [h('div', { class: 'empty' }, h('h3', {}, 'No moves match'), h('button', { class: 'btn soft small', onClick: () => { Object.assign(local, { q: '', filter: 'all', free: false, low: false }); render(); } }, 'Clear search and filters'))]));
  }

  /* ---------- Progress ---------- */
  function viewProgress() {
    const m = model(), stat = (v, l) => h('div', {}, h('strong', {}, v), h('span', {}, l));
    return h('div', { class: 'view progress' }, h('header', {}, h('h1', {}, 'Progress')),
      h('section', { class: 'totals' }, stat(m.log.length, m.log.length === 1 ? 'session' : 'sessions'), stat(m.minutes, m.minutes === 1 ? 'minute' : 'minutes'), stat(m.streak, 'in rhythm')),
      weightCard(m), testCard(m), calendarCard(m), badgeCard(m));
  }
  function weightCard(m) {
    const p = m.profile, ws = [...m.weights].sort((a, b) => a.date < b.date ? -1 : 1), u = wUnit(p); let goal = null;
    try { if (projectWeight(p)) goal = p.targetKg; } catch {}
    const box = h('div', { class: 'chart' }), last = ws.at(-1), diff = ws.length > 1 ? kgOut(last.kg, p) - kgOut(ws[0].kg, p) : 0;
    if (ws.length > 1) mountChart(box, ws.map(w => ({ date: w.date, v: kgOut(w.kg, p) })), goal ? kgOut(goal, p) : null, u);
    return h('section', { class: 'card weight' }, h('div', { class: 'row' }, h('h2', {}, 'Weight'), h('button', { class: 'btn small', 'data-k': 'addw', onClick: () => weightSheet() }, icon('plus'), 'Add')),
      last ? h('p', {}, h('strong', { class: 'big' }, `${kgOut(last.kg, p)} ${u}`), h('span', { class: 'muted small' }, ws.length > 1 ? ` ${Math.abs(diff) < .05 ? 'steady' : `${diff > 0 ? '+' : '-'}${Math.abs(diff).toFixed(1)} ${u}`} since ${short(ws[0].date)}` : ` on ${short(last.date)}`)) : h('p', { class: 'muted' }, 'Optional. If you like to track weight, add an entry whenever you wish. Two entries draw a line.'),
      ws.length > 1 && box, ws.length > 0 && h('ul', { class: 'entries' }, [...ws].reverse().slice(0, local.allW ? 999 : 4).map(w => h('li', {}, h('span', {}, short(w.date)), h('b', {}, `${kgOut(w.kg, p)} ${u}`), h('button', { class: 'iconbtn', 'data-k': `we${w.date}`, 'aria-label': `Edit weight from ${short(w.date)}`, onClick: () => weightSheet(w) }, icon('edit'))))),
      ws.length > 4 && h('button', { class: 'textbtn', 'data-k': 'allw', onClick: () => { local.allW = !local.allW; render(); } }, local.allW ? 'Show fewer' : `Show all ${ws.length}`));
  }
  function weightSheet(w) {
    const p = store.get().profile, u = wUnit(p), err = h('p', { class: 'err', role: 'alert' });
    const v = h('input', { class: 'field', type: 'number', inputmode: 'decimal', step: '0.1', id: 'w-v', value: w ? String(kgOut(w.kg, p)) : '' }), d = h('input', { class: 'field', type: 'date', id: 'w-d', max: todayISO(), value: w?.date || todayISO() });
    const save = () => {
      const kg = kgIn(parseFloat(v.value), p);
      if (!(kg >= 25 && kg <= 350)) { err.textContent = `Enter a weight between ${kgOut(25, p)} and ${kgOut(350, p)} ${u}.`; return v.focus(); }
      if (!/^\d{4}-\d\d-\d\d$/.test(d.value) || d.value > todayISO()) { err.textContent = 'Choose today or an earlier date.'; return d.focus(); }
      store.set({ weights: [...store.get().weights.filter(x => x.date !== d.value && x.date !== w?.date), { date: d.value, kg: Math.round(kg * 100) / 100 }].sort((a, b) => a.date < b.date ? -1 : 1) }); close(); toast('Weight saved');
    };
    const close = sheet({ title: w ? 'Edit weight' : 'Add weight', body: h('form', { class: 'stack', onSubmit: e => { e.preventDefault(); save(); } }, h('label', { for: 'w-v' }, `Weight in ${u}`), v, h('label', { for: 'w-d' }, 'Date'), d, err, h('button', { class: 'btn wide' }, 'Save'),
      w && h('button', { type: 'button', class: 'btn ghost wide', onClick: () => { store.set({ weights: store.get().weights.filter(x => x.date !== w.date) }); close(); toast('Entry deleted'); } }, icon('trash'), 'Delete entry')) });
    v.focus();
  }
  // Drawn at the container's real width, so labels keep their size on phones.
  function mountChart(box, pts, goal, u) {
    const draw = () => {
      const W = Math.round(box.clientWidth); if (!W || W === box._w) return; box._w = W;
      const H = 210, L = 44, R = 14, T = 16, B = 30, vs = pts.map(p => p.v).concat(goal ?? []), lo = Math.min(...vs), hi = Math.max(...vs), raw = Math.max(hi - lo, 1) / 3, stepV = [.5, 1, 2, 5, 10, 20, 50].find(s => s >= raw) || 100;
      const y0 = Math.floor(lo / stepV) * stepV, y1 = Math.max(y0 + stepV, Math.ceil(hi / stepV) * stepV), span = Math.max(1, gap(pts[0].date, pts.at(-1).date));
      const X = p => L + 6 + gap(pts[0].date, p.date) / span * (W - L - R - 12), Y = v => T + (y1 - v) / (y1 - y0) * (H - T - B), ticks = []; for (let v = y0; v <= y1 + 1e-6; v += stepV) ticks.push(v);
      const lab = v => Math.round(v * 10) / 10, t = document.createElement('template');
      t.innerHTML = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="Weight over time, from ${pts[0].v} to ${pts.at(-1).v} ${u}">${ticks.map(v => `<line class="gl" x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}"/><text x="${L - 10}" y="${Y(v) + 4}" text-anchor="end">${lab(v)}</text>`).join('')}
${goal != null ? `<line class="goal" x1="${L}" x2="${W - R}" y1="${Y(goal)}" y2="${Y(goal)}"/><text x="${W - R}" y="${Y(goal) - 7}" text-anchor="end">Goal ${lab(goal)}</text>` : ''}
<text x="${X(pts[0])}" y="${H - 6}">${short(pts[0].date)}</text><text x="${W - R}" y="${H - 6}" text-anchor="end">${short(pts.at(-1).date)}</text>
<path class="ln" d="${pts.map((p, i) => `${i ? 'L' : 'M'}${X(p).toFixed(1)} ${Y(p.v).toFixed(1)}`).join('')}"/>${pts.length < 40 ? pts.map(p => `<circle class="pt" cx="${X(p)}" cy="${Y(p.v)}" r="4"/>`).join('') : ''}<g class="hov" visibility="hidden"><line y1="${T}" y2="${H - B}"/><circle r="6"/></g></svg>`;
      const svg = t.content.firstChild, hov = svg.querySelector('.hov'), tip = h('div', { class: 'tip', hidden: true });
      const move = e => {
        const r = svg.getBoundingClientRect(), x = e.clientX - r.left, p = pts.reduce((a, b) => Math.abs(X(b) - x) < Math.abs(X(a) - x) ? b : a);
        hov.setAttribute('visibility', 'visible'); hov.children[0].setAttribute('x1', X(p)); hov.children[0].setAttribute('x2', X(p)); hov.children[1].setAttribute('cx', X(p)); hov.children[1].setAttribute('cy', Y(p.v));
        tip.hidden = false; tip.replaceChildren(h('b', {}, `${p.v} ${u}`), ` ${short(p.date)}`); tip.style.left = `${Math.max(64, Math.min(W - 64, X(p)))}px`;
      };
      svg.addEventListener('pointermove', move); svg.addEventListener('pointerdown', move); svg.addEventListener('pointerleave', () => { hov.setAttribute('visibility', 'hidden'); tip.hidden = true; });
      box.replaceChildren(svg, tip);
    };
    charts?.observe(box); box._draw = draw;
  }
  const charts = globalThis.ResizeObserver && new ResizeObserver(es => es.forEach(e => e.target._draw?.()));

  const TESTS = [['pushups', 'Push-ups', 'reps', 'pushups'], ['squats', 'Squats', 'reps', 'squats'], ['plank', 'Plank', 's', 'plank']];
  function testCard(m) {
    const ts = m.settings.tests || [], last = ts.at(-1), first = ts[0];
    return h('section', { class: 'card tests' }, h('div', { class: 'row' }, h('h2', {}, 'Strength check'), h('button', { class: 'btn soft small', 'data-k': 'test', onClick: testSheet }, last ? 'Test again' : 'Take the test')),
      h('p', { class: 'muted small' }, last ? `Last tested ${short(last.date)}${ts.length > 1 ? `, compared with ${short(first.date)}` : ''}` : 'Three quick tests. Repeat them every two weeks or so to see real change.'),
      h('div', { class: 'test-row' }, TESTS.map(([k, l, u, q]) => { const d = ts.length > 1 ? last[k] - first[k] : 0; return h('div', {}, h('span', { class: 'small' }, l), h('strong', { class: 'big' }, last ? `${last[k]}${u === 's' ? ' s' : ''}` : '–'), h('small', { class: d > 0 ? 'gain' : 'muted' }, ts.length > 1 ? (d > 0 ? `+${d}` : d < 0 ? `${d}` : 'same') : m.profile[q] ? `Quiz: ${m.profile[q]}${u === 's' ? ' s' : ''}` : '')); })),
      ts.length > 1 && h('details', {}, h('summary', {}, 'History'), h('ul', { class: 'entries' }, [...ts].reverse().map(t => h('li', {}, h('span', {}, short(t.date)), h('b', {}, `${t.pushups} / ${t.squats} / ${t.plank} s`), h('button', { class: 'iconbtn', 'aria-label': `Delete test from ${short(t.date)}`, onClick: () => setSettings({ tests: store.get().settings.tests.filter(x => x.ts !== t.ts) }) }, icon('trash')))))));
  }
  function testSheet() {
    const last = store.get().settings.tests?.at(-1), f = {}, err = h('p', { class: 'err', role: 'alert' }); let t0 = 0, iv;
    const row = ([k, l, u], hint) => { f[k] = h('input', { class: 'field', type: 'number', inputmode: 'numeric', min: '0', max: '999', id: `t-${k}`, placeholder: last ? `Last: ${last[k]}` : '0' }); return [h('label', { for: `t-${k}` }, `${l}, ${u === 's' ? 'seconds held' : 'clean reps in a row'}`, h('small', { class: 'muted' }, hint)), k === 'plank' ? h('div', { class: 'withbtn' }, f[k], sw) : f[k]]; };
    const sw = h('button', { type: 'button', class: 'btn soft', onClick: () => { if (iv) { clearInterval(iv); iv = 0; sw.textContent = 'Time it'; } else { t0 = Date.now(); sw.textContent = 'Stop'; f.plank.value = '0'; iv = setInterval(() => { f.plank.value = String(Math.floor((Date.now() - t0) / 1000)); }, 200); } } }, 'Time it');
    const save = () => {
      const r = Object.fromEntries(TESTS.map(([k]) => [k, f[k].value === '' ? NaN : Math.round(+f[k].value)]));
      if (Object.values(r).some(v => !(v >= 0 && v <= 999))) { err.textContent = 'Fill in all three. Zero is a fine starting point.'; return; }
      setSettings({ tests: [...(store.get().settings.tests || []), { date: todayISO(), ts: Date.now(), ...r }] }); close(); toast('Test saved');
    };
    const close = sheet({ title: 'Strength check', onClose: () => clearInterval(iv), body: h('form', { class: 'stack', novalidate: true, onSubmit: e => { e.preventDefault(); save(); } }, h('p', { class: 'muted' }, 'Warm up first, rest a couple of minutes between tests, and stop when your form changes.'), row(TESTS[0], ' From the knees is fine, just stay consistent.'), row(TESTS[1]), row(TESTS[2]), err, h('button', { class: 'btn wide' }, 'Save results')) });
  }

  function calendarCard(m) {
    const now = D(m.today), mo = local.month || [now.getFullYear(), now.getMonth()], first = new Date(mo[0], mo[1], 1), n = new Date(mo[0], mo[1] + 1, 0).getDate(), active = new Map();
    m.log.forEach(e => active.set(e.date, (active.get(e.date) || 0) + (e.minutes || 0)));
    const nav = d => { const x = new Date(mo[0], mo[1] + d, 1); local.month = [x.getFullYear(), x.getMonth()]; render(); }, isNow = mo[0] === now.getFullYear() && mo[1] === now.getMonth();
    return h('section', { class: 'card cal' }, h('div', { class: 'row' }, h('h2', {}, first.toLocaleDateString(LOC, { month: 'long', year: 'numeric' })), h('div', { class: 'nav' }, h('button', { class: 'iconbtn', 'data-k': 'mprev', 'aria-label': 'Previous month', onClick: () => nav(-1) }, icon('back')), h('button', { class: 'iconbtn', 'data-k': 'mnext', 'aria-label': 'Next month', disabled: isNow, onClick: () => nav(1) }, icon('next')))),
      h('div', { class: 'cal-grid' }, WEEKDAYS.map(d => h('small', { 'aria-hidden': 'true' }, d[0])), Array.from({ length: first.getDay() }, () => h('i')),
        Array.from({ length: n }, (_, i) => { const iso = todayISO(new Date(mo[0], mo[1], i + 1)), min = active.get(iso); return h('span', { class: `${active.has(iso) ? 'on' : ''} ${iso === m.today ? 'now' : ''}`, title: active.has(iso) ? `${min} min` : null }, i + 1, active.has(iso) && h('span', { class: 'sr' }, ` active, ${min} minutes`)); })),
      m.log.length ? h('details', {}, h('summary', {}, 'Session history'), h('ul', { class: 'entries' }, [...m.log].reverse().slice(0, 40).map(e => h('li', {}, h('span', {}, short(e.date)), h('b', {}, e.title), h('span', { class: 'muted small' }, `${e.minutes} min`))))) : h('p', { class: 'muted small' }, 'Days you train fill in here.'));
  }
  function badges(m) {
    const n = m.log.length, ds = [...new Set(m.log.map(e => e.date))].sort(), week = [0, 1, 2, 3].some(w => { const x = m.work.filter(d => Math.floor(d.index / 7) === w); return x.length && x.every(d => m.byDay.has(d.index)); });
    const tests = m.settings.tests || [], half = m.work.length ? m.work.length - m.open.length : 0, count = (v, t) => [v >= t, `${Math.min(v, t)} of ${t}`];
    return [['play', 'First session', ...count(n, 1)], ['bolt', 'Five sessions', ...count(n, 5)], ['check', 'Full week', week, 'Finish every session in a plan week'], ['clock', '100 minutes', ...count(m.minutes, 100)], ['heart', 'Came back', ds.some((d, i) => i && gap(ds[i - 1], d) >= 5), 'Train again after a break'],
      ['chart', 'Checked in', tests.length >= 1, 'Take the strength check'], ['strength', 'Measurably stronger', tests.length > 1 && TESTS.some(([k]) => tests.at(-1)[k] > tests[0][k]), 'Beat your first check'], ['star', 'Four weeks', ...count(half, Math.max(1, m.work.length))]].map(([ic, name, on, how]) => ({ ic, name, on, how }));
  }
  function badgeCard(m) {
    const bs = badges(m);
    return h('section', { class: 'badges' }, h('div', { class: 'row' }, h('h2', {}, 'Badges'), h('span', { class: 'muted small' }, `${bs.filter(b => b.on).length} of ${bs.length}`)), h('ul', {}, bs.map(b => h('li', { class: b.on ? 'on' : '' }, h('i', {}, icon(b.ic)), h('b', {}, b.name), h('small', {}, b.on ? 'Earned' : b.how)))));
  }

  /* ---------- You ---------- */
  const optsOf = (id, fb) => STEPS?.find?.(s => s.id === id)?.options || fb;
  const labelOf = (id, v) => optsOf(id, []).find(o => o.value === v)?.label || cap(String(v));
  function viewMe() {
    const m = model(), p = m.profile, a = assess(p), row = (l, v, k) => h('button', { class: 'setrow', 'data-k': `s-${k}`, onClick: () => adjust(k) }, h('span', {}, l), h('b', {}, v), icon('next'));
    const days = [...(p.days || [])].sort(), list = (id, arr) => (arr || []).filter(x => x !== 'none').map(v => labelOf(id, v)).join(', ') || 'None';
    const tog = (l, sub, key) => { const on = m.settings[key] !== false; return h('button', { class: 'setrow', role: 'switch', 'data-k': `t-${key}`, 'aria-checked': String(on), onClick: () => setSettings({ [key]: !on }) }, h('span', {}, l, h('small', { class: 'muted' }, sub)), h('i', { class: 'switch' })); };
    return h('div', { class: 'view me' },
      h('section', { class: 'mehead' }, h('div', {}, h('h1', {}, p.name || 'You'), h('p', {}, `${labelOf('goal', p.goal)}. Level ${a.level}, ${String(a.levelName || '').toLowerCase()}.`), h('button', { class: 'btn small onplum', 'data-k': 'name', onClick: nameSheet }, icon('edit'), p.name ? 'Change name' : 'Add your name')),
        h('dl', {}, [['Water a day', a.waterMl && water(a.waterMl, p)], ['Protein a day', a.proteinG && `${a.proteinG} g`], ['Height', p.heightCm && (imperial(p) ? `${Math.floor(Math.round(p.heightCm / 2.54) / 12)} ft ${Math.round(p.heightCm / 2.54) % 12} in` : `${Math.round(p.heightCm)} cm`)]].filter(x => x[1]).map(([k, v]) => h('div', {}, h('dt', {}, k), h('dd', {}, v))))),
      h('section', { class: 'card group' }, h('h2', {}, 'Your plan'), row('Training days', days.map(d => WEEKDAYS[d].slice(0, 3)).join(', '), 'days'), row('Session length', `${p.minutes} min`, 'minutes'), row('Equipment', list('equipment', p.equipment), 'equipment'), row('Go easy on', list('injuries', p.injuries), 'injuries')),
      h('section', { class: 'card group' }, h('h2', {}, 'Preferences'), h('div', { class: 'setrow plain' }, h('span', {}, 'Units'), h('div', { class: 'seg' }, [['metric', 'kg, cm'], ['imperial', 'lb, ft']].map(([v, l]) => h('button', { 'data-k': `u-${v}`, 'aria-pressed': String((p.units || 'metric') === v), onClick: () => store.set({ profile: { ...store.get().profile, units: v } }) }, l)))), tog('Sound', 'Countdown beeps in workouts', 'sound'), tog('Voice', 'Spoken cues, where your browser supports them', 'voice')),
      h('section', { class: 'card group' }, h('h2', {}, 'Your data'), h('p', { class: 'muted small' }, 'Kept in this browser, and in your own private storage when you use Kalos on claude.ai.'), [['Retake the quiz', 'edit', retake], ['Export a backup', 'next', exportSheet], ['Import a backup', 'plus', importSheet], ['Reset everything', 'trash', resetSheet]].map(([l, ic, fn]) => h('button', { class: 'setrow', 'data-k': l, onClick: fn }, h('span', {}, l), icon(ic)))),
      a.tips?.length ? h('section', { class: 'card metips' }, h('h2', {}, 'Food and daily rhythm'), h('ul', {}, a.tips.map(([i, t, d]) => h('li', {}, h('span', {}, icon(i)), h('div', {}, h('h3', {}, t), h('p', {}, d)))))) : null,
      h('section', { class: 'health' }, icon('heart'), h('div', {}, h('h3', {}, 'Listen to your body'), (a.notes || []).map(n => h('p', {}, n)), h('p', {}, 'Kalos offers general fitness guidance, not medical advice. Stop if you feel sharp pain, dizziness or chest discomfort. Check with a doctor or physiotherapist first if you are pregnant, recently gave birth, or have a health condition or injury.'))));
  }
  function nameSheet() {
    const v = h('input', { class: 'field', id: 'nm', maxlength: '40', autocomplete: 'given-name', value: store.get().profile.name || '' });
    const close = sheet({ title: 'Your name', body: h('form', { class: 'stack', onSubmit: e => { e.preventDefault(); store.set({ profile: { ...store.get().profile, name: v.value.trim() } }); close(); } }, h('label', { for: 'nm' }, 'What should Kalos call you?'), v, h('button', { class: 'btn wide' }, 'Save')) }); v.focus();
  }
  function adjust(focusOn) {
    const p = store.get().profile, d = { days: [...(p.days || [])], minutes: p.minutes, equipment: [...(p.equipment || ['none'])], injuries: [...(p.injuries || ['none'])] }, body = h('div', { class: 'stack adjust' }), err = h('p', { class: 'err', role: 'alert' });
    const groups = [['days', 'Training days', [1, 2, 3, 4, 5, 6, 0].map(v => ({ value: v, label: WEEKDAYS[v].slice(0, 3) }))], ['minutes', 'Session length', [10, 20, 30, 45].map(v => ({ value: v, label: `${v} min` }))],
      ['equipment', 'Equipment', optsOf('equipment', [['none', 'Nothing'], ['chair', 'Chair'], ['bar', 'Pull-up bar'], ['bands', 'Bands']].map(([value, label]) => ({ value, label })))], ['injuries', 'Go easy on', optsOf('injuries', [['knees', 'Knees'], ['back', 'Back'], ['wrists', 'Wrists'], ['shoulders', 'Shoulders'], ['none', 'None']].map(([value, label]) => ({ value, label })))]];
    const paint = () => body.replaceChildren(...groups.map(([k, l, os]) => h('fieldset', { id: `adj-${k}` }, h('legend', {}, l), h('div', { class: 'aopts' }, os.map(o => { const on = k === 'minutes' ? d[k] === o.value : d[k].includes(o.value); return h('button', { type: 'button', class: 'fchip', 'data-k': `${k}${o.value}`, 'aria-pressed': String(on), onClick: () => {
      if (k === 'minutes') d[k] = o.value; else if (o.value === 'none') d[k] = ['none']; else { d[k] = on ? d[k].filter(x => x !== o.value) : [...d[k].filter(x => x !== 'none'), o.value]; if (!d[k].length && k !== 'days') d[k] = ['none']; }
      paint(); body.querySelector(`[data-k="${k}${o.value}"]`)?.focus();
    } }, o.label); })))), err, h('p', { class: 'muted small' }, 'Finished sessions and your log stay as they are.'), h('button', { class: 'btn wide', onClick: save }, 'Update my plan'));
    const save = () => { if (!d.days.length) { err.textContent = 'Pick at least one training day.'; return; } d.days.sort(); rebuild({ ...store.get().profile, ...d }); close(); toast('Plan updated'); };
    paint(); const close = sheet({ title: 'Adjust my plan', body }); body.querySelector(`#adj-${focusOn}`)?.scrollIntoView({ block: 'nearest' });
  }
  // Swap in freshly built days for everything not finished; never invent missed sessions in the past.
  function rebuild(profile) {
    const m = model(), fresh = buildPlan(profile, m.plan.start);
    const days = fresh.days.map((n, i) => { const o = m.plan.days[i]; return !o ? n : m.byDay.has(i) || (n.date < m.today && o.type !== 'workout') ? o : n; });
    store.set({ profile, plan: { ...fresh, days }, settings: { ...m.settings, session: null } });
  }
  function retake() { sheet({ title: 'Retake the quiz?', body: h('p', { class: 'muted' }, 'Finishing it builds a fresh 28-day plan from today. Your log, weights and badges stay. Until then your current plan is untouched.'), actions: [{ label: 'Retake the quiz', onClick: () => { retakenFrom = store.get().plan; onRetake(); } }, { label: 'Keep my plan', kind: 'soft' }] }); }
  function exportSheet() {
    const { profile, plan, log, weights, settings } = store.get(), ta = h('textarea', { class: 'field code', readonly: true, rows: '7', 'aria-label': 'Backup text' }), msg = h('p', { class: 'small muted', role: 'status' }, 'Copy this text and keep it somewhere safe. It holds your answers, plan and log.');
    ta.value = JSON.stringify({ app: 'kalos', v: 1, profile, plan, log, weights, settings });
    const copy = async () => { try { await navigator.clipboard.writeText(ta.value); msg.textContent = 'Copied.'; } catch { ta.focus(); ta.select(); let ok = false; try { ok = document.execCommand('copy'); } catch {} msg.textContent = ok ? 'Copied.' : 'The text is selected. Use your copy shortcut.'; } };
    sheet({ title: 'Export a backup', body: h('div', { class: 'stack' }, msg, ta, h('button', { class: 'btn wide', onClick: copy }, 'Copy backup text')) });
  }
  function importSheet() {
    const ta = h('textarea', { class: 'field code', rows: '7', id: 'imp', spellcheck: 'false' }), err = h('p', { class: 'err', role: 'alert' }), iso = x => /^\d{4}-\d\d-\d\d$/.test(x);
    const load = () => {
      let x; try { x = JSON.parse(ta.value); } catch { err.textContent = 'That text is not a complete Kalos backup. Copy all of it and try again.'; return; }
      const num = v => Number.isFinite(v);
      const good = x?.profile && typeof x.profile === 'object' && Array.isArray(x.plan?.days) && x.plan.days.length === 28 && iso(x.plan.start) && x.plan.days.every((d, i) => d && d.index === i && iso(d.date) && (d.blocks || []).every(b => Array.isArray(b.items) && b.items.every(it => EXERCISES[it.ex])));
      if (!good) { err.textContent = 'This backup does not hold a Kalos plan that can be read.'; return; }
      try { assess(x.profile); x.plan.days.forEach(d => d.blocks?.length && flatten(d)); } catch { err.textContent = 'This backup is damaged and cannot be read.'; return; }
      store.set({ profile: x.profile, plan: x.plan, log: (Array.isArray(x.log) ? x.log : []).filter(e => e && iso(e.date) && num(e.minutes)), weights: (Array.isArray(x.weights) ? x.weights : []).filter(w => w && iso(w.date) && num(w.kg)), settings: x.settings && typeof x.settings === 'object' ? x.settings : {} }); close(); toast('Backup restored');
    };
    const close = sheet({ title: 'Import a backup', body: h('div', { class: 'stack' }, h('label', { for: 'imp' }, 'Paste your backup text. It replaces what is here now.'), ta, err, h('button', { class: 'btn wide', onClick: load }, 'Restore this backup')) });
  }
  function resetSheet() { sheet({ title: 'Reset everything?', body: h('p', { class: 'muted' }, 'This deletes your answers, plan, log, weights and badges. It cannot be undone. Export a backup first if you might want them.'), actions: [{ label: 'Keep my data' }, { label: 'Delete everything', kind: 'ghost danger', onClick: () => { playing = true; store.reset(); retakenFrom = null; onRetake(); } }] }); }

  /* ---------- shell ---------- */
  const cap = s => { s = Array.isArray(s) ? s.join(', ') : String(s ?? ''); return s ? s[0].toUpperCase() + s.slice(1) : s; };
  const VIEWS = { today: viewToday, plan: viewPlan, moves: viewMoves, progress: viewProgress, me: viewMe };
  const main = h('main', { class: 'main', id: 'main', tabindex: '-1' });
  const nav = h('nav', { class: 'tabs', 'aria-label': 'Main' }, h('p', { class: 'brand' }, 'Kalos'), TABS.map(([id, l, ic]) => h('a', { href: `#${id}`, 'data-tab': id, onClick: e => { e.preventDefault(); go(id); } }, icon(ic), h('span', {}, l))));
  root.append(h('div', { class: 'shell' }, nav, main));

  function render(fresh = false) {
    if (playing || !store.get().plan) return;
    nav.querySelectorAll('a').forEach(a => a.dataset.tab === tab ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
    const act = document.activeElement, k = main.contains(act) ? act.dataset.k : null, sel = k && act.tagName === 'INPUT' ? act.selectionStart : null, y = scrollY;
    const opened = [...main.querySelectorAll('details')].map(d => d.open), chips = main.querySelector('.fchips')?.scrollLeft;
    let v; try { v = VIEWS[tab](); } catch (e) { console.error(e); v = h('div', { class: 'view' }, h('div', { class: 'empty' }, h('h1', {}, 'This screen could not load'), h('p', { class: 'muted' }, 'Your data is safe. You can rebuild the plan from your answers.'), h('button', { class: 'btn', onClick: nextPlan }, 'Rebuild my plan'))); }
    if (!fresh) { // reuse loaded artwork so nothing flickers or restarts
      const old = new Map([...main.querySelectorAll('img')].map(i => [i.getAttribute('src') + i.parentNode.className, i]));
      v.querySelectorAll('img').forEach(i => { const key = i.getAttribute('src') + i.parentNode.className, o = old.get(key); if (o) { old.delete(key); i.replaceWith(o); } });
      v.querySelectorAll('details').forEach((d, i) => { d.open = !!opened[i]; });
    } else v.classList.add('enter');
    charts?.disconnect(); main.replaceChildren(v);
    v.querySelectorAll('.chart').forEach(c => { c._draw?.(); charts?.observe(c); });
    if (fresh) scrollTo(0, 0); else { scrollTo(0, y); if (chips) main.querySelector('.fchips').scrollLeft = chips; }
    if (k) { const n = main.querySelector(`[data-k="${CSS.escape(k)}"]`); n?.focus({ preventScroll: true }); if (sel != null) try { n.setSelectionRange(sel, sel); } catch {} }
  }
  function go(id) { if (location.hash !== `#${id}`) { try { history.pushState(null, '', `#${id}`); } catch { location.hash = id; } } if (tab === id) return scrollTo({ top: 0, behavior: 'smooth' }); tab = id; render(true); }
  const onHash = () => { const t = tabOf(); if (t !== tab) { tab = t; render(true); } };
  // A new day may start while the page is open.
  let day0 = todayISO(); const onVis = () => { if (!document.hidden && todayISO() !== day0) { day0 = todayISO(); render(); } };
  addEventListener('hashchange', onHash); addEventListener('popstate', onHash); document.addEventListener('visibilitychange', onVis);
  const off = store.on(() => render());
  render(true);
  return () => { off(); stop?.(); charts?.disconnect(); removeEventListener('hashchange', onHash); removeEventListener('popstate', onHash); document.removeEventListener('visibilitychange', onVis); };
}
