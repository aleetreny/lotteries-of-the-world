// Figuras que explican sin texto: cómo se juega, qué probabilidad hay, dónde queda un país frente al resto.
import { t, num, pct, esc, year, lang, G, C, cname, gname, oneIn, W, w, usd, lede } from './lib.js';
import { draw as worldMap } from './map.js';
const N = (x, d = 1) => +x.toFixed(d);

// ---------- cómo se juega
// Marca k casillas repartidas por la parrilla: es un ejemplo de apuesta, no una predicción.
const sample = (k, n) => { const s = new Set(); for (let i = 0; i < k; i++) { let v = Math.floor((i + .5) * n / k + ((i * 7) % 5 - 2) * n / k / 7); while (s.has(v) || v >= n) v = (v + 1) % n; s.add(v); } return s; };
function grid(n, k, cls = '') {
  const cols = n <= 12 ? Math.min(n, 6) : n <= 35 ? 7 : n <= 60 ? 10 : 15, on = sample(k, n), rows = Math.ceil(n / cols), s = 30; let h = '';
  for (let i = 0; i < n; i++) { const x = (i % cols + .5) * s, y = (Math.floor(i / cols) + .5) * s, a = on.has(i); h += `<circle cx="${x}" cy="${y}" r="12.4"${a ? ' class="on"' : ''}/>` + (n <= 90 ? `<text x="${x}" y="${y}" dy=".37em"${a ? ' class="on"' : ''}>${i + 1}</text>` : ''); }
  return `<svg class="slip ${cls}" viewBox="0 0 ${cols * s} ${rows * s}" style="width:${cols * s}px" aria-hidden="true">${h}</svg>`;
}
const kn = (k, one, many) => `${num(k)} ${k === 1 ? one : many}`;
export function howto(g) {
  const f = g.mechanic_family, k = g.current_main_pick_k, n = g.current_main_pool_n, m = g.current_bonus_pick_m, b = g.current_bonus_pool_b, same = g.bonus_from_same_pool; let art = '', say = '';
  if ((f === 'matrix_draw' || f === 'matrix_plus_bonus' || f === 'annuity_matrix' || f === 'hybrid') && k && n && k < n && ['own', 'main', 'half', 'refund'].includes(g.bet)) {
    const own = g.bet === 'own'; art = grid(n, k) + (own ? `<span class="plus" aria-hidden="true">+</span>${grid(b, m, 'x')}` : '');
    say = t(`Eliges ${kn(k, 'número', 'números')} del 1 al ${n}${own ? ` y ${m === 1 ? 'uno' : m} más del 1 al ${b}` : ''}. El premio mayor es para quien los acierta todos.${g.bet === 'half' ? ' También gana quien no acierta ninguno.' : g.bet === 'refund' ? ' El boleto lleva además una cifra del 0 al 9, el reintegro: para llevarte el bote también tiene que coincidir.' : m && same ? ' Del mismo bombo sale además una bola extra, que solo cuenta para premios menores.' : ''}${f === 'annuity_matrix' ? ' Se cobra poco a poco, en forma de renta.' : ''}`,
      `You choose ${kn(k, 'number', 'numbers')} from 1 to ${n}${own ? ` and ${m === 1 ? 'one' : m} more from 1 to ${b}` : ''}. The top prize goes to whoever matches them all.${g.bet === 'half' ? ' Matching none of them wins too.' : g.bet === 'refund' ? ' The ticket also carries a digit from 0 to 9, the reintegro: to win the jackpot it has to match too.' : m && same ? ' An extra ball comes from the same drum and only counts for lower prizes.' : ''}${f === 'annuity_matrix' ? ' It is paid little by little, as an income.' : ''}`);
  } else if (f === 'keno_style' && k && n) { art = grid(n, k); say = t(`En cada sorteo salen ${k} bolas de ${n}. Tú marcas unas pocas y ganas según cuántas coincidan.`, `Each draw brings out ${k} balls of ${n}. You mark a few and win according to how many match.`); }
  else if (f === 'digits_draw' && k) { const d = [3, 8, 1, 5, 0, 7, 2].slice(0, k); art = `<svg class="reels" viewBox="0 0 ${k * 64} 120" style="width:${k * 64}px" aria-hidden="true">${d.map((v, i) => `<g transform="translate(${i * 64 + 4} 0)"><rect width="56" height="120"/><text x="28" y="22">${(v + 9) % 10}</text><text x="28" y="75" class="mid">${v}</text><text x="28" y="113">${(v + 1) % 10}</text></g>`).join('')}</svg>`; say = t(`Se ${k === 1 ? 'saca una cifra' : `sacan ${k} cifras`}, cada una del 0 al 9. Para el premio mayor hay que acertarlas todas en su orden.`, `${k === 1 ? 'One digit is' : `${k} digits are`} drawn, each from 0 to 9. For the top prize you must match them all in order.`); }
  else if (f === 'passive_raffle_ticket') { const x = g.latestTicket || '00000'; art = `<svg class="stub" viewBox="0 0 300 130" style="width:300px" aria-hidden="true"><path d="M2 2H298V44A21 21 0 0 0 298 86V128H2V86A21 21 0 0 0 2 44Z"/><path d="M226 8V122" class="cut"/><text x="114" y="86" textLength="150" lengthAdjust="spacingAndGlyphs">${esc(x)}</text></svg>`; say = t('No eliges nada: compras un billete con un número ya impreso y esperas a que salga del bombo.', 'You choose nothing: you buy a ticket with a number already printed and wait for it to come out of the drum.'); }
  else if (f === 'prize_linked_savings_benchmark') say = t('Compras bonos y puedes recuperar tu dinero cuando quieras. Los intereses de todos se juntan y se sortean cada mes.', 'You buy bonds and can cash them in whenever you like. Everyone’s interest is pooled and drawn every month.');
  else if (f === 'regional_wheels') { art = grid(n || 90, k || 5); say = t(`Cada ciudad tiene su rueda y de cada una salen ${k || 5} números de ${n || 90}. Eliges rueda, números y cuántos crees que van a acertar.`, `Each city has its own wheel, and each draws ${k || 5} numbers of ${n || 90}. You choose the wheel, the numbers and how many you think will match.`); }
  return say ? `<figure class="howto">${art ? `<div>${art}</div>` : ''}<figcaption>${say}${art && f !== 'passive_raffle_ticket' ? ` <small>${t('El dibujo es una apuesta de ejemplo.', 'The drawing is a sample bet.')}</small>` : ''}</figcaption></figure>` : '';
}

