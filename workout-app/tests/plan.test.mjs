import test from 'node:test';
import assert from 'node:assert/strict';
import { EXERCISES as EX } from '../js/exercises.js';
import { STEPS, SECTIONS } from '../js/quizdata.js';
import { ICONS } from '../js/ui.js';
import { assess, projectWeight, buildPlan, flatten, estimateMinutes, swap, adapt, skillPath } from '../js/plan.js';

const START = '2026-12-30';
const base = { age: 29, goal: 'tone', focus: ['glutes'], experience: 'some', pushups: '1-5', pullups: '0', squats: '10-25', plank: '20-60', activity: 'mixed', injuries: ['none'], pelvic: 'none', skill: 'pushup', equipment: ['chair'], minutes: 20, days: [1, 3, 5], heightCm: 167, weightKg: 68 };
const FIT = [
  { experience: 'never', pushups: '0', pullups: '0', squats: '<10', plank: '<20' },
  { experience: 'some', pushups: '1-5', pullups: '0', squats: '10-25', plank: '20-60' },
  { experience: 'regular', pushups: '16+', pullups: '4+', squats: '25+', plank: '60+' },
];
function* sweep() {
  let n = 0;
  const pick = a => a[(n = (n * 7 + 3) % 1000003) % a.length];
  for (const fit of FIT) for (const minutes of [10, 20, 30, 45]) for (const pelvic of ['none', 'pregnant', 'postpartum', 'pelvicfloor'])
    for (const injuries of [['none'], ['knees'], ['back'], ['wrists'], ['shoulders'], ['knees', 'wrists'], ['knees', 'back', 'wrists', 'shoulders']])
      for (const equipment of [['none'], ['chair', 'bands'], ['chair', 'table', 'bar']])
        for (const goal of ['lose', 'tone', 'strength', 'skills', 'mobility'])
          yield { ...base, ...fit, minutes, pelvic, injuries, equipment, goal, days: pick([[2], [1, 4], [1, 3, 5], [0, 2, 4, 6], [1, 2, 3, 4, 5], [1, 2, 3, 4, 5, 6], [0, 1, 2, 3, 4, 5, 6]]), focus: pick([['glutes'], ['arms', 'core'], ['full'], ['back'], ['legs', 'glutes', 'core']]), skill: pick(['pushup', 'pullup', 'handstand', 'lsit', 'pistol', 'none']), age: pick([15, 24, 38, 52, 70]), weightKg: pick([50, 68, 110]) };
}
const safe = (id, p) => {
  const x = EX[id]; assert.ok(x, id);
  const why = `${id} for ${JSON.stringify(p)}`;
  assert.ok(x.equip.every(e => p.equipment.includes(e)), `equipment ${why}`);
  assert.ok(!x.stress.some(s => p.injuries.includes(s)), `injury ${why}`);
  if (p.pelvic !== 'none') assert.ok(x.pelvicSafe && x.impact === 'low', `pelvic ${why}`);
  if (p.pelvic === 'pregnant') assert.ok(!['superman', 'reverse-snow-angel', 'cobra', 'glute-bridge', 'single-leg-bridge', 'dead-bug', 'hollow-hold', 'plank', 'jump-squat', 'jumping-jacks', 'high-knees', 'mountain-climber'].includes(id), `pregnancy ${why}`);
  if (p.injuries.includes('knees')) assert.equal(x.impact, 'low');
};

test('exercise library is complete and linked', () => {
  assert.equal(Object.keys(EX).length, 42);
  for (const x of Object.values(EX)) {
    assert.equal(x.cues.length, 3); assert.ok(x.mistake && x.breath && x.secPerRep > 0);
    for (const k of ['easier', 'harder']) if (x[k]) assert.ok(EX[x[k]], `${x.id}.${k}`);
    if (x.impact === 'high') assert.ok(!x.pelvicSafe && !x.pregnancySafe);
    if (x.pregnancySafe) assert.ok(x.pelvicSafe, x.id);
  }
});

