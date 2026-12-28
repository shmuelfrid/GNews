// Plan engine: pure and deterministic. Same profile + start date always gives the same plan.
import { EXERCISES as EX } from './exercises.js';

const clamp = (n, a, b) => Math.min(b, Math.max(a, n));
const sum = (a, f) => a.reduce((t, x) => t + f(x), 0);
const arr = v => (Array.isArray(v) ? v : v == null ? [] : [v]);
const clone = o => JSON.parse(JSON.stringify(o));
const hash = s => { let h = 2166136261; for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return ((h ^ (h >>> 13)) >>> 0) / 4294967296; };
const utc = iso => { const [y, m, d] = iso.split('-').map(Number); return Date.UTC(y, m - 1, d); };
const addDays = (iso, n) => { const d = new Date(utc(iso) + n * 864e5); return `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, '0')}-${String(d.getUTCDate()).padStart(2, '0')}`; };

// Fill gaps and apply the safety rules that no answer can override.
function norm(p = {}) {
  const q = { experience: 'never', pushups: '0', pullups: '0', squats: '<10', plank: '<20', activity: 'mixed', pelvic: 'none', skill: 'none', ...p };
  q.age = Number(q.age) || (q.ageRange === 'under18' ? 17 : 30); q.minor = q.age < 18;
  q.heightCm = Number(q.heightCm) || 165; q.weightKg = Number(q.weightKg) || 65;
  q.minutes = Number(q.minutes) || 20;
  q.days = [...new Set(arr(q.days).map(Number))].filter(d => d >= 0 && d <= 6).sort((a, b) => a - b); if (!q.days.length) q.days = [1, 3, 5];
  for (const k of ['equipment', 'injuries', 'focus', 'goals2', 'food', 'barriers']) q[k] = arr(q[k]).filter(x => x !== 'none');
  q.bmi = q.weightKg / (q.heightCm / 100) ** 2;
  q.preg = q.pelvic === 'pregnant'; q.care = q.pelvic !== 'none' && !!q.pelvic;
  q.goal = q.goal || 'tone';
  if (q.goal === 'lose' && (q.minor || q.preg || q.bmi < 18.5)) q.goal = 'tone';
  return q;
}

export function allowed(id, profile) {
  const p = profile.preg === undefined ? norm(profile) : profile, x = EX[id];
  if (!x || x.equip.some(e => !p.equipment.includes(e)) || x.stress.some(s => p.injuries.includes(s))) return false;
  if (p.preg && !x.pregnancySafe) return false;
  if (p.care && (!x.pelvicSafe || x.impact === 'high')) return false;
  if (x.impact === 'high' && (p.injuries.includes('knees') || p.injuries.includes('back') || p.age >= 65 || p.bmi >= 35 || (p.experience === 'never' && p.squats === '<10'))) return false;
  return true;
}

// ---------- Assessment ----------
function scores(p) {
  const b = ({ never: 0, some: 3, regular: 8 }[p.experience] ?? 0) + ({ most: 3, weekly: 1 }[p.frequency] ?? 0);
  const mob = 42 + ({ good: 20, learning: 6, stiff: -14 }[p.flexibility] ?? 0) + b * 2 + { sitting: -6, mixed: 4, feet: 6 }[p.activity] - (p.injuries.length ? 6 : 0) - (p.age >= 50 ? 6 : 0) + (p.goal === 'mobility' ? -2 : 0);
  return {
    push: clamp(({ '0': 14, '1-5': 38, '6-15': 62, '16+': 86 }[p.pushups] ?? 14) + b, 5, 100),
    pull: clamp(({ '0': 16, '1-3': 60, '4+': 86 }[p.pullups] ?? 16) + b, 5, 100),
    legs: clamp(({ '<10': 18, '10-25': 50, '25+': 80 }[p.squats] ?? 18) + b, 5, 100),
    core: clamp(({ '<20': 18, '20-60': 50, '60+': 80 }[p.plank] ?? 18) + b, 5, 100),
    mobility: clamp(mob, 5, 100),
  };
}
function levels(p) {
  const s = scores(p), cap = p.care ? 2 : p.age >= 65 ? 3 : 5, l = n => Math.min(cap, clamp(Math.ceil(n / 20), 1, 5));
  return { push: l(s.push), pull: l(s.pull), legs: l(s.legs), glutes: l(s.legs), core: l(s.core), cardio: Math.min(l((s.legs + s.core) / 2), { hard: 1, puffed: 2 }[p.stairs] ?? 3), mobility: 2, cap };
}