// ---------- probabilidad
const YR = { daily: 365, twice_weekly: 104, bi_weekly: 104, three_times_weekly: 156, tri_weekly: 156, twice_daily: 730, weekly: 52, thrice_daily: 1095, three_times_daily: 1095, four_times_weekly: 208, five_times_weekly: 260, six_times_weekly: 312, four_times_daily: 1460, five_times_daily: 1825, monthly: 12, annual: 1 };
export function heads(N) { // tantas caras seguidas como log2(N)
  const k = Math.max(1, Math.round(Math.log2(N))), s = 34, cols = Math.min(k, 13);
  return `<figure class="coins"><svg viewBox="0 0 ${cols * s} ${Math.ceil(k / cols) * s}" style="width:${cols * s}px" aria-hidden="true">${Array.from({ length: k }, (_, i) => `<g transform="translate(${(i % cols + .5) * s} ${(Math.floor(i / cols) + .5) * s})"><circle r="14.5"/><path d="M-1 -8c4-2 8 1 7 6-1 3 1 4 0 5l-2 0 0 4-5 1 0 3-6 0c1-5-2-7-1-12 .5-4 3-6 7-7Z"/></g>`).join('')}</svg><figcaption>${t(`Es como lanzar una moneda y sacar cara ${k} veces seguidas.`, `Like tossing a coin and getting heads ${k} times in a row.`)}</figcaption></figure>`;
}
export function patience(N, freq) { const y = YR[freq]; if (!y) return ''; const a = N / y; if (a < 1.5) return ''; return t(`Con una apuesta en cada sorteo, el premio mayor llegaría de media una vez cada ${num(a < 100 ? Math.round(a) : Number(a.toPrecision(2)))} años.`, `With one bet in every draw, the top prize would come on average once every ${num(a < 100 ? Math.round(a) : Number(a.toPrecision(2)))} years.`); }

