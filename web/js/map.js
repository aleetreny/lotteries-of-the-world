// Mapa del mundo (Natural Earth). Un color por tramo, nombre al pasar por encima, ficha al tocar.
import { t, esc, C, W, cname } from './lib.js';
let M = null; export const world = async () => M ||= await fetch('art/world.json').then(r => r.json());
const S3 = Math.sqrt(3), A = [1.340264, -.081106, .000893, .003796];
const raw = (lon, lat) => { const a = Math.asin(S3 / 2 * Math.sin(lat * Math.PI / 180)), a2 = a * a, a6 = a2 ** 3; return [2 * S3 * lon * Math.PI / 180 * Math.cos(a) / (3 * (A[0] + 3 * A[1] * a2 + a6 * (7 * A[2] + 9 * A[3] * a2))), a * (A[0] + A[1] * a2 + a6 * (A[2] + A[3] * a2))]; };
const XM = raw(180, 0)[0], TOP = raw(0, 84)[1];
export const project = (lon, lat) => { let l = lon - 11; if (l < -180) l += 360; if (l > 180) l -= 360; const [x, y] = raw(l, lat), k = 1000 / XM; return [(x + XM) * k, (TOP - y) * k]; };

// fill(id) -> clase de color; tip(id) -> texto; dots -> [{x,y,tip,i}]
export function draw({ fill, tip, dots = [], label }) {
  const ids = Object.keys(M.c), one = i => { const f = C[i] ? fill(i) || 'q-' : 'q-', a = C[i] ? ` data-c="${i}" data-tip="${esc(tip(i))}"` : ''; return `<path d="${M.c[i]}" class="${f}"${a}/>`; };
  return `<svg class="world" viewBox="0 0 ${M.w} ${M.h}" role="img" aria-label="${esc(label)}">${ids.map(one).join('')}${dots.length ? '' : Object.entries(M.p).filter(([i]) => C[i]).map(([i, [x, y]]) => `<circle cx="${x}" cy="${y}" r="6.5" class="${fill(i) || 'q-'}" data-c="${i}" data-tip="${esc(tip(i))}"/>`).join('')}${dots.map(d => `<circle class="spot" cx="${d.x.toFixed(1)}" cy="${d.y.toFixed(1)}" r="8" data-i="${d.i}" data-tip="${esc(d.tip)}"/>`).join('')}</svg>`;
}
// Acerca la vista a un continente con el mismo mapa.
export function zoom(svg, region) {
  let b = [0, 0, M.w, M.h]; if (region) { let x0 = 1e9, y0 = 1e9, x1 = 0, y1 = 0; svg.querySelectorAll('[data-c]').forEach(p => { if (C[p.dataset.c].region !== region || ['RU', 'US', 'FR', 'PF', 'CK', 'WS', 'TO', 'NU', 'AS', 'KI', 'GL', 'TV'].includes(p.dataset.c) && region !== 'Oceania') return; const q = p.getBBox(); x0 = Math.min(x0, q.x); y0 = Math.min(y0, q.y); x1 = Math.max(x1, q.x + q.width); y1 = Math.max(y1, q.y + q.height); }); const pad = 24, w0 = x1 - x0 + pad * 2, h0 = y1 - y0 + pad * 2, r = M.w / M.h, w = Math.max(w0, h0 * r), h = w / r; b = [Math.max(0, Math.min(M.w - w, (x0 + x1 - w) / 2)), Math.max(0, Math.min(M.h - h, (y0 + y1 - h) / 2)), w, h]; }
  const a = svg.getAttribute('viewBox').split(' ').map(Number), s = performance.now(), ms = matchMedia('(prefers-reduced-motion:reduce)').matches ? 1 : 520; const id = svg._z = (svg._z || 0) + 1;
  (function f(n) { if (svg._z !== id || !svg.isConnected) return; const k = Math.min(1, Math.max(0, (n - s) / ms)), e = k < .5 ? 4 * k ** 3 : 1 - (-2 * k + 2) ** 3 / 2; svg.setAttribute('viewBox', a.map((v, i) => v + (b[i] - v) * e).join(' ')); svg.style.setProperty('--z', (a[2] + (b[2] - a[2]) * e) / M.w); if (k < 1) requestAnimationFrame(f); })(s);
}
// Cinco tramos con el mismo número de países.
export function bins(vals, n = 5) { const v = [...vals].sort((a, b) => a - b), q = []; for (let i = 1; i < n; i++) { const x = v[Math.floor(v.length * i / n)]; if (x > (q.at(-1) ?? v[0])) q.push(x); } return q; }
export const bin = (q, v) => q.filter(x => v >= x).length;