// Short, practical tips from the lifestyle answers: [icon, title, text].
function lifestyleTips(p, proteinG) {
  const t = [], has = (k, v) => arr(p[k]).includes(v);
  const src = { vegetarian: 'eggs, Greek yoghurt, lentils, tofu or cottage cheese', vegan: 'tofu, tempeh, lentils, beans or soya yoghurt', pescatarian: 'fish, prawns, eggs, yoghurt or lentils', mediterranean: 'fish, chickpeas, yoghurt, eggs or chicken', lowcarb: 'eggs, fish, chicken, tofu or full-fat yoghurt', dairyfree: 'eggs, chicken, fish, tofu or lentils', glutenfree: 'eggs, fish, chicken, lentils or rice and beans' }[p.diet] || 'eggs, yoghurt, fish, chicken, beans or tofu';
  t.push(['food', 'Protein that suits you', `Spread about ${proteinG} g across the day. Good options for you: ${src}.`]);
  if (p.breakfast === 'skip' && p.time === 'morning') t.push(['sun', 'Before a morning session', 'You usually skip breakfast. If you feel shaky or flat, try a banana or toast first, then a proper meal after.']);
  else if (p.dinner === 'late' && p.time === 'evening') t.push(['moon', 'Train before dinner', 'You eat late, so an evening session fits best before your meal, with a small snack beforehand if you need it.']);
  else if (p.lunch === 'skip' || has('food', 'skip')) t.push(['clock', 'Keep one easy meal ready', 'Regular meals make sessions feel better. A simple fallback helps on days when you would otherwise skip one.']);
  if (has('cravings', 'sweet') || has('cravings', 'fast') || has('cravings', 'salty')) t.push(['heart', 'Cravings are normal', 'Regular meals with protein and fibre can help you stay full. Nothing has to be off limits.']);
  else if (has('cravings', 'soda')) t.push(['drop', 'An easy swap', 'Try sparkling water with fruit for some of your fizzy drinks.']);
  if (has('food', 'stress')) t.push(['wave', 'A pause before snacking', 'When stress sends you to the kitchen, try two minutes of slow breathing or a stretch first. If you are hungry, eat.']);
  if (!p.preg && ['rarely', 'weekly'].includes(p.walks)) t.push(['walk', 'Add one short walk', 'Ten relaxed minutes on a rest day helps your stamina without tiring you out.']);
  if (p.workday === 'nights') t.push(['moon', 'Plan around your shifts', 'Train after you have slept, not straight after a night shift. Move a session whenever you need to.']);
  if (!p.minor && !p.preg && p.goal === 'lose' && ['swings', 'gains'].includes(p.weightTrend)) t.push(['scale', 'Watch the trend', 'Daily weight jumps around. Compare week to week, and count the reps you gain as progress too.']);
  if (!p.preg && p.weightTrend === 'hardgain') t.push(['strength', 'Eat to build', 'Muscle needs fuel. An extra snack on training days can help.']);
  if (p.confidence === 'unsure' || arr(p.lifeEvents).some(x => x !== 'none')) t.push(['leaf', 'Have a small version', 'On a hard day, do the warm-up and one round. Showing up briefly keeps the habit going.']);
  return t.slice(0, 6);
}

export function assess(profile) {
  const p = norm(profile), s = scores(p), L = levels(p);
  const level = Math.min(L.cap, clamp(Math.ceil((s.push + s.legs + s.core + s.pull * .5) / 3.5 / 20), 1, 5));
  const bmi = Math.round(p.bmi * 10) / 10;
  const bmr = Math.round(10 * p.weightKg + 6.25 * p.heightCm - 5 * p.age - 161);
  const tdee = Math.round(bmr * ({ sitting: 1.35, mixed: 1.5, feet: 1.65 }[p.activity] + p.days.length * p.minutes / 6000) / 10) * 10;
  const ref = Math.min(p.weightKg, 27 * (p.heightCm / 100) ** 2);
  const waterMl = Math.round((clamp(ref * 32, 1600, 2600) + (p.preg ? 300 : 0)) / 50) * 50;
  const proteinG = Math.round(ref * (p.minor ? 1.1 : p.goal === 'mobility' ? 1.2 : 1.5) / 5) * 5;
  const useBmi = !p.minor && !p.preg;
  const bmiNote = p.minor ? 'Adult BMI ranges do not apply under 18, so we do not use this number.'
    : p.preg ? 'BMI is not a useful measure during pregnancy. Your midwife or doctor can advise on weight.'
      : `${bmi < 18.5 ? 'Below' : bmi < 25 ? 'Within' : 'Above'} the standard adult range of 18.5 to 24.9. BMI compares weight with height only. It cannot see muscle, body shape or fitness.`;
  const notes = [];
  if (p.preg) notes.push('Get clearance from your midwife or doctor before you start. Stop and call them if you have bleeding, leaking fluid, regular painful contractions, chest pain, dizziness, a severe headache, or calf pain or swelling.', 'Work at a pace where you can still talk. We left out jumps, face-down moves, lying flat and hard core holds.');
  if (p.pelvic === 'postpartum') notes.push('Get clearance from your midwife or doctor before you start, especially after a caesarean or complicated birth. Ease back if you notice leaking, heaviness, pain or a ridge along your tummy.');
  if (p.pelvic === 'pelvicfloor') notes.push('We left out jumps and hard bracing. Stop any move that brings on leaking, heaviness or pain. A pelvic health physiotherapist can assess and guide you.');
  const sore = p.injuries.map(i => (i === 'back' ? 'lower back' : i));
  if (sore.length) notes.push(`We removed moves that load your ${sore.join(' and ')} heavily. See a health professional if pain is new, severe, getting worse, or comes with swelling, numbness or weakness.`);
  if (p.age >= 65) notes.push('If you have a heart condition, falls or any long-term illness, check with your doctor before you start.');
  if (p.minor) notes.push('Your plan is general strength and movement training, with no weight targets. It is a good idea to share it with a parent, guardian or coach.');
  if (useBmi && p.bmi < 18.5) notes.push('Your weight is below the standard adult range, so this plan builds strength and does not aim for weight loss. If you have lost weight without trying, or food feels difficult, talk to a doctor.');
  if (p.sleep === '<6') notes.push('On short-sleep days, use easier swaps or fewer rounds. It still counts.');
  if (!p.equipment.includes('bar') && p.skill === 'pullup') notes.push('You can build your back now. To train the pull-up itself, you will need a secure bar.');
  notes.push('Stop straight away if you feel chest pain, faint, dizzy or unusually breathless. If it does not settle quickly, call your local emergency number.');
  return { level, levelName: ['Foundation', 'Builder', 'Steady', 'Strong', 'Advanced'][level - 1], scores: s, bmi, bmiNote, bmr, tdee, waterMl, proteinG, notes, tips: lifestyleTips(p, proteinG), needsClearance: p.care && p.pelvic !== 'pelvicfloor' || p.age >= 65, showBmi: useBmi, showEnergy: useBmi };
}