// Regla con todos los valores del archivo y este en rojo.
export function strip(vals, me, { log = false, fmt = num, lo, hi, tip = null, w: Wd = 520 } = {}) {
  const f = log ? Math.log10 : x => x, a = Math.min(...vals.map(f)), b = Math.max(...vals.map(f)), X = v => 8 + (f(v) - a) / (b - a || 1) * (Wd - 16), x = X(me);
  return `<svg class="strip" viewBox="0 0 ${Wd} 62" role="img" aria-label="${esc(fmt(me))}"><path class="ticks" d="${vals.map(v => `M${N(X(v))} 14V38`).join('')}"/><path class="me" d="M${N(x)} 6V42"/><circle class="me" cx="${N(x)}" cy="7" r="6"/><text x="8" y="58">${esc(lo ?? fmt(Math.min(...vals)))}</text><text x="${Wd - 8}" y="58" text-anchor="end">${esc(hi ?? fmt(Math.max(...vals)))}</text></svg>`;
}
export function difficulty(g) {
  const all = W.games.filter(x => x.jackpot_odds_denominator).map(x => x.jackpot_odds_denominator), n = g.jackpot_odds_denominator, r = all.filter(x => x < n).length / all.length;
  return `<figure class="rank">${strip(all, n, { log: true, lo: t('más fácil', 'easier'), hi: t('más difícil', 'harder') })}<figcaption>${r > .5 ? t(`Más difícil que ${pct(r * 100, 0)} de los juegos del archivo. Cada raya es uno.`, `Harder than ${pct(r * 100, 0)} of the games on file. Each line is one.`) : t(`Más fácil que ${pct((1 - r) * 100, 0)} de los juegos del archivo. Cada raya es uno.`, `Easier than ${pct((1 - r) * 100, 0)} of the games on file. Each line is one.`)}</figcaption></figure>`;
}
// Aciertos dibujados: bolas llenas las que hay que acertar.
export const tier = (hit, k, m) => { const [a, b] = hit, tot = Math.min(12, Math.max(a, k || a)); return `<span class="hitrow" role="img" aria-label="${esc(t(`${a} aciertos`, `${a} matches`) + (b ? t(' y el extra', ' plus the bonus') : ''))}">${Array.from({ length: tot }, (_, i) => `<i${i < a ? ' class="on"' : ''}></i>`).join('')}${m || b ? Array.from({ length: Math.max(m || 0, b) }, (_, i) => `<i class="x${i < b ? ' on' : ''}"></i>`).join('') : ''}</span>`; };

// Cómo ha cambiado la dificultad con cada cambio de reglas (escala logarítmica).
export function ladder(rs) {
  const r = rs.filter(x => x.n); if (r.length < 2) return ''; const mx = Math.max(...r.map(x => Math.log10(x.n))), mn = Math.min(...r.map(x => Math.log10(x.n))), z = Math.max(0, mn - (mx - mn) * .6 - .4);
  return `<figure class="ladder"><ol>${r.map(x => `<li><time>${x.y || ''}</time><b>${esc(x.m || '')}</b><span class="tr"><i style="width:${N((Math.log10(x.n) - z) / (mx - z) * 100)}%"></i></span><span class="vl">${oneIn(x.n)}</span></li>`).join('')}</ol><figcaption>${t('Cuanto más larga la barra, más difícil llevarse el premio mayor. La escala es logarítmica: un poco más de barra es mucho más de dificultad.', 'The longer the bar, the harder it is to win the top prize. The scale is logarithmic: a little more bar means a lot more difficulty.')}</figcaption></figure>`;
}

