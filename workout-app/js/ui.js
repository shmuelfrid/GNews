// Small DOM helpers shared by every screen.
export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

export function h(tag, props, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v == null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k === 'style' && typeof v === 'object') for (const [p, x] of Object.entries(v)) el.style.setProperty(p, x);
    else if (k.startsWith('on')) el.addEventListener(k.slice(2).toLowerCase(), v);
    else if (k in el && !['list', 'form'].includes(k) && typeof v !== 'string') el[k] = v;
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const c of kids.flat(9)) if (c != null && c !== false) el.append(c.nodeType ? c : String(c));
  return el;
}

// 24px stroke icons: value is the inner SVG.
export const ICONS = {
  back: '<path d="M15 5l-7 7 7 7"/>', next: '<path d="M9 5l7 7-7 7"/>', close: '<path d="M6 6l12 12M18 6L6 18"/>', check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
  plus: '<path d="M12 5v14M5 12h14"/>', minus: '<path d="M5 12h14"/>', play: '<path d="M8 5.5v13l10.5-6.5z" fill="currentColor"/>', pause: '<path d="M8 5v14M16 5v14" stroke-width="3"/>',
  skip: '<path d="M6 6l8 6-8 6zM18 6v12"/>', prev: '<path d="M18 6l-8 6 8 6zM6 6v12"/>', swap: '<path d="M4 8h14l-3-3M20 16H6l3 3"/>',
  home: '<path d="M4 11l8-7 8 7v8a1 1 0 0 1-1 1h-4v-6H9v6H5a1 1 0 0 1-1-1z"/>', calendar: '<rect x="4" y="5.5" width="16" height="15" rx="3"/><path d="M4 10.5h16M8.5 3v4M15.5 3v4"/>',
  chart: '<path d="M5 20v-7M12 20V5M19 20v-10"/>', user: '<circle cx="12" cy="8" r="4"/><path d="M4.5 20.5c1-4 4-5.500 7.500-5.500s6.500 1.500 7.500 5.500"/>', library: '<rect x="4" y="4" width="7" height="7" rx="2"/><rect x="13" y="4" width="7" height="7" rx="2"/><rect x="4" y="13" width="7" height="7" rx="2"/><rect x="13" y="13" width="7" height="7" rx="2"/>',
  settings: '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>', info: '<circle cx="12" cy="12" r="8.500"/><path d="M12 11v5M12 8v.01"/>', heart: '<path d="M12 20S4 15 4 9a4.200 4.200 0 0 1 8-2 4.200 4.200 0 0 1 8 2c0 6-8 11-8 11z"/>',
  flame: '<path d="M12 21c-4 0-6.500-2.700-6.500-6.200C5.500 10 10 8.500 10 3c4 2 8.500 6 8.500 11.500C18.500 18.300 16 21 12 21z"/>', scale: '<rect x="4" y="4" width="16" height="16" rx="4"/><path d="M8 10a5.500 5.500 0 0 1 8 0M12 10l1.500-2"/>',
  strength: '<path d="M3 10v4M6 7.500v9M18 7.500v9M21 10v4M6 12h12"/>', skill: '<path d="M12 3l2.600 5.600 6 .800-4.400 4.200 1.100 6-5.300-3-5.300 3 1.100-6L3.400 9.400l6-.800z"/>', stretch: '<circle cx="7" cy="6" r="2"/><path d="M7 9c0 4 2 6 6 6h7M9 13l-3 7M13 15l-1 5"/>',
  leaf: '<path d="M5 19C5 9 11 5 20 4c0 9-4 15-12 15H5zM5 19l7-7"/>', moon: '<path d="M19 14.500A8 8 0 1 1 10 4.500a6.500 6.500 0 0 0 9 10z"/>', sun: '<circle cx="12" cy="12" r="4"/><path d="M12 3v1.500M12 19.500V21M3 12h1.500M19.500 12H21M5.600 5.600l1 1M17.400 17.400l1 1M18.400 5.600l-1 1M6.600 17.400l-1 1"/>',
  drop: '<path d="M12 3.500s6 6.500 6 11a6 6 0 0 1-12 0c0-4.500 6-11 6-11z"/>', bolt: '<path d="M13 3L5 13.500h6L10 21l8-10.500h-6z"/>', clock: '<circle cx="12" cy="12" r="8.500"/><path d="M12 7.500V12l3 2"/>', chair: '<path d="M7 3v11h10M7 14v7M17 14v7M7 9h9"/>',
  bar: '<path d="M3 5h18M7 5v16M17 5v16"/>', band: '<path d="M5 6c0 8 14 4 14 12M5 6a2 2 0 1 0 0-.010M19 18a2 2 0 1 0 0 .010"/>', house: '<path d="M4 11l8-7 8 7v9H4z"/>', tree: '<path d="M12 21v-6M12 3l5.500 8H14l4 5H6l4-5H6.500z"/>', desk: '<path d="M3 9h18M5 9v11M19 9v11M9 9V5h6v4"/>', walk: '<circle cx="13" cy="4.500" r="1.800"/><path d="M13 8l-3 5 3 3v5M10 13l-3 7M13 9l4 3"/>',
  shield: '<path d="M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z"/>', smile: '<circle cx="12" cy="12" r="8.500"/><path d="M8.500 14c1.800 2.300 5.200 2.300 7 0M9 9.500v.010M15 9.500v.010"/>', wave: '<path d="M3 9c3-4 6 4 9 0s6 4 9 0M3 15c3-4 6 4 9 0s6 4 9 0"/>', food: '<path d="M7 3v18M4.500 3v5a2.500 2.500 0 0 0 5 0V3M17 21v-7h-3c0-6 1-9 3-11z"/>',
  sound: '<path d="M4 10v4h4l5 4V6L8 10zM16.500 9a4 4 0 0 1 0 6"/>', mute: '<path d="M4 10v4h4l5 4V6L8 10zM17 10l4 4M21 10l-4 4"/>', edit: '<path d="M5 19l1-4L16 5l3 3L9 18z"/>', trash: '<path d="M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13"/>', star: '<path d="M12 4l2.300 5 5.500.700-4 3.800 1 5.500-4.800-2.700L7.200 19l1-5.500-4-3.800L9.700 9z"/>', none: '<circle cx="12" cy="12" r="8.500"/><path d="M6 18L18 6"/>',
};
export function icon(name, cls = '') {
  const t = document.createElement('template');
  t.innerHTML = `<svg class="ico ${cls}" viewBox="0 0 24 24" aria-hidden="true">${ICONS[name] || ICONS.star}</svg>`;
  return t.content.firstChild;
}

