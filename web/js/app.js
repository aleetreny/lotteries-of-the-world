// En el móvil la web se comporta como una aplicación: pestañas abajo, barra con «volver» arriba,
// cada capítulo es una pantalla y las salas largas se reparten en partes. En pantallas grandes no hace nada.
import { W, t, lang, esc, num, cname, gname, load } from './lib.js';
import { sketch } from './icons.js';
import { rooms } from './rooms.js';
import { pool, find } from './search.js';

const mq = matchMedia('(max-width:760px)');
export const phone = () => mq.matches;
export const onPhoneChange = f => mq.addEventListener('change', f);
const root = document.documentElement, calm = () => matchMedia('(prefers-reduced-motion:reduce)').matches;

/* ---------- pestañas y barra ---------- */
const S = (...d) => `<svg viewBox="0 0 28 28" aria-hidden="true">${d.join('')}</svg>`;
const TABS = () => [
  ['', t('Rueda', 'Wheel'), S('<circle cx="14" cy="14" r="11"/><path d="M14 3v6M14 19v6M3 14h6M19 14h6M6.2 6.2l4.3 4.3M17.5 17.5l4.3 4.3M21.8 6.2l-4.3 4.3M10.5 17.5l-4.3 4.3"/><circle class="f" cx="14" cy="14" r="3.2"/>')],
  ['paises', t('Países', 'Countries'), S('<circle cx="14" cy="14" r="11"/><ellipse cx="14" cy="14" rx="4.8" ry="11"/><path d="M3 14h22M5 8.2h18M5 19.8h18"/>')],
  ['juegos', t('Juegos', 'Games'), S('<path d="M2.5 6.5h23v4.7a2.8 2.8 0 0 0 0 5.6v4.7h-23v-4.7a2.8 2.8 0 0 0 0-5.6Z"/><path d="M18 9v10" stroke-dasharray="2 2.4"/><circle class="f" cx="10" cy="14" r="3.2"/>')],
  ['buscar', t('Buscar', 'Search'), S('<circle cx="12" cy="12" r="8.5"/><path d="m18.4 18.4 6.6 6.6" stroke-width="3.4"/>')],
  ['mas', t('Más', 'More'), S('<circle cx="8" cy="8" r="4.4"/><circle cx="20" cy="8" r="4.4"/><circle cx="8" cy="20" r="4.4"/><circle class="f" cx="20" cy="20" r="4.4"/>')]];
export const tabs = () => TABS().map(([p, n, i]) => `<a href="#/${p}" data-tab="${p}">${i}<span>${n}</span></a>`).join('');
const HOME = { pais: 'paises', juego: 'juegos', paises: 'paises', juegos: 'juegos', buscar: 'buscar', '': '' };
export function markTab(a) { const on = HOME[a] ?? 'mas'; document.querySelectorAll('#tabs a').forEach(x => x.dataset.tab === on ? x.setAttribute('aria-current', 'page') : x.removeAttribute('aria-current')); }
export const topbar = () => `<button type="button" class="back" aria-label="${t('Volver', 'Back')}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15.5 4 7.5 12l8 8"/></svg></button><b class="where" aria-hidden="true"></b><button type="button" class="share" aria-label="${t('Compartir esta página', 'Share this page')}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15V3.5M7.5 7.5 12 3l4.5 4.5M7 11H5v10h14V11h-2"/></svg></button>`;

/* ---------- historial: volver deja cada pantalla como estaba ---------- */
history.scrollRestoration = 'manual';
const pos = new Map(); let key = '', depth = 0, sheet = null;
export function enter() { // al llegar a una página
  const s = history.state; if (!s?.k) history.replaceState({ k: `${Date.now()}${Math.random()}`, d: depth + 1 }, ''); key = history.state.k; depth = history.state.d;
}
export const scrollBack = () => scrollTo(0, pos.get(key) || 0);
addEventListener('scroll', () => { if (key && !sheet) pos.set(key, scrollY); root.classList.toggle('scrolled', scrollY > 96); }, { passive: true });
export const goBack = a => { if (history.state?.sheet || depth > 1) history.back(); else if (['paises', 'juegos', 'buscar', 'mas'].includes(a)) location.hash = '#/'; else location.hash = `#/${{ pais: 'paises', juego: 'juegos' }[a] ?? 'mas'}`; };