// ratePerWeek is the fastest week (the first). The curve tapers from there.
export function projectWeight(profile) {
  const p = norm(profile), target = Number(profile?.targetKg), h2 = (p.heightCm / 100) ** 2;
  if (!profile?.targetKg || !profile.weightKg || !profile.heightCm || !(target > 0) || target >= p.weightKg || p.minor || p.preg || p.pelvic === 'postpartum' || target / h2 < 18.5) return null;
  const points = [{ week: 0, kg: p.weightKg }];
  let w = p.weightKg;
  for (let i = 1; w > target && i <= 400; i++) {
    w = Math.max(target, w - Math.min(w * .006, Math.max((w - target) * .12, w * .0025)));
    if (w - target < .05) w = target;
    points.push({ week: i, kg: Math.round(w * 100) / 100 });
  }
  const weeks = points.length - 1;
  return { points, weeks, ratePerWeek: Math.round((points[0].kg - points[1].kg) * 100) / 100 };
}

// ---------- Skill paths ----------
const ge = (v, order, min) => order.indexOf(v) >= order.indexOf(min);
export function skillPath(profile) {
  const p = norm(profile);
  const pu = m => ge(p.pushups, ['0', '1-5', '6-15', '16+'], m), pl = m => ge(p.plank, ['<20', '20-60', '60+'], m), sq = m => ge(p.squats, ['<10', '10-25', '25+'], m), pp = m => ge(p.pullups, ['0', '1-3', '4+'], m), tr = p.experience !== 'never';
  const S = (name, ex, target, done = false) => ({ name, ex, target, done: !!done });
  const paths = {
    pushup: ['Full push-up', [S('Wall strength', 'wall-push-up', '3 sets of 15', tr || pu('1-5')), S('Incline control', 'incline-push-up', '3 sets of 10', pu('1-5')), S('Knee push-ups', 'knee-push-up', '3 sets of 10', pu('1-5')), S('First full push-up', 'push-up', '1 clean rep', pu('1-5')), S('Ten in a row', 'push-up', '10 clean reps', pu('16+'))]],
    pullup: ['First pull-up', [S('Wake up your back', 'reverse-snow-angel', '3 sets of 10', tr || pp('1-3')), S('Strong rows', 'table-row', '3 sets of 8', pp('1-3')), S('Active hang', 'dead-hang', '30 seconds', pp('1-3')), S('Slow lowers', 'pull-up', '3 lowers of 5 seconds', pp('1-3')), S('First pull-up', 'pull-up', '1 clean rep', pp('1-3')), S('Five in a row', 'pull-up', '5 clean reps', false)]],
    handstand: ['Handstand', [S('Solid plank', 'plank', '45 seconds', pl('60+')), S('Shoulder control', 'shoulder-tap', '3 sets of 16', pl('60+') && pu('6-15')), S('Overhead strength', 'pike-push-up', '3 sets of 8', false), S('Wall handstand', 'pike-push-up', '30 seconds facing a wall', false), S('Freestanding handstand', 'pike-push-up', '5 seconds balanced', false)]],
    lsit: ['L-sit', [S('Deep core control', 'dead-bug', '3 sets of 10', pl('20-60')), S('Hollow body', 'hollow-hold', '30 seconds', false), S('Support strength', 'chair-dip', '3 sets of 8', false), S('Tucked sit', 'hollow-hold', '10 seconds with knees tucked', false), S('Full L-sit', 'hollow-hold', '10 seconds, legs straight', false)]],
    pistol: ['Pistol squat', [S('Smooth squats', 'squat', '20 reps', sq('25+')), S('Split squat', 'split-squat', '3 sets of 10 each side', false), S('Hip control', 'single-leg-bridge', '3 sets of 10 each side', false), S('One-leg chair squat', 'chair-squat', '5 each side', false), S('Full pistol', 'split-squat', '1 clean rep each side', false)]],
    none: ['Strong foundations', [S('Confident squat', 'squat', '15 reps', sq('10-25')), S('Steady core', 'dead-bug', '3 sets of 10', pl('20-60')), S('Push strength', 'incline-push-up', '3 sets of 10', pu('1-5')), S('Hip power', 'glute-bridge', '3 sets of 15', sq('25+')), S('Whole-body plank', 'plank', '60 seconds', pl('60+'))]],
  };
  let id = paths[p.skill] ? p.skill : 'none', [name, stages] = paths[id];
  if (p.preg) { id = 'none'; name = 'Steady and strong'; stages = [S('Wall push-ups', 'wall-push-up', '2 sets of 12'), S('Comfortable squats', 'squat', '2 sets of 10'), S('Balanced bird dog', 'bird-dog', '2 sets of 8'), S('Incline push-ups', 'incline-push-up', '2 sets of 8')]; }
  // With a bar but no table, hangs do the job of the rows.
  const kit = profile.equipment || [];
  if (id === 'pullup' && kit.includes('bar') && !kit.includes('table')) stages = stages.filter(s => s.ex !== 'table-row');
  const i = stages.findIndex(s => !s.done);
  return { id, name, stages, current: i < 0 ? stages.length - 1 : i };
}
function skillEx(p) {
  if (p.skill === 'none' || !p.skill || p.preg) return null;
  const sp = skillPath(p), L = levels(p);
  for (let i = sp.current; i >= 0; i--) { const id = sp.stages[i].ex; if (allowed(id, p) && EX[id].level <= L[EX[id].pattern] + 1 && capable(id, p)) return { id, stage: sp.stages[i].name }; }
  return null;
}