export const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
export const exImg = (id, { still = false } = {}) => `img/ex/${id}${still || reduced() ? '-still' : ''}.webp`;

let toastEl, toastT;
export function toast(msg) {
  toastEl?.remove(); clearTimeout(toastT);
  document.body.append(toastEl = h('div', { class: 'toast', role: 'status' }, msg));
  toastT = setTimeout(() => toastEl.remove(), 2800);
}

// Modal bottom sheet (centred on wide screens). actions: [{label, kind, onClick}] ; returns close().
export function sheet({ title, body, actions = [], onClose }) {
  const close = () => d.open && d.close();
  const d = h('dialog', { class: 'sheet', 'aria-label': title },
    h('div', { class: 'sheet-in' },
      h('div', { class: 'sheet-head' }, h('h2', {}, title), h('button', { class: 'iconbtn', 'aria-label': 'Close', onClick: close }, icon('close'))),
      body,
      actions.length ? h('div', { class: 'sheet-acts' }, actions.map(a => h('button', { class: `btn wide ${a.kind || ''}`, onClick: () => { close(); a.onClick?.(); } }, a.label))) : null));
  d.addEventListener('click', e => e.target === d && close());
  d.addEventListener('close', () => { d.remove(); onClose?.(); });
  document.body.append(d); d.showModal();
  return close;
}