test('sweep: safety, timing, calendar, progression', () => {
  let count = 0;
  for (const p of sweep()) {
    count++;
    const plan = buildPlan(p, START), who = JSON.stringify(p);
    assert.equal(plan.days.length, 28);
    plan.days.forEach((d, i) => {
      assert.equal(d.index, i); assert.equal(d.week, Math.floor(i / 7) + 1);
      const dow = new Date(`${d.date}T12:00:00Z`).getUTCDay();
      assert.equal(d.type === 'workout', p.days.includes(dow), who);
      assert.ok(d.title && d.focus && d.intensity >= 1 && d.intensity <= 3);
      for (const b of d.blocks) { assert.ok(b.rounds >= 1 && b.rounds <= 14 && b.items.length, `${b.name} x${b.rounds} ${who}`); for (const it of b.items) { safe(it.ex, p); assert.ok((it.reps > 0) !== (it.secs > 0)); assert.ok(it.rest >= 0); } }
      if (d.type === 'workout') {
        const m = estimateMinutes(d);
        assert.ok(Math.abs(m - p.minutes) <= p.minutes * .15, `${m} min of ${p.minutes}: ${d.kind} wk${d.week} ${who}`);
        assert.equal(d.blocks[0].name, 'Warm-up'); assert.equal(d.blocks.at(-1).name, 'Cool-down');
        if (d.kind !== 'restore') assert.ok(d.blocks.some(b => b.name === 'Strength') && d.blocks.some(b => b.name === 'Finisher'));
        assert.ok(new Set(d.blocks.filter(b => /strength/i.test(b.name)).flatMap(b => b.items.map(x => x.ex))).size >= 1);
      }
    });
    const vol = d => d.blocks.filter(b => /^Strength/.test(b.name)).reduce((t, b) => t + b.rounds * b.items.reduce((s, x) => s + (x.reps || x.secs), 0), 0);
    for (const d of plan.days.slice(0, 7)) if (d.type === 'workout' && d.kind !== 'restore') {
      const v = [0, 7, 14, 21].map(o => vol(plan.days[d.index + o]));
      assert.ok(v[0] < v[1], who); assert.ok(p.pelvic === 'pregnant' ? v[1] <= v[2] : v[1] < v[2], who); assert.ok(v[3] <= v[2], who);
    }
  }
  assert.ok(count > 1000);
});

test('deterministic, calendar-safe, starts on the given day', () => {
  assert.deepEqual(buildPlan(base, START), buildPlan(structuredClone(base), START));
  const p = buildPlan(base, '2026-02-20');
  assert.equal(p.days[0].date, '2026-02-20'); assert.equal(p.days[9].date, '2026-03-01');
  assert.equal(buildPlan({}, START).days.length, 28);
});

test('days differ from each other in a week', () => {
  const d = buildPlan({ ...base, days: [1, 2, 3, 4, 5] }, START).days.slice(0, 7).filter(x => x.type === 'workout');
  assert.equal(new Set(d.map(x => x.kind)).size, 5);
  assert.equal(new Set(d.map(x => x.blocks.filter(b => /^Strength/.test(b.name)).flatMap(b => b.items.map(i => i.ex)).join())).size, 5);
  const w = buildPlan({ ...base, days: [0, 1, 2, 3, 4, 5, 6] }, START).days.slice(0, 7);
  assert.equal(w.filter(x => x.kind === 'restore').length, 2);
});

test('ability limits: no push-ups or pull-ups before she has one', () => {
  const p = { ...base, ...FIT[0], skill: 'pullup', equipment: ['bar', 'chair', 'table'] };
  const ids = buildPlan(p, START).days.flatMap(d => d.blocks.flatMap(b => b.items.map(i => i.ex)));
  assert.ok(!ids.includes('push-up') && !ids.includes('pull-up') && !ids.includes('jump-squat'));
  assert.ok(buildPlan({ ...base, ...FIT[2], equipment: ['bar'], skill: 'pullup' }, START).days.some(d => d.blocks.some(b => b.items.some(i => i.ex === 'pull-up' && /Skill/.test(i.note)))));
});

test('weight projection is only given when safe', () => {
  const t = x => projectWeight({ ...base, goal: 'lose', ...x });
  assert.equal(t({}), null); assert.equal(t({ targetKg: 45 }), null); assert.equal(t({ targetKg: 70 }), null);
  assert.equal(t({ targetKg: 60, age: 17 }), null); assert.equal(t({ targetKg: 60, pelvic: 'pregnant' }), null);
  for (const [weightKg, targetKg] of [[68, 60], [150, 70], [55, 54.9], [68, 52]]) {
    const r = t({ weightKg, targetKg });
    assert.equal(r.points[0].kg, weightKg); assert.equal(r.points.at(-1).kg, targetKg); assert.ok(r.ratePerWeek >= 0);
    r.points.slice(1).forEach((q, i) => { const drop = r.points[i].kg - q.kg; assert.ok(drop > 0 && drop <= r.points[i].kg * .007); });
  }
});

test('assessment', () => {
  for (const p of sweep()) {
    const a = assess(p);
    assert.ok(a.level >= 1 && a.level <= 5 && a.levelName && a.notes.length);
    for (const k of ['bmi', 'bmr', 'tdee', 'waterMl', 'proteinG', ...[]]) assert.ok(Number.isFinite(a[k]), k);
    for (const s of Object.values(a.scores)) assert.ok(s >= 0 && s <= 100);
    if (p.pelvic === 'pregnant') assert.ok(a.needsClearance && /clearance/.test(a.notes[0]));
  }
  assert.ok(assess({ ...base, ...FIT[2] }).level > assess({ ...base, ...FIT[0] }).level);
  assert.equal(assess({ ...base, ...FIT[0] }).level, 1);
});