// ---------- Dosing ----------
// Hard limits from her own strength test, whatever the level maths says.
function capable(id, p) {
  if (id === 'push-up') return p.pushups !== '0';
  if (id === 'pike-push-up') return ['6-15', '16+'].includes(p.pushups);
  if (id === 'chair-dip') return p.pushups !== '0';
  if (id === 'shoulder-tap') return p.plank !== '<20';
  if (id === 'pull-up') return p.pullups !== '0';
  return true;
}
function dose(id, p, week) {
  const x = EX[id], L = levels(p), diff = clamp(L[x.pattern] - x.level, -1, 3), step = week === 3 ? (p.preg ? 1 : 2) : week === 1 ? 0 : 1;
  if (x.type === 'time') {
    if (x.pattern === 'mobility') return { secs: 30 };
    if (x.pattern === 'cardio') return { secs: 25 + step * 5 };
    const cap = id === 'wall-sit' ? 20 + 5 * diff : id === 'dead-hang' ? 10 + 5 * diff : { '<20': 10, '20-60': 20, '60+': 35 }[p.plank] - (x.level > 2 ? 5 : 0) - (x.unilateral ? 5 : 0);
    return { secs: Math.max(5, Math.round(cap / 5) * 5) + step * 5 };
  }
  if (id === 'pull-up') return { reps: (p.pullups === '4+' ? 3 : 1) + step };
  if (id === 'push-up' && p.pushups === '1-5') return { reps: 2 + step };
  const goal = { tone: 1, lose: 2, strength: -1, skills: -1, mobility: 0 }[p.goal] ?? 0;
  const base = clamp(8 + diff * 2 + goal + (id === 'calf-raise' ? 4 : 0) + (x.pattern === 'legs' || id === 'glute-bridge' ? 1 : 0) - (p.preg ? 1 : 0), 5, 18);
  return { reps: base + step * (base >= 11 ? 2 : 1) };
}
function noteFor(id, p) {
  if (id === 'wall-push-up' && p.injuries.includes('wrists')) return 'Keep your wrists straight. Stop if they hurt.';
  if (p.preg && id === 'side-plank') return 'Keep your bottom knee on the floor.';
  if (p.preg && EX[id].level < 3 && ['squat', 'sumo-squat'].includes(id)) return 'Hold something sturdy for balance.';
  if (p.pelvic === 'pregnant' && id === 'childs-pose') return 'Knees wide to make room for your bump.';
  if (p.injuries.includes('knees') && ['donkey-kick', 'fire-hydrant', 'bird-dog', 'cat-cow', 'knee-push-up'].includes(id)) return 'Fold a towel under your knees.';
  if (p.injuries.includes('knees') && id === 'chair-squat') return 'Use a higher seat if this feels better.';
  return undefined;
}
function item(id, p, week, rest, note) {
  const x = EX[id], n = note || noteFor(id, p);
  return { ex: id, ...dose(id, p, week), rest, ...(x.unilateral && { side: true }), ...(n && { note: n }) };
}

// ---------- Time ----------
const SWITCH = 5;
const work = it => it.secs || Math.round((it.reps || 0) * EX[it.ex].secPerRep);
const itemTime = it => (it.side ? work(it) * 2 + SWITCH : work(it)) + (it.rest || 0);
const blockTime = b => b.rounds * sum(b.items, itemTime);
const daySecs = d => { const last = d.blocks.at(-1)?.items.at(-1); return sum(d.blocks, blockTime) - (last?.rest || 0); };
export const estimateMinutes = day => Math.round(daySecs(day) / 6) / 10;

export function flatten(day) {
  const out = [];
  day.blocks.forEach(b => {
    for (let round = 1; round <= b.rounds; round++) for (const it of b.items) for (const side of it.side ? ['left', 'right'] : [null])
      out.push({ ex: it.ex, block: b.name, round, rounds: b.rounds, set: round, label: b.rounds > 1 ? `Round ${round} of ${b.rounds}` : b.name,
        ...(it.reps && { reps: it.reps }), secs: work(it), ...(side && { side }), ...(it.note && { note: it.note }), restAfter: side === 'left' ? SWITCH : it.rest || 0 });
  });
  if (out.length) out.at(-1).restAfter = 0;
  return out;
}