// ---------- personas
// 100 dibujos y unos cuantos en azul: personas, boletos o sorteos.
const UNIT = { man: '<circle cx="12" cy="7" r="5.6"/><path d="M5 15h14q2 0 2 2v13h-4v15h-4V32h-2v13H7V30H3V17q0-2 2-2Z"/>', ticket: '<path d="M1 10H23V20A5 5 0 0 0 23 30V40H1V30A5 5 0 0 0 1 20Z"/>', ball: '<circle cx="12" cy="24" r="10.5"/>' };
export function people(p, caption, kind = 'man') {
  const n = Math.round(p); let h = ''; for (let i = 0; i < 100; i++) h += `<use href="#u-${kind}" x="${(i % 25) * 24}" y="${Math.floor(i / 25) * 50}"${i < n ? ' class="on"' : ''}/>`;
  return `<figure class="people"><svg viewBox="0 0 600 198" role="img" aria-label="${n} ${t('de cada 100', 'out of 100')}"><defs><g id="u-${kind}">${UNIT[kind]}</g></defs>${h}</svg><figcaption>${caption(n)}</figcaption></figure>`;
}

// ---------- tiempo
// Línea de tiempo: cada punto es un hecho; si coinciden se apilan.
export function timeline(ev) {
  const e = ev.filter(x => x.y != null).sort((a, b) => a.y - b.y); if (e.length < 4) return ''; const W0 = innerWidth < 760 ? 560 : 1200, y1 = 2026, old = e[0].y < 1400, y0 = old ? 1400 : Math.floor(e[0].y / 50) * 50, X = y => 10 + (Math.max(y0, y) - y0) / (y1 - y0) * (W0 - 20), stack = {}, r = 7;
  const pts = e.map(x => { const c = Math.round(X(x.y) / 15), k = stack[c] = (stack[c] || 0) + 1; return { ...x, cx: Math.max(r + 1, Math.min(W0 - r - 1, c * 15)), k }; }), top = Math.max(...Object.values(stack)), H = Math.min(top, 20) * 16 + 34, step = y1 - y0 > 400 ? 100 : y1 - y0 > 180 ? 50 : 25;
  let ax = ''; for (let y = y0; y <= y1; y += step) ax += `<path d="M${N(X(y))} ${H - 24}v6"/><text x="${N(X(y))}" y="${H - 3}" text-anchor="${y === y0 ? 'start' : 'middle'}">${y === y0 && old ? t('antes', 'before') : y}</text>`;
  return `<figure class="time"><svg viewBox="0 0 ${W0} ${H}" role="img" aria-label="${esc(t(`Línea del tiempo de ${year(e[0].y)} a ${year(e.at(-1).y)}`, `Timeline from ${year(e[0].y)} to ${year(e.at(-1).y)}`))}"><path class="axis" d="M0 ${H - 24}H${W0}"/>${ax}${pts.filter(p => p.k <= 20).map(p => `<circle cx="${p.cx}" cy="${H - 24 - (p.k - .5) * 16}" r="${r}" data-tip="${esc(`${year(p.y)}: ${p.s}`)}"${p.i != null ? ` data-ev="${p.i}"` : ''}/>`).join('')}</svg></figure>`;
}
// Cuántos hechos por época; al tocar una barra se filtra la lista.
export function eras(ys) {
  const b = {}, key = y => y < 1500 ? -1 : Math.floor((y - 1500) / 25); ys.forEach(y => b[key(y)] = (b[key(y)] || 0) + 1); const ks = Array.from({ length: 23 }, (_, i) => i - 1), mx = Math.max(...Object.values(b));
  return `<div class="eras" role="group" aria-label="${t('Filtrar por época', 'Filter by period')}">${ks.map(k => { const n = b[k] || 0, a = k < 0 ? -9999 : 1500 + k * 25, z = k < 0 ? 1499 : a + 24, L = k < 0 ? t('Antes de 1500', 'Before 1500') : `${a}–${Math.min(z, 2026)}`; return `<button type="button" data-a="${a}" data-z="${z}" data-tip="${esc(`${L}: ${num(n)}`)}" aria-label="${esc(`${L}: ${num(n)}`)}" aria-pressed="false"${n ? '' : ' disabled'}><i style="height:${n ? Math.max(4, n / mx * 100) : 0}%"></i><span>${k < 0 ? t('antes', 'before') : a % 100 ? '' : a}</span></button>`; }).join('')}</div>`;
}