test('flatten matches the estimate and expands sides and rounds', () => {
  const d = buildPlan(base, START).days.find(x => x.type === 'workout'), f = flatten(d);
  assert.equal(f.length, d.blocks.reduce((t, b) => t + b.rounds * b.items.reduce((s, i) => s + (i.side ? 2 : 1), 0), 0));
  assert.ok(Math.abs(f.reduce((t, s) => t + s.secs + s.restAfter, 0) / 60 - estimateMinutes(d)) < .1);
  assert.equal(f.at(-1).restAfter, 0); assert.ok(f.every(s => s.secs > 0));
  f.forEach((s, i) => { if (s.side === 'left') assert.equal(f[i + 1].side, 'right'); });
});

test('swap stays safe and does not mutate', () => {
  let n = 0;
  for (const p of sweep()) {
    if (n++ % 9) continue;
    const day = buildPlan(p, START).days.find(d => d.type === 'workout'), copy = structuredClone(day);
    for (const it of day.blocks.flatMap(b => b.items)) for (const dir of ['easier', 'harder', 'similar']) {
      const r = swap(day, it.ex, p, dir);
      if (r === day) continue;
      assert.ok(!r.blocks.some(b => b.items.some(i => i.ex === it.ex)));
      r.blocks.forEach(b => b.items.forEach(i => safe(i.ex, p)));
    }
    assert.deepEqual(day, copy);
  }
});

test('adapt nudges only later days', () => {
  const plan = buildPlan(base, START), day = plan.days.find(d => d.type === 'workout'), copy = structuredClone(plan);
  const reps = (pl, i) => pl.days.slice(i).flatMap(d => d.blocks.filter(b => /^Strength/.test(b.name)).flatMap(b => b.items)).reduce((t, i) => t + (i.reps || i.secs), 0);
  const e = [{ dayIndex: day.index, date: day.date, rating: 'easy' }], hard = [{ ...e[0], rating: 'hard' }];
  assert.ok(reps(adapt(plan, e, base), day.index + 1) > reps(plan, day.index + 1));
  assert.ok(reps(adapt(plan, hard, base), day.index + 1) < reps(plan, day.index + 1));
  assert.deepEqual(adapt(plan, [{ ...e[0], rating: 'right' }], base), plan);
  assert.deepEqual(adapt(plan, e, base).days.slice(0, day.index + 1), plan.days.slice(0, day.index + 1));
  assert.deepEqual(plan, copy);
  for (const p of sweep()) {
    if (p.minutes !== 20) continue;
    let q = buildPlan(p, START); const log = [];
    for (const rating of ['easy', 'easy', 'easy', 'hard', 'hard', 'hard']) { log.push({ dayIndex: 0, rating }); q = adapt(q, log, p); }
    q.days.forEach(d => d.blocks.forEach(b => b.items.forEach(i => { safe(i.ex, p); assert.ok((i.reps || i.secs) > 0); })));
    q.days.forEach(d => d.type === 'workout' && assert.ok(estimateMinutes(d) < p.minutes * 1.45, `${estimateMinutes(d)}`));
  }
});

test('cycle notes are suggestions and leave the work unchanged', () => {
  const a = buildPlan(base, START), b = buildPlan({ ...base, cycle: 'yes', cycleStart: '2026-12-20' }, START);
  const noted = b.days.filter(d => d.note); assert.equal(noted.length, 7);
  b.days.forEach(d => delete d.note); assert.deepEqual(a, b);
});

test('skill paths', () => {
  for (const p of sweep()) { const s = skillPath(p); assert.ok(s.stages[s.current]); s.stages.forEach(x => { assert.ok(EX[x.ex] && x.name && x.target); if (p.pelvic === 'pregnant') assert.ok(EX[x.ex].pregnancySafe); }); }
});

test('quiz data is coherent and never offers loss when it should not', () => {
  const secs = new Set(SECTIONS.map(s => s.id)), profiles = [base, { ...base, age: 15 }, { ...base, pelvic: 'pregnant' }, { ...base, goal: 'lose' }, {}];
  for (const p of profiles) {
    const seen = STEPS.filter(s => !s.showIf || s.showIf(p));
    assert.equal(new Set(seen.map(s => s.id)).size, seen.length, 'unique visible ids');
    for (const s of seen) {
      assert.ok(secs.has(s.section) && s.title && s.kind);
      if (s.body) { const b = s.body(p); assert.ok(b.title && b.text && !/undefined|NaN/.test(JSON.stringify(b))); }
      for (const x of s.options || []) { assert.ok(x.label); if (x.icon) assert.ok(ICONS[x.icon], x.icon); }
    }
  }
  const vis = p => STEPS.filter(s => !s.showIf || s.showIf(p));
  for (const p of [{ ...base, age: 15, goal: 'lose' }, { ...base, pelvic: 'pregnant', goal: 'lose' }]) {
    assert.ok(!vis(p).find(s => s.id === 'goal').options.some(x => x.value === 'lose')); assert.ok(!vis(p).some(s => s.id === 'target'));
  }
  const target = STEPS.find(s => s.id === 'target');
  assert.ok(target.showIf({ ...base, goal: 'lose' })); assert.ok(target.validate(45, base)); assert.equal(target.validate(60, base), null);
  assert.equal(STEPS.filter(s => s.kind === 'info').length, 5); assert.equal(STEPS.at(-1).kind, 'summary');
});
