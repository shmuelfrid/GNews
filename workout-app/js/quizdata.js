// Quiz content. Two steps share the id `goal` and are mutually exclusive through showIf, so weight loss
// is never offered to under-18s or during pregnancy.
export const SECTIONS = [
  { id: 'you', title: 'About you' }, { id: 'goals', title: 'Your goals' }, { id: 'strength', title: 'Your strength' },
  { id: 'life', title: 'Your days' }, { id: 'fuel', title: 'Your food' }, { id: 'care', title: 'Your body' }, { id: 'plan', title: 'Your plan' },
];
const o = (value, label, icon, hint, img) => ({ value, label, ...(hint && { hint }), ...(icon && { icon }), ...(img && { img }) });
const has = (p, k, v) => (p[k] || []).includes(v);
const minor = p => (p.age ? p.age < 18 : p.ageRange === 'under18');
const pregnant = p => p.pelvic === 'pregnant';
const noLoss = p => minor(p) || pregnant(p);
const bmi = p => p.weightKg && p.heightCm ? p.weightKg / (p.heightCm / 100) ** 2 : null;
const floorKg = p => Math.ceil(18.5 * (p.heightCm / 100) ** 2 * 10) / 10;
const fmtKg = (kg, p) => p.units === 'imperial' ? `${Math.ceil(kg * 2.20462)} lb` : `${kg} kg`;
const list = a => a.length < 2 ? a.join('') : `${a.slice(0, -1).join(', ')} and ${a.at(-1)}`;
export function daysUntil(iso, now = new Date()) {
  const [y, m, d] = String(iso).split('-').map(Number);
  return Math.round((Date.UTC(y, m - 1, d) - Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())) / 864e5);
}

const GOALS = [
  o('lose', 'Lose weight', 'scale', 'Gently, while building strength'), o('tone', 'Feel firmer and more toned', 'star', 'Build muscle you can see and use'),
  o('strength', 'Get properly strong', 'strength', 'Push, pull and lift your own body'), o('skills', 'Learn calisthenics skills', 'skill', 'Pull-ups, handstands and more'),
  o('mobility', 'Move better and feel good', 'stretch', 'Less stiffness, better posture'),
];