// ---------- enjambre de juegos por dificultad
let hive = ''; export const swarm = list => hive ||= comb(list);   // colocar 600 bolas cuesta: se hace una vez
function comb(list) {
  const W0 = 1200, X = n => 24 + (Math.log10(n) - 1.6) / (8.9 - 1.6) * (W0 - 48), r = 6, d = r * 2 + 1.6, put = [], taken = new Set(), g = list.filter(x => x.jackpot_odds_denominator > 30).sort((a, b) => a.jackpot_odds_denominator - b.jackpot_odds_denominator);
  // panal: cada bola ocupa el hueco libre más cercano a su sitio, así las pilas altas se ensanchan un poco
  const cell = []; for (let y = -9; y <= 9; y++) for (let x = -5; x <= 5; x++) cell.push([x, y]);
  for (const x of g) { const c0 = X(x.jackpot_odds_denominator) / d; let best = null; for (const [dx, y] of cell) { const col = Math.round(c0 - (y & 1) / 2) + dx, key = `${col},${y}`; if (taken.has(key)) continue; const cx = (col + (y & 1) / 2) * d, cost = (cx - c0 * d) ** 2 * 5 + (y * d * .87) ** 2; if (!best || cost < best.cost) best = { cost, key, cx, y: y * d * .87 }; } if (!best) continue; taken.add(best.key); put.push({ ...best, x }); }
  const h = Math.max(...put.map(p => Math.abs(p.y))) + 12, H = h * 2 + 34;
  return `<figure class="swarm"><div class="scroll" tabindex="0" role="group" aria-label="${t('Juegos ordenados por dificultad', 'Games ordered by difficulty')}"><svg viewBox="0 0 ${W0} ${N(H)}">${[[100, t('1 entre cien', '1 in a hundred')], [1e4, t('10.000', '10,000')], [1e6, t('un millón', 'a million')], [1e8, t('cien millones', 'a hundred million')]].map(([v, l]) => `<path class="axis" d="M${N(X(v))} 0V${N(H - 26)}"/><text x="${N(X(v))}" y="${N(H - 6)}" text-anchor="middle">${l}</text>`).join('')}${put.map(p => `<a href="#/juego/${p.x.game_id}" tabindex="-1"><circle cx="${N(p.cx)}" cy="${N(h + p.y)}" r="${r}" data-g="${p.x.game_id}" data-tip="${esc(`${gname(p.x)}${p.x.iso2 === 'INTL' ? '' : `, ${cname(p.x.iso2)}`}: ${oneIn(p.x.jackpot_odds_denominator)}`)}"/></a>`).join('')}</svg></div><figcaption>${t('Cada bola es un juego: a la izquierda, los premios mayores más fáciles; a la derecha, los casi imposibles. Toca una para abrirla.', 'Each ball is a game: the easiest top prizes on the left, the near-impossible ones on the right. Tap one to open it.')}</figcaption></figure>`;
}

