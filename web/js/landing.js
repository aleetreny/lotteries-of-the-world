// Portada: la Fortuna delante de su rueda. Cada radio es un país; girarla abre uno al azar.
import { W, load, t, cname, esc, num, year, w, fit } from './lib.js';
import { pool, find } from './search.js';
const TAU = Math.PI * 2;
const still = () => matchMedia('(prefers-reduced-motion:reduce)').matches;
const tall = () => matchMedia('(max-width:760px),(max-aspect-ratio:11/10)').matches && !matchMedia('(max-height:500px) and (orientation:landscape)').matches;
let last = null; // recuerda el país si vuelves a la portada

export function verdict(c) {
  if (c.id === 'INTL') return '';
  if (c.status === 'prohibited') return t('Aquí la lotería está prohibida.', 'Lotteries are prohibited here.');
  if (c.status === 'historical_only') return c.first ? t(`Hubo lotería desde ${year(c.first)}. Hoy no hay ninguna propia.`, `There were lotteries from ${year(c.first)}. Today it has none of its own.`) : t('Hubo lotería en el pasado. Hoy no hay ninguna propia.', 'There were lotteries in the past. Today it has none of its own.');
  const s = c.first < (c.modern ?? 1e9) ? t(`Se juega desde ${c.first < 0 ? 'el ' : ''}${year(c.first)}.`.replace('..', '.'), `Played since ${year(c.first)}.`) : c.modern && c.status !== 'yes' ? t(`Se juega desde ${c.modern}.`, `Played since ${c.modern}.`) : c.modern ? t(`Lotería nacional desde ${c.modern}.`, `National lottery since ${c.modern}.`) : `${w(c.status)}.`;
  const g = c.games ? ' ' + (c.draws ? t(`${num(c.games)} ${c.games > 1 ? 'juegos' : 'juego'} y ${num(c.draws)} sorteos en el archivo.`, `${num(c.games)} ${c.games > 1 ? 'games' : 'game'} and ${num(c.draws)} draws on file.`) : t(`${num(c.games)} ${c.games > 1 ? 'juegos' : 'juego'} en el archivo.`, `${num(c.games)} ${c.games > 1 ? 'games' : 'game'} on file.`)) : '';
  return s + g;
}