/* ---------- capítulos como pantallas ---------- */
const PIC = { juegos: 'billete', historia: 'libro', dinero: 'monedas', premio: 'corona', normas: 'balanza', costumbres: 'campana', casos: 'antifaz', botes: 'medalla', obra: 'puente', solidarias: 'corazon', 'sin-cobrar': 'maletin', jugadores: 'peña', estados: 'pueblo', imagenes: 'grabado', pais: 'globo', como: 'billete', probabilidad: 'dados', numeros: 'tabu', sorteos: 'fiesta', reglas: 'cartel', precio: 'puesto', bombo: '*pneumatic_air_mix' };
function open(el, quiet) {
  if (sheet === el) return; if (sheet) shut(true);
  sheet = el; el.classList.add('sheet'); if (!quiet && !calm()) el.classList.add('in'); el.open = true; root.classList.add('locked');
  const y = pos.get(`${key}/${el.id}`) || 0; el.scrollTop = quiet ? y : 0; el.onscroll = () => pos.set(`${key}/${el.id}`, el.scrollTop);
  if (!quiet) el.querySelector('summary').focus({ preventScroll: true });
}
function shut(quiet) {
  const el = sheet; if (!el) return; sheet = null; el.onscroll = null; root.classList.remove('locked');
  const end = () => { el.classList.remove('sheet', 'in', 'out'); el.open = false; };
  if (quiet || calm()) return end(); el.classList.remove('in'); el.classList.add('out'); setTimeout(() => { if (sheet !== el) end(); }, 230);
  el.querySelector('summary').focus({ preventScroll: true });
}
export function sync(quiet) { // abre o cierra lo que diga el historial
  if (!phone()) return; const id = history.state?.sheet, el = id && document.getElementById(id); if (el) open(el, quiet); else shut(quiet);
}
export const drop = () => { sheet = null; root.classList.remove('locked', 'scrolled'); };
document.addEventListener('click', e => {
  if (!phone()) return;
  const s = e.target.closest('.chapter>summary'); if (s) { e.preventDefault(); const id = s.parentElement.id; if (sheet) return history.back(); history.pushState({ ...history.state, d: ++depth, sheet: id }, ''); return sync(); }
  const n = e.target.closest('.nextch'); if (n) { history.replaceState({ ...history.state, sheet: n.dataset.id }, ''); pos.delete(`${key}/${n.dataset.id}`); shut(true); sync(); }
});