// ---------- antes y después (dos valores por fila)
export function dumbbell(rows, { fmt = num, a, b }) {
  const all = rows.flatMap(r => [r.a, r.b, 0]), lo = Math.min(...all), hi = Math.max(...all), P = v => N((v - lo) / (hi - lo) * 100, 2);
  return `<div class="legend"><span><i class="k2"></i>${esc(a)}</span><span><i class="k1"></i>${esc(b)}</span></div><ol class="bells">${rows.map(r => `<li><span class="lb">${r.html}</span><span class="tr"><u style="left:${P(0)}%"></u><s style="left:${Math.min(P(r.a), P(r.b))}%;width:${Math.abs(P(r.a) - P(r.b))}%"></s><i class="k2" style="left:${P(r.a)}%" data-tip="${esc(`${a}: ${fmt(r.a)}`)}"></i><i class="k1" style="left:${P(r.b)}%" data-tip="${esc(`${b}: ${fmt(r.b)}`)}"></i></span><span class="vl">${fmt(r.a)}<small>${fmt(r.b)}</small></span></li>`).join('')}</ol>`;
}

// ---------- bombos: cómo funciona cada sistema
const ball = (x, y, r = 9, c = '') => `<circle class="b ${c}" cx="${x}" cy="${y}" r="${r}"/>`;
export const machine = k => { const s = {
  pneumatic_air_mix: `<circle class="glass" cx="100" cy="105" r="72"/><path class="tube" d="M100 33V8H168V40"/>${[[62, 80], [80, 128], [98, 70], [120, 100], [138, 76], [76, 100], [112, 142], [142, 122], [94, 104], [58, 118]].map(p => ball(...p)).join('')}${ball(100, 20, 9, 'on')}<path class="air" d="M84 190v-22M100 194v-28M116 190v-22"/>`,
  gravity_pick_drum: `<circle class="glass" cx="100" cy="88" r="72"/><path class="paddle" d="M52 88H148M100 40V136"/><circle class="hub" cx="100" cy="88" r="9"/>${[[66, 132], [84, 143], [103, 146], [122, 140], [137, 128], [76, 118], [95, 126], [115, 122]].map(p => ball(...p)).join('')}<path class="tube" d="M88 159v14M112 159v14"/>${ball(100, 180, 9, 'on')}`,
  digital_rng: `<rect class="glass" x="26" y="40" width="148" height="104"/><path class="tube" d="M70 170H130M100 144V170"/>${[3, 8, 5].map((d, i) => `<text x="${58 + i * 42}" y="107">${d}</text>`).join('')}`,
  hybrid_physical_to_rng: `<circle class="glass" cx="60" cy="100" r="42"/>${[[44, 92], [62, 84], [76, 104], [56, 116], [40, 112]].map(p => ball(...p, 8)).join('')}<path class="air" d="M108 100h22M122 92l9 8-9 8"/><rect class="glass" x="138" y="70" width="56" height="60"/><text x="166" y="112" style="font-size:36px">7</text>`,
  wooden_boxwood_brass_drum: `<circle class="wood" cx="100" cy="92" r="70"/><path class="paddle" d="M100 22V162M30 92H170M50 42 150 142M150 42 50 142"/><circle class="hub" cx="100" cy="92" r="12"/><path class="tube" d="M40 180 70 150M160 180 130 150M170 92h18v18"/>${ball(100, 178, 9, 'on')}`,
  hardware_quantum_rng: `<circle class="hub" cx="100" cy="100" r="11"/><ellipse class="tube" cx="100" cy="100" rx="82" ry="30"/><ellipse class="tube" cx="100" cy="100" rx="82" ry="30" transform="rotate(60 100 100)"/><ellipse class="tube" cx="100" cy="100" rx="82" ry="30" transform="rotate(120 100 100)"/>${ball(182, 100, 8, 'on')}`,
  manual_blind_urn_historical: `<path class="wood" d="M52 72H148L134 176H66Z"/><path class="paddle" d="M44 72H156"/><path class="arm" d="M150 8C128 22 112 34 104 62"/>${ball(102, 62, 9, 'on')}`,
}[k]; return s ? `<svg class="machine" viewBox="0 0 200 198" aria-hidden="true">${s}</svg>` : ''; };

