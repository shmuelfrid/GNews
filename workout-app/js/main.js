import { store, todayISO } from './store.js';
import { renderQuiz } from './quiz.js';
import { renderApp } from './app.js';
import { buildPlan } from './plan.js';

const root = document.getElementById('root');
let cleanup, view, retake = false;

function show(name) {
  cleanup?.(); cleanup = null; view = name;
  document.querySelector('.toast')?.remove();
  root.replaceChildren();
  scrollTo(0, 0);
  if (name === 'quiz') {
    cleanup = renderQuiz(root, {
      profile: store.get().profile,
      onDone(profile) { 
        view = ''; retake = false;
        const today = todayISO(), { weights } = store.get();
        // Someone who set a goal weight gets today's weight as the first point on her chart.
        const seed = profile.goal === 'lose' && profile.targetKg && profile.weightKg && !weights.length;
        store.set({ profile, plan: buildPlan(profile, today), ...(seed && { weights: [{ date: today, kg: profile.weightKg }] }) });
        show('app');
      },
    });
  } else cleanup = renderApp(root, { onRetake: () => { retake = true; show('quiz'); } });
}

await store.ready;
show(store.get().plan ? 'app' : 'quiz');
// A newer copy may arrive from the database after a slow start.
store.on(s => { if (view === 'quiz' && s.plan && !retake) show('app'); });