// ---------- Day building ----------
const KINDS = {
  push: { focus: 'Arms, chest and core', slots: ['push', 'core', 'push', 'glutes', 'push', 'core', 'legs', 'push'], titles: ['Push strength', 'Press and hold', 'Strong arms, steady core', 'Push with polish'] },
  lower: { focus: 'Legs and glutes', slots: ['legs', 'glutes', 'legs', 'glutes', 'core', 'legs', 'glutes', 'legs'], titles: ['Legs and glutes', 'Lower body power', 'Strong from the ground up', 'Lower body, dialled in'] },
  pull: { focus: 'Back and posture', slots: ['pull', 'core', 'pull', 'glutes', 'pull', 'core', 'legs', 'glutes'], titles: ['Pull and posture', 'Stand tall', 'Back in charge', 'Posture, polished'] },
  full: { focus: 'Full body', slots: ['legs', 'push', 'pull', 'core', 'glutes', 'legs', 'push', 'core'], titles: ['Full body foundations', 'Full body flow', 'Everything, together', 'Full body, refined'] },
  core: { focus: 'Core and control', slots: ['core', 'glutes', 'core', 'push', 'core', 'pull', 'legs', 'glutes'], titles: ['Core and control', 'Strong centre', 'Hold your line', 'Core, consolidated'] },
  restore: { focus: 'Mobility and easy strength', slots: ['core', 'glutes', 'pull', 'legs'], titles: ['Restore and move', 'Long and loose', 'Breathe and unwind', 'Easy does it'] },
};
const SPLIT = { 1: ['full'], 2: ['full', 'lower'], 3: ['lower', 'push', 'pull'], 4: ['push', 'lower', 'pull', 'full'], 5: ['push', 'lower', 'pull', 'core', 'full'], 6: ['push', 'lower', 'pull', 'restore', 'full', 'core'], 7: ['push', 'lower', 'pull', 'restore', 'full', 'core', 'restore'] };
const AREA = { arms: 'push', back: 'pull', core: 'core', glutes: 'glutes', legs: 'legs' };

function split(p) {
  const s = [...SPLIT[p.days.length]], f = p.focus.filter(x => AREA[x]);
  if (s.length === 2 && !f.some(x => x === 'glutes' || x === 'legs')) s[1] = f.includes('arms') ? 'push' : f.includes('back') ? 'pull' : f.includes('core') ? 'core' : 'lower';
  if (p.goal === 'mobility' && s.length > 2 && !s.includes('restore')) s[s.length - 1] = 'restore';
  return s;
}

function pick(pattern, p, ctx, seed) {
  const L = levels(p), target = ctx.gentle ? 1 : L[pattern];
  const ok = id => EX[id].pattern === pattern && allowed(id, p) && capable(id, p) && !ctx.today.has(id);
  let pool = Object.keys(EX).filter(id => ok(id) && EX[id].level <= target + 1);
  if (!pool.length) return null;
  const score = id => {
    const x = EX[id], d = x.level - target;
    return -(d > 0 ? d * 1.6 : -d * 1.1) - (ctx.used[id] || 0) * 1.5 + hash(seed + id) * 1.2 + (x.areas.some(a => p.focus.includes(a)) ? .5 : 0)
      + (x.equip.length ? .7 : 0) + (p.goal === 'strength' && x.level >= target ? .5 : 0) + (p.goal === 'lose' && x.areas.length > 1 ? .4 : 0);
  };
  return pool.sort((a, b) => score(b) - score(a) || (a < b ? -1 : 1))[0];
}
const mobility = (prefs, p, n, seed) => {
  const all = prefs.filter(id => allowed(id, p)), spare = new Set(prefs.slice(prefs.indexOf('|') + 1)), split = prefs.includes('|');
  // Moves after '|' are stand-ins, used only when better options run out.
  const ok = split ? all.filter(id => !spare.has(id)) : all, rot = Math.floor(hash(seed) * Math.max(1, ok.length - 1));
  return [...ok.slice(0, 1), ...ok.slice(1).map((_, i, a) => a[(i + rot) % a.length]), ...(split ? all.filter(id => spare.has(id)) : [])].slice(0, n);
};
const WARM = { push: ['arm-circles', 'cat-cow', 'inchworm', 'march-in-place', 'hip-circles'], pull: ['arm-circles', 'cat-cow', 'march-in-place', 'inchworm', 'hip-circles'], lower: ['hip-circles', 'march-in-place', 'cat-cow', 'arm-circles', 'inchworm'], core: ['cat-cow', 'hip-circles', 'arm-circles', 'march-in-place', 'inchworm'], full: ['march-in-place', 'arm-circles', 'hip-circles', 'cat-cow', 'inchworm'], restore: ['march-in-place', 'cat-cow', 'arm-circles', 'hip-circles'] };
const COOL = { push: ['childs-pose', 'cobra', 'hip-flexor-stretch', 'butterfly-stretch', '|', 'cat-cow', 'arm-circles', 'hip-circles'], pull: ['childs-pose', 'cat-cow', 'hip-flexor-stretch', 'hamstring-fold', 'butterfly-stretch', '|', 'arm-circles', 'hip-circles'], lower: ['hip-flexor-stretch', 'butterfly-stretch', 'hamstring-fold', 'childs-pose', '|', 'hip-circles', 'arm-circles'], core: ['cobra', 'childs-pose', 'hip-flexor-stretch', 'butterfly-stretch', '|', 'hip-circles', 'arm-circles'], full: ['hamstring-fold', 'hip-flexor-stretch', 'childs-pose', 'cobra', 'butterfly-stretch', '|', 'hip-circles', 'arm-circles'], restore: ['butterfly-stretch', 'childs-pose', 'hamstring-fold', 'cobra', '|', 'hip-circles', 'arm-circles'] };