// ---------- montones de bolas: una por elemento; tocar un montón filtra la lista
// gs: [{k, label, tips: [texto de cada bola]}]; rows los pone tumbados, con el nombre a la izquierda
export const stacks = (gs, name, rows) => `<div class="stacks${rows ? ' rows' : ''}${gs[0]?.art ? ' art' : ''}" role="group" aria-label="${esc(name)}">${gs.map(g => `<button type="button" data-k="${esc(g.k)}" aria-pressed="false" aria-label="${esc(`${g.label}: ${num(g.tips.length)}`)}"${g.tips.length ? '' : ' disabled'}>${g.art || ''}<span class="lb">${esc(g.label)}</span><span class="bs">${g.tips.map(x => `<i data-tip="${esc(x)}"></i>`).join('')}</span><b>${num(g.tips.length)}</b></button>`).join('')}</div>`;

// ---------- figuras que salen del propio texto
const MULT = { millones: 1e6, 'millón': 1e6, million: 1e6, billion: 1e9 }, NUM = '([\\d.,]+)(?: (millones|millón|million|billion))?';
const val = (a, m) => { a = a.replace(/[.,]$/, ''); return m ? +a.replace(lang === 'es' ? /\./g : /,/g, '').replace(',', '.') * MULT[m] : +a.replace(/[.,]/g, ''); };
const CHANGE = new RegExp(t('de 1 entre ', 'from 1 in ') + NUM + t(' a 1 entre ', ' to 1 in ') + NUM), ONE = new RegExp('1 (?:entre|in) ' + NUM), PICK = /\b(\d{1,2}) (?:de|of) (\d{2})\b(?! de |:)/g;
// «6 de 49» en bolas, una probabilidad que cambia en dos barras, un porcentaje en cien personas.
export function drawn(s) {
  s = String(s || ''); let h = '', m = CHANGE.exec(s);
  if (m) { const a = val(m[1], m[2]), b = val(m[3], m[4]), k = Math.max(a, b), z = b / a, row = (l, v, c) => `<li><span>${l}</span><span class="tr"><i class="${c}" style="width:${N(v / k * 100)}%"></i></span><b>${oneIn(v)}</b></li>`; h += `<figure class="odds"><ul>${row(t('Antes', 'Before'), a, 'q1')}${row(t('Después', 'After'), b, 'k3')}</ul><figcaption>${z > 1 ? t(`Ganar el bote pasó a ser ${num(z, z < 10 ? 1 : 0)} veces más difícil.`, `Winning the jackpot became ${num(z, z < 10 ? 1 : 0)} times harder.`) : ''}</figcaption></figure>`; }
  const seen = new Set(), ps = [...s.matchAll(PICK)].filter(([x, k, n]) => +k < +n && +n >= 9 && !seen.has(x) && seen.add(x)).slice(0, 4);
  if (ps.length) h += `<figure class="picks">${ps.map(([, k, n]) => `<div><span class="dots" aria-hidden="true">${Array.from({ length: +n }, (_, i) => `<i${i < +k ? ' class="on"' : ''}></i>`).join('')}</span><span>${t(`${k} de ${n}`, `${k} of ${n}`)}</span></div>`).join('')}</figure>`;
  if (!m && (m = ONE.exec(s)) && val(m[1], m[2]) >= 500) h += heads(val(m[1], m[2]));
  if (m = /(\d{1,2}) ?% (?:de los adultos|of adults)/.exec(s)) h += people(+m[1], n => t(`${n} de cada 100 adultos.`, `${n} out of every 100 adults.`));
  return h;
}