export function landing() {
  const list = W.countries.filter(c => c.type === 'sovereign_or_territory').sort((a, b) => cname(a).localeCompare(cname(b)));
  const N = list.length, step = TAU / N;
  const html = `<main class="poster">
  <div class="sky"></div>
  <div class="wheel" tabindex="0" role="group" aria-label="${t('Rueda de países. Flechas para pasar de uno a otro, espacio para girar, intro para abrir.', 'Wheel of countries. Arrow keys to step, space to spin, enter to open.')}"><canvas aria-hidden="true"></canvas><canvas class="blur" aria-hidden="true"></canvas><i class="lit" hidden style="--w:${(360 / N).toFixed(3)}deg"></i></div>
  <svg class="slogan" viewBox="-600 -600 1200 1200" aria-hidden="true"><path id="arc" d="M-565.7 -84.5A572 572 0 0 1 -195.6 -537.5" fill="none"/><text><textPath href="#arc" textLength="${t(362, 330)}">${t('TIENTA TU SUERTE', 'TRY YOUR LUCK')}</textPath></text></svg>
  <div class="picked" hidden><span></span></div>
  <img class="fortuna" src="art/fortuna.webp" srcset="art/fortuna-sm.webp 1080w, art/fortuna.webp 2400w" sizes="(max-width:760px) 360px, 80vw" fetchpriority="high" alt="${t('La diosa Fortuna de perfil, con los ojos vendados y el pelo rojo al viento', 'The goddess Fortuna in profile, blindfolded, red hair in the wind')}" draggable="false">
  <svg class="pointer" viewBox="0 0 60 40" aria-hidden="true"><path d="M0 4 60 20 0 36Z"/></svg>
  <div class="mist"></div>
  <section class="play">
    <p class="say" aria-live="polite">${t('Cada radio de la rueda es un país. Gírala y la Fortuna, a ciegas, elige uno.', 'Every spoke of the wheel is a country. Spin it and Fortuna, blindfolded, picks one.')}</p>
    <div class="acts"><button class="spin" type="button">${t('Girar la rueda', 'Spin the wheel')}</button><a class="open" hidden></a></div>
    <form class="find" role="search"><input type="search" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="hits" aria-label="${t('Busca un país o un juego', 'Find a country or a game')}" placeholder="${t('País o juego', 'Country or game')}"><ul id="hits" role="listbox" hidden></ul></form>
  </section>
  <div class="letters"><h1>${t('Loterías del mundo', 'Lotteries of the World')}</h1></div>
</main>`;

  function mount(root) {
    const $ = s => root.querySelector(s), poster = $('.poster'), cvs = $('canvas'), wheel = $('.wheel'), picked = $('.picked'), h1 = $('h1'), say = $('.say'), open = $('.open'), spin = $('.spin'), ptr = $('.pointer');
    const blur = $('.blur'), lit = $('.lit'), lady = $('.fortuna'), tag = picked.firstChild;
    let ang = 0, raf = 0, dead = false, seen = 0, mode = still() ? 'rest' : 'idle', run = null, drag = null, tick = 0, v = 0, flick = 0, fv = 0, lean = 0, shown = -1, wt = 0, calm = 0, box = null;
    const ringImg = new Image(); ringImg.src = matchMedia('(max-width:760px)').matches ? 'art/ring-sm.webp' : 'art/ring.webp';
    function paint() {
      const css = wheel.clientWidth, dpr = Math.min(2, devicePixelRatio || 1), S = Math.min(2400, Math.round(css * dpr)); if (!S) return;
      cvs.width = cvs.height = S; const g = cvs.getContext('2d'), R = S / 2, r0 = R * .70; g.translate(R, R);
      const col = c => c.status === 'prohibited' ? ['#1b46b4', '#f8f1e0'] : c.status === 'yes' ? ['#f8f1e0', '#2c2b2f'] : ['#8fb0e2', '#12245c'];
      list.forEach((c, i) => { const a = i * step; g.beginPath(); g.arc(0, 0, R - 1, a - step / 2, a + step / 2 + .001); g.arc(0, 0, r0 * .9, a + step / 2 + .001, a - step / 2, true); g.closePath(); g.fillStyle = col(c)[0]; g.fill(); });
      g.beginPath(); for (let i = 0; i < N; i++) { const a = (i + .5) * step; g.moveTo(Math.cos(a) * r0 * .9, Math.sin(a) * r0 * .9); g.lineTo(Math.cos(a) * R, Math.sin(a) * R); } g.strokeStyle = '#1238a0'; g.lineWidth = Math.max(1, S / 1500); g.stroke();
      if (ringImg.complete && ringImg.naturalWidth) g.drawImage(ringImg, -R, -R, S, S); else { g.beginPath(); g.arc(0, 0, r0, 0, TAU); g.fillStyle = '#1238a0'; g.fill(); }
      const fs = Math.min(13 * S / css, R * step * .74); g.textAlign = 'left'; g.textBaseline = 'middle';
      if (fs * css / S >= 5) list.forEach((c, i) => { g.save(); g.rotate(i * step + Math.PI); g.fillStyle = col(c)[1]; let n = cname(c), f = fs; g.font = `600 ${f}px Jost`; const max = R * .225; const wd = g.measureText(n).width; if (wd > max) { f = Math.max(fs * .72, fs * max / wd); g.font = `600 ${f}px Jost`; while (g.measureText(n).width > max && n.length > 4) n = n.replace(/.…?$/, '') + '…'; } g.fillText(n, -R + S * .008, f * .04); g.restore(); });
      // la misma rueda, barrida entre un radio y el siguiente: lo que ve el ojo cuando gira deprisa
      const b = Math.round(S / 2); blur.width = blur.height = b; const x = blur.getContext('2d'); x.translate(b / 2, b / 2);
      for (let k = 0; k < 14; k++) { x.save(); x.rotate((k / 13 - .5) * step * 2.6); x.globalAlpha = 1 / (k + 1); x.drawImage(cvs, -b / 2, -b / 2, b, b); x.restore(); }
    }
    const spoke = a => ((Math.round((Math.PI - a) / step) % N) + N) % N, rest = i => Math.PI - i * step;   // el puntero está a la izquierda (180°)
    const wrap = d => Math.atan2(Math.sin(d), Math.cos(d));
    const label = (i, on = true) => { if (on && shown !== i) { shown = i; tag.textContent = cname(list[i]); tag.style.transform = ''; const k = picked.clientWidth * .84 / tag.scrollWidth; if (k < 1) tag.style.transform = `scale(${k})`; } };
    const tagOn = on => { if (picked.hidden === on) { picked.hidden = !on; if (on) { const i = shown; shown = -1; label(i < 0 ? tick : i); } } };

    /* Una sola física para todo: botón, dedo, ratón, rueda del ratón y teclado.
       Rozamiento de aire (K) y de eje (C): la velocidad cae sola y la distancia tiene fórmula exacta,
       así que cualquier impulso acaba justo en un radio sin correcciones a la vista. */
    const K = .0006, F = 3e-7, coast = u => u / K - F / (K * K) * Math.log(1 + u * K / F), lasts = u => Math.log(1 + u * K / F) / K, at = (u, t) => (u + F / K) / K * (1 - Math.exp(-K * t)) - F / K * t;
    const speed = (u, t) => (u + F / K) * Math.exp(-K * t) - F / K;
    // empujón: coge aire hacia atrás y sale; PUSH[k] = distancia recorrida en el instante k/100, en unidades de velocidad final × duración
    const curve = dip => { const o = [0]; for (let k = 1; k <= 100; k++) { const x = (k - .5) / 100; o.push(o[k - 1] + (x * x * (3 - 2 * x) - dip * Math.sin(Math.PI * x) * (1 - x) ** 2) / 100); } return o; }, HARD = curve(.55), SOFT = curve(0);
    function aim(D, push, ms) { let lo = 0, hi = .2; for (let k = 0; k < 48; k++) { const u = (lo + hi) / 2; (push ? u * ms * push[100] : 0) + coast(u) < D ? lo = u : hi = u; } return (lo + hi) / 2; }
    function launch(i, D, sg, push, ms) { const over = Math.min(.32 * step, D * .3); const u = aim(D + over, push, ms); run = { i, sg, u, a0: ang, t: 0, push, ms: push ? ms : 0, over }; mode = 'run'; poster.classList.add('spinning'); poster.classList.remove('won'); wake(); }
    function go(i, turns) { // hasta un radio concreto
      if (still()) return settle(i); let d = wrap(rest(i) - ang); if (turns) { if (d < 0) d += TAU; launch(i, d + TAU * turns, 1, HARD, 520); } else if (Math.abs(d) < 1e-4) settle(i); else launch(i, Math.abs(d), Math.sign(d), SOFT, 260); }
    function release(u) { // soltar con la velocidad que lleve
      const s = Math.sign(u) || 1; u = Math.min(.03, Math.abs(u)); if (u < .00035 || still()) { const i = spoke(ang), o = wrap(ang - rest(i)); if (still()) return settle(i); run = { i, back: o, t: 0 }; mode = 'back'; return wake(); }
      const i = spoke(ang + s * coast(u)); let D = s * (rest(i) - ang); D = ((D % TAU) + TAU) % TAU; const full = coast(u); D += TAU * Math.max(0, Math.round((full - D) / TAU)); launch(i, D, s, null, 0); }

    let was = {}; const st = (el, k, v) => { if (was[k] !== v) { was[k] = v; el.style[k[0] === 'o' ? 'opacity' : k[0] === 'd' ? 'visibility' : 'transform'] = v; } };   // solo se toca lo que cambia
    function put() {
      const tr = `rotate(${ang}rad)`; const o = Math.max(0, Math.min(1, (Math.abs(v) - .0035) / .008)); st(cvs, 'tc', tr); if (o) st(blur, 'tb', tr); st(blur, 'o', o.toFixed(3)); st(blur, 'd', o ? 'visible' : 'hidden');
      st(ptr, 'tp', `translate(-62%,-50%) rotate(${(flick + Math.sin(seen * .11) * Math.min(2.6, Math.abs(v) * 420) * (mode === 'idle' ? 0 : 1)).toFixed(2)}deg)`); st(lady, 'tl', `rotate(${lean.toFixed(2)}deg)`);
    }
    function frame(now) {
      raf = 0; if (dead) return; const dt = Math.min(48, Math.max(1, now - seen)), was = ang; seen = now;
      if (mode === 'idle') { calm += dt; ang += dt * .000022 * Math.max(0, Math.min(1, (30000 - calm) / 4000)); }   // si nadie la toca en medio minuto, se para sola
      else if (mode === 'run') {
        const r = run; r.t += dt; let x; if (r.t < r.ms) { const k = r.t / r.ms * 100, j = Math.floor(k); x = r.u * r.ms * (r.push[j] + (r.push[Math.min(100, j + 1)] - r.push[j]) * (k - j)); }
        else { const t2 = r.t - r.ms, T = lasts(r.u); x = (r.push ? r.u * r.ms * r.push[100] : 0) + at(r.u, Math.min(t2, T)); if (t2 >= T) { mode = 'back'; run = { i: r.i, back: r.sg * r.over, t: 0 }; } }
        ang = r.a0 + r.sg * x;
      } else if (mode === 'back') { // el puntero empuja la rueda hasta el centro del radio
        const r = run; r.t += dt; ang = rest(r.i) + r.back * Math.exp(-r.t / 120) * Math.cos(r.t / 75); if (r.t > 620) { v = 0; return settle(r.i); }
      }
      const nv = wrap(ang - was) / dt; v = mode === 'drag' ? v : nv;
      const u = spoke(ang); if (u !== tick) { const n = Math.min(4, Math.abs(wrap((u - tick) * step)) / step); tick = u; fv -= (Math.sign(nv) || 1) * (1.1 + .25 * n) * (mode === 'idle' ? .35 : 1); }
      for (let k = 0; k < 4; k++) { const h = dt / 4; fv += (-flick * .0042 - fv * .055) * h; flick += fv * h * .55; } flick = Math.max(-19, Math.min(19, flick));
      lean += (Math.max(-.8, Math.min(.8, v * 46)) - lean) * (1 - Math.exp(-dt / 260));
      if (mode === 'drag' || ((mode === 'run' || mode === 'back') && Math.abs(v) < .00062)) { tagOn(true); label(tick); } else if (mode === 'run') tagOn(false);
      put(); if ((mode !== 'rest' && !(mode === 'idle' && calm > 30000)) || Math.abs(flick) > .05 || Math.abs(lean) > .01) wake();
    }
    const wake = () => { if (!raf && !dead) { const t0 = performance.now(); if (t0 - seen > 60) seen = t0 - 16; raf = requestAnimationFrame(frame); } };
    const refit = fit(h1, () => tall() ? Math.max(104, innerWidth * .15) : Math.min(innerHeight * .25, 230), 2, tall);
    function settle(i, quiet) {
      const c = list[i]; last = c.id; if (!quiet) navigator.vibrate?.(12); mode = 'rest'; run = null; v = 0; ang = rest(i); tick = i; put(); wake(); shown = -1; tagOn(true); label(i);
      h1.textContent = cname(c); refit(); say.textContent = verdict(c); open.hidden = false; open.href = `#/pais/${c.id}`; open.textContent = t('Abrir su ficha', 'Open its file'); spin.textContent = t('Girar otra vez', 'Spin again'); poster.classList.add('won'); poster.classList.remove('spinning');
      load(`c/${c.id}.json`).catch(() => { }); // lista antes de que la pidas
      if (!quiet && document.activeElement !== wheel && !inp.matches(':focus')) open.focus({ preventScroll: true });
    }
    spin.onclick = () => { const r = new Uint32Array(1); crypto.getRandomValues(r); go(Math.floor(r[0] / 2 ** 32 * N), 4); };

    // Con la mano: agarrar en cualquier momento (también en marcha), lanzar, o tocar un país.
    const polar = e => { const r = drag && box || wheel.getBoundingClientRect(), x = e.clientX - r.x - r.width / 2, y = e.clientY - r.y - r.height / 2; return [Math.atan2(y, x), Math.hypot(x, y) / (r.width / 2)]; };
    const over = e => { const [a, r] = polar(e); return r > .68 && r < 1 ? ((Math.round((a - ang) / step) % N) + N) % N : -1; };
    const glow = i => { lit.hidden = i < 0; if (i >= 0) lit.style.transform = `rotate(${ang + i * step}rad)`; };
    wheel.onpointerdown = e => { if (e.button) return; e.preventDefault(); wheel.focus({ preventScroll: true }); glow(-1); box = wheel.getBoundingClientRect(); const [a] = polar(e); drag = { a, tm: performance.now(), moved: 0, was: mode }; mode = 'drag'; v = 0; run = null; wheel.setPointerCapture(e.pointerId); poster.classList.add('held'); wake(); };
    wheel.onpointermove = e => {
      if (!drag) { if (e.pointerType === 'mouse') glow(mode === 'run' || mode === 'back' ? -1 : over(e)); return; }
      const [a] = polar(e), d = wrap(a - drag.a), now = performance.now(), dt = Math.max(1, now - drag.tm); drag.a = a; drag.tm = now; drag.moved += Math.abs(d); ang += d; const k = 1 - Math.exp(-dt / 45); v += (d / dt - v) * k; if (drag.moved > .02) { poster.classList.add('spinning'); poster.classList.remove('won'); } wake(); };
    wheel.onpointerup = wheel.onpointercancel = e => { if (!drag) return; const g = drag; drag = null; poster.classList.remove('held');
      if (e.type === 'pointerup' && g.moved < .02) { const i = over(e); if (g.was !== 'run' && i >= 0) return go(i); return g.was === 'idle' ? (mode = 'idle', tagOn(false), wake()) : release(0); }
      release(performance.now() - g.tm > 80 ? 0 : v); };
    wheel.onpointerleave = () => glow(-1);
    wheel.addEventListener('wheel', e => { e.preventDefault(); const d = (Math.abs(e.deltaY) > Math.abs(e.deltaX) ? -e.deltaY : e.deltaX) * (e.deltaMode ? 18 : 1); glow(-1); if (mode !== 'drag') { mode = 'drag'; run = null; v = 0; } const dt = Math.max(8, performance.now() - (wheel._t || 0)); wheel._t = performance.now(); ang += d * .0005; v += (Math.max(-.009, Math.min(.009, d * .0005 / Math.max(16, Math.min(60, dt)))) - v) * .3; poster.classList.add('spinning'); poster.classList.remove('won'); wake(); clearTimeout(wt); wt = setTimeout(() => !dead && !drag && release(v * .7), 90); }, { passive: false });
    wheel.onkeydown = e => { const k = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1, PageDown: 10, PageUp: -10 }[e.key]; if (k) { e.preventDefault(); const from = run ? run.i : tick; go(((from + k) % N + N) % N); } else if (e.key === ' ') { e.preventDefault(); spin.click(); } else if (e.key === 'Enter' && !open.hidden) open.click(); };

    // buscador
    const inp = $('.find input'), hits = $('#hits'); let sel = -1, items = [];
    const all = pool();
    const close = () => { hits.hidden = true; inp.setAttribute('aria-expanded', 'false'); sel = -1; inp.removeAttribute('aria-activedescendant'); };
    const mark = () => [...hits.children].forEach((li, i) => { li.setAttribute('aria-selected', i === sel); if (i === sel) inp.setAttribute('aria-activedescendant', li.id); });
    inp.oninput = () => { const q = inp.value.trim(); if (!q) return close(); items = find(all, q, 6); sel = items.length ? 0 : -1;
      hits.innerHTML = items.map((x, i) => `<li role="option" id="hit${i}"><a tabindex="-1" href="${x.h}">${esc(x.n)}<span>${esc(x.s)}</span></a></li>`).join('') || `<li class="none">${t('Nada con ese nombre. Prueba con el país.', 'Nothing by that name. Try the country.')}</li>`; hits.hidden = false; inp.setAttribute('aria-expanded', 'true'); mark(); };
    inp.onkeydown = e => { if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); if (items.length) { sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length; mark(); } } else if (e.key === 'Escape') close(); };
    $('.find').onsubmit = e => { e.preventDefault(); if (items[sel] && !hits.hidden) location.hash = items[sel].h; };
    const off = e => { if (!e.target.closest('.find')) close(); }; document.addEventListener('pointerdown', off);

    const size = () => { paint(); put(); refit(); }; let tm; const onsize = () => { clearTimeout(tm); tm = setTimeout(size, 120); };
    addEventListener('resize', onsize); size(); Promise.all([ringImg.decode().catch(() => { }), document.fonts.load('600 12px Jost').catch(() => { })]).then(() => !dead && size());
    ang = Math.PI; if (last) settle(list.findIndex(c => c.id === last), true); else wake();
    return () => { dead = true; cancelAnimationFrame(raf); clearTimeout(wt); clearTimeout(tm); removeEventListener('resize', onsize); document.removeEventListener('pointerdown', off); };
  }
  return { html, mount, title: '' };
}
