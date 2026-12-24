// Utilidades comunes: idioma, formato, carga de datos y pequeñas piezas de HTML.
export const lang = (() => { const s = localStorage.getItem('lang'); return s === 'en' || s === 'es' ? s : (navigator.language || 'es').startsWith('es') ? 'es' : 'en'; })();
export const t = (es, en) => lang === 'es' ? es : en;
const loc = lang === 'es' ? 'es-ES' : 'en-GB';
const memo = f => { const m = {}; return k => m[k] ||= f(k); };   // crear un formato cuesta mucho más que usarlo
const nf = memo(d => new Intl.NumberFormat(loc, { maximumFractionDigits: +d, useGrouping: 'always' }));
export const num = (v, d = 0) => v == null ? '' : nf(d).format(v);
const cf = memo(d => new Intl.NumberFormat(loc, { minimumFractionDigits: +d, maximumFractionDigits: 2, useGrouping: 'always' })), df = memo(k => new Intl.DateTimeFormat(loc, { ...(k === 'd' && { day: 'numeric' }), month: 'long', year: 'numeric', timeZone: 'UTC' }));
const cents = v => cf(v % 1 ? 2 : 0).format(Math.round(v * 100) / 100);
export const pct = (v, d = 1) => v == null ? '' : `${num(v, d)}${lang === 'es' ? ' ' : ''}%`;
export const mins = v => { const n = num(v, v < 10 ? 1 : 0); return n === '1' ? t('1 minuto', '1 minute') : t(`${n} minutos`, `${n} minutes`); };
export const ndraws = n => t(`${num(n)} ${n === 1 ? 'sorteo' : 'sorteos'}`, `${num(n)} ${n === 1 ? 'draw' : 'draws'}`);
export function usd(v) {
  if (v == null) return '';
  const a = Math.abs(v);
  if (lang === 'es') return a >= 1e6 ? `${num(v / 1e6, a < 1e7 ? 1 : 0)} ${a < 1.05e6 ? 'millón' : 'millones'} de $` : a >= 100 ? `${num(v)} $` : `${cents(v)} $`;
  return a >= 1e9 ? `$${num(v / 1e9, 1)} billion` : a >= 1e6 ? `$${num(v / 1e6, a < 1e7 ? 1 : 0)} million` : a >= 100 ? `$${num(v)}` : `$${cents(v)}`;
}
const OLD = { ESP: ['pesetas', 'pesetas'], OLD_ESP: ['pesetas', 'pesetas'], REAL_ES_1812: ['reales', 'reales'], FRF: ['francos', 'francs'], BEF: ['francos belgas', 'Belgian francs'], DEM: ['marcos', 'marks'], FIM: ['marcos finlandeses', 'Finnish marks'], ITL: ['liras', 'lire'], ATS: ['chelines', 'schillings'], NLG: ['florines', 'guilders'], IEP: ['libras irlandesas', 'Irish pounds'], GRD: ['dracmas', 'drachmas'], HRK: ['kunas', 'kuna'], CSK: ['coronas checoslovacas', 'Czechoslovak crowns'], PLZ: ['eslotis antiguos', 'old zloty'] };
// Dinero en su moneda y con su nombre: «200 millones de dólares australianos», no «AUD 200,000,000». exact deja todas las cifras.
const SYM = { EUR: '€', USD: '$', GBP: '£' }, unit = {};
export const money = (cur, one) => OLD[cur] ? t(...OLD[cur]) : unit[cur + !!one] ||= (() => { try { return new Intl.NumberFormat(loc, { style: 'currency', currency: cur, currencyDisplay: 'name' }).formatToParts(one ? 1 : 5e6).find(p => p.type === 'currency').value.replace(/^dólares estadounidenses$/, 'dólares'); } catch { return cur || ''; } })();
const a100 = v => Math.abs(v) < 1000 && v % 1;
export const local = (v, cur, exact) => {
  if (v == null) return ''; const y = SYM[cur], big = !exact && Math.abs(v) >= 1e6, d = big ? (v < 1e8 ? 1 : 0) : v % 1 ? 2 : 0;
  if (!big) { const n = a100(v) ? cents(v) : num(v, d); return y ? t(`${n} ${y}`, `${y}${n}`) : `${n} ${money(cur, v === 1)}`; }
  const m = v >= 1e9 && lang === 'en' ? [num(v / 1e9, 2), 'billion'] : v >= 1e12 ? [num(v / 1e12, 1), v < 1.05e12 ? 'billón' : 'billones'] : [num(v / 1e6, d), t(v < 1.05e6 ? 'millón' : 'millones', 'million')];
  return t(`${m[0]} ${m[1]} de ${y || money(cur)}`, y ? `${y}${m[0]} ${m[1]}` : `${m[0]} ${m[1]} ${money(cur)}`);
};
export const year = y => y == null ? '' : y < 0 ? `${-y} ${t('a. C.', 'BC')}` : String(y);
export function date(s) {
  if (!s) return ''; const m = /^(\d{4})-(\d\d)-(\d\d)/.exec(s); if (!m) { const k = /^(\d{4})-(\d\d)$/.exec(s); return k ? df('m').format(Date.UTC(+k[1], k[2] - 1, 1)) : String(s); }
  return df('d').format(Date.UTC(+m[1], m[2] - 1, +m[3]));
}
export const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const fold = s => String(s ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
// Las notas del archivo llevan marcas internas entre corchetes: fuera de la lectura.
export const tidy = s => String(s ?? '').replace(/\b(El|del|Del) Nino\b/g, '$1 Niño').replace(/\[[^\]]*(?:\]|$)/g, '').replace(/`/g, '').replace(/\s*->\s*/g, ' → ').replace(/\s+/g, ' ').trim().split(/(?<=[.;])\s+/).filter(x => !/left null|[a-z]+_[a-z]+_[a-z]+|\w_(usd|local|pct)\b/.test(x)).join(' ');
export const span = s => esc(s || '').replace(/-/g, '–').replace(/present/i, t('hoy', 'today'));
// Un párrafo largo enseña sus primeras frases; el resto se abre con «Seguir leyendo».
export function prose(s, cls = '') {
  s = tidy(s); if (!s) return ''; if (s.length < 340) return `<p class="prose ${cls}">${esc(s)}</p>`;
  const f = s.split(/(?<=[.!?»”)])\s+(?=[A-ZÁÉÍÓÚÑ¿¡«“"(0-9])/); let k = 0, a = ''; while (k < f.length && (!k || (a + f[k]).length < 270 || /(?:\b(?:[A-Z]|St|Mr|Dr|vs|no|núm|aprox|c|EE|UU|pp?|Art|art|Inc|Co|Ltd|approx)|EE\. UU)\.$/.test(a.trim()))) a += (k ? ' ' : '') + f[k++];
  const b = f.slice(k).join(' '); return b.length < 60 ? `<p class="prose ${cls}">${esc(s)}</p>` : `<div class="prose ${cls}"><p>${esc(a)}</p><details class="rest"><summary>${t('Seguir leyendo', 'Read on')}</summary><p>${esc(b)}</p></details></div>`;
}

// Una lista de relatos es primero un índice: fecha, título y lugar. Cada fila se abre y ahí está todo el texto.
export const foldRows = h => { let n = 0; return h.replace(/<li( class="mini")?>([\s\S]*?)<div><h3>([\s\S]*?)<\/h3>([\s\S]*?)<\/div><\/li>/g, (all, mini, lead, title, body) => {
  let where = ''; body = body.replace(/^<p class="rel">([\s\S]*?)<\/p>/, (_, x) => { where = x; return ''; }).replace(/<\/p><details class="rest"><summary>[^<]*<\/summary><p>/g, ' ').replace(/<\/p><\/details>/g, '</p>');
  return `<li${mini || ''}>${body ? `<details${n++ ? '' : ' open'}><summary>${lead}<h3>${title}</h3><span class="where">${where}</span><span class="knob"></span></summary><div class="body">${body}</div></details>` : `<div class="flat">${lead}<h3>${title}</h3><span class="where">${where}</span></div>`}</li>`; }); };

const cache = new Map();
export function load(path) {
  if (path.endsWith('.tsv')) for (const k of cache.keys()) if (k.endsWith('.tsv') && k !== path) cache.delete(k);   // los sorteos pesan: solo se guardan los del último juego
  if (!cache.has(path)) cache.set(path, (path === 'world.json' && window.early?.l === lang ? early.w : fetch(`data/${path.endsWith('.json') ? lang + '/' : ''}${path}`)).then(r => { if (!r.ok) throw new Error(`${path}: ${r.status}`); return path.endsWith('.json') ? r.json() : r.text(); }).catch(e => { cache.delete(path); throw e; }));
  return cache.get(path);
}
export let W = null, C = {}, G = {};
export async function boot() { W = await load('world.json'); C = Object.fromEntries(W.countries.map(c => [c.id, c])); G = Object.fromEntries(W.games.map(g => [g.game_id, g])); }
const SHORT = { // nombres de uso corriente en vez de los administrativos: [es, en]
  BD: ['Bangladés', 'Bangladesh'], BN: ['Brunéi', 'Brunei'], BW: ['Botsuana', 'Botswana'], CW: ['Curazao', 'Curaçao'], DJ: ['Yibuti', 'Djibouti'], BH: ['Baréin', 'Bahrain'], BT: ['Bután', 'Bhutan'], KE: ['Kenia', 'Kenya'], IQ: ['Irak', 'Iraq'], NZ: ['Nueva Zelanda', 'New Zealand'], NR: ['Nauru', 'Nauru'], RW: ['Ruanda', 'Rwanda'], SA: ['Arabia Saudí', 'Saudi Arabia'], QA: ['Catar', 'Qatar'], PW: ['Palaos', 'Palau'], PG: ['Papúa Nueva Guinea', 'Papua New Guinea'], FJ: ['Fiyi', 'Fiji'], TL: ['Timor Oriental', 'Timor-Leste'], TZ: ['Tanzania', 'Tanzania'], UZ: ['Uzbekistán', 'Uzbekistan'], ZW: ['Zimbabue', 'Zimbabwe'], MW: ['Malaui', 'Malawi'], LS: ['Lesoto', 'Lesotho'], SZ: ['Esuatini', 'Eswatini'], KM: ['Comoras', 'Comoros'], VA: ['Vaticano', 'Vatican City'], RO: ['Rumanía', 'Romania'], SR: ['Surinam', 'Suriname'], MP: ['Islas Marianas del Norte', 'Northern Mariana Islands'], BY: ['Bielorrusia', 'Belarus'], BJ: ['Benín', 'Benin'], CI: ['Costa de Marfil', 'Ivory Coast'], BS: ['Bahamas', 'The Bahamas'], CD: ['RD del Congo', 'DR Congo'], CG: ['Congo', 'Congo'], CZ: ['Chequia', 'Czechia'], EG: ['Egipto', 'Egypt'], GM: ['Gambia', 'The Gambia'], HK: ['Hong Kong', 'Hong Kong'], IR: ['Irán', 'Iran'], KP: ['Corea del Norte', 'North Korea'], KR: ['Corea del Sur', 'South Korea'], KG: ['Kirguistán', 'Kyrgyzstan'], LA: ['Laos', 'Laos'], MO: ['Macao', 'Macao'], FM: ['Micronesia', 'Micronesia'], MD: ['Moldavia', 'Moldova'], PR: ['Puerto Rico', 'Puerto Rico'], SX: ['Sint Maarten', 'Sint Maarten'], SK: ['Eslovaquia', 'Slovakia'], SO: ['Somalia', 'Somalia'], KN: ['San Cristóbal y Nieves', 'St. Kitts and Nevis'], MF: ['San Martín', 'St. Martin'], SY: ['Siria', 'Syria'], TW: ['Taiwán', 'Taiwan'], VE: ['Venezuela', 'Venezuela'], VI: ['Islas Vírgenes de EE. UU.', 'US Virgin Islands'], PS: ['Cisjordania y Gaza', 'West Bank and Gaza'], VN: ['Vietnam', 'Vietnam'], YE: ['Yemen', 'Yemen'], RU: ['Rusia', 'Russia'], INTL: ['Loterías sin fronteras', 'Lotteries without borders'],
};
export const cname = c => { c = typeof c === 'string' ? C[c] : c; if (!c) return ''; const i = lang === 'es' ? 0 : 1; return SHORT[c.id]?.[i] || ((i ? c.en : c.es || c.en).replace(/\s*\(.*\)$/, '')); };
export const gname = g => (typeof g === 'string' ? G[g] : g)?.name || '';
export const note = (s, h = t('Cómo se ha calculado', 'How this was worked out')) => prose(s) ? `<details class="note"><summary>${h}</summary>${prose(s)}</details>` : '';
export const clink = iso => C[iso] ? `<a href="#/pais/${iso}">${esc(cname(iso))}</a>` : '';
export const glink = id => G[id] ? `<a href="#/juego/${id}">${esc(gname(id))}</a>` : '';

// La primera dirección limpia de un campo que puede traer varias, o un comentario detrás.
export const urls = s => (String(s || '').match(/https?:\/\/(?:(?![;,]\s*https?:)[^\s|])+/g) || []).map(u => { u = u.replace(/[;,.]+$/, ''); return u.includes('(') ? u : u.replace(/\)+$/, ''); });
export const url = s => urls(s)[0] || '';
// Al alargar una lista, el foco pasa a la primera fila nueva (también con el teclado).
export const land = el => { if (!el) return; const f = el.matches('a,button,summary') ? el : el.querySelector('a[href],summary,button') || el; if (f === el && !el.matches('a,button,summary')) el.tabIndex = -1; f.focus({ preventScroll: true }); };
export function sources(...list) {
  const seen = new Map();
  urls(list.flat().filter(Boolean).join(' ')).forEach(u => { try { const h = new URL(u).hostname.replace(/^www\d?\./, ''); if (!seen.has(h)) seen.set(h, u); } catch { } });
  if (!seen.size) return '';
  return `<p class="src">${t('Fuente', 'Source')}: ${[...seen].slice(0, 8).map(([h, u]) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(h)}</a>`).join(', ')}</p>`;
}

const D = { // vocabulario controlado del archivo: [es, en]
  public_finance_regressivity: ['Quién la paga', 'Who pays for it'], demand_jackpot_design: ['Botes y demanda', 'Jackpots and demand'], history_sociology_culture: ['Historia y cultura', 'History and culture'], behavioral_number_selection: ['Cómo elegimos números', 'How we pick numbers'], statistical_randomness_forensics: ['Pruebas del azar', 'Testing for chance'], combinatorics_syndicates_arbitrage: ['Matemáticas y peñas', 'Maths and syndicates'], special_events: ['en ocasiones especiales', 'on special occasions'], periodic_raffle: ['de vez en cuando', 'from time to time'],
  yes: ['Lotería nacional', 'National lottery'], prohibited: ['Lotería prohibida', 'Lotteries prohibited'], historical_only: ['Solo en el pasado', 'Only in the past'], subnational_only: ['Loterías regionales', 'Regional lotteries only'], regional_supranational: ['Lotería compartida', 'Shared with other countries'],
  matrix_draw: ['Lotería de bolas', 'Ball lottery'], matrix_plus_bonus: ['Bolas con número extra', 'Balls plus bonus number'], digits_draw: ['Cifras', 'Digits game'], keno_style: ['Keno', 'Keno'], annuity_matrix: ['Premio en renta', 'Prize for life'], passive_raffle_ticket: ['Billete numerado', 'Numbered ticket'], hybrid: ['Mixto', 'Hybrid'], regional_wheels: ['Ruedas regionales', 'Regional wheels'], prize_linked_savings_benchmark: ['Ahorro con premio', 'Prize-linked savings'],
  origin_foundation: ['Orígenes', 'Origins'], multi_daily: ['varias veces al día', 'several times a day'], multiple_daily: ['varias veces al día', 'several times a day'], five_times_daily: ['5 veces al día', '5 times a day'], four_times_daily: ['4 veces al día', '4 times a day'], six_times_weekly: ['6 veces por semana', '6 times a week'], five_times_weekly: ['5 veces por semana', '5 times a week'], bimonthly: ['2 veces al mes', 'twice a month'],
  live_tv_and_stream: ['En directo por televisión e internet', 'Live on TV and online'], live_stream_only: ['En directo por internet', 'Live online'], closed_audit_draw_published_online: ['A puerta cerrada, con auditor', 'Behind closed doors, audited'], live_public_auditorium_and_tv: ['En directo y con público', 'Live, with an audience'], certified_offline_rng_animated: ['Sorteo digital con animación', 'Digital draw shown as an animation'],
  banned: ['Prohibida', 'Banned'], moderate_code: ['Con normas', 'Regulated'], strict_statutory: ['Muy limitada por ley', 'Tightly limited by law'],
  mechanic_innovation: ['Nuevas reglas', 'New mechanics'], royal_charter_law: ['Leyes y reyes', 'Laws and charters'], cultural_tradition: ['Costumbres', 'Customs'], modernization: ['Modernización', 'Modernisation'], financial_milestone: ['Dinero', 'Money'], prohibition_reform: ['Prohibiciones', 'Bans and reforms'], scandal_anomaly: ['Escándalos', 'Scandals'], supranational_launch: ['Entre países', 'Cross-border'],
  economic_natural_experiments: ['Lo que enseña el dinero caído del cielo', 'What windfalls teach'], bizarre_coincidences_and_crowd_psychology: ['Coincidencias', 'Coincidences'], syndicate_and_math_arbitrage: ['Los que hicieron cuentas', 'Beating it with maths'], collective_windfalls_and_villages: ['Pueblos enteros', 'Whole villages'], mechanical_bias_and_randomness: ['Azar imperfecto', 'Imperfect chance'], proven_criminal_rigging: ['Amaños probados', 'Proven rigging'], governance_or_procurement_corruption: ['Corrupción', 'Corruption'], broadcast_error_or_coincidence: ['Errores en directo', 'On-air errors'], alleged_rigging_no_conviction: ['Sospecha sin condena', 'Alleged, no conviction'], money_laundering_and_compliance: ['Blanqueo', 'Money laundering'],
  street_vendor_culture: ['Vendedores callejeros', 'Street vendors'], annual_super_draw: ['El gran sorteo del año', 'The big yearly draw'], broadcast_culture: ['La lotería en la tele', 'Lottery on TV'], dream_numerology: ['Sueños y números', 'Dreams and numbers'], collective_syndication: ['Jugar en grupo', 'Playing together'], number_taboo_superstition: ['Supersticiones', 'Superstitions'], draw_ceremony_ritual: ['Ceremonias', 'Draw rituals'], lucky_store_pilgrimage: ['Administraciones con suerte', 'Lucky shops'],
  olympics_sports_infrastructure: ['Deporte', 'Sport'], museum_heritage: ['Museos y patrimonio', 'Museums and heritage'], hospitals_healthcare: ['Hospitales', 'Hospitals'], social_welfare_disability: ['Ayuda social', 'Social welfare'], higher_education: ['Universidades', 'Universities'], performing_arts_culture: ['Escena y cultura', 'Performing arts'], public_education_scholarships: ['Escuelas y becas', 'Schools and scholarships'], bridges_transport_public_works: ['Puentes y obras', 'Bridges and public works'], parks_environment_conservation: ['Naturaleza', 'Parks and nature'], urban_fortifications: ['Murallas', 'Fortifications'], colonial_settlement_statecraft: ['Colonias', 'Colonies'],
  civic_monument: ['Edificios pagados con lotería', 'Built with lottery money'], historical_ticket: ['Billetes antiguos', 'Old tickets'], street_vendor_retail: ['Puestos y vendedores', 'Stalls and sellers'], historical_art_engraving: ['Arte y grabados', 'Art and engravings'], modern_ticket: ['Billetes modernos', 'Modern tickets'], draw_machine: ['Bombos', 'Draw machines'], draw_ceremony: ['Sorteos', 'Draw ceremonies'], historical_broadside: ['Carteles', 'Posters'],
  anonymous_by_right: ['Puedes ser anónimo', 'You can stay anonymous'], public_disclosure_mandated: ['Tu nombre se hace público', 'Your name is made public'], conditional_threshold_anonymity: ['Anónimo según el importe', 'Anonymous depending on amount'], limited_name_city_only: ['Se publica nombre y ciudad', 'Name and town published'], trust_or_llc_allowed: ['Anónimo a través de una sociedad', 'Anonymous through a trust'],
  legal_state_monopoly: ['Sí, con el operador público', 'Yes, state operator only'], banned_online: ['No', 'No'], legal_licensed_multi: ['Sí, con varios operadores', 'Yes, several licensed operators'], grey_unregulated: ['Sin regular', 'Unregulated'], legal_capped: ['Sí, con límites', 'Yes, with limits'],
  good_causes_fund: ['Fondos sociales', 'Good causes'], general_treasury: ['Hacienda', 'The treasury'], prize_reserve_rollover: ['Vuelve a premios', 'Back into prizes'], mixed_state_and_reserve: ['Estado y premios', 'State and prizes'], operator_retained: ['El operador', 'The operator'], mixed_good_causes: ['Varias causas', 'Several good causes'], education: ['Educación', 'Education'], health_social_welfare: ['Salud y ayuda social', 'Health and welfare'], sports_culture_heritage: ['Deporte y cultura', 'Sport and culture'], local_municipal_works: ['Obras locales', 'Local works'],
  annual_unclaimed_aggregate: ['Total de un año', 'Yearly totals'], notable_unclaimed_jackpot: ['Botes caducados', 'Expired jackpots'], active_unclaimed_jackpot: ['Aún se puede cobrar', 'Still claimable'],
  daily: ['cada día', 'daily'], twice_weekly: ['2 veces por semana', 'twice a week'], three_times_weekly: ['3 veces por semana', '3 times a week'], tri_weekly: ['3 veces por semana', '3 times a week'], twice_daily: ['2 veces al día', 'twice a day'], weekly: ['cada semana', 'weekly'], bi_weekly: ['2 veces por semana', 'twice a week'], annual: ['una vez al año', 'once a year'], monthly: ['cada mes', 'monthly'], four_times_weekly: ['4 veces por semana', '4 times a week'], thrice_daily: ['3 veces al día', '3 times a day'], three_times_daily: ['3 veces al día', '3 times a day'],
  pneumatic_air_mix: ['Bombo de aire', 'Air-mix machine'], gravity_pick_drum: ['Bombo de gravedad', 'Gravity drum'], digital_rng: ['Generador digital', 'Digital generator'], hybrid_physical_to_rng: ['Del bombo al ordenador', 'From drum to computer'], wooden_boxwood_brass_drum: ['Bombo de madera y latón', 'Wood and brass drum'], hardware_quantum_rng: ['Generador cuántico', 'Quantum generator'], manual_blind_urn_historical: ['Urna a mano', 'Hand-drawn urn'],
  // quién puede organizar loterías
  state_owned_corp: ['Una empresa pública', 'A state-owned company'], single_concession: ['Una sola empresa, con permiso del Estado', 'A single company licensed by the state'], state_agency: ['Un organismo del Estado', 'A state agency'], multi_operator_licensed: ['Varias empresas con licencia', 'Several licensed companies'], subnational_monopolies: ['Cada región, la suya', 'Each region runs its own'], territorial_joint_monopoly: ['Varios territorios juntos', 'Several territories together'], model_prohibited: ['Nadie: está prohibido', 'Nobody: it is banned'],
  ads_moderate_code: ['Permitida, con normas', 'Allowed, with rules'], ads_strict_statutory: ['Muy limitada por ley', 'Tightly limited by law'], ads_banned: ['Prohibida', 'Banned'],
  id_online_only: ['Solo para jugar por internet', 'Only to play online'], id_no_anonymous_retail: ['No: se compra sin dar el nombre', 'No: tickets are bought anonymously'], id_yes_universal_retail_and_online: ['Sí, siempre, también en tienda', 'Yes, always, in shops too'],
  // a quién va el dinero
  sports: ['deporte', 'sport'], culture: ['cultura', 'culture'], social_welfare: ['ayuda social', 'social welfare'], c_general_treasury: ['Hacienda', 'the treasury'], tax_revenue: ['impuestos', 'taxes'], c_education: ['educación', 'education'], health: ['salud', 'health'], healthcare: ['salud', 'health'], public_health: ['salud', 'health'], national_health_insurance: ['seguro de salud', 'health insurance'], infrastructure: ['obras públicas', 'public works'], charity: ['entidades benéficas', 'charities'], community_development: ['proyectos vecinales', 'community projects'], heritage: ['patrimonio', 'heritage'], scholarships: ['becas', 'scholarships'], youth_programs: ['jóvenes', 'young people'], senior_programs: ['mayores', 'older people'], national_development: ['desarrollo del país', 'national development'], presidents_fund: ['el Fondo del Presidente', 'the President’s Fund'], uk_government_debt_financing: ['financiar la deuda del Estado', 'funding government debt'],
  // cómo se paga el premio mayor
  pari_mutuel_rollover: ['Crece hasta que alguien acierta', 'Grows until somebody wins'], capped_rollover: ['Crece, pero con un tope', 'Grows, up to a cap'], fixed_prize_table: ['Siempre lo mismo', 'Always the same amount'], fixed_prize: ['Siempre lo mismo', 'Always the same amount'], guaranteed_annuity: ['Una renta, pago a pago', 'An income, payment by payment'], hybrid_jackpot: ['Una parte fija y otra que crece', 'Part fixed, part growing'],
  // tipos de lotería solidaria
  postcode_lottery: ['Por código postal: gana el barrio entero', 'By postcode: the whole street wins'], charity_home_raffle: ['Se sortea una casa', 'The prize is a house'], prize_linked_savings: ['Ahorro con premio: el dinero no se pierde', 'Prize savings: you keep your money'], charity_subscription_lottery: ['Por suscripción', 'By subscription'], charity_class_lottery: ['Por etapas, con billete para varios meses', 'In stages, one ticket for several months'], state_class_lottery: ['Por etapas, con billete para varios meses', 'In stages, one ticket for several months'], historic_class_lottery: ['Por etapas, con billete para varios meses', 'In stages, one ticket for several months'], commercial_prize_draw_charity: ['La organiza una empresa y dona una parte', 'Run by a company that donates a share'], social_charity_lottery: ['Social, con apoyo de la televisión', 'Social, backed by television'], circular_deposit_charity_lottery: ['Se juega devolviendo envases', 'Played by returning bottles'], annuity_charity_lottery: ['Solidaria, con premio en renta', 'Charitable, prize paid for life'], association_charity_lottery: ['La venden asociaciones y clubes', 'Sold by clubs and associations'], grassroots_club_lottery: ['La venden asociaciones y clubes', 'Sold by clubs and associations'], disability_charity_lottery: ['Da empleo a personas con discapacidad', 'Employs people with disabilities'], society_lottery: ['De entidades sociales', 'Run by societies'], historical_charity_sweepstake: ['Histórica, con carreras de caballos', 'Historic, tied to horse races'], public_benefit_charity_operator: ['Empresa pública con fin social', 'Public company with a social aim'], political_party_lottery: ['Nació de un partido político', 'Began with a political party'], environmental_charity_lottery: ['Para el medio ambiente', 'For the environment'],
  // subregiones
  Caribbean: ['el Caribe', 'the Caribbean'], 'Western Asia': ['Asia occidental', 'Western Asia'], 'Eastern Africa': ['África oriental', 'Eastern Africa'], 'Southern Europe': ['el sur de Europa', 'Southern Europe'], 'Northern Europe': ['el norte de Europa', 'Northern Europe'], 'Western Africa': ['África occidental', 'Western Africa'], 'South America': ['Sudamérica', 'South America'], 'South-eastern Asia': ['el sudeste asiático', 'South-East Asia'], 'Eastern Europe': ['Europa del Este', 'Eastern Europe'], 'Northern America': ['Norteamérica', 'North America'], 'Eastern Asia': ['Asia oriental', 'East Asia'], 'Australia and New Zealand': ['Australia y Nueva Zelanda', 'Australia and New Zealand'], 'Western Europe': ['Europa occidental', 'Western Europe'], 'Central America': ['Centroamérica', 'Central America'], Micronesia: ['Micronesia', 'Micronesia'], Polynesia: ['Polinesia', 'Polynesia'], 'Central Asia': ['Asia central', 'Central Asia'], 'Middle Africa': ['África central', 'Central Africa'], 'Northern Africa': ['el norte de África', 'North Africa'], Melanesia: ['Melanesia', 'Melanesia'], 'Southern Africa': ['el sur de África', 'Southern Africa'], 'Southern Asia': ['el sur de Asia', 'South Asia'],
  Africa: ['África', 'Africa'], Europe: ['Europa', 'Europe'], Asia: ['Asia', 'Asia'], Americas: ['América', 'Americas'], Oceania: ['Oceanía', 'Oceania'], Global: ['Global', 'Global'],
};
export const w = k => k == null || k === '' ? '' : D[k] ? D[k][lang === 'es' ? 0 : 1] : (s => s[0].toUpperCase() + s.slice(1))(String(k).replace(/_/g, ' '));

export function oneIn(n) { return n == null ? '' : t(`1 entre ${num(n)}`, `1 in ${num(n)}`); }
// 1 entre N contado en segundos: acertar un segundo concreto de X.
export function inSeconds(n) {
  const y = n / 31557600; if (y >= 1) return y < 1.05 ? t('1 año', '1 year') : t(`${num(y, y < 20 ? 1 : 0)} años`, `${num(y, y < 20 ? 1 : 0)} years`);
  const d = n / 86400; if (d >= 1) return t(`${num(d, d < 10 ? 1 : 0)} días`, `${num(d, d < 10 ? 1 : 0)} days`);
  const h = n / 3600; if (h >= 1) return t(`${num(h, 1)} horas`, `${num(h, 1)} hours`); return t(`${num(Math.max(1, n / 60), 0)} minutos`, `${num(Math.max(1, n / 60), 0)} minutes`);
}
const comb = (n, k) => { let r = 1; for (let i = 1; i <= k; i++) r = r * (n - k + i) / i; return r; };
// El número extra solo se nombra si se elige aparte: lo confirma la probabilidad del premio mayor.
const ownBonus = (k, n, m, b, g) => { if (g.bet) return g.bet === 'own'; const o = g.jackpot_odds_denominator; return !o || Math.abs(comb(n, k) * comb(b, m) / o - 1) < .01; };
export const fmtMatrix = g => { const k = g.current_main_pick_k ?? g.main_pick_k, n = g.current_main_pool_n ?? g.main_pool_n, m = g.current_bonus_pick_m ?? g.bonus_pick_m, b = g.current_bonus_pool_b ?? g.bonus_pool_b; if (!k || !n || g.mechanic_family === 'digits_draw' || g.mechanic_family === 'passive_raffle_ticket') return ''; return t(`${k} de ${n}`, `${k} of ${n}`) + (g.game_id === 'es_la_primitiva' && Math.abs((g.jackpot_odds_denominator || 0) / 139838160 - 1) < .01 ? t(' y el reintegro', ' and the reintegro') : m && b && !g.bonus_from_same_pool && ownBonus(k, n, m, b, g) ? t(` y ${m} de ${b}`, ` and ${m} of ${b}`) : ''); };

// Capítulo desplegable: la unidad básica de las fichas.
// Frase que abre un capítulo: qué se ve y cómo se lee.
export const lede = s => `<p class="lede">${s}</p>`;
// Lo que falta se dice: un hueco sin explicar parece un error.
export const gaps = list => { const l = list.filter(x => x[0]).map(x => x[1]); return l.length ? `<p class="gaps">${t('Todavía sin datos públicos fiables:', 'No reliable public data yet:')} ${new Intl.ListFormat(loc, { type: 'conjunction' }).format(l)}.</p>` : ''; };
export const chapter = (id, title, teaser, body, open = false) => body ? `<details class="chapter" id="${id}"${open ? ' open' : ''}><summary><h2>${esc(title)}</h2><span class="teaser"><span>${teaser || ''}</span></span><i class="knob" aria-hidden="true"></i></summary><div class="body">${body}</div></details>` : '';
export const facts = list => { const l = list.filter(x => x && x[1] != null && x[1] !== '' && x[1] !== false), k = l.length; return l.length ? `<dl class="facts" style="--c:${k < 6 ? k : k % 4 === 0 || k === 7 ? 4 : 3}">${l.map(([k, v, n]) => `<div><dt>${k[0] === '<' ? k : esc(k)}</dt><dd>${v}${n ? `<small>${n}</small>` : ''}</dd></div>`).join('')}</dl>` : ''; };

// Algunos récords son el fondo entero de un sorteo de billetes, no un bote para una persona: se dice.
export const prize = j => local(j.advertised_jackpot_local, j.currency_code) + (j.payout_option === 'fixed_series_pool' ? `<small>${t('todo el sorteo, repartido', 'whole draw, shared out')}</small>` : '');

// La fecha de lo que se ve. Admite «~1810-1820», «<1887», «XVIII» y «1950s»; si solo se sabe la de la foto, se dice.
export function when(m) {
  const y = m.when; if (!y) return m.photo ? t(`foto de ${m.photo}`, `photo from ${m.photo}`) : ''; let r;
  if (/^[XVI]+$/.test(y)) { const n = { XVI: 16, XVII: 17, XVIII: 18, XIX: 19, XX: 20 }[y]; return t(`siglo ${y}`, `${n}th century`); }
  if (y[0] === '~') return t(`hacia ${y.slice(1).replace('-', '–')}`, `c. ${y.slice(1).replace('-', '–')}`); if (y[0] === '<') return t(`antes de ${y.slice(1)}`, `before ${y.slice(1)}`);
  if (r = /^(\d\d)(\d)0s$/.exec(y)) return t(`años ${r[2]}0`, y) + (lang === 'es' && r[1] !== '19' ? ` del siglo ${{ 18: 'XIX', 17: 'XVIII' }[r[1]]}` : ''); return y.replace('-', '–');
}
export const whenSort = m => { const y = m.when; if (!y) return +(m.photo || 9999); const c = { XVI: 1550, XVII: 1650, XVIII: 1750, XIX: 1850 }[y]; return c || +/\d{4}/.exec(y)?.[0] || 9999; };
const title = m => tidy(String(m.commons_file_title || '').replace(/^File:/, '').replace(/\.\w+$/, '').replace(/_/g, ' '));
export function figure(m) {
  const src = m.local || m.image_url, d = when(m), r = m.width_px ? m.width_px / m.height_px : 1.4;
  return `<figure class="pic" style="--r:${Math.max(.45, Math.min(2.6, r)).toFixed(3)}"><button type="button" data-pic="${esc(JSON.stringify({ src, title: title(m), d: m.description, a: m.author_credit, l: m.license_short, lu: m.license_url, y: d, c: m.iso2, u: `https://commons.wikimedia.org/wiki/${encodeURIComponent(String(m.commons_file_title || '').replace(/ /g, '_'))}` }))}"><img loading="lazy" src="${esc(m.small || src)}" alt="${esc(tidy(m.description) || title(m))}"></button><figcaption>${[clink(m.iso2), d].filter(Boolean).join(', ')}</figcaption></figure>`;
}
// Visor: ampliar con un toque, pasar a la siguiente con las flechas.
let set = [], at = 0;
export function openPic(btn) { set = [...(btn.closest('.gallery, .lead, .paper')?.querySelectorAll('[data-pic]') || [btn])].map(b => JSON.parse(b.dataset.pic)); at = Math.max(0, set.findIndex(j => j.src === JSON.parse(btn.dataset.pic).src)); showPic(); }
function showPic(step = 0) {
  const v = document.getElementById('viewer'); at = (at + step + set.length) % set.length; const j = set[at];
  v.innerHTML = `<button class="close" type="button" aria-label="${t('Cerrar', 'Close')}"></button><button class="zoomer" type="button" aria-label="${t('Ampliar', 'Enlarge')}"><img src="${esc(j.src)}" alt="${esc(j.d || j.title)}"></button><div><p class="when">${[clink(j.c), j.y].filter(Boolean).join(', ')}</p>${j.d ? `<p class="prose">${esc(tidy(j.d))}</p>` : `<h2>${esc(j.title)}</h2>`}<p class="src">${esc(tidy(j.a))}. ${j.lu ? `<a href="${esc(j.lu)}" target="_blank" rel="noopener">${esc(j.l)}</a>` : esc(j.l)}. <a href="${esc(j.u)}" target="_blank" rel="noopener">${t('Original en Wikimedia Commons', 'Original on Wikimedia Commons')}</a></p>${set.length > 1 ? `<nav><button type="button" data-go="-1">${t('Anterior', 'Previous')}</button><span>${at + 1} / ${set.length}</span><button type="button" data-go="1">${t('Siguiente', 'Next')}</button></nav>` : ''}</div>`;
  if (!v.open) v.showModal(); v.classList.remove('big'); v.scrollTop = 0;
  const z = v.querySelector('.zoomer'); z.onclick = e => { const r = z.getBoundingClientRect(), fx = (e.clientX - r.x) / r.width || .5, fy = (e.clientY - r.y) / r.height || .5; v.classList.toggle('big'); if (v.classList.contains('big')) { z.scrollLeft = (z.scrollWidth - z.clientWidth) * fx; z.scrollTop = (z.scrollHeight - z.clientHeight) * fy; } };
  v.querySelectorAll('[data-go]').forEach(b => b.onclick = () => { showPic(+b.dataset.go); v.querySelector(`[data-go="${b.dataset.go}"]`).focus(); });
  v.onkeydown = e => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (d && set.length > 1 && !v.classList.contains('big')) showPic(d); };
}
// Ajusta un titular para que llene el ancho disponible sin pasarse de alto.
export function fit(el, max, lines = 1, wrap = () => true) {
  const run = () => { if (!el.isConnected) return; const box = el.parentElement.clientWidth - parseFloat(getComputedStyle(el.parentElement).paddingLeft) - parseFloat(getComputedStyle(el.parentElement).paddingRight); const cap = typeof max === 'function' ? max() : max;
    el.style.whiteSpace = 'nowrap'; el.style.display = 'inline-block'; el.style.fontSize = '100px'; const wd = el.scrollWidth; const one = 100 * box / wd;
    if (one < cap * .8 && lines > 1 && wrap() && /\s/.test(el.textContent.trim())) { el.style.whiteSpace = 'normal'; el.style.display = 'block'; let s = Math.min(cap, one * 2); el.style.fontSize = s + 'px'; while (s > 24 && (el.scrollWidth > box + 1 || el.offsetHeight > s * .9 * lines + 6)) { s *= .95; el.style.fontSize = s + 'px'; } }
    else el.style.fontSize = Math.min(cap, one * .995) + 'px'; };
  run(); return run;
}
