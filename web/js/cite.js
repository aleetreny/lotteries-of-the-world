// Citar: quién lo hizo, la web, los datos de Zenodo y la página desde la que llegas.
import { t, esc, lang, cname, gname, C, G, num, W } from './lib.js';
import { sketch } from './icons.js';
export const SITE = 'https://aleetreny.github.io/lotteries-of-the-world/', DOI = '10.5281/zenodo.25611722', ZENODO = 'https://zenodo.org/records/25611722', REPO = 'https://github.com/aleetreny/lotteries-of-the-world';
const FILE = `${ZENODO}/files/lotteries-of-the-world-v2.0.0.tar.gz?download=1`, ORCID = 'https://orcid.org/0009-0006-5270-0481';
const DATA = 'Lotteries of the World — Draws, Games, Money, Rules and History of National Lotteries';
const site = () => t('Loterías del mundo', 'Lotteries of the World');
const web = (title, url, key) => ({
  apa: title ? `Treny Ortega, A. (2026). ${title}. ${t('En', 'In')} <i>${site()}</i>. ${url}` : `Treny Ortega, A. (2026). <i>${site()}</i> [${t('Sitio web', 'Website')}]. ${url}`,
  bib: `@misc{${key},\n  author       = {Treny Ortega, Alejandro},\n  title        = {{${title ? `${title}. ` : ''}${site()}}},\n  year         = 2026,\n  howpublished = {${t('Sitio web', 'Website')}},\n  url          = {${url}}\n}`,
  ris: `TY  - ELEC\nAU  - Treny Ortega, Alejandro\nPY  - 2026\nTI  - ${title || site()}\n${title ? `T2  - ${site()}\n` : ''}UR  - ${url}\nER  - `
});
const data = () => ({
  apa: `Treny Ortega, A. (2026). <i>${DATA}</i> (Version 2.0.0) [Data set]. Zenodo. https://doi.org/${DOI}`,
  bib: `@dataset{treny_ortega_2026_lottery_data,\n  author       = {Treny Ortega, Alejandro},\n  title        = {{${DATA}}},\n  month        = dec,\n  year         = 2026,\n  publisher    = {Zenodo},\n  version      = {2.0.0},\n  doi          = {${DOI}},\n  url          = {https://doi.org/${DOI}}\n}`,
  ris: `TY  - DATA\nAU  - Treny Ortega, Alejandro\nPY  - 2026\nDA  - 2026/12/24\nTI  - ${DATA}\nPB  - Zenodo\nET  - 2.0.0\nDO  - ${DOI}\nUR  - https://doi.org/${DOI}\nER  - `
});
const plain = h => h.replace(/<\/?i>/g, '');
export const citeLink = path => `<p class="citeme"><a href="#/citar?de=${encodeURIComponent(path)}">${t('Citar esta página', 'Cite this page')}</a></p>`;

