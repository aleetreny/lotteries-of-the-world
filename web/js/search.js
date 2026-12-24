// Buscador de países, juegos y salas: lo usan la portada y la pantalla «Buscar».
import { W, t, cname, gname, fold, w } from './lib.js';
export const pool = () => [...W.countries.filter(c => c.type !== 'statistical_aggregate').map(c => ({ n: cname(c), k: fold(`${c.es} ${c.en} ${c.iso3}`), h: `#/pais/${c.id}`, s: c.id === 'INTL' ? '' : w(c.status) })), ...W.games.map(g => ({ n: gname(g), k: fold(`${gname(g)} ${g.game_name} ${g.native_name || ''}`), h: `#/juego/${g.game_id}`, s: g.iso2 === 'INTL' ? t('Varios países', 'Several countries') : cname(g.iso2), g: 1 }))];
const score = (x, q) => fold(x.n).startsWith(q) ? 0 : x.k.split(/\s+/).some(p => p.startsWith(q)) ? 1 : x.k.includes(q) ? 2 : 9;
export const find = (all, q, n) => { q = fold(q.trim()); return q ? all.map(x => [score(x, q), x]).filter(x => x[0] < 9).sort((a, b) => a[0] - b[0]).slice(0, n).map(x => x[1]) : []; };
