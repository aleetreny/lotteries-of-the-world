// Gráficos en SVG/HTML. Un solo eje, marcas finas, cifra al pasar por encima y tabla cuando hace falta.
import { t, num, pct, esc } from './lib.js';

export function line(points, { fmt = num, label = '', step = false } = {}) {
  if (points.length < 3) return '';
  const Wd = innerWidth < 760 ? 520 : 1200, H = 250, L = 6, R = 6, T = 26, B = 26; const xs = points.map(p => p.x), ys = points.map(p => p.y), x0 = Math.min(...xs), x1 = Math.max(...xs), y1 = Math.max(...ys) * 1.06;
  const X = v => L + (v - x0) / (x1 - x0) * (Wd - L - R), Y = v => H - B - v / y1 * (H - T - B);
  const segs = []; points.forEach((p, i) => { if (!i || p.x - points[i - 1].x > 1) segs.push([]); segs.at(-1).push(p); });
  // un precio no sube poco a poco: se mantiene y salta
  if (step) { segs.length = 0; segs.push(points.flatMap((p, i) => i ? [{ x: p.x, y: points[i - 1].y }, p] : [p])); }
  const hi = points.reduce((a, b) => b.y > a.y ? b : a), end = points.at(-1); const bw = (Wd - L - R) / (x1 - x0 + 1);
  // la cifra más alta, centrada en su punto sin salirse; la última, solo si cabe sin pisarla
  const wide = s => s.length * (Wd < 600 ? 11.5 : 8.5), top = fmt(hi.y), fin = fmt(end.y), cx = Math.max(L + wide(top) / 2, Math.min(Wd - R - wide(top) / 2, X(hi.x))), clear = Wd - R - wide(fin) - (cx + wide(top) / 2) > 14 || Math.abs(Y(hi.y) - Y(end.y)) > 30;
  return `<figure class="chart"><svg viewBox="0 0 ${Wd} ${H}" role="img" aria-label="${esc(label)}. ${points[0].x}: ${esc(fmt(points[0].y))}; ${end.x}: ${esc(fmt(end.y))}">
  <line x1="0" x2="${Wd}" y1="${H - B}" y2="${H - B}" class="axis"/>
  ${segs.map(s => s.length > 1 ? `<path class="area" d="M${s.map(p => `${X(p.x).toFixed(1)} ${Y(p.y).toFixed(1)}`).join('L')}L${X(s.at(-1).x).toFixed(1)} ${H - B}L${X(s[0].x).toFixed(1)} ${H - B}Z"/><path class="ln" d="M${s.map(p => `${X(p.x).toFixed(1)} ${Y(p.y).toFixed(1)}`).join('L')}"/>` : '').join('')}
  ${segs.filter((s, i) => i && segs[i - 1]).map((s, i) => { const a = segs[i].at(-1), b = s[0]; return `<path class="gap" d="M${X(a.x)} ${Y(a.y)}L${X(b.x)} ${Y(b.y)}"/>`; }).join('')}
  ${points.map(p => `<g class="pt" data-tip="${esc(`${p.x}: ${fmt(p.y)}${p.l ? ` (${p.l})` : ''}`)}"><rect x="${X(p.x) - Math.max(bw, 8) / 2}" y="0" width="${Math.max(bw, 8)}" height="${H - B}" fill="transparent"/><circle cx="${X(p.x)}" cy="${Y(p.y)}" r="4.5"/></g>`).join('')}
  <text x="${cx}" y="${Y(hi.y) - 11}" text-anchor="middle" class="val">${esc(top)}</text>${end !== hi && fin !== top && clear && X(end.x) - X(hi.x) > 60 ? `<text x="${X(end.x)}" y="${Y(end.y) - 11}" text-anchor="end" class="val">${esc(fmt(end.y))}</text>` : ''}
  <text x="${L}" y="${H - 6}">${x0}</text><text x="${Wd - R}" y="${H - 6}" text-anchor="end">${x1}</text></svg><figcaption>${esc(label)}</figcaption></figure>`;
}

