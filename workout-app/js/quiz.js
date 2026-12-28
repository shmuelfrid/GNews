// Quiz: welcome -> questions -> plan building -> results. Renders any STEPS from quizdata.js.
import { h, icon, ICONS, exImg, reduced } from './ui.js';
import { store, todayISO } from './store.js';
import { SECTIONS, STEPS } from './quizdata.js';
import { EXERCISES } from './exercises.js';
import { assess, projectWeight, buildPlan, skillPath } from './plan.js';

const KEY = 'kalos.quiz';
const ART = 'img/art/';
const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
const WEEK = [1, 2, 3, 4, 5, 6, 0]; // Monday first
const KG = 0.45359237, IN = 2.54;
const VALUE_KEY = { height: 'heightCm', weight: 'weightKg', target: 'targetKg' };
const keyOf = s => VALUE_KEY[s.id] || s.id;
const OPT_ART = { goal: 'goal-', bodyNow: 'body-', bodyGoal: 'phys-' };
const EX_ART = { pushups: 'push-up', pullups: 'pull-up', squats: 'squat', plank: 'plank' };
// Artwork for the plum question panel on wide screens.
const SIDE = {
  age: 'info-strength', goal: 'hero', goals2: 'celebrate', bodyNow: 'info-calm', bodyGoal: 'goal-strength', experience: 'goal-tone',
  energy: 'info-calm', sleep: 'info-calm', stress: 'info-calm', water: 'goal-mobility', injuries: 'goal-mobility', pelvic: 'info-calm', cycle: 'info-calm', cycleStart: 'info-calm',
  skill: 'goal-skills', equipment: 'hero', days: 'info-strength', minutes: 'goal-lose', activity: 'goal-lose', name: 'celebrate', motivation: 'celebrate', event: 'celebrate', eventDate: 'celebrate',
};
const AGES = { under18: 16, '18-29': 25, '30-39': 35, '40-49': 45, '50+': 55 };
const ROTATE = ['info-strength', 'goal-mobility', 'goal-tone', 'info-calm', 'goal-strength', 'goal-lose', 'goal-skills', 'celebrate'];

const clone = o => JSON.parse(JSON.stringify(o ?? {}));
const list = a => a.length < 2 ? a.join('') : `${a.slice(0, -1).join(', ')} and ${a.at(-1)}`;
const cap = s => s ? s[0].toUpperCase() + s.slice(1) : s;
const attempt = (fn, fallback = null) => { try { return fn(); } catch (e) { console.warn('Kalos quiz:', e); return fallback; } };
const num = n => Math.round(n * 10) / 10;

// Decorative image that disappears, with its holder flagged, when the file is missing.
function art(src, cls = '', holder) {
  const img = h('img', { src, class: `q-art ${cls}`, alt: '', draggable: 'false', decoding: 'async' });
  img.addEventListener('error', () => { (holder || img.parentElement)?.classList.add('noart'); img.remove(); });
  return img;
}