// Choose exercises and rounds once per weekly slot, using a week 2 dose, so weeks 1 to 3 are directly comparable.
function structure(kind, ordinal, p, used, seed) {
  const T = p.minutes * 60, m = p.minutes, key = `${seed}|${ordinal}|${kind}`, gentle = kind === 'restore', level = assess(p).level;
  const nW = m <= 10 ? 2 : m <= 20 ? 4 : m <= 30 ? 5 : 6, nC = m <= 10 ? 2 : m <= 20 ? 3 : m <= 30 ? 4 : 5;
  const warm = mobility(WARM[kind], p, nW, key + 'w'), cool = mobility(COOL[kind], p, nC, key + 'c');
  const cardioIds = ['march-in-place', 'jumping-jacks', 'high-knees', 'mountain-climber'].filter(id => allowed(id, p) && EX[id].level <= levels(p).cardio + 1);
  const lively = cardioIds.filter(id => id !== 'march-in-place'), cardio = lively.length ? lively : cardioIds;
  const rot = Math.floor(hash(key + 'f') * cardio.length), nF = gentle ? 3 : m <= 10 ? 1 : p.goal === 'lose' || m >= 45 ? 3 : 2;
  const fin = gentle ? mobility(['hip-flexor-stretch', 'cat-cow', 'butterfly-stretch', 'arm-circles', 'hip-circles', 'childs-pose'], p, nF, key + 'm') : cardio.map((_, i) => cardio[(i + rot) % cardio.length]).slice(0, nF);
  // Fewer than two finisher moves: pair with a march, so she keeps moving.
  if (!gentle && fin.length < nF && !fin.includes('march-in-place')) fin.push('march-in-place');
  if (!gentle && !lively.length && m > 10) fin.push(...mobility(['arm-circles', 'hip-circles'], p, 1, key + 'x'));
  const finR = gentle || m <= 10 ? 1 : m <= 20 ? 1 + (p.goal === 'lose') : m <= 30 ? 2 : p.goal === 'lose' ? 3 : 2;

  let slots = [...KINDS[kind].slots];
  const f = p.focus.filter(x => AREA[x]);
  if (f.length && !gentle) slots.splice(2, 0, AREA[f[ordinal % f.length]]);
  if (f.length > 1 && !gentle) slots.splice(5, 0, AREA[f[(ordinal + 1) % f.length]]);
  const ctx = { today: new Set(), used, gentle }, main = [], sk = gentle ? null : skillEx(p);
  if (sk && slots.slice(0, 4).includes(EX[sk.id].pattern)) { main.push({ id: sk.id, note: `Skill work: ${sk.stage.toLowerCase()}` }); ctx.today.add(sk.id); slots.splice(slots.indexOf(EX[sk.id].pattern), 1); }
  const add = pat => { const id = pick(pat, p, ctx, key + main.length); if (id) { ctx.today.add(id); main.push({ id }); } return id; };
  for (const pat of slots) if (main.length < 8) add(pat) || (pat === 'pull' ? add('core') : pat === 'push' ? add('legs') : add('glutes'));
  for (const pat of ['legs', 'glutes', 'core', 'push', 'pull']) if (main.length < 3) add(pat);

  const rest = clamp({ strength: 45, skills: 40, tone: 30, lose: 25, mobility: 30 }[p.goal] + (level === 1 ? 5 : 0) + (p.preg ? 10 : 0) - (m <= 10 ? 10 : 0) - (gentle ? 10 : 0), 15, 60);
  const s = { kind, warm, cool, fin, finR, rest, main, rounds: 1 };
  const fixed = daySecs(assemble({ ...s, main: [] }, p, 2));
  const share = gentle ? .5 : 1, R = (T - fixed) * share, maxR = gentle ? 2 : level <= 2 ? 3 : 4;
  let best = null;
  for (let n = Math.min(m <= 10 ? 2 : 3, main.length); n <= main.length; n++) for (let r = 1; r <= maxR; r++) {
    const t = r * sum(main.slice(0, n), x => itemTime(item(x.id, p, 2, rest)));
    const cost = Math.abs(t - R) / R * 10 + (r === 1 ? 2.5 : 0) + (r === 2 ? .6 : 0) + (r === 4 ? .5 : 0) + (n > 6 ? .4 * (n - 6) : 0) + (t > R * 1.12 ? 2 : 0);
    if (!best || cost < best.cost) best = { n, r, cost };
  }
  s.main = main.slice(0, best.n); s.rounds = best.r;
  // Small exercise pools (several sensitive areas) are topped up with easy movement, not harder work.
  const short = () => T * 1.02 - daySecs(assemble(s, p, 2));
  if (short() > 480 && gentle) s.finSecs = 60;
  if (short() > 240 && !gentle) { s.finSecs = 90; s.fin = [...new Set([...s.fin, ...['hip-circles', 'arm-circles'].filter(id => allowed(id, p))])]; }
  const round = sum(assemble(s, p, 2).blocks.find(b => /Finisher|flow/.test(b.name)).items, itemTime);
  while (short() > round && s.finR < 12) s.finR++;
  s.main.forEach(x => { used[x.id] = (used[x.id] || 0) + 1; });
  return s;
}