/* ---------- salas por partes ---------- */
// '*' reúne lo que no está en otra parte: el buscador, los temas y la lista.
const PARTS = () => ({
  juegos: [[t('Todos', 'All'), '*'], [t('Del más fácil al imposible', 'From easy to impossible'), '.swarm']],
  historia: [[t('Momentos', 'Moments'), '*'], [t('En el mapa', 'On the map'), '.spread'], [t('Antes y ahora', 'Then and now'), '.aside']],
  casos: [[t('Casos', 'Cases'), '*'], [t('¿Qué fue?', 'What was it?'), '.sec']],
  costumbres: [[t('Todas', 'All'), '*'], [t('El año', 'The year'), '.sec:nth-of-type(1)'], [t('Tu número', 'Your number'), '.dream'], [t('En el mapa', 'On the map'), '.sec:nth-of-type(3)']],
  botes: [[t('Los mayores', 'The biggest'), '*'], [t('Anuncio y realidad', 'Advert and reality'), '.sec']],
  obras: [[t('Obras', 'Works'), '*'], [t('En el mapa', 'On the map'), '.atlas']],
  bombos: [[t('Tipos', 'Types'), '.rigs'], [t('Juego a juego', 'Game by game'), '*'], [t('Adiós a las bolas', 'Goodbye to balls'), '.sec']],
  dinero: [t('De cada 100', 'Out of 100'), t('Lo más vendido', 'Best sellers'), t('Sobre quién pesa', 'Who bears it'), t('Para el Estado', 'To the state'), t('En los impuestos', 'In taxes'), t('Lo que caduca', 'What expires'), t('Sin cobrar', 'Unclaimed'), t('Solidarias', 'Charity')],
  hallazgos: [t('Números con suerte', 'Lucky numbers'), t('Más difícil', 'Harder'), t('Imposibles', 'Impossible'), t('Bolas u ordenador', 'Balls or computer'), t('Números seguidos', 'Runs'), t('Jugar fechas', 'Playing dates'), t('En las crisis', 'In a crisis'), t('En 2020', 'In 2020'), t('Al bolsillo', 'In your pocket'), t('Ganar algo', 'Winning something'), t('El esfuerzo', 'The effort'), t('Lo que devuelve', 'What comes back')],
});
const seen = new Map(); // en qué parte estabas
function parts(app, a) {
  const P = PARTS()[a], paper = app.querySelector('.paper'); if (!P || !paper) return;
  const kids = [...paper.children].filter(x => !x.matches('.end')), secs = kids.filter(x => x.matches('.sec')), list = typeof P[0] === 'string' ? secs.map((s, i) => [P[i] || s.querySelector('h2').textContent, [s]]) : (() => { const own = P.map(([, q]) => q === '*' ? [] : kids.filter(x => q.includes(':nth') ? secs[+q.match(/\d/)[0] - 1] === x : x.matches(q))), used = own.flat(); return P.map(([n, q], i) => [n, q === '*' ? kids.filter(x => !used.includes(x)) : own[i]]); })().filter(x => x[1].length);
  if (list.length < 2) return;
  const nav = document.createElement('div'); nav.className = 'parts'; nav.setAttribute('role', 'tablist'); nav.innerHTML = list.map(([n], i) => `<button type="button" role="tab" data-i="${i}">${esc(n)}</button>`).join(''); paper.before(nav);
  const next = document.createElement('button'); next.type = 'button'; next.className = 'nextpart'; if (typeof P[0] === 'string') (paper.querySelector('.end') || paper.lastElementChild).before(next);
  const show = (i, user) => {
    seen.set(a, i); list.forEach(([, els], j) => els.forEach(x => x.classList.toggle('off', j !== i))); [...nav.children].forEach((b, j) => b.setAttribute('aria-selected', j === i));
    const b = nav.children[i]; nav.scrollTo({ left: b.offsetLeft - (nav.clientWidth - b.clientWidth) / 2, behavior: user && !calm() ? 'smooth' : 'auto' });
    const n = list[i + 1]; next.hidden = !n; if (n) next.innerHTML = `<small>${t('Siguiente', 'Next')}</small>${esc(n[0])}`;
    if (user) { const top = nav.offsetTop - document.getElementById('bar').offsetHeight; if (scrollY > top) scrollTo(0, top); }
  };
  nav.onclick = e => { const b = e.target.closest('button'); if (b) show(+b.dataset.i, true); }; next.onclick = () => show(seen.get(a) + 1, true);
  paper.addEventListener('tolist', () => { const i = list.findIndex(([, els]) => els.some(x => x.matches('.out'))); if (i >= 0) show(i, true); });
  // deslizar el dedo pasa de parte
  let x0 = null, y0 = 0; paper.addEventListener('touchstart', e => { x0 = e.touches.length === 1 && !e.target.closest('.scroll,.reel,.themes,.eras,input,select') ? e.touches[0].clientX : null; y0 = e.touches[0].clientY; }, { passive: true });
  paper.addEventListener('touchend', e => { if (x0 == null || x0 < 28) return; const dx = e.changedTouches[0].clientX - x0, dy = e.changedTouches[0].clientY - y0, i = seen.get(a) + (dx < 0 ? 1 : -1); if (Math.abs(dx) > 70 && Math.abs(dy) < 45 && list[i]) show(i, true); }, { passive: true });
  show(Math.min(seen.get(a) || 0, list.length - 1));
}

// Prepara la página recién pintada, antes de que se monte.
export function dress(app, a, title) {
  document.querySelector('#bar .where').textContent = title || ''; if (!phone()) return;
  const ch = [...app.querySelectorAll('.chapter')];
  ch.forEach((el, i) => { el.open = false; el.querySelector('summary').insertAdjacentHTML('afterbegin', sketch(PIC[el.id]) || '<i></i>'); const n = ch[i + 1]; if (n) el.querySelector('.body').insertAdjacentHTML('beforeend', `<button type="button" class="nextch" data-id="${n.id}"><small>${t('Siguiente', 'Next')}</small>${n.querySelector('h2').innerHTML}</button>`); });
  parts(app, a);
}

