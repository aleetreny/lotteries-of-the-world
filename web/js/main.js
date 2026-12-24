import { boot, t, lang, W, esc, num, openPic } from './lib.js';
import { landing } from './landing.js';
import { country } from './country.js';
import { game } from './game.js';
import { rooms, room } from './rooms.js';
import { phone, onPhoneChange, tabs, markTab, topbar, enter, scrollBack, goBack, sync, drop, dress, searchView, moreView, share } from './app.js';

const app = document.getElementById('app'), bar = document.getElementById('bar'), menu = document.getElementById('menu'), viewer = document.getElementById('viewer');
document.documentElement.lang = lang;
document.querySelector('.skip').textContent = t('Saltar al contenido', 'Skip to content');
const tabbar = document.getElementById('tabs');
let leave = null, first = true, now = '', shown = null;

function chrome() {
  bar.innerHTML = `${topbar()}<a class="home" href="#/">${t('Loterías del mundo', 'Lotteries of the World')}</a><nav><button type="button" id="open-menu" aria-haspopup="dialog">${t('Índice', 'Index')}</button><button type="button" id="lang" lang="${lang === 'es' ? 'en' : 'es'}">${lang === 'es' ? 'English' : 'Español'}</button></nav>`;
  menu.innerHTML = `<button class="close" type="button" aria-label="${t('Cerrar', 'Close')}"></button><nav aria-label="${t('Índice', 'Index')}"><ul>${rooms().map(r => `<li><a href="#/${r.path}">${esc(r.title)}</a> <span>${esc(r.d)}</span></li>`).join('')}</ul></nav>`;
  bar.querySelector('#open-menu').onclick = () => menu.showModal();
  bar.querySelector('#lang').dataset.lang = ''; bar.querySelector('.back').onclick = () => goBack(now); bar.querySelector('.share').onclick = share;
  tabbar.setAttribute('aria-label', t('Secciones', 'Sections')); tabbar.innerHTML = tabs();
}
async function render() {
  let hash = location.hash.replace(/^#\/?/, ''); try { hash = decodeURIComponent(hash); } catch { hash = '404'; }
  const [path, query = ''] = hash.split('?'); const [a, b] = path.split('/'); const q = new URLSearchParams(query);
  if (menu.open) menu.close(); if (viewer.open) viewer.close();
  document.getElementById('tip').hidden = true;
  let view; shown = location.hash;
  try {
    view = !a ? landing() : a === 'pais' ? await country(b) : a === 'juego' ? await game(b) : a === 'buscar' ? searchView() : a === 'mas' ? moreView() : await room(a, q);
  } catch (e) { console.error(e); view = null; }
  if (!view) view = { title: t('No encontrado', 'Not found'), html: `<main class="page"><div class="paper"><h1 class="plain">${t('Esta página no existe', 'This page does not exist')}</h1><p><a href="#/paises">${t('Ver todos los países', 'See all countries')}</a></p></div></main>` };
  if (shown !== location.hash) return; // ya se ha pedido otra página
  const swap = () => { leave?.(); drop(); enter(); now = a; markTab(a); app.innerHTML = view.html; dress(app, a, view.title); document.body.className = a ? 'inner' : 'front'; document.title = a ? `${view.title} | ${t('Loterías del mundo', 'Lotteries of the World')}` : t('Loterías del mundo', 'Lotteries of the World'); scrollTo(0, 0); leave = view.mount?.(app) || null; scrollBack(); sync(true); };
  // el cartel se transforma en ficha y al revés; entre páginas interiores el cambio es inmediato y se puede tocar al momento
  if (document.startViewTransition && !first && !a !== !now && !matchMedia('(prefers-reduced-motion:reduce)').matches) await document.startViewTransition(swap).updateCallbackDone; else swap();
  if (!first) app.focus({ preventScroll: true });
  first = false;
}
document.addEventListener('click', e => {
  if (e.target.closest('[data-lang]')) { localStorage.setItem('lang', lang === 'es' ? 'en' : 'es'); return location.reload(); }
  const tb = e.target.closest('#tabs a[aria-current]'); if (tb && tb.hash === (location.hash || '#/') && !history.state?.sheet) { e.preventDefault(); return scrollTo({ top: 0, behavior: 'smooth' }); }
  const p = e.target.closest('[data-pic]'); if (p) return openPic(p);
  const d = e.target.closest('dialog'); if (d && (e.target === d || e.target.closest('.close'))) d.close();
  if (e.target.closest('#menu a')) menu.close(); if (e.target.closest('#viewer a[href^="#"]')) viewer.close();
});
// Globo de los gráficos: cualquier marca con data-tip.
const tip = document.getElementById('tip');
const show = (el, x, y) => { tip.textContent = el.dataset.tip; tip.hidden = false; const r = tip.getBoundingClientRect(); tip.style.left = Math.max(8, Math.min(innerWidth - r.width - 8, x - r.width / 2)) + 'px'; tip.style.top = (y - r.height - 14 < 4 ? y + 18 : y - r.height - 14) + 'px'; };
document.addEventListener('pointermove', e => { const el = e.target.closest?.('[data-tip]'); if (e.pointerType === 'mouse' && (e.movementX || e.movementY || !held)) el ? show(el, e.clientX, e.clientY) : tip.hidden = true; });
// con el dedo: tocar una marca enseña su globo; tocar fuera lo cierra
document.addEventListener('pointerup', e => { if (e.pointerType === 'mouse') return; const el = e.target.closest?.('[data-tip]'); if (el && !el.closest('.wheel')) { const r = el.getBoundingClientRect(); show(el, r.x + r.width / 2, r.y); } else tip.hidden = true; });
let held = null, till = 0; const pin = () => { if (!held) return; const r = held.getBoundingClientRect(); show(held, r.x + r.width / 2, r.y); };
addEventListener('scroll', () => { if (held && performance.now() < till) pin(); else if (!tip.hidden) tip.hidden = true; }, { passive: true, capture: true });
// con el teclado: el foco enseña el globo (aunque la página se mueva para mostrarlo); Escape o salir lo cierran
document.addEventListener('focusin', e => { held = e.target.closest?.('[data-tip]') || null; if (held) { till = performance.now() + 400; requestAnimationFrame(pin); } });
document.addEventListener('focusout', () => { if (held) { held = null; tip.hidden = true; } });
document.addEventListener('keydown', e => { if (e.key === 'Escape') { held = null; tip.hidden = true; } });
boot().then(() => { chrome(); addEventListener('hashchange', render); addEventListener('popstate', () => { if (location.hash === shown) sync(); }); onPhoneChange(render); return document.fonts.load('800 40px "League Spartan"').catch(() => { }).then(render); })
  .catch(e => { console.error(e); app.innerHTML = `<main class="page"><div class="paper"><h1 class="plain">${t('No se han podido cargar los datos', 'The data could not be loaded')}</h1><p>${t('Abre la web desde un servidor local (no como archivo) y comprueba que existe web/data. Se genera con web/tools/export_data.py.', 'Open the site from a local server (not as a file) and check that web/data exists. It is generated by web/tools/export_data.py.')}</p></div></main>`; });