function assemble(s, p, week) {
  const chunks = [], ids = [...s.main];
  while (ids.length) chunks.push(ids.splice(0, ids.length === 4 || (ids.length === 7 && chunks.length) ? 2 : 3));
  const gentle = s.kind === 'restore', still = id => ({ ...item(id, p, week, 5), secs: EX[id].unilateral ? 25 : 30 });
  return { blocks: [
    { name: 'Warm-up', rounds: 1, items: s.warm.map(id => ({ ...still(id), secs: 30 })) },
    ...chunks.map((c, i) => ({ name: gentle ? 'Easy strength' : i ? `Strength ${'ABC'[i]}` : 'Strength', rounds: s.rounds, items: c.map(x => item(x.id, p, gentle ? 1 : week, s.rest, x.note)) })),
    { name: gentle ? 'Mobility flow' : 'Finisher', rounds: s.finR, items: s.fin.map(id => gentle ? { ...still(id), ...(s.finSecs && !EX[id].unilateral && { secs: s.finSecs }) } : { ...item(id, p, week, 15), ...(s.finSecs && id === 'march-in-place' && { secs: s.finSecs + (week === 1 ? 0 : week === 3 ? 10 : 5) }) }) },
    { name: 'Cool-down', rounds: 1, items: s.cool.map(id => ({ ...still(id), rest: 5 })) },
  ].filter(b => b.items.length) };
}

const isStrength = b => /strength/i.test(b.name);
// Nudge rest periods (never the work) until the session lands on the requested time.
function fit(day, minutes) {
  const T = minutes * 60, st = day.blocks.filter(isStrength), off = () => daySecs(day) - T;
  for (let i = 0; i < 14 && Math.abs(off()) > T * .03; i++) {
    const dir = off() > 0 ? -5 : 5, before = Math.abs(off());
    const items = st.flatMap(b => b.items).filter(x => dir > 0 ? x.rest < (day.kind === 'restore' ? 35 : 75) : x.rest > 15);
    if (!items.length) break;
    items.forEach(x => { x.rest += dir; });
    if (Math.abs(off()) > before) { items.forEach(x => { x.rest -= dir; }); break; }
  }
  // Last resort: change the finisher, then the length of the stretches.
  const fin = day.blocks.find(b => b.name === 'Finisher' || b.name === 'Mobility flow');
  while (fin && off() > T * .08 && fin.rounds > 1) fin.rounds--;
  while (fin && off() + sum(fin.items, itemTime) < T * .03) fin.rounds++;
  const soft = day.blocks.filter(b => /Warm|Cool/.test(b.name)).flatMap(b => b.items);
  for (let i = 0; i < 6 && off() < -T * .06; i++) soft.forEach(x => { x.secs += 5; });
  for (let i = 0; i < 3 && off() > T * .08; i++) soft.forEach(x => { x.secs = Math.max(15, x.secs - 5); });
  day.minutes = Math.round(daySecs(day) / 60);
  return day;
}

function cycleNote(p, date) {
  if (p.cycle !== 'yes' || !/^\d{4}-\d\d-\d\d$/.test(p.cycleStart || '') || p.preg) return null;
  const d = (((utc(date) - utc(p.cycleStart)) / 864e5) % 28 + 28) % 28;
  return d < 3 ? 'Your period may be around now. If you want a gentler day, use easier swaps or skip a round. If you feel good, train as planned.'
    : d >= 24 ? 'You may be in the days before your period. If your energy dips, slow down or rest longer. If you feel good, carry on as planned.' : null;
}

export function buildPlan(profile, startISO) {
  const p = norm(profile), seed = [p.age, p.goal, p.focus, p.pushups, p.pullups, p.squats, p.plank, p.skill, p.equipment, p.injuries, p.days, p.minutes].join('/');
  const startDow = new Date(utc(startISO)).getUTCDay();
  const order = [0, 1, 2, 3, 4, 5, 6].map(i => (startDow + i) % 7).filter(d => p.days.includes(d));
  const used = {}, plans = split(p).map((k, i) => structure(k, i, p, used, seed));
  const days = []; let rests = 0;
  for (let index = 0; index < 28; index++) {
    const date = addDays(startISO, index), week = Math.floor(index / 7) + 1, ord = order.indexOf((startDow + index) % 7), note = cycleNote(p, date);
    let day = { index, week, date };
    if (ord >= 0) {
      const s = plans[ord], K = KINDS[s.kind];
      day = { ...day, type: 'workout', kind: s.kind, title: K.titles[(week - 1 + (split(p).slice(0, ord).includes(s.kind) ? 1 : 0)) % 4], focus: K.focus, minutes: 0, intensity: s.kind === 'restore' ? 1 : Math.min(p.preg ? 2 : 3, [1 + (assess(p).level > 1), 2, 3, 2][week - 1]), ...assemble(s, p, week) };
      fit(day, p.minutes);
    } else {
      const recovery = rests++ % 2 === 0, ids = mobility(['childs-pose', 'butterfly-stretch', 'cat-cow', 'hip-flexor-stretch', 'hamstring-fold', 'cobra', '|', 'hip-circles', 'arm-circles'], p, 4, `${seed}r${index}`);
      day = { ...day, type: recovery ? 'recovery' : 'rest', title: recovery ? 'Recover and stretch' : 'Rest day', focus: recovery ? 'Light mobility, if you fancy it' : 'Rest is part of the plan', minutes: 0, intensity: 1,
        blocks: [{ name: 'Easy mobility', rounds: recovery ? 2 : 1, items: ids.map(id => ({ ...item(id, p, week, 5), secs: 40 })) }] };
      day.minutes = Math.round(daySecs(day) / 60);
    }
    if (note) day.note = note;
    days.push(day);
  }
  const title = p.preg ? 'Steady and strong, 28 days' : { lose: 'Stronger and lighter in 28 days', tone: 'Shape your strength in 28 days', strength: 'Build real strength in 28 days', skills: 'Skill builder, 28 days', mobility: 'Move better in 28 days' }[p.goal];
  return { version: 1, start: startISO, weeks: 4, title, days };
}