/* ---------- pantallas propias: buscar y más ---------- */
const row = x => `<li><a href="${x.h}"><b>${esc(x.n)}</b><span>${esc(x.s)}</span></a></li>`;
export function searchView() {
  const G = ['es_el_gordo_navidad', 'es_la_primitiva', 'us_powerball', 'eu_euromillions', 'it_lotto_ruote', 'br_mega_sena', 'mx_melate', 'jp_loto_6'], all = pool(), ideas = [...['ES', 'IT', 'JP', 'MX'].map(i => all.find(x => x.h === `#/pais/${i}`)), ...G.map(i => all.find(x => x.h === `#/juego/${i}`))].filter(Boolean).slice(0, 9);
  return {
    title: t('Buscar', 'Search'), html: `<main class="page seek"><form role="search"><label for="seek">${t('Busca un país o un juego', 'Find a country or a game')}</label><input id="seek" type="search" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search" placeholder="${t('País o juego', 'Country or game')}"></form><div class="found" aria-live="polite"></div></main>`,
    mount(app) {
      const inp = app.querySelector('input'), out = app.querySelector('.found');
      const run = () => { const q = inp.value.trim(), r = find(all, q, 60), c = r.filter(x => !x.g), g = r.filter(x => x.g), sala = q ? rooms().filter(x => find([{ n: x.title, k: x.title.toLowerCase() }], q, 1).length).map(x => ({ n: x.title, s: x.d, h: `#/${x.path}` })) : []; sessionStorage.setItem('q', inp.value);
        const block = (h, l) => l.length ? `<h2>${h}</h2><ul class="hitlist">${l.map(row).join('')}</ul>` : '';
        out.innerHTML = !q ? block(t('Para empezar', 'To start with'), ideas) : block(t('Países', 'Countries'), c) + block(t('Juegos', 'Games'), g) + block(t('Salas', 'Rooms'), sala) || `<p>${t('Nada con ese nombre. Prueba con el país.', 'Nothing by that name. Try the country.')}</p>`; };
      inp.value = sessionStorage.getItem('q') || ''; inp.oninput = run; app.querySelector('form').onsubmit = e => { e.preventDefault(); const a = out.querySelector('a'); if (inp.value.trim() && a) location.href = a.href; }; run(); if (!inp.value) inp.focus({ preventScroll: true });
    }
  };
}
const TILE = { historia: 'libro', casos: 'antifaz', imagenes: 'grabado', costumbres: 'campana', dinero: 'monedas', botes: 'corona', obras: 'puente', bombos: '*pneumatic_air_mix', hallazgos: 'lupa', biblioteca: 'birrete', fuentes: 'museo', glosario: 'cartel', citar: 'billete' };
export const moreView = () => ({
  title: t('Más', 'More'),
  html: `<main class="page more-page"><header class="cover slim"><h1>${t('Más', 'More')}</h1><p>${t('Todo lo que guarda el archivo.', 'Everything in the archive.')}</p></header><div class="paper"><ul class="tiles">${rooms().filter(r => TILE[r.path]).map(r => `<li><a href="#/${r.path}">${sketch(TILE[r.path])}<b>${esc(r.title)}</b><span>${esc(r.d)}</span></a></li>`).join('')}</ul><button type="button" class="langs" data-lang>${lang === 'es' ? 'Read this in English' : 'Leer en español'}</button></div></main>`
});
let tm = 0; export function toast(s) { const el = document.getElementById('toast'); el.textContent = s; el.hidden = false; clearTimeout(tm); tm = setTimeout(() => el.hidden = true, 2200); }
export async function share() { const d = { title: document.title, url: location.href }; try { if (navigator.share) await navigator.share(d); else { await navigator.clipboard.writeText(d.url); toast(t('Enlace copiado', 'Link copied')); } } catch (e) { if (e?.name !== 'AbortError') toast(t('No se ha podido copiar el enlace', 'The link could not be copied')); } }