// ---------- cuándo y con qué números es una costumbre
export const months = (st = 'short') => Array.from({ length: 12 }, (_, i) => new Intl.DateTimeFormat(lang === 'es' ? 'es-ES' : 'en-GB', { month: st, timeZone: 'UTC' }).format(Date.UTC(2024, i, 15)).replace('.', '').slice(0, st === 'narrow' ? 1 : 12));
export const rite = u => !u ? '' : (u.m ? `<div class="year" role="img" aria-label="${esc(u.m.map(i => months('long')[i - 1]).join(', '))}">${months().map((n, i) => `<span${u.m.includes(i + 1) ? ' class="on"' : ''}><i></i>${n}</span>`).join('')}</div>` : '')
  + (u.n ? `<ul class="signs">${u.n.map(([n, es, en]) => `<li><i>${esc(n)}</i>${es ? `<span>${esc(t(es, en))}</span>` : ''}</li>`).join('')}</ul>` : '');

// ---------- cómo se extendió la lotería, año a año
export function spread(all) {
  const c = all.filter(x => x.first != null), ys = [...new Set(c.map(x => x.first))].sort((a, b) => a - b), at = Object.fromEntries(c.map(x => [x.id, x.first]));
  const say = i => { const y = ys[i], now = c.filter(x => x.first === y), n = c.filter(x => x.first <= y).length; return `<b class="yr">${year(y)}</b><p class="ct">${n === 1 ? t('1 país', '1 country') : t(`${num(n)} países`, `${num(n)} countries`)}</p><p class="new">${t('Empieza en', 'Starting in')} ${now.slice(0, 7).map(x => `<a href="#/pais/${x.id}">${esc(cname(x))}</a>`).join(', ')}${now.length > 7 ? t(` y ${now.length - 7} más`, ` and ${now.length - 7} more`) : ''}.</p>`; };
  return {
    html: `<section class="sec spread"><h2>${t('Cómo se extendió por el mundo', 'How it spread around the world')}</h2>${lede(t('Pulsa el botón o mueve la bola. En rojo, los países que estrenan lotería ese año; en azul, los que ya la habían tenido.', 'Press the button or move the ball. In red, countries getting their first lottery that year; in blue, those that already had one.'))}<div class="when"><button type="button" class="spin">${t('Ver cómo crece', 'Watch it grow')}</button><input type="range" min="0" max="${ys.length - 1}" value="${ys.length - 1}" aria-label="${t('Año', 'Year')}"></div><div class="now" aria-live="off"></div><figure class="atlas"><div class="mapbox">${worldMap({ fill: () => 'land', tip: i => at[i] == null ? t(`${cname(i)}: sin lotería conocida`, `${cname(i)}: no known lottery`) : t(`${cname(i)}: desde ${year(at[i])}`, `${cname(i)}: since ${year(at[i])}`), label: t('Mapa de la primera lotería de cada país', 'Map of each country’s first lottery') })}</div></figure></section>`,
    mount(root) {
      const box = root.querySelector('.spread'), r = box.querySelector('input'), now = box.querySelector('.now'), b = box.querySelector('.spin'), ps = [...box.querySelectorAll('[data-c]')].filter(p => at[p.dataset.c] != null); let id = 0;
      const paint = () => { const y = ys[+r.value]; now.innerHTML = say(+r.value); r.setAttribute('aria-valuetext', year(y)); ps.forEach(p => { const f = at[p.dataset.c]; p.setAttribute('class', f === y ? 'pick' : f < y ? 'q3' : 'land'); }); };
      const stop = () => { clearInterval(id); id = 0; b.textContent = t('Ver cómo crece', 'Watch it grow'); };
      b.onclick = () => { if (id) return stop(); if (+r.value === ys.length - 1) r.value = 0; paint(); b.textContent = t('Parar', 'Stop'); id = setInterval(() => { if (!box.isConnected || +r.value >= ys.length - 1) return stop(); r.value = +r.value + 1; paint(); }, 190); };
      r.oninput = () => { stop(); paint(); }; box.querySelector('.mapbox').onclick = e => { const p = e.target.closest('[data-c]'); if (p) location.hash = `#/pais/${p.dataset.c}`; }; paint();
    }
  };
}