export const STEPS = [
  { id: 'ageRange', section: 'you', kind: 'single', title: 'Your calisthenics plan starts with your age', sub: 'Strength work suits every decade. We just pace it differently.', img: 'ex/side-plank-still.webp',
    options: [o('under18', 'Under 18'), o('18-29', '18 to 29'), o('30-39', '30 to 39'), o('40-49', '40 to 49'), o('50+', '50 or over')] },
  { id: 'age', section: 'you', kind: 'number', title: 'And your exact age?', why: 'Age sets your starting pace, recovery and energy estimate.', min: 13, max: 95,
    validate: v => !(v >= 13) ? 'Kalos is made for ages 13 and up.' : v > 95 ? 'Please enter an age up to 95.' : null },
  { id: 'experience', section: 'you', kind: 'single', title: 'Have you tried calisthenics before?', sub: 'Push-ups, squats and planks all count.',
    options: [o('never', 'It is new to me', 'leaf', 'We start with the foundations'), o('some', 'A little, on and off', 'wave', 'You know the basic moves'), o('regular', 'Yes, I train regularly', 'bolt', 'You are ready to progress')] },
  { id: 'pelvic', section: 'you', kind: 'single', title: 'Do any of these apply to you right now?', sub: 'This changes which exercises are right for you.', why: 'Pregnancy, recovery after birth and pelvic floor symptoms all call for different exercise choices, so we ask first.',
    options: [o('none', 'None of these', 'check'), o('pregnant', 'I am pregnant', 'heart'), o('postpartum', 'I gave birth in the past year', 'leaf'), o('pelvicfloor', 'I have pelvic floor symptoms', 'shield', 'Such as leaking, heaviness or pressure')] },

  { id: 'goal', section: 'goals', kind: 'single', title: 'What is your main goal?', sub: 'Pick the one that matters most right now.', options: GOALS, showIf: p => !noLoss(p) },
  { id: 'goal', section: 'goals', kind: 'single', title: 'What is your main goal?', sub: 'Pick the one that matters most right now.', options: GOALS.slice(1), showIf: noLoss },
  { id: 'goals2', section: 'goals', kind: 'multi', optional: true, title: 'What else would you love to get out of this?', sub: 'Choose as many as you like.',
    options: [o('posture', 'Stand taller', 'user'), o('energy', 'More daily energy', 'bolt'), o('stress', 'Less stress', 'leaf'), o('sleep', 'Better sleep', 'moon'), o('confidence', 'Feel confident in my body', 'smile'), o('habit', 'A routine that sticks', 'calendar')] },
  { id: 'info-why', section: 'goals', kind: 'info', title: 'Your body is the equipment', img: 'ex/push-up-still.webp', body: p => ({
    title: p.experience === 'regular' ? 'You already have a base. Let us build on it.' : 'Your body is all the gym you need',
    text: {
      lose: 'Strength training helps you keep muscle while you lose weight. Food intake drives most of the change on the scale, and training shapes how strong you feel along the way.',
      strength: 'Muscles respond to challenge, whether it comes from a barbell or your own body. The key is to make each move a little harder as you adapt.',
      skills: 'Big skills are built from small ones. Pull-ups and handstands start with holds, partial moves and steady practice, all of which your plan can include.',
      mobility: 'Strength through a full, comfortable range helps you control the movement you gain. Your plan pairs stretching with gentle strength.',
    }[p.goal] || 'What people call toning is building muscle and letting it show. Bodyweight training does the building when it gets harder over time.',
    points: [p.experience === 'never' ? 'Every move has an easier version to start from' : 'Every move has a harder version to grow into', 'Weeks 1 to 3 build up, week 4 lets you consolidate', 'Balanced work for your whole body'] }) },
  { id: 'bodyNow', section: 'goals', kind: 'body', title: 'Which is closest to your body today?', sub: 'No wrong answer. This is only a starting point.',
    options: [o('slim', 'Slim'), o('average', 'Medium'), o('curvy', 'Curvy'), o('full', 'Full-figured')] },
  { id: 'bodyGoal', section: 'goals', kind: 'body', title: 'What does strong look like for you?', sub: 'Bodies respond differently to training. Choose the direction that excites you.',
    options: [o('toned', 'Lightly toned', null, 'Firm and energised'), o('defined', 'Defined', null, 'Visible muscle shape'), o('strong', 'Powerful', null, 'Athletic and capable'), o('comfortable', 'At home in my body', null, 'Feeling good comes first')] },
  { id: 'focus', section: 'goals', kind: 'focus', title: 'Where would you like extra focus?', sub: 'Choose one or more. We still train your whole body.', why: 'Focus areas get extra exercises each week. You cannot choose where your body loses fat, but you can choose which muscles you strengthen.',
    options: [o('arms', 'Arms and chest'), o('back', 'Back and posture'), o('core', 'Core'), o('glutes', 'Glutes'), o('legs', 'Legs'), o('full', 'Whole body')] },
  { id: 'lastBest', section: 'goals', kind: 'single', title: 'When did you last feel at your best?', sub: 'In your body, on your own terms.',
    options: [o('now', 'I feel good now', 'sun'), o('year', 'Within the past year', 'calendar'), o('years', 'One to three years ago', 'clock'), o('long', 'More than three years ago', 'leaf'), o('notyet', 'I think it is still ahead of me', 'star')] },

  { id: 'weightTrend', section: 'goals', kind: 'single', title: 'How does your weight usually behave?', sub: 'It helps us suggest what to track.', showIf: p => !noLoss(p),
    options: [o('gains', 'Goes up easily, slow to come down', 'chart'), o('swings', 'Moves up and down easily', 'wave'), o('hardgain', 'Hard for me to gain', 'leaf'), o('stable', 'Stays about the same', 'scale')] },

  { id: 'frequency', section: 'strength', kind: 'single', title: 'How often do you work out at the moment?', options: [o('most', 'Almost every day', 'flame'), o('weekly', 'Once or twice a week', 'calendar'), o('monthly', 'Once or twice a month', 'clock'), o('rarely', 'Hardly ever right now', 'leaf')] },
  { id: 'pushups', section: 'strength', kind: 'single', title: 'How many full push-ups can you do in a row?', sub: 'From your toes, with good form. Zero is a very common place to start.', img: 'ex/push-up-still.webp',
    options: [o('0', 'None yet'), o('1-5', '1 to 5'), o('6-15', '6 to 15'), o('16+', '16 or more')] },
  { id: 'squats', section: 'strength', kind: 'single', title: 'How many squats before you need a break?', img: 'ex/squat-still.webp', options: [o('<10', 'Fewer than 10'), o('10-25', '10 to 25'), o('25+', 'More than 25')] },
  { id: 'plank', section: 'strength', kind: 'single', title: 'How long can you hold a plank?', sub: 'A rough guess is fine.', img: 'ex/plank-still.webp', options: [o('<20', 'Under 20 seconds'), o('20-60', '20 to 60 seconds'), o('60+', 'Over a minute')] },
  { id: 'pullups', section: 'strength', kind: 'single', title: 'And pull-ups?', sub: 'One of the hardest bodyweight moves there is.', img: 'ex/pull-up-still.webp', options: [o('0', 'None yet'), o('1-3', '1 to 3'), o('4+', '4 or more')] },
  { id: 'flexibility', section: 'strength', kind: 'single', title: 'How flexible do you feel?', sub: 'Think of reaching for your toes with soft knees.', img: 'ex/hamstring-fold-still.webp', options: [o('good', 'Quite flexible', 'stretch'), o('learning', 'Getting there', 'wave'), o('stiff', 'Pretty stiff', 'desk'), o('unsure', 'I am not sure', 'info')] },
  { id: 'stairs', section: 'strength', kind: 'single', title: 'How do a few flights of stairs feel?', options: [o('easy', 'Fine, I could keep going', 'bolt'), o('one', 'One flight is fine, then I notice it', 'smile'), o('puffed', 'I get a little out of breath', 'wave'), o('hard', 'I get very out of breath', 'heart')] },
  { id: 'info-level', section: 'strength', kind: 'info', title: 'Your starting point', img: 'ex/incline-push-up-still.webp', body: p => ({
    title: { '0': 'Zero push-ups is a starting line', '1-5': 'You already have real push-ups', '6-15': 'That is solid pushing strength', '16+': 'Your pushing strength is excellent' }[p.pushups] || 'We have found your starting point',
    text: { '0': 'You will begin with your hands raised, where your body is lighter to push, and move lower as you get stronger.', '1-5': 'We will mix a few full reps with easier versions, so you can collect more good practice without grinding.', '6-15': 'You are ready for full push-ups in your sets, with extra control and reps week by week.', '16+': 'More of the same will not challenge you for long, so we move towards harder angles.' }[p.pushups] || 'We match each move to your strength.',
    points: [p.squats === '<10' ? 'Legs: supported squats and steady reps' : p.squats === '25+' ? 'Legs: harder, often single-leg work' : 'Legs: squats with growing variety',
      p.plank === '<20' ? 'Core: short, high-quality work' : p.plank === '60+' ? 'Core: tougher positions, not just longer holds' : 'Core: holds that build gradually',
      p.pullups === '0' || !p.pullups ? 'Back: pulling basics first' : 'Back: pull-ups when you have a bar'] }) },

  { id: 'activity', section: 'life', kind: 'single', title: 'What does a typical day look like?', options: [o('sitting', 'Mostly sitting', 'desk'), o('mixed', 'A mix of sitting and moving', 'walk'), o('feet', 'On my feet most of the day', 'bolt')] },
  { id: 'workday', section: 'life', kind: 'single', title: 'What are your working hours like?', options: [o('office', 'Regular daytime hours', 'desk'), o('flexible', 'Flexible', 'swap'), o('nights', 'Nights or changing shifts', 'moon'), o('notworking', 'Not working at the moment', 'house')] },
  { id: 'walks', section: 'life', kind: 'single', title: 'How often do you go for a walk?', options: [o('daily', 'Almost every day', 'walk'), o('some', 'A few times a week', 'walk'), o('weekly', 'Once or twice a week', 'walk'), o('rarely', 'Rarely', 'leaf')] },
  { id: 'energy', section: 'life', kind: 'single', title: 'How is your energy through the day?', options: [o('steady', 'Fairly steady', 'sun'), o('dip', 'I dip in the afternoon', 'wave'), o('lowmorning', 'Mornings are hard', 'moon'), o('low', 'Low most of the time', 'leaf')] },
  { id: 'sleep', section: 'life', kind: 'single', title: 'How much do you usually sleep?', options: [o('<6', 'Less than 6 hours', 'moon'), o('6-7', '6 to 7 hours', 'moon'), o('7-8', '7 to 8 hours', 'moon'), o('8+', 'More than 8 hours', 'moon')] },
  { id: 'stress', section: 'life', kind: 'single', title: 'How stressed have you felt lately?', options: [o('low', 'Calm, mostly', 'leaf'), o('medium', 'Up and down', 'wave'), o('high', 'A lot, most days', 'bolt')] },
  { id: 'water', section: 'life', kind: 'single', title: 'How much water do you drink a day?', options: [o('<3', 'Fewer than 3 glasses', 'drop'), o('3-6', '3 to 6 glasses', 'drop'), o('7+', '7 glasses or more', 'drop'), o('other', 'Mostly tea, coffee or other drinks', 'drop')] },
  { id: 'barriers', section: 'life', kind: 'multi', exclusive: 'none', title: 'What has got in the way before?', sub: 'Most plans fail people, not the other way round.',
    options: [o('time', 'Not enough time', 'clock'), o('motivation', 'Motivation faded', 'flame'), o('boring', 'It got boring', 'swap'), o('hard', 'It was too hard', 'strength'), o('results', 'I did not see results', 'chart'), o('unsure', 'I was not sure what to do', 'info'), o('none', 'Nothing in particular', 'check')] },
  { id: 'lifeEvents', section: 'life', kind: 'multi', exclusive: 'none', title: 'Has life made it harder to look after yourself lately?', sub: 'Share only what you want to.', options: [o('work', 'Work pressure', 'desk'), o('family', 'A busy family life', 'house'), o('relationship', 'A breakup or big change', 'heart'), o('body', 'Changes in my body', 'user'), o('money', 'Money worries', 'scale'), o('other', 'Something else', 'wave'), o('none', 'Not really', 'check')] },

  { id: 'breakfast', section: 'fuel', kind: 'single', title: 'When do you usually eat breakfast?', options: [o('early', 'Before 8', 'sun'), o('mid', 'Between 8 and 10', 'clock'), o('late', 'After 10', 'food'), o('skip', 'I skip it', 'none')] },
  { id: 'lunch', section: 'fuel', kind: 'single', title: 'And lunch?', options: [o('early', 'Before 12', 'sun'), o('mid', 'Between 12 and 2', 'clock'), o('late', 'After 2', 'food'), o('skip', 'I skip it', 'none')] },
  { id: 'dinner', section: 'fuel', kind: 'single', title: 'When is dinner?', options: [o('early', 'Before 6', 'sun'), o('mid', 'Between 6 and 8', 'clock'), o('late', 'After 8', 'moon'), o('skip', 'I skip it', 'none')] },
  { id: 'diet', section: 'fuel', kind: 'single', title: 'How do you like to eat?', sub: 'We use this for protein ideas that suit you.', options: [o('all', 'A bit of everything', 'food'), o('vegetarian', 'Vegetarian', 'leaf'), o('vegan', 'Vegan', 'leaf'), o('pescatarian', 'Pescatarian', 'wave'), o('mediterranean', 'Mediterranean', 'sun'), o('lowcarb', 'Low carb or keto', 'bolt'), o('dairyfree', 'Dairy free', 'drop'), o('glutenfree', 'Gluten free', 'shield')] },
  { id: 'food', section: 'fuel', kind: 'multi', exclusive: 'none', title: 'Which of these sound like you?', sub: 'No judgement. It helps us choose useful tips.',
    options: [o('skip', 'I often skip meals', 'clock'), o('late', 'I snack late in the evening', 'moon'), o('stress', 'I eat when I am stressed or bored', 'wave'), o('rushed', 'I eat on the go', 'walk'), o('lowprotein', 'I do not eat much protein', 'food'), o('none', 'None of these', 'check')] },
  { id: 'cravings', section: 'fuel', kind: 'multi', exclusive: 'none', title: 'What do you crave most?', sub: 'Everyone has something.', options: [o('sweet', 'Something sweet', 'heart'), o('salty', 'Something salty', 'star'), o('fast', 'Fast food', 'bolt'), o('soda', 'Fizzy drinks', 'drop'), o('none', 'Nothing in particular', 'check')] },
  { id: 'info-habits', section: 'fuel', kind: 'info', title: 'Recovery is part of training', img: 'ex/childs-pose-still.webp', body: p => {
    const tired = ['<6', '6-7'].includes(p.sleep), tense = p.stress === 'high';
    return { title: tired && tense ? 'You are carrying a lot. We planned for that.' : tired ? 'Your plan respects tired days' : tense ? 'Training can be your reset' : 'You have a good base to recover from',
      text: tired ? 'Sleep is when much of your recovery happens, so short nights can make training feel harder. On those days, a shorter or easier session still counts.' : tense ? 'Regular movement helps many people manage stress. If a day has already taken everything, an easy session is a good choice.' : 'Muscles adapt between sessions, not only during them. Your habits give your training a chance to work.',
      points: [p.activity === 'sitting' ? 'Extra hip and back mobility to balance sitting' : 'Mobility to look after busy legs', ['<3', 'other'].includes(p.water) ? 'A simple drinking target to work towards' : 'A drinking target for training days', has(p, 'food', 'lowprotein') || has(p, 'food', 'skip') ? 'Regular meals with protein to support your muscles' : 'A protein guide to support your muscles'] };
  } },

  { id: 'injuries', section: 'care', kind: 'multi', exclusive: 'none', title: 'Do any areas feel sensitive?', sub: 'We will leave out moves that load them heavily.', why: 'This is not a diagnosis. If something is painful, swollen or recently injured, see a health professional before you train it.',
    options: [o('knees', 'Knees', 'walk'), o('back', 'Lower back', 'user'), o('wrists', 'Wrists', 'edit'), o('shoulders', 'Shoulders', 'strength'), o('none', 'No, all good', 'check')] },
  { id: 'info-safety', section: 'care', kind: 'info', title: 'Adjusted for you', img: 'ex/bird-dog-still.webp', body: p => {
    const sore = (p.injuries || []).filter(x => x !== 'none');
    const pts = { knees: 'Knees: no jumps, lunges or deep squats', back: 'Lower back: no hollow holds, supermans or deep folds', wrists: 'Wrists: no floor work with weight on your hands', shoulders: 'Shoulders: no dips, hangs or overhead pressing' };
    const points = sore.map(x => pts[x]);
    if (pregnant(p)) points.unshift('No jumps, lying flat or face down, or hard core holds');
    else if (['postpartum', 'pelvicfloor'].includes(p.pelvic)) points.unshift('No jumping or hard core bracing, to limit pelvic floor strain');
    if (!points.length) return { title: 'No limits to plan around', text: 'You will still get a warm-up every session and an easier option for every main exercise. Effort is fine. Sharp pain is a sign to stop.', points: ['Warm-up before every session', 'Swap any exercise in one tap', 'Build up gradually'] };
    return { title: pregnant(p) ? 'A calmer plan for you and your baby' : sore.length ? `We changed your plan for your ${list(sore.map(x => x === 'back' ? 'lower back' : x))}` : 'We changed your plan to support your pelvic floor',
      text: pregnant(p) ? 'Being active is recommended in most healthy pregnancies, but some conditions make it unsafe. Please get clearance from your midwife or doctor before you start.' : p.pelvic === 'postpartum' ? 'Please get clearance from your midwife or doctor before you start, especially after a caesarean or complicated birth.' : p.pelvic === 'pelvicfloor' ? 'A pelvic health physiotherapist can give you guidance made for your symptoms. Stop any move that brings on leaking, heaviness or pain.' : 'You will still train your whole body, just by a kinder route. If pain is new, severe or getting worse, have it checked first.', points };
  } },
  { id: 'cycle', section: 'care', kind: 'single', title: 'Would you like cycle-aware suggestions?', sub: 'Completely optional.', why: 'Research has not shown one best way to train around a cycle, so we only add a gentle note on days when some people prefer to ease off.', showIf: p => !pregnant(p),
    options: [o('yes', 'Yes, add gentle notes', 'moon'), o('no', 'No thanks', 'close'), o('na', 'Does not apply to me', 'none')] },
  { id: 'cycleStart', section: 'care', kind: 'date', optional: true, title: 'When did your last period start?', sub: 'An estimate is fine. We assume a 28-day cycle, so treat the notes as approximate.', showIf: p => p.cycle === 'yes' && !pregnant(p),
    validate: v => !v ? null : daysUntil(v) > 0 ? 'Please choose today or an earlier date.' : daysUntil(v) < -90 ? 'Please choose a date in the past three months, or skip this.' : null },

  { id: 'skill', section: 'plan', kind: 'single', title: 'Which skill would you love to unlock?', sub: 'We will build towards it, step by step.',
    options: [o('pushup', 'A full push-up', 'strength', '', 'ex/push-up-still.webp'), o('pullup', 'A pull-up', 'bar', 'Works best with a bar', 'ex/pull-up-still.webp'), o('handstand', 'A handstand', 'skill', '', 'ex/pike-push-up-still.webp'), o('lsit', 'An L-sit', 'chair', '', 'ex/hollow-hold-still.webp'), o('pistol', 'A pistol squat', 'walk', '', 'ex/split-squat-still.webp'), o('none', 'Just a good workout', 'smile')] },
  { id: 'equipment', section: 'plan', kind: 'multi', exclusive: 'none', title: 'What do you have to hand?', sub: 'You need nothing. These just add options.',
    options: [o('none', 'Just me and the floor', 'none'), o('chair', 'A sturdy chair', 'chair'), o('table', 'A heavy, stable table', 'desk', 'For rows underneath it'), o('bar', 'A pull-up bar', 'bar'), o('bands', 'Resistance bands', 'band', 'Optional extra, not required by your plan')] },
  { id: 'place', section: 'plan', kind: 'single', title: 'Where will you train?', options: [o('home', 'At home', 'house'), o('outdoors', 'Outdoors', 'tree'), o('gym', 'At a gym', 'strength'), o('mix', 'It varies', 'swap')] },
  { id: 'minutes', section: 'plan', kind: 'single', title: 'How long should a session be?', sub: 'Choose what fits a busy day, not your best day.', options: [o(10, '10 minutes', 'clock', 'Short and focused'), o(20, '20 minutes', 'clock', 'A great everyday length'), o(30, '30 minutes', 'clock', 'More sets and variety'), o(45, '45 minutes', 'clock', 'A full training session')] },
  { id: 'days', section: 'plan', kind: 'days', title: 'Which days work for you?', sub: 'Three or four is a good place to start.', why: 'If you choose six or seven, we make some of them gentle restore sessions.', min: 1, max: 7,
    options: [o(1, 'Mon'), o(2, 'Tue'), o(3, 'Wed'), o(4, 'Thu'), o(5, 'Fri'), o(6, 'Sat'), o(0, 'Sun')], validate: v => v?.length ? null : 'Pick at least one day.' },
  { id: 'time', section: 'plan', kind: 'single', title: 'When do you like to move?', sub: 'The best time is the one you will keep.', options: [o('morning', 'Morning', 'sun'), o('midday', 'Midday', 'clock'), o('evening', 'Evening', 'moon'), o('any', 'Whenever I can', 'swap')] },
  { id: 'height', section: 'plan', kind: 'measure', title: 'How tall are you?', min: 120, max: 220, validate: v => v >= 120 && v <= 220 ? null : 'Please check your height.' },
  { id: 'weight', section: 'plan', kind: 'measure', title: 'What is your current weight?', why: 'We use it to estimate energy, water and protein needs. It stays in your own app.', min: 30, max: 250, validate: v => v >= 30 && v <= 250 ? null : 'Please check your weight.' },
  { id: 'info-bmi', section: 'plan', kind: 'info', title: 'One number, in context', img: 'ex/squat-still.webp', body: p => {
    if (minor(p)) return { title: 'Your body is still growing', text: 'Adult weight ranges do not apply to you, so we will not use them. Your plan is about strength, skill and energy.', points: ['General training only', 'No weight targets', 'Regular meals to fuel growth and training'] };
    if (pregnant(p)) return { title: 'No weight targets here', text: 'Weight changes in pregnancy are expected. Your midwife or doctor is the right person to talk to about them. We focus on comfortable, steady movement.', points: ['Work at a pace where you can talk', 'Rest whenever you need to'] };
    const b = bmi(p); if (!b) return { title: 'Your plan, not just a number', text: 'We build around what you can do.' };
    return { title: `Your BMI is ${b.toFixed(1)}`, text: b < 18.5 ? 'That is below the standard adult range of 18.5 to 24.9. Your plan focuses on building strength, not losing weight. If your weight has dropped or eating feels difficult, a doctor can help.' : b < 25 ? 'That is within the standard adult range of 18.5 to 24.9. Strength, energy and how you feel tell you much more from here.' : 'That is above the standard adult range of 18.5 to 24.9. It is only a screening number, and getting stronger and more active benefits your health at any size.',
      points: ['BMI compares weight with height only', 'It cannot tell muscle from fat, or show where fat sits', 'Useful ranges also differ between ethnic groups'] };
  } },
  { id: 'target', section: 'plan', kind: 'measure', optional: true, title: 'Do you have a goal weight in mind?', sub: 'Skip this if you would rather not track a number.', why: 'If you set one, we show a gradual timeline. It is an estimate, not a promise.', min: 35, max: 250,
    showIf: p => !noLoss(p) && p.pelvic !== 'postpartum' && p.goal === 'lose' && (!p.heightCm || !p.weightKg || p.weightKg > floorKg(p) + 1),
    validate: (v, p) => {
      if (v == null || v === '') return null;
      if (p.heightCm && v < floorKg(p)) return `For your height, please choose ${fmtKg(floorKg(p), p)} or more. Lower than that is below the healthy adult range.`;
      return p.weightKg && v >= p.weightKg ? 'Choose a weight below your current one, or skip this.' : null;
    } },
  { id: 'event', section: 'plan', kind: 'single', title: 'Is there something you are getting ready for?', options: [o('none', 'No, this is just for me', 'heart'), o('holiday', 'A holiday', 'sun'), o('wedding', 'A wedding', 'star'), o('birthday', 'A birthday', 'calendar'), o('sport', 'A sport or challenge', 'bolt'), o('other', 'Something else', 'plus')] },
  { id: 'eventDate', section: 'plan', kind: 'date', optional: true, title: 'When is it?', sub: 'We will count the days with you.', showIf: p => !!p.event && p.event !== 'none', validate: v => v && daysUntil(v) < 0 ? 'Please choose today or a later date.' : null },
  { id: 'motivation', section: 'plan', kind: 'single', title: 'What will keep you coming back?', options: [o('progress', 'Seeing my progress', 'chart'), o('strong', 'Feeling strong', 'strength'), o('calm', 'Time for myself', 'leaf'), o('health', 'My long-term health', 'heart'), o('skill', 'Learning new things', 'skill')] },
  { id: 'confidence', section: 'plan', kind: 'single', title: 'How sure are you that you can stick with this for 28 days?', sub: 'Honest beats optimistic.', options: [o('sure', 'I can do this', 'flame'), o('willing', 'Not certain, but ready to try', 'smile'), o('unsure', 'Really not sure yet', 'leaf')] },
  { id: 'name', section: 'plan', kind: 'text', optional: true, title: 'What should we call you?', sub: 'Your first name is plenty.', max: 40 },
  { id: 'summary', section: 'plan', kind: 'summary', title: 'Here is what we heard', sub: 'Check your answers, then we will build your 28 days.' },
];
