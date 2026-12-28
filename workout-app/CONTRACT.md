# Kalos: build contract
A free, paywall-free women's calisthenics web app (name: *kalos* "beauty" + *sthenos* "strength" = calisthenics). Flow: long personalised quiz -> plan-building screen -> results summary -> 28-day plan app with guided 3D workout player. Inspired by the FORMAT of quiz-led fitness apps such as BetterMe; all copy, art and branding are original. Never use BetterMe's name, text or assets in the app.

Hard rules: vanilla ES modules, no build, no npm deps, relative paths. Runs as a claude.ai artifact: strict CSP, no remote images, no alert/confirm/prompt, no window.open, no service worker, no vibration/camera reliance. Google Fonts OK. No emoji as icons (inline SVG). No paywall, pricing, email gate, countdown, fake testimonials, invented statistics or invented user counts. No body shaming. Works at 360px through desktop, light and dark, prefers-reduced-motion, keyboard, 44px targets, text >=13px.

## Files and owners
- base (done, do not restructure): `index.html`, `css/base.css`, `js/main.js`, `js/store.js`, `js/ui.js`
- ENGINE: `js/exercises.js`, `js/quizdata.js`, `js/plan.js`, `tests/plan.test.mjs` (node --test)
- QUIZ: `js/quiz.js`, `css/quiz.css`
- APP: `js/app.js`, `js/player.js`, `css/app.css`
- ART: `tools/blender/*`, `img/ex/<id>.webp` (animated loop, 480x480, transparent), `img/ex/<id>-still.webp` (static), `img/art/*.webp`

## Views
`main.js` calls `renderQuiz(root, {profile, onDone(profile)})` from quiz.js, and `renderApp(root, {onRetake()})` from app.js. Each returns an optional cleanup function.

## Profile (quiz answers; keys are question ids)
{ name?, age:number, goal:'lose'|'tone'|'strength'|'skills'|'mobility', goals2:[], bodyNow:'slim'|'average'|'curvy'|'full', bodyGoal:'toned'|'defined'|'strong'|'comfortable', focus:['arms','back','core','glutes','legs','full'], experience:'never'|'some'|'regular', pushups:'0'|'1-5'|'6-15'|'16+', pullups:'0'|'1-3'|'4+', squats:'<10'|'10-25'|'25+', plank:'<20'|'20-60'|'60+', activity:'sitting'|'mixed'|'feet', energy, sleep, stress, water, food habits..., injuries:['knees','back','wrists','shoulders','none'], pelvic:'none'|'pregnant'|'postpartum'|'pelvicfloor', cycle:'yes'|'no'|'na' (opt-in cycle-aware intensity), cycleStart?:'YYYY-MM-DD', skill:'pushup'|'pullup'|'handstand'|'lsit'|'pistol'|'none', equipment:['none','chair','bar','bands'...], place, minutes:10|20|30|45, days:[0..6] (0=Sunday, weekdays), time:'morning'|'midday'|'evening'|'any', units:'metric'|'imperial', heightCm:number, weightKg:number, targetKg?:number, event?, eventDate?, motivation... }

## quizdata.js
`export const SECTIONS=[{id,title}]`; `export const STEPS=[...]` ordered; each step:
{ id, section, kind:'single'|'multi'|'body'|'focus'|'number'|'measure'|'days'|'date'|'text'|'scale'|'info'|'summary', title, sub?, why? (short reason we ask), options?:[{value,label,hint?,icon?}], exclusive?:'none' (multi), optional?:bool, min?,max?, img?, showIf?:(profile)=>bool, validate?:(value,profile)=>string|null (error), body?:(profile)=>({title,text,points?}) for info screens }
About 32-38 steps, incl. ~5 'info' interstitials which respond to the user's own answers, and a final 'summary'. measure steps: ids `height`,`weight`,`target` write heightCm/weightKg/targetKg. `icon` is a key of ICONS in ui.js, `img` a path under img/.

## exercises.js
`export const EXERCISES={id:{id,name,pattern:'push'|'pull'|'legs'|'glutes'|'core'|'cardio'|'mobility',areas:[...focus areas],level:1..5,type:'reps'|'time',equip:[],impact:'low'|'high',stress:['knees'|'wrists'|'back'|'shoulders'],pelvicSafe:bool,unilateral:bool,easier:id|null,harder:id|null,cues:[3 short strings],mistake,breath,secPerRep}}`
IDs (exactly these 42, all get artwork):
MOBILITY: arm-circles cat-cow hip-circles inchworm childs-pose cobra hamstring-fold hip-flexor-stretch butterfly-stretch
CARDIO: march-in-place jumping-jacks high-knees mountain-climber
PUSH: wall-push-up incline-push-up knee-push-up push-up pike-push-up chair-dip shoulder-tap
PULL: superman reverse-snow-angel table-row dead-hang pull-up
LEGS: chair-squat squat sumo-squat reverse-lunge split-squat wall-sit jump-squat calf-raise
GLUTES: glute-bridge single-leg-bridge donkey-kick fire-hydrant
CORE: dead-bug bird-dog plank side-plank hollow-hold

## plan.js (pure, deterministic, no DOM)
- `assess(profile)` -> {level:1..5, levelName, scores:{push,pull,legs,core,mobility} 0-100, bmi, bmiNote, bmr, tdee, waterMl, proteinG, notes:[strings], needsClearance:bool}
- `projectWeight(profile)` -> null | {points:[{week,kg}], weeks, ratePerWeek}  (null unless goal weight is given, safe and lower; never suggest target BMI <18.5; <=0.7%/week tapering)
- `buildPlan(profile, startISO)` -> {version:1, start:'YYYY-MM-DD', weeks:4, title, days:[28 x {index, week 1-4, date, type:'workout'|'recovery'|'rest', title, focus, minutes, intensity 1-3, blocks:[{name:'Warm-up'|'Strength'|'Finisher'|'Cool-down'|..., rounds, items:[{ex:id, reps?|secs?, rest, side?:bool, note?}]}]}]}; honours days, minutes (within ±15%), equipment, injuries, pelvic, level; progressive overload over weeks 1-3, week 4 consolidates; skill path woven in.
- `flatten(day)` -> ordered player steps [{ex, block, round, rounds, set label, reps?, secs, side?:'left'|'right', restAfter}] (reps steps include estimated secs)
- `estimateMinutes(day)`, `swap(day, ex, profile, dir:'easier'|'harder'|'similar')` -> new day
- `adapt(plan, log, profile)` -> new plan: after a session rated 'easy'|'right'|'hard' nudges upcoming days
- `skillPath(profile)` -> {id,name,stages:[{name, ex, target, done:bool}], current}

## store.js (done)
`store.get()` -> {profile, plan, log, weights, settings}; `store.set(patch)`; `store.reset()`; `store.on(fn)` -> unsub; `await store.ready`.
log entries: {id, date:'YYYY-MM-DD', dayIndex, title, minutes, exercises:n, kcal?, rating, ts}. weights: [{date,kg}]. Local dates only: use `todayISO()` from store.js, never toISOString.

## ui.js (done)
`h(tag, props, ...children)`, `icon(name)`, `ICONS`, `exImg(id,{still})`, `toast(msg)`, `sheet({title, body, actions})` -> close(), `esc`.