// Reparto de 100: siempre los mismos colores para las mismas partes.
export function split(parts, caption) {
  const tot = parts.reduce((s, p) => s + p.v, 0); if (!tot) return '';
  return `<figure class="split"><div class="bar">${parts.filter(p => p.v > 0.05).map(p => `<span class="${p.c}" style="flex:${p.v}" data-tip="${esc(`${p.k}: ${pct(p.v)}`)}"></span>`).join('')}</div><ul>${parts.filter(p => p.v > 0.05).map(p => `<li><i class="${p.c}"></i><b>${num(p.v, 1)}</b> ${esc(p.k)}</li>`).join('')}</ul>${caption ? `<figcaption>${esc(caption)}</figcaption>` : ''}</figure>`;
}

// Bolas: cada una sube o baja según cuántas veces ha salido frente a lo esperado. La franja es el azar normal.
export function balls(freq, nDraws) {
  if (!freq?.length) return ''; const n = freq.length, zm = Math.max(3.2, ...freq.map(f => Math.abs(f[3] ?? 0))) * 1.08; const big = n <= 12;
  const phone = innerWidth < 760, min = big ? 56 : n <= 36 ? 30 : n <= 60 ? 23 : 17, step = phone ? min : Math.max(min, 1180 / n), r = Math.min(big ? 26 : 17, step * .47), Wd = Math.max(step * n + 20, 300), H = 330, m = H / 2, Y = z => m - z / zm * (m - r - 4);
  return `<div class="scroll" tabindex="0" role="group" aria-label="${t('Frecuencia de cada número', 'Frequency of each number')}"><svg class="balls" viewBox="0 0 ${Wd} ${H}" style="min-width:${Math.min(Wd, n > 60 ? 1180 : n > 36 ? 760 : 0)}px;">
  <rect x="0" width="${Wd}" y="${Y(2)}" height="${Y(-2) - Y(2)}" class="band"/><line x1="0" x2="${Wd}" y1="${m}" y2="${m}" class="axis"/>
  ${freq.map(([v, o, e, z], i) => { const x = 10 + step * (i + .5), y = Y(z ?? 0), out = Math.abs(z ?? 0) > 2; return `<g class="b${out ? ' out' : ''}" data-tip="${esc(t(`El ${v} ha salido ${num(o)} veces; se esperaban ${num(e)}`, `${v} came up ${num(o)} times; ${num(e)} expected`))}"><line x1="${x}" x2="${x}" y1="${m}" y2="${y}"/><circle cx="${x}" cy="${y}" r="${r}"/><text x="${x}" y="${y}" dy=".36em" style="font-size:${r * (v > 99 ? .8 : 1.02)}px">${v}</text></g>`; }).join('')}</svg></div>`;
}

export function bars(rows, { fmt, max } = {}) { // [{html, v, href}]
  const m = max || Math.max(...rows.map(r => r.v)); return `<ol class="bars">${rows.map(r => `<li><span class="nm">${r.html}</span><span class="tr"><i style="width:${r.v ? Math.max(.4, r.v / m * 100) : 0}%"></i></span><span class="vl">${fmt(r.v, r)}</span></li>`).join('')}</ol>`;
}
export const table = (head, rows) => rows.length ? `<div class="scroll" tabindex="0" role="group"><table><thead><tr>${head.map(h => `<th${h.n ? ' class="n"' : ''}>${(h.k ?? h)[0] === '<' ? h.k ?? h : esc(h.k ?? h)}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${r.map((c, i) => `<td${head[i].n ? ` class="n" data-l="${esc(String(head[i].k ?? '').replace(/<[^>]*>/g, ''))}"` : ''}>${c ?? ''}</td>`).join('')}</tr>`).join('')}</tbody></table></div>` : '';