// ---------- Changes after the plan is made ----------
// Returns the same day object if there is no safe alternative in that direction.
export function swap(day, ex, profile, dir = 'similar') {
  const p = norm(profile), from = EX[ex], L = levels(p);
  if (!from || !day.blocks.some(b => b.items.some(i => i.ex === ex))) return day;
  const inDay = new Set(day.blocks.flatMap(b => b.items.map(i => i.ex)));
  const ok = id => id !== ex && allowed(id, p) && capable(id, p) && !inDay.has(id);
  let to = null;
  if (dir !== 'similar') { const seen = new Set([ex]); for (let id = from[dir]; id && !seen.has(id); id = EX[id][dir]) { if (ok(id)) { to = id; break; } seen.add(id); } }
  if (!to) {
    const pool = Object.keys(EX).filter(id => ok(id) && EX[id].pattern === from.pattern && (dir === 'easier' ? EX[id].level < from.level : dir === 'harder' ? EX[id].level > from.level : EX[id].level <= Math.max(L[from.pattern] + 1, from.level)));
    to = pool.sort((a, b) => Math.abs(EX[a].level - from.level) - Math.abs(EX[b].level - from.level) || (a < b ? -1 : 1))[0];
  }
  if (!to) return day;
  const d = clone(day);
  for (const b of d.blocks) b.items = b.items.map(i => i.ex !== ex ? i : { ...item(to, p, d.week || 1, i.rest), ...(EX[to].pattern === 'mobility' && i.secs && { secs: i.secs }) });
  if (d.type === 'workout') refit(d, day);
  d.minutes = Math.round(daySecs(d) / 60);
  return d;
}
// Keep a changed day close to its earlier length by adjusting strength rests only.
function refit(d, before) {
  const T = daySecs(before), items = d.blocks.filter(isStrength).flatMap(b => b.items);
  for (let i = 0; i < 12; i++) {
    const off = daySecs(d) - T, step = off > 0 ? -5 : 5; if (Math.abs(off) < T * .04) break;
    const can = items.filter(x => step > 0 ? x.rest < 75 : x.rest > 15); if (!can.length) break;
    can.forEach(x => { x.rest += step; });
    if (Math.abs(daySecs(d) - T) >= Math.abs(off)) { can.forEach(x => { x.rest -= step; }); break; }
  }
}

// Applies the most recent rating to every later workout. Call once after each logged session.
export function adapt(plan, log, profile) {
  const rated = arr(log).filter(l => l?.rating), last = rated.at(-1), next = clone(plan);
  if (!last || last.rating === 'right') return next;
  const up = last.rating === 'easy', twice = rated.at(-2)?.rating === last.rating, p = norm(profile);
  next.days = next.days.map(day => {
    const later = last.dayIndex != null ? day.index > last.dayIndex : day.date > last.date;
    if (!later || day.type !== 'workout' || day.kind === 'restore') return day;
    const before = clone(day);
    day.blocks.filter(isStrength).forEach(b => b.items.forEach(i => {
      if (i.reps) i.reps = up ? Math.min(i.ex === 'pull-up' ? 8 : p.preg ? 12 : 24, Math.max(i.reps, i.reps + Math.max(1, Math.round(i.reps * .1)))) : Math.max(Math.min(i.ex === 'pull-up' ? 1 : 3, i.reps), i.reps - Math.max(1, Math.round(i.reps * .15)));
      else if (i.secs) i.secs = up ? Math.max(i.secs, Math.min(p.preg ? 30 : 75, i.secs + 5)) : Math.max(Math.min(10, i.secs), i.secs - 5);
      if (!up) i.rest = Math.min(75, i.rest + 5);
    }));
    if (up) refit(day, before);
    // Two sessions in a row pointing the same way: change the first strength move as well.
    const first = twice && day.blocks.find(isStrength)?.items[0];
    if (first && !first.note?.startsWith('Skill') && !(up && p.care)) {
      const alt = EX[first.ex][up ? 'harder' : 'easier'];
      if (alt && EX[alt].level <= levels(p)[EX[alt].pattern] + 1) day = swap(day, first.ex, profile, up ? 'harder' : 'easier');
    }
    day.minutes = Math.round(daySecs(day) / 60);
    return day;
  });
  return next;
}