export function renderQuiz(root, { profile, onDone }) {
  const retake = !!profile;
  let p = clone(profile), stage = 'welcome', id = STEPS[0].id, moved = false, dead = false;
  let timer, tickers = [], ctl = {}; // ctl: keyboard hooks of the current screen
  const imperialHome = /^en-(US|LR)$|^my/i.test(navigator.language || '');
  p.units ||= imperialHome ? 'imperial' : 'metric';

  const state = () => ({ p, stage, id, retake });
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(state())); } catch {} };
  const restore = d => {
    if (!d?.p || !!d.retake !== retake) return false;
    p = { ...p, ...d.p }; id = STEPS.some(s => s.id === d.id) ? d.id : STEPS[0].id;
    stage = d.stage === 'build' ? 'summary' : ['welcome', 'steps', 'summary'].includes(d.stage) ? d.stage : 'welcome';
    return true;
  };
  let had = attempt(() => restore(JSON.parse(localStorage.getItem(KEY) || 'null')), false);
  const hot = globalThis.claude?.hot;
  attempt(() => {
    hot?.snapshot?.(() => ({ quiz: dead ? null : state() }));
    if (had) return;
    if (hot?.ready) hot.ready(d => { if (!dead && !moved && restore(d?.quiz)) render(); });
    else had = restore(hot?.data?.quiz);
  });

  const live = h('p', { class: 'sr', 'aria-live': 'polite' });
  const view = h('main', { class: 'qz' });
  root.append(live, view);

  const questions = () => STEPS.filter(s => s.kind !== 'summary' && (!s.showIf || attempt(() => s.showIf(p), true)));
  // Ids can repeat with mutually exclusive showIf, so prefer the visible one.
  const step = () => questions().find(s => s.id === id) || STEPS.find(s => s.id === id);

  function go(dir) {
    clearTimeout(timer); moved = true;
    const all = STEPS.filter(s => s.kind !== 'summary'), at = all.indexOf(step()), ok = new Set(questions());
    for (let i = at + dir; i >= 0 && i < all.length; i += dir) if (ok.has(all[i])) { id = all[i].id; return show('steps', dir); }
    show(dir > 0 ? 'build' : 'welcome', dir);
  }
  function show(name, dir = 1) { stage = name; save(); render(dir); }
  function back() {
    if (stage === 'steps') go(-1);
    else if (stage === 'summary') { id = questions().at(-1).id; show('steps', -1); }
  }

  function render(dir = 1) {
    clearTimeout(timer); tickers.forEach(clearTimeout); tickers = []; ctl = {};
    view.className = `qz qz-${stage} ${dir < 0 ? 'rev' : ''}`;
    view.replaceChildren();
    ({ welcome, steps: question, build: building, summary: results })[stage]();
    scrollTo(0, 0);
    if (moved) view.querySelector('[data-head]')?.focus({ preventScroll: true });
  }
  // Hyphenated words such as push-ups stay on one line in headings.
  const head = (tag, text) => h(tag, { tabindex: '-1', 'data-head': '' }, String(text).split(/(\S+-\S+)/).map((t, i) => i % 2 ? h('span', { class: 'nb' }, t) : t));

  // ---------- Welcome
  function welcome() {
    const begin = () => { moved = true; if (!step() || step().kind === 'summary') id = STEPS[0].id; show('steps'); };
    ctl.enter = begin;
    const started = had && id !== STEPS[0].id;
    view.append(h('section', { class: 'w' },
      h('div', { class: 'w-pic', 'aria-hidden': 'true' }, h('i', { class: 'w-sun' }), art(ART + 'hero.webp', 'w-hero')),
      h('div', { class: 'w-copy' },
        head('h1', 'Kalos'),
        h('p', { class: 'w-promise' }, 'Get strong with your own bodyweight, on a plan built around you.'),
        h('button', { class: 'btn w-go', onClick: begin }, retake ? 'Rebuild my plan' : started ? 'Pick up where I left off' : 'Build my plan', icon('next')),
        h('p', { class: 'w-note' }, 'Free, with everything included. Takes about 5 minutes.'),
        retake && store.get().plan ? h('button', { class: 'q-link', onClick: () => { try { localStorage.removeItem(KEY); } catch {} location.reload(); } }, 'Keep my current plan') : null)));
  }

  // ---------- Questions
  function progress(s) {
    const qs = questions(), at = qs.indexOf(s);
    const secs = SECTIONS.map(x => ({ ...x, steps: qs.filter(q => q.section === x.id) })).filter(x => x.steps.length);
    const cur = secs.find(x => x.steps.includes(s)) || secs[0];
    live.textContent = `${cur?.title || ''}, step ${at + 1} of ${qs.length}`;
    return h('div', { class: 'q-top' },
      h('button', { class: 'iconbtn q-back', 'aria-label': 'Back', onClick: back }, icon('back')),
      h('div', { class: 'q-prog', role: 'progressbar', 'aria-label': 'Quiz progress', 'aria-valuemin': '0', 'aria-valuemax': String(qs.length), 'aria-valuenow': String(at + 1), 'aria-valuetext': `${cur?.title}, step ${at + 1} of ${qs.length}` },
        h('div', { class: 'q-segs' }, secs.map(x => {
          const first = qs.indexOf(x.steps[0]), done = Math.max(0, Math.min(x.steps.length, at - first + 1));
          return h('i', { style: { 'flex-grow': String(x.steps.length) } }, h('b', { style: { width: `${done / x.steps.length * 100}%` } }));
        })),
        h('div', { class: 'q-where' }, h('span', {}, cur?.title || ''), h('span', {}, `${at + 1} of ${qs.length}`))));
  }

  function question() {
    const s = step(), info = s.kind === 'info', key = keyOf(s);
    if (info) return interstitial(s);
    const err = h('p', { class: 'q-err', role: 'alert' });
    const next = h('button', { class: 'btn q-next' }, 'Continue');
    const skip = s.optional ? h('button', { class: 'q-link', onClick: () => { delete p[key]; go(1); } }, 'Skip this one') : null;
    const valid = v => {
      const m = v == null || v === '' || (Array.isArray(v) && !v.length)
        ? (s.optional ? null : 'Choose an answer to continue')
        : attempt(() => s.validate?.(v, p)) || null;
      err.textContent = m || ''; return !m;
    };
    // widget: {el, value(): current answer, auto: advances itself, ready(): called once attached}
    const w = (WIDGETS[s.kind] || WIDGETS.single)(s, key);
    const submit = () => {
      const bad = w.check?.(); if (bad) { err.textContent = bad; return; }
      const v = w.value(); if (!valid(v)) return;
      if (v == null || v === '' || (Array.isArray(v) && !v.length && s.optional)) delete p[key]; else p[key] = v;
      go(1);
    };
    next.addEventListener('click', submit); ctl.enter = submit;
    const sync = () => {
      err.textContent = '';
      const v = w.value(), empty = v == null || v === '' || (Array.isArray(v) && !v.length);
      next.disabled = empty && !s.optional; next.hidden = !!w.auto && empty;
    };
    w.sync = sync; w.advance = () => { clearTimeout(timer); timer = setTimeout(submit, 340); };
    const side = EX_ART[s.id] ? exImg(EX_ART[s.id], { still: true }) : ART + (SIDE[s.id] || ROTATE[STEPS.indexOf(s) % ROTATE.length]) + '.webp';
    const pic = h('div', { class: `q-side ${EX_ART[s.id] ? 'is-ex' : s.kind === 'text' || s.kind === 'date' || (s.kind === 'single' && !OPT_ART[s.id] && s.options.length < 6) ? 'few' : ''}`, 'aria-hidden': 'true' }, h('i'));
    pic.append(art(side, '', pic));
    view.append(
      h('section', { class: 'q-ask' }, progress(s),
        h('div', { class: 'q-words q-in' }, head('h1', s.title), s.sub ? h('p', { class: 'q-sub' }, s.sub) : null),
        pic),
      h('section', { class: `q-answer k-${s.kind}` },
        h('div', { class: 'q-body q-in' }, w.el,
          s.why ? h('p', { class: 'q-why' }, icon('info'), h('span', {}, s.why)) : null),
        h('div', { class: 'q-foot' }, err, next, skip)));
    sync(); w.ready?.();
  }

  function interstitial(s) {
    const b = attempt(() => s.body?.(p)) || { title: s.title, text: s.sub };
    const n = STEPS.filter(x => x.kind === 'info').indexOf(s);
    const tone = n % 2 ? 'apricot' : 'lilac';
    const pics = ['goal-' + (p.goal || 'tone'), 'info-strength', 'info-calm', 'goal-mobility', 'goal-strength'];
    const pic = h('div', { class: 'i-pic', 'aria-hidden': 'true' }, h('i'));
    pic.append(art(ART + pics[n % pics.length] + '.webp', 'q-pop', pic));
    ctl.enter = () => go(1);
    view.append(h('section', { class: `i i-${tone}` }, h('div', { class: 'i-top' }, progress(s)), pic,
      h('div', { class: 'i-copy q-in' }, head('h1', b.title || s.title || ''), b.text ? h('p', { class: 'i-text' }, b.text) : null,
        b.points?.length ? h('ul', { class: 'i-points' }, b.points.map(x => h('li', {}, h('span', { class: 'i-tick' }, icon('check')), h('span', {}, typeof x === 'string' ? x : x.text || x.label || '')))) : null,
        h('button', { class: 'btn q-next', onClick: () => go(1) }, 'Continue'))));
  }

  // ---------- Answer widgets
  // Buttons that pick one or several values. paint() refreshes the pressed state.
  function choices(s, key, { multi, cls, face, onPaint }) {
    const known = v => (s.options || []).some(o => o.value === v);
    let val = multi ? (Array.isArray(p[key]) ? p[key] : []).filter(known) : known(p[key]) ? p[key] : undefined;
    const w = { value: () => val, auto: !multi };
    const has = v => multi ? val.includes(v) : val === v;
    const btns = (s.options || []).map(o => h('button', { class: 'opt', 'aria-pressed': 'false', onClick: () => w.pick(o.value) }, face(o)));
    const paint = () => { btns.forEach((b, i) => b.setAttribute('aria-pressed', String(has(s.options[i].value)))); onPaint?.(val); };
    w.pick = v => {
      if (!multi) val = v;
      else {
        const solo = s.exclusive;
        val = has(v) ? val.filter(x => x !== v) : v === solo ? [v] : [...val.filter(x => x !== solo), v];
      }
      p[key] = val; save(); paint(); w.sync?.(); if (!multi) w.advance();
    };
    w.el = h('div', { class: `opts ${cls}`, role: 'group', 'aria-label': s.title }, btns);
    ctl.keys = i => btns[i]?.click(); ctl.btns = btns;
    paint(); return w;
  }
  const mark = () => h('span', { class: 'opt-mark' }, icon('check'));
  const words = o => h('span', { class: 'opt-t' }, h('b', {}, o.label), o.hint ? h('small', {}, o.hint) : null);
  const row = multi => o => [o.img ? h('span', { class: 'opt-i opt-p' }, h('img', { src: `img/${o.img}`, alt: '', onError: e => e.target.remove() })) : o.icon && ICONS[o.icon] ? h('span', { class: 'opt-i' }, icon(o.icon)) : null, words(o), multi ? h('span', { class: 'opt-box' }, icon('check')) : mark()];
  function figureFace(s) {
    return o => {
      const f = h('span', { class: 'fig-p' });
      f.append(art(`${ART}${OPT_ART[s.id] || 'body-'}${o.value}.webp`, '', f));
      return [f, h('span', { class: 'fig-t' }, words(o), mark())];
    };
  }

  const WIDGETS = {
    single(s, key) {
      return choices(s, key, OPT_ART[s.id] ? { cls: `figs n${s.options.length}`, face: figureFace(s) } : { cls: `rows ${s.options.length > 6 ? 'many' : ''}`, face: row(false) });
    },
    multi(s, key) { return choices(s, key, { multi: true, cls: `rows ${s.options.length > 6 ? 'many' : ''}`, face: row(true) }); },
    body(s, key) { return choices(s, key, { cls: `figs n${s.options.length}`, face: figureFace(s) }); },

    focus(s, key) {
      // Percent positions on the stage: label side and height, then the point on the figure.
      const SPOTS = { arms: ['l', 25, 23.5, 32], core: ['l', 43, 34, 40], legs: ['l', 65, 29.5, 64], back: ['r', 27, 66, 28], glutes: ['r', 48, 69, 49] };
      const svgNS = 'http://www.w3.org/2000/svg', parts = {};
      const svg = document.createElementNS(svgNS, 'svg');
      svg.setAttribute('viewBox', '0 0 100 100'); svg.setAttribute('preserveAspectRatio', 'none'); svg.setAttribute('aria-hidden', 'true');
      const map = h('div', { class: 'map' }, h('i', { class: 'map-bg' }));
      for (const [f, c] of [['front', 'f'], ['back', 'b']]) { const d = h('span', { class: `map-${c}` }); d.append(art(`${ART}body-${f}.webp`, '', d)); map.append(d); }
      map.append(svg);
      const w = choices(s, key, {
        multi: true, cls: 'pills', face: o => [h('span', { class: 'opt-t' }, h('b', {}, o.label)), h('span', { class: 'opt-box' }, icon('check'))],
        onPaint: v => { for (const k in parts) { const on = v.includes(k) || v.includes('full'); parts[k].forEach(e => e.classList.toggle('on', on)); parts[k][0].setAttribute('aria-pressed', String(on)); } },
      });
      for (const [k, [side, y, x2, y2]] of Object.entries(SPOTS)) {
        const o = s.options.find(q => q.value === k); if (!o) continue;
        const pick = () => w.pick(k), line = document.createElementNS(svgNS, 'line');
        for (const [a, v] of Object.entries({ x1: side === 'l' ? 8 : 92, y1: y, x2, y2, 'vector-effect': 'non-scaling-stroke' })) line.setAttribute(a, v);
        svg.append(line);
        const short = o.label.split(/ and |,/)[0];
        const b = h('button', { class: `map-l ${side}`, style: { top: y + '%' }, 'aria-pressed': 'false', 'aria-label': `${o.label} on the body map`, onClick: pick }, short);
        const dot = h('span', { class: 'map-d', style: { left: x2 + '%', top: y2 + '%' }, onClick: pick });
        map.append(dot, b); parts[k] = [b, dot, line];
      }
      const val = w.value(); for (const k in parts) if (val.includes(k) || val.includes('full')) { parts[k].forEach(e => e.classList.add('on')); parts[k][0].setAttribute('aria-pressed', 'true'); }
      w.el = h('div', { class: 'focus' }, map, w.el);
      return w;
    },

    number(s, key) { return ruler(s, key); },
    measure(s, key) { return ruler(s, key); },

    days(s, key) {
      const PATTERNS = { 2: [1, 4], 3: [1, 3, 5], 4: [1, 2, 4, 6], 5: [1, 2, 3, 5, 6] };
      let val = [...(p[key]?.length ? p[key] : PATTERNS[3])];
      const w = { value: () => [...val].sort() }, same = a => a.length === val.length && a.every(d => val.includes(d));
      const note = h('p', { class: 'days-note', 'aria-live': 'polite' });
      const btns = WEEK.map(d => h('button', { class: 'q-day', 'aria-label': DAYS[d], 'aria-pressed': 'false', onClick: () => { val = val.includes(d) ? val.filter(x => x !== d) : [...val, d]; paint(); } }, h('b', {}, DAYS[d].slice(0, 3)), h('i', {}, icon('check'))));
      const pats = Object.entries(PATTERNS).map(([n, a]) => h('button', { class: 'pat', 'aria-pressed': 'false', onClick: () => { val = [...a]; paint(); } },
        h('b', {}, `${n} days`), h('span', { class: 'pat-d', 'aria-hidden': 'true' }, WEEK.map(d => h('i', { class: a.includes(d) ? 'on' : '' }))), h('small', {}, n === '3' ? 'Recommended' : { 2: 'Gentle start', 4: 'Steady', 5: 'Ambitious' }[n])));
      function paint() {
        btns.forEach((b, i) => b.setAttribute('aria-pressed', String(val.includes(WEEK[i]))));
        pats.forEach((b, i) => b.setAttribute('aria-pressed', String(same(Object.values(PATTERNS)[i]))));
        note.textContent = !val.length ? 'Pick at least one day.' : `${val.length} training ${val.length === 1 ? 'day' : 'days'} a week, ${7 - val.length} for rest and recovery.`;
        w.sync?.();
      }
      ctl.keys = i => btns[i]?.click(); ctl.btns = btns;
      w.el = h('div', { class: 'q-days' }, h('div', { class: 'days-row' }, btns), note, h('h2', { class: 'days-h' }, 'Or start from a pattern'), h('div', { class: 'pats' }, pats));
      paint(); return w;
    },

    date(s, key) {
      const inp = h('input', { class: 'field q-field', id: 'q-date', type: 'date', 'aria-label': s.title, min: s.min || null, max: s.max || null, value: p[key] || '' });
      const w = { el: h('div', { class: 'one' }, inp), value: () => inp.value };
      inp.addEventListener('input', () => { p[key] = inp.value; save(); w.sync?.(); });
      return w;
    },

    text(s, key) {
      const inp = h('input', { class: 'field q-field', id: 'q-text', type: 'text', autocomplete: s.id === 'name' ? 'given-name' : 'off', maxlength: '40', 'aria-label': s.title, placeholder: s.id === 'name' ? 'Your first name' : '', value: p[key] || '' });
      const w = { el: h('div', { class: 'one' }, inp), value: () => inp.value.trim() };
      inp.addEventListener('input', () => { p[key] = inp.value; save(); w.sync?.(); });
      return w;
    },

    scale(s, key) {
      const lo = Number(s.min ?? 1), opts = s.options?.length ? s.options : Array.from({ length: Number(s.max ?? 5) - lo + 1 }, (_, i) => ({ value: lo + i, label: String(lo + i) }));
      const n = opts.length, ends = h('div', { class: 'scale-e' }, h('span', {}, opts[0].label), h('span', {}, opts[n - 1].label));
      const said = h('p', { class: 'scale-v', 'aria-live': 'polite' });
      const w = choices({ ...s, options: opts }, key, {
        cls: 'scale', face: o => { const i = opts.indexOf(o); return [h('i', { style: { height: `${36 + i / Math.max(1, n - 1) * 64}%` } }), h('span', { class: 'sr' }, o.label), h('b', { 'aria-hidden': 'true' }, String(i + 1))]; },
        onPaint: v => { const i = opts.findIndex(o => o.value === v); said.textContent = i < 0 ? 'Tap where you are today' : [opts[i].label, opts[i].hint].filter(Boolean).join('. '); },
      });
      w.el = h('div', { class: 'scale-w' }, said, w.el, ends);
      return w;
    },
  };

  // Horizontal ruler plus direct entry. The stored value is always metric.
  function ruler(s, key) {
    const type = { height: 'height', weight: 'weight', target: 'weight' }[s.id] || 'plain';
    const [dLo, dHi, dVal] = { height: [130, 210, 165], weight: [35, 200, 65], plain: [16, 90, 30] }[type];
    const lo = Number(s.min ?? dLo), hi = Number(s.max ?? dHi);
    let val = Number(p[key] ?? (s.id === 'target' && p.weightKg ? Math.max(18.5 * ((p.heightCm || 0) / 100) ** 2 + .1, p.weightKg * .95) : null) ?? (s.id === 'age' ? AGES[p.ageRange] : null) ?? dVal), typed = null; // typed: message while the entry is unusable
    val = Math.min(hi, Math.max(lo, val));
    const PX = 11;
    const box = h('div', { class: 'num-v' }), track = h('div', { class: 'rul-t' });
    const scr = h('div', { class: 'rul-s', tabindex: '0', role: 'slider', 'aria-label': s.title });
    const note = h('p', { class: 'num-n', 'aria-live': 'polite' });
    scr.append(track);
    const w = { value: () => num(val), check: () => typed };
    let u, base, count, at, inputs = [];
    const units = () => {
      const imp = p.units === 'imperial';
      if (type === 'height') return imp ? { step: 1, major: 6, to: v => v / IN, from: v => v * IN, tick: v => `${Math.floor(v / 12)}′${v % 12 || ''}${v % 12 ? '″' : ''}`, name: 'inches' } : { step: 1, major: 10, to: v => v, from: v => v, tick: String, name: 'cm' };
      if (type === 'weight') return imp ? { step: 1, major: 10, to: v => v / KG, from: v => v * KG, tick: String, name: 'lb' } : { step: .5, major: 10, to: v => v, from: v => v, tick: String, name: 'kg' };
      return { step: 1, major: 5, to: v => v, from: v => v, tick: String, name: s.unit || (s.id === 'age' ? 'years' : '') };
    };
    const text = () => type === 'height' && p.units === 'imperial' ? (t => `${Math.floor(t / 12)} ft ${t % 12} in`)(Math.round(u.to(val))) : `${type === 'weight' && p.units !== 'imperial' ? num(u.to(val)) : Math.round(u.to(val))} ${u.name}`;
    const range = () => type === 'height' && p.units === 'imperial' ? `Enter a height between ${u.tick(Math.ceil(lo / IN))} and ${u.tick(Math.floor(hi / IN))}` : `Enter a number between ${Math.ceil(u.to(lo))} and ${Math.floor(u.to(hi))}`;
    const place = () => { at = Math.max(0, Math.min(count, Math.round((u.to(val) - base) / u.step))); scr.scrollLeft = at * PX; };
    function commit(from) {
      p[key] = num(val); save();
      if (from !== 'type') fill();
      if (from !== 'scroll') place();
      scr.setAttribute('aria-valuenow', String(num(u.to(val)))); scr.setAttribute('aria-valuetext', text());
      if (s.id === 'target' && p.weightKg) {
        const d = p.weightKg - val, a = p.units === 'imperial' ? `${Math.round(Math.abs(d) / KG)} lb` : `${num(Math.abs(d))} kg`;
        note.textContent = Math.abs(d) < .4 ? 'The same as today' : `${a} ${d > 0 ? 'below' : 'above'} today`;
      }
      w.sync?.();
    }
    const field = (label, suffix) => { const i = h('input', { type: 'text', inputmode: 'decimal', autocomplete: 'off', maxlength: '5', 'aria-label': label, onFocus: e => e.target.select(), onInput: read }); inputs.push(i); return h('label', {}, i, h('span', {}, suffix)); };
    const fit = () => inputs.forEach(i => i.style.setProperty('width', `${Math.max(1, i.value.length) + .25}ch`));
    function fill() {
      typed = null;
      if (inputs.length === 2) { const t = Math.round(val / IN); inputs[0].value = Math.floor(t / 12); inputs[1].value = t % 12; }
      else inputs[0].value = type === 'weight' && p.units !== 'imperial' ? num(u.to(val)) : Math.round(u.to(val));
      fit();
    }
    function read() {
      const n = inputs.map(i => i.value.trim() === '' ? NaN : Number(i.value.replace(',', '.'))); fit();
      const v = u.from(inputs.length === 2 ? n[0] * 12 + (n[1] || 0) : n[0]);
      typed = !(v >= lo - .3 && v <= hi + .3) ? range() : null;
      if (!typed) { val = Math.min(hi, Math.max(lo, v)); commit('type'); }
    }
    function build() {
      u = units(); inputs = [];
      box.replaceChildren(...(type === 'height' && p.units === 'imperial' ? [field('Feet', 'ft'), field('Inches', 'in')] : [field(`${s.title} (${u.name})`, u.name)]));
      base = Math.ceil(u.to(lo) / u.step - 1e-9) * u.step; count = Math.floor((u.to(hi) - base) / u.step + 1e-9);
      const kids = [];
      for (let i = 0; i <= count; i++) {
        const v = num(base + i * u.step), k = Math.round(v / u.step), major = k % u.major === 0, mid = k % (u.major / 2) === 0;
        kids.push(h('i', { class: major ? 'M' : mid ? 'm' : '', style: { left: i * PX + 'px' } }, major ? h('span', {}, u.tick(v)) : null));
      }
      track.style.width = count * PX + 'px'; track.replaceChildren(h('div', {}, kids));
      scr.setAttribute('aria-valuemin', String(base)); scr.setAttribute('aria-valuemax', String(num(base + count * u.step)));
    }
    scr.addEventListener('scroll', () => {
      if (!scr.isConnected || !scr.clientWidth) return; // leaving the screen resets scrollLeft
      const i = Math.max(0, Math.min(count, Math.round(scr.scrollLeft / PX)));
      if (i === at) return;
      at = i; val = Math.min(hi, Math.max(lo, u.from(base + i * u.step))); commit('scroll');
    }, { passive: true });
    const nudge = n => { val = Math.min(hi, Math.max(lo, u.from(base + Math.max(0, Math.min(count, at + n)) * u.step))); commit('key'); };
    scr.addEventListener('keydown', e => {
      const n = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1, PageUp: 10, PageDown: -10, Home: -9999, End: 9999 }[e.key];
      if (n) { e.preventDefault(); e.stopPropagation(); nudge(n); }
    });
    // Mouse drag, since a desktop mouse cannot swipe a scroller.
    let drag;
    scr.addEventListener('pointerdown', e => { if (e.pointerType === 'mouse') { drag = [e.clientX, scr.scrollLeft]; scr.setPointerCapture(e.pointerId); scr.classList.add('drag'); } });
    scr.addEventListener('pointermove', e => { if (drag) scr.scrollLeft = drag[1] + drag[0] - e.clientX; });
    for (const t of ['pointerup', 'pointercancel']) scr.addEventListener(t, () => { if (drag) { drag = null; scr.classList.remove('drag'); place(); } });
    const pair = type === 'height' ? [['metric', 'cm'], ['imperial', 'ft']] : [['metric', 'kg'], ['imperial', 'lb']];
    const tog = type === 'plain' ? null : h('div', { class: 'unit', role: 'group', 'aria-label': 'Units' }, pair.map(([k, l]) => h('button', { 'aria-pressed': String(p.units === k), onClick: e => {
      p.units = k; for (const b of e.currentTarget.parentElement.children) b.setAttribute('aria-pressed', String(b === e.currentTarget)); build(); commit();
    } }, l)));
    build();
    w.el = h('div', { class: 'num' }, tog, box, note, h('div', { class: 'rul' }, h('button', { class: 'iconbtn rul-b', 'aria-label': 'Less', onClick: () => nudge(-1) }, icon('minus')), scr, h('button', { class: 'iconbtn rul-b', 'aria-label': 'More', onClick: () => nudge(1) }, icon('plus')), h('span', { class: 'rul-n', 'aria-hidden': 'true' })));
    w.ready = () => commit();
    ctl.nudge = nudge;
    return w;
  }

  // ---------- Building
  const label = (sid, v) => STEPS.find(s => s.id === sid)?.options?.find(o => o.value === v)?.label || v;
  const lower = s => { s = String(s); return /^(An? |[A-Z][a-z])/.test(s) ? s[0].toLowerCase() + s.slice(1) : s; };
  const injuries = () => (p.injuries || []).filter(x => x !== 'none');
  const kit = () => (p.equipment || []).filter(x => x !== 'none' && x !== 'bands');
  const sore = () => list(injuries().map(x => lower(label('injuries', x))));
  const dayNames = () => WEEK.filter(d => (p.days || []).includes(d)).map(d => DAYS[d].slice(0, 3));

  function building() {
    const live2 = new Set(questions().map(keyOf));
    for (const s of STEPS) if (!live2.has(keyOf(s)) && s.kind !== 'info' && s.kind !== 'summary') delete p[keyOf(s)];
    save();
    const lines = [
      p.pushups != null ? `Matching push exercises to your level (${lower(label('pushups', p.pushups))})` : 'Setting your starting level',
      injuries().length ? `Choosing moves that are easier on your ${sore()}` : kit().length ? `Choosing moves for your equipment: ${list(kit().map(x => lower(label('equipment', x))))}` : 'Choosing moves that need no equipment',
      `Fitting sessions into ${p.minutes || 20} minutes${dayNames().length ? ` on ${list(dayNames())}` : ''}`,
      p.skill && p.skill !== 'none' ? `Mapping the steps towards ${lower(label('skill', p.skill))}` : 'Balancing push, pull, legs and core',
      'Building up week by week, then a lighter fourth week',
    ];
    const total = reduced() ? 1800 : 4200, part = total / lines.length, R = 88, C = 2 * Math.PI * R;
    const pct = h('b', {}, '0%'), rows = lines.map(t => h('li', {}, h('span', { class: 'b-c' }, icon('check')), h('span', {}, t)));
    const wrap = h('div', { class: 'b-ring' });
    wrap.innerHTML = `<svg viewBox="0 0 200 200" aria-hidden="true"><circle cx="100" cy="100" r="${R}"/><circle class="v" cx="100" cy="100" r="${R}" stroke-dasharray="${C}" stroke-dashoffset="${C}" transform="rotate(-90 100 100)"/></svg>`;
    wrap.append(pct);
    view.append(h('section', { class: 'b' }, h('div', { class: 'b-in' }, wrap,
      h('div', {}, head('h1', p.name ? `Building your plan, ${p.name}` : 'Building your plan'), h('ul', { class: 'b-list' }, rows)))));
    live.textContent = 'Building your plan';
    const arc = wrap.querySelector('.v'), t0 = performance.now();
    const paint = () => {
      const k = Math.min(1, (performance.now() - t0) / total);
      arc.style.strokeDashoffset = C * (1 - k); pct.textContent = Math.round(k * 100) + '%';
      rows.forEach((r, i) => r.className = k >= (i + 1) / rows.length ? 'done' : k >= i / rows.length ? 'now' : '');
      if (k < 1 && stage === 'build' && !dead) tickers.push(setTimeout(paint, 40));
    };
    paint(); tickers.push(setTimeout(() => show('summary'), total + 350));
  }

  // ---------- Results
  const wt = kg => p.units === 'imperial' ? `${Math.round(kg / KG)} lb` : `${num(kg)} kg`;

  function radar(scores) {
    const ax = [['push', 'Push'], ['legs', 'Legs'], ['core', 'Core'], ['mobility', 'Mobility'], ['pull', 'Pull']].filter(a => scores[a[0]] != null);
    const pt = (i, r) => { const t = -Math.PI / 2 + i * 2 * Math.PI / ax.length; return [170 + Math.cos(t) * r, 142 + Math.sin(t) * r]; };
    const poly = r => ax.map((_, i) => pt(i, r).map(n => n.toFixed(1)).join()).join(' ');
    const R = 96, val = ax.map(([k], i) => pt(i, Math.max(8, Math.min(100, scores[k])) / 100 * R));
    const d = h('div', { class: 'radar', role: 'img', 'aria-label': ax.map(([k, n]) => `${n} ${Math.round(scores[k])} out of 100`).join(', ') });
    d.innerHTML = `<svg viewBox="0 0 340 280">${[1, .75, .5, .25].map(f => `<polygon class="g" points="${poly(R * f)}"/>`).join('')}${ax.map((_, i) => { const [x, y] = pt(i, R); return `<line class="g" x1="170" y1="142" x2="${x}" y2="${y}"/>`; }).join('')}
      <polygon class="a" points="${val.map(v => v.join()).join(' ')}"/>${val.map(v => `<circle class="d" cx="${v[0]}" cy="${v[1]}" r="5"/>`).join('')}
      ${ax.map(([k, n], i) => { const [x, y] = pt(i, R + 16), c = x > 180 ? 'start' : x < 160 ? 'end' : 'middle', dy = y < 60 ? -8 : y > 200 ? 14 : 0; return `<text x="${x}" y="${y + dy}" text-anchor="${c}">${n}<tspan class="n" dx="6">${Math.round(scores[k])}</tspan></text>`; }).join('')}</svg>`;
    return d;
  }

  function weightCurve(pr) {
    const pts = pr.points, W = 560, H = 230, L = 14, Rr = 14, T = 52, B = 34;
    const kgs = pts.map(q => q.kg), hi = Math.max(...kgs), lo = Math.min(...kgs), last = pts.at(-1).week || 1;
    const X = w => L + w / last * (W - L - Rr), Y = k => T + (hi - k) / Math.max(.1, hi - lo) * (H - T - B - 26);
    const line = pts.map((q, i) => `${i ? 'L' : 'M'}${X(q.week).toFixed(1)} ${Y(q.kg).toFixed(1)}`).join('');
    const mid = pts.findIndex(q => q.week === 4), marks = [...new Set([0, mid > 0 && last > 7 ? 4 : null, last].filter(x => x != null))];
    const box = h('div', { class: 'curve', role: 'img', 'aria-label': `Estimated weight from ${wt(kgs[0])} now to ${wt(kgs.at(-1))} in ${last} weeks` });
    box.innerHTML = `<svg viewBox="0 0 ${W} ${H}"><path class="f" d="${line}L${X(last)} ${H - B}L${L} ${H - B}Z"/><line class="g" x1="0" x2="${W}" y1="${H - B}" y2="${H - B}"/>
      ${marks.filter(m => m === 4).map(m => `<line class="g dash" x1="${X(m)}" x2="${X(m)}" y1="${Y(pts[mid].kg)}" y2="${H - B}"/>`).join('')}<path class="l" d="${line}"/>
      ${marks.map(m => { const q = pts.find(z => z.week === m) || pts.at(-1), end = m === last, a = m === 0 ? 'start' : end ? 'end' : 'middle', x = X(q.week);
        return `<circle class="${end ? 'e' : 'd'}" cx="${x}" cy="${Y(q.kg)}" r="${end ? 9 : 6}"/><text class="v" x="${m === 0 ? 0 : end ? W : x + 10}" y="${Y(q.kg) - 18}" text-anchor="${m === 0 ? 'start' : end ? 'end' : 'start'}">${wt(q.kg)}</text><text x="${m === 0 ? 0 : end ? W : x}" y="${H - 8}" text-anchor="${a}">${m === 0 ? 'Now' : `Week ${m}`}</text>`; }).join('')}</svg>`;
    return box;
  }

  function adapted(a, plan) {
    const out = [], add = (i, t, d) => out.push([i, t, d]);
    if (injuries().length) add('shield', `Easier on your ${sore()}`, 'Moves that load these areas most are left out or swapped for a gentler option.');
    if (p.pelvic && p.pelvic !== 'none') add('heart', { pregnant: 'Pregnancy-aware', postpartum: 'Postpartum-aware', pelvicfloor: 'Pelvic floor first' }[p.pelvic] || 'Pelvic floor first', 'Jumping and high-pressure core work stay out of your plan.');
    if (p.cycle === 'yes') add('moon', 'In step with your cycle', 'Gentle notes appear on days when some people prefer to ease off.');
    add('strength', `Starts at ${a?.levelName ? `the ${a.levelName} level` : 'your level'}`, `Based on your answers: ${[p.pushups != null && `push-ups ${lower(label('pushups', p.pushups))}`, p.squats != null && `squats ${lower(label('squats', p.squats))}`, p.plank != null && `plank ${lower(label('plank', p.plank))}`].filter(Boolean).join(', ') || 'your experience'}.`);
    const f = (p.focus || []).filter(x => x !== 'full'); if (f.length) add('star', `More for your ${list(f)}`, 'These areas get extra sets, while the rest of your body still gets trained.');
    add(kit().includes('bar') ? 'bar' : kit().length ? 'chair' : 'house', kit().length ? `Uses ${list(kit().map(x => lower(label('equipment', x))))}` : 'No equipment needed', kit().length ? 'Exercises are picked around what you have.' : 'Every session works with your bodyweight alone.');
    add('clock', `About ${p.minutes || 20} minutes a session`, `${dayNames().length} ${dayNames().length === 1 ? 'day' : 'days'} a week: ${list(dayNames())}.`);
    return out;
  }

  function results() {
    const a = attempt(() => assess(p)), pr = attempt(() => projectWeight(p)), plan = attempt(() => buildPlan(p, todayISO())), sk = attempt(() => skillPath(p));
    const finish = () => { dead = true; try { localStorage.removeItem(KEY); } catch {} const out = clone(p); if (!out.name) delete out.name; onDone(out); };
    const start = c => h('button', { class: `btn ${c || ''}`, onClick: finish }, 'Start my plan', icon('next'));
    live.textContent = 'Your plan is ready';
    const lvl = a?.level || 1, week = plan?.days?.slice(0, 7) || [], first = plan?.days?.find(d => d.type === 'workout');
    const train = (p.days || []).length || week.filter(d => d.type === 'workout').length;
    const pic = h('div', { class: 'r-pic', 'aria-hidden': 'true' }, h('i')); pic.append(art(ART + 'celebrate.webp', 'q-pop', pic));
    const hero = h('header', { class: 'r-hero' }, h('div', { class: 'r-wrap' },
      h('div', { class: 'r-say' },
        h('button', { class: 'q-back r-back', onClick: back }, icon('back'), 'Change my answers'),
        head('h1', p.name ? `${p.name}, your plan is ready` : 'Your plan is ready'),
        h('p', {}, plan?.title ? `${plan.title}. ` : '', `Four weeks, ${train} ${train === 1 ? 'session' : 'sessions'} a week, about ${p.minutes || 20} minutes each.`),
        a ? h('div', { class: 'r-level' }, h('b', { 'aria-hidden': 'true' }, String(lvl)), h('div', {}, h('strong', {}, a.levelName || `Level ${lvl}`), h('span', {}, `Level ${lvl} of 5, your starting point`), h('div', { class: 'r-dots', 'aria-hidden': 'true' }, [1, 2, 3, 4, 5].map(i => h('i', { class: i <= lvl ? 'on' : '' }))))) : null,
        start('r-start')), pic));

    const sec = (cls, title, sub, ...kids) => h('section', { class: `r-sec ${cls}` }, h('h2', {}, title), sub ? h('p', { class: 'r-sub' }, sub) : null, ...kids);
    const maxMin = Math.max(1, ...week.map(d => d.minutes || 0));
    const dow = iso => { const [y, m, d] = iso.split('-').map(Number); return DAYS[new Date(y, m - 1, d).getDay()].slice(0, 3); };
    const items = [], seen = new Set();
    for (const b of first?.blocks || []) for (const it of b.items) if (!seen.has(it.ex)) { seen.add(it.ex); items.push([b, it]); }
    const main = items.filter(([b]) => !/warm|cool/i.test(b.name)), pre = [...main, ...items.filter(x => !main.includes(x))].slice(0, 8);

    const grid = h('div', { class: 'r-grid' },
      a?.scores ? sec('s-lilac', 'Where you are strong today', 'An estimate from your answers, out of 100.', radar(a.scores)) : null,
      week.length ? sec('s-card', 'Your first week', 'Training on the days you picked, with recovery between.', h('ol', { class: 'q-wk' }, week.map(d => h('li', { class: d.type },
        h('span', { class: 'wk-m' }, d.type === 'rest' ? '' : `${d.minutes}`), h('span', { class: 'wk-b' }, h('i', { style: { height: `${d.type === 'rest' ? 6 : Math.max(16, d.minutes / maxMin * 100)}%` } })), h('b', {}, dow(d.date)), h('span', { class: 'sr' }, `${cap(d.type)}: ${d.title || ''}${d.type === 'rest' ? '' : `, ${d.minutes} minutes`}`)))),
      h('p', { class: 'wk-k' }, h('span', { class: 'k1' }, 'Workout'), week.some(d => d.type === 'recovery') ? h('span', { class: 'k2' }, 'Recovery') : null, h('span', { class: 'k3' }, 'Rest'), h('span', { class: 'k0' }, 'Minutes above each day'))) : null,
      first ? sec('s-wide s-day', `${first.date === todayISO() ? 'Today' : `First up, ${DAYS[WEEK.find(d => DAYS[d].startsWith(dow(first.date)))]}`}: ${first.title}`, `${first.minutes} minutes, ${seen.size} exercises. Each one is demonstrated as you go.`,
        h('div', { class: 'ex-row', tabindex: '0', role: 'group', 'aria-label': 'Exercises in your first session' }, pre.map(([, it], i) => {
          const f = h('div', { class: 'ex-p' }); f.append(art(exImg(it.ex, { still: true }), '', f));
          return h('div', { class: `ex ${i % 2 ? 'ap' : ''}` }, f, h('b', {}, EXERCISES[it.ex]?.name || it.ex), h('span', {}, it.reps ? `${it.reps} reps${it.side ? ' each side' : ''}` : it.secs ? `${it.secs} seconds${it.side ? ' each side' : ''}` : ''));
        }))) : null,
      pr?.points?.length > 1 ? sec('s-wide s-curve', `${wt(pr.points.at(-1).kg)} in about ${pr.weeks} weeks`, `A steady pace of up to ${p.units === 'imperial' ? `${num(pr.ratePerWeek / KG)} lb` : `${Math.round(pr.ratePerWeek * 100) / 100} kg`} a week, slowing as you get closer. This is an estimate: food, sleep and your cycle all move the scale.`, weightCurve(pr)) : null,
      sec('s-wide s-ad', 'What we shaped around you', null, h('ul', { class: 'ad' }, adapted(a, plan).map(([i, t, d]) => h('li', {}, h('span', { class: 'ad-i' }, icon(i)), h('div', {}, h('h3', {}, t), h('p', {}, d)))))),
      a?.tips?.length ? sec('s-wide s-ad', 'Food and daily rhythm', null, h('ul', { class: 'ad' }, a.tips.map(([i, t, d]) => h('li', {}, h('span', { class: 'ad-i' }, icon(i)), h('div', {}, h('h3', {}, t), h('p', {}, d)))))) : null,
      sk?.stages?.length ? sec('s-wide s-apricot', `Your path: ${lower(sk.name)}`, 'You move to the next stage when you reach the target with good form.', h('ol', { class: 'q-path' }, sk.stages.map((x, i) => {
        const now = typeof sk.current === 'number' ? i === sk.current : sk.current === x.name || sk.current?.name === x.name;
        return h('li', { class: x.done ? 'done' : now ? 'now' : '' }, h('span', { class: 'path-d' }, x.done ? icon('check') : String(i + 1)), h('div', {}, h('b', {}, x.name), h('span', {}, x.done ? 'You can do this already' : x.target ? `${now ? 'You are here. ' : ''}Target: ${lower(x.target)}` : '')));
      }))) : null,
      a ? sec('s-wide s-care', 'Looking after yourself', null, a.needsClearance ? h('p', { class: 'care-w' }, icon('shield'), h('span', {}, 'Please check with your doctor or midwife before you start this plan.')) : null,
        h('div', { class: 'care' }, h('dl', {}, a.waterMl ? h('div', {}, h('dt', {}, 'Water a day'), h('dd', {}, p.units === 'imperial' ? `${Math.round(a.waterMl / 29.57)} fl oz` : `${num(a.waterMl / 1000)} litres`)) : null, a.proteinG ? h('div', {}, h('dt', {}, 'Protein a day'), h('dd', {}, `${Math.round(a.proteinG)} g`)) : null),
          h('ul', {}, [...(a.notes || []), 'Stop any move that causes sharp pain. This plan is general guidance and does not replace medical advice.'].map(n => h('li', {}, n))))) : null);
    view.append(hero, grid, h('div', { class: 'r-bar' }, h('p', {}, h('b', {}, 'Ready when you are'), h('span', {}, 'Everything is included, free.')), start()));
    const bar = view.querySelector('.r-bar'), io = new IntersectionObserver(([e]) => bar.classList.toggle('up', !e.isIntersecting));
    io.observe(hero.querySelector('.r-start')); ctl.off = () => io.disconnect();
  }

  // ---------- Keyboard
  function onKey(e) {
    if (e.defaultPrevented || e.metaKey || e.ctrlKey || e.altKey || document.querySelector('dialog[open]')) return;
    const t = e.target, typing = t.matches?.('input,textarea,select');
    if (e.key === 'Escape') { if (stage !== 'welcome' && stage !== 'build') { e.preventDefault(); back(); } return; }
    if (stage !== 'steps' && stage !== 'welcome') return;
    if (e.key === 'Enter' && !t.closest?.('button,a')) { e.preventDefault(); clearTimeout(timer); return ctl.enter?.(); }
    if (typing) return;
    if (/^[1-9]$/.test(e.key) && ctl.keys) { e.preventDefault(); return ctl.keys(e.key - 1); }
    const n = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
    if (!n) return;
    if (ctl.btns) { e.preventDefault(); const i = ctl.btns.indexOf(document.activeElement); ctl.btns[i < 0 ? (n > 0 ? 0 : ctl.btns.length - 1) : (i + n + ctl.btns.length) % ctl.btns.length].focus(); }
    else if (ctl.nudge) { e.preventDefault(); ctl.nudge(e.key === 'ArrowDown' ? -1 : e.key === 'ArrowUp' ? 1 : n); }
  }
  document.addEventListener('keydown', onKey);
  render();
  return () => { dead = true; clearTimeout(timer); tickers.forEach(clearTimeout); ctl.off?.(); document.removeEventListener('keydown', onKey); };
}