export function cite(q, rooms) {
  const from = q.get('de') || '', [a, b] = from.split('/'), name = a === 'pais' && C[b] ? cname(b) : a === 'juego' && G[b] ? gname(b) : rooms.find(r => r.path === a)?.title || '';
  const X = {}; if (name) X.page = web(name, `${SITE}#/${from}`, `loterias_del_mundo_${from.replace(/\W/g, '_')}`); X.data = data(); X.web = web('', SITE, 'treny_ortega_2026_lotteries_of_the_world');
  const stub = (id, pic, h, p, extra = '') => `<section class="stub2" id="c-${id}"><div class="side">${sketch(pic)}</div><div class="main"><h2>${h}</h2><p>${p}</p><pre tabindex="0"></pre><div class="acts2"><button type="button" class="spin copy" data-k="${id}">${t('Copiar la cita', 'Copy citation')}</button>${extra}</div></div></section>`;
  const html = `<main class="page room citing"><header class="cover slim"><h1>${t('Citar', 'Cite')}</h1><p>${t('Copia la cita y pégala. No hace falta más.', 'Copy the citation and paste it. That is all.')}</p></header><div class="paper">
  <div class="fmt" role="group" aria-label="${t('Formato', 'Format')}">${[['apa', t('Texto', 'Text'), t('para leer', 'to read')], ['bib', 'BibTeX', 'LaTeX'], ['ris', 'RIS', t('Zotero, Mendeley', 'Zotero, Mendeley')]].map(([k, n, d], i) => `<button type="button" data-f="${k}" aria-pressed="${!i}"><b>${n}</b><span>${d}</span></button>`).join('')}</div>
  ${name ? stub('page', 'cartel', t(`Esta página: ${esc(name)}`, `This page: ${esc(name)}`), t('Si has usado algo que has leído en ella.', 'If you used something you read on it.')) : ''}
  ${stub('data', 'abaco', t('Los datos', 'The data'), t('Si has hecho cuentas con ellos. Están en Zenodo, gratis y con un identificador (DOI) que no cambia nunca.', 'If you worked with them. They are on Zenodo, free, with an identifier (DOI) that never changes.'), `<a href="${FILE}">${t('Descargar los datos (160 MB)', 'Download the data (160 MB)')}</a><a href="${ZENODO}" target="_blank" rel="noopener">${t('Verlos en Zenodo', 'See them on Zenodo')}</a>`)}
  ${stub('web', 'globo', t('La web', 'The website'), t('Si hablas de la web entera.', 'If you mean the whole site.'), `<a href="${REPO}" target="_blank" rel="noopener">${t('Ver el código en GitHub', 'See the code on GitHub')}</a>`)}
  <section class="stub2 who"><div class="side">${sketch('birrete')}</div><div class="main"><h2>${t('Quién lo ha hecho', 'Who made it')}</h2><p class="name">Alejandro Treny Ortega</p><p>University College London</p><div class="acts2"><button type="button" class="spin copy" data-k="who">${t('Copiar el nombre', 'Copy the name')}</button><a href="${ORCID}" target="_blank" rel="noopener">ORCID 0009-0006-5270-0481</a></div></div></section>
  <p class="cap">${t(`La web cuenta ${num(W.totals.draws)} sorteos. El archivo de Zenodo trae 3.424.097, de 529 juegos, con la fuente de cada uno; el resto viene de fuentes que prohíben volver a publicarlos. Los textos y las tablas son CC BY 4.0: puedes usarlos si citas. El código es MIT. Cada imagen lleva su autor y su licencia.`, `The site counts ${num(W.totals.draws)} draws. The Zenodo file holds 3,424,097, from 529 games, each with its source; the rest come from sources that forbid republishing them. Text and tables are CC BY 4.0: use them, with credit. The code is MIT. Every picture shows its author and licence.`)}</p></div></main>`;
  return {
    title: t('Citar', 'Cite'), html, mount(root) {
      let f = 'apa'; const paint = () => { for (const k in X) { const p = root.querySelector(`#c-${k} pre`); p.className = f; f === 'apa' ? p.innerHTML = X[k].apa : p.textContent = X[k][f]; } }; paint();
      root.querySelector('.fmt').onclick = e => { const b = e.target.closest('button'); if (!b) return; f = b.dataset.f; root.querySelectorAll('.fmt button').forEach(x => x.setAttribute('aria-pressed', x === b)); paint(); };
      root.querySelectorAll('.copy').forEach(b => { const old = b.textContent; b.onclick = async () => { const s = b.dataset.k === 'who' ? `Alejandro Treny Ortega, University College London (${ORCID})` : f === 'apa' ? plain(X[b.dataset.k].apa) : X[b.dataset.k][f];
        try { await navigator.clipboard.writeText(s); } catch { const a = document.createElement('textarea'); a.value = s; document.body.append(a); a.select(); document.execCommand('copy'); a.remove(); b.focus(); }
        b.textContent = t('Copiada', 'Copied'); b.classList.add('done'); setTimeout(() => { b.textContent = old; b.classList.remove('done'); }, 1800); }; });
    }
  };
}
